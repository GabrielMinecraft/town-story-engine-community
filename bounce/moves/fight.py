"""Fight kit (2026-12-23): punches, a high kick, a guard stance, and the other side of a hit (stagger, knockback,
block, dodge), plus a double-take. Kid-safe cartoon fighting: fists and feet only, no weapons, no blood; a hit is a
stagger, a skid or (with the `fall` verb) a fall.

Adapted from sahilstha0007's fork (bounce/moves/combat.py and social.py, MIT), re-timed to this engine's habit:
every strike LANDS at t (the wind-up comes before it), like act.slap, stomp and kick_ball. Angles are on the R6
channels (anim.py): swing forward +, raise sideways outward +, torso.twist turns left +, so a right-hand punch
cocks the torso right (twist -) and drives it left (twist +). Crouches dip root.z a little below 0, like act.shock
(-0.28) and act.slap (-0.4).

Pure motion: sounds, impacts, dust and camera shake are added by plan_story (the `punch` / `kick` "high" / `guard`
/ `dodge` / `block` / `stagger` / `knockback` / `double_take` verbs). Each function returns when the body is back
at rest.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "core")]
import act as A  # noqa: E402
import walk as W  # noqa: E402

F = A.F

# The guard: fists up in front of the chin, side-on, knees soft. A boxer's guard; "brawler" is lower and wider.
# R6 arms are straight blocks (no elbows), so the fists get to the chin by swinging the arm up past level (100+)
# and in across the chest (raise -); the fork's R15 numbers (swing ~75) read as arms held out like a zombie.
GUARD = {
    "box": {"larm.swing": 112, "rarm.swing": 100, "larm.raise": -22, "rarm.raise": -20, "larm.twist": 0,
            "rarm.twist": 0, "torso.twist": -14, "torso.pitch": 10, "head.nod": 8, "lleg.swing": 14,
            "rleg.swing": -12},
    "brawler": {"larm.swing": 92, "rarm.swing": 80, "larm.raise": -8, "rarm.raise": -6, "larm.twist": 0,
                "rarm.twist": 0, "torso.twist": -12, "torso.pitch": 14, "head.nod": 8, "lleg.swing": 16,
                "rleg.swing": -16},
}
REST = {"larm.swing": 0, "rarm.swing": 0, "larm.raise": 0, "rarm.raise": 0, "larm.twist": 0, "rarm.twist": 0,
        "lleg.swing": 0, "rleg.swing": 0, "lleg.raise": 0, "rleg.raise": 0, "torso.twist": 0, "torso.pitch": 0,
        "torso.roll": 0, "head.nod": 0, "head.turn": 0, "head.tilt": 0}
REACH = {"jab": 2.4, "uppercut": 2.0, "high_kick": 2.9}     # root-to-root distance where the hit connects (studs)


def fwd(a, t):
    yw = math.radians(a.value("root.yaw", t))
    return -math.sin(yw), math.cos(yw)


def _settle(a, t, guard=None, dur=5 * F):
    """Back to the guard (if one is held) or to standing."""
    a.move(t, dur, dict(REST, **(GUARD[guard] if guard else {})), ease="smooth")


def _step_in(a, t0, t1, target_xy, reach):
    """Slide toward target_xy during [t0, t1] so the strike connects at `reach` (at most 1.4 studs, never back)."""
    if target_xy is None:
        return
    x, y = a.value("root.x", t0), a.value("root.y", t0)
    dx, dy = target_xy[0] - x, target_xy[1] - y
    d = math.hypot(dx, dy)
    step = max(0.0, min(1.4, d - reach))
    if step > 0.05:
        a.move(t0, t1 - t0, {"root.x": x + dx / d * step, "root.y": y + dy / d * step}, ease="out")


def guard(a, t0, t1, style="box"):
    """Fighting guard over [t0, t1]: up in 5 fr, then a boxer's bounce (a small dip and sway every 0.3 s)."""
    pose = GUARD.get(style, GUARD["box"])
    a.move(t0, 5 * F, pose, ease="out")

    @a.layer
    def _bounce(actor, t):
        if t0 + 5 * F < t < t1:
            u = (t - t0) / 0.6
            return {"root.z": -0.05 * (0.5 - 0.5 * math.cos(2 * math.pi * u * 2)),
                    "torso.roll": 2.5 * math.sin(2 * math.pi * u),
                    "larm.swing": 4 * math.sin(2 * math.pi * u), "rarm.swing": -4 * math.sin(2 * math.pi * u)}
        return {}
    return t1


