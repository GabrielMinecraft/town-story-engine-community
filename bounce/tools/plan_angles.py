"""Angles pass (#105): try other camera angles on hand-written shots that `check` flags.

    python make_video.py angles <name> [--apply] [--json]
    python bounce/tools/plan_angles.py <clip dir> [--apply] [--json]

Only the automatic shots (beats with no "shots") try other angles when the first one is blocked
(plan_story._auto_shots). This does the same for hand-written shots, with the same search (shot_check.angle_search):
for every shot `check` reports a camera problem on (BACK, BLOCK, INSIDE, EDGE, CUT, TINY, COVER, or a sign cut off
in that shot), it turns the shot's "az" round by the smallest step that works (OFFSETS: 20, 40, 60, 80 degrees, each
side), in two passes:
  1. an angle that clears every problem this shot has;
  2. else one that clears some of them.
A TINY shot that no turn clears also tries one size closer (wide -> medium -> close), at the planned az and then the
same turns: the subject, the height, the move and everything else in the shot stay as written.
Each try rebuilds the beat and runs check's rules on it, scored like fewercuts and nudge (plan_fewercuts.no_worse):
it must lower the beat's problem count and add no problem, angle or frame warning kind, and no person lined up with a
camera, that the beat didn't have. A shot no angle fixes is listed as "restage by hand".
Left alone: special shots (track, over, an exact cam) and beats with automatic shots (they search already). A
"world_az" shot (its az is a world direction, not round from the subject's face) turns like any other: most
hand-written shots are world_az, and nothing changes without --apply, so read the turns of deliberate reverse shots
before applying.

Without --apply it only prints what it would change. --apply keeps the old plan as plan.prev.json (like punchup,
fewercuts and nudge) and writes plan.json. --json prints the report as JSON (for a dashboard button later). Then:
`check`, `preview` (look at the contact sheets: a shot that passes check can still look wrong).
"""
import copy
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import plan_fewercuts as FC        # noqa: E402  the plan with the engine's timing, check's kinds and no_worse()

OFFSETS = (20, -20, 40, -40, 60, -60, 80, -80)   # degrees off the shot's az, smallest change first
KINDS = ("BACK", "BLOCK", "INSIDE", "EDGE", "CUT", "TINY", "COVER", "SIGN")   # per-shot camera problems
SKIP = ("track", "over", "cam")
CLOSER = {"wide": "medium", "medium": "close"}
SHOT_RE = re.compile(r"^shot (\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)s (\w+)")


def skip_why(sh):
    """Why a shot is left alone, or None."""
    for k in SKIP:
        if sh.get(k):
            return "a %s shot" % k.replace("_", " ")
    return None


def shot_msgs(msgs, start):
    """check's camera problems on the shot that starts at `start` (segment seconds)."""
    want = "%.1f" % start
    out = []
    for m in msgs:
        g = SHOT_RE.match(m)
        if g and g.group(1) == want and g.group(3) in KINDS:
            out.append(m)
    return out


def candidates(sh, msgs):
    """[(label, changes)] to try on shot sh with problems msgs, in order (see the module docstring)."""
    az = sh.get("az", 0)
    out = [("az %+d" % d, {"az": az + d}) for d in OFFSETS]
    size = sh.get("size", "medium")
    if any(" TINY: " in m for m in msgs) and size in CLOSER:
        out += [("size %s" % CLOSER[size] + ("" if d == 0 else ", az %+d" % d), {"size": CLOSER[size], "az": az + d})
                for d in (0,) + OFFSETS]
    return out


def changed(beat, k, ch):
    """The beat with shot k changed by ch (an "az" rounded to a whole degree, kept within -180..180)."""
    b = copy.deepcopy(beat)
    s = b["shots"][k]
    for key, v in ch.items():
        if key == "az":
            v = int(round((v + 180) % 360 - 180))
        s[key] = v
    return b


class _Plan(FC._Plan):
    def scene(self, i, beat=None):
        """(problem kinds, warning kinds, problem messages) of beat i or `beat` (see plan_fewercuts._kinds)."""
        import shot_check
        old = self.plan.p["beats"][i]
        if beat is not None:
            self.plan.p["beats"][i] = copy.deepcopy(beat)
        try:
            os.environ["SEG"] = str(i)
            S = self.PS.build_beat(self.plan, i)
            probs = shot_check.check(S)
            probs += ["bodies overlap: %s + %s" % (x, y) for _t, x, y, _ov in S.collisions()]
            probs += ["FX: " + m for m in getattr(S, "fx_problems", [])]
            warns = shot_check.angle_repeats(S) + shot_check.body_cuts(S)
            warns += ["marks: %s in line with %s" % (h["front"], h["back"]) for h in shot_check.lined_up(S)]
            return FC._kinds(probs), FC._kinds(warns), probs
        finally:
            self.plan.p["beats"][i] = old


