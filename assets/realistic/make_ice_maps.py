"""Ice print and wear maps for the realistic renderer (docs/realistic-render.md).

    python3 assets/realistic/make_ice_maps.py        # needs numpy and opencv; about 15 s

The print: the same markings as assets/rink/textures/ice_basecolor.png (sponsor-free, user decision D6), at the same places,
drawn as clean shapes at twice the resolution. The photo-based texture keeps smudges, reflections and stepped line edges from
the product photo, which read as dirt once the light is realistic. Positions, radii and widths below were measured on that
texture (straight-line and circle fits, in its texels); colours are the unfaded print colours read off it.

The wear map (grey, 0.5 = untouched): fine puck and stick scratches, random but with a fixed seed. ASSUMED, not evidence of
the user's own table; it only drives gloss, never colour.
"""
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "textures"
W, H = 4708, 2616  # texels of the source texture (0.179597 mm each, planar over the inner boundary bounds)
S = 2              # output texels per source texel
SS = 2             # supersampling on top of that
K = S * SS
SHIFT = 6          # sub-pixel bits of cv2's drawing functions

ICE = (240, 242, 245)
RED = (206, 24, 28)
BLUE = (10, 48, 132)


def pt(x, y):
    return (int(round(x * K * (1 << SHIFT))), int(round(y * K * (1 << SHIFT))))


def line(img, slope, x_mid, width, colour):
    """A straight printed line across the sheet: x = x_mid + slope * (y - H/2), `width` texels wide."""
    y0, y1 = -10.0, H + 10.0
    xs = [x_mid + slope * (y - H / 2) for y in (y0, y1)]
    quad = np.array([pt(xs[0] - width / 2, y0), pt(xs[0] + width / 2, y0), pt(xs[1] + width / 2, y1), pt(xs[1] - width / 2, y1)], np.int32)
    cv2.fillConvexPoly(img, quad, colour, cv2.LINE_AA, SHIFT)


def ring(img, cx, cy, r, width, colour, a0=0.0, a1=360.0):
    a = np.radians(np.linspace(a0, a1, 1441))
    outer = [pt(cx + (r + width / 2) * np.cos(t), cy + (r + width / 2) * np.sin(t)) for t in a]
    inner = [pt(cx + (r - width / 2) * np.cos(t), cy + (r - width / 2) * np.sin(t)) for t in a[::-1]]
    cv2.fillPoly(img, [np.array(outer + inner, np.int32)], colour, cv2.LINE_AA, SHIFT)


def tick(img, cx, y0, y1, width, colour):
    cv2.fillConvexPoly(img, np.array([pt(cx - width / 2, y0), pt(cx + width / 2, y0), pt(cx + width / 2, y1), pt(cx - width / 2, y1)], np.int32), colour, cv2.LINE_AA, SHIFT)


def make_print():
    bgr = lambda c: c[::-1]
    img = np.full((H * K, W * K, 3), bgr(ICE), np.uint8)
    red, blue = bgr(RED), bgr(BLUE)
    # creases end at the goal lines
    ring(img, 760.1, 1304.4, 414.0, 11.5, red, -90, 90)
    ring(img, 3939.5, 1308.0, 415.7, 11.5, red, 90, 270)
    line(img, 0.0068, 750.7, 13.0, red)
    line(img, 0.0054, 3950.7, 13.0, red)
    ring(img, 2353.4, 2607.0, 188.0, 10.7, red)
    line(img, 0.0069, 1805.1, 27.0, blue)
    line(img, 0.0056, 2881.3, 27.0, blue)
    line(img, 0.0070, 2344.3, 27.0, red)
    for cx, cy in ((1216.0, 529.7), (3464.1, 526.2), (1227.5, 2080.9), (3473.7, 2082.9)):
        ring(img, cx, cy, 286.8, 14.0, red)
        tick(img, cx, cy - 286.8 - 55, cy - 286.8, 10.0, red)
        tick(img, cx, cy + 286.8, cy + 286.8 + 50, 10.0, red)
    for cx, cy in ((1943.5, 527.7), (2730.9, 526.5), (1955.3, 2081.9), (2742.0, 2082.9)):
        cv2.circle(img, pt(cx, cy), int(20.5 * K * (1 << SHIFT)), red, -1, cv2.LINE_AA, SHIFT)
    img = cv2.resize(img, (W * S, H * S), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / "ice_print.png"), img, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def make_wear():
    rng = np.random.default_rng(21)
    acc = np.zeros((H, W), np.float32)
    # long, slightly bent scratches of the puck and the blades, mostly along the rink
    for depth, n, length, spread in ((0.10, 5200, 520, 0.5), (0.22, 900, 300, 0.9), (0.5, 90, 160, 1.6)):
        layer = np.zeros((H, W), np.uint8)
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            ang, L = rng.normal(0, spread), length * rng.uniform(0.3, 1.6)
            bend = rng.normal(0, 0.0012)
            t = np.linspace(0, L, 14)
            a = ang + bend * t
            p = np.stack([x + np.cumsum(np.cos(a)) * L / 14, y + np.cumsum(np.sin(a)) * L / 14], 1)
            cv2.polylines(layer, [np.round(p * 16).astype(np.int32)], False, int(rng.uniform(90, 255)), 1, cv2.LINE_AA, 4)
        acc += depth * layer.astype(np.float32) / 255
    # broad, soft areas that are more worn
    low = cv2.resize(rng.normal(0, 1, (12, 22)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    acc = acc * np.clip(0.75 + 0.35 * low, 0.15, 1.6)
    cv2.imwrite(str(OUT / "ice_wear.png"), np.clip(acc * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make_print()
    make_wear()
    print("wrote", *(f"{p.name} {p.stat().st_size // 1024} KB" for p in sorted(OUT.glob("ice_*.png"))))
