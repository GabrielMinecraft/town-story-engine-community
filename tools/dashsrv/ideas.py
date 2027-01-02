"""The Ideas page and the Studio's idea garden (#42, #102): pitch requests, the ideas' first-frame stills job,
Make this, the ideas and sparks payloads (and the sparks' pictures), the links between ideas and their suggestions,
and their routes. The ideas themselves are tools/ideas.py (ID)."""
import base64
import os
import subprocess
import sys
import threading
import time

from dashsrv.common import ROOT, _kill_tree, tail, url_for
from dashsrv import assets, render, videos
import ideas as ID
import idea_stills as IS
import settings as ST
import video_admin as VA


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
    if render._render["job"] and "ended" not in render._render["job"]:
        raise ValueError("A render is running (%s); draw the stills when it's done." % render._render["job"]["name"])
    if assets.previews_status()["running"]:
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
    threading.Thread(target=render._run_render, args=(job, steps), daemon=True).start()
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
    with videos._admin_lock, ID._lock:
        return VA.make_from_idea(ROOT, iid, str(name) if isinstance(name, str) else None)


def ideas_payload():
    ideas, rows = ID.load(), ID.ledger_rows()
    cards, sims = {}, {}
    for i in ideas:
        i["pic"] = idea_pic(i)                                          # the first-frame still (#42)
        i["similar"] = sims[i["id"]] = ID.similar(i, ideas, rows)
        i["card"] = cards[i["id"]] = ID.card(i, sim=i["similar"])      # the pitch card (#42)
        w = ID.when(i)                                                  # saved for a date (#80)
        i["when"] = dict(w, text=ID.when_text(w)) if w else None
    names = {i["id"]: i.get("title", "") for i in ideas}
    sug = ID.link_suggestions(ideas, sims)                              # links to check (#102 step 2)
    for i in ideas:
        i["linked"] = ID.idea_links(i["id"], ideas)                     # both ends, in this end's words
        i["suggest"] = [dict(s, other=s["b"] if s["a"] == i["id"] else s["a"],
                             title=names[s["b"] if s["a"] == i["id"] else s["a"]]) for s in sug
                        if i["id"] in (s["a"], s["b"])]
    card_def = dict(max=ID.IDEA_MAX, gates=[dict(key=k, q=q, how=h) for k, q, h in ID.IDEA_GATES],
                    questions=[dict(n=n, q=q, opts=list(o)) for n, (q, o) in enumerate(ID.IDEA_QUESTIONS, 1)],
                    rubrics={v: [dict(n=n, q=q, opts=list(o)) for n, (q, o) in enumerate(qs, 1)]
                             for v, qs in ID.IDEA_RUBRICS.items()})
    return dict(ideas=sorted(ideas, key=lambda i: -i["id"]), statuses=ID.STATUSES, card=card_def,
                fields=[dict(key=k, label=l, hint=h) for k, l, h in ID.PITCH_FIELDS],
                requests=pitch_requests(ideas), req_min=ID.REQ_MIN, req_max=ID.REQ_MAX, lead_days=ID.LEAD_DAYS,
                seasons=[dict(key=k, label=v[0]) for k, v in ID.SEASONS.items()],
                garden=ID.garden(ideas, cards=cards), sparks=sparks_payload(ideas), spark_max=ID.SPARK_MAX,
                link_kinds=[dict(key=k, label=a, back=b) for k, a, b in ID.LINK_KINDS],
                link_note_max=ID.LINK_NOTE_MAX)


def sparks_payload(ideas):
    """The Sparks inbox (#102), newest first (the page puts the pinned ones on top and can turn the order round):
    each with its state (open / grown / dropped) and the pitch requests
    it seeded, and the titles of the ideas it grew into or goes with (None once deleted)."""
    names, reqs = {i["id"]: i["title"] for i in ideas}, ID.load_requests()
    out = []
    for s in sorted(ID.load_sparks(), key=lambda s: -s["id"]):
        d = dict(s, state=ID.spark_state(s), requests=[r["id"] for r in reqs if r.get("spark") == s["id"]],
                 titles={str(n): names.get(n) for n in [s.get("grown")] + s.get("links", []) if n is not None})
        if s.get("pics"):                            # its pictures, served by get_spark_pic only
            d["pics"] = [dict(p, url=SPARK_PIC_URL + p["file"]) for p in s["pics"]]
        out.append(d)
    return out


