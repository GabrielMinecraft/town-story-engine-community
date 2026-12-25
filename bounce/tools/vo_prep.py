"""Prepare an external voiceover: tighten pauses, speed to a target length, force-align every word.

    python bounce/tools/vo_prep.py <clip_dir> <script.txt> [target_seconds=89 | keep] [max_pause=0.22]

"keep": re-prep the same take at the speed it already has (timings.json "speed"; older timings: the speed that gave
their length), so re-aligning an old voice never stretches the video (one video, 2026-12-22: 60.6 -> 69.3 s at 89).

Reads <clip_dir>/audio/vo_raw.(mp3|wav). Writes <clip_dir>/audio/vo.wav (48 kHz mono) and
<clip_dir>/timings.json = {"words": [...], "times": [[start, end], ...], "duration": s, "guessed": [word index, ...],
"speed": the atempo used}
("guessed": words the aligner couldn't find, placed by fill(); runs of 3+ show on the dashboard's Home and as the
Studio's Timing checker's real work).

The voice ends with TAIL_PAD s of silence (tidy() trims it flush to the last word; the pad lets the final impact
land on screen, which used to be padded by hand on every video), and the last 30 ms are faded first (an ElevenLabs
take cut at -30 dB "squeaked" in one video). The pad is NOT what fixes an unaligned tail (2026-12-16); narrate.aligner()
does (2026-12-22: default beams first, a tail re-align, years read as spoken). Words it still can't find are placed
over the speech by fill(), listed in timings.json "guessed" and printed: check those captions.
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
import narrate as N  # noqa: E402

clip, script = sys.argv[1], sys.argv[2]
keep = len(sys.argv) > 3 and sys.argv[3] == "keep"      # re-prep the same take at the speed it already has
target = 89.0 if keep or len(sys.argv) <= 3 else float(sys.argv[3])
maxp = float(sys.argv[4]) if len(sys.argv) > 4 else 0.22
A = os.path.join(clip, "audio")
raw = [os.path.join(A, f) for f in os.listdir(A) if f.startswith("vo_raw")][0]
SR = N.SR
TAIL_PAD = 0.6          # s of silence after the last word (see the docstring)
TAIL_FADE = 0.03
old = None
if keep and os.path.exists(os.path.join(clip, "timings.json")):
    old = json.load(open(os.path.join(clip, "timings.json"), encoding="utf8"))


def read(path, sr):
    tmp = os.path.join(A, "_tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(sr), "-ac", "1", tmp], check=True)
    f = wave.open(tmp)
    a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    f.close()
    return a


def write(path, a, sr):
    w = wave.open(path, "w")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


a = read(raw, SR)
a0 = read(raw, SR)
a = N.tidy(a0, SR, maxp)
fade = int(TAIL_FADE * SR)
a[-fade:] *= np.linspace(1, 0, fade)
d0 = len(a) / SR
speed = min(1.25, max(1.0, d0 / target))
if old is not None:      # "keep": the stored speed, or (older timings) the one that gave the old length
    speed = old["speed"] if "speed" in old else min(1.25, max(1.0, d0 / max(0.1, old["duration"] - TAIL_PAD)))
    if speed < 1.003:    # older takes were padded by hand: a few ms off is "not sped up"
        speed = 1.0
    print("keeping the voice's speed %.3f (old length %.2fs)" % (speed, old["duration"]))
tight = os.path.join(A, "_tight.wav")
write(tight, a, SR)
out48 = os.path.join(A, "vo.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tight, "-filter:a",
                "atempo=%.4f,apad=pad_dur=%.3f" % (speed, TAIL_PAD), "-ar", "48000", "-ac", "1", out48], check=True)
os.remove(tight)
a = read(out48, SR)
os.remove(os.path.join(A, "_tmp.wav"))
dur = len(a) / SR
toks = open(script, encoding="utf8").read().split()
T = N.aligner()(a, toks)
guessed = [i for i, x in enumerate(T) if not N.good(x)]          # the ones fill() has to place
T = N.fill(T, toks, dur, a)
json.dump(dict(words=toks, times=[[round(s, 3), round(e, 3)] for s, e in T], duration=round(dur, 3),
               guessed=guessed, speed=round(speed, 4)),
          open(os.path.join(clip, "timings.json"), "w"), indent=0)
_cp = os.path.join(clip, "captions.json")       # audio_tools/fit_voice.py's captions belong to the voice just replaced
if os.path.exists(_cp):
    try:
        if json.load(open(_cp, encoding="utf8")).get("by") == "fit_voice":
            os.remove(_cp)
            print("removed captions.json from fit_voice (the captions follow this voice's timings now)")
    except ValueError:
        pass
print("raw %.1fs  tidy %.1fs  speed %.3f  final %.1fs (incl. %.1fs tail)  words %d  unaligned %d" % (
    len(a0) / SR, d0, speed, dur, TAIL_PAD, len(toks), len(guessed)))
if guessed:
    print("placed over the speech, check their captions:", " ".join("#%d %s" % (i, toks[i]) for i in guessed))
