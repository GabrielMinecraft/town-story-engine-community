"""Check #16's extra synth accents (no Blender, network, keys or private files).

Run: python audio_tools/sfx_check.py --check
The dashboard previews use the exact recipe in mix.py, and the actual mixer
must recognize every cue in a throwaway clip with no voice or music.
"""
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import asset_previews as AP

SR = 48000
EFFECTS = {
    "thunder": 1.8, "swish": 0.24, "slap": 0.16, "bass_hit": 0.40,
    "click": 0.075, "clank": 0.52, "shing": 0.48, "bell": 1.15,
    "blip": 0.14, "heartbeat": 0.78, "riser": 0.85, "sting": 0.32,
    "sad_trombone": 0.72,
}


def _wav(path):
    with wave.open(path, "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, SR), path
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)


def check():
    # Same definitions and name discovery the dashboard's Assets > Sounds uses.
    ns = {"__name__": "mix_defs"}
    exec(compile(AP._mix_defs(), AP.MIX_PY, "exec"), ns)
    missing = set(EFFECTS) - set(AP.synth_sound_names())
    assert not missing, "missing mixer previews: %s" % sorted(missing)

    with tempfile.TemporaryDirectory(prefix="sfxcheck_") as temp:
        AP.SYNTH_OUT = os.path.join(temp, "sounds")
        for name, duration in EFFECTS.items():
            x = np.asarray(ns["SFX"][name]())
            assert x.shape == (int(duration * SR),), (name, x.shape)
            assert np.isfinite(x).all() and np.max(np.abs(x)) > 0.01, name
            assert abs(x[0]) < 1e-6 and abs(x[-1]) < 1e-6, "edge click: " + name
            p = AP.synth_sound_file(name)
            preview = _wav(p)
            assert len(preview) == len(x) and 25000 < np.abs(preview).max() < 27000, name

        # Each audio event gets its own time window with quiet around it.
        clip = os.path.join(temp, "clip")
        os.makedirs(os.path.join(clip, "audio"))
        start = int(0.1 * SR)
        events, windows = [], []
        gap = int(0.12 * SR)
        for name, duration in EFFECTS.items():
            end = start + int(duration * SR)
            events.append([start / SR, name, 1.0])
            windows.append((name, start, end))
            start = end + gap
        # The mixer accepts seconds; use a full second after the last cue.
        seconds = int(start / SR) + 1
        with open(os.path.join(clip, "plan.json"), "w", encoding="utf8") as f:
            json.dump({"music": "off"}, f)
        with open(os.path.join(clip, "sfx.json"), "w", encoding="utf8") as f:
            json.dump(events, f)
        r = subprocess.run([sys.executable, AP.MIX_PY, str(seconds)], cwd=clip,
                           capture_output=True, text=True, timeout=90)
        assert r.returncode == 0, r.stderr[-1200:]
        with open(os.path.join(clip, "mix.json"), encoding="utf8") as f:
            report = json.load(f)
        assert report["sfx_events"] == len(EFFECTS) and report["music_off"], report
        x = _wav(os.path.join(clip, "audio", "mix.wav"))
        assert len(x) == seconds * SR, len(x)
        for name, a, b in windows:
            # One-sample float conversion tolerance at a cue's start.
            assert np.abs(x[max(a - 1, 0):b + 1]).max() > 1000, "silent cue: " + name
            assert not x[b + 2:b + gap - 2].any(), "sound leaked after " + name
        final = os.path.join(clip, "audio", "final_audio.wav")
        with wave.open(final, "rb") as w:
            assert w.getnchannels() == 2 and w.getframerate() == SR, "bad final mix"
            assert w.getnframes() == seconds * SR, "wrong final mix duration"

    print("sfx_check: all 13 accents discoverable, finite, faded, previewable and mixed at the requested times")


if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        sys.exit("usage: python audio_tools/sfx_check.py --check")
    try:
        check()
    except (AssertionError, subprocess.TimeoutExpired) as e:
        sys.exit("sfx_check FAILED: %s" % e)
