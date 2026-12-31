"""Nudge pass: move people off the line between a shot's camera and someone else's face.

    python make_video.py nudge <name> [--apply]
    python bounce/tools/plan_nudge.py <clip dir> [--apply]

Two people at the same x (or y) are collinearity traps: from the camera one stands in front of the other, and most
BLOCK reports trace back to that (my-notes/staging-issues.md). shot_check.lined_up() finds them, in every shot of
every beat: someone between the lens and a subject's head, so near the line that their body covers the face or
nearly does. `check` lists them as `~ marks:` warnings. For each pair this tries, smallest move first:
  - the one in front stepping sideways (square to the camera's line), away from it to CLEAR it by MARGIN, or across
    it;
  - else the one behind stepping the other way;
only someone standing on their "place" mark at that moment (a walker is somewhere else), never more than MAX_NUDGE
studs (so the spacing rules in STORY_PIPELINE.md still hold: falls ~5 studs clear, a helper ~6 off, side by side
falls ~5 apart), never out of the set's stage area if the mark was in it. Each move is tried with check's rules on
the rebuilt beat (shot_check, bodies overlapping, as fewercuts scores them): it must clear that pair in that shot,
add no problem or warning kind and leave no more people lined up than before. A pair no move clears is listed as
"restage by hand" (cut to a single, or move them further than a nudge).

Without --apply it only prints what it would move. --apply keeps the old plan as plan.prev.json (like punchup and
fewercuts) and writes the new marks into plan.json. Then: `check`, `preview`. A mark moved in one beat isn't moved in
the next: a nudge is under check --continuity's 2.5 stud TELEPORT, but look at the cut.
"""
import copy
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import plan_fewercuts as FC        # noqa: E402  the plan with the engine's timing, check's kinds and no_worse()

MAX_NUDGE = 1.5            # studs: the furthest a mark moves (staging-issues: "offset them in both axes", a step)
MARGIN = 0.4               # studs: past the line's clear distance, so a sway doesn't bring the overlap back
ON_MARK = 0.5              # studs: someone this close to their "place" mark at the shot's moment stands on it


def _mark(beat, who):
    m = (beat.get("place") or {}).get(who)
    return m if isinstance(m, list) and len(m) >= 2 else None


def _stage(set_name):
    try:
        import setinfo
        info = setinfo.SETS.get(set_name) or setinfo.SETS.get((set_name or "").replace("_night", ""))
        return (info or {}).get("stage")
    except Exception:  # noqa: BLE001  (no set info: no stage limit)
        return None


def _inside(st, x, y):
    return st is None or (st[0] <= x <= st[2] and st[1] <= y <= st[3])


def moves(beat, hit, at_xy):
    """The sideways steps to try for one lined_up() hit, smallest first: [(who, dx, dy, studs)]. at_xy(name): where
    that person stands at the hit's moment (to tell whether they're on their mark)."""
    out = []
    nx, ny = hit["n"]
    side = 1.0 if hit["off"] >= 0 else -1.0
    want = hit["clear"] + MARGIN
    steps = [(hit["front"], side * (want - abs(hit["off"]))),           # the one in front, away from the line
             (hit["front"], -side * (want + abs(hit["off"]))),          # ... or across it
             (hit["back"], -side * (want - abs(hit["off"])))]           # the one behind, the other way
    for who, s in steps:
        m = _mark(beat, who)
        if m is None or abs(s) > MAX_NUDGE + 1e-9:
            continue
        x, y = at_xy(who)
        if math.hypot(x - m[0], y - m[1]) > ON_MARK:
            continue
        out.append((who, s * nx, s * ny, abs(s)))
    return sorted(out, key=lambda c: c[3])


def nudged(beat, who, dx, dy):
    """The beat with who's mark moved by (dx, dy), rounded to 0.1 stud (yaw and anything after it kept)."""
    b = copy.deepcopy(beat)
    m = list(b["place"][who])
    m[0], m[1] = round(m[0] + dx, 1), round(m[1] + dy, 1)
    b["place"][who] = m
    return b


