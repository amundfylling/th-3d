// The lighter figure meshes used for rendering (remotion/figure-detail.ts), checked on the committed scene GLB: same surface
// within the tolerance, same materials and shading data, and nothing of the original geometry changed.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as THREE from "three";
import { MeshoptSimplifier } from "three/examples/jsm/libs/meshopt_simplifier.module.js";
import { simplifyFigures, simplifyGeometry, TOLERANCE_MM } from "../remotion/figure-detail.ts";

const glb = readFileSync("assets/scene/full_static_appearance.glb");
const jsonLength = glb.readUInt32LE(12);
const gltf = JSON.parse(glb.toString("utf8", 20, 20 + jsonLength));
const bin = glb.subarray(20 + jsonLength + 8);
const COMPONENTS: Record<string, number> = { SCALAR: 1, VEC2: 2, VEC3: 3 };

function attribute(index: number): THREE.BufferAttribute {
  const a = gltf.accessors[index], v = gltf.bufferViews[a.bufferView];
  assert.equal(v.byteStride, undefined, "tightly packed");
  const T = ({ 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array } as Record<number, typeof Float32Array | typeof Uint32Array | typeof Uint16Array>)[a.componentType]!;
  const n = a.count * COMPONENTS[a.type]!, from = (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
  const bytes = Uint8Array.from(bin.subarray(from, from + n * T.BYTES_PER_ELEMENT));
  return new THREE.BufferAttribute(new T(bytes.buffer), COMPONENTS[a.type]!);
}

function parts(meshName: string): { material: string; geometry: THREE.BufferGeometry }[] {
  const mesh = gltf.meshes.find((m: { name: string }) => m.name === meshName);
  return mesh.primitives.map((p: { attributes: Record<string, number>; indices: number; material: number }) => {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", attribute(p.attributes.POSITION!));
    geometry.setAttribute("normal", attribute(p.attributes.NORMAL!));
    if (p.attributes.TEXCOORD_0 !== undefined) geometry.setAttribute("uv", attribute(p.attributes.TEXCOORD_0));
    geometry.setIndex(attribute(p.indices));
    return { material: gltf.materials[p.material].name, geometry };
  });
}

/** For every `step`-th vertex of `from`: distance (mm) to the surface `to`, and the angle (deg) between the shading normals there. */
function deviations(from: THREE.BufferGeometry, to: THREE.BufferGeometry, step: number): { mm: number[]; deg: number[] } {
  const p = from.attributes.position!, q = to.attributes.position!, idx = to.index!;
  const tri = new THREE.Triangle(), x = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), m = new THREE.Vector3(), v = new THREE.Vector3(), bar = new THREE.Vector3();
  const mm: number[] = [], deg: number[] = [];
  for (let i = 0; i < p.count; i += step) {
    x.fromBufferAttribute(p, i);
    n.fromBufferAttribute(from.attributes.normal!, i);
    let best = Infinity, angle = 0;
    for (let t = 0; t < idx.count; t += 3) {
      tri.a.fromBufferAttribute(q, idx.getX(t));
      // cheap reject: no triangle of these meshes is longer than 40 mm
      if (tri.a.distanceToSquared(x) > (Math.sqrt(best) + 0.04) ** 2) continue;
      tri.setFromAttributeAndIndices(q, idx.getX(t), idx.getX(t + 1), idx.getX(t + 2));
      const d = tri.closestPointToPoint(x, c).distanceToSquared(x);
      if (d > best + 1e-12) continue;
      tri.getBarycoord(c, bar);
      m.set(0, 0, 0);
      for (let k = 0; k < 3; k++) m.addScaledVector(v.fromBufferAttribute(to.attributes.normal!, idx.getX(t + k)), bar.getComponent(k));
      const a = THREE.MathUtils.radToDeg(m.normalize().angleTo(n));
      angle = d < best - 1e-12 ? a : Math.min(angle, a);  // on a crease two triangles are equally near: take the matching side
      best = Math.min(best, d);
    }
    mm.push(Math.sqrt(best) * 1000);
    deg.push(angle);
  }
  return { mm, deg };
}

test("lighter figures: about half the triangles, the surface within the tolerance, the shading normals kept", async () => {
  await MeshoptSimplifier.ready;
  for (const name of ["Skater.FIN", "Goalie.SWE"]) {
    let before = 0, after = 0;
    const angles: number[] = [];
    for (const { material, geometry } of parts(name)) {
      const index = Uint32Array.from(geometry.index!.array), position = Float32Array.from(geometry.attributes.position!.array);
      const light = simplifyGeometry(geometry)!;
      assert.ok(light, `${name} ${material}`);
      before += geometry.index!.count / 3;
      after += light.index!.count / 3;
      // the original is untouched (the page's cached GLTF is shared)
      assert.deepEqual(Uint32Array.from(geometry.index!.array), index);
      assert.deepEqual(Float32Array.from(geometry.attributes.position!.array), position);
      assert.deepEqual(Object.keys(light.attributes), Object.keys(geometry.attributes));
      assert.ok(light.index!.array.every((i) => i < light.attributes.position!.count));
      // vertices of the original against the light surface
      const { mm, deg } = deviations(geometry, light, Math.max(1, Math.floor(geometry.attributes.position!.count / 250)));
      assert.ok(Math.max(...mm) <= 3 * TOLERANCE_MM, `${name} ${material}: ${Math.max(...mm)} mm`);
      assert.ok(mm.reduce((a, b) => a + b, 0) / mm.length <= TOLERANCE_MM / 2, `${name} ${material}: mean`);
      angles.push(...deg);
    }
    // the resculpted goalie is detailed all over, so it keeps 62 % (the skater 55 %)
    assert.ok(after <= 0.65 * before, `${name}: ${before} -> ${after}`);
    // normals that turn show as dark streaks and wrong highlights in a close-up (seen when their weight was far too small)
    angles.sort((a, b) => a - b);
    assert.ok(angles[Math.floor(0.95 * angles.length)]! <= 3 && angles.at(-1)! <= 15, `${name}: normals ${angles[Math.floor(0.95 * angles.length)]} / ${angles.at(-1)} deg`);
  }
});

test("lighter figures: only figure parts are replaced, and figures that share a mesh still do", async () => {
  await MeshoptSimplifier.ready;
  const [part] = parts("Skater.FIN");
  const root = new THREE.Group();
  const mesh = (material: string, geometry: THREE.BufferGeometry) => new THREE.Mesh(geometry, Object.assign(new THREE.MeshStandardMaterial(), { name: material }));
  const a = mesh("fig_blue", part!.geometry), b = mesh("fig_blue", part!.geometry), ice = mesh("ice_printed", part!.geometry);
  root.add(a, b, ice);
  const s = simplifyFigures(root);
  assert.equal(s.meshes, 2);
  assert.equal(a.geometry, b.geometry);
  assert.notEqual(a.geometry, part!.geometry);
  assert.equal(ice.geometry, part!.geometry);
});
