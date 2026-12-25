"""Using the set (2026-11-19, OLD_VIDEO_ISSUES #3, #8, #9, #24): lie / sleep, eat, ride a bike, sit on a swing, hand
something over, and the always-on micro-motion that keeps busy characters from freezing between actions.

    alive_layer(a, t0, t1)                       additive drift (no pins), safe on top of any action
    lie(a, t, x, y, z=0, yaw=0, dur=0.45)         lie on the back (bed: z = mattress top); sleep = lie + face "sleep"
    eat(a, t0, t1, every=0.55)                    bring the right hand to the mouth again and again
    ride(scene, a, t0, t1, x1, y1)                pedal a bike from where he stands to (x1, y1); the bike prop follows
    drive(scene, driver, riders, t0, t1, x1, y1)  everyone seated in an open-top car that drives there (or parks)
    give(giver, taker, t, item)                   arm out, the item jumps hands, both arms come back
"""
import math

import anim

F = anim.F30


def frozen_amount(actor, t, ramp=0.12):
    """0..1: how frozen the actor is at t. actor.frozen = [[t0, t1], ...] windows (a full stone statue, Sore Loser
    2026-12-13): idle drift / breathing layers fade out over `ramp` s at t0 and back in after t1."""
    w = 0.0
    for (t0, t1) in getattr(actor, "frozen", ()):
        if t0 - ramp < t < t1 + ramp:
            w = max(w, min(1.0, (t - (t0 - ramp)) / ramp, (t1 + ramp - t) / ramp))
    return max(0.0, min(1.0, w))


def alive_layer(a, t0, t1, deg=1.6):
    """Small incommensurate drift on torso, head and arms, faded in/out over 0.2 s. Purely additive (no hold
    keys), so it can run under walks, poses and holds: nobody is ever a statue."""
    seed = sum(ord(c) for c in a.name)
    ph = [((seed * (i + 3) * 2654435761) % 1000) / 1000.0 * 2 * math.pi for i in range(8)]
    Ts = (47 * F, 71 * F, 89 * F)

    def n(i, t):
        return 0.6 * math.sin(2 * math.pi * t / Ts[i % 3] + ph[i]) + \
            0.4 * math.sin(2 * math.pi * t / Ts[(i + 1) % 3] + ph[(i + 4) % 8])

    def env(t):
        if t < t0 or t > t1:
            return 0.0
        return min(1.0, (t - t0) / 0.2, (t1 - t) / 0.2)

    @a.layer
    def _live(actor, t):
        e = env(t) * (1.0 - frozen_amount(actor, t))
        if e <= 0:
            return {}
        return {"torso.roll": deg * n(0, t) * e, "head.tilt": deg * n(1, t) * e,
                "head.nod": deg * 0.8 * n(2, t) * e, "head.turn": deg * 1.4 * n(3, t) * e,
                "larm.swing": deg * n(4, t) * e, "rarm.swing": deg * n(5, t) * e}
    return t1


def lie(a, t, x, y, z=0.0, yaw=0.0, dur=0.45, face=None):
    """Lie flat on the back at (x, y) on a surface z high (floor 0, mattress top ~2.5), head toward `yaw`
    (yaw 0 = head at -y). Arms rest at the sides, a slight head lift so the face reads from a high camera."""
    if face:
        a.face(t, face)
    a.move(t, dur, {"root.x": x, "root.y": y, "root.z": z, "root.yaw": yaw, "torso.pitch": -90.0,
                    "torso.roll": 0.0, "torso.twist": 0.0, "head.nod": -12.0, "head.turn": 0.0, "head.tilt": 0.0,
                    "larm.swing": 0.0, "rarm.swing": 0.0, "larm.raise": 6.0, "rarm.raise": 6.0,
                    "lleg.swing": 0.0, "rleg.swing": 0.0, "lleg.raise": 2.0, "rleg.raise": 2.0}, ease="smooth")
    return t + dur


