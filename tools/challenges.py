"""Golden Lantern: the weekly challenge, its pool and how each one is checked.

tools/progress.py picks one a week and keeps the history; this file only knows the challenges. Each is checked from
a video's own files (plan.json, script.txt, timings.json, channel-stats.json), never by a "done" button, and only a
video that ships in the challenge's week can meet it.

Three kinds:
- gap       something no video uses yet: a kit, a set, a creature, a music mode. New kits, sets and creatures join
            the pool on their own.
- evidence  tests from the Shorts retention research notes (kept locally in my-notes/research/). Each is a test, not a proven rule.
- channel   "your <hook> openings keep viewers better": only once the numbers can say it (3+ settled day-7 readings
            with 100+ views for each hook type). Hidden until then.
Each has a level: easy or stretch.
"""
import json
import os
import re
import zlib

import kits as KT
import scriptcheck as SC

EASY, STRETCH = "easy", "stretch"
NO_REPEAT = 6                     # weeks before a challenge can come back
CALM_DO, CALM_SHOTS = 4, 2        # a calm beat: at most this many actions and shots (research section 5, item 2)
CALM_SLACK = 0.10                 # ... in all but 10% of the beats
END_TAIL = 1.0                    # seconds of picture after the last word, at most (item 6)
CHANNEL_MIN = 3                   # settled readings per hook type before a channel challenge can show
CHANNEL_VIEWS = 100               # and only readings with this many views (the research's bar)
MUSIC = (("bed", "the soft synth bed"), ("upbeat", "the upbeat synth track"), ("musicbox", "the music box"))
_FP = r"\b(I|I'm|I've|I'd|I'll|me|my|mine)\b"


def _json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def video(root, name, plan, feats, music_default="library"):
    """What the checks read about one video."""
    clip = os.path.join(root, "bounce", "clips", name)
    try:
        text = open(os.path.join(clip, "script.txt"), encoding="utf8").read()
    except OSError:
        text = ""
    t = _json(os.path.join(clip, "timings.json"), {})
    try:
        music = KT.music_of(name, clip, plan, music_default)[0]
    except Exception:
        music = ""
    return dict(name=name, clip=clip, plan=plan, feats=feats, sentences=SC.sentences(text),
                timings=t if isinstance(t, dict) else {}, music=music)


# ---------------------------------------------------------------- evidence: the checks
def gold_rule(v):
    """plan "highlights": {"gold": [...]} has a word from the first sentence (the rule), so it's on screen at once."""
    hl = v["plan"].get("highlights") or {}
    gold = {str(w).lower().strip('".,!?;:') for w in (hl.get("gold") or [])} if isinstance(hl, dict) else set()
    first = v["sentences"][0] if v["sentences"] else ""
    ws = {w.lower() for w in SC.words(first)} - {"in", "this", "town", "world"}
    return bool(gold & ws)


def loved_early(v):
    """Someone the narrator loves (scriptcheck's LOVED) is in one of the first 3 sentences."""
    return any(re.search(SC.LOVED, s, re.I) for s in v["sentences"][:3])


def first_person(v):
    """The narrator says I, me or my in the first 3 sentences."""
    return bool(re.search(_FP, " ".join(v["sentences"][:3])))


def hard_end(v):
    """At most END_TAIL s of picture after the last word, and no moral / part two / follow-me in the last 2 lines."""
    t = v["timings"]
    times = t.get("times") or []
    if not times or not t.get("duration"):
        return False
    if float(t["duration"]) - float(times[-1][1]) > END_TAIL:
        return False
    tail = " ".join(v["sentences"][-2:])
    return not any(re.search(rx, tail, re.I) for rx, _what in SC.BANNED)


def busy_beats(plan):
    """How many beats have more than CALM_DO actions (faces and looks don't count) or CALM_SHOTS shots, of how many."""
    beats = [b for b in plan.get("beats") or [] if isinstance(b, dict)]
    busy = 0
    for b in beats:
        acts = [d for d in b.get("do") or [] if isinstance(d, dict) and d.get("do") not in ("face", "blink", "look")]
        if len(acts) > CALM_DO or len(b.get("shots") or []) > CALM_SHOTS:
            busy += 1
    return busy, len(beats)


def calm_beats(v):
    busy, n = busy_beats(v["plan"])
    return n > 0 and busy <= CALM_SLACK * n


EVIDENCE = (
    dict(id="ev_gold_rule", level=EASY, check=gold_rule,
         text="Put the rule word in gold from the first frame",
         how='Set "highlights": {"gold": ["<the rule word>"]} in plan.json.',
         why="A test: early on-screen text may help viewers stay (the fork dropped when it lost its title card)."),
    dict(id="ev_loved_early", level=EASY, check=loved_early,
         text="Bring in a loved one by sentence 3",
         how="Mom, Dad, a sister, a best friend: someone the narrator loves, in one of the first three sentences.",
         why="A test: the winners (ours and the fork's) put the stakes on a person early."),
    dict(id="ev_hard_end", level=EASY, check=hard_end,
         text="End hard: stop on the last word",
         how="No moral, no part two, no follow-me, and at most a second of picture after the last word.",
         why="A test: wind-downs lost the fork 3-4% at the end."),
    dict(id="ev_first_person", level=STRETCH, check=first_person,
         text="Tell it in first person from the first lines",
         how='The narrator is in it: "I", "me" or "my" in the first three sentences.',
         why="A test: first-person stories held better than third-person ones (a small sample)."),
    dict(id="ev_calm_beats", level=STRETCH, check=calm_beats,
         text="Keep every beat calm",
         how="At most %d actions and %d shots in a beat (faces don't count), in all but a tenth of the beats." % (
             CALM_DO, CALM_SHOTS),
         why="A test: the fork's weakest videos stacked 6-13 events into a beat; more cuts lowered engagement."),
)


