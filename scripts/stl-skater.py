"""Skater body from the Thingiverse STL (thing:6898521, MAVRIS, CC BY-SA) in the mold frame (docs/skater-stl.md).

    node scripts/py.ts scripts/stl-skater.py paint    # colour regions; needs scipy and OpenCV

The alignment, the scale, the wire stick and the runner are data (data/figures/skater-stl.json). They were fitted once, in
October 2026, against the first hand-built skater, which is no longer in the repository (last version: git 1a05c4d).
paint: kit / blue / skin per triangle of the once-subdivided body, voted from the user's turntable frames at the cameras
  fitted to the STL (painter's z-buffer, weight = facing), skin only on the head, unseen triangles filled from
  neighbours, then smoothed. Writes data/figures/skater-stl-paint.json and validation/players/paint-check.png.
surface: the body as the assets use it: hand-sculpt lumps smoothed, colour borders cut as smooth curves.
"""
import base64
import json
import math
import struct
import sys
import zipfile
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figure_views as fv  # noqa: E402

REPO = fv.REPO
ZIP = REPO / "references" / "models" / "thingiverse-6898521" / "STIGA HOCKEY PLAYER - 6898521.zip"
BODY = "files/STIGA_HOCKEY_PLAYER.stl"
SPEC_JSON = REPO / "data" / "figures" / "skater-stl.json"
PAINT_JSON = REPO / "data" / "figures" / "skater-stl-paint.json"
OUT = REPO / "out" / "figures"
VAL = REPO / "validation" / "players"
SMOOTH_ITERS = 20
SKIN_MIN_Z = 36.0  # mold units: skin (face) only on the head


def load_stl(name=BODY):
    """Binary STL from the reference zip -> (unique vertices, triangles)."""
    d = zipfile.ZipFile(ZIP).read(name)
    n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    v, inv = np.unique(a["v"].reshape(-1, 3).astype(float).round(5), axis=0, return_inverse=True)
    return v, inv.reshape(-1, 3).astype(np.int32)


def load_spec():
    return json.loads(SPEC_JSON.read_text())


def to_mold(v, src):
    """File mm -> mold units with the alignment in data/figures/skater-stl.json."""
    a = src["alignment"]
    p = v - np.array(a["axis_file_mm"])
    p = np.c_[-p[:, 1], p[:, 0], p[:, 2]]  # file -y (the figure's facing) -> +x
    c, s = math.cos(math.radians(a["yaw_deg"])), math.sin(math.radians(a["yaw_deg"]))
    return a["scale_mold_units_per_file_mm"] * p @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T


def subdivide(V, T):
    """Midpoint subdivision (each triangle -> 4, shape unchanged): finer colour boundaries."""
    E, V = {}, list(map(tuple, V))
    out = []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in E:
            E[k] = len(V)
            V.append(tuple((np.array(V[a]) + np.array(V[b])) / 2))
        return E[k]
    for a, b, c in T:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    return np.array(V), np.array(out, np.int32)


def stick_mesh(s):
    """A wire stick spec (shaft polyline + blade, mold units) as a coarse silhouette mesh (boxes)."""
    vs, ts = [], []

    def box(a, b, w, h0, h1):
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        d /= np.linalg.norm(d)
        n = np.cross(d, [0, 0, 1.0])
        n = n / (np.linalg.norm(n) + 1e-12) * w / 2
        up = np.cross(n, d)
        up = up / (np.linalg.norm(up) + 1e-12)
        o = len(vs)
        for p in (a, b):
            for sx, sz in ((-1, h0), (1, h0), (1, h1), (-1, h1)):
                vs.append(p + sx * n + sz * up)
        for f in ((0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)):
            ts.append([o + i for i in f])
    sh = s["shaft"]
    for a, b in zip(sh[:-1], sh[1:]):
        box(a, b, 2 * s["shaft_r"], -s["shaft_r"], s["shaft_r"])
    h, t = s["blade"]
    box([h[0], h[1], s["blade_h"] / 2], [t[0], t[1], s["blade_h"] / 2], s["blade_t"], -s["blade_h"] / 2, s["blade_h"] / 2)
    return np.array(vs), np.array(ts, np.int32)


def write_npz(spec, stick):
    """out/figures/skater-stl.npz: STL body (mold units) + a wire stick, labelled like preview_molds.py (for the fits)."""
    keys = ["kit", "blue", "skin", "stick_metal", "stick_tan", "socket_bore"]
    v, t = load_stl()
    P = to_mold(v, spec)
    sv, st = stick_mesh(stick)
    lab = np.r_[np.full(len(t), keys.index("kit")), np.full(len(st), keys.index("stick_metal"))].astype(np.int8)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / "skater-stl.npz", verts=np.r_[P, sv], tris=np.r_[t, st + len(P)], labels=lab, keys=np.array(keys))
    return P


