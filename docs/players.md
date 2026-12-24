# Player figures

**There are exactly two figures in this repository, and they are the ones every render, trace and video uses:**

| Figure | Shape comes from | Assets | Doc |
| --- | --- | --- | --- |
| Skater (all ten) | Thingiverse STL "STIGA HOCKEY PLAYER" by MAVRIS (CC BY-SA), 56.85 mm tall | `assets/figures/skater_{SWE,FIN}.blend/.glb` | docs/skater-stl.md |
| Goalie (both) | the user's own sculpt from the photos, `assets/figures/goalie_resculpt/*.stl`, 54 mm tall | `assets/figures/goalie_{SWE,FIN}.blend/.glb` | docs/goalie-resculpt.md |

The earlier figures (box and blob proxies, the hand-built parametric molds of rounds 1-13, the photo-warped goalie) were
deleted on 2026-12-23 at the user's request ("Delete the old players from the repo to dont confuse the agents in the
future"). Do not rebuild them. They are in git history before that date (commit 1a05c4d).

User statement (source `user_statement_2026_09_30_players`): *every player is identical, except the goalkeeper; Sweden
and Finland differ only by kit colour and the country name on the back.* So there is one skater mesh and one goalie mesh,
each in two kits.

## Evidence

| Input | Use |
| --- | --- |
| 9 HEIC photos (IMG_2564-2572), Sweden goalie no. 30 | front, back, top, side, underside (mount socket), lying views |
| IMG_2573.mp4 (17 s), goalie | 0-11 s turntable (phone still, figure turned by a finger), then close-ups |
| IMG_2574.mp4 (24 s), Sweden skater no. 21 | 0-11 s turntable, then hand-held close-ups incl. the socket |
| Official overhead (`stiga_se_fi_overhead`) | top views of all 12 figures at the (assumed) preview scale: absolute scale, poses, stick layout |
| Finland team pack (`stiga_ca_team_pack_finland`) | five identical Finland skaters + goalie side by side at one depth: goalie and skater equally tall |

Originals are unchanged and hashed in `references/index.json` (`user_*` entries). Decoded, cropped stills:
`references/derived/players/*.jpg` + `manifest.json` (crop boxes in full-frame px, EXIF, tone mapping;
`npm run players:frames`). Video frames are HLG BT.2020 10-bit, tone-mapped to BT.709 with a fixed filter.

**No photo contains a scale object near the figure** (the tape measure lies far behind it). The photos give
shape and proportions; absolute size comes only from the official overhead, itself at the ASSUMED preview scale.

## Observations (traced)

- **Mount (fixture axis).** Skater: a flared cylindrical socket with a rectangular key bore under the **left**
  skate (the stick side) - the figure stands on it and turns about its axis. Goalie: the same kind of socket
  under the goalie's **right** skate; the left leg ends in a pad block.
- **Skater pose (one mold for all ten skaters).** Upright skating crouch (torso ~30 deg forward), left leg
  planted on the socket, right leg pushed back and out with its skate runner on the ice. Right (upper) hand
  at chest height, left (lower) hand at the hip: **left shot**. All ten skaters in the official overhead
  show the same top-view pose; the team pack shows five identical Finland skaters.
- **Skater stick.** Metal wire through both gloves, bent at the heel into a flattened blade standing on its
  edge on the ice toward the figure's left. Overhead (on the ice, no relief error): heel ~21.9 mm left of the
  axis, blade ~20.2 mm long (E-RD, W-RD, E-C, E-LD; E-LW excluded, blade partly hidden by the goal cage).
- **Goalie.** Blue mask with cage and skin patches behind the straps; yellow/white jersey shoulders and
  chest; blue arm pads; ribbed blue leg pads in front of yellow/white socks; blocker (right hand) with a
  border of small holes and a blue handle peg; catcher (left) at the hip; wide tan stick: paddle from the
  blocker down to a heel between the pads, blade across the front to the goalie's left, longer than the body
  is wide.
