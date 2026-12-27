"""The one-shot tools on a finished video, each with a backup and an undo (the video page's Tools box, #26).

    python tools/one_shot.py run camfeel|tape|music|stills <name>
    python tools/one_shot.py undo camfeel|tape|music <name>
    python tools/one_shot.py status <name>

  camfeel  Calmer camera: bounce/tools/plan_camfeel.py on plan.json (make a preview after to see it)
  tape     Tape voice: audio_tools/tape_voice.py, a sped-up deep Kokoro voice on the same word times (then post)
  music    Upbeat music: audio_tools/music_gen.py, an instrumental the video's length in audio/music.wav (then post);
           each run is a new tune
  stills   Quick stills: bounce/tools/stills.py, a sheet of small stills of every shot in stills.jpg (no full render)

Backups: before a tool changes a file, the file is copied next to it (plan_before_camfeel.json, timings_before_tape.json
and audio/vo_before_tape.wav, the names those tools already use; audio/music_before_gen.<ext> for the music), and
one_shot.json in the video folder notes what the files looked like after the run. Undo puts the backups back, only
while the files are still as the tool left them, so it never throws away a later change.

plan_camfeel.py and tape_voice.py always start from their backup. If plan.json (or the voice) changed after their
last run, for example a new voice or more staging, that backup is out of date and running them again would quietly
undo the change; so here an out-of-date backup is replaced with the current files first.
"""
import glob
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS = os.path.join(ROOT, "bounce", "clips")
RECORD = "one_shot.json"
TOOLS = dict(
    camfeel=dict(label="Calmer camera", script="bounce/tools/plan_camfeel.py",
                 files={"plan.json": "plan_before_camfeel.json"}),
    tape=dict(label="Tape voice", script="audio_tools/tape_voice.py",
              files={"timings.json": "timings_before_tape.json", "audio/vo.wav": "audio/vo_before_tape.wav"}),
    music=dict(label="Upbeat music", script="audio_tools/music_gen.py", files=None),   # audio/music.*: see _music_files
    stills=dict(label="Quick stills", script="bounce/tools/stills.py", files={}),
)
UNDO = ("camfeel", "tape", "music")
KOKORO = os.path.join(os.path.expanduser("~"), ".cache", "kokoro")


def clip_dir(name):
    return os.path.join(CLIPS, name)


