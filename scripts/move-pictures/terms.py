#!/usr/bin/env python3
"""Reference pictures of the grips and catches the move texts name (docs/move-pictures.md, "Term pictures").

One close-up per term from straight above: the skater, the puck where build.py's GRIPS puts it, a short label. These
are reusable templates: every move picture that names a groove uses the same local puck position.

  python3 scripts/move-pictures/terms.py            # writes out/move-pictures/terms-jobs.json
  MOVE_PICTURES_JOBS=out/move-pictures/terms-jobs.json node scripts/move-pictures/render.ts
  python3 scripts/move-pictures/terms.py --draw     # validation/move-pictures/terms/<id>.png and terms-sheet.png
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import build as B  # noqa: E402

OUT = B.OUT
VAL = B.REPO / "validation/move-pictures/terms"
W = H = 900
SPAN_MM = 130.0  # width of the view

# Each term: figure pose, the puck grip (build.py GRIPS, or "puck_local_mm"), arrows in the figure's local frame (x
# forward, y to the stick side; mm from the puck centre unless "from" is given) and a status. The UTKAST ones are
# drafts for the user's review (2026-11-30: "make drafts for all similar repeating patterns").
TERMS = [
    dict(id="heel-groove", title="Hælgrop / heel groove", line="Pucken bak figuren, mellom skøyta og hælen på bakre fot",
         pid="W-C", arc=200.0, theta=0.0, grip="heel", status="user rule 2026-11-27"),
    dict(id="heel-groove-carry", title="Edwall-drag (hælgrop)", line="Høyrewing: kølla ca. 45° mot høyre vant, pucken i hælgropa",
         pid="W-RW", arc=150.0, theta=B.HEEL_CARRY_THETA, grip="heel", status="user rule 2026-11-27",
         world_arrows=[{"dir_deg": 0.0, "len": 28.0}]),
    dict(id="stick-groove", title="Køllegrop / stick groove", line="Pucken foran kølla, inntil skøyta",
         pid="W-C", arc=200.0, theta=0.0, grip="stick", status="user ok 2026-11-30"),
    dict(id="toe-groove", title="Tågrop / toe groove", line="Pucken foran, mot skøyta og tåa på bakre fot; figuren litt vridd",
         pid="W-C", arc=200.0, theta=B.TOE_THETA, grip="toe", status="user rule 2026-11-30"),
    dict(id="back-catch", title="Mottak med ryggen", line="Senteren tar imot med ryggen mot høyrewingen",
         pid="W-C", arc=225.0, theta=100.0, grip="back", status="user rule 2026-11-27",
         arrows=[{"from": [-75.0, 0.0], "to": [0.0, 0.0], "cut_end": True}]),
    dict(id="carry-forward", title="Føre pucken framover", line="Pucken i køllegropa, figuren skøyter framover i sporet",
         pid="W-RW", arc=150.0, theta=0.0, grip="stick", status="UTKAST",
         world_arrows=[{"dir_deg": 0.0, "len": 28.0}]),
    dict(id="drag-back", title="Dra pucken bakover", line="Med foten: pucken i hælgropa, figuren skyver den bakover",
         pid="W-RW", arc=200.0, theta=0.0, grip="heel", status="UTKAST",
         world_arrows=[{"dir_deg": 180.0, "len": 28.0}]),
    dict(id="heel-pass", title="Pasning med hælen", line="Fra hælgropa: figuren vris med klokka, hælen skyver pucken ut",
         pid="W-C", arc=200.0, theta=0.0, grip="heel", status="UTKAST",
         arrows=[{"dir_deg": 120.0, "len": 28.0}], turn="cw"),
    dict(id="toe-pass", title="Pasning med tåa", line="Fra tågropa: figuren vris mot klokka, tåa skyver pucken ut",
         pid="W-C", arc=200.0, theta=B.TOE_THETA, grip="toe", status="UTKAST",
         arrows=[{"dir_deg": -28.0, "len": 28.0}], turn="ccw"),
    dict(id="blade-pass", title="Pasning / skudd med bladet", line="Pucken foran bladet, figuren vris med klokka og skyver den fram",
         pid="W-C", arc=200.0, theta=0.0, grip="blade", status="UTKAST",
         arrows=[{"dir_deg": 0.0, "len": 28.0}], turn="cw"),
    dict(id="spin", title="Snurr rundt", line="Figuren snurrer en hel runde rundt sin egen akse, pucken ligger",
         pid="W-C", arc=200.0, theta=0.0, grip="blade", status="UTKAST", turn="full"),
    dict(id="direct-shot", title="Direkte skudd", line="Bladet gir etter for pucken som kommer, og skyver den videre",
         pid="W-C", arc=200.0, theta=0.0, grip="blade", status="UTKAST",
         arrows=[{"from": [-10.0, 85.0], "to": [0.0, 0.0], "cut_end": True}, {"dir_deg": 0.0, "len": 28.0}]),
]


def all_pids():
    return list(B.default_poses().keys()) + list(B.GOALIES.keys())


def jobs():
    out, meta = [], []
    for t in TERMS:
        tid, title, line, pid, arc, th, grip, status = (t[k] for k in ("id", "title", "line", "pid", "arc", "theta", "grip", "status"))
        slot = B.Slot(pid)
        piv = slot.at(arc)
        local = np.array(B.GRIPS[grip], float)
        puck = piv + B.rot(B.HOME[pid[0]] + th) @ local
        cx, cy = (piv + puck) / 2
        dist = 400.0
        fov = float(np.degrees(2 * np.arctan(SPAN_MM / 2 / dist)))
        poses = {k: v for k, v in B.default_poses().items()}
        poses.update(B.GOALIES)
        poses[pid] = {"arc_mm": arc, "theta_deg": th}
        poses = {k: {"arc_mm": v["arc_mm"], "theta_deg": v["theta_deg"]} for k, v in poses.items()}
        out.append({"id": f"term-{tid}", "poses": poses, "puckMm": [round(float(puck[0]), 2), round(float(puck[1]), 2)],
                    "hidden": [k for k in all_pids() if k != pid],
                    "camera": {"positionMm": [float(cx), float(cy), dist], "targetMm": [float(cx), float(cy), 0.0],
                               "upMm": [1, 0, 0], "fovDeg": round(fov, 4)},
                    "widthPx": W, "heightPx": H, "background": "#%02x%02x%02x" % B.NAVY})
        meta.append({"id": tid, "title": title, "line": line, "pid": pid, "arc_mm": arc, "theta_deg": th,
                     "grip": grip, "puck_local_mm": B.GRIPS[grip], "status": status,
                     "pivot_mm": [float(v) for v in piv], "puck_mm": [float(v) for v in puck], "view_centre_mm": [float(cx), float(cy)],
                     "arrows": t.get("arrows", []), "world_arrows": t.get("world_arrows", []), "turn": t.get("turn")})
    return out, meta


def overlay(im, m):
    """Green arrows in the figure's local frame (and turn arrows around the pivot), projected straight down."""
    k = W / SPAN_MM
    cx, cy = m["view_centre_mm"]
    def px(q):
        return (W / 2 - (q[1] - cy) * k, H / 2 - (q[0] - cx) * k)
    piv, puck = np.array(m["pivot_mm"]), np.array(m["puck_mm"])
    h = B.HOME[m["pid"][0]] + m["theta_deg"]
    d = ImageDraw.Draw(im)
    rp = B.R * k
    def line(a, b, cut_start, cut_end):
        B.arrow(d, [px(a), px(b)], 12, B.GREEN, 40, cut_start, cut_end)
    for a in m["arrows"]:
        if "from" in a:
            line(puck + B.rot(h) @ np.array(a["from"]), puck + B.rot(h) @ np.array(a["to"]), 0, rp + 6 if a.get("cut_end") else 0)
        else:
            u = B.rot(h + a["dir_deg"]) @ np.array([1.0, 0.0])
            line(puck, puck + u * (B.R + a["len"]), rp + 6, 0)
    for a in m["world_arrows"]:
        u = B.rot(a["dir_deg"]) @ np.array([1.0, 0.0])
        line(puck, puck + u * (B.R + a["len"]), rp + 6, 0)
    if m["turn"]:
        r = 36.0
        if m["turn"] == "full":
            angs = np.linspace(100, 100 + 330, 60)
        elif m["turn"] == "cw":
            angs = np.linspace(150, 60, 20)
        else:
            angs = np.linspace(-150, -60, 20)
        pts = [px(piv + r * np.array([np.cos(np.radians(a + h)), np.sin(np.radians(a + h))])) for a in angs]
        B.arrow(d, pts, 8, (255, 255, 255), 30, 0, 0)


