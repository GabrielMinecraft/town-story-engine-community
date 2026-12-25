"""Render a segmented story clip end to end.

    python bounce/tools/story_render.py <clip_dir> [--res 540x960] [--samples 12] [--quality preview|final]
                                        [--segs 0,3,5] [--only-post | --render-only] [--jobs 3] [--threads N]
                                        [--fresh]

A segment whose bake, settings and render files are the same as at its last finished render keeps its frames
(run.py's render cache); --fresh renders every one anyway.

<clip_dir>/plan.json gives the segments (read by plan_story.load_clip: no code from the folder runs; only a clip
without plan.json uses a hand-written story.py); timings.json holds word times; audio/vo.wav the voice.
Steps: each segment -> run.py (frames in <clip>/segs/<i>/frames) -> joined into <clip>/frames (absolute numbering)
-> clean.mp4 (no captions, for thumbnails) -> word captions (1-2 words, just below the middle) -> sfx.json from the segments' "sfx" effects + impacts
-> audio mix (audio_tools/mix.py) -> <clip>/out.mp4.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path.insert(0, HERE)
import post  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--res", default="540x960")
ap.add_argument("--samples", type=int, default=12)
ap.add_argument("--quality", default=None)
ap.add_argument("--segs", default=None)
ap.add_argument("--only-post", action="store_true")
ap.add_argument("--render-only", action="store_true", help="render the segments and stop (no join, captions or mix)")
ap.add_argument("--threads", type=int, default=0, help="Blender threads per segment; 0 = Blender picks")
ap.add_argument("--ambience", action="store_true", help="add per-set ambience beds (off by default: user 2026-11-18)")
ap.add_argument("--jobs", type=int, default=3, help="segments rendered at the same time")
ap.add_argument("--grade", default=None, help="colour grade preset from grade.py (vivid, rich), or none; default: plan.json \"grade\", else vivid")
ap.add_argument("--music-db", default=None, help="music bed level under the voice, dB; \"off\" (or 100+) = no "
                "music. Default: plan.json \"music_db\", then settings.json \"music_db\", then 21")
ap.add_argument("--loudness", default=None, choices=("standard", "dynamic"),
                help="final loudness pass (audio_tools/mix.py): standard (compressed, even) or dynamic (two-pass, keeps "
                "whisper / shout contrast). Default: plan.json \"loudness\", then settings.json \"loudness\", then standard")
ap.add_argument("--fresh", action="store_true", help="re-render every segment, even unchanged ones (run.py cache)")
args = ap.parse_args()
clip = os.path.abspath(args.clip)

import plan_story  # noqa: E402
story = plan_story.load_clip(clip)                 # plan.json read directly: no code from the clip folder runs
FPS = story.FPS
segs = list(range(len(story.SEGMENTS))) if not args.segs else [int(s) for s in args.segs.split(",")]

# ------------------------------------------------------------------ 1. render segments
if not args.only_post:
    from concurrent.futures import ThreadPoolExecutor

    def render_seg(i):
        out = os.path.join(clip, "segs", str(i))
        cmd = [sys.executable, os.path.join(B, "run.py"), clip, "--fps", str(FPS),   # a clip folder: run.py loads
                                                                                        # its plan, segment SEG
               "--res", args.res, "--samples", str(args.samples), "--sheet-only", "--out", out,
               "--no-screen-signs"]                # drawn once on the joined, graded frames (step 3)
        if args.quality:
            cmd += ["--quality", args.quality]
        if args.threads > 0:
            cmd += ["--threads", str(args.threads)]
        if args.fresh:
            cmd += ["--fresh"]
        env = dict(os.environ, SEG=str(i))
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ok = r.returncode == 0 and "done ->" in r.stdout   # a crash after the text still fails (fejelude's fork)
        kept = "cached:" in r.stdout
        print("segment %d %s %s" % (i, story.SEGMENTS[i][0], ("ok (unchanged, kept)" if kept
                                                              else "ok") if ok else "FAILED"), flush=True)
        if not ok:
            print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
        seg_state[i] = "failed" if not ok else "kept" if kept else "drawn"
        return ok

    seg_state = {}
    with ThreadPoolExecutor(max(1, args.jobs)) as ex:
        results = list(ex.map(render_seg, segs))
    try:                                           # the work log (tools/worklog.py): which beats were drawn again
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import worklog
        worklog.record(clip, "render", size=args.res, quality=args.quality or "preview", fresh=bool(args.fresh),
                       beats=len(story.SEGMENTS), only=bool(args.segs), ok=all(results),
                       **{k: sorted(i for i, s in seg_state.items() if s == k) for k in ("drawn", "kept", "failed")})
    except Exception:
        pass
    if not all(results):
        sys.exit(1)
    if args.render_only:
        print("render-only: segments saved in %s, not joined" % os.path.join(clip, "segs"), flush=True)
        sys.exit(0)

# ------------------------------------------------------------------ 2. join frames
fdir = os.path.join(clip, "frames")
os.makedirs(fdir, exist_ok=True)
for f in glob.glob(os.path.join(fdir, "*.png")):
    os.remove(f)
import foley  # noqa: E402
_pp0 = os.path.join(clip, "plan.json")
prop_pops = (json.load(open(_pp0, encoding="utf8")) if os.path.exists(_pp0) else {}).get("prop_pops")
if prop_pops is None:                  # plan.json, else settings.json "prop_pops" (off unless asked for)
    sys.path.insert(0, ROOT)
    import settings                    # noqa: E402
    prop_pops = settings.load().get("prop_pops", False)
sfx, pairs, amb, dips = [], [], [], []
screen_signs = []               # plan "signs" with "screen" from every segment, in whole-video time (drawn by post.py)
prev_set = None
for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
    f0, f1 = story.frames_of(t0, t1)
    src = sorted(glob.glob(os.path.join(clip, "segs", str(i), "frames", "*.png")))
    if len(src) < f1 - f0:                     # a beat failed to draw: never make a video with a hole or a jump in it
        sys.exit("segment %d has %d frames, expected %d: not making a video with missing frames (a failed beat, "
                 "or `make_video.py cleanup` removed them): render it again with preview / final"
                 % (i, len(src), f1 - f0))           # never an empty or jumping video (idea from Taher640's fork)
    if len(src) > f1 - f0:
        print("segment %d has %d frames, expected %d (the extra are left out)" % (i, len(src), f1 - f0))
    for k, s in enumerate(src[: f1 - f0]):
        pairs.append((s, os.path.join(fdir, "%04d.png" % (f0 + k + 1))))
    bake = json.load(open(os.path.join(clip, "segs", str(i), "bake.json")))
    base = f0 / FPS
    fx, bed = foley.segment(bake, base, set_name, prev_set, pops=bool(prop_pops))
    sfx += fx
    if bed and args.ambience:          # ambience beds read as hiss/noise to the user: off unless asked for
        amb.append(bed)
    prev_set = set_name
    for e in bake.get("effects", []):
        if e["kind"] == "sfx":
            sfx.append([round(base + e["t"], 3), e["name"], e.get("gain", 1.0), e.get("dur"), e.get("skip"),
                        bool(e.get("carry"))])
            if e.get("dip"):                       # a big hit: mix.py drops the music out just before it
                dips.append(round(base + e["t"], 3))
    for sg in bake.get("screen_signs", []):         # its own segment only: a sign never leaks into the next beat
        sg = dict(sg, show=base + sg.get("show", 0.0), until=f1 / FPS,
                  vis=[[base + tv, on] for tv, on in sg.get("vis") or [[0.0, True]]])
        if sg.get("track"):
            sg["track"] = [[base + r[0]] + list(r[1:]) for r in sg["track"]]
        screen_signs.append(sg)
# no sound carries into a new place: cut each one (mix.py fades the last 0.25 s) at the next change of set
cuts = [story.frames_of(t0, t1)[0] / FPS for k, (_, t0, t1, sn, _) in enumerate(story.SEGMENTS)
         if k and sn != story.SEGMENTS[k - 1][3]]
for ev in sfx:
    if len(ev) > 5 and ev[5]:                      # a beat sfx marked "carry" rings on into the next place
        continue
    nxt = next((c for c in cuts if c > ev[0] + 1e-3), None)
    if nxt is not None:
        ev += [None] * (4 - len(ev))
        room = round(nxt - ev[0], 3)
        ev[3] = min(ev[3], room) if ev[3] else room
_pp = os.path.join(clip, "plan.json")                 # plan.json "grade": "rich" (risstxx8-hue's fork) / "none"
grade_name = args.grade or (json.load(open(_pp, encoding="utf8")).get("grade") if os.path.exists(_pp) else None) or "vivid"
if grade_name != "none":
    import grade
    if grade_name not in grade.PRESETS:
        sys.exit('plan.json "grade" must be "none" or one of %s, not %r' % (", ".join(sorted(grade.PRESETS)), grade_name))
    grade.grade_files(pairs, grade_name)
else:
    for s, d in pairs:
        shutil.copyfile(s, d)
# smooth scene changes (ypv6wbr4mt-a11y's fork): beat "fade_out": 0.9 = its last 0.9 s sinks to black; "fade_in": 0.6
# = up from black over its first 0.6 s, or [0.4, 0.6] = black for 0.4 s, then up over 0.6 s. Captions stay bright.
_beats = (json.load(open(_pp, encoding="utf8")).get("beats") or []) if os.path.exists(_pp) else []
fade_ends = []                                       # whole-video seconds where a fade_out reaches black
if len(_beats) == len(story.SEGMENTS) and any(bt.get("fade_out") or bt.get("fade_in") for bt in _beats):
    from PIL import Image as _Im
    for i, bt in enumerate(_beats):
        fo_, fi_ = bt.get("fade_out") or 0, bt.get("fade_in") or 0
        if not (fo_ or fi_):
            continue
        try:
            a_, d_ = (float(fi_[0]), float(fi_[1])) if isinstance(fi_, list) else (0.0, float(fi_))
            fo_ = float(fo_)
        except (TypeError, ValueError, IndexError):
            sys.exit('beat %d: "fade_in" is seconds or [delay, seconds], "fade_out" is seconds' % i)
        f0, f1 = story.frames_of(*story.SEGMENTS[i][1:3])
        if fo_:
            fade_ends.append(f1 / FPS)
        for f in range(f0, f1):
            u = 1.0
            if d_ or a_:
                u = min(u, max(0.0, ((f - f0) / FPS - a_) / d_) if d_ else (1.0 if (f - f0) / FPS >= a_ else 0.0))
            if fo_:
                u = min(u, max(0.0, (f1 - 1 - f) / (fo_ * FPS)))
            p_ = os.path.join(fdir, "%04d.png" % (f + 1))
            if u < 1.0 and os.path.exists(p_):
                u = u * u * (3 - 2 * u)
                _Im.open(p_).convert("RGB").point(lambda v, u=u: int(v * u + 0.5)).save(p_, compress_level=1)
sfx.sort(key=lambda e: e[0])
json.dump(sfx, open(os.path.join(clip, "sfx.json"), "w"))
json.dump(amb, open(os.path.join(clip, "amb.json"), "w"))
json.dump(sorted(dips), open(os.path.join(clip, "dips.json"), "w"))

# ------------------------------------------------------------------ 3. word captions (one word at a time, lowercase)
tm = json.load(open(os.path.join(clip, "timings.json")))
words, times = tm["words"], tm["times"]
cp = os.path.join(clip, "captions.json")       # a dub (tools/dub.py): staging keeps the source words, captions
if os.path.exists(cp):                         # show the spoken language
    c = json.load(open(cp, encoding="utf8"))
    words, times = c["words"], c["times"]
pp = os.path.join(clip, "plan.json")
plan_cfg = json.load(open(pp, encoding="utf8")) if os.path.exists(pp) else {}
hl = plan_cfg.get("highlights") or {}
hl = {w.lower().strip('".,!?;:¿¡'): style for style in ("gold", "red") for w in hl.get(style, [])}
caps, ws = [], []
for k, w in enumerate(words):
    t0 = times[k][0]
    nxt = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
    # a pause of over half a second (a dramatic silence): the word clears 0.35 s after it's said, not at the next
    # word (idea from anthonyFalter's fork)
    t1 = min(nxt, times[k][1] + 0.35) if nxt - times[k][1] > 0.5 else nxt
    t1 = min([t1] + [e for e in fade_ends if e > t0])  # no word hangs over the black after a fade_out
    text = w.replace("—", " ").replace("–", " ").strip('".,!?;:¿¡ ').lower()
    if text:
        if text in hl:                             # plan "highlights": that word in capitals, gold or red
            caps.append([t0, t1, text.upper(), "word_" + hl[text]])
        else:
            caps.append([t0, t1, text, "word"])
        ws.append((caps[-1][2], t0, t1, times[k][1], post.clause_end(w), hl.get(text)))
cap_mode = plan_cfg.get("captions")                # "word" (one at a time, the default) | "group" (2-4 word phrases,
if cap_mode is None:                               # the word being said in yellow; davidhagan3211-stack's fork)
    sys.path.insert(0, ROOT)
    import settings                                # noqa: E402
    cap_mode = settings.load().get("captions", "word")
if cap_mode == "group":
    caps = post.group_captions(ws)
elif cap_mode in ("caps_top", "lower_mid"):        # one word at a time, in CAPS above the heads / small and lower
    tag = "word_top" if cap_mode == "caps_top" else "word_low"   # (risstxx8-hue's fork)
    caps = [[c0, c1, tx.upper() if cap_mode == "caps_top" else tx, tag + st[4:]] for c0, c1, tx, st in caps]
elif cap_mode != "word":
    sys.exit('plan.json / settings.json "captions" must be "word", "group", "caps_top" or "lower_mid", not %r'
             % cap_mode)
mark = plan_cfg.get("watermark")                   # channel name low in the frame (noahchowdhury963-hue's fork):
if mark is None:                                   # plan.json, else settings.json "watermark"; "" or none = off
    sys.path.insert(0, ROOT)
    import settings                                # noqa: E402
    mark = settings.load().get("watermark", "")
cap_color = plan_cfg.get("caption_color")           # "#FFE600": the spoken-word captions in that colour, not white
if cap_color is None:                                # (plan.json, else settings.json; idea from yashhhh200's fork)
    sys.path.insert(0, ROOT)
    import settings                                        # noqa: E402
    cap_color = settings.load().get("caption_color")
try:
    post._hex(cap_color)
except ValueError as e:
    sys.exit(str(e))
# beat "caption_y": 0.86 = that beat's spoken captions sit 86 % down the frame (0.61 is normal), off a face or a sign
# (samjennings975-oss's fork). A caption goes by the beat it starts in.
cap_y = []
for i, bt in enumerate(_beats if len(_beats) == len(story.SEGMENTS) else []):
    if bt.get("caption_y") is None:
        continue
    try:
        y_ = float(bt["caption_y"])
    except (TypeError, ValueError):
        y_ = -1.0
    if not 0.1 <= y_ <= 0.92:
        sys.exit('beat %d: "caption_y" is a share of the frame height from the top, 0.1 to 0.92 (0.61 is normal), '
                 'not %r' % (i, bt["caption_y"]))
    f0, f1 = story.frames_of(*story.SEGMENTS[i][1:3])
    cap_y.append([f0 / FPS, f1 / FPS, y_])
# plan "hook": "NOBODY CAN LIE" or {"text", "until": seconds | "wN" (word N of the whole script), "color"}: the
# rule as a big banner near the top, from the start to the end of the first beat (idea from Ricky-001-2's fork)
hook = plan_cfg.get("hook")
if hook:
    hook = {"text": hook} if isinstance(hook, str) else dict(hook)
    text_ = str(hook.get("text") or "").strip()
    until = hook.get("until", story.SEGMENTS[0][2])
    try:
        if isinstance(until, str) and until.startswith("w"):
            until = times[int(until[1:])][0]
        until = float(until)
        post._hex(hook.get("color"))
    except (ValueError, IndexError) as e:
        sys.exit('plan.json "hook": "until" is seconds or "wN" (word N of the script), "color" like "#facc15" (%s)'
                 % e)
    if not text_:
        sys.exit('plan.json "hook" needs "text"')
    if cap_mode == "caps_top":
        sys.exit('plan.json "hook" and "captions": "caps_top" both sit at the top of the frame: use one of them')
    hook = dict(t0=0.0, t1=min(until, tm["duration"]), text=text_, color=hook.get("color"))
data = dict(fps=FPS, captions=caps, effects=[], screen_signs=screen_signs, watermark=str(mark or "").strip(),
            caption_y=cap_y, hook=hook or None, **({"caption_color": cap_color} if cap_color else {}))
# the graded frames before captions -> clean.mp4 (no sound): tools/thumbnail.py grabs caption-free frames from it
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(fdir, "%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast",
                os.path.join(clip, "clean.mp4")], check=True)
post.captions(fdir, data)

# ------------------------------------------------------------------ 4. audio + encode
music_db = args.music_db or plan_cfg.get("music_db")      # "off" / 100+ = no music (idea from anthonyFalter's fork)
if music_db is None:
    sys.path.insert(0, ROOT)
    import settings                                        # noqa: E402
    music_db = settings.load().get("music_db", 21)
loudness = args.loudness or plan_cfg.get("loudness")      # "dynamic" = two-pass, keeps contrast (IpYosh's fork)
if loudness is None:
    sys.path.insert(0, ROOT)
    import settings                                        # noqa: E402
    loudness = settings.load().get("loudness", "standard")
subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]], cwd=clip,
               check=True, env=dict(os.environ, MUSIC_DB=str(music_db), LOUDNESS=str(loudness)))
post.sheet(fdir, clip, FPS, per=FPS * 3, cols=8, w=120)
silent = os.path.join(clip, "silent.mp4")
post.encode(fdir, silent, FPS)
out = os.path.join(clip, "out.mp4")
# no -shortest: with B-frames it can cut the last frame or two when the audio ends a hair before the picture (a
# 1515-frame video came out with 1514); +faststart puts the index first, so it starts playing at once on the web.
# (From RollyPanda's fork, 2026-12-23.)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(clip, "audio", "final_audio.wav"),
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", out], check=True)
print("done ->", out)