# ---------------------------------------------------------------- the sparks' pictures (#102)
# Uploaded as JSON {id, name, data: base64} (the page's file picker) and kept in my-notes/spark_pics/ (ideas.py checks
# the type by its bytes, the size, and makes the file's name). Served only here, never through /file/: a name made by
# ideas.py (16 hex digits and the type), looked up inside that folder, or 404.
SPARK_PIC_URL = "/api/ideas/spark-pic/"
PIC_BODY = ID.PIC_MAX * 4 // 3 + 4096                # base64 is a third bigger, plus the rest of the JSON
_isint = lambda v: isinstance(v, int) and not isinstance(v, bool)     # noqa: E731


def get_spark_pic(h, file):
    p = ID.spark_pic_path(file)
    if not p:
        return h._send(404, "not found")
    with open(p, "rb") as f:
        return h._send(200, f.read(), ID.PIC_TYPES[file.rsplit(".", 1)[1]])


def post_spark_pic(h):                               # {id, name, data}: a picture on spark id
    body = h._body(limit=PIC_BODY)
    if body is None:
        return
    if not ID.sparks_on():                           # Labs (#107)
        return h._send(400, ST.off_text("sparks"))
    sid, data = body.get("id"), body.get("data")
    if not _isint(sid):
        return h._send(400, "which spark?")
    if not isinstance(data, str) or not data:
        return h._send(400, "no picture came with it")
    try:
        raw = base64.b64decode(data, validate=True)
    except ValueError:                               # (binascii.Error is one)
        return h._send(400, "that picture didn't arrive whole: try again")
    try:
        ID.add_spark_pic(sid, raw, str(body.get("name") or ""))
    except ValueError as e:
        return h._send(400, str(e))
    return h._json(ideas_payload())


# ---------------------------------------------------------------- routes: ideas

def get_ideas(h):
    return h._json(ideas_payload())


def get_stills(h):                                   # the idea stills job (#42): progress, log, how many to draw
    return h._json(stills_status())


def post_stills(h):                                  # {id} = draw that idea's still again; {} = every one missing
    body = h._body()
    if body is None:
        return
    iid = body.get("id")
    try:
        return h._json(start_stills(iid if isinstance(iid, int) and not isinstance(iid, bool) else None))
    except ValueError as e:
        return h._json(dict(stills_status(), error=str(e)))


def post_stills_stop(h):
    return h._json(stop_stills())


def post_make(h):                                    # {id, name}: "Make this" (#42), never over an existing video
    body = h._body()
    if body is None:
        return
    try:
        return h._json(make_from_idea(body))
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        return h._json(dict(error=str(e)))


# what Sparks and links (a Labs feature, #107) do through POST /api/ideas: refused while it's off
SPARK_ACTS = ("spark", "spark_drop", "spark_back", "spark_delete", "spark_link", "spark_unlink", "spark_pin",
              "spark_unpin", "spark_merge", "spark_unpic", "link", "unlink")


