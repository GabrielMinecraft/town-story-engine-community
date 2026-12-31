"""Golden Lantern: the studio's progress, worked out fresh every time from files that already exist.

    python make_video.py progress                  streak, milestones, clean work, variety, records
    python make_video.py progress --year 2026      "Year in the Studio": the recap for one year
    python make_video.py progress --break 2026-W52 mark a week as a break (holidays: the streak keeps going)
    python make_video.py progress --unbreak 2026-W52   take a planned break back (Home's This week card does both)
    python make_video.py progress --seen           mark every unlock as celebrated (the Studio shows new ones once)
    python make_video.py progress --reroll         swap this week's challenge for another (once a week)
    python make_video.py progress --remind         one line: which channel numbers are due, or that none are

Reads (never changes): my-notes/video-ledger.md (what shipped when), my-notes/channel-stats.json (retention),
my-notes/ideas.json (the backlog), bounce/clips/*/plan.json (what each video used) and bounce/clips/*/worklog.jsonl
(clean work, tools/worklog.py), plus review.json notes, settings.json and assets/bundled.json for the first steps.
The only state of its own is my-notes/progress.json:
{"seen": [unlock ids already celebrated], "breaks": ["2026-W52", ...], "start_seeded": true once seed_start() ran,
 "challenges": [{"week", "id", "rerolled", "done", "video"}], "reminded": the last date the assistant was told}.

Rules: reward quality, not speed or volume.
- The streak is weekly (Monday to Sunday). A video counts as shipped when the ledger says uploaded, or on its
  scheduled date once that date has come. A week keeps the streak if a video shipped in it, it's marked as a break,
  or it's the one missed week forgiven each calendar month. The week in progress never breaks it.
- "check passed first time" counts once per version of plan.json (worklog's plan hash), so rerunning check until
  it passes earns nothing.
- Records only use readings taken 7+ days after the video's ledger date (early numbers move too much).
- Channel numbers are due on day 2 (the early reading) and day 7 (the settled one, with retention when YouTube
  shows one; any day-7 reading settles it) after a video ships; compute()["readings"]["due"] lists them (Home's
  "Enter numbers" card, the Studio's Growth room), and ["unsettled"] lists the videos with no day-7 reading yet
  (the Channel page marks them "not settled yet").
- Keeping the numbers current (upkeep()): a reading is overdue GRACE (3) days after it becomes due. A week
  with numbers due and none overdue is kept up; that's a mark beside the streak ("on time in 2 of the streak's 3
  weeks") and unlocks at 4 / 12 / 26 kept weeks, but it never costs the streak. compute()["upkeep"], and
  ["readings"]["overdue"] / ["current"] (% of videos out with nothing overdue).
- Platforms (tools/channel.py): readings are due on each platform a video went to (each due row has its
  "platform"; ["unsettled_by"] per platform). Records, hook averages and the channel challenges use only the main
  platform (settings.json "platforms", the first one), since YouTube and TikTok audiences behave differently.
- compute()["rewards"] turns the unlocks into the Studio's pieces: trophies, lanterns and the plaque (see
  TROPHIES and LANTERNS below). The Studio celebrates new ones once, then marks them seen (/api/progress-seen).
- First steps (START below): nine first-time milestones, six from set up to first upload plus three extras;
  compute()["start"] feeds Home's "Getting started" card and ["rewards"]["certificates"] the office's certificate
  wall. seed_start() runs once per install: one that already has work gets what it's done marked seen, quietly.
- The weekly challenge (the pool is tools/challenges.py): one a week, checked from the files of a video
  that ships that week; compute()["challenges"] and this_week()["challenge"]. See _challenge() for the rules.
- Clean scripts: a video whose script passed scriptcheck (no FAILs) before its voice was made AND whose
  scorecard (scripts/<name>.md "score: n/22") is scorecard.WRITE_AT (15) or more. Unlocks at 1 / 5 / 10 / 25
  (clean_script_*), which join the clean-work trophy (the shelf's 7 spots are full), and the Script room's lantern.
- Records: best retention (day 7, main platform), quickest idea to upload (ideas.json "created" to the ship
  date of its "video"), cleanest first check (fewest problems, work log), best script score; plus the longest streak
  and first-try checks. A record needs 2+ videos to compare; ties go to whoever got there first. Each holder is a
  record_<kind>_<video> unlock, so a new record is celebrated once like any reward.
- Hook mastery (hook_mastery(), #30): per hook type (channel.py HOOKS), bronze at HOOK_USE (3) videos out with it,
  silver when HOOK_SILVER (3) settled day-7 readings with 100+ views (the channel challenges' bar, main platform)
  average at or above the channel's, gold at HOOK_GOLD (6) readings HOOK_GOLD_LEAD (5) points above it. Worked out
  fresh, so a tier can drop with the numbers. hook_<type>_<metal> unlocks; compute()["hooks"] feeds the Channel
  page, ["rewards"]["medals"] the medals under the Growth plaque.
- Problems fixed: check problems put right (worklog problems_fixed: a video's first check's problems minus its
  last's) plus guessed caption words moved into place on the video page (worklog captions_fixed, tools/captime.py),
  demo left out: fixes_5 / 25 / 100, upkeep-style credit; fixes_5 lights the Study.
- What's next (ladder()): every unlock there is, earned or not, with have / need, what's left in words and the
  piece it becomes; compute()["next"]["closest"] = the three nearest (Home's This week card, the command line),
  ["all"] = the Studio's full list.
- Dashboard themes (THEME_UNLOCKS): Golden Lantern at a gold trophy (any kind), Neon Circuit at a 4-week streak
  (the longest counts), Silver Screen at 10 videos out, Copper Wire at 10 plans that passed check the first
  time. Each is a theme_<name> unlock in the ladder, so it's in
  "what's next", celebrated once (with a "Try it" button in the Studio) and picked in Settings > Appearance.
  compute()["themes"] = {theme: dict(earned, what, left)}. With the gamify switch off every theme is open
  (tools/dashsrv/prefs.py theme_locks()).

Everything takes root= (the repo folder), so a small sample folder can test each reward without touching real data.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenges as CH  # noqa: E402
import channel as CHN  # noqa: E402
import kits as KT  # noqa: E402
import scorecard as SC  # noqa: E402
import worklog as WL  # noqa: E402

DAY7 = 7                                   # a reading this many days after the ledger date counts for records
SHIP_MILESTONES = (1, 5, 10, 25, 50, 100)
STREAK_MILESTONES = (2, 4, 8, 12, 26, 52)


# ---------------------------------------------------------------- reading the files
def _p(root, *parts):
    return os.path.join(root, *parts)


def _json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _date(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def ledger(root=ROOT):
    """[dict(date, name, title, status)] in file order, test renders left out."""
    out = []
    try:
        lines = open(_p(root, "my-notes", "video-ledger.md"), encoding="utf8", errors="replace").read().splitlines()
    except OSError:
        return out
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not _date(cells[0]):
            continue
        if "test" in cells[3].lower():
            continue
        out.append(dict(date=_date(cells[0]), name=cells[1], title=cells[2], status=cells[3]))
    return out


def shipped(rows, today):
    """{name: ship date} for every video that is out: "uploaded on <date>" (that day; an old plain "uploaded" row:
    its ledger date, the day the row was written), or "scheduled for <date>" once that date has come. A hand-typed
    "uploaded <date>" / "scheduled <date>" (no "on" / "for") reads the same: without it, a row said "uploaded
    2026-12-31" and fell back to its ledger date a week earlier, so day-7 numbers were asked for on day 0."""
    out = {}
    for r in rows:
        st = r["status"].lower()
        m = re.search(r"scheduled\s+(?:for\s+)?(\d{4}-\d\d-\d\d)", st)
        if st.startswith("uploaded") or "uploaded" in st.split(";")[0]:
            u = re.search(r"uploaded\s+(?:on\s+)?(\d{4}-\d\d-\d\d)", st)
            out[r["name"]] = (_date(u.group(1)) if u else None) or r["date"]
        elif m and _date(m.group(1)) and _date(m.group(1)) <= today:
            out[r["name"]] = _date(m.group(1))
    return out


def state(root=ROOT):
    s = _json(_p(root, "my-notes", "progress.json"), {})
    ch = [c for c in s.get("challenges") or [] if isinstance(c, dict) and c.get("week") and c.get("id")]
    return dict(seen=list(s.get("seen") or []), breaks=list(s.get("breaks") or []),
                start_seeded=bool(s.get("start_seeded")), challenges=ch, reminded=s.get("reminded"))


def _save_state(root, s):
    path = _p(root, "my-notes", "progress.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(dict(seen=sorted(set(s["seen"])), breaks=sorted(set(s["breaks"])),
                       start_seeded=bool(s.get("start_seeded")),
                       challenges=sorted(s.get("challenges") or [], key=lambda c: c["week"]),
                       **({"reminded": s["reminded"]} if s.get("reminded") else {})), f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


# ---------------------------------------------------------------- the streak
def week_of(d):
    y, w, _ = d.isocalendar()
    return "%d-W%02d" % (y, w)


def _monday(d):
    return d - dt.timedelta(days=d.weekday())


def _week_monday(week):
    """'2026-W52' -> the date of that week's Monday."""
    y, w = week.split("-W")
    return dt.date.fromisocalendar(int(y), int(w), 1)


