// Move previews (docs/move-previews.md): the clip list fits the moves, and the timeline shows every contact exactly.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { eventTime, HOLD, motionStart, PREVIEW_FPS, previewTimeline } from "../remotion/move-preview-timeline.ts";

const json = (p: string) => JSON.parse(readFileSync(p, "utf8"));
const spec = json("data/move-previews/previews.json") as { views: Record<string, unknown>; clips: { move: string; index_id: string; replay: string; slow: number; steps: { event: string; label: string }[]; differs: string[]; changed?: string[] }[] };
const index = new Map((json("data/encyclopedia/index.json").moves as { id: string; name: string }[]).map((m) => [m.id, m.name]));

test("move previews: every clip has a move that passed its checks, a picture's move id, a view and contacts in order", () => {
  assert.equal(new Set(spec.clips.map((c) => c.move)).size, spec.clips.length);
  for (const c of spec.clips) {
    const move = json(`moves/${c.move}/move.json`), trace = json(`data/traces/${c.move}.trace.json`), checks = json(`shots/${c.move}/checks.json`);
    assert.equal(index.get(c.index_id)?.split("/")[0]!.trim(), move.nthf.name, c.move);
    assert.ok(existsSync(move.references[0]), `${c.move}: the puck.no picture`);
    assert.equal(checks.trace_id, trace.trace_id);
    assert.ok(checks.passed, c.move);
    assert.ok(spec.views.picture && spec.views[c.replay], c.move);
    assert.ok(c.differs.length && [...c.differs, ...(c.changed ?? [])].every((d) => d.trim()), `${c.move}: notes for the page`);
    const times = c.steps.map((s) => eventTime(trace, s.event));
    assert.deepEqual(times, [...times].sort((a, b) => a - b), c.move);
    assert.ok(motionStart(trace) < times[0]! && times[times.length - 1]! < eventTime(trace, "goal_entry"), c.move);
  }
});

test("move previews: the slow motion pauses exactly at each contact, and time never runs backwards within a pass", () => {
  const steps = [0.3, 0.55], line = previewTimeline({ start: 0.2, end: 0.8, steps, slow: 7, replayView: "centre" });
  assert.equal(line.frames.length, line.repeats.length);
  const slow = line.frames.map((f, i) => ({ ...f, n: line.repeats[i]! })).filter((f) => f.mode !== "Real speed");
  const held = slow.filter((f) => f.n === Math.round(HOLD.contact * PREVIEW_FPS));
  assert.deepEqual(held.map((f) => f.t), steps);
  assert.deepEqual(held.map((f) => f.step), [0, 1]);
  for (const pass of [slow, line.frames.filter((f) => f.mode === "Real speed")]) {
    assert.equal(pass[0]!.t, 0.2);
    assert.equal(pass[pass.length - 1]!.t, 0.8);
    for (let i = 1; i < pass.length; i++) assert.ok(pass[i]!.t > pass[i - 1]!.t);
  }
  // one picture per output frame while the puck moves: 1/7 of real speed
  const gap = Math.max(...slow.slice(1).map((f, i) => f.t - slow[i]!.t));
  assert.ok(Math.abs(gap - 1 / (7 * PREVIEW_FPS)) < 1e-3);
});
