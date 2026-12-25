"""Winter pieces shared by the frozen lake sets: snow, ice, shoreline, cottages with smoking chimneys, snowy pines,
mountains and falling snow. Used by render/setlib/frozen_lake.py, lake_shore.py, snow_village.py and cabin.py.
From samjennings975-oss's fork (2026-12-22).
"""
import math
import random

import bpy

import sets_school as K
from sets import Batch, box, emit_mat, mat, _link, _noise_mat


def mats(lk):
    night = bool(lk.get("night"))
    m = dict(snow=_noise_mat("wk_snow", "#e6effb", "#ffffff", scale=9.0, rough=0.7, bump=0.25, detail=5),
             cap=mat("wk_cap", "#fbfdff", 0.65), trodden=_noise_mat("wk_trod", "#c3d0e4", "#dbe5f3", scale=40.0, rough=0.8, bump=0.3),
             ice=_noise_mat("wk_ice", "#7fc3e6", "#b9e3f5", scale=5.0, rough=0.09, bump=0.03, detail=5),
             frost=mat("wk_frost", "#e4f5fd", 0.5), deep=mat("wk_deep", "#5fa9d3", 0.2),
             pine=mat("wk_pine", "#2c6a55", 0.85), pine2=mat("wk_pine2", "#3b7f5f", 0.85), trunk=mat("wk_trunk", "#6b4630", 0.9),
             wood=mat("wk_wood", "#8a5a38", 0.8), dark=mat("wk_dark", "#5b3a26", 0.85), stone=mat("wk_stone", "#8e94a3", 0.9),
             stone2=mat("wk_stone2", "#737a8b", 0.9), glow=emit_mat("wk_glow", "#ffc65c", 3.2 if not night else 5.0),
             trim=mat("wk_trim", "#f5efe4", 0.7), smoke=mat("wk_smoke", "#f1f3f8", 1.0, emit=0.12))
    m["walls"] = [mat("wk_wall%d" % i, c, 0.8) for i, c in enumerate(("#c8553d", "#e0a458", "#4f7cac", "#7a9e7e", "#d9c5a0", "#a8577e"))]
    return m


def _mesh(name, vs, fs, material, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.materials.append(material)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.update()
    return _link(bpy.data.objects.new(name, me))


def shoreline(cx, cy, rx, ry, seed=3, n=240, p=3.0):
    """Points round a lake: a rounded rectangle with a wandering edge."""
    r = random.Random(seed)
    w = [(r.uniform(0, 6.28), k, 1.0 / k) for k in (5, 9, 14, 23)]
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        q = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
        d = 3.0 * sum(math.sin(k * a + o) * g for o, k, g in w)
        pts.append((cx + (rx + d) * c * q, cy + (ry + d) * s * q))
    return pts


def lake(m, rng, shore, centre, flat=26.0):
    """The ice (z = 0), the snow all round it (z = 0.05, rising into gentle hills far away) and the frosty edge."""
    cx, cy = centre
    xs, ys = [p[0] for p in shore], [p[1] for p in shore]
    _mesh("wk_ice", [(min(xs) - 9, min(ys) - 9, 0), (max(xs) + 9, min(ys) - 9, 0), (max(xs) + 9, max(ys) + 9, 0), (min(xs) - 9, max(ys) + 9, 0)],
          [(0, 1, 2, 3)], m["ice"])
    n, vs, fs = len(shore), [], []
    rings = [(0.0, 0.05), (2.5, 0.06), (flat, 0.06), (70.0, 1.5), (150.0, 7.0), (420.0, 15.0), (1200.0, 15.0)]
    for d, z in rings:
        for i, (x, y) in enumerate(shore):
            L = math.hypot(x - cx, y - cy)
            hill = z * (1 + 0.5 * math.sin(i * 0.21) + 0.35 * math.sin(i * 0.53 + 1)) if z > 1 else z
            vs.append((x + (x - cx) / L * d, y + (y - cy) / L * d, hill))
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            fs.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j))
    _mesh("wk_snow", vs, fs, m["snow"], smooth=True)
    fv, ff = [], []                                                     # frost: the pale band where ice meets snow
    for i, (x, y) in enumerate(shore):
        L = math.hypot(x - cx, y - cy)
        w = rng.uniform(0.8, 2.0)
        fv += [(x + (x - cx) / L * 0.5, y + (y - cy) / L * 0.5, 0.02), (x - (x - cx) / L * w, y - (y - cy) / L * w, 0.02)]
    for i in range(n):
        j = (i + 1) % n
        ff.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    _mesh("wk_frost", fv, ff, m["frost"])


