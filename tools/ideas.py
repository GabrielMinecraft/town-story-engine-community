"""Ideas backlog: video ideas worth keeping (the user's and the assistant's pitches), in my-notes/ideas.json.

    python make_video.py ideas                                       list (newest first, with possible repeats)
    python make_video.py ideas add "Title" "In this town, ... (the rule)" ["notes / loophole / hook"]
        [--first "the script's first sentence"] [--frame "what's on screen at 0 s"] [--danger "who's in danger by 15 s"]
        [--why "one line: why it could work"] [--for "thanksgiving"]
    python make_video.py ideas edit <id> <title|rule|notes|first|frame|danger|why> "text"   change one field
    python make_video.py ideas edit <id> for "thanksgiving"|"thanksgiving 2027"|"2027-11-25"|""   saved for a date (#80)
    python make_video.py ideas edit <id> lead 30                     start it this many days before (default 21)
    python make_video.py ideas dates                                  the ideas saved for a date, soonest first
    python make_video.py ideas set <id> <new|maybe|next|used|dropped> [video_name]
    python make_video.py ideas ref <id> <url> ["title / what it does"]   a look-alike found online (cross-reference)
    python make_video.py ideas card <id>                              its pitch card (gates and score out of 8)
    python make_video.py ideas score <id> <1-4> <0|1|2|-> ["note"] [--you]   a question of the pitch card
    python make_video.py ideas gate <id> <new|short> <pass|fail|-> ["note"] [--you]   judge a gate
    python make_video.py ideas needs <id> "a dragon, its nest" [--you]   what it needs built ("" = nothing, - clears)
    python make_video.py ideas confirm <id>                           the user agrees with every guess on its card
    python make_video.py ideas pitch [1-10] [--theme "winter"] [--like <id>]   ask for a batch of pitches (a request)
    python make_video.py ideas requests [--done <n>] [--cancel <n>] [--for-assistant]   the pitch requests
    (ideas add ... --request <n> saves a pitch for request n; the request is done once it has its count)
    (ideas add ... --pitch: a pitch of a batch nobody requested; both save source "pitch" and the batch date)
    python make_video.py ideas still <id> | --all | --list [--force]   its first-frame still (tools/idea_stills.py)
    python make_video.py ideas make <id> [video_name]                 "Make this": start the video from the idea
    python make_video.py ideas spark "Mama Mouse?"                    save a spark: a half-thought (#102)
    python make_video.py ideas sparks [--all] [--oldest]              the open sparks (--all: grown and dropped too),
                                                                      pinned first, then newest (--oldest: oldest) first
    python make_video.py ideas spark <drop|back> <n>                  drop a spark, or bring it back
    python make_video.py ideas spark delete <n>                       delete a dropped spark for good
    python make_video.py ideas spark <pin|unpin> <n>                  pin an open spark to the top of the list
    python make_video.py ideas spark merge <keep> <other> [--join | --other-text]   two duplicates into one
    python make_video.py ideas spark pic <n> <file>                   attach a picture (png, jpg, webp or gif)
    python make_video.py ideas spark unpic <n> <k>                    take its k-th picture off (and delete it)
    python make_video.py ideas spark <link|unlink> <n> <id>           note that spark n goes with idea <id>
    (ideas add ... --spark <n>: the idea grew from spark n; ideas pitch --spark <n>: a pitch request seeded by it)
    python make_video.py ideas link <id> <grew|riff|rule|setting|note> <id> ["note"] [--you]   link two ideas (#102)
    python make_video.py ideas unlink <id> <id> [kind] [--you]        take a link off (--you: and don't suggest it again)
    python make_video.py ideas links [<id>]                           the links, and the ones the backlog suggests

Where an idea came from ("source"): "you" (the user's own, from the dashboard), "pitch" (a pitch, with "batch": the
day its batch was written, and "request" when it answered one), or "assistant" (saved before pitches were marked).

The pitch card (#42; IDEA_GATES / IDEA_QUESTIONS in tools/scorecard.py): two pass-or-fail gates, then four 0/1/2
questions, 8 max, and what it needs built (information, never a gate). From the command line a score or gate is the assistant's guess (shown as a guess on the dashboard)
unless --you says it is the user's; a guess never overwrites the user's answer. "-" clears it.

Save every pitch (the add command prints the new id, so refs can follow), with its four pitch lines (#42): the
first sentence, the first frame, personal stakes early, and why it could work. Each idea is checked against the
video ledger (my-notes/video-ledger.md) and the other ideas, dropped ones included (repeat()): the same idea, or the
same rule in a new setting. Ideas found already made online can be saved as "dropped" with their refs, so they aren't pitched again.
The dashboard's Ideas page shows and edits the same file.

Saved for a date (#80): an idea's "for" is a date (2027-11-25: that day only) or a season (SEASONS: thanksgiving,
christmas, new-year, halloween, valentines, back-to-school, summer), every year, or one year ("thanksgiving 2027").
when() works out the next date and its state: "due" from LEAD_DAYS (21: the time to write, stage and render) or the
idea's own "lead" before it, "later" before that, "past" once a one-off date has gone by. Home shows the due ones,
the Ideas page tags and sorts them, the Studio garden puts a calendar tag on their plants. Used and dropped ideas are
never due.

Pitch requests (#42, my-notes/pitch-requests.json): the Ideas page's "Pitch me ideas" button can't call Claude, so it
saves a request (how many, a theme, an idea to riff on) and the assistant picks it up: the SessionStart hook in
.claude/settings.json runs `ideas requests --for-assistant`, or the user says "pitch". Once the 1.4 pipeline (#37)
exists, the dashboard can call a model itself.

Sparks (#102 step 1, my-notes/sparks.json): one-line half-thoughts from the Ideas page's quick box or `ideas spark`,
each with its date. One grows into an idea (`add(spark=n)`), is linked to ideas (a note on both sides), is dropped
(and can come back, or be deleted for good once dropped, unless an idea grew from it), or seeds a pitch request (its
text as the theme). An open spark can be pinned to the top of the list ("pinned": when). Two duplicates can be merged
into one (merge_sparks): everything pointing at the other moves to the kept one, then the other is gone. A spark can
have pictures ("pics"), kept privately in my-notes/spark_pics/ (gitignored) and shown on the page as thumbnails. A file of their own so ideas.json stays the
plain list of ideas it always was.

Links between ideas (#102 step 2, LINK_KINDS): grew out of, riffs on, same rule family as, same setting as, or goes
with (a free note), each with an optional note. Saved once, on the idea it reads from ("links"), and shown on both
ends' cards. From the command line a link is the assistant's guess unless --you; the user's always win, and a link the
user took off or turned down ("no_links") isn't guessed or suggested again. The links the backlog already knows (a
request's "like", a grown spark's other ideas, the repeat check's "same rule") are suggestions until the user says yes.
"""
import datetime
import functools
import json
import os
import re
import secrets
import sys
import threading

from scorecard import IDEA_GATES, IDEA_MAX, IDEA_QUESTIONS, IDEA_RUBRICS, idea_version  # noqa: E402  the pitch card (#42)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "my-notes", "ideas.json")
LEDGER = os.path.join(ROOT, "my-notes", "video-ledger.md")
REQUESTS = os.path.join(ROOT, "my-notes", "pitch-requests.json")
SPARKS = os.path.join(ROOT, "my-notes", "sparks.json")       # the Sparks inbox (#102): half-thoughts, not ideas yet
SPARK_PICS = os.path.join(ROOT, "my-notes", "spark_pics")    # the sparks' pictures (#102): private, gitignored
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import settings as _ST  # noqa: E402  Labs (#107): Sparks and links can be turned off in Settings


def sparks_on():
    """Sparks and links (#102) are a Labs feature (#107, settings.py LABS "sparks"): off, the Ideas page hides them
    and their commands refuse, but sparks.json, spark_pics/ and the ideas' links and sparks are kept as they are."""
    return _ST.lab("sparks")


def need_sparks():
    """Refuse (ValueError, nothing saved) while Sparks and links are off, saying how to turn them on."""
    if not sparks_on():
        raise ValueError(_ST.off_text("sparks"))


STATUSES = ("new", "maybe", "next", "used", "dropped")
_lock = threading.Lock()
STOP = set("""a an the in this town world and or but of to for on at by with from into your you yours his her their
they them he she it its is are was were be been being if then than so as that what when who whom which while until
someone somebody anyone everyone everything anything something nothing every each any one two three get gets got
turn turns turned into out up down over off can cant can't will would just only also too very more most last first
there here thing things do does did make makes made have has had our we us i me my mine
come comes came true forever lose loses lost whatever way you're youre it's let let's say says""".split())


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d")


def load():
    if os.path.exists(PATH):
        try:
            return json.load(open(PATH, encoding="utf8"))
        except ValueError:
            pass
    return []


def _save(ideas):
    tmp = PATH + ".tmp"
    json.dump(ideas, open(tmp, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    os.replace(tmp, PATH)


def words(text):
    out = set()
    for w in re.findall(r"[a-z']+", (text or "").lower()):
        w = w.strip("'")
        if w.endswith("'s"):
            w = w[:-2]
        if len(w) > 2 and w not in STOP:
            out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


PITCH_FIELDS = (   # the pitch's own lines (#42), next to title / rule / notes; each a short text
    ("first", "First sentence", "the script's first sentence"),
    ("frame", "First frame", "what's on screen at 0 s"),
    ("danger", "Personal stakes early", "what matters to the hero, and why"),
    ("why", "Why it could work", "one line, e.g. a clear hook and earned payoff"),
)
FIELD_KEYS = [f[0] for f in PITCH_FIELDS]
FIELD_MAX = 400


# ------------------------------------------------------------------ saved for a date (#80)
def _nth_weekday(year, month, weekday, n):
    """The n-th weekday (0 = Monday) of a month."""
    d = datetime.date(year, month, 1)
    return d + datetime.timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))


SEASONS = {        # key: (label, the date in a given year). US dates: the channel's biggest audience
    "new-year": ("New Year", lambda y: datetime.date(y, 1, 1)),
    "valentines": ("Valentine's Day", lambda y: datetime.date(y, 2, 14)),
    "summer": ("Summer", lambda y: datetime.date(y, 6, 1)),                  # the start of the summer holidays
    "back-to-school": ("Back to school", lambda y: datetime.date(y, 8, 15)),  # most US schools start mid-August
    "halloween": ("Halloween", lambda y: datetime.date(y, 10, 31)),
    "thanksgiving": ("Thanksgiving", lambda y: _nth_weekday(y, 11, 3, 4)),  # the fourth Thursday of November
    "christmas": ("Christmas", lambda y: datetime.date(y, 12, 25)),
}
SEASON_ALIASES = {"newyear": "new-year", "new year": "new-year", "new years": "new-year", "new year's": "new-year",
                  "nye": "new-year", "valentine": "valentines", "valentine's": "valentines",
                  "valentines day": "valentines", "valentine's day": "valentines", "xmas": "christmas",
                  "christmas day": "christmas", "back to school": "back-to-school", "school": "back-to-school",
                  "summer holidays": "summer", "summer break": "summer", "thanksgiving day": "thanksgiving"}
LEAD_DAYS = 21     # days before the date an idea is due: the time to write, stage and render one
FOR_MAX_YEARS = 5  # a date or season year at most this far ahead


def parse_for(text, today=None):
    """A "for" value as stored: "" (none), "2027-11-25", "thanksgiving" or "thanksgiving 2027". ValueError when it's
    none of these (names: SEASONS and SEASON_ALIASES, any case, apostrophes and spaces allowed)."""
    s = re.sub(r"\s+", " ", (text or "").strip().lower())
    if not s:
        return ""
    today = today or datetime.date.today()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        try:
            d = datetime.date(*map(int, m.groups()))
        except ValueError:
            raise ValueError("%s isn't a real date" % text.strip())
        if d.year > today.year + FOR_MAX_YEARS:
            raise ValueError("%s is too far ahead" % text.strip())
        return d.isoformat()
    m = re.fullmatch(r"(.+?)(?: (\d{4}))?", s)
    name, year = m.group(1).strip(), m.group(2)
    key = name.replace(" ", "-") if name.replace(" ", "-") in SEASONS else SEASON_ALIASES.get(name)
    if key is None:
        raise ValueError('"%s" isn\'t a date (2027-11-25) or a season (%s)' % (text.strip(), ", ".join(SEASONS)))
    if year and not today.year - 1 <= int(year) <= today.year + FOR_MAX_YEARS:
        raise ValueError("%s is too far off" % year)
    return key + (" " + year if year else "")


def when(idea, today=None):
    """When a dated idea is for -> None, or dict(raw, label, date (ISO), days (from today), lead, state): "due" (within
    its lead time, or the day itself), "later", or "past" (a one-off date gone by). A season without a year is its next
    date (today counts), so it comes round again every year."""
    raw = idea.get("for")
    if not raw:
        return None
    today = today or datetime.date.today()
    try:
        raw = parse_for(raw, today)
    except ValueError:
        return None
    lead = idea.get("lead") if isinstance(idea.get("lead"), int) and 0 < idea.get("lead") <= 365 else LEAD_DAYS
    if raw[:1].isdigit():
        d = datetime.date.fromisoformat(raw)
        label = "%s %d, %d" % (d.strftime("%b"), d.day, d.year)
    else:
        key, _, year = raw.partition(" ")
        name, f = SEASONS[key]
        if year:
            d, label = f(int(year)), "%s %s" % (name, year)
        else:
            d = f(today.year)
            if d < today:
                d = f(today.year + 1)
            label = name
    days = (d - today).days
    state = "past" if days < 0 else "due" if days <= lead else "later"
    return dict(raw=raw, label=label, date=d.isoformat(), days=days, lead=lead, state=state)


def when_text(w):
    """'in 3 weeks (Nov 25, 2027)', 'today', '2 days ago'... for a when() result."""
    d = datetime.date.fromisoformat(w["date"])
    on = "" if w["raw"][:1].isdigit() else " (%s %d, %d)" % (d.strftime("%b"), d.day, d.year)   # a date's label is it
    n = w["days"]
    span = ("today" if n == 0 else "yesterday" if n == -1 else "%d days ago" % -n if n < 0 else "tomorrow" if n == 1
            else "in %d days" % n if n < 14 else "in %d weeks" % round(n / 7) if n < 60 else "in %d months" % round(n / 30.4))
    return span + on


def due_line(idea, w):
    """Home's line for a due idea: 'Cold TURKEY is for Thanksgiving, in 3 weeks: start it now.'"""
    late = w["days"] < 7
    return "%s is for %s, %s: %s" % (idea.get("title", "idea #%s" % idea.get("id")), w["label"], when_text(w),
                                    "a quick one could still make it" if late else "start it now")


def due(ideas, today=None):
    """The ideas due now (when() "due", not used or dropped), soonest first: [(idea, when)]."""
    out = []
    for i in ideas:
        if i.get("status") in ("used", "dropped"):
            continue
        w = when(i, today)
        if w and w["state"] == "due":
            out.append((i, w))
    return sorted(out, key=lambda x: (x[1]["days"], x[0]["id"]))