def streaks(ship_dates, breaks, today):
    """(current streak, longest streak, [weeks forgiven]) in weeks. A week with no video keeps the streak if it's a
    marked break or the first missed week of its calendar month (by the week's Monday); breaks and forgiven weeks
    keep the streak alive but don't add to it. The week in progress never breaks it."""
    return _streak_walk(ship_dates, breaks, today)[:3]


def _streak_walk(ship_dates, breaks, today):
    """streaks(), plus the Mondays of the weeks with a video in the current streak (oldest first)."""
    if not ship_dates:
        return 0, 0, [], []
    weeks = {_monday(d) for d in ship_dates}
    breaks = set(breaks)
    cur, best, run, forgiven, used, run_weeks = 0, 0, 0, [], set(), []
    w, end = min(weeks), _monday(today)
    while w <= end:
        if w in weeks:
            run += 1
            run_weeks.append(w)
        elif week_of(w) in breaks:
            pass
        elif w == end:                          # this week isn't over yet
            pass
        elif (w.year, w.month) not in used:
            used.add((w.year, w.month))
            forgiven.append(week_of(w))
        else:
            run, forgiven, run_weeks = 0, [], []    # broken: what was forgiven before no longer matters
        best = max(best, run)
        w += dt.timedelta(days=7)
    cur = run
    return cur, best, forgiven, run_weeks


def week_marks(ship_dates, breaks, today, n=12):
    """The last n weeks for the Studio's wall calendar, oldest first: [{week, monday, mark, now}]. mark is out (a
    video went out), break (a planned break), free (the month's free week kept the streak), missed (it ended the
    streak), open (this week, nothing out yet) or none (before the first video). Walks like _streak_walk."""
    weeks = {_monday(d) for d in ship_dates}
    breaks, used, out = set(breaks), set(), {}
    end = _monday(today)
    w = min(weeks) if weeks else end
    while w <= end:
        if w in weeks:
            m = "out"
        elif week_of(w) in breaks:
            m = "break"
        elif w == end:
            m = "open"
        elif (w.year, w.month) not in used:
            used.add((w.year, w.month))
            m = "free"
        else:
            m = "missed"                          # this week ended the streak
        out[w] = m
        w += dt.timedelta(days=7)
    first = end - dt.timedelta(days=7 * (n - 1))
    return [dict(week=week_of(d), monday=d.isoformat(), now=d == end,
                 mark=out.get(d, "break" if week_of(d) in breaks else "none"))
            for d in (first + dt.timedelta(days=7 * i) for i in range(n))]


# ---------------------------------------------------------------- channel results
# Every reading belongs to one platform (tools/channel.py): youtube when it says nothing. Records, hook averages
# and the challenges compare videos within the main platform only (settings.json "platforms", the first one), since
# the two audiences behave differently; readings are due on each platform a video went to.
def platforms(root=ROOT):
    """settings.json "platforms" of this install (or sample folder), the main one first."""
    return CHN.platforms(_json(_p(root, "settings.json"), {}))


def _reads(v, platform):
    return [r for r in (v or {}).get("readings") or [] if CHN.platform_of(r) == platform]


def day7_retention(stats, ship, platform="youtube"):
    """{name: retention %} from the newest reading on that platform taken DAY7+ days after the video's ship date."""
    out = {}
    for n, v in (stats.get("videos") or {}).items():
        d0 = ship.get(n)
        if not d0:
            continue
        for r in _reads(v, platform):
            d = _date(r.get("date"))
            if d and (d - d0).days >= DAY7 and isinstance(r.get("retention"), (int, float)):
                out[n] = r["retention"]                 # readings are oldest first: the newest wins
    return out


DAY2 = 2                                   # the early reading: views and stayed settle a little after two days


def readings_due(stats, ship, today, default=("youtube",)):
    """Channel numbers to type in: [dict(name, platform, day, since)] for every video that's out, once per
    platform it went to (channel.platforms_of(); default = settings.json "platforms").
    day 7 is due once the video is 7+ days out and has no reading on that platform from day 7 on. A day-7 reading
    without a retention (YouTube shows none for a handful of views) still settles it; only records and hook averages
    need the retention, so such a video stays out of them. day 2 is due from day 2 to day 6 when it has no reading
    from day 2 on. since = the date it became due. Oldest first, so the most overdue comes first."""
    vids = stats.get("videos") or {}
    out = []
    for n, d0 in ship.items():
        age = (today - d0).days
        for pf in CHN.platforms_of(vids.get(n), default):
            reads = [d for d in (_date(r.get("date")) for r in _reads(vids.get(n), pf)) if d]
            if age >= DAY7:                     # any day-7 reading settles it: YouTube shows no retention for a
                if not any((d - d0).days >= DAY7 for d in reads):   # handful of views (records still need one)
                    out.append(dict(name=n, platform=pf, day=7, since=(d0 + dt.timedelta(days=DAY7)).isoformat()))
            elif age >= DAY2:
                if not any((d - d0).days >= DAY2 for d in reads):
                    out.append(dict(name=n, platform=pf, day=2, since=(d0 + dt.timedelta(days=DAY2)).isoformat()))
    order = {p: i for i, p in enumerate(default)}
    return sorted(out, key=lambda x: (x["since"], x["name"], order.get(x["platform"], 9)))


def unsettled(stats, ship, platform="youtube", default=("youtube",)):
    """Videos out on that platform with no reading there from day 7 on yet: the Channel page marks them "not
    settled yet", and records and hook averages leave them out. Sorted by name."""
    vids = stats.get("videos") or {}
    out = []
    for n, d0 in ship.items():
        if platform not in CHN.platforms_of(vids.get(n), default):
            continue
        ds = [_date(r.get("date")) for r in _reads(vids.get(n), platform)]
        if not any(d and (d - d0).days >= DAY7 for d in ds):
            out.append(n)
    return sorted(out)


GRACE = 3                    # days after a reading becomes due before it's overdue
UPKEEP_MILESTONES = (4, 12, 26)


def _spans(stats, ship, today, default=("youtube",), grace=0):
    """[(start, end)] every spell when a reading was due (grace=0) or overdue (grace=GRACE), past or present, per
    video and platform it went to. end = the date of the reading that settled it (for day 2 also day 7, when the
    day-2 reading stops being asked for), None while it still hasn't come in. Spells that start after today, or
    end before they start, are left out. Reading dates are the dates typed in ("read on")."""
    vids = stats.get("videos") or {}
    out = []
    for n, d0 in ship.items():
        for pf in CHN.platforms_of(vids.get(n), default):
            reads = sorted(d for d in (_date(r.get("date")) for r in _reads(vids.get(n), pf)) if d)
            for day, stop in ((DAY2, d0 + dt.timedelta(days=DAY7)), (DAY7, None)):
                start = d0 + dt.timedelta(days=day + grace)
                got = next((d for d in reads if (d - d0).days >= day), None)
                if got and not grace:           # due: the day it came in still counts (read on the day it's due)
                    got += dt.timedelta(days=1)
                end = min(x for x in (got, stop) if x) if (got or stop) else None
                if start <= today and (end is None or start < end):
                    out.append((start, end))
    return out


def _hits(spans, a, b):
    """Whether any spell touches the days a..b (both included)."""
    return any(s <= b and (e is None or e > a) for s, e in spans)


def upkeep(stats, ship, today, run_weeks=(), default=("youtube",)):
    """Keeping the channel numbers current, separate from the streak: it never costs one.
    - overdue: due rows (readings_due()) still missing GRACE+ days after they became due;
    - current: % of the (video, platform) pairs that are out with nothing overdue right now;
    - weeks_kept: finished weeks that had numbers due and none went overdue (weeks with nothing due don't count
      either way); unlocks at UPKEEP_MILESTONES;
    - streak_weeks / streak_on_time: of the current streak's weeks with a video, how many had nothing overdue (the
      week in progress counts so far);
    - this_week: True (numbers due, none overdue), False (something overdue) or None (nothing due) so far."""
    due_sp = _spans(stats, ship, today, default, 0)
    late_sp = _spans(stats, ship, today, default, GRACE)
    this_mon = _monday(today)
    kept = 0
    if ship:
        w = _monday(min(ship.values()))
        while w < this_mon:
            sun = w + dt.timedelta(days=6)
            if _hits(due_sp, w, sun) and not _hits(late_sp, w, sun):
                kept += 1
            w += dt.timedelta(days=7)
    on_time = sum(1 for w in run_weeks if not _hits(late_sp, w, min(w + dt.timedelta(days=6), today)))
    now = None if not _hits(due_sp, this_mon, today) else not _hits(late_sp, this_mon, today)
    overdue = [d for d in readings_due(stats, ship, today, default)
               if (today - _date(d["since"])).days >= GRACE]
    vids = stats.get("videos") or {}
    pairs = [(n, pf) for n in ship for pf in CHN.platforms_of(vids.get(n), default)]
    late = {(d["name"], d["platform"]) for d in overdue}
    current = round(100.0 * sum(1 for p in pairs if p not in late) / len(pairs)) if pairs else 100
    return dict(overdue=overdue, current=current, weeks_kept=kept, grace=GRACE,
                streak_weeks=len(run_weeks), streak_on_time=on_time, this_week=now)


