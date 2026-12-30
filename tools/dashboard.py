"""A local web page for reviewing videos: every approval stop in one place.

    python make_video.py dashboard [--port 8765] [--no-open] [--lan]

Opens on "What needs you" (renders, open notes, stops waiting for approval, check results, videos ready to upload,
ideas marked "next"). Shows each video in bounce/clips/<name>/ and Project/<name>/ with its stage, script, voice (play
it here: the assistant can't hear audio), cast sheet, pre-production docs, storyboard sheets, the rendered video, the
render logs, and a button that runs `check` in the background (its output streams in). Titles and status come from
my-notes/video-ledger.md. The side rail has the pages (Home, Videos, Ideas, Assets, Studio, History, Moves, Channel,
Notes, Health, Settings) and a find box (icons only on narrow windows, a bar along the bottom on phones). Its look is a theme from tools/themes.css, picked
on the Settings page (settings.json "theme", default studio_dark) and written into the page before it's sent;
the Videos page shows every video as a cover picture (/poster/<name>) with its stages. The Studio page is a little
pixel-art office (from kimcm86's studio/office.html) whose rooms are the pipeline and whose staff are the cartoon;
it feeds its "!" badges, rooms and lists from /api/videos and /api/home, and clicking a video character (or anything
waiting on you) opens an action card that can approve a stop, run `check`, start a preview or stop a render through
the same endpoints the video page uses. Each set on the Assets page has a 3D button: tools/set3d.js spins around the set
in three.js (tools/vendor/three, served at /vendor/), from a model bounce/tools/set_glb.py exports on demand
(/api/set3d/<set>). Press ? for keyboard shortcuts.

It writes only what its buttons say: review notes/approvals, ideas, scores, upload text, clean-ups, new, duplicated,
renamed and binned videos (tools/video_admin.py; a delete moves the folders to bounce/clips/.bin/), settings.json
fields (Settings page; keys.env is never shown or changed), and renders ("Make a new preview", or "redo" one beat with
story_render.py --segs at the size the other beats were drawn at; one render at a time, with a Stop button).
Listens on 127.0.0.1 only, unless --lan (for trying it on a phone on the same Wi-Fi): then on every interface,
answering requests addressed to a private IP too; there is no login, so only on a trusted network. Standard library only. The page itself is tools/dashboard_page.html (markup + CSS) and its
code is the ES modules in tools/dash/ (served at /dash/; main.js is the entry point, core.js the shared helpers, one
module per page, studio.js the Studio page with tools/studio.css and studio_look.js its floors, doors and lighting,
stage.js the stage editor). No build step: these,
the CSS files and themes.css are read on every load, so a change shows after a browser refresh (no restart).
"""
import glob
import hashlib
import importlib
import io
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_previews as AP  # noqa: E402
import review as RV  # noqa: E402
import cleanup as CL  # noqa: E402
import ideas as ID  # noqa: E402
import idea_stills as IS  # noqa: E402
import upload as UP  # noqa: E402
import srt as SRT  # noqa: E402
import scorecard as SC  # noqa: E402
import scriptcheck as SCK  # noqa: E402
import captime as CT  # noqa: E402
import thumbnail as TH  # noqa: E402
import channel as CH  # noqa: E402
import moves as MV  # noqa: E402
import kits as KT  # noqa: E402
import video_admin as VA  # noqa: E402
import one_shot as OS  # noqa: E402
sys.path.insert(0, ROOT)
import settings as ST  # noqa: E402

BASES = [os.path.join(ROOT, "bounce", "clips"), os.path.join(ROOT, "Project")]
FILE_ROOTS = BASES + [AP.CHAR_OUT, AP.OUT, AP.SFX] + AP.MUSIC_DIRS + AP.FACE_DIRS   # the only folders /file/ serves
FILE_ROOTS += [IS.folder()]                          # the ideas' first-frame stills (#42), my-notes/idea_stills/
# + the other drawings of the faces (face sets, a character's own faces/): only those folders, never the rest
FILE_ROOTS += sorted(glob.glob(os.path.join(ROOT, "assets", "generated", "faces_*")) +
                     glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "faces")))
BEAT_THUMBS = os.path.join(AP.OUT, "beats")         # key-frame thumbnails per video (cache, rebuilt on demand)
POSTERS = os.path.join(AP.OUT, "posters")           # one small 9:16 cover picture per video (cache)
_poster_lock = threading.Lock()
_beat_cache = {}
PREVIEW_LOG = os.path.join(AP.OUT, "log.txt")
_job = dict(proc=None)
LEDGER = os.path.join(ROOT, "my-notes", "video-ledger.md")
PAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_page.html")   # read on every load
STATIC = {"/studio.css": "text/css", "/stage.css": "text/css",                               # ditto: the files the
          "/set3d.js": "text/javascript", "/themes.css": "text/css"}                          # page loads for itself
DASH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dash")       # the page's ES modules, at /dash/ (ditto)
FONTS = {"/fonts/Fredoka-var.ttf": os.path.join(ROOT, "assets", "fonts", "Fredoka-var.ttf")}  # the Block Party theme's font
VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")   # three.js (the 3D set viewer), at /vendor/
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
            _usage_cache.clear()
            _model_cache.clear()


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


def last_changed(name):
    t = 0
    for b in BASES:
        d = os.path.join(b, name)
        for sub in ("", "audio"):
            dd = os.path.join(d, sub)
            if os.path.isdir(dd):
                for e in os.scandir(dd):
                    if e.is_file():
                        t = max(t, e.stat().st_mtime)
    return t


def staged(name):
    p = find(name, "plan.json")
    if not p:
        return False
    try:
        beats = json.load(open(p, encoding="utf8")).get("beats", [])
    except Exception:
        return False
    return any(b.get("set", "baseplate") != "baseplate" or b.get("do") for b in beats)


_SIZE_CACHE = {}