def scratches(m, rng, spots, n=70, reach=40.0):
    """Hairline cracks and old scratches in the ice."""
    B = Batch("wk_scratch")
    for cx, cy in spots:
        for _ in range(n):
            x, y, a = cx + rng.gauss(0, reach / 2), cy + rng.gauss(0, reach / 2), rng.uniform(0, 180)
            for _s in range(rng.choice((1, 1, 2, 4))):
                L = rng.uniform(0.8, 3.4)
                x += math.cos(math.radians(a)) * L / 2
                y += math.sin(math.radians(a)) * L / 2
                B.box((x, y, 0.006), (L, rng.uniform(0.03, 0.09), 0.012), m["frost"], a)
                x += math.cos(math.radians(a)) * L / 2
                y += math.sin(math.radians(a)) * L / 2
                a += rng.uniform(-35, 35)
    B.build(shadows=False)


def pine(B, m, x, y, s, rng):
    leaf, rot = rng.choice((m["pine"], m["pine2"])), rng.uniform(0, 1)
    B.cone((x, y, 0), 0.45 * s, 0.38 * s, 2.0 * s, m["trunk"], 6, rot)
    for i, (r, z0, h) in enumerate(((2.9, 1.5, 4.2), (2.3, 3.7, 3.8), (1.6, 5.8, 3.6))):
        B.cone((x, y, z0 * s), r * s, 0.0, h * s, leaf, 7, rot + i * 0.4)
        B.cone((x, y, (z0 + h * 0.3) * s), r * 0.76 * s, 0.0, h * 0.76 * s, m["cap"], 7, rot + i * 0.4)


def mountains(m, rng, y=-330.0, x0=-420, x1=420, h=(70, 130)):
    B = Batch("wk_mount")
    rock, far = mat("wk_rock", "#8fa3c4", 0.95), mat("wk_rock2", "#a9b9d6", 0.95)
    x = x0
    while x < x1:
        H, r = rng.uniform(*h), rng.uniform(60, 95)
        yy = y - rng.uniform(0, 90)
        rot, sides = rng.uniform(0, 1), rng.choice((5, 6, 7))
        B.cone((x, yy, 0), r, 0, H, rng.choice((rock, far)), sides, rot)
        B.cone((x, yy, H * 0.52), r * 0.5, 0, H * 0.5, m["cap"], sides, rot)
        x += rng.uniform(45, 80)
    B.build(shadows=False)


def _slab(name, loc, size, material, roll, yaw):
    o = box(name, loc, size, material, bevel=0)
    o.rotation_euler = (0, math.radians(roll), math.radians(yaw))
    return o


