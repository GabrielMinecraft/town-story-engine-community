"""A second pair of arms, and the thing on the back that owns them (Mauuuu111's fork, 2026-12-25; their
"arms4", here the plan verb "extra_arms").

Actor.extra_arms = Arms4(): keyed pose of the LOWER pair, on top of the normal two arms.
  key(t, lsw, lra, rsw, rra)   swing (forward +) / raise (outward +) of the lower left / right arm, degrees
  drain = t                    from t on the lower arms lose their sleeves and turn grey (they were never theirs)
  rider = [(t, on)]            the thing on the back is visible
  only_pale = True             grey from the start
bake() adds st["extra_arms"] (pose, show, pale, rider, head, wrap) per frame; render/extra_arms_render.py
draws it."""
import math

REST = (4.0, 9.0, 4.0, 9.0, 1.0, 1.0)     # lsw, lra, rsw, rra, left stretch, right stretch
LEN = 1.5                                 # shoulder -> middle of the hand


def reach(side, x, y, z):
    """Swing, raise, stretch that put the lower hand at (x, y, z) in torso space (y = forward, z up, 0 = torso centre).
    side -1 = left, +1 = right. The arm may stretch: it is not a person's arm."""
    tx, tz, c = x - side * 0.93, z + 0.12, side * 0.43
    zl = math.sqrt(max(0.01, tx * tx + tz * tz - c * c))
    best = None
    for zz in (zl, -zl):
        L, sw = math.hypot(y + 0.06, zz), math.atan2(y + 0.06, -zz)
        # rotate (c, zz) onto (tx, tz) about the forward axis: x' = c cos b + z sin b, z' = -c sin b + z cos b
        b = math.atan2(tx, tz) - math.atan2(c, zz)
        b = (b + math.pi) % (2 * math.pi) - math.pi
        if best is None or abs(b) < abs(best[1]):
            best = (sw, b, L)
    sw, b, L = best
    return math.degrees(sw), math.degrees(b) * (1 if side < 0 else -1), L / LEN


class Arms4:
    def __init__(self, seed=0):
        self.keys = [(-1.0, REST, 0.2)]
        self.shown = [(-1.0, True)]
        self.drain = None
        self.rider = []
        self.head = [(-1.0, 0.0, 0.0, 0.0)]   # (t, turn, tilt, peek -1..1 over the right / left shoulder) of the thing's head
        self.seed = seed
        self.wrap = []                        # (t, 0..1, dur) the two arms closing around the waist from behind

    def key(self, t, pose, dur=0.2):
        pose = tuple(float(x) for x in pose)
        self.keys.append((t, pose + (1.0, 1.0)[: 6 - len(pose)], dur))
        self.keys.sort(key=lambda k: k[0])

    @staticmethod
    def _back(u):                              # quick arrival with a small overshoot
        u = min(1.0, max(0.0, u))
        c = 1.4
        return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2

    def sample(self, t):
        cur = self.keys[0][1]
        for t0, p, dur in self.keys[1:]:
            if t <= t0:
                break
            k = self._back((t - t0) / max(dur, 1e-3))
            cur = tuple(a + (b - a) * k for a, b in zip(cur, p))
        w = [2.2 * math.sin(1.9 * t + self.seed * 1.7 + i * 1.3) for i in range(4)] + [0.0, 0.0]
        pose = [round(a + b, 3) for a, b in zip(cur, w)]
        show = [v for (s, v) in sorted(self.shown) if s <= t][-1]
        rid = [v for (s, v) in sorted(self.rider) if s <= t]
        h0 = self.head[0]
        for h in sorted(self.head)[1:]:
            if t > h[0]:
                k = self._back((t - h[0]) / 0.25)
                h0 = (h[0],) + tuple(h0[i] + (h[i] - h0[i]) * k for i in (1, 2, 3))
        wr = 0.0
        for (s, v, d) in sorted(self.wrap):
            if t > s:
                u = min(1.0, (t - s) / max(d, 1e-3))
                wr += (v - wr) * u * u * (3 - 2 * u)
        return dict(wrap=round(wr, 4), pose=pose, show=show, pale=self.drain is not None and t >= self.drain,
                    rider=bool(rid and rid[-1]), head=[round(v, 3) for v in h0[1:4]])


def attach(a, seed=0, spread=46.0):
    """Give actor `a` a second pair of arms; its own arms sit a little higher and wider so all four are readable."""
    if getattr(a, "extra_arms", None):
        return a.extra_arms
    a.extra_arms = Arms4(seed)

    @a.layer
    def fn(actor, t):
        out = {}
        for s in ("larm", "rarm"):
            sw = actor._raw(s + ".swing", t)
            k = max(0.0, 1.0 - abs(sw) / 70.0)           # only when the arm hangs
            ra = actor._raw(s + ".raise", t)
            out[s + ".raise"] = k * max(0.0, spread - max(0.0, ra))
        return out
    return a.extra_arms