- **Uniform.** Kit colour on jersey and socks (Sweden yellow, Finland white); helmet, gloves, pants, boots,
  goalie pads/mask in one blue for both teams (overhead medians of all Finland vs all Sweden blue pixels:
  (19, 89, 142) vs (18, 87, 139)); skin face. Back print: country name arched over the number. On the skater
  its place is read off the user's Sweden no. 21 (two back views through the fitted cameras, agreeing within 0.4 mold
  units): the name just under the collar, centred at y = -1.5, the digits 5.6 units high. Until 2026-12-24 it sat 4.6 mm
  too low (user: "way too low on the players. The goalie looks fine").
- **Numbers** (`data/figure-molds.json` `prints`): official overhead reference variant W-LD 5, W-RD 4, W-C 64,
  W-LW 26, W-RW unread, W-G 31 (low confidence), E-LD 5, E-RD 2, E-C 21, E-LW 92, E-RW 13 (low confidence),
  E-G 30. The user's skater is no. 21 and goalie no. 30 - the same as the reference E-C and E-G.

## How the assets are built

1. `data/figure-molds.json`: which mesh each figure comes from (`mesh_source`), and the shared colours, finish, back
   prints and measurements. No shape numbers live here.
2. `scripts/stl-skater.py` and `scripts/stl-goalie.py` turn the source meshes into the parts of one rigid figure in the
   figure frame (origin = fixture axis on the ice, +x facing, +y the figure's left, z up).
3. `assets/blender/figure_molds.py` -> `build_figures.py` (`npm run blender:figures`): the four assets, the back-print
   decals and the checks (`validation/players/figures-report.json`, `figures-vs-photos.png`, `figures-views.png`).
4. `assets/blender/preview_molds.py` (`npm run players:preview`): `out/figures/{skater,goalie}.npz`, the meshes behind the
   silhouette fits, the contact footprints and the reach of a figure in the NM26 analysis.
5. `scripts/shotlib/export_footprints.py`: the contact footprints (everything below the puck top). Then
   `npm run players:define` writes the contacts and sources into `data/geometry.json`.
6. Scene: `assembly:poses`, `blender:assembly`, `blender:materials`, `blender:appearance`, `remotion:assets`.
7. **Every trace has to be rebuilt after a figure changes** (the traces record the figure hashes and Remotion refuses
   others), then `python3 scripts/verify-trace.py`.

## How well they match the photos

Mean silhouette IoU at cameras fitted per shape (`npm run players:fit`, `players:heldout`, `players:independent`; sheets
`validation/players/{skater,goalie}*-fit.png`):

| View set | Skater | Goalie |
| --- | --- | --- |
| 8 fitting views | 0.932 | 0.929 |
| 11 former held-out views | 0.922 | 0.849 |
| 4 regression frames | 0.904 | 0.841 |

## Goalie measurements (user, 2026-10-01)

Ruler measurements of the actual goalie (`references/user_measurements/goalie-measurements-2026-10-01.png`, source
`user_measurement_2026_10_01_goalie`; uncertainty not stated, so null): overall height **54 mm**, stick blade length
**26 mm**, stick blade height **5.5 mm**. The asset measures 54.04, 26.0 and 5.5 mm
(`npm run players:goalie-dims` -> `validation/players/goalie-dimensions.png`, beside the user's sketch).

## Rest poses

`data/figures/rest-poses.json` holds where the figures stand in the static scene. Six (E-LD, E-RD, E-C, E-LW, W-RD, W-G)
were read off the official overhead in 2026-10; the other six use the hidden-stretch rule at theta 0. The file is fixed
on purpose: traces are checked against figures standing there, so a new figure fit must not move them.

## Limits and open items

- AI review only.
- The skater's size is the STL file's, not a ruler measurement. Useful from the user: one skater's height, blade length
  and height, socket diameter, and the distance from the socket centre to the blade heel.
- Socket bore, blade and wire thickness are assumed (`assume.figure_mold_hidden_details`).
- Jersey numbers are the reference variant's; the user's own set is unknown beyond skater no. 21 and goalie no. 30.
- Rod travel, stops and transfer are unknown.