def video_size(p):
    """(width, height) of a video via ffprobe, cached by mtime; None if ffprobe is missing or fails."""
    key = (p, os.path.getmtime(p))
    if key not in _SIZE_CACHE:
        size = None
        exe = shutil.which("ffprobe")
        if exe:
            try:
                r = subprocess.run([exe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height", "-of", "csv=p=0", p],
                                   capture_output=True, text=True, timeout=20)
                w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
                size = (w, h)
            except Exception:
                pass
        _SIZE_CACHE[key] = size
    return _SIZE_CACHE[key]


def out_kind(name):
    """Whether out.mp4 came from `final` (1080 wide), `preview` (540 wide) or `draft` (180 wide); falls back to the
    newest log."""
    out = find(name, "out.mp4")
    size = video_size(out) if out else None
    if size:
        return "final" if size[0] >= 1080 else "preview" if size[0] >= 540 else "draft"
    fl, pl = find(name, "final_log.txt"), find(name, "preview_log.txt")
    if fl and (not pl or os.path.getmtime(fl) >= os.path.getmtime(pl)):
        return "final"
    if pl:
        return "preview"
    return "video"


def plan_doc(name):
    """The video's planning doc: scripts/<name>.md (hyphens or underscores), written by the script skill."""
    for n in (name, name.replace("_", "-"), name.replace("-", "_")):
        p = os.path.join(ROOT, "scripts", n + ".md")
        if os.path.exists(p):
            return p
    return None


def stages(name):
    out = find(name, "out.mp4")
    is_staged = staged(name)
    return [
        dict(key="preprod", label="Pre-production", done=bool(find_all(name, "preprod/*.md") or plan_doc(name))),
        dict(key="script", label="Script", done=bool(find(name, "script.txt"))),
        dict(key="voice", label="Voice", done=bool(find(name, "audio/vo.wav") and find(name, "timings.json"))),
        dict(key="cast", label="Cast sheet", done=bool(find(name, "cast_sheet.jpg"))),
        dict(key="sets", label="Sets", done=bool(find(name, "sets_sheet.jpg")) or is_staged),   # older videos: no sheet
        dict(key="plan", label="Staging", done=is_staged),
        dict(key="board", label="Storyboard", done=bool(find_all(name, "sheet_*.jpg"))),
        dict(key="final", label="Final", done=bool(out) and out_kind(name) == "final"),
    ]


def poster_source(name):
    """What the video's cover picture is made from: its YouTube thumbnail, else a frame of the video, else the
    first storyboard sheet or the cast sheet. (path, kind) or (None, None)."""
    for rel, kind in (("thumbnail.jpg", "image"), ("clean.mp4", "video"), ("out.mp4", "video"),
                      ("sheet_01.jpg", "sheet"), ("cast_sheet.jpg", "sheet")):
        p = find(name, rel)
        if p:
            return p, kind
    return None, None


def poster_url(name):
    src, _kind = poster_source(name)
    return "/poster/%s?v=%d" % (name, int(os.path.getmtime(src))) if src else None


def poster(name):
    """A 360x640 JPEG cover for the video's cards (cached in bounce/out/previews/posters/, remade when its source
    changes): the thumbnail shrunk, or the frame 30% into the video. A sheet is served as it is."""
    src, kind = poster_source(name)
    if not src or kind == "sheet":
        return src
    dst = os.path.join(POSTERS, name + ".jpg")
    with _poster_lock:
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            return dst
        os.makedirs(POSTERS, exist_ok=True)
        tmp = os.path.join(POSTERS, name + ".tmp.jpg")
        try:
            if kind == "image":
                from PIL import Image
                im = Image.open(src).convert("RGB")
                im.thumbnail((360, 640))
                im.save(tmp, quality=85)
            else:
                t = 2.0
                tp = find(name, "timings.json")
                if tp:
                    try:
                        t = 0.3 * float(json.load(open(tp, encoding="utf8")).get("duration") or 0) or t
                    except (ValueError, OSError):
                        pass
                exe = shutil.which("ffmpeg")
                if not exe:
                    return find(name, "sheet_01.jpg") or find(name, "cast_sheet.jpg")
                subprocess.run([exe, "-v", "error", "-y", "-ss", "%.2f" % t, "-i", src, "-frames:v", "1",
                                "-vf", "scale=360:-2", tmp], capture_output=True, timeout=60, check=True)
            os.replace(tmp, dst)
        except Exception:                    # noqa: BLE001  (no cover is better than a broken page)
            return find(name, "sheet_01.jpg") or find(name, "cast_sheet.jpg")
    return dst


def summary(name, ledger):
    st = stages(name)
    done = [s for s in st if s["done"]]
    row = ledger.get(name, {})
    notes = sum(1 for x in RV.load(video_dir(name)).get("notes", []) if x.get("status", "open") == "open")
    return dict(name=name, title=row.get("title", ""), status=row.get("status", ""), date=row.get("date", ""),
                stage=done[-1]["label"] if done else "Empty", stages=st, open_notes=notes,
                uploaded="uploaded" in row.get("status", "").lower(),
                rendering=_render_active(video_dir(name)) is not None,
                thumb=poster_url(name), changed=last_changed(name))


def read_text(p, limit=200000):
    with open(p, encoding="utf8", errors="replace") as f:
        return f.read(limit)


def tail(p, n=25):
    return "".join(read_text(p, 2000000).splitlines(True)[-n:])


def guessed_words(name):
    """Caption words the voice aligner couldn't find, so fill() placed them over the speech (timings.json "guessed",
    written by bounce/tools/vo_prep.py): [{"i", "word", "at", "run"}], run = how many guessed words in a row it is part
    of. Single misses sit well between aligned neighbours; runs of GUESS_RUN+ (a lost tail) are worth a look.
    Empty for voices made before that field existed (2026-12-22)."""
    tp = find(name, "timings.json")
    if not tp:
        return []
    try:
        t = json.load(open(tp, encoding="utf8"))
        words, times = t.get("words") or [], t.get("times") or []
        idx = sorted(i for i in set(t.get("guessed") or []) if 0 <= i < len(words))
    except Exception:                        # noqa: BLE001  (a broken timings.json shows elsewhere)
        return []
    out, k = [], 0
    while k < len(idx):
        j = k
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        for i in idx[k:j + 1]:
            out.append(dict(i=i, word=words[i], at=round(times[i][0], 2) if i < len(times) else None, run=j - k + 1))
        k = j + 1
    return out


GUESS_RUN = 3


def detail(name, ledger):
    d = summary(name, ledger)
    s = find(name, "script.txt")
    d["script"] = read_text(s) if s else None
    d["script_mtime"] = os.path.getmtime(s) if s else None   # the editor's "changed since you loaded it" check
    tp = find(name, "timings.json")
    if tp:
        try:
            t = json.load(open(tp, encoding="utf8"))
            words = len(t.get("words", []))
            dur = float(t.get("duration") or (t["times"][-1][1] if t.get("times") else 0))
            d["timing"] = dict(words=words, seconds=round(dur, 1), wpm=round(words / dur * 60) if dur else None,
                               guessed=guessed_words(name))
        except Exception as e:
            d["timing"] = dict(error=str(e))
    d["audio"] = [dict(label=lbl, url=url_for(p)) for lbl, rel in
                  (("Narration (vo.wav)", "audio/vo.wav"), ("Your recording (vo_raw)", "audio/vo_raw.mp3"),
                   ("Full mix", "audio/final_audio.wav"))
                  for p in [find(name, rel)] if p]
    cs = find(name, "cast_sheet.jpg")
    d["cast_sheet"] = url_for(cs) if cs else None
    ss = find(name, "sets_sheet.jpg")
    d["sets_sheet"] = url_for(ss) if ss else None
    d["preprod"] = [dict(name=os.path.basename(p), text=read_text(p)) for p in find_all(name, "preprod/*.md")]
    d["sheets"] = [url_for(p) for p in find_all(name, "sheet_*.jpg")]
    st = find(name, "stills.jpg")                       # Quick stills (tools/one_shot.py), shown in the Tools box
    d["stills"] = url_for(st) if st else None
    out = find(name, "out.mp4")
    d["video"] = dict(url=url_for(out), kind=out_kind(name), mb=round(os.path.getsize(out) / 1e6, 1)) if out else None
    d["logs"] = [dict(name=n, text=tail(p)) for n in ("preview_log.txt", "final_log.txt", "draft_log.txt",
                                                      "post_log.txt", "voice_log.txt", "dub_log.txt", "tools_log.txt")
                 for p in [find(name, n)] if p]
    d["folders"] = [os.path.relpath(os.path.join(b, name), ROOT) for b in BASES if os.path.isdir(os.path.join(b, name))]
    vd = video_dir(name)
    doc = plan_doc(name)
    d["plan_doc"] = dict(path=os.path.relpath(doc, ROOT), text=read_text(doc)) if doc else None
    d["scorecard"] = SC.load(doc) if doc else None
    up = UP.load(vd, name, ledger.get(name), ST.load().get("upload"))     # settings' defaults fill the gaps
    row = ledger.get(name)
    kind, sdate, snote = UP.status_parts(row["status"]) if row else ("", None, "")
    up["ledger"] = dict(in_ledger=bool(row), status=row["status"] if row else "", kind=kind, date=sdate, note=snote)
    up["thumbnail"] = url_for(up["thumbnail"]) if up["thumbnail"] else None
    try:                                            # the captions file for YouTube Studio > Subtitles (tools/srt.py)
        sp = SRT.fresh(vd)
        up["srt"] = url_for(sp) if sp else None
    except (OSError, ValueError, KeyError, IndexError):
        up["srt"] = None
    up["thumb_text"] = TH.default_text(vd, name)
    up.setdefault("thumb_pos", "auto")
    up.setdefault("thumb_accent", "yellow")
    up["thumb_zoom"] = str(up.get("thumb_zoom", "auto"))
    up["thumb_zooms"] = ["auto", "1.0", "1.3", "1.6"] + ([up["thumb_zoom"]] if up["thumb_zoom"] not in
                                                          ("auto", "1.0", "1.3", "1.6") else [])
    up["thumb_accents"] = list(TH.ACCENTS)
    pfs = CH.platforms(ST.load())                   # where you post, and where this video went
    up["platforms"], up["posted"] = pfs, CH.platforms_of(CH.load()["videos"].get(name), pfs)
    up["labels"] = CH.LABEL
    d["upload"] = up
    prev = os.path.join(vd, "out_prev.mp4")
    d["video_prev"] = dict(url=url_for(prev), when=int(os.path.getmtime(prev))) if os.path.exists(prev) else None
    d["review"] = RV.load(review_dir(name))
    d["review_stages"] = RV.STAGES
    d["level"] = RV.level(d["review"])                 # the level it's made at, and its stops (#41)
    d["level_words"] = ST.LEVEL_WORDS[d["level"]]
    d["stops"] = video_stops(name, d["review"], {s["key"]: s["done"] for s in d["stages"]} if d.get("stages") else None)
    d["beats"] = beats_detail(name)
    d["redo"] = redo_info(name) if d["beats"].get("beats") else dict(ok=False, quality=None, reason="")
    d["can_preview"] = bool(find(name, "story.py") and find(name, "timings.json") and find(name, "audio/vo.wav"))
    d["pacing"] = pacing_info(name)
    d["scriptcheck"] = dict(can=bool(s or doc), last=tool_result(name, "scriptcheck"))
    d["verify"] = dict(can=bool(out), last=tool_result(name, "verify"))
    d["build"] = build_steps_info(name)
    d["vsettings"] = video_settings(name)
    d["music_sections"] = music_sections(name, d.get("beats"))      # #99: what music plays from when
    d["dub"] = dub_info(name)
    d["compare"] = compare_info(name)
    return d


# ---------------------------------------------------------------- Compare two looks (#81, bounce/tools/compare_looks.py)
COMPARE_PRESETS = [("As it is", {}), ("Measured camera", {"camera": "measured"}), ("Classic camera", {"camera": "classic"}),
                   ("Smooth animation", {"anim_style": "smooth"}), ("Big walks", {"walk_style": "big"})]


def _compare_mod():
    sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
    import compare_looks
    return compare_looks


def compare_info(name):
    """The Compare box: whether it can run (a plan, a voice, word timings), the picks for each side (the presets and
    a grade each), how many beats, and the comparisons made so far, newest first."""
    d = video_dir(name)
    can = bool(d) and all(os.path.exists(os.path.join(d, f)) for f in ("plan.json", "timings.json",
                                                                       os.path.join("audio", "vo.wav")))
    presets = [dict(label=l, over=o) for l, o in COMPARE_PRESETS]
    try:
        sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
        import grade
        presets += [dict(label="Grade: " + g, over={"grade": g}) for g in list(grade.PRESETS) + ["none"]]
    except Exception:                                # noqa: BLE001  (the box still works without the grades)
        pass
    made = []
    for j in sorted(glob.glob(os.path.join(d, "compare", "*.json")) if d else [], key=os.path.getmtime, reverse=True):
        try:
            r = json.load(open(j, encoding="utf8"))
        except (OSError, ValueError):
            continue
        mp4, still = os.path.join(d, "compare", r.get("mp4", "")), os.path.join(d, "compare", r.get("still", ""))
        if not os.path.isfile(mp4):
            continue
        made.append(dict(r, id=os.path.splitext(os.path.basename(j))[0], url=url_for(mp4),
                         still_url=url_for(still) if os.path.isfile(still) else None))
    cm = _compare_mod()
    return dict(can=can, presets=presets, made=made, max_beats=cm.MAX_BEATS,
                numbers=[dict(key=k, label=lbl, fmt=f) for k, lbl, f in cm.NUMBERS])


def screening(limit=6):
    """The Studio's Screening room (#92): the comparisons of every video, newest first (the first one plays on the two
    screens), the comparison being rendered now, and with none made, the newest video's poster for the screens."""
    made = []
    for name in video_names():
        d = video_dir(name)
        for j in glob.glob(os.path.join(d, "compare", "*.json")) if d else []:
            try:
                r = json.load(open(j, encoding="utf8"))
            except (OSError, ValueError):
                continue
            still = os.path.join(d, "compare", r.get("still", ""))
            if not os.path.isfile(os.path.join(d, "compare", r.get("mp4", ""))):
                continue
            cid = os.path.splitext(os.path.basename(j))[0]
            made.append(dict(name=name, id=cid, beats=r.get("beats") or [], seconds=r.get("seconds"),
                             made=r.get("made"), res=r.get("res"), at=int(os.path.getmtime(j)),
                             a=(r.get("a") or {}).get("label", "A"), b=(r.get("b") or {}).get("label", "B"),
                             url=url_for(os.path.join(d, "compare", r["mp4"])),
                             still_url=url_for(still) if os.path.isfile(still) else None))
    made.sort(key=lambda m: m["at"], reverse=True)
    job = _render["job"]
    running = dict(name=job["name"], label=job["label"]) if job and job["kind"] == "compare" and "ended" not in job \
        else None
    poster = None
    if not made:                                      # the latest preview's poster (else the newest video's)
        def out_m(n):
            p = os.path.join(video_dir(n) or "", "out.mp4")
            return os.path.getmtime(p) if os.path.isfile(p) else 0
        names = sorted(video_names(), key=lambda n: (out_m(n), last_changed(n) or 0), reverse=True)
        for n in names:
            poster = poster_url(n)
            if poster:
                poster = dict(name=n, url=poster)
                break
    return dict(made=made[:limit], total=len(made), running=running, poster=poster)


PLAN_MONTHS = 3                                   # the Planning office's board: this month and the next two


def planning(today=None):
    """The Studio's Planning office (#91): what's coming in this month and the next two, by date. Uploads
    scheduled in the ledger ("scheduled for <date>" from today on: once the date comes the streak counts it as out),
    ideas saved for a date (#80, ideas.when(): "due" from their lead time, the red pins) and planned breaks (the
    Golden Lantern break weeks in progress.json, by their Monday). The week's challenge comes from
    /api/progress-summary on the page."""
    import datetime as dt
    import progress as PG
    today = today or dt.date.today()
    start = today.replace(day=1)
    y, m = start.year, start.month + PLAN_MONTHS
    end = dt.date(y + (m - 1) // 12, (m - 1) % 12 + 1, 1)        # the first day after the board
    items = []
    for r in PG.ledger():
        s = re.search(r"scheduled for (\d{4}-\d\d-\d\d)", r["status"].lower())
        d = PG._date(s.group(1)) if s else None
        if d and today <= d < end:
            items.append(dict(kind="upload", date=d.isoformat(), name=r["name"], title=r["title"]))
    for i in ID.load():
        if i.get("status") in ("used", "dropped"):
            continue
        w = ID.when(i, today)
        if w and w["state"] != "past" and w["date"] < end.isoformat():
            items.append(dict(kind="idea", date=w["date"], id=i.get("id"), title=i.get("title", ""),
                              label=w["label"], when=ID.when_text(w), due=w["state"] == "due", lead=w["lead"],
                              status=i.get("status")))
    for wk in PG.state()["breaks"]:
        try:
            yy, ww = wk.split("-W")
            mon = dt.date.fromisocalendar(int(yy), int(ww), 1)
        except ValueError:
            continue
        if mon + dt.timedelta(days=6) >= today and mon < end:
            items.append(dict(kind="break", date=max(mon, start).isoformat(), week=wk, monday=mon.isoformat()))
    items.sort(key=lambda x: (x["date"], x["kind"]))
    return dict(today=today.isoformat(), start=start.isoformat(), end=end.isoformat(), months=PLAN_MONTHS,
                items=items)


def delete_compare(name, cid):
    """Delete one comparison (its .mp4, .json and .png)."""
    d = video_dir(name)
    if not d or not re.match(r"^[A-Za-z0-9_\-]+$", str(cid or "")):
        raise ValueError("no such comparison")
    files = [os.path.join(d, "compare", cid + ext) for ext in (".json", ".mp4", ".png")]
    if not os.path.isfile(files[0]):
        raise ValueError("no such comparison")
    for f in files:
        if os.path.isfile(f):
            os.remove(f)
    return compare_info(name)


def pacing_info(name):
    """The pacing report (tools/pacing.py) for the video page: its sheet, flags and summary, whether it can be made
    (a clip in bounce/clips with plan.json + timings.json) and whether it is older than the plan or the render."""
    clip = os.path.join(BASES[0], name)                   # bounce/clips: what make_video.py pacing reads
    can = os.path.exists(os.path.join(clip, "plan.json")) and os.path.exists(os.path.join(clip, "timings.json"))
    jp, sp = os.path.join(clip, "pacing.json"), os.path.join(clip, "pacing.jpg")
    out = dict(can=can, sheet=url_for(sp) if os.path.exists(sp) else None, made=None)
    if os.path.exists(jp):
        try:
            r = json.load(open(jp, encoding="utf8"))
        except (OSError, ValueError):
            return out
        t = os.path.getmtime(jp)
        out.update(made=int(t), flags=r.get("flags", []), changed_after_render=r.get("changed_after_render", []),
                   rendered=r.get("rendered"), stats=r.get("shot_stats", {}), first_cut=(r.get("hook") or {}).get(
                       "first_cut"), seconds=r.get("seconds"),
                   old=any(os.path.exists(os.path.join(clip, f)) and os.path.getmtime(os.path.join(clip, f)) > t + 1
                           for f in ("plan.json", "timings.json", "out.mp4")))
        out["stats"].pop("longest", None)
    return out


# ---------------------------------------------------------------- Script check and Verify buttons (#33)
# Both take about a second (no Blender), so the POST waits for them like pacing does. They run through make_video.py,
# so each run still goes in the video's work log, and the output is kept as <video>/<kind>_log.txt for the next visit.
# Neither approves anything: they only report.

TOOL_RUNS = ("scriptcheck", "verify")


def _tool_sources(name, kind):
    """The files a result is about: newer than the log = the result may be out of date."""
    if kind == "verify":
        return [p for p in [find(name, "out.mp4")] if p]
    return [p for p in [find(name, "script.txt"), plan_doc(name)] if p]


def parse_tool(kind, text):
    """scriptcheck -> lines [{level PASS|WARN|FAIL|LOOK, what, detail}]; verify -> problems, warnings, info."""
    if kind == "scriptcheck":
        lines = [dict(level=m.group(1), what=m.group(2), detail=m.group(3))
                 for m in re.finditer(r"^  (PASS|WARN|FAIL|LOOK)\s+([^:\n]+): (.*)$", text, re.M)]
        head = re.search(r"^script check: (.*)$", text, re.M)
        return dict(lines=lines, head=head.group(1).strip() if head else "",
                    fails=sum(x["level"] == "FAIL" for x in lines), warns=sum(x["level"] == "WARN" for x in lines),
                    looks=sum(x["level"] == "LOOK" for x in lines))
    info = re.search(r"^verify \S+: (.*)$", text, re.M)
    total = re.search(r"^(\d+) problem\(s\)", text, re.M)
    return dict(problems=re.findall(r"^    - (.*)$", text, re.M), warnings=re.findall(r"^    \(warning\) (.*)$", text, re.M),
                info=info.group(1).strip() if info else "", total=int(total.group(1)) if total else None)


def tool_result(name, kind):
    """The last saved run of `kind` for a video, parsed, or None."""
    p = os.path.join(video_dir(name), kind + "_log.txt")
    if not os.path.exists(p):
        return None
    text, when = read_text(p, 200000), os.path.getmtime(p)
    r = parse_tool(kind, text)
    r.update(output=text, when=int(when), stale=any(os.path.getmtime(s) > when + 1 for s in _tool_sources(name, kind)))
    if kind == "verify":
        r["preview"] = text.startswith("(preview)")
    return r


def run_tool(name, kind):
    """`make_video.py scriptcheck|verify <name>`; verify adds --preview when out.mp4 is preview size. Saves the output
    and returns tool_result (plus error when the tool itself failed, not when it found problems)."""
    if kind not in TOOL_RUNS:
        raise ValueError("unknown tool %r" % (kind,))
    if kind == "verify" and not find(name, "out.mp4"):
        raise ValueError("there's no out.mp4 to verify yet: make a preview or the final first")
    preview = kind == "verify" and out_kind(name) == "preview"
    p = subprocess.run([sys.executable, os.path.join(ROOT, "make_video.py"), kind, name] + (["--preview"] if preview else []),
                       cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=300,
                       env=dict(os.environ, PYTHONIOENCODING="utf8"))
    text = ("(preview)\n" if preview else "") + p.stdout.strip() + "\n"
    if p.returncode not in (0, 1) or not p.stdout.strip():         # 1 = it found something; anything else = it broke
        return dict(error=(p.stdout + p.stderr).strip()[-2000:] or "%s failed" % kind)
    log = os.path.join(video_dir(name), kind + "_log.txt")
    with open(log + ".tmp", "w", encoding="utf8") as f:
        f.write(text)
    os.replace(log + ".tmp", log)
    return tool_result(name, kind)


def run_pacing(name):
    """`make_video.py pacing <name>` (a few seconds: no Blender) -> pacing_info, plus the output if it failed."""
    p = subprocess.run([sys.executable, os.path.join(ROOT, "make_video.py"), "pacing", name], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf8", errors="replace", timeout=300,
                       env=dict(os.environ, PYTHONIOENCODING="utf8"))
    r = pacing_info(name)
    if p.returncode:
        r["error"] = (p.stdout + p.stderr).strip()[-2000:] or "pacing failed"
    return r


def run_fewercuts(name, apply=False, two=False):
    """`make_video.py fewercuts <name> --json` (#79; up to a minute: it rebuilds each beat it tries, no Blender) ->
    its report (what it merges, the cuts a minute before and after), or error. apply writes plan.json (the old one
    kept as plan.prev.json)."""
    cmd = [sys.executable, os.path.join(ROOT, "make_video.py"), "fewercuts", name, "--json"]
    cmd += (["--apply"] if apply else []) + (["--two-shots"] if two else [])
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=900,
                       env=dict(os.environ, PYTHONIOENCODING="utf8"))
    last = (p.stdout.strip().splitlines() or [""])[-1]
    try:
        r = json.loads(last)
    except ValueError:
        return dict(error=(p.stdout + p.stderr).strip()[-2000:] or "fewercuts failed")
    if p.returncode:
        r["error"] = p.stderr.strip()[-2000:] or "fewercuts failed"
    return r


_usage_cache = {}


def usage_index():
    """Which videos use each asset, from every plan.json (+ sfx.json for sounds). Cached until a plan changes.
    {kind: {name: [video, ...]}}; creatures are keyed by full spec and by base style."""
    files = sorted(glob.glob(os.path.join(BASES[0], "*", "plan.json")) + glob.glob(os.path.join(BASES[1], "*", "plan.json")))
    key = tuple((f, os.path.getmtime(f)) for f in files)
    if _usage_cache.get("key") == key:
        return _usage_cache["idx"]
    idx = {k: {} for k in ("sets", "characters", "props", "creatures", "poses", "faces", "sounds", "models",
                           "set_looks")}
    import setlooks

    def add(kind, name, video):
        if name and isinstance(name, str):
            lst = idx[kind].setdefault(name, [])
            if video not in lst:
                lst.append(video)
    for f in files:
        video = os.path.basename(os.path.dirname(f))
        try:
            plan = json.load(open(f, encoding="utf8"))
        except Exception:
            continue
        for avatar in (plan.get("cast") or {}).values():
            add("characters", avatar, video)
        for b in plan.get("beats", []):
            add("sets", b.get("set"), video)
            if b.get("set") and isinstance(b.get("set"), str):     # "set@look slug" ("@" = the set's own look)
                try:
                    add("set_looks", "%s@%s" % (b["set"], setlooks.slug(b["set"], b.get("look"))), video)
                except Exception:                                  # noqa: BLE001  (an odd look mustn't break Assets)
                    pass
            for p in b.get("props", []) or []:
                if isinstance(p, dict):
                    add("props", p.get("prop"), video)
                    if p.get("id"):
                        add("models", str(p["id"]), video)
            for tk in b.get("turkeys", []) or []:
                if isinstance(tk, dict):                 # no "style" = the plain turkey
                    add("creatures", tk.get("style") or "turkey", video)
                    add("creatures", str(tk.get("style") or "turkey").split(":")[0], video)
            for x in b.get("do", []) or []:
                if not isinstance(x, dict):
                    continue
                if x.get("do") == "pose":
                    add("poses", x.get("pose"), video)
                add("faces", x.get("face"), video)
                for k in ("item", "prop"):
                    add("props", x.get(k), video)
        sp = os.path.join(os.path.dirname(f), "sfx.json")
        if os.path.exists(sp):
            try:
                for ev in json.load(open(sp, encoding="utf8")):
                    if isinstance(ev, list) and len(ev) > 1:
                        add("sounds", ev[1], video)
            except Exception:
                pass
    _usage_cache.update(key=key, idx=idx)
    return idx


_model_cache = {}


def model_sets():
    """{model id: [set names]} from the set code: raw ids, name maps (M = {...}, M.update(...)), constants
    (BUSH = "..."), resolved per top-level function and attributed to the set it builds."""
    import setinfo
    files = [os.path.join(ROOT, "bounce", "render", f) for f in ("sets.py", "sets_school.py")]
    files += glob.glob(os.path.join(AP.SETLIB, "*.py"))
    key = tuple((f, os.path.getmtime(f)) for f in files)
    if _model_cache.get("key") == key:
        return _model_cache["idx"]
    ids = set(AP.model_ids())
    names = {}                                            # constant / map key -> [ids]
    for f in files:
        s = open(f, encoding="utf8").read()
        for m in re.finditer(r'\b([A-Za-z_]\w*)\s*=\s*\(?\s*"(\d{6,})"', s):          # BUSH = "123", key="123"
            names.setdefault(m.group(1), []).append(m.group(2))
        for m in re.finditer(r'\b([A-Za-z_]\w*)\s*=\s*\(((?:\s*"\d{6,}"\s*,?)+)\)', s):  # houses=("1", "2")
            names.setdefault(m.group(1), []).extend(re.findall(r'"(\d{6,})"', m.group(2)))
    sets = set(setinfo.SETS)
    idx = {}
    for f in files:
        s = open(f, encoding="utf8").read()
        base = os.path.splitext(os.path.basename(f))[0]
        blocks = re.split(r"^def ", s, flags=re.M)
        for blk in blocks[1:]:
            fn = blk.split("(", 1)[0].strip()
            owner = base if base in sets else fn.strip("_")
            owner = owner[:-4] if owner.endswith("_set") else owner
            if owner not in sets:
                continue
            found = set(re.findall(r'"(\d{6,})"', blk))
            for m in re.finditer(r'place\(\s*"([A-Za-z_]\w*)"', blk):
                found.update(names.get(m.group(1), []))
            for tok in set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", blk)):
                found.update(names.get(tok, []))
            for mid in found & ids:
                idx.setdefault(mid, [])
                if owner not in idx[mid]:
                    idx[mid].append(owner)
    _model_cache.update(key=key, idx=idx)
    return idx


def pitch_requests(ideas):
    """The Pitch me ideas requests the Ideas page shows (#42): waiting and done ones, newest first, with what each asks
    for in words and the ideas saved for it."""
    names = {i["id"]: i["title"] for i in ideas}
    return [dict(r, text=ID.request_text(r, ideas),
                 made=[dict(id=n, title=names[n]) for n in r.get("ideas", []) if n in names])
            for r in sorted(ID.load_requests(), key=lambda x: -x["id"]) if r.get("status") in ("waiting", "done")]


def idea_pic(idea):
    """The Ideas card's first-frame still (#42, tools/idea_stills.py info()): state, url (when drawn), missing, error."""
    s = IS.info(idea)
    return dict(state=s["state"], url=url_for(s["file"]) if s.get("file") else "", missing=s.get("missing") or [],
                error=s.get("error", ""))


# The idea stills job (#42): `make_video.py ideas still <id> | --all` in its own slot, run like a render (_run_render:
# a log, Stop ends the whole Blender tree). One Blender job at a time: it waits for a render or Assets pictures.
STILLS_LOG = os.path.join(ROOT, "bounce", "out", "idea_stills_log.txt")
_stills = dict(job=None)


def stills_status():
    job = _stills["job"]
    if not job:
        return dict(job=None, todo=len(IS.todo()))
    running = "ended" not in job
    return dict(job=dict(kind=job["kind"], label=job["label"], ids=job["ids"], running=running,
                         stopped=bool(job.get("stopped")), rc=job.get("rc"),
                         seconds=int((time.time() if running else job["ended"]) - job["started"]),
                         log=tail(job["log"], 30) if os.path.exists(job["log"]) else ""), todo=len(IS.todo()))


def start_stills(iid=None):
    """Draw one idea's still (iid) or every one missing (None): ValueError in plain words when it can't start."""
    job = _stills["job"]
    if job and "ended" not in job:
        raise ValueError("Stills are already being drawn; wait for them or press Stop.")
    if _render["job"] and "ended" not in _render["job"]:
        raise ValueError("A render is running (%s); draw the stills when it's done." % _render["job"]["name"])
    if previews_status()["running"]:
        raise ValueError("Assets pictures are being drawn; try again when that's done.")
    if iid is None:
        ids = IS.todo()
        if not ids:
            raise ValueError("Every idea with a still plan already has an up-to-date still.")
        arg, label = ["--all"], "Stills for %d idea%s" % (len(ids), "" if len(ids) == 1 else "s")
    else:
        if not any(i["id"] == iid for i in ID.load()):
            raise ValueError("no idea #%s" % iid)
        if IS.info(next(i for i in ID.load() if i["id"] == iid))["state"] in ("none", "bad"):
            raise ValueError("Idea #%d has no still plan yet: ask the assistant for its first-frame still." % iid)
        ids, arg, label = [iid], [str(iid), "--force"], "Still for idea #%d" % iid
    os.makedirs(os.path.dirname(STILLS_LOG), exist_ok=True)
    with open(STILLS_LOG, "w", encoding="utf8") as f:
        f.write("%s (preview quality, one frame each)\n" % label)
    job = dict(name="", kind="idea_stills", ids=ids, label=label, started=time.time(), log=STILLS_LOG)
    _stills["job"] = job
    steps = [[sys.executable, "-u", os.path.join(ROOT, "make_video.py"), "ideas", "still"] + arg]
    threading.Thread(target=_run_render, args=(job, steps), daemon=True).start()
    return stills_status()


def stop_stills():
    job = _stills["job"]
    if job and "ended" not in job:
        job["stopped"] = True
        if job.get("proc"):
            _kill_tree(job["proc"])
    return stills_status()


def make_from_idea(body):
    """"Make this" (#42): the video from the idea (video_admin.make_from_idea), never over an existing one."""
    iid, name = body.get("id"), body.get("name")
    with _admin_lock, ID._lock:
        return VA.make_from_idea(ROOT, iid, str(name) if isinstance(name, str) else None)


def ideas_payload():
    ideas, rows = ID.load(), ID.ledger_rows()
    cards = {}
    for i in ideas:
        i["pic"] = idea_pic(i)                                          # the first-frame still (#42)
        i["similar"] = ID.similar(i, ideas, rows)
        i["card"] = cards[i["id"]] = ID.card(i, sim=i["similar"])      # the pitch card (#42)
        w = ID.when(i)                                                  # saved for a date (#80)
        i["when"] = dict(w, text=ID.when_text(w)) if w else None
    card_def = dict(max=ID.IDEA_MAX, gates=[dict(key=k, q=q, how=h) for k, q, h in ID.IDEA_GATES],
                    questions=[dict(n=n, q=q, opts=list(o)) for n, (q, o) in enumerate(ID.IDEA_QUESTIONS, 1)])
    return dict(ideas=sorted(ideas, key=lambda i: -i["id"]), statuses=ID.STATUSES, card=card_def,
                fields=[dict(key=k, label=l, hint=h) for k, l, h in ID.PITCH_FIELDS],
                requests=pitch_requests(ideas), req_min=ID.REQ_MIN, req_max=ID.REQ_MAX, lead_days=ID.LEAD_DAYS,
                seasons=[dict(key=k, label=v[0]) for k, v in ID.SEASONS.items()],
                garden=ID.garden(ideas, cards=cards), sparks=sparks_payload(ideas), spark_max=ID.SPARK_MAX)


def sparks_payload(ideas):
    """The Sparks inbox (#102), newest first: each with its state (open / grown / dropped) and the pitch requests
    it seeded, and the titles of the ideas it grew into or goes with (None once deleted)."""
    names, reqs = {i["id"]: i["title"] for i in ideas}, ID.load_requests()
    return [dict(s, state=ID.spark_state(s), requests=[r["id"] for r in reqs if r.get("spark") == s["id"]],
                 titles={str(n): names.get(n) for n in [s.get("grown")] + s.get("links", []) if n is not None})
            for s in sorted(ID.load_sparks(), key=lambda s: -s["id"])]


_hist_cache = {}


def history():
    """Every video (ledger rows + folders on disk): date, title, status, length, pace, size, leftovers."""
    ledger = read_ledger()
    names = sorted(video_names() | set(ledger))
    now = time.time()
    rows = []
    for n in names:
        d = video_dir(n)
        row = dict(name=n, on_disk=bool(d), **{k: ledger.get(n, {}).get(k, "") for k in ("date", "title", "status")})
        doc = plan_doc(n)
        if doc:
            sc = SC.load(doc)
            row["score"] = sc["total"]
            row["score_complete"] = sc["complete"]
        if d:
            tp = os.path.join(d, "timings.json")
            if os.path.exists(tp):
                try:
                    t = json.load(open(tp, encoding="utf8"))
                    row["seconds"] = round(float(t.get("duration", 0)), 1)
                    row["words"] = len(t.get("words", []))
                    row["wpm"] = round(row["words"] / row["seconds"] * 60) if row["seconds"] else None
                except Exception:
                    pass
            c = _hist_cache.get(n)
            if not c or now - c[0] > 120:
                c = (now, CL.folder_size(d), CL.size(CL.targets(d)))
                _hist_cache[n] = c
            row["size"], row["leftovers"] = c[1], c[2]
            row["has_video"] = os.path.exists(os.path.join(d, "out.mp4"))
            row["rendering"] = _render_active(d) is not None
        rows.append(row)
    rows.sort(key=lambda r: (r.get("date") or "9999", r["name"]), reverse=True)
    return rows


def moves_payload():
    """The Moves page (tools/moves.py), with the pose and face pictures (the only place they're shown: they're used
    by name in plan.json). A pose has its full-body picture ("pic") and, once drawn, a close-up ("pics" has both)."""
    refresh_catalogues()
    faces = {os.path.splitext(os.path.basename(p))[0]: p for p in AP.face_files()}
    c = MV.catalog(AP.pose_names(), sorted(faces))
    for p in c["poses"]:
        pics = [x for x in (AP.pose_picture(p["name"]), AP.pose_picture(p["name"], "close")) if x]
        p["pic"] = url_for(pics[0]) if pics else None
        p["pics"] = [url_for(x) for x in pics]
    for f in c["faces"]:
        f["pic"] = url_for(faces[f["name"]])
    c["face_styles"] = [dict(key=s["key"], label=s["label"],
                             pics={os.path.splitext(fn)[0]: url_for(os.path.join(s["dir"], fn))
                                   for fn in sorted(os.listdir(s["dir"])) if fn.lower().endswith((".png", ".jpg"))})
                        for s in MV.face_styles()]
    return c


def video_length(name):
    """(seconds, words) from the video's timings.json, or (None, None)."""
    d = video_dir(name)
    tp = d and os.path.join(d, "timings.json")
    if tp and os.path.exists(tp):
        try:
            t = json.load(open(tp, encoding="utf8"))
            return round(float(t.get("duration", 0)), 1) or None, len(t.get("words", []))
        except Exception:
            pass
    return None, None


def channel_payload(data=None):
    """The Channel page: every uploaded video (ledger) or video with stats, with its length and newest numbers."""
    data = data or CH.load()
    ledger = read_ledger()
    pfs = CH.platforms(ST.load())                   # where you post, the main one first
    names = {n for n, r in ledger.items() if "uploaded" in r.get("status", "").lower()} | set(data["videos"])
    rows = []
    for n in names:
        v = data["videos"].get(n, {})
        secs, words = video_length(n)
        row = ledger.get(n, {})
        up_day = UP.status_parts(row.get("status", ""))[1] if row else None    # "uploaded on <date>": the day it went up
        rows.append(dict(name=n, title=row.get("title", ""), date=up_day or row.get("date", ""), seconds=secs,
                         words=words,
                         hook=v.get("hook", ""), readings=v.get("readings", []), platforms=CH.platforms_of(v, pfs),
                         platforms_set=bool(v.get("platforms")),
                         latest=CH.latest(v, pfs[0]), latest_by={p: CH.latest(v, p) for p in CH.PLATFORMS}))
    rows.sort(key=lambda r: (r["date"] or "9999", r["name"]))
    return dict(videos=rows, file="my-notes/channel-stats.json", hooks=CH.HOOKS, sources=CH.SOURCES,
                sources_by=CH.SOURCES_BY, platforms=pfs, all_platforms=list(CH.PLATFORMS), labels=CH.LABEL,
                studio=CH.STUDIO)


def sound_used(idx, fname):
    """A sound file is used if its name, or its name without the _<n> variant number, was used."""
    base = re.sub(r"_\d+$", "", fname)
    out = []
    for n in (fname, base):
        for v in idx["sounds"].get(n, []):
            if v not in out:
                out.append(v)
    return out


def assets():
    refresh_catalogues()
    chars = []
    for n in AP.character_names():
        spec = os.path.join(ROOT, "avatars_classic", n + ".json")
        role, base = "", ""
        if os.path.exists(spec):
            try:
                s = json.load(open(spec, encoding="utf8"))
                role, base = s.get("role", ""), s.get("variant_of", "")
            except Exception:
                pass
        pics = [p for p in (AP.character_picture(n), AP.character_picture(n, "close")) if p]
        chars.append(dict(name=n, sub=role, variant_of=base, pics=[url_for(p) for p in pics],
                          own_faces=os.path.isdir(os.path.join(ROOT, "assets", "avatars_classic", n, "faces"))))
    # family: the base character's name for a base that has variants and for each of its variants
    bases = {c["variant_of"] for c in chars if c["variant_of"]}
    for c in chars:
        c["family"] = c["variant_of"] or (c["name"] if c["name"] in bases else "")
    models = []
    for mid in AP.model_ids():
        try:
            m = json.load(open(os.path.join(AP.MODELS, mid, "model.json"), encoding="utf8"))
        except Exception:
            m = {}
        size = " x ".join("%.0f" % v for v in m.get("size_studs", []))
        p = AP.model_picture(mid)
        models.append(dict(name=m.get("name", mid), id=mid, sub="%s studs" % size if size else "",
                           pics=[url_for(p)] if p else []))
    import setinfo
    sets = []
    lidx = usage_index()["set_looks"]
    for n in AP.set_names():
        info = setinfo.get(n)
        looks = [dict(label=lab, slug=s, look=lk, pics=[url_for(p) for p in AP.set_pictures(n, s)],
                      used=lidx.get("%s@%s" % (n, s), [])) for lab, lk, s in AP.set_looks(n)]
        sets.append(dict(name=n, sub=info.get("use", ""), look=info.get("look", ""), source=AP.set_source(n),
                         pics=looks[0]["pics"], looks=looks if len(looks) > 1 else []))
    import propinfo

    def studs(d):
        return " x ".join("%.1f" % v if v < 10 else "%.0f" % v for v in d) + " studs" if d else ""
    measured = AP.object_sizes(AP.PROPS_OUT)
    # creatures and props (#95): one card per builder; the other specs drawn up front (the variants stories have
    # used) are its quick picks ("variants"), and its option buttons reach every other combination
    def family_cards(kind, specs, pic_of):
        fams = {}
        for s in specs:
            fams.setdefault(s.split(":")[0], []).append(s)
        out = []
        for base, ss in fams.items():
            own = base if base in ss else ss[0]        # a builder only listed in variants (board:surf) shows its first
            vs = []
            for s in ss:
                p = pic_of(s)
                vs.append(dict(spec=s, pic=url_for(p) if p else ""))
            out.append((own, base, vs if len(vs) > 1 else []))
        return out
    props = []
    for n, base, vs in family_cards("props", AP.prop_names(), AP.prop_picture):
        info = propinfo.PROPS.get(n, {})
        size = info.get("size") or measured.get("prop:" + n)
        p = AP.prop_picture(n)
        props.append(dict(name=n, family=base, sub=studs(size) + (" · can be held" if info.get("hand") else ""),
                          pics=[url_for(p)] if p else [], opts=AP.option_groups("props", n), variants=vs))
    notes, measured = AP.creature_notes(), AP.object_sizes(AP.CREATURES_OUT)
    creatures = []
    for c, base, vs in family_cards("creatures", AP.CREATURES, AP.creature_picture):
        d = measured.get("creature:" + c)
        p = AP.creature_picture(c)
        creatures.append(dict(name=c, family=base, sub=("%.1f studs tall at scale 1. " % d[2] if d else "") +
                              notes.get(base, ""), pics=[url_for(p)] if p else [],
                              opts=AP.option_groups("creatures", c), variants=vs))
    # faces and poses live on the Moves page (moves_payload): they're used by name in plan.json. Assets only counts
    # the pose pictures still to draw, for its "Draw missing pictures" button (which draws them too)
    poses_missing = sum(1 for n in AP.pose_names() if not (AP.pose_picture(n) and os.path.exists(AP.pose_picture(n))))
    vids = KT.videos()

    def audio(files):
        # group by the word before the first "_"; a one-word sound (honk, flies) is its own group
        return [dict(name=os.path.splitext(os.path.basename(p))[0],
                     sub=os.path.splitext(os.path.basename(p))[0].split("_")[0], audio=url_for(p), pics=[])
                for p in files]
    sounds = audio(AP.sound_files())
    for n in AP.synth_sound_names():               # made by audio_tools/mix.py itself: no file in assets/sfx
        try:
            sounds.append(dict(name=n, sub="made by the mixer (no file)", audio=url_for(AP.synth_sound_file(n)), pics=[]))
        except Exception:                          # numpy missing, a recipe that fails: list it without a player
            sounds.append(dict(name=n, sub="made by the mixer (no file)", audio="", pics=[]))
    idx = usage_index()
    for kind, items in (("characters", chars), ("sets", sets), ("props", props), ("creatures", creatures)):
        for a in items:
            a["used"] = idx[kind].get(a["name"], [])
    # a creature / prop card counts every spec of its builder (creatures are indexed by style too; props by spec)
    prop_fam = {}
    for spec, users in idx["props"].items():
        prop_fam.setdefault(str(spec).split(":")[0], set()).update(users)
    for kind, items in (("props", props), ("creatures", creatures)):
        for a in items:
            fam = prop_fam.get(a["family"], set()) if kind == "props" else idx["creatures"].get(a["family"], [])
            a["used"] = sorted(set(a["used"]) | set(fam))
            for v in a["variants"]:
                v["used"] = idx[kind].get(v["spec"], [])
    for a in sounds:
        a["used"] = sound_used(idx, a["name"])
    try:                                           # in the background crowd? shared (crowd.py) or yours (Settings > Crowd)
        shared = crowd_shared()
        mine = set(crowd_payload(ST.load())[1].split(",")) - {""}
    except Exception:                              # noqa: BLE001  (a broken crowd list mustn't break the Assets page)
        shared, mine = set(), set()
    for a in chars:
        a["crowd"] = "shared" if a["name"] in shared else "mine" if a["name"] in mine else None
    ms = model_sets()
    for a in models:                     # used through the sets that place them, plus plan props with an "id"
        a["in_sets"] = ms.get(a["id"], [])
        used = list(idx["models"].get(a["id"], []))
        for s in a["in_sets"]:
            for v in idx["sets"].get(s, []):
                if v not in used:
                    used.append(v)
        a["used"] = used
    music = audio(AP.music_files())
    default = str(ST.load().get("music") or "library")
    picked = {}                                      # video -> (mode, track): mix.py's own rules
    for n, d, plan in vids:
        picked[n] = KT.music_of(n, d, plan, default)
    for a, p in zip(music, AP.music_files()):        # only assets/music is in the mixer's rotation
        a["sub"] = "in rotation (assets/music)" if os.path.dirname(p) == AP.MUSIC_DIRS[0] \
            else "parked, not used (assets/music2)"
        a["used"] = sorted(n for n, (_m, t) in picked.items() if t and os.path.normcase(t) == os.path.normcase(p))
    modes = [("library", "Your music folder: each video gets one track from assets/music, picked by its name"),
             ("upbeat", "Upbeat synth: an energetic track made for each video, to its length"),
             ("bed", "Soft synth: the quiet built-in marimba bed"),
             ("musicbox", "Music box: a creepy wind-up melody with echo"),
             ("off", "No music"), ("own", "The video's own audio/music file")]
    music = [dict(name=k, sub="Music modes (settings or plan.json \"music\")", mode=True, what=what, audio="", pics=[],
                  default=k == default, used=sorted(n for n, (m, _t) in picked.items() if m == k))
             for k, what in modes] + music
    kits = [dict(name=k["name"], sub=k["what"], pieces=k["pieces"], used=k["videos"], by=k["used"], pics=[])
            for k in KT.kits(vids)]
    return dict(characters=chars, models=models, sets=sets, props=props, creatures=creatures, sounds=sounds,
                music=music, kits=kits, poses_missing=poses_missing, pictures_size=AP.drawn_size())


# Year in the Studio's host: red (Leo, the main kid) until the studio has a mascot of its own. To swap, change HOST
# to another character's name; nothing else names the host. The faces come from assets/generated/faces_<host>/ if
# that folder exists, else the shared faces; the circle behind them is the host's skin colour (its recipe's head).
HOST = "red"
HOST_FACES = ("joy", "grin", "shock", "love", "happy", "wink", "determined", "laugh")


def year_payload(y):
    """progress.year() plus the pictures the Year in the Studio page shows: each video's poster, the top sets' and
    characters' pictures, and the host's faces."""
    import progress as PG
    r = PG.year(y=y)
    r["posters"] = {n: poster_url(n) for n in r["names"]}
    r["set_pics"] = {}
    for s, _n in r["top_sets"]:
        pics = AP.set_pictures(s)
        r["set_pics"][s] = url_for(pics[0]) if pics else None
    r["cast_pics"] = {}
    for c, _n in r["top_cast"]:
        p = AP.character_picture(c)
        r["cast_pics"][c] = url_for(p) if p else None
    own = os.path.join(ROOT, "assets", "generated", "faces_" + HOST)
    fdir = own if os.path.isdir(own) else os.path.join(ROOT, "assets", "generated", "faces")
    try:
        with open(os.path.join(ROOT, "avatars_classic", HOST + ".json"), encoding="utf-8-sig") as f:
            skin = (json.load(f).get("body_colors") or {}).get("head")
    except (OSError, ValueError):
        skin = None
    r["host"] = dict(name=HOST, label=HOST.replace("_", " ").title(), skin=skin or "#f5cd30", pic=None, faces={})
    hp = AP.character_picture(HOST)
    r["host"]["pic"] = url_for(hp) if hp else None
    for f in HOST_FACES:
        p = os.path.join(fdir, f + ".png")
        if os.path.exists(p):
            r["host"]["faces"][f] = url_for(p)
    return r


REVIEW_TO_STAGE = dict(preprod="preprod", voice="voice", cast="cast", sets="sets", storyboard="board", final="final")


def video_stops(name, rv=None, st=None):
    """A video's stops at the level it's made at (#41, settings.py STOPS through review.stops()): which are its own
    stop, which ride along with another, which the assistant checked for the user (skipped), and which are waiting
    now (their work is done and nobody has approved them). Home, the video page and the Studio all use this."""
    rv = rv if rv is not None else RV.load(review_dir(name))
    st = st if st is not None else {s["key"]: s["done"] for s in stages(name)}
    return RV.stops(rv, {k: bool(st.get(REVIEW_TO_STAGE[k])) for k, _ in RV.STAGES})


def agents():
    """The real subagent team (.claude/agents/*.md): [dict(name, model, job)] from each file's front matter;
    job = the start of its description. The Studio puts them at their desks."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, ".claude", "agents", "*.md"))):
        meta = {}
        lines = read_text(p).splitlines()
        if lines and lines[0].strip() == "---":
            for line in lines[1:]:
                if line.strip() == "---":
                    break
                k, sep, v = line.partition(":")
                if sep and not line.startswith((" ", "\t", "-")):
                    meta[k.strip()] = v.strip()
        name = meta.get("name") or os.path.splitext(os.path.basename(p))[0]
        desc = meta.get("description", "")
        job = ""
        for s in re.split(r"(?<=[.!?])\s+", desc):  # the first sentence, or two when the first is short ("Read-only.")
            job = (job + " " + s).strip()
            if len(job) >= 40:
                break
        out.append(dict(name=name, model=meta.get("model", ""), job=job))
    return out


def _md_plain(s):
    """Markdown to plain words for a tooltip: links to their text, no ** or backticks."""
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return re.sub(r"\s+", " ", s.replace("**", "").replace("`", "")).strip()


def credits():
    """The Studio's wall of fame, read from CREDITS.md so it stays current: [dict(name, url, what, original)]. The
    project this repo is a fork of first ("Where this project comes from"), then every row of the forks table."""
    out, section = [], ""
    for line in read_text(os.path.join(ROOT, "CREDITS.md")).splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        m = re.match(r"^- \*\*\[([^\]]+)\]\(([^)]+)\)\*\*:?\s*(.*)$", line)
        if m and section.startswith("where"):
            out.append(dict(name=m.group(1), url=m.group(2), what="The original project this one is a fork of",
                            original=True))
            continue
        m = re.match(r"^\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|(.*?)\|", line)
        if m:
            what = _md_plain(m.group(3))
            first = re.split(r"(?<=[.;])\s+", what)[0].rstrip(";.")
            out.append(dict(name=m.group(1), url=m.group(2), what=first if len(first) <= 160 else first[:157] + "...",
                            original=False))
    return out


# What each agent leaves on disk (its .claude/agents/ file says what it may edit), for the Studio's busy workers:
# agent -> [(glob under ROOT, what it is)]. "<v>" in a pattern is a video folder (bounce/clips/<v>/); a file that
# changed in the last BUSY_FOR seconds makes its agent busy. change-reviewer writes nothing, so it never shows busy.
AGENT_WORK = {
    "scriptwriter": [("bounce/clips/<v>/script.txt", "the script"), ("scripts/*.md", "a script draft"),
                     ("my-notes/idea_stills/*.plan.json", "a pitch's first-frame still")],
    "reviewer": [("bounce/clips/<v>/reviewer.md", "a review round"), ("my-notes/reviewer-log.md", "the reviewer log")],
    "stager": [("bounce/clips/<v>/plan.json", "plan.json")],
    "character-builder": [("bounce/clips/<v>/cast_sheet.jpg", "the cast sheet"), ("avatars_classic/*.json", "a character")],
    "asset-builder": [("bounce/render/setlib/*.json", "a set"), ("bounce/render/setlib/*.py", "a set"),
                      ("assets/models/*/model.json", "a model")],
    "publisher": [("bounce/clips/<v>/upload.json", "the upload details"), ("bounce/clips/<v>/thumbnail.jpg", "the thumbnail")],
    "engine-dev": [("bounce/core/*.py", "the engine"), ("bounce/render/*.py", "the engine"), ("bounce/moves/*.py", "the engine")],
}
BUSY_FOR = 600
_agent_work_cache = dict(at=0.0, val=None)


def agent_work():
    """{agent: dict(ago, file, what, video)}: each agent's newest file in AGENT_WORK if it changed in the last
    BUSY_FOR seconds (ago = seconds since; video = the video folder it's in, or None). Kept 5 s (the Studio asks
    every 8 s)."""
    now = time.time()
    if _agent_work_cache["val"] is not None and now - _agent_work_cache["at"] < 5:
        return _agent_work_cache["val"]
    out = {}
    try:   # a pull or a branch switch rewrites files as it moves HEAD: that's git, not an agent
        head = os.path.getmtime(os.path.join(ROOT, ".git", "logs", "HEAD"))
    except OSError:
        head = None
    for agent, pats in AGENT_WORK.items():
        best = None
        for pat, what in pats:
            for p in glob.glob(os.path.join(ROOT, *pat.replace("<v>", "*").split("/"))):   # glob skips .bin
                if os.path.basename(p) == "README.md":
                    continue
                try:
                    m = os.path.getmtime(p)
                except OSError:
                    continue
                if head is not None and head - 30 <= m <= head + 2:
                    continue
                if now - m < BUSY_FOR and (best is None or m > best[0]):
                    rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
                    video = rel.split("/")[2] if "<v>" in pat else None
                    best = (m, rel, what, video)
        if best:
            out[agent] = dict(ago=int(now - best[0]), file=best[1], what=best[2], video=best[3])
    _agent_work_cache.update(at=now, val=out)
    return out


SET_ASIDE = "set_aside.txt"   # in a video's folder (bounce/clips/<name>/ or Project/<name>/): one line on why


def home():
    """What needs the user, per video: renders, open notes, stops waiting for approval, check results, uploads.
    Uploaded videos only show renders and open notes. Videos set aside (SET_ASIDE) are left out. Plus the ideas
    marked "next"."""
    ledger = read_ledger()
    videos = []
    for n in video_names():
        if find(n, SET_ASIDE):                       # set aside for later: not waiting on anyone
            continue
        d = video_dir(n)
        row = ledger.get(n, {})
        uploaded = "uploaded" in row.get("status", "").lower()
        items = []
        if _render_active(d) is not None:
            p = progress(n)
            if p.get("active"):
                pct = round(100 * p["done"] / p["expected"]) if p["expected"] else 0
                if p["stalled"]:
                    items.append(dict(kind="stalled", text="Render stopped? No new frames for %d min" % (p["quiet"] // 60)))
                else:
                    left = p["seconds_left"]
                    items.append(dict(kind="render", text="Rendering%s: %d%%%s" % (
                        " (%s)" % p["kind"] if p["kind"] else "", pct,
                        ", about %d min left" % max(1, round(left / 60)) if left else "")))
        rv = RV.load(review_dir(n))
        open_notes = [x for x in rv.get("notes", []) if x.get("status", "open") == "open"]
        if open_notes:
            items.append(dict(kind="notes", text="%d open note(s): the assistant hasn't fixed these yet" % len(open_notes),
                              notes=[x["text"][:140] for x in open_notes[:3]]))
        if not uploaded:
            st = {s["key"]: s["done"] for s in stages(n)}
            wait = [s["label"] for s in video_stops(n, rv, st) if s["waiting"]]   # only this video's level's stops
            if wait:
                items.append(dict(kind="approve", text="Ready for your OK: " + ", ".join(wait)))
            log, plan = os.path.join(d, "check_log.txt"), os.path.join(d, "plan.json")
            if os.path.exists(log) and staged(n):
                _per, total = parse_check(read_text(log))
                if os.path.exists(plan) and os.path.getmtime(plan) > os.path.getmtime(log):
                    items.append(dict(kind="check", text="plan.json changed since the last check"))
                elif total:
                    items.append(dict(kind="check", text="Last check found %d problem(s)" % total))
            gw = [g for g in guessed_words(n) if g["run"] >= GUESS_RUN]
            if gw:                           # the Studio's Timing checker: runs of caption words placed by guess
                first = gw[0]["at"]
                items.append(dict(kind="timing", text="%d caption word%s placed by guess%s: check %s" % (
                    len(gw), "" if len(gw) == 1 else "s", " (first at %.1f s)" % first if first is not None else "",
                    "it" if len(gw) == 1 else "them"), count=len(gw), words=[g["word"] for g in gw[:12]]))
            out = os.path.join(d, "out.mp4")
            if os.path.exists(out) and out_kind(n) == "final" and _render_active(d) is None:
                items.append(dict(kind="upload", text="Final video ready to upload"))
        if items:
            videos.append(dict(name=n, title=row.get("title", ""), status=row.get("status", ""), items=items,
                               thumb=poster_url(n), changed=last_changed(n)))
    order = dict(stalled=0, render=1, notes=2, approve=3, check=4, timing=4, upload=5)
    videos.sort(key=lambda v: (min(order[i["kind"]] for i in v["items"]), -v["changed"]))
    all_ideas = ID.load()
    nxt = [dict(id=i["id"], title=i["title"], rule=i.get("rule", "")) for i in all_ideas if i.get("status") == "next"]
    counts = {}
    for i in all_ideas:
        counts[i.get("status", "new")] = counts.get(i.get("status", "new"), 0) + 1
    dated = [dict(id=i["id"], title=i["title"], text=ID.due_line(i, w), days=w["days"])   # saved for a date (#80)
             for i, w in ID.due(all_ideas)]
    return dict(videos=videos, ideas=nxt, idea_counts=counts, ideas_total=len(all_ideas), dated=dated)


def previews_status():
    p = _job["proc"]
    running = p is not None and p.poll() is None
    log = tail(PREVIEW_LOG, 40) if os.path.exists(PREVIEW_LOG) else ""
    return dict(running=running, log=log)


def redraw_args(kind, name):
    """asset_previews.py arguments that redraw one asset (a Redraw button), or with no name draw only that kind's
    missing pictures (Moves > Poses "Draw missing"); ValueError if the kind or name isn't a real asset. Models go by
    id, creatures by their spec (e.g. giant:grab)."""
    refresh_catalogues()
    known = dict(characters=AP.character_names, models=AP.model_ids, sets=AP.set_names, props=AP.prop_names,
                 creatures=lambda: AP.CREATURES, poses=AP.pose_names)
    if kind not in known:
        raise ValueError("pictures can't be redrawn for %s" % kind)
    if not name:
        return ["--only", kind]
    if kind == "sets" and "@" in name:          # one look of a set: maze_hall@overgrown-v2, maze_hall@default
        sn, s = name.split("@", 1)
        if sn not in AP.set_names() or s not in ["default"] + [x for _l, _k, x in AP.set_looks(sn) if x]:
            raise ValueError("no look %s for the set %s" % (s, sn))
        return ["--only", kind, "--names", name]
    if kind in ("creatures", "props"):           # any spec the builder takes (#95: option buttons, Try a spec)
        if "," in name:
            raise ValueError("one spec at a time")
        return ["--only", kind, "--names", AP.known_spec(kind, name)]
    if name not in known[kind]():
        raise ValueError("no %s called %s" % (kind.rstrip("s"), name))
    return ["--only", kind, "--names", name]


def spec_info(kind, spec):
    """Assets > a creature / prop in any combination of options, or Try a spec (#95): the spec as drawn (checked,
    in order, the listed spelling when it's one of those), its picture and size if drawn, its 8-view sheet if made.
    ValueError in plain words for a spec the builder doesn't take."""
    if kind not in ("creatures", "props"):
        raise ValueError("specs are for creatures and props")
    s = AP.known_spec(kind, spec)
    pre = "creature:" if kind == "creatures" else "prop:"
    pic = AP.creature_picture(s) if kind == "creatures" else AP.prop_picture(s)
    d = AP.object_sizes(AP.CREATURES_OUT if kind == "creatures" else AP.PROPS_OUT).get(pre + s)
    if kind == "props" and not d:
        import propinfo
        d = propinfo.PROPS.get(s, {}).get("size")
    orbit = AP.orbit_picture(kind, s)
    return dict(kind=kind, spec=s, full=pre + s, listed=s in AP.listed_specs(kind), pic=url_for(pic) if pic else "",
                size=" x ".join("%.1f" % v if v < 10 else "%.0f" % v for v in d) + " studs" if d else "",
                orbit=url_for(orbit) if orbit else "", opts=AP.option_groups(kind, s))


def start_orbit(kind, spec):
    """Try a spec > All around: bounce/tools/prop_orbit.py's 8-view sheet, in the pictures' job slot (one Blender
    job at a time, the same progress log)."""
    if previews_status()["running"]:
        return dict(previews_status(), error="Pictures are already being drawn; try again when that's done.")
    s = spec_info(kind, spec)["full"]
    f = open(PREVIEW_LOG, "w", encoding="utf8")
    f.write("All around: %s (8 views, one Blender run)\n" % s)
    f.flush()
    _job["proc"] = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "bounce", "tools", "prop_orbit.py"), s],
                                    cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    f.close()
    return previews_status()


