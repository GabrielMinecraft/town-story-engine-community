"""Free disk space from a finished video: delete the render leftovers that a new render makes again.

    python make_video.py cleanup <name>            show what would be deleted and how much space it frees
    python make_video.py cleanup <name> --yes      delete it
    python make_video.py cleanup --all [--yes]     the same for every finished video (skips ones without out.mp4 and
                                                   ones still rendering; the dashboard's History > Clean up all)

Deleted (all rebuilt by `preview` / `final`):
    frames/*.png                 the joined full-size frames
    segs/<beat>/frames/*.png     every beat's frames
    silent.mp4                   the video before sound
    audio/_*.wav                 temporary audio
    out_prev.mp4                 the previous version kept for before/after
Kept: out.mp4, clean.mp4 (caption-free copy for thumbnails), segs/<beat>/bake.json (thumbnail layout), script.txt, plan.json, make_plan.py, story.py, timings.json, sfx.json, audio/vo*.wav|mp3, audio/music.*,
the storyboard sheets (sheet_*.jpg, segs/<beat>/sheet_*.jpg), review.json, upload.json, logs, worklog.jsonl.
Before deleting, each beat's three key frames are saved as small JPEGs (bounce/out/previews/beats/<name>/) so the
dashboard's beat review keeps its pictures. After a clean-up, `post` (remix only) needs a new `preview`/`final` first.
"""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMBS = os.path.join(ROOT, "bounce", "out", "previews", "beats")


def targets(d):
    out = glob.glob(os.path.join(d, "frames", "*.png")) + glob.glob(os.path.join(d, "segs", "*", "frames", "*.png"))
    out += glob.glob(os.path.join(d, "audio", "_*.wav"))
    out += [p for p in (os.path.join(d, "silent.mp4"), os.path.join(d, "out_prev.mp4")) if os.path.exists(p)]
    return out


def size(paths):
    return sum(os.path.getsize(p) for p in paths if os.path.exists(p))


def folder_size(d):
    total = 0
    for base, _dirs, files in os.walk(d):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    return total


def key_frames(d):
    """Frame numbers the dashboard shows per beat (15 / 50 / 85 % through each beat)."""
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "beat_info.py"), d], capture_output=True,
                       text=True, encoding="utf8", errors="replace")
    try:
        info = json.loads(r.stdout)
    except ValueError:
        return []
    n = len(glob.glob(os.path.join(d, "frames", "*.png")))
    out = []
    for b in info["beats"]:
        for u in (0.15, 0.5, 0.85):
            f = min(n, max(1, int((b["t0"] + (b["t1"] - b["t0"]) * u) * info["fps"]) + 1))
            if f not in out:
                out.append(f)
    return out


def save_thumbs(d):
    from PIL import Image
    name = os.path.basename(d)
    os.makedirs(os.path.join(THUMBS, name), exist_ok=True)
    for f in key_frames(d):
        src = os.path.join(d, "frames", "%04d.png" % f)
        dst = os.path.join(THUMBS, name, "%04d.jpg" % f)
        if os.path.exists(src) and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)):
            im = Image.open(src).convert("RGB")
            im.thumbnail((270, 480))
            im.save(dst, quality=85)


def is_rendering(d):
    out = os.path.join(d, "out.mp4")
    out_m = os.path.getmtime(out) if os.path.exists(out) else 0.0
    for fd in glob.glob(os.path.join(d, "segs", "*", "frames")) + [os.path.join(d, "frames")]:
        if os.path.isdir(fd) and os.path.getmtime(fd) > out_m + 1:
            for e in os.scandir(fd):
                if e.name.endswith(".png") and e.stat().st_mtime > out_m + 1:
                    return True
    return False


def clean(d):
    """Delete the targets; returns bytes freed. Refuses while a render is running or without out.mp4."""
    if not os.path.exists(os.path.join(d, "out.mp4")):
        raise RuntimeError("no out.mp4 yet: nothing finished to keep, so nothing is cleaned")
    if is_rendering(d):
        raise RuntimeError("a render is running (or stopped half-way): clean up after it finishes")
    save_thumbs(d)
    paths = targets(d)
    freed = size(paths)
    for p in paths:
        os.remove(p)
    return freed


def cli(d, yes=False):
    if not os.path.isdir(d):
        raise SystemExit("no video folder: " + d)
    paths = targets(d)
    gb = size(paths) / 1e9
    print("%s: %d files, %.2f GB of render leftovers (folder total %.2f GB)" % (os.path.basename(d), len(paths), gb,
                                                                               folder_size(d) / 1e9))
    if not yes:
        print("nothing deleted: add --yes to delete them")
        return
    try:
        freed = clean(d)
    except RuntimeError as e:
        raise SystemExit(str(e))
    print("freed %.2f GB" % (freed / 1e9))


def video_dirs(clips):
    """Every video folder in bounce/clips with a plain name (safe_paths.clip_dir: no links, nothing outside it)."""
    sys.path.insert(0, ROOT)
    import safe_paths
    out = []
    for n in sorted(os.listdir(clips)) if os.path.isdir(clips) else []:
        try:
            d = safe_paths.clip_dir(n, clips)
        except ValueError:
            continue
        if os.path.isdir(d):
            out.append(d)
    return out


def all_cli(clips, yes=False):
    """`cleanup --all`: the render leftovers of every finished video (has out.mp4, isn't rendering)."""
    todo, skipped, total = [], [], 0
    for d in video_dirs(clips):
        n = size(targets(d))
        if not n:
            continue
        why = ("no out.mp4 yet" if not os.path.exists(os.path.join(d, "out.mp4"))
               else "rendering (or stopped half-way)" if is_rendering(d) else "")
        if why:
            skipped.append("%s (%.2f GB): %s" % (os.path.basename(d), n / 1e9, why))
        else:
            todo.append(d)
            total += n
            print("  %-40s %.2f GB" % (os.path.basename(d), n / 1e9))
    for s in skipped:
        print("  skipped " + s)
    if not todo:
        print("nothing to clean up: no finished video has render leftovers")
        return
    print("%d finished video%s, %.2f GB of render leftovers" % (len(todo), "" if len(todo) == 1 else "s", total / 1e9))
    if not yes:
        print("nothing deleted: add --yes to delete them")
        return
    freed, fails = 0, []
    for d in todo:
        try:
            freed += clean(d)
        except (RuntimeError, OSError) as e:
            fails.append("%s: %s" % (os.path.basename(d), e))
    print("freed %.2f GB" % (freed / 1e9) + ("".join("\n  not cleaned: " + f for f in fails)))
