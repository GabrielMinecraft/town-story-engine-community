"""The Studio page and the pages around it: the Screening room (#92), the Planning office (#91), History, the Moves
reference, the Channel page, Year in the Studio, the team (agents, credits, what each agent is busy with), Home's
What needs you, the Machine room and the Storage vault (#90), and their routes."""
import glob
import json
import os
import re
import shutil
import threading
import time
from urllib.parse import parse_qs, urlparse

from dashsrv.common import (
    BASES, ROOT, find, plan_doc, read_ledger, read_text, refresh_catalogues, review_dir, url_for, video_dir,
    video_names)
from dashsrv import health
import dashboard              # what hasn't moved to tools/dashsrv/ yet (#104)
import asset_previews as AP
import review as RV
import cleanup as CL
import ideas as ID
import upload as UP
import scorecard as SC
import channel as CH
import moves as MV
import settings as ST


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
    job = dashboard._render["job"]
    running = dict(name=job["name"], label=job["label"]) if job and job["kind"] == "compare" and "ended" not in job \
        else None
    poster = None
    if not made:                                      # the latest preview's poster (else the newest video's)
        def out_m(n):
            p = os.path.join(video_dir(n) or "", "out.mp4")
            return os.path.getmtime(p) if os.path.isfile(p) else 0
        names = sorted(video_names(), key=lambda n: (out_m(n), dashboard.last_changed(n) or 0), reverse=True)
        for n in names:
            poster = dashboard.poster_url(n)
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
            row["rendering"] = dashboard._render_active(d) is not None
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
    r["posters"] = {n: dashboard.poster_url(n) for n in r["names"]}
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
    waiting = []
    for n in video_names():
        if find(n, SET_ASIDE):                       # set aside for later: not waiting on anyone
            continue
        d = video_dir(n)
        row = ledger.get(n, {})
        uploaded = "uploaded" in row.get("status", "").lower()
        items = []
        if dashboard._render_active(d) is not None:
            p = dashboard.progress(n)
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
            st = {s["key"]: s["done"] for s in dashboard.stages(n)}
            wait = [s["label"] for s in dashboard.video_stops(n, rv, st) if s["waiting"]]   # only this video's level's stops
            if wait:
                items.append(dict(kind="approve", text="Ready for your OK: " + ", ".join(wait)))
            log, plan = os.path.join(d, "check_log.txt"), os.path.join(d, "plan.json")
            if os.path.exists(log) and dashboard.staged(n):
                _per, total = dashboard.parse_check(read_text(log))
                if os.path.exists(plan) and os.path.getmtime(plan) > os.path.getmtime(log):
                    items.append(dict(kind="check", text="plan.json changed since the last check"))
                elif total:
                    items.append(dict(kind="check", text="Last check found %d problem(s)" % total))
            gw = [g for g in dashboard.guessed_words(n) if g["run"] >= dashboard.GUESS_RUN]
            if gw:                           # the Studio's Timing checker: runs of caption words placed by guess
                first = gw[0]["at"]
                items.append(dict(kind="timing", text="%d caption word%s placed by guess%s: check %s" % (
                    len(gw), "" if len(gw) == 1 else "s", " (first at %.1f s)" % first if first is not None else "",
                    "it" if len(gw) == 1 else "them"), count=len(gw), words=[g["word"] for g in gw[:12]]))
            out = os.path.join(d, "out.mp4")
            if os.path.exists(out) and dashboard.out_kind(n) == "final" and dashboard._render_active(d) is None:
                items.append(dict(kind="upload", text="Final video ready to upload"))
        if items:
            waiting.append(dict(name=n, title=row.get("title", ""), status=row.get("status", ""), items=items,
                               thumb=dashboard.poster_url(n), changed=dashboard.last_changed(n)))
    order = dict(stalled=0, render=1, notes=2, approve=3, check=4, timing=4, upload=5)
    waiting.sort(key=lambda v: (min(order[i["kind"]] for i in v["items"]), -v["changed"]))
    all_ideas = ID.load()
    nxt = [dict(id=i["id"], title=i["title"], rule=i.get("rule", "")) for i in all_ideas if i.get("status") == "next"]
    counts = {}
    for i in all_ideas:
        counts[i.get("status", "new")] = counts.get(i.get("status", "new"), 0) + 1
    dated = [dict(id=i["id"], title=i["title"], text=ID.due_line(i, w), days=w["days"])   # saved for a date (#80)
             for i, w in ID.due(all_ideas)]
    return dict(videos=waiting, ideas=nxt, idea_counts=counts, ideas_total=len(all_ideas), dated=dated)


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
    st = health.setup_health()
    last = st["last"]
    if not st["running"] and (not last or time.time() - last.get("at", 0) > SETUP_STALE):
        st = health.start_setup_check()
    return dict(disk=dict(total=u.total, free=u.free, used=u.used, level=level, low=DISK_LOW, tight=DISK_TIGHT),
                sizes=sizes, sizes_at=at or None, vault=None if vault is None else _vault_now(vault),
                setup=(last or {}).get("items"), setup_at=(last or {}).get("at"),
                setup_running=st["running"])        # whether it's rendering: the Studio's own RENDER


