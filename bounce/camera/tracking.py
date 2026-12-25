"""Tracking shots and sight lines: the camera travels with something that moves (a pet, a ball, a person) and can
rise to someone's reaction; an actor's head and shoulders follow something as it passes.

    import tracking
    sample, facing = tracking.target(S, "creature:pip")       # also "prop:<name>", "actor:<name>"
    tracking.watch(actor, sample, t0, t1)                     # head / shoulders follow it
    tracking.shot(S, {"track": "creature:pip", "az": 90, "distance": 4.5,
                      "reveal": {"at": 1.6, "until": 2.5, "who": "leo"}}, t0, at, actors)

Plan keys (plan_story): a shot {"track": "creature:<turkeys id>" | "prop:<name>" | "actor:<name>", "az" (relative
to where it faces when the shot starts, then held: the camera doesn't swing round when it turns), "el", "distance"
(default from its size: a mouse ~7, a cat ~9, a person 14),
"lead" (0-0.25 s: frame a little ahead of it), "lift" (studs up), "fov", "reveal": {"at", "until", "who",
"end_distance"}} and a verb {"who", "do": "watch", "target": same refs, "until"}.

Adapted from IpYosh's fork (bounce/camera/tracking.py, MIT): creatures come from S.creature_keys (their real paths),
heights fit this repo's creatures, "az" is relative like every other plan shot, the gaze layer is marked final (so
two people can watch each other: each reads the other's pose without its gaze), and the tracked creature is never
auto-hidden by the renderer as a lens blocker (the bake's frame "tracked").
"""
from bisect import bisect_right
from math import atan2, degrees, hypot, isfinite

# Height of a creature's middle at scale 1 (render/creatures.py sizes; on all fours unless it only stands).
MIDDLE = {"mouse": 1.2, "cat": 1.5, "bunny": 1.8, "chicken": 1.6, "dog": 1.7, "turkey": 1.6, "goat": 2.0,
          "parrot": 1.0, "beetle": 1.8, "ladybug": 1.8, "firefly": 1.0, "housefly": 1.0}


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _path_sampler(keys, middle, scale):
    """keys (t, x, y, yaw[, z, pitch, scale]) -> sample(t) = (x, y, z of the middle), facing(t) = yaw (deg)."""
    keys = sorted(keys, key=lambda k: k[0])
    times = [k[0] for k in keys]
    pts = [(k[1], k[2], (k[4] if len(k) > 4 else 0.0) + middle * (k[6] if len(k) > 6 else scale), k[3])
           for k in keys]

    def at(t):
        i = bisect_right(times, t)
        if i == 0 or i == len(times):
            return pts[0 if i == 0 else -1]
        u = (t - times[i - 1]) / max(1e-9, times[i] - times[i - 1])
        return tuple(a + (b - a) * u for a, b in zip(pts[i - 1], pts[i]))
    return (lambda t: at(t)[:3]), (lambda t: at(t)[3])


def target(S, ref, final=True):
    """ref "actor:<name>" | "creature:<id>" | "prop:<name>" -> (sample(t) = (x, y, z), facing(t) = yaw deg).
    An actor's point is the head; final=False reads it without the layers marked final (gazes)."""
    kind, _, name = str(ref).partition(":")
    if kind == "actor":
        hits = [a for a in S.actors if a.name == name]
        if len(hits) != 1:
            raise ValueError("track / watch %r: no one called %r in this beat" % (ref, name))
        a = hits[0]
        return (lambda t: a.bounds(t, final=final)["head"]), (lambda t: a.value("root.yaw", t))
    if kind == "creature":
        ck = getattr(S, "creature_keys", {}).get(name)
        if ck is None:
            raise ValueError("track / watch %r: no creature with \"id\": %r in this beat's \"turkeys\"" % (ref, name))
        keys, style, scale = ck
        return _path_sampler(keys, MIDDLE.get(style.split(":")[0], 1.6), scale)
    if kind == "prop":
        hits = [p for p in S.props if p.get("kind") == "lib"
                and name.lower() in (str(p.get("name", "")).lower(), str(p.get("prop", "")).split(":")[0].lower())]
        if len(hits) != 1:
            raise ValueError("track / watch %r: %d props called %r in this beat (give it a unique \"name\")"
                             % (ref, len(hits), name))
        p = hits[0]
        size = p.get("size") or (1.0, 1.0, 1.0)
        keys = p.get("path") or [(0.0, p["pos"][0], p["pos"][1], p.get("yaw", 0.0), p["pos"][2])]
        return _path_sampler(keys, size[2] / 2.0, 1.0)
    raise ValueError("track / watch %r: use actor:<name>, creature:<id> or prop:<name>" % (ref,))


