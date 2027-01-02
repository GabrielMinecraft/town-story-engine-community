"""Keyframe timeline for R6 actors and the camera. Pure Python (runs outside Blender); `Scene.bake()` writes the
per-frame data the Blender renderer reads.

Units: time in SECONDS (render fps is chosen at bake time), distances in studs, angles in degrees.
World: Blender axes. x right, y forward (away from the default camera), z up. Yaw 0 = facing +y... the default
camera sits on the -y side? No: see Camera: az=0 puts the camera on the +y side, so an actor with yaw 0 faces
the camera. Actor forward vector for yaw is (-sin yaw, cos yaw).

Channels (all default 0):
    root.x root.y root.z root.yaw      position (z = height of the lowest body point above the floor while
                                        root.ground = 1, the default) and facing
    root.ground                        1 = keep the lowest point of the body at root.z (feet on the floor,
                                        a lying body on the floor); 0 = raw (root.z is the feet base)
    torso.pitch torso.roll torso.twist lean forward +, lean to own right +, turn left +
    head.nod head.turn head.tilt       look down +, look left +, tilt to own right +
    larm.* rarm.* lleg.* rleg.*        swing (forward +), raise (sideways outward +), twist
Keys are per channel. A key's ease shapes the transition that ARRIVES at it. Each limb group can lag behind
the body (overlapping action): `Actor.lag = {"head": 0.06, ...}` shifts sampling of that group's keys.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ease as E  # noqa: E402

GROUPS = ("root", "torso", "head", "larm", "rarm", "lleg", "rleg")
CHANNELS = {
    "root": ("x", "y", "z", "yaw", "ground", "pivot"),
    "torso": ("pitch", "roll", "twist"),
    "head": ("nod", "turn", "tilt"),
    "larm": ("swing", "raise", "twist"),
    "rarm": ("swing", "raise", "twist"),
    "lleg": ("swing", "raise", "twist"),
    "rleg": ("swing", "raise", "twist"),
}
DEFAULT = {"root.ground": 1.0}
F30 = 1 / 30.0
CAM_FLOOR = 0.3   # lowest camera height (studs)
# (period s, damping ratio) per group; measured: body period 5-6 fr, zeta ~0.5 (16-20 % overshoot, 1 visible
# oscillation, still in 3-6 fr); heads overshoot most and arrive last; arms period ~10 fr for gestures.
# Measured spring classes (analysis/curves.md, fitted to 12 tracked moves): (period s, zeta, kick).
# Use by name: a.spring["rarm"] = "pop". light = 11 % overshoot, settles 0.12 s; pop = 48 % overshoot, -6 %
# rebound, 0.37 s; heavy = over-damped, ~50 % overshoot that sinks back slowly with no rebound, 0.63 s.
SPRING_CLASS = {
    "light": (1 / 6.5, 0.70, 1.0),
    "pop": (1 / 3.2, 0.55, 1.8),
    "heavy": (1 / 2.17, 1.28, 4.55),
    "std": (5 * (1 / 30.0), 0.45, 0.0),
}
SPRING_DEFAULT = {
    "root": None, "root.z": (5 * F30, 0.5), "root.yaw": (5 * F30, 0.55),
    "torso": (5 * F30, 0.5), "head": (5 * F30, 0.4),
    "larm": (5 * F30, 0.45), "rarm": (5 * F30, 0.45),
    "lleg": (5 * F30, 0.55), "rleg": (5 * F30, 0.55),
}
LAG_DEFAULT = dict(root=0.0, torso=0.0, head=F30, larm=F30, rarm=F30, lleg=0.0, rleg=0.0)  # style_smooth widens
ALL = ["%s.%s" % (g, c) for g in GROUPS for c in CHANNELS[g]]


class Channel:
    def __init__(self, default=0.0):
        self.keys = []          # (t, value, ease_fn)
        self.default = default

    def key(self, t, v, ease="smooth"):
        f = E.get(ease)
        ks = [k for k in self.keys if abs(k[0] - t) > 1e-6]
        ks.append((t, float(v), f))
        ks.sort(key=lambda k: k[0])
        self.keys = ks

    def sample(self, t):
        ks = self.keys
        if not ks:
            return self.default
        if t <= ks[0][0]:
            return ks[0][1]
        if t >= ks[-1][0]:
            return ks[-1][1]
        lo, hi = 0, len(ks) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ks[mid][0] <= t:
                lo = mid
            else:
                hi = mid
        t0, v0, _ = ks[lo]
        t1, v1, f = ks[hi]
        u = (t - t0) / (t1 - t0)
        return v0 + (v1 - v0) * f(u)


def _expand(pose):
    """Pose shorthand: {"arms.swing": 30} -> both arms; {"legs.raise": 5}; mirrored {"arms.raise": (10, -5)}
    gives (left, right)."""
    out = {}
    for k, v in pose.items():
        g, c = k.split(".")
        pair = {"arms": ("larm", "rarm"), "legs": ("lleg", "rleg")}.get(g)
        if pair:
            lv, rv = (v if isinstance(v, (tuple, list)) else (v, v))
            out["%s.%s" % (pair[0], c)] = lv
            out["%s.%s" % (pair[1], c)] = rv
        else:
            out[k] = v
    return out


class Actor:
    def __init__(self, name, avatar=None, x=0.0, y=0.0, yaw=0.0, lag=None):
        self.name = name
        self.avatar = avatar or name
        self.parts = parts_for(self.avatar)     # rig boxes: PARTS, or with this character's own (bigger) head
        # drawn this size from the feet: the recipe's "scale" (a mascot: a short body under a big head), or plan.json
        # "scales" (set after this by plan_story, which wins). bounds() and the bake both use it.
        self.scale = float(recipe(self.avatar).get("scale", 1.0))
        self.recipe_scale = self.scale          # bounds() applies the scale only while it is still this one
        ears = (recipe(self.avatar).get("head") or {}).get("ears") or {}
        self.top_extra = float(ears.get("height", 0.0))   # built-in ears stick up past the head: frame them too
        self.ch = {c: Channel(DEFAULT.get(c, 0.0)) for c in ALL}
        self.ch["root.x"].default = x
        self.ch["root.y"].default = y
        self.ch["root.yaw"].default = yaw
        # overlapping action defaults (seconds): measured lags go in here (see analysis/STYLE.md)
        self.lag = dict(LAG_DEFAULT)
        if lag:
            self.lag.update(lag)
        # SPRING FOLLOW (the core of the style, see analysis/STYLE.md): each channel's keyed target is chased by a
        # damped spring (period seconds, damping ratio). Fast keys + spring = anticipation-free overshoot,
        # one visible settle wobble and natural overlap (heads/arms lag because their springs are softer).
        # None = no spring (follows keys exactly). Keys: group name or full channel name (channel wins).
        self.spring = dict(SPRING_DEFAULT)
        self._sim = {}
        self.spring_keys = {}    # channel or group -> [(t, spec)]: spring spec switches at t (spring_at)
        self.pitch_legs = 0.0    # 1 = legs counter-swing torso.pitch after the springs so planted feet stay down
        self.pivot_z = -1.0      # root.pivot point below the torso centre: -1 = hips, -3 = feet
        self._nospring = {}     # channel -> [(t0, t1)]: spring off (follows keys exactly) inside the window
        self.layers = []        # callables (actor, t) -> {channel: additive offset}
        self.face_keys = []     # (t, face name) for expression swaps
        self.events = []        # recorded key moments (see event())
        self.visible = [(0.0, True)]

    # -------------------------------------------------- authoring
    def value(self, c, t):
        return self.ch[c].sample(t)

    def key(self, t, pose, ease="smooth"):
        """Hard keys at time t."""
        for c, v in _expand(pose).items():
            self.ch[c].key(t, v, ease)
        return self

    def move(self, t, dur, pose, ease="smooth", hold=True):
        """Transition into `pose` starting at t, arriving at t+dur. Adds a hold key at t (current value) so the
        move starts from wherever the channel is at that moment."""
        pose = _expand(pose)
        if hold:
            for c in pose:
                self.ch[c].key(t, self.ch[c].sample(t), "smooth")
        for c, v in pose.items():
            self.ch[c].key(t + dur, v, ease)
        return t + dur

    def hold(self, t, channels=None):
        for c in (channels or ALL):
            self.ch[c].key(t, self.ch[c].sample(t), "smooth")

    def _pivot_offset(self, t, pv):
        p = {c: self.ch[c].sample(t) for c in ALL}
        T = _euler(joint_eulers(p)["Torso"])
        hx, hy, _ = _mv(T, (0, 0, self.pivot_z))
        dx, dy = -hx * pv, -hy * pv
        yw = math.radians(p["root.yaw"])
        return dx * math.cos(yw) - dy * math.sin(yw), dx * math.sin(yw) + dy * math.cos(yw)

    def set_pivot(self, t, value):
        """Switch root.pivot to `value` at t without the body jumping: the root x/y keys from t on are shifted
        by the change in pivot offset at that moment (computed from the keyed torso pose at t). Use 1 for hips,
        3 for feet (with the default pivot_z = -1), 0 for the torso centre."""
        old = self.ch["root.pivot"].sample(t)
        ox, oy = self._pivot_offset(t, old)
        nx, ny = self._pivot_offset(t, value)
        dx, dy = ox - nx, oy - ny
        for c, d in (("root.x", dx), ("root.y", dy)):
            ch = self.ch[c]
            if not ch.keys:
                ch.key(0.0, ch.default, "smooth")
            ch.key(t - 1e-4, ch.sample(t - 1e-4), "smooth")
            ch.keys = [(kt, v + d if kt >= t - 1e-5 else v, f) for kt, v, f in ch.keys]
            if not any(abs(kt - t) < 1e-5 for kt, _, _ in ch.keys):
                ch.key(t, ch.sample(t - 1e-4) + d, "linear")
        self.ch["root.pivot"].key(t - 1e-4, old, "linear")
        self.ch["root.pivot"].key(t, value, "linear")

    def spring_at(self, t, channels, spec):
        """From time t on, use spring `spec` (class name, tuple, or None) for these channels/groups. E.g. a
        thrown point: a.spring_at(t, "rarm", (10*F, 0.4)); back to normal: a.spring_at(t2, "rarm", "std")."""
        if isinstance(channels, str):
            channels = [channels]
        for c in channels:
            self.spring_keys.setdefault(c, []).append((t, spec))
            self.spring_keys[c].sort(key=lambda k: k[0])

    def _spec_at(self, c, t):
        for key in (c, c.split(".")[0]):
            ks = self.spring_keys.get(key)
            if ks:
                cur = None
                found = False
                for tt, sp in ks:
                    if tt <= t:
                        cur, found = sp, True
                if found:
                    return cur
        return self.spring_of(c)

    def nospring(self, channels, t0, t1):
        """Switch the spring off for these channels (names or groups) between t0 and t1: the channel follows
        its keys exactly there (hard stops, hand-built paths) and the spring resumes from that state after."""
        if isinstance(channels, str):
            channels = [channels]
        pairs = {"arms": ("larm", "rarm"), "legs": ("lleg", "rleg")}
        flat = []
        for c in channels:
            g, _, n = c.partition(".")
            for gg in pairs.get(g, (g,)):
                flat.append(gg + "." + n if n else gg)
        for c in flat:
            for cc in ([c] if "." in c else ["%s.%s" % (c, n) for n in CHANNELS[c]]):
                self._nospring.setdefault(cc, []).append((t0, t1))

    def face(self, t, name):
        self.face_keys.append((t, name))
        self.face_keys.sort()

    def show(self, t, on=True):
        self.visible = [v for v in self.visible if abs(v[0] - t) > 1e-9] + [(t, on)]
        self.visible.sort()

    def layer(self, fn):
        self.layers.append(fn)
        return fn

    # -------------------------------------------------- evaluation
    def spring_of(self, c):
        if c in self.spring:
            return self.spring[c]
        return self.spring.get(c.split(".")[0])

    def prepare(self, duration, rate=480):
        """Simulate every sprung channel over the scene (semi-implicit Euler at `rate` Hz)."""
        self._sim = {}
        n = int(duration * rate) + 2
        dt = 1.0 / rate
        def resolve(sp):
            if isinstance(sp, str):
                sp = SPRING_CLASS[sp]
            if not sp:
                return None
            return (2 * math.pi / sp[0], sp[1], sp[2] if len(sp) > 2 else 0.0)

        for c in ALL:
            varying = c in self.spring_keys or c.split(".")[0] in self.spring_keys
            sp = self.spring_of(c)
            if (not sp and not varying) or not self.ch[c].keys:
                continue
            cur = resolve(sp)
            w, zeta, kick = cur if cur else (1.0, 1.0, 0.0)
            lag = self.lag.get(c.split(".")[0], 0.0)
            x = self.ch[c].sample(-lag)
            prev = x
            v = 0.0
            arr = [x]
            wins = self._nospring.get(c, ())
            for i in range(1, n):
                tgt = self.ch[c].sample(i * dt - lag)
                if varying:
                    cur = resolve(self._spec_at(c, i * dt))
                    if cur is None:          # spring off: follow keys exactly
                        v = (tgt - x) / dt
                        x = prev = tgt
                        arr.append(x)
                        continue
                    w, zeta, kick = cur
                if wins:
                    win = next(((a0, a1) for a0, a1 in wins if a0 <= i * dt <= a1), None)
                    if win:
                        # follow the keys exactly; blend in over 1.5 fr on entry, carry the key velocity on exit
                        k = min(1.0, (i * dt - win[0]) / (1.5 / 30.0) + dt * 30)
                        nx = x + (tgt - x) * k
                        v = (nx - x) / dt
                        x = prev = nx
                        arr.append(x)
                        continue
                # kick (analysis/curves.md): extra launch velocity = kick * wn * (target change), so a fast
                # key is "thrown" into the pose (pop moves overshoot 35-50 %)
                if kick:
                    v += kick * w * (tgt - prev)
                prev = tgt
                acc = w * w * (tgt - x) - 2 * zeta * w * v
                v += acc * dt
                x += v * dt
                arr.append(x)
            self._sim[c] = (rate, arr)

    def _raw(self, c, t):
        s = self._sim.get(c)
        if s:
            rate, arr = s
            f = t * rate
            i = int(math.floor(f))
            if i < 0:
                return arr[0]
            if i >= len(arr) - 1:
                return arr[-1]
            k = f - i
            return arr[i] * (1 - k) + arr[i + 1] * k
        return self.ch[c].sample(t - self.lag.get(c.split(".")[0], 0.0))

    def sample(self, t, final=True):
        """All channels at t (springs + layers). final=False skips the layers marked `fn.final = True` (constraint
        layers that solve the body's FINAL pose from everything else, e.g. moves/chain.py hanging links and rope
        clamps: they call sample(t, final=False) to see the pose they correct)."""
        out = {}
        for c in ALL:
            out[c] = self._raw(c, t)
        if self.pitch_legs:
            k = self.pitch_legs * out["torso.pitch"]
            out["lleg.swing"] += k
            out["rleg.swing"] += k
        for fn in self.layers:
            if not final and getattr(fn, "final", False):
                continue
            for c, v in (fn(self, t) or {}).items():
                for cc, vv in _expand({c: v}).items():
                    out[cc] = out.get(cc, 0.0) + vv
        return out

    def world(self, t, final=True):
        """Final posed state at t (springs + layers + pivot + ground contact): loc, yaw (rad), joint eulers."""
        return self.world_of(self.sample(t, final), self.size_at(t))

    def size_at(self, t):
        """Whole-body size at t (plan_story "size", from noahchowdhury963-hue's fork): a.size_keys [(t0, value, dur)],
        smoothstep-eased; 1.0 without keys. Drawn about the feet, on top of any plan "scales"."""
        ks = getattr(self, "size_keys", None)
        if not ks:
            return 1.0
        v = 1.0
        for (t0, val, dur) in sorted(ks):
            if t >= t0 + dur:
                v = val
            elif t > t0:
                u = (t - t0) / max(1e-6, dur)
                return v + (val - v) * u * u * (3 - 2 * u)
            else:
                break
        return v

    def world_of(self, p, size=1.0):
        """world() for an already sampled channel dict p (size: size_at(t), for ground contact)."""
        eul = joint_eulers(p)
        x, y = p["root.x"], p["root.y"]
        pv = p.get("root.pivot", 0.0)
        if pv:
            # rotate the torso about a point below its centre (hips/feet) instead of its centre: shift the root
            # so that point stays where it was (horizontal only; height is handled by ground contact)
            T = _euler(eul["Torso"])
            hx, hy, _ = _mv(T, (0, 0, self.pivot_z))
            dx, dy = -hx * pv, -hy * pv
            yw = math.radians(p["root.yaw"])
            x += dx * math.cos(yw) - dy * math.sin(yw)
            y += dx * math.sin(yw) + dy * math.cos(yw)
        z = p["root.z"]
        g = max(0.0, min(1.0, p["root.ground"]))
        if g > 0:
            lo = lowest_point(eul, self.parts)
            z = z - g * lo * size
            sc = getattr(self, "scale", 1.0) or 1.0
            if abs(sc - 1.0) > 1e-6 and abs(sc - getattr(self, "recipe_scale", 1.0)) < 1e-6:
                # a recipe "scale" is drawn about this root: keep the contact point (feet, or the butt on a
                # seat) where it is, or a sitter sinks into the seat (castdemo 2026-12-22: 0.5 studs on a bench)
                z += g * lo * (1.0 - sc)
        return dict(loc=(x, y, z), yaw=math.radians(p["root.yaw"]), eul=eul, pose=p)

    def bounds(self, t, hair=0.6, final=True):
        """World-space box of the posed body at t: dict(min=(x,y,z), max=(x,y,z), head=(x,y,z) head centre,
        top=z of the head top incl. a hair/hat allowance). For camera framing of sitting/lying/jumping bodies.
        final=False: without the layers marked final (a "watch" gaze reads its target this way, so two people
        watching each other don't each need the other's finished pose)."""
        w = self.world(t, final)
        pts, head = body_points(w["eul"], self.parts)
        yw = w["yaw"]
        c, s_ = math.cos(yw), math.sin(yw)
        lx, ly, lz = w["loc"]
        wp = [(lx + px * c - py * s_, ly + px * s_ + py * c, lz + pz) for px, py, pz in pts]
        hx, hy, hz = head
        hw = (lx + hx * c - hy * s_, ly + hx * s_ + hy * c, lz + hz)
        mn = tuple(min(q[i] for q in wp) for i in range(3))
        mx = tuple(max(q[i] for q in wp) for i in range(3))
        top = max(mx[2], hw[2] + self.parts["Head"][1][2] + max(hair, getattr(self, "top_extra", 0.0) if hair else 0.0))
        sc = getattr(self, "scale", 1.0) or 1.0
        # A recipe "scale" is drawn from the feet, so frame and collide the drawn size. A plan.json "scales"
        # override keeps the old full-size bounds (old videos were staged on them; shot_check corrects for it):
        # "scaled" tells shot_check which one it got.
        scaled = abs(sc - 1.0) > 1e-6 and abs(sc - getattr(self, "recipe_scale", 1.0)) < 1e-6
        if scaled:
            f = lambda q: tuple(w["loc"][i] + (q[i] - w["loc"][i]) * sc for i in range(3))   # noqa: E731
            mn, mx, hw, top = f(mn), f(mx), f(hw), lz + (top - lz) * sc
        k = self.size_at(t)
        if abs(k - 1.0) > 1e-6:                       # plan_story "size": the drawn body is k times as big
            f = lambda q: tuple(w["loc"][i] + (q[i] - w["loc"][i]) * k for i in range(3))   # noqa: E731
            mn, mx, hw, top = f(mn), f(mx), f(hw), lz + (top - lz) * k
            scaled = True
        return dict(min=mn, max=mx, head=hw, top=top, scaled=scaled)

    def event(self, t, name, **data):
        """Record a key moment of a move (e.g. "land", "impact", "contact", "sit", "stop") so cameras and
        effects can hook onto it: Scene.events("land")."""
        data.update(t=t, name=name, actor=self.name)
        self.events.append(data)

    def face_at(self, t):
        cur = None
        for tt, n in self.face_keys:
            if tt <= t:
                cur = n
        return cur

    def visible_at(self, t):
        cur = True
        for tt, v in self.visible:
            if tt <= t:
                cur = v
        return cur

    def forward(self, t=None, yaw=None):
        y = math.radians(self.value("root.yaw", t) if yaw is None else yaw)
        return -math.sin(y), math.cos(y)

    def head_forward(self, t):
        """The face decal's local +Y normal in world space, including the sampled torso and head joints.

        Use the same joint hierarchy/rotation order as body_points() and the Blender renderer. In particular a
        pointing or looking actor's head can turn independently of its feet, even when root.yaw is unchanged.
        """
        p = self.sample(t)
        e = joint_eulers(p)
        torso = joint_matrix("Torso", e["Torso"])
        head = joint_matrix("Head", e["Head"])
        return _mv(_rz(math.radians(p["root.yaw"])), _mv(torso, _mv(head, (0.0, 1.0, 0.0))))


# ------------------------------------------------------------------ rig geometry (R6, studs, actor space)

def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(a, v):
    return tuple(sum(a[i][k] * v[k] for k in range(3)) for i in range(3))


def _euler(e, order="XYZ"):
    """Blender euler -> matrix. "XYZ" (default) = Rz * Ry * Rx; "XZY" = Ry * Rz * Rx (Blender's own convention:
    the mode names the axes in the order they are applied)."""
    if order == "XZY":
        return _mm(_ry(e[1]), _mm(_rz(e[2]), _rx(e[0])))
    return _mm(_rz(e[2]), _mm(_ry(e[1]), _rx(e[0])))


# Joint rotation order per part (also written to bake.json and used by the renderer as rotation_mode).
# Limbs use Roblox's own Motor6D convention: Transform = CFrame.Angles(raise, twist, swing) in the shoulder/hip
# joint frame (joint X = body forward, Y = up, Z = outward), i.e. swing about the lateral axis first, then twist
# about the vertical, then raise about the body's forward axis through the pivot = Blender "XZY" (Ry * Rz * Rx).
# So raise always hinges the limb sideways at the pivot (shoulder: torso edge, 0.5 below the top), and twist on a
# hanging or raised limb turns it about its own long axis instead of sweeping it around the torso's vertical.
# With raise = 0 or twist = 0 this is identical to the old XYZ order (Rz*Ry*Rx), so poses keyed with only
# swing+raise or only swing+twist (twist = azimuth of a forward arm) are unchanged.
JOINT_ORDER = {"Torso": "XYZ", "Head": "XYZ", "Left Arm": "XZY", "Right Arm": "XZY",
               "Left Leg": "XZY", "Right Leg": "XZY"}


def joint_matrix(name, e):
    """Rotation matrix of joint `name` (in its parent = torso frame) from its joint_eulers() triple."""
    return _euler(e, JOINT_ORDER.get(name, "XYZ"))


# public, stable aliases (move modules may build on these)
euler_matrix, mat_mul, mat_vec = None, None, None


def joint_eulers(p):
    """Semantic channels -> Blender joint eulers (radians; components x = swing, y = raise, z = twist for limbs)
    for the importer's joint empties. Rotation order per part: JOINT_ORDER (use joint_matrix(name, e))."""
    r = math.radians
    return {
        "Torso": (r(-p["torso.pitch"]), r(p["torso.roll"]), r(p["torso.twist"])),
        "Head": (r(-p["head.nod"]), r(p["head.tilt"]), r(p["head.turn"])),
        "Left Arm": (r(p["larm.swing"]), r(p["larm.raise"]), r(-p["larm.twist"])),
        "Right Arm": (r(p["rarm.swing"]), r(-p["rarm.raise"]), r(p["rarm.twist"])),
        "Left Leg": (r(p["lleg.swing"]), r(p["lleg.raise"]), r(-p["lleg.twist"])),
        "Right Leg": (r(p["rleg.swing"]), r(-p["rleg.raise"]), r(p["rleg.twist"])),
    }


# part: (pivot in torso space (x, y, z) Blender axes, half-size box (hx, hy, hz), box centre relative to pivot)
PARTS = {
    "Head": ((0, 0, 1.0), (0.6, 0.6, 0.6), (0, 0, 0.5)),
    "Left Arm": ((-1.0, 0, 0.5), (0.5, 0.5, 1.0), (-0.5, 0, -0.5)),
    "Right Arm": ((1.0, 0, 0.5), (0.5, 0.5, 1.0), (0.5, 0, -0.5)),
    "Left Leg": ((-0.5, 0, -1.0), (0.5, 0.5, 1.0), (0, 0, -1.0)),
    "Right Leg": ((0.5, 0, -1.0), (0.5, 0.5, 1.0), (0, 0, -1.0)),
}
TORSO_H = 3.0  # torso centre above the feet
euler_matrix, mat_mul, mat_vec = _euler, _mm, _mv
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_PARTS_CACHE, _RECIPES = {}, {}


def recipe(avatar):
    """The character recipe avatars_classic/<avatar>.json ({} if there is none)."""
    if avatar not in _RECIPES:
        try:
            _RECIPES[avatar] = json.load(open(os.path.join(_ROOT, "avatars_classic", "%s.json" % avatar), encoding="utf8"))
        except (OSError, ValueError):
            _RECIPES[avatar] = {}
    return _RECIPES[avatar]


def parts_for(avatar):
    """PARTS for one character: the same, except a custom head from its recipe's "head" key
    (avatars_classic/<avatar>.json, "size": [w, h, d] studs; see build_avatar.head_box: the bottom sits 0.1 into
    the neck). Framing, bounds, collisions and ground contact then use that head."""
    if avatar not in _PARTS_CACHE:
        parts = PARTS
        h = recipe(avatar).get("head")
        if h and h.get("size"):
            w, ht, d = h["size"]
            parts = dict(PARTS, Head=((0, 0, 1.0), (w / 2.0, d / 2.0, ht / 2.0), (0, 0, 0.9 + ht / 2.0 - 1.0)))
        _PARTS_CACHE[avatar] = parts
    return _PARTS_CACHE[avatar]


def body_points(eul, parts=PARTS):
    """Corner points of every posed part in root space (root at the feet, torso centre at z=3), and the head
    centre. Used by bounds() for framing. parts: an actor's own (Actor.parts, parts_for())."""
    T = _euler(eul["Torso"])
    pts = []
    for sx in (-1, 1):
        for sy in (-0.5, 0.5):
            for sz in (-1, 1):
                v = _mv(T, (sx, sy, sz))
                pts.append((v[0], v[1], v[2] + TORSO_H))
    head = None
    for name, (piv, half, cen) in parts.items():
        M = _mm(T, joint_matrix(name, eul[name]))
        pw = _mv(T, piv)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    v = _mv(M, (cen[0] + sx * half[0], cen[1] + sy * half[1], cen[2] + sz * half[2]))
                    pts.append((v[0] + pw[0], v[1] + pw[1], v[2] + pw[2] + TORSO_H))
        if name == "Head":
            v = _mv(M, cen)
            head = (v[0] + pw[0], v[1] + pw[1], v[2] + pw[2] + TORSO_H)
    return pts, head


def part_boxes(w, parts=PARTS):
    """Oriented boxes of the posed body for a world() dict: [(part, centre, (ax, ay, az) unit axes, half)] in world
    space. Torso first. (Body parts only: hair and hats are not included.) parts: the actor's (Actor.parts)."""
    eul, (lx, ly, lz), yw = w["eul"], w["loc"], w["yaw"]
    c, s_ = math.cos(yw), math.sin(yw)

    def rz(v):
        return (v[0] * c - v[1] * s_, v[0] * s_ + v[1] * c, v[2])

    T = _euler(eul["Torso"])
    out = []
    cols = lambda M: tuple(rz((M[0][k], M[1][k], M[2][k])) for k in range(3))  # noqa: E731
    tc = rz((0.0, 0.0, TORSO_H))
    out.append(("Torso", (lx + tc[0], ly + tc[1], lz + tc[2]), cols(T), (1.0, 0.5, 1.0)))
    for name, (piv, half, cen) in parts.items():
        M = _mm(T, joint_matrix(name, eul[name]))
        pw = _mv(T, piv)
        v = _mv(M, cen)
        cc = rz((v[0] + pw[0], v[1] + pw[1], v[2] + pw[2] + TORSO_H))
        out.append((name, (lx + cc[0], ly + cc[1], lz + cc[2]), cols(M), half))
    return out


def point_in_box(p, box, pad=0.0):
    """Depth (> 0) of point p inside an oriented part box (part_boxes item) grown by pad, else <= 0."""
    _n, cen, axes, half = box
    d = (p[0] - cen[0], p[1] - cen[1], p[2] - cen[2])
    return min(half[k] + pad - abs(d[0] * axes[k][0] + d[1] * axes[k][1] + d[2] * axes[k][2]) for k in range(3))


def push_out_of_box(p, box, pad=0.0):
    """p moved to the nearest face of the (grown) box if it is inside, else p unchanged."""
    _n, cen, axes, half = box
    d = (p[0] - cen[0], p[1] - cen[1], p[2] - cen[2])
    loc = [d[0] * axes[k][0] + d[1] * axes[k][1] + d[2] * axes[k][2] for k in range(3)]
    pen = [half[k] + pad - abs(loc[k]) for k in range(3)]
    if min(pen) <= 0:
        return p
    k = pen.index(min(pen))
    push = pen[k] * (1.0 if loc[k] >= 0 else -1.0)
    return (p[0] + axes[k][0] * push, p[1] + axes[k][1] * push, p[2] + axes[k][2] * push)


def lowest_point(eul, parts=PARTS):
    """Lowest z of the posed body in root space (root at the feet, torso centre at z=3) for ground contact."""
    T = _euler(eul["Torso"])
    low = 1e9
    # torso box 2 x 1 x 2
    for sx in (-1, 1):
        for sy in (-0.5, 0.5):
            for sz in (-1, 1):
                z = _mv(T, (sx, sy, sz))[2] + TORSO_H
                low = min(low, z)
    for name, (piv, half, cen) in parts.items():
        M = _mm(T, joint_matrix(name, eul[name]))
        pw = _mv(T, piv)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    v = (cen[0] + sx * half[0], cen[1] + sy * half[1], cen[2] + sz * half[2])
                    z = _mv(M, v)[2] + pw[2] + TORSO_H
                    low = min(low, z)
    return low


# ------------------------------------------------------------------ camera

class Camera:
    """Orbit camera around a target point. Channels: tx ty tz (target), dist, az (deg; 0 = camera on the +y side
    looking toward -y), el (deg up), roll (deg), fov (vertical deg), sx sy (framing shift, fraction of frame).
    `follow(actor, ...)` adds the actor's root position to the target (with its own optional spring lag)."""

    NAMES = ("tx", "ty", "tz", "dist", "az", "el", "roll", "fov", "sx", "sy")

    def __init__(self, **init):
        base = dict(tx=0, ty=0, tz=3, dist=14, az=0, el=8, roll=0, fov=50, sx=0, sy=0)
        base.update(init)
        self.ch = {n: Channel(base[n]) for n in self.NAMES}
        self.layers = []
        self.follows = []   # (actor, weight_channel, offset, lag seconds)

    def key(self, t, ease="smooth", **vals):
        for n, v in vals.items():
            self.ch[n].key(t, v, ease)

    def move(self, t, dur, ease="cam", **vals):
        for n in vals:
            self.ch[n].key(t, self.ch[n].sample(t), "smooth")
        for n, v in vals.items():
            self.ch[n].key(t + dur, v, ease)
        return t + dur

    def follow(self, actor, lag=0.0, weight=1.0, start=0.0, end=1e9, axes="xy"):
        self.follows.append(dict(actor=actor, lag=lag, weight=weight, start=start, end=end, axes=axes))

    def layer(self, fn):
        self.layers.append(fn)
        return fn

    def sample(self, t):
        v = {n: self.ch[n].sample(t) for n in self.NAMES}
        for f in self.follows:
            if f["start"] <= t <= f["end"]:
                a, tt = f["actor"], t - f["lag"]
                if "x" in f["axes"]:
                    v["tx"] += f["weight"] * a.value("root.x", tt)
                if "y" in f["axes"]:
                    v["ty"] += f["weight"] * a.value("root.y", tt)
                if "z" in f["axes"]:
                    v["tz"] += f["weight"] * a.value("root.z", tt)
        for fn in self.layers:
            for n, d in (fn(t) or {}).items():
                v[n] += d
        az, el = math.radians(v["az"]), math.radians(max(-85.0, min(85.0, v["el"])))  # no flip over the pole
        pos = (v["tx"] - v["dist"] * math.sin(az) * math.cos(el),
               v["ty"] + v["dist"] * math.cos(az) * math.cos(el),
               v["tz"] + v["dist"] * math.sin(el))
        floor = getattr(self, "floor", CAM_FLOOR)   # a plan's "cam_floor" lowers it (no floor: the sky)
        if pos[2] < floor:       # never below the floor (kicks/drops on ground-level shots)
            pos = (pos[0], pos[1], floor)
        return dict(pos=pos, target=(v["tx"], v["ty"], v["tz"]), roll=v["roll"], fov=v["fov"], sx=v["sx"],
                    sy=v["sy"])


def drift(t0, t1=1e9, **rates):
    """Constant-rate camera drift layer (STYLE 4: the camera never stops). rates per second, e.g.
    dist=-0.6 (push in 0.6 stud/s), az=3 (orbit 3 deg/s), roll=4, tz=0.1."""
    def fn(t):
        if t < t0:
            return {}
        u = min(t, t1) - t0
        return {k: v * u for k, v in rates.items()}
    return fn


def shake(t0, dur=0.3, amp=0.25, freq=22.0, roll=1.5):
    """DEPRECATED (does not match the reference): use camera/shots.py shake (random per 1-2 fr, no roll)."""
    def fn(t):
        u = t - t0
        if u < 0 or u > dur:
            return {}
        k = (1 - u / dur) ** 2
        return dict(tx=amp * k * math.sin(u * freq * 6.28 + 1.3), tz=amp * k * math.sin(u * freq * 5.1 + 0.4),
                    roll=roll * k * math.sin(u * freq * 4.3))
    return fn


# ------------------------------------------------------------------ scene + bake

FRAME_ASPECT = 9 / 16.0          # width / height of the vertical video


def screen_point(cam, pt, aspect=FRAME_ASPECT):
    """Where world point pt lands in the frame for a Camera.sample() dict, as (u, v) in 0..1 from the top left (may
    be outside 0..1), or None behind the lens. Same camera as render/blender_render.py: looks at target with world
    up, then rolled by "roll" deg about the view axis; "fov" is the vertical angle (sensor fit VERTICAL) and the
    lens shift sx / sy is in frame heights."""
    p, tg = cam["pos"], cam["target"]
    f = [tg[i] - p[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in f)) or 1.0
    f = [v / n for v in f]
    r = [f[1], -f[0], 0.0]                                   # fwd x world up
    n = math.sqrt(r[0] ** 2 + r[1] ** 2)
    if n < 1e-6:                                            # looking straight up or down
        r = [1.0, 0.0, 0.0]
    else:
        r = [r[0] / n, r[1] / n, 0.0]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]   # right x fwd
    rl = math.radians(cam.get("roll", 0.0) or 0.0)
    r, u = ([math.cos(rl) * r[i] + math.sin(rl) * u[i] for i in range(3)],
            [-math.sin(rl) * r[i] + math.cos(rl) * u[i] for i in range(3)])
    rel = [pt[i] - p[i] for i in range(3)]
    d = sum(rel[i] * f[i] for i in range(3))
    if d <= 0.1:
        return None
    th = math.tan(math.radians(cam["fov"]) / 2)
    x = sum(rel[i] * r[i] for i in range(3)) / (d * th)      # -1..1 of the half height
    y = sum(rel[i] * u[i] for i in range(3)) / (d * th)
    x -= 2 * (cam.get("sx", 0.0) or 0.0)
    y -= 2 * (cam.get("sy", 0.0) or 0.0)
    return 0.5 + x / (2 * aspect), 0.5 - y / 2


