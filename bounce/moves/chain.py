"""Hanging chains, ankle grabs, tethers (ropes) and couch seats (Over the Moon, 2026-12-15).

Used by tools/plan_story.py (verbs grab_ankle / let_go / scoot, beat keys "chain" and "tether"):

    ch = Chain(S, [bea, leo, dad], links={...}, anchors=[...], swings=[...])   -> constraint layers on every member
    Tether(S, bea, anchor_xyz, length=4, t_snap=2.1, prop_box=...)            -> a live rope (S.ropes) + a length clamp

Rig facts (anim.PARTS): with an arm swung up (~170 deg) a POSITIVE raise brings the hand IN toward the head;
torso.roll + tips the head toward the actor's right (+x at yaw 0); torso.pitch + tips the head forward.
Body heights: the renderer draws every avatar at the same size (avatar.json "height" is not applied), so the grip
geometry uses 1.0 for everyone; an actor attribute `scale` (default 1) scales its grip points if that changes.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))
import anim  # noqa: E402

GRIP_FWD = 0.6          # hand centre this far in front of the shin it holds (hand + shin overlap = a firm grip)
ANKLE_Z = -1.5          # ankle on the leg part (pivot at the hip, foot bottom at -2)
HAND_Z = -1.3           # fist centre on the arm part (shoulder pivot, hand end at -1.5)
G = 40.0                # gravity (studs/s^2) for falls and ropes
ARM_SWING = 163.0       # arms up, hands a little in front of the face
LIMBS = [g + "." + c for g in ("larm", "rarm", "lleg", "rleg") for c in ("swing", "raise", "twist")]
BODY = ["torso.pitch", "torso.roll", "torso.twist"] + LIMBS
ROOT = ["root.x", "root.y", "root.z", "root.yaw", "root.ground", "root.pivot"]


def _blank():
    p = {c: 0.0 for c in anim.ALL}
    p["root.ground"] = 1.0
    return p


def local_point(p, part, rel, scale=1.0):
    """Point `rel` (in the part's own frame) of posed channels p, in root space rotated by the yaw (root at the
    feet origin, before ground contact)."""
    e = anim.joint_eulers(p)
    T = anim._euler(e["Torso"])
    if part == "Torso":
        v = anim._mv(T, rel)
        q = (v[0], v[1], v[2] + anim.TORSO_H)
    else:
        piv = anim.PARTS[part][0]
        M = anim._mm(T, anim.joint_matrix(part, e[part]))
        v, pw = anim._mv(M, rel), anim._mv(T, piv)
        q = (v[0] + pw[0], v[1] + pw[1], v[2] + pw[2] + anim.TORSO_H)
    yw = math.radians(p["root.yaw"])
    c, s = math.cos(yw), math.sin(yw)
    return (scale * (q[0] * c - q[1] * s), scale * (q[0] * s + q[1] * c), scale * q[2])


def world_point(actor, w, part, rel):
    lx, ly, lz = w["loc"]
    q = local_point(w["pose"], part, rel, getattr(actor, "scale", 1.0))
    return (lx + q[0], ly + q[1], lz + q[2])


def _solve_raise(swing, x_goal, side):
    """Arm raise (deg) that puts the fist of an arm swung `swing` at torso x = x_goal (side 'l' / 'r')."""
    part, sx = ("Left Arm", -0.5) if side == "l" else ("Right Arm", 0.5)
    lo, hi = -10.0, 80.0
    for _ in range(40):
        mid = (lo + hi) / 2
        p = _blank()
        p[side + "arm.swing"], p[side + "arm.raise"] = swing, mid
        x = local_point(p, part, (sx, 0, HAND_Z))[0]
        if abs(x) > abs(x_goal):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


RAISE_TWO = _solve_raise(ARM_SWING, 0.5, "r")             # both fists on the two ankles (legs at x +-0.5)
RAISE_ONE = _solve_raise(ARM_SWING + 6, 0.5, "r")         # one fist (right) on the right ankle


def grip_pose(hands):
    if hands == "one":
        return {"rarm.swing": ARM_SWING + 6, "rarm.raise": RAISE_ONE, "rarm.twist": 0.0,
                "larm.swing": 18.0, "larm.raise": 28.0, "larm.twist": 0.0}
    return {"larm.swing": ARM_SWING, "rarm.swing": ARM_SWING, "larm.raise": RAISE_TWO, "rarm.raise": RAISE_TWO,
            "larm.twist": 0.0, "rarm.twist": 0.0}


def hand_points(p, hands, scale=1.0):
    """Fist centres in root space (yaw applied): [(side, xyz)]."""
    out = [("r", local_point(p, "Right Arm", (0.5, 0, HAND_Z), scale))]
    if hands != "one":
        out.insert(0, ("l", local_point(p, "Left Arm", (-0.5, 0, HAND_Z), scale)))
    return out


def ankle_points(p, scale=1.0):
    """Where a grabber's fists go on this body: {"l": xyz, "r": xyz} in root space (yaw applied), GRIP_FWD in
    front of each shin."""
    return {"l": local_point(p, "Left Leg", (0, GRIP_FWD, ANKLE_Z), scale),
            "r": local_point(p, "Right Leg", (0, GRIP_FWD, ANKLE_Z), scale)}


def _mid(pts):
    n = len(pts)
    return tuple(sum(q[k] for q in pts) / n for k in range(3))


def _smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _lerp(a, b, u):
    return a + (b - a) * u


def _world_loc(p):
    eul = anim.joint_eulers(p)
    x, y = p["root.x"], p["root.y"]
    pv = p.get("root.pivot", 0.0)
    if pv:
        T = anim._euler(eul["Torso"])
        hx, hy, _ = anim._mv(T, (0, 0, -1.0))
        dx, dy = -hx * pv, -hy * pv
        yw = math.radians(p["root.yaw"])
        x += dx * math.cos(yw) - dy * math.sin(yw)
        y += dx * math.sin(yw) + dy * math.cos(yw)
    z = p["root.z"]
    g = max(0.0, min(1.0, p["root.ground"]))
    if g > 0:
        z -= g * anim.lowest_point(eul)
    return (x, y, z)


# ------------------------------------------------------------------ chain

class Chain:
    """Bodies hanging one under the other, top first: members[k] holds members[k-1]'s ankles.

    links:   {name: dict(join=t, reach=s, release=t|None, hands="two"|"one")} for members[1:]; join <= 0 = holding
             from the start. Between join - reach and join the grabber's arms go up and the body blends onto the grip.
    anchors: [(name, t0, t1)]: that member stands on its own spot (keys / sink) with its arms up; everyone ABOVE it
             is stacked on its hands (the top's own flight is held back) until t1, then the top springs back to its
             own flight over `rise` seconds and everyone hangs from it again.
    swings:  [(t, deg, dur, (dx, dy))]: pendulum angle of the hanging bodies toward world direction (dx, dy).
    fall:    t: from then on the whole chain drops (gravity) from where the top is, still holding on.
    floor:   hanging feet never go below this z (None = no floor).
    """

    def __init__(self, S, members, links, anchors=(), swings=(), sway=3.0, fall=None, floor=0.0, rise=0.45):
        self.S, self.m = S, list(members)
        self.names = [a.name for a in self.m]
        self.links, self.anchors = links, list(anchors)
        self.swings = sorted(swings, key=lambda k: k[0])
        self.sway, self.fall_t, self.floor, self.rise = sway, fall, floor, rise
        self._cache = {}
        for k, a in enumerate(self.m):
            def fn(actor, t, k=k):
                return self._delta(k, t)
            fn.final = True
            a.layer(fn)
        for k in range(1, len(self.m)):              # intended touching: the grip
            L = links[self.names[k]]
            t0 = max(0.0, L["join"] - L["reach"] - 0.3)
            t1 = (L["release"] + 0.6) if L.get("release") is not None else S.duration + 1.0
            if not hasattr(S, "contacts"):
                S.contacts = []
            S.contacts.append(((self.names[k], self.names[k - 1]), t0, t1))

    # -------------------------------------------------- helpers
    def _w(self, k, t):
        """Grip weight of member k (holding the one above) at t: 0..1."""
        if k == 0:
            return 0.0
        L = self.links[self.names[k]]
        if L["join"] <= 0.0:
            u = 1.0
        else:
            u = _smooth((t - (L["join"] - L["reach"])) / max(1e-3, L["reach"]))
        return u

    def _released(self, k, t):
        L = self.links.get(self.names[k]) if k else None
        return L is not None and L.get("release") is not None and t >= L["release"]

    def _anchor(self, t):
        """Index of the member planted at t (its grip may still be reaching: see _w), or None."""
        for name, t0, t1 in self.anchors:
            if t0 <= t < t1 and name in self.names:
                k = self.names.index(name)
                if k > 0 and self._w(k, t) > 0.0 and not self._released(k, t):
                    return k
        return None

    def _swing(self, t):
        ang, d = 0.0, (1.0, 0.0)
        for (t0, deg, dur, dv) in self.swings:
            if t <= t0:
                break
            u = _smooth((t - t0) / max(1e-3, dur))
            ang = _lerp(ang, deg, u)
            d = dv
        return ang, d

    def _hang_pose(self, k, oth, yaw, t, hands):
        """Pose dict of a hanging member: grip arms, straight dangling legs, sway + swing tilt."""
        p = dict(oth)
        p["root.yaw"] = yaw
        p["root.ground"], p["root.pivot"] = 0.0, 0.0
        p.update(grip_pose(hands))
        ph = 0.9 * k
        ang, (dx, dy) = self._swing(t)
        yr = math.radians(yaw)
        rgt = dx * math.cos(yr) + dy * math.sin(yr)          # swing direction in the body's right / forward axes
        fwd = -dx * math.sin(yr) + dy * math.cos(yr)
        # feet swing TOWARD d below the hands: tip the head away from d
        p["torso.roll"] = -ang * rgt + self.sway * math.sin(2 * math.pi * t / 2.3 + ph)
        p["torso.pitch"] = -ang * fwd + 0.5 * self.sway * math.sin(2 * math.pi * t / 3.1 + ph + 1.0)
        p["torso.twist"] = 0.0
        dang = 4.0 * math.sin(2 * math.pi * t / 1.7 + ph)
        p.update({"lleg.swing": dang, "rleg.swing": -dang, "lleg.raise": 2.0, "rleg.raise": 2.0,
                  "lleg.twist": 0.0, "rleg.twist": 0.0})
        return p

    def _grips_world(self, p, loc, scale):
        ank = ankle_points(p, scale)
        return {s: (loc[0] + v[0], loc[1] + v[1], loc[2] + v[2]) for s, v in ank.items()}

    def _hands_world(self, p, loc, hands, scale):
        return [(s, (loc[0] + v[0], loc[1] + v[1], loc[2] + v[2])) for s, v in hand_points(p, hands, scale)]

    # -------------------------------------------------- solve
    def _key(self, t):
        return (round(t, 6), tuple(id(a._sim) for a in self.m))

    def solve(self, t):
        key = self._key(t)
        if key in self._cache:
            return self._cache[key]
        if len(self._cache) > 4000:
            self._cache.clear()
        res = self._solve(t)
        self._cache[key] = res
        return res

    def _solve(self, t):
        n = len(self.m)
        oth = [a.sample(t, final=False) for a in self.m]
        own = [_world_loc(p) for p in oth]
        sc = [getattr(a, "scale", 1.0) for a in self.m]
        hands = ["two"] + [self.links[self.names[k]].get("hands", "two") for k in range(1, n)]
        pose, loc = [None] * n, [None] * n
        ia = self._anchor(t)
        # top of the chain: its own flight, or stacked on an anchor, or easing back after an anchor let go
        top_own = own[0]
        if self.fall_t is not None and t > self.fall_t:
            p0 = self.solve(self.fall_t)
            ft = t - self.fall_t
            z = p0[0][1][2] - 0.5 * G * ft * ft
            top_own = (p0[0][1][0], p0[0][1][1], z if self.floor is None else max(self.floor, z))
        else:
            for name, t0, t1 in self.anchors:
                if t1 <= t < t1 + self.rise and name in self.names and ia is None:
                    st = self.solve(t1 - 1e-4)[0][1]
                    u = _smooth((t - t1) / self.rise)
                    top_own = tuple(_lerp(st[q], own[0][q], u) for q in range(3))
        pose[0], loc[0] = dict(oth[0]), top_own
        start = 1
        if ia is not None:
            # the anchor stands where its own keys put it, arms (reaching) up to the member above
            wa = self._w(ia, t)
            pa = dict(oth[ia])
            g = grip_pose(hands[ia])
            for c, v in g.items():
                pa[c] = _lerp(oth[ia][c], v, wa)
            pose[ia], loc[ia] = pa, _world_loc(pa)
            fp, free = list(pose), list(loc)          # where they'd hang without the anchor
            self._down(1, ia, t, oth, own, sc, hands, fp, free)
            for k in range(ia - 1, -1, -1):           # everyone above sits on the hands below
                yaw = oth[k]["root.yaw"] if k == 0 else pose[k + 1]["root.yaw"]
                pk = dict(oth[0]) if k == 0 else self._hang_pose(k, oth[k], yaw, t, hands[k])
                if k == 0:
                    pk["root.ground"], pk["root.pivot"] = 0.0, 0.0
                hw = self._hands_world(pose[k + 1], loc[k + 1], hands[k + 1], sc[k + 1])
                gl = ankle_points(pk, sc[k])
                tgt = _mid([h for _s, h in hw])
                gm = _mid([gl[s] for s, _h in hw])
                st = (tgt[0] - gm[0], tgt[1] - gm[1], tgt[2] - gm[2])
                fl = free[k] if k else top_own
                pose[k], loc[k] = pk, tuple(_lerp(fl[q], st[q], wa) for q in range(3))
            start = ia + 1
        self._down(start, n, t, oth, own, sc, hands, pose, loc)
        return [(pose[k], loc[k], oth[k]) for k in range(n)]

    def _down(self, start, stop, t, oth, own, sc, hands, pose, loc):
        """Top-down: members start..stop-1 hang from the one above (fills the pose / loc lists in place)."""
        for k in range(start, stop):                  # hanging from the one above
            w = self._w(k, t)
            if w <= 0.0:
                pose[k], loc[k] = dict(oth[k]), own[k]
                continue
            if self._released(k, t):                  # let go: drops from where the grip was
                L = self.links[self.names[k]]
                r = self.solve(L["release"] - 1e-4)
                pr, lr = r[k][0], r[k][1]
                ft = t - L["release"]
                z = lr[2] - 0.5 * G * ft * ft
                if self.floor is not None:
                    z = max(self.floor, z)
                pk = dict(pr)
                arms = min(1.0, ft / 0.5)
                for c in ("larm.swing", "rarm.swing"):
                    pk[c] = _lerp(pr[c], 40.0, arms)
                pose[k], loc[k] = pk, (lr[0], lr[1], z)
                continue
            yaw = pose[k - 1]["root.yaw"]
            pk = self._hang_pose(k, oth[k], yaw, t, hands[k])
            gw = self._grips_world(pose[k - 1], loc[k - 1], sc[k - 1])
            hl = hand_points(pk, hands[k], sc[k])
            tgt = _mid([gw[s] for s, _v in hl])
            hm = _mid([v for _s, v in hl])
            lk = (tgt[0] - hm[0], tgt[1] - hm[1], tgt[2] - hm[2])
            if self.floor is not None and lk[2] < self.floor:
                lk = (lk[0], lk[1], self.floor)
            if w < 1.0:                               # reaching up: blend from where they stand
                po = oth[k]
                pk = {c: (_lerp(po[c], pk[c], w) if c in BODY or c == "root.yaw" else pk[c]) for c in pk}
                lk = tuple(_lerp(own[k][q], lk[q], w) for q in range(3))
            pose[k], loc[k] = pk, lk

    def _delta(self, k, t):
        pk, lk, ok = self.solve(t)[k]
        if k == 0 and pk is not None and _close(lk, _world_loc(ok)) and self._anchor(t) is None:
            return {}
        if k > 0 and self._w(k, t) <= 0.0:
            return {}
        out = {}
        if k == 0 or self._anchor(t) != k:            # place the body: raw feet origin = the solved point
            out = {"root.x": lk[0] - ok["root.x"], "root.y": lk[1] - ok["root.y"], "root.z": lk[2] - ok["root.z"],
                   "root.ground": -ok["root.ground"], "root.pivot": -ok.get("root.pivot", 0.0)}
        if k > 0:
            out["root.yaw"] = pk["root.yaw"] - ok["root.yaw"]
            for c in BODY:
                out[c] = pk[c] - ok[c]
        return out


def _close(a, b, eps=1e-6):
    return all(abs(a[q] - b[q]) < eps for q in range(3))


# ------------------------------------------------------------------ tether (a rope from a point to the waist)

WAIST = (0.0, 0.62, -0.78)        # torso frame: the front of the belly, just above the hips


def waist_point(actor, w):
    return world_point(actor, w, "Torso", WAIST)


class Tether:
    """A rope of `length` studs from a fixed point to the actor's waist. Live verlet rope (gravity, floor, pushed
    out of every body and the anchor prop's box). Until t_snap the actor cannot get farther than `length` from the
    anchor (a final layer clamps the root); at t_snap the rope breaks at `split` (fraction from the anchor) and the
    two halves flop: one hangs from the waist, one falls by the anchor."""

    def __init__(self, S, actor, anchor, length=4.0, t_snap=None, split=0.55, prop_box=None, color="#d32f2f",
                 radius=0.07, n=26, handles=True, end="waist", t_show=None):
        """end: "waist" (default) or "rhand" / "lhand" (Don't Stay Up: a cord to a plug in the fist; no length
        clamp, the rope just follows the hand). t_show: the rope is not drawn before this time."""
        self.S, self.a, self.A = S, actor, tuple(anchor)
        self.L, self.t_snap, self.split = float(length), t_snap, split
        self.prop_box, self.color, self.radius, self.n = prop_box, color, radius, n
        self.handles, self.owner, self.slots = handles, actor.name, 2
        self.end, self.t_show = end, t_show
        self.own_parts = ("Torso",) if end == "waist" else ("Torso", "Right Arm" if end == "rhand" else "Left Arm")
        self._sim_key, self._states = None, None
        self.taut_t = None
        S.ropes.append(self)
        if end != "waist":
            return

        def clamp(act, t):
            if self.t_snap is not None and t >= self.t_snap:
                return {}
            w = act.world_of(act.sample(t, final=False))
            W = waist_point(act, w)
            d = [W[q] - self.A[q] for q in range(3)]
            D = math.sqrt(sum(v * v for v in d)) or 1e-9
            if D <= self.L:
                return {}
            k = self.L / D
            fix = [self.A[q] + d[q] * k - W[q] for q in range(3)]
            return {"root.x": fix[0], "root.y": fix[1], "root.z": fix[2]}
        clamp.final = True
        actor.layer(clamp)

    def end_point(self, w):
        """Where the rope meets the actor (posed world w): the waist, or the centre of a fist."""
        if self.end == "rhand":
            return world_point(self.a, w, "Right Arm", (0.5, 0, HAND_Z))
        if self.end == "lhand":
            return world_point(self.a, w, "Left Arm", (-0.5, 0, HAND_Z))
        return waist_point(self.a, w)

    def first_taut(self, dur, step=1 / 48.0):
        """First time the rope is pulled straight (for a twang sound), or None."""
        t = 0.0
        while t < dur:
            if self.t_snap is not None and t >= self.t_snap:
                return None
            w = self.a.world_of(self.a.sample(t, final=False))
            W = self.end_point(w)
            if math.dist(W, self.A) >= self.L - 1e-3:
                return t
            t += step
        return None

    # -------------------------------------------------- simulation
    def _bodies(self, t, near, rad):
        out = []
        for a in self.S.actors:
            if getattr(a, "extra", False) or not a.visible_at(t):
                continue
            w = a.world(t)
            lx, ly, lz = w["loc"]
            if math.dist((lx, ly, lz + 3.0), near) > rad + 4.0:
                continue
            out += [(bx, a is self.a) for bx in anim.part_boxes(w, a.parts)]
        return out

    def _simulate(self):
        S, n, L = self.S, self.n, self.L
        dt, iters = 1 / 120.0, 24
        seg = L / (n - 1)
        steps = int((S.duration + 0.6) / dt) + 2
        W0 = self.end_point(self.a.world(0.0))
        pts = [tuple(self.A[q] + (W0[q] - self.A[q]) * i / (n - 1) for q in range(3)) for i in range(n)]
        prev = list(pts)
        cut = max(1, min(n - 2, int(round(self.split * (n - 1)))))
        states = []
        pad = self.radius + 0.03
        floor = 0.0 + self.radius
        lo_hi = self.prop_box

        def settle(pts, W, broken, t, bodies):
            for _ in range(iters):
                for i in range(n - 1):
                    if broken and i == cut:
                        continue
                    a, b = pts[i], pts[i + 1]
                    d = [b[q] - a[q] for q in range(3)]
                    D = math.sqrt(sum(v * v for v in d)) or 1e-9
                    if D <= seg:
                        continue                      # a rope only pulls, never pushes
                    f = (D - seg) / D * 0.5
                    pts[i] = tuple(a[q] + d[q] * f for q in range(3))
                    pts[i + 1] = tuple(b[q] - d[q] * f for q in range(3))
                pts[0] = self.A
                pts[-1] = W
            for i in range(1, n - 1):             # floor, prop box, bodies
                p = pts[i]
                if p[2] < floor:
                    p = (p[0], p[1], floor)
                if lo_hi is not None:
                    lo, hi = lo_hi
                    if all(lo[q] - pad < p[q] < hi[q] + pad for q in range(3)):
                        pen = [(p[q] - (lo[q] - pad), q, -1) for q in range(3)] + \
                              [((hi[q] + pad) - p[q], q, 1) for q in range(3)]
                        dmin, q, sgn = min(pen)
                        p = tuple(p[j] + (sgn * dmin if j == q else 0.0) for j in range(3))
                for bx, own in bodies:
                    p = anim.push_out_of_box(p, bx, pad)
                pts[i] = p
            return pts

        for _ in range(240):                          # settle the starting shape (1 s, still)
            bodies = self._bodies(0.0, W0, L)
            pts = settle(pts, W0, False, 0.0, bodies)
            prev = list(pts)
        for s in range(steps):
            t = s * dt
            broken = self.t_snap is not None and t >= self.t_snap
            if broken and (s == 0 or (s - 1) * dt < self.t_snap):     # the snap: both new ends recoil
                for i in range(n):
                    prev[i] = tuple(pts[i][q] - (pts[i][q] - prev[i][q]) * 0.2 for q in range(3))
                for i, j in ((cut, cut - 1), (cut + 1, cut + 2)):
                    if 0 < j < n:
                        kick = [pts[j][q] - pts[i][q] for q in range(3)]
                        prev[i] = tuple(pts[i][q] - kick[q] * 0.35 for q in range(3))
            W = self.end_point(self.a.world(t))
            nxt = []
            for i in range(n):
                p, pp = pts[i], prev[i]
                v = [(p[q] - pp[q]) * 0.985 for q in range(3)]
                nxt.append((p[0] + v[0], p[1] + v[1], p[2] + v[2] - G * dt * dt))
            prev = pts
            mid = pts[n // 2]
            pts = settle(nxt, W, broken, t, self._bodies(t, mid, L))
            states.append(list(pts))
        return dt, cut, states

    def _ensure(self):
        key = tuple(id(a._sim) for a in self.S.actors)
        if self._states is None or self._sim_key != key:
            self._sim_key = key
            self._dt, self._cut, self._states = self._simulate()

    def polylines(self, t):
        if self.t_show is not None and t < self.t_show - 1e-6:
            return []
        self._ensure()
        i = max(0, min(len(self._states) - 1, int(round(t / self._dt))))
        pts = self._states[i]
        if self.t_snap is not None and t >= self.t_snap:
            return [pts[: self._cut + 1], pts[self._cut + 1:][::-1]]   # anchor half, waist half (from the waist)
        return [pts]


# ------------------------------------------------------------------ seats on furniture props in the beat

def prop_seat(props, name):
    """'couch' | 'couch_l' | 'couch_m' | 'couch_r' (or <prop name>_l/_m/_r) -> seat dict(x, y, yaw, h) from the
    beat's own lib prop (its pos / yaw / scale), or None. _l = the couch's +x end (screen-left from the front
    camera, the house convention), _r = its -x end. Seat h 1.5 (cushion top), sitter 0.5 in from the front."""
    base, side = name, "m"
    for suf in ("_l", "_m", "_r"):
        if name.endswith(suf):
            base, side = name[: -len(suf)], suf[1]
    for p in props:
        if p.get("kind") == "lib" and base in (p.get("name"), p.get("prop"), str(p.get("prop", "")).split(":")[0]):
            sc = p.get("scale", 1.0)
            sx = {"l": 1.25, "m": 0.0, "r": -1.25}[side] * sc if p.get("prop") == "couch" else \
                {"l": 0.3, "m": 0.0, "r": -0.3}[side] * p["size"][0]
            sy = 0.45 * sc if p.get("prop") == "couch" else 0.0
            h = 1.5 * sc if p.get("prop") == "couch" else p["size"][2]
            try:                                     # a prop with its own seat height (the armchair) and spot
                import propinfo                      # ("seat_at": the school_desk's built-in chair)
                info = propinfo.PROPS.get(propinfo.base(str(p.get("prop", ""))), {})
                sh = info.get("seat_h")
                if sh is not None:
                    h = sh * sc
                if info.get("seat_at") and side == "m":
                    sx, sy = info["seat_at"][0] * sc, info["seat_at"][1] * sc
            except ImportError:
                pass
            yaw = p.get("yaw", 0.0)
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            x, y, z = p["pos"]
            return dict(x=x + sx * c - sy * s, y=y + sx * s + sy * c, yaw=yaw, h=h + z)
    return None


def scoot(S, a, t, x1, y1, dur=None, face=None):
    """Seated slide along a couch to (x1, y1): little butt hops (3 per 2 studs), hands pushing on the cushion,
    a body wiggle. Stays seated (root.z keys untouched). Returns the end time."""
    x0, y0 = a.value("root.x", t), a.value("root.y", t)
    dist = math.hypot(x1 - x0, y1 - y0)
    dur = dur or max(0.45, min(1.1, dist * 0.32))
    a.move(t, dur, {"root.x": x1, "root.y": y1}, ease="smooth")
    if face:
        a.face(t, face)
    hops = max(2, int(round(dist * 1.4)))

    def fn(actor, tt):
        if tt <= t or tt >= t + dur:
            return {}
        u = (tt - t) / dur
        ph = u * hops * math.pi
        env = math.sin(math.pi * u) ** 0.5
        return {"root.z": 0.16 * abs(math.sin(ph)) * env, "torso.roll": 5.0 * math.sin(ph) * env,
                "torso.pitch": 6.0 * env, "arms.raise": (14.0 * env, 14.0 * env),
                "arms.swing": (-8.0 * env, -8.0 * env)}
    a.layer(fn)
    S.effect(t + 0.05, "sfx", name="cloth", gain=0.4)
    return t + dur