def watch(actor, sample, start, end):
    """The actor's head (78 %) and shoulders (22 %) follow `sample` from start to end, a beat behind it (0.08 s),
    easing in and out so it blends with whatever else they're doing. Up to 58 degrees each way; fades out when the
    thing goes round behind them. Head nod follows its height too."""
    if end <= start:
        raise ValueError("watch must end after it starts")

    def gaze(a, t):
        weight = ease((t - start) / 0.18) * ease((end - t) / 0.22)
        if not weight:
            return {}
        x, y, z = sample(t - 0.08)
        dx, dy = x - a.value("root.x", t), y - a.value("root.y", t)
        angle = (degrees(atan2(-dx, dy)) - a.value("root.yaw", t) + 180) % 360 - 180
        turn = max(-58.0, min(58.0, angle)) * weight * ease((155 - abs(angle)) / 45)
        nod = degrees(atan2(4.5 + a.value("root.z", t) - z, hypot(dx, dy)))
        return {"head.turn": 0.78 * turn, "torso.twist": 0.22 * turn, "head.nod": weight * max(-12.0, min(34.0, nod))}
    gaze.final = True                                 # read by others with final=False (two people watching each other)
    actor.layer(gaze)
    return gaze


def height(S, ref):
    """Roughly how tall the tracked thing is (studs): sets the default "distance" so it fills ~40 % of the frame."""
    kind, _, name = str(ref).partition(":")
    if kind == "creature":
        _keys, style, scale = getattr(S, "creature_keys", {})[name]
        return 2.0 * MIDDLE.get(style.split(":")[0], 1.6) * scale
    if kind == "prop":
        p = [p for p in S.props if p.get("kind") == "lib" and name.lower() in
             (str(p.get("name", "")).lower(), str(p.get("prop", "")).split(":")[0].lower())][0]
        return max((p.get("size") or (1.0, 1.0, 1.0))[:3])
    return 5.0


def shot(S, spec, start, at, actors):
    """Cut to a camera that travels with spec["track"] from `start`; returns the camera. See the module docstring."""
    sample, facing = target(S, spec["track"])
    distance = float(spec.get("distance", min(14.0, max(4.0, 2.9 * height(S, spec["track"])))))
    lead = float(spec.get("lead", 0.06))
    reveal = spec.get("reveal")
    end_dist = float((reveal or {}).get("end_distance", spec.get("end_distance", 6.5)))
    if not all(isfinite(v) and v > 0 for v in (distance, end_dist)) or not 0 <= lead <= 0.25:
        raise ValueError("track shot: \"distance\" / \"end_distance\" must be > 0 and \"lead\" 0-0.25 s")
    actor = begin = end = None
    if reveal:
        if reveal.get("who") not in actors:
            raise ValueError("track shot reveal: no one called %r in this beat" % reveal.get("who"))
        actor = actors[reveal["who"]]
        begin, end = at(reveal["at"]), at(reveal["until"])
        if not start <= begin < end <= S.duration + 0.001:
            raise ValueError("track shot reveal: \"at\" .. \"until\" must be inside the shot and the beat")
    az = facing(start) + float(spec.get("az", 0.0))        # relative to its facing at the cut, then held
    cam = S.cut(start, tx=0.0, ty=0.0, tz=0.0, az=az, el=float(spec.get("el", 7.0)), dist=distance,
                fov=float(spec.get("fov", 50.0)))
    person = str(spec["track"]).startswith("actor:")
    cam.info = dict(t=start, kind="track", subjects=[actors[spec["track"][6:]]] if person and
                    spec["track"][6:] in actors and not reveal else [], fg=None,
                    tracked=None if person else spec["track"])
    lift = float(spec.get("lift", 0.12))

    def follow(t):
        x, y, z = sample(t)
        fx, fy, _ = sample(t + lead)
        w = min(1.0, 0.065 * distance / max(0.001, hypot(fx - x, fy - y)))     # lead: bounded, small when slow
        p0, p1 = sample(t - 0.08), sample(t + 0.08)                             # 3-tap smoothing (no jitter)
        x, y, z = ((p0[i] + 2 * v + p1[i]) / 4 for i, v in enumerate((x, y, z)))
        focus = (x + w * (fx - x), y + w * (fy - y), z + lift)
        u = ease((t - begin) / (end - begin)) if reveal else 0.0
        if u:
            hx, hy, hz = actor.bounds(t)["head"]
            focus = tuple(a + (b - a) * u for a, b in zip(focus, (hx, hy, hz - 0.48)))
        return dict(tx=focus[0], ty=focus[1], tz=focus[2], dist=u * (end_dist - distance))
    cam.layer(follow)
    return cam
