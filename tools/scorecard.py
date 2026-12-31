"""The script scorecard (11 questions, 0/1/2 each, 22 max; write at 15+), read from and written to a video's
planning doc scripts/<slug>.md. Same questions as .claude/skills/town-story-scripts/SKILL.md section 6: change both
together.

In the doc, the total is the `score: <n>/22` header line; the breakdown is an optional section:

    ## Scorecard
    | # | question | score | note |
    |---|---|---|---|
    | 1 | Concrete? | 2 | one picture: a kid turning into an egg |

Older docs only have the total; the dashboard shows it and lets the user fill in the breakdown.
"""
import os
import re
import threading

MAX = 22
WRITE_AT = 15
QUESTIONS = [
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
IDEA_QUESTIONS = [
    ("One clear picture?", ("needs a paragraph", "a stretch", "one picture")),
    ("Is the hero breaking the rule for, or because of, someone they love?", ("no", "mentioned", "they're the reason")),
    ("I'm on the losing end, in first person?", ("no", "mildly", "exactly")),
    ("One rule that pays off at the climax, said once?", ("none", "a second rule or said twice", "one rule, pays off")),
]
_lock = threading.Lock()
SCORE_LINE = re.compile(r"^score:\s*(\d+)\s*/\s*(\d+)\s*$", re.M | re.I)
SECTION = re.compile(r"^## Scorecard\s*\n(?:.*\n?)*?(?=^## |\Z)", re.M)


def parse(text):
    """-> dict(total, max, scores {n: (score, note)})."""
    m = SCORE_LINE.search(text)
    total = int(m.group(1)) if m else None
    scores = {}
    sec = SECTION.search(text)
    if sec:
        for line in sec.group(0).splitlines():
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 3 and c[0].isdigit() and c[2] in ("0", "1", "2"):
                scores[int(c[0])] = (int(c[2]), c[3] if len(c) > 3 else "")
    return dict(total=total, max=int(m.group(2)) if m else MAX, scores=scores)


def load(path):
    text = open(path, encoding="utf8", errors="replace").read() if path and os.path.exists(path) else ""
    p = parse(text)
    items = []
    for n, (q, opts) in enumerate(QUESTIONS, 1):
        s, note = p["scores"].get(n, (None, ""))
        items.append(dict(n=n, q=q, opts=opts, score=s, note=note))
    scored = [i["score"] for i in items if i["score"] is not None]
    return dict(total=p["total"], max=MAX, write_at=WRITE_AT, items=items, scored=len(scored),
                breakdown_total=sum(scored) if scored else None,
                complete=len(scored) == len(QUESTIONS))


def _table(scores):
    rows = ["## Scorecard", "", "| # | question | score | note |", "|---|---|---|---|"]
    for n, (q, _opts) in enumerate(QUESTIONS, 1):
        s, note = scores.get(n, (None, ""))
        rows.append("| %d | %s | %s | %s |" % (n, q, "" if s is None else s, note.replace("|", "/")))
    return "\n".join(rows) + "\n"


def set_score(path, n, score, note=None):
    """Set question n (1-11) to 0/1/2 (None clears it). When all 11 are scored, the score: line becomes their sum."""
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
        table = _table(scores)
        if SECTION.search(text):
            text = SECTION.sub(lambda m: table + ("\n" if m.group(0).endswith("\n\n") else ""), text, count=1)
        else:
            text = text.rstrip("\n") + "\n\n" + table
        if len(scores) == len(QUESTIONS):
            total = sum(s for s, _ in scores.values())
            if SCORE_LINE.search(text):
                text = SCORE_LINE.sub("score: %d/%d" % (total, MAX), text, count=1)
            else:                                    # no header line yet: put it under the title
                text = re.sub(r"^(# .*\n)", r"\1score: %d/%d\n" % (total, MAX), text, count=1)
        open(path, "w", encoding="utf8", newline="\n").write(text)
    return load(path)