def _n(c):
    return sum(c.values())


def plan_angles(clip, log=print, measure=True):
    """-> (new plan dict, report dict). Reads plan.json and timings.json; writes nothing. measure=False: don't measure
    the sets in Blender first (the tests)."""
    import shot_check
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
    rep = dict(problems_before=0, problems_after=0, flagged=0, changes=[], left=[], skipped=[])
    for i in range(len(beats)):
        base = E.scene(i)
        rep["problems_before"] += _n(base[0])
        shots = beats[i].get("shots") or []
        T0 = E.window(i)[0]
        for k in sorted(range(len(shots)), key=lambda k: E.at(i, shots[k].get("at", 0))):
            sh = shots[k]
            start = E.at(i, sh.get("at", 0))
            start = 0.0 if start < 0.06 else start
            mine = shot_msgs(base[2], start)
            if not mine:
                continue
            rep["flagged"] += 1
            where = "beat %d shot %d at %.1fs (video %.1fs) on %s" % (i, k, start, T0 + start,
                                                                     json.dumps(sh.get("on", "the group")))
            if sh.get("world_az"):
                where += " (world az)"
            why = skip_why(sh)
            if why:
                rep["skipped"].append(dict(beat=i, shot=k, text="%s: %s, left alone (%s)" % (
                    where, why, "; ".join(m.split("s ", 1)[1] for m in mine))))
                continue
            tries = {}

            def _try(n, need_all, i=i, k=k, mine=mine, base=base, start=start, cands=candidates(sh, mine)):
                label, ch = cands[n]
                if n not in tries:
                    cand = changed(beats[i], k, ch)
                    sc = E.scene(i, cand)
                    ok = FC.no_worse(sc, base) and _n(sc[0]) < _n(base[0])
                    tries[n] = (ok, shot_msgs(sc[2], start), sc, cand, label)
                ok, left, sc, cand, label = tries[n]
                if not ok or (need_all and left) or len(left) >= len(mine):
                    return None
                return tries[n]

            hit, _n_ = shot_check.angle_search(_try, offsets=range(len(candidates(sh, mine))), passes=(True, False))
            if hit is None:
                rep["left"].append(dict(beat=i, shot=k, text="%s: %s" % (
                    where, "; ".join(m.split("s ", 1)[1] for m in mine))))
                continue
            _ok, left, sc, cand, label = hit
            cleared = [m.split("s ", 1)[1] for m in mine if m not in left]
            keys = candidates(sh, mine)[_n_][1]
            beats[i] = cand
            E.plan.p["beats"][i] = cand
            rep["changes"].append(dict(
                beat=i, shot=k, change=label, set={x: cand["shots"][k][x] for x in keys},
                was={x: sh.get(x, 0 if x == "az" else "medium") for x in keys}, cleared=cleared,
                left=[m.split("s ", 1)[1] for m in left], beat_problems=[_n(base[0]), _n(sc[0])],
                text="%s: %s clears %s%s" % (where, label, "; ".join(cleared),
                                            (" (still: %s)" % "; ".join(m.split("s ", 1)[1] for m in left))
                                            if left else "")))
            log("  turn " + rep["changes"][-1]["text"])
            base = sc
            shots = beats[i]["shots"]
        rep["problems_after"] += _n(base[0])
    for b in beats:
        for key in [key for key in b if key.startswith("_")]:
            del b[key]
    plan["beats"] = beats
    return plan, rep


def run(clip, apply=False, as_json=False, measure=True):
    out = sys.stdout
    if as_json:                                     # the report alone on stdout
        sys.stdout = sys.stderr
    try:
        plan, rep = plan_angles(clip, log=(lambda *_: None) if as_json else print, measure=measure)
        name = os.path.basename(os.path.normpath(clip))
        rep["applied"] = bool(apply and rep["changes"])
        if rep["applied"]:
            p = os.path.join(clip, "plan.json")
            shutil.copyfile(p, os.path.join(clip, "plan.prev.json"))
            with open(p, "w", encoding="utf8") as f:
                json.dump(plan, f, indent=1, ensure_ascii=False)
        if not as_json:
            for r in rep["skipped"]:
                print("  skip " + r["text"])
            for r in rep["left"]:
                print("  left " + r["text"] + ": no angle fixes it, restage by hand")
            print("\nangles %s: %d problem(s), %d hand-written shot(s) flagged, %d turned (problems %d -> %d), "
                  "%d left, %d skipped" % (name, rep["problems_before"], rep["flagged"], len(rep["changes"]),
                                  rep["problems_before"], rep["problems_after"], len(rep["left"]), len(rep["skipped"])))
            if not rep["changes"]:
                print("nothing to change")
            elif not apply:
                print("nothing written: add --apply to write plan.json (the old one is kept as plan.prev.json)")
            else:
                print("wrote plan.json (old one: plan.prev.json). Next: python make_video.py check %s, then preview"
                      % name)
    finally:
        sys.stdout = out
    if as_json:
        print(json.dumps(rep, indent=1, ensure_ascii=False))
    return rep


