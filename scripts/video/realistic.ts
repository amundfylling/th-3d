// The realistic look (--look realistic, docs/realistic-render.md): the scene layer of an analysis video drawn by Blender's
// path tracer instead of WebGL. Same traces, same camera, same scene cache and same caption composite; only the picture of a
// scene state differs. A state here is the whole exposure of a frame (open, middle, close), because moving parts are blurred.
//
// Every picture goes into the cache as soon as it is drawn and checked, so a stopped render continues where it was.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import type { ExposurePose } from "../../src/model/shutter.ts";
import { sha } from "./targets.ts";

const DIR = "assets/realistic";
export const SCENE_SOURCE = "assets/scene/full_static_appearance.blend";
/** Everything that shapes a realistic picture, besides Blender itself, the size and the sample count. */
export const REALISTIC_FILES = [`${DIR}/build_scene.py`, `${DIR}/render_states.py`, `${DIR}/look.json`, "src/model/shutter.ts", "src/model/coordinates.ts", "data/geometry.json", SCENE_SOURCE];

export interface Look {
  camera: { shutter_frames: number };
  light: { hdri: string };
  samples: { final: number; draft: number; noise_threshold: number };
}
export const readLook = (): Look => JSON.parse(readFileSync(`${DIR}/look.json`, "utf8")) as Look;

/** The Blender executable: --blender, $BLENDER, the Mac application, or `blender` on the path. */
export function findBlender(given: string | null): { path: string; version: string } {
  const tried = [given, process.env.BLENDER, "/Applications/Blender.app/Contents/MacOS/Blender", "blender"].filter((p): p is string => !!p);
  for (const p of given ? [given] : tried) {
    const r = spawnSync(p, ["--version"], { encoding: "utf8" });
    const v = /^Blender (\S+)/m.exec(r.stdout ?? "")?.[1];
    if (v) return { path: p, version: v };
  }
  throw new Error(`--look realistic needs Blender (tried ${tried.join(", ")}); install it from blender.org or pass --blender <path>`);
}

export interface RealisticInputs {
  look: "realistic";
  files: Record<string, string>;
  blender: string;
  width: number;
  height: number;
  samples: number;
  image_format: "png";
}
export function realisticInputs(o: { blenderVersion: string; width: number; height: number; samples: number }): RealisticInputs {
  const inFolder = (d: string): string[] => (existsSync(d) ? readdirSync(d).filter((f) => /\.(png|jpg|hdr|exr)$/.test(f)).sort().map((f) => `${d}/${f}`) : []);
  const files = [...REALISTIC_FILES, readLook().light.hdri, ...inFolder(`${DIR}/textures`), ...inFolder("assets/figures/textures")];
  return { look: "realistic", files: Object.fromEntries(files.map((f) => [f, sha(f)])), blender: o.blenderVersion, width: o.width, height: o.height, samples: o.samples, image_format: "png" };
}

export interface StateJob {
  key: string;
  out: string;
  poses: [ExposurePose, ExposurePose, ExposurePose];
}
export interface StateReport {
  key: string;
  readback_max_diff: number;
  camera_max_diff_mm: number;
  moving: string[];
  seconds: number;
}

const BLENDER_FLAGS = ["-b", "--disable-autoexec", "--factory-startup", "--python-exit-code", "3"];

/** The scene file of a cache namespace, built once from the committed scene. */
function buildScene(blender: string, file: string): void {
  if (existsSync(file)) return;
  const r = spawnSync(blender, [...BLENDER_FLAGS, "-P", `${DIR}/build_scene.py`, "--", file], { encoding: "utf8", maxBuffer: 1 << 26 });
  if (r.status !== 0 || !existsSync(file)) throw new Error(`build_scene.py failed:\n${`${r.stdout ?? ""}${r.stderr ?? ""}`.split("\n").slice(-25).join("\n")}`);
}

/** Draws the states one after another; `onState` gets each picture as soon as it is written. Returns the device used. */
export async function renderStates(o: { blender: string; dir: string; width: number; height: number; samples: number; states: StateJob[]; onState: (r: StateReport) => void }): Promise<string> {
  const look = readLook();
  mkdirSync(o.dir, { recursive: true });
  const scene = path.join(o.dir, "scene.blend");
  buildScene(o.blender, scene);
  const job = path.join(o.dir, `job-${process.pid}.json`);
  writeFileSync(job, JSON.stringify({ width: o.width, height: o.height, samples: o.samples, noise_threshold: look.samples.noise_threshold, shutter_frames: look.camera.shutter_frames, look, states: o.states.map((s) => ({ ...s, out: path.resolve(s.out) })) }));
  const args = [...BLENDER_FLAGS, scene, "-P", `${DIR}/render_states.py`, "--", job];
  // a long render must not be stopped by the Mac going to sleep on its own
  const [cmd, full] = process.platform === "darwin" ? ["caffeinate", ["-i", o.blender, ...args]] : [o.blender, args];
  const child = spawn(cmd, full, { stdio: ["ignore", "pipe", "pipe"] });
  const stop = () => child.kill("SIGTERM");
  process.once("exit", stop);
  let device = "unknown", rest = "", done = 0, failure: unknown = null;
  const tail: string[] = [];
  const line = (l: string): void => {
    tail.push(l);
    if (tail.length > 30) tail.shift();
    if (l.startsWith("[device] ")) {
      const d = JSON.parse(l.slice(9)) as { device: string; names: string[]; blender: string };
      device = `Blender ${d.blender} Cycles on ${d.device === "GPU" ? d.names.join(", ") : "the CPU"}`;
      console.error(`[video] ${device}; ${o.states.length} pictures at ${o.width}x${o.height}, ${o.samples} samples`);
    } else if (l.startsWith("[state] ")) {
      const r = JSON.parse(l.slice(8)) as StateReport;
      o.onState(r);
      done++;
      if (done % 10 === 0 || done === o.states.length) console.error(`[video] realistic pictures ${done}/${o.states.length} (last one ${r.seconds} s)`);
    }
  };
  child.stdout.on("data", (b: Buffer) => {
    const parts = (rest + b.toString("utf8")).split("\n");
    rest = parts.pop()!;
    try {
      parts.forEach(line);
    } catch (e) {
      failure ??= e;
      stop();
    }
  });
  child.stderr.on("data", (b: Buffer) => { tail.push(...b.toString("utf8").split("\n").filter(Boolean)); tail.splice(0, Math.max(0, tail.length - 30)); });
  const code = await new Promise<number | null>((ok, bad) => { child.on("error", bad); child.on("close", ok); });
  process.off("exit", stop);
  if (failure) throw failure;
  if (code !== 0 || done !== o.states.length) throw new Error(`Blender stopped (code ${code}) after ${done} of ${o.states.length} pictures:\n${tail.join("\n")}`);
  return device;
}
