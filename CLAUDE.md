# STIGA Play Off 21 shot videos

Goal: photorealistic 3D Remotion videos that explain shots played on the user's
STIGA Play Off 21 table hockey game (family 71-1145-XX). The model must be built
around the actual hardware, not a generic hockey table.

Work proceeds in numbered iterations from `Claude_Code_Stiga_Iteration_Prompts.md`.
There were no animated shots before iteration 23.

## Active batch

The autonomous batch 06-20 (`docs/autonomous-run.md`) is COMPLETE. Rule 1 ("stop after each
iteration") applies again. Iterations 21-25 are done (docs/shot21.md - docs/shot25.md). The iteration-22 trace is
ACCEPTED by the user (2026-10-04) with an assumed far-corner shot direction; iteration 23 plays it in Remotion
(fixed overhead camera). Revised 2026-10-05 (trace v2): W-RW drags the puck with its foot, and the contact-physics
rule below applies. Iteration 24 is done (docs/shot24.md): normal pass, 1/4-speed replay with a pause at the
key contact, oblique benchmark camera. Iteration 25 is done (docs/shot25.md): the first video is exported
(validation/25-shovel-17-final.mp4, 1920x1080 60 fps; rerender with `npm run video:shovel-17`). No further
numbered iteration is defined. A sports-analysis video of the same trace (composition `analysis-shovel-17`,
validation/analysis-shovel-17.mp4, `npm run video:analysis-shovel-17`) is documented in docs/analysis-shovel-17.md.
The spjass centre move (user's TikTok, references/shots/spjass-tiktok.mp4) is reconstructed as a PROPOSED trace
(data/traces/spjass.trace.json) and animated (composition `analysis-spjass`, validation/analysis-spjass.mp4); see docs/spjass.md.
Näcka (NTHF page and illustration, references/combinations/; no recording) is a PROPOSED, DESIGNED trace
(data/traces/nacka.trace.json) with video validation/analysis-nacka.mp4; see docs/nacka.md.
Invers Kryssar med Velodrom (NTHF text only; the user approved the sketch validation/ikv-sketch.png) is a PROPOSED,
DESIGNED trace (data/traces/invers-kryssar-velodrom.trace.json, v2: the left wing catches softly and pushes the puck
into the corner, after the user rejected v1's flick) with video validation/analysis-ikv.mp4; see
docs/invers-kryssar-velodrom.md.
A concept video of the three ways to defend when the opponent's left wing has the puck (passive/box, active, mix; user's
TikTok references/shots/defence-vs-left-wing-tiktok.mp4) uses the PROPOSED, DESIGNED trace data/traces/defence-left-wing.trace.json
(video validation/analysis-defence-lw.mp4); its shots and passes are lanes drawn as graphics; see docs/defence-left-wing.md.
All analysis videos share remotion/AnalysisVideo.tsx.
Move pictures (still pictures of the NTHF moves, docs/move-pictures.md, PROPOSED): the 51 puck.no pictures are redrawn on our rink
with every figure placed and turned as puck.no draws it (user rule 2026-11-10: the puck.no pictures are correct), read off the
pictures by `scripts/move-pictures/detect.py`; 70 more moves are drawn from the NTHF text. `npm run pictures:moves`.
The skater is built from a Thingiverse STL (thing:6898521 by MAVRIS, CC BY-SA, keep the attribution), 56.85 mm tall (the file's
own size, user decision 2026-10-12). Since 2026-10-12 the assets, contacts, footprints, traces and videos all use it (user:
"Switch now"); the parametric mold stays in data/figure-molds.json as the shape record; see docs/skater-stl.md.
Shovel #17 is also rebuilt on the move engine with the STL skater (PROPOSED, DESIGNED: moves/shovel-17-v3/, video
validation/moves/shovel-17-v3.mp4; no overlap exception, slide check passed); see docs/shovel-17-v3.md.
A PROPOSED goalie bent toward the user's photo outlines (data/figures/goalie-warp.json, assets/figures/goalie_warp_*; no goalie 3D model exists online)
sits beside the current goalie and is NOT in use; see docs/goalie-warp.md.
A second PROPOSED goalie, resculpted from the photos by the user (assets/figures/goalie_resculpt/*.stl, not in use), scores about the
same as the warped one; see docs/goalie-resculpt.md.
All analysis videos share remotion/AnalysisVideo.tsx; preview, draft and export them with `scripts/video.ts` (docs/video-workflow.md;
move text in `moves/<id>/story.json`, `build-move.py <id> --presentation`). The scene is drawn by `remotion/scene-render.ts`
(the end screens reuse the drawn frame, about 1.7x faster per frame; `--plain-render` is the reference; docs/video-workflow.md section 8).
Before rendering in a new container, run `npm run video:setup` once (Mesa's software renderer, a few seconds): without it
`scripts/video.ts` still works but falls back to SwiftShader, more than 3x slower per picture (docs/video-workflow.md section 9).
Game mechanics: the ITHF rules (references/rules/ithf-game-rules.pdf) and one full recorded match (Fylling vs Moe,
references/games/; handheld phone) are digested in docs/game-mechanics.md, with the user's answers. A first PROPOSED
tracking pipeline (stabilisation, calibration, puck track, possession per skater by exclusive reach areas;
`npm run game:track`) is documented in docs/game-tracking.md.
NM 2026 semi-final (Nygård vs Fjermestad, seven games, broadcast video in a GitHub release, indexed): game 1 pass
mapping (PROPOSED) with a user review page; see docs/nm26-game1-investigation.md and docs/nm26-passes.md.
All seven NM26 games are tracked (PROPOSED). Since 2026-10-10 the NM26 analysis reads the synthetic puck track and tracker v3
(`scripts/nm26_tracks.py`; before/after and the user's tap check page in docs/nm26-new-tracks.md). Game structure, goals and common patterns are in docs/nm26-game-patterns.md.
A synthetic-data pilot (goalie pose from Blender renders in the NM26 broadcast camera, `scripts/synth/`) is documented in
docs/synthetic-goalie-pilot.md (PROPOSED).
The figures stay with the table ends (white/blue left, yellow right): kit colour is an END, not a player (the players
switch ends 2-2-1-1-1).
Parallel batch 2026-10-10 (eight workstreams, all PROPOSED) is consolidated on branch
`claude/consolidation-batch-2026-10-10` (not merged to main); summary and docs in docs/state.md. New tracks sit beside the
old ones: `<game>/puck-track-synth.json` (x/y = puck centre, ~13 mm nearer the camera than `puck-track.json`) and
`<game>/figure-tracks-v3.json`; nothing downstream is switched yet. A second puck track `<game>/puck-track-synth-v2.json` (tracker 2: ice-mark
false alarms removed; shots not improved because the broadcast does not show them) sits beside it; the NM26 analysis reads it since 2026-10-11 (user approved; v1 passes in `passes-synth-v1.json`); see
docs/synthetic-puck.md section 8. Every committed file under
`data/games/nm26-semifinal/` needs a step or a SOURCES entry in `scripts/pipeline/nm26_rebuild.py` (`npm test` checks it;
docs/pipeline.md).
The four trained models behind the NM26 tracks (goalie C, skater v2b, skater v3, puck detector v1) are assets of the
GitHub release `nm26-models-v1`, listed with sha256 in `data/models/manifest.json`; fetch them with `npm run models:fetch`
(docs/models.md). Never replace an asset under an existing tag: changed weights get a new tag.

## Key files

- `docs/table-hockey-playbook.md` - how table hockey is played beyond the rules: figures and slots, matchups, build-up,
  the attacking families (shovel, centrifuge, velodrome, centre tricks), defence (Box/Flipper), the NTHF catalogue
  (`data/combinations/nthf-catalogue.json`), vocabulary. Read it before any task about play, shots or tactics.

- `docs/state.md` - handoff: last/next iteration, verification status, decisions, missing inputs.
- `docs/reference.md` - reference brief: PDF identity, page pointers, published dimensions, conflicts, gaps.
- `Stiga_Play_Off_21_References.pdf` - eight-page research guide. Preserve unchanged.

## Working rules

1. Read `docs/state.md` before each task. Complete only the requested iteration and stop.
2. Preserve the references (never edit, recompress or overwrite them). Use one canonical
   geometry specification and stable player/asset IDs.
3. Every geometric value has a unit, a source and a status: `measured`, `catalog_nominal`,
   `traced`, `assumed` or `unknown`. Unspecified uncertainty is `null`, never zero.
   Preview assumptions stay visible in the data and in review notes.
4. The target is Play Off 21 family 71-1145-XX. The public Sweden/Finland pictures
   (71-1145-01) are a reference variant; the user's actual parts, teams and artwork take
   precedence when supplied.
5. Skaters are rigid molded pieces with a path position and a rotation around the actual
   fixture axis. No articulated skating, arm movement or independent stick swing.
   Preserve physical handedness for both teams. Treat the goalie separately.
6. Travel along a curved track does not imply automatic tangent-facing rotation.
   Rod-to-figure transfer functions, travel stops and backlash need evidence.
7. Keep motion data separate from camera, replay speed and overlays. Remotion frames
   evaluate a saved trace at time t; they must not depend on a live physics loop or on
   frame order.
8. Start with recorded-shot reconstruction. Do not build a general physics simulator
   in these iterations.
9. Run checks relevant to the change. Review visual artifacts when possible. Never claim
   an unexecuted build or an unseen render passed.
10. Finish each iteration with: changed paths, checks actually run, one main artifact to
    inspect, unresolved assumptions and the next step. Update `docs/state.md`. Commit that
    iteration's changes on the current working branch when git permits; do not merge or
    force-push.

## Contact physics (user rule, 2026-10-05)

- The puck is a rigid disk. It may TOUCH figures (skates, stick, body), boards and goal, but NEVER overlap or pass
  through them: not at any time in a trace, in any phase, including preparation moves (drags, stick handling),
  occluded intervals and the time between samples. Every saved trace is checked with the finite puck against every
  figure's geometry, the boards and the goal posts every 0.25 ms or finer, with an overlap tolerance of at most
  0.1 mm and no phase exemptions. A trace that fails is not saved as proposed or accepted, and Remotion does not
  play it.
- Every change in the puck's motion has a named physical cause: a contact with a specific part (foot/skate, blade,
  back of the figure, boards, goal). No unexplained course changes, no jumps, no puck moving through geometry.
- Follow the real technique: the drag-back is done with the foot (skate) and a slight turn of the figure, not with
  the stick through the puck. When the evidence is unclear, choose a contact that is physically possible (touching,
  pushing in the direction of motion), never an overlap. Rigid figures also obey rule 5: rotate the figure, don't
  bend it.
- `python3 scripts/verify-trace.py` re-checks every saved trace against this rule from the trace file alone (no generator,
  no Blender; docs/trace-verification.md). `npm test` runs it. Run it after any change to a trace, a footprint or the rink.
- Exceptions only with the user's explicit approval, recorded as data (`shots/*/inputs.json`
  `approved_overlap_exceptions`: what, why, maximum depth, approver, removal condition) and reported in the checks.
  Never add one silently, and never widen one without asking.

## Sidewalls: bounce or guide (user rule, 2026-12-24)

The user's words: "When it is shot at the sidewall it bounces, but if it is shot along the sidewall it will be guided by the
wall. When you pass from the left winger to the right winger or opposite it uses the wall to guide the puck behind the goal."

- **Shot AT the wall: it bounces.** The puck comes back off the wall and keeps its speed along it. It never stops dead
  against the wall or starts to slide along it.
- **Sent ALONG the wall: the wall guides it.** The puck stays against the wall and follows it, round the corners too,
  losing speed only to the ice.
- **A pass between the wingers goes behind the goal, guided by the wall**, in both directions (left wing to right wing and
  right wing to left wing): along the passer's sidewall, round the corner, along the end board behind the cage, round the
  next corner and out along the receiver's sidewall. It is one guided run, not a series of bounces, and it does not cross
  in front of the goal. The wing sends it off by pushing the puck along the wall ("Slide or bounce" below).
- The same holds for every trace, video, picture, arrow, tracker rule and text about play.
- **In the move engine** (`scripts/shotlib/puck.py`): speed into the wall above 300 mm/s bounces, with half of that speed
  coming back; at or below it the wall guides the puck. Both numbers are ASSUMED (no measurement yet). Posts and the cage do
  not bounce the puck in the engine. The older trace scripts (`scripts/ikv-trace.py` and the like) never bounce it.
- **After any change to the engine or the rink:** `npm run check:sidewalls`, then look at `validation/sidewalls.png`.
  `npm test` fails if a shot at the wall stops bouncing, if a wing-to-wing pass leaves the wall, or if the report is stale.

## Slide or bounce (user rule, 2026-10-06)

The puck is a light, thin disk. It stays flat and SLIDES only when every contact changes its velocity gently. A hard
hit makes it tip, jump or rebound, and traces do not model that. So a trace must not rely on a contact that would
make the puck bounce. The one exception is a bounce off the boards that belongs to the move ("Sidewalls" above).
- **Slides:**
  - **A push.** The blade or skate meets the puck at a low relative speed and then moves WITH it, building the speed
    up over a sustained contact. The figure faces the push direction and travels along its slot and/or turns slowly.
    This is how a pass along the boards is played: the wing skates forward with the puck on the front of the blade,
    into the curve of the corner, and the puck runs on along the boards (example:
    `references/shots/lw-board-pass-example.mov`, a different combination; the puck leaves the corner at about
    1 m/s).
  - **A soft reception.** The blade gives way (turns or moves with the incoming puck), so the puck is slowed, not
    stopped dead or sent back.
  - **Along the boards.** The puck meets the board at a glancing angle (it enters a curve nearly tangentially) and
    then follows it.
  - **A first-time play of a moving puck.** The blade first moves with the puck (it gives way: the figure slides
    along its slot or turns away), then accelerates it in the new direction.
- **Bounces (not allowed in a trace):**
  - A flick or strike: a fast-sweeping blade hits the puck at a large relative speed, worst of all a puck that is
    coming toward the blade (a first-time reversal or a sharp redirect).
  - A puck driven steeply into a post or a figure at speed, or into the boards where the move does not call for it. It
    rebounds; it does not stick and slide. A move that plays off the boards (Veggdyr, Horvath, Tomahawk) declares its
    bounces in the move file: `expect.wall_bounces`, how many. The puck is assumed to stay flat on the ice in them.
- **Checks** (every new or changed trace, reported in its checks file as `slide_check`):
  - every figure contact: relative normal impact speed at most 500 mm/s;
  - every board, post or cage contact: normal impact speed at most 300 mm/s, except the declared board bounces;
  - the goal net catching the puck is exempt.
  - These limits are ASSUMED. They come from the user's judgement that the left-wing flick in the first IKV trace (v1),
    with a 2.9 m/s impact, bounces, and from the example clip. Change them only with the user.
  - Traces made before this rule (Shovel, spjass, Näcka) have not been rechecked against it.
  - In the frictionless restitution-0.5 contact model, a push shows up as a run of many small touches. That is
    expected; each touch must be within the limit.

## Evidence discipline

- Nominal is not measured. Never average conflicting published lengths (960 vs 940 mm)
  and never stretch the ice/playing area (approx. 845 x 457 mm) to a housing size.
- Housing, board boundary, ice sheet and playing area are different things; name which
  one a value refers to.
- The bare ice-sheet photo shows older artwork and may extend beneath the boards; keep it
  separate from the current installed-rink artwork.
- Photographs are perspective views, not dimensioned plans. Match the camera projection
  before tracing or comparing overlays.
- Model the goal configuration actually used in the demonstration (retail insert vs
  ITHF tournament setup) once the user states it.

## File structure (create folders only when an iteration needs them)

- `references/` - recovered source assets and `references/index.json`.
- `data/` - canonical geometry specification, measurements, motion traces.
- `src/model/` - pure TypeScript geometry and fixture-pose code.
- `assets/` - Blender sources and exported 3D assets.
- `validation/` - overlays, review renders and check outputs.
- `docs/` - reference brief, state handoff and review notes.