# ------------------------------------------------------------------ tests (no Blender: the plain baseplate)
def check():
    """python bounce/tools/plan_angles.py --check: the shared search's order, the candidates, and a real pass on a
    throwaway clip (a profile turned to the lens, special shots left alone, written only with --apply)."""
    import io
    import contextlib
    import shot_check as SC
    seen = []
    r, d = SC.angle_search(lambda daz, p: seen.append((p, daz)) or (daz if (p, daz) == ("b", -40) else None),
                           offsets=(0, 40, -40), passes=("a", "b"))
    assert (r, d) == (-40, -40) and seen == [("a", 0), ("a", 40), ("a", -40), ("b", 0), ("b", 40), ("b", -40)], seen
    assert SC.angle_search(lambda daz, p: None) == (None, None)
    assert SC.OFFSETS == (0, 40, -40, 80, -80) and SC.PASSES[1] == SC.STRICT[:3], "the auto shots' search as before"
    c = candidates({"az": 170, "size": "wide"}, ["shot 0.0-1.0s TINY: leo fills 9% of the frame height"])
    assert c[0] == ("az +20", {"az": 190}) and ("size medium", {"size": "medium", "az": 170}) in c, c
    assert len(candidates({}, ["shot 0.0-1.0s BACK: leo faces 80 deg away"])) == len(OFFSETS)
    assert changed({"shots": [{"az": 170}]}, 0, {"az": 190})["shots"][0]["az"] == -170
    assert skip_why({"over": "mia"}) and not skip_why({"world_az": True}) and not skip_why({"az": 30, "follow": True})
    assert shot_msgs(["shot 1.2-2.0s BACK: x", "shot 1.2-2.0s PROP: y", "SIGN: z", "shot 0.0-1.2s EDGE: w"],
                     1.2) == ["shot 1.2-2.0s BACK: x"]
    # a shot's az is round from the subject's face: az 100 shows the side / back of leo's head (BACK); the same
    # profile in an over-the-shoulder shot is left alone
    beats = [{"place": {"leo": [0, 0, 80], "mia": [9, 0, 0]},
              "shots": [{"at": 0, "on": "leo", "size": "medium", "az": 100}]},
             {"place": {"leo": [0, 0, 80], "mia": [-3, -4, 0]},
              "shots": [{"at": 0, "on": "leo", "over": "mia", "size": "medium"}]}]
    d = SC.test_clip(beats)
    try:
        p = os.path.join(d, "plan.json")
        before = open(p, encoding="utf8").read()
        with contextlib.redirect_stdout(io.StringIO()):
            rep = run(d, apply=False, measure=False)
        assert len(rep["changes"]) == 1 and rep["changes"][0]["beat"] == 0, rep
        ch = rep["changes"][0]
        assert any(m.startswith("BACK") for m in ch["cleared"]) and not ch["left"], ch
        assert ch["set"] == {"az": 60} and ch["change"] == "az -40", ch     # +-20 and +40 still show a profile
        assert all(r["beat"] == 1 for r in rep["skipped"]), rep
        assert open(p, encoding="utf8").read() == before and not os.path.exists(os.path.join(d, "plan.prev.json")), \
            "a dry run writes nothing"
        with contextlib.redirect_stdout(io.StringIO()):
            rep = run(d, apply=True, measure=False)
        new = json.load(open(p, encoding="utf8"))["beats"]
        assert rep["applied"] and os.path.exists(os.path.join(d, "plan.prev.json")), rep
        assert new[0]["shots"][0]["az"] == ch["set"]["az"] and new[0]["shots"][0]["on"] == "leo", new[0]
        assert new[1] == json.loads(before)["beats"][1], "the skipped shot is untouched"
        with contextlib.redirect_stdout(io.StringIO()):
            rep = run(d, apply=False, measure=False)
        assert not rep["changes"] and all(r["beat"] == 1 for r in rep["skipped"] + rep["left"]), rep
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run(d, apply=False, as_json=True, measure=False)
        assert json.loads(buf.getvalue())["applied"] is False
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("angles rules: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
        sys.exit(0)
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clip")
    ap.add_argument("--apply", action="store_true", help="write plan.json (else only show what it would do)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    a = ap.parse_args()
    if a.apply:                                  # Labs (#107): --apply can be turned off in Settings
        sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
        import settings
        if not settings.lab("angles_apply"):
            sys.exit(settings.off_text("angles_apply"))
    run(os.path.abspath(a.clip), a.apply, a.json)
