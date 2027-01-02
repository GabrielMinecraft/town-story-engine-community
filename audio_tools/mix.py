# python audio_tools/mix.py [total_seconds]   run inside the clip folder   (reads audio/vo.wav, sfx.json, optional audio/music.(wav|mp3), amb.json, dips.json) -> audio/final_audio.wav
# numpy only. Builds a quiet upbeat bed if no music file exists, places sound effects, ducks the bed under the voice,
# then masters to the reference loudness (-14 LUFS, true peak -1 dB; LOUDNESS=dynamic keeps more contrast, see the end).
import json, os, sys, wave, subprocess, glob, zlib
import numpy as np
SR = 48000
def load(p):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ar', str(SR), '-ac', '1', 'audio/_t.wav'], check=True); p = 'audio/_t.wav'
    f = wave.open(p); return np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
def save(p, x):
    w = wave.open(p, 'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9)
t_ = lambda d: np.arange(int(d * SR)) / SR
rs = np.random.RandomState(7)
def env(d, a=0.005, r=None): t = t_(d); r = r or d; return np.minimum(1, t / a) * np.exp(-t / (r / 4))
def tone(f, d, a=0.004, harm=(1, 0.3, 0.1)): t = t_(d); return sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm)) * env(d, a)
def noise(d): return rs.randn(int(d * SR))
def smooth(x, n): return np.convolve(x, np.ones(n) / n, 'same')
def _splash():  # 2026-12-06: body slap + bright spray + droplets falling back
    d = 1.1; t = t_(d)
    out = smooth(noise(d), 4) * np.exp(-t / 0.16) * 1.3 + (noise(d) - smooth(noise(d), 9)) * np.exp(-t / 0.32) * 0.55
    for k in range(10):
        t0 = 0.1 + rs.rand() * 0.85; f0 = 380 + rs.rand() * 760; dd = 0.07
        b = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.8 * t_(dd) / dd)) / SR) * env(dd, 0.003) * (0.55 - 0.3 * t0)
        i = int(t0 * SR); m = max(0, min(len(b), len(out) - i)); out[i:i + m] += b[:m]
    return out
def _clicks(n=4, gap=0.075):  # knuckles cracking
    out = np.zeros(int((n * gap + 0.05) * SR))
    for k in range(n):
        c = smooth(noise(0.02), 2) * env(0.02, 0.0005) * (1 - 0.15 * k); i = int(k * gap * SR); out[i:i + len(c)] += c
    return out
def _squeak():  # 2026-12-09: two quick rising cartoon-mouse chirps
    out = []
    for f0, f1, d in ((2300, 3400, 0.07), (2600, 3900, 0.09)):
        t = t_(d); f = f0 + (f1 - f0) * (t / d) ** 0.7
        out += [np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 0.8, np.zeros(int(0.035 * SR))]
    return np.concatenate(out)
def _shh(d=0.32, lo=7, big=False):  # a breathy "shh" (band-limited hiss), the big one longer with a rumble
    t = t_(d); x = noise(d); x = smooth(x, 2) - smooth(x, lo)
    e = np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.12) ** 1.2
    if big:
        x = x * 1.4 + smooth(noise(d), 40) * 6.0 * np.exp(-t / 0.5)
    return x * e
def _clap():  # 2026-12-13: one hand clap, a bright slap with a short body
    d = 0.09; t = t_(d); x = noise(d)
    return (smooth(x, 2) - smooth(x, 10)) * np.exp(-t / 0.018) + smooth(noise(d), 4) * np.exp(-t / 0.03) * 0.35
# Extra story accents (#16): the sound names came from blackkingdom204-eng's fork; all recipes are original.
def _sfx_fade(x, attack=0.003, release=0.03):
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / attack) * np.minimum(1, (t[-1] - t) / release)

def _sweep(f):
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

def _thunder():
    d = 1.8; t = t_(d)
    rumble = smooth(noise(d), 160) * 5 + smooth(noise(d), 36) * 0.6
    rolls = (0.55 + 0.45 * np.sin(2 * np.pi * (2.1 * t + 0.3 * t * t)) ** 2) * np.exp(-t / 0.6)
    crackle = (noise(d) - smooth(noise(d), 9)) * np.exp(-t / 0.025) * 0.18
    return _sfx_fade(rumble * rolls + crackle, 0.008, 0.18)

def _swish():
    d = 0.24; t = t_(d); x = noise(d)
    return _sfx_fade((smooth(x, 2) - smooth(x, 18)) * np.sin(np.pi * t / d) ** 2, 0.005, 0.02)

def _slap():
    d = 0.16; t = t_(d); x = noise(d)
    smack = (x - smooth(x, 7)) * np.exp(-t / 0.012)
    body = _sweep(210 * np.exp(-t * 19) + 85) * np.exp(-t / 0.037)
    return _sfx_fade(0.65 * smack + 0.7 * body, 0.001, 0.02)

def _bass_hit():
    d = 0.40; t = t_(d)
    x = _sweep(100 * np.exp(-t * 17) + 38) + 0.25 * _sweep(200 * np.exp(-t * 15) + 76)
    return _sfx_fade(x * np.exp(-t / 0.12), 0.004, 0.06)

