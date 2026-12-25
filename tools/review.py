"""The user's review of a video: approvals for each stop and notes (on the whole video, on one beat, or on the exact
moment in the video the user paused at).

    python make_video.py review <name>                          list approvals and open notes (read at every stop)
    python make_video.py review <name> --all                    include notes already marked done
    python make_video.py review <name> --done 3 --reply "..."   mark note 3 fixed, with a short reply for the user
    python make_video.py review <name> --approve cast           record an approval the user gave in chat (dashboard)

Written by the dashboard (python make_video.py dashboard) to <video folder>/review.json; review.md next to it is the
same thing in plain text. Notes the assistant marked done show its reply on the dashboard.
"""
import datetime
import json
import os
import threading

STAGES = [("preprod", "Pre-production"), ("voice", "Voice"), ("cast", "Cast"), ("sets", "Sets"),
          ("storyboard", "Storyboard"), ("final", "Final video")]
_lock = threading.Lock()


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def at(t):
    """A note's moment in the video as m:ss.s, the way the dashboard's player shows it."""
    t = max(0.0, float(t))
    return "%d:%04.1f" % (int(t // 60), t % 60)


def path(d):
    return os.path.join(d, "review.json")


def load(d):
    p = path(d)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf8"))
        except Exception:
            pass
    return dict(approved={}, notes=[])


def _save(d, r):
    tmp = path(d) + ".tmp"
    json.dump(r, open(tmp, "w", encoding="utf8"), indent=1)
    os.replace(tmp, path(d))
    open(os.path.join(d, "review.md"), "w", encoding="utf8").write(markdown(os.path.basename(d), r))


def markdown(name, r, include_done=True):
    out = ["# Review: %s" % name, "", "Written by the dashboard. Mark a note fixed with:",
           "`python make_video.py review %s --done <id> --reply \"what changed\"`" % name, "", "## Approved"]
    labels = dict(STAGES)
    out += ["- %s (%s)" % (labels.get(k, k), v) for k, v in r.get("approved", {}).items()] or ["- nothing yet"]
    for title, want in (("Open notes", "open"), ("Done", "done")):
        notes = [n for n in r.get("notes", []) if n.get("status", "open") == want]
        if want == "done" and not include_done:
            continue
        out += ["", "## " + title]
        if not notes:
            out.append("- none")
        for n in notes:
            where = "beat %d" % n["beat"] if n.get("beat") is not None else "whole video"
            if n.get("t") is not None:
                where += " at %s" % at(n["t"])
            if n.get("stage"):
                where += ", " + labels.get(n["stage"], n["stage"])
            line = "- [%d] (%s, %s) %s" % (n["id"], where, n["created"], n["text"].replace("\n", " "))
            if n.get("reply"):
                line += "\n  - reply: " + n["reply"]
            out.append(line)
    return "\n".join(out) + "\n"


def add_note(d, text, beat=None, stage=None, t=None):
    """t = the moment in the video the note is about, in seconds (the dashboard stamps it from the player)."""
    with _lock:
        r = load(d)
        nid = max([n["id"] for n in r["notes"]] + [0]) + 1
        r["notes"].append(dict(id=nid, beat=beat, stage=stage, t=None if t is None else round(float(t), 1),
                               text=text.strip()[:4000], created=_now(), status="open"))
        _save(d, r)
        return r


def set_status(d, nid, status, reply=None):
    with _lock:
        r = load(d)
        for n in r["notes"]:
            if n["id"] == nid:
                n["status"] = status
                if reply is not None:
                    n["reply"] = reply.strip()[:2000]
                n["updated"] = _now()
        _save(d, r)
        return r


def delete_note(d, nid):
    with _lock:
        r = load(d)
        r["notes"] = [n for n in r["notes"] if n["id"] != nid]
        _save(d, r)
        return r


def approve(d, stage, on=True):
    with _lock:
        r = load(d)
        if on:
            r.setdefault("approved", {})[stage] = _now()
        else:
            r.get("approved", {}).pop(stage, None)
        _save(d, r)
        return r


def adopt(d, other):
    """Move the review given in another folder (Project/<name>/, before `make_video.py new` made bounce/clips/<name>/)
    into d: approvals join (the newer date wins), notes are added with new ids. The old file is kept as
    review.json.merged so nothing is merged twice. Returns how many approvals + notes came over (0 = nothing to do)."""
    src = path(other) if other else None
    if not src or not os.path.isdir(d) or os.path.normcase(os.path.abspath(other)) == os.path.normcase(os.path.abspath(d)) \
            or not os.path.exists(src):
        return 0
    with _lock:
        if not os.path.exists(src):
            return 0
        theirs, mine = load(other), load(d)
        moved = 0
        appr = mine.setdefault("approved", {})
        for k, v in (theirs.get("approved") or {}).items():
            if k not in appr or str(v) > str(appr[k]):
                appr[k] = v
                moved += 1
        seen = {(n.get("created"), n.get("text")) for n in mine["notes"]}
        nid = max([n["id"] for n in mine["notes"]] + [0])
        for n in theirs.get("notes") or []:
            if (n.get("created"), n.get("text")) in seen:
                continue
            nid += 1
            mine["notes"].append(dict(n, id=nid))
            moved += 1
        mine["notes"].sort(key=lambda n: (n.get("created") or "", n["id"]))
        _save(d, mine)
        os.replace(src, src + ".merged")
        md = os.path.join(other, "review.md")
        if os.path.exists(md):
            os.replace(md, md + ".merged")
        return moved


def cli(d, name, done=None, reply=None, show_all=False, approve_stage=None, other=None):
    if other:
        n = adopt(d, other)
        if n:
            print("brought over %d approval(s)/note(s) from %s" % (n, other))
    if not os.path.isdir(d):
        raise SystemExit("no video folder: " + d)
    if approve_stage:
        if approve_stage not in dict(STAGES):
            raise SystemExit("unknown stop %r; use one of: %s" % (approve_stage, ", ".join(k for k, _ in STAGES)))
        approve(d, approve_stage)
        print("approved: %s" % dict(STAGES)[approve_stage])
    if done is not None:
        r = load(d)
        if not any(n["id"] == done for n in r["notes"]):
            raise SystemExit("no note %d" % done)
        set_status(d, done, "done", reply)
        print("note %d marked done" % done)
    print(markdown(name, load(d), include_done=show_all))
