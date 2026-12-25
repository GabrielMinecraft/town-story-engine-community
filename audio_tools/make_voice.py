"""Make the narration for a video: <clip>/audio/vo_raw.(mp3|wav), from the clip's script.txt.

    python audio_tools/make_voice.py <clip_dir>                 use the voice picked in settings.json
    python audio_tools/make_voice.py <clip_dir> --provider kokoro --voice am_puck
    python audio_tools/make_voice.py <clip_dir> --pitch 1.05    a bit higher (also: settings.json "voice" -> "pitch")
    python audio_tools/make_voice.py <clip_dir> --clear         less boom, a touch more presence (also "voice" -> "clear")
    python audio_tools/make_voice.py --list [provider]          show some voices you can pick
    python audio_tools/make_voice.py [<clip_dir>] --say Nubi    how a name will be said (plan.json / settings.json
                                                                "say": {"Nubi": "Nooby"} respells it for the voice only)

Three ways to make the voice (pick one in settings.json -> "voice" -> "provider"):

    edge        FREE. Microsoft's online voices (no account, no key). Needs internet.     (default)
    kokoro      FREE. Runs on your own computer, works offline. Set it up once (~340 MB download):
                python setup_check.py --kokoro
    elevenlabs  The best voices. Needs an ElevenLabs key in keys.env (free plan: about 10 minutes a month).

If the picked one fails, Kokoro is tried next if it is set up (it stays on your computer). The script is never sent
to an online voice you didn't pick: the error says how to try one.
"""
import argparse
import asyncio
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402

DEFAULT_VOICE = {"edge": "en-US-AndrewNeural", "kokoro": "am_puck", "elevenlabs": "TX3LPaxmHKxFdv7VOQHJ"}
SOME_VOICES = {
    "edge": ["en-US-AndrewNeural (young man, default)", "en-US-BrianNeural (relaxed man)",
             "en-US-ChristopherNeural (deep man)", "en-US-EricNeural (bright man)", "en-US-AvaNeural (young woman)",
             "en-US-JennyNeural (friendly woman)", "en-US-AnaNeural (kid girl)", "en-GB-RyanNeural (British man)",
             "...all of them: python -m edge_tts --list-voices"],
    "kokoro": ["am_puck (young man, default)", "am_michael (man)", "am_adam (deep man)", "am_echo (man)",
               "af_heart (woman)", "af_bella (woman)", "af_nicole (soft woman)", "bm_george (British man)"],
    "elevenlabs": ["TX3LPaxmHKxFdv7VOQHJ (Liam, default)", "pNInz6obpgDQGcFmaJgB (Adam)",
                   "ErXwobaYiN019PkySvjV (Antoni)", "...or paste any voice id from elevenlabs.io/app/voice-library"],
}
KOKORO_DIR = os.path.join(os.path.expanduser("~"), ".cache", "kokoro")
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


def edge(text, voice, speed, out_dir):
    import edge_tts
    rate = "%+d%%" % round((speed - 1.0) * 100)
    path = os.path.join(out_dir, "vo_raw.mp3")
    try:
        # a network that needs a proxy: set HTTPS_PROXY (edge-tts does not read it by itself)
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None
        asyncio.run(edge_tts.Communicate(text, voice, rate=rate, proxy=proxy).save(path))
        if os.path.getsize(path) < 2000:
            raise RuntimeError("Microsoft sent back an empty voice file")
    except Exception:
        # don't leave a broken vo_raw.mp3 behind: the next steps would pick it over the backup voice
        if os.path.exists(path):
            os.remove(path)
        raise
    return path


def kokoro_ready():
    return all(os.path.exists(os.path.join(KOKORO_DIR, f)) for f in KOKORO_FILES)


def kokoro_download():
    os.makedirs(KOKORO_DIR, exist_ok=True)
    for name, url in KOKORO_FILES.items():
        dst = os.path.join(KOKORO_DIR, name)
        if not os.path.exists(dst):
            print("downloading the free Kokoro voice model (%s, one time only)..." % name)
            urllib.request.urlretrieve(url, dst + ".part")
            os.replace(dst + ".part", dst)


def kokoro(text, voice, speed, out_dir):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    if not kokoro_ready():                         # no surprise 340 MB download (idea from fejelude's fork)
        raise RuntimeError("the Kokoro voice model isn't downloaded yet: run  python setup_check.py --kokoro")
    tts = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    samples, sr = tts.create(text, voice=voice, speed=float(speed), lang="en-us")
    path = os.path.join(out_dir, "vo_raw.wav")
    sf.write(path, np.asarray(samples, dtype=np.float32), sr)
    return path


