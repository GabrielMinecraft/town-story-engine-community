"""A new voice for a finished video, fitted to the word times its pictures were staged to (no re-render).

    python make_video.py voice <name> --fit                      every sentence spoken again
    python make_video.py voice <name> --fit --only Nubi Tavi     only the sentences with those words
    python audio_tools/fit_voice.py <clip_dir> [--provider kokoro] [--voice af_heart] [--only WORD ...]
    then:  python make_video.py post <name>                      captions and sound with the new voice

Use it when the voice needs fixing after the video is staged and drawn: a made-up name said wrong (add it to plan.json
"say" first), a different voice, one sentence that came out flat. A plain `voice --redo` re-times every word, so every
action and cut would move; this keeps them.

How: every sentence (a quote and its "says Tali." stay together; a long one also splits at a comma pause when both
halves have 3+ words) is spoken on its own with the voice in settings.json (or --provider / --voice), respelled by
"say". It is made to last as long as the old sentence (Kokoro and Edge are asked to speak faster or slower first; all
voices then get a small stretch, never past the next sentence) and put at the old start, so mouths and cuts still fit.
Every sentence is made equally loud and a loud syllable is softened. ElevenLabs is asked once per sentence (it costs
credits), Kokoro and Edge up to twice.

Writes audio/vo.wav (the old one kept as audio/vo_before_fit.wav, the latest before each fit) and captions.json (the
new voice's own word times, marked "by": "fit_voice"; story_render shows those, timings.json and the staging stay as
they are). Prints how far the words moved. A later plain `voice` goes back to the original take (audio/vo_raw.*)
and its own times, and removes that captions.json.
The script goes only to the voice you picked: no fallback to another one. Idea and method from kimcm86's fork
(audio_tools/fit_voice.py, Kokoro only); rewritten for every voice.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_voice as MV  # noqa: E402
import narrate as N  # noqa: E402

SR = 48000                        # vo.wav's rate (bounce/tools/vo_prep.py)
QUOTE_VERBS = {"says", "said", "asks", "asked", "calls", "called", "laughs", "laughed", "shouts", "shouted", "cries",
               "cried", "whispers", "whispered", "yells", "yelled", "screams", "screamed", "replies", "replied",
               "mutters", "muttered", "gasps", "gasped", "sighs", "sighed"}
RESPEAK = (0.92, 1.12)            # outside this length ratio, Kokoro / Edge are asked again at a fitted speed
STRETCH = (0.9, 1.15)             # the rest is stretched (atempo) within this
ROOM_GAP = 0.06                   # a sentence ends at least this long before the next one starts
LEVEL = 0.12                      # every sentence's RMS
PEAK = 0.7                        # the soft limiter's ceiling: one loud syllable never sticks out


def bare(w):
    return re.sub(r"[^\w'-]", "", w).lower()


def sentences(W, T):
    """Word index ranges [(a, b)] the voice says in one go."""
    trail = r"[\"'”’)]*$"
    ellipsis = lambda w: re.search(r"(\.\.\.|…)" + trail, w)        # a trailing-off pause, not the end
    ends = [i for i, w in enumerate(W) if re.search(r"[.!?]" + trail, w) and not ellipsis(w)]
    if not ends or ends[-1] != len(W) - 1:
        ends.append(len(W) - 1)
    for i in range(len(W) - 1):             # a long sentence also splits at a comma / "..." pause (3+ words each side)
        lo = max([e + 1 for e in ends if e < i] or [0])
        hi = min(e for e in ends if e >= i)
        if (re.search(r"," + trail, W[i]) or ellipsis(W[i])) and T[i + 1][0] - T[i][1] > 0.12 and i - lo >= 2 \
                and hi - i >= 3:
            ends = sorted(set(ends + [i]))
    out, a = [], 0
    for e in ends:
        if e + 1 < len(W) and re.search(r"[\"”]$", W[e]) and bare(W[e + 1]) in QUOTE_VERBS:
            continue                        # "Run!" says Tali. -> one sentence for the voice
        out.append((a, e + 1))
        a = e + 1
    return out


def ff(x, sr_in, af=None):
    """float mono at sr_in -> float mono at SR, through an ffmpeg filter."""
    cmd = ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr_in), "-ac", "1", "-i", "-"]
    if af:
        cmd += ["-af", af]
    cmd += ["-ar", str(SR), "-ac", "1", "-f", "f32le", "-"]
    p = subprocess.run(cmd, input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def load(path):
    """Any audio file -> float mono at SR."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def trim(a):
    """Cut the silence before and after the speech (keeps 15 ms)."""
    h = int(SR * 0.01)
    if len(a) < 2 * h:
        return a
    e = np.sqrt(np.convolve(a ** 2, np.ones(h) / h, "valid")[::h])
    on = np.where(e > 0.02 * e.max())[0]
    if not len(on):
        return a
    return a[max(0, on[0] * h - int(0.015 * SR)): (on[-1] + 1) * h + int(0.015 * SR)]