def punch(a, t, hand="r", kind="jab", target_xy=None, guard_style=None):
    """A punch whose fist lands at t. jab: a straight punch, the arm snaps out over 3 fr from a 4 fr chamber.
    uppercut: a deep dip, then the fist drives up past the chin; bigger, slower (contact 0.3 s after the dip).
    Steps in toward target_xy so it connects. Returns the time it is back at rest."""
    s = 1 if hand == "r" else -1
    arm, other = (("rarm", "larm") if hand == "r" else ("larm", "rarm"))
    lead, back = (("lleg", "rleg") if hand == "r" else ("rleg", "lleg"))
    z0 = a.value("root.z", t - 0.4)
    a.face(t - 0.35, "angry")
    if kind == "uppercut":
        tw = t - 0.30
        _step_in(a, tw, t - 0.04, target_xy, REACH["uppercut"])
        a.move(tw, 5 * F, {"root.z": z0 - 0.3, "torso.pitch": 18, "torso.twist": -26 * s, arm + ".swing": -10,
                           arm + ".raise": 12, other + ".swing": 55, lead + ".swing": 20, back + ".swing": -20},
               ease="in")
        a.move(t - 4 * F, 4 * F, {"root.z": z0 + 0.08, "torso.pitch": -12, "torso.twist": 30 * s,
                                  arm + ".swing": 150, arm + ".raise": -4, arm + ".twist": -16 * s,
                                  "head.nod": -8, lead + ".swing": 10, back + ".swing": -8}, ease="out")
        a.move(t + 3 * F, 3 * F, {"root.z": z0}, ease="smooth")
        _settle(a, t + 0.32, guard_style, dur=6 * F)
        return t + 0.32 + 6 * F
    tw = t - 0.22
    _step_in(a, tw, t - F, target_xy, REACH["jab"])
    a.move(tw, 4 * F, {arm + ".swing": 30, arm + ".raise": 8, other + ".swing": 62, other + ".raise": 10,
                       "torso.twist": -18 * s, "torso.pitch": 4, "root.z": z0 - 0.08}, ease="in")
    a.move(t - 3 * F, 3 * F, {arm + ".swing": 96, arm + ".raise": -2, arm + ".twist": -20 * s,
                              other + ".swing": 50, "torso.twist": 24 * s, "torso.pitch": 12, "root.z": z0,
                              lead + ".swing": 18, back + ".swing": -14}, ease="out")
    _settle(a, t + 0.16, guard_style)
    return t + 0.16 + 5 * F


def high_kick(a, t, leg="r", target_xy=None, guard_style=None):
    """A roundhouse kick: knee chamber, then the leg sweeps up and around, the shin landing at t (head height of
    a kid), arms out for balance; the leg comes down 0.25 s later. Returns the time it is back at rest."""
    s = 1 if leg == "r" else -1
    kl, sl = (("rleg", "lleg") if leg == "r" else ("lleg", "rleg"))
    z0 = a.value("root.z", t - 0.4)
    a.face(t - 0.35, "angry")
    tw = t - 0.24
    _step_in(a, tw, t - 2 * F, target_xy, REACH["high_kick"])
    a.move(tw, 4 * F, {"root.z": z0 - 0.1, "torso.roll": -12 * s, "torso.twist": -20 * s, kl + ".swing": 50,
                       kl + ".raise": 18, sl + ".swing": -8, "larm.swing": 50, "rarm.swing": 40,
                       "larm.raise": 30, "rarm.raise": 30}, ease="in")
    a.move(t - 3 * F, 3 * F, {"root.z": z0 + 0.05, "torso.roll": -30 * s, "torso.pitch": -14, "torso.twist": 32 * s,
                              kl + ".swing": 128, kl + ".raise": 30, sl + ".swing": -12, "head.turn": -16 * s},
           ease="out")      # swing 128: the foot at a kid's head height (92 was only waist high on R6)
    a.move(t + 0.25, 5 * F, {"root.z": z0, "torso.roll": 0, kl + ".swing": 0, kl + ".raise": 0, sl + ".swing": 0},
           ease="smooth")
    _settle(a, t + 0.25 + 3 * F, guard_style)
    return t + 0.25 + 8 * F


def stagger(a, t, from_xy, power=1.0, face="pain"):
    """Hit at t: the head snaps back, the chest caves, arms fly up, one stumble step (0.75 * power studs) away
    from from_xy, then upright again 0.5 s later."""
    x0, y0 = a.value("root.x", t), a.value("root.y", t)
    ux, uy = x0 - from_xy[0], y0 - from_xy[1]
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    z0 = a.value("root.z", t)
    a.face(t, face)
    a.move(t, 3 * F, {"root.x": x0 + ux * 0.75 * power, "root.y": y0 + uy * 0.75 * power, "root.z": z0 + 0.06,
                      "torso.pitch": -18 * power, "head.nod": -26 * power, "larm.swing": 35, "rarm.swing": 45,
                      "larm.raise": 30, "rarm.raise": 30, "lleg.swing": -20, "rleg.swing": 22}, ease="out")
    a.move(t + 3 * F, 3 * F, {"root.z": z0}, ease="smooth")
    a.move(t + 0.3, 7 * F, REST, ease="smooth")
    return t + 0.3 + 7 * F