class _Plan(FC._Plan):
    def scene(self, i, beat=None):
        """(problem kinds, warning kinds, lined_up hits, where each person stands at t) of beat i or `beat`."""
        import shot_check
        old = self.plan.p["beats"][i]
        if beat is not None:
            self.plan.p["beats"][i] = copy.deepcopy(beat)
        try:
            os.environ["SEG"] = str(i)
            S = self.PS.build_beat(self.plan, i)
            probs = shot_check.check(S)
            probs += ["bodies overlap: %s + %s" % (x, y) for _t, x, y, _ov in S.collisions()]
            warns = shot_check.angle_repeats(S) + shot_check.body_cuts(S)
            acts = {a.name: a for a in S.actors}
            at = lambda name, t: (acts[name].value("root.x", t), acts[name].value("root.y", t))   # noqa: E731
            return FC._kinds(probs), FC._kinds(warns), shot_check.lined_up(S), at
        finally:
            self.plan.p["beats"][i] = old


def describe(i, T0, h):
    """One lined_up() hit in words: this pass's report (beat i, T0 its start: video time), or with i None check's
    ~ marks line (T0 0: the beat's own time, like check's other shot lines)."""
    s = "%sshot %.1f-%.1fs: %s stands in line between the camera and %s (%.1f studs off the line, needs %.1f)" % (
        "" if i is None else "beat %d " % i, T0 + h["t0"], T0 + h["t1"], h["front"], h["back"], abs(h["off"]),
        h["clear"])
    if h["kind"] == "turned":
        s += ", so the shot turned %+d deg off its az" % h["turn"]
    return s


def _same(h, g):
    return (h["k"], h["front"], h["back"]) == (g["k"], g["front"], g["back"])


def plan_nudges(clip, log=print, measure=True):
    """-> (new plan dict, report dict). Reads plan.json and timings.json; writes nothing. measure=False: don't measure
    the sets in Blender first (the tests)."""
    with open(os.path.join(clip, "plan.json"), encoding="utf-8-sig") as f:
        plan = json.load(f)
    if not os.path.exists(os.path.join(clip, "timings.json")):
        raise FileNotFoundError("no timings.json in %s: make the voice first" % clip)
    if measure and any(b.get("set") for b in plan["beats"]):
        import set_geo
        for sn in sorted({b["set"] for b in plan["beats"] if b.get("set")}):
            set_geo.build(sn)
    E = _Plan(clip, plan["beats"])
    beats = E.plan.p["beats"]
    rep = dict(found=0, moves=[], left=[])
    for i in range(len(beats)):
        T0 = E.window(i)[0]
        base = E.scene(i)
        rep["found"] += len(base[2])
        tried = []
        while True:
            hits = [h for h in base[2] if not any(_same(h, g) for g in tried)]
            if not hits:
                break
            h = min(hits, key=lambda x: abs(x["off"]) - x["clear"])
            tried.append(h)
            what = describe(i, T0, h)
            st = _stage(beats[i].get("set"))
            done = None
            for who, dx, dy, s in moves(beats[i], h, lambda n: base[3](n, h["t"])):
                m = _mark(beats[i], who)
                cand = nudged(beats[i], who, dx, dy)
                nm = cand["place"][who]
                if _inside(st, m[0], m[1]) and not _inside(st, nm[0], nm[1]):
                    continue
                sc = E.scene(i, cand)
                if any(_same(h, g) for g in sc[2]) or len(sc[2]) > len(base[2]):
                    continue
                if not FC.no_worse(sc, base):
                    continue
                done = (who, m, nm, s, sc, cand)
                break
            if done is None:
                rep["left"].append(what)
                continue
            who, m, nm, s, sc, cand = done
            beats[i] = cand
            E.plan.p["beats"][i] = cand
            base = sc
            rep["moves"].append(dict(beat=i, who=who, frm=[m[0], m[1]], to=[nm[0], nm[1]], studs=round(s, 2),
                                     text="%s: move %s %.1f studs, [%g, %g] -> [%g, %g]" % (
                                         what, who, s, m[0], m[1], nm[0], nm[1])))
            log("  move " + rep["moves"][-1]["text"])
    for b in beats:
        for k in [k for k in b if k.startswith("_")]:
            del b[k]
    plan["beats"] = beats
    return plan, rep


