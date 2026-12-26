# Move previews: low-resolution clips for feedback

Status: PROPOSED (2026-12-24). User: "I want you to make 3d animations of every move on puck.no that has picture currently.
I want to use this to provide feedback on what works and not, so make them low resolution so it goes fast. You can start
with 10 moves." 51 moves have a picture; 20 are made: the first 10, corrected after the user's feedback, and a second 10 made
with the same rules (not reviewed yet). On 2026-12-26 the first 10 were gone through once more ("The accuracy round" below).

A preview is a quick clip to judge a motion by. It is not an encyclopedia video: no story, no robustness run, no occlusion
report. A move that works gets a proper move file and video later (docs/shot-encyclopedia.md).

## The first 10

`pn-hjerpefinte`, `pn-sorenfinte`, `pn-lillstovel`, `pn-nacka`, `pn-lillhael`, `pn-lillstovelfinte`, `pn-omvendspjass`,
`pn-spjass`, `pn-agdur`, `pn-fakie-agdur`: the easiest pictured moves that need no bounce off a sidewall. Moves shot off the
boards (Veggdyr, Horvath and similar) wait for the wall bounce in the move engine.

Each is an ordinary designed move (`moves/pn-<id>/move.json`), built and checked by `scripts/build-move.py`. All ten pass
the contact rule (no overlap, every 0.25 ms), the slide check and the goal expectation.

- Every figure starts where and as the puck.no picture draws it (`scripts/move-pictures/build.py` `picture_poses`), and the
  puck starts in the grip the text names. Exceptions are listed per clip in `differs` in `data/move-previews/previews.json`,
  and are shown on the feedback page.
