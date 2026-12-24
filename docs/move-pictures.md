# Move pictures: the puck.no pictures recreated on our rink

Status: PROPOSED. Since 2026-11-10 every figure in the 51 redrawn pictures stands and is turned exactly as in the
puck.no picture (section "Figures as puck.no draws them" below, which replaces the blade-snapping rule for these 51).
First version 2026-10-13. All 51 puck.no pictures recreated in the tilted view the user chose (angle 2):
`validation/move-pictures/<id>.png`, side by side with puck.no in `validation/move-pictures/comparison/page1-8.jpg`.

The user asked to recreate the puck.no move pictures (green arrows, numbered contacts) before animating every move,
without the explanatory text the analysis videos carry. Pilot: five visibly different centre moves (below). After the
angle study the user chose the tilted view and asked for all combinations: the other 46 specs were written from the
puck.no pictures (contacts, figures, arrow paths) and every picture was redrawn tilted. The 70 NTHF moves that have no
puck.no picture (66 right-wing and 4 centre moves) are not drawn.

| move | level | what it shows | source of the arrows |
|---|---|---|---|
| Näcka | 4 | centre trick (heel pass, shot) | the saved trace `data/traces/nacka.trace.json` (PROPOSED) |
| Agdur | 6 | give-and-go with the left wing | puck.no picture |
| Veggdyr | 6 | off the boards and back | puck.no picture |
| Senter-Velodrom | 7 | velodrome round the goal to the right wing | puck.no picture (board run computed) |
| Senterkniv | 7 | pass back to the left defender, long shot (full rink) | puck.no picture |

## How a picture is made