def start_previews(kind=None, name=None):
    if previews_status()["running"]:
        return dict(previews_status(), error="Pictures are already being drawn; try again when that's done.")
    extra = redraw_args(kind, name) if kind or name else []
    os.makedirs(AP.OUT, exist_ok=True)
    f = open(PREVIEW_LOG, "w", encoding="utf8")
    _job["proc"] = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "tools", "asset_previews.py")] + extra,
                                    cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    f.close()
    return previews_status()


def clear_previews():
    """Assets > Delete pictures: every drawn picture (asset_previews.clear_pictures), never while some are drawn."""
    if previews_status()["running"]:
        return dict(error="Pictures are being drawn; try again when that's done.")
    n, freed = AP.clear_pictures()
    return dict(deleted=n, freed=freed)


# ---------------------------------------------------------------- new character (Assets > Characters > New character)
# Runs new_character.py with only checked arguments (a list, no shell), then draws that one character's pictures
# with the Redraw job above, so the page shows progress the same way.
CHAR_NAME = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
CATALOG_ID = re.compile(r"^\d{1,20}$")
ROBLOX_USER = re.compile(r"^[A-Za-z0-9_]{3,20}$")
CHAR_HEIGHT = (0.9, 1.3)
_char_lock = threading.Lock()


def cast_names():
    """Characters new_character.py can start from or borrow from: a spec in avatars_classic/ (picks.json is not one)."""
    d = os.path.join(ROOT, "avatars_classic")
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json") and f != "picks.json")


