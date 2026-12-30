"""The video page's tools that report on a video: Compare two looks (#81: its box and deleting a comparison; making
one is a render), the pacing report, Fewer cuts (#79), the Script check and Verify buttons, the check job
(make_video.py check in the background, one per video, its output streamed), and their routes."""
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time

from dashsrv.common import BASES, ROOT, find, plan_doc, read_text, url_for, video_dir, video_names
from dashsrv import videos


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
    preview = kind == "verify" and videos.out_kind(name) == "preview"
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


# ---------------------------------------------------------------- routes: compare, pacing, Fewer cuts, check

def get_check(h, name):
    return h._json(check_status(name))


def post_compare(h, name):                           # delete a comparison (#81); making one goes through /api/render
    if not video_dir(name):
        return h._send(404, "no such video")
    body = h._body()
    if body is None:
        return
    if body.get("action") != "delete":
        return h._send(400, "bad request")
    try:
        return h._json(delete_compare(name, body.get("id")))
    except ValueError as e:
        return h._send(400, str(e))


def post_pacing(h, name):
    if name not in video_names() or not pacing_info(name)["can"]:
        return h._send(404, "no such video, or it has no plan.json + timings.json yet")
    return h._json(run_pacing(name))


def post_fewercuts(h, name):                         # Fewer cuts (#79): a preview, or apply with the same options
    body = h._body()
    if body is None:
        return
    if name not in video_names() or not pacing_info(name)["can"]:
        return h._send(404, "no such video, or it has no plan.json + timings.json yet")
    return h._json(run_fewercuts(name, body.get("apply") is True, body.get("two_shots") is True))


def post_tool(h, tool, name):                        # the Script check and Verify buttons: report, never approve
    try:
        return h._json(run_tool(name, tool))
    except (ValueError, OSError, subprocess.TimeoutExpired) as e:
        return h._json(dict(error=str(e)))


def post_check(h, name):
    h._json(start_check(name))


GET = [
    ("^/api/check/<video>$", get_check),
]
POST = [
    ("^/api/compare/<video>$", post_compare),
    ("^/api/pacing/<name>$", post_pacing),
    ("^/api/fewercuts/<name>$", post_fewercuts),
    ("^/api/(scriptcheck|verify)/<video>$", post_tool),
    ("^/api/check/<video>$", post_check),
]
