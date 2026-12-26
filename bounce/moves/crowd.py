"""Background life: extras walking the set's lanes and idle groups chatting (core/setinfo.py lanes / spots).

    import crowd
    crowd.walkers(S, t0, t1, n=6, seed=1)                 # extras walk the set's lanes, both directions
    crowd.groups(S, t0, t1, n=3, seed=2)                  # idle extras at the set's spots: alive, look, gesture
    crowd.walkers(S, t0, t1, lanes=[(-40, -5, 40, -5)], gait="scurry")   # explicit lanes / gait (fire drill)

Times are scene-local seconds. Extras are named x0, x1 ... (never collide with story actors). They start spread
along the lane so some are in frame on the first frame, walk at their own pace, and keep walking past the end of
the segment (lanes are long). Main actors stay inside info["stage"]; lanes sit outside the acting line.
"""
import json
import math
import os
import random

import setinfo
import walk as W
import act as A
import sit as SI

# the shared crowd (committed; the dashboard's Settings > Crowd reads this list as written, so keep it one literal)
SHARED = ["ben", "zoe", "theo", "nora", "kai", "lily", "milo", "ivy", "dex", "teacher", "principal", "mayor", "jax", "yura", "tess", "skye", "coach", "fogg"]
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def is_character(name, root=ROOT):
    """A real character: avatars_classic/<name>.json and assets/avatars_classic/<name>/avatar.json both exist."""
    return (isinstance(name, str) and bool(name) and os.path.exists(os.path.join(root, "avatars_classic", name + ".json"))
            and os.path.exists(os.path.join(root, "assets", "avatars_classic", name, "avatar.json")))


def _my_extras():
    """Your own crowd faces from settings.json "crowd_extras": ["blaire", ...] (gitignored, so private characters
    can fill crowds without being committed to the shared list above; Settings > Crowd on the dashboard edits it).
    A name that isn't a character is skipped, so a typo or a missing character never breaks a render."""
    try:
        mine = json.load(open(os.path.join(ROOT, "settings.json"), encoding="utf8")).get("crowd_extras") or []
    except (OSError, ValueError, AttributeError):
        return []
    out = []
    for n in mine:
        if n not in SHARED and n not in out and is_character(n):
            out.append(n)
    return out


EXTRAS = SHARED + _my_extras()


def _name(S):
    # counted on the scene itself: a dict keyed on id(S) carried the count on into a later scene that reused a freed
    # scene's address (x4, x5 instead of x0, x1 when several beats are built in one run)
    k = getattr(S, "_extra_count", 0)
    S._extra_count = k + 1
    return "x%d" % k


def _leads(S):
    """Avatars of everyone already in the scene who isn't an extra: the default `avoid`, so an extra never looks like
    a story character (idea from IpYosh's fork; it used to be just red and mia)."""
    return {a.avatar for a in S.actors if not getattr(a, "extra", False)}


def _pick(rng, avatars, avoid):
    pool = [a for a in (avatars or EXTRAS) if a not in avoid] or EXTRAS
    return rng.choice(pool)


def _prop_xy(p, t):
    """Where a creature / prop stands at t: its path (t, x, y, ...) keys, linear between, or its pos."""
    keys = p.get("path") or []
    if not keys:
        return p["pos"][0], p["pos"][1]
    if t <= keys[0][0]:
        return keys[0][1], keys[0][2]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
    return keys[-1][1], keys[-1][2]


def clear_paths(S, extras, t1, gap=3.2, step=1 / 12.0):
    """Drop every extra (in `extras`) whose route comes within `gap` studs of anyone else in the scene, or of a
    creature (plan "turkeys": its own size counts), at any moment from 0 to t1: a walker that would cut through the
    cast, or a pet's run. Extras are checked in order, so the first of two that would bump is kept. Returns the
    dropped ones (plan "life": "auto"; idea from IpYosh's fork)."""
    times = [k * step for k in range(int(t1 / step) + 1)]
    ex = set(id(a) for a in extras)
    route = lambda a: [(a.value("root.x", t), a.value("root.y", t)) for t in times]   # noqa: E731
    fixed = [route(a) for a in S.actors if id(a) not in ex]
    pets = [([_prop_xy(p, t) for t in times], 1.2 + 1.7 * p.get("scale", 1.0))
            for p in S.props if p.get("kind") == "turkey"]
    kept, dropped = [], []
    for a in extras:
        r = route(a)
        hit = any((x - ox) ** 2 + (y - oy) ** 2 < gap * gap for o in fixed + kept for (x, y), (ox, oy) in zip(r, o))
        hit = hit or any((x - px) ** 2 + (y - py) ** 2 < g * g for pr, g in pets for (x, y), (px, py) in zip(r, pr))
        if hit:
            dropped.append(a)
        else:
            kept.append(r)
    for a in dropped:
        S.actors.remove(a)
    return dropped


