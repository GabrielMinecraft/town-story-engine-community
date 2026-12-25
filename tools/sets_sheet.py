"""One labelled picture of the sets, creatures and props a video uses (stage 3B), for the dashboard's Sets section.

    python tools/sets_sheet.py <video> --sets town_hall,plank_fence --creatures board:surf,board:keys --props rock,padlock

Uses the Assets-page pictures in bounce/out/previews (run `python make_video.py previews` first for new things) and
writes bounce/clips/<video>/sets_sheet.jpg: front / wide / back of each set, then each creature and prop.
"""
import argparse
import glob
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PV = os.path.join(ROOT, "bounce", "out", "previews")


def _find(stem):
    g = glob.glob(os.path.join(PV, "**", stem + ".*"), recursive=True)
    return g[0] if g else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("--sets", default="")
    ap.add_argument("--creatures", default="")
    ap.add_argument("--props", default="")
    a = ap.parse_args()
    tiles, missing = [], []
    for s in filter(None, a.sets.split(",")):
        for v in ("front", "wide", "back"):
            f = _find("%s_%s" % (s, v))
            (tiles.append(("%s (%s)" % (s, v), f)) if f else missing.append("set %s_%s" % (s, v)))
    for c in filter(None, a.creatures.split(",")):
        f = _find("creature__" + c.replace(":", "__").replace("#", ""))
        (tiles.append((c, f)) if f else missing.append("creature " + c))
    for p in filter(None, a.props.split(",")):
        f = _find("prop__" + p.replace(":", "__"))           # prop options: house_clock:7:40 -> house_clock__7__40
        (tiles.append((p, f)) if f else missing.append("prop " + p))
    if missing:
        print("no picture yet (run python make_video.py previews):", ", ".join(missing))
    if not tiles:
        raise SystemExit("nothing to draw")
    W, cols = 300, 6
    ims = []
    for lab, f in tiles:
        im = Image.open(f).convert("RGB")
        im.thumbnail((W, W * 16 // 9))
        ims.append((lab, im))
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    hs = [max(im.size[1] for _, im in r) + 22 for r in rows]          # each row only as tall as its pictures
    sheet = Image.new("RGB", (cols * W, sum(hs)), (24, 26, 33))
    d = ImageDraw.Draw(sheet)
    y = 0
    for r, H in zip(rows, hs):
        for j, (lab, im) in enumerate(r):
            x = j * W
            sheet.paste(im, (x + (W - im.size[0]) // 2, y + (H - 22 - im.size[1]) // 2))
            d.text((x + 6, y + H - 18), lab, fill=(255, 210, 80))
        y += H
    out = os.path.join(ROOT, "bounce", "clips", a.video, "sets_sheet.jpg")
    sheet.save(out, quality=85)
    print("wrote", out, "(%d pictures)" % len(tiles))


if __name__ == "__main__":
    main()
