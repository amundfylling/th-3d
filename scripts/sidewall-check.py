"""How the move engine's puck behaves at the sidewalls: shots at the wall and passes along it (CLAUDE.md "Sidewalls").

    python3 scripts/sidewall-check.py            run every case, write the report and the picture (about 10 s)
    python3 scripts/sidewall-check.py --check    run every case, write nothing; exit 1 if one fails

The rule is the user's (2026-12-24): "When it is shot at the sidewall it bounces, but if it is shot along the sidewall it
will be guided by the wall. When you pass from the left winger to the right winger or opposite it uses the wall to guide
the puck behind the goal". Three kinds of case, no figures on the table:
- shot_at_wall: a steep shot into a long sidewall. It must come back off the wall;
- shot_along_wall: a shallow shot into a long sidewall. It must stay on the wall afterwards;
- wing_to_wing: the puck leaves one winger's sidewall 150 mm from the centre line, heading for the end. The wall must
  carry it behind the goal to the other winger's sidewall, in both directions, at both ends, at every speed.

Output: validation/sidewalls.json (with the hashes of the files the behaviour comes from; tests/sidewalls.test.ts refuses
a stale report) and validation/sidewalls.png. Needs numpy, shapely and pillow. Not part of the engine: editing this file
does not make a saved move stale.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from shotlib import puck  # noqa: E402
from shotlib import world as W  # noqa: E402
from shotlib.build import DEFAULT_PHYSICS  # noqa: E402

SOURCES = ["data/geometry.json", "scripts/shotlib/build.py", "scripts/shotlib/puck.py", "scripts/shotlib/world.py", "scripts/sidewall-check.py"]
START_X = 150.0        # where a wing-to-wing pass leaves one sidewall and has to arrive on the other
ON_WALL_MM = 3.0       # a guided puck stays this close to the wall
OFF_WALL_MM = 10.0     # a bounced puck gets at least this far from it within AFTER_S
AFTER_S = 0.08
RUN_UP_MM = 60.0       # a shot starts this far from where it meets the wall
WALL_LINE = W.INSET.exterior  # the puck centre while it touches the wall


def wall_frame(x, side, heading_x):
    """Puck position touching the sidewall at x, the unit vector along the wall (towards heading_x) and off the wall."""
    s = WALL_LINE.project(Point(x, side * 222.0))
    p, q = (np.array(WALL_LINE.interpolate((s + d) % WALL_LINE.length).coords[0]) for d in (0.0, 2.0))
    along = (q - p) / np.linalg.norm(q - p)
    along = along if along[0] * heading_x > 0 else -along
    off = np.array([0.0, -side]) - (np.array([0.0, -side]) @ along) * along
    return p, along, off / np.linalg.norm(off)


def off_wall(P):
    return shapely.distance(WALL_LINE, shapely.points(P))


def shot(side, speed, angle):
    p, along, off = wall_frame(-40.0, side, 1.0)
    a = math.radians(angle)
    way = math.cos(a) * along - math.sin(a) * off
    T, P, V, touching, _, walls, _ = puck.run(0.0, 0.2, p - RUN_UP_MM * way, [], DEFAULT_PHYSICS, speed * way)
    i = next(k for k, h in enumerate(touching) if "boards" in h)
    j = min(len(T) - 1, i + int(round(AFTER_S / W.DT)))
    far = float(off_wall(P[i:j + 1:4]).max())
    v = V[i]
    return P[:j + 1], {"side": "+y" if side > 0 else "-y", "speed_mm_s": speed, "angle_deg": angle, "speed_into_wall_mm_s": walls[0]["impact_mm_s"],
                       "bounced": bool(walls[0].get("bounce")), "leaves_at_deg": round(math.degrees(math.atan2(float(v @ off), float(v @ along))), 1),
                       "speed_after_mm_s": round(float(np.linalg.norm(v)), 1), "farthest_from_wall_mm": round(far, 2)}


def wing_to_wing(end, side, speed):
    p, along, off = wall_frame(end * START_X, side, end)
    T, P, V, _, _, walls, _ = puck.run(0.0, 1.3, p + W.EPS * off, [], DEFAULT_PHYSICS, speed * along)
    k = next((k for k in range(len(P)) if end * P[k, 0] <= START_X and side * P[k, 1] < 0), None)
    n = len(P) if k is None else k + 1
    seen = [w for w in walls if w["t"] <= T[n - 1]]
    sides = ("+y", "-y") if side > 0 else ("-y", "+y")
    goal = W.GOALS["E" if end > 0 else "W"]
    deepest = float((end * P[:n, 0]).max()) - W.R_PUCK  # the puck's near edge at its deepest point, towards this end
    return P[:n], {"end": goal.end, "from": sides[0], "to": sides[1], "speed_mm_s": speed, "arrives": k is not None,
                   "time_s": round(float(T[n - 1]), 3), "arrival_speed_mm_s": round(float(np.linalg.norm(V[n - 1])), 1),
                   "behind_goal": deepest > end * goal.x + goal.depth,
                   "farthest_from_wall_mm": round(float(off_wall(P[:n:4]).max()), 2), "bounces": sum(bool(w.get("bounce")) for w in seen),
                   "peak_speed_into_wall_mm_s": max([w["impact_mm_s"] for w in seen] or [0.0])}


def run_all():
    paths, cases = [], []

    def add(kind, res, passed):
        paths.append((kind, res[0])); cases.append({"kind": kind, **res[1], "passed": bool(passed(res[1]))})

    e = DEFAULT_PHYSICS["restitution_wall"]
    for side in (1, -1):
        for speed in (1000.0, 2000.0, 3000.0):
            for angle in (20.0, 45.0, 90.0):
                want = math.degrees(math.atan2(e * math.sin(math.radians(angle)), math.cos(math.radians(angle))))
                add("shot_at_wall", shot(side, speed, angle), lambda c: c["bounced"] and c["farthest_from_wall_mm"] >= OFF_WALL_MM and abs(c["leaves_at_deg"] - want) < 2.0)
            for angle in (3.0, 5.0):
                add("shot_along_wall", shot(side, speed, angle), lambda c: not c["bounced"] and c["farthest_from_wall_mm"] <= ON_WALL_MM)
    for end in (1, -1):
        for side in (1, -1):
            for speed in (1400.0, 2000.0, 3000.0, 4000.0):
                add("wing_to_wing", wing_to_wing(end, side, speed), lambda c: c["arrives"] and c["behind_goal"] and not c["bounces"] and c["farthest_from_wall_mm"] <= ON_WALL_MM)
    return paths, cases


def picture(paths, cases, out):
    """Left: shots at and along the sidewall. Right: every wing-to-wing pass. Goal E up, +y left."""
    from PIL import Image, ImageDraw, ImageFont
    f = lambda b, n: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", n)
    S, w, h, m = 2.0, 1000, 1880, 70
    im = Image.new("RGB", (2 * w, h + 130), "white"); d = ImageDraw.Draw(im)
    red, blue, ink = (200, 40, 40), (30, 90, 200), (30, 30, 30)
    for col, (title, sub) in enumerate((("Shot at the wall: it bounces", "Red: 20, 45 and 90 degrees at 2 m/s. Blue: 5 degrees, the wall guides it."),
                                        ("Wing to wing: the wall guides it", "Every pass from 1.4 to 4 m/s, both directions, both ends."))):
        P_ = lambda q: (col * w + w / 2 - q[1] * S, 130 + h / 2 - q[0] * S)
        d.text((col * w + m - 30, 24), title, fill=ink, font=f(1, 40)); d.text((col * w + m - 30, 78), sub, fill=ink, font=f(0, 24))
        d.line([P_(c) for c in W.WALL.exterior.coords], fill=ink, width=6)
        for g in W.GOALS.values():
            d.line([P_(c) for c in g.walls.coords], fill=(120, 120, 120), width=6)
        for (kind, P), c in zip(paths, cases):
            if (kind == "wing_to_wing") != (col == 1) or (col == 0 and (c["speed_mm_s"] != 2000.0 or c["angle_deg"] == 3.0)):
                continue
            colour = red if kind == "shot_at_wall" else blue
            line = [P_(q) for q in P[::4]]
            d.line(line, fill=colour, width=5)
            (x, y), (x0, y0) = line[-1], line[-6]
            a = math.atan2(y - y0, x - x0)
            d.polygon([(x + 16 * math.cos(a), y + 16 * math.sin(a))] + [(x + 14 * math.cos(a + s), y + 14 * math.sin(a + s)) for s in (2.3, -2.3)], fill=colour)
    im.save(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    paths, cases = run_all()
    failed = [c for c in cases if not c["passed"]]
    print(json.dumps({"cases": len(cases), "passed": len(cases) - len(failed), "failed": failed}, indent=1))
    if not a.check:
        sha = lambda p: hashlib.sha256((REPO / p).read_bytes()).hexdigest()
        rep = {"schema": "sidewall-check/1", "description": "The move engine's puck at the sidewalls, no figures (scripts/sidewall-check.py). Speeds mm/s, angles deg to the wall, distances mm from the puck edge to the wall.",
               "rule": "CLAUDE.md 'Sidewalls' (user, 2026-12-24)", "physics": {k: DEFAULT_PHYSICS[k] for k in ("restitution_wall", "restitution_wall_status", "wall_bounce_min_mm_s", "wall_bounce_min_status", "ice_deceleration_mm_s2")},
               "limits": {"on_wall_mm": ON_WALL_MM, "off_wall_mm": OFF_WALL_MM}, "inputs_sha256": {p: sha(p) for p in SOURCES}, "passed": not failed, "cases": cases}
        (REPO / "validation/sidewalls.json").write_text(json.dumps(rep, indent=1) + "\n")
        picture(paths, cases, REPO / "validation/sidewalls.png")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
