"""Energetic instrumental bed for story Shorts (numpy + scipy, no samples, no vocals). From risstxx8-hue's fork.

    python audio_tools/music_gen.py bounce/clips/<clip> [--bpm 128] [--seed 3] [--key 0]   -> <clip>/audio/music.wav
    python audio_tools/music_gen.py <seconds> <out.wav> [--bpm 128] [--seed 3] [--key 0]

Pop/EDM-kid style: four-on-the-floor kick, claps on 2 and 4, 16th hats, a sidechained bass, a bright pluck
arpeggio and a counter melody, risers into each 8-bar section and a short breakdown about 60 % in (the "twist"),
then everything back in for the ending. Starts at full energy on the first beat (the hook) and ends on a hit.
Given a clip folder it uses the video's length (timings.json) and writes audio/music.wav, which the mix uses
instead of the shared music. It's busier than the library tracks: try  make_video.py post <clip> --music-db 16
(louder) or leave the default 21-22 for a quieter bed. Change --seed / --key for a different tune.
"""
import argparse
import json
import os
import wave

import numpy as np
from scipy.signal import butter, lfilter

SR = 48000
ap = argparse.ArgumentParser()
ap.add_argument("seconds", help="length in seconds, or a clip folder (its length, out = <clip>/audio/music.wav)")
ap.add_argument("out", nargs="?")
ap.add_argument("--bpm", type=float, default=128)
ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--key", type=int, default=0, help="semitones above A minor / C major")
a = ap.parse_args()
if os.path.isdir(a.seconds):                     # a clip folder: its length, its audio/music.wav
    a.out = a.out or os.path.join(a.seconds, "audio", "music.wav")
    a.seconds = json.load(open(os.path.join(a.seconds, "timings.json")))["duration"]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
else:
    a.seconds = float(a.seconds)
    if not a.out:
        ap.error("give the output file, e.g. music.wav")
rs = np.random.RandomState(a.seed)
N = int((a.seconds + 1.0) * SR)
beat = 60.0 / a.bpm
s16 = beat / 4
T = lambda d: np.arange(int(d * SR)) / SR


def lp(x, f, o=2):
    b, c = butter(o, min(0.99, f / (SR / 2)), "low")
    return lfilter(b, c, x)


def hp(x, f, o=2):
    b, c = butter(o, min(0.99, f / (SR / 2)), "high")
    return lfilter(b, c, x)


def bp(x, f0, f1):
    b, c = butter(2, [f0 / (SR / 2), min(0.99, f1 / (SR / 2))], "band")
    return lfilter(b, c, x)


def put(buf, x, t, g=1.0):
    i = int(t * SR)
    if 0 <= i < len(buf):
        n = min(len(x), len(buf) - i)
        buf[i:i + n] += x[:n] * g


def midi(m):
    return 440.0 * 2 ** ((m - 69 + a.key) / 12.0)


def saw(f, d, det=0.0):
    t = T(d)
    out = np.zeros_like(t)
    for df in ((0.0,) if not det else (-det, 0.0, det)):
        ph = (f * (1 + df)) * t
        out += 2 * (ph - np.floor(ph + 0.5))
    return out / (1 if not det else 3)


def adsr(d, at=0.003, dec=0.12, sus=0.0):
    t = T(d)
    e = np.minimum(1, t / at) * (sus + (1 - sus) * np.exp(-t / dec))
    r = min(len(t), int(0.01 * SR))
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


# ---- drums
def kick():
    t = T(0.38)
    f = 45 + 110 * np.exp(-t * 28)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    x[:240] += rs.randn(240) * np.linspace(0.5, 0, 240)          # click
    return np.tanh(x * 1.6)


def clap():
    x = np.zeros(int(0.22 * SR))
    for k, dt in enumerate((0.0, 0.011, 0.022)):
        n = bp(rs.randn(int(0.2 * SR)), 900, 3200) * np.exp(-T(0.2) * (60 if k < 2 else 18))
        put(x, n, dt, 0.8 if k < 2 else 1.0)
    return x * 1.4


def hat(open_=False):
    d = 0.18 if open_ else 0.035
    return hp(rs.randn(int(d * SR)), 7000) * np.exp(-T(d) * (16 if open_ else 90)) * 0.5