def _sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _record(d):
    try:
        r = json.load(open(os.path.join(d, RECORD), encoding="utf8"))
        return r if isinstance(r, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_record(d, r):
    p = os.path.join(d, RECORD)
    if not r:
        if os.path.exists(p):
            os.remove(p)
        return
    with open(p + ".tmp", "w", encoding="utf8") as f:
        json.dump(r, f, indent=1)
    os.replace(p + ".tmp", p)


def _music_files(d):
    """{audio/music.<ext>: audio/music_before_gen.<ext>} for the video's own tracks (the mix plays audio/music.* first)."""
    return {os.path.relpath(p, d).replace(os.sep, "/"): "audio/music_before_gen" + os.path.splitext(p)[1]
            for p in sorted(glob.glob(os.path.join(d, "audio", "music.*")))}


def _now(d, files):
    """{file: sha or None} for the files a tool changes."""
    return {f: (_sha(os.path.join(d, f)) if os.path.exists(os.path.join(d, f)) else None) for f in files}


def ready(tool, d):
    """(ok, why not) for running `tool` on the video folder d."""
    has = lambda f: os.path.exists(os.path.join(d, f))   # noqa: E731
    if tool == "camfeel":
        return (True, "") if has("plan.json") else (False, "it needs a plan.json")
    if tool == "tape":
        if not (has("plan.json") and has("timings.json") and has("audio/vo.wav")):
            return False, "it needs a plan.json, a voice and its word timings"
        if importlib.util.find_spec("kokoro_onnx") is None or not all(
                os.path.exists(os.path.join(KOKORO, f)) for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin")):
            return False, "it needs the Kokoro voice: python setup_check.py --kokoro"
        return True, ""
    if tool == "music":
        if not has("timings.json"):
            return False, "it needs the voice's word timings (for the length)"
        if importlib.util.find_spec("scipy") is None:
            return False, "it needs scipy: pip install scipy"
        return True, ""
    if tool == "stills":
        return (True, "") if has("plan.json") else (False, "it needs a plan.json")
    return False, "no such tool"


def status(name):
    """For the video page: per tool, whether it can run, whether there's a run to undo (and whether undo is still
    safe), and the stills sheet."""
    d = clip_dir(name)
    rec, out = _record(d), {}
    for tool in TOOLS:
        ok, why = ready(tool, d)
        r = rec.get(tool)
        t = dict(ok=ok, why=why, label=TOOLS[tool]["label"], done=bool(r), at=(r or {}).get("at"))
        if r and tool in UNDO:
            t["undo"] = _now(d, r["after"]) == r["after"]
            if not t["undo"]:
                t["undo_why"] = "the files changed after it ran, so undo would throw that change away"
        out[tool] = t
    st = os.path.join(d, "stills.jpg")
    out["stills"]["sheet"] = int(os.path.getmtime(st)) if os.path.exists(st) else None
    return out


def run(tool, name):
    d = clip_dir(name)
    if tool not in TOOLS:
        sys.exit("no such tool: %s" % tool)
    ok, why = ready(tool, d)
    if not ok:
        sys.exit("%s can't run: %s" % (TOOLS[tool]["label"], why))
    rec = _record(d)
    prev = rec.get(tool)
    cmd = [sys.executable, "-u", os.path.join(ROOT, *TOOLS[tool]["script"].split("/")), d]
    if tool == "music":
        files = _music_files(d)
        seed = int((prev or {}).get("seed", 2)) + 1                  # a new tune each time (music_gen's default is 3)
        cmd += ["--seed", str(seed)]
        if prev and _now(d, prev["after"]) == prev["after"]:
            had = prev.get("had", [])                                # still our track: keep the first backup
        else:
            for b in glob.glob(os.path.join(d, "audio", "music_before_gen.*")):
                os.remove(b)                                         # out of date: the current track is the backup
            for f, b in files.items():
                shutil.copy2(os.path.join(d, f), os.path.join(d, b))
                if not f.endswith("/music.wav"):
                    os.remove(os.path.join(d, f))                    # an mp3 would still win over the new music.wav
            had = sorted(files)
        print("music: a new tune (seed %d)%s" % (seed, ", the old track kept as audio/music_before_gen.*" if had else ""))
    elif tool != "stills":
        files = TOOLS[tool]["files"]
        fresh = prev and _now(d, prev["after"]) == prev["after"]
        for f, b in files.items():
            if not fresh or not os.path.exists(os.path.join(d, b)):  # no backup yet, or it's out of date
                if os.path.exists(os.path.join(d, b)):
                    print("%s changed since the last %s: starting from the current one" % (f, TOOLS[tool]["label"]))
                shutil.copy2(os.path.join(d, f), os.path.join(d, b))
    sys.stdout.flush()
    rc = subprocess.call(cmd, cwd=ROOT)
    if rc:
        sys.exit(rc)
    if tool == "stills":
        rec["stills"] = dict(at=int(os.path.getmtime(os.path.join(d, "stills.jpg"))) if os.path.exists(
            os.path.join(d, "stills.jpg")) else None, after={})
    elif tool == "music":
        rec["music"] = dict(after=_now(d, ["audio/music.wav"]), had=had, seed=seed)
    else:
        rec[tool] = dict(after=_now(d, list(TOOLS[tool]["files"])))
    rec[tool]["at"] = int(time.time())
    _save_record(d, rec)
    print("%s done. Undo: python tools/one_shot.py undo %s %s" % (TOOLS[tool]["label"], tool, name)
          if tool in UNDO else "%s done." % TOOLS[tool]["label"])


def undo(tool, name):
    d = clip_dir(name)
    rec = _record(d)
    r = rec.get(tool)
    if tool not in UNDO or not r:
        sys.exit("there's no %s to undo on %s" % (TOOLS.get(tool, {}).get("label", tool), name))
    if _now(d, r["after"]) != r["after"]:
        sys.exit("%s changed after %s ran, so undo would throw that change away: not undone"
                 % (", ".join(r["after"]), TOOLS[tool]["label"]))
    if tool == "music":
        os.remove(os.path.join(d, "audio", "music.wav"))
        for b in glob.glob(os.path.join(d, "audio", "music_before_gen.*")):
            os.replace(b, os.path.join(d, "audio", "music" + os.path.splitext(b)[1]))
    else:
        for f, b in TOOLS[tool]["files"].items():
            os.replace(os.path.join(d, b), os.path.join(d, f))
    del rec[tool]
    _save_record(d, rec)
    print("%s undone on %s." % (TOOLS[tool]["label"], name))


def main():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "status":
        print(json.dumps(status(a[1]), indent=1))
    elif len(a) == 3 and a[0] in ("run", "undo"):
        if not os.path.isdir(clip_dir(a[2])):
            sys.exit("no video called %s in bounce/clips/" % a[2])
        (run if a[0] == "run" else undo)(a[1], a[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