def knockback(a, t, from_xy, dist=2.5):
    """Hit at t, hard: crouched and braced, they skid `dist` studs straight back from from_xy over 0.45 s, then
    straighten. Returns (end time, [(t, x, y)] points along the skid for dust)."""
    x0, y0 = a.value("root.x", t), a.value("root.y", t)
    ux, uy = x0 - from_xy[0], y0 - from_xy[1]
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    x1, y1 = x0 + ux * dist, y0 + uy * dist
    z0 = a.value("root.z", t)
    a.face(t, "pain")
    a.move(t, 3 * F, {"root.z": z0 - 0.12, "torso.pitch": -14, "head.nod": -16, "larm.swing": 60,
                      "rarm.swing": 60, "larm.raise": 26, "rarm.raise": 26, "lleg.swing": 24, "rleg.swing": -18},
           ease="out")
    a.move(t + F, 0.45, {"root.x": x1, "root.y": y1}, ease="out")
    a.move(t + 0.55, 6 * F, dict(REST, **{"root.z": z0}), ease="smooth")
    trail = [(t + dt, x0 + (x1 - x0) * (dt / 0.45) ** 0.6, y0 + (y1 - y0) * (dt / 0.45) ** 0.6)
             for dt in (0.06, 0.2, 0.36)]
    return t + 0.55 + 6 * F, trail


def block(a, t, until, from_xy=None):
    """Forearms crossed up in front of the face from 4 fr before t (the hit) until `until`; the hit at t pushes
    them back 0.3 stud."""
    z0 = a.value("root.z", t - 0.2)
    a.face(t - 4 * F, "determined")
    a.move(t - 4 * F, 3 * F, {"root.z": z0 - 0.1, "torso.pitch": 10, "head.nod": 12, "larm.swing": 98,
                              "rarm.swing": 98, "larm.raise": -26, "rarm.raise": -26, "larm.twist": 40,
                              "rarm.twist": -40}, ease="out")
    if from_xy is not None:
        x0, y0 = a.value("root.x", t), a.value("root.y", t)
        ux, uy = x0 - from_xy[0], y0 - from_xy[1]
        L = math.hypot(ux, uy) or 1.0
        a.move(t, 3 * F, {"root.x": x0 + ux / L * 0.3, "root.y": y0 + uy / L * 0.3, "torso.pitch": 2}, ease="out")
        a.move(t + 3 * F, 4 * F, {"torso.pitch": 10}, ease="smooth")
    a.move(until, 5 * F, dict(REST, **{"root.z": z0}), ease="smooth")
    return until + 5 * F


def dodge(a, t, side="left"):
    """Slips a hit that lands at t: the dodge starts 4 fr before it. side "left" / "right" = a sideways lean and dip
    (own left / right), "back" = leans back from the waist. Upright again 0.35 s after t."""
    z0 = a.value("root.z", t - 0.2)
    if side == "back":
        pose = {"root.z": z0 - 0.2, "torso.pitch": -38, "head.nod": 18, "larm.swing": 40, "rarm.swing": 40,
                "larm.raise": 34, "rarm.raise": 34, "lleg.swing": 18, "rleg.swing": 10}
    else:
        s = -1 if side == "left" else 1          # torso.roll: + leans to own right
        pose = {"root.z": z0 - 0.16, "torso.roll": 24 * s, "torso.pitch": 10, "torso.twist": -12 * s,
                "larm.swing": 60, "rarm.swing": 60, "lleg.swing": 14, "rleg.swing": -14}
    a.face(t - 4 * F, "determined")
    a.move(t - 4 * F, 4 * F, pose, ease="out")
    a.move(t + 0.35, 6 * F, dict(REST, **{"root.z": z0}), ease="smooth")
    return t + 0.35 + 6 * F


def double_take(a, t, target_xy, S=None):
    """Glances at target_xy, looks away (a beat), then whips back at t: shock face, a little jump, arms up.
    Returns the time it settles."""
    yaw0 = a.value("root.yaw", t - 0.8)
    x, y = a.value("root.x", t - 0.8), a.value("root.y", t - 0.8)
    want = math.degrees(math.atan2(-(target_xy[0] - x), target_xy[1] - y))
    rel = (want - yaw0 + 180) % 360 - 180
    look = max(-60, min(60, rel))
    a.move(t - 0.8, 4 * F, {"head.turn": look * 0.7}, ease="smooth")       # the glance
    a.move(t - 0.5, 4 * F, {"head.turn": 0}, ease="smooth")               # ...back to normal
    z0 = a.value("root.z", t)
    a.face(t, "shock")
    a.move(t - F, 3 * F, {"head.turn": look, "torso.twist": look * 0.3, "head.nod": -10, "root.z": z0 + 0.18,
                          "larm.raise": 26, "rarm.raise": 26}, ease="out")
    a.move(t + 3 * F, 4 * F, {"root.z": z0, "larm.raise": 0, "rarm.raise": 0, "head.nod": 0}, ease="smooth")
    return t + 7 * F
