"""Compare two looks side by side (#81): render the same beats twice, with two sets of plan.json changes, and join
them into one video, the two halves next to each other with a label on each and the video's voice under them.

    python make_video.py compare <name> --beats 0-5 [--a '{}'] [--b '{"camera": "measured"}']
                                 [--label-a "now"] [--label-b "measured"] [--res 540x960] [--samples 8] [--jobs 3]
                                 [--keep]
    python bounce/tools/compare_looks.py --check            the rules (no Blender), in CI

--beats: one beat (3) or a run of them (0-5), at most MAX_BEATS. --a / --b: plan.json top-level keys to change
("camera", "grade", "anim_style", "walk_style", "captions"...), as a JSON object; {} (the default for --a) is the
video as it is. The sound keys (music, music_db, loudness) change only the mix, which a comparison doesn't make: the
voice alone plays under both.

How: each side is a throwaway copy of the video, bounce/clips/zz_cmp_<name>_a and _b (a zz_ folder never writes the
work log, and the real video is never touched). The chosen beats' frames already drawn are copied in too, so a side
that changes nothing about the picture keeps them (run.py's render cache) instead of drawing them again. Each copy
renders only those beats (story_render.py --segs ... --render-only, at --res / --samples, the preview's by default),
its frames get its own colour grade (plan.json "grade", else vivid; the beats' fades, captions and on-screen signs
are left out), and the two are joined side by side at the video's fps with the voice cut to the beats. The copies are
deleted afterwards (--keep keeps them).

Out: bounce/clips/<name>/compare/<a>_vs_<b>_beats<from>-<to>.mp4 (_beat<n> for one), with a .json (the beats, both sides' changes and
the camera numbers) and a .jpg (the first frame). The numbers come from each side's built cameras: shots, a shot
every N s, the push (how fast the camera closes in, % of its distance a second, the middle shot), shots with a
roll, and the lens (vertical field of view, the middle shot), so the difference isn't only by eye.
"""
import argparse
import glob
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
CLIPS = os.path.join(B, "clips")
for p in (HERE, B):
    if p not in sys.path:
        sys.path.insert(0, p)

MAX_BEATS = 12                 # a comparison is a few beats: long enough to judge, short enough to render twice
SOUND_KEYS = ("music", "music_db", "loudness", "ambience")
NO_KEYS = ("beats",)           # a comparison changes the look, never what happens
PREFIX = "zz_cmp_"
SKIP = {"frames", "segs", "compare", "voice_prev", "__pycache__", "worklog.jsonl", "clean.mp4", "silent.mp4"}
SAMPLE = 1 / 24                # s between camera samples for the numbers


# ------------------------------------------------------------------ the rules (tested by --check)
def parse_beats(text, n):
    """"3" or "0-5" -> [first..last] (contiguous, so the voice stays in sync). ValueError when it isn't."""
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", str(text or ""))
    if not m:
        raise ValueError('--beats is one beat (3) or a run of them (0-5), not "%s"' % text)
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) is not None else a
    if b < a:
        a, b = b, a
    if b >= n:
        raise ValueError("the video has %d beats (0-%d): beat %d isn't one" % (n, n - 1, b))
    if b - a + 1 > MAX_BEATS:
        raise ValueError("at most %d beats at a time (asked for %d)" % (MAX_BEATS, b - a + 1))
    return list(range(a, b + 1))


