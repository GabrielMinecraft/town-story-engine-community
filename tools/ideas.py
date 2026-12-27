"""Ideas backlog: video ideas worth keeping (the user's and the assistant's pitches), in my-notes/ideas.json.

    python make_video.py ideas                                       list (newest first, with possible repeats)
    python make_video.py ideas add "Title" "In this town, ... (the rule)" ["notes / loophole / hook"]
    python make_video.py ideas set <id> <new|maybe|next|used|dropped> [video_name]
    python make_video.py ideas ref <id> <url> ["title / what it does"]   a look-alike found online (cross-reference)
    python make_video.py ideas card <id>                              its pitch card (gates and score out of 8)
    python make_video.py ideas score <id> <1-4> <0|1|2|-> ["note"] [--you]   a question of the pitch card
    python make_video.py ideas gate <id> <new|short> <pass|fail|-> ["note"] [--you]   judge a gate
    python make_video.py ideas needs <id> "a dragon, its nest" [--you]   what it needs built ("" = nothing, - clears)
    python make_video.py ideas confirm <id>                           the user agrees with every guess on its card

The pitch card (#42; IDEA_GATES / IDEA_QUESTIONS in tools/scorecard.py): three pass-or-fail gates, then four 0/1/2
questions, 8 max. From the command line a score or gate is the assistant's guess (shown as a guess on the dashboard)
unless --you says it is the user's; a guess never overwrites the user's answer. "-" clears it.

Save every pitch (the add command prints the new id, so refs can follow). Each idea is checked against the video
ledger (my-notes/video-ledger.md) and the other ideas, dropped ones included, for a similar rule ("maybe a repeat
of ..."). Ideas found already made online can be saved as "dropped" with their refs, so they aren't pitched again.
The dashboard's Ideas page shows and edits the same file.
"""
import datetime
import json
import os
import re
import sys
import threading

from scorecard import IDEA_GATES, IDEA_MAX, IDEA_QUESTIONS  # noqa: E402  the pitch card (#42)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "my-notes", "ideas.json")
LEDGER = os.path.join(ROOT, "my-notes", "video-ledger.md")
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