def elevenlabs_body(text, speed, cfg=None):
    """The JSON ElevenLabs gets. settings.json "voice" -> "stability" (0..1, lower = livelier, default 0.45) and
    "style" (0..1, more acted, default 0 = not sent, so the request stays as it always was). From ypv6wbr4mt-a11y's
    fork. "elevenlabs_model" picks the model (default "eleven_multilingual_v2"; Ricky-001-2's fork); "eleven_v3"
    only takes a stability of 0, 0.5 or 1, so it gets the nearest."""
    cfg = settings.load()["voice"] if cfg is None else cfg
    model = str(cfg.get("elevenlabs_model") or "eleven_multilingual_v2")
    stab = min(1.0, max(0.0, float(cfg.get("stability", 0.45))))
    if model == "eleven_v3":
        stab = min((0.0, 0.5, 1.0), key=lambda v: abs(v - stab))
    vs = dict(stability=stab, similarity_boost=0.8, speed=max(0.7, min(1.2, speed)))
    style = min(1.0, max(0.0, float(cfg.get("style", 0.0))))
    if style:
        vs["style"] = style
    return dict(text=text, model_id=model, voice_settings=vs)


def elevenlabs(text, voice, speed, out_dir):
    key = settings.key("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("no ELEVENLABS_API_KEY in keys.env")
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/text-to-speech/%s" % voice,
        data=json.dumps(elevenlabs_body(text, speed)).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    path = os.path.join(out_dir, "vo_raw.mp3")
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        raise RuntimeError("ElevenLabs said no (HTTP %d): %s" % (e.code, e.read()[:300].decode("utf8", "replace")))
    open(path, "wb").write(data)
    return path


PROVIDERS = dict(edge=edge, kokoro=kokoro, elevenlabs=elevenlabs)


def say_table(clip=None):
    """Names the voice should say differently: settings.json "voice" -> "say" (every video) plus the clip's plan.json
    "say" (wins), e.g. {"Nubi": "Nooby", "Xyla": "Zyla"}. Only the text sent to the voice changes; the script,
    captions and word times keep the real names (idea from kimcm86's fork)."""
    table = dict(settings.load()["voice"].get("say") or {})
    p = os.path.join(clip, "plan.json") if clip else None
    if p and os.path.exists(p):
        try:
            table.update(json.load(open(p, encoding="utf8")).get("say") or {})
        except ValueError:
            pass
    return {str(k): str(v) for k, v in table.items() if str(k).strip() and str(v).strip()}


def say(text, table):
    """The text as the voice should read it: every whole-word name in `table` respelled (case kept as written)."""
    import re
    if not table:
        return text
    return re.sub(r"\b(%s)\b" % "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True)),
                  lambda m: table[m.group(1)], text)


def say_check(names, clip=None):
    """--say Name ...: how each name will be sent to the voice, and (with Kokoro set up) the sounds Kokoro reads for
    it (iː = ee, aɪ = eye, uː = oo, oʊ = oh, ɑː = ah)."""
    table = say_table(clip)
    try:                       # phonetic letters on a Windows console (cp1252) would crash the print
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        from kokoro_onnx.tokenizer import Tokenizer
        tk = Tokenizer()
    except Exception:          # noqa: BLE001  (no Kokoro: only the respelling)
        tk = None
    for n in names:
        s = say(n, table)
        print("%-12s -> %-12s %s" % (n, s, tk.phonemize(s, "en-us") if tk else ""))
    if tk is None:
        print("(set up Kokoro to see the sounds:  python setup_check.py --kokoro)")


def shift_pitch(path, pitch):
    """Make the voice higher (pitch > 1) or lower (pitch < 1) without changing its speed. Works for every provider.
    1.05 = a bit higher, 0.95 = a bit lower. Past about 0.85-1.15 it starts to sound like a chipmunk or a monster."""
    import shutil
    import subprocess
    if abs(pitch - 1.0) < 0.001:
        return
    if not shutil.which("ffmpeg"):
        print("pitch skipped: FFmpeg is not installed (run: python setup_check.py)")
        return
    filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    if " rubberband " in filters:
        af = "rubberband=pitch=%.4f:pitchq=quality" % pitch
    else:  # plain FFmpeg: speed the sound up/down (changes pitch), then undo the speed change
        sr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate",
                             "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip() or "44100"
        af = "asetrate=%d,aresample=%s,atempo=%.4f" % (round(int(sr) * pitch), sr, 1.0 / pitch)
    root, ext = os.path.splitext(path)
    tmp = root + ".pitch" + ext
    codec = ["-c:a", "libmp3lame", "-q:a", "2"] if ext == ".mp3" else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", af] + codec + [tmp], check=True)
    os.replace(tmp, path)
    print("pitch changed to %.2fx" % pitch)


# less boom under a raised voice (risstxx8-hue's fork: a deep voice pitched up sounded "hoarse / too deep at times")
CLEAR_EQ = "equalizer=f=120:t=q:w=1:g=-4,equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2"


def clear_voice(path):
    """settings.json "voice" -> "clear": true (or --clear): cut the low boom, lift the presence a little."""
    import shutil
    import subprocess
    if not shutil.which("ffmpeg"):
        print("clear skipped: FFmpeg is not installed (run: python setup_check.py)")
        return
    root, ext = os.path.splitext(path)
    tmp = root + ".clear" + ext
    codec = ["-c:a", "libmp3lame", "-q:a", "2"] if ext == ".mp3" else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", CLEAR_EQ] + codec + [tmp], check=True)
    os.replace(tmp, path)
    print("voice cleared (less boom)")


def make(clip, provider=None, voice=None, speed=None, pitch=None, clear=None):
    cfg = settings.load()["voice"]
    provider = provider or cfg.get("provider", "edge")
    speed = float(speed or cfg.get("speed", 1.1))
    pitch = float(pitch or cfg.get("pitch", 1.0))
    text = open(os.path.join(clip, "script.txt"), encoding="utf8").read().strip()
    table = say_table(clip)
    if table:
        text = say(text, table)
        print("names said as written in \"say\": %s" % ", ".join("%s -> %s" % kv for kv in table.items()))
    out_dir = os.path.join(clip, "audio")
    os.makedirs(out_dir, exist_ok=True)
    for old in ("vo_raw.mp3", "vo_raw.wav"):
        if os.path.exists(os.path.join(out_dir, old)):
            os.remove(os.path.join(out_dir, old))
    # The picked voice, then Kokoro only if it is already set up: it runs on this computer, so the script goes
    # nowhere new. Never quietly send the script to an online voice nobody picked (idea from fejelude's fork).
    order = [provider] + (["kokoro"] if provider != "kokoro" and kokoro_ready() else [])
    for i, p in enumerate(order):
        v = (voice or cfg.get(p + "_voice")) if i == 0 else cfg.get(p + "_voice")
        v = (v or DEFAULT_VOICE[p]).split(" ")[0]
        try:
            path = PROVIDERS[p](text, v, speed, out_dir)
            print("voice made with %s (%s) -> %s" % (p, v, path))
        except Exception as e:  # noqa: BLE001  (try the offline one, if set up)
            print("the %s voice did not work: %s" % (p, e))
            for old in ("vo_raw.mp3", "vo_raw.wav"):   # a half-written file must not win over the next voice
                if os.path.exists(os.path.join(out_dir, old)):  # (torreslarry242-spec's fork)
                    os.remove(os.path.join(out_dir, old))
            continue
        try:
            shift_pitch(path, pitch)
        except Exception as e:  # noqa: BLE001  (a voice at normal pitch is better than no voice)
            print("pitch change did not work, keeping the normal voice: %s" % e)
        if clear or (clear is None and cfg.get("clear")):
            try:
                clear_voice(path)
            except Exception as e:  # noqa: BLE001
                print("clear did not work, keeping the voice as it is: %s" % e)
        return path
    others = [p for p in ("edge", "kokoro", "elevenlabs") if p not in order]
    sys.exit("No voice could be made with %s. Check your internet (or key), or record yourself and save it as %s.\n"
             "To try another voice:  python audio_tools/make_voice.py %s --provider %s   (%s)"
             % (" or ".join(order), os.path.join(out_dir, "vo_raw.mp3"), clip, " | ".join(others),
                "edge sends the script to Microsoft; kokoro needs  python setup_check.py --kokoro  first"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", nargs="?")
    ap.add_argument("--provider", choices=list(PROVIDERS))
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--pitch", type=float, help="1.0 = normal, 1.05 = a bit higher, 0.95 = a bit lower")
    ap.add_argument("--clear", action="store_true", default=None, help="less boom (good with a raised pitch)")
    ap.add_argument("--list", nargs="?", const="all")
    ap.add_argument("--say", nargs="+", metavar="NAME", help="show how the voice will say these names (plan.json / "
                    "settings.json \"say\" respellings; with Kokoro set up, the sounds it reads)")
    a = ap.parse_args()
    if a.say:
        return say_check(a.say, a.clip)
    if a.list:
        for p, vs in SOME_VOICES.items():
            if a.list in ("all", p):
                print(p + ":")
                for v in vs:
                    print("   " + v)
        return
    if not a.clip:
        ap.error("give the clip folder, e.g. bounce/clips/my_video")
    make(a.clip, a.provider, a.voice, a.speed, a.pitch, a.clear)


if __name__ == "__main__":
    main()
