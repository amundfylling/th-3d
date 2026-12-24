# Goalie resculpted from the photos (in use)

Source: the user's own 3D Builds artifact "Table hockey goalkeeper" (change note: "Resculpt from the photos. The figure
did not match the photos."), four coloured STL meshes, copied unchanged to `assets/figures/goalie_resculpt/`:
`goalie_blue.stl` (helmet, gear, pads, base), `goalie_yellow.stl` (jersey and socks), `goalie_skin.stl` (hands, face, tan
stick), `goalie_black.stl` (lettering). Base at the origin, faces +X, blade toward +Y, z up, mm.

**Status: in use since 2026-12-23** (user: "It is definitely a better match. Bring it in", then "Use the latest players and
the resculpted goalie"). It is the only goalie in the repository.

## How the asset is made

`scripts/stl-goalie.py` reads the four STLs, splits the skin mesh into head and tan stick and the yellow mesh into jersey
and socks, and measures stick, socket and pads into `data/figures/goalie-resculpt.json`.
`assets/blender/figure_molds.py` joins them into one rigid figure. The sculpt has "SVERIGE 30" moulded into the back; that
relief is filled into the jersey so that both kits can carry their own back print as a decal, like the skaters.
Size: 54.04 mm tall, blade 26.0 x 5.5 mm (the user's ruler: 54, 26, 5.5).

## Match with the photos

Mean silhouette IoU (`scripts/fit-figure-views.py goalie`, cameras refitted per shape). The two older goalies were deleted
on 2026-12-23; their numbers are kept here as the reason for the switch.

| View set | Hand-built (deleted) | Photo-warped (deleted) | Resculpt |
| --- | --- | --- | --- |
| 8 fitting views | 0.858 | 0.915 | **0.929** |
| 11 former held-out views | 0.815 | **0.854** | 0.849 |
| 4 regression frames | 0.812 | 0.834 | **0.841** |

Silhouettes do not see inside the outline (mask face, chest, pad fronts). Main artifacts:
`validation/players/goalie-fit.png`, `validation/players/figures-vs-photos.png`, `validation/players/goalie-dimensions.png`.

## Effect on the puck and the traces

The goalie's contact footprint (everything below the 12 mm puck top) grew from 340 to 406 mm2. All ten saved traces were
rebuilt against it and pass `scripts/verify-trace.py`:

| Trace | Change |
| --- | --- |
| Edwall goal 2 | the shot clipped the new goalie by 0.45 mm; the centre's hidden lunge and turn were refitted (same objective and bounds). The puck now passes without touching the goalie, and the shovel's impact fell from 469 to 31 mm/s |
| Shovel #17 | puck unchanged; the goalie is turned 9.5 degrees further, because its rotation is read from the paddle in the recording and the paddle sits differently on this figure |
| spjass | the free shot window is a little different: the assumed shot direction moves 1.6 degrees and the puck crosses the line at y 25.8 mm (was 28.6) |
| Defence | the blocked lanes end up to 1.2 mm further |
| Shovel v3 | puck within 0.01 mm |
| Näcka, IKV, Hjerpefinte, Edwall goals 3 and 4 | unchanged |

The NM26 pass analysis reads the figures' reach from the figure meshes; it was not rerun. The trained broadcast trackers
were trained on renders of the older figures and were not retrained.
