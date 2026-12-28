"""Fewer-cuts pass (#79): merge neighbouring shots of a staged plan.json so the video cuts less often.

    python make_video.py fewercuts <name> [--target 1.4] [--max 2.8] [--two-shots] [--apply] [--json]
    python bounce/tools/plan_fewercuts.py <clip dir> [--target 1.4] [--max 2.8] [--two-shots] [--apply] [--json]

The opposite of punchup. `check` warns past 70 cuts a minute (make_video.CUTS_PER_MIN); the most-viewed Roblox-look
Shorts hold a shot about 1.4 s (~43 cuts a minute). This merges a hand-written shot into the one before it, shortest
pairs first, until the video holds a shot --target seconds on average (or nothing more can merge), when:
  - both shots are in the same beat (every beat starts with a cut, so beats are never merged), and the later one
    isn't the beat's first;
  - they frame the same subject ("on") at a similar size (one step apart at most: wide, medium, close, xclose);
  - the merged shot holds --max seconds at most (default 2.8: `check` stops at 3 s);
  - neither is a special shot (track, over, cam, follow), the later one has no "kick" or "crash" (an impact, or a
    push built to cut right after it) and the earlier one has no "crash";
  - a "punch" on the later shot moves onto the merged one (the push-in stays, without the cut), unless the earlier
    shot has its own punch: then they stay apart;
  - and check's camera rules on the rebuilt beat (shot_check, as punchup scores them) find no problem and no angle /
    frame warning that wasn't there before (compared by kind and who, not by count: a merge that fixes one problem
    but makes another is refused).
Beats with automatic shots (no "shots") are left alone, and so is the hook: no cut in the first HOOK (3) seconds
is merged away.

--two-shots (opt-in: a cut to the one reacting is often the point): a pair on different subjects (the speaker, then
the one reacting) may become one shot holding both, when together they're 2-3 people or props (no spots), neither
shot is a close-up, they stand TWO_SPREAD (5) studs apart at most (further apart, one shot makes them small: the
hand-staged two-shots stand 3-5 apart), and check's rules pass at one of a few angles (the earlier shot's, straight
on, the later's). It's "medium", or "wide" for three. Same-subject merges always go first.

Without --apply it only prints what it would merge, with the cuts a minute before and after. --apply keeps the old
plan as plan.prev.json (like punchup and the dashboard) and writes plan.json. --json prints the report as JSON (the
dashboard's Fewer cuts button). Then: `check`, `pacing`, `preview`.
"""
import collections
import copy
import json
import math
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import plan_punchup as PU          # noqa: E402  the plan with the engine's timing and check's camera rules (_Beats)

TARGET = 1.4               # s: the average shot to aim for (60 / 1.4 = ~43 cuts a minute)
MAX_HOLD = 2.8             # s: no merged shot longer than this (`check` stops at 3 s)
SIZES = {"wide": 0, "medium": 1, "close": 2, "xclose": 3}
SPECIAL = PU.SPECIAL       # track, over, cam, follow: left alone
NO_MERGE_LATER = ("kick", "crash")
NO_MERGE_EARLIER = ("crash",)
HOOK = 3.0                 # s: no merges in the hook (the opening's fast cuts stop the swipe)
TWO_MAX = 3                # a two-shot holds at most this many people or props
TWO_SIZES = ("wide", "medium")
TWO_SPREAD = 5.0           # studs: the furthest apart a two-shot's subjects may stand


def _names(on):
    """The people / props a shot is on, as a list of names, or None for a spot or the whole group."""
    if isinstance(on, str):
        return [on]
    if isinstance(on, list) and all(isinstance(x, str) for x in on):
        return list(on)
    return None


def _subject(on):
    """A shot's subject, comparable: a list in any order is the same group."""
    if isinstance(on, list):
        return tuple(sorted(json.dumps(x, sort_keys=True) for x in on))
    return json.dumps(on, sort_keys=True)


