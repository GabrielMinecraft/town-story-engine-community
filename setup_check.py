"""Checks that everything this project needs is on your computer, and fixes what it can.

    python setup_check.py           look only, change nothing
    python setup_check.py --fix     also install what is missing (Python packages, FFmpeg, Blender)
    python setup_check.py --kokoro  also set up the free offline voice (Kokoro, ~340 MB download)
    python setup_check.py --dub     also set up dubbing into other languages (faster-whisper + its "small" model,
                                    a few hundred MB, downloaded once)

Every line says OK, or what is wrong and exactly what to do about it.
"""
import argparse
import importlib
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"

PACKAGES = [  # (import name, pip name, what it is for)
    ("numpy", "numpy", "maths"),
    ("scipy", "scipy", "sound"),
    ("PIL", "pillow", "pictures"),
    ("cv2", "opencv-python-headless", "video frames"),
    ("soundfile", "soundfile", "sound files"),
    ("pocketsphinx", "pocketsphinx", "lines the captions up with the voice"),
    ("edge_tts", "edge-tts", "the free voice"),
    ("DracoPy", "DracoPy", "reads the newest Roblox item shapes (new characters only)"),
]

problems = []


def ok(msg):
    print("  [OK]        " + msg)


def bad(msg, fix):
    print("  [MISSING]   " + msg)
    print("              -> " + fix)
    problems.append(msg)


def note(msg, fix=None):
    print("  [OPTIONAL]  " + msg)
    if fix:
        print("              -> " + fix)


def run(cmd, **kw):
    print("              running: " + " ".join(cmd))
    return subprocess.run(cmd, **kw).returncode == 0


def have_winget():
    return WIN and shutil.which("winget") is not None


def check_python():
    v = sys.version_info
    if v < (3, 10):
        bad("Python %d.%d is too old (need 3.10 or newer)" % v[:2],
            "Install Python 3.12 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH').")
    else:
        ok("Python %d.%d" % v[:2])


def check_packages(fix):
    missing = []
    for mod, pip, why in PACKAGES:
        try:
            importlib.import_module(mod)
        except Exception:
            missing.append((mod, pip, why))
    if missing and fix:
        print("  installing Python packages: " + ", ".join(p for _, p, _ in missing))
        # Some PocketSphinx releases skip Windows Python 3.12 wheels. Let pip
        # pick a compatible wheel instead of requiring a local C compiler.
        options = ["--only-binary=pocketsphinx"] if WIN else []
        run([sys.executable, "-m", "pip", "install"] + options + [p for _, p, _ in missing])
        importlib.invalidate_caches()
        missing = [m for m in missing if not _importable(m[0])]
    for mod, pip, why in missing:
        bad("Python package '%s' (%s)" % (pip, why), "Run:  python setup_check.py --fix")
    if not missing:
        ok("Python packages (%d)" % len(PACKAGES))


def _importable(mod):
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def check_ffmpeg(fix):
    if shutil.which("ffmpeg"):
        return ok("FFmpeg (puts the video and sound together)")
    if fix:
        if WIN:
            if not have_winget():
                return bad("FFmpeg needs Windows Package Manager for automatic setup",
                           "Get or update App Installer in the Microsoft Store, then reopen Install.cmd.")
            installed = run(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--accept-source-agreements",
                             "--accept-package-agreements"])
            if not installed and not shutil.which("ffmpeg"):
                return bad("Windows Package Manager could not install FFmpeg",
                           "Check the message above, then reopen Install.cmd or run:  winget install Gyan.FFmpeg")
        elif MAC and shutil.which("brew"):
            run(["brew", "install", "ffmpeg"])
        # Linux: no sudo from here (it asks for an admin password mid-script); the line below says what to run.
        # pip isn't upgraded behind your back either (both from fejelude's fork).
        if shutil.which("ffmpeg"):
            return ok("FFmpeg installed")
        if WIN:
            return bad("FFmpeg was installed but this window can't see it yet",
                       "Close this terminal (and Claude), open it again, and run the check again.")
    how = ("Run:  winget install Gyan.FFmpeg   (then close and reopen the terminal)" if WIN else
           "Run:  brew install ffmpeg" if MAC else "Run:  sudo apt-get install ffmpeg")
    bad("FFmpeg (puts the video and sound together)", how)


