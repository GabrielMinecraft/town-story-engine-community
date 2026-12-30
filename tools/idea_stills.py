"""First-frame stills for pitches (#42): a rough picture of what's on screen at 0 s, staged with the engine's real sets
and cast, so a pitch can be judged by its hook before any script exists.

    python make_video.py ideas still <id> [--force]   draw its still from my-notes/idea_stills/<id>.plan.json
    python make_video.py ideas still --all [--force]  every live idea (not used or dropped) with a plan and no
                                                      up-to-date still
    python make_video.py ideas still --list           which ideas have a plan, a still, or something missing

Turning the free-text "frame" line into staging is a judgment step, and the engine has no text-to-plan path (make_video
`new` writes a skeleton on "baseplate"; the stager writes plan.json by hand). So the assistant writes the one-beat plan
when it pitches, and this only draws whatever plan exists:

my-notes/idea_stills/<id>.plan.json is a plan.json (bounce/tools/plan_story.py docstring) with exactly one beat:
    {"cast": {"me": "red", "sis": "mia"},
     "beats": [{"text": "<the idea's first sentence>", "set": "school_front",
                "place": {"me": [-2, 0, 20], "sis": [3, 1, -30]},
                "do": [{"who": "sis", "do": "face", "face": "shock", "at": 0}],
                "shots": [{"at": 0, "on": "sis", "size": "medium", "height": "chest", "az": 20}],
                "props": [...], "turkeys": [...], "signs": [...], "life": [2, 1]}]}
"text" may be left out (the idea's "first" line is used, else its rule). Everything else is the normal beat format:
stage what the "frame" line says is on screen at 0 s. A set, character (cast or "avatars"), creature ("turkeys"
"style") or prop that doesn't exist yet is fine to name: the still is skipped and the idea records what's missing
(and, when the idea has no "To build" line yet, it becomes the guessed one).

Drawn at preview quality, 360x640, one frame (the first shot, just after 0 s), with bounce/tools/stills.py, the same
tool as the video page's Quick stills. Saved as my-notes/idea_stills/<id>.jpg, and recorded on the idea as
"still": {"v": "ready", "file": "idea_stills/<id>.jpg", "plan": <the plan's hash>, "at"} or
{"v": "missing", "missing": ["the set dragon_nest", ...], "plan", "at"}. A still is out of date once its plan changes.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "bounce", "core")]
import ideas as ID  # noqa: E402

STILLS = "idea_stills"
RES, SAMPLES = "360x640", "4"
STILLS_PY = os.path.join(ROOT, "bounce", "tools", "stills.py")


def folder():
    """my-notes/idea_stills, next to ideas.json (so the self-test's temp ideas.json gets a temp folder too)."""
    return os.path.join(os.path.dirname(ID.PATH), STILLS)


def plan_path(nid):
    return os.path.join(folder(), "%d.plan.json" % nid)


def jpg_path(nid):
    return os.path.join(folder(), "%d.jpg" % nid)


def _hash(plan):
    return hashlib.sha1(json.dumps(plan, sort_keys=True).encode("utf8")).hexdigest()[:12]


def validate(plan):
    """ValueError, in plain words, when the plan isn't a one-beat plan.json; else the plan."""
    if not isinstance(plan, dict):
        raise ValueError("the plan is a JSON object with \"cast\" and \"beats\"")
    cast = plan.get("cast", {})
    if not isinstance(cast, dict) or not all(isinstance(k, str) and isinstance(v, str) and v for k, v in cast.items()):
        raise ValueError("\"cast\" maps each role to a character name, e.g. {\"me\": \"red\"}")
    beats = plan.get("beats")
    if not isinstance(beats, list) or len(beats) != 1 or not isinstance(beats[0], dict):
        raise ValueError("a still's plan has exactly one beat (\"beats\": [{...}])")
    b = beats[0]
    if not isinstance(b.get("set"), str) or not b["set"].strip():
        raise ValueError("the beat needs a \"set\" (a name from bounce/core/setinfo.py or bounce/render/setlib/)")
    if "text" in b and (not isinstance(b["text"], str) or not b["text"].strip()):
        raise ValueError("the beat's \"text\" is the script's first sentence (or leave it out)")
    for k in ("place", "avatars"):
        if k in b and not isinstance(b[k], dict):
            raise ValueError("\"%s\" is an object" % k)
    for k in ("do", "props", "turkeys", "shots"):
        if k in b and not (isinstance(b[k], list) and all(isinstance(x, dict) for x in b[k])):
            raise ValueError("\"%s\" is a list of objects" % k)
    roles = set(cast)
    for who in list(b.get("place", {})) + [d.get("who") for d in b.get("do", []) if d.get("who")]:
        if who not in roles:
            raise ValueError("%s is placed or acts but isn't in \"cast\"" % who)
    return plan


def load_plan(nid):
    """The idea's still plan, checked (validate()), or None when there's none. ValueError for a broken one."""
    p = plan_path(nid)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8-sig") as f:
            plan = json.load(f)
    except ValueError as e:
        raise ValueError("%s isn't valid JSON: %s" % (os.path.basename(p), e))
    return validate(plan)


def _sets():
    import setinfo
    return set(setinfo.SETS)


def _characters():
    base = os.path.join(ROOT, "assets", "avatars_classic")
    return {n for n in (os.listdir(base) if os.path.isdir(base) else [])
            if os.path.exists(os.path.join(base, n, "avatar.json"))}


def _spec_ok(kind, spec):
    import asset_previews as AP
    try:
        AP.canon_spec(kind, spec)
        return True
    except (ValueError, KeyError, IndexError):
        return False


def missing(plan, sets=None, characters=None, spec_ok=None):
    """What the plan names that the engine doesn't have yet: ["the set dragon_nest", "the character grandpa", ...].
    sets / characters / spec_ok (kind, spec) -> bool stand in for the real catalogues in the self-test."""
    sets = _sets() if sets is None else sets
    characters = _characters() if characters is None else characters
    spec_ok = spec_ok or _spec_ok
    b, out = plan["beats"][0], []
    name = b["set"].strip()
    if name not in sets and name.rsplit("_", 1)[0] not in sets - {"baseplate"}:
        out.append("the set " + name)
    for av in list(plan.get("cast", {}).values()) + list((b.get("avatars") or {}).values()):
        if isinstance(av, str) and av not in characters and "the character " + av not in out:
            out.append("the character " + av)
    for t in b.get("turkeys", []):
        st = t.get("style")
        if st and not spec_ok("creatures", st) and "the creature " + st not in out:
            out.append("the creature " + st)
    for pr in b.get("props", []):
        p = pr.get("prop")
        if p and not spec_ok("props", p) and "the prop " + p not in out:
            out.append("the prop " + p)
    return out


def info(idea):
    """What the Ideas card shows: dict(state, file, missing, plan): state "ready" (an up-to-date still), "stale" (the
    plan changed since it was drawn), "missing" (something to build first), "plan" (a plan, not drawn yet), "bad"
    (the plan file is broken: error says why) or "none" (no plan yet)."""
    nid = idea.get("id")
    rec = idea.get("still") if isinstance(idea.get("still"), dict) else {}
    try:
        plan = load_plan(nid)
    except ValueError as e:
        return dict(state="bad", error=str(e), file=None, missing=[], plan=True)
    if plan is None:
        return dict(state="none", file=None, missing=[], plan=False)
    h = _hash(plan)
    jpg = jpg_path(nid)
    has = os.path.exists(jpg)
    if rec.get("v") == "missing" and rec.get("plan") == h:
        return dict(state="missing", file=jpg if has else None, missing=rec.get("missing", []), plan=True)
    if has and rec.get("v") == "ready":
        return dict(state="ready" if rec.get("plan") == h else "stale", file=jpg, missing=[], plan=True)
    return dict(state="plan", file=jpg if has else None, missing=[], plan=True)


def _first_text(idea):
    return (idea.get("first") or idea.get("rule") or idea.get("title") or "In this town.").strip()


def render(nid, force=False, log=print):
    """Draw idea nid's still, or record what's missing. -> its info() afterwards. ValueError: no such idea, no plan,
    or a broken plan; RuntimeError: Blender failed (the still that was there is kept)."""
    idea = next((i for i in ID.load() if i.get("id") == nid), None)
    if idea is None:
        raise ValueError("no idea #%s" % nid)
    plan = load_plan(nid)
    if plan is None:
        raise ValueError("idea #%d has no still plan yet: the assistant writes %s (a one-beat plan.json staged from "
                         "its first frame; tools/idea_stills.py says how)" % (nid, os.path.relpath(plan_path(nid), ROOT)))
    h = _hash(plan)
    now = info(idea)
    if now["state"] == "ready" and not force:
        log("#%d %s: its still is up to date (--force draws it again)" % (nid, idea.get("title", "")))
        return now
    miss = missing(plan)
    if miss:
        ID.set_still(nid, dict(v="missing", missing=miss, plan=h, at=ID._stamp()))
        nd = ID._needs(idea)
        if nd is None:                                   # the "To build" line: a guess, never over anyone's answer
            ID.set_needs(nid, ", ".join(m[4:] if m.startswith("the ") else m for m in miss), by="agent")
        log("#%d %s: no still, it needs %s first (saved on the idea)" % (nid, idea.get("title", ""), ", ".join(miss)))
        return info(next(i for i in ID.load() if i["id"] == nid))
    os.makedirs(folder(), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="idea_still_")
    try:
        p = json.loads(json.dumps(plan))
        p["beats"][0].setdefault("text", _first_text(idea))
        with open(os.path.join(tmp, "plan.json"), "w", encoding="utf8") as f:
            json.dump(p, f, indent=1, ensure_ascii=False)
        out = os.path.join(tmp, "still.jpg")
        log("#%d %s: drawing its first frame (preview quality, one frame)..." % (nid, idea.get("title", "")))
        t0 = time.time()
        r = subprocess.run([sys.executable, STILLS_PY, tmp, "--beats", "0", "--at", "0", "--res", RES,
                            "--samples", SAMPLES, "--cols", "1", "--plain", "--out", out],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf8", errors="replace")
        if r.returncode or not os.path.exists(out) or os.path.getsize(out) < 1000:
            raise RuntimeError("idea #%d: the still didn't draw:\n%s" % (nid, (r.stdout + r.stderr).strip()[-1500:]))
        shutil.move(out, jpg_path(nid))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ID.set_still(nid, dict(v="ready", file="%s/%d.jpg" % (STILLS, nid), plan=h, at=ID._stamp()))
    log("#%d: saved %s (%.0f s)" % (nid, os.path.relpath(jpg_path(nid), ROOT), time.time() - t0))
    return info(next(i for i in ID.load() if i["id"] == nid))


def todo(ideas=None, force=False, **catalogues):
    """The live ideas --all draws: a plan, and no up-to-date still (or --force: every one with a plan). One that was
    missing something counts again once it has it all (catalogues: missing()'s stand-ins, for the self-test)."""
    out = []
    for i in ideas if ideas is not None else ID.load():
        if i.get("status") in ("used", "dropped"):
            continue
        s = info(i)["state"]
        if s == "missing":
            try:
                s = "plan" if not missing(load_plan(i["id"]), **catalogues) else s
            except ValueError:
                continue
        if s in ("plan", "stale") or (force and s in ("ready", "missing")):
            out.append(i["id"])
    return sorted(out)


def main(argv):
    force = "--force" in argv
    a = [x for x in argv if x != "--force"]
    if not a:
        raise SystemExit("usage: make_video.py ideas still <id> | --all | --list  [--force]")
    if a[0] == "--list":
        L = ID.load()
        if not L:
            print("no ideas saved yet")
        for i in sorted(L, key=lambda x: -x["id"]):
            s = info(i)
            print("#%d [%s] %s: %s" % (i["id"], i.get("status"), i.get("title", ""), {
                "ready": "still up to date", "stale": "still out of date (its plan changed)",
                "plan": "a plan, not drawn yet", "none": "no plan yet",
                "missing": "needs " + ", ".join(s["missing"]), "bad": "broken plan: %s" % s.get("error")}[s["state"]]))
        return
    ids = todo(force=force) if a[0] == "--all" else None
    if ids is None:
        if not a[0].lstrip("#").isdigit():
            raise SystemExit("usage: make_video.py ideas still <id> | --all | --list  [--force]")
        ids = [int(a[0].lstrip("#"))]
    elif not ids:
        print("every idea with a plan has an up-to-date still (no plan yet: the assistant writes "
              "my-notes/idea_stills/<id>.plan.json)")
        return
    bad = 0
    for k, nid in enumerate(ids, 1):
        if len(ids) > 1:
            print("[%d/%d]" % (k, len(ids)), end=" ", flush=True)
        try:
            render(nid, force=force, log=lambda s: print(s, flush=True))
        except (ValueError, RuntimeError) as e:
            bad += 1
            print(str(e), flush=True)
    if bad:
        raise SystemExit("%d of %d still%s not drawn" % (bad, len(ids), "" if len(ids) == 1 else "s"))


if __name__ == "__main__":
    main(sys.argv[1:])