def post_ideas(h):
    body = h._body()
    if body is None:
        return
    act, iid = body.get("action"), body.get("id")
    isint = lambda v: isinstance(v, int) and not isinstance(v, bool)
    if act in SPARK_ACTS and not ID.sparks_on():     # Labs (#107): off, say so; nothing it saved is touched
        return h._send(400, ST.off_text("sparks"))
    if act == "add" and str(body.get("title", "")).strip():
        spark = body.get("spark")                # grown from a spark (#102)
        try:
            ID.add(str(body["title"]), str(body.get("rule", "")), str(body.get("notes", "")), source="you",
                   spark=spark if isint(spark) else None,
                   **{k: str(body[k]) for k in (*ID.FIELD_KEYS, "for") if k in body})
        except ValueError as e:                  # a "for" that isn't a date or a season (#80), a used spark
            return h._send(400, str(e))
    elif act in ("spark", "spark_drop", "spark_back", "spark_delete", "spark_link", "spark_unlink", "spark_pin",
                 "spark_unpin", "spark_merge", "spark_unpic"):                                                                     # Sparks
        idea = body.get("idea")
        try:
            if act == "spark":
                ID.add_spark(body.get("text") if isinstance(body.get("text"), str) else "")
            elif not isint(iid):
                raise ValueError("which spark?")
            elif act in ("spark_drop", "spark_back"):
                ID.drop_spark(iid, back=act == "spark_back")
            elif act == "spark_delete":          # for good: dropped ones only, not one an idea grew from
                ID.delete_spark(iid)
            elif act in ("spark_pin", "spark_unpin"):   # to the top of the open list (open ones only)
                ID.pin_spark(iid, on=act == "spark_pin")
            elif act == "spark_unpic":           # {id, file}: take a picture off (and delete it)
                if not isinstance(body.get("file"), str):
                    raise ValueError("which picture?")
                ID.remove_spark_pic(iid, body["file"])
            elif act == "spark_merge":           # {id: the one kept, other, how: keep|other|join}: other is deleted
                other = body.get("other")
                if not isint(other):
                    raise ValueError("which spark to merge into it?")
                ID.merge_sparks(iid, other, body.get("how") if body.get("how") in ID.MERGE_HOW else "keep")
            elif not isint(idea):
                raise ValueError("which idea?")
            else:
                ID.link_spark(iid, idea, on=act == "spark_link")
        except ValueError as e:
            return h._send(400, str(e))
    elif act in ("link", "unlink"):              # links between ideas (#102 step 2): always the user's own
        to, kind = body.get("to"), body.get("kind")
        try:
            if not isint(iid) or not isint(to):
                raise ValueError("which two ideas?")
            if act == "link":                    # a new link, a new note, or keeping the assistant's guess
                ID.link(iid, to, kind if isinstance(kind, str) else "", str(body.get("note") or ""), by="user",
                        src=body.get("src") if body.get("src") in ID.LINK_SRC else None)
            else:                                # taken off or turned down: remembered as a no
                ID.unlink(iid, to, kind if isinstance(kind, str) and kind else None, by="user")
        except ValueError as e:
            return h._send(400, str(e))
    elif act == "update" and isinstance(iid, int):
        try:
            ID.update(iid, **{k: str(body[k]) for k in ("title", "rule", "notes", "status", "video", "for",
                                                         *ID.FIELD_KEYS) if k in body})
        except ValueError as e:
            return h._send(400, str(e))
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
            return h._send(400, str(e))
    elif act in ("pitch_cancel", "pitch_seen") and isinstance(iid, int):
        try:
            ID.set_request(iid, "cancelled" if act == "pitch_cancel" else "seen")
        except ValueError as e:
            return h._send(400, str(e))
    elif act == "ref" and isinstance(iid, int):
        try:
            ID.add_ref(iid, str(body.get("url", "")), str(body.get("title", "")))
        except ValueError as e:
            return h._send(400, str(e))
    elif act == "unref" and isinstance(iid, int):
        ID.remove_ref(iid, str(body.get("url", "")))
    elif act in ("score", "gate", "needs", "confirm") and isinstance(iid, int):   # the pitch card (#42): always
        try:                                                             # the user's own answer
            if act == "score":
                v = body.get("v")
                ID.set_score(iid, body.get("q"), v if isinstance(v, int) and not isinstance(v, bool)
                             else None if v is None else -1, str(body.get("note") or ""), by="user",
                             expected_version=body.get("version"))
            elif act == "gate":
                ID.set_gate(iid, str(body.get("gate", "")), body.get("v"), str(body.get("note") or ""),
                            by="user")
            elif act == "needs":
                ID.set_needs(iid, body.get("text"), by="user")
            else:
                ID.confirm(iid)
        except (TypeError, ValueError) as e:
            return h._send(400, str(e))
    else:
        return h._send(400, "bad request")
    return h._json(ideas_payload())


GET = [
    ("/api/ideas", get_ideas),
    ("/api/ideas/stills", get_stills),
    (r"^/api/ideas/spark-pic/([0-9a-f]{16}\.(?:png|jpg|webp|gif))$", get_spark_pic),
]
POST = [
    ("/api/ideas/stills", post_stills),
    ("/api/ideas/stills-stop", post_stills_stop),
    ("/api/ideas/make", post_make),
    ("/api/ideas/spark-pic", post_spark_pic),
    ("/api/ideas", post_ideas),
]