def paint_classes(rgb):
    """Colour classes for painting: wider than fv.colour_classes (which are tuned for clean silhouettes) so that shaded
    yellow (lower back, under the arms) and the face still vote; hues as in figure_views.py."""
    import cv2
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(int)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    blue = (h >= 95) & (h <= 128) & (s >= 70) & (v >= 40)
    yellow = (h >= 15) & (h <= 35) & (s >= 80) & (v >= 50)
    warm = ((h <= 14) | (h >= 170)) & (s >= 50) & (v >= 70)
    return blue, yellow, warm


def fitted_cameras():
    cams = {}
    for f in ("skater-fit", "skater-heldout-fit", "skater-independent-fit"):
        cams.update(json.loads((VAL / f"{f}.json").read_text())["views"])
    return cams


def paint(min_iou=0.85):
    import cv2
    write_npz(load_spec(), load_spec()["stick"])
    v, t = load_stl()
    V, T = subdivide(to_mold(v, load_spec()), t)
    d = np.load(OUT / "skater-stl.npz")
    keys = [str(k) for k in d["keys"]]
    SV, ST = d["verts"][len(v):], d["tris"][len(t):] - len(v)
    AV, AT = np.r_[V, SV], np.r_[T, ST + len(V)]
    tri = V[T]
    cen = tri.mean(1)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    votes = np.zeros((len(T), 3))  # kit, blue, skin
    used = []
    for vid, fit in fitted_cameras().items():
        if fit["iou"] < min_iou:
            continue
        it = fv.MANIFEST[vid]
        im = np.asarray(Image.open(REPO / it["file"]).convert("RGB"))
        s = 1000 / max(im.shape[:2])
        im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
        p = fit["params"]
        uv, z = fv.project(AV, p, fv.TARGET["skater"], it["full_size_px"], it["crop_box_px"], s)
        _R, C, _f = fv.camera(p, fv.TARGET["skater"])
        buf = np.zeros((*im.shape[:2], 3), np.uint8)
        pts = np.round(uv[AT] * 4).astype(np.int32)
        for i in np.argsort(-z[AT].mean(1)):  # painter's algorithm, far to near
            c = int(i) + 1
            cv2.fillPoly(buf, [pts[i]], (c & 255, (c >> 8) & 255, (c >> 16) & 255), shift=2)
        ids = buf[..., 0].astype(int) + (buf[..., 1].astype(int) << 8) + (buf[..., 2].astype(int) << 16) - 1
        blue, yellow, warm = paint_classes(im)
        cls = np.full(ids.shape, -1)
        cls[yellow], cls[blue], cls[warm] = 0, 1, 2
        view = cen - C
        view /= np.linalg.norm(view, axis=1, keepdims=True)
        facing = np.clip(-(nrm * view).sum(1), 0, 1)
        m = (ids >= 0) & (ids < len(T)) & (cls >= 0)
        np.add.at(votes, (ids[m], cls[m]), facing[ids[m]])
        used.append(vid)
    votes[cen[:, 2] < SKIN_MIN_Z, 2] = 0
    nbs = [[] for _ in range(len(T))]
    E = {}
    for i, tr in enumerate(T):
        for a, b in ((tr[0], tr[1]), (tr[1], tr[2]), (tr[2], tr[0])):
            k = (min(a, b), max(a, b))
            if k in E:
                nbs[i].append(E[k])
                nbs[E[k]].append(i)
            else:
                E[k] = i
    nbs = [np.array(n, int) for n in nbs]
    tot = votes.sum(1)
    lab = np.where(tot > 0.5, votes.argmax(1), -1)
    unseen = int((lab < 0).sum())
    while (lab < 0).any():  # fill unseen triangles from labelled neighbours
        new = lab.copy()
        for i in np.nonzero(lab < 0)[0]:
            c = lab[nbs[i]]
            c = c[c >= 0]
            if len(c):
                new[i] = np.bincount(c, minlength=3).argmax()
        if (new == lab).all():
            new[new < 0] = 1
        lab = new
    pr = votes / (tot[:, None] + 1e-9)
    for _ in range(SMOOTH_ITERS):  # smoothing: own vote share + neighbourhood majority
        oh = np.eye(3)[lab]
        sc = 0.6 * pr + np.stack([oh[n].mean(0) for n in nbs])
        sc[cen[:, 2] < SKIN_MIN_Z, 2] = -1
        lab = sc.argmax(1)
    names = ["kit", "blue", "skin"]
    PAINT_JSON.write_text(json.dumps({
        "schema": "skater-stl-paint/1",
        "description": "Colour region per triangle of the once-midpoint-subdivided STL body (scripts/stl-skater.py paint), in subdivision order: "
                       "0 = kit, 1 = blue, 2 = skin. Base64 of zlib-compressed uint8.",
        "status": "traced", "source_views": used, "min_camera_iou": min_iou, "triangles": int(len(T)),
        "unseen_triangles_filled": unseen, "counts": {n: int((lab == i).sum()) for i, n in enumerate(names)},
        "labels_b64_zlib": base64.b64encode(zlib.compress(lab.astype(np.uint8).tobytes(), 9)).decode()}, indent=1) + "\n")
    # check sheet: photo | painted STL at the fitted camera
    lk = {"kit": keys.index("kit"), "blue": keys.index("blue"), "skin": keys.index("skin")}
    labels = np.r_[np.array([lk[names[i]] for i in lab]), np.full(len(ST), keys.index("stick_metal"))].astype(np.int8)
    tiles = []
    cams = fitted_cameras()
    for vid in ("skater-video-t00.00", "skater-video-t03.00", "skater-video-t07.25", "skater-video-t10.75",
                "skater-video-t13.25", "skater-video-t08.50", "skater-video-t05.25", "skater-video-t01.10"):
        rgb, s, crop, full = fv.load_view(vid, 420)
        col = fv.shaded_render(AV, AT, labels, keys, cams[vid]["params"], fv.TARGET["skater"], rgb.shape[:2], full, crop, s)
        tiles.append(np.concatenate([rgb, col], 1))
    H, W = max(x.shape[0] for x in tiles), max(x.shape[1] for x in tiles)
    sheet = np.zeros((H * 4, W * 2, 3), np.uint8)
    for i, x in enumerate(tiles):
        sheet[(i // 2) * H:(i // 2) * H + x.shape[0], (i % 2) * W:(i % 2) * W + x.shape[1]] = x
    VAL.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet).save(VAL / "paint-check.png")
    print("paint", {n: int((lab == i).sum()) for i, n in enumerate(names)}, "unseen", unseen, "views", len(used))


def paint_labels():
    """Per-triangle colour region names of the subdivided STL body (data/figures/skater-stl-paint.json)."""
    d = json.loads(PAINT_JSON.read_text())
    return np.frombuffer(zlib.decompress(base64.b64decode(d["labels_b64_zlib"])), np.uint8)


# ---- Surface for the assets: smoothed sculpt marks and clean colour borders (2026-12-23) -----------------------
SMOOTH = {"passes": 120, "lam": 0.6, "mu": -0.61, "keep_below_mm": 13.0, "full_above_mm": 18.0, "face_weight": 0.1, "max_move_mm": 0.6, "fold_cos": 0.3, "fold_rounds": 12}  # Taubin; the puck is 12 mm high
PAINT_BLUR = {"passes": 14, "min_island_mm2": 6.0}


def _vertex_average(V, T):
    """Sparse matrix: each vertex -> the mean of its edge neighbours."""
    from scipy.sparse import coo_matrix, diags
    e = np.r_[T[:, :2], T[:, 1:], T[:, [2, 0]]]
    e = np.r_[e, e[:, ::-1]]
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2).tocsr()
    A.data[:] = 1
    return diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A