def draw(meta):
    VAL.mkdir(parents=True, exist_ok=True)
    tiles = []
    for m in meta:
        im = Image.open(OUT / f"term-{m['id']}-base.png").convert("RGB")
        overlay(im, m)
        band = 150
        t = Image.new("RGB", (im.width, im.height + band), B.NAVY)
        t.paste(im, (0, band))
        d = ImageDraw.Draw(t)
        d.text((30, 22), m["title"], font=ImageFont.truetype(B.FONT, 56), fill=(255, 255, 255))
        d.text((30, 92), m["line"], font=ImageFont.truetype(B.FONT, 34), fill=(200, 215, 235))
        if "UTKAST" in m["status"] or "assumed" in m["status"]:
            d.text((im.width - 30, 30), "UTKAST", font=ImageFont.truetype(B.FONT, 40), fill=(255, 200, 60), anchor="ra")
        t.save(VAL / f"{m['id']}.png")
        tiles.append(t)
        print("wrote", (VAL / f"{m['id']}.png").relative_to(B.REPO))
    tw, th_ = tiles[0].size
    s = 0.5
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (int(tw * s) * cols, int(th_ * s) * rows), B.NAVY)
    for i, t in enumerate(tiles):
        sheet.paste(t.resize((int(tw * s), int(th_ * s)), Image.LANCZOS), ((i % cols) * int(tw * s), (i // cols) * int(th_ * s)))
    sheet.save(VAL / "terms-sheet.png")
    (VAL / "terms.json").write_text(json.dumps({"description": "term pictures (PROPOSED); puck positions from scripts/move-pictures/build.py GRIPS, skater local mm (x forward, y to the stick side)", "terms": meta}, indent=1, ensure_ascii=False) + "\n")
    print("wrote", (VAL / "terms-sheet.png").relative_to(B.REPO))


if __name__ == "__main__":
    js, meta = jobs()
    if "--draw" in sys.argv:
        draw(meta)
    else:
        (OUT / "terms-jobs.json").write_text(json.dumps(js, indent=1) + "\n")
        print("wrote", (OUT / "terms-jobs.json").relative_to(B.REPO), len(js), "jobs")
