"""Bleep censored words: every word of the script written with a '*' (sh*t, a**) gets a 1 kHz bleep over it in
audio/vo.wav. The captions keep the starred spelling.

    python bounce/tools/bleep.py bounce/clips/<name>

Run it after `make_video.py voice` (or `voice --fit`), which rewrite vo.wav, and before the final mix. The clean voice
is kept as audio/vo_clean.wav and every run bleeps from it, so running it twice is safe. The word times come from a
`voice --fit` captions.json when there is one (the voice's own times), else timings.json.
From jukez625's fork (rewritten: fitted voices, stereo, a level check).
"""
import json
import os
import shutil
import sys

import numpy as np
import soundfile as sf

FREQ = 1000.0          # Hz: the TV bleep
PAD = 0.02             # s before and after the word
FADE = 0.008           # s: no clicks at the ends


def word_times(clip):
    """(words, times) the voice really has: captions.json from voice --fit, else timings.json."""
    cp = os.path.join(clip, "captions.json")
    if os.path.exists(cp):
        c = json.load(open(cp, encoding="utf8"))
        if c.get("by") == "fit_voice":
            return c["words"], c["times"]
    t = json.load(open(os.path.join(clip, "timings.json"), encoding="utf8"))
    return t["words"], t["times"]


def bleep(clip):
    """Bleeps every starred word; returns how many. vo.wav newer than vo_clean.wav = a new voice: copied first."""
    a = os.path.join(clip, "audio")
    vo, clean = os.path.join(a, "vo.wav"), os.path.join(a, "vo_clean.wav")
    if not os.path.exists(vo):
        raise SystemExit("no audio/vo.wav: make the voice first (make_video.py voice <name>)")
    if not os.path.exists(clean) or os.path.getmtime(vo) > os.path.getmtime(clean) + 1:
        shutil.copy2(vo, clean)
    x, sr = sf.read(clean, dtype="float32")
    y = x.copy()
    voiced = np.abs(x if x.ndim == 1 else x.mean(axis=1))
    level = float(np.sqrt(np.mean(voiced[voiced > 0.01] ** 2))) if np.any(voiced > 0.01) else 0.05
    n = 0
    for word, (t0, t1) in zip(*word_times(clip)):
        if "*" not in word:
            continue
        i0, i1 = max(0, int((t0 - PAD) * sr)), min(len(y), int((t1 + PAD) * sr))
        if i1 <= i0:
            continue
        tt = np.arange(i1 - i0) / sr
        tone = np.sin(2 * np.pi * FREQ * tt) * min(0.5, level * 1.6)       # about as loud as the speech
        tone *= np.minimum(1.0, np.minimum(tt, tt[::-1]) / FADE)
        y[i0:i1] = tone if y.ndim == 1 else tone[:, None]
        n += 1
        print("bleep %-14s %.2f-%.2f" % (word, t0, t1))
    sf.write(vo, y, sr)
    st = os.stat(clean)                    # the bleeped vo.wav gets the clean copy's time, so only a really new voice
    os.utime(vo, (st.st_atime, st.st_mtime))   # (newer than vo_clean.wav) is copied over it on the next run
    print("%d word(s) bleeped -> %s (clean voice: %s)" % (n, vo, clean))
    return n


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    bleep(os.path.abspath(sys.argv[1]))
