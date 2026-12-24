# Shot encyclopedia: groundwork for cheap, fast and accurate move videos

Status: PROPOSED (2026-10-10). The user chose the shot encyclopedia as the priority (`docs/vision.md` item 2): "do the
groundwork now so that it will be cheap, fast and super accurate animations in the future". The one new
move (Hjerpefinte) is designed from a one-line NTHF text; the user approved its reading on 2026-10-10, and the trace
stays proposed.

## 1. What was built

| Part | Where | What it gives |
| --- | --- | --- |
| Move engine | `scripts/shotlib/` (`world`, `motion`, `puck`, `build`, `robustness`, `presentation`) | One code path for every designed move: figure motion → puck by the contact rules → every CLAUDE.md check → `shot-trace/1`. Replaces copying a 300-500 line script per move. |
| Move files | `moves/<id>/move.json` | A move is data: figure keyframes and moves, the puck's start, named contacts, expectations, the video story. |
| Build command | `scripts/build-move.py` | Builds in about 7 s on any Python with numpy, shapely and pillow; saves only if every check passes. |
| Contact footprints | `data/figures/contact-footprints.json` (`scripts/shotlib/export_footprints.py`) | The figure geometry the puck can touch, exported once from the molds. No Blender or mesh files needed to build a move; one place to update when the figures are measured. Records the hashes of the mold data, the mesh-building code, the scale and puck files and the generated meshes; the engine and tests refuse a stale file. |
| Robustness check | `scripts/shotlib/robustness.py`, `--robustness`, `--margins` | Reruns the move with each uncertain input changed and reports whether the goal and contact sequence hold; `--margins` finds how far each input can change. A move adds variants for its own assumptions in `moves/<id>/robustness-variants.json`. |
| Meets and controls | `scripts/shotlib/build.py` (`solve_meets`), `scripts/shotlib/control.py` | A figure meets the puck where it really is (solved from a run without it) and can steer a push tick by tick (section 4b). |
| Generated video | `scripts/shotlib/presentation.py`, `--video-spec`; `remotion/EncyclopediaAnalysis.tsx`, `remotion/encyclopedia-registry.ts` | The analysis video (same template as the five hand-made ones) from a short `story` block: timeline, slow-motion rates, camera views, chapters and graphics are derived from the trace. Composition `move-<id>`. |
| Index | `data/encyclopedia/index.json` (`scripts/encyclopedia-index.py`) | All 121 NTHF combinations with their stage (not started, move file, trace, video), a family (keyword heuristic), NM26 goal count and a suggested build order. |
| Tests | `tests/encyclopedia.test.ts` | Every built move is tested automatically: checks, robustness, TypeScript playback equals the engine, video spec, registry. |

Changed shared files (small): `remotion/Root.tsx` (registers the `move-*` compositions), `scripts/analysis-render.ts`
(`move:<id>` renders an encyclopedia video).

## 2. Workflow for a new move

1. **Reading.** Read the NTHF text (`data/combinations/nthf-catalogue.json`, `docs/table-hockey-playbook.md`). For
   anything not obvious, show the user a sketch and get the reading approved before tuning (as IKV:
   `approved_reading`). A move is `accepted` only with an approved reading (enforced by the tests).
2. **Move file.** Copy the closest existing move (`moves/hjerpefinte/move.json` for a single figure). Set the figures'
   start poses, turns and slot moves, the puck's start (`against` a figure part, or `at_mm`), the named contacts and
   `expect` (goal, goal-line window, contact sequence).
3. **Tune.** `scripts/build-move.py <id> --quick --set figures.W-C.theta.turns.0.3=205 ...` prints the goal and the
   contact groups in seconds without writing anything. Hjerpefinte took about 15 such runs.
4. **Build and check.** `scripts/build-move.py <id> --robustness --video-spec`. It saves `data/traces/<id>.trace.json`,
   `shots/<id>/checks.json`, `validation/moves/<id>-sheet.png` (review sheet), the robustness report and the video spec
   only when the contact, slide and expectation checks pass.
5. **Review and render** (docs/video-workflow.md). `npm run video:stills -- move:<id>` (automatic review stills and a
   contact sheet), `npm run video:draft -- move:<id> --segment shot_in,shot_freeze` (low-resolution clip), then
   `npm run video:final -- move:<id>` → `validation/moves/<id>.mp4` and its report. Video text, pauses, slow-motion
   rates, camera offsets and theme live in `moves/<id>/story.json`; after editing it, `python3 scripts/build-move.py <id>
   --presentation` regenerates the presentation only (no simulation; refused if the motion, engine, model or checks are
   stale).