def can_merge(a, b, two=False):
    """Why shot b can't merge into shot a (the one before it in the same beat), or None when it can. two: shots on
    different subjects may become a two-shot (two_shot())."""
    for s, who in ((a, "the earlier"), (b, "the later")):
        sp = [k for k in SPECIAL if s.get(k)]
        if sp:
            return "%s shot is a %s shot" % (who, sp[0])
    k = next((k for k in NO_MERGE_LATER if k in b), None)
    if k:
        return "the later shot has a %s" % k
    if any(k in a for k in NO_MERGE_EARLIER):
        return "the earlier shot ends on a crash"
    if "punch" in a and "punch" in b:
        return "both have a punch"
    if _subject(a.get("on")) != _subject(b.get("on")):
        if not two:
            return "a different subject"
        na, nb = _names(a.get("on")), _names(b.get("on"))
        if na is None or nb is None:
            return "a different subject (a spot or the whole group)"
        if len(dict.fromkeys(na + nb)) > TWO_MAX:
            return "more than %d in a two-shot" % TWO_MAX
        if a.get("size", "medium") not in TWO_SIZES or b.get("size", "medium") not in TWO_SIZES:
            return "a close-up (kept as its own shot)"
        return None
    ra, rb = SIZES.get(a.get("size", "medium")), SIZES.get(b.get("size", "medium"))
    if ra is None or rb is None or abs(ra - rb) > 1:
        return "sizes too far apart (%s, %s)" % (a.get("size", "medium"), b.get("size", "medium"))
    return None


def merged(a, b):
    """Shot a holding through b: b's punch (and its amount) moves onto it."""
    m = copy.deepcopy(a)
    if "punch" in b:
        m["punch"] = b["punch"]
        if "punch_amount" in b:
            m["punch_amount"] = b["punch_amount"]
    return m


def two_shot(a, b, az):
    """One shot holding a's and b's subjects (b's punch moves onto it), at az."""
    m = merged(a, b)
    on = list(dict.fromkeys(_names(a.get("on")) + _names(b.get("on"))))
    m.update(on=on, size="wide" if len(on) >= 3 else "medium", az=az)
    return m


def _trials(a, b):
    """The merged shots to try for a pair, in order: one for the same subject, a few angles for a two-shot."""
    if _subject(a.get("on")) == _subject(b.get("on")):
        return [merged(a, b)]
    return [two_shot(a, b, az) for az in dict.fromkeys([a.get("az", 0), 0, b.get("az", 0)])]


def _kinds(msgs):
    """check's messages as comparable kinds: the shot's times and other numbers left out ("BACK: pell faces # deg
    away ...")."""
    return collections.Counter(re.sub(r"\d+(?:\.\d+)?", "#", re.sub(r"^shot [\d.]+-[\d.]+s ", "", m)) for m in msgs)


def no_worse(sc, base):
    """True when build() result sc adds no problem or warning kind that base doesn't have."""
    return not (sc[0] - base[0]) and not (sc[1] - base[1])


class _Plan(PU._Beats):
    def build(self, i, beat=None, spread_at=None):
        """(problem kinds, warning kinds, cuts, spread) of beat i, or of `beat` in its place (see _kinds). spread: how
        far apart (studs) the subjects of the shot starting at spread_at stand, 0.3 s in (None without spread_at)."""
        import shot_check
        old = self.plan.p["beats"][i]
        if beat is not None:
            self.plan.p["beats"][i] = copy.deepcopy(beat)
        try:
            os.environ["SEG"] = str(i)
            S = self.PS.build_beat(self.plan, i)
            probs = _kinds(shot_check.check(S))           # (prepares the scene)
            return (probs, _kinds(shot_check.angle_repeats(S) + shot_check.body_cuts(S)), max(1, len(S.cuts)),
                    None if spread_at is None else _spread(S, spread_at))
        finally:
            self.plan.p["beats"][i] = old


