"""A video's own pages: the Videos list (summary, stages, cover pictures), the video page (detail, its beats and
key-frame thumbnails, a render's progress, the stops waiting for you), start / duplicate / rename / bin a video
(tools/video_admin.py), the scorecard, clean-up and upload, review notes, and their routes."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

from dashsrv.common import (
    BASES, BEAT_THUMBS, POSTERS, ROOT, find, find_all, plan_doc, read_ledger, read_text, review_dir, tail, url_for,
    video_dir, video_names)
from dashsrv import prefs, render, studio, tools_runs
import review as RV
import cleanup as CL
import ideas as ID
import upload as UP
import srt as SRT
import scorecard as SC
import thumbnail as TH
import channel as CH
import video_admin as VA
import settings as ST


_poster_lock = threading.Lock()
_beat_cache = {}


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
                rendering=render._render_active(video_dir(name)) is not None,
                thumb=poster_url(name), changed=last_changed(name))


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
    d["redo"] = render.redo_info(name) if d["beats"].get("beats") else dict(ok=False, quality=None, reason="")
    d["can_preview"] = bool(find(name, "story.py") and find(name, "timings.json") and find(name, "audio/vo.wav"))
    d["pacing"] = tools_runs.pacing_info(name)
    d["scriptcheck"] = dict(can=bool(s or doc), last=tools_runs.tool_result(name, "scriptcheck"))
    d["verify"] = dict(can=bool(out), last=tools_runs.tool_result(name, "verify"))
    d["build"] = render.build_steps_info(name)
    d["vsettings"] = prefs.video_settings(name)
    d["music_sections"] = prefs.music_sections(name, d.get("beats"))      # #99: what music plays from when
    d["dub"] = render.dub_info(name)
    d["compare"] = tools_runs.compare_info(name)
    return d


REVIEW_TO_STAGE = dict(preprod="preprod", voice="voice", cast="cast", sets="sets", storyboard="board", final="final")


def video_stops(name, rv=None, st=None):
    """A video's stops at the level it's made at (#41, settings.py STOPS through review.stops()): which are its own
    stop, which ride along with another, which the assistant checked for the user (skipped), and which are waiting
    now (their work is done and nobody has approved them). Home, the video page and the Studio all use this."""
    rv = rv if rv is not None else RV.load(review_dir(name))
    st = st if st is not None else {s["key"]: s["done"] for s in stages(name)}
    return RV.stops(rv, {k: bool(st.get(REVIEW_TO_STAGE[k])) for k, _ in RV.STAGES})


# ---------------------------------------------------------------- start, duplicate, rename, delete (#35; video_admin)
_admin_lock = threading.Lock()


def _busy(name):
    """Why a video's folder can't be moved right now (a render or check is using it), or None."""
    job = render._render["job"]
    if job and "ended" not in job and job["name"] == name:
        return "it's rendering here (stop it first)"
    if video_dir(name):
        p = progress(name)
        if p.get("active") and not p.get("stalled"):
            return "it's rendering (started outside the dashboard)"
    c = tools_runs._checks.get(name)
    if c and "ended" not in c:
        return "its check is still running"
    return None


def _forget(name):
    """Drop the caches kept under a name that's gone (its cover and beat pictures are made again on demand)."""
    studio._hist_cache.pop(name, None)
    tools_runs._checks.pop(name, None)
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
    per, total = tools_runs.parse_check(read_text(log)) if os.path.exists(log) else ({}, None)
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


def progress(name):
    """Render progress from the frame files: per beat done/expected, phase, speed, time left, stalled."""
    d = video_dir(name)
    out_m = render._render_active(d) if d else None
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


# ---------------------------------------------------------------- routes: videos

def get_videos(h):
    ledger = read_ledger()
    vids = sorted((summary(n, ledger) for n in video_names()), key=lambda v: -v["changed"])
    return h._json(vids)


def get_bin(h):                                      # History's bin: deleted videos, to restore or empty
    return h._json(dict(items=VA.bin_list(ROOT)))


def get_newname(h):                                  # the New video form: is this name free? (+ an idea's slug)
    q = parse_qs(urlparse(h.path).query)
    n = q.get("name", [""])[0]
    try:
        return h._json(dict(name=VA.check_name(ROOT, n, new=True), ok=True))
    except ValueError as e:
        return h._json(dict(name=n, ok=False, error=str(e)))


def get_videoadmin(h, name):
    return h._json(admin_info(name))


def get_progress(h, name):                           # a render's progress (/api/progress-summary is Golden Lantern)
    p = progress(name)
    job = render.render_status()["job"]
    p["job"] = job if job and job["name"] == name else None
    return h._json(p)


def get_video(h, name):
    return h._json(detail(name, read_ledger()))


def get_vtt(h, name):
    """The video's captions.srt (tools/srt.py, the spoken words timed from timings.json) as WebVTT, for the
    players' captions <track> (#25). 404 when the video has no captions file yet."""
    p = SRT.path(video_dir(name))
    if not os.path.isfile(p):
        return h._send(404, "no captions yet")
    text = read_text(p).replace("\r\n", "\n")
    cues = re.sub(r"^(\d\d:\d\d:\d\d),(\d\d\d) --> (\d\d:\d\d:\d\d),(\d\d\d)", r"\1.\2 --> \3.\4", text, flags=re.M)
    h._send(200, "WEBVTT\n\n" + cues, "text/vtt; charset=utf-8")


def get_poster(h, name):
    if name in video_names():
        p = poster(name)
        if p:
            return h._file(os.path.relpath(p, ROOT))
    h._send(404, "not found")


def get_thumb(h, name, n):
    if name in video_names():
        p = beat_thumb(name, int(n))
        if p:
            return h._file(os.path.relpath(p, ROOT))
    h._send(404, "not found")


def post_videos_new(h):                              # {name, script, idea?}: make_video.py new, then link the idea
    body = h._body(131072)
    if body is None:
        return
    try:
        return h._json(new_video(body))
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        return h._json(dict(error=str(e)))


def post_videoadmin(h, name):                        # {action: duplicate|rename (to), delete}
    body = h._body()
    if body is None:
        return
    try:
        return h._json(video_admin(name, body))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_bin(h):                                     # {action: restore (id) | empty (id = just that one)}
    body = h._body()
    if body is None:
        return
    try:
        return h._json(bin_action(body))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_score(h, name):
    doc = plan_doc(name)
    if name not in video_names() or not doc:
        return h._send(404, "no planning doc for that video")
    body = h._body()
    if body is None:
        return
    n, s = body.get("n"), body.get("score")
    if not isinstance(n, int) or (s is not None and s not in (0, 1, 2)):
        return h._send(400, "bad request")
    try:
        note = body.get("note")
        return h._json(SC.set_score(doc, n, s, None if note is None else str(note), expected_version=body.get("version")))
    except ValueError as e:
        return h._send(400, str(e))


def post_cleanup_upload(h, what, name):
    d = video_dir(name)
    if what == "cleanup":
        try:
            freed = CL.clean(d)
        except RuntimeError as e:
            return h._json(dict(error=str(e)))
        studio._hist_cache.pop(name, None)
        studio.vault_cleaned(name, freed)
        return h._json(dict(freed=freed))
    body = h._body()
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
            return h._json(dict(ok=True, status=st))
        elif act == "thumb":             # frame + title (tools/thumbnail.py); t None = the saved frame
            t = body.get("t")
            TH.make(d, name, None if t is None else "auto" if t == "auto" else float(t),
                    str(body.get("text", "")),
                    body.get("pos") or None, body.get("accent") or None, body.get("zoom") or None)
        elif act == "picks":             # the best frames as small finished thumbnails to choose from
            best = TH.picks(d, name, str(body.get("text", "")), body.get("pos") or None,
                            body.get("accent") or None, body.get("zoom") or None)
            return h._json(dict(picks=[dict(t=c["t"], who=c.get("who"), face=c.get("face"),
                                             url=url_for(c["path"])) for c in best]))
        elif act == "uploaded":
            if body.get("platforms") is not None:   # the ticks for where it went, saved first
                CH.set_platforms(name, body.get("platforms"))
            UP.mark_uploaded(name, str(body.get("title", name)))
        else:
            return h._send(400, "bad request")
    except (RuntimeError, ValueError) as e:
        return h._json(dict(error=str(e)))
    return h._json(dict(ok=True))


def post_review(h, name):
    body = h._body()
    if body is None:
        return
    d, act = review_dir(name), body.get("action")
    stages = [k for k, _ in RV.STAGES]
    beat = body.get("beat")
    beat = int(beat) if isinstance(beat, (int, float)) or (isinstance(beat, str) and beat.isdigit()) else None
    stage = body.get("stage") if body.get("stage") in stages else None
    t = body.get("t")                       # the moment in the video the player was paused at, in seconds
    try:
        t = None if t is None else max(0.0, float(t))
    except (TypeError, ValueError):
        return h._send(400, "bad time")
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
        return h._send(400, "bad request")
    return h._json(r)


GET = [
    ("/api/videos", get_videos),
    ("/api/bin", get_bin),
    ("/api/newname", get_newname),
    ("^/api/videoadmin/<video>$", get_videoadmin),
    ("^/api/progress/<video>$", get_progress),
    ("^/api/video/<video>$", get_video),
    ("^/vtt/<video>$", get_vtt),
    ("^/poster/<name>$", get_poster),
    ("^/thumb/<name>/<n>$", get_thumb),
]
POST = [
    ("/api/videos/new", post_videos_new),
    ("^/api/videoadmin/<video>$", post_videoadmin),
    ("/api/bin", post_bin),
    ("^/api/score/<name>$", post_score),
    ("^/api/(cleanup|upload)/<video>$", post_cleanup_upload),
    ("^/api/review/<video>$", post_review),
]