def ledger_rows():
    rows = []
    if os.path.exists(LEDGER):
        for line in open(LEDGER, encoding="utf8", errors="replace"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 5 and re.match(r"^[A-Za-z0-9_\-]+$", c[1]) and c[1] != "name":
                rows.append(dict(name=c[1], hook=c[2]))
    return rows


# ---- the repeat check (#42): the rule's key words, as concepts (stems + synonyms), compared as a whole and by its
# trigger ("stay awake past midnight") and its consequence ("the Clock Man takes you"). Shared everyday words gave
# 50 flagged pairs on the 104 ideas, most of them noise ("through", "new year", "giant"); this gives 16, nearly all real.
GENERIC = set("""through stay day new year old even right like kid kids giant people everyone everybody anyone
someone whole last first time times thing until again back still nearest big little real really never ever always
town world forever""".split())
SYN = {}
for _g in ("dusk sundown sunset nightfall dark", "midnight twelve bedtime",
           "take carry pull snatch grab collect drag steal kidnap", "awake up late", "pop explode burst",
           "float fly drift", "freeze frozen solid stone stuck", "eat food bite", "vanish disappear gone erase",
           "turn become", "fall trip", "sleep asleep nap", "lie lying fib", "yell shout scream", "laugh giggle",
           "maze labyrinth", "clock alarm", "shrink smaller", "grow bigger huge", "jump leap hop", "cry tear"):
    for _w in _g.split():
        SYN[_w] = _g.split()[0]
_SPLIT = re.compile(r",\s+(?:and\s+)?|\s+and\s+(?=(?:you|the|your|it|they|he|she|a|an|someone|anyone|whoever)\b)|"
                    r":\s+|\s+(?=(?:you|then)\s)", re.I)


def _stem(w):
    for suf in ("ing", "ies", "es", "ed", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[:-len(suf)] + ("y" if suf == "ies" else "")
    return w


@functools.lru_cache(maxsize=8192)                   # the repeat check compares every pair: same rules, over and over
def concepts(text):
    """The key words of a text as concepts: everyday words out, stems and synonyms folded ("sundown" = "dusk").
    A frozenset (cached, so it can't be changed)."""
    out = set()
    for w in words(text):
        w = w.strip("'")
        c = SYN.get(w) or SYN.get(_stem(w)) or _stem(w)
        if w not in GENERIC and c not in GENERIC:
            out.add(c)
    return frozenset(out)


@functools.lru_cache(maxsize=8192)
def rule_parts(rule):
    """(trigger, consequence) of a rule's first sentence; both the whole sentence when it doesn't split."""
    s = re.sub(r"^\s*in this (town|world)\b[,:]?\s*", "", first_sentence(rule), flags=re.I)
    s = re.sub(r"^(if|when|whenever)\s+", "", s, flags=re.I)
    bits = _SPLIT.split(s, maxsplit=1)
    return (bits[0], bits[1]) if len(bits) == 2 else (s, s)


def repeat(ra, rb):
    """(how, shared concepts) for two rules: "same idea" (most of the key words shared), "same rule" (the trigger and
    the consequence both match, or the trigger alone on two or more concepts: a new setting or villain on the same
    rule), or (None, shared)."""
    A, B = concepts(ra), concepts(rb)
    shared = A & B
    if len(shared) >= 2 and len(shared) / max(1, min(len(A), len(B))) >= 0.6:
        return "same idea", shared
    (ta, ca), (tb, cb) = rule_parts(ra), rule_parts(rb)
    t, c = concepts(ta) & concepts(tb), concepts(ca) & concepts(cb)
    if (t and c and len(t | c) >= 2) or len(t) >= 2:
        return "same rule", shared
    return None, shared


def _ledger_rule(hook):
    """The rule clause of a ledger hook ('"Title" - in this town, ...; more') and its title."""
    title, _, rest = hook.partition(" - ")
    return (rest or hook).split(";")[0], title


def similar(idea, ideas=None, rows=None):
    """Videos / other ideas that repeat this idea's rule (repeat()): dicts with kind ("video" | "idea"), name,
    how ("same idea" | "same rule") and shared (the concepts), the same idea first."""
    mine = idea.get("rule") or idea.get("title", "")
    out = []
    for r in rows if rows is not None else ledger_rows():
        rule, _ = _ledger_rule(r["hook"])
        how, shared = repeat(mine, rule)
        if how:
            out.append(dict(kind="video", name=r["name"], how=how, shared=sorted(shared)))
    for o in ideas or []:
        if o["id"] != idea.get("id"):
            how, shared = repeat(mine, o.get("rule") or o.get("title", ""))
            if how:
                out.append(dict(kind="idea", id=o["id"], status=o.get("status", ""), how=how,
                                name="#%d %s" % (o["id"], o.get("title", "")), shared=sorted(shared)))
    return sorted(out, key=lambda s: s["how"] != "same idea")


def add_ref(nid, url, title=""):
    """Attach a look-alike (e.g. a YouTube Short with a similar rule) to an idea. http(s) links only."""
    url = (url or "").strip()
    if not re.match(r"^https?://\S+$", url):
        raise ValueError("refs must be http(s) links")
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                refs = i.setdefault("refs", [])
                if not any(r["url"] == url for r in refs):
                    refs.append(dict(url=url[:500], title=(title or "").strip()[:200]))
                i["updated"] = _now()
        _save(ideas)
        return ideas


SOURCES = ("you", "pitch", "assistant")   # the user's own; a pitch from a batch (#42, with its batch date); older
                                           # assistant ideas saved before pitches were marked


def add(title, rule="", notes="", source="assistant", request=None, spark=None, **fields):
    """A new idea; fields: the pitch lines (PITCH_FIELDS: first, frame, danger, why) and "for" (saved for a date,
    parse_for). request: the pitch request (its number) this idea answers; it's counted towards that request, and
    the idea is a pitch. A pitch (source "pitch") carries "batch": the day its batch was written. spark: the spark
    (#102) it grew from; the idea keeps "spark": n and the spark is marked grown into it."""
    parse_for(fields.get("for", ""))                 # ValueError before anything is saved
    if spark is not None:
        need_sparks()
        st = spark_state(get_spark(spark))
        if st != "open":
            raise ValueError("spark #%s is %s already" % (spark, "grown into an idea" if st == "grown" else
                                                           "dropped (bring it back first)"))
    if source not in SOURCES:
        raise ValueError("source must be %s" % " | ".join(SOURCES))
    if request is not None and not any(r["id"] == request for r in load_requests()):
        raise ValueError("no pitch request #%s" % request)
    if request is not None and source == "you":
        raise ValueError("an idea for a pitch request is the assistant's pitch, not yours")
    if request is not None:
        source = "pitch"
    with _lock:
        ideas = load()
        nid = max([i["id"] for i in ideas] + [0]) + 1
        idea = dict(id=nid, title=title.strip()[:200], rule=rule.strip()[:600], notes=notes.strip()[:3000],
                    status="new", source=source, created=_now())
        if source == "pitch":
            idea["batch"] = _now()
        idea.update({k: str(v).strip()[:FIELD_MAX] for k, v in fields.items() if k in FIELD_KEYS and str(v).strip()})
        if parse_for(fields.get("for", "")):
            idea["for"] = parse_for(fields["for"])
        if request is not None:
            idea["request"] = request
        if spark is not None:
            idea["spark"] = spark
        ideas.append(idea)
        _save(ideas)
    if request is not None:
        _link_request(request, nid)
        req = next((r for r in load_requests() if r["id"] == request), {}) if sparks_on() else {}   # off: no links
        seed = req.get("spark")
        if seed is not None and any(s["id"] == seed for s in load_sparks()):
            link_spark(seed, nid)                    # a pitch from a spark goes with it
        like = req.get("like")
        if isinstance(like, int) and like != nid and any(i["id"] == like for i in ideas):
            link(nid, like, "riff", by="agent", src="like")   # a pitch riffing on an idea riffs on it (#102)
    if spark is not None:
        _spark_edit(spark, lambda s: s.__setitem__("grown", nid))
    return ideas


def update(nid, **fields):
    """Change an idea's fields; ValueError (nothing saved) when "for" or "lead" isn't valid."""
    if "for" in fields:
        parse_for(fields["for"])
    if fields.get("lead") not in (None, ""):
        if not str(fields["lead"]).strip().isdigit() or not 0 < int(fields["lead"]) <= 365:
            raise ValueError("the lead time is 1 to 365 days")
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                for k, v in fields.items():
                    if k == "status" and v not in STATUSES:
                        continue
                    if k in ("title", "rule", "notes", "status", "video"):
                        i[k] = (v or "").strip()[:3000]
                    elif k == "for":                         # saved for a date (#80); empty removes it
                        v = parse_for(v)
                        if v:
                            i["for"] = v
                        else:
                            i.pop("for", None)
                    elif k == "lead":                        # days before the date it's due; empty = LEAD_DAYS
                        if v in (None, ""):
                            i.pop("lead", None)
                        else:
                            n = int(v)
                            if not 0 < n <= 365:
                                raise ValueError("the lead time is 1 to 365 days")
                            i["lead"] = n
                    elif k in FIELD_KEYS:                    # a pitch line; empty removes it
                        v = (v or "").strip()[:FIELD_MAX]
                        if v:
                            i[k] = v
                        else:
                            i.pop(k, None)
                i["updated"] = _now()
        _save(ideas)
        return ideas


def set_still(nid, still):
    """Record an idea's first-frame still (#42, tools/idea_stills.py): {"v": "ready", "file", "plan", "at"} or
    {"v": "missing", "missing": [...], "plan", "at"}; None removes it."""
    if still is not None:
        if not isinstance(still, dict) or still.get("v") not in ("ready", "missing"):
            raise ValueError("a still is {\"v\": \"ready\" | \"missing\", ...}")
        if still["v"] == "ready" and not re.match(r"^idea_stills/\d+\.jpg$", str(still.get("file", ""))):
            raise ValueError("a ready still names its file, idea_stills/<id>.jpg")
        if still["v"] == "missing" and not (isinstance(still.get("missing"), list) and still["missing"]
                                            and all(isinstance(m, str) for m in still["missing"])):
            raise ValueError("a missing still lists what's missing")
    with _lock:
        ideas = load()
        idea = next((i for i in ideas if i.get("id") == nid), None)
        if idea is None:
            raise ValueError("no idea #%s" % nid)
        if still is None:
            idea.pop("still", None)
        else:
            idea["still"] = {k: v for k, v in still.items() if k in ("v", "file", "missing", "plan", "at")}
        _save(ideas)
        return ideas


def delete(nid):
    with _lock:
        ideas = [i for i in load() if i["id"] != nid]
        _drop_links_to(ideas, nid)                   # its links (#102) go with it, from the other end too
        _save(ideas)
        return ideas


def remove_ref(nid, url):
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                i["refs"] = [r for r in i.get("refs", []) if r["url"] != url]
                i["updated"] = _now()
        _save(ideas)
        return ideas


# ------------------------------------------------------------------ pitch requests (#42, step 3)
# my-notes/pitch-requests.json: [{id, count, theme, like, status, created, ideas: [idea ids], done}]. status:
# "waiting" (for the assistant), "done" (has its count, or marked done), "seen" (the user closed the banner),
# "cancelled". The dashboard shows waiting and done ones; the session-start hook tells the assistant the waiting ones.
REQ_MIN, REQ_MAX = 1, 10                   # how many pitches a request can ask for (any whole number)
REQ_THEME_MAX = 200


def _stamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def load_requests():
    if os.path.exists(REQUESTS):
        try:
            L = json.load(open(REQUESTS, encoding="utf8"))
            return L if isinstance(L, list) else []
        except ValueError:
            pass
    return []


def _save_requests(L):
    tmp = REQUESTS + ".tmp"
    json.dump(L, open(tmp, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    os.replace(tmp, REQUESTS)


def request_pitch(count=3, theme="", like=None, spark=None):
    """Save a pitch request: count (a whole number, REQ_MIN to REQ_MAX), a theme or setting ("winter", "a horror one"), like: an idea's id to
    riff on, spark: a spark (#102) to pitch from (its text is the theme unless one is given; saved as "spark").
    Returns the request."""
    if isinstance(count, bool) or not isinstance(count, int) or not REQ_MIN <= count <= REQ_MAX:
        raise ValueError("how many pitches: a whole number from %d to %d, not %r" % (REQ_MIN, REQ_MAX, count))
    if like is not None and not any(i["id"] == like for i in load()):
        raise ValueError("no idea #%s to riff on" % like)
    if spark is not None:
        need_sparks()
        if isinstance(spark, bool) or not isinstance(spark, int):
            raise ValueError("a spark is its number")
        theme = (theme or "").strip() or get_spark(spark)["text"]
    with _lock:
        L = load_requests()
        r = dict(id=max([x["id"] for x in L] + [0]) + 1, count=count, theme=(theme or "").strip()[:REQ_THEME_MAX],
                 like=like, status="waiting", created=_stamp(), ideas=[])
        if spark is not None:
            r["spark"] = spark
        L.append(r)
        _save_requests(L)
        return r


def set_request(rid, status):
    """done (the assistant finished it), seen (the user closed it), cancelled (the user took it back), or waiting."""
    if status not in ("waiting", "done", "seen", "cancelled"):
        raise ValueError("status: waiting / done / seen / cancelled")
    with _lock:
        L = load_requests()
        r = next((x for x in L if x["id"] == rid), None)
        if r is None:
            raise ValueError("no pitch request #%s" % rid)
        r["status"] = status
        if status == "done":
            r.setdefault("done", _stamp())
        _save_requests(L)
        return r


def _link_request(rid, nid):
    with _lock:
        L = load_requests()
        for r in L:
            if r["id"] == rid:
                if nid not in r["ideas"]:
                    r["ideas"].append(nid)
                if r["status"] == "waiting" and len(r["ideas"]) >= r["count"]:
                    r["status"], r["done"] = "done", _stamp()
        _save_requests(L)


def request_text(r, ideas=None):
    """'5 pitches about "winter", riffing on #70 Hold That THOUGHT'"""
    ideas = load() if ideas is None else ideas
    s = "%d pitch%s" % (r["count"], "" if r["count"] == 1 else "es")
    if r.get("theme"):
        s += ' about "%s"' % r["theme"]
    if r.get("like") is not None:
        i = next((x for x in ideas if x["id"] == r["like"]), None)
        s += ", riffing on #%d%s" % (r["like"], " " + i["title"] if i else "")
    if r.get("spark") is not None:
        s += " (from spark #%d)" % r["spark"]
    return s


def remind_requests():
    """The session-start hook's text (.claude/settings.json) for the waiting pitch requests, or "". Never raises:
    a broken reminder must not get in the way of a session."""
    try:
        L = [r for r in load_requests() if r.get("status") == "waiting"]
        if not L:
            return ""
        ideas = load()
        what = "; ".join("request #%d: %s (asked %s%s)" % (
            r["id"], request_text(r, ideas), r["created"],
            ", %d of %d saved so far" % (len(r["ideas"]), r["count"]) if r["ideas"] else "") for r in L)
        return ("Pitch request from the dashboard's Ideas page (`python make_video.py ideas requests`): %s. Tell the user "
                "once, in one short line at a natural point early on (not in place of what they asked), and offer to "
                "write them now. When they say yes, or say \"pitch\": write them as the town-story-scripts skill "
                "section 6 says (the batch rules, the four pitch lines, the pitch-card guesses), keep to the theme, and "
                "save each with `python make_video.py ideas add \"Title\" \"In this town, ...\" \"notes\" --first ... "
                "--frame ... --danger ... --why ... --request <n>`; the request is done once it has its count (or "
                "`ideas requests --done <n>`). Then give each its first-frame still: write "
                "my-notes/idea_stills/<id>.plan.json (one beat staged from --frame, tools/idea_stills.py) and run "
                "`python make_video.py ideas still --all`. Don't repeat this in the session." % what)
    except Exception:                                # noqa: BLE001
        return ""


# ------------------------------------------------------------------ sparks (#102 step 1)
# my-notes/sparks.json: [{id, text, created, grown (the idea it grew into), links: [idea ids], dropped, pinned,
# merged: [{id, text, created} of the sparks merged into it], pics: [{file, name, added}]}]
# (every field after created is optional: a file from before one was added reads as it always did). A spark is
# a half-thought ("Mama Mouse?"), one line of text, not a pitch yet. It can grow into an idea (add(spark=n): the idea
# keeps "spark": n), be linked to ideas (a note on both sides: the idea's "sparks"), be dropped (and brought back),
# or seed a pitch request (request_pitch(spark=n): its text is the theme). Its own file, not ideas.json: ideas.json
# stays the plain list of ideas everything else reads (the garden, Make this, the stills, the renamer).
SPARK_MAX = REQ_THEME_MAX                  # a line; and it fits a pitch request's theme whole


def load_sparks():
    if os.path.exists(SPARKS):
        try:
            L = json.load(open(SPARKS, encoding="utf8"))
            return L if isinstance(L, list) else []
        except ValueError:
            pass
    return []


def _save_sparks(L):
    tmp = SPARKS + ".tmp"
    json.dump(L, open(tmp, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    os.replace(tmp, SPARKS)


def spark_state(s):
    """"open", "grown" (into an idea) or "dropped"."""
    return "dropped" if s.get("dropped") else "grown" if s.get("grown") is not None else "open"


def _spark_text(text):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if not t:
        raise ValueError("a spark needs some text")
    if len(t) > SPARK_MAX:
        raise ValueError("a spark is one line: %d characters at most (this one is %d)" % (SPARK_MAX, len(t)))
    return t


def get_spark(sid):
    s = next((x for x in load_sparks() if x.get("id") == sid), None)
    if s is None:
        raise ValueError("no spark #%s" % sid)
    return s


def add_spark(text):
    """Save a spark: its text (one line, SPARK_MAX at most) and when. Returns it."""
    t = _spark_text(text)
    with _lock:
        L = load_sparks()
        s = dict(id=max([x["id"] for x in L] + [0]) + 1, text=t, created=_stamp())
        L.append(s)
        _save_sparks(L)
        return s


def _spark_edit(sid, f):
    with _lock:
        L = load_sparks()
        s = next((x for x in L if x.get("id") == sid), None)
        if s is None:
            raise ValueError("no spark #%s" % sid)
        f(s)
        _save_sparks(L)
        return s


def drop_spark(sid, back=False):
    """Drop a spark (it's kept, folded away), or bring it back (back=True: the undo)."""
    def f(s):
        if back:
            s.pop("dropped", None)
        else:
            s.setdefault("dropped", _stamp())
    return _spark_edit(sid, f)


def pin_spark(sid, on=True):
    """Pin a spark to the top of the open list (#102; "pinned": when), or unpin it (on=False). Only an open spark is
    pinned; a pinned one that is dropped or grown keeps its pin, which counts again if it comes back."""
    def f(s):
        if not on:
            s.pop("pinned", None)
        elif spark_state(s) != "open":
            raise ValueError("spark #%s is %s: only an open spark can be pinned" % (
                s["id"], "grown into an idea" if spark_state(s) == "grown" else "dropped"))
        else:
            s.setdefault("pinned", _stamp())
    return _spark_edit(sid, f)


def sparks_in_order(L, oldest=False):
    """The sparks as the list shows them (#102): the pinned open ones first, then the rest, each part newest first
    (oldest=True: oldest first)."""
    return sorted(L, key=lambda s: (not (s.get("pinned") and spark_state(s) == "open"),
                                    s["id"] if oldest else -s["id"]))


def delete_spark(sid):
    """Delete a dropped spark for good (#102). Only a dropped one: an open or grown spark is refused (drop it first).
    A spark an idea grew from (an idea's "spark" is sid) is refused too, even dropped: the idea keeps where it came
    from. Everything else that points at it is cleared in the same go, so nothing is left pointing at nothing (and a
    later spark that gets its number back isn't mistaken for it): its links (the ideas' "sparks") and a pitch
    request's "spark" (the request keeps its theme, the spark's text). Its pictures are deleted too. Returns the
    deleted spark."""
    with _lock:
        L = load_sparks()
        s = next((x for x in L if x.get("id") == sid), None)
        if s is None:
            raise ValueError("no spark #%s" % sid)
        if spark_state(s) != "dropped":
            raise ValueError("spark #%s is %s: only a dropped spark can be deleted (ideas spark drop %s first)"
                             % (sid, "grown into an idea" if spark_state(s) == "grown" else "open", sid))
        ideas = load()
        grew = [i["id"] for i in ideas if i.get("spark") == sid]
        if grew:
            raise ValueError("spark #%s can't be deleted: idea %s grew from it" % (
                sid, ", ".join("#%d" % n for n in grew)))
        linked = False
        for i in ideas:
            if sid in i.get("sparks", []):
                linked = True
                i["sparks"] = [n for n in i["sparks"] if n != sid]
                if not i["sparks"]:
                    i.pop("sparks")
        if linked:
            _save(ideas)
        reqs = load_requests()
        if any(r.get("spark") == sid for r in reqs):
            for r in reqs:
                if r.get("spark") == sid:
                    r.pop("spark")
            _save_requests(reqs)
        _save_sparks([x for x in L if x is not s])
        for p in s.get("pics", []):
            _drop_pic_file(p.get("file"))
        return s


# ------------------------------------------------------------------ the sparks' pictures (#102)
# my-notes/spark_pics/<16 hex>.<ext>, a name made here (never the uploaded one, which is kept only as a label), so a
# picture can't land or be served anywhere else. png / jpg / webp / gif, told by the bytes, not the name.
PIC_MAX = 8 * 1024 * 1024                  # bytes per picture
PICS_MAX = 12                              # pictures per spark
PIC_NAME_RE = re.compile(r"^[0-9a-f]{16}\.(?:png|jpg|webp|gif)$")
PIC_TYPES = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}


def pic_kind(data):
    """"png", "jpg", "webp" or "gif" from the file's first bytes, else None."""
    if not isinstance(data, (bytes, bytearray)):
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def _pic_label(name):
    """The uploaded file's name, kept only to show: its last part, letters, digits and a few marks, 80 at most."""
    base = re.split(r"[\\/]", str(name or ""))[-1]
    return re.sub(r"\s+", " ", re.sub(r"[^\w .,()+-]", "", base)).strip(" .")[:80]


def spark_pic_path(file):
    """The path of a spark's picture, only for a name made here and only inside SPARK_PICS; None for anything else."""
    if not isinstance(file, str) or not PIC_NAME_RE.match(file):
        return None
    base = os.path.realpath(SPARK_PICS) + os.sep
    p = os.path.realpath(os.path.join(SPARK_PICS, file))
    return p if p.startswith(base) and os.path.isfile(p) else None


def _drop_pic_file(file):
    p = spark_pic_path(file)
    if p:
        try:
            os.remove(p)
        except OSError:
            pass


def add_spark_pic(sid, data, name=""):
    """Attach a picture (its bytes) to spark sid: png, jpg, webp or gif (by its content), PIC_MAX at most, PICS_MAX
    a spark. Saved as my-notes/spark_pics/<random>.<ext>; the spark's "pics" gets {file, name (the original's
    name, cleaned, to show), added}. Returns the spark."""
    if not data:
        raise ValueError("that picture is empty")
    if len(data) > PIC_MAX:
        raise ValueError("that picture is %.1f MB: %d MB at most" % (len(data) / 1048576, PIC_MAX // 1048576))
    kind = pic_kind(data)
    if not kind:
        raise ValueError("a spark's picture is a PNG, JPG, WebP or GIF")
    with _lock:
        L = load_sparks()
        s = next((x for x in L if x.get("id") == sid), None)
        if s is None:
            raise ValueError("no spark #%s" % sid)
        if len(s.get("pics", [])) >= PICS_MAX:
            raise ValueError("spark #%s has %d pictures already, the most it can have" % (sid, PICS_MAX))
        os.makedirs(SPARK_PICS, exist_ok=True)
        file = secrets.token_hex(8) + "." + kind
        path = os.path.join(SPARK_PICS, file)
        with open(path + ".tmp", "wb") as f:
            f.write(data)
        os.replace(path + ".tmp", path)
        s["pics"] = s.get("pics", []) + [dict(file=file, name=_pic_label(name), added=_stamp())]
        try:
            _save_sparks(L)
        except OSError:
            os.remove(path)
            raise
        return s


def remove_spark_pic(sid, which):
    """Take a picture off spark sid and delete its file: which = its file name, or its number (1 = the first)."""
    with _lock:
        L = load_sparks()
        s = next((x for x in L if x.get("id") == sid), None)
        if s is None:
            raise ValueError("no spark #%s" % sid)
        pics = s.get("pics", [])
        if isinstance(which, int) and not isinstance(which, bool):
            p = pics[which - 1] if 1 <= which <= len(pics) else None
        else:
            p = next((x for x in pics if x.get("file") == which), None)
        if p is None:
            raise ValueError("spark #%s has no picture %s (it has %d)" % (sid, which, len(pics)))
        s["pics"] = [x for x in pics if x is not p]
        if not s["pics"]:
            s.pop("pics")
        _save_sparks(L)
    _drop_pic_file(p.get("file"))
    return s


MERGE_HOW = ("keep", "other", "join")       # whose text the merged spark keeps: its own, the other's, or both
JOIN = " / "


def merge_sparks(keep, other, how="keep"):
    """Merge spark `other` into spark `keep` (#102: two duplicates). how: "keep" (keep's text), "other" (the other's)
    or "join" (both, "keep / other": refused when that's longer than SPARK_MAX). Everything that points at the other
    moves to the kept one, then the other is deleted: its links (and the ideas' "sparks"), the idea it grew into (and
    an idea's "spark"), a pitch request's "spark", its pictures and its pin. The kept one stays dropped only
    when both were. Refused (nothing saved) when both grew into ideas: a spark grows once. The kept one records the
    other in "merged" ({id, text, created}). Returns the kept spark."""
    if how not in MERGE_HOW:
        raise ValueError("merge keeps %s" % " or ".join('"%s"' % h for h in MERGE_HOW))
    if isinstance(keep, bool) or isinstance(other, bool) or not isinstance(keep, int) or not isinstance(other, int):
        raise ValueError("a spark is its number")
    if keep == other:
        raise ValueError("a spark can't be merged into itself")
    with _lock:
        L = load_sparks()
        k = next((x for x in L if x.get("id") == keep), None)
        o = next((x for x in L if x.get("id") == other), None)
        for sid, s in ((keep, k), (other, o)):
            if s is None:
                raise ValueError("no spark #%s" % sid)
        ideas = load()

        def grew(s):
            return sorted({i["id"] for i in ideas if i.get("spark") == s["id"]}
                          | ({s["grown"]} if s.get("grown") is not None else set()))
        gk, go = grew(k), grew(o)
        if gk and go:
            raise ValueError("spark #%d and #%d both grew into ideas (%s and %s): a spark grows only once, so they "
                             "can't be merged" % (keep, other, ", ".join("#%d" % n for n in gk),
                                                  ", ".join("#%d" % n for n in go)))
        text = k["text"] if how == "keep" else o["text"] if how == "other" else k["text"] + JOIN + o["text"]
        if len(text) > SPARK_MAX:
            raise ValueError("the two joined are %d characters, more than a spark's %d: keep one text instead"
                             % (len(text), SPARK_MAX))
        k["text"] = text
        if k.get("grown") is None and o.get("grown") is not None:
            k["grown"] = o["grown"]
        links = k.get("links", []) + [n for n in o.get("links", []) if n not in k.get("links", [])]
        if links:
            k["links"] = links
        if o.get("pics"):                            # the files stay where they are: only who has them changes
            k["pics"] = k.get("pics", []) + o["pics"]
        if o.get("pinned") and not k.get("pinned"):
            k["pinned"] = o["pinned"]
        if k.get("dropped") and not o.get("dropped"):
            k.pop("dropped")
        k["merged"] = k.get("merged", []) + [dict(id=o["id"], text=o["text"], created=o["created"])] \
            + o.get("merged", [])
        changed = False
        for i in ideas:
            if i.get("spark") == other:
                i["spark"], changed = keep, True
            if other in i.get("sparks", []):
                i["sparks"] = [n for n in dict.fromkeys(keep if n == other else n for n in i["sparks"])]
                changed = True
        if changed:
            _save(ideas)
        reqs = load_requests()
        if any(r.get("spark") == other for r in reqs):
            for r in reqs:
                if r.get("spark") == other:
                    r["spark"] = keep
            _save_requests(reqs)
        _save_sparks([x for x in L if x is not o])
        return k


def link_spark(sid, nid, on=True):
    """A note that spark sid goes with idea nid, saved on both: the spark's "links", the idea's "sparks".
    on=False takes it off again."""
    if on and not any(i["id"] == nid for i in load()):
        raise ValueError("no idea #%s" % nid)
    get_spark(sid)

    def f(s):
        L = [n for n in s.get("links", []) if n != nid] + ([nid] if on else [])
        if L:
            s["links"] = L
        else:
            s.pop("links", None)
    s = _spark_edit(sid, f)
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                L = [n for n in i.get("sparks", []) if n != sid] + ([sid] if on else [])
                if L:
                    i["sparks"] = L
                else:
                    i.pop("sparks", None)
        _save(ideas)
    return s


def spark_line(s, ideas=None, requests=None):
    """'#3 Mama Mouse? (2026-12-30 03:12) -> grown into idea #12 Mama MOUSE; linked to #4; pitched: request #2'"""
    ideas = load() if ideas is None else ideas
    names = {i["id"]: i["title"] for i in ideas}
    bits = []
    if s.get("grown") is not None:
        bits.append("grown into idea #%d %s" % (s["grown"], names.get(s["grown"], "(deleted)")))
    if s.get("links"):
        bits.append("linked to " + ", ".join("#%d %s" % (n, names.get(n, "(deleted)")) for n in s["links"]))
    reqs = [r["id"] for r in (load_requests() if requests is None else requests) if r.get("spark") == s["id"]]
    if reqs:
        bits.append("pitched: request " + ", ".join("#%d" % n for n in reqs))
    if s.get("pics"):
        bits.append("%d picture%s" % (len(s["pics"]), "" if len(s["pics"]) == 1 else "s"))
    if s.get("dropped"):
        bits.append("dropped %s" % s["dropped"])
    return "#%d %s (%s)%s" % (s["id"], s["text"], s["created"], " -> " + "; ".join(bits) if bits else "")


# ------------------------------------------------------------------ links between ideas (#102 step 2)
# Saved once, on the idea it reads from: idea A's "links": [{to: B, kind, note, by, at, src}] says "A <kind> B" (A
# grew out of B, A riffs on B; the two-way kinds read the same from both ends). B's card shows it too, in the other
# end's words (B grew into A), worked out here, never saved twice. by: "user" (the Ideas page, or --you when the user
# said so in chat) or "agent" (the assistant's guess, shown as one until the user keeps it); the user's always wins:
# a guess never changes or takes off the user's link, and never comes back once the user said no. A "no" (the user
# took a link off, or turned a suggestion down) is kept on the idea as "no_links": [{to, kind}]. src: where a link
# came from when it wasn't typed in ("like": a pitch for a request riffing on that idea; "spark": the idea's spark
# went with that idea; "repeat": the repeat check's "same rule"). Both fields are optional, so an ideas.json from
# before this reads as it always did. The links the backlog already knows are offered as suggestions
# (link_suggestions(): never saved until the user says yes), except a pitch written for a request that riffs on an
# idea: add() links that one itself (a guess, src "like").
LINK_KINDS = (     # key, from this end, from the other end (the same words: a two-way kind)
    ("grew", "grew out of", "grew into"),
    ("riff", "riffs on", "riffed on by"),
    ("rule", "same rule family as", "same rule family as"),
    ("setting", "same setting as", "same setting as"),
    ("note", "goes with", "goes with"),            # a free note: any other reason, said in its note
)
LINK_KEYS = [k[0] for k in LINK_KINDS]
LINK_TWO_WAY = {k for k, a, b in LINK_KINDS if a == b}
LINK_ALIASES = {"grew-out-of": "grew", "grew_out_of": "grew", "from": "grew", "riffs": "riff", "riffs-on": "riff",
                "riff-on": "riff", "same-rule": "rule", "family": "rule", "rule-family": "rule",
                "same-setting": "setting", "place": "setting", "goes-with": "note", "with": "note", "see": "note"}
LINK_SRC = ("like", "spark", "repeat")
LINK_NOTE_MAX = 200


def link_kind(k):
    """A link kind from its key or a few spellings ("same-rule", "riffs-on"...); ValueError for anything else."""
    k = str(k or "").strip().lower()
    k = LINK_ALIASES.get(k, k)
    if k not in LINK_KEYS:
        raise ValueError("a link is %s" % ", ".join("%s (%s)" % (key, a) for key, a, _ in LINK_KINDS))
    return k


def _lkey(a, b, kind):
    """The one key of "a <kind> b": a two-way kind has the smaller id first, so either way round is the same link."""
    return (min(a, b), max(a, b), kind) if kind in LINK_TWO_WAY else (a, b, kind)


def _link_index(ideas):
    """{key: (the idea it's saved on, the link)} and the set of the user's no's (keys)."""
    out, no = {}, set()
    for i in ideas:
        for x in i.get("links") or []:
            if isinstance(x, dict) and isinstance(x.get("to"), int) and x.get("kind") in LINK_KEYS:
                out.setdefault(_lkey(i["id"], x["to"], x["kind"]), (i, x))
        for x in i.get("no_links") or []:
            if isinstance(x, dict) and isinstance(x.get("to"), int) and x.get("kind") in LINK_KEYS:
                no.add(_lkey(i["id"], x["to"], x["kind"]))
    return out, no


def link(a, b, kind, note="", by="user", src=None):
    """Save "idea a <kind> idea b" (LINK_KINDS) with an optional note, once. Saying it again changes the note (an
    empty note keeps the old one). by "agent": a guess, refused when the user said no to it; a user's link it meets is
    kept as it is. by "user": it's theirs (a guess becomes theirs) and an earlier no is forgotten. Refused: an unknown
    idea, an idea linked to itself, and a one-way link that's already saved the other way round. Returns "added",
    "changed", "kept" (the user's link, untouched by a guess) or "same"."""
    kind = link_kind(kind)
    for n in (a, b):
        if isinstance(n, bool) or not isinstance(n, int):
            raise ValueError("an idea is its number")
    if a == b:
        raise ValueError("an idea can't be linked to itself")
    if by not in BY:
        raise ValueError("by is %s" % " or ".join(BY))
    if src is not None and src not in LINK_SRC:
        raise ValueError("src is %s" % ", ".join(LINK_SRC))
    note = re.sub(r"\s+", " ", str(note or "")).strip()
    if len(note) > LINK_NOTE_MAX:
        raise ValueError("a link's note is %d characters at most (this one is %d)" % (LINK_NOTE_MAX, len(note)))
    with _lock:
        ideas = load()
        byid = {i["id"]: i for i in ideas}
        for n in (a, b):
            if n not in byid:
                raise ValueError("no idea #%s" % n)
        have, no = _link_index(ideas)
        key = _lkey(a, b, kind)
        words = dict((k, w) for k, w, _ in LINK_KINDS)[kind]
        if kind not in LINK_TWO_WAY and _lkey(b, a, kind) in have:
            raise ValueError("#%d %s #%d already: a link can't go both ways" % (b, words, a))
        if by == "agent" and key in no:
            raise ValueError("the user said no to #%d %s #%d" % (a, words, b))
        got = have.get(key)
        if got:
            x = got[1]
            if by == "agent" and x.get("by") == "user":
                return "kept"
            changed = False
            if note and note != x.get("note"):
                x["note"], changed = note, True
            if by == "user" and x.get("by") != "user":
                x["by"], changed = "user", True
            if not changed:
                return "same"
            x["at"] = _stamp()
            res = "changed"
        else:
            x = dict(to=b, kind=kind, by=by, at=_stamp())
            if note:
                x["note"] = note
            if src:
                x["src"] = src
            byid[a]["links"] = (byid[a].get("links") or []) + [x]
            res = "added"
        if by == "user":
            for i in (byid[a], byid[b]):
                L = [y for y in i.get("no_links") or [] if _lkey(i["id"], y.get("to"), y.get("kind")) != key]
                if L:
                    i["no_links"] = L
                else:
                    i.pop("no_links", None)
        _save(ideas)
        return res


def unlink(a, b, kind=None, by="user"):
    """Take off the links between ideas a and b: one kind, or (kind None) every kind, either way round. by "user":
    each one is remembered as a no, so it isn't suggested or guessed again; a kind given with no such link saved is a
    no all the same (turning a suggestion down). by "agent": only its own guesses go, and taking off the user's link
    is refused. Returns how many links were taken off."""
    kind = None if kind in (None, "") else link_kind(kind)
    for n in (a, b):
        if isinstance(n, bool) or not isinstance(n, int):
            raise ValueError("an idea is its number")
    if by not in BY:
        raise ValueError("by is %s" % " or ".join(BY))
    with _lock:
        ideas = load()
        byid = {i["id"]: i for i in ideas}
        for n in (a, b):
            if n not in byid:
                raise ValueError("no idea #%s" % n)
        keys = {_lkey(a, b, k) for k in ([kind] if kind else LINK_KEYS)} | \
            {_lkey(b, a, k) for k in ([kind] if kind else LINK_KEYS)}
        gone, theirs = [], []
        for i in (byid[a], byid[b]):
            keep = []
            for x in i.get("links") or []:
                k = _lkey(i["id"], x.get("to"), x.get("kind")) if isinstance(x, dict) else None
                if k in keys and (by == "user" or x.get("by") != "user"):
                    gone.append(k)
                else:
                    keep.append(x)
                    if k in keys:
                        theirs.append(k)
            if keep:
                i["links"] = keep
            else:
                i.pop("links", None)
        if by == "agent" and theirs and not gone:
            raise ValueError("#%d and #%d are linked by the user: only they can take it off" % (a, b))
        nos = set(gone) | ({_lkey(a, b, kind)} if by == "user" and kind and not gone else set())
        if by == "user":
            _, no = _link_index(ideas)
            for k in sorted(nos - no):
                byid[k[0]]["no_links"] = (byid[k[0]].get("no_links") or []) + [dict(to=k[1], kind=k[2])]
        if gone or (by == "user" and nos):
            _save(ideas)
        return len(gone)


def _drop_links_to(ideas, nid):
    """Take every link and no that points at idea nid off the other ideas (it's being deleted)."""
    for i in ideas:
        for f in ("links", "no_links"):
            if i.get(f):
                L = [x for x in i[f] if not (isinstance(x, dict) and x.get("to") == nid)]
                if L:
                    i[f] = L
                else:
                    i.pop(f)


def idea_links(nid, ideas):
    """Idea nid's links as its card lists them, from both ends: [{id (the other idea), title, status, kind, label
    (in this end's words), note, by, at, src, out (saved on this idea)}], in the order of LINK_KINDS, then by id.
    A link to an idea that's gone isn't listed."""
    byid = {i["id"]: i for i in ideas}
    words = {k: (a, b) for k, a, b in LINK_KINDS}
    have, _ = _link_index(ideas)
    out = []
    for (x, y, _k), (owner, l) in have.items():
        if nid not in (x, y):
            continue
        mine = owner["id"] == nid
        other = l["to"] if mine else owner["id"]
        o = byid.get(other)
        if o is None:
            continue
        out.append(dict(id=other, title=o.get("title", ""), status=o.get("status", ""), kind=l["kind"],
                        label=words[l["kind"]][0 if mine else 1], note=l.get("note", ""), by=l.get("by", "user"),
                        at=l.get("at", ""), src=l.get("src", ""), out=mine))
    return sorted(out, key=lambda d: (LINK_KEYS.index(d["kind"]), d["id"]))


def link_suggestions(ideas, sims=None, rows=None):
    """The links the backlog already knows, offered to the user and never saved until they say yes:
    [{a, b, kind, src, why}] meaning "a <kind> b". From a pitch request's "like" (a pitch for it riffs on that idea),
    a spark (an idea grown from a spark grew out of the ideas that spark went with) and the repeat check ("same rule":
    the same rule family). One already saved, or one the user said no to, isn't offered. sims: {id: similar()} when
    the caller has them (the Ideas page), else they're worked out here."""
    byid = {i["id"]: i for i in ideas}
    have, no = _link_index(ideas)
    seen, out = set(), []

    def offer(a, b, kind, src, why):
        k = _lkey(a, b, kind)
        if a == b or a not in byid or b not in byid or k in seen or k in have or k in no:
            return
        if kind not in LINK_TWO_WAY and (_lkey(b, a, kind) in have or _lkey(b, a, kind) in seen):
            return
        seen.add(k)
        out.append(dict(a=a, b=b, kind=kind, src=src, why=why))
    likes = {r["id"]: r.get("like") for r in load_requests() if isinstance(r.get("like"), int)}
    for i in ideas:
        r = i.get("request")
        if r in likes:
            offer(i["id"], likes[r], "riff", "like", "pitched for request #%d, riffing on #%d" % (r, likes[r]))
    sparks = {s["id"]: s for s in load_sparks()}
    for i in ideas:
        s = sparks.get(i.get("spark"))
        for n in (s or {}).get("links", []):
            offer(i["id"], n, "grew", "spark", "it grew from spark #%d, which goes with #%d" % (s["id"], n))
    if sims is None:
        rows = ledger_rows() if rows is None else rows
        sims = {i["id"]: similar(i, ideas, rows) for i in ideas}
    for i in sorted(ideas, key=lambda x: x["id"]):
        for s in sims.get(i["id"], []):
            if s["kind"] == "idea" and s["how"] == "same rule":
                a, b = sorted((i["id"], s["id"]))
                offer(a, b, "rule", "repeat", "the repeat check: the same rule (both: %s)" % ", ".join(s["shared"]))
    return out


def link_line(nid, L):
    """'riffs on #12 Snow Day (guess); same setting as #4 Lost Socks: "both at school"' for idea_links() L."""
    return "; ".join("%s #%d %s%s%s" % (d["label"], d["id"], d["title"], " (guess)" if d["by"] == "agent" else "",
                                        ': "%s"' % d["note"] if d["note"] else "") for d in L)


# ------------------------------------------------------------------ the pitch scorecard (#42)
# Stored on the idea: "score" {"1": {"v": 0-2, "by": "agent"|"user", "note"}} (questions 1-4 of IDEA_QUESTIONS) and
# "gates" {"new": {"v": "pass"|"fail", "by", "note"}}, and "needs" {"v": "what to build", "by"} (information, never
# a gate: building doesn't fail an idea). The total is worked out here, never stored. A score or
# judgement by "agent" is the assistant's guess, shown as a guess until the user confirms or changes it; the user's
# always wins (a guess never overwrites it). The two "auto" gates are worked out when nobody has judged them.
RULE_WORDS = 12
BY = ("agent", "user")
GATE_KEYS = [g[0] for g in IDEA_GATES]


def first_sentence(rule):
    return re.split(r"(?<=[.!?])\s+", (rule or "").strip())[0]


def rule_words(rule):
    """Words in the rule's first sentence after its "In this town," / "In this world," opening (counted in, 13 of
    the 21 kept ideas failed, the rules of made videos too)."""
    s = re.sub(r"^\s*in this (town|world)\b[,:]?\s*", "", first_sentence(rule), flags=re.I)
    return len(re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?", s))


def _auto_gate(key, idea, sim):
    """(value, why) for a gate nobody has judged: "pass", "fail" or "check" (not checked yet: have a look)."""
    if key == "new":
        refs = idea.get("refs") or []
        name = lambda s: ("the video " + s["name"]) if s["kind"] == "video" else ("#%d" % s["id"])
        same = [name(s) for s in sim if s["how"] == "same idea"]
        rule = [name(s) for s in sim if s["how"] == "same rule"]
        if same:
            return "check", "the same idea as %s" % ", ".join(same[:3])
        if rule:
            return "check", "the same rule as %s, in a new setting" % ", ".join(rule[:3])
        if refs:
            return "check", "%d look-alike%s online: is it the same idea?" % (len(refs), "" if len(refs) == 1 else "s")
        return "pass", "no look-alike saved and no repeat of a rule"
    if key == "short":
        if not (idea.get("rule") or "").strip():
            return "check", "no rule written yet"
        n = rule_words(idea["rule"])
        return ("pass", "%d words" % n) if n <= RULE_WORDS else \
            ("fail", "%d words in its first sentence (%d at most)" % (n, RULE_WORDS))
    return "check", "not judged yet"


def _needs(idea):
    """{v, by} of what the idea needs built, or None. Older cards had it as a third gate, "engine": its note."""
    n = idea.get("needs")
    if isinstance(n, dict) and isinstance(n.get("v"), str):
        return dict(v=n["v"], by=n.get("by", "user"))
    old = (idea.get("gates") or {}).get("engine")
    if isinstance(old, dict) and old.get("note"):
        return dict(v=old["note"], by=old.get("by", "user"))
    return None


def card(idea, ideas=None, rows=None, sim=None):
    """The idea's pitch card: gates {key: {v, why, by}} (by "auto" = worked out), score {n: {v, by, note}},
    total (of the answered questions), answered, complete, guess (any of it still the assistant's guess),
    failed / open (gate keys), passed (every gate passes), needs ({v, by} what it needs built, or None)."""
    if sim is None:
        sim = similar(idea, ideas, rows)
    stored = idea.get("gates") or {}
    gates = {}
    for key, _, how in IDEA_GATES:
        s = stored.get(key)
        if isinstance(s, dict) and s.get("v") in ("pass", "fail"):
            gates[key] = dict(v=s["v"], why=s.get("note", ""), by=s.get("by", "user"))
        else:
            v, why = _auto_gate(key, idea, sim)
            gates[key] = dict(v=v, why=why, by="auto")
    version = idea_version(idea)
    questions = IDEA_RUBRICS[version]
    score = {}
    for n in range(1, len(questions) + 1):
        s = (idea.get("score") or {}).get(str(n))
        if isinstance(s, dict) and s.get("v") in (0, 1, 2):
            score[str(n)] = dict(v=s["v"], by=s.get("by", "user"), note=s.get("note", ""))
    failed = [k for k in GATE_KEYS if gates[k]["v"] == "fail"]
    open_ = [k for k in GATE_KEYS if gates[k]["v"] == "check"]
    needs = _needs(idea)
    guess = any(g["by"] == "agent" for g in gates.values()) or any(s["by"] == "agent" for s in score.values()) \
        or bool(needs and needs["by"] == "agent")
    return dict(gates=gates, score=score, total=sum(s["v"] for s in score.values()), answered=len(score),
                complete=len(score) == len(questions), max=IDEA_MAX, version=version, guess=guess, failed=failed, open=open_,
                passed=not failed and not open_, needs=needs)


def _judge(nid, field, key, value, note, by, expected_version=None):
    if by not in BY:
        raise ValueError("by must be %s" % " or ".join(BY))
    with _lock:
        ideas = load()
        idea = next((i for i in ideas if i.get("id") == nid), None)
        if idea is None:
            raise ValueError("no idea #%s" % nid)
        box = idea.get(field) if isinstance(idea.get(field), dict) else {}
        cur = box.get(key)
        if by == "agent" and isinstance(cur, dict) and cur.get("by") == "user":
            raise ValueError("idea #%d: %s %s is your call already; a guess doesn't change it" % (nid, field, key))
        if field == "score":
            version = idea_version(idea)
            if expected_version is not None and (type(expected_version) is not int or expected_version != version):
                raise ValueError("pitch rubric changed: reload the idea before scoring")
            # Pin the version even when clearing the last row, so an old card never silently changes rubric.
            idea["score_version"] = version
        if value is None:
            box.pop(key, None)
        else:
            box[key] = dict(v=value, by=by, note=(note or "").strip()[:300])
        if box:
            idea[field] = box
        else:
            idea.pop(field, None)
        idea["updated"] = _now()
        _save(ideas)
        return ideas


def set_score(nid, q, v, note="", by="user", expected_version=None):
    """Question q (1-4) of the pitch card: 0, 1, 2, or None to clear it."""
    q = int(q)
    if not 1 <= q <= len(IDEA_QUESTIONS):
        raise ValueError("question must be 1-%d" % len(IDEA_QUESTIONS))
    if v is not None and v not in (0, 1, 2):
        raise ValueError("a score is 0, 1 or 2")
    return _judge(nid, "score", str(q), v, note, by, expected_version)


def set_gate(nid, gate, v, note="", by="user"):
    """A gate judged: "pass", "fail", or None to go back to the worked-out value."""
    if gate not in GATE_KEYS:
        raise ValueError("gate must be %s" % " | ".join(GATE_KEYS))
    if v is not None and v not in ("pass", "fail"):
        raise ValueError("a gate is pass or fail")
    return _judge(nid, "gates", gate, v, note, by)


def set_needs(nid, text, by="user"):
    """What the idea needs built: text ("" = nothing to build), or None to clear it. Information, never a gate."""
    if by not in BY:
        raise ValueError("by must be %s" % " or ".join(BY))
    if text is not None and not isinstance(text, str):
        raise ValueError("needs is a text")
    with _lock:
        ideas = load()
        idea = next((i for i in ideas if i.get("id") == nid), None)
        if idea is None:
            raise ValueError("no idea #%s" % nid)
        cur = _needs(idea)
        if by == "agent" and cur and cur["by"] == "user":
            raise ValueError("idea #%d: what it needs is your call already; a guess doesn't change it" % nid)
        (idea.get("gates") or {}).pop("engine", None)           # the old third gate
        if not idea.get("gates"):
            idea.pop("gates", None)
        if text is None:
            idea.pop("needs", None)
        else:
            idea["needs"] = dict(v=text.strip()[:300], by=by)
        idea["updated"] = _now()
        _save(ideas)
        return ideas


def confirm(nid):
    """The user agrees with every guess on this idea's card: they become the user's."""
    with _lock:
        ideas = load()
        for i in ideas:
            if i.get("id") == nid:
                for field in ("score", "gates"):
                    for s in (i.get(field) or {}).values():
                        if isinstance(s, dict) and s.get("by") == "agent":
                            s["by"] = "user"
                if isinstance(i.get("needs"), dict) and i["needs"].get("by") == "agent":
                    i["needs"]["by"] = "user"
                i["updated"] = _now()
        _save(ideas)
        return ideas


def card_text(idea, c):
    """One line for the command line: '6/8 (has guesses) | gates: new ?, short ok | needs: a cannon'."""
    mark = {"pass": "ok", "fail": "FAIL", "check": "?"}
    sc = ("%d/%d" % (c["total"], IDEA_MAX)) if c["complete"] else ("%d of %d answered" % (c["answered"],
                                                                                         len(IDEA_QUESTIONS)))
    nd = c.get("needs")
    return "%s (rubric v%d)%s | gates: %s%s" % (sc, c["version"], " (has guesses)" if c["guess"] else "",
                                   ", ".join("%s %s" % (k, mark[c["gates"][k]["v"]]) for k in GATE_KEYS),
                                   " | needs: %s" % (nd["v"] or "nothing") if nd else "")


GARDEN_SLOTS = 24                    # the Studio's idea garden: two beds of 3 x 4
GARDEN_STAGE = {"new": "seed", "maybe": "pot", "next": "sprout", "used": "bloom"}
# a new idea fully scored on its pitch card with every gate passed is a bud (#42); the score sizes it
COMPOST_CAP = 40                     # the heap stops growing here, so the garden still looks like a garden


def garden(ideas, slots=GARDEN_SLOTS, cards=None, today=None):
    """The idea garden in the Studio (#58): one plant per idea that isn't dropped, by status (a seed for new, a seed
    in a pot for maybe, a sprout for next, a bloom for used; blooms stay for good), and one compost heap for the
    dropped ones. Each plant's bed spot comes from its id, and ideas are placed oldest first, so a new idea never moves
    an older one. Past `slots` plants, the newest are planted and the rest are counted in `more`.
    cards ({id: card()}): a new idea scored with every gate passed is a bud instead of a seed; a plant whose idea
    is scored carries `score` (its total, or None) and `failed` (a gate failed: it stays a seed). A plant whose idea
    is saved for a date (#80) carries `when` (label, text, state; a bloom never does: it's made)."""
    live = sorted((i for i in ideas if i.get("status") in GARDEN_STAGE and isinstance(i.get("id"), int)),
                  key=lambda i: i["id"])
    shown = live[-slots:] if slots > 0 else []
    taken, plants = set(), []
    for i in shown:
        s = (i["id"] * 7) % slots                # 7 and 24 share no factor, so the spots spread over both beds
        while s in taken:
            s = (s + 1) % slots
        taken.add(s)
        c = (cards or {}).get(i["id"])
        stage = GARDEN_STAGE[i["status"]]
        if stage == "seed" and c and c["complete"] and c["passed"]:
            stage = "bud"
        w = when(i, today) if i["status"] != "used" else None
        plants.append(dict(id=i["id"], title=i.get("title", ""), status=i["status"], stage=stage, slot=s,
                           score=c["total"] if c and c["complete"] else None, score_version=c["version"] if c else idea_version(i),
                           failed=bool(c and c["failed"]),
                           when=dict(label=w["label"], text=when_text(w), state=w["state"]) if w else None))
    dropped = sum(1 for i in ideas if i.get("status") == "dropped")
    return dict(slots=slots, plants=plants, more=len(live) - len(shown), compost=dropped,
                heap=min(dropped, COMPOST_CAP))


def check_garden():
    """python tools/ideas.py --check: the garden's rules on a small sample (run in CI)."""
    sample = [dict(id=n, title="idea %d" % n, status=s) for n, s in
              [(1, "dropped"), (2, "new"), (3, "maybe"), (4, "next"), (5, "used"), (6, "dropped"), (7, "new")]]
    g = garden(sample)
    stage = {p["id"]: p["stage"] for p in g["plants"]}
    assert stage == {2: "seed", 3: "pot", 4: "sprout", 5: "bloom", 7: "seed"}, stage
    assert g["compost"] == 2 and g["heap"] == 2 and g["more"] == 0, g
    spots = {p["id"]: p["slot"] for p in g["plants"]}
    assert len(set(spots.values())) == len(spots), "two plants in one spot"
    g2 = garden(sample + [dict(id=8, title="a new one", status="new")])
    assert all(spots[p["id"]] == p["slot"] for p in g2["plants"] if p["id"] in spots), "a new idea moved a plant"
    many = [dict(id=n, title="", status="new") for n in range(1, 31)] + [dict(id=99, status="dropped")] * 50
    g3 = garden(many)
    assert len(g3["plants"]) == GARDEN_SLOTS and g3["more"] == 30 - GARDEN_SLOTS, g3["more"]
    assert min(p["id"] for p in g3["plants"]) == 30 - GARDEN_SLOTS + 1, "the newest ideas are the ones planted"
    assert g3["heap"] == COMPOST_CAP and g3["compost"] == 50
    assert garden([])["plants"] == [] and garden([], 0)["plants"] == []
    g4 = garden([dict(id=1, status="new", **{"for": "christmas"}), dict(id=2, status="used", **{"for": "christmas"})],
                today=datetime.date(2026, 12, 10))
    w4 = {p["id"]: p["when"] for p in g4["plants"]}
    assert w4[1]["state"] == "due" and w4[1]["label"] == "Christmas" and w4[2] is None, w4
    print("ideas garden: ok")


def check_dates():
    """python tools/ideas.py --check: the seasons' dates, the lead time and past dates (#80)."""
    D = datetime.date
    tg = SEASONS["thanksgiving"][1]
    assert [tg(y) for y in (2024, 2025, 2026, 2027, 2028)] == [D(2024, 11, 28), D(2025, 11, 27), D(2026, 11, 26),
                                                              D(2027, 11, 25), D(2028, 11, 23)]
    for y in range(2024, 2040):
        d = tg(y)
        assert d.weekday() == 3 and 22 <= d.day <= 28, d
    today = D(2026, 12, 27)
    assert parse_for("Thanksgiving 2027", today) == "thanksgiving 2027"
    assert parse_for("  Valentine's Day ", today) == "valentines" and parse_for("XMAS", today) == "christmas"
    assert parse_for("back to school", today) == "back-to-school" and parse_for("New Year", today) == "new-year"
    assert parse_for("2027-2-5", today) == "2027-02-05" and parse_for("", today) == ""
    for bad in ("easterish", "2027-02-30", "2040-01-01", "christmas 1999"):
        try:
            parse_for(bad, today)
            raise AssertionError("%s should not parse" % bad)
        except ValueError:
            pass
    w = lambda f, t, **k: when(dict(id=1, **{"for": f}, **k), t)
    # Christmas just went by: the next one is a year off, not due again
    x = w("christmas", today)
    assert x["date"] == "2027-12-25" and x["state"] == "later", x
    assert w("christmas", D(2026, 12, 4))["state"] == "due" and w("christmas", D(2026, 12, 3))["state"] == "later"
    assert w("christmas", D(2026, 12, 25))["days"] == 0 and w("christmas", D(2026, 12, 25))["state"] == "due"
    # a lead of its own
    assert w("christmas", D(2026, 11, 25), lead=30)["state"] == "due"
    # one year only, and a one-off date: past once gone by, never due again
    assert w("thanksgiving 2027", today)["state"] == "later" and w("thanksgiving 2027", D(2027, 11, 5))["state"] == "due"
    assert w("thanksgiving 2027", D(2027, 11, 26))["state"] == "past"
    assert w("thanksgiving 2026", today)["state"] == "past" and w("2026-11-26", today)["state"] == "past"
    assert w("2027-01-10", today)["state"] == "due" and w("2027-01-10", today)["days"] == 14
    assert when(dict(id=1), today) is None and when(dict(id=1, **{"for": "nonsense"}), today) is None
    # due(): soonest first, never a used or dropped idea
    ideas = [dict(id=1, title="A", status="new", **{"for": "2027-01-10"}),
             dict(id=2, title="B", status="next", **{"for": "new-year"}),
             dict(id=3, title="C", status="used", **{"for": "new-year"}),
             dict(id=4, title="D", status="dropped", **{"for": "new-year"}),
             dict(id=5, title="E", status="maybe", **{"for": "halloween"})]
    assert [i["id"] for i, _ in due(ideas, today)] == [2, 1]
    assert due_line(ideas[1], when(ideas[1], today)) == "B is for New Year, in 5 days (Jan 1, 2027): a quick one could still make it"
    assert when_text(when(ideas[0], today)) == "in 2 weeks" and when(ideas[0], today)["label"] == "Jan 10, 2027"
    assert when_text(when(ideas[1], D(2027, 1, 1))) == "today (Jan 1, 2027)"
    assert when_text(when(dict(id=1, **{"for": "2026-12-20"}), today)) == "7 days ago"
    print("ideas dates: ok")


def check_card():
    """python tools/ideas.py --check: the pitch card on a small sample ideas.json in a temp folder (never the
    user's my-notes/ideas.json)."""
    import shutil
    import tempfile
    global PATH, LEDGER
    keep = PATH, LEDGER
    force = dict(_ST.LABS_FORCE)
    _ST.LABS_FORCE["story_rubrics"] = True
    tmp = tempfile.mkdtemp(prefix="ideas_check_")
    PATH, LEDGER = os.path.join(tmp, "ideas.json"), os.path.join(tmp, "video-ledger.md")
    try:
        json.dump([
            dict(id=1, title="Short and new", rule="In this town, skip a chore and the chore does you.",
                 status="new", created="2026-12-01"),
            dict(id=2, title="Too long", rule="In this town, the fire drill is a real dragon, and anyone still "
                 "standing gets carried off.", status="maybe", created="2026-12-02"),
            dict(id=3, title="Seen online", rule="In this town, lost kids end up in lost and found.", status="new",
                 created="2026-12-03", refs=[dict(url="https://example.com/a", title="a look-alike")]),
            dict(id=4, title="Dropped one", rule="", status="dropped", created="2026-12-04"),
        ], open(PATH, "w", encoding="utf8"))
        cards = lambda: {i["id"]: card(i, load(), []) for i in load()}
        c = cards()
        assert c[1]["version"] == 2
        # the two worked-out gates
        assert rule_words("In this town, skip a chore and the chore does you.") == 8, "the opening isn't counted"
        assert rule_words("In this world: you're out. More words here.") == 2, "only the first sentence counts"
        assert rule_words("Skip a chore and the chore does you") == 8
        assert c[1]["gates"]["short"]["v"] == "pass" and c[2]["gates"]["short"]["v"] == "fail", c[2]["gates"]
        assert c[1]["gates"]["new"]["v"] == "pass" and c[3]["gates"]["new"]["v"] == "check", c[3]["gates"]
        assert c[4]["gates"]["short"]["v"] == "check", "no rule: not checked yet"
        assert set(c[1]["gates"]) == {"new", "short"} and c[1]["passed"], "building is never a gate"
        assert c[1]["needs"] is None
        # scoring, the total worked out, re-scoring, clearing
        set_score(1, 1, 2, "one picture", by="agent")
        set_score(1, 2, 1, by="agent")
        c = cards()[1]
        assert c["total"] == 3 and c["answered"] == 2 and not c["complete"] and c["guess"], c
        set_score(1, 2, 2, by="agent")
        assert cards()[1]["total"] == 4
        set_score(1, 2, None, by="agent")
        assert cards()[1]["answered"] == 1
        assert "total" not in load()[0]["score"]["1"], "the total is never stored"
        # a guess turning into the user's, and the user's winning
        for q, v in ((2, 1), (3, 2), (4, 1)):
            set_score(1, q, v, by="agent")
        set_needs(1, "a chore chart with a face", by="agent")
        c = cards()[1]
        assert c["complete"] and c["total"] == 6 and c["passed"] and c["guess"], c
        set_score(1, 4, 2)                                   # the user changes one
        try:
            set_score(1, 4, 0, by="agent")
            raise AssertionError("a guess overwrote the user's score")
        except ValueError:
            pass
        assert cards()[1]["score"]["4"] == dict(v=2, by="user", note="")
        confirm(1)
        c = cards()[1]
        assert not c["guess"] and c["total"] == 7 and c["needs"] == dict(v="a chore chart with a face", by="user"), c
        set_needs(1, "")                                     # nothing to build: still information, not a gate
        assert cards()[1]["needs"] == dict(v="", by="user") and cards()[1]["passed"]
        try:
            set_needs(1, "a lot", by="agent")
            raise AssertionError("a guess overwrote what the user said it needs")
        except ValueError:
            pass
        # an old card with the third gate "engine": its note reads as what it needs, and a fail no longer counts
        with open(PATH, encoding="utf8") as f:
            old = json.load(f)
        old[1].setdefault("gates", {})["engine"] = dict(v="fail", by="agent", note="a dragon and its nest")
        json.dump(old, open(PATH, "w", encoding="utf8"))
        c2 = cards()[2]
        assert c2["needs"] == dict(v="a dragon and its nest", by="agent") and "engine" not in c2["gates"], c2
        set_needs(2, "a dragon", by="agent")
        assert "engine" not in load()[1].get("gates", {}) and load()[1]["needs"]["v"] == "a dragon"
        # a judgement beats the worked-out gate, and "-" goes back to it
        set_gate(3, "new", "pass", "different idea", by="user")
        assert cards()[3]["gates"]["new"] == dict(v="pass", why="different idea", by="user")
        set_gate(3, "new", None)
        assert cards()[3]["gates"]["new"]["by"] == "auto"
        set_gate(2, "short", "pass")                         # the user says it's fine as it is
        assert cards()[2]["gates"]["short"]["v"] == "pass"
        # bad questions and values are refused
        for bad in (lambda: set_score(1, 5, 1), lambda: set_score(1, 0, 1), lambda: set_score(1, 1, 3),
                    lambda: set_gate(1, "nope", "pass"), lambda: set_gate(1, "new", "maybe"),
                    lambda: set_gate(1, "engine", "pass"), lambda: set_needs(1, 5),
                    lambda: set_score(99, 1, 1), lambda: set_score(1, 1, 1, by="robot")):
            try:
                bad()
                raise AssertionError("a bad score or gate was saved")
            except ValueError:
                pass
        # the garden: a scored, passed new idea is a bud; a failed gate stays a seed
        set_score(3, 1, 2); set_score(3, 2, 2); set_score(3, 3, 2); set_score(3, 4, 2)
        set_gate(3, "short", "fail", "too long")
        g = {p["id"]: p for p in garden(load(), cards=cards())["plants"]}
        assert g[1]["stage"] == "bud" and g[1]["score"] == 7 and not g[1]["failed"], g[1]
        assert g[3]["stage"] == "seed" and g[3]["failed"], g[3]
        assert g[2]["stage"] == "pot" and g[2]["score"] is None
        # sorting by score, and the filters the Ideas page uses
        c = cards()
        order = sorted(c, key=lambda k: -(c[k]["total"] if c[k]["complete"] else -1))
        assert order[:2] == [3, 1], order
        assert [k for k in c if not c[k]["answered"]] == [2, 4]
        assert [k for k in c if c[k]["failed"]] == [3]
    finally:
        PATH, LEDGER = keep
        shutil.rmtree(tmp, ignore_errors=True)
    print("ideas pitch card: ok")


def check_pitch():
    """python tools/ideas.py --check: the repeat check on real-looking rules, and the pitch lines on a temp
    ideas.json (never the user's)."""
    T = "In this town, "
    same_idea = [("stay awake past midnight and the Clock Man pulls you through the nearest clock.",
                  "stay awake past midnight and the Clock Man takes you."),
                 ("jump the gun and a cannon fires you out of town.", "jump the gun and a cannon fires you out of town."),
                 ("eat too much and you get bigger until you explode.", "eat too much and you pop like a balloon."),
                 ("hear your name and you fall flat.", "every time someone says your name, you fall over.")]
    same_rule = [("be awake when the church bell strikes twelve and the Grinner at your window takes you.",
                  "stay awake past midnight and the Clock Man takes you."),
                 ("anyone still in the corn maze at sundown becomes a scarecrow in it.",
                  "the maze walls move at dusk, trapping you for the Gatekeeper.")]
    different = [("the first foot through your door on New Year's Day moves in for the whole year.",
                  "everyone jumps in the frozen lake on New Year's Day, and the last one out is frozen."),
                 ("fall for a prank and you fall straight through the floor.",
                  "get mad and you hit the roof: you launch through it and stay up there."),
                 ("get picked as the goose and a giant goose carries you to its nest.",
                  "the kid picked last gets picked up by a giant, forever."),
                 ("skip a chore and the chore does you.", "copy someone three times and you turn into a monkey.")]
    for want, L in (("same idea", same_idea), ("same rule", same_rule), (None, different)):
        for a, b in L:
            how, shared = repeat(T + a, T + b)
            assert how == want, (want, how, sorted(shared), a, b)
            assert repeat(T + b, T + a)[0] == want, ("not symmetric", a, b)
    assert concepts("At sundown, the kids vanish") == {"dusk", "vanish"}, concepts("At sundown, the kids vanish")
    assert rule_parts(T + "say 'I'm bored' and you turn into a board.") == ("say 'I'm bored'", "you turn into a board.")
    assert rule_parts(T + "if you lie, your nose grows.")[0] == "you lie"
    import shutil
    import tempfile
    global PATH, LEDGER
    keep = PATH, LEDGER
    tmp = tempfile.mkdtemp(prefix="ideas_check_")
    PATH, LEDGER = os.path.join(tmp, "ideas.json"), os.path.join(tmp, "video-ledger.md")
    try:
        open(LEDGER, "w", encoding="utf8").write(
            "| date | name | hook |\n|---|---|---|\n"
            '| 2026-12-01 | dont_stay_up | "Don\'t Stay Up" - in this town, stay awake past midnight and the Clock Man '
            "takes you; he only comes through clocks | x | y |\n")
        ideas = add("Wide Awake", T + "be awake when the church bell strikes twelve and the Grinner takes you.",
                    first="I've never once been asleep at midnight.", frame="A bell tower at 11:59, a face at a window",
                    danger="my little sister, still up reading", why="a loved one at risk by 10 s", bogus="x")
        i = ideas[-1]
        assert i["first"].startswith("I've") and i["why"] == "a loved one at risk by 10 s" and "bogus" not in i
        add("Cannon", T + "jump the gun and a cannon fires you out of town.")
        ideas = add("Cannon again", T + "jump the gun and a cannon fires you out of town.")
        assert not any(k in ideas[-1] for k in FIELD_KEYS), "empty pitch lines aren't stored"
        update(1, danger="Dad, shoveling", frame="")
        i = load()[0]
        assert i["danger"] == "Dad, shoveling" and "frame" not in i, "an empty line removes it"
        update(1, why="x" * 999)
        assert len(load()[0]["why"]) == FIELD_MAX
        rows = ledger_rows()
        sim = similar(load()[0], load(), rows)
        assert [(s["kind"], s["how"]) for s in sim] == [("video", "same rule")], sim
        sim3 = similar(load()[2], load(), rows)
        assert sim3 and sim3[0]["how"] == "same idea" and sim3[0]["id"] == 2, sim3
        g = card(load()[0], load(), rows)["gates"]["new"]
        assert g["v"] == "check" and "same rule as the video dont_stay_up" in g["why"], g
        g = card(load()[2], load(), rows)["gates"]["new"]
        assert g["v"] == "check" and g["why"].startswith("the same idea as #2"), g
    finally:
        PATH, LEDGER = keep
        shutil.rmtree(tmp, ignore_errors=True)
    print("ideas repeats and pitch lines: ok")


def check_requests():
    """python tools/ideas.py --check: pitch requests on a temp folder (never the user's files)."""
    import shutil
    import tempfile
    global PATH, LEDGER, REQUESTS
    keep = PATH, LEDGER, REQUESTS
    tmp = tempfile.mkdtemp(prefix="ideas_req_")
    PATH, LEDGER, REQUESTS = (os.path.join(tmp, f) for f in ("ideas.json", "video-ledger.md", "pitch-requests.json"))
    try:
        assert remind_requests() == "" and load_requests() == []
        add("Hold That THOUGHT", "In this town, say 'hold that thought' and they freeze.")
        for bad in (dict(count=0), dict(count=11), dict(count=True), dict(count=2.0), dict(count="3"),
                     dict(count=3, like=99)):
            try:
                request_pitch(**bad)
                raise AssertionError("should refuse %s" % bad)
            except ValueError:
                pass
        r = request_pitch(3, "  winter  ", 1)
        assert r == dict(id=1, count=3, theme="winter", like=1, status="waiting", created=r["created"], ideas=[]), r
        assert request_text(r) == '3 pitches about "winter", riffing on #1 Hold That THOUGHT', request_text(r)
        t = remind_requests()
        assert "request #1: 3 pitches about \"winter\"" in t and "--request <n>" in t, t
        try:
            add("Nope", "In this town, x.", request=7)
            raise AssertionError("an unknown request is refused")
        except ValueError:
            pass
        assert len(load()) == 1, "a refused add saves nothing"
        add("Snow Day", "In this town, a snow day lasts until someone builds a snowman.", request=1)
        add("Ice Rink", "In this town, fall on the ice and you stay frozen.", request=1)
        assert load_requests()[0]["status"] == "waiting" and "2 of 3 saved so far" in remind_requests()
        ideas = add("Frost Bite", "In this town, Jack Frost bites anyone without a hat.", request=1)
        r = load_requests()[0]
        assert r["status"] == "done" and r["ideas"] == [2, 3, 4] and r.get("done"), r
        assert ideas[-1]["request"] == 1 and remind_requests() == ""
        set_request(1, "seen")
        r2 = request_pitch(5)
        assert r2["id"] == 2 and request_text(r2) == "5 pitches"
        set_request(2, "cancelled")
        assert remind_requests() == "" and [x["status"] for x in load_requests()] == ["seen", "cancelled"]
        r3, r4 = request_pitch(1), request_pitch(10)          # the ends of the range
        assert request_text(r3) == "1 pitch" and request_text(r4) == "10 pitches", (request_text(r3), request_text(r4))
        assert "request #3: 1 pitch (asked" in remind_requests(), remind_requests()
        set_request(3, "cancelled")
        set_request(4, "cancelled")
        try:
            set_request(9, "done")
            raise AssertionError("an unknown request is refused")
        except ValueError:
            pass
        open(REQUESTS, "w").write("{broken")
        assert load_requests() == [] and remind_requests() == "", "a broken file never breaks a session"
    finally:
        PATH, LEDGER, REQUESTS = keep
        shutil.rmtree(tmp, ignore_errors=True)
    print("ideas pitch requests: ok")


def check_stills():
    """python tools/ideas.py --check: where pitches come from (source, batch), the first-frame still recorded or
    missing (tools/idea_stills.py, no Blender), and "Make this" refusing to overwrite (tools/video_admin.py), on a
    temp project folder (never the user's files)."""
    import shutil
    import tempfile
    import idea_stills as IS
    import video_admin as VA
    global PATH, LEDGER, REQUESTS
    keep = PATH, LEDGER, REQUESTS
    root = tempfile.mkdtemp(prefix="ideas_still_")
    notes = os.path.join(root, "my-notes")
    os.makedirs(os.path.join(notes, IS.STILLS))
    os.makedirs(os.path.join(root, "bounce", "clips"))
    PATH, LEDGER, REQUESTS = (os.path.join(notes, f) for f in ("ideas.json", "video-ledger.md", "pitch-requests.json"))

    def refused(f, what):
        try:
            f()
        except ValueError:
            return
        raise AssertionError(what)
    try:
        # where it came from: the user's own, a requested pitch, an unrequested one, an old assistant one
        add("Mine", "In this town, socks run away.", source="you")
        r = request_pitch(2, "winter")
        add("Snow Day", "In this town, snow days never end.", request=r["id"], frame="A snowed-in school bus")
        add("Ice Rink", "In this town, fall on the ice and you freeze.", source="pitch")
        add("Old one", "In this town, x.")
        L = {i["id"]: i for i in load()}
        assert L[1]["source"] == "you" and "batch" not in L[1], L[1]
        assert L[2]["source"] == "pitch" and L[2]["batch"] == _now() and L[2]["request"] == r["id"], L[2]
        assert L[3]["source"] == "pitch" and L[3]["batch"] == _now() and "request" not in L[3], L[3]
        assert L[4]["source"] == "assistant" and "batch" not in L[4], "the old default is kept"
        refused(lambda: add("x", source="robot"), "an unknown source was saved")
        refused(lambda: add("x", source="you", request=r["id"]), "a request's pitch saved as the user's")
        assert len(load()) == 4 and load_requests()[0]["ideas"] == [2], "a refused add saves nothing"
        # the still's plan: checked, and what's missing found
        good = dict(cast={"me": "red", "sis": "mia"}, beats=[dict(set="school_front", place={"me": [0, 0, 0]},
                                                                  do=[dict(who="sis", do="face", face="shock")])])
        assert IS.validate(good) is good
        for bad in ([], dict(beats=[]), dict(cast={}, beats=[{}, {}]), dict(cast={}, beats=[dict(place={})]),
                    dict(cast={"me": ""}, beats=[dict(set="x")]), dict(cast={}, beats=[dict(set="x", text=" ")]),
                    dict(cast={}, beats=[dict(set="x", place={"bob": [0, 0, 0]})]),
                    dict(cast={}, beats=[dict(set="x", do="run")])):
            refused(lambda: IS.validate(bad), "a bad still plan passed: %r" % (bad,))
        cat = dict(sets={"school_front", "baseplate", "park"}, characters={"red", "mia"},
                   spec_ok=lambda kind, s: s.split(":")[0] in ("gatekeeper", "bench"))
        assert IS.missing(good, **cat) == []
        assert IS.missing(dict(good, beats=[dict(set="school_front_night")]), **cat) == [], "a set's own variant"
        odd = dict(cast={"me": "red", "gran": "grandma"}, beats=[dict(
            set="dragon_nest", avatars={"me": "grandma"}, turkeys=[dict(id="d", style="dragon2")],
            props=[dict(prop="bench:red"), dict(prop="egg_pile")])])
        assert IS.missing(odd, **cat) == ["the set dragon_nest", "the character grandma", "the creature dragon2",
                                          "the prop egg_pile"], IS.missing(odd, **cat)
        # the states the card shows: no plan, a plan not drawn, ready, out of date, missing, broken
        info = lambda n: IS.info(next(i for i in load() if i["id"] == n))
        assert info(2)["state"] == "none"
        refused(lambda: IS.render(2), "a still without a plan")
        refused(lambda: IS.render(99), "a still for an unknown idea")
        json.dump(good, open(IS.plan_path(2), "w", encoding="utf8"))
        assert info(2)["state"] == "plan" and IS.todo() == [2]
        open(IS.jpg_path(2), "wb").write(b"jpg")
        h = IS._hash(good)
        set_still(2, dict(v="ready", file="idea_stills/2.jpg", plan=h, at="now", junk=1))
        assert "junk" not in load()[1]["still"] and info(2)["state"] == "ready" and IS.todo() == [] and IS.todo(force=True) == [2]
        json.dump(dict(good, hook="SNOW"), open(IS.plan_path(2), "w", encoding="utf8"))
        assert info(2)["state"] == "stale" and IS.todo() == [2], "a changed plan makes the still out of date"
        for bad in ("x", dict(v="maybe"), dict(v="ready", file="../x.jpg"), dict(v="missing", missing=[]),
                    dict(v="missing", missing=[3])):
            refused(lambda: set_still(2, bad), "a bad still was recorded: %r" % (bad,))
        refused(lambda: set_still(99, None), "a still on an unknown idea")
        # a set that doesn't exist: no Blender, the still skipped, what's missing saved (and the To build guess)
        json.dump(dict(cast={"me": "red"}, beats=[dict(set="zz_no_such_set")]), open(IS.plan_path(3), "w"))
        out = []
        s = IS.render(3, log=out.append)
        assert s["state"] == "missing" and s["missing"] == ["the set zz_no_such_set"], s
        assert load()[2]["still"]["v"] == "missing" and "needs the set zz_no_such_set first" in out[0], out
        assert 3 not in IS.todo(), "a still that can't draw yet isn't offered again"
        assert 3 in IS.todo(sets={"zz_no_such_set"}, characters={"red"}), "once it's built, it is"
        assert 3 in IS.todo(force=True)
        assert load()[2]["needs"] == dict(v="set zz_no_such_set", by="agent"), load()[2].get("needs")
        set_needs(3, "a dragon", by="user")
        IS.render(3, log=out.append)
        assert load()[2]["needs"] == dict(v="a dragon", by="user"), "the still never overwrites the user's To build"
        open(IS.plan_path(4), "w").write("{broken")
        assert info(4)["state"] == "bad" and "isn't valid JSON" in info(4)["error"]
        refused(lambda: IS.render(4), "a broken plan was drawn")
        # Make this: the script and plan seeds, and never over an existing video
        assert VA.idea_script(dict(first=" In this town,  snow\nstays. ", rule="r")) == "In this town, snow stays."
        assert VA.idea_script(dict(rule="The rule."), dict(beats=[dict(text="Beat words.")])) == "Beat words."
        assert VA.idea_script(dict(rule="The rule.")) == "The rule." and VA.idea_script({}) == ""
        sk = dict(cast={}, beats=[dict(text="In this town, snow stays.", set="baseplate", place={}, do=[]),
                                  dict(text="Then more.", set="baseplate", place={}, do=[])])
        sp = dict(cast={"me": "red"}, hook="SNOW", beats=[dict(text="other words", set="school_front", place={"me": [1, 2, 3]})])
        p = VA.seed_plan(sk, sp)
        assert p["cast"] == {"me": "red"} and p["hook"] == "SNOW" and p["beats"][0]["set"] == "school_front"
        assert p["beats"][0]["text"] == "In this town, snow stays." and p["beats"][1]["text"] == "Then more."
        assert sk["beats"][0]["set"] == "baseplate", "the skeleton isn't changed in place"
        os.makedirs(os.path.join(root, "bounce", "clips", "snow_day"))
        open(os.path.join(root, "bounce", "clips", "snow_day", "script.txt"), "w").write("theirs")
        refused(lambda: VA.make_from_idea(root, 2), "Make this over an existing video folder")
        refused(lambda: VA.make_from_idea(root, 2, "snow_day"), "Make this over an existing video folder")
        assert open(os.path.join(root, "bounce", "clips", "snow_day", "script.txt")).read() == "theirs"
        for bad in ((99, None), ("2", None), (True, None), (2, ""), (2, "Bad Name"), (2, "../x")):
            refused(lambda: VA.make_from_idea(root, *bad), "Make this took %r" % (bad,))
        update(1, video="lost_socks", status="used")
        refused(lambda: VA.make_from_idea(root, 1, "socks_two"), "an idea made twice")
        assert load()[1]["status"] == "new" and "video" not in load()[1], "a refused Make this changes nothing"
    finally:
        PATH, LEDGER, REQUESTS = keep
        shutil.rmtree(root, ignore_errors=True)
    print("ideas stills and Make this: ok")


def check_sparks():
    """python tools/ideas.py --check: the Sparks inbox (#102) on a temp folder (never the user's files): add and
    list, grow (with the link back), link, drop and undo, a pitch request seeded by a spark, validation, and an old
    ideas.json with no sparks file at all."""
    import shutil
    import tempfile
    global PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS
    keep = PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS
    tmp = tempfile.mkdtemp(prefix="ideas_spark_")
    PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS = (os.path.join(tmp, f) for f in (
        "ideas.json", "video-ledger.md", "pitch-requests.json", "sparks.json", "spark_pics"))

    def refused(f, what):
        try:
            f()
        except ValueError:
            return
        raise AssertionError(what)
    try:
        # an old ideas.json (no sparks anywhere) and no sparks.json: everything reads as before
        old = [dict(id=1, title="Old one", rule="In this town, socks run away.", status="new", created="2026-01-01")]
        json.dump(old, open(PATH, "w", encoding="utf8"))
        assert load_sparks() == [] and load() == old and not os.path.exists(SPARKS)
        assert card(load()[0], load(), [])["gates"]["short"]["v"] == "pass"
        # add, with its date and time; one line, whitespace folded
        s1 = add_spark("  Mama\n Mouse?  ")
        assert s1 == dict(id=1, text="Mama Mouse?", created=s1["created"]) and s1["created"][:10] == _now(), s1
        s2 = add_spark("a town where the lunch lady is a dragon")
        s3 = add_spark("x" * SPARK_MAX)
        assert [s["id"] for s in load_sparks()] == [1, 2, 3] and spark_state(s2) == "open"
        for bad in ("", "   \n ", "x" * (SPARK_MAX + 1), None):
            refused(lambda: add_spark(bad), "a bad spark was saved: %r" % (bad,))
        assert len(load_sparks()) == 3, "a refused spark saves nothing"
        assert json.load(open(PATH, encoding="utf8")) == old, "a spark never touches ideas.json"
        # grow: the idea remembers the spark, the spark shows the idea; only once, only an open one
        add("Mama MOUSE", "In this town, the mice have a mama.", "from the spark", source="you", spark=1)
        assert load()[-1]["spark"] == 1 and get_spark(1)["grown"] == 2 and spark_state(get_spark(1)) == "grown"
        assert "grown into idea #2 Mama MOUSE" in spark_line(get_spark(1))
        refused(lambda: add("Again", spark=1), "a spark grew twice")
        refused(lambda: add("Nope", spark=99), "an unknown spark")
        assert len(load()) == 2, "a refused grow saves nothing"
        # link: a note on both sides; again is a no-op; unlink takes both off
        link_spark(2, 1)
        link_spark(2, 1)
        assert get_spark(2)["links"] == [1] and load()[0]["sparks"] == [2], (get_spark(2), load()[0])
        assert "linked to #1 Old one" in spark_line(get_spark(2))
        refused(lambda: link_spark(2, 99), "a link to an unknown idea")
        refused(lambda: link_spark(99, 1), "a link from an unknown spark")
        link_spark(2, 1, on=False)
        assert "links" not in get_spark(2) and "sparks" not in load()[0]
        link_spark(2, 1)
        # drop and undo
        drop_spark(3)
        assert spark_state(get_spark(3)) == "dropped" and get_spark(3)["dropped"]
        refused(lambda: add("From a dropped one", spark=3), "a dropped spark grew")
        drop_spark(3, back=True)
        assert spark_state(get_spark(3)) == "open" and "dropped" not in get_spark(3)
        refused(lambda: drop_spark(42), "dropped an unknown spark")
        # a pitch request seeded by a spark: its text is the theme (or the one given), and the pitches link to it
        r = request_pitch(2, spark=2)
        assert r["theme"] == "a town where the lunch lady is a dragon" and r["spark"] == 2, r
        assert request_text(r) == '2 pitches about "a town where the lunch lady is a dragon" (from spark #2)', request_text(r)
        r2 = request_pitch(1, "  school  ", spark=3)
        assert r2["theme"] == "school" and r2["spark"] == 3
        assert request_pitch(1, spark=3)["theme"] == "x" * SPARK_MAX, "the longest spark fits a theme whole"
        for bad in (dict(spark=99), dict(spark="2"), dict(spark=True)):
            refused(lambda: request_pitch(1, **bad), "a request from a bad spark: %r" % (bad,))
        assert "request #1: 2 pitches about" in remind_requests() and "(from spark #2)" in remind_requests()
        add("Dragon Lunch", "In this town, the lunch lady breathes fire.", request=r["id"])
        assert get_spark(2)["links"] == [1, 3] and load()[-1]["sparks"] == [2], "a spark's pitch goes with it"
        assert "pitched: request #1" in spark_line(get_spark(2))
        old_req = [x for x in load_requests() if x["id"] == r2["id"]][0]
        assert "spark" in old_req and "spark" not in request_pitch(1), "a plain request carries no spark"
        # delete for good: only a dropped spark, never one an idea grew from; its links and requests are cleared
        files = [open(f, encoding="utf8").read() for f in (PATH, REQUESTS, SPARKS)]
        refused(lambda: delete_spark(3), "deleted an open spark")
        refused(lambda: delete_spark(1), "deleted a grown spark")
        refused(lambda: delete_spark(99), "deleted an unknown spark")
        drop_spark(1)
        files[2] = open(SPARKS, encoding="utf8").read()
        refused(lambda: delete_spark(1), "deleted a dropped spark an idea grew from")
        assert [open(f, encoding="utf8").read() for f in (PATH, REQUESTS, SPARKS)] == files, "a refusal saves nothing"
        drop_spark(1, back=True)
        drop_spark(2)
        assert delete_spark(2)["text"] == "a town where the lunch lady is a dragon"
        assert [s["id"] for s in load_sparks()] == [1, 3], load_sparks()
        assert not any("sparks" in i for i in load()), "a deleted spark's links are cleared off the ideas"
        assert [x for x in load_requests() if x["id"] == r["id"]][0].get("spark") is None, "a request's spark cleared"
        assert [x for x in load_requests() if x["id"] == r2["id"]][0]["spark"] == 3, "other requests keep theirs"
        assert load()[1]["spark"] == 1 and get_spark(1)["grown"] == 2, "a grown spark is untouched"
        refused(lambda: delete_spark(2), "deleted a spark twice")
        # an idea grown from a spark that's since deleted, and a deleted idea: nothing breaks
        delete(2)
        assert "grown into idea #2 (deleted)" in spark_line(get_spark(1))
        drop_spark(1)
        delete_spark(1)                          # its idea is gone, so nothing holds it any more
        assert [s["id"] for s in load_sparks()] == [3]
        # pin (#102): an open spark goes to the top of the list, newest or oldest first; only an open one
        for t in ("pin a", "pin b", "pin c"):
            add_spark(t)
        ids = [s["id"] for s in load_sparks() if s["text"].startswith("pin ")]
        assert [s["id"] for s in sparks_in_order(load_sparks())][:1] == [ids[-1]], "newest first"
        pin_spark(ids[0])
        first = get_spark(ids[0])["pinned"]
        pin_spark(ids[0])
        assert get_spark(ids[0])["pinned"] == first, "pinning twice keeps the first time"
        assert [s["id"] for s in sparks_in_order(load_sparks())][:2] == [ids[0], ids[2]], sparks_in_order(load_sparks())
        assert [s["id"] for s in sparks_in_order(load_sparks(), oldest=True)][:2] == [ids[0], 3], "oldest first, pin on top"
        drop_spark(ids[0])
        assert sparks_in_order(load_sparks())[0]["id"] == ids[2], "a dropped spark's pin doesn't count"
        refused(lambda: pin_spark(ids[0]), "pinned a dropped spark")
        refused(lambda: pin_spark(99), "pinned an unknown spark")
        drop_spark(ids[0], back=True)
        assert sparks_in_order(load_sparks())[0]["id"] == ids[0], "back: the pin counts again"
        pin_spark(ids[0], on=False)
        assert "pinned" not in get_spark(ids[0]) and sparks_in_order(load_sparks())[0]["id"] == ids[2]
        pin_spark(ids[0], on=False)                  # unpinning an unpinned one is fine
        # sort (#102): `ideas sparks` newest first, --oldest oldest first, the pinned one on top either way
        import contextlib
        import io
        pin_spark(ids[1])

        def listed(*a):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main(["sparks", *a])
            return [int(m) for m in re.findall(r"^  (?:\[pinned\] )?#(\d+) ", out.getvalue(), re.M)]
        assert listed() == [ids[1], ids[2], ids[0], 3], listed()
        assert listed("--oldest") == [ids[1], 3, ids[0], ids[2]], listed("--oldest")
        pin_spark(ids[1], on=False)
        assert listed("--oldest") == [3] + ids, listed("--oldest")
        for n in ids:
            drop_spark(n)
            delete_spark(n)
        # merge (#102): two duplicates into one; whatever pointed at the other points at the kept one
        a = add_spark("Mama Mouse?")["id"]
        b = add_spark("mama mouse, again")["id"]
        pin_spark(b)                                 # pinned while open; it grows next
        nid = add("Mouse mom", "In this town, mice have mums.", source="you", spark=b)[-1]["id"]
        link_spark(b, 1)
        link_spark(a, 1)
        rq = request_pitch(1, spark=b)
        drop_spark(a)
        long_ = add_spark("y" * SPARK_MAX)["id"]
        files = [open(f, encoding="utf8").read() for f in (PATH, REQUESTS, SPARKS)]
        for bad in ((a, a), (a, 99), (99, a), (a, True), ("1", b)):
            refused(lambda: merge_sparks(*bad), "a bad merge: %r" % (bad,))
        refused(lambda: merge_sparks(a, b, "both"), "a merge that keeps neither text")
        refused(lambda: merge_sparks(a, long_, "join"), "joined past SPARK_MAX")
        assert [open(f, encoding="utf8").read() for f in (PATH, REQUESTS, SPARKS)] == files, "a refused merge saves nothing"
        k = merge_sparks(a, b, "join")
        assert k["text"] == "Mama Mouse? / mama mouse, again", k
        assert b not in [s["id"] for s in load_sparks()], "the other one is gone"
        k = get_spark(a)
        assert k["grown"] == nid and spark_state(k) == "grown" and "dropped" not in k and k.get("pinned"), k
        assert [i for i in load() if i["id"] == nid][0]["spark"] == a, "the idea that grew from the other points here"
        assert [i for i in load() if i["id"] == 1][0]["sparks"] == [a], "an idea linked to both keeps one link"
        assert k["links"] == [1] and [x for x in load_requests() if x["id"] == rq["id"]][0]["spark"] == a
        assert k["merged"] == [dict(id=b, text="mama mouse, again", created=k["merged"][0]["created"])], k
        c = add_spark("mouse mother")["id"]
        add("Mouse mother", source="you", spark=c)
        refused(lambda: merge_sparks(a, c), "merged two sparks that both grew")
        refused(lambda: merge_sparks(c, a), "merged two sparks that both grew (the other way)")
        d, e = add_spark("dupe d")["id"], add_spark("dupe e")["id"]
        drop_spark(d)
        drop_spark(e)
        assert merge_sparks(d, e, "other")["text"] == "dupe e" and spark_state(get_spark(d)) == "dropped", \
            "the other's text; dropped when both were"
        merge_sparks(d, long_)
        assert get_spark(d)["text"] == "dupe e" and spark_state(get_spark(d)) == "open", "open when either was"
        assert [m["id"] for m in get_spark(d)["merged"]] == [e, long_], get_spark(d)["merged"]
        # pictures (#102): png / jpg / gif / webp by their bytes, saved under a name made here, inside SPARK_PICS only
        PNG, JPG, GIF = b"\x89PNG\r\n\x1a\n" + b"\0" * 32, b"\xff\xd8\xff\xe0" + b"\0" * 32, b"GIF89a" + b"\0" * 32
        WEBP = b"RIFF\x20\0\0\0WEBPVP8 " + b"\0" * 32
        p1 = add_spark("bubble face")["id"]
        s = add_spark_pic(p1, PNG, "C:\\Users\\me\\Pictures\\bubble <face>.png")
        f1 = s["pics"][0]["file"]
        assert PIC_NAME_RE.match(f1) and f1.endswith(".png") and s["pics"][0]["name"] == "bubble face.png", s
        assert os.path.dirname(spark_pic_path(f1)) == os.path.realpath(SPARK_PICS)
        assert open(spark_pic_path(f1), "rb").read() == PNG
        for data in (JPG, GIF, WEBP):
            add_spark_pic(p1, data, "../../evil.%s" % pic_kind(data))
        pics = get_spark(p1)["pics"]
        assert [p["file"].rsplit(".", 1)[1] for p in pics] == ["png", "jpg", "gif", "webp"], pics
        assert all(p["name"].startswith("evil.") for p in pics[1:]), "a name is only a label, never a path"
        before = open(SPARKS, encoding="utf8").read()
        for bad in (b"", b"not a picture at all", b"<svg xmlns='http://www.w3.org/2000/svg'/>", None,
                    PNG + b"\0" * PIC_MAX):
            refused(lambda: add_spark_pic(p1, bad, "x.png"), "a bad picture was saved: %r" % (bad[:12] if bad else bad,))
        refused(lambda: add_spark_pic(99, PNG), "a picture on an unknown spark")
        assert open(SPARKS, encoding="utf8").read() == before and len(os.listdir(SPARK_PICS)) == 4, "refused: nothing saved"
        for bad in ("../sparks.json", "..\\sparks.json", "0123456789abcdef.exe", "0123456789abcdef.png",
                    os.path.join(SPARK_PICS, f1), "/" + f1, f1.upper(), None, 5):
            assert spark_pic_path(bad) is None, "served a picture from %r" % (bad,)
        while len(get_spark(p1)["pics"]) < PICS_MAX:
            add_spark_pic(p1, PNG)
        refused(lambda: add_spark_pic(p1, PNG), "more than PICS_MAX pictures")
        extra = [p["file"] for p in get_spark(p1)["pics"][4:]]
        for f in extra:
            remove_spark_pic(p1, f)
        assert not any(spark_pic_path(f) for f in extra) and len(get_spark(p1)["pics"]) == 4, "taken off and deleted"
        f2 = get_spark(p1)["pics"][1]["file"]
        remove_spark_pic(p1, 2)
        assert spark_pic_path(f2) is None and [p["file"] for p in get_spark(p1)["pics"]][0] == f1
        refused(lambda: remove_spark_pic(p1, 99), "took off a picture it doesn't have")
        refused(lambda: remove_spark_pic(p1, "0123456789abcdef.png"), "took off an unknown picture")
        img = os.path.join(tmp, "my sketch.png")
        open(img, "wb").write(PNG)
        with contextlib.redirect_stdout(io.StringIO()):
            main(["spark", "pic", str(p1), img])
        assert get_spark(p1)["pics"][-1]["name"] == "my sketch.png" and len(get_spark(p1)["pics"]) == 4
        assert "4 pictures" in spark_line(get_spark(p1))
        # merging moves the pictures (the files stay); deleting for good deletes them
        p2 = add_spark("bubble face, again")["id"]
        add_spark_pic(p2, GIF, "again.gif")
        g = get_spark(p2)["pics"][0]["file"]
        merge_sparks(p1, p2)
        assert get_spark(p1)["pics"][-1]["file"] == g and spark_pic_path(g), "merged: the other's picture moved"
        files = [p["file"] for p in get_spark(p1)["pics"]]
        drop_spark(p1)
        delete_spark(p1)
        assert not any(spark_pic_path(f) for f in files) and os.listdir(SPARK_PICS) == [], os.listdir(SPARK_PICS)
        open(SPARKS, "w").write("{broken")
        assert load_sparks() == [], "a broken sparks.json reads as empty"
        json.dump({"not": "a list"}, open(SPARKS, "w"))
        assert load_sparks() == []
    finally:
        PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS = keep
        shutil.rmtree(tmp, ignore_errors=True)
    # the Ideas page's Sparks section (tools/dash/ideas.js; no browser here, so its markup): the fold is a button in
    # the heading with aria-expanded / aria-controls, remembered, and the quick box keeps its label (#25)
    js = open(os.path.join(ROOT, "tools", "dash", "ideas.js"), encoding="utf8").read()
    for bit in ('id="ispfold"', 'aria-expanded="${!sparkFold}"', 'aria-controls="ispbody"', '<div id="ispbody"',
                'store.get("sparksFold")', 'aria-labelledby="isph"', 'aria-label="New spark (Enter saves it)"',
                'store.get("sparkSort")', 'data-sppin=', 'data-spmerge=', "askSure("):
        assert bit in js, "the Sparks section lost " + bit
    print("ideas sparks: ok")


def check_links():
    """python tools/ideas.py --check: links between ideas (#102 step 2) on a temp folder (never the user's files):
    saved once and shown on both ends, the user's links win over guesses, a no is remembered, the backlog's own links
    are only suggestions (a request's like, a grown spark, the repeat check's same rule) until the user says yes,
    deleting an idea takes its links, and an ideas.json from before links reads (and lists) as it did."""
    import contextlib
    import io
    import shutil
    import tempfile
    global PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS
    keep = PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS
    tmp = tempfile.mkdtemp(prefix="ideas_links_")
    PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS = (os.path.join(tmp, f) for f in (
        "ideas.json", "video-ledger.md", "pitch-requests.json", "sparks.json", "spark_pics"))

    def refused(f, what):
        try:
            f()
        except ValueError:
            return
        raise AssertionError(what)

    def files():
        return [open(f, encoding="utf8").read() if os.path.exists(f) else None for f in (PATH, REQUESTS, SPARKS)]

    def cli(*a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(list(a))
        return out.getvalue()
    try:
        # an ideas.json from before links: reads, lists and suggests nothing new; nothing is written by reading
        old = [dict(id=1, title="Snow Day", rule="In this town, snow falls upward.", status="new", created="2026-01-01"),
               dict(id=2, title="Corn Maze", rule="In this town, anyone still in the corn maze at sundown becomes a "
                    "scarecrow in it.", status="maybe", created="2026-01-02"),
               dict(id=3, title="Moving Maze", rule="In this town, the maze walls move at dusk, trapping you for the "
                    "Gatekeeper.", status="new", created="2026-01-03")]
        json.dump(old, open(PATH, "w", encoding="utf8"))
        before = files()
        assert idea_links(1, load()) == [] and "links:" not in cli()
        sug = link_suggestions(load(), rows=[])
        assert [(s["a"], s["b"], s["kind"], s["src"]) for s in sug] == [(2, 3, "rule", "repeat")], sug
        cli("links")
        assert files() == before, "listing and suggesting never write"
        # saved once (on the idea it reads from), shown on both ends in each end's words
        assert link(2, 1, "riff", "both cold") == "added"
        assert "links" not in load()[0] and load()[1]["links"][0]["to"] == 1, "saved once, on #2"
        a, b = idea_links(2, load()), idea_links(1, load())
        assert [(d["id"], d["label"], d["note"], d["by"], d["out"]) for d in a] == [(1, "riffs on", "both cold", "user", True)], a
        assert [(d["id"], d["label"], d["out"]) for d in b] == [(2, "riffed on by", False)], b
        assert link(2, 1, "riff") == "same" and link(2, 1, "riff", "both  wintry ") == "changed"
        assert idea_links(1, load())[0]["note"] == "both wintry", "saying it again changes the note"
        refused(lambda: link(1, 2, "riff"), "a one-way link saved both ways")
        refused(lambda: link(1, 1, "rule"), "an idea linked to itself")
        refused(lambda: link(1, 99, "rule"), "a link to an unknown idea")
        refused(lambda: link(1, 2, "cousin"), "an unknown kind")
        refused(lambda: link(1, True, "rule"), "a bool for an idea")
        refused(lambda: link(1, 2, "rule", "x" * (LINK_NOTE_MAX + 1)), "a note too long")
        assert link_kind("same-rule") == "rule" and link_kind("Riffs-On") == "riff"
        # a two-way kind is the same link either way round; another kind between the same two is its own link
        assert link(3, 1, "setting") == "added" and link(1, 3, "same-setting") == "same"
        assert [d["label"] for d in idea_links(1, load())] == ["riffed on by", "same setting as"]
        assert [d["label"] for d in idea_links(3, load())] == ["same setting as"]
        # the user's always win: a guess never changes, takes off or brings back what the user said
        assert link(2, 1, "riff", "the agent's note", by="agent") == "kept"
        assert idea_links(2, load())[0]["note"] == "both wintry" and idea_links(2, load())[0]["by"] == "user"
        refused(lambda: unlink(2, 1, by="agent"), "a guess took off the user's link")
        assert link(1, 2, "note", "maybe", by="agent") == "added" and [d["by"] for d in idea_links(1, load()) if d["kind"] == "note"] == ["agent"]
        assert link(2, 1, "note", by="user") == "changed" and [d["by"] for d in idea_links(1, load()) if d["kind"] == "note"] == ["user"], \
            "the user keeps a guess: it's theirs"
        assert unlink(1, 2, "note") == 1, "the user takes a link off"
        refused(lambda: link(1, 2, "note", by="agent"), "a guess came back after the user's no")
        assert load()[0]["no_links"] == [dict(to=2, kind="note")], load()[0]
        assert link(2, 1, "note", "after all") == "added" and "no_links" not in load()[0], "the user's yes forgets the no"
        assert unlink(2, 1, "note", by="user") == 1
        # suggestions: the repeat check's same rule, until the user says yes (it's then a link) or no (gone for good)
        assert [(s["a"], s["b"], s["kind"]) for s in link_suggestions(load(), rows=[])] == [(2, 3, "rule")]
        assert link(3, 2, "rule", src="repeat") == "added"
        assert link_suggestions(load(), rows=[]) == [], "a suggestion said yes to is a link, not a suggestion"
        assert idea_links(2, load())[-1]["src"] == "repeat"
        assert unlink(2, 3) == 1 and link_suggestions(load(), rows=[]) == [], "taken off: not suggested again"
        # turning a suggestion down with nothing saved is a no all the same
        json.dump(old, open(PATH, "w", encoding="utf8"))
        assert unlink(3, 2, "rule") == 0 and link_suggestions(load(), rows=[]) == []
        # a request's like: a pitch for it riffs on that idea (a guess, saved); an older one is only suggested
        json.dump(old, open(PATH, "w", encoding="utf8"))
        unlink(2, 3, "rule")
        r = request_pitch(1, "winter", like=1)
        add("Snow Night", "In this town, it snows at bedtime.", request=r["id"])
        L = idea_links(4, load())
        assert [(d["id"], d["kind"], d["by"], d["src"]) for d in L] == [(1, "riff", "agent", "like")], L
        assert "riffs on #1 Snow Day (guess)" in cli("links", "4")
        ideas = load()
        ideas[-1].pop("links")                       # as if it was saved before links existed
        _save(ideas)
        assert [(s["a"], s["b"], s["kind"]) for s in link_suggestions(load(), rows=[]) if s["src"] == "like"] \
            == [(4, 1, "riff")]
        assert "links to check" in cli("links") and re.search(r"\d+ links? to check", cli())
        # a spark: an idea grown from it grew out of the ideas the spark went with (a suggestion)
        s = add_spark("snow that falls up at night")
        link_spark(s["id"], 2)
        add("Up Snow", "In this town, snow falls up at night.", source="you", spark=s["id"])
        assert (5, 2, "grew", "spark") in [(x["a"], x["b"], x["kind"], x["src"]) for x in link_suggestions(load(), rows=[])]
        # the command line: a guess unless --you; usage on anything else
        assert "linked (a guess" in cli("link", "5", "grew", "2")
        assert idea_links(5, load())[0]["by"] == "agent"
        assert "saved" in cli("link", "#5", "grew-out-of", "#2", "it really did", "--you")
        assert idea_links(5, load())[0]["by"] == "user" and idea_links(2, load())[0]["label"] == "grew into"
        assert "1 link taken off (won't be suggested again)" in cli("unlink", "5", "2", "--you")
        for bad in (["link", "5", "2"], ["link", "x", "rule", "2"], ["unlink", "5"], ["links", "abc"],
                    ["link", "5", "cousin", "2"], ["links", "99"]):
            try:
                cli(*bad)
            except SystemExit:
                continue
            raise AssertionError("ideas %s was taken" % " ".join(bad))
        # deleting an idea takes its links and no's off the others too
        link(5, 2, "setting")
        unlink(1, 5, "rule")
        delete(5)
        assert not any(x.get("to") == 5 for i in load() for f in ("links", "no_links") for x in i.get(f, [])), load()
        assert idea_links(2, load()) == []
        # a hand-edited or broken link is skipped, not a crash
        ideas = load()
        ideas[0]["links"] = [dict(to="2", kind="rule"), dict(to=2, kind="cousin"), "nope", dict(to=77, kind="rule")]
        _save(ideas)
        assert idea_links(1, load()) == [] and isinstance(link_suggestions(load(), rows=[]), list)
    finally:
        PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS = keep
        shutil.rmtree(tmp, ignore_errors=True)
    js = open(os.path.join(ROOT, "tools", "dash", "ideas.js"), encoding="utf8").read()
    for bit in ("data-lgo=", "data-lyes=", "data-lno=", "data-lx=", "data-lkeep=", "data-ladd=", 'aria-label="Link kind'):
        assert bit in js, "the Ideas card's links lost " + bit
    print("ideas links: ok")


def check_labs():
    """python tools/ideas.py --check: Labs (#107) on a temp folder (never the user's files or settings.json): a fresh
    install has Sparks and links off and its commands say so without saving anything; an install that already has
    sparks or links reads as on until the user chooses; turning it off and on again changes no data; a promoted
    feature (out of settings.LABS) is always on; an old settings.json without "labs" (or a broken one) still loads."""
    import contextlib
    import io
    import shutil
    import tempfile
    global PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS
    keep = PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS
    st_keep = _ST.SETTINGS, _ST.NOTES, dict(_ST.LABS_FORCE)
    tmp = tempfile.mkdtemp(prefix="ideas_labs_")
    PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS = (os.path.join(tmp, f) for f in (
        "ideas.json", "video-ledger.md", "pitch-requests.json", "sparks.json", "spark_pics"))
    _ST.SETTINGS, _ST.NOTES = os.path.join(tmp, "settings.json"), tmp
    _ST.LABS_FORCE.clear()

    def files():
        return {f: open(os.path.join(tmp, f), encoding="utf8").read() for f in sorted(os.listdir(tmp))
                if f != "settings.json" and os.path.isfile(os.path.join(tmp, f))}

    def cli(*a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(list(a))
        return out.getvalue()

    def refused(*a):
        try:
            cli(*a)
        except SystemExit as e:
            assert "turned off" in str(e) and "python settings.py labs on sparks" in str(e), (a, e)
            return
        raise AssertionError("ideas %s ran with Sparks off" % " ".join(a))
    try:
        # a fresh install: everything in Labs is off, and says why
        assert set(_ST.LABS) >= {"sparks", "angles_apply", "nudge_apply"}
        assert [(x["key"], x["on"], x["why"]) for x in _ST.labs()] == [(k, False, "default") for k in _ST.LABS]
        _save([dict(id=1, title="Snow Day", rule="In this town, snow falls upward.", status="new", created="2026-01-01")])
        before = files()
        for a in (["sparks"], ["spark", "Mama Mouse?"], ["spark", "pin", "1"], ["links"], ["link", "1", "riff", "2"],
                  ["unlink", "1", "2"]):
            refused(*a)
        for f in (lambda: add("x", spark=1), lambda: request_pitch(1, spark=1)):
            try:
                f()
                raise AssertionError("a spark was used with Sparks off")
            except ValueError as e:
                assert "turned off" in str(e)
        assert files() == before, "a refused command saved something"
        assert "spark" not in cli() and not os.path.exists(SPARKS)
        # a pitch for a request that riffs on an idea: saved, but no link while it's off
        r = request_pitch(1, "", like=1)
        add("Snow Night", "In this town, snow falls at night.", request=r["id"])
        assert not any(i.get("links") for i in load()) and not sparks_on(), "an off feature started saving links"
        # an install that already has sparks (or links) reads as on until the user chooses; nothing is written for it
        json.dump([dict(id=1, text="Mama Mouse?", created="2026-01-01")], open(SPARKS, "w", encoding="utf8"))
        assert _ST.lab_state("sparks") == (True, "in use") and not os.path.exists(_ST.SETTINGS)
        os.remove(SPARKS)
        ideas = load()
        ideas[0]["links"] = [dict(to=2, kind="riff", note="", by="user", at="2026-01-02")]
        _save(ideas)
        assert _ST.lab_state("sparks") == (True, "in use"), "links alone count as in use"
        assert "riffs on #2" in cli("links", "1")
        data = files()
        # off, then on again: the data is untouched, the CLI hides it and then shows it again
        _ST.set_lab("sparks", False)
        assert _ST.lab_state("sparks") == (False, "saved") and json.load(open(_ST.SETTINGS)) == {"labs": {"sparks": False}}
        refused("links")
        assert "links:" not in cli() and files() == data, "turning Sparks off changed its data"
        assert idea_links(1, load()), "the links still load while it's off"
        _ST.set_lab("sparks", True)
        assert "riffs on #2" in cli("links", "1") and files() == data
        # one choice doesn't touch another key, or another feature's choice
        _ST.update({"level": "advanced"})
        _ST.set_lab("nudge_apply", True)
        assert json.load(open(_ST.SETTINGS)) == {"labs": {"sparks": True, "nudge_apply": True}, "level": "advanced"}
        assert _ST.lab("nudge_apply") and not _ST.lab("angles_apply")
        assert "nudge --apply" in _ST.off_text("nudge_apply") and "labs on nudge_apply" in _ST.off_text("nudge_apply")
        try:
            _ST.set_lab("nope", True)
            raise AssertionError("an unknown Labs feature was saved")
        except ValueError:
            pass
        # an old settings.json (no "labs"), or a broken "labs": the defaults
        json.dump({"level": "beginner"}, open(_ST.SETTINGS, "w"))
        assert _ST.lab_state("angles_apply") == (False, "default") and _ST.lab("sparks"), "in use again"
        json.dump({"labs": "yes", "level": "beginner"}, open(_ST.SETTINGS, "w"))
        assert _ST.lab_state("nudge_apply") == (False, "default")
        json.dump({"labs": {"nudge_apply": "on"}}, open(_ST.SETTINGS, "w"))
        assert _ST.lab_state("nudge_apply") == (False, "default"), "only true or false counts as a choice"
        # promoted: out of the list, always on, and an old saved "off" is ignored
        json.dump({"labs": {"sparks": False}}, open(_ST.SETTINGS, "w"))
        row = _ST.LABS.pop("sparks")
        try:
            assert _ST.lab_state("sparks") == (True, "promoted") and "sparks" not in [x["key"] for x in _ST.labs()]
            assert "riffs on #2" in cli("links", "1")
        finally:
            _ST.LABS["sparks"] = row
        assert not _ST.lab("sparks")
    finally:
        PATH, LEDGER, REQUESTS, SPARKS, SPARK_PICS = keep
        _ST.SETTINGS, _ST.NOTES = st_keep[:2]
        _ST.LABS_FORCE.clear()
        _ST.LABS_FORCE.update(st_keep[2])
        shutil.rmtree(tmp, ignore_errors=True)
    # the gates outside this file: the --apply commands, the Settings page and the Ideas page
    for path, bits in (("make_video.py", ('_lab_or_exit("nudge_apply")', '_lab_or_exit("angles_apply")')),
                       (os.path.join("bounce", "tools", "plan_nudge.py"), ('settings.lab("nudge_apply")',)),
                       (os.path.join("bounce", "tools", "plan_angles.py"), ('settings.lab("angles_apply")',)),
                       (os.path.join("tools", "dash", "settings.js"), ('"s-labs"', "data-lab=")),
                       (os.path.join("tools", "dash", "ideas.js"), ('labOn("sparks")', 'labBadge("sparks")'))):
        src = open(os.path.join(ROOT, path), encoding="utf8").read()
        for bit in bits:
            assert bit in src, "%s lost its Labs gate %s" % (path, bit)
    print("ideas labs: ok")


def main(argv):
    if argv and argv[0] == "--check":
        _ST.LABS_FORCE["sparks"] = True              # the checks below test Sparks and links themselves, on
        try:
            check_garden()
            check_dates()
            check_card()
            check_pitch()
            check_requests()
            check_stills()
            check_sparks()
            check_links()
        finally:
            _ST.LABS_FORCE.pop("sparks", None)
        check_labs()
        return
    if argv and argv[0] in ("score", "gate", "card", "confirm", "needs"):
        you = "--you" in argv
        a = [x for x in argv if x != "--you"]
        try:
            nid = int(a[1])
            if a[0] == "score" and len(a) >= 4:
                set_score(nid, int(a[2]), None if a[3] == "-" else int(a[3]), a[4] if len(a) > 4 else "",
                          by="user" if you else "agent")
            elif a[0] == "gate" and len(a) >= 4:
                set_gate(nid, a[2], None if a[3] == "-" else a[3], a[4] if len(a) > 4 else "",
                         by="user" if you else "agent")
            elif a[0] == "needs" and len(a) >= 3:
                set_needs(nid, None if a[2] == "-" else a[2], by="user" if you else "agent")
            elif a[0] == "confirm":
                confirm(nid)
            elif a[0] != "card":
                raise IndexError
        except (IndexError, ValueError) as e:
            raise SystemExit(str(e) if isinstance(e, ValueError) and str(e)[:1].isalpha() and "invalid" not in str(e)
                             else 'usage: make_video.py ideas score <id> <1-%d> <0|1|2|-> ["note"] [--you] | gate <id> '
                                  '<%s> <pass|fail|-> ["note"] [--you] | needs <id> "what to build"|- [--you] | '
                                  'card <id> | confirm <id>'
                                  % (len(IDEA_QUESTIONS), "|".join(GATE_KEYS)))
        ideas = load()
        i = next((x for x in ideas if x["id"] == nid), None)
        if i is None:
            raise SystemExit("no idea #%d" % nid)
        c = card(i, ideas, ledger_rows())
        print("#%d %s: %s" % (i["id"], i["title"], card_text(i, c)))
        for (k, g, _) in IDEA_GATES:
            x = c["gates"][k]
            print("  gate %-6s %-5s %s%s  (%s)" % (k, x["v"], g, " - " + x["why"] if x["why"] else "", x["by"]))
        nd = c["needs"]
        print("  needs: %s" % (("%s  (%s)" % (nd["v"] or "nothing to build", "guess" if nd["by"] == "agent" else "yours"))
                               if nd else "-"))
        for n, (q, labels) in enumerate(IDEA_RUBRICS[c["version"]], 1):
            x = c["score"].get(str(n))
            print("  %d. %-55s %s" % (n, q, "%d (%s)%s%s" % (x["v"], labels[x["v"]], " guess" if x["by"] == "agent"
                                                                  else "", " - " + x["note"] if x["note"] else "")
                                       if x else "-"))
        return
    if argv and argv[0] == "add":
        pos, fields, k, req, src, spk = [], {}, 1, None, "assistant", None
        while k < len(argv):                         # --first / --frame / --danger / --why "text", --request <n>
            if argv[k] == "--pitch":                 # a pitch of a batch nobody requested (#42): source "pitch"
                src, k = "pitch", k + 1
            elif argv[k] == "--spark" and k + 1 < len(argv):   # grown from a spark (#102)
                if not argv[k + 1].lstrip("#").isdigit():
                    raise SystemExit("--spark takes the spark's number (ideas sparks)")
                spk, k = int(argv[k + 1].lstrip("#")), k + 2
            elif argv[k] == "--request" and k + 1 < len(argv):
                if not argv[k + 1].isdigit():
                    raise SystemExit("--request takes the request's number (ideas requests)")
                req = int(argv[k + 1])
                k += 2
            elif argv[k].startswith("--") and argv[k][2:] in FIELD_KEYS + ["for"] and k + 1 < len(argv):
                fields[argv[k][2:]] = argv[k + 1]
                k += 2
            else:
                pos.append(argv[k])
                k += 1
        if not pos:
            raise SystemExit('usage: make_video.py ideas add "Title" "In this town, ..." ["notes"] '
                             + " ".join('[--%s "..."]' % f for f in FIELD_KEYS) + " [--request <n> | --pitch] [--spark <n>]")
        try:
            ideas = add(pos[0], pos[1] if len(pos) > 1 else "", pos[2] if len(pos) > 2 else "", source=src,
                        request=req, spark=spk, **fields)
        except ValueError as e:
            raise SystemExit(str(e))
        i = ideas[-1]
        print("added idea #%d %s" % (i["id"], i["title"]))
        if spk is not None:
            print("  grown from spark #%d" % spk)
        w = when(i)
        if w:
            print("  for %s, %s" % (w["label"], when_text(w)))
        if req is not None:
            r = next(x for x in load_requests() if x["id"] == req)
            print("  pitch request #%d: %d of %d saved%s" % (req, len(r["ideas"]), r["count"],
                                                            ", done" if r["status"] == "done" else ""))
            L = idea_links(i["id"], load())
            if L:
                print("  links: " + link_line(i["id"], L))
        missing = [f for f in FIELD_KEYS if not i.get(f)]
        if missing:
            print("  pitch lines still to fill in: %s (ideas edit %d <field> \"text\")" % (", ".join(missing), i["id"]))
        if i.get("source") == "pitch":
            print("  first-frame still: write my-notes/idea_stills/%d.plan.json (one beat staged from --frame), then "
                  "ideas still %d" % (i["id"], i["id"]))
        for s in similar(i, ideas):
            print("  REPEAT? %s %s %s (both: %s)" % (s["how"], s["kind"], s["name"], ", ".join(s["shared"])))
        return
    if argv and argv[0] == "still":                  # the first-frame still (#42): tools/idea_stills.py
        import idea_stills
        return idea_stills.main(argv[1:])
    if argv and argv[0] == "make":                   # "Make this" (#42): start the video from the idea
        import video_admin as VA
        if len(argv) < 2 or not argv[1].lstrip("#").isdigit():
            raise SystemExit("usage: make_video.py ideas make <id> [video_name]  (default: the title as a name)")
        nid = int(argv[1].lstrip("#"))
        try:
            r = VA.make_from_idea(ROOT, nid, argv[2] if len(argv) > 2 else None)
        except ValueError as e:
            raise SystemExit(str(e))
        print("started bounce/clips/%s/ from idea #%d (marked used)%s" % (
            r["name"], nid, "; plan.json beat 1 staged from its still's plan" if r["seeded"] else ""))
        return
    if argv and argv[0] == "pitch":                  # a pitch request, like the dashboard's Pitch me ideas button
        count, theme, like, spk, k = 3, "", None, None, 1
        try:
            while k < len(argv):
                if argv[k] == "--theme" and k + 1 < len(argv):
                    theme, k = argv[k + 1], k + 2
                elif argv[k] == "--like" and k + 1 < len(argv):
                    like, k = int(argv[k + 1].lstrip("#")), k + 2
                elif argv[k] == "--spark" and k + 1 < len(argv):   # seeded by a spark (#102): its text is the theme
                    spk, k = int(argv[k + 1].lstrip("#")), k + 2
                else:
                    count, k = int(argv[k]), k + 1
            r = request_pitch(count, theme, like, spk)
        except ValueError as e:
            raise SystemExit(str(e) if str(e)[:1].isalpha() and "invalid" not in str(e) else
                             'usage: make_video.py ideas pitch [%d-%d] [--theme "winter"] [--like <id>] [--spark <n>]'
                             % (REQ_MIN, REQ_MAX))
        print("pitch request #%d saved: %s" % (r["id"], request_text(r)))
        return
    if argv and argv[0] in ("sparks", "spark", "link", "unlink", "links") and not sparks_on():
        raise SystemExit(_ST.off_text("sparks"))     # Labs (#107): off, say so (nothing it saved is touched)
    if argv and argv[0] == "requests":
        if "--for-assistant" in argv:                # the session-start hook (.claude/settings.json)
            t = remind_requests()
            if t:
                print(t)
            return
        for flag, status in (("--done", "done"), ("--cancel", "cancelled"), ("--seen", "seen"), ("--reopen", "waiting")):
            if flag in argv:
                try:
                    r = set_request(int(argv[argv.index(flag) + 1].lstrip("#")), status)
                except (IndexError, ValueError) as e:
                    raise SystemExit(str(e) if isinstance(e, ValueError) and str(e)[:1].isalpha() and "invalid" not in str(e)
                                     else "usage: make_video.py ideas requests [--done|--cancel|--seen|--reopen <n>]")
                print("pitch request #%d: %s" % (r["id"], status))
                return
        L, ideas = load_requests(), load()
        if not L:
            print("no pitch requests (the Ideas page's Pitch me ideas button, or ideas pitch)")
        names = {i["id"]: i["title"] for i in ideas}
        for r in sorted(L, key=lambda x: -x["id"]):
            print("#%d [%s] %s, asked %s%s" % (r["id"], r["status"], request_text(r, ideas), r["created"],
                                               ", done %s" % r["done"] if r.get("done") else ""))
            for n in r["ideas"]:
                print("    #%d %s" % (n, names.get(n, "(deleted)")))
        return
    if argv and argv[0] == "sparks":                 # the Sparks inbox (#102)
        L, ideas, reqs = load_sparks(), load(), load_requests()
        shown = [s for s in L if "--all" in argv or spark_state(s) == "open"]
        if not shown:
            print('no %ssparks (ideas spark "a half-thought")' % ("" if "--all" in argv else "open "))
        for s in sparks_in_order(shown, oldest="--oldest" in argv):
            st = spark_state(s)
            print(("  [pinned] " if st == "open" and s.get("pinned") else "  " if st == "open" else "  [%s] " % st)
                  + spark_line(s, ideas, reqs))
        hidden = len(L) - len(shown)
        if hidden:
            print("(%d grown or dropped: ideas sparks --all)" % hidden)
        return
    if argv and argv[0] == "spark":
        a = argv[1:]
        try:
            if len(a) >= 2 and a[0] in ("drop", "back") and a[1].lstrip("#").isdigit():
                s = drop_spark(int(a[1].lstrip("#")), back=a[0] == "back")
                print("spark #%d %s" % (s["id"], "dropped (ideas spark back %d undoes it)" % s["id"]
                                        if a[0] == "drop" else "is back"))
            elif len(a) >= 3 and a[0] == "merge" and a[1].lstrip("#").isdigit() and a[2].lstrip("#").isdigit():
                how = "join" if "--join" in a else "other" if "--other-text" in a else "keep"
                s = merge_sparks(int(a[1].lstrip("#")), int(a[2].lstrip("#")), how)
                print("spark #%s merged into #%d (deleted): %s" % (a[2].lstrip("#"), s["id"], spark_line(s)))
            elif len(a) >= 3 and a[0] == "pic" and a[1].lstrip("#").isdigit():
                if not os.path.isfile(a[2]):
                    raise ValueError("no such file: %s" % a[2])
                if os.path.getsize(a[2]) > PIC_MAX:
                    raise ValueError("that picture is %.1f MB: %d MB at most" % (os.path.getsize(a[2]) / 1048576,
                                                                                PIC_MAX // 1048576))
                with open(a[2], "rb") as f:
                    s = add_spark_pic(int(a[1].lstrip("#")), f.read(), os.path.basename(a[2]))
                print("spark #%d: picture %d added (my-notes/spark_pics/%s)" % (s["id"], len(s["pics"]),
                                                                               s["pics"][-1]["file"]))
            elif len(a) >= 3 and a[0] == "unpic" and a[1].lstrip("#").isdigit():
                s = remove_spark_pic(int(a[1].lstrip("#")), int(a[2]) if a[2].isdigit() else a[2])
                print("spark #%d: picture taken off and deleted (%d left)" % (s["id"], len(s.get("pics", []))))
            elif len(a) >= 2 and a[0] in ("pin", "unpin") and a[1].lstrip("#").isdigit():
                s = pin_spark(int(a[1].lstrip("#")), on=a[0] == "pin")
                print("spark #%d %s" % (s["id"], "pinned to the top" if a[0] == "pin" else "unpinned"))
            elif len(a) >= 2 and a[0] == "delete" and a[1].lstrip("#").isdigit():
                s = delete_spark(int(a[1].lstrip("#")))
                print("spark #%d deleted for good: %s" % (s["id"], s["text"]))
            elif len(a) >= 3 and a[0] in ("link", "unlink") and a[1].lstrip("#").isdigit() and a[2].lstrip("#").isdigit():
                s = link_spark(int(a[1].lstrip("#")), int(a[2].lstrip("#")), on=a[0] == "link")
                print(spark_line(s))
            elif len(a) == 1:
                s = add_spark(a[0])
                print("saved spark #%d (%s): %s" % (s["id"], s["created"], s["text"]))
            else:
                raise SystemExit('usage: make_video.py ideas spark "text" | spark <drop|back|delete|pin|unpin> <n> | '
                                 'spark <link|unlink> <n> <idea id> | spark merge <keep> <other> [--join|--other-text] | '
                                 'spark pic <n> <file> | spark unpic <n> <k>')
        except ValueError as e:
            raise SystemExit(str(e))
        return
    if argv and argv[0] in ("link", "unlink", "links"):   # links between ideas (#102 step 2)
        you = "--you" in argv
        a = [x.lstrip("#") if x[:1] == "#" else x for x in argv if x != "--you"]
        kinds = ", ".join("%s (%s)" % (k, w) for k, w, _ in LINK_KINDS)
        try:
            if a[0] == "link" and len(a) in (4, 5) and a[1].isdigit() and a[3].isdigit():
                x, kind, y = int(a[1]), link_kind(a[2]), int(a[3])
                res = link(x, y, kind, a[4] if len(a) > 4 else "", by="user" if you else "agent")
                words = dict((k, w) for k, w, _ in LINK_KINDS)[kind]
                print("#%d %s #%d: %s" % (x, words, y, {
                    "added": "linked" + ("" if you else " (a guess: the user keeps it or takes it off on the Ideas page)"),
                    "changed": "saved", "same": "already linked",
                    "kept": "the user linked these already, kept as they left it"}[res]))
            elif a[0] == "unlink" and len(a) in (3, 4) and a[1].isdigit() and a[2].isdigit():
                n = unlink(int(a[1]), int(a[2]), a[3] if len(a) > 3 else None, by="user" if you else "agent")
                print("#%s and #%s: %s%s" % (a[1], a[2], "%d link%s taken off" % (n, "" if n == 1 else "s") if n
                                             else "no link taken off",
                                             " (won't be suggested again)" if you and (n or len(a) > 3) else ""))
            elif a[0] == "links" and len(a) <= 2 and (len(a) == 1 or a[1].isdigit()):
                ideas, rows = load(), ledger_rows()
                names = {i["id"]: i["title"] for i in ideas}
                one = int(a[1]) if len(a) == 2 else None
                if one is not None and one not in names:
                    raise ValueError("no idea #%d" % one)
                shown = [i for i in sorted(ideas, key=lambda i: i["id"]) if one is None or i["id"] == one]
                n = 0
                for i in shown:
                    L = [d for d in idea_links(i["id"], ideas) if one is not None or d["out"]]
                    if L:
                        n += len(L)
                        print("#%d %s: %s" % (i["id"], i["title"], link_line(i["id"], L)))
                if not n:
                    print("#%d %s has no links yet" % (one, names[one]) if one is not None else
                          "no links yet (ideas link <id> <kind> <id> [\"note\"]; kinds: %s)" % kinds)
                sug = [s for s in link_suggestions(ideas, rows=rows) if one is None or one in (s["a"], s["b"])]
                if sug:
                    words = dict((k, w) for k, w, _ in LINK_KINDS)
                    print("links to check (the user says yes or no on the Ideas page; never save one for them):")
                    for s in sug:
                        print("  #%d %s %s #%d %s  (%s)" % (s["a"], names[s["a"]], words[s["kind"]], s["b"],
                                                            names[s["b"]], s["why"]))
            else:
                raise IndexError
        except IndexError:
            raise SystemExit('usage: make_video.py ideas link <id> <kind> <id> ["note"] [--you] | unlink <id> <id> '
                             '[kind] [--you] | links [<id>]   (kinds: %s)' % kinds)
        except ValueError as e:
            raise SystemExit(str(e))
        return
    if argv and argv[0] == "dates":                  # saved for a date (#80), soonest first
        ideas, rows = load(), []
        for i in ideas:
            w = when(i)
            if w:
                rows.append((w["state"] == "past", w["days"], i, w))
        if not rows:
            print('no ideas saved for a date (ideas edit <id> for "thanksgiving")')
        for _past, _d, i, w in sorted(rows, key=lambda r: (r[0], r[1])):
            print("#%d [%s] %s: for %s, %s%s" % (i["id"], i["status"], i["title"], w["label"], when_text(w),
                                                  "" if i["status"] in ("used", "dropped") else
                                                  {"due": ": DUE, start it now", "past": ": gone by"}.get(w["state"], "")))
        return
    if argv and argv[0] == "edit":
        keys = ("title", "rule", "notes", "for", "lead") + tuple(FIELD_KEYS)
        if len(argv) < 4 or argv[2] not in keys or not argv[1].isdigit():
            raise SystemExit('usage: make_video.py ideas edit <id> <%s> "text" ("" clears a pitch line)' % "|".join(keys))
        nid = int(argv[1])
        if not any(i["id"] == nid for i in load()):
            raise SystemExit("no idea #%d" % nid)
        if argv[2] == "title" and not argv[3].strip():
            raise SystemExit("the title can't be empty")
        try:
            ideas = update(nid, **{argv[2]: argv[3]})
        except ValueError as e:
            raise SystemExit(str(e))
        print("idea #%d: %s saved" % (nid, argv[2]))
        if argv[2] in ("for", "lead"):
            w = when(next(i for i in ideas if i["id"] == nid))
            if w:
                print("  for %s, %s; due %d days before" % (w["label"], when_text(w), w["lead"]))
        return
    if argv and argv[0] == "set":
        if len(argv) < 3 or argv[2] not in STATUSES:
            raise SystemExit("usage: make_video.py ideas set <id> <%s> [video_name]" % "|".join(STATUSES))
        update(int(argv[1]), status=argv[2], **({"video": argv[3]} if len(argv) > 3 else {}))
        print("idea #%s -> %s" % (argv[1], argv[2]))
        return
    if argv and argv[0] == "ref":
        if len(argv) < 3:
            raise SystemExit('usage: make_video.py ideas ref <id> <url> ["title"]')
        try:
            add_ref(int(argv[1]), argv[2], argv[3] if len(argv) > 3 else "")
        except ValueError as e:
            raise SystemExit(str(e))
        print("idea #%s: ref added" % argv[1])
        return
    ideas = load()
    rows = ledger_rows()
    if not ideas:
        print("no ideas saved yet")
    labs_on = sparks_on()                            # Labs (#107): off, no sparks or links lines
    linked, sims = labs_on and any(i.get("links") for i in ideas), {}
    for i in sorted(ideas, key=lambda x: -x["id"]):
        print("#%d [%s] %s: %s" % (i["id"], i["status"], i["title"], i.get("rule", "")))
        if i.get("score") or i.get("gates"):
            print("    card: " + card_text(i, card(i, ideas, rows)))
        w = when(i)
        if w:
            print("    for: %s, %s%s" % (w["label"], when_text(w), ", DUE: start it now"
                                       if w["state"] == "due" and i["status"] not in ("used", "dropped") else ""))
        for f, label, _ in PITCH_FIELDS:
            if i.get(f):
                print("    %s: %s" % (label, i[f]))
        sims[i["id"]] = similar(i, ideas, rows)
        for s in sims[i["id"]]:
            print("    REPEAT? %s %s %s (both: %s)" % (s["how"], s["kind"], s["name"], ", ".join(s["shared"])))
        for r in i.get("refs", []):
            print("    look-alike: %s %s" % (r["url"], r.get("title", "")))
        if labs_on and (i.get("spark") is not None or i.get("sparks")):
            print("    sparks: %s" % ", ".join(["grew from #%d" % i["spark"]] * (i.get("spark") is not None)
                                             + ["#%d" % n for n in i.get("sparks", [])]))
        L = idea_links(i["id"], ideas) if linked else []
        if L:
            print("    links: " + link_line(i["id"], L))
    sug = link_suggestions(ideas, sims) if ideas and labs_on else []
    if sug:
        print("%d link%s to check: the backlog's own (ideas links)" % (len(sug), "" if len(sug) == 1 else "s"))
    n = sum(1 for s in load_sparks() if spark_state(s) == "open") if labs_on else 0
    if n:
        print("%d open spark%s: half-thoughts to grow, link or pitch from (ideas sparks)" % (n, "" if n == 1 else "s"))


if __name__ == "__main__":
    sys.modules.setdefault("ideas", sys.modules[__name__])   # idea_stills / video_admin share this module (and PATH)
    main(sys.argv[1:])
