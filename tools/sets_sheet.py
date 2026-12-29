"""One labelled picture of the sets, creatures and props a video uses (stage 3B), for the dashboard's Sets section.

    python tools/sets_sheet.py <video> --sets town_hall,plank_fence --creatures board:surf,board:keys --props rock,padlock
    python tools/sets_sheet.py <video> --sets maze_gate,maze_hall --looks "maze_gate=v2+dusk,maze_hall=night+overgrown+v2"
    python tools/sets_sheet.py <video>          (with a plan.json: its sets in the looks its beats use)

Uses the Assets-page pictures in bounce/out/previews (run `python make_video.py previews` first for new creatures and
props) and writes bounce/clips/<video>/sets_sheet.jpg: front / wide / back of each set, then each creature and prop.

Sets are shown in the looks the video uses them in (#95), one row per look: with a plan.json, every distinct look its
beats give each set ("look": "dusk", {"base": "night", "v2": true}, none = the set's own); before a plan exists,
--looks set=look,... (a look name, names and keys joined by "+" such as v2+dusk, or JSON; a set may be listed more
than once). --sets without a plan or --looks: each set in its own look. A look's pictures that are missing or out of
date are drawn first (bounce/tools/set_preview.py, about 5 s per set and look; --no-draw skips that). Props and
creatures with variants go by spec as before (maze_slab:overgrown:v2).
"""
import argparse
import glob
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PV = os.path.join(ROOT, "bounce", "out", "previews")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))


def _find(stem):
    g = glob.glob(os.path.join(PV, "**", stem + ".*"), recursive=True)
    return g[0] if g else None


def parse_looks(text):
    """--looks "maze_gate=v2+dusk,maze_hall={...}" -> [(set, look)]. Commas inside a JSON look are kept."""
    import setlooks
    out, depth, cur = [], 0, ""
    for ch in (text or "") + ",":
        if ch == "," and depth == 0:
            if cur.strip():
                if "=" not in cur:
                    raise SystemExit("--looks: %r should be set=look" % cur.strip())
                sn, lk = cur.split("=", 1)
                out.append((sn.strip(), setlooks.parse(lk)))
            cur = ""
            continue
        depth += ch == "{"
        depth -= ch == "}"
        cur += ch
    return out


def set_looks(video, sets, looks_arg):
    """[(set, look)] in sheet order: --looks first, then the plan's beats, then --sets in their own look."""
    import setlooks
    pairs = parse_looks(looks_arg) if looks_arg else []
    plan_p = os.path.join(ROOT, "bounce", "clips", video, "plan.json")
    if not pairs and os.path.exists(plan_p):
        try:
            plan = json.load(open(plan_p, encoding="utf8"))
        except ValueError:
            plan = {}
        by_set = setlooks.beat_looks(plan)
        order = sets or list(by_set)
        pairs = [(s, lk) for s in order for lk in by_set.get(s, [None])]
    have = {s for s, _ in pairs}
    pairs += [(s, None) for s in sets if s not in have]
    seen, out = set(), []
    for s, lk in pairs:                           # the same look twice (by slug) is one row
        k = (s, setlooks.slug(s, lk))
        if k not in seen:
            seen.add(k)
            out.append((s, lk))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("--sets", default="")
    ap.add_argument("--looks", default="", help="set=look,... (v2+dusk, night, or JSON); default: plan.json's beats")
    ap.add_argument("--creatures", default="")
    ap.add_argument("--props", default="")
    ap.add_argument("--no-draw", action="store_true", help="don't draw a look's missing set pictures first")
    ap.add_argument("--out", help="write the sheet here instead of bounce/clips/<video>/sets_sheet.jpg")
    a = ap.parse_args()
    import setlooks
    import asset_previews as AP
    pairs = set_looks(a.video, [s for s in a.sets.split(",") if s], a.looks)
    if not a.no_draw:
        todo = [(s, lk) for s, lk in pairs if AP.set_stale(s, setlooks.slug(s, lk))]
        if todo:
            print("drawing %d set look%s first (about 5 s each)" % (len(todo), "" if len(todo) == 1 else "s"))
            bad = AP.draw_set_looks(todo)
            if bad:
                print("couldn't draw: " + ", ".join("%s (%s)" % (s, setlooks.label(s, lk)) for s, lk in bad))
    tiles, missing = [], []
    for s, lk in pairs:                           # three tiles a set look, so two set looks share a 6-wide row
        sl = setlooks.slug(s, lk)
        lab = s if not sl else "%s, %s" % (s, setlooks.label(s, lk))
        paths = dict(zip(AP.SET_VIEWS, AP.set_picture_paths(s, sl)))
        for v in ("front", "wide", "back"):
            if os.path.exists(paths[v]):
                tiles.append(("%s (%s)" % (lab, v), paths[v]))
            else:
                missing.append("set %s_%s%s" % (s, v, " in look " + sl if sl else ""))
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
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    rows = [[(lab, _thumb(f, W)) for lab, f in r] for r in rows]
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
    out = a.out or os.path.join(ROOT, "bounce", "clips", a.video, "sets_sheet.jpg")
    sheet.save(out, quality=85)
    print("wrote", out, "(%d pictures)" % sum(len(r) for r in rows))


def _thumb(f, W):
    im = Image.open(f).convert("RGB")
    im.thumbnail((W, W * 16 // 9))
    return im


if __name__ == "__main__":
    main()
