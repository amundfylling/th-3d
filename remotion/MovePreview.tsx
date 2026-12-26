// Low-resolution preview clip of one move (docs/move-previews.md): the saved trace at real speed in the puck.no picture's
// view, then in slow motion from nearer, with the puck's path in green and a number at every named contact. Made for
// feedback on many moves at once, so it draws only what the script asks for: frame i shows `frames[i]` (source time, view,
// caption), and scripts/move-previews/render.ts repeats the pictures of a pause instead of drawing them again.
// Presentation only: the trace comes in as an input prop, is evaluated by the pure pose code, and must have passed its checks.
import { ThreeCanvas } from "@remotion/three";
import { useLayoutEffect, useMemo, useState } from "react";
import { AbsoluteFill, cancelRender, staticFile, useCurrentFrame, useDelayRender, useVideoConfig } from "remotion";
import * as THREE from "three";
import geometry from "../data/geometry.json" with { type: "json" };
import type { Vec3 } from "../src/model/pose.ts";
import { checkTraceCompatibility, shotTimeEvaluator, type AssetManifest } from "../src/model/shot-pose.ts";
import type { ShotTrace } from "../src/model/trace.ts";
import manifest from "./asset-manifest.json" with { type: "json" };
import { toThree } from "./cameras.ts";
import type { PreviewFrame } from "./move-preview-timeline.ts";
import { ShotScene } from "./ShotScene.tsx";

export const PREVIEW_WIDTH = 720;
export const PREVIEW_PICTURE_HEIGHT = 504;
const BAR = 56;
export const PREVIEW_HEIGHT = PREVIEW_PICTURE_HEIGHT + BAR;

/** A camera looking up the rink, tilted from straight overhead, that shows the ice rectangle x, y (world mm). */
export interface PreviewView { x: [number, number]; y: [number, number]; tiltDeg: number; distanceMm: number }
export type MovePreviewProps = {
  trace: (ShotTrace & { asset_refs: Record<string, unknown> }) | null;
  checks: { trace_id: string; passed: boolean } | null;
  steps: { t: number; label: string }[];
  /** the green line starts here (the first contact) and ends here (in the net, the end of the clip) */
  path: [number, number];
  views: Record<string, PreviewView>;
  frames: PreviewFrame[];
};
export const EMPTY_PREVIEW: MovePreviewProps = { trace: null, checks: null, steps: [], path: [0, 0], views: {}, frames: [] };
export const previewMetadata = ({ props }: { props: MovePreviewProps }) => ({ durationInFrames: Math.max(1, props.frames.length) });

function assertRenderable(p: MovePreviewProps): string[] {
  if (!p.trace || !p.checks) throw new Error("move-preview needs a trace and its checks (scripts/move-previews/render.ts)");
  const compared = checkTraceCompatibility(p.trace, geometry.geometry_version, manifest as AssetManifest);
  if (p.trace.status !== "accepted" && p.trace.status !== "proposed") throw new Error(`trace ${p.trace.trace_id} is ${p.trace.status}`);
  if (p.checks.trace_id !== p.trace.trace_id || !p.checks.passed) throw new Error(`the checks (${p.checks.trace_id}, passed ${p.checks.passed}) do not clear ${p.trace.trace_id}`);
  return [...compared, "contact_checks"];
}

function makeCamera(v: PreviewView): THREE.PerspectiveCamera {
  const a = (v.tiltDeg * Math.PI) / 180, target: Vec3 = [(v.x[0] + v.x[1]) / 2, (v.y[0] + v.y[1]) / 2, 0];
  const cam = new THREE.PerspectiveCamera(30, PREVIEW_WIDTH / PREVIEW_PICTURE_HEIGHT, 0.004, 10);
  cam.position.set(...toThree([target[0] - v.distanceMm * Math.sin(a), target[1], v.distanceMm * Math.cos(a)]));
  cam.up.copy(new THREE.Vector3(...toThree([1, 0, 0])).sub(new THREE.Vector3(...toThree([0, 0, 0]))).normalize());
  cam.lookAt(...toThree(target));
  cam.updateMatrixWorld(true);
  // the smallest field of view that holds the four corners
  let tan = 0;
  for (const x of v.x) for (const y of v.y) {
    const c = new THREE.Vector3(...toThree([x, y, 0])).applyMatrix4(cam.matrixWorldInverse);
    tan = Math.max(tan, Math.abs(c.y / c.z), Math.abs(c.x / c.z) / cam.aspect);
  }
  cam.fov = (2 * Math.atan(tan) * 180) / Math.PI;
  cam.updateProjectionMatrix();
  return cam;
}

const GREEN = "#16be34", NAVY = "#0e2a57";

function useFont(): void {
  const { delayRender, continueRender } = useDelayRender();
  const [handle] = useState(() => delayRender("font"));
  useLayoutEffect(() => {
    new FontFace("Barlow Condensed", `url(${staticFile("fonts/BarlowCondensed-ExtraBold.ttf")})`, { weight: "800" }).load()
      .then((f) => { document.fonts.add(f); continueRender(handle); })
      .catch((e: unknown) => cancelRender(e instanceof Error ? e : new Error(String(e))));
  }, [continueRender, handle]);
}

