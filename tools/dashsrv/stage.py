"""The stage editor (the video page's top-down view of a beat): reading a beat's plan with its set's measured layout,
saving the edits with an undo list, set_plan / set geometry (tools/stage_geo.py), and their routes."""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time

from dashsrv.common import ROOT, find, read_text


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


# ---------------------------------------------------------------- routes: the stage editor

def get_stage(h, name, n):
    try:
        return h._json(stage_beat(name, int(n)))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def get_setgeo(h, set_name):
    return h._json(set_plan(set_name))


def post_stage_undo(h, name, n):                     # "Undo last save"; the number is the beat on screen, to send
    try:                                             # back fresh
        return h._json(stage_undo(name, int(n)))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_stage(h, name, n):
    body = h._body()
    if body is None:
        return
    try:
        return h._json(stage_save(name, int(n), body.get("edits")))
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))


def post_setgeo(h, set_name):                        # the editor's "measure this set" button: the one place Blender
    return h._json(set_plan(set_name, build=True))   # is run


GET = [
    ("^/api/stage/<video>/<n>$", get_stage),
    ("^/api/setgeo/<name>$", get_setgeo),
]
POST = [
    ("^/api/stage/<video>/<n>/undo$", post_stage_undo),       # before /api/stage/<v>/<n>, as it always was
    ("^/api/stage/<video>/<n>$", post_stage),
    ("^/api/setgeo/<name>$", post_setgeo),
]
