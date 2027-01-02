"""The script scorecard (11 questions, 0/1/2 each, 22 max; write at 15+), read from and written to a video's
planning doc scripts/<slug>.md. With the Labs experiment on, new docs use `scorecard: 2` and require a nonzero score on each of the first
three hook questions as well as 15+/22. Unversioned scored docs retain the legacy rubric. Same questions as .claude/skills/town-story-scripts/SKILL.md section 6: change both
together.

In the doc, the total is the `score: <n>/22` header line; the breakdown is an optional section:

    ## Scorecard
    | # | question | score | note |
    |---|---|---|---|
    | 1 | One clear visual premise? | 2 | one picture: a kid turning into an egg |

Older docs only have the total; the dashboard shows it and lets the user fill in the breakdown. Once a
breakdown exists, an incomplete card has no current total; its header is kept as a historical score.
"""
import os
import re
import threading
import sys

MAX = 22
WRITE_AT = 15
LEGACY_QUESTIONS = [
    ("Concrete?", ("needs a paragraph", "a stretch", "one picture")),
    ("Deadly or forever in sentence 1-2?", ("social only", "implied", "stated")),
    ("Rule visible in the first frame?", ("a kid standing", "after 2 s", "frame 1")),
    ("Loophole by 30 s, used at the climax?", ("none", "a catch", "yes")),
    ("Villain with a face?", ("none", "a force", "a character")),
    ("Loved one at risk by 15 s (45 s video) / 20 s (60 s)?", ("no", "emotional", "physical")),
    ("I'm on the losing end, in the way that wins?", ("no", "mildly", "exactly")),
    ("Reveal at ~60-70%?", ("none", "small", "reframes it")),
    ("Action climax?", ("talk", "some", "action + one line")),
    ("Ending?", ("moral", "an image", "callback to the start")),
    ("Can the engine show it today?", ("no", "one new thing", "yes")),
]
# V2 is deliberately still /22, but measures story quality instead of one plot formula.
# Preserve v1 rows by number; never apply v2 labels to old answers. No empirical weights yet (#103).
VERSION = 2
QUESTIONS = [
    ("One clear visual premise?", ("confusing", "needs explanation", "one clear picture")),
    ("Hook opens a question or stakes immediately?", ("no reason to stay", "implied", "immediate curiosity")),
    ("First frame shows the rule without sound?", ("unrelated", "needs narration", "clear on its own")),
    ("Setup pays off naturally?", ("unresolved or random", "partly planted", "earned payoff")),
    ("Conflict is clear?", ("unclear", "understandable", "specific obstacle")),
    ("Personal stakes become clear early?", ("no reason to care", "some stakes", "clear emotional stakes")),
    ("Hero makes meaningful choices?", ("passive", "reacts", "choices drive events")),
    ("Tension builds or changes?", ("repeats", "one turn", "escalates or surprises")),
    ("Climax resolves the central problem visually?", ("explained away", "partial resolution", "earned visual resolution")),
    ("Ending delivers on the hook?", ("unresolved or moral", "adequate", "memorable payoff or callback")),
    ("Every beat earns its time?", ("padding", "some slow beats", "tight and purposeful")),
]
RUBRICS = {1: LEGACY_QUESTIONS, VERSION: QUESTIONS}
HOOK_ROWS = (1, 2, 3)