def cottage(m, rng, x, y, yaw=0.0, s=1.0, smoke=True, wall=None):
    """A snowy cottage, about 13 wide and 14 tall at s = 1, its front door facing +y at yaw 0."""
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def P(lx, ly, lz):
        return (x + (lx * c - ly * sn) * s, y + (lx * sn + ly * c) * s, lz * s)

    def bx(B, loc, size, material):
        B.box(P(*loc), tuple(v * s for v in size), material, yaw)
    B = Batch("wk_cottage")
    w = wall or rng.choice(m["walls"])
    bx(B, (0, 0, 0.5), (12.6, 10.6, 1.0), m["stone"])
    bx(B, (0, 0, 4.0), (12, 10, 7), w)
    for px in (-6, 6):
        for py in (-5, 5):
            bx(B, (px, py, 3.8), (0.6, 0.6, 7.6), m["dark"])
    bx(B, (0, 5.05, 7.3), (12.2, 0.4, 0.5), m["dark"])
    bx(B, (0, 5.1, 2.5), (2.6, 0.3, 5.0), m["dark"])
    bx(B, (0, 5.25, 2.4), (2.1, 0.2, 4.5), m["wood"])
    bx(B, (0.7, 5.4, 2.4), (0.25, 0.2, 0.25), m["glow"])
    bx(B, (0, 5.8, 0.35), (3.4, 1.6, 0.7), m["cap"])
    for wx in (-3.9, 3.9):
        bx(B, (wx, 5.1, 4.2), (2.8, 0.3, 2.9), m["trim"])
        bx(B, (wx, 5.2, 4.2), (2.3, 0.25, 2.4), m["glow"])
        bx(B, (wx, 5.3, 4.2), (0.18, 0.25, 2.4), m["trim"])
        bx(B, (wx, 5.3, 4.2), (2.3, 0.25, 0.18), m["trim"])
        bx(B, (wx, 5.4, 2.75), (3.0, 0.7, 0.35), m["cap"])
    for wy in (-2.2, 2.2):
        for side in (-1, 1):
            bx(B, (side * 6.05, wy, 4.2), (0.3, 2.2, 2.4), m["glow"])
    for k in range(6):                                                     # gable, stepping up under the roof
        bx(B, (0, 0, 7.6 + k * 0.72), (11.4 - k * 1.95, 9.8, 0.74), w)
    bx(B, (0, 4.98, 9.0), (1.8, 0.3, 1.8), m["glow"])
    bx(B, (3.4, -1.5, 11.0), (1.7, 1.7, 6.0), m["stone2"])
    bx(B, (3.4, -1.5, 14.1), (2.1, 2.1, 0.4), m["stone"])
    B.build()
    for side in (-1, 1):
        _slab("wk_roof", P(side * 3.55, 0, 9.35), (8.6 * s, 12.0 * s, 0.5 * s), m["dark"], side * 38, yaw)
        _slab("wk_roofsnow", P(side * 3.7, 0, 9.85), (8.7 * s, 12.4 * s, 0.75 * s), m["cap"], side * 38, yaw)
    if smoke:
        puffs(m, rng, P(3.4, -1.5, 14.4), s)


def puffs(m, rng, base, s=1.0, n=13, height=13.0, secs=8.0, fps=None, total=12.0):
    """Chimney smoke: soft balls that rise, grow and drift, for as long as any shot lasts."""
    fps = fps or bpy.context.scene.render.fps or 24      # keyed in the video's own frame rate (plan "fps")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=1.0)
    src = bpy.context.active_object
    me = src.data
    bpy.data.objects.remove(src)
    me.materials.append(m["smoke"])
    for p in me.polygons:
        p.use_smooth = True
    off = rng.random()
    for k in range(n):
        o = _link(bpy.data.objects.new("wk_puff", me))
        o.visible_shadow = False
        side, step = rng.uniform(-0.5, 0.5), 6
        for f in range(0, int(total * fps) + 1, step):
            u = ((k + off) / n + f / fps / secs) % 1.0
            o.location = (base[0] + (3.2 * u * u + side * u) * s * 1.4, base[1] + side * s, base[2] + height * u * s)
            r = (0.7 + 2.0 * u ** 0.8) * s * min(1.0, u / 0.06) * min(1.0, (1 - u) / 0.25)
            o.scale = (max(r, 0.001),) * 3
            o.keyframe_insert("location", frame=f + 1)
            o.keyframe_insert("scale", frame=f + 1)


