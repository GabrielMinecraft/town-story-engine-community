"""The work log: what happened to a video, one line per event, in bounce/clips/<name>/worklog.jsonl.

Clean work needs facts that no other file keeps: did `check` pass the first time, did the script
pass `scriptcheck` before the voice was made, how many beats were drawn again. The commands write them as they run:

    scriptcheck  {"fails", "warns", "looks", "words", "seconds"}           tools/scriptcheck.py (a video's script only)
    check        {"problems", "by": "you" | "render", "through", "plan"}   make_video.py check, and before every render
                 (plan = a hash of plan.json: the version it checked)
    render       {"size", "quality", "fresh", "beats", "drawn", "kept", "failed", "ok"}   bounce/tools/story_render.py
    verify       {"problems", "preview"}                                    make_video.py verify / final

Every line also has "t" (local time, ISO) and "event". Nothing is ever rewritten; summary() works the numbers out
fresh. Videos made before the log existed have none: summary() says logged=False, so progress.py can tell
"no data" from "a clean run".

Test runs stay out of it (#83): `make_video.py <command> --no-log` (or TSE_NO_LOG=1 in the environment, inherited by
every command it starts) writes nothing, and a clip whose folder name starts with zz_ is never logged. The
dashboard's buttons log as usual (they're the user's own actions) unless the dashboard was started with TSE_NO_LOG.

    python tools/worklog.py <name>      the summary for one video
    python tools/worklog.py             one line per video that has a log
    python tools/worklog.py --check     tests the no-log switch and zz_ clips in a temp folder (CI)
"""
import glob
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS = os.path.join(ROOT, "bounce", "clips")
NAME = "worklog.jsonl"
NO_LOG_ENV = "TSE_NO_LOG"       # set (to anything but 0) = nothing is logged: tests, agents, scripts
THROWAWAY = "zz_"               # clips named zz_<anything> are never logged, whatever the switch


def path(clip):
    return os.path.join(clip, NAME)


def enabled(clip=None):
    """Is the log written? Not when TSE_NO_LOG is set (make_video.py --no-log sets it, for this process and every
    command it starts), and never for a throwaway clip whose folder name starts with zz_ (test runs, #83)."""
    if os.environ.get(NO_LOG_ENV, "").strip() not in ("", "0"):
        return False
    if clip is not None and os.path.basename(os.path.normpath(clip)).startswith(THROWAWAY):
        return False
    return True


def record(clip, event, **fields):
    """Add one event to the clip's log. Never raises: a log that can't be written must not stop a render.
    Writes nothing when enabled(clip) is False (TSE_NO_LOG / --no-log, or a zz_ clip)."""
    try:
        if not os.path.isdir(clip) or not enabled(clip):
            return
        row = dict(t=time.strftime("%Y-%m-%dT%H:%M:%S"), event=event, **fields)
        with open(path(clip), "a", encoding="utf8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    except Exception:
        pass


def read(clip):
    """Every event in order (lines that don't read are skipped)."""
    out = []
    try:
        with open(path(clip), encoding="utf8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and row.get("event"):
                    out.append(row)
    except OSError:
        pass
    return out


def _mtime_iso(p):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(p))) if os.path.exists(p) else None


def summary(clip, events=None):
    """The clean-work numbers for one video:
    logged             any events at all (False = made before the log: no data, not a clean run)
    scriptchecks       how many times scriptcheck ran; script_fails_first / script_fails_last: its FAILs then
    script_ok_before_voice  a scriptcheck with 0 FAILs ran before the voice file was made (or there's no voice yet)
    checks             check runs (yours and the ones before renders); check_first_ok: the first one found nothing;
                       checks_ok: how many found nothing
    check_first_problems (and check_first_t, when it ran), blocked_renders (renders check stopped)
    plan_versions      versions of plan.json that were checked; first_try_versions: how many of them passed on
                       their first check (rerunning check on the same plan until it passes never counts)
    renders            renders that drew beats; redone_beats: beats drawn again at a size already drawn once
                       (the first render at each size isn't a redo; preview -> final isn't either); fresh_renders
    verify_last        problems in the last verify (None = never verified)
    problems_fixed     check problems put right: the first check's problems minus the last one's (0 if it got
                       worse), so one problem fixed, broken and fixed again counts once (Golden Lantern, #30)
    captions_fixed     guessed caption words put right on the video page (tools/captime.py "captions" events: each
                       word once; an undo takes back the ones before it)"""
    ev = read(clip) if events is None else events
    sc = [e for e in ev if e["event"] == "scriptcheck"]
    ck = [e for e in ev if e["event"] == "check"]
    rd = [e for e in ev if e["event"] == "render"]
    vf = [e for e in ev if e["event"] == "verify"]
    voice_t = _mtime_iso(os.path.join(clip, "audio", "vo.wav"))
    seen, redone = set(), 0                       # (size, beat) pairs drawn at least once
    for r in rd:
        size = r.get("size") or "?"
        for b in r.get("drawn") or []:
            if (size, b) in seen:
                redone += 1
            seen.add((size, b))
        for b in r.get("kept") or []:             # kept from the cache = drawn before, at this size
            seen.add((size, b))
    counted = [e["problems"] for e in ck if isinstance(e.get("problems"), int)]
    cap_fixed = set()
    for e in ev:
        if e["event"] == "captions":
            if e.get("undo"):
                cap_fixed = set()
            cap_fixed.update(i for i in e.get("guessed") or [] if isinstance(i, int))
    first_by_plan = {}                            # plan version -> problems in its first check
    for e in ck:
        if e.get("plan"):
            first_by_plan.setdefault(e["plan"], e.get("problems"))
    return dict(
        logged=bool(ev),
        plan_versions=len(first_by_plan),
        first_try_versions=sum(1 for v in first_by_plan.values() if v == 0),
        scriptchecks=len(sc),
        script_fails_first=sc[0].get("fails") if sc else None,
        script_fails_last=sc[-1].get("fails") if sc else None,
        script_ok_before_voice=any(e.get("fails") == 0 and (voice_t is None or e["t"] <= voice_t) for e in sc),
        checks=len(ck),
        checks_ok=sum(1 for e in ck if e.get("problems") == 0),
        check_first_ok=(ck[0].get("problems") == 0) if ck else None,
        check_first_problems=ck[0].get("problems") if ck else None,
        check_first_t=ck[0].get("t") if ck else None,        # when it ran: ties for a record go to the earlier one
        blocked_renders=sum(1 for e in ck if e.get("by") == "render" and e.get("problems")),
        renders=sum(1 for r in rd if r.get("drawn")),
        redone_beats=redone,
        fresh_renders=sum(1 for r in rd if r.get("fresh")),
        failed_renders=sum(1 for r in rd if not r.get("ok", True)),
        verify_last=vf[-1].get("problems") if vf else None,
        problems_fixed=max(0, counted[0] - counted[-1]) if len(counted) > 1 else 0,
        captions_fixed=len(cap_fixed),
    )


