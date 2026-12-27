"""Pacing report for one of our own videos: how its shots, hook, sound and captions are timed.

    python make_video.py pacing <name> [--no-sheet]
    python tools/pacing.py <clip dir> [--no-sheet]

Reads the clip's own data, no network and no outside program but ffmpeg's libraries (through OpenCV):
  - the camera cuts, rebuilt from plan.json like `check` does (well under a second, no Blender, still works after
    `cleanup` removed the frames and bakes)
  - timings.json (the words), sfx.json and dips.json (written by the render), the captions as post.spoken_captions
    burns them in
  - clean.mp4 (else out.mp4) for the sheet's thumbnails

Writes <clip>/pacing.json (every number) and <clip>/pacing.jpg (a timeline strip: a thumbnail per shot, the cuts,
words, captions and sound marks), shown on the dashboard's video page. Prints a summary and FLAG lines: things off
the house style (the town-story-scripts skill: "a new picture about every 1.4 seconds"; `check`'s 3 s shot limit and its
HOOK rule). Flags are advice, not errors: the exit code is 0 unless the clip can't be read.

The report describes plan.json. When plan.json, timings.json or the audio changed after out.mp4 was made (the same
test as `verify`), it says so: the numbers are then for the next render, not the video on disk.

Idea from bencefullxx-ai's fork (a breakdown of a finished video), written fresh for our own data.
"""
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "bounce")

# house style (see the module docstring); the flags below compare against these
SHOT_MAX = 3.05            # s: `check` says "max 3 s" (with the same 0.05 s slack)
PACE = (0.5, 1.2)          # shots a second: the most-viewed Shorts hold a shot ~1.4 s (0.8-2 s); `check` warns
                           # over 70 cuts a minute (#2, make_video.CUTS_PER_MIN)
FIRST_CUT_BY = 2.0         # s: the hook's first new picture
VOICE_GAP = 1.0            # s: a silence this long in the narration
CAPTION_FLASH = 0.15       # s: a caption shorter than this is counted (not flagged: one-word captions of "in" or
                           # "his" are often 2-3 frames, which is the style)
ON_WORD = 2                # frames: a cut this close to a word's start lands "on the word"
SFX_NEAR_CUT = 2           # frames: a sound this close to a cut lands with it
WINDOW = 5.0               # s: cut-rate windows over the video


def _paths():
    for p in (os.path.join(B, "tools"), os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"),
              os.path.join(ROOT, "tools"), ROOT):
        if p not in sys.path:
            sys.path.insert(0, p)