def ledger_rows():
    rows = []
    if os.path.exists(LEDGER):
        for line in open(LEDGER, encoding="utf8", errors="replace"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 5 and re.match(r"^[A-Za-z0-9_\-]+$", c[1]) and c[1] != "name":
                rows.append(dict(name=c[1], hook=c[2]))
    return rows


def similar(idea, ideas=None, rows=None):
    """Videos / other ideas that share at least 2 key words with this idea's title + rule (a possible repeat)."""
    mine = words(idea.get("title", "") + " " + idea.get("rule", ""))
    out = []
    for r in rows if rows is not None else ledger_rows():
        hook = r["hook"].split(" - ")[0] + " " + " ".join(r["hook"].split(";")[:1])   # title + the rule clause
        shared = mine & words(hook)
        if len(shared) >= 2:
            out.append(dict(kind="video", name=r["name"], shared=sorted(shared)))
    for o in ideas or []:
        if o["id"] != idea.get("id"):
            shared = mine & words(o.get("title", "") + " " + o.get("rule", ""))
            if len(shared) >= 2:
                out.append(dict(kind="idea", id=o["id"], status=o.get("status", ""),
                                name="#%d %s" % (o["id"], o.get("title", "")), shared=sorted(shared)))
    return out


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


def add(title, rule="", notes="", source="assistant"):
    with _lock:
        ideas = load()
        nid = max([i["id"] for i in ideas] + [0]) + 1
        ideas.append(dict(id=nid, title=title.strip()[:200], rule=rule.strip()[:600], notes=notes.strip()[:3000],
                          status="new", source=source, created=_now()))
        _save(ideas)
        return ideas


def update(nid, **fields):
    with _lock:
        ideas = load()
        for i in ideas:
            if i["id"] == nid:
                for k, v in fields.items():
                    if k == "status" and v not in STATUSES:
                        continue
                    if k in ("title", "rule", "notes", "status", "video"):
                        i[k] = (v or "").strip()[:3000]
                i["updated"] = _now()
        _save(ideas)
        return ideas


def delete(nid):
    with _lock:
        ideas = [i for i in load() if i["id"] != nid]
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
        vids = [s["name"] for s in sim if s["kind"] == "video"]
        ids = ["#%d" % s["id"] for s in sim if s["kind"] == "idea"]
        if refs:
            return "check", "%d look-alike%s online: is it the same idea?" % (len(refs), "" if len(refs) == 1 else "s")
        if vids:
            return "check", "might repeat the video %s" % ", ".join(vids[:3])
        if ids:
            return "check", "might repeat idea %s" % ", ".join(ids[:3])
        return "pass", "no look-alike saved and no similar rule"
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
    score = {}
    for n in range(1, len(IDEA_QUESTIONS) + 1):
        s = (idea.get("score") or {}).get(str(n))
        if isinstance(s, dict) and s.get("v") in (0, 1, 2):
            score[str(n)] = dict(v=s["v"], by=s.get("by", "user"), note=s.get("note", ""))
    failed = [k for k in GATE_KEYS if gates[k]["v"] == "fail"]
    open_ = [k for k in GATE_KEYS if gates[k]["v"] == "check"]
    needs = _needs(idea)
    guess = any(g["by"] == "agent" for g in gates.values()) or any(s["by"] == "agent" for s in score.values()) \
        or bool(needs and needs["by"] == "agent")
    return dict(gates=gates, score=score, total=sum(s["v"] for s in score.values()), answered=len(score),
                complete=len(score) == len(IDEA_QUESTIONS), max=IDEA_MAX, guess=guess, failed=failed, open=open_,
                passed=not failed and not open_, needs=needs)


def _judge(nid, field, key, value, note, by):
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


def set_score(nid, q, v, note="", by="user"):
    """Question q (1-4) of the pitch card: 0, 1, 2, or None to clear it."""
    q = int(q)
    if not 1 <= q <= len(IDEA_QUESTIONS):
        raise ValueError("question must be 1-%d" % len(IDEA_QUESTIONS))
    if v is not None and v not in (0, 1, 2):
        raise ValueError("a score is 0, 1 or 2")
    return _judge(nid, "score", str(q), v, note, by)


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
    return "%s%s | gates: %s%s" % (sc, " (has guesses)" if c["guess"] else "",
                                   ", ".join("%s %s" % (k, mark[c["gates"][k]["v"]]) for k in GATE_KEYS),
                                   " | needs: %s" % (nd["v"] or "nothing") if nd else "")


GARDEN_SLOTS = 24                    # the Studio's idea garden: two beds of 3 x 4
GARDEN_STAGE = {"new": "seed", "maybe": "pot", "next": "sprout", "used": "bloom"}
# a new idea fully scored on its pitch card with every gate passed is a bud (#42); the score sizes it
COMPOST_CAP = 40                     # the heap stops growing here, so the garden still looks like a garden


def garden(ideas, slots=GARDEN_SLOTS, cards=None):
    """The idea garden in the Studio (#58): one plant per idea that isn't dropped, by status (a seed for new, a seed
    in a pot for maybe, a sprout for next, a bloom for used; blooms stay for good), and one compost heap for the
    dropped ones. Each plant's bed spot comes from its id, and ideas are placed oldest first, so a new idea never moves
    an older one. Past `slots` plants, the newest are planted and the rest are counted in `more`.
    cards ({id: card()}): a new idea scored with every gate passed is a bud instead of a seed; a plant whose idea
    is scored carries `score` (its total, or None) and `failed` (a gate failed: it stays a seed)."""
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
        plants.append(dict(id=i["id"], title=i.get("title", ""), status=i["status"], stage=stage, slot=s,
                           score=c["total"] if c and c["complete"] else None, failed=bool(c and c["failed"])))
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
    print("ideas garden: ok")


def check_card():
    """python tools/ideas.py --check: the pitch card on a small sample ideas.json in a temp folder (never the
    user's my-notes/ideas.json)."""
    import shutil
    import tempfile
    global PATH, LEDGER
    keep = PATH, LEDGER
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


def main(argv):
    if argv and argv[0] == "--check":
        check_garden()
        check_card()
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
        for n, (q, labels) in enumerate(IDEA_QUESTIONS, 1):
            x = c["score"].get(str(n))
            print("  %d. %-55s %s" % (n, q, "%d (%s)%s%s" % (x["v"], labels[x["v"]], " guess" if x["by"] == "agent"
                                                                  else "", " - " + x["note"] if x["note"] else "")
                                       if x else "-"))
        return
    if argv and argv[0] == "add":
        if len(argv) < 2:
            raise SystemExit('usage: make_video.py ideas add "Title" "In this town, ..." ["notes"]')
        ideas = add(argv[1], argv[2] if len(argv) > 2 else "", argv[3] if len(argv) > 3 else "")
        i = ideas[-1]
        print("added idea #%d %s" % (i["id"], i["title"]))
        for s in similar(i, ideas):
            print("  maybe a repeat of %s %s (shared: %s)" % (s["kind"], s["name"], ", ".join(s["shared"])))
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
    for i in sorted(ideas, key=lambda x: -x["id"]):
        print("#%d [%s] %s: %s" % (i["id"], i["status"], i["title"], i.get("rule", "")))
        if i.get("score") or i.get("gates"):
            print("    card: " + card_text(i, card(i, ideas, rows)))
        for s in similar(i, ideas, rows):
            print("    maybe a repeat of %s %s (shared: %s)" % (s["kind"], s["name"], ", ".join(s["shared"])))
        for r in i.get("refs", []):
            print("    look-alike: %s %s" % (r["url"], r.get("title", "")))


if __name__ == "__main__":
    main(sys.argv[1:])