`npm run pictures:moves` (or the three steps in `scripts/move-pictures/build.py`'s docstring).

1. `data/move-pictures/<id>.json`: the contacts read off the puck.no picture (picture px), which figure touches the
   puck at each, which of them is drawn, the arrow path (straight, or `via: boards`), the end point in the goal.
   `formation.json`: where every other figure stands (read off the puck.no pictures, which all use one layout) and the
   picture-to-world mapping (goal line, blue line and face-off circles; 1.054 px/mm).
2. `build.py`: a contact by a figure is snapped to its blade. The figure is turned to face where the puck goes next
   (front of the blade pushing) and moved along its slot until the blade middle is as close to the picture's point as
   the slot allows; turning away from the push costs 0.15 mm per degree, the backhand 2 mm. The miss and the turn are
   printed and saved in `out/move-pictures/<id>-geometry.json`. Board runs follow the inner boards offset by the puck
   radius. A move may move a bystander out of a lane (`figures`, with the reason).
3. `render.ts`: the rink with the pose-preview composition (same pose code as every video; the composition takes
   `widthPx`, `heightPx`, `background` and a perspective camera). Camera: overhead tilted 20 deg toward the attackers'
   end, goal up (no mirroring: the attackers' left is on the left, as on puck.no). Three framings by how much of the
   rink the move uses: `half` (x 68-446 mm), `mid` (x -95-446) and `full` (whole rink). The puck is drawn at contact 1.
4. `build.py --draw`: the arrows and circles projected with the same camera (matches three.js), green arrows, large navy numbered circles at the contacts (a circle steps aside when the arrow is too short to show, as in Näcka), the 0-9 level scale with the level boxed in NBHF
   red (docs/theme.md colours). No other text.

Spec features added for the full set: unnumbered contacts (`{"id", "kind": "board"|"point"}`, e.g. a board touch or
puck.no's plain dots), `via` points and `"boards"` in a path segment, goal segments with their own end point, `toward_px`
for the facing, `snap: false`, per-move figure overrides, and `index_id` for moves whose file id is ASCII (Lillhæl ->
lillhael, Lillstøvel, Søren). Spjass is read from its saved trace (`data/traces/spjass.trace.json`) like Näcka.

Like puck.no, a figure is drawn once (at its first touch); a later touch by the same figure (Agdur 3, Veggdyr 2)
is a numbered point without a figure.

## What is assumed or differs from puck.no

- The arrows are illustrations, not checked traces (no contact or slide check). Veggdyr's rebound off the boards
  would be a bounce under the slide rule; the picture shows it anyway because puck.no does.
- Contacts the blade cannot reach exactly (snapped more than 9 mm from the picture's point): Agdur 3 (12.7 mm),
  Horvath 2 (11.7), Lillstøvel 2 (12.0), Omvendt spjass 2 (9.8), Senter-backnäcka 3 (10.7).
- Poses are chosen by the snapping rule, not by the real technique (except Näcka, from its trace). Senter-Velodrom's
  right wing and Senterkniv's centre play backhand to reach the picture's points.
- Bystanders moved out of a lane: Veggdyr's right wing (puck.no's arrow runs through it), Senterkniv's opposing centre.
- Text and picture disagree (ours follows the picture; to ask the user):
  - Veggdyr: the NTHF text says the LEFT boards; the picture uses the RIGHT boards.
  - Fakie-Veggdyr: the text says the right boards; the picture uses the left.
  - Fakie-invers-halv-Agduro: the text passes to the right wing; the picture to the left wing (unnumbered dots).
- Our slots are the user's table (geometry.json), so the figures stand on slightly different lines than puck.no's
  drawing.

Sources: `references/combinations/puck-no-pictures/` (all 51 pictures, fetched 2026-10-13, index entry
`puck_no_move_pictures`).

## Camera-angle study (2026-10-13)

The user asked whether another angle would be better and wanted one Näcka picture per suggested angle (images, not
video): `validation/move-pictures/angles/nacka-{overhead,tilted,oblique,goalie}.png`, side by side in
`nacka-angles.jpg`. Composition `angle-study` (`remotion/AngleStudy.tsx`, the saved Näcka trace through the usual
gate), rendered by `node scripts/move-pictures/angles.ts` (last frame, 1920x1080; `--video` renders the slow-motion
clip instead). The arrows are projected from the puck path on the ice, so they are drawn over figures in the 3D views.

## Moves without a puck.no picture (2026-10-13)

The user asked for pictures of the 70 NTHF moves that have no puck.no picture (66 right-wing moves and 4 centre
fakie tricks). Their specs (`data/move-pictures/<id>.json`, `"source": "designed from the NTHF text"`) were written
from the NTHF description alone, with the same contacts, arrows and figure snapping as the redrawn pictures:
- Contacts are placed on the figures' real slots (W-RW in its slot, passes to the centre's usual shooting spot, the
  defenders and goalie in their slots). "Left corner" and "right corner" are seen from the attackers.
- A carry (the same figure touching the puck twice in a row) is drawn as a short arrow; the figure stands where it
  releases the puck, and the puck where the carry starts.
- An innspill ends at the receiving centre (no goal arrow); `build.py` now allows a path without a goal.
- "Behind their own goal" runs along the bottom boards (via the point behind the own goal); "Jorda rundt" goes all the
  way round with board waypoints.
- The fakie centre tricks (Fakie-Lillstøvel, -Näcka, -Omvendspjass, -Spjass) start from the other groove; the quick
  groove shift is too small to draw and is not shown.
- Assumed where the text is silent: Snok plays off the far right corner, Fakie-Tomahawk off the left boards near the
  goal line, Tomahawk off the right boards.
- Contacts more than 9 mm off the drawn point (blade cannot reach): Fakie-Lillstøvel 2 (12.0 mm), Fakie-Omvendspjass 2
  (9.8 mm), as in their base moves.

## Review page

`python3 scripts/move-pictures/review-page.py` (`npm run pictures:review`) writes `out/move-pictures/review/`: one
page with every move picture (121), its NTHF text, the puck.no original where there is one, and per move a
"Looks good" / "Needs change" choice and a comment. The page keeps the verdicts in its artifact database
(collection `reviews`, document id = move id from `data/encyclopedia/index.json`), which Claude reads back with the
artifact data tool. Published as an artifact for the user (link in the thread and in docs/state.md).

### First review round (2026-10-14)

Six pictures redrawn after the user's comments on the review page:
- Edwall-innspill and Lindahl-innspill: the wing is drawn at the START of the carry, further back in its slot, facing
  forward, with a set grip (`puck_local_mm` in the contact): the puck between the blade heel and the skate (heel
  groove, Edwall) or between the stick and the skate (stick groove, Lindahl). Grip positions are ASSUMED from the
  skater keypoints (`data/figure-keypoints.json`). The contact's circle steps aside so the grip stays visible. New view
  `deep` (x 0-446 mm) shows the back of the slots.
- Fakie Lillstøvel, Näcka, Omvendspjass and Spjass: the puck starts centred ACROSS the centre's slot (on its line), at
  the same height as the normal move, so the normal and the fakie move share one start (the user's correction of a
  first try that moved the trick to the middle of the slot's length).
On the page the redone moves go back to "not reviewed" with the user's comment kept and a "Redrawn" note.
- Start position of the fakie centre tricks (user's choice 2026-10-14, "ghost + dashed"): spec field `ghost` (figure,
  facing, puck in the start groove). `build.py` adds a second render job `<id>-ghost` with the figure at its start, and
  `--draw` shows that start as a magnifier bubble labelled "Startposisjon" in the bottom-left corner, with a white
  leader line to the start spot and no ring at the spot (user's choice 2026-10-14 among four layouts; a blended 50 %
  ghost was hard to read, and a ring over the centre looked messy). For the fakie centre tricks the ghost is the centre
  right behind the centred puck, facing forward (ASSUMED); the solid figure is the centre turned into the trick.
- The 0-9 level scale on the left was dropped from every picture (user, 2026-10-14); the level stays in the specs and on
  the review page.

## Figures as puck.no draws them (2026-11-10)

The user: "It is important that all players are placed the correct way. The existing pics are correct already." Until
then only the figures that touch the puck were posed (by the snapping rule above) and every other figure stood at
theta 0, so most figures were turned differently from the puck.no picture. Now, for the 51 moves with a puck.no picture:

1. `scripts/move-pictures/detect.py` finds every skater in every picture. puck.no draws all skaters with one sprite
   (yellow or white jersey) turned in the picture plane; the sprite is cut from the Agdur picture and matched at every
   position and every 2 deg (refined to 0.5 deg) by colour class. Result: `data/move-pictures/detected/<id>.json` (peg
   px, rotation phi, score) and a review overlay `out/move-pictures/detect/<id>.png`. All 51 overlays were looked at.
   Real sprites score 0.43 or more (the lowest are centres half hidden by arrows), false answers 0.40 or less;
   the threshold is 0.42.
2. `build.py` (`build_from_picture`): team by jersey (yellow attacks = our W), player by the nearest slot. The figure
   stands at the nearest point of OUR slot (puck.no's drawn slots lie up to 7 mm from ours, the home right defender's
   20 mm) and its heading is phi + 17 deg. The 17 deg makes our blade middle fall on the sprite's blade middle
   (ASSUMED from the Agdur right wing; checked by laying a straight-down render of our model over the Agdur and Bacalao
   pictures: sticks and bodies coincide).
3. A figure below the edge of a half-rink picture gets the pose it has in the full-rink pictures (the figures no move
   uses stand the same in all 51). A figure puck.no leaves out is left out (`hidden` in the job; pose-preview prop
   `hidden`, handled in remotion/PosePreview.tsx so the shared scene code and the video export hashes are untouched): the right wing in Veggdyr, Fakie-Veggdyr and Fakie-Horvath, where the arrow runs through its place.
   The two bystander overrides of the first version (Veggdyr's right wing, Senterkniv's opposing centre) are gone.
4. The goalies never move in the 51 pictures: E-G arc 26 mm, W-G arc 66.6 mm at 15.8 deg (read off the pictures).
5. Contacts are the picture's points, moved by the same few mm as the figure that plays them (so the puck keeps its
   place relative to the stick); they are no longer snapped to a blade. Näcka and Spjass are now read off their
   pictures too, not off the saved traces (whose poses differ from the pictures).
6. `compare.py` writes the side-by-side sheets `validation/move-pictures/comparison/page01-13.jpg`.

Kit colours: puck.no's attackers are yellow; ours are white/blue, because in our model the white/blue figures belong to
the end that attacks the far goal (kit colour is an end, CLAUDE.md).

## The 70 moves without a puck.no picture, second round (2026-11-11)

The user asked for pictures of the moves without a drawing and a page to tune them before they are posted. The 70
designed pictures are redrawn: every figure that is not part of the move now stands and is turned as puck.no draws a
figure no move uses (the median sprite detection over the 51 pictures, `default_poses()` in build.py), and the goalies
stand as on puck.no. Before, every bystander faced straight ahead. The figures that play the puck are still snapped
to the drawn points as described above.

Review page (PROPOSED, waiting for the user): https://claude.ai/artifact/W8i2bf6ZSrKrE8bHZtAMSb, built by
`python3 scripts/move-pictures/review-page.py --designed --earlier <comments.json>` into
`out/move-pictures/review-designed/` (only the 70 designed moves; filters Centre / Right wing / Not reviewed / Needs
change / Looks good). Verdicts are kept in the page's database (collection `reviews`, document id = move id from
`data/encyclopedia/index.json`). The user's six comments from the first review page (Edwall- and Lindahl-innspill and
the four fakie centre tricks, 14 Oct) are shown on those cards.

