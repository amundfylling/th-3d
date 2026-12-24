"""The puck at the sidewalls (CLAUDE.md "Sidewalls", scripts/shotlib/puck.py and world.py): shot at the wall it bounces,
sent along the wall it is guided, also behind the goal from wing to wing. Needs numpy and shapely."""
import importlib.util
import math
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import Point

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from shotlib import build, puck  # noqa: E402
from shotlib import world as W  # noqa: E402

_spec = importlib.util.spec_from_file_location("sidewall_check", REPO / "scripts/sidewall-check.py")
sidewall_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sidewall_check)


class Sidewalls(unittest.TestCase):
    def test_every_shot_at_the_wall_bounces_and_every_pass_along_it_is_guided(self):
        _, cases = sidewall_check.run_all()
        self.assertEqual({k: sum(c["kind"] == k for c in cases) for k in ("shot_at_wall", "shot_along_wall", "wing_to_wing")},
                         {"shot_at_wall": 18, "shot_along_wall": 12, "wing_to_wing": 16})
        for c in cases:
            with self.subTest(**{k: c[k] for k in ("kind", "side", "end", "from", "speed_mm_s", "angle_deg") if k in c}):
                self.assertTrue(c["passed"], c)

    def test_the_wall_is_smooth_and_never_outside_the_traced_boards(self):
        self.assertTrue(W.BOARD.contains(W.WALL))
        self.assertLess(max(W.WALL.exterior.distance(Point(*p)) for p in W.BOARD.exterior.coords), 1.0)
        for ring in (W.WALL.exterior, W.INSET.exterior):
            p = np.array(ring.coords)[:-1]
            d = np.roll(p, -1, axis=0) - p
            a = np.arctan2(d[:, 1], d[:, 0])
            turn = np.degrees((np.roll(a, -1) - a + math.pi) % (2 * math.pi) - math.pi) * (1 if ring.is_ccw else -1)
            self.assertGreater(turn.min(), -0.01)  # convex: the wall never kinks into the rink
            self.assertLess(turn.max(), 1.0)       # and never turns by a step a puck could be thrown off at

    def test_a_bounce_is_refused_unless_the_move_declares_it(self):
        rule = build.DEFAULT_SLIDE_RULE
        p, along, off = sidewall_check.wall_frame(0.0, 1, 1.0)
        *_, walls, _ = puck.run(0.0, 0.1, p + 20.0 * off, [], build.DEFAULT_PHYSICS, -2000.0 * off)
        self.assertEqual(sum(bool(w.get("bounce")) for w in walls), 1)
        self.assertEqual(len(build.wall_violations(walls, rule)[0]), 1)
        self.assertEqual(len(build.wall_violations(walls, rule, 1)[0]), 0)
        self.assertEqual(len(build.wall_violations(walls, rule, 2)[0]), 1)
        # a hard hit on a post is never excused by a declared bounce
        post = {"t": 0.0, "obstacle": "goal_post", "impact_mm_s": 900.0}
        self.assertEqual(build.wall_violations([*walls, post], rule, 1)[0], [post])

    def test_bouncing_starts_at_the_slide_rule_wall_limit(self):
        self.assertEqual(build.DEFAULT_PHYSICS["wall_bounce_min_mm_s"], build.DEFAULT_SLIDE_RULE["wall_impact_max_mm_s"])


if __name__ == "__main__":
    unittest.main()
