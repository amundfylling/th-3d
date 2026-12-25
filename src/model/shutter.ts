// What a camera with an open shutter sees around one presentation frame: the scene at the opening, the middle and the
// closing of the exposure. Pure, like every other evaluator: only the trace, the timeline and the camera track are read.
// The exposure never reaches into another segment (a freeze stays sharp, a cut stays a cut).
import { cameraAt, type CameraView } from "./camera-track.ts";
import type { Analysis } from "./analysis.ts";
import type { ShotFrameState } from "./shot-pose.ts";
import { sourceAtFrame } from "./presentation.ts";

export interface ExposurePose {
  figures: Record<string, number[]>;
  puck: number[];
  camera: CameraView;
}

/** Source time and camera `d` presentation frames away from frame f, held inside the segment of f. */
export function nearFrame(a: Analysis, frame: number, d: number): { t: number; camera: CameraView } {
  const { t, segment: s } = sourceAtFrame(a.timeline, frame);
  const fps = a.timeline.outFps;
  // the last frame of a segment ends where the next one begins: s.f1 is not part of it
  const at = Math.min(Math.max(frame + d, s.f0), Math.max(s.f0, s.f1));
  const source = s.kind === "hold" || d === 0 ? t : a.timeline.windowStartS + (s.u0 + (at - s.f0) * s.rate) / a.timeline.fps;
  const time = (frame + d) / fps;
  // two camera keys at one time are a cut: an exposure that would span it keeps the frame's own camera
  const span = Math.abs(d) / fps + 1e-9;
  const cut = a.cameraKeys.some((k, i) => i > 0 && k.t - a.cameraKeys[i - 1]!.t < 1e-6 && k.view !== a.cameraKeys[i - 1]!.view && Math.abs(k.t - frame / fps) <= span);
  const { positionMm, targetMm, fovDeg } = cameraAt(a.spec.views, a.cameraKeys, cut ? frame / fps : Math.max(0, time));
  return { t: source, camera: { positionMm: [...positionMm], targetMm: [...targetMm], fovDeg } };
}

/** The three moments of an exposure `shutter` frames long, centred on the frame. */
export function exposure(a: Analysis, stateAt: (t: number, frame: number) => ShotFrameState, frame: number, shutter: number): [ExposurePose, ExposurePose, ExposurePose] {
  const pose = (d: number): ExposurePose => {
    const n = nearFrame(a, frame, d);
    const s = stateAt(n.t, frame);
    const figures: Record<string, number[]> = {};
    for (const pid of Object.keys(s.figures).sort()) figures[pid] = [...s.figures[pid]!.matrix];
    return { figures, puck: [...s.puckMm], camera: n.camera };
  };
  return [pose(-shutter / 2), pose(0), pose(shutter / 2)];
}
