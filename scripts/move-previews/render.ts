// Low-resolution preview clips of moves (docs/move-previews.md): a real-speed pass and a slow-motion replay of each saved
// trace, for feedback on many moves at once. What to show is data/move-previews/previews.json.
//
//   npm run previews:moves                      every clip -> out/move-previews/<move>.mp4 (+ a poster .jpg)
//   npm run previews:moves -- pn-nacka          some clips
//   npm run previews:moves -- --stills [ids]    only the pause at each contact and the end, as pictures (a quick look)
//   npm run previews:moves -- --gl swangle      another renderer (default: llvmpipe where installed, `npm run video:setup`)
//
// Every picture is drawn once; a pause repeats the picture when the clip is encoded. Two browsers work side by side.
import { bundle } from "@remotion/bundler";
import { openBrowser, renderFrames, selectComposition } from "@remotion/renderer";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import type { MovePreviewProps, PreviewView } from "../../remotion/MovePreview.tsx";
import { eventTime, motionStart, PREVIEW_FPS, previewTimeline } from "../../remotion/move-preview-timeline.ts";
import { llvmpipeSetup, resolveRenderEnv } from "../video/render-env.ts";

interface Clip { move: string; real?: string; replay: string; slow: number; steps: { event: string; label: string }[] }
const SPEC = JSON.parse(readFileSync("data/move-previews/previews.json", "utf8")) as { views: Record<string, PreviewView>; clips: Clip[] };
const args = process.argv.slice(2);
const flag = (name: string): string | null => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1] ?? null; };
const gl = flag("--gl") ?? process.env.REMOTION_GL ?? ("missing" in llvmpipeSetup() ? "swangle" : "llvmpipe");
const stills = args.includes("--stills");
const only = args.filter((a) => !a.startsWith("--"));
const clips = SPEC.clips.filter((c) => only.length === 0 || only.includes(c.move));
if (clips.length === 0) throw new Error(`no clip in data/move-previews/previews.json matches ${only.join(", ")}`);

const OUT = "out/move-previews";
mkdirSync(OUT, { recursive: true });
const T0 = Date.now(), secs = (): string => ((Date.now() - T0) / 1000).toFixed(1);
const env = await resolveRenderEnv({ gl, fullChromium: true });
const launch = { browserExecutable: env.browserExecutable, chromiumOptions: env.chromiumOptions, chromeMode: env.chromeMode };
const serveUrl = await bundle({ entryPoint: path.resolve("remotion/index.ts") });
console.log(`[previews] ${clips.length} clips, --gl=${env.gl}, bundle ready at ${secs()} s`);

function plan(c: Clip) {
  const trace = JSON.parse(readFileSync(`data/traces/${c.move}.trace.json`, "utf8"));
  const checks = JSON.parse(readFileSync(`shots/${c.move}/checks.json`, "utf8")) as { trace_id: string; passed: boolean };
  const steps = c.steps.map((s) => ({ t: eventTime(trace, s.event), label: s.label }));
  const net = eventTime(trace, "goal_net");
  const start = Math.max(trace.time_base.window_s[0], motionStart(trace) - 0.03), end = Math.min(trace.time_base.window_s[1], net + 0.05);
  const line = previewTimeline({ start, end, steps: steps.map((s) => s.t), slow: c.slow, replayView: c.replay, ...(c.real ? { realView: c.real } : {}) });
  if (stills) {
    const keep = line.frames.map((f, i) => ({ f, i })).filter(({ i }) => line.repeats[i]! > 1);
    line.frames = keep.map((k) => k.f);
    line.repeats = keep.map(() => 1);
  }
  const props: MovePreviewProps = { trace, checks: { trace_id: checks.trace_id, passed: checks.passed }, steps, path: [steps[0]!.t, end], views: SPEC.views, frames: line.frames };
  return { line, props };
}

async function renderClip(c: Clip, browser: Awaited<ReturnType<typeof openBrowser>>): Promise<void> {
  const { line, props } = plan(c);
  const inputProps = { ...props, lightFigures: true };
  const base = { serveUrl, ...launch, puppeteerInstance: browser, timeoutInMilliseconds: 120000 };
  const dir = path.join(OUT, c.move);
  rmSync(dir, { recursive: true, force: true });
  const comp = await selectComposition({ ...base, id: "move-preview", inputProps });
  let gate = false;
  await renderFrames({ ...base, composition: comp, inputProps, imageFormat: "jpeg", jpegQuality: 92, concurrency: 1, outputDir: dir, muted: true, logLevel: "error", onStart: () => undefined, onFrameUpdate: () => undefined,
    onBrowserLog: (l) => { if (l.text.includes("[preview-check] PASS")) gate = true; else if (/error/i.test(l.text)) console.log(l.text.slice(0, 300)); } });
  if (!gate) throw new Error(`${c.move}: the page never reported its gate`);
  const files = readdirSync(dir).filter((f) => f.endsWith(".jpeg")).sort();
  if (files.length !== line.frames.length) throw new Error(`${c.move}: ${files.length} pictures, ${line.frames.length} expected`);
  if (stills) { console.log(`[previews] ${c.move}: ${files.length} stills in ${dir} (${secs()} s)`); return; }
  // one line per output frame: a pause repeats its picture
  const list = path.join(dir, "frames.txt");
  writeFileSync(list, files.flatMap((f, i) => Array.from({ length: line.repeats[i]! }, () => `file '${f}'\nduration ${1 / PREVIEW_FPS}`)).join("\n") + "\n");
  const mp4 = path.join(OUT, `${c.move}.mp4`);
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list, "-vf", `fps=${PREVIEW_FPS},format=yuv420p`, "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-movflags", "+faststart", mp4]);
  // poster: the last contact of the slow motion, all numbers showing
  const at = line.frames.findLastIndex((f, i) => line.repeats[i]! > 1 && i < line.frames.length - 1);
  execFileSync("cp", [path.join(dir, files[at]!), path.join(OUT, `${c.move}.jpg`)]);
  rmSync(dir, { recursive: true, force: true });
  console.log(`[previews] ${mp4}: ${line.seconds.toFixed(1)} s, ${line.frames.length} pictures drawn (${secs()} s)`);
}

const queue = [...clips];
const failures: string[] = [];
await Promise.all(Array.from({ length: Math.min(2, queue.length) }, async () => {
  const browser = await openBrowser("chrome", launch);
  try {
    for (let c = queue.shift(); c; c = queue.shift()) {
      const id = c.move;
      await renderClip(c, browser).catch((e: unknown) => { failures.push(id); console.error(`[previews] ${id} FAILED: ${e instanceof Error ? e.stack : String(e)}`); });
    }
  } finally {
    await browser.close({ silent: true });
  }
}));
if (failures.length) throw new Error(`failed: ${failures.join(", ")}`);