def run(clip, apply=False, measure=True):
    plan, rep = plan_nudges(clip, measure=measure)
    name = os.path.basename(os.path.normpath(clip))
    if apply and rep["moves"]:
        p = os.path.join(clip, "plan.json")
        shutil.copyfile(p, os.path.join(clip, "plan.prev.json"))
        with open(p, "w", encoding="utf8") as f:
            json.dump(plan, f, indent=1, ensure_ascii=False)
    for r in rep["left"]:
        print("  left " + r + ": restage by hand (a single, or further than a %.1f stud nudge)" % MAX_NUDGE)
    print("\nnudge %s: %d lined-up pair(s) in shots, %d mark(s) moved, %d left" % (
        name, rep["found"], len(rep["moves"]), len(rep["left"])))
    if not rep["moves"]:
        print("nothing to move")
    elif not apply:
        print("nothing written: add --apply to write plan.json (the old one is kept as plan.prev.json)")
    else:
        print("wrote plan.json (old one: plan.prev.json). Next: python make_video.py check %s, then preview" % name)
    rep["applied"] = bool(apply and rep["moves"])
    return rep


# ------------------------------------------------------------------ tests (no Blender: the plain baseplate)
def check():
    """python bounce/tools/plan_nudge.py --check: the steps it tries, and a real pass on a throwaway clip (found,
    moved only with --apply)."""
    beat = {"place": {"leo": [0, -6, 0], "mia": [0, 0, 0]}}
    on = {"leo": (0.0, -6.0), "mia": (0.0, 0.0)}
    hit = dict(k=0, t=0.5, front="leo", back="mia", off=0.2, clear=1.6, u=0.6, n=(-1.0, 0.0))
    assert moves(beat, hit, lambda n: on[n]) == [], "every step over MAX_NUDGE: restage by hand"
    hit = dict(hit, off=0.6)
    m = moves(beat, hit, lambda n: on[n])
    assert [(w, round(dx, 2), round(s, 2)) for w, dx, dy, s in m] == [("leo", -1.4, 1.4), ("mia", 1.4, 1.4)], m
    assert moves(beat, hit, lambda n: (5.0, 5.0)) == [], "a walker off the mark isn't moved"
    assert moves({"place": {"mia": [0, 0]}}, hit, lambda n: on[n])[0][0] == "mia", "no mark: not moved"
    b = nudged({"place": {"leo": [1, 2, 90, 3.5]}}, "leo", 0.333, -1.06)
    assert b["place"]["leo"] == [1.3, 0.9, 90, 3.5], b
    assert _inside((-5, -5, 5, 5), 1, 1) and not _inside((-5, -5, 5, 5), 6, 1) and _inside(None, 99, 99)
    import io
    import contextlib
    import shot_check as SC
    # gus stands right in front of mia from the shot's angle: plan_story turns the shot 45 deg to see past him
    d = SC.test_clip([{"place": {"gus": [0.6, 4, 0], "mia": [0, 0, 0]}, "shots": [{"at": 0, "on": "mia"}]}])
    try:
        p = os.path.join(d, "plan.json")
        before = open(p, encoding="utf8").read()
        with contextlib.redirect_stdout(io.StringIO()):
            rep = run(d, apply=False, measure=False)
        assert rep["found"] == 1 and [m["who"] for m in rep["moves"]] == ["gus"], rep
        assert open(p, encoding="utf8").read() == before and not os.path.exists(os.path.join(d, "plan.prev.json")), \
            "a dry run writes nothing"
        with contextlib.redirect_stdout(io.StringIO()):
            rep = run(d, apply=True, measure=False)
        new = json.load(open(p, encoding="utf8"))["beats"][0]["place"]
        assert rep["applied"] and os.path.exists(os.path.join(d, "plan.prev.json")), rep
        moved = math.hypot(new["gus"][0] - 0.6, new["gus"][1] - 4)
        assert new["mia"] == [0, 0, 0] and 0.3 < moved <= MAX_NUDGE + 0.05, new
        with contextlib.redirect_stdout(io.StringIO()):
            rep = run(d, apply=False, measure=False)
        assert rep["found"] == 0, "after the nudge the planned angle is clear: %r" % rep
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("nudge rules: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
        sys.exit(0)
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clip")
    ap.add_argument("--apply", action="store_true", help="write plan.json (else only show what it would do)")
    a = ap.parse_args()
    if a.apply:                                  # Labs (#107): --apply can be turned off in Settings
        sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
        import settings
        if not settings.lab("nudge_apply"):
            sys.exit(settings.off_text("nudge_apply"))
    run(os.path.abspath(a.clip), a.apply)
