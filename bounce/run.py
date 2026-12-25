"""Bounce engine runner: scene script -> baked JSON -> Blender frames -> captions -> MP4 + contact sheet.

    python bounce/run.py bounce/scenes/demo.py                    # 24 fps, 540x960 preview
    python bounce/run.py bounce/scenes/demo.py --fps 24 --res 1080x1920 --samples 32 --out bounce/out/demo_final
    python bounce/run.py bounce/scenes/walk.py --sheet-only        # bake + render, sheet of every frame, no mp4
    python bounce/run.py bounce/scenes/walk.py --curves            # also plot the channel curves (no Blender)
    python bounce/run.py bounce/scenes/walk.py --pick 1,40,80      # spot check: only these frames -> picks/, no mp4

A scene script defines build() -> anim.Scene (see scenes/demo.py).
Outputs in --out (default bounce/out/<scene name>): bake.json, frames/0001.png..., sheet_NN.jpg, out.mp4,
curves.png.
"""
import argparse
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys
import time


def _settings():
    """The project's settings.py (finds Blender on Windows, Mac and Linux)."""
    import importlib.util
    p = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "settings.py"))
    spec = importlib.util.spec_from_file_location("settings", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "core"))
sys.path.insert(0, os.path.join(HERE, "moves"))
sys.path.insert(0, os.path.join(HERE, "tools"))
import anim  # noqa: E402



def blender_exe():
    return _settings().blender_exe()


CACHE_DIRS = ("assets", "blender", os.path.join("bounce", "render"), os.path.join("bounce", "core"))
CACHE_SKIP = {"music", "music2", "sfx", "__pycache__"}      # folders the render never reads
CACHE_FILE = "render_key.json"


def render_key(bake_path, cmd_args):
    """The render cache key (2026-12-23, idea from sahilstha0007's fork, episode.py _shot_hash): the bake (every
    actor, prop, camera, effect and the set, frame by frame), the render options, and the name / size / time of
    every file Blender reads (render code, avatars, faces, textures, models: ~1500 files, ~0.1 s). The plan,
    voice and engine code only reach the render through the bake, so they need no hash of their own."""
    import hashlib
    h = hashlib.sha256()
    h.update(open(bake_path, "rb").read())
    h.update(json.dumps(cmd_args).encode("utf8"))
    exe = blender_exe()
    h.update(("%s|%s" % (exe, os.path.getmtime(exe) if os.path.exists(exe) else 0)).encode("utf8"))
    for d in CACHE_DIRS:
        for dp, dns, fns in os.walk(os.path.join(ROOT, d)):
            dns[:] = sorted(n for n in dns if n not in CACHE_SKIP)
            for fn in sorted(fns):
                if fn.endswith(".pyc"):
                    continue
                st = os.stat(os.path.join(dp, fn))
                h.update(("%s|%d|%d\n" % (os.path.relpath(os.path.join(dp, fn), ROOT), st.st_size,
                                          st.st_mtime_ns)).encode("utf8"))
    return h.hexdigest()[:16]