def riser(d):
    t = T(d)
    f0 = 400 + 3800 * (t / d) ** 2
    nz = rs.randn(len(t))
    x = np.zeros_like(t)
    blk = 2400
    for i in range(0, len(t), blk):                               # sweeping band-passed noise
        seg = nz[i:i + blk]
        fc = float(f0[min(i, len(t) - 1)])
        x[i:i + len(seg)] = bp(seg, max(60.0, fc * 0.7), fc * 1.3)
    return x * (t / d) ** 1.5 * 0.9


def impact():
    t = T(1.2)
    return (np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 3) + 32) / SR) * np.exp(-t * 3.2) +
            lp(rs.randn(len(t)), 2500) * np.exp(-t * 9) * 0.6)


# ---- arrangement
PROG = [(57, "m"), (53, ""), (48, ""), (55, "")]                   # Am F C G
ARP = [0, 2, 1, 2, 0, 2, 1, 3, 0, 2, 1, 2, 3, 2, 1, 2]            # chord-tone pattern per 16th
LEAD = [12, None, 10, None, 7, None, 10, 12, None, 15, None, 12, 10, None, 7, None]


def chord(root, q):
    third = 3 if q == "m" else 4
    return [root, root + third, root + 7, root + 12]


drums, bass, synth, fx = (np.zeros(N) for _ in range(4))
bars = int(a.seconds / (4 * beat)) + 2
total_bars = a.seconds / (4 * beat)
brk0 = int(total_bars * 0.58) // 2 * 2                              # 2-bar breakdown ~58 % in
K, C = kick(), clap()
side = np.ones(N)
for bar in range(bars):
    t0 = bar * 4 * beat
    root, q = PROG[bar % 4]
    ch = chord(root, q)
    breakdown = brk0 <= bar < brk0 + 2
    sec = bar % 8
    for b_ in range(4):
        tb = t0 + b_ * beat
        if not breakdown:
            put(drums, K, tb, 0.6)
            i = int(tb * SR)                                       # sidechain pump after every kick
            n = min(int(0.22 * SR), N - i)
            if n > 0:
                side[i:i + n] = np.minimum(side[i:i + n], 0.35 + 0.65 * (np.arange(n) / n) ** 0.6)
            if b_ in (1, 3):
                put(drums, C, tb, 0.7)
        for k in range(4):
            if not breakdown or k % 2:
                put(drums, hat(open_=(k == 2 and not breakdown)), tb + k * s16, 0.55 if k % 2 else 0.35)
    for k in range(16):                                            # pluck arpeggio
        m = ch[ARP[k]] + 12
        x = saw(midi(m), 0.22, det=0.006) * adsr(0.22, dec=0.07)
        put(synth, lp(x, 4500 if not breakdown else 1800), t0 + k * s16, 0.5)
    if not breakdown:
        for k in range(8):                                         # off-beat 8th bass
            m = root - 24 + (12 if k % 2 else 0)
            x = lp(saw(midi(m), 0.2) * adsr(0.2, dec=0.12, sus=0.5), 700)
            put(bass, x, t0 + k * 2 * s16, 0.38)
        if sec >= 4:                                               # counter melody in the second half of 8 bars
            for k, n_ in enumerate(LEAD):
                if n_ is not None:
                    x = saw(midi(ch[0] + n_), 0.2, det=0.004) * adsr(0.2, dec=0.09, sus=0.2)
                    put(synth, lp(x, 6000), t0 + k * s16, 0.3)
    if sec == 7 or bar == brk0 + 1:                                # riser into the next section
        put(fx, riser(4 * beat), t0, 0.35)
    if bar % 8 == 0 and bar > 0 or bar == brk0 + 2:
        put(fx, impact(), t0, 0.55)

mix = drums * 0.9 + (bass + synth) * side + fx
end = int(a.seconds * SR)
put(mix, impact() * 0.9, max(0.0, a.seconds - 1.0))               # final hit under the last word
mix = mix[:end]
fade = int(0.35 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)
mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.4) * 0.89
w = wave.open(a.out, "w")
w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix * 32767).astype(np.int16).tobytes())
w.close()
print("music", a.out, "%.1fs" % a.seconds, "bpm", a.bpm, "breakdown at bar", brk0)