def _spread(S, t0):
    """How far apart (studs, on the ground) the subjects of the shot starting at t0 stand, 0.3 s in."""
    cut = min(S.cuts, key=lambda c: abs(c[0] - t0))
    t = cut[0] + 0.3
    pts = []
    for a in (getattr(cut[1], "info", None) or {}).get("subjects", []):
        if hasattr(a, "value"):
            pts.append((a.value("root.x", t), a.value("root.y", t)))
        elif isinstance(a, dict) and a.get("pos"):
            pts.append((a["pos"][0], a["pos"][1]))
    return max([math.dist(p, q) for p in pts for q in pts] or [0.0])


def _spans(E, i, shots):
    """[(start, end)] of each shot in time order (segment time) and that order."""
    _T0, dur = E.window(i)
    order = sorted(range(len(shots)), key=lambda k: E.at(i, shots[k].get("at", 0)))
    starts = [max(0.0, E.at(i, shots[k].get("at", 0))) for k in order]
    starts = [0.0 if t < 0.06 else t for t in starts]
    return [(starts[n], starts[n + 1] if n + 1 < len(starts) else dur) for n in range(len(order))], order


def plan_merges(clip, target=TARGET, max_hold=MAX_HOLD, two=False, log=print):
    """-> (new plan dict, report dict). Reads plan.json and timings.json; writes nothing."""
    with open(os.path.join(clip, "plan.json"), encoding="utf-8-sig") as f:
        plan = json.load(f)
    if not os.path.exists(os.path.join(clip, "timings.json")):
        raise FileNotFoundError("no timings.json in %s: make the voice first" % clip)
    if any(b.get("set") for b in plan["beats"]):
        import set_geo
        for sn in sorted({b["set"] for b in plan["beats"] if b.get("set")}):
            set_geo.build(sn)
    E = _Plan(clip, plan["beats"])
    beats = E.plan.p["beats"]
    dur = sum(E.window(i)[1] for i in range(len(beats)))
    base = [E.build(i) for i in range(len(beats))]          # (kinds, kinds, cuts, None)
    cuts0 = sum(x[2] for x in base)
    cuts = cuts0
    want = dur / target                            # shots the video should have at the target
    rep = dict(seconds=round(dur, 2), target=target, max_hold=max_hold, two_shots=two, shots_before=cuts0, merges=[],
               refused=[],
               per_min_before=round(cuts0 / dur * 60, 1) if dur else 0)
    tried = set()                                  # (beat, at of the later shot) a check refused
    while cuts > want:
        cands = []
        for i, b in enumerate(beats):
            shots = b.get("shots") or []
            if len(shots) < 2:
                continue
            spans, order = _spans(E, i, shots)
            for n in range(1, len(order)):
                a, s = shots[order[n - 1]], shots[order[n]]
                key = (i, json.dumps(s.get("at")))
                if key in tried or can_merge(a, s, two):
                    continue
                hold = spans[n][1] - spans[n - 1][0]
                if E.window(i)[0] + spans[n][0] < HOOK:
                    continue                           # the hook keeps its cuts
                if hold <= max_hold + 1e-6:
                    is_two = _subject(a.get("on")) != _subject(s.get("on"))
                    cands.append((is_two, hold, i, n, order))
        if not cands:
            break
        cands.sort(key=lambda c: (c[0], c[1], c[2], c[3]))
        done = False
        for is_two, hold, i, n, order in cands:
            b = beats[i]
            shots = b["shots"]
            ka, kb = order[n - 1], order[n]
            T0 = E.window(i)[0]
            t_b = T0 + _spans(E, i, shots)[0][n][0]
            if is_two:
                what = "beat %d at %.2fs: the shot on %s and the one on %s become one two-shot, %.2fs%s" % (
                    i, T0 + _spans(E, i, shots)[0][n - 1][0], json.dumps(shots[ka].get("on")),
                    json.dumps(shots[kb].get("on")), hold, ", the punch kept" if "punch" in shots[kb] else "")
            else:
                what = "beat %d at %.2fs: the %s shot on %s holds %.2fs%s" % (
                    i, t_b, shots[kb].get("size", "medium"), json.dumps(shots[kb].get("on", "the group")), hold,
                    ", its punch moves onto it" if "punch" in shots[kb] else "")
            new, sc, why = None, None, ""
            t_a = _spans(E, i, shots)[0][n - 1][0]
            for m in _trials(shots[ka], shots[kb]):
                cand = [m if k == ka else s for k, s in enumerate(shots) if k != kb]
                sc = E.build(i, dict(b, shots=cand), spread_at=t_a if is_two else None)
                if is_two and sc[3] > TWO_SPREAD:
                    why = "they stand %.1f studs apart: too small in one shot" % sc[3]
                    break                              # (the angle doesn't change where they stand)
                if no_worse(sc, base[i]):
                    new = cand
                    break
                added = list((sc[0] - base[i][0]) + (sc[1] - base[i][1]))
                why = "check: " + (added[0] if added else "?")
            if new is None:
                tried.add((i, json.dumps(shots[kb].get("at"))))
                rep["refused"].append("%s (%s)" % (what, why))
                continue
            if is_two:                                 # m: the two-shot that passed
                what += " (%s, az %s)" % (m["size"], m["az"])
            beats[i] = dict(b, shots=new)
            E.plan.p["beats"][i] = beats[i]
            cuts += sc[2] - base[i][2]
            base[i] = sc[:3] + (None,)
            rep["merges"].append(dict(beat=i, at=round(t_b, 2), hold=round(hold, 2), punch="punch" in shots[kb],
                                      two=is_two, text=what))
            done = True
            break
        if not done:
            break
    rep.update(shots_after=cuts, per_min_after=round(cuts / dur * 60, 1) if dur else 0,
               avg_before=round(dur / cuts0, 2) if cuts0 else 0, avg_after=round(dur / cuts, 2) if cuts else 0,
               reached=cuts <= want)
    for b in beats:
        for k in [k for k in b if k.startswith("_")]:
            del b[k]
    plan["beats"] = beats
    return plan, rep


