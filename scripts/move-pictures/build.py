"""Move pictures: the puck.no move pictures recreated on our rink (docs/move-pictures.md).

    python3 scripts/move-pictures/build.py [ids...]           -> out/move-pictures/jobs.json + <id>-geometry.json
    node scripts/move-pictures/render.ts [ids...]              -> out/move-pictures/<id>-base.png (tilted 3D still)
    python3 scripts/move-pictures/build.py --draw [ids...]     -> validation/move-pictures/<id>.png

Reads data/move-pictures/<id>.json (contacts and arrows read off the puck.no picture, or a saved trace) and
data/move-pictures/formation.json (where the other figures stand). A contact made by a figure is snapped to that
figure's blade: the figure is turned to face where the puck goes next (the front of the blade pushes it) and moved
along its slot until the blade is as close as it gets to the picture's point. The arrows are illustrations like the
puck.no ones, not a checked trace (no contact or slide check).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[2]
G = json.loads((REPO / "data/geometry.json").read_text())
HW = json.loads((REPO / "validation/12-hardware-report.json").read_text())
ASM = {f["player_id"]: f for f in json.loads((REPO / "validation/16-assembly-poses.json").read_text())["figures"]}
FORM = json.loads((REPO / "data/move-pictures/formation.json").read_text())
OUT = REPO / "out/move-pictures"
VAL = REPO / "validation/move-pictures"
R = G["puck"]["diameter"]["value"] / 2
BLADE_MID = np.array([2.8, 33.1])  # skater blade middle, local mm (scripts/ikv-sketch.py)
# Named puck grips, puck centre in skater local mm (x forward, y to the stick side), checked against the skater footprint
# (data/figures/contact-footprints.json, puck radius 12.7 mm): each touches the figure with at most 0.25 mm gap and no
# overlap. User review 2026-11-27: the heel groove is the pocket between the skate and the heel of the stick, the puck
# touching only those two (a puck through the stick is wrong); a pass from the right wing is caught on the figure's back.
# Second review 2026-11-27: "heel" is the heel of the skate: the heel groove is the pocket between the left boot and the
# heel of the right foot (pushed back), behind the figure; on a carry about 10% of the puck lies over the slot.
GRIPS = {
    "heel": [-20.0, -0.75],  # heel groove: touches the left boot and the heel of the right foot
    "stick": [17.7, 18.0],  # stick groove: in front of the stick, next to the skate (ASSUMED)
    "toe": [8.7, -19.5],    # toe groove: in front, touching the skate and the toe of the right foot (user rule 2026-11-30)
    "blade": [15.8, 33.1],  # in front of the blade middle (ASSUMED)
    "back": [-19.9, 0.0],   # back catch: straight behind the figure, touching the back of the skate
}
# Heel-groove carry (user review 2026-11-27): the figure is turned so the stick points about 45 deg forward toward the
# right boards (theta -135 for the white end), the puck in front of it in the heel groove.
# The toe groove lies 66 deg to the right of straight ahead; turning the figure 66 deg puts the puck straight ahead on the
# slot (user 2026-11-30: "almost like the draft, but the player slightly rotated").
TOE_THETA = 66.0
HEEL_CARRY_THETA = -140.0  # puck centre 13.4 mm left of the slot line: about 2.5 mm of it over a ~7 mm wide slot
HOME = {"W": 0.0, "E": 180.0}
GX, GY = HW["goal"]["placement_mm"]["E"]
BOARD = np.array(G["board"]["inner_boundary"]["world"]["points_mm"], float)
# Camera (user's choice 2026-10-13, angle 2 of docs/move-pictures.md): overhead tilted 20 deg toward the attackers' end,
# attacking goal up. The view frames the world rectangle x (bottom to top) by y (+-254 mm, the housing) at the ice.
TILT_DEG = 20.0
VIEWS = {"half": {"x": (68.0, 446.0), "y": (-254.0, 254.0), "dist_mm": 1050.0, "height_px": 1100},
         "deep": {"x": (0.0, 446.0), "y": (-254.0, 254.0), "dist_mm": 1150.0, "height_px": 1180},
         "mid": {"x": (-95.0, 446.0), "y": (-254.0, 254.0), "dist_mm": 1400.0, "height_px": 1400},
         "full": {"x": (-446.0, 446.0), "y": (-254.0, 254.0), "dist_mm": 2000.0, "height_px": 1900}}
MARGIN_L = 0  # px; the 0-9 level scale strip was dropped at the user's request (2026-10-14)
TURN_COST = 0.15  # mm per degree the blade is turned away from the push
BACKHAND_COST = 2.0  # mm



# Picture style: puck.no arrows (green, numbered circles), NBHF (puck.no) colours from docs/theme.md.
NAVY, RED, ICE = (14, 42, 87), (200, 16, 46), (244, 247, 251)
GREEN = (22, 190, 52)
GREY = (120, 128, 140)  # the dashed move of a figure to where the trick starts
FONT = str(REPO / "public/fonts/BarlowCondensed-ExtraBold.ttf")


def rot(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s], [s, c]])


class Slot:
    def __init__(self, pid):
        p = next(x for x in G["fixture_paths"] if x["player_id"] == pid)
        self.P = np.array(p["centreline"]["points_mm"], float)
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=1))]
        self.length = float(self.s[-1])

    def at(self, a):
        a = min(max(a, 0.5), self.length - 0.5)  # the pose code rejects u outside [0, 1]
        return np.array([np.interp(a, self.s, self.P[:, 0]), np.interp(a, self.s, self.P[:, 1])])

    def nearest(self, q):
        if not hasattr(self, "_arcs"):
            self._arcs = np.linspace(0.5, self.length - 0.5, int(self.length * 2) + 1)
            self._pts = np.c_[np.interp(self._arcs, self.s, self.P[:, 0]), np.interp(self._arcs, self.s, self.P[:, 1])]
        d = np.linalg.norm(self._pts - np.asarray(q, float), axis=1)
        i = int(np.argmin(d))
        return float(self._arcs[i]), float(d[i])


_SLOTS = {}
_Slot = Slot


def Slot(pid):  # one sampled slot per player
    if pid not in _SLOTS:
        _SLOTS[pid] = _Slot(pid)
    return _SLOTS[pid]


def pic_to_world(u, v):
    m = FORM["picture_to_world"]
    return np.array([m["goal_line_x_mm"] - (v - m["goal_line_v_px"]) / m["s_px_per_mm"], (m["centre_u_px"] - u) / m["s_px_per_mm"]])


H0_DEG = 17.0  # heading of our skater that matches the puck.no sprite at phi 0 (blade middle on blade middle; detect.py)
SKATERS = ("LW", "C", "RW", "LD", "RD")
# The goalies never move in the puck.no pictures (detect check 2026-11-10): helmet at y +7 mm (E) and -17 mm (W).
GOALIES = {"E-G": {"arc_mm": 26.0, "theta_deg": 0.0}, "W-G": {"arc_mm": 66.6, "theta_deg": 15.8}}
MIN_SCORE = 0.42


def _assign(figs):
    """Sprite detections -> {pid: pose}: the team by jersey (yellow attacks = W), the player by the nearest slot."""
    out = {}
    cand = []
    for f in figs:
        if f["score"] < MIN_SCORE:
            continue
        team = "W" if f["team"] == "yellow" else "E"
        q = pic_to_world(f["u"], f["v"])
        for k in SKATERS:
            arc, d = Slot(f"{team}-{k}").nearest(q)
            cand.append((d, id(f), f"{team}-{k}", arc, f, q))
    used = set()
    for d, fid, pid, arc, f, q in sorted(cand, key=lambda c: c[0]):
        if fid in used or pid in out:
            continue
        used.add(fid)
        h = f["phi"] + H0_DEG
        at = Slot(pid).at(arc)
        out[pid] = {"arc_mm": round(arc, 1), "theta_deg": round((h - HOME[pid[0]] + 180) % 360 - 180, 1), "picture_px": [f["u"], f["v"]], "phi_deg": f["phi"],
                    "slot_miss_mm": round(d, 1), "shift_mm": [round(float(c), 2) for c in at - q], "score": f["score"]}
    return out


_DEFAULTS = None


def default_poses():
    """Where puck.no draws a figure that a move does not use: the median detection over all 51 pictures."""
    global _DEFAULTS
    if _DEFAULTS is None:
        acc = {}
        for p in sorted((REPO / "data/move-pictures/detected").glob("*.json")):
            for pid, o in _assign(json.loads(p.read_text())["figures"]).items():
                acc.setdefault(pid, []).append((o["picture_px"][0], o["picture_px"][1], o["phi_deg"]))
        _DEFAULTS = {}
        for pid, v in acc.items():
            u, w, phi = (float(np.median([r[i] for r in v])) for i in range(3))
            _DEFAULTS[pid] = _assign([{"team": "yellow" if pid[0] == "W" else "white", "u": u, "v": w, "phi": phi, "score": 1.0}])[pid]
    return _DEFAULTS


def picture_poses(spec):
    """Every figure as the puck.no picture draws it (position along its slot, turn), figures the picture leaves out."""
    det = json.loads((REPO / f"data/move-pictures/detected/{spec['id']}.json").read_text())
    found = _assign(det["figures"])
    im = Image.open(REPO / spec["puck_no_picture"])
    height = im.height * 600 / im.width
    poses, hidden = {}, []
    for pid, dflt in default_poses().items():
        if pid in found:
            poses[pid] = {**found[pid], "source": "puck.no picture (sprite detection)"}
        elif dflt["picture_px"][1] > height - 12:
            poses[pid] = {**dflt, "source": "below the puck.no picture's edge: the place it has in the full-rink pictures"}
        else:
            hidden.append(pid)  # puck.no draws no figure here
    for pid, o in GOALIES.items():
        poses[pid] = {**o, "source": "puck.no picture (the goalies stand the same in all 51)"}
    return poses, hidden


def solve_contact(pid, target, toward, face_only=None):
    """Pose of pid with the puck against the blade middle (front face pushing toward `toward`, or the back face,
    backhand), as close to target as the slot allows. Turning away from the push direction costs 0.08 mm per degree,
    the backhand 4 mm, so the figure faces the pass unless that leaves the blade far from the picture's point."""
    team = pid[0]
    slot = Slot(pid)
    want = math.degrees(math.atan2(*(toward - target)[::-1]))
    best = None
    for face, extra in ((1, 0.0), (-1, BACKHAND_COST)):
        if face_only and face != (1 if face_only == "front" else -1):
            continue
        loc = BLADE_MID + np.array([face * (R + 1.6), 0.0])
        for dh in range(-180, 181, 2):
            h = want + dh + (0 if face > 0 else 180)
            arc, d = slot.nearest(target - rot(h) @ loc)
            cost = d + TURN_COST * abs(dh) + extra
            if best is None or cost < best[0]:
                best = (cost, arc, h, d, face, loc)
    _, arc, h, d, face, loc = best
    theta = (h - HOME[team] + 180) % 360 - 180
    puck = slot.at(arc) + rot(h) @ loc
    return {"pid": pid, "arc_mm": round(arc, 1), "theta_deg": round(theta, 1), "heading_deg": round(h, 1),
            "face": "front" if face > 0 else "back", "turned_from_push_deg": round((h - want - (0 if face > 0 else 180) + 180) % 360 - 180, 1),
            "puck_mm": [round(float(c), 1) for c in puck], "miss_mm": round(d, 1)}


