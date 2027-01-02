"""The script check: a script against the town-story-scripts skill's own rules, before anything is built.

    python make_video.py scriptcheck <name> [--target 45]
        <name> = a video (bounce/clips/<name>/script.txt), a planning doc (scripts/<name>.md, its "## Script"
        section; "-" and "_" are the same), or a path to a .md / .txt file. The length aimed at comes from
        --target, else the "length: 45 s" line of the doc (a video's own scripts/ doc too), else it is judged
        as long as it reads and the word budget becomes a LOOK.

Each line is PASS / WARN / FAIL / LOOK (LOOK = could not be told from the words alone: check it by eye). Exit 1 if
anything FAILs. FAIL = a hard rule of the skill (the "In this town," start, over the word budget, a moral, a dream,
"part two", "follow for more"); WARN = a target the skill gives with room to break it on purpose.

The numbers are the skill's (.claude/skills/town-story-scripts/SKILL.md sections 2, 4, 9: change both together):
the word budget per length, the first sentence <= 12 words, sentences of 4-12 words, personal stakes by about the first third, optional reveal at ~60-70 %, four named characters at most,
never "and then" twice, a satisfying payoff. Stakes, reveal and payoff need human judgment. When the video has a voice (timings.json), times are
the real ones; otherwise words / 4.3 per second.

Idea (an automatic checker run before a script is shown, with PASS / WARN / FAIL lines and banned endings) from
ViewGum's in-this-town-story-skill check.mjs (https://github.com/viewgum/in-this-town-story-skill, CC BY 4.0),
found in sahilstha0007's fork. Written fresh in Python on this repo's rules: no ViewGum code or text is copied.
"""
import json
import os
import re
import statistics

import scorecard as SC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WPS = 4.3                                                  # narration pace, words per second (skill section 2)
BUDGET = [(30, 130), (45, 190), (60, 260), (90, 390), (120, 520)]   # seconds -> words (skill section 2)
OVER = 0.05                                                # "Stay within 5%": over the budget by more = FAIL
FIRST_MAX = 12
SENT_MAX = 12
SENT_LONG = 16                                             # past this a sentence is surely two pictures
NAMES_MAX = 4
REVEAL_OK = (52, 78)                                       # v1: outside this is a warning
REVEAL_AIM = (60, 70)                                      # % of the words (skill section 2 item 8 / the checklist)
BANNED = [
    (r"\b(it was|it had all been|it was all) (all )?(just )?a dream\b|\bthen I woke up\b|\bI woke up in (my )?bed\b",
     "ends in a dream"),
    (r"\b(and )?that'?s (when|how) I learned\b|\bthe (moral|lesson) (is|was|of the story)\b|\bI learned (that|my lesson)\b"
     r"|\blesson learned\b|\balways remember\b", "says a moral"),
    (r"\bpart (two|2)\b|\bto be continued\b", "asks for a part two"),
    (r"\bfollow (for|me|us)\b|\bsubscribe\b|\blike and (share|subscribe)\b|\bhit the like\b|\bcomment (below|if)\b",
     "asks the viewer to follow / like / comment"),
]
_DAYS = r"monday|tuesday|wednesday|thursday|friday|saturday|sunday"
TROUBLE = (r"^(until|then|one (day|morning|afternoon|evening|night|%s)|but (one|then|today|this)|"
           r"(that|this|last|one) (morning|afternoon|evening|night|day|week|%s)|today|tonight|at (midnight|noon|dawn)|"
           r"(on )?(%s)\b)\b" % (_DAYS, _DAYS, _DAYS))
# someone the narrator loves (skill section 4: the stakes are a person, by ~15 s). Plus anyone introduced as
# "my best friend Nora" / "my sister Mia" (found in the script itself).
LOVED = (r"\b(mom|mommy|mum|dad|daddy|grandma|grandpa|granny|nana|papa|sister|brother|baby|aunt|auntie|uncle|"
         r"cousin|best friend|friend|family|parents|puppy|dog|cat|hamster)s?\b")
DANGER_WINDOW = 6                                          # sentences after the turn for a loved one to show up
TITLES = set("Mayor Captain Principal Coach Officer Sheriff Doctor Professor King Queen Prince Princess Lord Lady "
             "Sir Chef Judge Nurse Teacher Uncle Aunt Grandma Grandpa".split())