# ---------------------------------------------------------------- gaps: what no video uses yet
def _slug(s):
    return re.sub(r"\W+", "_", str(s).lower()).strip("_")


def creatures():
    """Every creature style the engine can draw, by its base name (tools/asset_previews.py CREATURES)."""
    try:
        import asset_previews as AP
        return sorted({c.split(":")[0] for c in AP.CREATURES})
    except Exception:
        return []


def gaps(used, sets, creature_names=None):
    """Every gap challenge, used or not: [dict(id, kind, level, text, how, why, open, key, name)].
    used = dict(kits=set of kit names tried, sets=..., creatures=..., music=set of modes) over every plan."""
    out = []
    for k in KT.KITS:
        out.append(dict(id="gap_kit_" + _slug(k["name"]), kind="gap", level=STRETCH, key="kits", name=k["name"],
                        text="Try the %s kit" % k["name"], how=k["what"], why="No video has tried this kit yet.",
                        open=k["name"] not in used["kits"]))
    for s in sets:
        out.append(dict(id="gap_set_" + _slug(s), kind="gap", level=EASY, key="sets", name=s,
                        text="Shoot a scene on %s" % s, how="Use the %s set for at least one beat." % s,
                        why="No video uses this set yet.", open=s not in used["sets"]))
    for c in creatures() if creature_names is None else creature_names:
        out.append(dict(id="gap_creature_" + _slug(c), kind="gap", level=STRETCH, key="creatures", name=c,
                        text="Cast a %s" % c.replace("_", " "), how="Put the %s creature in a scene." % c,
                        why="No video has this creature yet.", open=c not in used["creatures"]))
    for mode, words in MUSIC:
        out.append(dict(id="gap_music_" + mode, kind="gap", level=EASY, key="music", name=mode,
                        text="Use %s as the music" % words, how='Set "music": "%s" in plan.json.' % mode,
                        why="No video has used it yet.", open=mode not in used["music"]))
    return out


def gap_met(c, v):
    if c["key"] == "kits":
        return any(k["videos"] for k in KT.kits([(v["name"], v["clip"], v["plan"])]) if k["name"] == c["name"])
    if c["key"] == "music":
        return v["music"] == c["name"]
    return c["name"] in v["feats"].get(c["key"], set())


# ---------------------------------------------------------------- channel: only once the numbers can say it
def channel(stats, ship, day7, platform="youtube"):
    """A "your <hook> openings keep viewers better" challenge per hook type that leads, once each hook type has
    CHANNEL_MIN settled readings with CHANNEL_VIEWS+ views. day7 = {name: retention} (settled readings only), both
    on one platform (the main one; a reading without a platform is youtube)."""
    vids = stats.get("videos") or {}
    by = {}
    for n, ret in day7.items():
        v = vids.get(n) or {}
        views = max([r.get("views") or 0 for r in v.get("readings") or []
                     if (r.get("platform") or "youtube") == platform] or [0])
        if v.get("hook") and views >= CHANNEL_VIEWS:
            by.setdefault(v["hook"], []).append(ret)
    if len(by) < 2 or any(len(x) < CHANNEL_MIN for x in by.values()):
        return []
    avg = {h: sum(x) / len(x) for h, x in by.items()}
    best = max(avg, key=avg.get)
    lead = avg[best] - max(a for h, a in avg.items() if h != best)
    return [dict(id="ch_hook_" + best, kind="channel", level=EASY, key="hook", name=best, open=True,
                 text="Open with a %s hook again" % best,
                 how='Set the video\'s hook type to "%s" on the Channel page.' % best,
                 why="Your %s openings keep viewers %.1f points better on average (day 7, %d+ views)." % (
                     best, lead, CHANNEL_VIEWS))]


def pool(used, sets, stats, ship, day7, creature_names=None, platform="youtube"):
    """Every challenge (gaps used or not, so a stored pick can always be looked up), by id."""
    out = [dict(c, kind="evidence", open=True) for c in EVIDENCE]
    out += gaps(used, sets, creature_names) + channel(stats, ship, day7, platform)
    return {c["id"]: c for c in out}


def met(c, v, stats=None):
    """Whether video v meets challenge c."""
    if c["kind"] == "evidence":
        return bool(c["check"](v))
    if c["kind"] == "gap":
        return gap_met(c, v)
    if c["kind"] == "channel":
        return ((stats or {}).get("videos", {}).get(v["name"]) or {}).get("hook") == c["name"]
    return False


def pick(week, level, chal, recent, avoid=()):
    """The week's challenge id: open ones of that level not used in the last NO_REPEAT weeks; the same every time
    for the same week (a hash of the week, not random). Falls back to the other level, then to anything open."""
    open_ = sorted(i for i, c in chal.items() if c["open"] and i not in avoid)
    for cands in ([i for i in open_ if chal[i]["level"] == level and i not in recent],
                  [i for i in open_ if i not in recent], open_):
        if cands:
            return cands[zlib.crc32(week.encode()) % len(cands)]
    return None


def public(c):
    """A challenge without its check function (for JSON)."""
    return {k: v for k, v in c.items() if k != "check"}
