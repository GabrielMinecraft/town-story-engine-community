"""Picture check on EVERY video, compared with a saved baseline.

Why: adding a word to bounce/core/picture_words.json can silently break videos that are already finished
("grabbed", "feet", "sky", "santa", "breath" each flagged old lines). The old workflow was to save every video's
PICTURE lines by hand, add the word, re-run check on all of them and compare. This does that in one command.

    python make_video.py checkall            scan every plan.json and diff against the baseline
    python make_video.py checkall --save     record the current state as the new baseline

The baseline is my-notes/picture_baseline.json (gitignored: the plans themselves are gitignored too). The scan
needs no Blender and no renders: picture_check reads plan.json only, so the whole corpus takes well under a second.

Videos already carry PICTURE problems that nobody is going to fix (old staging, words added later), so this never
demands zero. It reports CHANGES: a problem that is new since the baseline is a regression; one that disappeared is
a fix. Exit code 1 when anything is new, so it works as a gate after editing picture_words.json.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "bounce")
CLIPS = os.path.join(B, "clips")
VOCAB_FILE = os.path.join(B, "core", "picture_words.json")
BASELINE = os.path.join(ROOT, "my-notes", "picture_baseline.json")


def _picture_check():
    for p in (os.path.join(B, "tools"), os.path.join(B, "core")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import picture_check
    return picture_check


def _vocab_stamp():
    """Which vocabulary the scan ran against, so a stale baseline is obvious."""
    raw = open(VOCAB_FILE, "rb").read()
    entries = json.loads(raw.decode("utf8-sig" if raw[:3] == b"\xef\xbb\xbf" else "utf8"))["entries"]
    return {"entries": len(entries), "sha": hashlib.sha256(raw).hexdigest()[:12]}


def scan(videos=None):
    """-> {video: {"beats": n, "missing"/"waived"/"warn": [[beat, ...], ...]}}, [(video, problem)]"""
    pc = _picture_check()
    out, broken = {}, []
    for name in sorted(os.listdir(CLIPS) if os.path.isdir(CLIPS) else []):
        if videos and name not in videos:
            continue
        pp = os.path.join(CLIPS, name, "plan.json")
        if not os.path.exists(pp):
            continue                                     # no staging yet (script/voice only), not a problem
        try:
            plan = json.load(open(pp, encoding="utf8"))
            rows = pc.check_plan(plan)
        except Exception as e:                           # a BOM or a half-written plan: say so, keep going
            broken.append((name, "%s: %s" % (type(e).__name__, e)))
            continue
        v = {"beats": len(plan.get("beats", [])), "missing": [], "waived": [], "warn": []}
        for i, missing, waived, warn in rows:
            v["missing"] += [[i, w, need] for w, need in missing]
            v["waived"] += [[i, w, why] for w, why in waived]
            v["warn"] += [[i, w] for w in warn]
        out[name] = v
    return out, broken


def _keys(video, kind):
    """Identity of a finding: the beat and the word (the explanation can be reworded without counting as a change)."""
    return {(row[0], row[1]): row for row in video.get(kind, [])}


def diff(old, new):
    """-> {video: {"new": [...], "fixed": [...], "waived_new": [...], "waived_gone": [...]}}, added, removed"""
    changes = {}
    for name in sorted(set(old) & set(new)):
        o_m, n_m = _keys(old[name], "missing"), _keys(new[name], "missing")
        o_w, n_w = _keys(old[name], "waived"), _keys(new[name], "waived")
        c = {"new": [n_m[k] for k in sorted(n_m.keys() - o_m.keys())],
             "fixed": [o_m[k] for k in sorted(o_m.keys() - n_m.keys())],
             "waived_new": [n_w[k] for k in sorted(n_w.keys() - o_w.keys())],
             "waived_gone": [o_w[k] for k in sorted(o_w.keys() - n_w.keys())]}
        if any(c.values()):
            changes[name] = c
    return changes, sorted(set(new) - set(old)), sorted(set(old) - set(new))


def _count(state, kind):
    return sum(len(v[kind]) for v in state.values())


def cli(save=False, baseline=BASELINE, videos=None):
    state, broken = scan(videos)
    stamp = _vocab_stamp()
    for name, why in broken:
        print("!! %-18s plan.json could not be read -- %s" % (name, why))
    if not state:
        print("no staged videos found in %s" % CLIPS)
        return 1 if broken else 0
    print("%d video(s), %d beats, picture_words.json: %d entries (%s)"
          % (len(state), sum(v["beats"] for v in state.values()), stamp["entries"], stamp["sha"]))

    if save:
        os.makedirs(os.path.dirname(baseline), exist_ok=True)
        with open(baseline, "w", encoding="utf8") as f:
            json.dump({"vocab": stamp, "videos": state}, f, indent=1, sort_keys=True)
        print("baseline saved: %s  (%d problem(s), %d waiver(s) recorded as 'the way things are')"
              % (os.path.relpath(baseline, ROOT), _count(state, "missing"), _count(state, "waived")))
        return 0

    if not os.path.exists(baseline):
        print("\nno baseline yet (%s)." % os.path.relpath(baseline, ROOT))
        print("Current state: %d PICTURE problem(s), %d waiver(s), %d warning(s)."
              % (_count(state, "missing"), _count(state, "waived"), _count(state, "warn")))
        for name in sorted(state):
            v = state[name]
            if v["missing"]:
                print("  %-18s %d problem(s)" % (name, len(v["missing"])))
        print("\nRun  python make_video.py checkall --save  to record this, then changes show up as a diff.")
        return 0

    base = json.load(open(baseline, encoding="utf8"))
    changes, added, removed = diff(base.get("videos", {}), state)
    if base.get("vocab", {}).get("sha") != stamp["sha"]:
        print("picture_words.json changed since the baseline (%d -> %d entries)"
              % (base.get("vocab", {}).get("entries", 0), stamp["entries"]))

    new_total = sum(len(c["new"]) for c in changes.values())
    for name in sorted(changes):
        c = changes[name]
        print("\n%s" % name)
        for i, word, need in c["new"]:
            print("  NEW  beat %2d says %r but stages none of: %s" % (i, word, need))
        for i, word, _need in c["fixed"]:
            print("  fixed  beat %2d %r" % (i, word))
        for i, word, why in c["waived_new"]:
            print("  now waived  beat %2d %r: %s" % (i, word, why))
        for i, word, _why in c["waived_gone"]:
            print("  waiver gone  beat %2d %r" % (i, word))
    for name in added:
        v = state[name]
        print("\n%s (not in the baseline: new video)  %d problem(s), %d waiver(s)"
              % (name, len(v["missing"]), len(v["waived"])))
    for name in removed:
        print("\n%s (in the baseline, no plan.json now)" % name)

    if not changes and not added and not removed:
        print("\nno change: every video stages exactly what it staged at the baseline")
    elif new_total:
        print("\n%d NEW problem(s) in %d video(s). Either narrow the word, give it broader evidence, or waive it "
              "on the beat (\"not_shown\")." % (new_total, sum(1 for c in changes.values() if c["new"])))
    return 1 if new_total or broken else 0


if __name__ == "__main__":
    sys.exit(cli(save="--save" in sys.argv[1:]))