def _click():
    d = 0.075; t = t_(d)
    x = (noise(d) - smooth(noise(d), 8)) * np.exp(-t / 0.004)
    x += tone(1400, d, 0.0008, (1, 0.3)) * 0.5
    return _sfx_fade(x, 0.0008, 0.012)

def _clank():
    d = 0.52; t = t_(d)
    modes = ((330, 1, 0.13), (733, 0.6, 0.12), (1109, 0.45, 0.09), (1931, 0.3, 0.06), (2817, 0.2, 0.035))
    x = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / decay) for f, g, decay in modes)
    return _sfx_fade(x + noise(d) * np.exp(-t / 0.006) * 0.2, 0.001, 0.07)

def _shing():
    d = 0.48; t = t_(d); x = noise(d)
    scrape = (smooth(x, 2) - smooth(x, 11)) * np.exp(-t / 0.07)
    ring = (_sweep(2700 - 900 * t / d) + 0.35 * _sweep(5200 - 1800 * t / d)) * np.exp(-t / 0.14)
    return _sfx_fade(0.65 * scrape + 0.55 * ring, 0.004, 0.08)

def _bell():
    d = 1.15; t = t_(d)
    modes = ((540, 1.0, 0.38), (1082, 0.6, 0.30), (1491, 0.35, 0.22), (2197, 0.3, 0.17), (3230, 0.15, 0.10))
    x = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / decay) for f, g, decay in modes)
    return _sfx_fade(x, 0.002, 0.13)

def _blip():
    d = 0.14; t = t_(d); phase = 2 * np.pi * np.cumsum(520 + 300 * t / d) / SR
    x = sum(np.sin(h * phase) / h for h in (1, 3, 5, 7))
    return _sfx_fade(x * np.exp(-t / 0.09), 0.003, 0.025)

def _heartbeat():
    def pulse(d, f):
        t = t_(d)
        return _sfx_fade((_sweep(f * np.exp(-t * 8) + 28) + smooth(noise(d), 50) * 0.4)
                         * np.exp(-t / 0.052), 0.012, 0.045)
    return _put(0.78, [(0.0, pulse(0.22, 65)), (0.29, pulse(0.18, 48) * 0.72)])

def _riser():
    d = 0.85; t = t_(d); u = t / d; x = noise(d)
    air = smooth(x, 16) * (1 - u) + (x - smooth(x, 10)) * u
    pitch = _sweep(160 + 1180 * u ** 2)
    return _sfx_fade((0.35 * air + 0.65 * pitch) * u ** 1.2, 0.04, 0.035)

def _sting():
    d = 0.32; t = t_(d)
    x = sum(g * np.sin(2 * np.pi * f * t) for f, g in ((210, 0.8), (319, 0.5), (497, 0.3), (841, 0.2)))
    return _sfx_fade((x + 0.15 * noise(d) * np.exp(-t / 0.012)) * np.exp(-t / 0.09), 0.002, 0.04)

def _sad_trombone():
    # A single drooping brass glissando, not the familiar multi-note jingle.
    d = 0.72; t = t_(d); u = t / d
    phase = 2 * np.pi * np.cumsum(220 - 100 * u ** 0.75 + 3 * np.sin(2 * np.pi * 6 * t)) / SR
    buzz = sum(np.sin(h * phase) / h ** 0.8 for h in range(1, 7))
    return _sfx_fade(buzz * (1 - 0.5 * u), 0.03, 0.13)