### Review comments, 2026-11-11

The user commented on three cards (Fakie Näcka marked good). Redrawn, PROPOSED, cards marked redrawn on the page:

- **Fakie Lillstøvel** ("starts backwards"): the start bubble shows the centre turned backwards (theta 180) with the
  puck behind it in the heel groove (`puck_local_mm` [-24, 0]); point 1 sits on that puck (`"snap": false`).
- **Fakie Omvendspjass** ("swap start and position"): swapped literally. The start is the old trick pose (arc 238.3,
  theta -131.7, puck on the blade); the trick is the old start (arc 204.9, facing forward, puck in the toe groove),
  set with the set-grip fields on contact 2.
- **Fakie Spjass** ("start right, position opposite"): the trick is played turned backwards as in Fakie Näcka (arc
  233.8, theta -177.9, puck on the back of the blade), shot to the left corner.

`solve_contact` also takes a contact's `"face": "front"|"back"` to fix the blade side (not used by the final specs).

### Review comments, 2026-11-27, applied to every similar move

- **Heel groove** (Edwall-innspill: "the heel groove means that the player is placed with the stick around 45 degrees
  pointing to the right wall; the puck should touch the foot and the heel only"; the old grip put the puck through the
  stick). Named grips now live in `GRIPS` in build.py, checked against the skater footprint
  (`data/figures/contact-footprints.json`, puck radius 12.7 mm, touch within 0.25 mm, no overlap): heel groove local
  (-9.5, 17.2) mm. A heel-groove carry turns the right wing to theta -135 (`HEEL_CARRY_THETA`, stick forward toward the
  right boards). Applied with `"grip": "heel"` to Edwall-innspill, Edwallskyffel kort/lang and Tryykari kort/lang/finte.
  Silis-innspill (heel groove, carried backward) is not changed: the rule was given for a forward carry.
