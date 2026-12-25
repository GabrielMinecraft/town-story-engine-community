"""Continuity across the cut between two beats in the same place: warnings, not problems (make_video.py check
prints them as "~ continuity:" with --continuity; opt-in, because finished videos cut on purpose a lot). From seiussfy3's fork (their tools/continuity_check.py), cut down to what our
engine has: no doors, bridge beats or countdowns, and no PLACE JUMP rule, because a town story cuts between places
all the time.

    warns = check(beats, scenes)      # plan["beats"] and the built Scene of every beat, in order

  TELEPORT   someone ends a beat in one spot and starts the next more than 2.5 studs away, in the same set
  POSTURE    sitting at the end of one beat and standing at the start of the next (or the other way round)
  REAPPEAR   someone was hidden (vanish, hide...) at the end of a beat and is simply back at the start of the next
  PROP JUMP  something in someone's hand at the end of a beat is gone at the start of the next, or appears
             (this one also across places: what you hold, you still hold)

"cut_ok": "why" on the later beat silences its cut (a time skip, a dream...).
"""
import math

SIT_DEG = 45.0        # both legs swung forward past this: sitting
TELEPORT = 2.5        # studs; small re-blocking between beats reads fine


def _base(name):
    return (name or "")[:-6] if (name or "").endswith("_night") else (name or "")


def _held(a, t):
    return {str(h[0]).split(":")[0] for h in (getattr(a, "held", None) or []) if h[1] - 1e-3 <= t <= h[2] + 1e-3}   # fork:bite = fork


def _state(S, t):
    out = {}
    for a in S.actors:
        if getattr(a, "extra", False) or a.name.startswith("_"):
            continue
        p = a.sample(t)
        out[a.name] = dict(x=a.value("root.x", t), y=a.value("root.y", t), vis=a.visible_at(t),
                           sit=p.get("lleg.swing", 0.0) > SIT_DEG and p.get("rleg.swing", 0.0) > SIT_DEG,
                           held=_held(a, t), present=any(v for _, v in a.visible))
    return out


def check(beats, scenes):
    warns = []
    ends = [_state(S, max(0.0, S.duration - 0.04)) for S in scenes]
    starts = [_state(S, 0.02) for S in scenes]
    for i in range(len(scenes) - 1):
        A, B = beats[i], beats[i + 1]
        if B.get("cut_ok"):
            continue
        tag = "beat %d -> %d" % (i, i + 1)
        same = _base(A.get("set")) == _base(B.get("set"))
        for n, s1 in ends[i].items():
            s2 = starts[i + 1].get(n)
            if not s2 or not s1["present"] or not s2["present"]:
                continue
            if same and s1["vis"] and s2["vis"]:
                d = math.hypot(s1["x"] - s2["x"], s1["y"] - s2["y"])
                if d > TELEPORT:
                    warns.append("%s TELEPORT: %s ends beat %d at (%.1f, %.1f) and starts beat %d at (%.1f, %.1f), "
                                 "%.1f studs away in the same place: start where they ended, or show the move" % (
                                     tag, n, i, s1["x"], s1["y"], i + 1, s2["x"], s2["y"], d))
                if s1["sit"] != s2["sit"]:
                    warns.append("%s POSTURE: %s is %s at the end of beat %d but %s at the start of beat %d" % (
                        tag, n, "sitting" if s1["sit"] else "standing", i, "sitting" if s2["sit"] else "standing",
                        i + 1))
            elif same and not s1["vis"] and s2["vis"]:
                warns.append("%s REAPPEAR: %s is gone at the end of beat %d and simply back at the start of beat "
                             "%d: bring them back on screen (reappear, walk in) or keep them out" % (tag, n, i, i + 1))
            if s1["vis"] and s2["vis"]:
                for it in sorted(s1["held"] - s2["held"]):
                    warns.append("%s PROP JUMP: %s holds %s at the end of beat %d but not at the start of beat %d "
                                 "(hold it on, or show it put down / given)" % (tag, n, it, i, i + 1))
                for it in sorted(s2["held"] - s1["held"]):
                    warns.append("%s PROP JUMP: %s suddenly holds %s at the start of beat %d (show it picked up / "
                                 "handed over)" % (tag, n, it, i + 1))
    return warns