def board_path():
    """The puck centre riding the inner boards (offset by the puck radius + 0.5 mm), closed polyline."""
    P = BOARD
    n = len(P)
    out = []
    for i in range(n):
        t = P[(i + 1) % n] - P[i - 1]
        nrm = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        if np.dot(nrm, -P[i]) < 0:  # inward = towards the rink centre
            nrm = -nrm
        out.append(P[i] + nrm * (R + 0.5))
    return np.array(out)


def board_run(a, b):
    """Board-riding path from near a to near b, the shorter way round (as every puck.no board arrow runs)."""
    BP = board_path()
    n = len(BP)
    ia = int(np.argmin(np.linalg.norm(BP - a, axis=1)))
    ib = int(np.argmin(np.linalg.norm(BP - b, axis=1)))
    fwd = [BP[(ia + k) % n] for k in range((ib - ia) % n + 1)]
    bwd = [BP[(ia - k) % n] for k in range((ia - ib) % n + 1)]
    run = fwd if len(fwd) <= len(bwd) else bwd
    return [np.asarray(p) for p in run]


def nearest_board(q):
    BP = board_path()
    return BP[int(np.argmin(np.linalg.norm(BP - q, axis=1)))]


def build(spec):
    poses, points, arrows, notes = {}, {}, [], []
    if "puck_no_picture" in spec:
        return build_from_picture(spec)
    # everyone not in the move stands and is turned as the puck.no pictures draw a figure no move uses (2026-11-10:
    # the median of the sprite detections over all 51 pictures; before, every bystander faced straight ahead)
    for pid, o in default_poses().items():
        poses[pid] = {"arc_mm": o["arc_mm"], "theta_deg": o["theta_deg"], "source": "puck.no default pose (median over the 51 pictures)"}
    for pid, o in GOALIES.items():
        poses[pid] = {**o, "source": "puck.no goalie pose (the same in all 51 pictures)"}
    for pid, o in spec.get("figures", {}).items():  # a move may move a bystander (e.g. out of a passing lane)
        arc, d = Slot(pid).nearest(pic_to_world(*o["picture_px"]))
        poses[pid] = {"arc_mm": round(arc, 1), "theta_deg": o.get("theta_deg", 0.0), "source": o.get("why", "move spec")}
    if "from_trace" in spec:
        ft = spec["from_trace"]
        tr = json.loads((REPO / ft["trace"]).read_text())
        nodes = tr["puck"]["nodes"]
        T = np.array([q["t"] for q in nodes])
        XY = np.array([[q["x_mm"], q["y_mm"]] for q in nodes])
        at = lambda t: np.array([np.interp(t, T, XY[:, 0]), np.interp(t, T, XY[:, 1])])
        for pid, f in tr["figures"].items():
            if isinstance(f, dict) and pid.startswith(("W-", "E-")):
                ak, tk = f.get("arc_keyframes"), f.get("theta_keyframes")
                if ak and tk:
                    ta = ft["pose_t"]
                    arc = float(np.interp(ta, [k["t"] for k in ak], [k["arc_mm"] for k in ak]))
                    th = float(np.interp(ta, [k["t"] for k in tk], [k["theta_deg"] for k in tk]))
                    if pid != "E-G":
                        poses[pid] = {"arc_mm": round(arc, 2), "theta_deg": round(th, 2), "source": f"{ft['trace']} at t={ta}"}
        stops = [(c["n"], c["t"]) for c in ft["contacts"]] + [("goal", ft["end"]["t"])]
        for n, t in stops:
            points[n] = at(t)
        for (n0, t0), (n1, t1) in zip(stops, stops[1:]):
            sel = (T > t0) & (T < t1)
            arrows.append([at(t0), *XY[sel][:: max(1, int(sel.sum() // 60))], at(t1)])
        puck = points[stops[0][0]]
    else:
        # contacts: numbered (n) touches by a figure (pid; snapped to its blade unless "snap": false), and unnumbered
        # points ("id"): "kind": "board" (snapped onto the boards) or "point" (a post, a figure the puck glances off)
        cs = spec["contacts"]
        key = lambda c: c["n"] if c.get("n") is not None else c["id"]
        raw = {key(c): pic_to_world(*c["picture_px"]) for c in cs}
        for seg in spec["path"]:
            if seg["to"] == "goal":
                raw["goal"] = pic_to_world(*seg["picture_px"])
        first_via = {}
        for seg in spec["path"]:
            v = next((q for q in seg.get("via", []) if q != "boards"), None)
            first_via[seg["from"]] = pic_to_world(*v) if v is not None else None
        nxt = {seg["from"]: seg["to"] for seg in spec["path"]}
        for c in cs:
            k = key(c)
            if "grip" in c:
                c = {**c, "puck_local_mm": GRIPS[c["grip"]]}
            if c.get("catch") == "back":  # the receiver turns its back to the passer (user review 2026-11-27)
                prev = next(seg["from"] for seg in spec["path"] if seg["to"] == k)
                src = points.get(prev, raw[prev])
                slot = Slot(c["pid"])
                a0, _ = slot.nearest(raw[k])
                best = None
                for arc in np.arange(max(0.5, a0 - 80), min(slot.length - 0.5, a0 + 80), 0.5):
                    piv = slot.at(arc)
                    d = np.asarray(src) - piv
                    h = math.degrees(math.atan2(d[1], d[0])) + 180.0
                    q = piv + rot(h) @ np.array(GRIPS["back"])
                    miss = float(np.hypot(*(q - raw[k])))
                    if best is None or miss < best[0]:
                        best = (miss, arc, h, q)
                miss, arc, h, q = best
                th = (h - HOME[c["pid"][0]] + 180) % 360 - 180
                points[k] = q
                notes.append({"contact": k, "pid": c["pid"], "arc_mm": round(float(arc), 1), "theta_deg": round(th, 1), "catch": "back",
                              "miss_mm": round(miss, 1), "drawn": c.get("pose", True)})
                print(f"{spec['id']} contact {k} {c['pid']} arc {arc:.1f} theta {th:.1f} back to the passer, miss {miss:.1f} mm")
                if c.get("pose", True):
                    poses[c["pid"]] = {"arc_mm": round(float(arc), 1), "theta_deg": round(th, 1), "source": f"contact {k} (back catch)"}
                continue
            if "puck_local_mm" in c:  # a set grip (the user's review): figure at figure_px facing theta_deg, puck in the groove
                arc, d = Slot(c["pid"]).nearest(pic_to_world(*c["figure_px"]))
                th = c.get("theta_deg", 0.0)
                h = HOME[c["pid"][0]] + th
                points[k] = Slot(c["pid"]).at(arc) + rot(h) @ np.array(c["puck_local_mm"], float)
                if c.get("pose", True):
                    poses[c["pid"]] = {"arc_mm": round(arc, 1), "theta_deg": th, "source": f"contact {k} (set grip {c['puck_local_mm']} mm)"}
                continue
            if c.get("kind") == "board":
                points[k] = nearest_board(raw[k])
                continue
            if c.get("kind") == "point" or not c.get("pid") or c.get("snap") is False:
                points[k] = raw[k]
                if c.get("pid") and c.get("pose"):
                    arc, d = Slot(c["pid"]).nearest(raw[k])
                    poses[c["pid"]] = {"arc_mm": round(arc, 1), "theta_deg": 0.0, "source": f"contact {k} (not snapped)"}
                continue
            if "toward_px" in c:
                toward = pic_to_world(*c["toward_px"])
            elif first_via.get(k) is not None:
                toward = first_via[k]
            elif k in nxt:
                toward = raw[nxt[k]]
            else:  # the last receiver of an innspill: faces the goal
                toward = pic_to_world(297, 212)
            sol = solve_contact(c["pid"], raw[k], toward, c.get("face"))  # "face": the user fixed which side plays it
            points[k] = np.array(sol["puck_mm"])
            notes.append({"contact": k, **sol, "picture_mm": [round(float(v), 1) for v in raw[k]], "drawn": c["pose"]})
            if c["pose"]:
                poses[c["pid"]] = {"arc_mm": sol["arc_mm"], "theta_deg": sol["theta_deg"], "source": f"contact {k} (blade snapped)"}
        if "goal" in raw:  # an innspill ends at the receiver, with no shot
            points["goal"] = raw["goal"]
        for seg in spec["path"]:
            a, b = points[seg["from"]], points[seg["to"]]
            vias = seg.get("via", [])
            line = [a]
            for i, q in enumerate(vias):
                if q == "boards":
                    nxt_pt = pic_to_world(*vias[i + 1]) if i + 1 < len(vias) else b
                    line += board_run(line[-1], nxt_pt)
                else:
                    line.append(pic_to_world(*q))
            arrows.append(line + [b])
        puck = points[key(cs[0])]
    ghost = None
    if "ghost" in spec:  # where the figure starts before it moves to the trick (user's choice 2026-10-14: ghost + dashed)
        g = spec["ghost"]
        slot = Slot(g["pid"])
        arc, _ = slot.nearest(pic_to_world(*g["figure_px"]))
        th = g.get("theta_deg", 0.0)
        gl = GRIPS[g["grip"]] if "grip" in g else g["puck_local_mm"]
        gpuck = slot.at(arc) + rot(HOME[g["pid"][0]] + th) @ np.array(gl, float)
        ghost = {"pid": g["pid"], "arc_mm": round(arc, 1), "theta_deg": th, "figure_mm": [round(float(c), 1) for c in slot.at(arc)],
                 "puck_mm": [round(float(c), 1) for c in gpuck], "to": str(g.get("to", key(spec["contacts"][0])))}
    cam = fit_camera(spec["view"])
    job = {"id": spec["id"], "poses": {k: {"arc_mm": p["arc_mm"], "theta_deg": p["theta_deg"]} for k, p in poses.items()},
           "puckMm": [round(float(puck[0]), 2), round(float(puck[1]), 2)],
           "camera": {"positionMm": cam["position_mm"], "targetMm": cam["target_mm"], "upMm": [1, 0, 0], "fovDeg": cam["fov_deg"]},
           "widthPx": cam["width_px"], "heightPx": cam["height_px"], "background": "#%02x%02x%02x" % NAVY}
    geo = {"id": spec["id"], "status": "illustration (PROPOSED): arrows read off the puck.no picture, contacts snapped to the blades; not a checked trace",
           "camera": cam, "poses": poses, "contacts": notes,
           "points_mm": {str(k): [round(float(c), 1) for c in p] for k, p in points.items()},
           "arrows_mm": [[[round(float(c), 1) for c in p] for p in a] for a in arrows]}
    jobs = [job]
    if ghost:
        geo["ghost"] = ghost
        gjob = json.loads(json.dumps(job))
        gjob["id"] = f"{spec['id']}-ghost"
        gjob["poses"][ghost["pid"]] = {"arc_mm": ghost["arc_mm"], "theta_deg": ghost["theta_deg"]}
        gjob["puckMm"] = ghost["puck_mm"]
        jobs.append(gjob)
    return jobs, geo


def build_from_picture(spec):
    """A puck.no picture redrawn: every figure where and how the picture has it; the contacts and arrows at the
    picture's points, moved with the figure that plays them (our slots lie a few mm from the drawing's)."""
    poses, hidden = picture_poses(spec)
    cs = spec["contacts"]
    key = lambda c: c["n"] if c.get("n") is not None else c["id"]
    shift = lambda pid: np.array(poses[pid]["shift_mm"]) if pid in poses and "shift_mm" in poses[pid] else np.zeros(2)
    points, arrows = {}, []
    for c in cs:
        k = key(c)
        q = pic_to_world(*c["picture_px"])
        points[k] = nearest_board(q) if c.get("kind") == "board" else q + shift(c.get("pid"))
    for seg in spec["path"]:
        if seg["to"] == "goal":
            points["goal"] = pic_to_world(*seg["picture_px"])
    for seg in spec["path"]:
        a, b = points[seg["from"]], points[seg["to"]]
        vias = seg.get("via", [])
        line = [a]
        for i, q in enumerate(vias):
            if q == "boards":
                nxt_pt = pic_to_world(*vias[i + 1]) if i + 1 < len(vias) else b
                line += board_run(line[-1], nxt_pt)
            else:
                line.append(pic_to_world(*q))
        arrows.append(line + [b])
    puck = points[key(cs[0])]
    cam = fit_camera(spec["view"])
    job = {"id": spec["id"], "poses": {k: {"arc_mm": p["arc_mm"], "theta_deg": p["theta_deg"]} for k, p in poses.items()}, "hidden": hidden,
           "puckMm": [round(float(puck[0]), 2), round(float(puck[1]), 2)],
           "camera": {"positionMm": cam["position_mm"], "targetMm": cam["target_mm"], "upMm": [1, 0, 0], "fovDeg": cam["fov_deg"]},
           "widthPx": cam["width_px"], "heightPx": cam["height_px"], "background": "#%02x%02x%02x" % NAVY}
    geo = {"id": spec["id"], "status": "illustration (PROPOSED): figures, contacts and arrows read off the puck.no picture; not a checked trace",
           "camera": cam, "poses": poses, "hidden": hidden, "contacts": [],
           "points_mm": {str(k): [round(float(c), 1) for c in p] for k, p in points.items()},
           "arrows_mm": [[[round(float(c), 1) for c in p] for p in a] for a in arrows]}
    return [job], geo


def _basis(cam):
    E, T = np.array(cam["position_mm"], float), np.array(cam["target_mm"], float)
    f = (T - E) / np.linalg.norm(T - E)
    r = np.cross(f, [1.0, 0.0, 0.0])
    r /= np.linalg.norm(r)
    return E, f, r, np.cross(r, f)


def project(cam, p, w=None, h=None):
    """World mm (z = 0 unless given) -> canvas px of the perspective camera (three.js PerspectiveCamera, same fov,
    aspect, lookAt and up)."""
    E, f, r, u = _basis(cam)
    q = np.array([p[0], p[1], p[2] if len(p) > 2 else 0.0]) - E
    zc = q @ f
    t = math.tan(math.radians(cam["fov_deg"]) / 2)
    w = cam["width_px"] if w is None else w
    h = cam["height_px"] if h is None else h
    return ((q @ r) / (zc * t * w / h) + 1) / 2 * w, (1 - (q @ u) / (zc * t)) / 2 * h


def fit_camera(view):
    v = VIEWS[view]
    tx = sum(v["x"]) / 2
    a = math.radians(TILT_DEG)
    cam = {"position_mm": [round(tx - v["dist_mm"] * math.sin(a), 2), 0.0, round(v["dist_mm"] * math.cos(a), 2)],
           "target_mm": [tx, 0.0, 0.0], "tilt_deg": TILT_DEG}
    corners = [(x, y) for x in v["x"] for y in v["y"]]
    E, f, r, u = _basis(cam)
    loc = [((np.array([x, y, 0.0]) - E) @ r, (np.array([x, y, 0.0]) - E) @ u, (np.array([x, y, 0.0]) - E) @ f) for x, y in corners]
    ty = max(abs(yc / zc) for _, yc, zc in loc)  # tan(fov/2) that fits the x range (the target is the middle)
    tx_ = max(abs(xc / zc) for xc, _, zc in loc)
    cam["fov_deg"] = round(math.degrees(2 * math.atan(ty)), 4)
    cam["height_px"] = v["height_px"]
    cam["width_px"] = int(math.ceil(v["height_px"] * tx_ / ty / 2) * 2)
    return cam


def to_px(geo, p):
    x, y = project(geo["camera"], p)
    return (MARGIN_L + x, y)


def arrow(d, pts, width, color, head, cut_start, cut_end):
    pts = [np.array(p, float) for p in pts]
    pts = [p for i, p in enumerate(pts) if i == 0 or np.linalg.norm(p - pts[i - 1]) > 0.5]

    def trim(ps, cut):
        while cut > 0 and len(ps) > 1:
            seg = np.linalg.norm(ps[1] - ps[0])
            if seg > cut:
                ps[0] = ps[0] + (ps[1] - ps[0]) * cut / seg
                return ps
            cut -= seg
            ps.pop(0)
        return ps
    pts = trim(pts, cut_start)
    pts = trim(pts[::-1], cut_end)[::-1]
    length = sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:]))
    head = min(head, 0.55 * length)  # a short pass (Näcka's heel pass) still shows a line behind the head
    tip = pts[-1]
    # direction at the tip from the last ~head length of the line
    acc, i = 0.0, len(pts) - 1
    while i > 0 and acc < head:
        acc += np.linalg.norm(pts[i] - pts[i - 1])
        i -= 1
    u = tip - pts[i]
    u = u / np.linalg.norm(u)
    nrm = np.array([-u[1], u[0]])
    base = tip - u * head
    line = pts[: i + 1] + [tip - u * head * 0.6]
    d.line([tuple(p) for p in line], fill=color, width=width, joint="curve")
    for p in (line[0], line[-1]):
        d.ellipse([p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2], fill=color)
    d.polygon([tuple(tip), tuple(base + nrm * head * 0.55), tuple(base - nrm * head * 0.55)], fill=color)


def dashed_arrow(d, a, b, width, color, head, cut_start, cut_end, dash=22, gap=14):
    """Straight dashed arrow from a to b (the figure moving with the puck before the move starts)."""
    v = b - a
    L = float(np.linalg.norm(v))
    if L < cut_start + cut_end + head:
        return
    u = v / L
    n = np.array([-u[1], u[0]])
    s, e = cut_start, L - cut_end - head * 0.8
    while s < e:
        p, q = a + u * s, a + u * min(s + dash, e)
        d.line([tuple(p), tuple(q)], fill=color, width=width)
        s += dash + gap
    tip = a + u * (L - cut_end)
    base = tip - u * head
    d.polygon([tuple(tip), tuple(base + n * head * 0.5), tuple(base - n * head * 0.5)], fill=color)


def badge(d, p, n, r):
    d.ellipse([p[0] - r - 3, p[1] - r - 3, p[0] + r + 3, p[1] + r + 3], fill=(255, 255, 255))
    d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=NAVY)
    f = ImageFont.truetype(FONT, int(r * 1.45))
    d.text((p[0], p[1] + 1), str(n), font=f, fill=(255, 255, 255), anchor="mm")


def draw(spec, geo):
    base = Image.open(OUT / f"{spec['id']}-base.png").convert("RGB")
    W, H = base.width + MARGIN_L, base.height
    im = Image.new("RGB", (W, H), NAVY)
    im.paste(base, (MARGIN_L, 0))
    if "ghost" in geo:
        # the start position as a magnifier bubble with a leader line to the spot (user's choice 2026-10-14; a blended
        # ghost was hard to read). No ring at the spot itself: it looked messy over the figure at the trick.
        gb = Image.open(OUT / f"{spec['id']}-ghost-base.png").convert("RGB")
        gx, gy = to_px(geo, geo["ghost"]["figure_mm"])
        px, py = to_px(geo, geo["ghost"]["puck_mm"])
        cx, cy = (gx + px) / 2 - MARGIN_L, (gy + py) / 2 + 5
        R, zoom_half = 190, 135  # wide enough for the whole figure (user, 2026-10-14)
        bub = gb.crop((int(cx - zoom_half), int(cy - zoom_half), int(cx + zoom_half), int(cy + zoom_half))).resize((2 * R, 2 * R), Image.LANCZOS)
        bmask = Image.new("L", (2 * R, 2 * R), 0)
        ImageDraw.Draw(bmask).ellipse([0, 0, 2 * R, 2 * R], fill=255)
        bx, by = MARGIN_L + 250, H - R - 60
        dd = ImageDraw.Draw(im)
        u = np.array([cx + MARGIN_L - bx, cy - by], float)
        u /= max(np.linalg.norm(u), 1e-9)
        dd.line([(bx + u[0] * (R + 8), by + u[1] * (R + 8)), (cx + MARGIN_L, cy)], fill=(255, 255, 255), width=6)
        dd.ellipse([bx - R - 8, by - R - 8, bx + R + 8, by + R + 8], fill=(255, 255, 255))
        im.paste(bub, (bx - R, by - R), bmask)
        f = ImageFont.truetype(FONT, 36)
        tw = dd.textlength("Startposisjon", font=f) + 36
        dd.rectangle([bx - tw / 2, by + R - 14, bx + tw / 2, by + R + 34], fill=NAVY)
        dd.text((bx, by + R + 10), "Startposisjon", font=f, fill=(255, 255, 255), anchor="mm")
    d = ImageDraw.Draw(im)
    r = 34
    if "ghost" in geo:
        a0 = np.array(to_px(geo, geo["ghost"]["puck_mm"]), float)
        a1 = np.array(to_px(geo, geo["points_mm"][geo["ghost"]["to"]]), float)
        dashed_arrow(d, a0, a1, 8, GREY, 30, 26, r + 8)
    pts = {k: to_px(geo, p) for k, p in geo["points_mm"].items()}
    marks = {k: np.array(p) for k, p in pts.items() if k.isdigit()}  # where each numbered circle goes
    # a set grip must stay visible: its circle steps to the side, away from the figure, and the arrow starts at the puck
    grips = {str(c["n"]) for c in spec.get("contacts", []) if "puck_local_mm" in c or "grip" in c}
    for k in grips:
        marks[k] = marks[k] + np.array([-(2 * r + 14), 0.0])
    for a in geo["arrows_mm"]:
        P = [to_px(geo, p) for p in a]
        ks = next((k for k, q in pts.items() if k in marks and np.allclose(P[0], q)), None)
        ke = next((k for k, q in pts.items() if k in marks and np.allclose(P[-1], q)), None)
        length = sum(math.dist(u, v) for u, v in zip(P, P[1:]))
        cut_s, cut_e = (r + 6 if ks else 0), (r + 7 if ke else 0)
        cut_s, cut_e = (40 if ks in grips else cut_s), (40 if ke in grips else cut_e)
        if ke and length < 5 * r:
            # too short to show between two circles (Näcka's heel pass): the end circle steps aside, the arrow keeps its tip
            u = (np.array(P[-1]) - np.array(P[-2])) / max(math.dist(P[-1], P[-2]), 1e-9)
            marks[ke] = np.array(P[-1]) + np.array([-u[1], u[0]]) * (r + 12)
            cut_s, cut_e = 0, 4
        arrow(d, P, 13, GREEN, 46, cut_s, cut_e)
    for k, p in marks.items():
        badge(d, p, k, r)
    VAL.mkdir(parents=True, exist_ok=True)
    out = VAL / f"{spec['id']}.png"
    im.save(out, optimize=True)
    print("wrote", out.relative_to(REPO), im.size)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ids = args or sorted(p.stem for p in (REPO / "data/move-pictures").glob("*.json") if p.stem != "formation")
    OUT.mkdir(parents=True, exist_ok=True)
    if "--draw" in sys.argv:
        for i in ids:
            spec = json.loads((REPO / f"data/move-pictures/{i}.json").read_text())
            draw(spec, json.loads((OUT / f"{i}-geometry.json").read_text()))
        return
    jobs = []
    for i in ids:
        spec = json.loads((REPO / f"data/move-pictures/{i}.json").read_text())
        js, geo = build(spec)
        jobs += js
        (OUT / f"{i}-geometry.json").write_text(json.dumps(geo, indent=1, ensure_ascii=False) + "\n")
        for c in geo["contacts"]:
            if c.get("catch"):
                continue  # printed when solved
            print(i, "contact", c["contact"], c["pid"], "arc", c["arc_mm"], "theta", c["theta_deg"], c["face"], "turned", c["turned_from_push_deg"], "miss", c["miss_mm"], "mm")
    (OUT / "jobs.json").write_text(json.dumps(jobs, indent=1) + "\n")
    print("wrote", (OUT / "jobs.json").relative_to(REPO), len(jobs), "jobs")


if __name__ == "__main__":
    main()