def parse_side(text):
    """A side's plan.json changes: a JSON object of top-level keys. ValueError when it isn't one."""
    text = (text or "").strip() or "{}"
    try:
        v = json.loads(text)
    except ValueError:
        raise ValueError('a side is a JSON object, like {"camera": "measured"}, not %s' % text)
    if not isinstance(v, dict):
        raise ValueError('a side is a JSON object, like {"camera": "measured"}, not %s' % text)
    bad = [k for k in v if k in NO_KEYS or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", str(k))]
    if bad:
        raise ValueError("a side can't change %s" % ", ".join(map(str, bad)))
    return v


def label(over):
    """A side's label: "as it is" for no change, else "camera measured, grade rich"."""
    if not over:
        return "as it is"
    return ", ".join("%s %s" % (k.replace("_", " "), v if isinstance(v, str) else json.dumps(v)) for k, v in over.items())


def slug(over):
    """A side's part of the file name: "now" for no change, else "camera-measured_grade-rich"."""
    if not over:
        return "now"
    s = "_".join("%s-%s" % (k, v if isinstance(v, str) else json.dumps(v)) for k, v in over.items())
    return re.sub(r"[^A-Za-z0-9_\-]+", "", s.replace(" ", "-"))[:60] or "custom"


def sound_only(over):
    """The keys that only change the sound mix (not in a comparison)."""
    return [k for k in over if k in SOUND_KEYS]


def camera_numbers(shots):
    """[(start, end, [(t, dist, fov, roll)...])] -> the numbers for one side (see the docstring)."""
    if not shots:
        return dict(shots=0, every=None, push=None, roll=None, fov=None)
    total = sum(t1 - t0 for t0, t1, _ in shots)
    push, fov, rolled = [], [], 0
    for t0, t1, s in shots:
        d0, d1 = s[0][1], s[-1][1]
        if t1 - t0 > 0.05 and d0 > 0:
            push.append((d0 - d1) / d0 / (t1 - t0) * 100)
        fov.append(statistics.median(x[2] for x in s))
        if max(abs(x[3]) for x in s) >= 1.0:
            rolled += 1
    return dict(shots=len(shots), every=round(total / len(shots), 2),
                push=round(statistics.median(push), 1) if push else None,
                roll=round(100 * rolled / len(shots)), fov=round(statistics.median(fov)))


NUMBERS = (("shots", "Shots", "%d"), ("every", "A shot every", "%.2f s"), ("push", "Push (middle shot)", "%+.1f %%/s"),
           ("roll", "Shots with a roll", "%d %%"), ("fov", "Lens (vertical view)", "%d deg"))


def table(a, b):
    """The numbers of both sides as text lines."""
    fmt = lambda f, v: "-" if v is None else f % v
    lines = ["  %-22s %-16s %s" % ("", "A", "B")]
    for k, name, f in NUMBERS:
        lines.append("  %-22s %-16s %s" % (name, fmt(f, a.get(k)), fmt(f, b.get(k))))
    return lines


# ------------------------------------------------------------------ the work
def _copy(src, dst, beats, over):
    """A throwaway copy of the video at dst with `over` applied to its plan.json, and the beats' drawn frames."""
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    for e in os.scandir(src):
        if e.name in SKIP or e.name.endswith(".mp4") or e.name.startswith("sheet_"):
            continue
        (shutil.copytree if e.is_dir() else shutil.copy2)(e.path, os.path.join(dst, e.name))
    for i in beats:                                  # frames already drawn: a side that changes nothing keeps them
        s = os.path.join(src, "segs", str(i))
        if os.path.isfile(os.path.join(s, "render_key.json")):
            shutil.copytree(s, os.path.join(dst, "segs", str(i)))
    p = os.path.join(dst, "plan.json")
    with open(p, encoding="utf-8-sig") as f:
        plan = json.load(f)
    plan.update(over)
    with open(p, "w", encoding="utf8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)


def _render(d, beats, res, samples, jobs, tag):
    print("%s: drawing beats %s at %s..." % (tag, ",".join(map(str, beats)), res), flush=True)
    p = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "story_render.py"), d, "--segs",
                          ",".join(map(str, beats)), "--render-only", "--res", res, "--samples", str(samples),
                          "--jobs", str(jobs)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf8", errors="replace")
    for ln in p.stdout:
        if ln.strip() and not ln.startswith("render-only"):
            print("  %s %s" % (tag, ln.rstrip()), flush=True)
    if p.wait():
        raise RuntimeError("%s: the render failed (see above)" % tag)


def _frames(d, beats):
    """(frame files in order, fps, t0, t1) of the beats in copy d."""
    import plan_story
    story = plan_story.load_clip(d)
    out = []
    for i in beats:
        _n, t0, t1, _s, _f = story.SEGMENTS[i]
        f0, f1 = story.frames_of(t0, t1)
        src = sorted(glob.glob(os.path.join(d, "segs", str(i), "frames", "*.png")))
        if len(src) < f1 - f0:
            raise RuntimeError("beat %d has %d frames, expected %d" % (i, len(src), f1 - f0))
        out += src[: f1 - f0]
    f_start = story.frames_of(*story.SEGMENTS[beats[0]][1:3])[0]
    f_end = story.frames_of(*story.SEGMENTS[beats[-1]][1:3])[1]
    return out, story.FPS, f_start / story.FPS, f_end / story.FPS


def _grade_of(d):
    with open(os.path.join(d, "plan.json"), encoding="utf-8-sig") as f:
        g = json.load(f).get("grade") or "vivid"
    import grade
    if g != "none" and g not in grade.PRESETS:
        raise ValueError('grade "%s" isn\'t one of: none, %s' % (g, ", ".join(grade.PRESETS)))
    return g


def _numbers(d, beats):
    """camera_numbers() from the built cameras of the beats in copy d."""
    import plan_story as PS
    plan = PS.Plan(d)
    shots = []
    for i in beats:
        os.environ["SEG"] = str(i)
        S = PS.build_beat(plan, i)
        cuts = sorted(S.cuts, key=lambda c: c[0])
        for k, (t0, cam) in enumerate(cuts):
            t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
            if t1 - t0 < SAMPLE:
                continue
            s, t = [], t0
            while t < t1 - 1e-6:
                v = cam.sample(t)                    # pos and target: the distance between them is the push
                s.append((t, math.dist(v["pos"], v["target"]), v["fov"], v["roll"]))
                t += SAMPLE
            shots.append((t0, t1, s))
    return camera_numbers(shots)


def _font(px):
    from PIL import ImageFont
    win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for f in (os.path.join(win, "seguisb.ttf"), os.path.join(win, "arialbd.ttf"),
              os.path.join(ROOT, "assets", "fonts", "Montserrat-800.ttf")):
        if os.path.exists(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def _join(fa, fb, ga, gb, la, lb, fps, out_dir):
    """Grade each half, label it, put them side by side -> out_dir/NNNN.png. Returns the frame size."""
    from concurrent.futures import ThreadPoolExecutor
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    import grade as G
    PA = None if ga == "none" else G.PRESETS[ga]
    PB = None if gb == "none" else G.PRESETS[gb]
    first = cv2.imread(fa[0], cv2.IMREAD_COLOR)
    h, w = first.shape[:2]
    gap = 6
    W = 2 * w + gap + (2 * w + gap) % 2
    H = h + h % 2
    font = _font(max(14, h // 34))

    def graded(path, P):
        bgr = cv2.imread(path, cv2.IMREAD_COLOR)
        if bgr is None:
            raise RuntimeError("could not read frame %s" % path)
        if bgr.shape[:2] != (h, w):
            bgr = cv2.resize(bgr, (w, h), interpolation=cv2.INTER_AREA)
        if P is not None:
            out = G.grade(bgr[..., ::-1].astype(np.float32) / 255, P)
            bgr = (out[..., ::-1] * 255 + 0.5).astype(np.uint8)
        return bgr

    def one(k):
        canvas = np.full((H, W, 3), 24, np.uint8)
        canvas[:h, :w] = graded(fa[k], PA)
        canvas[:h, w + gap:w + gap + w] = graded(fb[k], PB)
        img = Image.fromarray(np.ascontiguousarray(canvas[..., ::-1]))
        dr = ImageDraw.Draw(img, "RGBA")
        for x0, text in ((0, "A  " + la), (w + gap, "B  " + lb)):
            box = dr.textbbox((0, 0), text, font=font)
            tw, th = box[2] - box[0], box[3] - box[1]
            pad = max(6, h // 90)
            dr.rectangle([x0 + pad, pad, x0 + pad + min(tw, w - 4 * pad) + 2 * pad, pad + th + 2 * pad],
                         fill=(0, 0, 0, 170))
            dr.text((x0 + 2 * pad - box[0], 2 * pad - box[1]), text, font=font, fill=(255, 255, 255, 255))
        img.save(os.path.join(out_dir, "%04d.png" % (k + 1)), compress_level=1)

    n = min(len(fa), len(fb))
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        for k, _ in enumerate(ex.map(one, range(n))):
            if k and k % (fps * 2) == 0:
                print("  joined %d / %d frames" % (k, n), flush=True)
    return n, (W, H)


def run(clip, beats_text, a_text="{}", b_text='{"camera": "measured"}', label_a=None, label_b=None, res="540x960",
        samples=8, jobs=3, keep=False):
    """Make the comparison; returns its report (also written next to the .mp4 as .json)."""
    name = os.path.basename(os.path.normpath(clip))
    if name.startswith(PREFIX):
        raise ValueError("%s is a comparison's own copy" % name)
    for need in ("plan.json", "timings.json", os.path.join("audio", "vo.wav")):
        if not os.path.exists(os.path.join(clip, need)):
            raise FileNotFoundError("no %s in %s yet: stage and voice the video first" % (need, clip))
    if not re.fullmatch(r"\d{2,4}x\d{2,4}", res):
        raise ValueError("--res is like 540x960")
    import plan_story
    n_beats = len(plan_story.load_clip(clip).SEGMENTS)
    beats = parse_beats(beats_text, n_beats)
    over_a, over_b = parse_side(a_text), parse_side(b_text)
    if over_a == over_b:
        raise ValueError("A and B are the same: change something on one side")
    la, lb = label_a or label(over_a), label_b or label(over_b)
    for tag, o in (("A", over_a), ("B", over_b)):
        if sound_only(o):
            print("note: %s's %s change only the sound mix, which a comparison doesn't make (the voice plays under "
                  "both)" % (tag, ", ".join(sound_only(o))), flush=True)
    t_start = time.time()
    for old in glob.glob(os.path.join(CLIPS, PREFIX + name + "_*")):   # a stopped comparison's leftovers
        shutil.rmtree(old, ignore_errors=True)
    da, db = (os.path.join(CLIPS, "%s%s_%s" % (PREFIX, name, s)) for s in ("a", "b"))
    out_dir = os.path.join(clip, "compare")
    base = "%s_vs_%s_%s" % (slug(over_a), slug(over_b), "beat%d" % beats[0] if len(beats) == 1
                            else "beats%d-%d" % (beats[0], beats[-1]))
    tmp = os.path.join(out_dir, base + ".frames")
    try:
        for d, o in ((da, over_a), (db, over_b)):
            _copy(clip, d, beats, o)
        ga, gb = _grade_of(da), _grade_of(db)
        _render(da, beats, res, samples, jobs, "A")
        _render(db, beats, res, samples, jobs, "B")
        fa, fps, t0, t1 = _frames(da, beats)
        fb, _fps, _t0, _t1 = _frames(db, beats)
        print("joining the two sides (%d frames, %s grade | %s grade)..." % (min(len(fa), len(fb)), ga, gb),
              flush=True)
        os.makedirs(tmp, exist_ok=True)
        n, (W, H) = _join(fa, fb, ga, gb, la, lb, fps, tmp)
        mp4 = os.path.join(out_dir, base + ".mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(tmp, "%04d.png"),
                        "-ss", "%.3f" % t0, "-t", "%.3f" % (n / fps), "-i", os.path.join(clip, "audio", "vo.wav"),
                        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                        "-preset", "medium", "-c:a", "aac", "-b:a", "160k", "-t", "%.3f" % (n / fps),
                        "-movflags", "+faststart", mp4], check=True)
        shutil.copyfile(os.path.join(tmp, "0001.png"), os.path.join(out_dir, base + ".png"))
        print("measuring the cameras...", flush=True)
        na, nb = _numbers(da, beats), _numbers(db, beats)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if not keep:
            for d in (da, db):
                shutil.rmtree(d, ignore_errors=True)
    rep = dict(video=name, beats=beats, seconds=round(n / fps, 2), t0=round(t0, 2), res="%dx%d" % (W, H),
               render=res, samples=samples, made=time.strftime("%Y-%m-%d %H:%M"), took=int(time.time() - t_start),
               a=dict(label=la, over=over_a, grade=ga, numbers=na), b=dict(label=lb, over=over_b, grade=gb, numbers=nb),
               mp4=os.path.basename(mp4), still=base + ".png")
    with open(os.path.join(out_dir, base + ".json"), "w", encoding="utf8") as f:
        json.dump(rep, f, indent=1, ensure_ascii=False)
    print("\ncompare %s, %s (%.1f s): A = %s, B = %s" % (name, "beat %d" % beats[0] if len(beats) == 1 else
                                                         "beats %d-%d" % (beats[0], beats[-1]), n / fps, la, lb))
    print("\n".join(table(na, nb)))
    print("done -> %s (took %d s)" % (mp4, rep["took"]))
    return rep


# ------------------------------------------------------------------ tests (no Blender, no clip)
def check():
    assert parse_beats("3", 10) == [3] and parse_beats("0-5", 10) == [0, 1, 2, 3, 4, 5]
    assert parse_beats(" 5 - 2 ", 10) == [2, 3, 4, 5], "a backwards run is turned round"
    for bad, n in (("x", 10), ("3,5", 10), ("10", 10), ("0-%d" % MAX_BEATS, 40), ("", 5)):
        try:
            parse_beats(bad, n)
            raise AssertionError("beats %r should fail" % bad)
        except ValueError:
            pass
    assert parse_side("") == {} and parse_side('{"camera": "measured"}') == {"camera": "measured"}
    for bad in ("[1]", "camera", '{"beats": []}', '{"Bad Key": 1}'):
        try:
            parse_side(bad)
            raise AssertionError("side %r should fail" % bad)
        except ValueError:
            pass
    assert label({}) == "as it is" and label({"camera": "measured", "grade": "rich"}) == "camera measured, grade rich"
    assert label({"anim_style": "smooth"}) == "anim style smooth" and label({"music_db": 30}) == "music db 30"
    assert slug({}) == "now" and slug({"camera": "measured"}) == "camera-measured"
    assert slug({"grade": "rich", "camera": "measured"}) == "grade-rich_camera-measured"
    assert sound_only({"music": "x.mp3", "camera": "measured"}) == ["music"]
    # the numbers: a push from 10 to 8 over 2 s is +10 %/s; one of two shots rolls
    s1 = [(0.0, 10.0, 60.0, 0.0), (1.0, 9.0, 60.0, 0.0), (2.0, 8.0, 60.0, 0.0)]
    s2 = [(2.0, 6.0, 50.0, 0.0), (3.0, 6.0, 50.0, 2.5)]
    x = camera_numbers([(0.0, 2.0, s1), (2.0, 3.0, s2)])
    assert x == dict(shots=2, every=1.5, push=5.0, roll=50, fov=55), x
    assert camera_numbers([])["shots"] == 0
    assert any("Push" in ln for ln in table(x, x))
    print("compare rules: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
        sys.exit(0)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clip")
    ap.add_argument("--beats", required=True, help="one beat (3) or a run (0-5)")
    ap.add_argument("--a", default="{}", help="side A's plan.json changes, a JSON object ({} = as it is)")
    ap.add_argument("--b", default='{"camera": "measured"}', help="side B's plan.json changes")
    ap.add_argument("--label-a")
    ap.add_argument("--label-b")
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--keep", action="store_true", help="keep the two throwaway copies")
    a = ap.parse_args()
    try:
        run(os.path.abspath(a.clip), a.beats, a.a, a.b, a.label_a, a.label_b, a.res, a.samples, a.jobs, a.keep)
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        sys.exit(str(e))