def reminder(root=ROOT, today=None):
    """The channel-numbers reminder for anyone who doesn't open the dashboard: the channel numbers due, in one line, or None.
    dict(text, due, overdue). "3 videos need their day-7 numbers and 1 video needs its day-2 numbers (<name>, ...; 1 overdue)"."""
    today = today or dt.date.today()
    ship = shipped(ledger(root), today)
    pfs = platforms(root)
    due = readings_due(_json(_p(root, "my-notes", "channel-stats.json"), {}), ship, today, pfs)
    if not due:
        return None
    late = [d for d in due if (today - _date(d["since"])).days >= GRACE]
    parts = []
    for day in (7, 2):
        n = len({d["name"] for d in due if d["day"] == day})
        if n:
            parts.append("%d video%s %s %s day-%d numbers" % (n, "" if n == 1 else "s", "needs" if n == 1 else "need",
                                                           "its" if n == 1 else "their", day))
    names = list(dict.fromkeys(d["name"] + (" on %s" % CHN.LABEL[d["platform"]] if len(pfs) > 1 else "") for d in due))
    text = "%s (%s%s%s)" % (" and ".join(parts), ", ".join(names[:4]), ", ..." if len(names) > 4 else "",
                            "; %d overdue, %d+ days past due" % (len(late), GRACE) if late else "")
    return dict(text=text, due=due, overdue=len(late))


def remind_assistant(root=ROOT, today=None):
    """The session-start hook's text (.claude/settings.json), or "" when there's nothing to say: no numbers
    due, settings.json "numbers_reminder" is off, or the assistant was already told today (progress.json
    "reminded"). Never raises: a broken reminder must not get in the way of a session."""
    try:
        today = today or dt.date.today()
        if str((_json(_p(root, "settings.json"), {}) or {}).get("numbers_reminder", True)).lower() in ("false", "off", "no", "0"):
            return ""
        st = state(root)
        if st.get("reminded") == today.isoformat():
            return ""
        r = reminder(root, today)
        if not r:
            return ""
        st["reminded"] = today.isoformat()
        _save_state(root, st)
        return ("Channel numbers reminder (from `python make_video.py progress --remind`): %s. Tell the user once, "
                "in one short line at a natural point early on (not in place of what they asked), and offer to help type "
                "them in: the dashboard's Channel page (Home's Enter numbers card opens each one), or they read them out "
                "and you save them with tools/channel.py. Don't repeat it this session. It's off in Settings > Streaks & "
                "rewards, or settings.json \"numbers_reminder\": false." % r["text"])
    except Exception:                                # noqa: BLE001
        return ""


def last_reading(stats):
    """The date of the newest channel reading of any video (None when there are none)."""
    ds = [_date(r.get("date")) for v in (stats.get("videos") or {}).values() for r in v.get("readings") or []]
    ds = [d for d in ds if d]
    return max(ds).isoformat() if ds else None


def latest_retention(stats, platform="youtube"):
    """{name: the newest retention reading on that platform}, day 7 or not (for the recap, marked as early when it
    isn't)."""
    out = {}
    for n, v in (stats.get("videos") or {}).items():
        for r in _reads(v, platform):
            if isinstance(r.get("retention"), (int, float)):
                out[n] = r["retention"]
    return out


# ---------------------------------------------------------------- what each video used
def plans(root=ROOT):
    """{video: plan dict} for every bounce/clips/<name>/plan.json."""
    out = {}
    for p in sorted(glob.glob(_p(root, "bounce", "clips", "*", "plan.json"))):
        plan = _json(p, None)
        if isinstance(plan, dict):
            out[os.path.basename(os.path.dirname(p))] = plan
    return out


def used(plan, clip=None):
    f = KT.features(plan, clip)
    cast = plan.get("cast") or {}
    f["characters"] = set(cast.values()) if isinstance(cast, dict) else set()
    return f


# ---------------------------------------------------------------- first steps for beginners
# (key, title, the next step in plain words, what to say to the assistant). The first six are the path to a first
# upload, in order (Home's "Getting started" card walks it); the last three are extras. Each fills a frame on the
# certificate wall in your Studio office. All read from files that already exist; bounce/clips/demo (the setup
# skill's test video) only counts for "set up".
START = (
    ("setup", "Set up", "Install what the engine needs and make the test video.", 'Say "set me up".'),
    ("voice", "First voice", "Write a script and make its voice.", 'Say "make a video" and give it an idea, or paste a script.'),
    ("preview", "First preview", "Make a quick preview to see it move.", 'Say "make a preview".'),
    ("check", "First clean check", "Check the staging until it passes.", 'Say "check it".'),
    ("final", "First final", "Render the full-size video and verify it.", 'Say "render the final".'),
    ("upload", "First upload", "Post it, then mark it uploaded on the Upload page.", 'Say "get it ready to upload".'),
    ("character", "First character of your own", "Make a character that isn't in the bundled cast.",
     'Click New character on the Assets page (Characters), or say "make a new character".'),
    ("set", "First set of your own", "Build a set the engine didn't come with.", 'Say "build a new set for ..." and describe it.'),
    ("note", "First note answered", "Leave a note on a video's page and have it fixed.", "Write a note on a video's page, then say \"fix my notes\"."),
)
PATH = 6                                       # START[:PATH] = the path to a first upload
DEMO = "demo"


def bundled(root=ROOT):
    """assets/bundled.json: the characters and sets the engine ships with (tools/bundled.py writes it), so "of your
    own" can tell yours apart. None when it's missing: then nothing counts as yours."""
    b = _json(_p(root, "assets", "bundled.json"), None)
    return b if isinstance(b, dict) else None


def first_steps(root, ship, logs, sets=None):
    """[dict(id, key, title, next, say, done)] for START, in order."""
    clips = [d for d in glob.glob(_p(root, "bounce", "clips", "*")) if os.path.isdir(d)]
    mine = [d for d in clips if os.path.basename(d) != DEMO]
    has = lambda rel, ds: any(os.path.exists(os.path.join(d, rel)) for d in ds)   # noqa: E731
    b = bundled(root)
    done = dict(
        setup=os.path.exists(_p(root, "settings.json")) or has("out.mp4", [_p(root, "bounce", "clips", DEMO)]),
        voice=any(os.path.exists(os.path.join(d, "audio", "vo.wav")) and os.path.exists(os.path.join(d, "timings.json"))
                  for d in mine),
        preview=any(has(f, mine) for f in ("out.mp4", "preview_log.txt", "final_log.txt")),
        # videos from before the work log (no check / verify lines): every render runs check first and stops on
        # problems, and final runs verify by itself, so a finished render stands in for them
        check=any(s.get("checks_ok") for n, s in logs.items() if n != DEMO) or any(
            not (logs.get(os.path.basename(d)) or {}).get("checks") and (
                has("preview_log.txt", [d]) or has("final_log.txt", [d])) for d in mine),
        final=any(s.get("verify_last") == 0 for n, s in logs.items() if n != DEMO) or any(
            (logs.get(os.path.basename(d)) or {}).get("verify_last") is None and has("final_log.txt", [d]) for d in mine),
        upload=bool(ship),
        character=bool(b) and bool({os.path.basename(os.path.dirname(p)) for p in
                                    glob.glob(_p(root, "assets", "avatars_classic", "*", "avatar.json"))}
                                   - set(b.get("characters") or [])),
        set=bool(b) and bool(set(all_sets(root) if sets is None else sets) - set(b.get("sets") or [])),
        note=any(n.get("status") == "done" for d in mine
                 for n in (_json(os.path.join(d, "review.json"), {}) or {}).get("notes") or []),
    )
    return [dict(id="start_" + k, key=k, title=t, next=nx, say=say, done=bool(done[k])) for k, t, nx, say in START]


def seed_start(root=ROOT):
    """Once per install: an install that already has work (a voice in a video other than the demo) gets the
    first steps it has done marked as seen, so they go on the wall with no celebration. A new install starts with
    none seen, so each one is celebrated as it happens. Writes progress.json only the first time."""
    s = state(root)
    if s["start_seeded"]:
        return False
    steps = compute(root)["start"]["steps"]
    if any(x["done"] for x in steps if x["key"] in ("voice", "upload")):
        s["seen"] += [x["id"] for x in steps if x["done"]]
    s["start_seeded"] = True
    _save_state(root, s)
    return True


# ---------------------------------------------------------------- the weekly challenge
CHALLENGE_MILESTONES = (1, 5, 10, 25)
GENTLE_DAYS = 21                 # from the last video's Monday: 2+ whole weeks with nothing out -> an easy one