def character_taken(name):
    return (os.path.exists(os.path.join(ROOT, "avatars_classic", name + ".json"))
            or os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", name)))


def character_form():
    """What the form needs: the cast to pick from, the skin names, the height range, and whether catalog ids work."""
    import new_character as NC
    heights, variants = {}, {}
    for n in cast_names():                           # the slider starts at the starting character's height
        try:
            spec = json.load(open(os.path.join(ROOT, "avatars_classic", n + ".json"), encoding="utf8"))
            heights[n] = float(spec.get("height") or 1.0)
            if spec.get("variant_of"):
                variants[n] = str(spec["variant_of"])
        except (OSError, ValueError, TypeError, AttributeError):
            heights[n] = 1.0
    return dict(cast=cast_names(), skins=NC.SKINS, height=list(CHAR_HEIGHT), heights=heights,
                variant_of=variants, roblox_key=bool(ST.key("ROBLOX_API_KEY")))


def variant_base(name):
    """The character a variant belongs to: a variant of a variant is a variant of its base (Assets groups by base)."""
    seen = set()
    while name not in seen:
        seen.add(name)
        try:
            up = json.load(open(os.path.join(ROOT, "avatars_classic", name + ".json"), encoding="utf8")).get("variant_of")
        except (OSError, ValueError, AttributeError):
            return name
        if not up:
            return name
        name = str(up)
    return name


def character_args(body):
    """new_character.py arguments from the form, every field checked; ValueError (plain words) if one is wrong."""
    import new_character as NC
    s = lambda k: str(body.get(k) or "").strip()
    name = s("name")
    if not CHAR_NAME.match(name):
        raise ValueError("The name must start with a small letter and use only small letters, numbers and _ "
                         "(up to 24), like coach_bob.")
    if character_taken(name):
        raise ValueError("There is already a character called %s. Pick another name." % name)
    has_key = bool(ST.key("ROBLOX_API_KEY"))
    need_key = "That needs a free ROBLOX_API_KEY in keys.env first (steps in CHARACTERS.md)."
    cast = set(cast_names())
    var = picked = s("variant_of")                   # another outfit/look of a character (new_character.py --variant-of)
    if var:
        if var not in cast:
            raise ValueError("There is no character called %s to make a variant of." % var)
        var = variant_base(var)                      # dad_rain's variant is dad's, but starts from dad_rain's look
    vargs = ["--variant-of", var] if var else []
    user = s("copy_user")
    if user:                                         # copying an account: new_character.py uses only the name with it
        if not (ROBLOX_USER.match(user) or CATALOG_ID.match(user)):
            raise ValueError("A Roblox username is 3 to 20 letters, numbers or _.")
        if not has_key:
            raise ValueError("Copying a Roblox user downloads their clothes. " + need_key)
        return [name, "--copy-user", user] + vargs

    def member(k, what):
        v = s(k)
        if v and v not in cast:
            raise ValueError("There is no character called %s to %s." % (v, what))
        return v
    args = [name, "--like", member("like", "start from") or picked or "ben"] + vargs
    role = " ".join("".join(c for c in s("role") if c.isprintable()).split())[:80]
    if role:
        args += ["--role", role]
    skin = s("skin")
    if skin:
        if skin.lower() not in NC.SKINS and not HEX.match(skin):
            raise ValueError("The skin must be one of %s, or a colour like #E0AC86." % ", ".join(NC.SKINS))
        args += ["--skin", skin.lower() if skin.lower() in NC.SKINS else skin.upper()]
    if body.get("height") not in (None, ""):
        try:
            h = 0 if isinstance(body["height"], bool) else float(body["height"])
        except (TypeError, ValueError):
            h = 0
        if not CHAR_HEIGHT[0] <= h <= CHAR_HEIGHT[1]:
            raise ValueError("The height must be a number from %.1f to %.1f." % CHAR_HEIGHT)
        args += ["--height", "%.2f" % h]
    bald = bool(body.get("bald"))
    ids = []
    for part in ("shirt", "pants", "hair"):
        if bald and part == "hair":
            continue
        frm, raw = member(part + "_from", "take the %s from" % part), body.get(part) or ""
        got = [x.strip() for x in (raw if isinstance(raw, list) else str(raw).split(",")) if str(x).strip()]
        if frm and got:
            raise ValueError("For the %s, pick a cast member or a catalog id, not both." % part)
        if any(not CATALOG_ID.match(str(x)) for x in got):
            raise ValueError("A catalog id is only numbers: the number in the item's web address "
                             "(roblox.com/catalog/6456894334/...).")
        if len(got) > (5 if part == "hair" else 1):
            raise ValueError("Up to 5 hair ids." if part == "hair" else "Just one %s id." % part)
        if frm:
            args += ["--%s-from" % part, frm]
        for x in got:
            args += ["--" + part, str(x)]
        ids += got
    if ids and not has_key:
        raise ValueError("Catalog ids download clothes from Roblox. " + need_key)
    if bald:
        args.append("--bald")
    return args


def character_failure(out):
    """new_character.py's common failures in plain words (its own last lines go back too, for advanced users)."""
    t = out.lower()
    if "refused the api key" in t:
        return "Roblox refused the API key. Check it has the legacy-asset:manage permission and hasn't expired (CHARACTERS.md)."
    if "not bundled" in t or "roblox_api_key" in t:
        return "One of those Roblox items isn't bundled, and downloading it needs a ROBLOX_API_KEY in keys.env (CHARACTERS.md)."
    if "roblox install not found" in t or "needs roblox installed" in t:
        return "Making characters needs Roblox installed on this computer (free from roblox.com/download)."
    if "no roblox user" in t:
        return "There is no Roblox user with that name."
    if "could not send item" in t or "did not send item" in t or "no asset id" in t:
        return "Roblox couldn't send one of those catalog items. Check each id is the number in the item's web address."
    if any(w in t for w in ("urlopen error", "getaddrinfo", "timed out", "connection", "urlerror")):
        return "Couldn't reach Roblox. Check the internet connection and try again."
    return "The character couldn't be made."


def make_character(body):
    """POST /api/character: make it, then draw its pictures. {name, previews...} or {error, raw?}."""
    if previews_status()["running"]:
        return dict(error="Pictures are being drawn right now. Try again when that's done.")
    if not _char_lock.acquire(blocking=False):
        return dict(error="A character is already being made. Wait for it to finish.")
    try:
        args = character_args(body)
        name = args[0]
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        try:
            r = subprocess.run([sys.executable, "-u", os.path.join(ROOT, "new_character.py")] + args, cwd=ROOT, env=env,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            out, ok = (r.stdout or "") + (r.stderr or ""), r.returncode == 0
        except subprocess.TimeoutExpired as e:
            so = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            out, ok = so + "\nStopped after 5 minutes.", False
        built = os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", name, "avatar.json"))
        raw = "\n".join(out.strip().splitlines()[-12:])
        if not (ok and built):
            # the name was free before, so anything left with it is from this failed try
            spec = os.path.join(ROOT, "avatars_classic", name + ".json")
            if os.path.exists(spec):
                os.remove(spec)
            shutil.rmtree(os.path.join(ROOT, "assets", "avatars_classic", name), ignore_errors=True)
            return dict(error=character_failure(out) if out.strip() else "The character couldn't be made.", raw=raw)
        p = start_previews("characters", name)
        return dict(p, name=name, raw=raw)
    finally:
        _char_lock.release()


# ---------------------------------------------------------------- 3D sets (Assets > Sets > 3D, tools/set3d.js)
# bounce/tools/set_glb.py exports a set to bounce/out/previews/sets/<set>.glb + <set>_3d.json, on demand, one set at
# a time (a few seconds each); the page polls /api/set3d/<set> until it's ready.
_set3d = dict(name=None, errors={})
_set3d_lock = threading.Lock()


SET3D_RE = re.compile(r"^/api/set3d/([A-Za-z0-9_\-]+(?:@[a-z0-9_\-]+)?)$")


def set3d_key(key):
    """"maze_hall" or "maze_hall@overgrown-v2" (one of the looks its setlib json lists, #95) -> (set, slug, look);
    ValueError for an unknown set or look."""
    name, _, slug = key.partition("@")
    if name not in AP.set_names():
        raise ValueError("no such set")
    if slug in ("", "default"):
        return name, "", None
    for _lab, lk, s in AP.set_looks(name):
        if s == slug:
            return name, s, lk
    raise ValueError("no such look")


def set3d_status(key):
    """state: ready | stale (built, but a source changed since) | building | busy | failed | missing."""
    import set_glb
    name, slug, _lk = set3d_key(key)
    key = name + ("@" + slug if slug else "")
    glb, meta = set_glb.paths(AP.SETS_OUT, name, slug)
    with _set3d_lock:
        building, err = _set3d["name"] == key, _set3d["errors"].get(key)
    if building:
        return dict(state="building")
    if os.path.exists(glb) and os.path.exists(meta):
        try:
            m = json.load(open(meta, encoding="utf8"))
        except ValueError:
            m = None
        if m is not None:
            return dict(state="stale" if set_glb.stale(AP.SETS_OUT, name, slug) else "ready", url=url_for(glb),
                        meta=m, mb=round(os.path.getsize(glb) / 1e6, 1))
    return dict(state="failed", error=err) if err else dict(state="missing")


def start_set3d(key, force=False):
    import set_glb
    name, slug, lk = set3d_key(key)
    key = name + ("@" + slug if slug else "")
    s = set3d_status(key)
    if s["state"] == "building" or (s["state"] == "ready" and not force):
        return s
    with _set3d_lock:
        if _set3d["name"]:
            return dict(state="busy", other=_set3d["name"].replace("@", " in look "))
        _set3d["name"] = key
        _set3d["errors"].pop(key, None)

    def run():
        log = []
        try:
            bad = set_glb.export_sets(AP.SETS_OUT, [name], log=log.append, look=lk)
        except Exception as e:                  # Blender missing, a builder crash: report it, never kill the server
            bad, log = [name], log + [str(e)]
        with _set3d_lock:
            _set3d["name"] = None
            if bad:
                _set3d["errors"][key] = (" ".join(log[1:]) or "the export failed")[-600:]
    threading.Thread(target=run, daemon=True).start()
    return dict(state="building")


# ---------------------------------------------------------------- health (the Health page, and Home's red banner)
# The picture check (tools/checkall.py) reads plan.json only, so it runs live on every request (well under a
# second). setup_check.py starts Blender to read its version, so it runs in the background only when asked
# (POST /api/health/setup), in its look-only mode. The last result is kept in bounce/out/previews/health_setup.json,
# so it is still there after a restart.
HEALTH_SETUP = os.path.join(AP.OUT, "health_setup.json")
_setup = dict(running=False)
_setup_lock = threading.Lock()
_SETUP_LINE = re.compile(r"^\s*\[(OK|MISSING|OPTIONAL)\]\s+(.*)$")


def picture_health():
    """checkall's scan + diff against the baseline. status: ok | changed (fixes, new videos or waivers: accept them
    as the new baseline) | nobase | new (a problem that wasn't there before: a regression) | broken (a plan.json
    that can't be read)."""
    import checkall as CA
    state, broken = CA.scan()
    stamp = CA._vocab_stamp()
    out = dict(videos=len(state), beats=sum(v["beats"] for v in state.values()), vocab=stamp,
               totals={k: CA._count(state, k) for k in ("missing", "waived", "warn")},
               broken=[dict(name=n, error=e) for n, e in broken], baseline=None, changes={}, added=[], removed=[],
               new=0, fixed=0)
    base = None
    if os.path.exists(CA.BASELINE):
        try:
            base = json.load(open(CA.BASELINE, encoding="utf8"))
        except ValueError:
            base = None
    if base is not None:
        changes, added, removed = CA.diff(base.get("videos", {}), state)
        bv = base.get("vocab", {})
        out.update(baseline=dict(saved=os.path.getmtime(CA.BASELINE), entries=bv.get("entries", 0),
                                 vocab_changed=bv.get("sha") != stamp["sha"]),
                   changes=changes, removed=removed,
                   added=[dict(name=n, missing=len(state[n]["missing"]), waived=len(state[n]["waived"])) for n in added],
                   new=sum(len(c["new"]) for c in changes.values()), fixed=sum(len(c["fixed"]) for c in changes.values()))
    out["status"] = ("broken" if broken else "new" if out["new"] else "nobase" if base is None else
                     "changed" if out["changes"] or out["added"] or out["removed"] else "ok")
    return out


def save_picture_baseline():
    """checkall --save: the current state becomes 'the way things are'."""
    import checkall as CA
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        CA.cli(save=True)
    return picture_health()


def _parse_setup(text):
    """setup_check.py's '[OK] / [MISSING] / [OPTIONAL] <what>' lines, each with the '-> <fix>' line under it."""
    items = []
    for line in text.splitlines():
        m = _SETUP_LINE.match(line)
        if m:
            items.append(dict(level=m.group(1).lower(), text=m.group(2).strip(), fix=""))
        elif line.strip().startswith("-> ") and items:
            items[-1]["fix"] = line.strip()[3:]
    return items


def setup_health():
    with _setup_lock:
        running = _setup["running"]
    last = None
    if os.path.exists(HEALTH_SETUP):
        try:
            last = json.load(open(HEALTH_SETUP, encoding="utf8"))
        except ValueError:
            last = None
    return dict(running=running, last=last)


def start_setup_check():
    with _setup_lock:
        if _setup["running"]:
            return setup_health()
        _setup["running"] = True

    def run():
        t0 = time.time()
        try:
            p = subprocess.run([sys.executable, os.path.join(ROOT, "setup_check.py")], cwd=ROOT, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=300,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            text, code = (p.stdout or "") + (p.stderr or ""), p.returncode
        except Exception as e:                  # a timeout or a missing Python: report it, never kill the server
            text, code = "setup_check.py did not finish: %s" % e, -1
        items = _parse_setup(text)
        res = dict(at=time.time(), seconds=round(time.time() - t0, 1), code=code, items=items,
                   output=text[-2000:] if code and not any(i["level"] == "missing" for i in items) else "")
        try:
            os.makedirs(os.path.dirname(HEALTH_SETUP), exist_ok=True)
            tmp = HEALTH_SETUP + ".tmp"
            with open(tmp, "w", encoding="utf8") as f:
                json.dump(res, f, indent=1)
            os.replace(tmp, HEALTH_SETUP)
        finally:
            with _setup_lock:
                _setup["running"] = False
    threading.Thread(target=run, daemon=True).start()
    return setup_health()


# ---------------------------------------------------------------- the Studio's Machine room (#22): this PC
# Free space on the drive the project is on, how much of it the video folders and bounce/out take (a walk of every
# frame, so it runs in the background and is kept MACHINE_SIZES_TTL), and setup_check.py's last answers (run again in
# the background once they're a day old, as the Health page's button would). It changes nothing else.
# The same background walk adds up every video for the Storage vault next door (#90): `vault`, one box per video.
MACHINE_SIZES_TTL = 600
SETUP_STALE = 86400
DISK_LOW, DISK_TIGHT = 15e9, 40e9      # red below 15 GB free (two finals' leftovers), amber below 40 GB
_machine = dict(at=0, sizes=None, running=False, vault=None)
_machine_lock = threading.Lock()


def _vault_sizes():
    """The Storage vault's boxes (#90): each video's folder size and what `cleanup` would free from it, the same
    numbers as History (and they refill History's cache, so the two agree)."""
    out, now = [], time.time()
    for n in sorted(video_names()):
        d = video_dir(n)
        if not d:
            continue
        try:
            size, left = CL.folder_size(d), CL.size(CL.targets(d))
        except OSError:
            continue
        _hist_cache[n] = (now, size, left)
        out.append(dict(name=n, size=size, leftovers=left))
    return out


def _machine_sizes():
    try:
        sizes = dict(clips=CL.folder_size(BASES[0]), project=CL.folder_size(BASES[1]),
                     out=CL.folder_size(os.path.join(ROOT, "bounce", "out")))
    except OSError:
        sizes = None
    try:
        vault = _vault_sizes()
    except OSError:
        vault = None
    with _machine_lock:
        _machine.update(at=time.time(), sizes=sizes or _machine["sizes"], running=False,
                        vault=vault if vault is not None else _machine.get("vault"))


def vault_cleaned(name, freed):
    """After a clean-up, take what it freed off the vault's box at once (the next walk confirms it)."""
    with _machine_lock:
        for v in _machine.get("vault") or []:
            if v["name"] == name:
                v["size"] = max(0, v["size"] - freed)
                v["leftovers"] = 0


def _vault_now(vault):
    """The boxes with what can change from one minute to the next: whether the video is finished (out.mp4, without
    it cleanup refuses) and whether it's rendering (cleanup refuses then too: the box is taped shut)."""
    out = []
    for v in vault or []:
        d = video_dir(v["name"])
        if not d:
            continue                                 # deleted since the last walk
        fin = os.path.exists(os.path.join(d, "out.mp4"))
        out.append(dict(v, finished=fin, rendering=bool(v["leftovers"]) and CL.is_rendering(d)))
    return out


def machine():
    with _machine_lock:
        if not _machine["running"] and time.time() - _machine["at"] > MACHINE_SIZES_TTL:
            _machine["running"] = True
            threading.Thread(target=_machine_sizes, daemon=True).start()
        sizes, at, vault = _machine["sizes"], _machine["at"], _machine.get("vault")
    u = shutil.disk_usage(ROOT)
    level = "low" if u.free < DISK_LOW else "tight" if u.free < DISK_TIGHT else "ok"
    st = setup_health()
    last = st["last"]
    if not st["running"] and (not last or time.time() - last.get("at", 0) > SETUP_STALE):
        st = start_setup_check()
    return dict(disk=dict(total=u.total, free=u.free, used=u.used, level=level, low=DISK_LOW, tight=DISK_TIGHT),
                sizes=sizes, sizes_at=at or None, vault=None if vault is None else _vault_now(vault),
                setup=(last or {}).get("items"), setup_at=(last or {}).get("at"),
                setup_running=st["running"])        # whether it's rendering: the Studio's own RENDER


# ---------------------------------------------------------------- notes (the Notes page): my-notes/*.md
# Shown as they are, with search on the page. The one thing the page writes is a new trap: a bullet appended to the
# end of a "## <section>" in staging-issues.md, in the file's own style ("- **Lead.** detail [video, video]",
# wrapped at 118 with a 2-space hanging indent) and its own line endings.
NOTES_DIR = os.path.join(ROOT, "my-notes")
NOTES = [("traps", "staging-issues.md", "Staging traps"), ("works", "what-works.md", "What works"),
         ("roadmap", "roadmap.md", "Roadmap")]
_notes_lock = threading.Lock()


def notes():
    out = []
    for key, fname, title in NOTES:
        p = os.path.join(NOTES_DIR, fname)
        text = read_text(p, 10 ** 6) if os.path.exists(p) else ""
        out.append(dict(key=key, file="my-notes/" + fname, title=title, text=text.replace("\r\n", "\n"),
                        mtime=os.path.getmtime(p) if os.path.exists(p) else None,
                        sections=re.findall(r"(?m)^## +(.+?)\s*$", text)))
    return dict(files=out)


_version = {}


def version_info():
    """The engine's version for the sidebar: the git commit and its date, how many commits the last-fetched
    upstream is ahead (never fetches: that's for the user to ask for), and the GitHub page for the help links.
    A zip install without git reads a VERSION file instead. Worked out once per server start."""
    if _version:
        return _version

    def git(*a):
        try:
            r = subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True, timeout=5)
            return r.stdout.strip() if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""
    commit = git("rev-parse", "--short", "HEAD")
    v = dict(commit=commit, date=git("log", "-1", "--format=%cs") if commit else "", behind=0, web="", version="")
    if commit:
        behind = git("rev-list", "--count", "HEAD..@{u}")
        v["behind"] = int(behind) if behind.isdigit() else 0
        url = git("remote", "get-url", "origin")
        m = re.match(r"^(?:https://github\.com/|git@github\.com:)([\w.\-]+/[\w.\-]+?)(?:\.git)?/?$", url)
        v["web"] = "https://github.com/" + m.group(1) if m else ""
    vf = os.path.join(ROOT, "VERSION")
    if os.path.exists(vf):
        v["version"] = read_text(vf, 200).strip().splitlines()[0][:40] if read_text(vf, 200).strip() else ""
    _version.update(v)
    return _version


NOTE_BACKUPS = os.path.join(NOTES_DIR, ".backups")          # gitignored; the last BACKUPS_KEPT of each file
BACKUPS_KEPT = 5


def save_note(key, text, mtime):
    """The Notes page's Edit: write one notes file in its own line endings, after copying the old one to
    my-notes/.backups/<file>.<time>.md. mtime is the file's time when the page loaded it: if the file changed since
    (the assistant or a new reading wrote to it), nothing is written and the user is told to reload."""
    fname = next((f for k, f, _t in NOTES if k == key), None)
    if not fname:
        raise ValueError("no notes file called %r" % key)
    text = str(text).replace("\r\n", "\n")
    if len(text.encode("utf8")) > 10 ** 6:
        raise ValueError("that's over 1 MB; notes files are kept smaller than that")
    p = os.path.join(NOTES_DIR, fname)
    with _notes_lock:
        exists = os.path.exists(p)
        if exists and (mtime is None or abs(os.path.getmtime(p) - float(mtime)) > 1e-6):   # JSON keeps it exact
            raise ValueError("my-notes/%s changed since this page loaded it (the assistant or a new reading wrote to it). "
                             "Copy your edits, reload the page and try again." % fname)
        raw = ""
        if exists:
            with open(p, encoding="utf8", newline="") as f:
                raw = f.read()
            os.makedirs(NOTE_BACKUPS, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            with open(os.path.join(NOTE_BACKUPS, "%s.%s.md" % (fname[:-3], stamp)), "w", encoding="utf8", newline="") as f:
                f.write(raw)
            olds = sorted(glob.glob(os.path.join(NOTE_BACKUPS, fname[:-3] + ".*.md")))
            for old in olds[:-BACKUPS_KEPT]:
                os.remove(old)
        crlf = raw.count("\r\n")
        nl = "\r\n" if crlf and crlf > raw.count("\n") - crlf else "\n"
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf8", newline="") as f:
            f.write(text.rstrip("\n").replace("\n", nl) + nl)
        os.replace(tmp, p)
    return dict(notes(), saved=key)


def add_trap(section, lead, detail, videos):
    """Append '- **lead** detail [videos]' to the end of '## section' in staging-issues.md."""
    import textwrap
    lead, detail = " ".join(str(lead).split()), " ".join(str(detail).split())
    vids = [v for v in re.split(r"[\s,]+", str(videos)) if v]
    if not lead:
        raise ValueError("write what went wrong first")
    if any(not re.fullmatch(r"[A-Za-z0-9_\-]+", v) for v in vids):
        raise ValueError("video names are letters, numbers and _ only, separated by commas")
    if detail and lead[-1] not in ".:!?":
        lead += ":"
    entry = "- **%s**%s%s" % (lead.replace("**", ""), " " + detail if detail else "",
                              " [%s]" % ", ".join(vids) if vids else "")
    lines = textwrap.wrap(entry, width=118, subsequent_indent="  ", break_long_words=False, break_on_hyphens=False)
    p = os.path.join(NOTES_DIR, "staging-issues.md")
    with _notes_lock:
        with open(p, encoding="utf8", newline="") as f:
            raw = f.read()
        crlf = raw.count("\r\n")
        nl = "\r\n" if crlf > raw.count("\n") - crlf else "\n"  # whichever ending the file mostly uses
        rows = raw.replace("\r\n", "\n").split("\n")
        try:
            start = next(i for i, r in enumerate(rows) if re.fullmatch(r"## +%s\s*" % re.escape(section), r))
        except StopIteration:
            raise ValueError("no section called %r in staging-issues.md" % section)
        end = next((i for i in range(start + 1, len(rows)) if rows[i].startswith("#")), len(rows))
        last = end                                   # after the section's last non-blank line
        while last > start + 1 and not rows[last - 1].strip():
            last -= 1
        rows[last:last] = lines
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf8", newline="") as f:
            f.write(nl.join(rows))
        os.replace(tmp, p)
    return dict(notes(), added=entry)


def health():
    try:
        pic = picture_health()
    except Exception as e:                      # picture_words.json half-saved, etc.: show it on the page
        pic = dict(status="error", error="%s: %s" % (type(e).__name__, e))
    try:                                        # the Moves page vs the engine: every verb / key / look described?
        mv = dict(gaps=MV.undocumented())
    except Exception as e:
        mv = dict(error="%s: %s" % (type(e).__name__, e))
    return dict(picture=pic, setup=setup_health(), moves=mv)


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


# ---------------------------------------------------------------- start, duplicate, rename, delete (#35; video_admin)
_admin_lock = threading.Lock()


def _busy(name):
    """Why a video's folder can't be moved right now (a render or check is using it), or None."""
    job = _render["job"]
    if job and "ended" not in job and job["name"] == name:
        return "it's rendering here (stop it first)"
    if video_dir(name):
        p = progress(name)
        if p.get("active") and not p.get("stalled"):
            return "it's rendering (started outside the dashboard)"
    c = _checks.get(name)
    if c and "ended" not in c:
        return "its check is still running"
    return None


def _forget(name):
    """Drop the caches kept under a name that's gone (its cover and beat pictures are made again on demand)."""
    _hist_cache.pop(name, None)
    _checks.pop(name, None)
    _beat_cache.clear()
    for p in (os.path.join(POSTERS, name + ".jpg"), os.path.join(BEAT_THUMBS, name)):
        try:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p) if os.path.exists(p) else None
        except OSError:
            pass


def admin_info(name):
    """The video page's Duplicate / Rename / Delete dialogs: what's in it, what else names it, a v2 name."""
    return dict(contents=VA.contents(ROOT, name), links=VA.links(ROOT, name), suggest=VA.suggest_name(ROOT, name),
                busy=_busy(name), uploaded="uploaded" in read_ledger().get(name, {}).get("status", "").lower())


def new_video(body):
    idea = body.get("idea")
    idea = idea if isinstance(idea, int) and not isinstance(idea, bool) else None
    with _admin_lock, ID._lock:
        return VA.new_video(ROOT, str(body.get("name", "")), str(body.get("script", "")), idea)


def video_admin(name, body):
    act = body.get("action")
    with _admin_lock:
        if act == "duplicate":
            return VA.duplicate(ROOT, name, str(body.get("to", "")))
        if act not in ("rename", "delete"):
            raise ValueError("bad request")
        why = _busy(name)
        if why:
            raise ValueError("can't %s %s now: %s" % (act, name, why))
        if act == "rename":
            with ID._lock, CH._lock:                 # it rewrites ideas.json and channel-stats.json too
                r = VA.rename(ROOT, name, str(body.get("to", "")))
        else:
            r = VA.delete(ROOT, name)
        _forget(name)
        return r


def bin_action(body):
    act = body.get("action")
    with _admin_lock:
        if act == "restore":
            return VA.restore(ROOT, str(body.get("id", "")))
        if act == "empty":
            return VA.empty_bin(ROOT, str(body["id"]) if body.get("id") else None)
    raise ValueError("bad request")


_checks = {}                       # name -> dict(proc, started, log path); one check per video at a time
_checks_lock = threading.Lock()
CHECK_TIMEOUT = 600


def _check_paths(name):
    d = video_dir(name)
    return os.path.join(d, "check_log.running.txt"), os.path.join(d, "check_log.txt")


def _finish_check(name, job):
    try:
        job["proc"].wait(timeout=max(1, CHECK_TIMEOUT - (time.time() - job["started"])))
    except subprocess.TimeoutExpired:
        job["proc"].kill()
        job["proc"].wait()
        with open(job["running"], "a", encoding="utf8") as f:
            f.write("\ncheck took longer than 10 minutes and was stopped.\n")
    job["file"].close()
    try:
        os.replace(job["running"], job["final"])
    except OSError:
        pass
    job["ended"] = time.time()


def start_check(name):
    """Run `make_video.py check <name>` in the background; its output streams to check_log.running.txt and becomes
    check_log.txt when it ends."""
    with _checks_lock:
        job = _checks.get(name)
        if job and job["proc"].poll() is None:
            return check_status(name)
        running, final = _check_paths(name)
        f = open(running, "w", encoding="utf8")
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf8")
        proc = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "make_video.py"), "check", name], cwd=ROOT,
                                stdout=f, stderr=subprocess.STDOUT, env=env)
        job = _checks[name] = dict(proc=proc, file=f, started=time.time(), running=running, final=final)
        threading.Thread(target=_finish_check, args=(name, job), daemon=True).start()
    return check_status(name)