def load_scene(path):
    """A scene .py (developer scenes: trusted code) or a clip FOLDER (its plan.json, segment $SEG, read without
    running anything from the folder: idea from fejelude's fork)."""
    if os.path.isdir(path):
        sys.path.insert(0, os.path.join(HERE, "tools"))
        import plan_story
        return plan_story.load_clip(path).build()
    spec = importlib.util.spec_from_file_location("scene_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--blur", type=float, default=0.0)  # reference: no motion blur
    ap.add_argument("--dof", type=float, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames", default=None, help="a-b (1-based) render only these")
    ap.add_argument("--pick", default=None,
                    help="1,40,80 (1-based): render only these frames into out/<scene>/picks (spot check, no mp4)")
    ap.add_argument("--curves", action="store_true", help="plot channel curves only, no render")
    ap.add_argument("--sheet-only", action="store_true")
    ap.add_argument("--quality", default=None, help="preview | final (renderer default: auto by resolution)")
    ap.add_argument("--look", default=None, help="look preset override: day | night | interior")
    ap.add_argument("--threads", type=int, default=0, help="fixed Blender render threads; 0 = Blender picks")
    ap.add_argument("--no-screen-signs", action="store_true",
                    help="leave screen signs out (tools/story_render.py draws them once, after joining and grading)")
    ap.add_argument("--fresh", action="store_true",
                    help="render even if nothing changed since the last render into --out (skips the render cache)")
    args = ap.parse_args()

    sc = load_scene(args.scene)
    out = args.out or os.path.join(HERE, "out", sc.name)
    os.makedirs(out, exist_ok=True)
    data = sc.bake(args.fps)
    bake = os.path.join(out, "bake.json")
    anim.save(data, bake)
    import plot_curves
    plot_curves.plot(sc, os.path.join(out, "curves.png"), fps=30)
    print("baked", len(data["frames"]), "frames ->", bake)
    if args.curves:
        return

    fdir = os.path.join(out, "picks" if args.pick else "frames")   # picks never mix with (or re-caption) full frames
    # render cache: a whole render (not picks or a frame range) whose bake, options and Blender-side files all
    # match the last finished render into this folder keeps its frames (captions already drawn on them)
    whole = not args.pick and not args.frames
    kpath = os.path.join(out, CACHE_FILE)
    key = None
    if whole:
        key = render_key(bake, dict(res=args.res, samples=args.samples, blur=args.blur, dof=args.dof,
                                    quality=args.quality, look=args.look, signs=not args.no_screen_signs))
        try:
            old = json.load(open(kpath))
        except (OSError, ValueError):
            old = {}
        have = len(glob.glob(os.path.join(fdir, "*.png")))
        if not args.fresh and old.get("key") == key and have == old.get("frames") == len(data["frames"]):
            print("cached: nothing changed since the last render (%s), %d frames kept (--fresh renders anyway)"
                  % (key, have))
            import post
            post.sheet(fdir, out, data["fps"])
            if not args.sheet_only and not os.path.exists(os.path.join(out, "out.mp4")):
                post.encode(fdir, os.path.join(out, "out.mp4"), data["fps"])
            print("done ->", out)
            return
    if os.path.exists(kpath) and (whole or args.frames):
        os.remove(kpath)                                   # the frames are about to change: no longer trusted
    if os.path.isdir(fdir) and (args.pick or not args.frames):
        for f in glob.glob(os.path.join(fdir, "*.png")):
            os.remove(f)
    gpu = _settings().load().get("gpu_backend")      # settings.json "gpu_backend": "opengl" (some laptops need it;
    cmd = [blender_exe()] + (["--gpu-backend", gpu] if gpu else []) + [                # samjennings975-oss's fork)
           "-b", "--python", os.path.join(HERE, "render", "blender_render.py"), "--", bake, fdir,
           "--res", args.res, "--samples", str(args.samples), "--blur", str(args.blur), "--dof", str(args.dof)]
    if args.pick:
        cmd += ["--pick", args.pick]
    elif args.frames:
        cmd += ["--frames", args.frames]
    if args.quality:
        cmd += ["--quality", args.quality]
    if args.look:
        cmd += ["--look", args.look]
    if args.threads > 0:
        cmd += ["--threads", str(args.threads)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    # Blender died part way through a whole render: go on from the first missing frame instead of losing the frames
    # already drawn; stop once a try draws nothing new (idea from ypv6wbr4mt-a11y's fork)
    # A crash with no Python traceback (EXCEPTION_ACCESS_VIOLATION) is the machine, not the scene: after the PC
    # slept, every new Blender can crash making its GPU context until the driver wakes up. Wait and try again, up
    # to 30 minutes in all, instead of failing at once (seiussfy3's fork, 2026-12-15).
    n, tries, stalls, last, waited = len(data["frames"]), 0, 0, None, 0
    while whole and (r.returncode != 0 or "RENDERED" not in r.stdout):
        have = sorted(glob.glob(os.path.join(fdir, "*.png")), key=os.path.getmtime)
        if have:
            os.remove(have[-1])                            # the newest may be half written
        todo = [f for f in range(1, n + 1) if not os.path.exists(os.path.join(fdir, "%04d.png" % f))]
        text = r.stdout + r.stderr
        gpu = "EXCEPTION_ACCESS_VIOLATION" in text and "Traceback" not in text
        if not todo:                                       # nothing missing (a crash at exit)
            break
        if todo[0] == last:                                # no progress since the last try
            if not gpu or waited >= 1800:
                break
            pause = min(300, 30 * 2 ** min(stalls, 4), 1800 - waited)
            stalls += 1
            print("Blender could not start drawing (the PC may have just woken up): trying again in %d s" % pause,
                  flush=True)
            time.sleep(pause)
            waited += pause
        elif tries >= 5:
            break
        else:
            tries += 1
        last = todo[0]
        print("Blender stopped (exit %s) before the end: drawing again from frame %d of %d"
              % (r.returncode, last, n), flush=True)
        r = subprocess.run(cmd + ["--frames", "%d-%d" % (last, n)], capture_output=True, text=True)
    if r.returncode != 0 or "RENDERED" not in r.stdout:   # a crash after the text still fails (fejelude's fork)
        print(r.stdout[-4000:])
        print(r.stderr[-4000:])
        sys.exit("render failed")
    import post
    post.captions(fdir, dict(data, screen_signs=[]) if args.no_screen_signs else data)
    if args.pick:
        post.sheet(fdir, fdir, data["fps"])
        print("done ->", fdir)
        return
    post.sheet(fdir, out, data["fps"])
    if not args.sheet_only:
        post.encode(fdir, os.path.join(out, "out.mp4"), data["fps"])
    if whole:                                              # finished: the next identical render can skip Blender
        json.dump(dict(key=key, frames=len(glob.glob(os.path.join(fdir, "*.png")))), open(kpath, "w"))
    print("done ->", out)


if __name__ == "__main__":
    main()
