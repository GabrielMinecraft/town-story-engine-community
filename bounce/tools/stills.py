"""A quick look at a clip without drawing it all: a few small stills from every shot, on one sheet.

    python bounce/tools/stills.py bounce/clips/<name> [--beats 0,3-5] [--at 0.2,0.8] [--res 360x640] [--out sheet.jpg]

--at says where in each shot to look (0 = its first frame, 1 = its last). Runs three beats at a time.
From samjennings975-oss's fork (2026-12-22).
"""
import argparse
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "core"), os.path.dirname(HERE)]
import anim  # noqa: E402
import plan_story  # noqa: E402
import run  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--beats")
    ap.add_argument("--at", default="0.25,0.85")
    ap.add_argument("--res", default="360x640")
    ap.add_argument("--samples", default="4")
    ap.add_argument("--quality", default="preview")
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--plain", action="store_true", help="no beat number written on the pictures")
    ap.add_argument("--out")
    a = ap.parse_args()
    fps, segs, _f, build = plan_story.load(os.path.abspath(a.clip))
    todo = []
    for part in (a.beats or "0-%d" % (len(segs) - 1)).split(","):
        lo, _, hi = part.partition("-")
        todo += range(int(lo), int(hi or lo) + 1)
    tmp = tempfile.mkdtemp()

    def one(i):
        S = build(i)
        data = S.bake(fps)
        n = len(data["frames"])
        cuts = sorted(max(0, int(round(t * fps))) for t, _c in S.cuts) + [n]
        fr = sorted({min(n, max(2, 1 + c0 + int((c1 - c0 - 1) * float(u)))) for c0, c1 in zip(cuts, cuts[1:]) if c1 > c0 for u in a.at.split(",")})
        bake, out = os.path.join(tmp, "%02d.json" % i), os.path.join(tmp, "%02d" % i)
        anim.save(data, bake)
        r = subprocess.run([run.blender_exe(), "-b", "--python", os.path.join(os.path.dirname(HERE), "render", "blender_render.py"), "--", bake, out,
                            "--res", a.res, "--samples", a.samples, "--quality", a.quality, "--blur", "0", "--pick", ",".join(map(str, fr))],
                           capture_output=True, text=True)
        if "RENDERED" not in r.stdout:
            print("beat", i, "failed\n", r.stdout[-1500:], r.stderr[-2500:])
            return []
        return [(i, f, os.path.join(out, "%04d.png" % f)) for f in fr]
    with ThreadPoolExecutor(3) as ex:
        shots = [s for got in ex.map(one, todo) for s in got]
    from PIL import Image, ImageDraw
    w, h = map(int, a.res.split("x"))
    rows = -(-len(shots) // a.cols)
    sheet = Image.new("RGB", (w * a.cols, h * rows))
    for k, (i, f, p) in enumerate(shots):
        im = Image.open(p).convert("RGB")
        if not a.plain:
            ImageDraw.Draw(im).text((6, 6), "beat %d  %.2fs" % (i, (f - 1) / fps), fill=(255, 0, 80), font_size=20)
        sheet.paste(im, (k % a.cols * w, k // a.cols * h))
    out = a.out or os.path.join(a.clip, "stills.jpg")
    sheet.save(out, quality=88)
    print(out, len(shots), "stills")


if __name__ == "__main__":
    main()