def check_status(name):
    job = _checks.get(name)
    running = bool(job) and "ended" not in job
    p = job["running"] if running else (job["final"] if job else _check_paths(name)[1])
    text = read_text(p, 2000000) if p and os.path.exists(p) else ""
    return dict(running=running, seconds=int(time.time() - job["started"]) if running else None, output=text,
                beats=len(re.findall(r"^beat\s+\d+ \S+\s+[\d.]+-", text, re.M)))


def parse_check(text):
    """check output -> {beat: [dict(kind=problem|warning|waiver, text)]}, total problems (or None)."""
    per, cur, total = {}, None, None
    for ln in text.splitlines():
        m = re.match(r"^beat\s+(\d+) PICTURE: (.*)", ln)
        if m:
            per.setdefault(int(m.group(1)), []).append(dict(kind="problem", text="picture: " + m.group(2)))
            continue
        m = re.match(r"^beat\s+(\d+) picture (waiver|warning) (.*)", ln)
        if m:
            per.setdefault(int(m.group(1)), []).append(
                dict(kind=m.group(2), text=m.group(3).replace("<- show the user", "").strip()))
            continue
        m = re.match(r"^beat\s+(\d+) \S+\s+[\d.]+-\s*[\d.]+", ln)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r"^\s+- (.*)", ln)
        if m and cur is not None:
            per.setdefault(cur, []).append(dict(kind="problem", text=m.group(1)))
            continue
        m = re.match(r"^(\d+) problem\(s\)", ln.strip())
        if m:
            total = int(m.group(1))
    return per, total


def beat_list(name):
    """Beats with times (tools/beat_info.py), cached until plan.json / timings.json / story.py change."""
    d = video_dir(name)
    if not d or not os.path.exists(os.path.join(d, "story.py")):
        return None, "no story.py yet"
    key = tuple(os.path.getmtime(os.path.join(d, f)) if os.path.exists(os.path.join(d, f)) else 0
                for f in ("plan.json", "timings.json", "story.py"))
    if _beat_cache.get(name, (None,))[0] != key:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "beat_info.py"), d], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf8", errors="replace", timeout=120)
        try:
            _beat_cache[name] = (key, json.loads(r.stdout), None)
        except Exception:
            err = (r.stderr or r.stdout or "").strip().splitlines()
            _beat_cache[name] = (key, None, err[-1] if err else "beat_info failed")
    return _beat_cache[name][1], _beat_cache[name][2]


def beats_detail(name):
    info, err = beat_list(name)
    if not info:
        return dict(error=err)
    d = video_dir(name)
    fdir = os.path.join(d, "frames")
    nframes = len([f for f in os.listdir(fdir) if f.endswith(".png")]) if os.path.isdir(fdir) else 0
    cleaned = nframes == 0                   # after a clean-up: only the saved key-frame JPEGs are left
    if cleaned:
        nframes = sum(b.get("frames", 0) for b in info["beats"])
    fps = info["fps"]
    log = os.path.join(d, "check_log.txt")
    per, total = parse_check(read_text(log)) if os.path.exists(log) else ({}, None)
    plan = os.path.join(d, "plan.json")
    check = None
    if os.path.exists(log):
        check = dict(when=int(os.path.getmtime(log)), total=total,
                     stale=os.path.exists(plan) and os.path.getmtime(plan) > os.path.getmtime(log))
    out = []
    for b in info["beats"]:
        dur = b["t1"] - b["t0"]
        keys = []
        if nframes:
            for u in (0.15, 0.5, 0.85):
                f = min(nframes, max(1, int((b["t0"] + dur * u) * fps) + 1))
                if f not in keys and (not cleaned or os.path.exists(os.path.join(BEAT_THUMBS, name, "%04d.jpg" % f))):
                    keys.append(f)
        sheets = [url_for(p) for p in sorted(glob.glob(os.path.join(d, "segs", str(b["i"]), "sheet_*.jpg")))]
        out.append(dict(b, frames=["/thumb/%s/%d" % (name, f) for f in keys], sheets=sheets,
                        check=per.get(b["i"], [])))
    return dict(beats=out, fps=fps, check=check)


def _render_active(d):
    """A render is under way (or stopped half-way) when segment frames are newer than out.mp4."""
    out = os.path.join(d, "out.mp4")
    out_m = os.path.getmtime(out) if os.path.exists(out) else 0.0
    stop = os.path.join(d, STOP_MARK)            # a render stopped on the dashboard: its half-drawn frames don't count
    since = max(out_m + 1, os.path.getmtime(stop) + 2 if os.path.exists(stop) else 0)
    for fd in glob.glob(os.path.join(d, "segs", "*", "frames")) + [os.path.join(d, "frames")]:
        # cheap filter on the folder time, then confirm with a real frame (folders also change on cleanup)
        if os.path.isdir(fd) and os.path.getmtime(fd) > since:
            for e in os.scandir(fd):
                if e.name.endswith(".png") and e.stat().st_mtime > since:
                    return out_m
    return None


STOP_MARK = "render_stopped.txt"


def progress(name):
    """Render progress from the frame files: per beat done/expected, phase, speed, time left, stalled."""
    d = video_dir(name)
    out_m = _render_active(d) if d else None
    if out_m is None:
        return dict(active=False)
    info, _err = beat_list(name)
    beats = info["beats"] if info else []
    now = time.time()
    done_total = exp_total = finished = 0
    times, newest, per = [], 0.0, []
    for b in beats:
        fd = os.path.join(d, "segs", str(b["i"]), "frames")
        n = 0
        if os.path.isdir(fd):
            for e in os.scandir(fd):
                if e.name.endswith(".png"):
                    m = e.stat().st_mtime
                    if m > out_m + 1:
                        n += 1
                        times.append(m)
        n = min(n, b["frames"])
        per.append(n)
        done_total += n
        exp_total += b["frames"]
        finished += n >= b["frames"]
    joined = 0
    jd = os.path.join(d, "frames")
    if os.path.isdir(jd):
        for e in os.scandir(jd):
            if e.name.endswith(".png") and e.stat().st_mtime > out_m + 1:
                joined += 1
                times.append(e.stat().st_mtime)
    newest = max(times) if times else 0.0
    phase = "rendering beats"
    if joined:
        phase = "joining frames, captions and sound"
    rate = None                                  # frames per second of wall time so far
    if len(times) > 5:
        span = max(times) - min(times)
        rate = len(times) / span if span > 1 else None
    left = None
    if rate and phase == "rendering beats":
        left = int((exp_total - done_total) / rate)
    quiet = int(now - newest) if newest else None
    res = None
    if times:
        try:
            from PIL import Image
            latest = max(glob.glob(os.path.join(d, "segs", "*", "frames", "*.png")), key=os.path.getmtime)
            res = Image.open(latest).size
        except Exception:
            pass
    return dict(active=True, phase=phase, done=done_total, expected=exp_total, beats_done=finished,
                beats=len(beats), per_beat=per, joined=joined, seconds_left=left, quiet=quiet,
                started=min(times) if times else None,
                stalled=quiet is not None and quiet > 180, kind=("final" if res and res[0] >= 1080 else
                                                                  "preview" if res else None))


def beat_thumb(name, frame):
    """270x480 JPEG of frames/NNNN.png (cached in bounce/out/previews/beats/<name>/; after a clean-up only the
    cached key frames are left)."""
    d = video_dir(name)
    src = os.path.join(d, "frames", "%04d.png" % frame) if d else None
    dst = os.path.join(BEAT_THUMBS, name, "%04d.jpg" % frame)
    if not src or not os.path.exists(src):
        return dst if os.path.exists(dst) else None
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        from PIL import Image
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            im = Image.open(src).convert("RGB")
        except OSError:                      # a render is still writing this frame: try again on the next look
            return dst if os.path.exists(dst) else None
        im.thumbnail((270, 480))
        im.save(dst, quality=85)
    return dst


# ---------------------------------------------------------------- the top-down stage editor (plan.json)
#
# The dashboard owns only the numbers you can drag: where someone stands ("place": [x, y, yaw]), where a move goes
# ("to": [x, y]) and the angle a shot looks from ("az"). Everything else in plan.json - every verb, kit and key
# plan_story.py understands - is loaded and written back untouched. plan.json is not in git (bounce/clips/ is
# ignored), so the file it replaces is kept next to it as plan.prev.json (as punchup --apply does), and the stage
# editor also keeps its last STAGE_BACKUPS saves as plan.json.bak1 (newest) .. bak3 for "Undo last save".
# plan.json.undo lists, for each of them, what that save wrote (a sha1), the beat and when: an undo is only allowed
# while plan.json is still exactly what the save wrote, so it never throws away a later change by punchup, the
# assistant or a hand edit. None of these files end in .json, so nothing mistakes them for a plan.

STAGE_MAX = 400.0                      # studs; past this it's a typo, not a stage
STAGE_BACKUPS = 3
_plan_lock = threading.Lock()


def _file_sha(path):
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def _undo_list(p):
    """plan.json.undo, newest first, cut where a backup file is missing: [{"after", "beat", "at"}]."""
    try:
        with open(p + ".undo", encoding="utf8") as f:
            v = json.load(f)
    except (OSError, ValueError):
        return []
    out = []
    for k, e in enumerate(v if isinstance(v, list) else []):
        if k >= STAGE_BACKUPS or not isinstance(e, dict) or not isinstance(e.get("after"), str) \
                or not os.path.exists("%s.bak%d" % (p, k + 1)):
            break
        out.append(e)
    return out


def _write_undo(p, lst):
    if not lst:
        if os.path.exists(p + ".undo"):
            os.remove(p + ".undo")
        return
    tmp = p + ".undo.tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(lst, f, indent=1)
    os.replace(tmp, p + ".undo")


def _stage_undo_info(p):
    """What "Undo last save" would undo right now, or None (nothing kept, or plan.json changed since)."""
    lst = _undo_list(p)
    if not lst or _file_sha(p) != lst[0]["after"]:
        return None
    return dict(beat=lst[0].get("beat"), what=lst[0].get("what"), at=lst[0].get("at"), left=len(lst))


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _xy(v):
    return isinstance(v, list) and len(v) >= 2 and _num(v[0]) and _num(v[1])


def _coord(v):
    if not _num(v) or abs(float(v)) > STAGE_MAX:
        raise ValueError("that position is off the stage")
    return round(float(v), 2)


def _angle(v):
    if v is None:
        return 0.0
    if not _num(v):
        raise ValueError("that angle isn't a number")
    return round(((float(v) + 180.0) % 360.0) - 180.0, 1)


def _json_indent(text):
    """Keep the file's own indent so an edit doesn't reformat the whole plan."""
    m = re.match(r"^\s*\{\r?\n([ \t]+)", text)
    return m.group(1) if m else 1


def _plan(name):
    p = find(name, "plan.json")
    if not p:
        raise ValueError("this video has no plan.json yet")
    return p


def _beat_of(plan, i):
    beats = plan.get("beats") or []
    if not isinstance(i, int) or not 0 <= i < len(beats):
        raise ValueError("there's no beat %s in this video" % i)
    return beats[i] if isinstance(beats[i], dict) else {}


_setgeo_cache = {}
_setgeo_lock = threading.Lock()


def set_plan(name, build=False):
    """A set's dressing as a floor plan (tools/stage_geo.py), cached until its measured geometry changes.

    Measuring needs Blender and takes ~10-30 s, so it only happens when the editor's own button asks for it;
    otherwise an unmeasured set comes back with measured=False and the editor offers to measure it.
    """
    if not re.match(r"^[A-Za-z0-9_\-]+$", name or ""):
        return dict(set=name, measured=False, why="that is not a set name", can_build=False)
    npz = os.path.join(ROOT, "bounce", "out", "setgeo", name[:-6] if name.endswith("_night") else name) + ".npz"
    key = os.path.getmtime(npz) if os.path.exists(npz) else 0
    with _setgeo_lock:                       # one measure at a time: Blender is heavy and the button can be impatient
        if not build and _setgeo_cache.get(name, (None,))[0] == key:
            return _setgeo_cache[name][1]
        cmd = [sys.executable, os.path.join(ROOT, "tools", "stage_geo.py"), name] + (["--build"] if build else [])
        r = None
        try:
            r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8",
                               errors="replace", timeout=300 if build else 60)
            out = json.loads(r.stdout)
        except Exception:                    # noqa: BLE001  (a broken measure must not take the page down)
            err = ((r.stderr if r else "") or "").strip().splitlines()
            out = dict(set=name, measured=False, can_build=not build,
                       why=err[-1] if err else "the set could not be read")
        new = os.path.getmtime(npz) if os.path.exists(npz) else 0
        _setgeo_cache[name] = (new, out)
        return out


def stage_beat(name, i):
    """One beat as the top-down editor sees it: who stands where, where moves go, where shots look from."""
    p = _plan(name)
    plan = json.loads(read_text(p, 10 ** 7))
    b = _beat_of(plan, i)
    place = {}
    for who, v in (b.get("place") or {}).items():
        if isinstance(who, str) and _xy(v):
            place[who] = [float(v[0]), float(v[1]), float(v[2]) if len(v) > 2 and _num(v[2]) else 0.0]
    moves = [dict(i=k, who=x.get("who"), do=x.get("do"), at=x.get("at"), to=[float(x["to"][0]), float(x["to"][1])])
             for k, x in enumerate(b.get("do") or []) if isinstance(x, dict) and _xy(x.get("to"))]
    shots = [dict(i=k, at=s.get("at"), on=s.get("on"), size=s.get("size"), height=s.get("height"), az=float(s["az"]))
             for k, s in enumerate(b.get("shots") or []) if isinstance(s, dict) and _num(s.get("az"))]
    return dict(name=name, beat=i, beats=len(plan.get("beats") or []), set=b.get("set") or "baseplate",
                text=b.get("text") or "", cast=plan.get("cast") or {}, place=place, moves=moves, shots=shots,
                auto_shots=not (b.get("shots") or []), undo=_stage_undo_info(p))


def stage_save(name, i, edits):
    """Apply only the dragged numbers, leaving the rest of plan.json exactly as it was."""
    if not isinstance(edits, list) or not edits:
        raise ValueError("nothing to save")
    if len(edits) > 200:
        raise ValueError("too many changes at once")
    p = _plan(name)
    with _plan_lock:
        text = read_text(p, 10 ** 7)
        plan = json.loads(text)
        b = _beat_of(plan, i)
        for e in edits:
            if not isinstance(e, dict):
                raise ValueError("bad change")
            kind = e.get("kind")
            if kind == "place":
                who, cur = e.get("who"), (b.get("place") or {}).get(e.get("who"))
                if not isinstance(who, str) or not _xy(cur):
                    raise ValueError("nobody called %r stands in this beat any more" % (who,))
                keep = list(cur)
                keep[0], keep[1] = _coord(e.get("x")), _coord(e.get("y"))
                yaw = _angle(e.get("yaw"))
                if len(keep) > 2:
                    keep[2] = yaw
                elif yaw:
                    keep.append(yaw)
                b["place"][who] = keep
            elif kind == "to":
                k, do = e.get("i"), (b.get("do") or [])
                if not isinstance(k, int) or not 0 <= k < len(do) or not isinstance(do[k], dict) \
                        or not _xy(do[k].get("to")):
                    raise ValueError("that move isn't in this beat any more; reload the page")
                to = do[k]["to"]
                to[0], to[1] = _coord(e.get("x")), _coord(e.get("y"))
            elif kind == "az":
                k, sh = e.get("i"), (b.get("shots") or [])
                if not isinstance(k, int) or not 0 <= k < len(sh) or not isinstance(sh[k], dict) \
                        or not _num(sh[k].get("az")):
                    raise ValueError("that shot isn't in this beat any more; reload the page")
                sh[k]["az"] = _angle(e.get("az"))
            else:
                raise ValueError("the stage editor can't change %r" % (kind,))
        _save_plan(p, plan, text, dict(beat=i))
    return stage_beat(name, i)


def _save_plan(p, plan, text, entry):
    """Write plan.json for the dashboard (call with _plan_lock held): the old file kept as plan.prev.json and as
    bak1 of the "Undo last save" chain, with `entry` (beat=i for a staging save, what="settings" for Video settings)
    in plan.json.undo. `text` is the file as it was read, for its indent."""
    shutil.copyfile(p, os.path.join(os.path.dirname(p), "plan.prev.json"))
    # still the plan the last save wrote: its undo history carries on; changed since: start a new one
    undo = _undo_list(p) if _stage_undo_info(p) else []
    for k in range(STAGE_BACKUPS, 1, -1):                # bak2 -> bak3, bak1 -> bak2, then the plan -> bak1
        if os.path.exists("%s.bak%d" % (p, k - 1)):
            os.replace("%s.bak%d" % (p, k - 1), "%s.bak%d" % (p, k))
    shutil.copyfile(p, p + ".bak1")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(plan, f, indent=_json_indent(text), ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, p)
    _write_undo(p, ([dict(entry, after=_file_sha(p), at=time.strftime("%Y-%m-%d %H:%M:%S"))] + undo)
                [:STAGE_BACKUPS])


def stage_undo(name, beat):
    """Put plan.json back as it was before the last Save staging (up to STAGE_BACKUPS saves back). Refused when
    plan.json changed since that save. Returns {stage: beat `beat` as it is now, undone_beat: the beat that save
    changed}."""
    p = _plan(name)
    with _plan_lock:
        lst = _undo_list(p)
        if not lst:
            raise ValueError("there's no Save staging to undo")
        if _file_sha(p) != lst[0]["after"]:
            raise ValueError("plan.json has changed since the last Save staging (punchup, the assistant or a hand "
                             "edit), so undoing it would throw that change away. The plan from before that save is "
                             "still in plan.json.bak1.")
        shutil.copyfile(p, os.path.join(os.path.dirname(p), "plan.prev.json"))   # the undone version, just in case
        tmp = p + ".tmp"
        shutil.copyfile(p + ".bak1", tmp)
        os.replace(tmp, p)
        os.remove(p + ".bak1")
        for k in range(2, STAGE_BACKUPS + 1):            # bak2 -> bak1, bak3 -> bak2
            if os.path.exists("%s.bak%d" % (p, k)):
                os.replace("%s.bak%d" % (p, k), "%s.bak%d" % (p, k - 1))
        _write_undo(p, lst[1:])
    return dict(stage=stage_beat(name, beat) if beat is not None else None, undone_beat=lst[0].get("beat"),
                undone_what=lst[0].get("what"))


# ---------------------------------------------------------------- renders started here (one at a time)

QUALITY = dict(preview=["--res", "540x960", "--samples", "8"],
               final=["--res", "1080x1920", "--samples", "24", "--quality", "final"])
_render = dict(job=None)
_render_lock = threading.Lock()


def redo_info(name):
    """Can one beat be redone on its own? Every other beat needs its frames still on disk at the right count (not
    after a clean-up or a voice change), and the redone beat must match their size. -> dict(ok, quality, reason)"""
    d = video_dir(name)
    info, err = beat_list(name)
    if not info:
        return dict(ok=False, quality=None, reason=err or "no beats yet")
    sample = None
    for b in info["beats"]:
        fd = os.path.join(d, "segs", str(b["i"]), "frames")
        pngs = [e.name for e in os.scandir(fd) if e.name.endswith(".png")] if os.path.isdir(fd) else []
        if len(pngs) != b["frames"] or not os.path.exists(os.path.join(d, "segs", str(b["i"]), "bake.json")):
            return dict(ok=False, quality=None,
                        reason="beat %d has no up-to-date frames (cleaned up, voice changed, or a render stopped "
                               "part-way): make a whole preview first, then single beats can be redone" % b["i"])
        sample = sample or os.path.join(fd, pngs[0])
    try:
        from PIL import Image
        w = Image.open(sample).size[0]
    except Exception:
        w = 540
    if w < 540:                                  # a draft (180x320): a redone beat wouldn't match its neighbours
        return dict(ok=False, quality=None, reason="the frames on disk are from a draft: make a whole preview first, "
                                                   "then single beats can be redone")
    return dict(ok=True, quality="final" if w >= 1080 else "preview", reason="")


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


def _run_render(job, steps):
    log = open(job["log"], "a", encoding="utf8")
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf8")
    extra = dict(creationflags=subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else dict(start_new_session=True)
    rc = 0
    try:
        for cmd in steps:
            if job.get("stopped"):
                break
            job["proc"] = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env, **extra)
            rc = job["proc"].wait()
            if rc:
                break
    except Exception as e:                       # noqa: BLE001  (shown on the page, not lost in a thread)
        log.write("\ncould not start: %s\n" % e)
        rc = -1
    log.close()
    job["rc"] = rc
    if job["kind"] == "compare":                     # a stopped comparison never got to delete its copies (#81)
        for p in glob.glob(os.path.join(BASES[0], "zz_cmp_%s_*" % job["name"])) + glob.glob(
                os.path.join(video_dir(job["name"]) or "", "compare", "*.frames")):
            shutil.rmtree(p, ignore_errors=True)
    if job["kind"] in FINAL_KINDS and not job.get("stopped"):
        _final_verify(job)
    job["ended"] = time.time()


def frames_kept(name):
    """Every beat still has its drawn frames at the right count (not cleaned up, voice not changed): what `post`
    (re-join, captions and mix, no redraw) needs. -> (ok, reason)"""
    d = video_dir(name)
    info, err = beat_list(name)
    if not info:
        return False, err or "no beats yet"
    for b in info["beats"]:
        fd = os.path.join(d, "segs", str(b["i"]), "frames")
        n = sum(e.name.endswith(".png") for e in os.scandir(fd)) if os.path.isdir(fd) else 0
        if n != b["frames"]:
            return False, ("beat %d has no up-to-date frames (cleaned up, voice changed, or a render stopped "
                           "part-way): make a preview first" % b["i"])
    return True, ""


# The build steps the dashboard can start (#33), one at a time, each in the progress box. They start work; none of
# them approves anything. kind -> (label, log name, make_video.py arguments after the video name)
BUILD_STEPS = dict(
    preview=("Whole preview", "preview", ["preview"]),
    draft=("Draft", "draft", ["draft"]),
    final=("Final", "final", ["final"]),
    final_fast=("Final (fast)", "final", ["final", "--fast"]),
    post=("Captions and mix again", "post", ["post"]),
    voice_redo=("New voice (start over)", "voice", ["voice", "--redo"]),
    voice_fit=("New voice (keep the staging)", "voice", ["voice", "--fit"]),
)
BUILD_STEPS["dub"] = ("Dub", "dub", ["dub"])
# The one-shot tools (#26, tools/one_shot.py: each keeps a backup and can be undone): kind -> one_shot tool. Tape
# voice and the music change the sound, so the captions and mix are made again after them when the frames are kept.
ONE_SHOT = dict(tool_camfeel="camfeel", tool_tape="tape", tool_music="music", tool_stills="stills")
ONE_SHOT_POST = ("tape", "music")
ONE_SHOT_UNDO = dict(undo_camfeel="camfeel", undo_tape="tape", undo_music="music")
VOICE_KINDS = ("voice_redo", "voice_fit")
NO_STORY_KINDS = VOICE_KINDS + ("dub",)          # these may start before the video has a plan of its own
FINAL_KINDS = ("final", "final_fast")
BUILD_QUALITY = dict(preview="preview", draft="draft", final="final", final_fast="fast final")   # shown with the job


def build_steps_info(name):
    """What the video page's build buttons may do right now, and why not when they can't."""
    d = video_dir(name)
    has_plan = bool(find(name, "story.py") and find(name, "timings.json") and find(name, "audio/vo.wav"))
    post_ok, post_why = frames_kept(name) if has_plan else (False, "")
    tp = find(name, "timings.json")
    secs = None
    if tp:
        try:
            t = json.load(open(tp, encoding="utf8"))
            secs = round(float(t.get("duration") or (t["times"][-1][1] if t.get("times") else 0)), 1) or None
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            pass
    return dict(render=has_plan, post=post_ok, post_why=post_why, jobs=int(ST.load().get("render_jobs", 3) or 3),
                voice=bool(d and os.path.exists(os.path.join(d, "script.txt"))), has_voice=bool(tp),
                fit=bool(tp and find(name, "audio/vo.wav")), staged=staged(name), seconds=secs,
                prev_voice=bool(d and os.path.isdir(os.path.join(d, VOICE_PREV))),
                tools=OS.status(name) if d and os.path.dirname(d) == OS.CLIPS else None)


