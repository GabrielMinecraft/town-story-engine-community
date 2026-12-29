"""Checks a rendered video FILE before anyone reviews or uploads it (the parts of STORY_PIPELINE section 5 a program
can do). Runs by itself at the end of `make_video.py final`; on demand:

    python make_video.py verify <name> [--preview]
    python tools/verify.py <clip dir> [--preview]

Problems (counted, exit code 1):
  - out.mp4 missing or unreadable
  - not 1080x1920 (540x960 with --preview), not 24 fps, no audio stream
  - its length is off from timings.json's duration by more than 0.3 s (a cut-off encode, a short mix)
  - sfx.json / amb.json missing (story_render always writes them: their absence means the render didn't finish)
  - the sound is silent (integrated loudness under -40 LUFS)
Warnings (printed, not counted):
  - loudness more than 2 LU away from the mix's -14 LUFS target (audio_tools/mix.py)
  - true peak above -1 dBTP (can crackle after the apps re-encode it; the finished videos measure -3.8)
  - picture count: out.mp4's frames vs the PNGs in <clip>/frames (when they are still there and not newer than
    out.mp4), else vs timings.json's duration x 24 (more than 0.3 s of pictures off)
  - voice not at least 6 dB over the music, from the levels audio_tools/mix.py wrote to mix.json
  (the last three from ypv6wbr4mt-a11y's fork, bounce/tools/finish_video.py)
  - out.mp4 is older than plan.json / timings.json / audio/vo.wav / audio/music.wav / captions.json: something
    changed after the render, so the file may not show the current version (render again, or ignore it if the
    edit didn't change the picture or sound)

Needs ffprobe / ffmpeg (python setup_check.py installs them). Standard library only. Measured 2026-12-21 on the
finished videos: lengths match timings.json within 0.03 s, loudness -14.2 LUFS, about 1 s per video.
Idea from kimcm86's fork (tools/bug_check.py), rewritten for this repo's folders.
"""
import json
import os
import re
import shutil
import subprocess
import sys

FPS = 24               # the default; a plan's own "fps" (or STORY_FPS) wins, see _fps()
FINAL, PREVIEW = (1080, 1920), (540, 960)
LEN_TOL = 0.3          # seconds: measured worst case on the finished videos is 0.03
TARGET_LUFS, LUFS_TOL, SILENT_LUFS = -14.0, 2.0, -40.0
PEAK_MAX = -1.0        # dBTP (true peak); mix.py masters to TP=-1, the finished videos measure -3.8
VOICE_OVER_MUSIC = 6.0  # dB the voice's level should sit over the music's (mix.json; MUSIC_DB default is 22)
SOURCES = ("plan.json", "timings.json", "captions.json", os.path.join("audio", "vo.wav"),
           os.path.join("audio", "music.wav"))


def changed_after(clip, mp4):
    """The clip's sources (SOURCES) changed after mp4 was made, as "plan.json", "audio/vo.wav"... (also used by
    tools/pacing.py: its report is built from the plan, so it only describes the video while these are older)."""
    t_out = os.path.getmtime(mp4)
    return [s.replace(os.sep, "/") for s in SOURCES
            if os.path.exists(os.path.join(clip, s)) and os.path.getmtime(os.path.join(clip, s)) > t_out + 1]


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_frames",
                        "-show_entries", "format=duration", "-of", "json", path], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or "ffprobe failed").strip().splitlines()[-1])
    return json.loads(r.stdout)