export const MovePreview: React.FC<MovePreviewProps> = (props) => {
  const { width } = useVideoConfig();
  const index = useCurrentFrame();
  useFont();
  useMemo(() => console.log(`[preview-check] PASS ${assertRenderable(props).join(", ")}`), [props]);
  const evalAt = useMemo(() => shotTimeEvaluator(props.trace!, geometry as Parameters<typeof shotTimeEvaluator>[1]), [props.trace]);
  const frame = props.frames[index]!;
  const state = useMemo(() => evalAt(frame.t, index), [evalAt, frame.t, index]);
  const cam = useMemo(() => makeCamera(props.views[frame.view]!), [props.views, frame.view]);
  const px = (p: Vec3): [number, number] => {
    const v = new THREE.Vector3(...toThree(p)).project(cam);
    return [((v.x + 1) / 2) * width, ((1 - v.y) / 2) * PREVIEW_PICTURE_HEIGHT];
  };
  const puckAt = (t: number): Vec3 => { const p = evalAt(t, 0).puckMm; return [p[0], p[1], 3]; };

  // the puck's path so far, one point every 4 ms
  const [p0, p1] = props.path, end = Math.min(frame.t, p1);
  const trail: [number, number][] = [];
  if (end > p0) {
    const n = Math.max(1, Math.ceil((end - p0) / 0.004));
    for (let k = 0; k <= n; k++) trail.push(px(puckAt(p0 + ((end - p0) * k) / n)));
  }
  // numbers near the place of each contact, in the direction with the most room: clear of the figures, the path and the
  // numbers before it (the figures at the contact and at the end of the clip, so a number never moves)
  const r = 12, OFFSET = 46;
  const badges = useMemo(() => {
    const out: { k: number; t: number; at: [number, number]; label: [number, number] }[] = [];
    const path: [number, number][] = Array.from({ length: 81 }, (_, k) => px(puckAt(p0 + ((p1 - p0) * k) / 80)));
    const bodies = (t: number) => Object.values(evalAt(t, 0).figures).flatMap((f) => [0, 25, 50].map((z) => px([f.pivotMm[0], f.pivotMm[1], z])));
    props.steps.forEach((s, i) => {
      const at = px(puckAt(s.t)), figures = [...bodies(s.t), ...bodies(p1)];
      let best: [number, number] = at, room = -Infinity;
      for (let d = 0; d < 24; d++) {
        const a = (d * Math.PI) / 12, c: [number, number] = [at[0] + OFFSET * Math.cos(a), at[1] + OFFSET * Math.sin(a)];
        const near = (ps: [number, number][]): number => Math.min(...ps.map((q) => Math.hypot(q[0] - c[0], q[1] - c[1])), 1e3);
        const free = Math.min(near(figures), 1.6 * near(path), near(out.map((b) => b.label)), c[0] - r, width - r - c[0], c[1] - r, PREVIEW_PICTURE_HEIGHT - r - c[1]);
        if (free > room) { room = free; best = c; }
      }
      out.push({ k: i + 1, t: s.t, at, label: best });
    });
    return out;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [props.steps, evalAt, cam]);
  const active = frame.step === null ? null : props.steps[frame.step]!;
  return (
    <AbsoluteFill style={{ backgroundColor: NAVY }}>
      <div style={{ position: "absolute", left: 0, top: BAR, width, height: PREVIEW_PICTURE_HEIGHT }}>
        <ThreeCanvas key={frame.view} width={width} height={PREVIEW_PICTURE_HEIGHT} camera={Object.assign(cam, { manual: true })} linear={false} flat={false} gl={{ antialias: true, preserveDrawingBuffer: true }}>
          <ShotScene state={state} logTag="move-preview" />
        </ThreeCanvas>
        <svg width={width} height={PREVIEW_PICTURE_HEIGHT} style={{ position: "absolute", left: 0, top: 0 }}>
          {trail.length > 1 ? <polyline points={trail.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")} fill="none" stroke={GREEN} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" /> : null}
          {badges.map((b) => (frame.t >= b.t - 1e-9 ? (
            <g key={b.k}>
              <line x1={b.at[0]} y1={b.at[1]} x2={b.label[0]} y2={b.label[1]} stroke="#ffffff" strokeWidth={2} />
              <circle cx={b.label[0]} cy={b.label[1]} r={r + 2} fill="#ffffff" />
              <circle cx={b.label[0]} cy={b.label[1]} r={r} fill={NAVY} />
              <text x={b.label[0]} y={b.label[1] + 6} textAnchor="middle" fontFamily="Barlow Condensed" fontWeight={800} fontSize={17} fill="#ffffff">{b.k}</text>
            </g>
          ) : null))}
        </svg>
      </div>
      {/* on top, because a video player draws its controls over the bottom */}
      <div style={{ position: "absolute", left: 0, top: 0, width, height: BAR, display: "flex", alignItems: "center", gap: 16, padding: "0 16px", boxSizing: "border-box", fontFamily: "Barlow Condensed", fontWeight: 800, color: "#ffffff" }}>
        <span style={{ fontSize: 20, background: frame.mode.startsWith("Slow") ? "#c8102e" : "#2b4a80", borderRadius: 4, padding: "2px 10px", whiteSpace: "nowrap" }}>{frame.mode}</span>
        <span style={{ fontSize: 26, lineHeight: 1, whiteSpace: "nowrap" }}>{active ? `${frame.step! + 1}  ${active.label}` : ""}</span>
      </div>
    </AbsoluteFill>
  );
};