6. **Index and tests.** `python3 scripts/encyclopedia-index.py`, `npm test`.

## 3. Move file format (`move-spec/1`)

```jsonc
{
 "schema": "move-spec/1", "id": "hjerpefinte", "name": "...", "nthf": {"name": "Hjerpefinte", "player": "Centre", "level": 2},
 "trace_id": "trace.hjerpefinte.v2", "status": "proposed", "kind": "designed",
 "source_text": "...", "approved_reading": null, "window_s": [0.0, 0.7],
 "physics": {"restitution_figure": 0.5},                    // optional; defaults in scripts/shotlib/build.py
 "puck": {"start": {"against": "W-C", "local_mm": [-10.0, 26.8]}, "start_phase": "on_the_blade"},
 "figures": {                                               // figures not named stand in the static assembly pose
  "W-C": {"arc":   {"keys": [[t, arc_mm, why]], "moves": [[t0, t1, a0, v0, a1, v1, why]]},   // quintic slot moves
          "theta": {"start": 181.0, "turns": [[t_start, duration, from, to, why]]},          // smootherstep turns
          "follow_tangent_from_s": null},                   // optional: the player turns the figure with the slot
  "E-G": {"static": {"y_mm": 28.0, "theta_deg": 0.0, "why": "..."}}
 },
 "contacts": [{"id": "shot", "figure": "W-C", "group": -1, "min_touches": 5}],   // which touch group is which
 "expect": {"goal": "E", "goal_y_mm": [-28.7, -8.0], "contact_sequence": ["W-C:stick/blade", "goal_net"]},
                                                            // plays off the boards: add "wall_bounces": 1 (how many; default 0)
 "events": [{"id": "turn.onset", "t": 0.1}],
 // the video text lives in moves/<id>/story.json (move-story/1; docs/video-workflow.md), not here
 "limitations": ["..."]
}
```

Timing against the puck (2026-10-11, section 4b): a key time may be `{"meet": "<id>", "offset": s}`, a key arc
`{"meet": "<id>"}` and a move's end speed `{"meet": "<id>", "puck_along_slot": true, "offset": mm/s}`; turns take the same
times and `{"control_end": "<figure>"}` headings. The meets and controls are declared beside the figures:

```jsonc
 "meets": {"rw_shot": {"figure": "W-RW", "local_mm": [-11.5, 42.94], "arc_mm": 90.0, "axis": "x",   // where on the blade
                       "search_s": [{"meet": "lw_push", "offset": 0.4}, 2.3], "guess": {"t": 1.85, "arc_mm": 90.0}}},
 "controls": [{"figure": "W-RW", "type": "aimed_push", "start": {"meet": "rw_shot"}, "face": "back",
               "aim": {"goal": "E", "y_mm": 4.0}, "speed_mm_s": 1100}]
```

Angles are degrees relative to the team's home heading, arcs mm along the slot, times s. Every keyframe carries its
`why`, which the trace keeps as the keyframe source. `triggers` (start a figure's motion when the puck comes near a
point, crosses a line or a contact starts or ends) are implemented but experimental; see section 5.

## 4. Results

**The engine reproduces the hand-built IKV trace exactly** (`moves/invers-kryssar-velodrom/move.json` is the port of
`shots/invers-kryssar-velodrom/inputs.json`): 4,701 puck nodes, every figure keyframe, difference 0.0 mm
(`validation/moves/invers-kryssar-velodrom-equivalence.json`). The saved IKV trace stays the one its own script writes;
the port is only compared with it. That comparison was made with the engine as of commit 9e6c412. Since 2026-10-11
it no longer reproduces: the contact-normal fix (section 4b) changes the v2 port's outcome, and even before the fix a
different numpy/shapely build in a fresh container moved the port's puck by 90 mm, because v2 only scores with exact
inputs. The test now checks the report against the move file and the legacy trace only.