def _challenge(root, today, ship, pl, feats, stats, ret7, st, sets=None, creature_names=None):
    """(the week's challenge for the dashboard, the pool by id, ids used in the last NO_REPEAT weeks).
    The pick for a week is stored in progress.json the first time it's shown (settle_challenges), so it holds all
    week; until then it's worked out the same way every time. Easy on even ISO weeks and stretch on odd ones, but
    always easy after 2+ weeks with nothing out (a gentle way back). A week's challenge is done when a video that
    ships in that week meets it (a scheduled video counts in the week it's scheduled for, like the streak)."""
    music_default = (_json(_p(root, "settings.json"), {}) or {}).get("music") or "library"
    clip = lambda n: _p(root, "bounce", "clips", n)                              # noqa: E731
    used = dict(kits={k["name"] for k in KT.kits([(n, clip(n), pl[n]) for n in pl]) if k["videos"]},
                sets=set().union(*[f["sets"] for f in feats.values()]) if feats else set(),
                creatures=set().union(*[f["creatures"] for f in feats.values()]) if feats else set(),
                music={KT.music_of(n, clip(n), pl[n], music_default)[0] for n in pl})
    chal = CH.pool(used, all_sets(root) if sets is None else sets, stats, ship, ret7, creature_names,
                   platform=platforms(root)[0])
    hist = {h["week"]: h for h in st["challenges"]}
    wk, mon = week_of(today), _monday(today)
    cache = {}

    def done_by(cid, week):
        """The first video (by name) shipped in that week that meets the challenge, or None."""
        if cid not in chal:
            return None
        for n in sorted(n for n, d in ship.items() if _monday(d) == _week_monday(week) and n in pl):
            if n not in cache:
                cache[n] = CH.video(root, n, pl[n], feats[n], music_default)
            if CH.met(chal[cid], cache[n], stats):
                return n
        return None

    recent = {h["id"] for w, h in hist.items() if w != wk and 0 < (mon - _week_monday(w)).days <= 7 * CH.NO_REPEAT}
    last = max(ship.values()) if ship else None
    gentle = last is None or (mon - _monday(last)).days >= GENTLE_DAYS
    level = CH.EASY if gentle or today.isocalendar()[1] % 2 == 0 else CH.STRETCH
    cur = hist.get(wk)
    cid = cur["id"] if cur and cur["id"] in chal else CH.pick(wk, level, chal, recent)
    past = []
    for w in sorted(hist):
        if w == wk:
            continue
        h = hist[w]
        n = h.get("video") if h.get("done") else done_by(h["id"], w)
        past.append(dict(week=w, id=h["id"], text=(chal.get(h["id"]) or {}).get("text", h["id"]), done=bool(n), video=n))
    current = None
    if cid:
        n = done_by(cid, wk)
        current = dict(CH.public(chal[cid]), week=wk, done=bool(n), video=n, gentle=gentle,
                       rerolled=bool(cur and cur.get("rerolled")), stored=bool(cur))
        current["can_reroll"] = not current["done"] and not current["rerolled"]
    done_weeks = [p for p in past if p["done"]] + ([current] if current and current["done"] else [])
    learned = None                                 # credit for learning: did the latest challenge video beat your average?
    for p in sorted(done_weeks, key=lambda p: p["week"], reverse=True):
        if p["video"] in ret7:
            others = [r for m, r in ret7.items() if m != p["video"]]
            if others:
                avg = sum(others) / len(others)
                learned = dict(week=p["week"], text=p["text"], video=p["video"], retention=ret7[p["video"]],
                               average=round(avg, 1), beat=ret7[p["video"]] > avg)
            break
    out = dict(current=current, done=len(done_weeks), history=past[-8:], learned=learned, pool_open=sum(
        1 for c in chal.values() if c["open"]))
    return out, chal, recent


def _challenge_inputs(root, today):
    rows = ledger(root)
    ship = shipped(rows, today)
    st = state(root)
    stats = _json(_p(root, "my-notes", "channel-stats.json"), {})
    pl = plans(root)
    feats = {n: used(p, _p(root, "bounce", "clips", n)) for n, p in pl.items()}
    return ship, pl, feats, stats, day7_retention(stats, ship, platforms(root)[0]), st


def settle_challenges(root=ROOT, today=None):
    """Store this week's pick (so it holds all week, even if the pool changes) and what earlier weeks earned (so a
    later edit can't take it back). Run by the dashboard and the command line, like seed_start. Writes only on a
    change."""
    today = today or dt.date.today()
    ship, pl, feats, stats, ret7, st = _challenge_inputs(root, today)
    ch, _chal, _recent = _challenge(root, today, ship, pl, feats, stats, ret7, st)
    hist = {h["week"]: dict(h) for h in st["challenges"]}
    changed = False
    for p in ch["history"]:
        h = hist.get(p["week"])
        if h and p["done"] and not h.get("done"):
            h.update(done=True, video=p["video"])
            changed = True
    c = ch["current"]
    if c:
        h = hist.setdefault(c["week"], dict(week=c["week"], id=c["id"], rerolled=False, done=False))
        if not c["stored"] or h["id"] != c["id"] or (c["done"] and not h.get("done")):
            h.update(id=c["id"], done=c["done"], video=c["video"])
            changed = True
    if changed:
        st["challenges"] = list(hist.values())
        _save_state(root, st)
    return changed


def reroll(root=ROOT, today=None):
    """Swap this week's challenge for another of the same level, once a week, while it isn't done. -> the new one."""
    today = today or dt.date.today()
    settle_challenges(root, today)
    ship, pl, feats, stats, ret7, st = _challenge_inputs(root, today)
    ch, chal, recent = _challenge(root, today, ship, pl, feats, stats, ret7, st)
    c = ch["current"]
    if not c:
        raise ValueError("there's no challenge this week (everything has been tried)")
    if c["done"]:
        raise ValueError("this week's challenge is already done")
    if c["rerolled"]:
        raise ValueError("this week's challenge was already swapped once")
    new = CH.pick(c["week"], c["level"], chal, recent, avoid={c["id"]})
    if not new:
        raise ValueError("there's nothing else to swap it for")
    hist = {h["week"]: h for h in st["challenges"]}
    hist[c["week"]] = dict(week=c["week"], id=new, rerolled=True, done=False)
    st["challenges"] = list(hist.values())
    _save_state(root, st)
    return CH.public(chal[new])


# ---------------------------------------------------------------- scripts, records and what's next
CLEAN_SCRIPT_MILESTONES = (1, 5, 10, 25)
HOOK_USE = 3            # hook mastery (#30): bronze = this many videos out with the hook
HOOK_SILVER = 3         # silver = this many settled readings (CH.CHANNEL_VIEWS+ views) at or above the channel average
HOOK_GOLD = 6           # gold = this many, averaging HOOK_GOLD_LEAD points or more above it
HOOK_GOLD_LEAD = 5.0
FIX_MILESTONES = (5, 25, 100)   # check problems put right (worklog problems_fixed)


def hook_mastery(stats, ship, ret7, platform="youtube"):
    """{hook: dict(hook, videos, readings, avg, channel, lead, tier 0-3, metal)} for every hook type (channel.py
    HOOKS). Readings are the settled day-7 ones (ret7, the main platform) with CH.CHANNEL_VIEWS+ views, the same bar
    as the channel challenges; channel = the average of all of those, every hook together. Bronze: HOOK_USE videos
    out with the hook. Silver: HOOK_SILVER readings averaging at or above the channel. Gold: HOOK_GOLD readings,
    HOOK_GOLD_LEAD+ points above it. Worked out fresh, like everything here: a tier follows the numbers."""
    vids = stats.get("videos") or {}
    good = {}
    for n, ret in ret7.items():
        views = max([r.get("views") or 0 for r in (vids.get(n) or {}).get("readings") or []
                     if (r.get("platform") or "youtube") == platform] or [0])
        if views >= CH.CHANNEL_VIEWS:
            good[n] = ret
    chan = sum(good.values()) / len(good) if good else None
    out = {}
    for h in CHN.HOOKS:
        if not h:
            continue
        used = sorted(n for n in ship if (vids.get(n) or {}).get("hook") == h)
        rs = [good[n] for n in used if n in good]
        avg = sum(rs) / len(rs) if rs else None
        lead = avg - chan if avg is not None and chan is not None else None
        tier = 0
        if len(used) >= HOOK_USE:
            tier = 1
            if len(rs) >= HOOK_SILVER and lead is not None and lead >= -1e-9:
                tier = 2
                if len(rs) >= HOOK_GOLD and lead >= HOOK_GOLD_LEAD - 1e-9:
                    tier = 3
        out[h] = dict(hook=h, videos=len(used), readings=len(rs), avg=None if avg is None else round(avg, 1),
                      channel=None if chan is None else round(chan, 1), lead=None if lead is None else round(lead, 1),
                      tier=tier, metal=METALS[tier - 1] if tier else None)
    return out


def script_score(root, name):
    """The scorecard total from the video's planning doc, scripts/<name>.md (hyphens or underscores), or None."""
    for n in dict.fromkeys((name, name.replace("_", "-"), name.replace("-", "_"))):
        p = _p(root, "scripts", n + ".md")
        if os.path.exists(p):
            try:
                return SC.parse(open(p, encoding="utf8", errors="replace").read())["total"]
            except OSError:
                return None
    return None


def _plural(n, word, s="s"):
    return "%d %s%s" % (n, word, "" if n == 1 else s)


