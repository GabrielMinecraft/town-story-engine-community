"""Renders from the dashboard: the one render job at a time (_render: a preview, a final, redo one beat, the other
build steps, the one-shot tools and their undo, voice redo / fit, dubs (#33), Compare two looks), its log and Stop
(_kill_tree: the whole process tree), verify after a final, and their routes."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

from dashsrv.common import BASES, NAME_RE, ROOT, _kill_tree, find, read_text, tail, video_dir, video_names
from dashsrv import prefs, tools_runs, videos
import one_shot as OS
import settings as ST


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


# ---------------------------------------------------------------- renders started here (one at a time)

QUALITY = dict(preview=["--res", "540x960", "--samples", "8"],
               final=["--res", "1080x1920", "--samples", "24", "--quality", "final"])
_render = dict(job=None)
_render_lock = threading.Lock()


def redo_info(name):
    """Can one beat be redone on its own? Every other beat needs its frames still on disk at the right count (not
    after a clean-up or a voice change), and the redone beat must match their size. -> dict(ok, quality, reason)"""
    d = video_dir(name)
    info, err = videos.beat_list(name)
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
    info, err = videos.beat_list(name)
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
                fit=bool(tp and find(name, "audio/vo.wav")), staged=videos.staged(name), seconds=secs,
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
    mv = prefs._make_voice()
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
    mv = prefs._make_voice()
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
        p = videos.progress(name)
        if p.get("active") and not p.get("stalled"):
            return dict(error="This video is already rendering (started outside the dashboard).")
        if kind == "compare":                        # Compare two looks (#81): throwaway copies, the video untouched
            cm, c = tools_runs._compare_mod(), compare or {}
            if not tools_runs.compare_info(name)["can"]:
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
            info, _err = videos.beat_list(name)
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


# ---------------------------------------------------------------- routes: renders

def get_render(h):
    return h._json(render_status())


def post_render_stop(h):
    return h._json(stop_render())


def post_dub(h, name):                               # {lang, beats, signs, voice}: save the dub, then make it
    body = h._body(262144)
    if body is None:
        return
    try:
        return h._json(save_dub(name, body))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_render(h, name):
    if not video_dir(name):
        return h._send(404, "no such video")
    body = h._body()
    if body is None:
        return
    kind = body.get("kind")
    if kind == "compare":                        # Compare two looks (#81): checks what it needs itself
        return h._json(start_render(name, "compare", compare=body))
    tool = kind in ONE_SHOT or kind in ONE_SHOT_UNDO      # these check what they need themselves
    if kind != "beat" and kind not in BUILD_STEPS and not tool:
        return h._send(400, "bad request")
    if kind not in NO_STORY_KINDS and not tool and not find(name, "story.py"):
        return h._send(404, "no such video")
    beat, words, target = body.get("beat"), body.get("words"), body.get("target")
    words = [str(w) for w in words] if isinstance(words, list) else None
    target = float(target) if isinstance(target, (int, float)) and not isinstance(target, bool) else None
    return h._json(start_render(name, kind, beat if isinstance(beat, int) else None, words, target))


GET = [
    ("/api/render", get_render),
]
POST = [
    ("/api/render-stop", post_render_stop),
    ("^/api/dub/<video>$", post_dub),
    ("^/api/render/<video>$", post_render),
]
