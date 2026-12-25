"""Sped-up "tape" narration fitted to a finished clip's word timings (no re-render). From risstxx8-hue's fork.

    python audio_tools/tape_voice.py bounce/clips/<clip> [--voice am_adam] [--speed 0.88] [--tape 1.30]
    python make_video.py post <clip>            # then rebuild captions + sound with the new voice

A popular style of story-Short narration is a deep voice played back FASTER, like a tape (pitch and tempo rise
together, x1.30-1.35), not pitch-shifted at the same speed. This makes it with Kokoro (offline; needs
python setup_check.py --kokoro once): each beat's line is voiced on its own at --speed, trimmed, played x--tape,
and placed at the beat's first-word time from timings.json, so the cuts stay where they are. A beat that comes out
too long is squeezed (up to x1.35 more) into its window. Word times inside a beat are re-spread by letter count so
the captions follow the new voice.
Writes audio/vo.wav (the old one kept as audio/vo_before_tape.wav) and timings.json (old: timings_before_tape.json);
re-running starts from those copies.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--voice", default="am_adam")
ap.add_argument("--speed", type=float, default=0.88)
ap.add_argument("--tape", type=float, default=1.30)
a = ap.parse_args()
clip = a.clip
SR = 48000

from kokoro_onnx import Kokoro  # noqa: E402
D = os.path.join(os.path.expanduser("~"), ".cache", "kokoro")
if not all(os.path.exists(os.path.join(D, f)) for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin")):
    sys.exit("the Kokoro voice model isn't downloaded yet: run  python setup_check.py --kokoro")
tts = Kokoro(os.path.join(D, "kokoro-v1.0.onnx"), os.path.join(D, "voices-v1.0.bin"))

plan = json.load(open(os.path.join(clip, "plan.json"), encoding="utf8"))
tp = os.path.join(clip, "timings.json")
if not os.path.exists(os.path.join(clip, "timings_before_tape.json")):
    shutil.copyfile(tp, os.path.join(clip, "timings_before_tape.json"))
tm = json.load(open(os.path.join(clip, "timings_before_tape.json")))
vo = os.path.join(clip, "audio", "vo.wav")
if os.path.exists(vo) and not os.path.exists(os.path.join(clip, "audio", "vo_before_tape.wav")):
    shutil.copyfile(vo, os.path.join(clip, "audio", "vo_before_tape.wav"))

words, times, total = tm["words"], tm["times"], tm["duration"]
starts, k = [], 0
for b in plan["beats"]:
    starts.append(k)
    k += len(b["text"].split())
if k != len(words):
    sys.exit("plan.json has %d words but timings.json %d (a dub or an edited script?)" % (k, len(words)))


def ff(x, sr, af):
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", af,
                        "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)


def trim(x, sr, thr=0.012):
    e = np.convolve(np.abs(x), np.ones(240) / 240, "same")
    idx = np.where(e > thr * np.abs(x).max() / 0.5)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.05 * sr)]


out = np.zeros(int((total + 1) * SR), np.float32)
new_times = [list(t) for t in times]
for i, b in enumerate(plan["beats"]):
    w0 = starts[i]
    s = times[w0][0]
    e = times[starts[i + 1]][0] - 0.06 if i + 1 < len(plan["beats"]) else total - 0.05
    x, sr = tts.create(b["text"], voice=a.voice, speed=a.speed, lang="en-us")
    x = trim(x, sr)
    y = ff(x, sr, "asetrate=%d*%.4f,aresample=%d" % (sr, a.tape, SR))
    d, win = len(y) / SR, max(0.2, e - s)
    if d > win:
        r = min(d / win, 1.35)
        y = ff(y, SR, "atempo=%.4f" % r)
        d = len(y) / SR
    i0 = int(s * SR)
    out[i0:i0 + len(y)] += y[: len(out) - i0]
    bw = b["text"].split()
    L = np.array([max(1, len(w.strip('".,!?;:'))) + 1 for w in bw], float)
    c = np.concatenate([[0], np.cumsum(L)]) / L.sum() * d
    for j in range(len(bw)):
        new_times[w0 + j] = [round(s + c[j], 3), round(s + c[j + 1] - 0.02, 3)]
    print("beat %2d  %.2fs in %.2fs window" % (i, d, win))
out = out[: int(total * SR)]
tmp = os.path.join(clip, "audio", "_tape.wav")
sf.write(tmp, out, SR)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                "highpass=f=70,acompressor=threshold=0.1:ratio=2.5:attack=5:release=80,loudnorm=I=-16:TP=-1.5",
                "-ar", str(SR), "-ac", "1", vo], check=True)
os.remove(tmp)
json.dump(dict(words=words, times=new_times, duration=total), open(tp, "w"))
print("voice ->", vo)