def hold_ropes(a, t):
    """On a swing: both hands up on the chains beside the head."""
    a.move(t, 0.25, {"larm.swing": 165.0, "rarm.swing": 165.0, "larm.raise": 6.0, "rarm.raise": 6.0}, ease="smooth")
    return t + 0.25


def sleep_layer(a, t0, t1):
    """Breathing while asleep: the chest rises and falls (torso pitch +-1.5 deg, 2.6 s)."""
    @a.layer
    def _breathe(actor, t):
        if t < t0 or t > t1:
            return {}
        return {"head.nod": 1.5 * math.sin(2 * math.pi * (t - t0) / 2.6) * (1.0 - frozen_amount(actor, t))}
    return t1


def eat(a, t0, t1, every=0.55):
    """Hand to mouth and back, repeated (pair with a held cookie / pizza_slice / tray)."""
    t = t0
    up = {"rarm.swing": 142.0, "rarm.raise": -18.0, "rarm.twist": 25.0, "head.nod": -6.0}
    down = {"rarm.swing": 70.0, "rarm.raise": -6.0, "rarm.twist": 0.0, "head.nod": 2.0}
    while t + every <= t1:
        a.move(t, every * 0.4, up, ease="smooth")
        a.move(t + every * 0.55, every * 0.4, down, ease="smooth")
        t += every
    return t


def ride(scene, a, t0, t1, x1, y1, bike_color=None):
    """Pedal a bike from the actor's spot to (x1, y1) between t0 and t1. The rider sits up on the seat (root
    raised, legs pedalling, hands on the bars); a library bike prop follows the same path underneath."""
    x0, y0 = a.value("root.x", t0), a.value("root.y", t0)
    yaw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
    a.move(t0, 0.2, {"root.yaw": yaw, "root.ground": 0.0, "root.z": 1.25, "torso.pitch": 18.0,
                     "larm.swing": 62.0, "rarm.swing": 62.0, "larm.raise": 8.0, "rarm.raise": 8.0}, ease="smooth")
    a.move(t0 + 0.2, t1 - t0 - 0.2, {"root.x": x1, "root.y": y1}, ease="linear")

    @a.layer
    def _pedal(actor, t):
        if t < t0 or t > t1:
            return {}
        ph = 2 * math.pi * (t - t0) / 0.6
        return {"lleg.swing": 45 + 30 * math.sin(ph), "rleg.swing": 45 + 30 * math.sin(ph + math.pi)}
    keys = []
    n = 12
    for i in range(n + 1):
        tt = t0 + (t1 - t0) * i / n
        u = max(0.0, (tt - t0 - 0.2) / max(1e-6, t1 - t0 - 0.2))
        keys.append((tt, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, yaw, 0.0))
    scene.props.append(dict(kind="lib", prop="bike", name="bike", pos=(x0, y0, 0.0), yaw=yaw, size=(0.7, 4.6, 3.0),
                            path=keys))
    return t1


CAR_SEATS = [(-1.15, 0.6), (1.15, -1.9), (-1.15, -1.9), (1.15, 0.6)]   # driver, then riders (car-local, front +y)
CAR_SEAT_Z = 0.05                    # root.z when seated: hips on the cushion (top 2.05), legs inside the body