def _load(clip, name, default):
    p = os.path.join(clip, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def _cut_at(t, words, fps):
    """Where a cut at t lands against the narration: "on a word" (within ON_WORD frames of a word starting),
    "mid-word" (inside a word otherwise) or "pause" (between words, or before / after the voice)."""
    tol = ON_WORD / fps
    if any(abs(t - w0) <= tol for w0, _w1 in words):
        return "on a word"
    if any(w0 < t < w1 for w0, w1 in words):
        return "mid-word"
    return "pause"


def _hook_motion(st, beats, upto, fps):
    """The hook's movement in its first `upto` seconds, with check's measure (make_video._hook_action) applied to
    each beat that starts in that time, over the part of it inside the window. -> (big enough, what moved)."""
    import make_video
    best = None
    for b in beats:
        if b["t0"] >= upto:
            break
        secs = min(upto, b["t1"]) - b["t0"]
        if secs * fps < 1:
            continue
        ok, what = make_video._hook_action(b["scene"], secs=secs, fps=fps)
        if ok:
            return True, "beat %d: %s" % (b["i"], what)
        best = best or "beat %d: %s" % (b["i"], what)
    return False, best or "nothing staged"


def build(clip):
    """Every number of the report -> dict (what pacing.json holds, plus "flags")."""
    _paths()
    import plan_story
    import post
    st = plan_story.load_clip(clip)
    fps = st.FPS
    plan = _load(clip, "plan.json", {})
    tm = _load(clip, "timings.json", None)
    if tm is None:
        raise FileNotFoundError("no timings.json in %s: make the voice first" % clip)

    beats = []
    for i, seg in enumerate(st.SEGMENTS):
        os.environ["SEG"] = str(i)
        S = st.build(i)
        f0, f1 = st.frames_of(seg[1], seg[2])
        b = dict(i=i, name=seg[0], set=seg[3], t0=f0 / fps, t1=f1 / fps, scene=S)
        # in whole frames (what the video shows): a beat's first camera at its t=0 is the same cut as its start
        fr = {f0} | {f0 + round(c[0] * fps) for c in S.cuts}
        b["cuts"] = sorted(f / fps for f in fr if f0 <= f < f1)
        beats.append(b)
    end = beats[-1]["t1"] if beats else tm["duration"]

    # ---- shots
    starts = sorted({c for b in beats for c in b["cuts"]})
    words = [tuple(t) for t in tm["times"]]
    shots = []
    for k, s0 in enumerate(starts):
        s1 = starts[k + 1] if k + 1 < len(starts) else end
        beat = next(b["i"] for b in beats if b["t0"] - 1e-6 <= s0 < b["t1"])
        shots.append(dict(t0=round(s0, 3), t1=round(s1, 3), len=round(s1 - s0, 3), beat=beat,
                          lands="start" if k == 0 else _cut_at(s0, words, fps)))
    lens = [s["len"] for s in shots]
    lands = {k: sum(1 for s in shots[1:] if s["lands"] == k) for k in ("on a word", "mid-word", "pause")}
    windows = []
    t = 0.0
    while t < end - 1e-6:
        e = min(end, t + WINDOW)
        if end - e < WINDOW / 2:                  # a short tail joins the last window instead of its own
            e = end
        n = sum(1 for s in shots if t <= s["t0"] < e)
        windows.append(dict(t0=round(t, 2), t1=round(e, 2), shots=n, per_s=round(n / (e - t), 2)))
        t = e

    # ---- the hook
    first_cut = shots[1]["t0"] if len(shots) > 1 else None
    hook = dict(first_cut=first_cut)
    for secs in (1, 2, 3):
        ok, what = _hook_motion(st, beats, secs, fps)
        hook["motion_%ds" % secs] = dict(big=ok, what=what)

    # ---- sound
    sfx = _load(clip, "sfx.json", [])
    dips = _load(clip, "dips.json", [])
    cut_times = starts[1:]
    near = SFX_NEAR_CUT / fps
    sounds = []
    for ev in sfx:
        t0 = ev[0]
        dc = min((t0 - c for c in cut_times), key=abs, default=None)
        sounds.append(dict(t=t0, name=ev[1], to_cut=None if dc is None else round(dc, 3),
                           with_cut=dc is not None and abs(dc) <= near))
    gaps = []                                      # silences in the narration, the lead-in and tail included
    prev = 0.0
    for w0, w1 in words + [(tm["duration"], tm["duration"])]:
        if w0 - prev > 0.3:
            gaps.append(dict(t0=round(prev, 2), t1=round(w0, 2), len=round(w0 - prev, 2)))
        prev = max(prev, w1)

    # ---- captions (as burned in; the same fade-to-black clipping as story_render)
    fade_ends = []
    pbeats = plan.get("beats") or []
    if len(pbeats) == len(beats):
        fade_ends = [b["t1"] for b, pb in zip(beats, pbeats) if pb.get("fade_out")]
    try:
        caps, mode, _w, _t = post.spoken_captions(clip, plan, fade_ends)
    except ValueError as e:
        caps, mode = [], "unknown (%s)" % e
    on = [round(c[1] - c[0], 3) for c in caps]
    cap_gaps = sorted(([round(b_[0] - a_[1], 3), round(a_[1], 3)] for a_, b_ in zip(caps, caps[1:])
                       if b_[0] - a_[1] > 0.05), reverse=True)

    # ---- is it the video on disk?
    video = next((os.path.join(clip, f) for f in ("clean.mp4", "out.mp4") if os.path.exists(os.path.join(clip, f))),
                 None)
    stale = []
    if os.path.exists(os.path.join(clip, "out.mp4")):
        import verify
        stale = verify.changed_after(clip, os.path.join(clip, "out.mp4"))

    r = dict(
        name=os.path.basename(os.path.normpath(clip)), fps=fps, seconds=round(end, 3), beats=len(beats),
        rendered=os.path.exists(os.path.join(clip, "out.mp4")), changed_after_render=stale,
        shots=shots,
        shot_stats=dict(count=len(shots), per_s=round(len(shots) / end, 2) if end else 0,
                        median=round(statistics.median(lens), 2) if lens else 0,
                        longest=sorted(shots, key=lambda s: -s["len"])[:3], cuts_land=lands),
        windows=windows, hook=hook,
        sound=dict(sfx=sounds, with_cut=sum(1 for s in sounds if s["with_cut"]), dips=dips, voice_gaps=gaps),
        captions=dict(mode=mode, count=len(caps),
                      on_screen=dict(min=min(on), median=round(statistics.median(on), 3), max=max(on)) if on else {},
                      gaps=cap_gaps[:5], flashes=[[round(c[0], 3), c[2]] for c in caps if c[1] - c[0] < CAPTION_FLASH],
                      list=[[round(c[0], 3), round(c[1], 3), c[2]] for c in caps]),
        words=[[round(w0, 3), round(w1, 3)] for w0, w1 in words],
        video=os.path.basename(video) if video else None)
    r["flags"] = flags(r)
    for b in beats:
        b.pop("scene")
    r["beat_list"] = beats
    return r


def flags(r):
    """The house-style outliers, one plain sentence each."""
    out = []
    for s in r["shots"]:
        if s["len"] > SHOT_MAX:
            out.append("shot %.1f-%.1fs (beat %d) holds %.1f s: over %d s" % (s["t0"], s["t1"], s["beat"], s["len"],
                                                                             round(SHOT_MAX)))
    ps = r["shot_stats"]["per_s"]
    if ps and not PACE[0] <= ps <= PACE[1]:
        out.append("%.2f shots a second over the video: the most-viewed Shorts hold a shot about 1.4 s (%s)"
                   % (ps, "slow" if ps < PACE[0] else "busy"))
    fc = r["hook"]["first_cut"]
    if fc is None or fc > FIRST_CUT_BY:
        out.append("the first cut comes %s: a new picture by %g s holds the hook"
                   % ("never" if fc is None else "at %.1f s" % fc, FIRST_CUT_BY))
    if not r["hook"]["motion_1s"]["big"]:
        out.append("nothing big moves in the first second (%s)" % r["hook"]["motion_1s"]["what"])
    for g in r["sound"]["voice_gaps"]:
        if g["len"] >= VOICE_GAP and g["t0"] > 0 and g["t1"] < r["seconds"] - 0.5:
            out.append("%.1f s with no voice at %.1f-%.1fs" % (g["len"], g["t0"], g["t1"]))
    return out


def report(clip, sheet=True):
    """Build, write pacing.json (+ pacing.jpg), print the summary. -> the report dict."""
    r = build(clip)
    with open(os.path.join(clip, "pacing.json"), "w", encoding="utf8") as f:
        json.dump(r, f, indent=1)
    if sheet:
        import pacing_sheet
        r["sheet"] = pacing_sheet.draw(clip, r)
    s = r["shot_stats"]
    print("pacing %s: %.1f s, %d beats, %d shots (%.2f a second, median %.2f s)"
          % (r["name"], r["seconds"], r["beats"], s["count"], s["per_s"], s["median"]))
    if r["changed_after_render"]:
        print("    (warning) changed after the render: %s. This report describes the plan, not the video on disk "
              "(render again to match)" % ", ".join(r["changed_after_render"]))
    elif not r["rendered"]:
        print("    (warning) no out.mp4 yet: this report describes the plan")
    print("  longest:   " + ", ".join("%.1f s at %.1fs" % (x["len"], x["t0"]) for x in s["longest"]))
    print("  cuts land: " + ", ".join("%d %s" % (v, k) for k, v in s["cuts_land"].items()))
    print("  cut rate:  " + "  ".join("%g-%gs %.1f/s" % (w["t0"], w["t1"], w["per_s"]) for w in r["windows"]))
    h = r["hook"]
    print("  hook:      first cut %s; big motion by 1 s %s, 2 s %s, 3 s %s"
          % ("none" if h["first_cut"] is None else "%.2fs" % h["first_cut"],
             *("yes" if h["motion_%ds" % k]["big"] else "no" for k in (1, 2, 3))))
    so = r["sound"]
    print("  sound:     %d effects, %d with a cut, %d music dip(s), %d silence(s) over 0.3 s"
          % (len(so["sfx"]), so["with_cut"], len(so["dips"]), len(so["voice_gaps"])))
    c = r["captions"]
    if c["on_screen"]:
        print("  captions:  %d (%s), on screen %.2f-%.2f s (median %.2f), %d under %.2f s, longest gap %s"
              % (c["count"], c["mode"], c["on_screen"]["min"], c["on_screen"]["max"], c["on_screen"]["median"],
                 len(c["flashes"]), CAPTION_FLASH, "%.2f s at %.1fs" % tuple(c["gaps"][0]) if c["gaps"] else "none"))
    for fl in r["flags"]:
        print("    ~ FLAG: " + fl)
    print("%d flag(s)%s" % (len(r["flags"]), "; sheet -> " + r["sheet"] if r.get("sheet") else ""))
    return r


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    report(os.path.abspath(args[0]), sheet="--no-sheet" not in sys.argv)