SFX = {
    'thunder': _thunder,                                                                                              # rolling storm
    'swish': _swish,                                                                                                  # quick airy movement
    'slap': _slap,                                                                                                    # sharp contact
    'bass_hit': _bass_hit,                                                                                            # low dramatic hit
    'click': _click,                                                                                                  # mechanical click
    'clank': _clank,                                                                                                  # metallic impact
    'shing': _shing,                                                                                                  # metallic slide
    'bell': _bell,                                                                                                    # single bell strike
    'blip': _blip,                                                                                                    # 8-bit blip
    'heartbeat': _heartbeat,                                                                                          # a single lub-dub
    'riser': _riser,                                                                                                  # rising tension
    'sting': _sting,                                                                                                  # sudden dramatic accent
    'sad_trombone': _sad_trombone,                                                                                    # comic letdown
    'clap': _clap,                                                                                                    # hand clap
    'squeak': _squeak,                                                                                                # poof into a mouse
    'shh': _shh,                                                                                                      # a shush
    'shh_big': lambda: _shh(1.0, 9, True),                                                                            # the loudest shush ever
    'splash': _splash,                                                                                                # off the pier
    'crack': _clicks,                                                                                                 # knuckles
    'skid': lambda: smooth(noise(0.8), 25) * np.sin(np.pi * t_(0.8) / 0.8) ** 0.6 * (1 + 0.35 * np.sin(2 * np.pi * 31 * t_(0.8))) * 4.0,  # belly slide
    'whoosh': lambda: smooth(noise(0.34), 60) * np.sin(np.pi * t_(0.34) / 0.34) ** 2 * 5.0,                       # big camera moves, entrances
    'pop': lambda: np.sin(2 * np.pi * (520 * t_(0.09) + 2600 * t_(0.09) ** 2)) * env(0.09, 0.002),                # things appearing, face snaps
    'sparkle': lambda: sum(np.pad(tone(f, 0.5, 0.002, (1, 0.2)), (int(i * 0.045 * SR), int((4 - i) * 0.045 * SR))) for i, f in enumerate([1568, 1976, 2349, 3136, 3951])) * 0.5,  # the rule firing
    'ding': lambda: tone(1760, 0.7, 0.002, (1, 0.4, 0.15)) * 0.7,                                                  # idea bulb
    'boing': lambda: np.sin(2 * np.pi * np.cumsum(180 + 240 * np.abs(np.sin(2 * np.pi * 7 * t_(0.38)))) / SR) * env(0.38, 0.004),
    'clippers': lambda: ((np.sign(np.sin(2 * np.pi * 120 * t_(4.0))) * 0.35 + np.sin(2 * np.pi * 240 * t_(4.0)) * 0.5   # hair clippers (shave
                      + smooth(noise(4.0), 4) * 0.12) * (0.85 + 0.15 * np.sin(2 * np.pi * 11 * t_(4.0)))          # verb; from
                     * np.minimum(1, t_(4.0) / 0.03) * np.minimum(1, (4.0 - t_(4.0)) / 0.1)),                     # davidhagan3211-stack's fork)
    'thud': lambda: np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t_(0.25) * 14) + 45) / SR) * env(0.25, 0.002) * 1.4,
    'sad': lambda: np.concatenate([tone(392, 0.28, 0.01, (1, 0.5)), tone(311, 0.5, 0.01, (1, 0.5))]) * 0.6,
    'rise': lambda: np.sin(2 * np.pi * np.cumsum(300 + 900 * (t_(0.5) / 0.5) ** 2) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,   # floating up, growing
    'fall': lambda: np.sin(2 * np.pi * np.cumsum(1100 - 800 * (t_(0.5) / 0.5)) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,
    'tick': lambda: tone(2400, 0.04, 0.001, (1,)) * 0.5,
    'snore': lambda: _snore(1.1),                                                                                 # a big cartoon snore (breath in)
    # from a community fork (2026-12): no wav in assets/sfx for these, so the synth plays
    'zap': lambda: smooth(noise(0.4), 3) * (np.abs(np.sin(2 * np.pi * 23 * t_(0.4))) > 0.4) * env(0.4, 0.002) * 1.2,   # electricity, powers
    'powerdown': lambda: np.sign(np.sin(2 * np.pi * np.cumsum(420 * np.exp(-t_(1.1) * 2.2) + 40) / SR)) * env(1.1, 0.01) * 0.35,   # machine / armor dying
    'boom': lambda: smooth(noise(1.2), 40) * env(1.2, 0.003) * 6 + np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t_(1.2) * 3) + 30) / SR) * env(1.2, 0.003) * 1.5,   # explosion
    'crickets': lambda: np.concatenate([np.sin(2 * np.pi * 4300 * t_(0.12)) * (np.sin(2 * np.pi * 60 * t_(0.12)) > 0) * env(0.12, 0.005) * 0.5, np.zeros(int(0.25 * SR))] * 4),   # awkward silence
    'puf': lambda: smooth(noise(0.6), 10) * env(0.6, 0.004) * 5 + np.sin(2 * np.pi * np.cumsum(160 * np.exp(-t_(0.6) * 9) + 50) / SR) * env(0.6, 0.002) * 0.8,   # smoke poof
    'coin': lambda: np.concatenate([tone(1976, 0.07, 0.001, (1, 0.3)), tone(2637, 0.35, 0.001, (1, 0.3))]) * 0.6,
    # coins (ypv6wbr4mt-a11y's fork): six bright metallic clinks, slightly detuned, scattered over 0.3 s (cash, payouts);
    # each clink is padded and cut to one fixed length so they add up (rounding made them differ by a sample)
    'coins': lambda: sum(np.pad(tone(f, 0.22, 0.0008, (1, 0.5, 0.35, 0.2)), (int(d * SR), int(0.62 * SR)))[:int(0.62 * SR)]
                         for f, d in ((3520, 0.0), (4186, 0.05), (2960, 0.11), (3730, 0.16), (4435, 0.22), (3322, 0.29))) * 0.45,
    'camera': lambda: np.concatenate([noise(0.02) * env(0.02, 0.001), np.zeros(int(0.05 * SR)), noise(0.04) * env(0.04, 0.001)]) * 0.8,   # shutter click
    'applause': lambda: sum(np.pad(noise(0.03) * env(0.03, 0.001), (int(d * SR), int((2.0 - d) * SR))) for d in rs.uniform(0, 1.9, 90)) * np.minimum(1, (2.03 - t_(2.03)) / 0.6) * 0.5,
    'freada': lambda: (np.sin(2 * np.pi * np.cumsum(2300 + 250 * np.sin(2 * np.pi * 28 * t_(0.9)) - 500 * t_(0.9)) / SR) * 0.5 + smooth(noise(0.9), 4) * 0.3) * np.minimum(1, t_(0.9) / 0.03) * np.minimum(1, (0.9 - t_(0.9)) / 0.25) * 0.8,   # brake screech
    # body kit (plan_story buff / thin / pants_down / pop_balloons / rip / float_away), made here rather than copied
    'grow': lambda: np.sin(2 * np.pi * np.cumsum(110 + 420 * (t_(0.5) / 0.5) ** 1.5 + 18 * np.sin(2 * np.pi * 11 * t_(0.5))) / SR) * np.sin(np.pi * t_(0.5) / 0.5) ** 0.7 * 0.8,   # muscles swell
    'deflate': lambda: np.sign(np.sin(2 * np.pi * np.cumsum(520 * np.exp(-t_(0.8) * 2.4) + 70) / SR)) * (0.6 + 0.4 * np.sin(2 * np.pi * 26 * t_(0.8))) * env(0.8, 0.01) * 0.3,   # raspberry, going skinny
    'fiiiu': lambda: np.sin(2 * np.pi * np.cumsum(620 + 1300 * (t_(1.1) / 1.1) ** 0.8) / SR) * np.minimum(1, t_(1.1) / 0.05) * np.exp(-t_(1.1) * 1.6) * 0.7,   # slide whistle up and away
    'fiiiu_down': lambda: np.sin(2 * np.pi * np.cumsum(1600 - 1150 * (t_(0.6) / 0.6) ** 1.3) / SR) * np.minimum(1, t_(0.6) / 0.03) * np.minimum(1, (0.6 - t_(0.6)) / 0.08) * 0.6,   # pants drop
    'balloon_pop': lambda: (noise(0.14) - smooth(noise(0.14), 6)) * env(0.14, 0.0005, 0.03) * 1.6 + np.sin(2 * np.pi * np.cumsum(180 * np.exp(-t_(0.14) * 30) + 60) / SR) * env(0.14, 0.001, 0.05) * 0.6,
    'rip': lambda: smooth(noise(0.45), 2) * (rs.rand(int(0.45 * SR)) < 0.35 + 0.5 * np.sin(np.pi * t_(0.45) / 0.45)) * np.minimum(1, t_(0.45) / 0.02) * np.minimum(1, (0.45 - t_(0.45)) / 0.1) * 0.9,   # cloth tearing
    'roar': lambda: smooth(noise(1.6), 25) * (1 + 0.6 * np.sin(2 * np.pi * 9 * t_(1.6))) * env(1.6, 0.08) * 5 + np.sign(np.sin(2 * np.pi * np.cumsum(70 + 20 * np.sin(2 * np.pi * 3 * t_(1.6))) / SR)) * env(1.6, 0.08) * 0.3,   # monster
}
def _snore(d):
    # rumbly breath in: a low buzz (soft-palate flutter ~30 Hz) under breathy noise, swelling then cut off
    t = t_(d); u = t / d
    flutter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (26 + 10 * u) * t))      # the "rattle"
    buzz = sum(h * np.sin(2 * np.pi * f * np.cumsum(np.ones_like(t)) / SR) for f, h in ((70, 1), (140, 0.6), (210, 0.35), (280, 0.2)))
    breath = smooth(noise(d), 18) * 0.6
    shape = np.sin(np.pi * np.minimum(1, u / 0.85)) ** 0.7 * (u < 0.92)
    x = (buzz * 0.8 + breath) * flutter * shape
    return smooth(x, 6)