def run(clip, target=TARGET, max_hold=MAX_HOLD, apply=False, as_json=False, two=False):
    quiet = (lambda *a, **k: None) if as_json else print
    plan, rep = plan_merges(clip, target, max_hold, two, log=quiet)
    name = os.path.basename(os.path.normpath(clip))
    if apply and rep["merges"]:
        p = os.path.join(clip, "plan.json")
        shutil.copyfile(p, os.path.join(clip, "plan.prev.json"))
        with open(p, "w", encoding="utf8") as f:
            json.dump(plan, f, indent=1, ensure_ascii=False)
    rep["applied"] = bool(apply and rep["merges"])
    if as_json:
        print(json.dumps(rep, ensure_ascii=False))
        return rep
    for m in rep["merges"]:
        print("  merge " + m["text"])
    for r in rep["refused"]:
        print("  kept  " + r)
    print("\nfewercuts %s%s: %d merge(s): %d -> %d shots, %.0f -> %.0f cuts a minute, a shot every %.2f -> %.2f s%s" % (
        name, " (with two-shots)" if two else "", len(rep["merges"]), rep["shots_before"], rep["shots_after"], rep["per_min_before"],
        rep["per_min_after"], rep["avg_before"], rep["avg_after"],
        "" if rep["reached"] else " (the %.1f s target needs merges the rules don't allow)" % target))
    if not rep["merges"]:
        print("nothing to merge")
    elif not apply:
        print("nothing written: add --apply to write plan.json (the old one is kept as plan.prev.json)")
    else:
        print("wrote plan.json (old one: plan.prev.json). Next: python make_video.py check %s, then pacing / preview"
              % name)
    return rep