VOICE_PREV = "voice_prev"        # <video>/voice_prev/: the voice files from before the dashboard's last voice redo


# ---------------------------------------------------------------- dubs (#33): bounce/tools/dub.py from the page
# A dub is its own video folder, <source>_<lang>, holding beats_<lang>.json (one translated line per source beat and
# the signs' new words, and the voice picked in the Dub box). `make_video.py dub` makes its voice with that voice
# (settings.json is not changed), lines the words up with faster-whisper and stretches the source's staging onto
# them; then it's previewed and finished like any video. Set up once with  python setup_check.py --dub.
DUB_LANG = re.compile(r"^[a-z]{2,3}$")
DUB_VOICE = re.compile(r"^[A-Za-z0-9_\-]{2,80}$")
DUB_SETUP = "dubbing isn't set up yet (faster-whisper lines up the words): run  python setup_check.py --dub"


def _whisper_ready():
    import importlib.util
    return importlib.util.find_spec("faster_whisper") is not None


def _dub_voices(mv, cfg):
    """What the Dub box needs to pick and check a voice: a suggested (provider, voice) per language, the Kokoro
    voices' language letters and the languages Kokoro can read (audio_tools/make_voice.py)."""
    langs = sorted(set(mv.DUB_VOICES["edge"]) | set(mv.DUB_VOICES["kokoro"]))
    return dict(suggest={l: list(mv.suggest_voice(l, cfg)) for l in langs}, kokoro_prefix=mv.KOKORO_PREFIX,
                kokoro_langs=sorted(mv.KOKORO_LANG))


def _dub_file(name):
    d = video_dir(name)
    got = sorted(glob.glob(os.path.join(d, "beats_*.json"))) if d else []
    if not got:
        return None, None
    try:
        return got[0], json.load(open(got[0], encoding="utf8"))
    except (OSError, ValueError):
        return got[0], None


def _source_lines(name):
    """A video's beat lines and its signs' words, from plan.json; None if it can't be dubbed."""
    d = video_dir(name)
    if not d or not all(os.path.exists(os.path.join(d, f)) for f in ("plan.json", "timings.json", "story.py")):
        return None
    try:
        plan = json.load(open(os.path.join(d, "plan.json"), encoding="utf8"))
    except (OSError, ValueError):
        return None
    beats = [str(b.get("text", "")) for b in plan.get("beats", [])]
    signs = []
    for b in plan.get("beats", []):
        for s in b.get("signs", []) or []:
            if isinstance(s, dict) and s.get("text") and s["text"] not in signs:
                signs.append(s["text"])
    return dict(beats=beats, signs=signs) if beats else None


def dub_info(name):
    """The video page's Dub box. A dub folder: its language, source, lines and whether it has been made. A video
    that can be dubbed: its lines and signs, and the dubs it already has. None for neither."""
    voice = ST.load().get("voice") or {}
    prov = voice.get("provider") or "edge"
    mv = _make_voice()
    common = dict(ready=_whisper_ready(), provider=prov,
                  voice=str(voice.get(prov + "_voice") or mv.DEFAULT_VOICE.get(prov, "")).split(" ")[0],
                  voices=_dub_voices(mv, voice))
    path, cfg = _dub_file(name)
    if path:
        cfg = cfg or {}
        src = str(cfg.get("source") or "")
        dv = cfg.get("voice") if isinstance(cfg.get("voice"), dict) else {}
        return dict(common, is_dub=True, source=src, lang=str(cfg.get("lang") or ""), lines=cfg.get("beats") or [],
                    dub_voice=dict(provider=str(dv.get("provider") or ""), voice=str(dv.get("voice") or "")),
                    signs=cfg.get("signs") or {}, src=_source_lines(src) if src in video_names() else None,
                    made=bool(find(name, "timings.json") and find(name, "story.py")))
    src = _source_lines(name)
    if not src:
        return None
    dubs = []
    for n in sorted(video_names()):
        if n.startswith(name + "_"):
            _p, c = _dub_file(n)
            if c and c.get("source") == name:
                dubs.append(dict(name=n, lang=c.get("lang")))
    return dict(common, is_dub=False, source=name, src=src, dubs=dubs)


def save_dub(src, body):
    """Write <src>_<lang>/beats_<lang>.json from the page's form, then start `make_video.py dub` on it. "voice" is
    the voice id that reads it (saved in the file as {"provider", "voice"}; none sent: the one it was made with, or
    make_voice.suggest_voice() for the language). Changed lines or a new voice need a new take: the old one is
    copied to voice_prev/ and set aside, so dub makes a fresh one."""
    info = _source_lines(src)
    if not info or _dub_file(src)[0]:
        raise ValueError("this video can't be dubbed (it needs a plan and word timings, and can't be a dub itself)")
    lang = str(body.get("lang", "")).strip().lower()
    if not DUB_LANG.match(lang):
        raise ValueError("the language is a 2-3 letter code, like es, fr or pt")
    lines = body.get("beats")
    if not isinstance(lines, list) or len(lines) != len(info["beats"]):
        raise ValueError("one translated line per beat (%d)" % len(info["beats"]))
    lines = [re.sub(r"\s+", " ", str(x)).strip() for x in lines]
    if not all(lines) or any(len(x) > 600 for x in lines):
        raise ValueError("every beat needs its translated line (up to 600 characters)")
    signs = body.get("signs") if isinstance(body.get("signs"), dict) else {}
    signs = {k: str(v).strip()[:80] for k, v in signs.items() if k in info["signs"] and str(v).strip()}
    if not _whisper_ready():
        raise ValueError(DUB_SETUP)
    mv = _make_voice()
    want = re.sub(r"\s+\([^()]*\)$", "", str(body.get("voice") or "").strip())   # "id (what it is)" -> "id"
    if want and not DUB_VOICE.match(want):
        raise ValueError("the voice is a voice id, like es-MX-JorgeNeural (letters, digits, - and _)")
    prov = str(body.get("provider") or "").strip() or (mv.guess_provider(want) if want else "")
    if prov and prov not in mv.PROVIDERS:
        raise ValueError("the provider is one of: " + ", ".join(mv.PROVIDERS))
    voice = dict(provider=prov, voice=want) if want else None
    if voice and prov == "kokoro" and not mv.kokoro_lang(lang):
        raise ValueError("the Kokoro voice can't speak '%s': pick an edge voice (like %s)"
                         % (lang, mv.DUB_VOICES["edge"].get(lang, "one from python -m edge_tts --list-voices")))
    dst = "%s_%s" % (src, lang)
    if not NAME_RE.match(dst):
        raise ValueError("can't make a video folder called %s" % dst)
    d = os.path.join(BASES[0], dst)
    if os.path.isdir(d):
        _p, old = _dub_file(dst)
        if not old or old.get("source") != src:
            raise ValueError("%s already exists and isn't a dub of %s" % (dst, src))
        old_voice = old.get("voice") if isinstance(old.get("voice"), dict) else None
        voice = voice or old_voice               # no voice sent: keep the one it was made with
        if (old.get("beats") != lines or (voice and voice != old_voice)) and \
                glob.glob(os.path.join(d, "audio", "vo_raw.*")):
            _keep_voice(d)                       # new words or voice: dub makes a new voice only when there's none
            for f in glob.glob(os.path.join(d, "audio", "vo_raw.*")):
                os.remove(f)
    if not voice and not glob.glob(os.path.join(d, "audio", "vo_raw.*")):   # a voice to make, none picked: one
        voice = dict(zip(("provider", "voice"), mv.suggest_voice(lang, ST.load().get("voice") or {})))  # for the lang
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, "beats_*.json")):
        if os.path.basename(f) != "beats_%s.json" % lang:
            os.remove(f)
    p = os.path.join(d, "beats_%s.json" % lang)
    with open(p + ".tmp", "w", encoding="utf8") as f:
        json.dump(dict(source=src, lang=lang, signs=signs, beats=lines, **({"voice": voice} if voice else {})), f,
                  ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)
    r = start_render(dst, "dub")
    r["dub"] = dst
    return r


def _keep_voice(d):
    """Copy the voice files to <video>/voice_prev/ before a redo: `voice --redo` deletes audio/vo_raw.*, which may be
    the user's own recording, and the old timings are the only way back."""
    keep = os.path.join(d, VOICE_PREV)
    files = glob.glob(os.path.join(d, "audio", "vo_raw.*")) + [os.path.join(d, "audio", "vo.wav"),
                                                               os.path.join(d, "timings.json")]
    files = [f for f in files if os.path.exists(f)]
    if not files:
        return
    if os.path.isdir(keep):
        shutil.rmtree(keep)
    os.makedirs(keep)
    for f in files:
        shutil.copy2(f, os.path.join(keep, os.path.basename(f)))


def _final_verify(job):
    """`final` runs verify itself and exits 1 when the file has problems: keep its result for the Verify box under the
    player (like the button does), and don't call the final "failed" just because verify found something."""
    try:
        text = read_text(job["log"], 400000)
    except OSError:
        return
    at = text.rfind("\nverify ")
    if at < 0:
        return
    block = text[at + 1:]
    m = re.search(r"^(\d+) problem\(s\)", block, re.M)
    if not m:
        return
    block = block[:m.end()] + "\n"
    log = os.path.join(video_dir(job["name"]), "verify_log.txt")
    with open(log + ".tmp", "w", encoding="utf8") as f:
        f.write(block)
    os.replace(log + ".tmp", log)
    job["verify_problems"] = int(m.group(1))
    if job.get("rc") == 1 and int(m.group(1)):
        job["rc"] = 0                            # the video was made; the Verify box shows what's wrong with it


def start_render(name, kind, beat=None, words=None, target=None, compare=None):
    """kind "beat" = re-render one beat at the size its neighbours were drawn at, then re-join, re-caption and re-mix
    (story_render.py --segs); every other kind is a BUILD_STEPS entry run through make_video.py, like the command
    line. voice_fit takes `words` (only those sentences); voice_redo takes `target` seconds."""
    d = video_dir(name)
    with _render_lock:
        job = _render["job"]
        if job and "ended" not in job:
            return dict(error="%s is already rendering here; wait for it or stop it first." % job["name"])
        p = progress(name)
        if p.get("active") and not p.get("stalled"):
            return dict(error="This video is already rendering (started outside the dashboard).")
        if kind == "compare":                        # Compare two looks (#81): throwaway copies, the video untouched
            cm, c = _compare_mod(), compare or {}
            if not compare_info(name)["can"]:
                return dict(error="this video needs a plan, a voice and word timings before it can be compared")
            try:
                import plan_story
                beats = cm.parse_beats(c.get("beats"), len(plan_story.load_clip(d).SEGMENTS))
                over_a, over_b = cm.parse_side(json.dumps(c.get("a") or {})), cm.parse_side(json.dumps(c.get("b") or {}))
            except (ValueError, TypeError) as e:
                return dict(error=str(e))
            if over_a == over_b:
                return dict(error="A and B are the same: change something on one side")
            run = "%d" % beats[0] if len(beats) == 1 else "%d-%d" % (beats[0], beats[-1])
            jobs = str(ST.load().get("render_jobs", 3))
            steps = [[sys.executable, "-u", os.path.join(ROOT, "make_video.py"), "compare", name, "--beats", run,
                      "--a", json.dumps(over_a), "--b", json.dumps(over_b), "--jobs", jobs]]
            label = "Compare %s: %s vs %s" % ("beat " + run if len(beats) == 1 else "beats " + run, cm.label(over_a),
                                              cm.label(over_b))
            logname, quality = "compare", None
        elif kind in ONE_SHOT or kind in ONE_SHOT_UNDO:
            tool = ONE_SHOT.get(kind) or ONE_SHOT_UNDO[kind]
            if os.path.dirname(d or "") != OS.CLIPS:
                return dict(error="the tools work on videos in bounce/clips/")
            if kind in ONE_SHOT:
                ok, why = OS.ready(tool, d)
                if not ok:
                    return dict(error="%s can't run: %s" % (OS.TOOLS[tool]["label"], why))
                label = OS.TOOLS[tool]["label"]
            else:
                t = OS.status(name)[tool]
                if not t.get("undo"):
                    return dict(error=t.get("undo_why") or "there's nothing to undo")
                label = "Undo " + OS.TOOLS[tool]["label"].lower()
            steps = [[sys.executable, "-u", os.path.join(ROOT, "tools", "one_shot.py"),
                      "run" if kind in ONE_SHOT else "undo", tool, name]]
            if tool in ONE_SHOT_POST and frames_kept(name)[0]:   # the new sound goes into the video, no redraw
                steps.append([sys.executable, "-u", os.path.join(ROOT, "make_video.py"), "post", name])
                out = os.path.join(d, "out.mp4")
                if os.path.exists(out):
                    shutil.copy2(out, os.path.join(d, "out_prev.mp4"))
            logname, quality = "tools", None
        elif kind in BUILD_STEPS:
            label, quality, args = BUILD_STEPS[kind]
            args = list(args)
            info = build_steps_info(name)
            if kind in VOICE_KINDS and not info["voice"]:
                return dict(error="there's no script.txt for this video yet")
            if kind == "voice_fit":
                if not info["fit"]:
                    return dict(error="voice --fit needs a voice and word timings already: start over instead")
                words = [w for w in (words or []) if re.match(r"^[\w'\-]{1,40}$", w)][:20]
                if words:
                    args += ["--words"] + words
                    label += ": " + ", ".join(words)
            if kind == "voice_redo" and target is not None:
                if not 10 <= target <= 300:
                    return dict(error="the length must be 10-300 seconds")
                args += ["--target", "%g" % target]
            if kind == "dub":
                if not _dub_file(name)[1]:
                    return dict(error="this video isn't a dub (no readable beats_<lang>.json)")
                if not _whisper_ready():
                    return dict(error=DUB_SETUP)
            elif kind not in VOICE_KINDS and not info["render"]:
                return dict(error="this video needs a plan, a voice and word timings before it can render")
            if kind == "post" and not info["post"]:
                return dict(error=info["post_why"])
            steps = [[sys.executable, "-u", os.path.join(ROOT, "make_video.py"), args[0], name] + args[1:]]
            if kind == "voice_fit" and info["post"]:     # the new voice goes into the video: captions and mix again
                steps.append([sys.executable, "-u", os.path.join(ROOT, "make_video.py"), "post", name])
            if kind == "post":
                out = os.path.join(d, "out.mp4")
                if os.path.exists(out):          # make_video.py keeps out_prev.mp4 only for renders; post too
                    shutil.copy2(out, os.path.join(d, "out_prev.mp4"))
            if kind == "voice_redo":
                _keep_voice(d)
            logname, quality = quality, BUILD_QUALITY.get(kind)
        else:
            info, _err = beat_list(name)
            if not info or not isinstance(beat, int) or not 0 <= beat < len(info["beats"]):
                return dict(error="no such beat")
            r = redo_info(name)
            if not r["ok"]:
                return dict(error=r["reason"])
            quality, label = r["quality"], "Beat %d" % beat
            out = os.path.join(d, "out.mp4")
            if os.path.exists(out):              # keep the last version for "Compare with the previous version"
                shutil.copy2(out, os.path.join(d, "out_prev.mp4"))
            jobs = str(ST.load().get("render_jobs", 3))
            steps = [[sys.executable, "-u", os.path.join(ROOT, "bounce", "tools", "story_render.py"), d,
                      "--segs", str(beat), "--jobs", jobs] + QUALITY[quality]]
            if quality == "preview":
                steps.append([sys.executable, "-u", os.path.join(ROOT, "bounce", "tools", "frame_qc.py"), d])
            logname = quality
        logp = os.path.join(d, "%s_log.txt" % logname)
        with open(logp, "w", encoding="utf8") as f:
            f.write("%s%s, started from the dashboard %s\n\n" % (label, " (%s quality)" % quality if quality else "",
                                                                 time.strftime("%Y-%m-%d %H:%M")))
        job = dict(name=name, kind=kind, beat=beat, quality=quality, label=label, started=time.time(), log=logp)
        _render["job"] = job
        threading.Thread(target=_run_render, args=(job, steps), daemon=True).start()
    return render_status()


def stop_render():
    job = _render["job"]
    if job and "ended" not in job:
        job["stopped"] = True
        if job.get("proc"):
            _kill_tree(job["proc"])
        d = video_dir(job["name"])
        if d and job["kind"] != "compare":           # a comparison draws no frames in the video itself
            with open(os.path.join(d, STOP_MARK), "w", encoding="utf8") as f:
                f.write("A render was stopped from the dashboard at %s; frames older than this file are leftovers.\n"
                        % time.strftime("%Y-%m-%d %H:%M:%S"))
    return render_status()


def render_status():
    job = _render["job"]
    if not job:
        return dict(job=None)
    running = "ended" not in job
    return dict(job=dict(name=job["name"], kind=job["kind"], beat=job["beat"], quality=job["quality"],
                         label=job["label"], running=running, stopped=bool(job.get("stopped")), rc=job.get("rc"),
                         seconds=int((time.time() if running else job["ended"]) - job["started"]),
                         ended=job.get("ended"), verify_problems=job.get("verify_problems"),
                         log=tail(job["log"], 30) if os.path.exists(job["log"]) else ""))


# ---------------------------------------------------------------- settings page (settings.json; never keys.env)

VOICE_FIELDS = ("provider", "speed", "pitch", "edge_voice", "kokoro_voice", "elevenlabs_voice", "stability", "style")
KEY_NAMES = (("ELEVENLABS_API_KEY", "ElevenLabs (the best voices)"), ("ROBLOX_API_KEY", "Roblox (catalog clothes and items)"))


def _make_voice():
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice
    return make_voice


CAPTION_MODES = ("word", "group", "caps_top", "lower_mid")        # settings / plan "captions" (story_render.py)
# settings "gpu_backend": what Blender's --gpu-backend accepts ("" = Blender's own choice; metal is macOS only)
GPU_BACKENDS = ("", "opengl", "vulkan") + (("metal",) if sys.platform == "darwin" else ())
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def getting_started():
    """Home's "Getting started" card: settings.json "getting_started" if set, else on except at advanced."""
    v = ST.load().get("getting_started")
    return v if isinstance(v, bool) else ST.level() != "advanced"      # beginner and intermediate (#41)


CROWD_PY = os.path.join(ROOT, "bounce", "moves", "crowd.py")


def crowd_shared():
    """crowd.py SHARED, read from the source (importing crowd pulls in the whole moves kit)."""
    import ast
    for node in ast.parse(open(CROWD_PY, encoding="utf8").read()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "SHARED" for t in node.targets):
            return list(ast.literal_eval(node.value))
    return []


def is_character(name):
    """Same rule as crowd.is_character: both of a character's files exist (so a stray json like picks.json isn't one)."""
    return (bool(NAME_RE.match(name or "")) and os.path.exists(os.path.join(ROOT, "avatars_classic", name + ".json"))
            and os.path.exists(os.path.join(ROOT, "assets", "avatars_classic", name, "avatar.json")))


def crowd_payload(cfg):
    """Settings > Crowd: every character, whether it's in the shared crowd, and your own "crowd_extras" (only real
    characters outside the shared list, as crowd.py uses them)."""
    shared = crowd_shared()
    names = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "avatars_classic", "*.json")))
    chars = []
    for n in names:
        if is_character(n):
            p = AP.character_picture(n)
            chars.append(dict(name=n, shared=n in shared, pic=url_for(p) if p else ""))
    mine = cfg.get("crowd_extras") if isinstance(cfg.get("crowd_extras"), list) else []
    ok = {c["name"] for c in chars if not c["shared"]}
    return chars, ",".join(sorted({n for n in mine if n in ok}))


def theme_locks():
    """{theme: what's still needed} for the earned themes not earned yet (progress.py THEME_UNLOCKS). Empty with the
    Golden Lantern switch off: then every theme is open. The theme you're wearing stays yours even if it locks again
    (a ledger row edited back, say)."""
    if not ST.flag("gamify"):
        return {}
    try:
        import progress as PG
        themes = PG.compute()["themes"]
    except Exception:                            # noqa: BLE001  (a broken notes file mustn't lock the Settings page)
        return {}
    return {k: v["left"] for k, v in themes.items() if not v["earned"]}


def settings_payload():
    cfg, mv = ST.load(), _make_voice()
    crowd_chars, crowd_mine = crowd_payload(cfg)
    voice = cfg.get("voice") or {}
    vals = {k: voice.get(k) for k in VOICE_FIELDS}
    vals.update(blender=cfg.get("blender") or "", render_jobs=cfg.get("render_jobs", 3), level=ST.level(),
                theme=ST.theme(), music=str(cfg.get("music") or "library"), clear=bool(voice.get("clear")),
                captions=str(cfg.get("captions") or "word"), caption_color=str(cfg.get("caption_color") or ""),
                watermark=str(cfg.get("watermark") or ""), music_db=str(cfg.get("music_db", 21)),
                gpu_backend=str(cfg.get("gpu_backend") or ""),
                gamify=ST.flag("gamify"), unlock_sound=ST.flag("unlock_sound"), getting_started=getting_started(),
                numbers_reminder=ST.flag("numbers_reminder"),
                platforms=",".join(CH.platforms(cfg)),
                loudness=str(cfg.get("loudness") or "standard"), crowd_extras=crowd_mine,
                upload=dict(UP.clean_defaults({}), **(cfg.get("upload") if isinstance(cfg.get("upload"), dict) else {})))
    return dict(values=vals, providers=list(mv.PROVIDERS), levels=list(ST.LEVELS), themes=list(ST.THEMES),
                theme_locks=theme_locks(),
                caption_modes=list(CAPTION_MODES), gpu_backends=list(GPU_BACKENDS),
                music_tracks=music_tracks(), crowd=crowd_chars,
                cpus=os.cpu_count() or 4,
                voices={p: [v.split(" ", 1) if " " in v else [v, ""] for v in lst if not v.startswith("...")]
                        for p, lst in mv.SOME_VOICES.items()},
                kokoro_ready=mv.kokoro_ready(), blender_found=ST.blender_exe(required=False) or "",
                keys=[dict(name=n, label=lbl, set=bool(ST.key(n))) for n, lbl in KEY_NAMES])


VOICE_ID = re.compile(r"^[A-Za-z0-9_\-]{1,80}$")
MUSIC_MODES = ("library", "bed", "upbeat", "musicbox", "off")       # settings.json "music" (audio_tools/mix.py), else a track path
MUSIC_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac")


def music_tracks():
    d = os.path.join(ROOT, "assets", "music")
    return sorted("assets/music/" + f for f in os.listdir(d) if f.lower().endswith(MUSIC_EXT)) if os.path.isdir(d) else []


PREVIEW_SETS = ("school_front", "park", "town_square", "bakery_street", "baseplate")    # the first with a picture


def caption_preview(mode, color="", mark=""):
    """A 540x960 JPEG of one frame with the captions drawn by the real code (bounce/tools/post.py), over a set's
    preview picture: what Settings > Captions shows for each style."""
    from PIL import Image
    sys.path.insert(0, os.path.join(ROOT, "bounce", "tools"))
    import post
    W, H = 540, 960
    bg = next((p for p in (os.path.join(AP.SETS_OUT, s + "_front.jpg") for s in PREVIEW_SETS) if os.path.exists(p)),
              None)
    if bg:
        im = Image.open(bg).convert("RGB")
        k = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)))
        x, y = (im.width - W) // 2, (im.height - H) // 2
        img = im.crop((x, y, x + W, y + H)).convert("RGBA")
    else:                                        # no set pictures yet: a plain sky over grass
        img = Image.new("RGBA", (W, H), (120, 180, 230, 255))
        img.paste((96, 170, 84, 255), (0, int(H * 0.62), W, H))
    if mark:
        post._draw_watermark(img, mark)
    if mode == "group":
        live = [[0.0, 3.0, "nobody saw it", "group", [("nobody", 0.0, None), ("saw", 0.4, None), ("it", 0.9, None)]]]
        t = 0.6                                  # "saw" is the word being said
    else:
        style = {"caps_top": "word_top", "lower_mid": "word_low"}.get(mode, "word")
        live = [[0.0, 3.0, "NOBODY" if mode == "caps_top" else "nobody", style]]
        t = 1.0                                  # after the pop-in
    post._draw_caps(img, live, t, 30, post._hex(color))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=88)
    return buf.getvalue()