def church(m, x, y, s=1.0):
    B = Batch("wk_church")
    B.box((x, y, 5 * s), (11 * s, 16 * s, 10 * s), m["trim"])
    B.box((x, y + 9 * s, 9 * s), (6 * s, 6 * s, 18 * s), m["trim"])
    B.cone((x, y + 9 * s, 18 * s), 4.6 * s, 0, 13 * s, m["cap"], 4, math.pi / 4)
    B.box((x, y + 12.1 * s, 3 * s), (2.6 * s, 0.3, 6 * s), m["dark"])
    B.box((x, y + 12.1 * s, 12.5 * s), (2.0 * s, 0.3, 3.6 * s), m["glow"])
    B.build()
    for side in (-1, 1):
        _slab("wk_churchroof", (x + side * 3.1 * s, y - 0.5 * s, 12.2 * s), (8.4 * s, 17 * s, 0.9 * s), m["cap"], side * 40, 0)


def village(m, rng, cx, cy, s=1.15):
    """The village on the far shore: two rows of cottages and a church, all facing +y."""
    church(m, cx - 2, cy - 30, 1.25)
    for i, (dx, dy, yw) in enumerate(((-34, -4, 14), (-17, 0, 6), (1, -3, 0), (19, 0, -7), (36, -5, -14), (-27, -24, 6), (-46, -20, 18),
                                      (17, -24, -4), (34, -28, -8), (50, -18, -18))):
        cottage(m, rng, cx + dx, cy + dy, yw, s * rng.uniform(0.92, 1.1), wall=m["walls"][i % 6])


def lamp_post(B, m, x, y):
    B.box((x, y, 3.2), (0.35, 0.35, 6.4), m["dark"])
    B.box((x, y, 6.8), (1.1, 1.1, 1.4), m["glow"])
    B.box((x, y, 7.7), (1.5, 1.5, 0.4), m["cap"])


def fence(B, m, x0, y0, x1, y1, step=3.2):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for k in range(n + 1):
        u = k / n
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        B.box((x, y, 1.1), (0.4, 0.4, 2.2), m["wood"], yaw)
        B.box((x, y, 2.3), (0.6, 0.6, 0.28), m["cap"], yaw)
    L = math.hypot(x1 - x0, y1 - y0)
    for z in (0.9, 1.7):
        B.box(((x0 + x1) / 2, (y0 + y1) / 2, z), (L, 0.18, 0.28), m["wood"], yaw)


def rock(B, m, x, y, r):
    B.cone((x, y, -0.1), r, r * 0.62, r * 0.9, m["stone"], 7, x)
    B.cone((x, y, r * 0.76), r * 0.72, r * 0.3, r * 0.32, m["cap"], 7, x)


def snowfall(rng, n=420, box_=(-34, -44, 34, 22), top=52.0, speed=2.6, secs=12.0, fps=None):
    """Slow falling flakes: two sheets that sink at different speeds."""
    fps = fps or bpy.context.scene.render.fps or 24
    fm = emit_mat("wk_flake", "#ffffff", 0.9)
    for sheet in range(2):
        vs, fs = [], []
        for _ in range(n // 2):
            x, y, z, r = rng.uniform(box_[0], box_[2]), rng.uniform(box_[1], box_[3]), rng.uniform(0.3, top), rng.uniform(0.03, 0.065)
            o = len(vs)
            vs += [(x - r, y, z), (x, y - r, z), (x + r, y, z), (x, y + r, z), (x, y, z - r), (x, y, z + r)]
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                fs += [(o + b, o + a, o + 4), (o + a, o + b, o + 5)]
        ob = _mesh("wk_flakes", vs, fs, fm)
        ob.visible_shadow = False
        for t in (0.0, secs):
            ob.location = (0.35 * t * (1 if sheet else -0.6), 0.1 * t, -speed * (1 + 0.35 * sheet) * t)
            ob.keyframe_insert("location", frame=int(t * fps) + 1)
