// The realistic look (docs/realistic-render.md): the exposure of a frame and the identity of a realistic picture. Pure checks,
// no Blender; what Blender really drew is compared with the pure pose for every picture while rendering (scripts/video.ts).
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { analysisFrame, resolveAnalysis, type AnalysisSpec } from "../src/model/analysis.ts";
import { shotTimeEvaluator } from "../src/model/shot-pose.ts";
import { exposure, nearFrame } from "../src/model/shutter.ts";
import { namespaceId, sceneState, stateKey } from "../scripts/video/scene-cache.ts";
import { readLook, REALISTIC_FILES, realisticInputs } from "../scripts/video/realistic.ts";

const json = (p: string) => JSON.parse(readFileSync(p, "utf8"));
const TRACE = json("data/traces/hjerpefinte.trace.json");
const A = resolveAnalysis(json("data/presentations/hjerpefinte.analysis.json") as AnalysisSpec, TRACE);
const at = shotTimeEvaluator(TRACE, json("data/geometry.json"));
const frames = Array.from({ length: A.durationInFrames }, (_, f) => f);

test("realistic look: the middle of every exposure is exactly the frame's own state", () => {
  for (const f of frames) {
    const af = analysisFrame(A, f);
    assert.deepEqual(exposure(A, at, f, 0.5)[1], sceneState(at(af.t, f), af.camera), `frame ${f}`);
  }
});

test("realistic look: a freeze is sharp, a moving puck is blurred along its path, and nothing reaches into another segment", () => {
  let blurred = 0;
  for (const f of frames) {
    const seg = analysisFrame(A, f).segment;
    const [open, middle, close] = exposure(A, at, f, 0.5);
    if (seg.kind === "hold") {
      assert.deepEqual(open.puck, close.puck, `frame ${f}: a freeze must not blur the puck`);
      assert.deepEqual(open.figures, close.figures, `frame ${f}: a freeze must not blur the figures`);
    }
    const [a, b] = [nearFrame(A, f, -0.25).t, nearFrame(A, f, 0.25).t];
    const t = analysisFrame(A, f).t;
    // half a frame long, in the speed the segment is played at (a replay is slower, the rewind faster than the game)
    const speed = seg.kind === "hold" ? 0 : Math.abs(seg.rate) * (A.timeline.outFps / A.timeline.fps);
    assert.ok(Math.abs(b - a) <= (0.5 / A.timeline.outFps) * speed + 1e-9, `frame ${f} (${seg.id}, speed ${speed}): exposure of ${b - a} s`);
    assert.ok(Math.min(a, b) <= t + 1e-9 && Math.max(a, b) >= t - 1e-9, `frame ${f}: the frame's time is outside its exposure`);
    if (Math.hypot(open.puck[0]! - close.puck[0]!, open.puck[1]! - close.puck[1]!) > 1) blurred++;
    assert.equal(middle.puck.length, 3);
  }
  assert.ok(blurred > 20, `only ${blurred} frames show the puck in motion`);
});

test("realistic look: size, samples and the exposure are part of a picture's identity", () => {
  for (const f of REALISTIC_FILES.filter((x) => !x.endsWith(".blend"))) assert.ok(existsSync(f), f);
  assert.ok(existsSync(readLook().light.hdri));
  if (!REALISTIC_FILES.every((f) => existsSync(f))) return; // a sparse checkout without the scene file
  const o = { blenderVersion: "5.3.1", width: 1920, height: 1080, samples: 64 };
  const id = namespaceId(realisticInputs(o));
  assert.equal(id, namespaceId(realisticInputs({ ...o })));
  for (const other of [{ samples: 32 }, { width: 960 }, { blenderVersion: "5.3.2" }]) assert.notEqual(id, namespaceId(realisticInputs({ ...o, ...other })));
  const [open, middle, close] = exposure(A, at, 97, 0.5);
  assert.notEqual(stateKey(id, { ...middle, exposure: [open, close] } as never), stateKey(id, middle as never));
});