def offer_blender_download():
    import webbrowser
    url = "https://www.blender.org/download/"
    print("\n  Automatic setup couldn't install Blender. You can install it in your browser instead.")
    try:
        if input("  Open Blender's official download page? [y/N] ").strip().lower() not in ("y", "yes"):
            return False
        print("  Download Blender for Windows and run the installer with its usual settings.")
        try:
            opened = webbrowser.open(url)
        except (OSError, webbrowser.Error):
            opened = False
        if not opened:
            print("  Open this address in your browser: " + url)
        input("  After installation finishes, press Enter here to check Blender again.")
        return True
    except EOFError:
        return False


def check_blender(fix, interactive=False):
    import settings
    exe = settings.blender_exe(required=False)
    if not exe and fix:
        if have_winget():
            run(["winget", "install", "-e", "--id", "BlenderFoundation.Blender", "--accept-source-agreements",
                 "--accept-package-agreements"])
        elif MAC and shutil.which("brew"):
            run(["brew", "install", "--cask", "blender"])
        exe = settings.blender_exe(required=False)
        if not exe and WIN and interactive and offer_blender_download():
            exe = settings.blender_exe(required=False)
    if not exe:
        return bad("Blender (the free 3D program that draws the video)",
                   "Download it free from https://www.blender.org/download/ and install it with the normal "
                   "settings. Already installed somewhere unusual? Put its full path in settings.json under "
                   "\"blender\".")
    try:
        out = subprocess.run([exe, "-b", "--factory-startup", "--python-expr",
                              "import bpy;print('BLV', bpy.app.version_string)"],
                             capture_output=True, text=True, timeout=180).stdout
        ver = next((l.split("BLV", 1)[1].strip() for l in out.splitlines() if l.startswith("BLV")), "?")
    except Exception as e:  # noqa: BLE001
        return bad("Blender is installed but would not start (%s)" % e, "Reinstall Blender from blender.org.")
    major = int(ver.split(".")[0]) if ver[:1].isdigit() else 0
    if major and major < 4:
        return bad("Blender %s is too old (need 4.2 or newer)" % ver, "Install the newest Blender from blender.org.")
    ok("Blender %s" % ver)


def check_voice(kokoro):
    import settings
    cfg = settings.load()["voice"]
    p = cfg.get("provider", "edge")
    if p == "elevenlabs":
        if settings.key("ELEVENLABS_API_KEY"):
            ok("Voice: ElevenLabs (key found in keys.env)")
        else:
            bad("Voice is set to ElevenLabs but there is no key",
                "Put ELEVENLABS_API_KEY=... in keys.env, or set \"provider\": \"edge\" in settings.json (free).")
    elif p == "kokoro" and not kokoro:               # look only: say whether it's ready, install nothing
        sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
        import make_voice
        if _importable("kokoro_onnx") and make_voice.kokoro_ready():
            ok("Voice: offline Kokoro voice (%s)" % cfg.get("kokoro_voice"))
        else:
            bad("Voice is set to Kokoro but it isn't set up yet",
                "Run:  python setup_check.py --kokoro   (one download, about 340 MB)")
    elif p == "kokoro":
        pass                                         # --kokoro: set up below
    else:
        ok("Voice: free Microsoft voice (%s)" % cfg.get("edge_voice"))
    if kokoro:
        if not _importable("kokoro_onnx"):
            run([sys.executable, "-m", "pip", "install", "kokoro-onnx"])
            importlib.invalidate_caches()
        if _importable("kokoro_onnx"):
            sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
            import make_voice
            make_voice.kokoro_download()
            ok("Offline voice (Kokoro) ready")
        else:
            bad("Offline voice (Kokoro) would not install on this Python",
                "Use the free Microsoft voice instead (the default), or install Python 3.12.")


WHISPER_MODEL = "small"          # the model bounce/tools/dub.py lines the dub's words up with