def even_out(s):
    """Equally loud sentences, and a smoothed gain limiter so one loud syllable is softened."""
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    s = s * (LEVEL / (np.sqrt(np.mean(s ** 2)) + 1e-9))
    g = np.minimum(1.0, PEAK / np.maximum(np.abs(s), 1e-6))
    g = gaussian_filter1d(minimum_filter1d(g, int(0.012 * SR)), 0.003 * SR)
    return (s * g).astype(np.float32)


def speak(provider, voice, text, speed, tmp, pitch, clear):
    """One sentence with one voice -> float mono at SR, trimmed. Raises on failure (no other voice is tried)."""
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    path = MV.PROVIDERS[provider](text, voice, speed, tmp)
    if abs(pitch - 1.0) > 0.001:
        MV.shift_pitch(path, pitch)
    if clear:
        MV.clear_voice(path)
    return trim(load(path))


def write_wav(path, a):
    w = wave.open(path, "w")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def fit(clip, provider=None, voice=None, only=(), quiet=False):
    import settings
    cfg = settings.load()["voice"]
    provider = provider or cfg.get("provider", "edge")
    if provider not in MV.PROVIDERS:
        sys.exit("unknown voice provider %r (have: %s)" % (provider, ", ".join(MV.PROVIDERS)))
    voice = (voice or cfg.get(provider + "_voice") or MV.DEFAULT_VOICE[provider]).split(" ")[0]
    base = float(cfg.get("speed", 1.1))
    pitch, clear = float(cfg.get("pitch", 1.0)), bool(cfg.get("clear"))
    tp, vo = os.path.join(clip, "timings.json"), os.path.join(clip, "audio", "vo.wav")
    if not os.path.exists(tp) or not os.path.exists(vo):
        sys.exit("no timings.json / audio/vo.wav yet: make the voice first (python make_video.py voice <name>)")
    cp = os.path.join(clip, "captions.json")
    if os.path.exists(cp) and json.load(open(cp, encoding="utf8")).get("by") != "fit_voice":
        sys.exit("this video's captions.json is a dub's (bounce/tools/dub.py): fit_voice is for a video's own voice")
    tm = json.load(open(tp, encoding="utf8"))
    W, T, dur = tm["words"], tm["times"], float(tm["duration"])
    table = MV.say_table(clip)
    sents = sentences(W, T)
    only = {bare(w) for w in only}
    mix = np.zeros(int(round(dur * SR)), np.float32)
    if only:
        old = load(vo)[: len(mix)]
        mix[: len(old)] = old
        sents = [(a, b) for a, b in sents if only & {bare(w) for w in W[a:b]}]
        if not sents:
            sys.exit("no sentence has %s" % ", ".join(sorted(only)))
    print("fitting %d sentence(s) with %s (%s)%s" % (len(sents), provider, voice,
                                                     ", names: " + ", ".join("%s -> %s" % kv for kv in table.items())
                                                     if table else ""))
    tmp = tempfile.mkdtemp(prefix="fit_voice_")
    rates, report = [], []
    try:
        for a, b in sents:
            text = " ".join(W[a:b])
            spoken = MV.say(text, table)
            want = max(0.15, T[b - 1][1] - T[a][0])
            room = max(want, (T[b][0] if b < len(W) else dur) - T[a][0] - ROOM_GAP)
            speed = base
            s = speak(provider, voice, spoken, speed, tmp, pitch, clear)
            r = len(s) / SR / want
            if provider != "elevenlabs" and not RESPEAK[0] <= r <= RESPEAK[1]:
                speed = min(1.6, max(0.75, base * r))       # ask the voice itself to speak faster / slower
                s = speak(provider, voice, spoken, speed, tmp, pitch, clear)
                r = len(s) / SR / want
            k = min(STRETCH[1], max(STRETCH[0], r))
            if len(s) / SR / k > room:                      # never into the next sentence
                k = len(s) / SR / room
            if k > 2.0:
                print("  ! %r is %.1fx too long for its place even at 2x: cut short" % (text, k))
                k = 2.0
            s = even_out(ff(s, SR, "atempo=%.4f" % k) if abs(k - 1.0) > 1e-3 else s)
            i = int(round(T[a][0] * SR))
            if only:                                        # take the old sentence out first
                j = int(round(((T[b][0] - 0.03) if b < len(W) else dur) * SR))
                mix[max(0, i - int(0.02 * SR)):j] = 0
            s = s[: max(0, len(mix) - i)]
            mix[i:i + len(s)] += s
            rates.append((round(speed / base * k, 2), text))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    mix = np.clip(mix, -0.98, 0.98)
    if os.path.exists(vo):
        shutil.copyfile(vo, os.path.join(clip, "audio", "vo_before_fit.wav"))
    write_wav(vo, mix)
    # the new voice's own word times for the captions (the staging keeps timings.json)
    from scipy.signal import resample_poly
    a24 = resample_poly(mix, N.SR, SR).astype(np.float32)
    new = N.aligner()(a24, W)
    guessed = [i for i, x in enumerate(new) if not N.good(x)]
    new = N.fill(new, W, dur, a24)
    new = [[round(float(s), 3), round(float(e), 3)] for s, e in new]
    json.dump(dict(words=W, times=new, by="fit_voice", guessed=guessed), open(cp, "w", encoding="utf8"), indent=0)
    d = np.array([n[0] - o[0] for n, o in zip(new, T)])
    print("voice -> %s (old one: audio/vo_before_fit.wav); captions -> captions.json" % vo)
    print("sentences %d, words %d, not aligned %d" % (len(sents), len(W), len(guessed)))
    print("word starts moved: mean %.3f s, 90%% within %.3f s, worst %.3f s"
          % (np.abs(d).mean(), np.quantile(np.abs(d), 0.9), np.abs(d).max()))
    if not quiet:
        for i in np.argsort(-np.abs(d))[:6]:
            print("  %6.2f s  %-14s %+.2f" % (T[i][0], W[i], d[i]))
        print("fastest / slowest sentence (x the usual speed): %s / %s" % (max(rates)[0], min(rates)[0]))
    print("next: python make_video.py post <name>   (captions and sound with the new voice; agents can't hear it:"
          " listen before you upload)")
    return dict(sentences=len(sents), moved=float(np.abs(d).mean()), worst=float(np.abs(d).max()), guessed=guessed)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("clip")
    ap.add_argument("--provider", choices=list(MV.PROVIDERS))
    ap.add_argument("--voice")
    ap.add_argument("--only", nargs="+", default=(), metavar="WORD",
                    help="only the sentences with these words (the rest of the voice stays)")
    a = ap.parse_args()
    fit(a.clip, a.provider, a.voice, a.only)


if __name__ == "__main__":
    main()