LOOK_KEYS = ("captions", "caption_color", "watermark", "music", "music_db", "loudness")


def clean_look(body):
    """The look and sound fields both Settings (settings.json, every video) and a video's Video settings (its
    plan.json) can set, checked the same way: {key: clean value} for the ones in body."""
    top = {}
    if "music" in body:
        m = str(body["music"]).strip()
        if m not in MUSIC_MODES:
            p = m if os.path.isabs(m) else os.path.join(ROOT, m)
            if not (m.lower().endswith(MUSIC_EXT) and os.path.isfile(p)):
                raise ValueError("music must be library, bed, upbeat, musicbox, off or a music file that exists")
        top["music"] = m
    if "loudness" in body:                      # the final loudness pass (audio_tools/mix.py)
        if body["loudness"] not in ("standard", "dynamic"):
            raise ValueError("loudness must be standard or dynamic")
        top["loudness"] = body["loudness"]
    if "captions" in body:
        if body["captions"] not in CAPTION_MODES:
            raise ValueError("captions must be word, group, caps_top or lower_mid")
        top["captions"] = body["captions"]
    if "caption_color" in body:                 # "" = white
        c = str(body["caption_color"]).strip()
        if c and not HEX.match(c):
            raise ValueError('the caption colour must look like "#FFE600"')
        top["caption_color"] = c.upper()
    if "watermark" in body:                     # "" = no watermark
        w = " ".join(str(body["watermark"]).split())
        if len(w) > 40:
            raise ValueError("the watermark can be 40 characters at most")
        top["watermark"] = w
    if "music_db" in body:                      # dB under the voice, or "off"
        m = str(body["music_db"]).strip().lower()
        if m != "off":
            try:
                n = int(float(m))
            except ValueError:
                raise ValueError('the music level is a number of dB, or "off"')
            if not 6 <= n <= 40:
                raise ValueError("the music level must be between 6 and 40 dB under the voice")
            m = n
        top["music_db"] = m
    return top


def save_settings(body):
    """Check every field the page sent, then write only those (settings.update keeps everything else)."""
    voice, top = {}, {}
    mv = _make_voice()
    if "provider" in body:
        if body["provider"] not in mv.PROVIDERS:
            raise ValueError("unknown voice provider")
        voice["provider"] = body["provider"]
    for k in ("speed", "pitch"):
        if k in body:
            try:
                x = round(float(body[k]), 3)
            except (TypeError, ValueError):
                raise ValueError("%s must be a number" % k)
            if not 0.5 <= x <= 2.0:
                raise ValueError("%s must be between 0.5 and 2" % k)
            voice[k] = x
    for k in ("stability", "style"):            # ElevenLabs only (ypv6wbr4mt-a11y's fork)
        if k in body:
            try:
                x = round(float(body[k]), 3)
            except (TypeError, ValueError):
                raise ValueError("%s must be a number" % k)
            if not 0.0 <= x <= 1.0:
                raise ValueError("%s must be between 0 and 1" % k)
            voice[k] = x
    for k in ("edge_voice", "kokoro_voice", "elevenlabs_voice"):
        if k in body:
            if not VOICE_ID.match(str(body[k])):
                raise ValueError("%s: a voice name is letters, numbers, - and _ only" % k.split("_")[0])
            voice[k] = str(body[k])
    if "render_jobs" in body:
        try:
            n = int(body["render_jobs"])
        except (TypeError, ValueError):
            raise ValueError("render jobs must be a whole number")
        if not 1 <= n <= 32:
            raise ValueError("render jobs must be between 1 and 32")
        top["render_jobs"] = n
    if "blender" in body:
        b = str(body["blender"]).strip().strip('"')
        if b and not os.path.isfile(b):
            raise ValueError("no Blender program at that path (leave it empty to find Blender automatically)")
        top["blender"] = b
    if "level" in body:
        if body["level"] not in ST.LEVELS:
            raise ValueError("unknown level")
        top["level"] = body["level"]
    top.update(clean_look(body))                # music, loudness, captions, caption colour, watermark, music level
    if "theme" in body:
        if body["theme"] not in ST.THEMES:
            raise ValueError("unknown theme")
        locked = theme_locks() if body["theme"] != ST.theme() else {}
        if body["theme"] in locked:
            raise ValueError("that theme isn't earned yet: " + locked[body["theme"]])
        top["theme"] = body["theme"]
    for k in ("gamify", "unlock_sound", "getting_started", "numbers_reminder"):   # switch, chime, first steps
        if k in body:
            if not isinstance(body[k], bool):
                raise ValueError("%s must be true or false" % k)
            top[k] = body[k]
    if "upload" in body:                        # the Upload panel's suggestions (tools/upload.py)
        top["upload"] = UP.clean_defaults(body["upload"])
    if "platforms" in body:                     # where you post: "youtube", "tiktok", "youtube,tiktok", ...
        p = [x.strip() for x in str(body["platforms"]).split(",") if x.strip()]
        if not p or any(x not in CH.PLATFORMS for x in p) or len(set(p)) != len(p):
            raise ValueError("platforms must be youtube, tiktok or both")
        top["platforms"] = p
    if "crowd_extras" in body:                  # your own characters in the background crowd (bounce/moves/crowd.py)
        c = body["crowd_extras"]
        c = c if isinstance(c, list) else [x for x in str(c).split(",")]
        c = sorted({str(x).strip() for x in c if str(x).strip()})
        shared = set(crowd_shared())
        bad = [n for n in c if n in shared or not is_character(n)]
        if bad:
            raise ValueError("not a character you can add to the crowd: " + ", ".join(bad[:5]))
        top["crowd_extras"] = c
    if "clear" in body:                         # voice "clear": the less-boom EQ (audio_tools/make_voice.py)
        voice["clear"] = bool(body["clear"]) and str(body["clear"]).lower() not in ("false", "0", "")
    if "gpu_backend" in body:
        g = str(body["gpu_backend"]).strip().lower()
        if g not in GPU_BACKENDS:
            raise ValueError("unknown GPU backend")
        top["gpu_backend"] = g
    if voice:
        top["voice"] = voice
    if top:
        ST.update(top)
    return settings_payload()


# ---------------------------------------------------------------- a video's own settings and script (#34)
# The video page's Video settings box writes the plan.json top-level fields the renderer reads before settings.json
# (bounce/tools/story_render.py, post.py, audio_tools/mix.py): the LOOK_KEYS (checked by clean_look, like Settings),
# "highlights" ({"gold": [...], "red": [...]}: those words in capitals) and "outfit" ({role: ["scarf:#c0392b",
# "boots"]}, worn the whole video; a beat's own "outfit" still adds to it). A field set to null goes back to the
# default. Saves go through _save_plan, so "Undo last save" (shared with the stage editor) can take one back.
OUTFIT_KINDS = ("scarf", "hat", "boots", "skates")       # bounce/render/proplib.py outfit_parts; scarf / hat take a colour
HL_WORD = re.compile(r"^[\w'\-]{1,30}$")


def _look_defaults():
    cfg = ST.load()
    return dict(captions=str(cfg.get("captions") or "word"), caption_color=str(cfg.get("caption_color") or ""),
                watermark=str(cfg.get("watermark") or ""), music=str(cfg.get("music") or "library"),
                music_db=str(cfg.get("music_db", 21)), loudness=str(cfg.get("loudness") or "standard"))


def plan_music(plan):
    """#99: the beats that change the music, [dict(beat, to, fade)] from plan.json's beat "music" keys."""
    out = []
    for i, b in enumerate(plan.get("beats") or []):
        m = b.get("music") if isinstance(b, dict) else None
        if isinstance(m, str):
            m = {"to": m}
        if isinstance(m, dict) and isinstance(m.get("to"), str):
            out.append(dict(beat=i, to=m["to"], fade=m.get("fade", 0.6)))
    return out


def music_sections(name, beats=None):
    """#99: what music plays from when, for the video page: [dict(t, label, beat, planned)]. From mix.json once the
    sound was mixed with the changes (exact times), else from plan.json at each changing beat's start (planned).
    [] when the music never changes."""
    p = find(name, "plan.json")
    try:
        plan = json.loads(read_text(p, 10 ** 7)) if p else {}
    except ValueError:
        plan = {}
    ch = plan_music(plan)
    if not ch:
        return []
    mj = find(name, "mix.json")
    try:
        mixed = json.load(open(mj, encoding="utf8")).get("music_changes") if mj else None
    except (OSError, ValueError, AttributeError):
        mixed = None
    starts = [b.get("t0") for b in ((beats or {}).get("beats") or [])]
    if mixed and len(mixed) >= 1:
        return [dict(t=t, label=lbl, beat=None, planned=False) for t, lbl in mixed]
    out = [dict(t=0.0, label="the video's music", beat=None, planned=True)]
    for c in ch:
        t = starts[c["beat"]] if c["beat"] < len(starts) and starts[c["beat"]] is not None else None
        if t is not None and t < 0.05:
            out[0] = dict(t=0.0, label=c["to"], beat=c["beat"], planned=True)
        else:
            out.append(dict(t=t, label=c["to"], beat=c["beat"], planned=True))
    return out


def video_settings(name):
    """The Video settings box: each field's value in plan.json (None = the default) and the default it falls back
    to, the highlights, the outfits by cast role, the script's words (to check highlights against) and the undo."""
    p = find(name, "plan.json")
    if not p:
        return None
    try:
        plan = json.loads(read_text(p, 10 ** 7))
    except ValueError:
        return dict(error="plan.json can't be read (a typo in it?)")
    hl = plan.get("highlights") if isinstance(plan.get("highlights"), dict) else {}
    outfit = plan.get("outfit") if isinstance(plan.get("outfit"), dict) else {}
    words = []
    tp = find(name, "timings.json")
    if tp:
        try:
            words = sorted({w.lower().strip('".,!?;:¿¡') for w in json.load(open(tp, encoding="utf8"))["words"]} - {""})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    own_music = sorted(os.path.basename(x) for x in glob.glob(os.path.join(os.path.dirname(p), "audio", "music.*")))
    return dict(values={k: plan.get(k) for k in LOOK_KEYS}, defaults=_look_defaults(), music_changes=plan_music(plan),
                highlights=dict(gold=list(hl.get("gold") or []), red=list(hl.get("red") or [])),
                outfit={r: list(outfit.get(r) or []) for r in (plan.get("cast") or {})},
                other_outfit=sorted(set(outfit) - set(plan.get("cast") or {})), words=words,
                tracks=music_tracks(), own_music=own_music, frames=frames_kept(name)[0],
                undo=_stage_undo_info(p))


def _clean_outfit(o, roles):
    if not isinstance(o, dict):
        raise ValueError("outfit must be {role: [things to wear]}")
    out = {}
    for role, items in o.items():
        if role not in roles:
            raise ValueError("%r isn't in this video's cast" % (role,))
        if not isinstance(items, list):
            raise ValueError("%s: a list of things to wear" % role)
        clean = []
        for it in items:
            kind, _, arg = str(it).strip().partition(":")
            if kind not in OUTFIT_KINDS:
                raise ValueError("%s: %r isn't something to wear (%s)" % (role, kind, ", ".join(OUTFIT_KINDS)))
            if arg and (kind not in ("scarf", "hat") or not HEX.match(arg)):
                raise ValueError('%s: only the scarf and hat take a colour, like "scarf:#C0392B"' % role)
            if any(c.partition(":")[0] == kind for c in clean):
                raise ValueError("%s wears two of %s" % (role, kind))
            clean.append(kind + (":" + arg.upper() if arg else ""))
        if {"boots", "skates"} <= {c.partition(":")[0] for c in clean}:
            raise ValueError("%s can't wear boots and skates at once" % role)
        if clean:
            out[role] = clean
    return out


def save_video_settings(name, body):
    """body: {"set": {key: value, or null for the default}} for the LOOK_KEYS, "highlights" and "outfit"; only
    what's in it changes. Returns video_settings plus "changed" and "next" (what to run to see it)."""
    want = body.get("set")
    if not isinstance(want, dict) or not want:
        raise ValueError("nothing to save")
    fields = LOOK_KEYS + ("highlights", "outfit")
    p = _plan(name)
    with _plan_lock:
        text = read_text(p, 10 ** 7)
        plan = json.loads(text)
        same = lambda v: json.dumps(v, sort_keys=True)   # noqa: E731
        before = {k: same(plan.get(k)) for k in fields}
        look = clean_look({k: v for k, v in want.items() if k in LOOK_KEYS and v is not None})
        for k in LOOK_KEYS:
            if k in want:
                if want[k] is None:
                    plan.pop(k, None)
                else:
                    plan[k] = look[k]
        if "highlights" in want:
            h = want["highlights"]
            if h is None:
                plan.pop("highlights", None)
            else:
                if not isinstance(h, dict) or set(h) - {"gold", "red"}:
                    raise ValueError('highlights must be {"gold": [...], "red": [...]}')
                clean = {}
                for style in ("gold", "red"):
                    ws = [str(w).strip().lower() for w in (h.get(style) or []) if str(w).strip()]
                    bad = [w for w in ws if not HL_WORD.match(w)]
                    if bad:
                        raise ValueError("a highlight is one word, not %r" % bad[0])
                    if ws:
                        clean[style] = list(dict.fromkeys(ws))[:40]
                both = set(clean.get("gold", [])) & set(clean.get("red", []))
                if both:
                    raise ValueError("%r can't be gold and red at once" % sorted(both)[0])
                if clean:
                    plan["highlights"] = clean
                else:
                    plan.pop("highlights", None)
        if "outfit" in want:
            o = want["outfit"]
            keep = {r: v for r, v in (plan.get("outfit") or {}).items() if r not in (plan.get("cast") or {})}
            clean = dict(keep, **_clean_outfit(o or {}, set(plan.get("cast") or {})))   # roles not in the cast stay
            if clean:
                plan["outfit"] = clean
            else:
                plan.pop("outfit", None)
        changed = [k for k in fields if same(plan.get(k)) != before[k]]
        if changed:
            _save_plan(p, plan, text, dict(what="settings", keys=changed))
    r = video_settings(name)
    r["changed"] = changed
    r["next"] = ("preview" if "outfit" in changed else "post") if changed else None
    return r


SCRIPT_MAX = 20000


def save_script(name, text, mtime):
    """Write a video's script.txt from the video page (the old one kept as script.prev.txt), then run scriptcheck on
    it. mtime is the file's time when the page loaded it: if it changed since, nothing is written (like save_note).
    Says whether a voice or a plan already exists, since both were made from the old words."""
    d = video_dir(name)
    if not d:
        raise ValueError("no such video")
    text = str(text or "").replace("\r\n", "\n").strip() + "\n"
    if len(text) > SCRIPT_MAX:
        raise ValueError("the script can be %d characters at most" % SCRIPT_MAX)
    if not text.strip():
        raise ValueError("the script is empty")
    p = find(name, "script.txt") or os.path.join(d, "script.txt")
    with _plan_lock:
        if os.path.exists(p):
            if mtime is None or abs(os.path.getmtime(p) - float(mtime)) > 1e-6:
                raise ValueError("script.txt changed since this page loaded it (the assistant or another tab?): "
                                 "reload the page to see it, then make your change again")
            if read_text(p) == text:
                return dict(saved=False, mtime=os.path.getmtime(p), scriptcheck=tool_result(name, "scriptcheck"))
            shutil.copy2(p, os.path.join(os.path.dirname(p), "script.prev.txt"))
        with open(p + ".tmp", "w", encoding="utf8", newline="\n") as f:
            f.write(text)
        os.replace(p + ".tmp", p)
    r = run_tool(name, "scriptcheck")
    return dict(saved=True, mtime=os.path.getmtime(p), scriptcheck=r, voice=bool(find(name, "timings.json")),
                plan=bool(find(name, "plan.json")))


def caption_times(name):
    """The caption word editor's data (#28, tools/captime.py): words, times, guessed, mtime, undo, plus the voice's
    URL and whether "Captions & mix again" (post) can run, or error."""
    tp, vo = find(name, "timings.json"), find(name, "audio/vo.wav")
    if name not in video_names() or not tp or not vo:
        return dict(error="this video has no voice with word times yet")
    if os.path.dirname(tp) != video_dir(name):
        return dict(error="this video's word times aren't in its own folder")
    try:
        r = CT.load(os.path.dirname(tp))
    except (OSError, ValueError) as e:
        return dict(error="timings.json doesn't read: %s" % e)
    info = build_steps_info(name)
    r.update(voice=url_for(vo), post=info["post"], post_why=info["post_why"])
    return r


def save_caption_times(name, body, undo=False):
    tp = find(name, "timings.json")
    if not tp or os.path.dirname(tp) != video_dir(name):
        raise ValueError("this video's word times aren't in its own folder")
    # A beat starts at its first word (plan_story.py _time_beats), so moving that word changes the beat's length:
    # the frames drawn no longer fit and post can't reuse them. post_before says whether it could before the save.
    before = build_steps_info(name)["post"]
    with _plan_lock:
        s = CT.undo(os.path.dirname(tp)) if undo else CT.save(os.path.dirname(tp), body.get("changes"), body.get("mtime"))
    r = caption_times(name)
    r.update(moved=s.get("moved", []), unguessed=s.get("unguessed", []), undone=undo, post_before=before)
    return r


def script_lab(body):
    """The script lab (#32): scriptcheck.check() on text that isn't saved anywhere, for the page to show as you type.
    body: text, target (seconds, or None = the video's "length:" line, else as long as it reads), video (optional:
    the video it was opened from; its voice's real word times count only while the text is still its script.txt).
    Writes nothing: no log, no work log. Also gives each sentence's start time and the windows the page marks."""
    text = str(body.get("text") or "").replace("\r\n", "\n")
    if len(text) > SCRIPT_MAX:
        raise ValueError("the script can be %d characters at most" % SCRIPT_MAX)
    target, timings, from_doc = body.get("target"), None, False
    if target is not None:
        try:
            target = float(target)
        except (TypeError, ValueError):
            raise ValueError("the length must be a number of seconds") from None
        if not 10 <= target <= 300:
            raise ValueError("the length must be between 10 and 300 seconds")
    video = body.get("video")
    if video and video in video_names():
        try:
            _where, saved, doc_target, tp = SCK.load(video)
        except (OSError, ValueError):
            saved, doc_target, tp = "", None, None
        if target is None and doc_target:
            target, from_doc = doc_target, True
        sp = find(video, "script.txt")              # the voice's times: only a voice made from these very words
        if tp and saved.strip() == text.strip() and (not sp or os.path.getmtime(tp) >= os.path.getmtime(sp)):
            timings = tp
    res, info = SCK.check(text, target, timings)
    lines = [dict(level=lv, what=w, detail=d) for lv, w, d in res]
    ss = SCK.sentences(text)
    at, _real = SCK._clock(info["words"], timings)
    sents, n = [], 0
    for s in ss:
        c = len(SCK.words(s))
        sents.append(dict(text=s, words=c, at=round(at(n) if info["real_times"] else n / SCK.WPS, 1)))
        n += c
    goal = info["target"]
    return dict(lines=lines, info=info, from_doc=from_doc, budget=SCK.budget(goal), wps=SCK.WPS, sentences=sents,
                fails=sum(x["level"] == "FAIL" for x in lines), warns=sum(x["level"] == "WARN" for x in lines),
                looks=sum(x["level"] == "LOOK" for x in lines),
                limits=dict(first_max=SCK.FIRST_MAX, sent_max=SCK.SENT_MAX, sent_long=SCK.SENT_LONG,
                            danger_by=round(SCK.danger_by(goal), 1),
                            reveal=list(SCK.REVEAL_AIM), hook_secs=3))


# ---------------------------------------------------------------- server