def all_summaries():
    """{video name: summary} for every clip folder that has a log."""
    return {os.path.basename(os.path.dirname(p)): summary(os.path.dirname(p))
            for p in sorted(glob.glob(os.path.join(CLIPS, "*", NAME)))}


def check():
    """CI test (#83), in a temp folder (never the user's clips): a normal record writes; TSE_NO_LOG, make_video.py
    --no-log (also in a command it starts) and a zz_ clip leave worklog.jsonl unchanged. Returns 0 when all pass."""
    import hashlib
    import shutil
    import subprocess
    import tempfile

    def digest(clip):
        try:
            with open(path(clip), "rb") as f:
                return hashlib.sha1(f.read()).hexdigest()
        except OSError:
            return None

    fails = []

    def expect(what, ok):
        print("  %s  %s" % ("ok  " if ok else "FAIL", what))
        if not ok:
            fails.append(what)

    saved = os.environ.get(NO_LOG_ENV)
    tmp = tempfile.mkdtemp(prefix="worklog_check_")
    try:
        os.environ.pop(NO_LOG_ENV, None)
        clip = os.path.join(tmp, "my_video")
        zz = os.path.join(tmp, "zz_test")
        os.makedirs(clip)
        os.makedirs(zz)

        record(clip, "check", problems=0)
        expect("a normal record writes one line", len(read(clip)) == 1)
        before = digest(clip)

        os.environ[NO_LOG_ENV] = "1"
        record(clip, "check", problems=1)
        expect("TSE_NO_LOG=1: worklog.jsonl unchanged", digest(clip) == before)
        r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import worklog; "
                            "worklog.record(sys.argv[2], 'check', problems=2)", os.path.dirname(os.path.abspath(
                                __file__)), clip], env=dict(os.environ))
        expect("TSE_NO_LOG=1: a command it starts doesn't log either", r.returncode == 0 and digest(clip) == before)

        os.environ[NO_LOG_ENV] = "0"
        record(clip, "check", problems=0)
        expect("TSE_NO_LOG=0 logs as usual", len(read(clip)) == 2)
        before = digest(clip)

        os.environ.pop(NO_LOG_ENV, None)
        sys.path.insert(0, ROOT)
        try:
            import make_video
        finally:
            sys.path.remove(ROOT)
        argv = make_video.no_log_switch(["make_video.py", "check", "my_video", "--no-log"])
        expect("--no-log is taken off the command line and sets TSE_NO_LOG",
               argv == ["make_video.py", "check", "my_video"] and os.environ.get(NO_LOG_ENV) == "1")
        make_video._log(clip, "check", problems=3, by="you")
        expect("make_video.py --no-log: worklog.jsonl unchanged", digest(clip) == before)

        os.environ.pop(NO_LOG_ENV, None)
        expect("no --no-log: TSE_NO_LOG stays unset",
               make_video.no_log_switch(["make_video.py", "check", "x"]) == ["make_video.py", "check", "x"]
               and NO_LOG_ENV not in os.environ)
        make_video._log(clip, "verify", problems=0)
        expect("make_video.py without --no-log still logs", len(read(clip)) == 3)

        record(zz, "check", problems=0)
        make_video._log(zz + os.sep, "verify", problems=0)
        expect("a zz_ clip is never logged", digest(zz) is None)
    finally:
        if saved is None:
            os.environ.pop(NO_LOG_ENV, None)
        else:
            os.environ[NO_LOG_ENV] = saved
        shutil.rmtree(tmp, ignore_errors=True)
    print("worklog check: %s" % ("all passed" if not fails else "%d failed" % len(fails)))
    return 1 if fails else 0


def main(argv):
    if argv and argv[0] == "--check":
        return check()
    if argv:
        d = argv[0] if os.path.isdir(argv[0]) else os.path.join(CLIPS, argv[0])
        s = summary(d)
        if not s["logged"]:
            print("no work log for %s yet (it starts with the next scriptcheck, check or render)" % argv[0])
            return 0
        for k, v in s.items():
            print("  %-24s %s" % (k, v))
        return 0
    rows = all_summaries()
    if not rows:
        print("no video has a work log yet")
    for n, s in rows.items():
        print("%-22s check first try: %-5s  redone beats: %-3d  script ok before voice: %s" % (
            n, {True: "yes", False: "no", None: "-"}[s["check_first_ok"]], s["redone_beats"],
            "yes" if s["script_ok_before_voice"] else "no"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