REVEAL = r"\b(that'?s when i (realized|knew|saw|remembered|noticed|got it)|then i (realized|remembered|knew)|i realized)\b"
STOP = set("""a an the and or but so if then than that this these those to of in on at for from with by as is are was were
be been am i you he she it we they me him her us them my your his its our their mine not no yes do did does done
just very too all any some every each one two three what when where who why how there here now out up down off
over into onto back away again still even only also about after before because while town world everyone everybody
nobody someone somebody anyone anybody nothing something everything anything""".split())
NOT_NAMES = set("""I I'm I'd I'll I've Mom Dad Mommy Daddy Grandma Grandpa Granny Mr Mrs Ms Miss Dr Achoo Now Then
Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August September
October November December Christmas Halloween Easter OK Okay No Yes Oh Wow Hey Boom Pop Bam Zap Click Tick Tock""".split())


def budget(seconds):
    """Words for a video that long (the skill's table, straight lines between its rows, 4.3 w/s past the ends)."""
    if seconds <= BUDGET[0][0]:
        return round(seconds * BUDGET[0][1] / BUDGET[0][0])
    for (s0, w0), (s1, w1) in zip(BUDGET, BUDGET[1:]):
        if seconds <= s1:
            return round(w0 + (w1 - w0) * (seconds - s0) / (s1 - s0))
    return round(seconds * BUDGET[-1][1] / BUDGET[-1][0])


def danger_by(goal, version=None):
    """Suggested time for establishing personal stakes: roughly the first third (skill section 4)."""
    if (SC.default_version() if version is None else version) == 1:
        return 15.0 if goal <= 47 else 20.0 if goal <= 65 else 0.36 * goal
    return goal / 3 if goal <= 65 else 0.36 * goal


def words(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text)


def sentences(text):
    """Sentences: split after . ! ? (a closing quote kept with them) before a capital, a quote or a digit. "Mr. Fogg"
    stays one sentence."""
    text = re.sub(r"\s+", " ", text.replace("’", "'")).strip()
    text = re.sub(r"\b(Mr|Mrs|Ms|Dr|St)\.", "\\1\x00", text)
    parts = re.split(r"(?<=[.!?])[\"”']?\s+(?=[\"“A-Z0-9])", text)
    return [p.replace("\x00", ".").strip() for p in parts if re.search(r"[A-Za-z]", p)]


def load(name):
    """-> (title, script text, target seconds or None, timings path or None) for a video, a doc or a file."""
    cands = [name] if os.path.isfile(name) else []
    clip = os.path.join(ROOT, "bounce", "clips", name)
    if os.path.isfile(os.path.join(clip, "script.txt")):
        cands.append(os.path.join(clip, "script.txt"))
    for n in {name, name.replace("_", "-"), name.replace("-", "_")}:
        cands.append(os.path.join(ROOT, "scripts", n + ".md"))
    for p in cands:
        if not os.path.isfile(p):
            continue
        raw = open(p, encoding="utf8").read()
        target = None
        docs = [raw] + [open(d, encoding="utf8").read() for d in cands if d.endswith(".md") and os.path.isfile(d)]
        for doc in docs:                                   # a video's script.txt: the length from its scripts/ doc
            m = re.search(r"^length:\s*~?\s*(\d+(?:\.\d+)?)\s*s\b", doc, re.M | re.I)
            if m:
                target = float(m.group(1))
                break
        if p.endswith(".md"):
            m = re.search(r"^## Script\s*\n(.*?)(?=^## |\Z)", raw, re.M | re.S)
            text = m.group(1) if m else raw
        else:
            text = raw
        tp = os.path.join(os.path.dirname(p), "timings.json") if p.endswith("script.txt") else None
        if not tp and os.path.isfile(os.path.join(clip, "timings.json")):
            tp = os.path.join(clip, "timings.json")
        return os.path.relpath(p, ROOT), text.strip(), target, tp if tp and os.path.isfile(tp) else None
    raise FileNotFoundError("no script found for %r: not a video (bounce/clips/%s/script.txt), not scripts/%s.md, "
                            "not a file" % (name, name, name))


def _stem(w):
    """A rough word stem, so "sneezes" / "sneezed" / "sneezing" meet: lower case, no 's, then -ing / -ed / -es / -s."""
    w = w.lower().replace("’", "'")
    w = re.sub(r"'(s|re|ve|ll|d|m)$", "", w).strip("'")
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[:-len(suf)]
    return w


