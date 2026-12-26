"""A YouTube captions file (captions.srt) for a video, from its word timings.

The captions burned into out.mp4 are pictures, so YouTube can't read them; its auto-captions guess the words. An .srt
uploaded in YouTube Studio (Subtitles > Add language > Upload file > With timing) gives search the exact words.

Words and times come from <clip>/timings.json, or <clip>/captions.json when there is one (a dub: the spoken
language), the same files bounce/tools/post.py burns in. Times are whole-video seconds. Cues are short readable lines
in the script's own spelling and punctuation: a new cue at each sentence end and at a pause over 0.6 s, and a
sentence longer than MAX_CHARS split where its halves are most even (at a comma when there's one near the middle).

    python make_video.py srt <name>          writes bounce/clips/<name>/captions.srt (also written after final)
"""
import json
import os

MAX_CHARS = 42          # one line on a phone
GAP = 0.6               # a pause this long (s) starts a new cue
HOLD = 0.5              # a cue stays this long after its last word (never into the next cue)
MIN_CUE = 0.7           # shortest cue on screen (s), when there's room


def _words(clip):
    tm = json.load(open(os.path.join(clip, "timings.json"), encoding="utf8"))
    words, times = tm["words"], tm["times"]
    cp = os.path.join(clip, "captions.json")
    if os.path.exists(cp):
        c = json.load(open(cp, encoding="utf8"))
        words, times = c["words"], c["times"]
    return words, times, float(tm.get("duration") or (times[-1][1] if times else 0.0))


ABBREV = {"mr.", "mrs.", "ms.", "dr.", "st.", "mt.", "jr.", "sr.", "vs.", "prof.", "capt."}   # "Mr. Fogg": no break


def _end(w):
    """The word's last punctuation mark ("" for none, or a title like "Mr.")."""
    if w.lower() in ABBREV:
        return ""
    return w.rstrip('"\')”’')[-1:]


def _split(g):
    """A run of words too long for one line, split where the two halves are most even (a comma counts as a little
    shorter, so a clause stays together), again until every piece fits."""
    if len(g) < 2 or len(" ".join(x[0] for x in g)) <= MAX_CHARS:
        return [g]
    best, at = None, 1
    for k in range(1, len(g)):
        a, b = len(" ".join(x[0] for x in g[:k])), len(" ".join(x[0] for x in g[k:]))
        score = max(a, b) - (8 if _end(g[k - 1][0]) in {",", ";", ":"} else 0)
        if best is None or score < best:
            best, at = score, k
    return _split(g[:at]) + _split(g[at:])


def cues(clip):
    """[(t0, t1, text)] for the clip, in order."""
    words, times, dur = _words(clip)
    groups, cur = [], []
    for k, w in enumerate(words):                    # sentences (and runs between long pauses) first
        w = " ".join(str(w).replace("—", " - ").replace("–", " - ").split())
        if not w:
            continue
        # a set, not ".!?": "" in ".!?" is True, so a title like "Mr." would still end the cue
        if cur and (_end(cur[-1][0]) in {".", "!", "?"} or float(times[k][0]) - cur[-1][2] > GAP):
            groups.append(cur)
            cur = []
        cur.append((w, float(times[k][0]), float(times[k][1])))
    if cur:
        groups.append(cur)
    groups = [p for g in groups for p in _split(g)]  # then long sentences split into even lines
    out = []
    for i, g in enumerate(groups):
        t0 = g[0][1]
        nxt = groups[i + 1][0][1] if i + 1 < len(groups) else dur
        t1 = min(nxt, max(g[-1][2] + HOLD, t0 + MIN_CUE))
        out.append((t0, max(t1, t0 + 0.05), " ".join(x[0] for x in g)))
    return out


def _ts(t):
    ms = int(round(max(0.0, t) * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def build(clip):
    """The .srt text."""
    return "".join("%d\n%s --> %s\n%s\n\n" % (i + 1, _ts(a), _ts(b), t) for i, (a, b, t) in enumerate(cues(clip)))


def path(clip):
    return os.path.join(clip, "captions.srt")


def write(clip):
    """Write <clip>/captions.srt; returns its path. Raises FileNotFoundError without timings.json."""
    p = path(clip)
    open(p, "w", encoding="utf8", newline="\n").write(build(clip))
    return p


def fresh(clip):
    """captions.srt, rewritten when timings.json / captions.json is newer; None when the clip has no timings."""
    src = [os.path.join(clip, f) for f in ("timings.json", "captions.json") if os.path.exists(os.path.join(clip, f))]
    if not os.path.exists(os.path.join(clip, "timings.json")):
        return None
    p = path(clip)
    if not os.path.exists(p) or os.path.getmtime(p) < max(os.path.getmtime(s) for s in src):
        write(clip)
    return p
