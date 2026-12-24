// A lighter copy of the figure meshes for rendering, made in the page from the scene GLB that was loaded.
//
// Why: the twelve figures hold 1.1 of the scene's 1.2 million triangles (an STL skater has 80 k, a goalie 161 k) and are
// drawn 100-400 pixels tall, so most triangles are far smaller than a pixel. A software renderer still pays for each one.
//
// What: meshoptimizer's edge-collapse simplifier (the copy three.js ships) removes about half the triangles, only where
// the surface stays within TOLERANCE_MM of the original and the shading normals keep their direction (sampled points: at
// most 0.053 mm and 11 degrees off, 95 % within 1.3 degrees). 0.02 mm is 0.07-0.17 pixels at the closest figure of six of
// the seven videos and 0.27 pixels in the closest camera of all (Shovel #17, 13 pixels per mm), so what changes is how an
// edge or highlight falls on single pixels. Measured: docs/video-workflow.md section 9.
//
// What it is not: a new asset or a new model. Nothing is written to disk; the GLB that is served, hashed and checked
// against the manifest is the original, and contacts, traces and checks never see these meshes. When the figures change,
// the lighter copy follows by itself. `--full-detail` (scripts/video.ts) draws the original meshes, the reference.
import * as THREE from "three";
import { MeshoptSimplifier } from "three/examples/jsm/libs/meshopt_simplifier.module.js";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";

/** Error (mm) the simplifier may make, by its own estimate, for the surface and the shading together. */
export const TOLERANCE_MM = 0.02;
/**
 * How much a shading normal counts in the same measure (no unit; meshoptimizer: a normal that is off by 1 / weight over a
 * distance d counts as a surface that is off by d). Far below 1 the normals are ignored and close-ups get dark streaks.
 */
const NORMAL_WEIGHT = 1;

const isFigurePart = (o: THREE.Object3D): o is THREE.Mesh => {
  const m = o as THREE.Mesh;
  return m.isMesh && !Array.isArray(m.material) && m.material.name.startsWith("fig_");
};

/** Geometry of the same surface within the tolerance (null: this geometry is not of the plain indexed kind, keep it). */
export function simplifyGeometry(g: THREE.BufferGeometry): THREE.BufferGeometry | null {
  const names = Object.keys(g.attributes);
  const plain = (a: unknown): a is THREE.BufferAttribute => (a as THREE.BufferAttribute)?.isBufferAttribute === true;
  const position = g.attributes.position, normal = g.attributes.normal;
  if (!g.index || !plain(position) || !plain(normal) || !names.every((n) => plain(g.attributes[n]))) return null;
  if (!(position.array instanceof Float32Array) || !(normal.array instanceof Float32Array)) return null;
  const [kept] = MeshoptSimplifier.simplifyWithAttributes(
    new Uint32Array(g.index.array), position.array, 3, normal.array, 3, [NORMAL_WEIGHT, NORMAL_WEIGHT, NORMAL_WEIGHT],
    null, 0, TOLERANCE_MM / 1000, ["ErrorAbsolute"],
  );
  // drop the vertices no triangle uses any more (compactMesh renumbers `kept` in place)
  const [remap, count] = MeshoptSimplifier.compactMesh(kept);
  const out = new THREE.BufferGeometry();
  out.name = g.name;
  for (const n of names) {
    const a = g.attributes[n] as THREE.BufferAttribute;
    const k = a.itemSize;
    const array = new (a.array.constructor as new (length: number) => THREE.TypedArray)(count * k);
    for (let v = 0; v < remap.length; v++) {
      const w = remap[v]!;
      if (w !== 0xffffffff) for (let c = 0; c < k; c++) array[w * k + c] = a.array[v * k + c]!;
    }
    out.setAttribute(n, new THREE.BufferAttribute(array, k, a.normalized));
  }
  out.setIndex(new THREE.BufferAttribute(kept, 1));
  out.boundingBox = g.boundingBox?.clone() ?? null;
  out.boundingSphere = g.boundingSphere?.clone() ?? null;
  return out;
}

/** Replaces the geometry of every figure part under `root`. Figures that share a geometry keep sharing one. */
export function simplifyFigures(root: THREE.Object3D): { before: number; after: number; meshes: number } {
  const done = new Map<THREE.BufferGeometry, THREE.BufferGeometry>();
  const stats = { before: 0, after: 0, meshes: 0 };
  root.traverse((o) => {
    if (!isFigurePart(o)) return;
    const g = o.geometry;
    if (!done.has(g)) done.set(g, simplifyGeometry(g) ?? g);
    o.geometry = done.get(g)!;
    stats.meshes++;
    stats.before += g.index!.count / 3;
    stats.after += o.geometry.index!.count / 3;
  });
  return stats;
}

/** GLTFLoader whose result has the lighter figures. Its own class, so `useLoader` never mixes it up with the original. */
export class LightFigureLoader extends GLTFLoader {
  override load(url: string, onLoad: (gltf: GLTF) => void, onProgress?: (e: ProgressEvent) => void, onError?: (e: unknown) => void): void {
    const fail = onError ?? ((e: unknown) => console.error(e));
    super.load(url, (gltf) => {
      MeshoptSimplifier.ready.then(() => {
        const s = simplifyFigures(gltf.scene);
        console.log(`[figure-detail] ${s.meshes} figure meshes within ${TOLERANCE_MM} mm: ${s.before} -> ${s.after} triangles`);
        onLoad(gltf);
      }).catch(fail);
    }, onProgress, fail);
  }
}