def _names(ss, text):
    """People's names: capitalised words that aren't the first word of a sentence or of a quote ("Jump off the
    slide."), after a colon, or after "the" / "a" (the Mayor, the Dare King: roles). "Mayor Gust" / "Mr. Fogg" =
    Gust / Fogg; "Big Gus" and "Gus" count once."""
    found = set()
    for s in ss:
        for m in re.finditer(r"\b[A-Z][a-z]+(?:\.? [A-Z][a-z]+)*", s):     # a run: "Then Captain Barnacle"
            parts = m.group(0).replace(".", "").split()
            before = s[:m.start()].rstrip()
            at_start = not before or before[-1] in "\"“:(—–-"
            if re.search(r"\b(the|a|an|my|our|your|his|her|their)$", before, re.I):
                continue                                     # "the Mayor", "the Dare King": a role
            if parts[0].lower() in ("the", "a", "an", "my", "our", "your", "his", "her", "their"):
                continue                                     # "The Clock Man ..."
            while parts and (parts[0].lower() in STOP or parts[0] in NOT_NAMES):
                parts.pop(0)                                 # "Then Captain Barnacle" -> Captain Barnacle
                at_start = False                             # (what's left is mid-sentence)
            if at_start or not parts:
                continue                                     # first word of a sentence / a quote: anything
            if parts[0] in TITLES or parts[0] in ("Mr", "Mrs", "Ms", "Miss", "Dr"):
                parts = parts[1:2]                           # "Mayor Gust" -> Gust; "Mayor" alone: a role
            if parts and parts[0] not in NOT_NAMES:
                found.add(" ".join(parts[:2]))
    for title in ("Mrs", "Mr", "Ms", "Miss", "Dr"):            # "Mrs. Pell": the dot breaks the match above
        for m in re.finditer(r"\b%s\.?\s+([A-Z][a-z]+)" % title, text):
            found.add(m.group(1))
    # someone only ever at the start of a sentence ("Dex is the Dare King. Dex pointed at Dad."): starts two
    # sentences, before a verb at least once, and is never written in lower case
    heads = {}
    for s in ss:
        m = re.match(r"([A-Z][a-z]+) ([a-z]+)\b", s)
        if m:
            heads.setdefault(m.group(1), []).append(m.group(2))
    for w, nxt in heads.items():
        if (len(nxt) >= 2 and w not in NOT_NAMES and w not in TITLES and w.lower() not in STOP
                and not re.search(r"\b%s\b" % w.lower(), text)
                and any(re.match(r"(is|was|has|had|said|says|can|could|will|would|never|always|just|still|did|"
                                 r"does|got|gets|\w+ed)$", x) for x in nxt)):
            found.add(w)
    return {n for n in found if not any(n != o and n in o.split() for o in found)}


def _clock(nwords, timings):
    """word index -> seconds: the voice's real word times when they match the script, else words / WPS."""
    real = None
    if timings:
        try:
            tm = json.load(open(timings, encoding="utf8"))
            if len(tm.get("times", [])) >= nwords * 0.9:
                real = tm["times"]
        except (OSError, ValueError):
            real = None

    def at(i):
        if real:
            return real[min(i, len(real) - 1)][0]
        return i / WPS
    return at, bool(real)


