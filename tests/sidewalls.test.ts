// The puck at the sidewalls (CLAUDE.md "Sidewalls", the user's rule of 2026-12-24): shot at the wall it bounces, sent along
// it the wall guides it, also behind the goal from wing to wing. This test needs no Python packages: it reads the report of
// scripts/sidewall-check.py and refuses one made from other code or geometry than today's. tests/traces/test_walls.py runs
// the cases themselves (through tests/trace-verify.test.ts, where Python has numpy and shapely).
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";

interface Case { kind: string; passed: boolean; bounced?: boolean; bounces?: number; end?: string; from?: string; to?: string; behind_goal?: boolean; arrives?: boolean }
const report = JSON.parse(readFileSync("validation/sidewalls.json", "utf8")) as { passed: boolean; inputs_sha256: Record<string, string>; cases: Case[] };

test("sidewalls: the report is made from today's engine and geometry", () => {
  for (const [p, h] of Object.entries(report.inputs_sha256)) {
    assert.equal(createHash("sha256").update(readFileSync(p)).digest("hex"), h, `${p} changed: run npm run check:sidewalls and look at validation/sidewalls.png`);
  }
  for (const p of ["data/geometry.json", "scripts/shotlib/puck.py", "scripts/shotlib/world.py", "scripts/shotlib/build.py"]) assert.ok(report.inputs_sha256[p], p);
});

test("sidewalls: a puck shot at the wall bounces, a puck sent along it is guided", () => {
  const at = report.cases.filter((c) => c.kind === "shot_at_wall"), along = report.cases.filter((c) => c.kind === "shot_along_wall");
  assert.ok(at.length >= 18 && along.length >= 12);
  for (const c of at) assert.ok(c.passed && c.bounced, JSON.stringify(c));
  for (const c of along) assert.ok(c.passed && !c.bounced, JSON.stringify(c));
});

test("sidewalls: a wing-to-wing pass follows the wall behind the goal, both directions, both ends", () => {
  const passes = report.cases.filter((c) => c.kind === "wing_to_wing");
  assert.deepEqual([...new Set(passes.map((c) => `${c.end} ${c.from} to ${c.to}`))].sort(), ["E +y to -y", "E -y to +y", "W +y to -y", "W -y to +y"]);
  for (const c of passes) assert.ok(c.passed && c.arrives && c.behind_goal && c.bounces === 0, JSON.stringify(c));
  assert.ok(report.passed);
});
