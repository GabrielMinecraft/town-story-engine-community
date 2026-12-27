"""Caption word times fixed by hand on the video page (#28): drag a word along the voice's waveform, then Save.

    python tools/captime.py <name>          the guessed words and whether there's a backup to put back

timings.json = {"words", "times": [[start, end], ...], "duration", "guessed": [word index, ...], ...}, written by
bounce/tools/vo_prep.py (and audio_tools/fit_voice.py). Words never overlap there, so a saved word must stay between
its neighbours (end of the one before <= start < end <= start of the one after) and inside the voice. A word that's
moved leaves "guessed": your ears checked it.

Backup: before the first fix, timings.json is copied to timings_before_captions.json (the aligner's own times). Later
fixes keep that first copy, so Undo puts back every hand fix at once; a backup from an older voice (other words) is
replaced instead, and Undo only runs while the backup has the same words as timings.json. Each save adds a
"captions" event to the work log ({"moved", "guessed"}: word indexes), which the Golden Lantern counts (#30).

The captions in the video use the new times the next time they're drawn: preview, final or post (post redoes only the
captions and the mix from the frames already drawn).
"""
import json
import os
import shutil
import sys

import worklog as WL

BACKUP = "timings_before_captions.json"
MIN_LEN = 0.03             # seconds: the shortest a word can be
EPS = 1e-6


def _read(p):
    t = json.load(open(p, encoding="utf8"))
    if not isinstance(t, dict) or not isinstance(t.get("words"), list) or not isinstance(t.get("times"), list) \
            or len(t["words"]) != len(t["times"]):
        raise ValueError("timings.json doesn't have one time per word")
    return t


def _duration(t):
    try:
        return float(t.get("duration") or (t["times"][-1][1] if t["times"] else 0))
    except (TypeError, ValueError, IndexError):
        return 0.0


def _backup_ok(d, t):
    """The backup exists and is of this voice (the same words), so Undo can put it back."""
    b = os.path.join(d, BACKUP)
    if not os.path.exists(b):
        return False
    try:
        return _read(b)["words"] == t["words"]
    except (OSError, ValueError):
        return False


def load(d):
    """What the page's caption editor needs: words, times, duration, guessed, mtime (for the "changed since" check)
    and undo (a backup of this voice to put back)."""
    p = os.path.join(d, "timings.json")
    t = _read(p)
    n = len(t["words"])
    return dict(words=t["words"], times=[[round(float(a), 3), round(float(b), 3)] for a, b in t["times"]],
                duration=round(_duration(t), 3), guessed=sorted(i for i in set(t.get("guessed") or []) if 0 <= i < n),
                mtime=os.path.getmtime(p), undo=_backup_ok(d, t))


def _write(p, t):
    with open(p + ".tmp", "w", encoding="utf8") as f:
        json.dump(t, f, indent=0)
    os.replace(p + ".tmp", p)


def save(d, changes, mtime):
    """changes = [{"i", "start", "end"}]. Refuses if timings.json changed since mtime, or a word would overlap a
    neighbour or leave the voice. Returns load()'s answer plus moved / unguessed (word indexes)."""
    p = os.path.join(d, "timings.json")
    if mtime is None or abs(os.path.getmtime(p) - float(mtime)) > 1e-6:
        raise ValueError("timings.json changed since this page loaded it (a new voice, or another tab?): reload the "
                         "page and move the words again")
    t = _read(p)
    words, times = t["words"], [list(x) for x in t["times"]]
    dur = _duration(t)
    if not isinstance(changes, list) or not changes or len(changes) > len(words):
        raise ValueError("no words to save")
    moved = {}
    for c in changes:
        try:
            i, a, b = int(c["i"]), round(float(c["start"]), 3), round(float(c["end"]), 3)
        except (KeyError, TypeError, ValueError):
            raise ValueError("each change needs a word number, a start and an end") from None
        if not 0 <= i < len(words):
            raise ValueError("there's no word %d" % i)
        if a < -EPS or b > dur + 0.001 or b - a < MIN_LEN - EPS:
            raise ValueError("\"%s\" must be at least %g s long and inside the voice (0 to %.2f s)" % (words[i], MIN_LEN, dur))
        moved[i] = [max(0.0, a), min(b, round(dur, 3))]
    for i, ab in moved.items():
        times[i] = ab
    for i in moved:
        if i > 0 and times[i - 1][1] > times[i][0] + EPS:
            raise ValueError("\"%s\" would start before \"%s\" ends (%.2f s): words stay in order" %
                             (words[i], words[i - 1], times[i - 1][1]))
        if i + 1 < len(words) and times[i][1] > times[i + 1][0] + EPS:
            raise ValueError("\"%s\" would end after \"%s\" starts (%.2f s): words stay in order" %
                             (words[i], words[i + 1], times[i + 1][0]))
    changed = sorted(i for i in moved if [round(float(x), 3) for x in t["times"][i]] != times[i])
    if not changed:
        r = load(d)
        r.update(moved=[], unguessed=[])
        return r
    b = os.path.join(d, BACKUP)
    if not _backup_ok(d, t):                  # the first fix on this voice: keep the aligner's times
        shutil.copy2(p, b)
    guessed = set(t.get("guessed") or [])
    ung = sorted(i for i in changed if i in guessed)
    t["times"] = times
    if "guessed" in t:
        t["guessed"] = sorted(guessed - set(changed))
    _write(p, t)
    WL.record(d, "captions", moved=changed, guessed=ung)
    r = load(d)
    r.update(moved=changed, unguessed=ung)
    return r


def undo(d):
    """Put back the aligner's times from the backup (every hand fix on this voice), only while it has these words."""
    p = os.path.join(d, "timings.json")
    t = _read(p)
    if not _backup_ok(d, t):
        raise ValueError("there's nothing to put back for this voice")
    b = os.path.join(d, BACKUP)
    shutil.copyfile(b, p + ".tmp")
    os.replace(p + ".tmp", p)
    os.remove(b)
    WL.record(d, "captions", undo=True)
    return load(d)


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    d = os.path.join(WL.CLIPS, argv[0])
    r = load(d)
    print("%d words, %.1f s; guessed: %s; undo: %s" % (len(r["words"]), r["duration"],
          ", ".join("#%d %s" % (i, r["words"][i]) for i in r["guessed"]) or "none", "yes" if r["undo"] else "no"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