def walkers(S, t0, t1, n=6, seed=1, lanes=None, avatars=None, gait="walk", avoid=None, speed=4.6,
            keep_out=None):
    """n extras on the lanes. keep_out=(x0, y0, x1, y1): never start inside this box (e.g. the hero's mark)."""
    info = setinfo.get(S.set)
    lanes = lanes or info["lanes"]
    if not lanes:
        return []
    avoid = _leads(S) if avoid is None else avoid
    rng = random.Random(seed)
    out = []
    dur = t1 - t0
    for i in range(n):
        lane = lanes[i % len(lanes)]
        x0, y0, x1, y1 = lane[:4]
        front = (y0 + y1) / 2 > 0.5            # lane between the actors and the default camera
        oneway = len(lane) > 4 and lane[4]     # 5th value 1: everyone walks x0,y0 -> x1,y1 (ypv6wbr4mt-a11y's fork)
        if not oneway and rng.random() < 0.5:
            x0, y0, x1, y1 = x1, y1, x0, y0
        for _ in range(40):
            u = rng.uniform(0.15, 0.85)
            sx, sy = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            if keep_out and keep_out[0] <= sx <= keep_out[2] and keep_out[1] <= sy <= keep_out[3]:
                continue
            if front and abs(sx) < 11.0:
                continue
            break
        if front and not oneway and (x1 - x0) * sx < 0:   # front-lane extras always walk AWAY from the action
            x0, y0, x1, y1 = x1, y1, x0, y0
        yaw = W._heading(sx, sy, x1, y1) if hasattr(W, "_heading") else 0.0
        a = S.actor(_name(S), avatar=_pick(rng, avatars, avoid), x=sx, y=sy, yaw=yaw)
        # walk far enough to stay moving through the whole segment
        L = max(8.0, speed * (dur + 1.0) * rng.uniform(0.85, 1.15))
        dx, dy = x1 - sx, y1 - sy
        d = max(1e-6, (dx * dx + dy * dy) ** 0.5)
        ex, ey = sx + dx / d * L, sy + dy / d * L
        W.walk(a, t0 + rng.uniform(0.0, 0.25), ex, ey, scene=S, gait=gait, stop_at_end=False)
        if rng.random() < 0.5:
            a.face(t0, rng.choice(("happy", "neutral", "smug", "blank")))
        a.extra = True
        out.append(a)
    return out


def groups(S, t0, t1, n=3, seed=2, spots=None, avatars=None, avoid=None, sizes=None, keep_xy=(), near=()):
    """Idle extras standing at spots, breathing, looking around, now and then a gesture.
    sizes (plan "group_sizes", e.g. [2, 3]): n little GROUPS instead, standing round each spot turned in but open to
    the camera, chatting (one talks and gestures, the others look, nod, laugh); keep_xy: story actors' (x, y), no
    group within 6 studs of them; near: spots tried first (right behind the story). From noahchowdhury963-hue's fork."""
    info = setinfo.get(S.set)
    spots = list(spots or info["spots"])
    avoid = _leads(S) if avoid is None else avoid
    rng = random.Random(seed)
    rng.shuffle(spots)
    if sizes:
        return _chat_groups(S, t0, t1, n, rng, list(near) + spots, avatars, avoid, sizes, keep_xy)
    out = []
    for i, (x, y, yaw) in enumerate(spots[:n]):
        a = S.actor(_name(S), avatar=_pick(rng, avatars, avoid), x=x, y=y, yaw=yaw)
        SI.hold(a, t0, t1, kind="alive")
        tt = t0 + rng.uniform(0.2, 0.8)
        while tt < t1 - 0.6:
            r = rng.random()
            if r < 0.35:
                A.look(a, tt, turn=rng.uniform(-40, 40), nod=rng.uniform(-6, 8))
            elif r < 0.55:
                A.nod(a, tt)
            elif r < 0.7:
                A.pose(a, tt, rng.choice(("shrug", "hips", "arms_crossed")))
            tt += rng.uniform(0.9, 1.8)
        a.face(t0, rng.choice(("happy", "neutral", "joy", "smug")))
        a.extra = True
        out.append(a)
    return out


def _chat_groups(S, t0, t1, n, rng, spots, avatars, avoid, sizes, keep_xy):
    out, used = [], 0
    for (x, y, yaw) in spots:
        if used >= n:
            break
        if any((x - kx) ** 2 + (y - ky) ** 2 < 36.0 for kx, ky in keep_xy):
            continue
        used += 1
        k = int(rng.choice(sizes))
        base = math.radians(yaw)
        for j in range(k):
            if k == 1:
                px, py, pyaw = x, y, yaw
            else:                                     # stand round the spot, turned in, but open to the camera
                ang = base + math.pi + (j - (k - 1) / 2.0) * (2.9 / max(1, k - 1))
                rr = 2.4 if k == 2 else 3.4
                px, py = x - math.sin(ang) * rr, y + math.cos(ang) * rr
                pyaw = math.degrees(math.atan2(-(x - px), (y - py))) * 0.55 + yaw * 0.45
            a = S.actor(_name(S), avatar=_pick(rng, avatars, avoid), x=px, y=py, yaw=pyaw)
            SI.hold(a, t0, t1, kind="alive")
            tt = t0 + rng.uniform(0.1, 0.7)
            talker = k > 1 and j == 0
            while tt < t1 - 0.6:
                r = rng.random()
                if talker and r < 0.3:
                    a.face(tt, "talk")
                    A.pose(a, tt, rng.choice(("shrug", "hips", "arms_crossed")))
                elif r < 0.4:
                    A.look(a, tt, turn=rng.uniform(-35, 35), nod=rng.uniform(-6, 8))
                elif r < 0.6:
                    A.nod(a, tt)
                elif r < 0.72:
                    A.pose(a, tt, rng.choice(("shrug", "hips", "arms_crossed")))
                elif r < 0.8 and k > 1:
                    a.face(tt, "joy")
                tt += rng.uniform(0.7, 1.5)
            a.face(t0, rng.choice(("happy", "neutral", "joy", "talk" if talker else "happy")))
            a.extra = True
            out.append(a)
    return out