MODE_CODES = {"orb": {"off": 0, "glow": 1, "black": 2},
              "fire": {"off": 0, "orange": 1, "blue": 2, "body": 3, "body_blue": 4}}


def _mode_state(keys, t, codes):
    """[(t0, mode, level, dur)] -> [mode code, level (eased toward each key over dur), seconds since the mode changed]
    for the promise-light and fire kits (from noahchowdhury963-hue's fork)."""
    mode, kv, since = "off", 0.0, 99.0
    for (t0, md, kk, dur) in sorted(keys, key=lambda q: q[0]):
        if t < t0:
            break
        kprev = kv if md == mode or mode != "off" else kk
        if md != mode:
            since = t - t0
        mode = md
        u = 1.0 if dur <= 0 else min(1.0, (t - t0) / dur)
        kv = kprev + (kk - kprev) * u * u * (3 - 2 * u)
    return [codes.get(mode, 0), round(kv, 4), round(min(since, 99.0), 3)]


def _key_interp(keys, t, start=0.0):
    """[(t0, value, dur)] -> value at t: linear ramps of dur seconds (dur 0 = a jump), from `start` before any key."""
    g = start
    for (t0, val, dur) in sorted(keys, key=lambda k: k[0]):
        if t >= t0 + dur:
            g = val
        elif t > t0:
            g = g + (val - g) * (t - t0) / max(1e-6, dur)
            break
        else:
            break
    return g