# ---------------------------------------------------------------- routes: the Studio

def get_history(h):
    return h._json(history())


def get_machine(h):                                  # the Studio's Machine room: disk, folder sizes, setup
    return h._json(machine())


def get_screening(h):                                # the Studio's Screening room: every video's comparisons (#92)
    return h._json(screening())


def get_planning(h):                                 # the Studio's Planning office: what's coming (#91)
    return h._json(planning())


def get_progress_summary(h):                         # Golden Lantern: tools/progress.py, worked out fresh
    import progress as PG                            # (/api/progress/<name> is a render's progress)
    q = parse_qs(urlparse(h.path).query)
    if q.get("year"):
        try:
            y = int(q["year"][0])
        except ValueError:
            return h._send(400, "year must be a number")
        return h._json(year_payload(y))
    PG.seed_start()                                  # once per install: first steps done go on quietly
    PG.settle_challenges()                           # this week's challenge holds all week
    r = PG.compute()
    up = any(x["key"] == "upload" and x["done"] for x in r["start"]["steps"])
    r["start"]["show"] = dashboard.getting_started() and not up    # Home's card, until the first upload
    return h._json(r)


def get_agents(h):                                   # the real team, for the Studio's workers
    return h._json(dict(agents=agents()))


def get_credits(h):                                  # the Studio's wall of fame, from CREDITS.md
    return h._json(dict(credits=credits()))


def get_agent_work(h):                               # which agents' files just changed: busy in the Studio
    return h._json(dict(work=agent_work(), busy_for=BUSY_FOR))


def get_home(h):
    return h._json(home())


def get_channel(h):
    return h._json(channel_payload())


def get_moves(h):
    return h._json(moves_payload())


def post_progress_break(h):                          # {week, on}: plan a break this week or next, or take it back
    import datetime
    import progress as PG
    body = h._body()
    if body is None:
        return
    today = datetime.date.today()
    ok_weeks = (PG.week_of(today), PG.week_of(today + datetime.timedelta(days=7)))
    wk = str(body.get("week", ""))
    if wk not in ok_weeks:
        return h._json(dict(error="a break can be planned for this week or next (%s or %s)" % ok_weeks))
    try:
        (PG.mark_break if body.get("on", True) else PG.unmark_break)(wk)
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))
    return h._json(dict(ok=True))


def post_challenge_reroll(h):                        # swap this week's challenge, once a week
    import progress as PG
    if h._body() is None:
        return
    try:
        c = PG.reroll()
    except ValueError as e:
        return h._json(dict(error=str(e)))
    return h._json(dict(ok=True, challenge=c))


def post_progress_seen(h):                           # {ids: [...]}: the Studio celebrated these unlocks
    import progress as PG
    body = h._body()
    if body is None:
        return
    ids = body.get("ids")
    if not isinstance(ids, list):
        return h._json(dict(error="ids should be a list"))
    earned = {u["id"]: u for u in PG.compute()["unlocks"]}
    fresh = [i for i in ids if isinstance(i, str) and i in earned and earned[i]["new"]]
    if fresh:
        PG.mark_seen(fresh)
    return h._json(dict(ok=True, seen=fresh))


def post_channel(h):                                 # {action: add | hook | delete, name, ...}
    body = h._body()
    if body is None:
        return
    name, act = str(body.get("name", "")), body.get("action")
    if name not in video_names() and name not in read_ledger():
        return h._json(dict(error="no video called %r" % name))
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
            return h._send(400, "bad request")
    except (ValueError, OSError) as e:
        return h._json(dict(error=str(e)))
    return h._json(channel_payload(data))


GET = [
    ("/api/history", get_history),
    ("/api/machine", get_machine),
    ("/api/screening", get_screening),
    ("/api/planning", get_planning),
    ("/api/progress-summary", get_progress_summary),
    ("/api/agents", get_agents),
    ("/api/credits", get_credits),
    ("/api/agent-work", get_agent_work),
    ("/api/home", get_home),
    ("/api/channel", get_channel),
    ("/api/moves", get_moves),
]
POST = [
    ("/api/progress-break", post_progress_break),
    ("/api/challenge-reroll", post_challenge_reroll),
    ("/api/progress-seen", post_progress_seen),
    ("/api/channel", post_channel),
]
