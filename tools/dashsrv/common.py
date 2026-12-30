"""What every part of the dashboard's server uses (#104): where things are (ROOT, the folders /file/ may serve, the
page's own files), a video's files (`video_names`, `find`, `video_dir`, ...), the ledger, the asset catalogues reloaded
when their sources change, and `_kill_tree`, the one way a job's processes are stopped.

Importing it puts tools/ and then the repo root first on sys.path and loads the tools the dashboard uses, in the order
tools/dashboard.py always did, so the other modules import them by their plain names (`import review as RV`).
"""
import glob
import importlib
import mimetypes
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:                             # (tools/dashboard.py has put it first already)
    sys.path.insert(0, TOOLS)
import asset_previews as AP  # noqa: E402
import review as RV  # noqa: E402
import cleanup as CL  # noqa: E402,F401
import ideas as ID  # noqa: E402,F401
import idea_stills as IS  # noqa: E402
import upload as UP  # noqa: E402,F401
import srt as SRT  # noqa: E402,F401
import scorecard as SC  # noqa: E402,F401
import scriptcheck as SCK  # noqa: E402,F401
import captime as CT  # noqa: E402,F401
import thumbnail as TH  # noqa: E402,F401
import channel as CH  # noqa: E402,F401
import moves as MV  # noqa: E402,F401
import kits as KT  # noqa: E402,F401
import video_admin as VA  # noqa: E402,F401
import one_shot as OS  # noqa: E402,F401
sys.path.insert(0, ROOT)
import settings as ST  # noqa: E402,F401


BASES = [os.path.join(ROOT, "bounce", "clips"), os.path.join(ROOT, "Project")]
FILE_ROOTS = BASES + [AP.CHAR_OUT, AP.OUT, AP.SFX] + AP.MUSIC_DIRS + AP.FACE_DIRS   # the only folders /file/ serves
FILE_ROOTS += [IS.folder()]                          # the ideas' first-frame stills (#42), my-notes/idea_stills/
# + the other drawings of the faces (face sets, a character's own faces/): only those folders, never the rest
FILE_ROOTS += sorted(glob.glob(os.path.join(ROOT, "assets", "generated", "faces_*")) +
                     glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "faces")))
BEAT_THUMBS = os.path.join(AP.OUT, "beats")         # key-frame thumbnails per video (cache, rebuilt on demand)
POSTERS = os.path.join(AP.OUT, "posters")           # one small 9:16 cover picture per video (cache)
LEDGER = os.path.join(ROOT, "my-notes", "video-ledger.md")
PAGE_FILE = os.path.join(TOOLS, "dashboard_page.html")                                      # read on every load
STATIC = {"/studio.css": "text/css", "/stage.css": "text/css",                               # ditto: the files the
          "/set3d.js": "text/javascript", "/themes.css": "text/css",                          # page loads for itself
          "/dashboard.css": "text/css"}
DASH = os.path.join(TOOLS, "dash")                                # the page's ES modules, at /dash/ (ditto)
FONTS = {"/fonts/Fredoka-var.ttf": os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf")}  # the Block Party theme's font
VENDOR = os.path.join(TOOLS, "vendor")                            # three.js (the 3D set viewer), at /vendor/
NAME_RE = re.compile(r"^[A-Za-z0-9_\-]+$")
mimetypes.add_type("audio/wav", ".wav")
mimetypes.add_type("text/plain", ".md")
mimetypes.add_type("application/x-subrip", ".srt")
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("image/webp", ".webp")       # the Assets pictures (older Pythons don't know it)


# ---------------------------------------------------------------- data

_fresh = dict(key=None)
_fresh_lock = threading.Lock()


def refresh_catalogues():
    """Reload the modules that list sets, props, poses and creatures when their source changes, so new assets show
    without restarting the dashboard (setinfo also reads render/setlib/*.json when it loads)."""
    import setinfo
    import propinfo
    import act
    mods = [setinfo, propinfo, act, AP]
    files = [m.__file__ for m in mods] + glob.glob(os.path.join(AP.SETLIB, "*.json"))
    key = tuple(sorted((f, os.path.getmtime(f)) for f in files if os.path.exists(f)))
    with _fresh_lock:
        if _fresh["key"] is None:
            _fresh["key"] = key
        elif _fresh["key"] != key:
            for m in mods:
                importlib.reload(m)
            _fresh["key"] = key
            from dashsrv import assets       # (here, not at the top: assets imports common first)
            assets._usage_cache.clear()
            assets._model_cache.clear()


def video_names():
    names = set()
    for b in BASES:
        if os.path.isdir(b):
            for n in os.listdir(b):
                if NAME_RE.match(n) and os.path.isdir(os.path.join(b, n)) and not n.startswith("zz_cmp_"):
                    names.add(n)                 # (zz_cmp_*: a comparison's throwaway copies, #81)
    return names


def find(name, rel):
    """First existing path for <base>/<name>/<rel> across bounce/clips and Project."""
    for b in BASES:
        p = os.path.join(b, name, rel)
        if os.path.exists(p):
            return p
    return None


def find_all(name, pattern):
    out = {}
    for b in BASES:
        for p in glob.glob(os.path.join(b, name, pattern)):
            out.setdefault(os.path.basename(p), p)
    return [out[k] for k in sorted(out)]


def url_for(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return "/file/" + rel + "?v=%d" % int(os.path.getmtime(path))


def read_ledger():
    rows = {}
    if not os.path.exists(LEDGER):
        return rows
    for line in open(LEDGER, encoding="utf8", errors="replace"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and NAME_RE.match(cells[1]) and cells[1] != "name":
            rows[cells[1]] = dict(date=cells[0], title=cells[2], status=cells[3], output=cells[4])
    return rows


def plan_doc(name):
    """The video's planning doc: scripts/<name>.md (hyphens or underscores), written by the script skill."""
    for n in (name, name.replace("_", "-"), name.replace("-", "_")):
        p = os.path.join(ROOT, "scripts", n + ".md")
        if os.path.exists(p):
            return p
    return None


def read_text(p, limit=200000):
    with open(p, encoding="utf8", errors="replace") as f:
        return f.read(limit)


def tail(p, n=25):
    return "".join(read_text(p, 2000000).splitlines(True)[-n:])


def video_dir(name):
    """The folder that holds the video's working files (bounce/clips first)."""
    for b in BASES:
        if os.path.isdir(os.path.join(b, name)):
            return os.path.join(b, name)
    return None


def review_dir(name):
    """The video's folder, after bringing over approvals/notes left in Project/<name>/ from before `new`."""
    d = video_dir(name)
    proj = os.path.join(BASES[1], name)
    if d and os.path.normcase(d) != os.path.normcase(proj):
        RV.adopt(d, proj)
    return d


def _kill_tree(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":      # Blender runs in child processes: take the whole tree down
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            proc.kill()