class Scene:
    def __init__(self, name="scene", duration=4.0, set_name="baseplate"):
        self.name = name
        self.duration = duration
        self.set = set_name
        self.world_grey = None   # [(t, 0..1, dur)]: set, props, extras and sky drained of colour (plan "world_grey")
        self.aura = None         # {actor: {"color", "t0", "t1", "fade"}}: energy auras (plan "aura", render/aura.py)
        self.look = None     # optional look preset override for the renderer ("day" | "night" | "interior")
        self.flames = None   # head flames: everyone's default size (plan "flames"; None = no flames)
        self.face_set = None  # plan "face_set": expressions from assets/generated/faces_<set>/ (else the shared ones)
        self.face_rest = {}   # plan "face_rest": actor or avatar name -> face shown when no expression is keyed
        self.actors = []
        self.cam = Camera()
        self.cuts = []       # (t, Camera) camera switches: from t on use that camera
        self.captions = []   # (t0, t1, text, style)
        self.effects = []    # dict(t, kind, pos, ...)
        self.props = []      # dict(kind, pos, size, color, ...)
        self.screen_signs = []   # plan "signs" with "screen": drawn on the finished frames by tools/post.py, so the set
                                 # can never hide or crop them: dict(text, show, vis, color, size, at, over=actor name)
        self.ropes = []      # objects with .polylines(t) -> [[(x, y, z), ...], ...], .color, .radius, .owner,
                             # .handles (moves/chain.py Tether): drawn as tubes by blender_render, checked in collisions

    def actor(self, *a, **kw):
        act = Actor(*a, **kw)
        self.actors.append(act)
        return act

    def camera_at(self, t):
        cam = self.cam
        for tt, c in self.cuts:
            if tt <= t + 1e-9:
                cam = c
        return cam

    def cut(self, t, **init):
        c = Camera(**init)
        self.cuts.append((t, c))
        self.cuts.sort(key=lambda x: x[0])
        return c

    def caption(self, t0, t1, text, style="title"):
        self.captions.append((t0, t1, text, style))

    def effect(self, t, kind, **kw):
        kw.update(t=t, kind=kind)
        self.effects.append(kw)

    def prepare(self):
        for a in self.actors:
            a.prepare(self.duration + 0.5)

    def bake(self, fps=30):
        self.prepare()
        n = int(round(self.duration * fps))
        frames = []
        fx_heads = getattr(self, "fx_heads", False) or any(e.get("kind") in ("snow", "rain") for e in self.effects)
        for i in range(n):
            t = i / fps
            cam_now = self.camera_at(t)
            fr = dict(t=round(t, 5), actors={}, cam=cam_now.sample(t),
                      cut=sum(1 for tt, _c in self.cuts if tt <= t + 1e-9))
            tracked = (getattr(cam_now, "info", None) or {}).get("tracked")
            if tracked:                              # a tracking shot's creature: the renderer never hides it
                fr["tracked"] = tracked
            for a in self.actors:
                w = a.world(t)
                x, y, z = w["loc"]
                eul = w["eul"]
                fr["actors"][a.name] = dict(
                    loc=(x, y, z), yaw=w["yaw"],
                    joints={k: [round(x, 5) for x in v] for k, v in eul.items()},
                    face=a.face_at(t), vis=a.visible_at(t) or any(   # become "creep": the old look is drawn
                        c0 <= t < c1 for c0, c1 in getattr(a, "creep_show", ())))   # while the new one climbs
                if getattr(a, "extra_arms", None):                    # a second pair of arms (core/extra_arms.py)
                    fr["actors"][a.name]["extra_arms"] = a.extra_arms.sample(t)
                if getattr(a, "flame_keys", None):                    # head flame size (plan_story flame / flicker)
                    g = 0.0
                    for (t0, val, dur) in sorted(a.flame_keys, key=lambda k: k[0]):
                        if t >= t0 + dur:
                            g = val
                        elif t > t0:
                            u = (t - t0) / dur
                            g = g + (val - g) * (1 - (1 - u) ** 2)
                            break
                        else:
                            break
                    fr["actors"][a.name]["flame"] = round(g, 4)
                if getattr(a, "hat_keys", None):                      # 0 = hats off (hidden), 1 = on
                    h = 1
                    for (t0, val) in sorted(a.hat_keys):
                        if t >= t0:
                            h = val
                    fr["actors"][a.name]["hat"] = h
                if getattr(a, "girth_keys", None):                    # belly size 0..1 (plan_story sink/girth)
                    g = 0.0
                    for (t0, val, dur) in sorted(a.girth_keys):
                        if t >= t0 + dur:
                            g = val
                        elif t > t0:
                            g = g + (val - g) * (t - t0) / dur
                            break
                        else:
                            break
                    fr["actors"][a.name]["girth"] = round(g, 4)
                if getattr(a, "bug_keys", None):                      # cooties stage 0..3 (plan_story bug/cure)
                    g = 0.0
                    for (t0, val, dur) in sorted(a.bug_keys):
                        if t >= t0 + dur:
                            g = val
                        elif t > t0:
                            g = g + (val - g) * (t - t0) / dur
                            break
                        else:
                            break
                    fr["actors"][a.name]["bug"] = round(g, 4)
                if getattr(a, "stone_keys", None):                    # stone 0..1 (plan_story stone / crack)
                    g = 0.0
                    for (t0, val, dur) in sorted(a.stone_keys):
                        if t >= t0 + dur:
                            g = val
                        elif t > t0:
                            g = g + (val - g) * (t - t0) / dur
                            break
                        else:
                            break
                    fr["actors"][a.name]["stone"] = round(g, 4)
                    if getattr(a, "stone_ice", False):                # ice, not stone (plan_story stone "ice")
                        fr["actors"][a.name]["ice"] = 1
                if getattr(a, "fade_keys", None):                     # see-through 0..1 (plan_story fade/unfade)
                    fr["actors"][a.name]["fade"] = round(_key_interp(a.fade_keys, t), 4)
                if getattr(a, "grey_keys", None):                     # colour drained 0..1 (plan_story grey/color)
                    fr["actors"][a.name]["grey"] = round(_key_interp(a.grey_keys, t), 4)
                for key, keys in (getattr(a, "body_keys", None) or {}).items():   # body kit: buff / pants / abs /
                    g = 0.0                                                         # balloons (plan_story body_to)
                    for (t0, val, dur) in sorted(keys, key=lambda kk: kk[0]):   # by time only: a key at t0 0 can
                        if t >= t0 + dur:                                       # set a value below the start
                            g = val
                        elif t > t0:
                            u = (t - t0) / dur
                            e = 1 - (1 - u) ** 3 + 0.18 * math.sin(math.pi * u)      # springy overshoot
                            g = g + (val - g) * e
                            break
                        else:
                            break
                    fr["actors"][a.name][key] = round(g, 4)
                if getattr(a, "size_keys", None):                     # whole-body size (plan_story size)
                    fr["actors"][a.name]["scale"] = round(a.size_at(t), 4)
                for key, kind in (("orb_keys", "orb"), ("fire_keys", "fire")):   # promise light / fire kit
                    if getattr(a, key, None):                         # (plan_story orb / fire)
                        fr["actors"][a.name][kind] = _mode_state(getattr(a, key), t, MODE_CODES[kind])
                for key, keys in (getattr(a, "hair_keys", None) or {}).items():   # hair kit: hairs / hair_bald
                    fr["actors"][a.name][key] = round(_key_interp(keys, t), 4)     # (plan_story hair / shave)
                if getattr(a, "sink_depth_at", None):                 # sunk into the floor (plan_story sink)
                    fr["actors"][a.name]["sink"] = round(max(0.0, a.sink_depth_at(t)), 4)
            if fx_heads:                                              # head centres for render/fxlib.py (snow/rain
                fr["heads"] = {a.name: [round(v, 3) for v in a.bounds(t)["head"]] for a in self.actors   # keeps
                               if a.visible_at(t) and not getattr(a, "extra", False)}                    # faces clear)
            if self.world_grey:
                fr["world_grey"] = round(_key_interp(self.world_grey, t), 4)
            frames.append(fr)
        _hide_blocking_extras(self, frames)
        extra = {"look": self.look} if self.look else {}
        if self.flames is not None:
            extra["flames"] = self.flames
        if self.world_grey:                          # extras go grey with the world; the cast keep their colour
            extra["extras"] = [a.name for a in self.actors if getattr(a, "extra", False)]
        if self.screen_signs:
            extra["screen_signs"] = self._screen_signs(frames, fps)
        if self.ropes:                               # per-frame rope polylines (moves/chain.py Tether)
            extra["ropes"] = [dict(color=r.color, radius=r.radius, handles=r.handles, slots=r.slots,
                                   frames=[[[[round(v, 3) for v in q] for q in pl] for pl in r.polylines(i / fps)]
                                           for i in range(n)]) for r in self.ropes]
        if not getattr(self, "pits", True):          # nobody sinks in this video: no floor pits (carried riders)
            extra["pits"] = False
        extra["sink_baked"] = True                   # pits follow each actor's "sink", not how low the body is
        scales = {a.name: a.scale for a in self.actors if abs(getattr(a, "scale", 1.0) - 1.0) > 1e-6}
        if scales:                                   # plan.json "scales" (e.g. Bea 0.8), applied at the feet
            extra["scales"] = scales
        if self.aura:                                # plan "aura": glowing energy fields (render/aura.py)
            extra["aura"] = self.aura
        for k in ("sun_az", "dof"):                  # beat "sun_az" / "dof" (plan_story; render/blender_render.py)
            if getattr(self, k, None) is not None:
                extra[k] = float(getattr(self, k))
        if getattr(self, "mirror", None):            # "mirror": "dark" (render/sets_school.py mirror())
            extra["mirror"] = self.mirror
        if getattr(self, "lightshow", None):         # beat "lightshow": flicker / off / alarm (render/lightshow.py)
            extra["lightshow"] = self.lightshow
        if getattr(self, "lights", None):            # beat "lights": plain extra lamps (render/blender_render.py)
            extra["lights"] = self.lights
        if getattr(self, "stable_background", False):   # plan "stable_background" (RollyPanda's fork)
            extra["stable_background"] = True
        if self.face_set:                            # plan "face_set": assets/generated/faces_<set>/ first
            extra["face_set"] = self.face_set
        if getattr(self, "become_creep", None):      # verb become "how": "creep" (plan_story._become_twins)
            extra["become_creep"] = self.become_creep
        rest = {a.name: self.face_rest.get(a.name) or self.face_rest.get(a.avatar) for a in self.actors}
        rest = {k: v for k, v in rest.items() if v}
        if rest:                                     # plan "face_rest": the face when no expression is keyed
            extra["rest_faces"] = rest
        hair = {a.name: a.hair_info for a in self.actors if getattr(a, "hair_info", None)}
        if hair:                                     # hair kit colours (plan_story hair_init)
            extra["hair"] = hair
        return dict(name=self.name, fps=fps, set=self.set, frames=frames, **extra, joint_order=JOINT_ORDER,
                    actors={a.name: a.avatar for a in self.actors},
                    captions=self.captions, effects=self.effects, props=self.props, events=self.events(),
                    held={a.name: a.held for a in self.actors if getattr(a, "held", None)},
                    extra_arms_items={a.name: a.extra_arms_items for a in self.actors
                                      if getattr(a, "extra_arms_items", None)},
                    worn={a.name: a.worn for a in self.actors if getattr(a, "worn", None)},
                    bald={a.name: a.bare_head for a in self.actors if getattr(a, "bare_head", None)},
                    **({"outfit": self.outfit} if getattr(self, "outfit", None) else {}),
                    **({"erased": {a.name: a.erased for a in self.actors if getattr(a, "erased", None)}}
                       if any(getattr(a, "erased", None) for a in self.actors) else {}))

    def _screen_signs(self, frames, fps):
        """Screen signs for tools/post.py. One "over" a person gets "track": [[t, u, v] | [t, None, None]] per frame
        while it is up: the point just above their head on screen (u, v in 0..1 from the top left)."""
        by_name = {a.name: a for a in self.actors}
        out = []
        for sg in self.screen_signs:
            e = {k: sg[k] for k in ("text", "show", "vis", "color", "size", "at") if k in sg}
            a = by_name.get(sg.get("over"))
            if a is not None:
                t_end = self.duration
                for tv, on in sorted(sg.get("vis") or []):
                    if not on and tv > sg.get("show", 0.0):
                        t_end = min(t_end, tv)
                track = []
                for fr in frames:
                    t = fr["t"]
                    if t < sg.get("show", 0.0) - 1e-6 or t > t_end + 1e-6:
                        continue
                    uv = None
                    if a.visible_at(t):
                        body = a
                    else:                            # turned into another look (become): the stand-in's head
                        body = next((q for q in self.actors if getattr(q, "become_of", None) == a.name
                                     and q.visible_at(t)), None)
                    if body is not None:
                        b = body.bounds(t, hair=0.0)
                        hx, hy, _hz = b["head"]
                        top = b["top"]
                        sc = getattr(body, "scale", 1.0) or 1.0
                        if not b.get("scaled") and abs(sc - 1.0) > 1e-6:      # plan "scales": drawn from the feet
                            o = body.world(t)["loc"]
                            hx, hy, top = o[0] + (hx - o[0]) * sc, o[1] + (hy - o[1]) * sc, o[2] + (top - o[2]) * sc
                        uv = screen_point(fr["cam"], (hx, hy, top + 0.35 + sg.get("lift", 0.0)))
                    track.append([round(t, 4)] + ([round(uv[0], 4), round(uv[1], 4)] if uv else [None, None]))
                e["track"] = track
            out.append(e)
        return out

    def collisions(self, fps=12, shrink=0.35, min_overlap=0.25, skip_extras=True):
        """Body-overlap check: pairs of visible actors whose posed boxes (shrunk by `shrink` studs) overlap by more
        than `min_overlap` studs on every axis. Returns [(t, a, b, overlap)], one entry per pair (worst moment).
        Run it on every segment before rendering; fix by moving marks or timing."""
        self.prepare()
        acts = [a for a in self.actors if not (skip_extras and getattr(a, "extra", False))]
        worst = {}
        n = int(round(self.duration * fps))
        for i in range(n):
            t = i / fps
            boxes = []
            for a in acts:
                if not a.visible_at(t):
                    continue
                bb = a.bounds(t, hair=0.0)
                boxes.append((a.name, [v + shrink for v in bb["min"]], [v - shrink for v in bb["max"]]))
            for j in range(len(boxes)):
                for k in range(j + 1, len(boxes)):
                    na, la, ha = boxes[j]
                    nb, lb, hb = boxes[k]
                    ov = min(min(ha[q], hb[q]) - max(la[q], lb[q]) for q in range(3))
                    if any(c0 <= t <= c1 and {na, nb} == set(pair)       # intended contact (hug, carry, high five)
                           for (pair, c0, c1) in getattr(self, "contacts", [])):
                        continue
                    if ov > min_overlap and ov > worst.get((na, nb), (0, 0))[1]:
                        worst[(na, nb)] = (t, ov)
            for r in self.ropes:                     # a rope (tether) must never pass through a body
                pls = r.polylines(t)
                if not pls:
                    continue
                for a in acts:
                    if not a.visible_at(t):
                        continue
                    bxs = part_boxes(a.world(t), a.parts)
                    for pl in pls:
                        own = a.name == r.owner
                        for j in range(len(pl)):
                            pts = [pl[j]] + ([tuple((pl[j][q] + pl[j + 1][q]) / 2 for q in range(3))]
                                             if j + 1 < len(pl) else [])
                            for q in pts:
                                for bx in bxs:
                                    if own and bx[0] in getattr(r, "own_parts", ("Torso",)):   # tied at the
                                        continue                     # waist (or held in a fist): it touches there
                                    dep = point_in_box(q, bx, -0.08)
                                    if dep > min_overlap * 0.4 and dep > worst.get(("rope", a.name), (0, 0))[1]:
                                        worst[("rope", a.name)] = (t, dep)
        return [(round(t, 2), a, b, round(ov, 2)) for (a, b), (t, ov) in sorted(worst.items(), key=lambda x: x[1][0])]

    def events(self, name=None):
        """All recorded actor events (sorted by time), optionally filtered by name."""
        ev = [e for a in self.actors for e in a.events if name is None or e["name"] == name]
        return sorted(ev, key=lambda e: e["t"])

    def channels(self, actor, fps=30, names=None):
        """Per-frame channel values (for curve plots / critique)."""
        n = int(round(self.duration * fps))
        if not actor._sim:
            self.prepare()
        names = names or ALL
        return {c: [actor.sample(i / fps)[c] for i in range(n)] for c in names}


