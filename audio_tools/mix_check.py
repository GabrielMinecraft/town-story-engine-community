"""Self-test of the music changes in audio_tools/mix.py (#99): python audio_tools/mix_check.py --check

Builds throwaway clip folders in a temp directory (a silent voice, so nothing is ducked and the music shows), runs
mix.py in each and checks:
  - no music.json: one track, no sections reported (the mix as before the beat key existed)
  - bed -> musicbox (0.8 s fade) -> off -> upbeat (a hard cut): the four sections at their times, each levelled on
    its own (within 1.5 dB of each other), exact silence where it's off, no click at any change (the biggest
    sample-to-sample jump at a change no bigger than the music's own), and its own upbeat track for that section
  - a change at 0 sets the opening music
  - plan_story.music_change() reads the short and the long form and refuses bad keys and negative times
Needs ffmpeg (mix.py's loudness pass). Exits 1 on the first failure.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIX = os.path.join(ROOT, "audio_tools", "mix.py")
SR = 48000


def _clip(base, name, seconds, plan=None, changes=None):
    d = os.path.join(base, name)
    os.makedirs(os.path.join(d, "audio"))
    w = wave.open(os.path.join(d, "audio", "vo.wav"), "w")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b"\0\0" * int(seconds * SR)); w.close()
    if plan:
        json.dump(plan, open(os.path.join(d, "plan.json"), "w"))
    if changes:
        json.dump(changes, open(os.path.join(d, "music.json"), "w"))
    return d


def _mix(d, seconds):
    r = subprocess.run([sys.executable, MIX, str(seconds)], cwd=d, capture_output=True, text=True)
    if r.returncode:
        raise AssertionError("mix.py failed in %s: %s" % (os.path.basename(d), r.stderr[-800:]))
    f = wave.open(os.path.join(d, "audio", "mix.wav"))
    x = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return x, json.load(open(os.path.join(d, "mix.json")))


def _db(x):
    return float(20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9))


def check():
    sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
    import plan_story as PS
    at = lambda v: 1.0 if v == "w3" else float(v)          # noqa: E731  (a stand-in for a beat's cue times)
    assert PS.music_change(2, "musicbox", at) == (0.0, "music", dict(to="musicbox", fade=PS.MUSIC_FADE, start=0.0))
    assert PS.music_change(2, {"to": "off", "at": "w3", "fade": 0, "from": 4}, at) == \
        (1.0, "music", dict(to="off", fade=0.0, start=4.0))
    for bad in ({"to": "bed", "fadee": 1}, {"to": "bed", "fade": -1}, {"at": "w3"}, 5, ""):
        try:
            PS.music_change(2, bad, at)
        except ValueError:
            continue
        raise AssertionError("music_change accepted %r" % (bad,))

    base = tempfile.mkdtemp(prefix="mixcheck_")
    try:
        _, rep = _mix(_clip(base, "one", 6.0, plan={"music": "bed"}), 6.0)
        assert "music_changes" not in rep and rep["music"] == "synth bed", rep

        ch = [[6.0, "musicbox", 0.8, 0.0], [11.0, "off", 0.6, 0.0], [15.0, "upbeat", 0.0, 0.0]]
        d = _clip(base, "sections", 20.0, plan={"music": "bed"}, changes=ch)
        x, rep = _mix(d, 20.0)
        got = [t for t, _ in rep["music_changes"]]
        assert got == [0.0, 6.0, 11.0, 15.0], got
        seg = lambda a, b: x[int(a * SR):int(b * SR)]       # noqa: E731
        lv = [_db(seg(0.5, 5.5)), _db(seg(6.5, 10.5)), _db(seg(15.1, 19.5))]
        assert max(lv) - min(lv) < 1.5, "sections not levelled alike: %s dB" % [round(v, 1) for v in lv]
        assert float(np.abs(seg(11.4, 14.9)).max()) == 0.0, "music where it should be off"
        dx = np.abs(np.diff(x))
        mask = np.ones(len(dx), bool)
        for t in (6.0, 11.0, 15.0):
            mask[int((t - 0.05) * SR):int((t + 0.05) * SR)] = False
        for t in (6.0, 11.0, 15.0):
            j = float(dx[int((t - 0.05) * SR):int((t + 0.05) * SR)].max())
            assert j <= float(dx[mask].max()), "a click at %.1f s (jump %.4f)" % (t, j)
        assert os.path.exists(os.path.join(d, "audio", "_music_upbeat_3.wav")), "no upbeat track of its own"

        _, rep = _mix(_clip(base, "zero", 8.0, plan={"music": "bed"}, changes=[[0.0, "musicbox", 0.6, 3.0]]), 8.0)
        assert [lbl for _, lbl in rep["music_changes"]] == ["music box (made for this video)"], rep["music_changes"]
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print("mix_check: music changes OK (one track, four sections, levels, silence, no clicks, a change at 0, "
          "the beat key's rules)")


if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        sys.exit("usage: python audio_tools/mix_check.py --check")
    try:
        check()
    except AssertionError as e:
        sys.exit("mix_check FAILED: %s" % e)
