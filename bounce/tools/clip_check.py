"""Finds characters and things going through each other: the ground, walls, props, creatures, other people.

    python bounce/tools/clip_check.py <clip_dir> [--segs 0,3] [--step 2] [--jobs 4] [--min 0.15] [--out <dir>]
    python make_video.py check <name> --through          (the same, after the usual checks)

Builds every beat in Blender exactly as it will be drawn (no drawing: some seconds a beat) and tests every body part,
held or worn item, creature and moving prop against everything else, only what's in the picture
(render/clip_scan.py). Meant to touch? Plan beat "touch_ok": {"kai~nia": "they hug"} (both names must appear in the
message; the reason is printed). From ypv6wbr4mt-a11y's fork.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)


def run(clip, segs=None, step=2, jobs=4, min_depth=0.15, out=None):
    """-> number of things going through something (not marked "touch_ok")."""
    clip = os.path.abspath(clip)
    for p in (os.path.join(B, "core"), HERE, B):
        if p not in sys.path:
            sys.path.insert(0, p)
    import anim
    import plan_story
    import run as R
    st = plan_story.load_clip(clip)
    pp = os.path.join(clip, "plan.json")
    beats = json.load(open(pp, encoding="utf8"))["beats"] if os.path.exists(pp) else []
    out = out or os.path.join(clip, "clipcheck")
    os.makedirs(out, exist_ok=True)
    segs = list(range(len(st.SEGMENTS))) if segs is None else segs
    for i in segs:
        os.environ["SEG"] = str(i)
        anim.save(st.build(i).bake(st.FPS), os.path.join(out, "%d.bake.json" % i))
    gpu = R._settings().load().get("gpu_backend")

    def one(i):
        res = os.path.join(out, "%d.json" % i)
        if os.path.exists(res):
            os.remove(res)
        cmd = [R.blender_exe()] + (["--gpu-backend", gpu] if gpu else []) + [
            "-b", "--python", os.path.join(B, "render", "blender_render.py"), "--",
            os.path.join(out, "%d.bake.json" % i), out, "--res", "270x480", "--samples", "1", "--dof", "-1"]
        r = subprocess.run(cmd, env=dict(os.environ, CLIP_CHECK=res, CLIP_STEP=str(step)),
                           capture_output=True, text=True)
        if not os.path.exists(res):
            return i, None, (r.stdout + r.stderr)[-1500:]
        return i, json.load(open(res)), ""

    bad = 0
    with ThreadPoolExecutor(max(1, jobs)) as ex:
        for i, hits, err in ex.map(one, segs):
            if hits is None:
                print("beat %2d THROUGH check failed: %s" % (i, err))
                bad += 1
                continue
            ok = (beats[i].get("touch_ok") if i < len(beats) else None) or {}
            n, merged = 0, {}
            for h in hits:                       # copies of one thing (counter, counter.001, ...): one line, deepest
                h = dict(h, a=re.sub(r"\.\d{3}\b", "", h["a"]), b=re.sub(r"\.\d{3}\b", "", h["b"]))
                k = (h["a"], h["b"])
                m = merged.get(k)
                if m is None or h["depth"] > m["depth"]:
                    merged[k] = dict(h, f0=min(h["f0"], m["f0"]), f1=max(h["f1"], m["f1"])) if m else h
                elif m:
                    m["f0"], m["f1"] = min(h["f0"], m["f0"]), max(h["f1"], m["f1"])
            for h in sorted(merged.values(), key=lambda h: -h["depth"]):
                if h["depth"] < min_depth:
                    continue
                msg = "%s goes through %s" % (h["a"], h["b"])
                why = next((w for k, w in ok.items() if all(x.lower() in msg.lower() for x in k.split("~"))), None)
                line = "%s: %.2f studs at %.2fs (%.2f-%.2fs)" % (msg, h["depth"], (h["at"] - 1) / st.FPS,
                                                               (h["f0"] - 1) / st.FPS, (h["f1"] - 1) / st.FPS)
                if why:
                    print("beat %2d touching on purpose (%s): %s" % (i, why, line))
                else:
                    print("beat %2d THROUGH: %s" % (i, line))
                    n += 1
            if not n:
                print("beat %2d nothing goes through anything" % i, flush=True)
            bad += n
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--segs")
    ap.add_argument("--step", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--min", type=float, default=0.15)
    ap.add_argument("--out")
    a = ap.parse_args()
    n = run(a.clip, [int(s) for s in a.segs.split(",")] if a.segs else None, a.step, a.jobs, a.min, a.out)
    print("\n%d thing(s) going through something" % n)
    sys.exit(1 if n else 0)