def ladder(ship, cur, best, variety, tried_kits, clean, ret7, up, tidy, chl, steps, hooks=None):
    """Every unlock there is, earned or not, in the order compute() lists them:
    [dict(id, what, series, have, need, earned, left)]. have / need say how far along: the streak counts the
    current run, since a new streak milestone needs a run that long (earned goes by the longest). left says what's
    still to do, in words. compute()'s unlocks are the earned ones."""
    L = []

    def add(i, what, series, have, need, earned, left):
        L.append(dict(id=i, what=what, series=series, have=have, need=need, earned=bool(earned), left=left))
    n = len(ship)
    for m in SHIP_MILESTONES:
        add("ship_%d" % m, "%d video%s out" % (m, "s" if m > 1 else ""), "ship", n, m, n >= m,
            _plural(m - n, "more video") + " out")
    for m in STREAK_MILESTONES:
        add("streak_%d" % m, "a %d-week streak" % m, "streak", cur, m, best >= m,
            _plural(m - cur, "more week") + " in a row")
    s, c = len(variety["sets"]), len(variety["characters"])
    for m in (5, 10, 20, 40):
        add("sets_%d" % m, "%d different sets in videos that are out" % m, "sets", s, m, s >= m,
            _plural(m - s, "more different set") + " in videos that are out")
        add("cast_%d" % m, "%d different characters cast" % m, "cast", c, m, c >= m,
            _plural(m - c, "more different character") + " cast")
    for k in sorted({k["name"] for k in KT.KITS} | set(tried_kits), key=lambda k: (k not in tried_kits, k.lower())):
        add("kit_" + re.sub(r"\W+", "_", k.lower()), "tried the %s kit" % k, "kits", int(k in tried_kits), 1,
            k in tried_kits, "try the %s kit" % k)
    f = clean["first_try_versions"]
    for m in (1, 5, 10, 25):
        add("clean_%d" % m, "%d plan%s passed check the first time" % (m, "s" if m > 1 else ""), "clean", f, m, f >= m,
            _plural(m - f, "more plan") + " passing check the first time")
    cs = len(clean["clean_scripts"])
    for m in CLEAN_SCRIPT_MILESTONES:
        add("clean_script_%d" % m, "%d clean script%s" % (m, "s" if m > 1 else ""), "scripts", cs, m, cs >= m,
            _plural(m - cs, "more clean script") + " (scriptcheck passes before the voice, scorecard %d+)" % SC.WRITE_AT)
    top = max(ret7.values()) if ret7 else None
    for m in (50, 70):
        add("retention_%d" % m, "a video kept viewers %d%%+ (day 7)" % m, "retention", int(top or 0), m,
            top is not None and top >= m, "a video that keeps %d%%+ of viewers on day 7 (best so far: %s)" % (
                m, "%.1f%%" % top if top is not None else "no day-7 reading yet"))
    k = up["weeks_kept"]
    for m in UPKEEP_MILESTONES:
        add("upkeep_%d" % m, "%d weeks with every channel number in on time" % m, "upkeep", k, m, k >= m,
            _plural(m - k, "more week") + " with every channel number in on time")
    for h, x in sorted((hooks or {}).items()):         # hook mastery: bronze, silver, gold per hook type
        v, r, tier = x["videos"], x["readings"], x["tier"]
        add("hook_%s_bronze" % h, "%d videos out with a %s hook" % (HOOK_USE, h), "hooks", v, HOOK_USE, tier >= 1,
            _plural(HOOK_USE - v, "more video") + " out with a %s hook" % h)
        vs = "" if x["avg"] is None or x["channel"] is None else " (now %.1f%% against %.1f%%)" % (x["avg"], x["channel"])
        add("hook_%s_silver" % h, "%s hooks keep viewers as well as your channel does" % h.capitalize(), "hooks", r,
            HOOK_SILVER, tier >= 2,
            _plural(max(0, HOOK_SILVER - r), "more settled day-7 reading") + " (%d+ views) of %s-hook videos" % (CH.CHANNEL_VIEWS, h)
            if r < HOOK_SILVER else "your %s-hook videos at or above your channel's day-7 average%s" % (h, vs))
        add("hook_%s_gold" % h, "%s hooks keep viewers %g points better than your channel" % (h.capitalize(), HOOK_GOLD_LEAD),
            "hooks", r, HOOK_GOLD, tier >= 3,
            _plural(max(0, HOOK_GOLD - r), "more settled day-7 reading") + " (%d+ views) of %s-hook videos" % (CH.CHANNEL_VIEWS, h)
            if r < HOOK_GOLD else "%s-hook videos %g points above your channel's day-7 average%s" % (h, HOOK_GOLD_LEAD, vs))
    fx = clean.get("problems_fixed", 0) + clean.get("captions_fixed", 0)
    for m in FIX_MILESTONES:
        add("fixes_%d" % m, "%d problems fixed" % m, "fixes", fx, m, fx >= m,
            _plural(m - fx, "more fix", "es") + " (check problems put right, or guessed caption words moved into place)")
    t = len(tidy)
    add("tidy_5", "cleaned up 5 finished videos", "tidy", t, 5, t >= 5, "clean up " + _plural(5 - t, "more finished video"))
    d = chl["done"]
    for m in CHALLENGE_MILESTONES:
        add("challenge_%d" % m, "%d weekly challenge%s done" % (m, "s" if m > 1 else ""), "challenges", d, m, d >= m,
            _plural(m - d, "more weekly challenge"))
    for x in steps:
        add(x["id"], x["title"].lower() if x["key"] != "setup" else "all set up", "start", int(x["done"]), 1, x["done"],
            x["next"])
    return L


SERIES = dict(ship="Videos out", streak="The weekly streak", sets="Different sets", cast="Different characters cast",
              clean="Plans that passed check the first time", scripts="Clean scripts", kits="Kits tried",
              challenges="Weekly challenges", retention="Retention (day 7)", upkeep="Numbers in on time",
              tidy="Tidying up", start="First steps", themes="Dashboard themes", hooks="Hook mastery",
              fixes="Problems fixed")
ROOM_NAMES = dict(copy="Upload desk", prod="Render floor", gm="Control room", rvv="Staging", rndv="Sets lab",
                  rvc="Cast room", rndc="Character lab", arch="Archive", grow="Growth desk", script="Script room",
                  study="Study")
HOOK_ID = re.compile(r"^hook_(\w+?)_(bronze|silver|gold)$")


def _pieces(items):
    """Each ladder item's piece: which trophy (and the metal it takes it to), lantern, certificate or plaque it
    becomes, in words; "" for the ones that are only a celebration (numbers in on time)."""
    earned = {k: sum(1 for x in items if x["earned"] and x["id"].startswith(pre) and not x["id"].startswith("start_"))
              for k, _w, pre in TROPHIES}
    kits = sum(1 for x in items if x["series"] == "kits" and x["earned"])
    lant = {uid: room for room, uid in LANTERNS}
    for x in items:
        out = []
        kind = next((k for k, _w, pre in TROPHIES if x["id"].startswith(pre)), None)
        name = TROPHY_NAME.get(kind)
        if kind == "kits":
            tier = KIT_TIERS.index(kits + 1) if not x["earned"] and kits + 1 in KIT_TIERS else None
            out.append("the %s kits trophy" % METALS[tier] if tier is not None else "the kits trophy")
        elif kind:                                  # the metal once this one and the ones before it are in
            series = [y for y in items if y["series"] == x["series"]]
            tier = earned[kind] + sum(1 for y in series[:series.index(x) + 1] if not y["earned"])
            out.append("the %s trophy" % name if x["earned"] else "the %s %s trophy" % (METALS[min(tier, 3) - 1], name)
                       if tier <= 3 else "another milestone on the gold %s trophy" % name)
        hm = HOOK_ID.match(x["id"])
        if hm:
            out.append("the %s %s-hook medal in Growth" % (hm.group(2), hm.group(1)))
        if x["id"] in lant:
            out.append("the %s lantern" % ROOM_NAMES.get(lant[x["id"]], lant[x["id"]]))
        if x["id"] == "retention_50":
            out.append("the Growth plaque")
        elif x["id"] == "retention_70":
            out.append("the gold Growth plaque")
        if x["series"] == "start":
            out.append("a certificate on your office wall")
        x["piece"] = " and ".join(out)
    return items


THEME_UNLOCKS = (       # (theme in settings.py THEMES, its name, what earns it)
    ("golden_lantern", "Golden Lantern", "gold"),
    ("neon_circuit", "Neon Circuit", "streak_4"),
    ("silver_screen", "Silver Screen", "ship_10"),
    ("copper_wire", "Copper Wire", "clean_10"),
)


def theme_items(items, kits_tried=0):
    """The earned dashboard themes as ladder items (series "themes"), from the ladder that's already built."""
    by = {x["id"]: x for x in items}
    best = 0                                    # the best trophy metal so far: milestones of one kind, up to 3
    for kind, _w, pre in TROPHIES:
        tier = (sum(kits_tried >= m for m in KIT_TIERS) if kind == "kits" else
                sum(1 for x in items if x["earned"] and x["id"].startswith(pre)))
        best = max(best, min(tier, 3))
    out = []
    for theme, name, need in THEME_UNLOCKS:
        if need == "gold":
            x = dict(have=best, need=3, earned=best >= 3,
                     left="a gold trophy (3 milestones of one kind: you're at %d)" % best)
        else:
            src = by[need]
            x = dict(have=src["have"], need=src["need"], earned=src["earned"], left=src["left"])
        x.update(id="theme_" + theme, what="the %s dashboard theme" % name, series="themes", theme=theme,
                 piece="the %s theme in Settings > Appearance" % name)
        x["have"] = min(x["have"], x["need"])
        out.append(x)
    return out


def closest(items, n=3):
    """The n unearned ones nearest to done: the biggest share done first, then the fewest steps left."""
    left = [x for x in items if not x["earned"]]
    return sorted(left, key=lambda x: (-(x["have"] / float(x["need"])), x["need"] - x["have"], items.index(x)))[:n]