def drive(scene, driver, riders, t0, t1, x1=None, y1=None, name="car", yaw=None):
    """An open-top car (render/proplib.py car) with the driver at the wheel and up to 3 riders seated in it (the first
    rider sits diagonally behind, so two people never share a row unless there are 3+). With a target (x1, y1) it
    drives there between t0 and t1, pulling away and gliding to a stop; without one it stays parked. The car and
    everyone in it follow the same keys, so nobody slides out of a seat. Rebuilt 2026-12-23 from Adria418's fork."""
    riders = list(riders)
    if len(riders) > len(CAR_SEATS) - 1:
        raise ValueError("drive: the car seats a driver and %d riders, got %d" % (len(CAR_SEATS) - 1, len(riders)))
    x0, y0 = driver.value("root.x", t0), driver.value("root.y", t0)
    moving = x1 is not None and y1 is not None and (abs(x1 - x0) + abs(y1 - y0)) > 0.01
    if yaw is None:
        yaw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0))) if moving else driver.value("root.yaw", t0)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    n = 16 if moving else 1
    keys = []
    for i in range(n + 1):
        u = i / n
        u = u * u * (3 - 2 * u) if moving else 0.0           # smoothstep
        keys.append((round(t0 + (t1 - t0) * i / n, 4), x0 + ((x1 - x0) * u if moving else 0.0),
                     y0 + ((y1 - y0) * u if moving else 0.0), yaw, 0.0))
    for k, a in enumerate([driver] + riders):
        lx, ly = CAR_SEATS[k]
        ox, oy = lx * c - ly * s_, lx * s_ + ly * c
        sit = {"root.yaw": yaw, "root.ground": 0.0, "root.z": CAR_SEAT_Z, "root.x": x0 + ox, "root.y": y0 + oy,
               "lleg.swing": 88.0, "rleg.swing": 88.0}
        if k == 0:
            sit.update({"larm.swing": 62.0, "rarm.swing": 62.0})             # hands on the wheel
        a.move(max(0.0, t0 - 0.02), 0.02, sit, ease="linear")
        for (ta, xa, ya, _, _), (tb, xb, yb, _, _) in zip(keys, keys[1:]):
            a.move(ta, tb - ta, {"root.x": xb + ox, "root.y": yb + oy}, ease="linear")
    scene.props.append(dict(kind="lib", prop="car", name=name, pos=(x0, y0, 0.0), yaw=yaw, size=(6.6, 9.2, 3.3),
                            path=keys if moving else []))
    return t1


def give(giver, taker, t, item, hold_from=None, hold_to=None, cheat=0.0):
    """Hand-over at t: the giver's arm reaches out holding `item`, it jumps to the taker's reaching hand, both arms
    come back down 0.6 s later. Uses the hand-prop system (actor.held). cheat > 0: both turn toward a point that
    many studs toward the camera (+y) of the other, so neither face goes to a pure profile."""
    for a in (giver, taker):
        if not hasattr(a, "held"):
            a.held = []
    giver.held.append([item, round(hold_from if hold_from is not None else t - 0.6, 3), round(t, 3)])
    taker.held.append([item, round(t, 3), round(hold_to if hold_to is not None else t + 2.0, 3)])
    gx, gy = giver.value("root.x", t), giver.value("root.y", t)
    tx, ty = taker.value("root.x", t), taker.value("root.y", t)
    face_g = math.degrees(math.atan2(-(tx - gx), (ty + cheat - gy)))
    face_t = math.degrees(math.atan2(-(gx - tx), (gy + cheat - ty))) if cheat else face_g + 180.0

    def near(a, t0, want):              # the short way round, never a near-full spin (Ricky-001-2's fork)
        cur = a.value("root.yaw", t0)
        return cur + ((want - cur + 180.0) % 360.0 - 180.0)
    giver.move(t - 0.7, 0.25, {"root.yaw": near(giver, t - 0.7, face_g)}, ease="smooth")   # turn to each other first
    taker.move(t - 0.6, 0.25, {"root.yaw": near(taker, t - 0.6, face_t)}, ease="smooth")
    reach = {"rarm.swing": 88.0, "rarm.raise": -6.0}
    giver.move(t - 0.4, 0.3, reach, ease="smooth")
    taker.move(t - 0.2, 0.25, reach, ease="smooth")
    giver.move(t + 0.3, 0.35, {"rarm.swing": 0.0, "rarm.raise": 0.0}, ease="smooth")
    # the taker lowers the gift to a carry (it was left held up in front of their face; ypv6wbr4mt-a11y's fork)
    taker.move(t + 0.45, 0.35, {"rarm.swing": 25.0, "rarm.raise": 0.0}, ease="smooth")
    return t + 0.65
