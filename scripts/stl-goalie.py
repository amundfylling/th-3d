"""The goalie: the user's sculpt from the photos (four STLs in assets/figures/goalie_resculpt/, docs/goalie-resculpt.md) in the
mold frame, and the numbers other steps read from it.

    node scripts/py.ts scripts/stl-goalie.py      # rewrites data/figures/goalie-resculpt.json

The files are in mm in the figure frame already (origin = fixture axis on the ice, +x facing, +y the figure's left). Mold units =
mm / K, so the fitted photo cameras and the back-print projector keep their meaning. Colours: blue, yellow (kit) and skin are
separate files; the tan stick is the lower of the two bodies in the skin file. The black file is the moulded lettering of the
Sweden no. 30: it closes the jersey's letter pockets (figure_molds.goalie_jersey) and the back print is drawn per player instead.
"""
import json
import struct
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
DIR = REPO / "assets" / "figures" / "goalie_resculpt"
SPEC_JSON = REPO / "data" / "figures" / "goalie-resculpt.json"
K = 1.14219  # mm per mold unit (measured height 54 mm / the first mold's height; kept so the photo cameras stay valid)


def read_stl(name):
    """Unique vertices (mm) and triangles of one part file."""
    b = (DIR / f"goalie_{name}.stl").read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    v, inv = np.unique(a["v"].reshape(-1, 3).astype(float).round(4), axis=0, return_inverse=True)
    t = inv.reshape(-1, 3).astype(np.int32)
    return v, t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]


def bodies(v, t):
    """The connected bodies of a part file, lowest first."""
    parent = np.arange(len(v))
    while True:  # label propagation with pointer jumping
        m = parent[t].min(1)
        new = parent.copy()
        for j in range(3):
            np.minimum.at(new, t[:, j], m)
        new = new[new]
        if (new == parent).all():
            break
        parent = new
    out = []
    for r in np.unique(parent):
        idx = np.nonzero(parent == r)[0]
        remap = np.full(len(v), -1)
        remap[idx] = np.arange(len(idx))
        out.append((v[idx], remap[t[parent[t[:, 0]] == r]].astype(np.int32)))
    return sorted(out, key=lambda p: p[0][:, 2].min())


def parts():
    """name -> (vertices in mold units, triangles, material key)."""
    stick, head = bodies(*read_stl("skin"))
    socks, jersey = bodies(*read_stl("yellow"))
    p = {"gear": (*read_stl("blue"), "blue"), "socks": (*socks, "kit"), "jersey": (*jersey, "kit"),
         "lettering": (*read_stl("black"), "kit"), "head": (*head, "skin"), "stick": (*stick, "stick_tan")}
    return {n: (v / K, t, k) for n, (v, t, k) in p.items()}


def measure():
    """Stick, socket and pads (mold units) read off the meshes."""
    P = parts()
    s = P["stick"][0] * K
    h = float(s[s[:, 1] > 28][:, 2].max())  # plank height at the toe
    front = np.array([s[abs(s[:, 1] - y) < 0.6][:, 0].max() for y in (14.0, 32.0)])  # front face of the plank, plan view
    d = np.array([front[1] - front[0], 18.0])
    d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]])  # toward the goalie
    toe_y = float(s[:, 1].max())
    toe_front = np.array([front[1] + (toe_y - 32.0) * d[0] / d[1], toe_y])
    t = s[s[:, 1] > toe_y - 0.8]
    thick = float(((t[:, :2] - toe_front) @ n).max())
    toe = toe_front + n * thick / 2
    heel = toe - d * 26.0  # measured blade length (data/figure-molds.json measurements)
    top = s[s[:, 1] < 1.0]
    b = P["gear"][0] * K
    disc = b[(b[:, 2] < 0.05) & (b[:, 1] < 6.4)]
    low = b[b[:, 2] < 3.0]
    left, right = low[(low[:, 1] > 6.7) & (low[:, 0] > 0)], low[(low[:, 1] < 6.7) & (low[:, 0] > 0)]

    def pad(q):
        lo, hi = q[:, :2].min(0), q[:, :2].max(0)
        lo[0] = 0.0
        return {"centre": [round(float(c), 3) for c in (lo + hi) / 2 / K], "half_size": [round(float(c), 3) for c in (hi - lo) / 2 / K]}
    u = lambda p: [round(float(c) / K, 4) for c in p]
    return {"stick": {"blade": [u(heel), u(toe)], "blade_h": round(h / K, 4), "blade_t": round(thick / K, 4),
                      "paddle": [u(top.mean(0)), u([*heel, 0.75 * h])],
                      "note": "Plank centre line: front face at y 14 and 32 mm, half the thickness in; heel = toe minus the measured 26 mm along it."},
            "socket": {"r_bottom": round(float(np.percentile(np.hypot(disc[:, 0], disc[:, 1]), 90)) / K, 3),
                       "note": "Round foot of the right boot on the ice, centred on the fixture axis; the key bore is not modelled."},
            "pad_footprint": {"pad_l": pad(left), "pad_r": pad(right), "note": "Front half (x > 0) of each boot and pad below 3 mm."},
            "height_mm": round(float(max(v[:, 2].max() for v, _, _ in P.values()) * K), 3)}


if __name__ == "__main__":
    spec = {"schema": "goalie-resculpt/1",
            "description": "Goalie from the user's sculpt (scripts/stl-goalie.py) in the mold frame: origin = fixture axis on the ice, +x facing, "
                           "+y the figure's left; mold units x scale.k_mm_per_mold_unit = mm.",
            "source": {"path": "assets/figures/goalie_resculpt", "attribution": "the user's 3D Builds artifact 'Table hockey goalkeeper' ('Resculpt from the photos')",
                       "status": "traced", "note": "In use since 2026-12-23 (user: 'Use the latest players and the resculpted goalie')."},
            "scale": {"k_mm_per_mold_unit": K, "status": "measured", "source_id": "user_measurement_2026_10_01_goalie",
                      "note": "File mm = asset mm. The sculpt's height agrees with the user's ruler (54 mm) within 0.04 mm."},
            **measure()}
    SPEC_JSON.write_text(json.dumps(spec, indent=1) + "\n")
    print(json.dumps(spec, indent=1))