def records_of(root, ship, logs, pl, ideas, ret7, best, first_try):
    """The personal records. Each "best" one is None, or dict(video, value, of = how many it beat or tied):
    a record needs 2+ to compare, and ties go to whoever got there first."""
    def pick(cands):                                 # cands: (sort key, video, value); lowest key wins
        return dict(video=min(cands)[1], value=min(cands)[2], of=len(cands)) if cands else None
    far = dt.date.max
    ret = pick([((-v, ship.get(n, far), n), n, v) for n, v in ret7.items()])
    q = {}
    for i in ideas:                                  # idea -> its video's ship date; the earliest idea for a video
        v, c = i.get("video"), _date(i.get("created"))
        if v in ship and c and ship[v] >= c:
            q[v] = max(q.get(v, -1), (ship[v] - c).days)
    quick = pick([((d, ship[v], v), v, d) for v, d in q.items()])
    chk = pick([((s["check_first_problems"], s.get("check_first_t") or "", n), n, s["check_first_problems"])
                for n, s in logs.items() if n != DEMO and isinstance(s.get("check_first_problems"), int)])
    sc = {n: script_score(root, n) for n in (set(pl) | set(ship)) - {DEMO}}
    script = pick([((-v, ship.get(n, far), n), n, v) for n, v in sc.items() if isinstance(v, int)])
    return dict(best_retention=(ret["video"], ret["value"]) if ret else None, best_retention_of=ret["of"] if ret else 0,
                longest_streak=best, first_try_checks=first_try, quickest_idea=quick, cleanest_check=chk,
                best_script=script, scores=sc)


RECORDS = (   # (key in records, unlock kind, in words, how the value reads)
    ("best_retention", "retention", "best retention (day 7)", lambda v: "%.1f%%" % v),
    ("quickest_idea", "idea", "quickest idea to upload", lambda v: _plural(v, "day")),
    ("cleanest_check", "check", "cleanest first check", lambda v: _plural(v, "problem") if v else "no problems"),
    ("best_script", "script", "best script score", lambda v: "%d/%d" % (v, SC.MAX)),
)


def record_list(records):
    """[dict(key, id, what, video, value, text, of, counts)] for the Records lists; counts = 2+ to compare, so it's
    an unlock (record_<kind>_<video>) and celebrated once."""
    out = []
    for key, kind, words, fmt in RECORDS:
        r = records.get(key)
        if key == "best_retention":
            r = dict(video=r[0], value=r[1], of=records.get("best_retention_of", 0)) if r else None
        if not r:
            continue
        text = "%s: %s, %s" % (words, fmt(r["value"]), r["video"])
        out.append(dict(key=key, id="record_%s_%s" % (kind, r["video"]), what="a new record: " + text, video=r["video"],
                        value=r["value"], text=text, of=r["of"], counts=r["of"] >= 2))
    return out


# ---------------------------------------------------------------- everything
def compute(root=ROOT, today=None):
    """The whole picture, from the files. Changes nothing."""
    today = today or dt.date.today()
    rows = ledger(root)
    ship = shipped(rows, today)
    st = state(root)
    cur, best, forgiven, run_weeks = _streak_walk(list(ship.values()), st["breaks"], today)
    stats = _json(_p(root, "my-notes", "channel-stats.json"), {})
    pfs = platforms(root)
    up = upkeep(stats, ship, today, run_weeks, pfs)  # keeping the numbers current, beside the streak                         # the main platform first; records and hook stats use it
    ret7 = day7_retention(stats, ship, pfs[0])
    ideas = _json(_p(root, "my-notes", "ideas.json"), [])
    ideas = ideas.get("ideas", []) if isinstance(ideas, dict) else ideas
    pl = plans(root)
    feats = {n: used(p, _p(root, "bounce", "clips", n)) for n, p in pl.items()}
    out_feats = {n: f for n, f in feats.items() if n in ship}

    # clean work (worklog.py): only videos with a log count, so old videos are "no data", not failures
    logs = {n: WL.summary(_p(root, "bounce", "clips", n)) for n in pl}
    logs = {n: s for n, s in logs.items() if s["logged"]}
    clean = dict(
        videos_logged=len(logs),
        checks=sum(s["checks"] for s in logs.values()),
        plan_versions=sum(s["plan_versions"] for s in logs.values()),
        first_try_versions=sum(s["first_try_versions"] for s in logs.values()),
        redone_beats=sum(s["redone_beats"] for s in logs.values()),
        blocked_renders=sum(s["blocked_renders"] for s in logs.values()),
        verified_clean=sorted(n for n, s in logs.items() if s["verify_last"] == 0),
        script_ok_before_voice=sorted(n for n, s in logs.items() if s["script_ok_before_voice"]),
        problems_fixed=sum(s.get("problems_fixed", 0) for n, s in logs.items() if n != DEMO),   # #30: fixes credit
        captions_fixed=sum(s.get("captions_fixed", 0) for n, s in logs.items() if n != DEMO),   # (#28's caption editor)
    )

    def union(kind, fs):
        return set().union(*[f[kind] for f in fs.values()]) if fs else set()

    variety = {k: sorted(union(k, out_feats)) for k in ("sets", "characters", "verbs", "creatures", "props", "looks")}
    tried_kits = [k["name"] for k in KT.kits([(n, _p(root, "bounce", "clips", n), pl[n]) for n in pl]) if k["videos"]]
    backlog = dict(total=len(ideas), by_status={})
    for i in ideas:
        s = i.get("status") or "new"
        backlog["by_status"][s] = backlog["by_status"].get(s, 0) + 1

    # tidying up: a shipped video whose frames are cleaned away (tools/cleanup.py)
    tidy = sorted(n for n in ship if os.path.isdir(_p(root, "bounce", "clips", n)) and not
                  glob.glob(_p(root, "bounce", "clips", n, "frames", "*.png")))

    records = records_of(root, ship, logs, pl, ideas, ret7, best, clean["first_try_versions"])
    # a clean script = scriptcheck passed before the voice AND the scorecard is WRITE_AT+
    clean["clean_scripts"] = sorted(n for n, s in logs.items() if n != DEMO and s["script_ok_before_voice"]
                                    and isinstance(records["scores"].get(n), int) and records["scores"][n] >= SC.WRITE_AT)
    scores = records.pop("scores")
    chl, _chal, _recent = _challenge(root, today, ship, pl, feats, stats, ret7, st)
    steps = first_steps(root, ship, logs)
    hooks = hook_mastery(stats, ship, ret7, pfs[0])
    lad = _pieces(ladder(ship, cur, best, variety, tried_kits, clean, ret7, up, tidy, chl, steps, hooks))   # what's next
    lad += theme_items(lad, len(tried_kits))                                                         # earned themes
    recs = record_list(records)
    unlocks = [(x["id"], x["what"]) for x in lad if x["earned"]] + [(r["id"], r["what"]) for r in recs if r["counts"]]
    seen = set(st["seen"])
    unlocks = [dict(id=i, what=w, new=i not in seen) for i, w in unlocks]
    for x in steps:
        x["new"] = x["done"] and x["id"] not in seen
    for x in lad:
        x["new"] = x["earned"] and x["id"] not in seen
    for r in recs:
        r["new"] = r["counts"] and r["id"] not in seen
    records["list"] = recs
    due = readings_due(stats, ship, today, pfs)
    tried_sets = union("sets", feats)
    return dict(
        today=today.isoformat(),
        shipped=len(ship),
        streak=dict(current=cur, longest=best, forgiven=forgiven, breaks=sorted(st["breaks"]),
                    this_week=week_of(today), shipped_this_week=any(_monday(d) == _monday(today) for d in ship.values()),
                    weeks=week_marks(list(ship.values()), st["breaks"], today)),   # the Studio's wall calendar
        clean=clean,
        variety=dict({k: len(v) for k, v in variety.items()}, kits_tried=tried_kits, kits_total=len(KT.KITS)),
        backlog=backlog,
        tidy=len(tidy),
        records=records,
        readings=dict(due=due, last=last_reading(stats), unsettled=unsettled(stats, ship, pfs[0], pfs),
                      unsettled_by={p: unsettled(stats, ship, p, pfs) for p in pfs}, platforms=pfs,
                      overdue=up["overdue"], current=up["current"]),
        upkeep=up,
        unlocks=unlocks,
        rewards=dict(rewards(unlocks, records, len(tried_kits)),
                     certificates=[dict(key=x["key"], what=x["title"], done=x["done"], new=x["new"], ids=[x["id"]])
                                   for x in steps]),
        start=dict(steps=steps, path=PATH, done=sum(x["done"] for x in steps),
                   path_done=all(x["done"] for x in steps[:PATH]), seeded=st["start_seeded"]),
        this_week=this_week(today, ship, cur, forgiven, st["breaks"], due, tried_kits, tried_sets,
                            challenge=chl["current"]),
        challenges=chl,
        next=dict(closest=closest(lad), all=lad, earned=sum(x["earned"] for x in lad), total=len(lad)),   # what's next to earn
        themes={x["theme"]: dict(earned=x["earned"], what=x["what"], left=x["left"], new=x["new"])
                for x in lad if x["series"] == "themes"},
        scripts=dict(scores={n: v for n, v in scores.items() if v is not None}, write_at=SC.WRITE_AT),
        hooks=hooks,                                          # hook mastery: the Channel page's medals (#30)
    )


# ---------------------------------------------------------------- the Home "This week" card (Golden Lantern)
def all_sets(root=ROOT):
    """Every set the engine can draw (bounce/core/setinfo.py), or [] when it can't be read. A sample folder without
    its own engine uses this one's."""
    for d in (_p(ROOT, "bounce", "core"), _p(root, "bounce", "core")):
        if os.path.isdir(d) and d not in sys.path:
            sys.path.insert(0, d)
    try:
        import setinfo
        return sorted(setinfo.SETS)
    except Exception:
        return []


