"""Convert the four resculpt STL parts (assets/figures/goalie_resculpt/) into the npz that scripts/fit-figure-views.py scores.

    python3 scripts/goalie-resculpt-to-npz.py OUT.npz
The STLs are in mm (base at the origin, figure faces +X, blade toward +Y, z up). The scoring meshes are in mold units
(mm / 1.14219, the goalie scale k), so the vertices are divided by k. Vertices are welded (the STLs are unindexed).
Labels: blue gear -> blue, yellow jersey + black lettering -> kit, skin part (hands, face, tan stick) -> skin.
"""
import struct
import sys
from pathlib import Path

import numpy as np

K = 1.14219
KEYS = ["kit", "blue", "skin", "stick_metal", "stick_tan", "socket_bore"]
D = Path(__file__).resolve().parents[1] / "assets" / "figures" / "goalie_resculpt"


def read_stl(path):
    b = path.read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3).astype(float)


V, T, L, o = [], [], [], 0
for part, lab in [("blue", 1), ("yellow", 0), ("black", 0), ("skin", 2)]:
    v = read_stl(D / f"goalie_{part}.stl")
    V.append(v)
    T.append(np.arange(len(v)).reshape(-1, 3) + o)
    L += [lab] * (len(v) // 3)
    o += len(v)
V, T = np.vstack(V) / K, np.vstack(T)
_, idx, inv = np.unique(np.round(V * 1e4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
np.savez(sys.argv[1], verts=V[idx], tris=inv.reshape(-1)[T], labels=np.array(L), keys=np.array(KEYS))