def check(text, target=None, timings=None, version=None):
    """Every check in order: [(level, what, detail)]; level PASS | WARN | FAIL | LOOK."""
    version = SC.default_version() if version is None else version
    out = []
    add = lambda lv, what, detail: out.append((lv, what, detail))  # noqa: E731
    ss = sentences(text)
    counts = [len(words(s)) for s in ss]
    total = sum(counts)
    starts, n = [], 0
    for c in counts:
        starts.append(n)
        n += c
    at, real = _clock(total, timings)
    secs = (lambda i: at(i)) if real else (lambda i: i / WPS)
    length = (at(total - 1) if real else total / WPS) if total else 0.0
    guessed = not target                                   # no length given: judge it as as long as it reads
    goal = target or max(30.0, round(length / 5.0) * 5.0 if total else 45.0)

    # 1. the rule first
    first = ss[0] if ss else ""
    if re.match(r"^in this (town|world),", first, re.I):
        add("PASS", "rule first", '"%s"' % first)
    else:
        add("FAIL", "rule first", 'the first sentence must start "In this town," or "In this world," (got "%s")'
            % first[:70])
    fw = counts[0] if counts else 0
    add("PASS" if fw <= FIRST_MAX else "WARN", "first sentence",
        "%d words (12 or fewer, with the rule AND its consequence; the consequence can be sentence 2)" % fw)

    # 2. length
    cap = budget(goal)
    over = (total - cap) / cap
    if guessed:
        add("LOOK", "word budget", "%d words, no length given (no \"length: 45 s\" line, no --target): judged as a "
            "~%g s video (budget %d). Say the length to check the budget." % (total, goal, cap))
    else:
        lv = "FAIL" if over > OVER else "PASS"
        add(lv, "word budget", "%d words for a %g s video (budget %d, a ceiling: fewer is fine)%s" % (
            total, goal, cap, "; %d%% over: cut %d words" % (round(over * 100), total - cap) if lv == "FAIL" else ""))
    if not guessed and total < cap * 0.75:
        add("WARN", "word budget", "only %d%% of the budget: is it really a %g s video?" % (round(100 * total / cap), goal))

    # 3. sentences
    med = statistics.median(counts) if counts else 0
    long_ = [(s, c) for s, c in zip(ss, counts) if c > SENT_LONG]
    add("PASS" if med <= SENT_MAX else "WARN", "sentence length", "median %g words over %d sentences (4-12)" % (
        med, len(ss)))
    if long_:
        add("WARN", "long sentences", "%d over %d words (one or two pictures each: split them): %s" % (
            len(long_), SENT_LONG, " | ".join('"%s..." (%d)' % (s[:48], c) for s, c in long_[:4])))

    # 4. people (needed by the danger check: "my best friend Nora" makes Nora a loved one)
    names = _names(ss, text)
    loved = LOVED
    close = re.findall(r"\bmy (?:best friend|friend|sister|brother|cousin|dog|cat|puppy|baby \w+) ([A-Z][a-z]+)", text)
    if close:
        loved = r"(%s|\b(%s)\b)" % (LOVED, "|".join(sorted(set(close))))

    if version == 1:
        # 5. the loved one in danger, the reveal. The turn = the first "Then..." / "Saturday," / "Last night," line;
        # it only counts as the danger if someone the narrator loves shows up in it or soon after (a "Then" can just
        # as well be the villain arriving, or a setup gag), else: check it by eye.
        clock = "the voice" if real else "%.1f words a second" % WPS
        by = danger_by(goal, version)
        turns = [i for i, s in enumerate(ss) if i > 0 and re.search(TROUBLE, s, re.I)]
        turn = turns[0] if turns else None
        who = None
        for i in turns:                                        # "Then antennae." (a world gag) is not the turn
            who = next((j for j in range(i, min(len(ss), i + DANGER_WINDOW + 1)) if re.search(loved, ss[j], re.I)), None)
            if who is not None:
                turn = i
                break
        if turn is None or who is None:
            add("LOOK", "danger", "%s: make sure someone the narrator loves is in danger by %.0f s (about word %d)" % (
                "no line like \"Then one day...\" / \"Saturday,\" / \"Last night,\"" if turn is None else
                "the turn at %.0f s (\"%s\") names nobody the narrator loves" % (secs(starts[turn]), ss[turn][:50]),
                by, round(by * WPS)))
        else:
            t = secs(starts[turn])
            tail = "" if who == turn else "; the loved one: \"%s\" at %.0f s" % (ss[who][:40], secs(starts[who]))
            add("PASS" if t <= by + 2 else "WARN", "danger", "the trouble starts at %.0f s (%s, by %s): \"%s\"%s" % (
                t, "on time" if t <= by + 2 else "late: aim for %.0f s" % by, clock, ss[turn][:50], tail))
        hit = next((i for i, s in enumerate(ss) if re.search(REVEAL, s, re.I)), None)
        if hit is None:
            add("PASS" if goal <= 60 else "LOOK", "reveal", "no \"That's when I realized...\" line%s" % (
                " (optional at %g s)" % goal if goal <= 60 else ": a reveal at ~%d-%d%% reframes the story" % REVEAL_AIM))
        else:
            pct = 100.0 * starts[hit] / max(1, total)
            ok = REVEAL_OK[0] <= pct <= REVEAL_OK[1]
            add("PASS" if ok else "WARN", "reveal", "at %d%% of the words (aim ~%d-%d%%): \"%s\"" % (
                (round(pct),) + REVEAL_AIM + (ss[hit][:60],)))
    else:
        # 5. The turn, loved-one mentions and explicit reveal phrases are cues, not proof of story quality.
        # A protagonist's own goal/loss can be just as compelling. The scorecard v2 assesses quality by eye.
        by = danger_by(goal, version)
        turns = [i for i, s in enumerate(ss) if i > 0 and re.search(TROUBLE, s, re.I)]
        turn = turns[0] if turns else None
        who = None
        for i in turns:
            who = next((j for j in range(i, min(len(ss), i + DANGER_WINDOW + 1)) if re.search(loved, ss[j], re.I)), None)
            if who is not None:
                turn = i
                break
        if turn is None:
            cue = "No obvious turn phrase; a turn can be implicit."
        else:
            cue = 'Possible turn at %.0f s: "%s".' % (secs(starts[turn]), ss[turn][:50])
            if who is not None and who != turn:
                cue += ' Loved-one mention at %.0f s.' % secs(starts[who])
        add("LOOK", "personal stakes", "%s Check the hero has a reason to care by about %.0f s; peril to a loved one is optional." % (cue, by))
        hit = next((i for i, s in enumerate(ss) if re.search(REVEAL, s, re.I)), None)
        if hit is None:
            add("LOOK", "reveal", "No explicit reveal phrase; a twist is optional. Check for escalation and an earned payoff.")
        else:
            pct = 100.0 * starts[hit] / max(1, total)
            add("LOOK", "reveal", "at %d%% of the words (example window ~%d-%d%%; timing can vary): \"%s\"" % (
                (round(pct),) + REVEAL_AIM + (ss[hit][:60],)))

    # 6. how many names, "and then"
    add("PASS" if len(names) <= NAMES_MAX else "WARN", "named characters", "%d: %s (four at most; people known by "
        "role, \"the baker\", \"the Mayor\", don't count)" % (len(names), ", ".join(sorted(names)) or "none"))
    nthen = len(re.findall(r"\band then\b", text, re.I))
    add("PASS" if nthen < 2 else "WARN", '"and then"', '%d (beats join with "but" or "therefore", never "and then")'
        % nthen)

    # 7. the ending. The callback is a guess from shared words: the last 3 lines against the first 40 % (the hook,
    # the world gags, a planted gag), word stems, minus people's names (a name in both is not a callback).
    for pat, what in BANNED:
        m = re.search(pat, text, re.I)
        if m:
            add("FAIL", "never", '%s: "...%s..."' % (what, text[max(0, m.start() - 20):m.end() + 10].strip()))
    last = ss[-1] if ss else ""
    skip = {_stem(p) for n in names for p in n.lower().split()} | {"leo"} | STOP
    early = max(3, round(len(ss) * 0.4))
    head = {_stem(w) for s in ss[:early] for w in words(s) if w.lower() not in STOP and len(w) > 2} - skip
    tail = {_stem(w) for s in ss[-3:] for w in words(s) if w.lower() not in STOP and len(w) > 2} - skip
    echo = sorted(head & tail)
    if echo:
        add("PASS", "callback", "the end picks up the start (%s): \"%s\"" % (", ".join(echo[:4]), last[:60]))
    else:
        add("LOOK", "callback", "nothing in the last lines repeats the first part: does \"%s\" resolve the hook or deliver a satisfying payoff?" % last[:60])
    return out, dict(words=total, seconds=round(length, 1), target=goal, sentences=len(ss), real_times=real)