def this_week(today, ship, streak, forgiven, breaks, due, tried_kits, tried_sets, sets=None, challenge=None):
    """The streak this week, one goal and the week's challenge (shown on its own row). The goal, most
    useful first:
    1. channel numbers due (upkeep: records need them);
    2. nothing out yet this week: get one out by Sunday (says when a break or the month's free week covers it);
    3. only when there's no challenge (everything tried): a kit no video has tried, or a set no plan uses.
    goal = dict(kind, text, why, link) for the dashboard (link is a dashboard hash), or None."""
    mon = _monday(today)
    wk = week_of(today)
    left = 6 - today.weekday()                      # days left after today (Sunday = 0)
    shipped = any(_monday(d) == mon for d in ship.values())
    is_break = wk in breaks
    free_left = not any((_week_monday(w).year, _week_monday(w).month) == (mon.year, mon.month) for w in forgiven)
    goal = None
    if due:
        n, d0 = len(due), due[0]
        pf = d0.get("platform") or "youtube"
        on = " on %s" % CHN.LABEL[pf] if len({d.get("platform") or "youtube" for d in due} | {pf}) > 1 or \
            pf != "youtube" else ""
        goal = dict(kind="numbers", text="Type in %d channel number%s" % (n, "" if n == 1 else "s"),
                    why="Records and hook stats only count settled numbers. Oldest due: %s day %d%s." % (
                        d0["name"], d0["day"], on), link="#@channel/%s/%s" % (d0["name"], pf))
    elif not shipped and not is_break:
        if streak:
            cover = (" If it doesn't happen, this month's free week keeps the streak." if free_left else
                     " This month's free week is used, so a week without a video ends the streak.")
            goal = dict(kind="ship", text="Get a video out by Sunday to keep your %d-week streak" % streak,
                        why=("%d day%s left this week." % (left, "" if left == 1 else "s")) + cover,
                        link="#@videos/progress")
        else:
            goal = dict(kind="ship", text="Get a video out this week to start a streak",
                        why="A weekly streak, not daily: one good video a week keeps it.", link="#@ideas/next")
    if goal is None and challenge is None:
        kits = [k["name"] for k in KT.KITS if k["name"] not in set(tried_kits)]
        sets_left = [s for s in (all_sets() if sets is None else sets) if s not in set(tried_sets)]
        picks = [("kit", k) for k in kits] + [("set", s) for s in sets_left]
        if picks:
            kind, name = picks[mon.isocalendar()[1] % len(picks)]
            if kind == "kit":
                what = next(k["what"] for k in KT.KITS if k["name"] == name)
                goal = dict(kind="kit", text="Try the %s kit" % name, why=what, link="#@assets/kits?unused")
            else:
                goal = dict(kind="set", text="Shoot a scene on %s" % name,
                            why="No video uses this set yet.", link="#@assets/sets?unused")
    nxt = week_of(mon + dt.timedelta(days=7))       # Home's "Taking a break" (this week or next)
    return dict(week=wk, days_left=left, shipped=shipped, is_break=is_break, streak=streak,
                free_week_left=free_left, goal=goal, challenge=challenge, next_week=nxt, next_is_break=nxt in breaks,
                breaks_ahead=sorted(b for b in set(breaks) if b > nxt))


# ---------------------------------------------------------------- the office pieces
# Which unlock becomes which piece in the Studio office (tools/dash/studio_look.js draws them):
# - Trophies on the shelf in your office, one per kind of milestone, in this order. The metal is how many of that
#   kind's milestones you have: 1 bronze, 2 silver, 3 or more gold.
# - A golden lantern by a room's door once that room's work has earned it (rooms not listed have none yet).
# - The plaque in Growth names the best-retention video (day-7 readings only); it turns gold at 70%.
TROPHIES = (            # (kind, what the trophy is for, the unlock ids' prefix)
    ("ship", "videos out", "ship_"),   # (what = the best milestone of that kind, about = the kind in words)
    ("streak", "the weekly streak", "streak_"),
    ("sets", "different sets", "sets_"),
    ("cast", "different characters cast", "cast_"),
    ("clean", "clean work: plans that passed check the first time and clean scripts", "clean_"),   # clean scripts join it
    ("kits", "kits tried", "kit_"),
    ("challenges", "weekly challenges done", "challenge_"),   # the 7th spot
)
TROPHY_NAME = dict(ship="videos-out", streak="streak", sets="sets", cast="cast", clean="clean-work", kits="kits",
                   challenges="challenges")   # for "the silver videos-out trophy"
KIT_TIERS = (1, 3, 6)   # kits are one unlock each: a bronze, silver and gold kits trophy at this many tried
LANTERNS = (            # (room id in studio.js, the unlock that lights it)
    ("copy", "ship_1"),          # Upload desk: the first video out
    ("prod", "ship_10"),         # Render floor: 10 videos out
    ("gm", "streak_2"),          # Control room: a 2-week streak
    ("rvv", "clean_1"),          # Staging: a plan passed check the first time
    ("rndv", "sets_10"),         # Sets lab: 10 different sets in videos that are out
    ("rvc", "cast_10"),          # Cast room: 10 different characters cast
    ("rndc", "cast_40"),         # Character lab: 40 different characters cast
    ("arch", "tidy_5"),          # Archive: 5 finished videos cleaned up
    ("grow", "retention_50"),    # Growth desk: a video kept viewers 50%+ (day 7)
    ("script", "clean_script_1"),  # Script room: the first clean script
    ("study", "fixes_5"),        # Study (the traps log): 5 problems fixed (check problems, guessed captions)
)
METALS = ("bronze", "silver", "gold")


def rewards(unlocks, records, kits_tried=0):
    """The Studio's Golden Lantern pieces from compute()'s unlocks: dict(trophies=[...], lanterns=[...],
    plaque=None | {...}, medals=[...] (hook mastery: one per hook type, its best metal, on the Growth wall)). Each
    piece says what it was for (what), its unlock ids (ids) and whether any of them is new (not celebrated yet), so
    the office can sparkle it once."""
    by = {u["id"]: u for u in unlocks}
    trophies = []
    for kind, what, pre in TROPHIES:
        got = [u for u in unlocks if u["id"].startswith(pre)]
        tier = sum(kits_tried >= m for m in KIT_TIERS) if kind == "kits" else len(got)
        if not tier:
            continue
        top = got[-1]["what"] if kind != "kits" else "%d kit%s tried" % (kits_tried, "" if kits_tried == 1 else "s")
        trophies.append(dict(kind=kind, metal=METALS[min(tier, 3) - 1], tier=tier, about=what, what=top,
                             ids=[u["id"] for u in got], new=any(u["new"] for u in got)))
    lanterns = [dict(room=room, what=by[uid]["what"], ids=[uid], new=by[uid]["new"])
                for room, uid in LANTERNS if uid in by]
    plaque = None
    best = records.get("best_retention")
    if best:
        ids = [i for i in ("retention_50", "retention_70") if i in by]
        plaque = dict(name=best[0], retention=best[1], gold=best[1] >= 70, ids=ids,
                      what="best retention: %s, %.1f%% (day 7)" % (best[0], best[1]),
                      new=any(by[i]["new"] for i in ids))
    medals = {}
    for u in unlocks:
        m = HOOK_ID.match(u["id"])
        if m:
            medals.setdefault(m.group(1), []).append((METALS.index(m.group(2)), u))
    medals = [dict(hook=h, metal=METALS[max(k for k, _u in got)], ids=[u["id"] for _k, u in got],
                   what=max(got, key=lambda g: g[0])[1]["what"], new=any(u["new"] for _k, u in got))
              for h, got in sorted(medals.items())]
    return dict(trophies=trophies, lanterns=lanterns, plaque=plaque, medals=medals)


def year(root=ROOT, y=None, today=None):
    """"Year in the Studio": the recap for one year (videos out, best hook, most-used set and character, longest
    streak, best retention). Retention that isn't a day-7 reading yet is marked early."""
    today = today or dt.date.today()
    y = y or today.year
    rows = ledger(root)
    ship = {n: d for n, d in shipped(rows, today).items() if d.year == y}
    titles = {r["name"]: r["title"] for r in rows}
    st = state(root)
    _cur, best, _f = streaks(list(ship.values()), st["breaks"], min(today, dt.date(y, 12, 31)))
    stats = _json(_p(root, "my-notes", "channel-stats.json"), {})
    main = platforms(root)[0]
    ret7, ret = day7_retention(stats, ship, main), latest_retention(stats, main)
    pl = plans(root)
    count = {"sets": {}, "characters": {}}
    for n in ship:
        if n in pl:
            f = used(pl[n], _p(root, "bounce", "clips", n))
            for k in count:
                for x in f[k]:
                    count[k][x] = count[k].get(x, 0) + 1
    hooks = {}
    for n in ship:
        h = ((stats.get("videos") or {}).get(n) or {}).get("hook") or ""
        if h and n in ret:
            hooks.setdefault(h, []).append(ret[n])
    top = lambda d: sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))[:3]   # noqa: E731
    best_vid = max(((n, ret[n]) for n in ship if n in ret), key=lambda kv: kv[1], default=None)
    months = {}
    for n, d in ship.items():
        months[d.strftime("%B")] = months.get(d.strftime("%B"), 0) + 1
    seconds = words = beats = 0                   # the totals: from each video's timings.json and plan.json
    for n in ship:
        t = _json(_p(root, "bounce", "clips", n, "timings.json"), {})
        if isinstance(t, dict):
            seconds += float(t.get("duration") or 0)
            words += len(t.get("words") or [])
        beats += len((pl.get(n) or {}).get("beats") or [])
    ideas = _json(_p(root, "my-notes", "ideas.json"), [])
    ideas = ideas.get("ideas", []) if isinstance(ideas, dict) else ideas
    order = sorted(ship, key=lambda n: (ship[n], n))
    return dict(
        year=y,
        videos=len(ship),
        names=order,
        titles={n: titles.get(n, "") for n in order},
        dates={n: ship[n].isoformat() for n in order},
        first=order[0] if order else None,
        latest=order[-1] if order else None,
        minutes=round(seconds / 60.0, 1),
        words=words,
        beats=beats,
        sets_used=len(count["sets"]),
        cast_used=len(count["characters"]),
        ideas=dict(saved=len(ideas), made=sum(1 for i in ideas if i.get("status") == "used"),
                   dropped=sum(1 for i in ideas if i.get("status") == "dropped")),
        busiest_month=max(months.items(), key=lambda kv: kv[1]) if months else None,
        longest_streak=best,
        best_video=dict(name=best_vid[0], title=titles.get(best_vid[0], ""), retention=best_vid[1],
                        early=best_vid[0] not in ret7) if best_vid else None,
        hooks={h: dict(videos=len(v), retention=round(sum(v) / len(v), 1)) for h, v in hooks.items()},
        top_sets=top(count["sets"]),
        top_cast=top(count["characters"]),
    )


