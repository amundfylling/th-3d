"""Build the feedback page for the move preview clips (docs/move-previews.md).

Writes out/move-previews/page/: index.html, the clips and posters of scripts/move-previews/render.ts and the puck.no
pictures, ready to publish as an artifact. The verdicts and comments live in the page's database (collection "reviews",
one document per move id), not in this repository.

Usage: python3 scripts/move-previews/page.py
"""
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "out/move-previews"
OUT = SRC / "page"


def main():
    spec = json.loads((REPO / "data/move-previews/previews.json").read_text())
    index = {m["id"]: m for m in json.loads((REPO / "data/encyclopedia/index.json").read_text())["moves"]}
    pictures = {}
    for p in (REPO / "data/move-pictures").glob("*.json"):
        s = json.loads(p.read_text())
        if s.get("puck_no_picture"):
            pictures[s.get("index_id", s["id"])] = REPO / s["puck_no_picture"]
    OUT.mkdir(parents=True, exist_ok=True)
    moves = []
    for c in spec["clips"]:
        i, m = c["index_id"], index[c["index_id"]]
        clip = SRC / f"{c['move']}.mp4"
        shutil.copyfile(clip, OUT / f"{i}.mp4")
        shutil.copyfile(clip.with_suffix(".jpg"), OUT / f"{i}.jpg")
        im = Image.open(pictures[i]).convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
        im.thumbnail((900, 900), Image.LANCZOS)
        im.save(OUT / f"{i}-puckno.jpg", quality=84)
        moves.append({"id": i, "name": m["name"].split(" / ")[0], "level": m["level"], "text": m["description"], "differs": c["differs"], "changed": c.get("changed", []),
                      "clip": f"{i}.mp4", "poster": f"{i}.jpg", "picture": f"{i}-puckno.jpg",
                      "version": hashlib.sha256(clip.read_bytes()).hexdigest()[:12]})
    page = (Path(__file__).parent / "page.html").read_text()
    data = json.dumps(moves, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    (OUT / "index.html").write_text(page.replace("/*MOVES*/[]", data))
    size = sum(f.stat().st_size for f in OUT.iterdir()) / 1e6
    print(f"wrote {OUT.relative_to(REPO)}/index.html: {len(moves)} moves, {size:.1f} MB in all")


if __name__ == "__main__":
    main()
