# Skater from the Thingiverse STL (in use)

User request (2026-10-12): use the STL files of a STIGA table-hockey player that the user found on Thingiverse to make
the skater in the 3D model as accurate as possible.

Source: `references/models/thingiverse-6898521/STIGA HOCKEY PLAYER - 6898521.zip` (index id
`thingiverse_6898521_stiga_hockey_player`). "STIGA HOCKEY PLAYER" by **MAVRIS**, https://www.thingiverse.com/thing:6898521,
licence **CC BY-SA**. The zip holds a body STL (19 854 triangles, one closed watertight shell, 56.85 mm tall in file
units) and a separate round printable stick. The derived assets `assets/figures/skater_*` are under the same licence
and must keep this attribution (`assets/figures/skater_LICENSE.txt`).

**Status: in use since 2026-10-12** (user: "Switch now"; "Use the latest players", 2026-12-23). It is the only skater in
the repository: `assets/figures/skater_{SWE,FIN}`, the contact shapes in `data/geometry.json`, the contact footprints, the
traces and the videos all use it. AI review only.

## Match with the photos

Mean silhouette IoU 0.932 (8 fitting views), 0.922 (11 former held-out views) and 0.904 (4 regression frames). The STL is
the same mold as the user's skater no. 21: same pose, left shot, left boot on the socket, right leg pushed back.
Main artifact: `validation/players/figures-vs-photos.png` (camera-matched renders beside the photos).

## Size (user decision 2026-10-12)

The user chose the STL file's own size: **56.85 mm** tall (ice to helmet top), file mm = asset mm (k = 1.19154 mm per
mold unit). It is not a ruler measurement of the user's skater. Checks: the overhead fit rerun with the STL shape gives
57.4 mm (k 1.2027, ASSUMED preview scale), the catalog says approx.
57 mm; the measured goalie is 54 mm.

## Method

1. **Placement** (`data/figures/skater-stl.json`, alignment; done once, kept as data): axis = centre of the STL's round
   base disc (the mount socket), underside at z = 0, a uniform scale and a 30.0 degree yaw into the figure frame.
2. **Stick**: the wire stick keeps the traced blade in **mm** (heel (3.24, 22.71), toe (2.38, 43.47), height 3.24 mm, from
   the official overhead); the shaft top sits in the upper glove. A metal runner lies under the right boot. The STL's own
   round printable stick is not used.
3. **Paint** (`scripts/stl-skater.py paint`): kit, blue or skin per triangle of the once-subdivided body, voted from 21
   turntable frames at the fitted cameras -> `data/figures/skater-stl-paint.json`, `validation/players/paint-check.png`.
4. **Finish** (2026-12-23, after the user wrote "the players look off"; `surface()` in `scripts/stl-skater.py`):
   - the sculpt's lumps are smoothed. No point moves more than 0.6 mm, the face is smoothed far less, creases where
     smoothing would fold the surface (the glove cuff's mouth) are held, and nothing below 13 mm moves, so the part the puck can touch is unchanged (the contact footprint is identical);
   - small stray colour islands are dropped;
   - the mesh is cut along a smooth line where two colours meet, so borders no longer follow the triangles.

## Known defects (AI review)

- Fine moulded details (glove ridges, lettering relief) are not in the sculpt.
- The socket's key bore is not modelled (hidden underside).

## Switch to this skater (2026-10-12): what changed in the traces

| Trace | Result with the STL skater | Change |
| --- | --- | --- |
| Shovel #17 (accepted) | passes; W-C skate exception still 2.05 mm (max 2.7) | none |
| spjass, defence, Hjerpefinte v1, Edwall goal 2 | pass | none |
| Näcka | the shot hit the goalie's stick | lunge ends 44.0 mm up the slot (slot end allows 44.1), turn back 8 deg less; goal at y -28.1 (window -28.7) |
| IKV v2 | reception sent the puck off line; the longer blade met the puck early and hard | LW reception turn 240 ms (was 200); RW slides 18 ms earlier at 562 mm/s, faces 192 deg, turns 192 -> 293 deg in 120 ms (search over five values); window 2.45 s; LW push peak 190 mm/s (was 93; rule 500), shot 472 mm/s, boards 288 mm/s; wide and replay cameras raised (the taller wing hid the puck) |
| Edwall goals 3 and 4 | no goal | refitted (`--fit pass`, `--fit shot`; goal 3 needed a larger search: shot maxiter 60, popsize 15) |

IKV's engine port (`moves/invers-kryssar-velodrom/move.json`) follows the same values and still reproduces the trace
exactly. Not rechecked: IKV v3 (PR #9) and Hjerpefinte v2 (PR #12) on their own branches, and the NM26 analysis (it reads
`out/figures/skater.npz` reach; not rebuilt).