# ---------------------------------------------------------------- changing the state (on request only)
def mark_break(week, root=ROOT):
    if not re.fullmatch(r"\d{4}-W\d\d", week or ""):
        raise ValueError('a week looks like "2026-W52"')
    s = state(root)
    if week not in s["breaks"]:
        s["breaks"].append(week)
        _save_state(root, s)


def unmark_break(week, root=ROOT):
    """Take a planned break back. A week that wasn't a break is fine: nothing changes."""
    if not re.fullmatch(r"\d{4}-W\d\d", week or ""):
        raise ValueError('a week looks like "2026-W52"')
    s = state(root)
    if week in s["breaks"]:
        s["breaks"] = [b for b in s["breaks"] if b != week]
        _save_state(root, s)


def mark_seen(ids=None, root=ROOT):
    """Mark unlocks as celebrated (all earned ones if ids is None)."""
    s = state(root)
    s["seen"] += ids if ids is not None else [u["id"] for u in compute(root)["unlocks"]]
    _save_state(root, s)


# ---------------------------------------------------------------- the command line
def _print(r):
    s = r["streak"]
    print("Golden Lantern, %s" % r["today"])
    print("  videos out:     %d" % r["shipped"])
    print("  weekly streak:  %d (longest %d)%s%s" % (
        s["current"], s["longest"], "; this week: shipped" if s["shipped_this_week"] else "; nothing out this week yet",
        ("; forgiven: " + ", ".join(s["forgiven"])) if s["forgiven"] else ""))
    c = r["clean"]
    if c["videos_logged"]:
        print("  clean work:     %d checks logged in %d videos; %d of %d plan versions passed the first time; %d beats "
              "redone; %d renders stopped by check" % (c["checks"], c["videos_logged"], c["first_try_versions"],
                                                       c["plan_versions"], c["redone_beats"], c["blocked_renders"]))
    else:
        print("  clean work:     no work logs yet (they start with the next scriptcheck, check or render)")
    v = r["variety"]
    print("  variety:        %d sets, %d characters, %d verbs, %d creatures; kits tried %d of %d" % (
        v["sets"], v["characters"], v["verbs"], v["creatures"], len(v["kits_tried"]), v["kits_total"]))
    b = r["backlog"]["by_status"]
    print("  ideas:          %d (%s)" % (r["backlog"]["total"], ", ".join("%s %d" % kv for kv in sorted(b.items()))))
    br = r["records"]["best_retention"]
    if not br:
        print("  best retention: no day-7 reading yet")
    rl = r["records"]["list"]                       # the records, "NEW" until the Studio celebrates them
    print("  records:        longest streak %d weeks; %d plan%s passed check the first time" % (
        r["records"]["longest_streak"], r["records"]["first_try_checks"], "" if r["records"]["first_try_checks"] == 1 else "s"))
    for x in rl:
        print("    %s%s" % (x["text"], "" if x["counts"] else " (needs a second video to compare)"))
    nx = r["next"]                                  # what's next to earn
    print("  next to earn:   %d of %d earned%s" % (nx["earned"], nx["total"], "" if nx["closest"] else ", all of them"))
    for x in nx["closest"]:
        print("    %s%s (%s of %s)" % (x["left"], " for " + x["piece"] if x["piece"] else "", x["have"], x["need"]))
    due = r["readings"]["due"]
    print("  numbers due:    %s" % (("%d (%s)" % (len(due), ", ".join("%s day %d%s" % (
        d["name"], d["day"], "" if len(r["readings"]["platforms"]) == 1 else " " + CHN.LABEL[d["platform"]]) for d in due[:6])
                                     + (", ..." if len(due) > 6 else ""))) if due else "none, the channel numbers are up to date"))
    up = r["upkeep"]
    print("  numbers kept:   %d%% current%s; %d week%s with every number in on time%s" % (
        up["current"], ", %d overdue (%d+ days)" % (len(up["overdue"]), up["grace"]) if up["overdue"] else "",
        up["weeks_kept"], "" if up["weeks_kept"] == 1 else "s",
        "; on time in %d of the streak's %d weeks" % (up["streak_on_time"], up["streak_weeks"]) if up["streak_weeks"] else ""))
    st = r["start"]
    nxt = next((x for x in st["steps"] if not x["done"]), None)
    print("  first steps:    %d of %d%s" % (st["done"], len(st["steps"]),
                                           ("; next: %s (%s)" % (nxt["title"], nxt["say"])) if nxt else ", all done"))
    ch = r["challenges"]
    c = ch["current"]
    print("  challenge:      %s" % ("%s [%s%s]%s; %d done so far" % (
        c["text"], c["level"], ", a gentle one" if c["gentle"] else "",
        (" DONE with %s" % c["video"]) if c["done"] else ("" if not c["can_reroll"] else " (swap it: --reroll)"),
        ch["done"]) if c else "none: everything has been tried"))
    if ch["learned"]:
        L = ch["learned"]
        print("  learned:        %s (%s): %.1f%% day 7, %s your average of %.1f%%" % (
            L["text"], L["video"], L["retention"], "above" if L["beat"] else "below", L["average"]))
    g = r["this_week"]["goal"]
    print("  this week:      %s" % ("%s (%s)" % (g["text"], g["why"]) if g else "nothing to suggest"))
    new = [u for u in r["unlocks"] if u["new"]]
    print("  unlocked:       %d%s" % (len(r["unlocks"]), (" (%d new)" % len(new)) if new else ""))
    for u in new:
        print("    NEW  " + u["what"])


def _print_year(y):
    print("Year in the Studio %d" % y["year"])
    print("  videos out:      %d" % y["videos"])
    if y["busiest_month"]:
        print("  busiest month:   %s (%d)" % y["busiest_month"])
    print("  longest streak:  %d weeks" % y["longest_streak"])
    b = y["best_video"]
    if b:
        print("  best retention:  %s, %.1f%%%s" % (b["name"], b["retention"], " (early reading)" if b["early"] else ""))
    for h, v in sorted(y["hooks"].items(), key=lambda kv: -kv[1]["retention"]):
        print("  %-6s hooks:     %d videos, %.1f%% retention on average" % (h, v["videos"], v["retention"]))
    if y["top_sets"]:
        print("  most-used sets:  " + ", ".join("%s (%d)" % kv for kv in y["top_sets"]))
    if y["top_cast"]:
        print("  most cast:       " + ", ".join("%s (%d)" % kv for kv in y["top_cast"]))


def cli(argv):
    ap = argparse.ArgumentParser(prog="make_video.py progress", description=__doc__.split("\n")[0])
    ap.add_argument("--year", type=int, nargs="?", const=dt.date.today().year)
    ap.add_argument("--break", dest="brk", metavar="YYYY-Www")
    ap.add_argument("--unbreak", metavar="YYYY-Www")
    ap.add_argument("--seen", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--reroll", action="store_true", help="swap this week's challenge for another (once a week)")
    ap.add_argument("--remind", action="store_true", help="one line: the channel numbers due")
    ap.add_argument("--for-assistant", action="store_true", help="with --remind: the session-start hook's text, once a day")
    a = ap.parse_args(argv)
    if a.remind:
        if a.for_assistant:
            t = remind_assistant()
            if t:
                print(t)
            return 0
        r = reminder()
        print(r["text"][0].upper() + r["text"][1:] + "." if r else "No channel numbers due: they're all in.")
        return 0
    if a.reroll:
        try:
            c = reroll()
        except ValueError as e:
            print("can't swap it: %s" % e)
            return 1
        print("this week's challenge is now: %s (%s)" % (c["text"], c["how"]))
        return 0
    if a.brk:
        mark_break(a.brk)
        print("marked %s as a break: the streak keeps going through it" % a.brk)
        return 0
    if a.unbreak:
        unmark_break(a.unbreak)
        print("%s is no longer a break" % a.unbreak)
        return 0
    if a.seen:
        mark_seen()
        print("every unlock so far marked as celebrated")
        return 0
    if not a.year:
        seed_start()                                # once per install: first steps already done go on quietly
        settle_challenges()                         # this week's pick holds all week
    r = year(y=a.year) if a.year else compute()
    if a.json:
        print(json.dumps(r, indent=2, default=str))
    else:
        (_print_year if a.year else _print)(r)
    return 0


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
