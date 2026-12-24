# Move previews: low-resolution clips for feedback

Status: PROPOSED (2026-12-24). User: "I want you to make 3d animations of every move on puck.no that has picture currently.
I want to use this to provide feedback on what works and not, so make them low resolution so it goes fast. You can start
with 10 moves." 51 moves have a picture; these are the first 10.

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
- ASSUMED: all timing, turn speeds and slot moves (there is no recording), and everything the goalie does (the pictures draw
  it standing in the middle, where its stick closes the attackers' right corner).
- The keyframe numbers were found by a search over the puck simulation, so that the puck follows the picture's path. Most
  moves depend on small differences: with the puck 0.15 mm elsewhere some of them miss (Omvendspjass and the two Agdurs at least). Do not round the numbers. A move that
  is kept needs tuning for robustness (`build-move.py --robustness`).

## The clip

`npm run previews:moves [-- <move> ...]` draws `out/move-previews/<move>.mp4` (720 x 560, 30 fps, about 0.1-0.3 MB) from the
saved trace: real speed in the view of the move pictures, then slow motion from nearer with a pause at every named contact,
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
