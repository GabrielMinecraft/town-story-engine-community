"""Punch-up pass: split the long holds of a staged, voiced plan.json into fresh angles.

    python make_video.py punchup <name> [--max 2.0] [--faces] [--apply]
    python bounce/tools/plan_punchup.py <clip dir> [--max 2.0] [--faces] [--apply]

For every hand-written shot that holds longer than --max seconds (default 2.0: the house style is "a new picture about
every second", and `check` stops at 3 s), it adds cuts inside it:
  - on a word start where one is near (written "wN", so they follow the voice if it's re-timed), never leaving a shot
    shorter than MIN_SHOT;
  - each a fresh angle from VARIETY, never the size + height or nearly the side of the shot before (check's angle
    repeat rule); a close-up on a group goes to one of its people, a prop or a spot is never framed close or from the
    ground;
  - tried with check's camera rules (shot_check) on the rebuilt beat: an angle that adds a problem or an angle-repeat
    warning is swapped for the next one, and a cut no angle passes is left out. `check` never gets worse;
  - and judged for being weak though check passes it (weak()): a sign the shot before showed (a counter over a head)
    cropped or gone, the subject turned more than FACE_MAX deg away. Wide shots only for small groups.
Left alone: tracking ("track"), over-the-shoulder ("over"), exact-camera ("cam") and "follow" shots; beats with
automatic shots (they already cut every 2.2 s at most).

--faces (opt-in, as a stronger face can contradict the line): on a new single-person close-up, a stronger version of
the face they have on (happy -> joy, sad -> teary...) and, every other time and only when they're not busy, a pose to
go with it (joy -> both arms up, terror -> hands on head...).

Without --apply it only prints what it would add. --apply saves the old plan as plan.prev.json (as the dashboard does)
and writes plan.json. Every added shot and action carries "punchup": true, and a new run first removes them, so it can
be run again with other settings and never touches what you staged by hand. Then: `check`, `pacing`, `preview`.

Idea from risstxx8-hue's fork (bounce/tools/plan_punchup.py), rewritten for our faces, poses and shot vocabulary.
"""
import copy
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
for _p in (HERE, os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

MAX_HOLD = 2.0             # s: a shot longer than this gets cuts (--max)
MIN_SHOT = 0.6             # s: no shot made shorter than this
SNAP = 0.3                 # s: a cut moves to a word start this close
MARK = "punchup"           # key on everything this pass adds
# (size, height, az) the new shots cycle through: our shot vocabulary (camera/shots.py), no "top". Mostly reaction
# shots (close / xclose) at small angles off the face: tried on a slow video, wide shots of one person lost them in
# the set and az 50 showed the back of a head. Wide only for a group.
VARIETY = [("close", "chest", 25), ("xclose", "chest", -15), ("medium", "chest", -30), ("close", "ground", 20),
           ("xclose", "chest", 20), ("medium", "high", 25), ("close", "chest", -25), ("wide", "chest", 30)]
FACE_MAX = 45              # deg: a new shot's single subject faces the lens at least this squarely (BACK is 70)
SMALL_GROUP = 3            # a group shot of up to this many people may go wide
SPECIAL = ("track", "over", "cam", "follow")
# --faces: a stronger version of the face on (stock faces, assets/generated/faces), and a pose that goes with it
STRONGER = {"happy": "joy", "joy": "laugh", "grin": "laugh", "laugh": "cry_laugh", "sad": "teary", "teary": "cry",
            "cry": "sob", "worried": "nervous", "nervous": "terror", "shock": "terror", "angry": "furious",
            "sus": "smug", "smug": "wink", "relief": "joy", "confused": "dizzy"}
GESTURE = {"joy": "both_arms_up", "laugh": "both_arms_up", "cry_laugh": "both_arms_up", "terror": "hands_on_head",
           "nervous": "hands_on_head", "sob": "hands_on_face", "cry": "hands_on_face", "furious": "hips",
           "wink": "arms_crossed", "smug": "arms_crossed", "dizzy": "headscrub"}
BUSY = {"walk", "run", "scurry", "carry", "fly", "land", "sink", "drop", "fall", "fall_back", "sit", "lie", "sleep",
        "eat", "hold", "hug", "give", "jump", "hop", "slide", "ride", "selfie", "photo", "draw", "help_up", "vanish",
        "hide", "get_up", "drive", "skate", "swim", "climb", "punch", "kick", "throw", "catch", "push", "pull"}


def _stock_faces():
    d = os.path.join(ROOT, "assets", "generated", "faces")
    return {f[:-4] for f in os.listdir(d) if f.endswith(".png")} if os.path.isdir(d) else set()


def strip(plan):
    """Remove everything an earlier run added (marked MARK). -> how many items."""
    n = 0
    for b in plan["beats"]:
        for key in ("shots", "do"):
            if b.get(key):
                keep = [x for x in b[key] if not (isinstance(x, dict) and x.get(MARK))]
                n += len(b[key]) - len(keep)
                b[key] = keep
    return n


class _Beats:
    """The plan with the engine's timing (plan_story.Plan), and building / checking one beat at a time."""

    def __init__(self, clip, beats):
        import plan_story as PS
        self.PS = PS
        self.plan = PS.Plan(clip)                 # reads plan.json for the timing, then uses our (stripped) beats
        keep = [{k: v for k, v in b.items() if k.startswith("_")} for b in self.plan.p["beats"]]
        self.plan.p["beats"] = [dict(copy.deepcopy(b), **t) for b, t in zip(beats, keep)]
        self.fps = PS.FPS

    def window(self, i):
        """(T0, dur): the segment's whole-frame start (what "at" is measured from) and its length."""
        b = self.plan.p["beats"][i]
        f0, f1 = self.PS.frames_of(b["_t0"], b["_t1"])
        return f0 / self.fps, (f1 - f0) / self.fps

    def at(self, i, v):
        b = self.plan.p["beats"][i]
        return self.PS._at(b, v, self.window(i)[0])

    def score(self, i, beat=None, new_at=None):
        """(problems, angle-repeat + half-out-of-frame warnings, why the new shot is weak or None) of beat i, or of
        `beat` in its place; new_at: the segment time of the shot being tried (see weak())."""
        import shot_check
        old = self.plan.p["beats"][i]
        if beat is not None:
            self.plan.p["beats"][i] = copy.deepcopy(beat)      # the build may touch it; the plan keeps its own
        try:
            os.environ["SEG"] = str(i)
            S = self.PS.build_beat(self.plan, i)
            probs = len(shot_check.check(S))
            warns = len(shot_check.angle_repeats(S)) + len(shot_check.body_cuts(S))
            return probs, warns, (weak(S, new_at) if new_at is not None else None)
        finally:
            self.plan.p["beats"][i] = old


def _sign_up(sg, t):
    """Is the sign up (and done popping in) at t?"""
    if t < sg.get("show", 0.0) + 0.22:
        return False
    on = True
    for tv, v in sorted(sg.get("vis") or [[0.0, True]], key=lambda x: x[0]):
        if tv <= t:
            on = v
    return bool(on)


FACE_COVER = 0.3          # a new shot is weak when a sign hides this share of a subject's face


def _sign_covers(S, sg, cam, t, subs):
    """The name of a subject whose face the sign's panel hides from cam at t (FACE_COVER of 9 points across the face
    on the panel, with the panel nearer the lens), else None. The panel's size is the renderer's (render/sets.py
    _sign: at least 2 studs wide, 1.7 tall, plus the rim): it's the panel that blocks, not only the letters."""
    import shot_check as SC
    view = SC._view(cam, t)
    p, right, up = view[0], view[2], view[3]
    c = SC._sign_at(sg, t)
    sz = sg.get("size", 1.0)
    if sg.get("hearts") is not None:
        w = max(2.0, (sg["hearts"] + (sg.get("empty") or 0)) * 1.55 * sz + 0.9) + 0.3
    else:
        w = max(2.0, 0.85 * len(str(sg.get("text") or "")) * sz + 1.0) + 0.3
    h = 1.7 * sz + 0.3
    yaw = math.radians(sg.get("yaw", 0.0))
    ax = [math.cos(yaw), math.sin(yaw), 0.0]
    nrm = [-math.sin(yaw), math.cos(yaw), 0.0]
    for a in subs:
        hd = SC._bounds(a, t)["head"]
        hits = 0
        for dx in (-0.45, 0.0, 0.45):                 # a 3 x 3 grid over the face, in the camera's plane
            for dz in (-0.55, -0.2, 0.15):
                q = [hd[k] + dx * right[k] + dz * up[k] for k in range(3)]
                d = SC._sub(q, p)                      # where the line from the lens to q meets the panel's plane
                den = SC._dot(d, nrm)
                if abs(den) < 1e-6:
                    continue
                u = SC._dot(SC._sub(c, p), nrm) / den
                if not 0.0 < u < 0.97:                # the panel must be between the lens and the face
                    continue
                hit = [p[k] + d[k] * u - c[k] for k in range(3)]
                if abs(SC._dot(hit, ax)) <= w / 2 and abs(hit[2]) <= h / 2:
                    hits += 1
        if hits / 9.0 >= FACE_COVER:
            return a.name
    return None


def weak(S, t_new):
    """Why the shot that starts at t_new would be a weak one, or None. check's rules only catch broken shots; on a
    slow video these passed them and still didn't work:
      - a sign in front of a subject's face (an "over" sign seen from above);
      - a sign the shot before showed readably (the counter over a head) is cropped, too small or gone;
      - a single subject turned more than FACE_MAX deg from the lens (check's BACK is 70).
    (A wide shot of one person, lost in the set, is never tried: see _angles.)"""
    import shot_check as SC
    cuts = sorted(S.cuts, key=lambda c: c[0])
    k = next((n for n, (t, _c) in enumerate(cuts) if abs(t - t_new) < 0.03), None)
    if k is None or k == 0:
        return None
    t0, cam = cuts[k]
    t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
    pt0, prev = cuts[k - 1]
    samples = [t for t in (t0 + 0.08, (t0 + t1) / 2, t1 - 0.05) if t0 <= t < t1]
    info = getattr(cam, "info", None) or {}
    subs = [a for a in info.get("subjects", []) if a.visible_at(t0 + 0.05)]
    if len(subs) == 1:
        a = subs[0]
        for t in samples:
            s = cam.sample(t)
            head = list(SC._bounds(a, t)["head"])
            yaw = a.world(t)["yaw"]
            f = [-math.sin(yaw), math.cos(yaw)]
            v = SC._norm([s["pos"][0] - head[0], s["pos"][1] - head[1], 0.0])
            ang = math.degrees(math.acos(max(-1.0, min(1.0, f[0] * v[0] + f[1] * v[1]))))
            if ang > FACE_MAX:
                return "%s faces %d deg away" % (a.name, ang)
    geo = SC._geo(S)
    hidden = SC._occ_hidden(geo, cam, t0, t1) if geo is not None else ()
    hidden_prev = SC._occ_hidden(geo, prev, pt0, t0) if geo is not None else ()
    for sg in [q for q in S.props if q.get("kind") == "sign"]:
        for t in samples:                             # a sign between the lens and a face (an "over" sign seen from
            if _sign_up(sg, t):                       # above lands on the face below it)
                hid = _sign_covers(S, sg, cam, t, subs)
                if hid:
                    return "the sign \"%s\" covers %s's face" % (sg.get("text") or "?", hid)
        tp = t0 - 0.1
        if not _sign_up(sg, tp):
            continue
        act = geo.active(prev.sample(tp)["pos"], hidden_prev) if geo is not None else None
        if SC._sign_view(S, sg, prev, tp, geo, act)[0] is not None:
            continue                                  # the shot before didn't show it either: not ours to keep
        for t in samples:
            if not _sign_up(sg, t):
                continue
            act = geo.active(cam.sample(t)["pos"], hidden) if geo is not None else None
            why = SC._sign_view(S, sg, cam, t, geo, act)[0]
            if why:
                return "the sign \"%s\" is %s" % (sg.get("text") or "?", why)
    return None


def _subject(on, size, k):
    """Who a new shot frames: the split shot's subject; a close-up on a group goes to one of its people."""
    if isinstance(on, list):
        people = [x for x in on if isinstance(x, str) and not x.startswith("prop:")]
        if size in ("close", "xclose") and people:
            return people[k % len(people)]
    return on


def _angles(prev, on, ci):
    """The VARIETY angles to try, in order from ci, that fit the subject and differ from the shot before."""
    out = []
    group = on is None or (isinstance(on, list) and 2 <= len(on) <= SMALL_GROUP)
    for j in range(len(VARIETY)):
        size, height, az = VARIETY[(ci + j) % len(VARIETY)]
        if size == "wide" and not group:
            continue                                  # one person in a wide shot is lost in the set
        if isinstance(on, dict) or (isinstance(on, str) and on.startswith("prop:")) or (
                isinstance(on, list) and all(isinstance(x, str) and x.startswith("prop:") for x in on)):
            size = "medium" if size in ("close", "xclose") else size    # a prop or a spot: never close or from below
            height = "chest" if height == "ground" else height
        if (size, height) == (prev.get("size", "medium"), prev.get("height", "chest")):
            continue                                  # (a too-similar side is check's angle-repeat warning, scored)
        if (size, height, az) not in out:
            out.append((size, height, az))
    return out


def _face_at(acts, who, t, at):
    """The face `who` has on at t from this beat's actions (a "face" action or any action's "face"), else None."""
    best = None
    for x in acts:
        if x.get("who") == who and isinstance(x.get("face"), str):
            tt = at(x.get("at", 0))
            if tt <= t + 0.05 and (best is None or tt >= best[0]):
                best = (tt, x["face"])
    return best[1] if best else None


def _stronger(acts, who, t, at, faces, ci):
    """--faces: a new face (+ maybe a pose) for `who` at t -> list of actions to add."""
    cur = _face_at(acts, who, t, at)
    new = STRONGER.get(cur) if cur else None
    if not new or new not in faces:
        return []
    if any(x.get("who") == who and x.get("face") and t + 0.05 < at(x.get("at", 0)) < t + 0.6 for x in acts):
        return []                                   # they change face themselves just after: leave it
    busy = any(x.get("who") == who and x.get("do") in BUSY for x in acts) or any(
        x.get("who") == who and x.get("do") != "face" and abs(at(x.get("at", 0)) - t) < 1.0 for x in acts)
    pose = GESTURE.get(new)
    if pose and not busy and ci % 2 == 0:
        return [{"who": who, "do": "pose", "pose": pose, "face": new, "at": None, MARK: True}]
    return [{"who": who, "do": "face", "face": new, "at": None, MARK: True}]


def plan_cuts(clip, max_hold=MAX_HOLD, faces=False, log=print):
    """-> (new plan dict, report dict). Reads plan.json and timings.json; writes nothing."""
    with open(os.path.join(clip, "plan.json"), encoding="utf-8-sig") as f:
        plan = json.load(f)
    if not os.path.exists(os.path.join(clip, "timings.json")):
        raise FileNotFoundError("no timings.json in %s: make the voice first (cuts land on its words)" % clip)
    removed = strip(plan)
    if any(b.get("set") for b in plan["beats"]):
        import set_geo                            # set dressing for the camera rules, measured once per set
        for sn in sorted({b["set"] for b in plan["beats"] if b.get("set")}):
            set_geo.build(sn)
    E = _Beats(clip, plan["beats"])
    stock = _stock_faces() if faces else set()
    rep = dict(removed=removed, beats=[], shots=0, faces=0, poses=0, dropped=0)
    ci = 0
    for i, b in enumerate(E.plan.p["beats"]):
        shots = b.get("shots") or []
        if not shots:
            continue
        T0, dur = E.window(i)
        at = lambda v, i=i: E.at(i, v)
        order = sorted(range(len(shots)), key=lambda k: at(shots[k].get("at", 0)))
        starts = [at(shots[k].get("at", 0)) for k in order]
        words = [w - T0 for w in b["_wt"]]
        base = E.score(i)
        added, beat_log = [], []
        for n_, k in enumerate(order):
            s = shots[k]
            a = starts[n_]
            e = starts[n_ + 1] if n_ + 1 < len(starts) else dur
            if e - a <= max_hold + 0.05 or any(s.get(x) for x in SPECIAL):
                continue
            n = math.ceil((e - a) / max_hold) - 1
            prev, last = s, a
            for j in range(1, n + 1):
                t = a + (e - a) * j / (n + 1)
                near = [(abs(w - t), wi) for wi, w in enumerate(words)
                        if abs(w - t) <= SNAP and w - last >= MIN_SHOT and e - w >= MIN_SHOT]
                if near:
                    wi = min(near)[1]
                    t, when = words[wi], "w%d" % wi
                else:
                    when = round(t - (b["_t0"] - T0), 2)  # numeric "at" counts from the beat's exact start
                if t - last < MIN_SHOT or e - t < MIN_SHOT:
                    continue
                done, why = None, []
                for size, height, az in _angles(prev, s.get("on"), ci):
                    on = _subject(s.get("on"), size, ci + j)
                    sh = {"at": when, "size": size, "height": height, "az": az, MARK: True}
                    if on is not None:
                        sh["on"] = on
                    if size == "xclose":
                        sh["punch"] = round(when + 0.12, 2) if isinstance(when, float) else when + "+0.12"
                    trial = dict(b, shots=shots + added + [sh])
                    extra = []
                    if faces and isinstance(on, str) and not on.startswith("prop:") and size in ("close", "xclose"):
                        extra = _stronger(b.get("do", []), on, t, at, stock, ci)
                        for x in extra:
                            x["at"] = when
                        trial["do"] = (b.get("do") or []) + extra
                    sc = E.score(i, trial, new_at=t)
                    if sc[0] <= base[0] and sc[1] <= base[1] and sc[2] is None:
                        done = (sh, extra)
                        break
                    why.append("%s %s az %d: %s" % (size, height, az, sc[2] or (
                        "a check problem" if sc[0] > base[0] else "an angle / frame warning")))
                ci += 1
                if done is None:
                    rep["dropped"] += 1
                    beat_log.append("    %.2fs: no angle works, left out (%s)" % (T0 + t, "; ".join(why[:3])))
                    continue
                sh, extra = done
                added.append(sh)
                if extra:
                    b["do"] = (b.get("do") or []) + extra
                    rep["faces"] += 1
                    rep["poses"] += sum(1 for x in extra if x["do"] == "pose")
                beat_log.append("    %.2fs (%s): %s %s az %d on %s%s" % (
                    T0 + t, when, sh["size"], sh["height"], sh["az"], json.dumps(sh.get("on", "the group")),
                    "".join(", %s %s" % (x["do"], x.get("pose") or x["face"]) for x in extra)))
                prev, last = sh, t
        if added:
            b["shots"] = shots + added
            rep["shots"] += len(added)
            rep["beats"].append(i)
            log("beat %2d (%.1f-%.1fs): +%d cut(s)" % (i, T0, T0 + dur, len(added)))
            for ln in beat_log:
                log(ln)
        elif beat_log:
            log("beat %2d (%.1f-%.1fs): nothing added" % (i, T0, T0 + dur))
            for ln in beat_log:
                log(ln)
    for b in E.plan.p["beats"]:
        for k in [k for k in b if k.startswith("_")]:
            del b[k]
    plan["beats"] = E.plan.p["beats"]
    return plan, rep


def run(clip, max_hold=MAX_HOLD, faces=False, apply=False):
    plan, rep = plan_cuts(clip, max_hold, faces)
    name = os.path.basename(os.path.normpath(clip))
    print("\npunchup %s (holds over %.2g s): %d cut(s) in %d beat(s)%s%s%s" % (
        name, max_hold, rep["shots"], len(rep["beats"]),
        ", %d stronger face(s) (%d with a pose)" % (rep["faces"], rep["poses"]) if faces else "",
        ", %d left out (no angle passed)" % rep["dropped"] if rep["dropped"] else "",
        "; replaces %d item(s) from the last run" % rep["removed"] if rep["removed"] else ""))
    if not apply:
        print("nothing written: add --apply to write plan.json (the old one is kept as plan.prev.json)")
        return rep
    p = os.path.join(clip, "plan.json")
    shutil.copyfile(p, os.path.join(clip, "plan.prev.json"))
    with open(p, "w", encoding="utf8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
    print("wrote plan.json (old one: plan.prev.json). Next: python make_video.py check %s, then pacing / preview"
          % name)
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clip")
    ap.add_argument("--max", type=float, default=MAX_HOLD, help="split shots longer than this (s)")
    ap.add_argument("--faces", action="store_true", help="stronger faces (+ a pose) on new close-ups")
    ap.add_argument("--apply", action="store_true", help="write plan.json (else only show what it would do)")
    a = ap.parse_args()
    run(os.path.abspath(a.clip), a.max, a.faces, a.apply)