# made-up voices and breaks (samjennings975-oss's fork): dragon_roar, dragon_sob, crunch, burp, pee, snap
def _growl(d, f, rough=0.5):
    """A throaty voice: a buzz at pitch f (a function of time, Hz) with noise riding on every pulse."""
    t = t_(d); ph = np.cumsum(f(t)) / SR
    buzz = sum(np.sin(2 * np.pi * h * ph) / h ** 0.7 for h in range(1, 16))
    return smooth(buzz * (1 + 0.6 * np.sin(np.pi * ph)) + rough * 6 * smooth(noise(d), 12) * (0.5 + 0.5 * np.sin(2 * np.pi * ph)), 8)
def _put(d, parts):
    out = np.zeros(int(d * SR))
    for t, x in parts:
        i = int(t * SR); m = min(len(x), len(out) - i); out[i:i + m] += x[:m]
    return out
def _roar():
    d = 1.3; t = t_(d); return np.tanh(_growl(d, lambda t: 62 + 55 * np.sin(np.pi * np.minimum(1, t / d * 1.3)), 0.9) * 0.5) * np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.45)
def _sob():      # big silly crying: "a-hoo, hoo, hoo"
    def hoo(d, top):
        t = t_(d); return np.tanh(_growl(d, lambda t: top * (1 - 0.35 * t / d) * (1 + 0.04 * np.sin(2 * np.pi * 7 * t)), 0.15) * 0.4) * np.sin(np.pi * t / d) ** 0.6
    return _put(2.1, [(0, hoo(0.75, 330)), (0.85, hoo(0.35, 290)), (1.25, hoo(0.35, 270)), (1.65, hoo(0.42, 250))])
def _crunch():   # brick and wood breaking: a low hit and a shower of short cracks
    r = np.random.RandomState(3); parts = [(0, SFX['thud']() * 1.2)]
    for k in range(26):
        L = r.uniform(0.015, 0.06); parts.append((r.beta(1.2, 3) * 0.5, smooth(noise(L), r.randint(2, 14)) * env(L, 0.001) * r.uniform(0.5, 1.6)))
    return _put(0.65, parts)