def script_version(name, where=None):
    """The version belongs to the planning doc, even when checking the video's script.txt."""
    docs = ([where] if where and where.endswith(".md") else []) + [
        os.path.join(ROOT, "scripts", n+".md") for n in dict.fromkeys((name, name.replace("_", "-"), name.replace("-", "_")))]
    for p in docs:
        if not os.path.isabs(p):
            p = os.path.join(ROOT, p)
        if os.path.isfile(p):
            return SC.load(p)["version"]
    return SC.default_version()


def report(name, target=None):
    """Print the check for a video / doc / file; returns the number of FAILs."""
    where, text, doc_target, timings = load(name)
    res, info = check(text, target or doc_target, timings, script_version(name, where))
    print("script check: %s  (%d words, %d sentences, ~%.0f s by %s; aiming at %g s)" % (
        where, info["words"], info["sentences"], info["seconds"], "the voice" if info["real_times"] else
        "%.1f w/s" % WPS, info["target"]))
    for lv, what, detail in res:
        print("  %-4s  %s: %s" % (lv, what, detail))
    fails = sum(1 for r in res if r[0] == "FAIL")
    warns = sum(1 for r in res if r[0] == "WARN")
    looks = sum(1 for r in res if r[0] == "LOOK")
    print("\n%d FAIL, %d WARN, %d to check by eye" % (fails, warns, looks))
    clip = os.path.join(ROOT, "bounce", "clips", str(name))
    if os.path.isdir(clip) and os.path.basename(clip) == str(name):   # a video's script: its work log (worklog.py)
        import worklog
        worklog.record(clip, "scriptcheck", fails=fails, warns=warns, looks=looks, words=info["words"],
                       seconds=info["seconds"])
    return fails