def _loudness(path):
    """(integrated loudness LUFS, true peak dBTP) of the file's sound; either is None if ffmpeg can't measure it.
    peak=true: ypv6wbr4mt-a11y's fork (finish_video.py)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    err = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else r.stderr
    m = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", err)
    p = re.findall(r"Peak:\s+(-?[\d.]+|-inf)", err)
    lufs = None if not m else -120.0 if m[-1] == "-inf" else float(m[-1])
    peak = None if not p else -120.0 if p[-1] == "-inf" else float(p[-1])
    return lufs, peak


def _fps(clip):
    """The frame rate this clip renders at: env STORY_FPS, else plan.json "fps", else 24 (bounce/tools/plan_story)."""
    try:
        with open(os.path.join(clip, "plan.json"), encoding="utf-8-sig") as f:
            p = json.load(f)
    except (OSError, ValueError):
        p = {}
    try:
        return int(os.environ.get("STORY_FPS") or p.get("fps") or FPS)
    except (TypeError, ValueError):
        return FPS


def _frame_check(clip, video, mp4, dur_want):
    """A warning line if out.mp4 has a different number of pictures than were drawn, else None
    (ypv6wbr4mt-a11y's fork). Exact against <clip>/frames when those PNGs are the ones out.mp4 was made from
    (make_video.py cleanup deletes them; a later render rewrites them), else against timings.json x FPS."""
    try:
        got = int(video.get("nb_frames") or 0)
    except (TypeError, ValueError):
        got = 0
    if not got:
        return None
    pngs = [os.path.join(clip, "frames", f) for f in os.listdir(os.path.join(clip, "frames"))
            if f.endswith(".png")] if os.path.isdir(os.path.join(clip, "frames")) else []
    if pngs and max(os.path.getmtime(f) for f in pngs) <= os.path.getmtime(mp4) + 1:
        if got != len(pngs):
            return ("out.mp4 has %d pictures but %d were drawn in frames/: some were lost in the encode, "
                    "render again" % (got, len(pngs)))
        return None
    fps = _fps(clip)
    if dur_want is not None and abs(got - dur_want * fps) > LEN_TOL * fps:
        return ("out.mp4 has %d pictures, timings.json's %.2f s needs about %d: pictures missing or extra, "
                "render again" % (got, dur_want, round(dur_want * fps)))
    return None


def _mix_check(clip):
    """A warning line if mix.json (audio_tools/mix.py) says the music sat too close to the voice, else None."""
    p = os.path.join(clip, "mix.json")
    if not os.path.exists(p):
        return None
    try:
        m = json.load(open(p, encoding="utf8"))
        if m.get("music_off"):
            return None
        gap = float(m["voice_rms_db"]) - float(m["bed_rms_db"])
    except (ValueError, KeyError, TypeError):
        return "mix.json can't be read: voice-over-music level not checked"
    if gap < VOICE_OVER_MUSIC:
        return ("the voice is only %.1f dB over the music (want %g or more): the words may be hard to hear, "
                "raise MUSIC_DB" % (gap, VOICE_OVER_MUSIC))
    return None


def music_changes(clip):
    """#99: what music plays from when, [[t, label], ...] from mix.json, or [] for one track the whole video."""
    try:
        return json.load(open(os.path.join(clip, "mix.json"), encoding="utf8")).get("music_changes") or []
    except (OSError, ValueError, AttributeError):
        return []


def check(clip, preview=False):
    """-> (problems, warnings, info) lists of plain-English lines for one clip folder."""
    problems, warnings, info = [], [], []
    mp4 = os.path.join(clip, "out.mp4")
    if not os.path.exists(mp4):
        return ["out.mp4 is missing: render the video first (make_video.py final)"], warnings, info
    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        return ["ffprobe / ffmpeg not found: run  python setup_check.py"], warnings, info
    try:
        meta = _probe(mp4)
    except Exception as e:  # noqa: BLE001  (an unreadable file is the problem)
        return ["out.mp4 can't be read (%s): render it again" % e], warnings, info
    streams = meta.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        problems.append("out.mp4 has no picture")
    else:
        want = PREVIEW if preview else FINAL
        got = (video.get("width"), video.get("height"))
        if got != want:
            kind = " (preview size: run make_video.py final)" if got == PREVIEW and not preview else ""
            problems.append("out.mp4 is %sx%s, want %dx%d%s" % (got[0], got[1], want[0], want[1], kind))
        rate = video.get("r_frame_rate", "")
        try:
            n, d = rate.split("/")
            fps = float(n) / float(d)
        except (ValueError, ZeroDivisionError):
            fps = None
        want_fps = _fps(clip)
        if fps is None or abs(fps - want_fps) > 0.01:
            problems.append("out.mp4 runs at %s fps, want %d" % (rate or "?", want_fps))
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    if not has_audio:
        problems.append("out.mp4 has no sound")
    dur = float(meta.get("format", {}).get("duration") or 0.0)
    info.append("%.2f s" % dur)
    tp = os.path.join(clip, "timings.json")
    want_dur = None
    if os.path.exists(tp):
        try:
            want_dur = float(json.load(open(tp, encoding="utf8"))["duration"])
            if abs(dur - want_dur) > LEN_TOL:
                problems.append("out.mp4 is %.2f s long but timings.json says %.2f s: the encode or the sound mix "
                                "was cut short, render again" % (dur, want_dur))
        except (ValueError, KeyError, TypeError):
            warnings.append("timings.json has no readable duration: length not checked")
    else:
        warnings.append("no timings.json: length not checked")
    if video is not None:
        w = _frame_check(clip, video, mp4, want_dur)
        if w:
            warnings.append(w)
    for f in ("sfx.json", "amb.json"):
        if not os.path.exists(os.path.join(clip, f)):
            problems.append("%s is missing: the render didn't finish its sound step" % f)
    if has_audio:
        lufs, peak = _loudness(mp4)
        if lufs is None:
            warnings.append("loudness couldn't be measured")
        else:
            info.append("%.1f LUFS" % lufs)
            if lufs < SILENT_LUFS:
                problems.append("the sound is silent (%.1f LUFS): check audio/final_audio.wav and the voice" % lufs)
            elif abs(lufs - TARGET_LUFS) > LUFS_TOL:
                warnings.append("loudness %.1f LUFS, the mix aims for %.0f: listen to it" % (lufs, TARGET_LUFS))
        if peak is not None:
            info.append("peak %.1f dBTP" % peak)
            if peak > PEAK_MAX:
                warnings.append("true peak %.1f dBTP, over %g: it may crackle once the app re-encodes it; listen to "
                                "the loudest bit" % (peak, PEAK_MAX))
        w = _mix_check(clip)
        if w:
            warnings.append(w)
        mc = music_changes(clip)
        if mc:
            info.append("music: " + "; ".join("%s from %.1f s" % (lbl, t) for t, lbl in mc))
    newer = changed_after(clip, mp4)
    if newer:
        warnings.append("changed after this render: %s (render again if the edit changes the video)"
                        % ", ".join(newer))
    return problems, warnings, info


def report(clip, preview=False):
    """Print the result like make_video.py check does; returns the number of problems."""
    problems, warnings, info = check(clip, preview)
    print("verify %s: %s" % (os.path.basename(os.path.normpath(clip)), ", ".join(info) or "-"))
    for p in problems:
        print("    - " + p)
    for w in warnings:
        print("    (warning) " + w)
    print("%d problem(s)" % len(problems))
    return len(problems)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    sys.exit(1 if report(args[0], "--preview" in sys.argv) else 0)