def _burp():
    d = 0.75; t = t_(d); return np.tanh(_growl(d, lambda t: 78 - 22 * t / d + 9 * np.sin(2 * np.pi * 11 * t), 0.5) * 0.6) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.2)
def _pee():      # a thin trickle with little bubbles
    d = 1.5; t = t_(d); x = (noise(d) - smooth(noise(d), 9)) * 0.10
    r = np.random.RandomState(5); x += _put(d, [(k * 0.03 + r.uniform(0, 0.02), tone(r.uniform(900, 2200), 0.05, 0.003, (1,)) * r.uniform(0.1, 0.4)) for k in range(46)])
    return x * np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.3)
def _snap(): return _put(0.16, [(0, noise(0.02) * env(0.02, 0.0005)), (0.012, tone(1500, 0.07, 0.0005, (1, 0.6, 0.4)) * 0.8), (0.03, noise(0.03) * env(0.03, 0.001) * 0.4)])
SFX.update(dragon_roar=_roar, dragon_sob=_sob, crunch=_crunch, burp=_burp, pee=_pee, snap=_snap)
def bed(d):  # 112 bpm, C major I-V-vi-IV, marimba plucks + soft bass + shaker. Deliberately simple and quiet.
    out = np.zeros(int(d * SR) + SR); beat = 60 / 112; chords = [[261.6, 329.6, 392.0], [196.0, 246.9, 293.7], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6]]
    def put(x, t, g=1.0):
        i = int(t * SR)
        if i < len(out): n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * g
    b = 0
    while b * beat < d:
        ch = chords[(b // 4) % 4]; step = b % 4
        put(tone(ch[0] / 2, 0.4, 0.004, (1, 0.5, 0.2)), b * beat, 0.5)
        put(tone(ch[[0, 2, 1, 2][step]] * 2, 0.3, 0.002, (1, 0.25)), b * beat, 0.35); put(tone(ch[[1, 0, 2, 1][step]] * 2, 0.25, 0.002, (1, 0.25)), (b + 0.5) * beat, 0.28)
        for k in (0, 0.5): put(smooth(noise(0.05), 3) * env(0.05, 0.002), (b + k) * beat, 0.05)
        b += 1
    return out[:int(d * SR)]
def musicbox(d):
    """A creepy wind-up music box (yashhhh200's fork, 2026-12-23): a 12 s minor arpeggio, bell-like partials, a soft
    bass on each bar, then echo, a dark lowpass and a slow wobble, looped to d seconds."""
    notes = [440.00, 523.25, 659.25, 880.00, 783.99, 659.25, 349.23, 440.00, 523.25, 698.46, 659.25, 523.25,
             293.66, 349.23, 440.00, 587.33, 523.25, 440.00, 329.63, 415.30, 493.88, 659.25, 587.33, 493.88]
    step = 0.5; L = int(SR * len(notes) * step); loop = np.zeros(L); t = np.arange(int(1.35 * SR)) / SR
    for i, f in enumerate(notes):
        e = np.minimum(1, t / 0.008) * np.exp(-3.4 * t)
        x = (0.70 * np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * f * 2.756 * t) * np.exp(-6 * t)
             + 0.08 * np.sin(2 * np.pi * f * 5.404 * t) * np.exp(-9 * t)) * e
        if i % 6 == 0:
            x = x + 0.25 * np.sin(2 * np.pi * f / 2 * t) * np.minimum(1, t / 0.05) * np.exp(-1.1 * t)
        idx = (int(i * step * SR) + np.arange(len(t))) % L                     # the tail wraps round into the loop
        np.add.at(loop, idx, x)
    x = np.tile(loop, 1 + int(d * SR) // L + 1)[:int(d * SR) + SR]
    y = 0.8 * x.copy()                                                             # echo: 180 ms and 320 ms
    for ms, g in ((180, 0.35), (320, 0.25)):
        k = int(SR * ms / 1000); y[k:] += 0.8 * g * x[:-k]
    F = np.fft.rfft(y); fr = np.fft.rfftfreq(len(y), 1 / SR)                     # lowpass ~3.6 kHz
    y = np.fft.irfft(F / (1 + (fr / 3600.0) ** 4), len(y))
    tt = np.arange(len(y)) / SR                                                    # wobble: 0.7 Hz, a few ms deep
    y = np.interp(np.arange(len(y)) - 0.0025 * SR * (1 + np.sin(2 * np.pi * 0.7 * tt)), np.arange(len(y)), y)
    return (y / (np.abs(y).max() + 1e-9))[:int(d * SR)]
vo = load('audio/vo.wav') if os.path.exists('audio/vo.wav') else np.zeros(SR, dtype=np.float32); n = int(float(sys.argv[1]) * SR) if len(sys.argv) > 1 else len(vo) + int(0.35 * SR); pad = lambda x: np.pad(x, (0, max(0, n - len(x))))[:n]; vo = pad(vo)
# words but no voice file: the video would come out silent under its captions (kimcm86's fork). NO_VOICE=1 if meant.
if os.path.exists('timings.json') and not os.path.exists('audio/vo.wav') and not os.environ.get('NO_VOICE'):
    sys.exit('STOP: this video has word timings (timings.json) but no audio/vo.wav, so it would have no voice. '
             'Run  python make_video.py voice <name>  again, or set NO_VOICE=1 if a silent voice is meant.')
# ---- music: the clip's own audio/music.* wins; else plan.json "music", else settings.json "music":
#      "library" (default): a track in assets/music/ picked by the clip's name (stable, so re-running "post" never
#        swaps it), else the soft bed; "bed": always the soft synth bed below; "upbeat": audio_tools/music_gen.py made
#        to the video's length, seeded by the clip's name (kept in audio/_music_upbeat.wav, remade only if the length
#        changes); "musicbox": a creepy music-box loop made on the spot (yashhhh200's fork); "off": no music;
#        anything else = a track's path (relative to the repo).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def music_choice():
    for p in ('plan.json', os.path.join(ROOT, 'settings.json')):
        try:
            v = json.load(open(p, encoding='utf-8-sig')).get('music')
        except Exception:
            v = None
        if v:
            return str(v).strip()
    return 'library'
def _salt(k):  # section 0 keeps the clip's own seed and track (re-running "post" never swaps them); later ones differ
    return os.path.basename(os.getcwd()) + ('' if not k else '#%d' % k)
def upbeat(seconds, k=0):
    out = os.path.join('audio', '_music_upbeat.wav' if not k else '_music_upbeat_%d.wav' % k)
    if os.path.exists(out):
        f = wave.open(out); have = f.getnframes() / f.getframerate(); f.close()
        if abs(have - seconds) < 0.25:
            return out
    seed = zlib.crc32(_salt(k).encode('utf8')) % 1000
    print('music: making an upbeat track (%.1f s, seed %d)' % (seconds, seed))
    subprocess.run([sys.executable, os.path.join(ROOT, 'audio_tools', 'music_gen.py'), '%.3f' % seconds, out,
                    '--seed', str(seed)], check=True, stdout=subprocess.DEVNULL)
    return out
def pick_music(want=None, k=0, seconds=None, own=True):
    """The music source for section k (0 = the start): 'bed' | 'off' | 'none' | 'musicbox' | a file | None (= the
    bed). The video's own audio/music.* is the start's music; a beat "music" change (want) takes over from its time."""
    mine = sorted(glob.glob('audio/music.*')) if own else []
    if mine:
        return mine[0]
    want = want or music_choice()
    if want.lower() in ('bed', 'off', 'none', 'musicbox'):
        return want.lower()
    if want.lower() == 'upbeat':
        try:
            return upbeat(seconds if seconds else n / SR, k)
        except Exception as e:  # noqa: BLE001  (a library track or the bed is better than no video)
            print('music: the upbeat track could not be made (%s); using the music folder instead' % e)
    elif want.lower() != 'library':
        p = want if os.path.isabs(want) else os.path.join(ROOT, want)
        if os.path.exists(p):
            return p
        print('music: "music" is %r, which is not a file or one of library / bed / upbeat / musicbox / off; using the music '
              'folder instead' % want)
    shared = sorted(f for f in glob.glob(os.path.join(ROOT, 'assets', 'music', '*'))
                    if f.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg', '.flac')))
    if shared:
        return shared[zlib.crc32(_salt(k).encode('utf8')) % len(shared)]
    return None
def music_label(m):
    return ('no music' if m in ('off', 'none') else 'synth bed' if m in (None, 'bed') else 'music box (made for this video)'
            if m == 'musicbox' else 'upbeat synth (made for this video)' if os.path.basename(m).startswith('_music_upbeat')
            else os.path.relpath(m, ROOT).replace('\\', '/'))
# ---- music changes (#99): music.json [[t, choice, fade, start], ...] from beat "music" (story_render.py). Each
#      section is made for its own stretch from its own beginning (or "from" seconds in), levelled under the voice on
#      its own (so a quiet music box and a loud track sit alike), and crossfaded with equal power over "fade" seconds
#      centred on t (0 = a hard cut, still a 10 ms ramp so it doesn't click). No file = one track, exactly as before.
CHANGES = []
if os.path.exists('music.json'):
    _end = n / SR
    for t, want, fade, start in sorted(json.load(open('music.json')), key=lambda c: c[0]):
        if 0 <= t < _end - 0.05:                    # a change at 0 (the first beat) sets the opening music
            CHANGES.append([float(t), str(want), max(0.01, float(fade or 0)), max(0.0, float(start or 0))])
mfile = pick_music()
MUSIC_OFF = mfile in ('off', 'none') and not CHANGES     # with changes, an "off" start is only that section
def source_audio(m, L, start=0.0):
    """L samples of music source m from `start` seconds in (looped if it's shorter); silence for off."""
    if m in ('off', 'none') or L <= 0:
        return np.zeros(max(0, L))
    s = int(start * SR)
    if m == 'musicbox':
        x = musicbox((L + s) / SR)
    elif m and m != 'bed':
        track = load(m); x = np.tile(track, 2 + (L + s) // max(1, len(track)))
    else:
        x = bed((L + s) / SR)
    x = x[s:s + L]
    return np.pad(x, (0, L - len(x)))
if not CHANGES:
    if mfile == 'musicbox':
        music = pad(musicbox(n / SR))
    elif mfile and not MUSIC_OFF and mfile != 'bed':
        track = load(mfile); music = pad(np.tile(track, 1 + n // max(1, len(track))))
    else:
        music = bed(n / SR)
# ---- sound effects: assets/sfx samples first (name_0..k.wav random variant, or name.wav), synth SFX as fallback
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sfx")
ALIAS = {"thud": "hit_soft", "pop": "ui_pop", "tick": "ui_toggle", "whoosh": "whoosh"}
# long recordings that should only play a short burst unless the story asks for more ("dur" on the sfx)
DEFAULT_LEN = {"fire_alarm": 3.0}       # the clip is 12 s: far too long under a voice line
_lib = {}
def sample(name, t):
    name = ALIAS.get(name, name)
    if name not in _lib:
        fs = sorted(glob.glob(os.path.join(LIB, name + "_[0-9]*.wav"))) or sorted(glob.glob(os.path.join(LIB, name + ".wav")))
        _lib[name] = [load(f) for f in fs]
    v = _lib[name]
    if not v:
        return None
    return v[int(t * 1000 + 7) % len(v)]
vr = rms(vo[np.abs(vo) > 0.01]) if np.any(np.abs(vo) > 0.01) else -20.0      # no voice (a silent scene): a usual voice level as the reference
SFX_OVER = 5
K = 10 ** ((vr + SFX_OVER) / 20) / 0.9           # a gain-1.0 effect peaks ~5 dB over the voice RMS (v2: was +11, too loud)
sfx = np.zeros(n)
for ev in (json.load(open('sfx.json')) if os.path.exists('sfx.json') else []):
    t, name, gain = ev[:3]
    x = sample(name, t)
    if x is None and name in SFX:
        x = SFX[name](); x = x / (np.abs(x).max() + 1e-9) * 0.9
    if x is None:
        continue
    if len(ev) > 4 and ev[4]:                     # optional start offset (s) into the sound
        x = x[int(ev[4] * SR):]
        if not len(x):
            continue
    want = ev[3] if len(ev) > 3 and ev[3] else DEFAULT_LEN.get(ALIAS.get(name, name))
    if want:                                      # optional length (s): trim with a 0.25 s fade
        L = int(want * SR)
        if L < len(x):
            x = x[:L].copy(); f = min(L // 2, int(0.25 * SR)); x[-f:] *= np.linspace(1, 0, f)
    i = int(max(0, t) * SR); m = min(len(x), n - i)
    if m > 0:
        sfx[i:i + m] += x[:m] * gain * K
# ---- ambience beds: amb.json [[t0, t1, name, db_under_voice], ...], looped, 0.15 s fades at the cuts
amb = np.zeros(n)
for t0, t1, name, db in (json.load(open('amb.json')) if os.path.exists('amb.json') else []):
    x = sample(name, 0)
    if x is None:
        continue
    i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
    if i1 <= i0:
        continue
    off = int((t0 * 7.3 % (len(x) / SR)) * SR)
    seg = np.tile(x, 2 + (i1 - i0) // len(x))[off:off + i1 - i0]
    seg = seg * 10 ** ((vr - db - rms(x)) / 20)
    f = min(int(0.15 * SR), len(seg) // 2)
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    amb[i0:i1] += seg
# duck the music under the voice; level relative to the voice (MUSIC_DB under, default 22; "off" or 100+ = no
# music at all, e.g. a horror video that plays on silence: idea from anthonyFalter's fork)
e = smooth(np.abs(vo), int(0.12 * SR)); duck = 1 - 0.45 * np.clip(e / (e.max() * 0.25 + 1e-9), 0, 1)
MUSIC_DB = os.environ.get("MUSIC_DB", "22").strip().lower()
if MUSIC_DB in ("off", "none") or MUSIC_OFF:        # or "music": "off"
    MUSIC_DB = "100"
SECTIONS = []                                        # [[t, label]] for mix.json and verify (#99)
if CHANGES:
    # section k plays from its change; the crossfades are centred on each change and never longer than the gap to
    # the next one. Section 0 is the start's music, unless a change at 0 replaces it.
    secs = [[0.0, None, 0.0, 0.0]]                       # want None = the start's music as picked above (mfile)
    for t, want, fade, start in CHANGES:
        if t < 0.05:
            secs[0] = [0.0, want, 0.0, start]
        else:
            secs.append([t, want, fade, start])
    for k in range(1, len(secs)):
        nxt = secs[k + 1][0] if k + 1 < len(secs) else n / SR
        secs[k][2] = min(secs[k][2], secs[k][0] - secs[k - 1][0], nxt - secs[k][0])
    music = np.zeros(n)
    for k, (t, want, fade, start) in enumerate(secs):
        a = max(0, int((t - fade / 2) * SR)) if k else 0
        b = min(n, int((secs[k + 1][0] + secs[k + 1][2] / 2) * SR)) if k + 1 < len(secs) else n
        m = mfile if want is None else pick_music(want, k, (b - a) / SR + start, own=False)
        x = source_audio(m, b - a, start)
        if float(MUSIC_DB) < 100 and np.any(np.abs(x) > 1e-4):
            x = x * 10 ** ((vr - float(MUSIC_DB) - rms(x)) / 20)
        g = np.ones(b - a)
        if k:                                           # equal power in: sin over this change's fade
            L = min(b - a, max(1, int(fade * SR))); g[:L] *= np.sin(np.linspace(0, np.pi / 2, L))
        if k + 1 < len(secs):                           # and out: cos over the next change's fade
            L = min(b - a, max(1, int(secs[k + 1][2] * SR))); g[-L:] *= np.cos(np.linspace(0, np.pi / 2, L))
        music[a:b] += x * g
        SECTIONS.append([round(t, 2), music_label(m)])
    if float(MUSIC_DB) >= 100:
        music[:] = 0.0
    else:
        music *= duck
elif float(MUSIC_DB) >= 100:
    music[:] = 0.0
else:
    music *= 10 ** ((vr - float(MUSIC_DB) - rms(music)) / 20); music *= duck
# ---- dips (Fight kit 2026-12-23, idea from sahilstha0007's fork): dips.json [t, ...] = big hits (a knockout punch,
#      an uppercut, a beat sfx with "dip"). The music drops out ~0.3 s before each one, a held breath, so the hit
#      lands in silence, then swells back over 0.35 s. Two close hits share one gap.
DIP_PRE, DIP_FADE, DIP_BACK = 0.3, 0.05, 0.35
dips = json.load(open('dips.json')) if os.path.exists('dips.json') else []
if dips:
    tt = np.arange(n) / SR; g = np.ones(n)
    for td in dips:
        a = td - DIP_PRE
        g = np.minimum(g, np.clip((a - tt) / DIP_FADE, 0, 1) + np.clip((tt - td) / DIP_BACK, 0, 1))
    music *= g
mix = vo + music + sfx + amb; fade = int(0.05 * SR); mix[-fade:] *= np.linspace(1, 0, fade)
save('audio/mix.wav', mix * 0.8)
# ---- loudness (LOUDNESS env, from --loudness / plan / settings "loudness"):
#   "standard" (default): compressor + one loudnorm pass, -14 LUFS, LRA 5: even, safe on a phone speaker
#   "dynamic": no compressor, two-pass loudnorm (measure, then apply linearly), -13.8 LUFS, LRA 11, so a whisper stays
#              a whisper and a shout stays a shout (-13.8 because the AAC encode costs a little). Idea from IpYosh's fork.
LOUDNESS = os.environ.get('LOUDNESS', 'standard').strip().lower() or 'standard'
if LOUDNESS not in ('standard', 'dynamic'):
    print('mix: loudness %r is not standard / dynamic; using standard' % LOUDNESS); LOUDNESS = 'standard'
def loudnorm_measure(p):
    """loudnorm's first pass on p: {'input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset'}, {} on failure."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'loudnorm=I=-13.8:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    err = r.stderr or ''; i = err.rfind('{')    # the JSON block, then ffmpeg's last progress line after it
    try:
        m = json.loads(err[i:err.index('}', i) + 1]) if i >= 0 else {}
        return m if all(k in m for k in ('input_i', 'input_tp', 'input_lra', 'input_thresh', 'target_offset')) else {}
    except ValueError:
        return {}
if LOUDNESS == 'dynamic':
    meas = loudnorm_measure('audio/mix.wav')
    af = 'loudnorm=I=-13.8:TP=-1:LRA=11:linear=true'
    if meas and meas['input_i'] not in ('-inf', 'inf'):
        af += ':measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s' % (
            meas['input_i'], meas['input_tp'], meas['input_lra'], meas['input_thresh'], meas['target_offset'])
    else:
        print('mix: could not measure the loudness; using one loudnorm pass')
else:
    af = 'acompressor=threshold=-18dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1:LRA=5'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/mix.wav', '-af', af, '-ar', '48000', '-ac', '2', 'audio/final_audio.wav'], check=True)
report = {'seconds': round(n / SR, 2), 'voice_rms_db': round(float(vr), 1), 'bed_rms_db': round(float(rms(music)), 1), 'sfx_events': int(len(json.load(open('sfx.json')))) if os.path.exists('sfx.json') else 0, 'sfx_rms_db': round(float(rms(sfx[np.abs(sfx) > 1e-4])) if np.abs(sfx).max() > 0 else -99, 1), 'amb_rms_db': round(float(rms(amb)), 1), 'music_dips': len(dips), 'music': ('no music' if MUSIC_OFF else 'synth bed' if mfile in (None, 'bed') else 'music box (made for this video)' if mfile == 'musicbox' else 'upbeat synth (made for this video)' if mfile.endswith('_music_upbeat.wav') else os.path.relpath(mfile, ROOT))}
print(json.dumps(report))
# mix.json next to the clip's other files: the levels this mix used, read by tools/verify.py for the voice-over-music
# gap (ypv6wbr4mt-a11y's fork). bed_rms_db is the music after ducking and dips.
report.update(music_db=float(MUSIC_DB), music_off=float(MUSIC_DB) >= 100, sfx_db_over_voice=SFX_OVER, loudness=LOUDNESS)
if SECTIONS:                                         # #99: what plays from when (verify and the dashboard list it)
    report.update(music=SECTIONS[0][1], music_changes=SECTIONS)
json.dump(report, open('mix.json', 'w'), indent=1)
if os.path.exists('audio/_t.wav'): os.remove('audio/_t.wav')
