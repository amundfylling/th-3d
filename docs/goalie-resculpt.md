# Goalie resculpted from the photos (2026-12-22, PROPOSED, not in use)

Source: the user's own 3D Builds artifact "Table hockey goalkeeper" (change note: "Resculpt from the photos. The figure
did not match the photos."), four coloured STL meshes. They are copied unchanged to `assets/figures/goalie_resculpt/`:
`goalie_blue.stl` (helmet, gear, pads, base), `goalie_yellow.stl` (jersey), `goalie_skin.stl` (hands, face, tan stick),
`goalie_black.stl` (lettering). Frame as in the artifact: base at the origin, faces +X, blade toward +Y, z up, mm;
bounds x -10.58..13.58, y -12.73..34.15, z 0..54.04 (the measured 54 mm figure height holds).

**Status: PROPOSED, NOT in use.** `assets/figures/goalie_*`, the goalie contact shapes in `data/geometry.json`, the
footprints, the traces and the videos are unchanged. A switch needs the steps in docs/goalie-warp.md ("Switch") and a
recheck of every trace under the contact-physics and slide rules; nobody has asked for it. AI review only.

## Score against the photos

Mean silhouette IoU with `scripts/fit-figure-views.py goalie --reuse` (the docs/goalie-warp.md procedure; cameras refitted
from the stored ones for each shape; npz in mold units, see `scripts/goalie-resculpt-to-npz.py`). Files:
`validation/players/resculpt/`; the current and warped numbers are the stored ones in `validation/players/warp/`.

| View set | Current | Warped | Resculpt |
| --- | --- | --- | --- |
| 8 fitting views | 0.858 | 0.915 | **0.929** |
| 11 former held-out views | 0.815 | **0.854** | 0.849 |
| 4 regression frames | 0.812 | 0.834 | **0.841** |

Reading: the resculpt is clearly better than the current goalie everywhere, and about equal to the warped goalie. It is
better on the 8 fitting views (+0.014; the warp was fitted to those, the resculpt was not known to be), on side and
turntable-back frames (video-t05.00 +0.03, photo-side +0.02) and on the lying/top photos, worse on video-t02.50,
video-t10.00, photo-top and video-t03.75 (about -0.03 each; the same blurred turntable frames with a finger). With a
difference this small, the per-view cameras are as much noise as the shape.

Caveats: the skin STL merges hands, face and the tan stick, so for finger views (warm pixels dropped) the resculpt
loses its stick while the others keep a small stick; this slightly flatters the others, not the resculpt. Silhouettes do
not see inside the outline (mask face, chest, pad fronts). The four scoring runs took about 50 min on 4 cores because the
STLs are dense (177k triangles).

Rebuild the scoring mesh: `python3 scripts/goalie-resculpt-to-npz.py out.npz`, then
`python3 scripts/fit-figure-views.py goalie --mesh out.npz --out DIR --reuse [--heldout|--independent]`
(copy `validation/players/warp/goalie*-fit.json` into DIR first to start from the stored cameras).

Main artifact: `validation/players/resculpt/goalie-fit.png` (photo | red = photo only, blue = model only | render).