def _whisper_model_ready():
    try:
        from faster_whisper import download_model
        download_model(WHISPER_MODEL, local_files_only=True)   # only looks in the cache: no download
        return True
    except Exception:  # noqa: BLE001  (not downloaded yet, or faster-whisper missing)
        return False


def check_dub(dub):
    """Dubbing (make_video.py dub, the dashboard's Dub box) needs faster-whisper and its "small" model. Optional, so
    not in requirements.txt: --dub installs it and downloads the model once, so the first dub doesn't stall."""
    if dub:
        if not _importable("faster_whisper"):
            run([sys.executable, "-m", "pip", "install", "faster-whisper"])
            importlib.invalidate_caches()
        if not _importable("faster_whisper"):
            return bad("Dubbing (faster-whisper) would not install on this Python",
                       "Try:  python -m pip install faster-whisper   and read the error it shows.")
        if not _whisper_model_ready():
            print("  downloading the whisper '%s' model for dubbing (a few hundred MB, one time only)..." % WHISPER_MODEL)
            print("  (a Hugging Face warning about \"HF_TOKEN\" or unauthenticated requests is harmless: the model is "
                  "public and no account is needed)")
            try:
                from huggingface_hub.utils import logging as hf_logging
                hf_logging.set_verbosity_error()
            except Exception:  # noqa: BLE001
                pass
            try:
                from faster_whisper import download_model
                download_model(WHISPER_MODEL)
            except Exception as e:  # noqa: BLE001
                return bad("Dubbing: the whisper model would not download (%s)" % e,
                           "Check your internet, then run  python setup_check.py --dub  again.")
    if _importable("faster_whisper") and _whisper_model_ready():
        ok("dubbing: ready")
    elif _importable("faster_whisper"):
        note("dubbing: faster-whisper is installed; its model downloads on the first dub",
             "Run:  python setup_check.py --dub   (downloads it now, a few hundred MB)")
    else:
        note("dubbing: not set up (only needed to dub a video into another language)",
             "Run:  python setup_check.py --dub")


def check_extras():
    import settings
    if settings.key("ROBLOX_API_KEY"):
        ok("Roblox API key found (you can use any Roblox clothing for new characters)")
    else:
        note("No Roblox API key: new characters can only mix the bundled clothes (that's fine). See CHARACTERS.md")
    roblox = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Versions") if WIN else \
        "/Applications/Roblox.app" if MAC else ""
    if roblox and os.path.exists(roblox):
        ok("Roblox is installed (needed only to make new characters)")
    else:
        note("Roblox is not installed: you can still make videos; install it only to make new characters")


def make_personal_files():
    for src, dst in (("settings.example.json", "settings.json"), ("keys.example.env", "keys.env")):
        if not os.path.exists(os.path.join(ROOT, dst)) and os.path.exists(os.path.join(ROOT, src)):
            shutil.copy(os.path.join(ROOT, src), os.path.join(ROOT, dst))
            print("  made %s (your own settings; safe to edit)" % dst)
    import settings
    for name in settings.seed_notes():
        print("  made my-notes/%s (your own notes; stays on your computer)" % name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--interactive", action="store_true",
                    help="with --fix on Windows, offer a browser download if Blender is still missing")
    ap.add_argument("--kokoro", action="store_true")
    ap.add_argument("--dub", action="store_true", help="also set up dubbing (faster-whisper + its model)")
    a = ap.parse_args()
    print("\nChecking your computer for the Town Story Engine...\n")
    make_personal_files()
    check_python()
    check_packages(a.fix)
    check_ffmpeg(a.fix)
    check_blender(a.fix, a.interactive)
    if not any("package" in p for p in problems):
        check_voice(a.kokoro)
        check_dub(a.dub)
    check_extras()
    print()
    if problems:
        print("NOT READY YET: %d thing(s) to fix (see [MISSING] above)." % len(problems))
        if not a.fix:
            print("Tip: run  python setup_check.py --fix  to install them automatically.")
        sys.exit(1)
    print("ALL READY! Make the test video with:  python make_video.py demo")


if __name__ == "__main__":
    main()