def _face_normals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)


def smooth_shape(V, T, k, lab):
    """Taubin smoothing (no shrinkage) of the hand-sculpted lumps. Everything the puck can touch (below keep_below_mm) keeps
    its exact shape, so contacts and traces do not depend on it."""
    s = SMOOTH
    A = _vertex_average(V, T)
    w = np.clip((V[:, 2] * k - s["keep_below_mm"]) / (s["full_above_mm"] - s["keep_below_mm"]), 0, 1)[:, None]
    face = np.zeros((len(V), 1))  # the face keeps its features
    face[np.unique(T[lab == 2])] = 1
    for _ in range(6):
        face = A @ face
    w = w * (1 - (1 - s["face_weight"]) * np.clip(face, 0, 1))
    n0, lim = _face_normals(V, T), s["max_move_mm"] / k
    for _ in range(s["fold_rounds"]):
        P = V.copy()
        for _ in range(s["passes"]):
            for f in (s["lam"], s["mu"]):
                P = P + f * w * (A @ P - P)
        D = P - V
        d = np.linalg.norm(D, axis=1, keepdims=True)
        P = V + D * np.tanh(d / lim) * lim / (d + 1e-12)
        # smoothing folds the surface inside narrow creases (the mouth of the glove cuff): hold those triangles, try again
        fold = (n0 * _face_normals(P, T)).sum(1) < s["fold_cos"]
        if not fold.any():
            return P
        hold = np.zeros((len(V), 1))
        hold[np.unique(T[fold])] = 1
        for _ in range(2):
            hold = np.maximum(hold, (A @ hold > 0) * 1.0)
        for _ in range(3):  # a soft edge, so that the held part does not stand out
            hold = np.maximum(hold, A @ hold)
        w = w * (1 - hold)
    raise RuntimeError(f"smoothing still folds {fold.sum()} triangles")