**New move: Hjerpefinte** (centre, level 2; `moves/hjerpefinte/`, trace v2 2026-10-12). The centre stands in its slot
about one puck diameter in front of the E blue line (the user's revision), back to the goal, the puck resting on the
blade to the right of the slot: the Hjerpe stance. The goalie covers the right side (y = −12 mm). Reading a Hjerpe, it
slides to the left post (y = +28 mm) from 0.22 s; at 0.25 s a 60 ms counter-clockwise turn (181 → 205°) with a 20 mm step
pushes the puck from rest straight into the right corner it is leaving (goal line at y = −17.6 mm, 692 mm/s).
- Checks: no overlap; one contact, a push of 39 small touches with a peak impact of 44 mm/s; no unexplained motion change.
- Robust in 18 of 18 variants; the goal-line crossing stays at y = −17.4 to −17.7 mm. Seven of them are the move's own
  (`moves/hjerpefinte/robustness-variants.json`, ported 2026-10-13 from the 2026-10-11 version): the goalie reacting
  0.05 s earlier or up to 0.10 s later, sliding in 0.09 or 0.18 s, starting 6 mm either side.
- Video `validation/moves/hjerpefinte.mp4` (`npm run video:final -- move:hjerpefinte`): set-up (goalie covers
  right), the feint (goalie bites), the shot, goal with the right corner open, replay.
- Reading approved by the user (2026-10-10, `approved_reading`) and revised by the user (2026-10-12, `user_revision`):
  the goalie must cover the side first and open it only as the centre shoots; start further back. The blue line
  position (preview scale), the goalie's covering position and its slide timing are ASSUMED.
- v1 (2026-10-10: front of the slot, goalie already at the left post throughout) is replaced.

**Finding: the IKV v2 trace only works with its exact inputs.** The robustness run
(`validation/moves/invers-kryssar-velodrom-robustness.json`) scores in 1 of 11 variants: the nominal one.
- A change of 0.001 mm in the figure geometry, 0.2 mm in the puck's start, 2% in the figure scale, 25% in the ice
  friction or a restitution of 0.3 or 0.7 each make it miss the goal or break the slide limits.
- Cause: the move is a long open-loop chain (pass, catch, push round the corner, velodrome, first-time shot). Each figure
  moves on a fixed clock, and the frictionless restitution-0.5 push makes many micro-bounces whose pattern changes with
  tiny inputs. Errors grow along the chain until the right wing's shot meets the puck at the wrong time.
- It was found when the first footprint export, rounded to 0.000001 mm, already changed IKV's outcome.
- It is also machine-dependent (found 2026-10-12): on a later cloud container with the same code, data and Python
  packages, both the original `scripts/ikv-trace.py` and the engine port miss the goal (the original stops with "no goal
  or missing board contacts"; the port ends 90 mm from the saved trace). Last-bit floating-point differences between CPUs
  are enough. The saved IKV trace and the equivalence report stay valid for the machine they were made on. Hjerpefinte v2
  was built and checked on the new machine (11 of 11 variants), which is the kind of margin a move needs.
- Reactive timing (the receivers start when the puck arrives, `triggers`) was tried on IKV and did not make it robust
  (0 of 11): the push chaos changes where the puck is, not only when.
- Single-contact moves from rest (Hjerpefinte) are robust. The shovels and Edwall moves sit in between: a carry and a
  pass to a waiting centre.

## 4b. Moves that meet the puck where it really is (2026-10-11, PROPOSED)

The engine no longer only plays figures on a fixed clock. Two tools let a figure react to where the puck actually is;
both run while the trace is built, and the saved trace is still plain keyframes that Remotion plays (rule 7).

- **Meets** (`scripts/shotlib/build.py` `solve_meets`, `motion.py`). A meet names a point on a figure's blade and asks
  when the puck reaches it. The engine runs the puck without that figure (a "ghost" run), finds where the puck crosses
  the figure's slot position (or a fixed slot position, `arc_mm`), and sets the figure's keys from that time, arc and
  the puck's speed along the slot. It repeats until the solved meet stops moving (at most 6 rounds). Every later key
  can be relative to a meet, so the chain re-times itself when the puck is early or late.
- **Controls** (`scripts/shotlib/control.py`, type `aimed_push`). From its start time the figure is steered tick by
  tick (0.5 ms): it reads the puck's position and velocity, and moves and turns so the blade pushes the puck towards
  the aim at the target speed, closing in at most 5-60 mm/s (a push, not a strike). It lets go when the puck is within
  5% of the target velocity, when what is left could only be removed by pushing across or against the aim, or when no
  reachable blade pose would help; then it slows down along the slot and hands the figure back to the move file's
  keys. Keys are committed two ticks ahead and replayed with a plain figure afterwards; the build fails
  (`MeetError`) if the replay differs from the steered run.
- **Engine fix** (`scripts/shotlib/puck.py`): when the puck already touched a figure exactly (zero distance to the
  contact ring), the contact normal fell back to "pivot to puck", which can point far from the real surface normal
  and gave false kicks. It now uses the nearest point of the figure outline. Hjerpefinte rebuilds identically.
- **Tunes** (`scripts/shotlib/build.py` `solve_tunes`, move file `tunes`). A player adapts a motion to the conditions:
  a tune sets one move-file value within a range so that the puck reaches a meet at a set speed (regula falsi, about 5
  builds of the move up to that meet). IKV uses it for the pass: the right wing's turn takes 0.0794 s on the nominal
  ice, quicker on slow ice and slower on fast ice, so the pass always reaches the left wing at 543 mm/s.
- **Margins** (`scripts/build-move.py <id> --margins`, `validation/moves/<id>-margins.json`): each uncertain input is
  changed in steps (puck start x and y 0.01-3 mm, footprint scale 0.25-5%, ice friction 5-50%, restitution ±0.05-0.3)
  both ways. The report gives the largest change for which that step and all smaller ones hold, and how many steps
  hold and how many score at all. The step sizes are ASSUMED.

- **Sidewalls** (2026-12-24, user rule, CLAUDE.md "Sidewalls"; `scripts/shotlib/puck.py`, `world.py`). A puck shot at the
  wall bounces (speed into the wall above 300 mm/s, half of it comes back; both ASSUMED), a puck sent along it is guided.
  - Before, the engine slid the puck along every wall. A guided puck also left the wall: the traced outline turns by up to
    10 deg from point to point, and the contact normal was the direction of a push-out of almost nothing (rounding noise).
    So 11 of 16 wing-to-wing passes between 1.6 and 4 m/s hit the wall above the slide limit.
  - Now the puck runs along `W.WALL`, the traced outline smoothed over 10 mm (ASSUMED), at most 1 mm inside the trace, with the
    wall's own normal. The overlap checks still use the traced outline.
  - A bounce the move does not declare (`expect.wall_bounces`) fails the slide check.
  - `npm run check:sidewalls` runs 46 cases and draws `validation/sidewalls.png`: shots at and along the wall, and
    wing-to-wing passes in both directions at both ends. The guided puck stays within 0.05 mm of the wall.
  - The IKV figures below were measured before this change.

**IKV v3** (`moves/invers-kryssar-velodrom-v3/`; NOT BUILT for the STL skater, see below): the v2
move with its catch, corner push and shot as meets, and the right wing's first-time backhand as an aimed push at the
far side of the goal (it meets the puck at arc 90 mm, 9 mm nearer the boards than v2's shot).
- **Since the STL-skater switch (merged 2026-10-13) the move does not build:** `meet 'lw_push': the puck never reaches
  W-LW's point [17.12, 31.25]`. Its meet points are positions on the parametric blade; the STL blade reaches about 4 mm
  further. The results below are for the parametric skater; their files moved to
  `validation/moves/invers-kryssar-velodrom-v3-parametric-skater/`. Next: redo the meets and tunes for the STL skater.
- Checks on the saved trace (parametric skater): no overlap, slide check passed, no unexplained motion change; it scores in goal E.
- Robust in **10 of 11** variants (v2: 1 of 11; v3 before the pass tune: 7 of 11). Still failing: ice friction +25%:
  the left wing's designed corner push leaves the puck 6 mm off the end board (sideways 57 mm/s), so it meets the far
  corner curve at 501 mm/s (limit 300) and the shot comes too late and too flat. The move file records this
  (`expect.robustness`) and the test checks it both ways.
- **The margin sweep says this is not yet robust beyond the 11 variants**
  (`validation/moves/invers-kryssar-velodrom-v3-margins.json`; steps that score / that also keep the slide limits):
  puck start x 8/12 and 7/12, puck start y 11/12 and 11/12, figure scale 7/10 and 6/10, ice friction 3/8 and 3/8,
  restitution 6/8 and 6/8; in all 35/50 and 33/50 (before the pass tune 43/50 and 34/50). The tune fixes the catch at
  ±25% friction, but small friction changes (+5%, +10%) now miss, and ±50% is outside what the pass can adapt to.
  Most misses are the shot hitting a post (300-770 mm/s) or the puck meeting the far corner curve at 300-450 mm/s; a
  0.01 mm change of the puck's start can still decide between goal and post.

**Hjerpefinte** under the new engine: unchanged trace (only the recorded git commit differs).
Robust in 11 of 11 variants; in the margin sweep every step holds (puck ±3 mm both ways, figure scale ±5%, ice
friction ±50%, restitution ±0.3).

**What still breaks IKV, and the next step.**
- The far-corner exit: after the left wing's push the puck can leave the corner a few mm off the end board with a
  sideways speed of 10-60 mm/s and meets the next curve at 300-650 mm/s instead of sliding into it.
- The shot direction: the right wing's steered push ends within about ±2° of its aim, and the goal is only about 5°
  wide from there, so a post is often hit.
- Tried and dropped (2026-10-11): steering the left wing's catch towards the board (the blade cannot get between the
  puck and the board, and the controller struck the puck at up to 2.3 m/s) and steering its corner push along the
  boards (the push overshot to 1.3-1.65 m/s and the chain broke in 7 of 11 variants).
- Next: a shot that aims at the middle of the goal with a tighter release, and a corner push that ends before the
  corner curve so the board alone turns the puck.

## 5. What makes future moves cheap, fast and accurate

**Cheap and fast (done):** a move is a data file; building, checking and the review sheet take seconds; the video spec
is generated; tests come for free. What still costs time: the reading (the user's approval) and tuning a chain of
contacts by hand, and the render (about 4 s per 1080p frame on this CPU; an analysis video is 15-35 s long).

**Accurate: three steps, in order of value.**
1. **Robustness as a gate (done as a report; make it a requirement).** A move whose outcome depends on 0.001 mm is not
   an explanation of how the move works. Proposal: a move is saved only if it is robust, unless the user accepts it.
2. **Solved receptions instead of clocked ones (started 2026-10-11, section 4b: meets and aimed pushes).** For any contact with a moving puck (catch, first-time shot,
   push after a board run), solve the receiving figure's slot position and heading so its blade meets the puck where
   the move file says (a point on the blade, a give-way speed), as iteration 22 did for the Shovel's foot drag. The
   chain then cannot drift: each contact starts from where the puck really is. This replaces hand-tuned timings, which
   is also the main remaining cost.
3. **Contact model and measurements.** The push model (frictionless, restitution 0.5) is assumed. A sustained push
   should keep the puck against the blade (a low-speed inelastic contact was tried and changes IKV; it needs the user's
   view and a test against the board-pass example clip). The robustness report shows which inputs a move is sensitive
   to; measuring those first is the cheapest accuracy gain:
   - the blade's position and width relative to the pivot (the footprints are AI-modelled at the preview scale);
   - the puck's diameter and thickness;
   - the ice friction (a slow-motion clip of a sliding puck on the user's table, as the spjass fit);
   - the goal mouth and post positions.
   Re-export `data/figures/contact-footprints.json` after any mold change; the engine refuses a stale file.

## 6. The index and what to build next

`data/encyclopedia/index.json`: 121 moves; 3 with a video from the earlier scripts (Spjass, Näcka, IKV), 1 with an
engine video (Hjerpefinte), 117 not started. Suggested order (NM26 goals first, then easy before hard):
Edwallskyffel lang (5 NM26 goals), Spade (3), Spjass (2, done), then the level-2 moves (Edwall-innspill,
Lindahl-innspill, Sørenfinte) and the level-3 ones (Direkteskudd, Lillstøvel, Maltzev).
- "Short centrifuge" and "Ceuleman" are user goal labels that are not catalogue names; they are listed separately.
- The family is a keyword heuristic; a few are wrong (Fakie Forulemping is a right-wing shot that starts behind the
  goal) and should be corrected with the user's labels.

## 7. Open

1. Accept the Hjerpefinte v2 trace (the 2026-10-12 user revision), or correct the goalie's timing.
2. Should robustness be a hard gate for saving a move?
3. IKV v3 (solved receptions, steered shot) is proposed beside v2. Should the next step steer the left wing too
   (section 4b), and should v3 replace v2 in the video once it holds?
4. The "Slide or bounce" limits and the push contact model are still assumptions (CLAUDE.md).
5. The rotation-arrow graphic in the generated video uses default angles; per-move tuning may be needed for some moves.