def default_version():
    """The Labs preference chooses the rubric only before a card has any saved answers."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)
    import settings
    return VERSION if settings.lab("story_rubrics") else 1


def rubric(version):
    return dict(version=version, questions=RUBRICS[version], hook_rows=list(HOOK_ROWS) if version == VERSION else [],
                max=MAX, write_at=WRITE_AT)


# ---- the pitch scorecard (#42): for an idea before any script exists, stored on the idea in my-notes/ideas.json
# by tools/ideas.py. Gates are pass or fail, no points ("fix it or drop it"); the four questions are 0/1/2, 8 max.
# Built on the Shorts retention research notes (kept locally in my-notes/research/), not on the script questions above (which every saved
# script passes). Same card as .claude/skills/town-story-scripts/SKILL.md section 6: change both together.
IDEA_MAX = 8
IDEA_GATES = [   # key, gate, how it's checked: "auto" = worked out by tools/ideas.py (a judgement still wins)
    ("new", "Not already made", "auto"),
    ("short", "The rule and its consequence fit in one sentence of 12 words or fewer, after \"In this town,\"", "auto"),
]
# What the engine would need built ("a dragon, its nest") is on the card too, as information: building never fails an
# idea (the user, 2026-12-27; it was a third gate, "the engine can show it today, or it needs one new thing").
IDEA_LEGACY_QUESTIONS = [
    ("One clear picture?", ("needs a paragraph", "a stretch", "one picture")),
    ("Is the hero breaking the rule for, or because of, someone they love?", ("no", "mentioned", "they're the reason")),
    ("I'm on the losing end, in first person?", ("no", "mildly", "exactly")),
    ("One rule that pays off at the climax, said once?", ("none", "a second rule or said twice", "one rule, pays off")),
]
IDEA_VERSION = 2
IDEA_QUESTIONS = [
    ("One clear rule and picture?", ("needs a paragraph", "needs explanation", "instantly clear")),
    ("Hook makes you want to see what happens?", ("no curiosity", "some curiosity", "compelling question")),
    ("Meaningful personal stakes?", ("no reason to care", "some stakes", "clear reason to care")),
    ("Potential for an earned payoff?", ("none yet", "possible ending", "clear setup and payoff")),
]
IDEA_RUBRICS = {1: IDEA_LEGACY_QUESTIONS, IDEA_VERSION: IDEA_QUESTIONS}


def idea_version(idea):
    """Unversioned answers were scored on v1; an unscored idea can start on v2."""
    version = idea.get("score_version")
    return version if type(version) is int and version in IDEA_RUBRICS else 1 if idea.get("score") else default_version()


_lock = threading.Lock()
SCORE_LINE = re.compile(r"^score:\s*(\d+)\s*/\s*(\d+)\s*$", re.M | re.I)
VERSION_LINE = re.compile(r"^scorecard:\s*([12])\s*$", re.M | re.I)
SECTION = re.compile(r"^## Scorecard\s*\n(?:.*\n?)*?(?=^## |\Z)", re.M)


def parse(text):
    """-> dict(total, max, scores {n: (score, note)})."""
    m = SCORE_LINE.search(text)
    total = int(m.group(1)) if m else None
    scores = {}
    sec = SECTION.search(text)
    version = VERSION_LINE.search(text)
    version = int(version.group(1)) if version else (1 if m or sec else default_version())
    if sec:
        for line in sec.group(0).splitlines():
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if (len(c) >= 3 and c[0].isdigit() and 1 <= int(c[0]) <= len(QUESTIONS)
                    and c[2] in ("0", "1", "2")):
                scores[int(c[0])] = (int(c[2]), c[3] if len(c) > 3 else "")
    return dict(total=total, max=int(m.group(2)) if m else MAX, scores=scores, has_breakdown=sec is not None, version=version)


def load(path):
    text = open(path, encoding="utf8", errors="replace").read() if path and os.path.exists(path) else ""
    p = parse(text)
    version = p["version"]
    questions = RUBRICS[version]
    items = []
    for n, (q, opts) in enumerate(questions, 1):
        s, note = p["scores"].get(n, (None, ""))
        items.append(dict(n=n, q=q, opts=opts, score=s, note=note))
    scored = [i["score"] for i in items if i["score"] is not None]
    complete = len(scored) == len(questions)
    subtotal = sum(scored) if scored else None
    total = subtotal if complete else p["total"] if version == 1 and not p["has_breakdown"] else None
    hooks = [items[n-1]["score"] for n in HOOK_ROWS]
    hook = "legacy" if version == 1 else "fail" if 0 in hooks else "pending" if None in hooks else "pass"
    ready = total is not None and total >= WRITE_AT and hook in ("legacy", "pass")
    return dict(total=total, max=MAX, write_at=WRITE_AT, items=items, scored=len(scored),
                breakdown_total=subtotal, complete=complete, has_breakdown=p["has_breakdown"],
                recorded_total=p["total"], version=version, hook=hook, ready=ready)


def _table(scores, version):
    rows = ["## Scorecard", "", "| # | question | score | note |", "|---|---|---|---|"]
    for n, (q, _opts) in enumerate(RUBRICS[version], 1):
        s, note = scores.get(n, (None, ""))
        rows.append("| %d | %s | %s | %s |" % (n, q, "" if s is None else s, note.replace("|", "/")))
    return "\n".join(rows) + "\n"


def _insert_header(text, line):
    """Insert a metadata line below the title (or at the start of an untitled document)."""
    if text.startswith("# "):
        title, _, rest = text.partition("\n")
        return title + "\n" + line + "\n" + rest
    return line + "\n" + text


def set_score(path, n, score, note=None, expected_version=None):
    """Set question n (1-11) to 0/1/2 (None clears it). The header keeps the last completed score until all 11 are scored."""
    if not 1 <= n <= len(QUESTIONS) or score not in (0, 1, 2, None):
        raise ValueError("question 1-11, score 0/1/2")
    with _lock:
        text = open(path, encoding="utf8").read()
        p = parse(text)
        scores = dict(p["scores"])
        old_note = scores.get(n, (None, ""))[1]
        if score is None:
            scores.pop(n, None)
        else:
            scores[n] = (score, old_note if note is None else note.strip()[:300])
        version = p["version"]
        if expected_version is not None and (type(expected_version) is not int or expected_version != version):
            raise ValueError("script rubric changed: reload the card before scoring")
        if not VERSION_LINE.search(text) and not p["has_breakdown"] and p["total"] is None:
            # Pin the default before creating a new breakdown; existing unversioned scored cards are always v1.
            text = _insert_header(text, "scorecard: %d" % version)
        table = _table(scores, version)
        if SECTION.search(text):
            text = SECTION.sub(lambda m: table + ("\n" if m.group(0).endswith("\n\n") else ""), text, count=1)
        else:
            text = text.rstrip("\n") + "\n\n" + table
        if len(scores) == len(QUESTIONS):
            total = sum(s for s, _ in scores.values())
            if SCORE_LINE.search(text):
                text = SCORE_LINE.sub("score: %d/%d" % (total, MAX), text, count=1)
            else:                                    # no header line yet: put it under the title
                text = _insert_header(text, "score: %d/%d" % (total, MAX))
        open(path, "w", encoding="utf8", newline="\n").write(text)
    return load(path)