# ------------------------------------------------------------------ tests (no Blender, no clip: the rules only)
def check():
    """python bounce/tools/plan_fewercuts.py --check: which pairs may merge."""
    leo = lambda **k: dict({"on": "leo", "size": "medium", "height": "chest", "az": 20, "at": 0}, **k)
    assert can_merge(leo(), leo(size="close", at="w3")) is None, "same subject, one size apart"
    assert can_merge(leo(), leo(on="mia", at="w3")) == "a different subject"
    assert can_merge(leo(size="wide"), leo(size="close")).startswith("sizes too far apart")
    assert can_merge(leo(), leo(kick="w4")) == "the later shot has a kick"
    assert can_merge(leo(), leo(crash="w4")) == "the later shot has a crash"
    assert can_merge(leo(crash="w2"), leo()) == "the earlier shot ends on a crash"
    assert can_merge(leo(follow=True), leo()) == "the earlier shot is a follow shot"
    assert can_merge(leo(), leo(track="mia")) == "the later shot is a track shot"
    assert can_merge(leo(punch="w1"), leo(punch="w4")) == "both have a punch"
    assert can_merge(leo(kick="w1"), leo(punch="w4")) is None, "a kick on the earlier shot stays on it"
    g1, g2 = leo(on=["leo", "mia"]), leo(on=["mia", "leo"])
    assert can_merge(g1, g2) is None, "a group in any order is the same group"
    m = merged(leo(punch_amount=0.2), leo(punch="w4", punch_amount=0.15, az=-30))
    assert m["punch"] == "w4" and m["punch_amount"] == 0.15 and m["az"] == 20, m
    m = merged(leo(kick="w1"), leo())
    assert m == leo(kick="w1") and "punch" not in m
    mia = leo(on="mia", az=-30, at="w3", punch="w4")
    assert can_merge(leo(), mia) == "a different subject", "two-shots are opt-in"
    assert can_merge(leo(), mia, two=True) is None
    assert can_merge(leo(size="close"), mia, two=True) == "a close-up (kept as its own shot)"
    assert can_merge(leo(on=["leo", "nora"]), leo(on=["mia", "dad"]), two=True).startswith("more than 3")
    assert can_merge(leo(on={"x": 1, "y": 2}), mia, two=True).startswith("a different subject (a spot")
    assert can_merge(leo(punch="w1"), mia, two=True) == "both have a punch"
    m = two_shot(leo(), mia, 0)
    assert m["on"] == ["leo", "mia"] and m["size"] == "medium" and m["az"] == 0 and m["punch"] == "w4", m
    assert two_shot(leo(on=["leo", "nora"]), mia, 5)["size"] == "wide"
    assert [x["az"] for x in _trials(leo(), mia)] == [20, 0, -30] and len(_trials(leo(), leo(at="w2"))) == 1
    k = _kinds(["shot 0.0-1.5s BACK: pell faces 91 deg away from the lens (side/back of the head)",
                "SIGN: \"psst...\" is never fully on screen"])
    k2 = _kinds(["shot 0.4-2.1s BACK: pell faces 80 deg away from the lens (side/back of the head)"])
    assert not (k2 - k), "the same problem at other times and numbers is not new"
    sign_only = (_kinds(['SIGN: "psst..." is never fully on screen']), collections.Counter(), 1)
    swapped = (_kinds(["shot 0.0-1.5s BACK: pell faces 91 deg away from the lens (side/back of the head)"]),
               collections.Counter(), 1)
    assert not no_worse(swapped, sign_only), "one problem fixed, another made: refused"
    assert no_worse((collections.Counter(), collections.Counter(), 1), sign_only), "fixing one is fine"
    print("fewercuts rules: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check()
        sys.exit(0)
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clip")
    ap.add_argument("--target", type=float, default=TARGET, help="the average shot to aim for (s)")
    ap.add_argument("--max", type=float, default=MAX_HOLD, help="no merged shot longer than this (s)")
    ap.add_argument("--apply", action="store_true", help="write plan.json (else only show what it would do)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--two-shots", action="store_true", help="a speaker + reactor pair may become one shot of both")
    a = ap.parse_args()
    run(os.path.abspath(a.clip), a.target, a.max, a.apply, a.json, a.two_shots)
