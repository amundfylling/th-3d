// Timeline of a move preview (docs/move-previews.md): which source times are drawn, and for how many output frames each
// picture stays. Pure, so the clip and the tests read the same thing.

export const PREVIEW_FPS = 30;
export interface PreviewFrame { t: number; view: string; mode: string; step: number | null }

export interface PreviewTiming {
  /** first figure motion, last interesting moment (the puck in the net), both source seconds */
  start: number;
  end: number;
  /** contact times the slow motion pauses at, in order */
  steps: number[];
  /** slow motion factor: 7 = one seventh of real speed */
  slow: number;
  replayView: string;
  /** view of the real-speed pass; the picture's own half-rink view when left out */
  realView?: string;
}
export const HOLD = { start: 0.7, realEnd: 0.6, slowStart: 0.5, contact: 0.9, slowEnd: 1.4 } as const;

export interface PreviewTimeline { frames: PreviewFrame[]; repeats: number[]; seconds: number }

export function previewTimeline(p: PreviewTiming): PreviewTimeline {
  const frames: PreviewFrame[] = [], repeats: number[] = [];
  const add = (f: PreviewFrame, seconds: number): void => { frames.push(f); repeats.push(Math.max(1, Math.round(seconds * PREVIEW_FPS))); };
  // real speed, in the picture's view
  const n = Math.max(1, Math.round((p.end - p.start) * PREVIEW_FPS));
  for (let k = 0; k <= n; k++) add({ t: Math.min(p.end, p.start + k / PREVIEW_FPS), view: p.realView ?? "picture", mode: "Real speed", step: null }, k === 0 ? HOLD.start : k === n ? HOLD.realEnd : 0);
  // slow motion from nearer, pausing exactly at every contact
  const mode = `Slow motion 1/${p.slow}`, dt = 1 / (PREVIEW_FPS * p.slow);
  let from = p.start, step: number | null = null;
  [...p.steps, p.end].forEach((to, i) => {
    const m = Math.max(1, Math.round((to - from) / dt));
    for (let k = i === 0 ? 0 : 1; k < m; k++) add({ t: from + ((to - from) * k) / m, view: p.replayView, mode, step }, i === 0 && k === 0 ? HOLD.slowStart : 0);
    if (i < p.steps.length) step = i;
    add({ t: to, view: p.replayView, mode, step }, i < p.steps.length ? HOLD.contact : HOLD.slowEnd);
    from = to;
  });
  return { frames, repeats, seconds: repeats.reduce((a, b) => a + b, 0) / PREVIEW_FPS };
}

interface TraceTimes { time_base: { window_s: [number, number] }; events: { id: string; t_estimate: number }[]; figures: Record<string, { arc_keyframes?: { t: number; arc_mm: number }[]; theta_keyframes?: { t: number; theta_deg: number }[] }> }

/** First moment any figure moves (the last keyframe before a value changes). */
export function motionStart(trace: TraceTimes): number {
  let t = Infinity;
  const scan = (keys: { t: number; v: number }[]): void => {
    for (let i = 1; i < keys.length; i++) if (Math.abs(keys[i]!.v - keys[0]!.v) > 1e-3) { t = Math.min(t, keys[i - 1]!.t); return; }
  };
  for (const f of Object.values(trace.figures)) {
    if (!f.arc_keyframes) continue; // `others`: a note, not a figure
    scan(f.arc_keyframes.map((k) => ({ t: k.t, v: k.arc_mm })));
    scan((f.theta_keyframes ?? []).map((k) => ({ t: k.t, v: k.theta_deg })));
  }
  return Number.isFinite(t) ? t : trace.time_base.window_s[0];
}

export const eventTime = (trace: TraceTimes, id: string): number => {
  const e = trace.events.find((x) => x.id === id);
  if (!e) throw new Error(`no event ${id} in the trace`);
  return e.t_estimate;
};