def _drop_islands(V, T, lab, k):
    """Colour patches smaller than min_island_mm2 take the colour around them."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    lab = lab.copy()
    e = np.sort(np.r_[T[:, :2], T[:, 1:], T[:, [2, 0]]], 1)
    f = np.tile(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, f = e[o], f[o]
    same = (e[1:] == e[:-1]).all(1)
    a, b = f[:-1][same], f[1:][same]
    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2 * k * k
    for _ in range(4):
        m = lab[a] == lab[b]
        n, c = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), (len(T),) * 2), directed=False)
        small = np.bincount(c, area, n) < PAINT_BLUR["min_island_mm2"]
        if not small.any():
            break
        votes = np.zeros((n, 3))
        x = ~m
        np.add.at(votes, (c[a[x]], lab[b[x]]), 1)
        np.add.at(votes, (c[b[x]], lab[a[x]]), 1)
        hit = small[c] & (votes[c].sum(1) > 0)
        lab[hit] = votes.argmax(1)[c[hit]]
    return lab


def cut_borders(V, T, lab, k):
    """Colour borders as smooth curves: the per-triangle regions become blurred per-vertex shares, and every triangle that a
    border crosses is split along it. New vertices lie on existing edges or faces, so the shape does not change."""
    lab = _drop_islands(V, T, lab, k)
    A = _vertex_average(V, T)
    F, n = np.zeros((len(V), 3)), np.zeros(len(V))
    for j in range(3):
        np.add.at(F, (T[:, j], lab), 1)
        np.add.at(n, T[:, j], 1)
    F /= n[:, None]
    for _ in range(PAINT_BLUR["passes"]):
        F = 0.5 * F + 0.5 * (A @ F)
    L = F.argmax(1)
    verts, cut = list(map(tuple, V)), {}

    def crossing(a, b):
        key = (min(a, b), max(a, b))
        if key not in cut:
            a, b = key
            da, db = F[a, L[a]] - F[a, L[b]], F[b, L[b]] - F[b, L[a]]
            t = min(max(da / (da + db + 1e-12), 0.02), 0.98)
            cut[key] = len(verts)
            verts.append(tuple(V[a] + t * (V[b] - V[a])))
        return cut[key]
    tris, labs = [], []
    for a, b, c in T.tolist():
        la, lb, lc = L[a], L[b], L[c]
        if la == lb == lc:
            tris.append((a, b, c)); labs.append(la)
        elif la != lb and lb != lc and lc != la:
            ab, bc, ca = crossing(a, b), crossing(b, c), crossing(c, a)
            m = len(verts)
            verts.append(tuple((np.array(verts[ab]) + verts[bc] + verts[ca]) / 3))
            for p, q, r in ((a, ab, ca), (b, bc, ab), (c, ca, bc)):
                tris += [(p, q, m), (p, m, r)]; labs += [L[p]] * 2
        else:
            while not (L[b] == L[c] != L[a]):  # rotate: a is the odd one out
                a, b, c = b, c, a
            ab, ca = crossing(a, b), crossing(c, a)
            tris += [(a, ab, ca), (ab, b, c), (ab, c, ca)]; labs += [L[a], L[b], L[b]]
    return np.array(verts), np.array(tris, np.int32), np.array(labs)


def surface(spec, finished=True):
    """(vertices in mold units, triangles, colour region per triangle) of the skater body: with the sculpt marks smoothed and
    the colour borders cut clean, or the raw sculpt."""
    v, t = load_stl()
    V, T = subdivide(to_mold(v, spec), t)
    lab = paint_labels()
    assert len(lab) == len(T), "paint labels do not match the subdivided STL; rerun scripts/stl-skater.py paint"
    k = spec["scale"]["k_mm_per_mold_unit"]
    return cut_borders(smooth_shape(V, T, k, lab), T, lab.astype(int), k) if finished else (V, T, lab)


if __name__ == "__main__":
    {"paint": paint}[sys.argv[1]]()