def _hide_blocking_extras(scene, frames, near=5.5, far=10.0):
    """Background extras (actor.extra, moves/crowd.py) are hidden on frames where they are within `near` studs of
    the lens, or inside the camera's view, nearer than 75 % of the subject and within `far` studs (a big blurry
    body in front of the hero). They stay visible everywhere else, so crowds still fill the background."""
    extras = [a.name for a in scene.actors if getattr(a, "extra", False)]
    if not extras:
        return
    blocked = set()                                  # (cut, name): blocks somewhere in that shot
    for fr in frames:
        cam = fr["cam"]
        c, tg = cam["pos"], cam.get("target")
        if tg is None:
            continue
        d = [tg[i] - c[i] for i in range(3)]
        dt = max(1e-6, sum(v * v for v in d) ** 0.5)
        half_v = math.radians(cam.get("fov", 50.0)) / 2
        half_h = math.atan(math.tan(half_v) * 9.0 / 16.0)
        cone = math.cos(max(half_v, half_h) + math.radians(6))
        for name in extras:
            st = fr["actors"][name]
            if not st["vis"]:
                continue
            x, y, z = st["loc"]
            p = (x - c[0], y - c[1], z + 1.5 - c[2])
            dp = max(1e-6, sum(v * v for v in p) ** 0.5)
            cosang = sum(p[i] * d[i] for i in range(3)) / (dp * dt)
            if dp < near or (cosang > cone and dp < min(far, 0.75 * dt)):
                blocked.add((fr.get("cut", 0), name))
    for fr in frames:                                # hide for the WHOLE shot: changes only happen on cuts
        for name in extras:
            if (fr.get("cut", 0), name) in blocked:
                fr["actors"][name]["vis"] = False


def save(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f)