- ASSUMED: all timing, turn speeds and slot moves (there is no recording), and what the goalie does where the user has not
  said it (the pictures draw it standing in the middle, where its stick closes the attackers' right corner).
- The keyframe numbers were found by a search over the puck simulation, so that the puck follows the picture's path. Most
  moves depend on small differences: with the puck 0.15 mm elsewhere some of them miss (Omvendspjass and the two Agdurs at least). Do not round the numbers. A move that
  is kept needs tuning for robustness (`build-move.py --robustness`).

## The user's feedback on the first 10 (2026-12-24)

Seven clips were made again (traces `.v2`). Read this before making more moves; the user's words are in each move file's
`reading`.

| Move | The user | Now |
|---|---|---|
| Spjass | "It should just flick the puck with the stick standing still. It is only the rotation that makes the power." | the centre stays on the spot (arc 206.4 mm) and only turns |
| Omvendspjass | "the player should not go back before performing the shot"; then, on the second clip: "the puck should not move so much forward. It should move to the right and slightly forward, but nowhere near this much" | only turns, on the spot (slot position constant), pass and shot; the blade pushes the puck softly 27 mm forward and 30 mm to the right before it is shot (55 mm forward in the second clip; the picture has about 20 and 41). Turning slowly while the blade is on the puck is what keeps it from running forward |
| Sørenfinte | "the centre should be forward facing from the beginning. The goalie must cover the shot until it makes the move." | starts facing forward; the goalie covers the left corner and leaves it 0.1 s after the fake begins |
| Lillstøvelfinte | "the goalie should face backwards, It looks weird that it rotates like now" | the goalie faces its own goal (theta 180) throughout and slides without turning |
| Lillstøvel, Näcka | "the goalie can stand in the middle" | the goalie stands still |
| Agdur | left wing "forward facing, making the pass with the other side of the stick"; the defender "all the way back, with the stick facing towards the goal" | the wing turns clockwise from facing forward and passes with the front of the blade; E-RD at arc 232 mm, stick along the goal line |
| Fakie Agdur, Lillhæl | works | same motion idea; see the accuracy round |
| Hjerpefinte | not marked | see the accuracy round |

Working rule from this (Claude's, not the user's words): the goalie stands still in the middle unless the move is a feint; in a
feint it covers the shot first and only then reacts. "The middle" is the middle of the goal within a few mm of the picture's
place (arc 26 mm), moved where the puck would otherwise touch its stick; each move file says how much.

## The second 10 (2026-12-24, not reviewed)

`pn-nackafinte`, `pn-spjassfinte`, `pn-omvendspjassfinte`, `pn-soren`, `pn-hjerpe`, `pn-halv-agdur`, `pn-fakie-halv-agdur`,
`pn-fakie-senterkniv`, `pn-senter-rokkade`, `pn-fakie-senter-rokkade`. Again no bounce off a sidewall. What was carried over
from the feedback:

- The three feints reuse the trick they fake, turn further, and the goalie bites without turning. In the Spjassfinte it faces
  backwards, because a goalie facing forward cannot open the right corner for a shot from the left. The Omvendspjassfinte has the
  soft first pass of the corrected Omvendspjass (trace `.v2`).
- Søren and Hjerpe were made again on 2026-12-26 (next section). Søren starts facing forward; in both the goalie covers the direct shot and is late to the other side.
- Halv-Agdur has the left wing and the opponent's right defender as in the Agdur.

What to doubt first: Søren and Hjerpe start 36 and 60 mm further back than drawn (as the user's own Hjerpefinte does). In
Senter-Rokkade the opponent's centre stands 5 cm further from its goal than drawn, where it would block the long shot;
Senterkniv has the same problem and is not made yet.

Lessons for the search: the ice slows the puck by 926 mm/s2, so a shot from the defensemen needs about 1 m/s off the blade, which
only a push over several centimetres gives (slide back with the puck, then forward). `build-move.py` does not stop a slot
position beyond the end of the slot (W-RD's is 237 mm long); the renderer does.

## The accuracy round (2026-12-26, not reviewed)

User: "I think it is better with how it was and making it super fast. I want you to do a loop on the 10 moves we created earlier,
use your judgement to improve it until you believe it is accurate". (The first half is about a realistic Blender look, tried in
another thread and dropped.) Read as the first 10. Each clip was compared with the puck.no picture and text, the user's
comments, the Bordshockeyskolan lessons (`references/coaching/bordshockeyskolan-pages-2026-10-08.json`) and the tempo of the
user's spjass TikTok (0.38 s from the first turn to the goal line). All changes are Claude's judgement.

| Move | From the first turn to the goal | Changed | Why |
|---|---|---|---|
| Spjass | 0.58 s (was 0.88) | quicker; goalie still | TikTok tempo; the user: only rotation |
| Omvendspjass | 0.85 s (was 1.12) | quicker, same soft pass | as Spjass |
| Näcka | 0.32 s (was 0.44) | quicker, less slot movement (24 mm) | lesson 13: one soft twist to the right and a snappy finish |
| Lillstøvel | 0.38 s (was 0.50) | quicker, the puck goes 24 mm forward (was 29) and 32 mm left | lesson 22 |
| Lillhæl | 0.34 s (was 0.66) | quicker, no slide back before the pass, goalie still in the middle | the user's goalie rule |
| Hjerpefinte | 0.36 s | starts as a real Hjerpe (pushes forward while it begins to turn), then straight in; the goalie covers the corner until 0.1 s into the fake | lesson 33: the feint is to just push it straight in; the user, 2026-10-12: "make the opponent think you do a hjerpe and then shoot it straight" |
| Sørenfinte | 0.35 s | the mirror image | lesson 37 |
| Fakie Agdur | unchanged | goalie still in the middle, as drawn | the user's goalie rule |
| Lillstøvelfinte, Agdur | unchanged | nothing | looked at again; the search found a Lillstøvelfinte of 0.19 s, but then the goalie has no time to bite |
| Søren, Hjerpe (second 10) | 0.55 s, 0.65 s | the full spin before the shot is gone | lessons 37 and 33: push forward while turning, the puck rolls round the tip of the blade, stop turning and push straight in |

What the model cannot show of those lessons: the puck does not roll along the blade edge; it leaves the blade and slides free for 0.3
to 0.4 s while the blade comes round behind it. And the last push is one touch, not a sustained push (frictionless contacts with
restitution 0.5). Turns were kept below about 4500 degrees per second at the peak. With the puck 0.1 mm elsewhere Näcka, Lillhæl and
Omvendspjass still miss; Spjass, Lillstøvel, the two feints, Søren and Hjerpe hold. The other three were not tried.

## The clip

`npm run previews:moves [-- <move> ...]` draws `out/move-previews/<move>.mp4` (720 x 560, 30 fps, about 0.1-0.3 MB) from the
saved trace: real speed in the view of the move pictures (or the whole rink), then slow motion from nearer with a pause at every named contact,
the puck's path in green and a number at each contact. `-- --stills` draws only the pauses (all ten clips in under a minute),
which is enough to check a view or a caption.

- `data/move-previews/previews.json`: which moves, the captions, the slow-motion factor and the views.
- `remotion/move-preview-timeline.ts`: which source times are drawn and how long each picture stays (pure; tested).
- `remotion/MovePreview.tsx` (composition `move-preview`): draws one picture; refuses a trace whose checks did not pass or that
  was built from other figures.
- `scripts/move-previews/render.ts`: every picture is drawn once and repeated by ffmpeg during a pause; two browsers. About
  0.25 s per picture with Mesa's renderer (`npm run video:setup` first), 100 to 400 pictures per clip.

The clips are not committed: they are made again from the traces.

## The feedback page

`python3 scripts/move-previews/page.py` writes `out/move-previews/page/` (page, clips, posters, puck.no pictures), published
as the artifact "Move animations" (https://claude.ai/artifact/RvyffUMFNs6NXnDKhq2j75). Each move has "Works" / "Needs change" and a comment, kept in the page's database
(collection `reviews`, one document per move id of `data/encyclopedia/index.json`, with `clip` = the version of the clip that
was judged). Publish new clips to the same page, so the feedback stays with the moves.
When a clip is newer than the one that was judged, the page shows `changed` from `previews.json` with the user's earlier
comment and asks for a new answer; the earlier answer is kept in the review's `earlier` list.