- **Centre receives from the right wing with its back to it** (Lindahl-innspill). A contact with `"catch": "back"` turns
  the receiver so its back faces the previous point and puts the puck on the back (`GRIPS["back"]`, local (-19.9, 0)),
  choosing the slot position nearest the drawn point (misses 7-11 mm; Hagerup and Spade 38 mm and Nuttunen goes useless
  22 mm, where the centre stands at the slot end). Applied to the 23 designed moves where the centre takes a direct pass
  from the right wing (not Fakie Jon-spesial, a deflection off a still blade).
- **Term pictures** (user idea): `scripts/move-pictures/terms.py` renders close-ups of heel groove, Edwall drag, stick
  groove, toe groove and the back catch from the same `GRIPS` (validation/move-pictures/terms/). Stick and toe groove are
  ASSUMED (marked UTKAST) until the user checks them.

Second round the same day (user's comments on the review page):

- **Edwall-innspill:** the puck sat on the slot's centre line; it should lie slightly to the left with about 10% of it
  over the slot. Read together with the first comment ("touch the foot and the heel only"), the heel is the heel of the
  skate: the heel groove is now the pocket between the left boot and the heel of the right foot, behind the figure
  (`GRIPS["heel"]` (-20.0, -0.75) mm, both touching, stick 13.9 mm away). `HEEL_CARRY_THETA` -140 puts the puck centre
  13.4 mm left of the slot line. Applied to the six heel-groove carries, the start bubbles of Fakie Lillstøvel and
  Fakie Omvendspjass (puck 4 mm nearer than before, now touching) and the term pictures.
- **Fakie Omvendspjass:** the puck starts on the slot's centre line: the start is the centre turned backwards with the
  puck in the heel groove (as in Fakie Lillstøvel). Start and trick share one puck spot, so one numbered point.
- **Fakie Spjass:** exactly the normal Spjass (pose, points and arrows copied from the redrawn puck.no Spjass picture)
  after the toe-groove start.
- Lindahl-innspill and Fakie Lillstøvel are marked good.

### Toe groove and pattern drafts, 2026-11-30

User: the toe groove is where the puck touches the skate and the foot ("almost like the draft, but the player slightly
rotated"); the other term pictures look good; make drafts for all similar repeating patterns.

- `GRIPS["toe"]` is now (8.7, -19.5) mm: in front, touching the toe of the right foot (0.26 mm) and the front of the
  skate/stick root (0.22 mm). It lies 66 deg right of straight ahead, so `TOE_THETA` 66 turns the figure until the puck
  is straight ahead on the slot. Used by the start bubbles of Fakie Näcka and Fakie Spjass and the trick of Fakie
  Omvendspjass (before: (24, 0) facing forward, 3 mm clear of the skate).
- New drafts (UTKAST) in `scripts/move-pictures/terms.py`, picked from the most repeated phrases of the 121 NTHF texts:
  carry forward (stick groove), drag back with the foot (heel groove, figure moving back), pass with the heel (turn
  clockwise, push along the heel's contact normal), pass with the toe (turn counter-clockwise), pass/shot with the blade
  (`GRIPS["blade"]` (15.8, 33.1), ASSUMED), spin all the way around, direct shot (blade gives way, then pushes on).
  The pass directions are the contact normals of the footprint, not measured.