class Handler(BaseHTTPRequestHandler):
    server_version = "TownDashboard"

    def log_message(self, fmt, *args):  # keep the terminal quiet
        pass

    def handle(self):
        try:
            super().handle()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass  # the browser hung up mid-request (normal when switching pages quickly): no traceback

    def _host_ok(self):
        # refuse DNS-rebinding: only answer requests addressed to this machine
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        if host in ("127.0.0.1", "localhost", "::1"):
            return True
        if LAN_MODE:  # --lan: also answer requests addressed to a private (home network) IP
            import ipaddress
            try:
                return ipaddress.ip_address(host).is_private
            except ValueError:
                return False
        return False

    def _send(self, code, body, ctype="text/plain; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj):
        self._send(200, json.dumps(obj), "application/json")

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, "forbidden")
        path = unquote(urlparse(self.path).path)
        if path == "/":                              # the saved theme goes in before the first paint (no flash)
            t = ST.theme()                               # and Golden Lantern's switch and chime. Auto: the
            page = read_text(PAGE_FILE, 10 ** 7).replace(    # script after <body> picks light or dark first
                'data-look="studio_dark"', 'data-look="%s" data-pref="%s" data-gamify="%s" data-chime="%s" data-level="%s"' % (
                    ST.AUTO["dark"] if t == "auto" else t, t,
                    "on" if ST.flag("gamify") else "off", "on" if ST.flag("unlock_sound") else "off", ST.level()), 1)
            return self._send(200, page, "text/html; charset=utf-8")
        if path in FONTS and os.path.isfile(FONTS[path]):
            with open(FONTS[path], "rb") as f:
                return self._send(200, f.read(), "font/ttf")
        if path in STATIC:
            p = os.path.join(os.path.dirname(os.path.abspath(__file__)), path.lstrip("/"))
            return self._send(200, read_text(p, 10 ** 7), STATIC[path] + "; charset=utf-8")
        if path.startswith("/dash/"):
            full = os.path.realpath(os.path.join(DASH, path[len("/dash/"):]))
            if not full.startswith(os.path.realpath(DASH) + os.sep) or not full.endswith((".js", ".json")) \
                    or not os.path.isfile(full):
                return self._send(404, "not found")
            return self._send(200, read_text(full, 10 ** 7), "application/json; charset=utf-8" if full.endswith(".json")
                              else "text/javascript; charset=utf-8")       # .json: Home's splashes.json (#97)
        if path.startswith("/vendor/"):
            full = os.path.realpath(os.path.join(VENDOR, path[len("/vendor/"):]))
            if not full.startswith(os.path.realpath(VENDOR) + os.sep) or not os.path.isfile(full):
                return self._send(404, "not found")
            with open(full, "rb") as f:
                return self._send(200, f.read(), "text/javascript; charset=utf-8" if full.endswith(".js")
                                  else "text/plain; charset=utf-8")
        m = SET3D_RE.match(path)                     # /api/set3d/<set> or /api/set3d/<set>@<look slug>
        if m:
            refresh_catalogues()
            try:
                return self._json(set3d_status(m.group(1)))
            except ValueError as e:
                return self._send(404, str(e))
        if path == "/api/videos":
            ledger = read_ledger()
            vids = sorted((summary(n, ledger) for n in video_names()), key=lambda v: -v["changed"])
            return self._json(vids)
        if path == "/api/assets":
            return self._json(assets())
        if path == "/api/spec":                      # ?kind=creatures|props&spec=bunny:brown:lop (#95)
            q = parse_qs(urlparse(self.path).query)
            try:
                return self._json(spec_info(q.get("kind", [""])[0], q.get("spec", [""])[0]))
            except ValueError as e:
                return self._json(dict(error=str(e)))
        if path == "/api/previews":
            return self._json(previews_status())
        if path == "/api/character":                   # what the New character form can pick from
            return self._json(character_form())
        if path == "/api/history":
            return self._json(history())
        if path == "/api/machine":                      # the Studio's Machine room: disk, folder sizes, setup
            return self._json(machine())
        if path == "/api/screening":                    # the Studio's Screening room: every video's comparisons (#92)
            return self._json(screening())
        if path == "/api/planning":                     # the Studio's Planning office: what's coming (#91)
            return self._json(planning())
        if path == "/api/bin":                          # History's bin: deleted videos, to restore or empty
            return self._json(dict(items=VA.bin_list(ROOT)))
        if path == "/api/newname":                      # the New video form: is this name free? (+ an idea's slug)
            q = parse_qs(urlparse(self.path).query)
            n = q.get("name", [""])[0]
            try:
                return self._json(dict(name=VA.check_name(ROOT, n, new=True), ok=True))
            except ValueError as e:
                return self._json(dict(name=n, ok=False, error=str(e)))
        m = re.match(r"^/api/videoadmin/([A-Za-z0-9_\-]+)$", path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            return self._json(admin_info(m.group(1)))
        if path == "/api/progress-summary":             # Golden Lantern: tools/progress.py, worked out fresh
            import progress as PG                        # (/api/progress/<name> is a render's progress)
            q = parse_qs(urlparse(self.path).query)
            if q.get("year"):
                try:
                    y = int(q["year"][0])
                except ValueError:
                    return self._send(400, "year must be a number")
                return self._json(year_payload(y))
            PG.seed_start()                              # once per install: first steps done go on quietly
            PG.settle_challenges()                       # this week's challenge holds all week
            r = PG.compute()
            up = any(x["key"] == "upload" and x["done"] for x in r["start"]["steps"])
            r["start"]["show"] = getting_started() and not up    # Home's card, until the first upload
            return self._json(r)
        m = re.match(r"^/api/captions/([A-Za-z0-9_\-]+)$", path)   # #28: the caption word editor
        if m:
            return self._json(caption_times(m.group(1)))
        if path == "/api/ideas":
            return self._json(ideas_payload())
        if path == "/api/ideas/stills":                # the idea stills job (#42): progress, log, how many to draw
            return self._json(stills_status())
        if path == "/api/agents":                       # the real team, for the Studio's workers
            return self._json(dict(agents=agents()))
        if path == "/api/credits":                      # the Studio's wall of fame, from CREDITS.md
            return self._json(dict(credits=credits()))
        if path == "/api/agent-work":                   # which agents' files just changed: busy in the Studio
            return self._json(dict(work=agent_work(), busy_for=BUSY_FOR))
        if path == "/api/home":
            return self._json(home())
        if path == "/api/health":
            return self._json(health())
        if path == "/api/notes":
            return self._json(notes())
        if path == "/api/version":                     # the sidebar's version line and help links
            return self._json(version_info())
        if path == "/api/channel":
            return self._json(channel_payload())
        if path == "/api/moves":
            return self._json(moves_payload())
        m = re.match(r"^/api/check/([A-Za-z0-9_\-]+)$", path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            return self._json(check_status(m.group(1)))
        m = re.match(r"^/api/progress/([A-Za-z0-9_\-]+)$", path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            p = progress(m.group(1))
            job = render_status()["job"]
            p["job"] = job if job and job["name"] == m.group(1) else None
            return self._json(p)
        if path == "/api/render":
            return self._json(render_status())
        if path == "/api/settings":
            return self._json(settings_payload())
        if path == "/api/caption-preview":           # ?mode=word|group|caps_top|lower_mid&color=%23FFE600&mark=...
            q = parse_qs(urlparse(self.path).query)
            mode, color = (q.get("mode") or ["word"])[0], (q.get("color") or [""])[0]
            mark = " ".join((q.get("mark") or [""])[0].split())[:40]
            if mode not in CAPTION_MODES or (color and not HEX.match(color)):
                return self._send(400, "bad caption preview")
            return self._send(200, caption_preview(mode, color, mark), "image/jpeg")
        m = re.match(r"^/api/stage/([A-Za-z0-9_\-]+)/(\d+)$", path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            try:
                return self._json(stage_beat(m.group(1), int(m.group(2))))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/setgeo/([A-Za-z0-9_\-]+)$", path)
        if m:
            return self._json(set_plan(m.group(1)))
        m = re.match(r"^/api/video/([A-Za-z0-9_\-]+)$", path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            return self._json(detail(m.group(1), read_ledger()))
        if path.startswith("/file/"):
            return self._file(path[len("/file/"):])
        m = re.match(r"^/poster/([A-Za-z0-9_\-]+)$", path)
        if m and m.group(1) in video_names():
            p = poster(m.group(1))
            if p:
                return self._file(os.path.relpath(p, ROOT))
        m = re.match(r"^/thumb/([A-Za-z0-9_\-]+)/(\d+)$", path)
        if m and m.group(1) in video_names():
            p = beat_thumb(m.group(1), int(m.group(2)))
            if p:
                return self._file(os.path.relpath(p, ROOT))
        self._send(404, "not found")

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, "forbidden")
        # a custom header forces a CORS preflight, so other websites can't trigger this
        if self.headers.get("X-Dashboard") != "1":
            return self._send(403, "forbidden")
        path = urlparse(self.path).path
        if path == "/api/previews":                  # {} = draw what's missing; {kind} = that kind's missing ones;
                                                     # {kind, name} = redraw one asset
            body = self._body()
            if body is None:
                return
            try:
                return self._json(start_previews(body.get("kind"), body.get("name")))
            except ValueError as e:
                return self._json(dict(error=str(e)))
        if path == "/api/orbit":                     # {kind, spec}: the 8-view sheet (Assets > Try a spec, #95)
            body = self._body()
            if body is None:
                return
            try:
                return self._json(start_orbit(body.get("kind"), body.get("spec") or ""))
            except ValueError as e:
                return self._json(dict(error=str(e)))
        if path == "/api/previews/clear":            # delete every drawn picture (Assets > Delete pictures)
            return self._json(clear_previews())
        if path == "/api/character":                 # make a character, then draw its pictures (like Redraw)
            body = self._body(8192)
            if body is None:
                return
            try:
                return self._json(make_character(body))
            except ValueError as e:
                return self._json(dict(error=str(e)))
        m = SET3D_RE.match(unquote(path))           # (a look's "@" comes in as %40)
        if m:                                        # {} = build if missing or out of date; {force: true} = rebuild
            body = self._body()
            if body is None:
                return
            refresh_catalogues()
            try:
                return self._json(start_set3d(m.group(1), bool(body.get("force"))))
            except ValueError as e:
                return self._send(404, str(e))
        if path == "/api/settings":
            body = self._body()
            if body is None:
                return
            try:
                return self._json(save_settings(body))
            except ValueError as e:
                return self._json(dict(error=str(e)))
        if path == "/api/render-stop":
            return self._json(stop_render())
        if path == "/api/health/setup":                # run setup_check.py (look only) in the background
            return self._json(start_setup_check())
        if path == "/api/health/baseline":             # checkall --save: accept today's picture check as the baseline
            return self._json(save_picture_baseline())
        if path == "/api/notes/trap":                  # {section, lead, detail, videos}: a new staging trap
            body = self._body()
            if body is None:
                return
            try:
                return self._json(add_trap(str(body.get("section", "")), body.get("lead", ""),
                                           body.get("detail", ""), body.get("videos", "")))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        if path == "/api/notes/save":                  # {key, text, mtime}: the Notes page's Edit
            body = self._body(limit=1100000)
            if body is None:
                return
            try:
                return self._json(save_note(str(body.get("key", "")), body.get("text", ""), body.get("mtime")))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        if path == "/api/progress-break":              # {week, on}: plan a break this week or next, or take it back
            import datetime
            import progress as PG
            body = self._body()
            if body is None:
                return
            today = datetime.date.today()
            ok_weeks = (PG.week_of(today), PG.week_of(today + datetime.timedelta(days=7)))
            wk = str(body.get("week", ""))
            if wk not in ok_weeks:
                return self._json(dict(error="a break can be planned for this week or next (%s or %s)" % ok_weeks))
            try:
                (PG.mark_break if body.get("on", True) else PG.unmark_break)(wk)
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
            return self._json(dict(ok=True))
        if path == "/api/challenge-reroll":            # swap this week's challenge, once a week
            import progress as PG
            if self._body() is None:
                return
            try:
                c = PG.reroll()
            except ValueError as e:
                return self._json(dict(error=str(e)))
            return self._json(dict(ok=True, challenge=c))
        if path == "/api/progress-seen":               # {ids: [...]}: the Studio celebrated these unlocks
            import progress as PG
            body = self._body()
            if body is None:
                return
            ids = body.get("ids")
            if not isinstance(ids, list):
                return self._json(dict(error="ids should be a list"))
            earned = {u["id"]: u for u in PG.compute()["unlocks"]}
            fresh = [i for i in ids if isinstance(i, str) and i in earned and earned[i]["new"]]
            if fresh:
                PG.mark_seen(fresh)
            return self._json(dict(ok=True, seen=fresh))
        if path == "/api/channel":                     # {action: add | hook | delete, name, ...}
            body = self._body()
            if body is None:
                return
            name, act = str(body.get("name", "")), body.get("action")
            if name not in video_names() and name not in read_ledger():
                return self._json(dict(error="no video called %r" % name))
            try:
                if act == "add":                 # the length for TikTok's watch time comes from timings.json here
                    data = CH.add_reading(name, body.get("date"), body.get("views"), body.get("stayed"),
                                          body.get("retention"), str(body.get("source", "")), str(body.get("note", "")),
                                          bool(body.get("to_works")), str(body.get("platform") or "youtube"),
                                          body.get("watch"), body.get("full"), video_length(name)[0],
                                          CH.platforms(ST.load()))
                elif act == "platforms":         # where the video went
                    data = CH.set_platforms(name, body.get("platforms"))
                elif act == "hook":
                    data = CH.set_hook(name, str(body.get("hook", "")))
                elif act == "delete" and isinstance(body.get("index"), int):
                    data = CH.delete_reading(name, body["index"])
                else:
                    return self._send(400, "bad request")
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
            return self._json(channel_payload(data))
        if path == "/api/ideas/stills":                # {id} = draw that idea's still again; {} = every one missing
            body = self._body()
            if body is None:
                return
            iid = body.get("id")
            try:
                return self._json(start_stills(iid if isinstance(iid, int) and not isinstance(iid, bool) else None))
            except ValueError as e:
                return self._json(dict(stills_status(), error=str(e)))
        if path == "/api/ideas/stills-stop":
            return self._json(stop_stills())
        if path == "/api/ideas/make":                  # {id, name}: "Make this" (#42), never over an existing video
            body = self._body()
            if body is None:
                return
            try:
                return self._json(make_from_idea(body))
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                return self._json(dict(error=str(e)))
        if path == "/api/videos/new":                # {name, script, idea?}: make_video.py new, then link the idea
            body = self._body(131072)
            if body is None:
                return
            try:
                return self._json(new_video(body))
            except (ValueError, OSError, subprocess.SubprocessError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/videoadmin/([A-Za-z0-9_\-]+)$", path)
        if m:                                        # {action: duplicate|rename (to), delete}
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            try:
                return self._json(video_admin(m.group(1), body))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        if path == "/api/bin":                       # {action: restore (id) | empty (id = just that one)}
            body = self._body()
            if body is None:
                return
            try:
                return self._json(bin_action(body))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/dub/([A-Za-z0-9_\-]+)$", path)
        if m:                                        # {lang, beats, signs, voice}: save the dub, then make it
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            body = self._body(262144)
            if body is None:
                return
            try:
                return self._json(save_dub(m.group(1), body))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/compare/([A-Za-z0-9_\-]+)$", path)
        if m:                                            # delete a comparison (#81); making one goes through /api/render
            if m.group(1) not in video_names() or not video_dir(m.group(1)):
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            if body.get("action") != "delete":
                return self._send(400, "bad request")
            try:
                return self._json(delete_compare(m.group(1), body.get("id")))
            except ValueError as e:
                return self._send(400, str(e))
        m = re.match(r"^/api/render/([A-Za-z0-9_\-]+)$", path)
        if m:
            if m.group(1) not in video_names() or not video_dir(m.group(1)):
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            kind = body.get("kind")
            if kind == "compare":                        # Compare two looks (#81): checks what it needs itself
                return self._json(start_render(m.group(1), "compare", compare=body))
            tool = kind in ONE_SHOT or kind in ONE_SHOT_UNDO      # these check what they need themselves
            if kind != "beat" and kind not in BUILD_STEPS and not tool:
                return self._send(400, "bad request")
            if kind not in NO_STORY_KINDS and not tool and not find(m.group(1), "story.py"):
                return self._send(404, "no such video")
            beat, words, target = body.get("beat"), body.get("words"), body.get("target")
            words = [str(w) for w in words] if isinstance(words, list) else None
            target = float(target) if isinstance(target, (int, float)) and not isinstance(target, bool) else None
            return self._json(start_render(m.group(1), kind, beat if isinstance(beat, int) else None, words, target))
        if path == "/api/ideas":
            body = self._body()
            if body is None:
                return
            act, iid = body.get("action"), body.get("id")
            isint = lambda v: isinstance(v, int) and not isinstance(v, bool)
            if act == "add" and str(body.get("title", "")).strip():
                spark = body.get("spark")                # grown from a spark (#102)
                try:
                    ID.add(str(body["title"]), str(body.get("rule", "")), str(body.get("notes", "")), source="you",
                           spark=spark if isint(spark) else None,
                           **{k: str(body[k]) for k in (*ID.FIELD_KEYS, "for") if k in body})
                except ValueError as e:                  # a "for" that isn't a date or a season (#80), a used spark
                    return self._send(400, str(e))
            elif act in ("spark", "spark_drop", "spark_back", "spark_link", "spark_unlink"):   # the Sparks inbox
                idea = body.get("idea")
                try:
                    if act == "spark":
                        ID.add_spark(body.get("text") if isinstance(body.get("text"), str) else "")
                    elif not isint(iid):
                        raise ValueError("which spark?")
                    elif act in ("spark_drop", "spark_back"):
                        ID.drop_spark(iid, back=act == "spark_back")
                    elif not isint(idea):
                        raise ValueError("which idea?")
                    else:
                        ID.link_spark(iid, idea, on=act == "spark_link")
                except ValueError as e:
                    return self._send(400, str(e))
            elif act == "update" and isinstance(iid, int):
                try:
                    ID.update(iid, **{k: str(body[k]) for k in ("title", "rule", "notes", "status", "video", "for",
                                                                 *ID.FIELD_KEYS) if k in body})
                except ValueError as e:
                    return self._send(400, str(e))
            elif act == "delete" and isinstance(iid, int):
                ID.delete(iid)
            elif act == "pitch":                         # Pitch me ideas (#42): a request the assistant picks up
                like, spark = body.get("like"), body.get("spark")
                try:
                    ID.request_pitch(body.get("count", 3),          # request_pitch checks it: a whole number, 1-10
                                     str(body.get("theme") or ""),
                                     like if isint(like) else None,
                                     spark if isint(spark) else None)  # Pitch from this spark (#102)
                except ValueError as e:
                    return self._send(400, str(e))
            elif act in ("pitch_cancel", "pitch_seen") and isinstance(iid, int):
                try:
                    ID.set_request(iid, "cancelled" if act == "pitch_cancel" else "seen")
                except ValueError as e:
                    return self._send(400, str(e))
            elif act == "ref" and isinstance(iid, int):
                try:
                    ID.add_ref(iid, str(body.get("url", "")), str(body.get("title", "")))
                except ValueError as e:
                    return self._send(400, str(e))
            elif act == "unref" and isinstance(iid, int):
                ID.remove_ref(iid, str(body.get("url", "")))
            elif act in ("score", "gate", "needs", "confirm") and isinstance(iid, int):   # the pitch card (#42): always
                try:                                                             # the user's own answer
                    if act == "score":
                        v = body.get("v")
                        ID.set_score(iid, body.get("q"), v if isinstance(v, int) and not isinstance(v, bool)
                                     else None if v is None else -1, str(body.get("note") or ""), by="user")
                    elif act == "gate":
                        ID.set_gate(iid, str(body.get("gate", "")), body.get("v"), str(body.get("note") or ""),
                                    by="user")
                    elif act == "needs":
                        ID.set_needs(iid, body.get("text"), by="user")
                    else:
                        ID.confirm(iid)
                except (TypeError, ValueError) as e:
                    return self._send(400, str(e))
            else:
                return self._send(400, "bad request")
            return self._json(ideas_payload())
        m = re.match(r"^/api/score/([A-Za-z0-9_\-]+)$", path)
        if m:
            doc = plan_doc(m.group(1))
            if m.group(1) not in video_names() or not doc:
                return self._send(404, "no planning doc for that video")
            body = self._body()
            if body is None:
                return
            n, s = body.get("n"), body.get("score")
            if not isinstance(n, int) or (s is not None and s not in (0, 1, 2)):
                return self._send(400, "bad request")
            try:
                note = body.get("note")
                return self._json(SC.set_score(doc, n, s, None if note is None else str(note)))
            except ValueError as e:
                return self._send(400, str(e))
        m = re.match(r"^/api/(cleanup|upload)/([A-Za-z0-9_\-]+)$", path)
        if m:
            name = m.group(2)
            if name not in video_names():
                return self._send(404, "no such video")
            d = video_dir(name)
            if m.group(1) == "cleanup":
                try:
                    freed = CL.clean(d)
                except RuntimeError as e:
                    return self._json(dict(error=str(e)))
                _hist_cache.pop(name, None)
                vault_cleaned(name, freed)
                return self._json(dict(freed=freed))
            body = self._body()
            if body is None:
                return
            try:
                act = body.get("action")
                if act == "save":
                    UP.save(d, body.get("title", ""), body.get("description", ""), body.get("tags", ""),
                            body.get("tiktok_caption"))
                elif act == "status":            # the ledger's status: uploaded or scheduled for a date, + a note
                    if body.get("platforms") is not None:
                        CH.set_platforms(name, body.get("platforms"))
                    st = UP.set_status(name, str(body.get("kind", "")), body.get("date"), str(body.get("note", "")),
                                       str(body.get("title") or name))
                    return self._json(dict(ok=True, status=st))
                elif act == "thumb":             # frame + title (tools/thumbnail.py); t None = the saved frame
                    t = body.get("t")
                    TH.make(d, name, None if t is None else "auto" if t == "auto" else float(t),
                            str(body.get("text", "")),
                            body.get("pos") or None, body.get("accent") or None, body.get("zoom") or None)
                elif act == "picks":             # the best frames as small finished thumbnails to choose from
                    best = TH.picks(d, name, str(body.get("text", "")), body.get("pos") or None,
                                    body.get("accent") or None, body.get("zoom") or None)
                    return self._json(dict(picks=[dict(t=c["t"], who=c.get("who"), face=c.get("face"),
                                                       url=url_for(c["path"])) for c in best]))
                elif act == "uploaded":
                    if body.get("platforms") is not None:   # the ticks for where it went, saved first
                        CH.set_platforms(name, body.get("platforms"))
                    UP.mark_uploaded(name, str(body.get("title", name)))
                else:
                    return self._send(400, "bad request")
            except (RuntimeError, ValueError) as e:
                return self._json(dict(error=str(e)))
            return self._json(dict(ok=True))
        if path == "/api/scriptlab":                      # #32: the script lab's live check (writes nothing)
            body = self._body()
            if body is None:
                return
            try:
                return self._json(script_lab(body))
            except ValueError as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/captions/([A-Za-z0-9_\-]+)(/undo)?$", path)   # #28: save or undo caption word times
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            try:
                return self._json(save_caption_times(m.group(1), body, undo=bool(m.group(2))))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/(video-settings|script)/([A-Za-z0-9_\-]+)(/undo)?$", path)   # #34: Video settings, script
        if m and not (m.group(1) == "script" and m.group(3)):
            if m.group(2) not in video_names():
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            try:
                if m.group(3):                                   # Video settings' Undo: the shared "Undo last save"
                    stage_undo(m.group(2), None)
                    return self._json(video_settings(m.group(2)))
                if m.group(1) == "script":
                    return self._json(save_script(m.group(2), body.get("text"), body.get("mtime")))
                return self._json(save_video_settings(m.group(2), body))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/stage/([A-Za-z0-9_\-]+)/(\d+)/undo$", path)   # "Undo last save"; the number is the
        if m:                                                                # beat on screen, to send back fresh
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            try:
                return self._json(stage_undo(m.group(1), int(m.group(2))))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/stage/([A-Za-z0-9_\-]+)/(\d+)$", path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            try:
                return self._json(stage_save(m.group(1), int(m.group(2)), body.get("edits")))
            except (ValueError, OSError) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/setgeo/([A-Za-z0-9_\-]+)$", path)
        if m:                                # the editor's "measure this set" button: the one place Blender is run
            return self._json(set_plan(m.group(1), build=True))
        m = re.match(r"^/api/review/([A-Za-z0-9_\-]+)$", urlparse(self.path).path)
        if m:
            if m.group(1) not in video_names():
                return self._send(404, "no such video")
            body = self._body()
            if body is None:
                return
            d, act = review_dir(m.group(1)), body.get("action")
            stages = [k for k, _ in RV.STAGES]
            beat = body.get("beat")
            beat = int(beat) if isinstance(beat, (int, float)) or (isinstance(beat, str) and beat.isdigit()) else None
            stage = body.get("stage") if body.get("stage") in stages else None
            t = body.get("t")                       # the moment in the video the player was paused at, in seconds
            try:
                t = None if t is None else max(0.0, float(t))
            except (TypeError, ValueError):
                return self._send(400, "bad time")
            if act == "add" and str(body.get("text", "")).strip():
                r = RV.add_note(d, str(body["text"]), beat=beat, stage=stage, t=t)
            elif act in ("done", "open") and isinstance(body.get("id"), int):
                r = RV.set_status(d, body["id"], act)
            elif act == "delete" and isinstance(body.get("id"), int):
                r = RV.delete_note(d, body["id"])
            elif act in ("approve", "unapprove") and stage:
                r = RV.approve(d, stage, act == "approve")
            elif act == "unskip" and stage:                 # "show me anyway": a stop checked for you waits again
                r = RV.skip(d, stage, on=False)
            else:
                return self._send(400, "bad request")
            return self._json(r)
        m = re.match(r"^/api/pacing/([A-Za-z0-9_\-]+)$", urlparse(self.path).path)
        if m:
            if m.group(1) not in video_names() or not pacing_info(m.group(1))["can"]:
                return self._send(404, "no such video, or it has no plan.json + timings.json yet")
            return self._json(run_pacing(m.group(1)))
        m = re.match(r"^/api/fewercuts/([A-Za-z0-9_\-]+)$", urlparse(self.path).path)
        if m:                                            # Fewer cuts (#79): a preview, or apply with the same options
            body = self._body()
            if body is None:
                return
            if m.group(1) not in video_names() or not pacing_info(m.group(1))["can"]:
                return self._send(404, "no such video, or it has no plan.json + timings.json yet")
            return self._json(run_fewercuts(m.group(1), body.get("apply") is True, body.get("two_shots") is True))
        m = re.match(r"^/api/(scriptcheck|verify)/([A-Za-z0-9_\-]+)$", urlparse(self.path).path)
        if m:                                            # the Script check and Verify buttons: report, never approve
            if m.group(2) not in video_names():
                return self._send(404, "no such video")
            try:
                return self._json(run_tool(m.group(2), m.group(1)))
            except (ValueError, OSError, subprocess.TimeoutExpired) as e:
                return self._json(dict(error=str(e)))
        m = re.match(r"^/api/check/([A-Za-z0-9_\-]+)$", urlparse(self.path).path)
        if not m or m.group(1) not in video_names():
            return self._send(404, "no such video")
        self._json(start_check(m.group(1)))

    def _body(self, limit=65536):
        """JSON request body (max 64 KB unless a route allows more); None after sending an error."""
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            self._send(413, "too big")
            return None
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            self._send(400, "bad json")
            return None
        if not isinstance(body, dict):
            self._send(400, "bad json")
            return None
        return body

    def _file(self, rel):
        full = os.path.realpath(os.path.join(ROOT, rel))
        allowed = [os.path.realpath(b) + os.sep for b in FILE_ROOTS]
        if not any(full.startswith(a) for a in allowed) or not os.path.isfile(full):
            return self._send(404, "not found")
        size = os.path.getsize(full)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)$", rng or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:  # suffix range: last N bytes
                start = max(0, size - int(m.group(2)))
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with open(full, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass  # the browser stopped loading (normal when scrubbing video)


LAN_MODE = False


def serve(port=8765, open_browser=True, lan=False):
    global LAN_MODE
    LAN_MODE = lan
    refresh_catalogues()                 # note the asset sources' times, to reload them when they change
    ST.seed_notes()                      # blank personal notes (ledger, channel stats...) when missing
    httpd = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), Handler)
    url = "http://127.0.0.1:%d/" % port
    print("Dashboard running at " + url)
    if lan:
        print("LAN mode: reachable from other devices on this network (no login). Use a trusted network only.")
    print("Leave this window open while you use it. Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true", help="don't open the browser")
    ap.add_argument("--lan", action="store_true", help="also listen on the home network (for testing on a phone)")
    a = ap.parse_args()
    serve(a.port, not a.no_open, a.lan)
