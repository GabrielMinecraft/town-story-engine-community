"""fogfloor: the forest floor under the treetop town's fog (saved set; metadata in fogfloor.json).

Nobody up in the trees has seen this place. Actors stand on dark mossy ground at z 0 around the origin. Giant
tree trunks rise up into a low grey fog ceiling (z ~ 16), with the bottoms of the decks and dangling vines
showing through it. Fog lies in lumps on the ground, glowing blue mushrooms light the gloom, and broken planks
from decks that fell long ago lie around. A little shack of old planks sits back-left (someone lives there).
The +y side (camera side) stays open.
"""
import math

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, plane

CEIL_Z = 16.0


def build(rng, lk):
    ground = _noise_mat("ff_ground", "#3d4a3a", "#2a3329", scale=6.0, rough=0.95, bump=0.5, detail=5)
    trunk = _noise_mat("ff_trunk", "#5a3a22", "#3e2716", scale=8.0, rough=0.9, bump=0.4)
    root = mat("ff_root", "#4a3019", 0.9)
    fogc = _noise_mat("ff_ceiling", "#b3bec1", "#8e9a9e", scale=4.0, rough=0.95, bump=0.4, detail=6)
    puff = mat("ff_puff", "#a9b4b7", 0.95)
    plank, plank2 = mat("ff_plank", "#7a5530", 0.85), mat("ff_plank2", "#5e4024", 0.85)
    vine, vleaf = mat("ff_vine", "#3d6b2a", 0.8), mat("ff_vleaf", "#57a83a", 0.7)
    moss = mat("ff_moss", "#4f6e3a", 0.9)
    cap = emit_mat("ff_mush", "#5fd4ff", 2.5)
    stem = mat("ff_stem", "#d9d3c4", 0.8)
    rock = mat("ff_rock", "#5b6062", 0.9)
    glow = emit_mat("ff_lamp", "#ffcf6e", 3.0)

    plane("ground", -600, -600, 600, 600, 0.0, ground)
    plane("fog_ceiling", -600, -600, 600, 600, CEIL_Z, fogc)

    B, Pk, M = Batch("ff_wood"), Batch("ff_planks"), Batch("ff_misc")
    F = Batch("ff_fog")
    G = Batch("ff_glow")

    def trunk_at(x, y, w):
        B.box((x, y, CEIL_Z / 2 + 2), (w, w, CEIL_Z + 4), trunk)
        for k in range(4):                               # roots splaying out
            a = k * math.pi / 2 + rng.uniform(-0.3, 0.3)
            B.box((x + math.cos(a) * w * 0.75, y + math.sin(a) * w * 0.75, 0.5),
                  (w * 0.9, w * 0.35, 1.0), root, yaw=math.degrees(a))

    # the big trunks near the stage (the trees the town lives in), and a forest of them fading into fog
    for (x, y, w) in ((10.0, -14.0, 5.5), (-26.0, -9.5, 4.5), (27.0, -9.5, 4.5)):
        trunk_at(x, y, w)
    for i in range(70):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(34, 160)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > 0 and abs(x) < 26 + 0.5 * y:
            continue
        trunk_at(x, y, rng.uniform(3.5, 5.5))
    for sx in (-1, 1):                                   # flank trunks at the frame edges
        trunk_at(sx * 40.0, 22.0, 5.0)

    # deck bottoms peeking through the fog ceiling, vines dangling down from them
    for (x, y, w, d) in ((0.0, 0.0, 20.0, 14.0), (-26.0, -1.0, 12.0, 12.0), (26.0, -1.0, 12.0, 12.0)):
        Pk.box((x, y, CEIL_Z + 0.3), (w, d, 0.9), plank2)
    for (x, y, z0) in ((-15.0, 0.0, 9.0), (15.0, 0.0, 10.0), (-6.0, -5.0, 11.0), (7.0, -6.0, 12.0),
                       (20.0, -4.0, 8.5), (-19.0, -5.0, 10.5)):
        B.box((x, y, (CEIL_Z + z0) / 2 + 0.5), (0.32, 0.32, CEIL_Z - z0 + 1), vine)
        for k in range(int((CEIL_Z - z0) / 2.5)):
            B.box((x + (0.3 if k % 2 else -0.3), y, z0 + 1.0 + k * 2.5), (0.7, 0.5, 0.6), vleaf)

    # broken planks and old deck pieces from long ago, half sunk in moss
    for i in range(26):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(9, 40)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > 0 and abs(x) < 20 + 0.5 * y:
            continue
        Pk.box((x, y, 0.12), (rng.uniform(2.5, 5.0), 0.9, 0.22), plank if i % 2 else plank2,
               yaw=rng.uniform(0, 180))
    # a shack of old planks back-left, with a lamp: someone's home
    for k in range(6):
        Pk.box((-17.0, -6.0, 0.45 + k * 0.85), (6.0, 4.0, 0.8), plank if k % 2 else plank2)
    Pk.box((-17.0, -6.0, 5.6), (7.0, 5.0, 0.5), plank2, yaw=6)
    B.box((-17.0, -3.95, 1.5), (1.5, 0.15, 2.9), root)
    G.box((-14.6, -3.8, 3.6), (0.6, 0.6, 0.7), glow)
    S.point((-14.6, -2.8, 3.6), "#ffcf6e", energy=180.0, radius=0.8)

    # moss mounds and rocks
    for i in range(30):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(8, 60)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > 0 and abs(x) < 20 + 0.5 * y:
            continue
        s = rng.uniform(1.0, 3.0)
        M.box((x, y, s * 0.25), (s, s * 0.8, s * 0.5), moss if i % 3 else rock, yaw=rng.uniform(0, 90))

    # glowing mushrooms in clumps
    for i in range(40):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(7, 45)
        cx, cy = math.cos(a) * r, math.sin(a) * r
        if cy > 3 and abs(cx) < 8:
            continue
        for j in range(rng.randint(2, 4)):
            x, y = cx + rng.uniform(-1, 1), cy + rng.uniform(-1, 1)
            h = rng.uniform(0.5, 1.4)
            M.box((x, y, h / 2), (0.25, 0.25, h), stem)
            G.box((x, y, h + 0.15), (0.9 * h, 0.9 * h, 0.35), cap)
    for (x, y) in ((-9.0, -4.0), (10.0, -5.0), (-12.0, 3.0), (13.0, 2.0)):
        S.point((x, y, 1.6), "#7fdcff", energy=140.0, radius=1.0)

    # fog lying on the ground in lumps (keep the stage clear)
    for i in range(160):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(12, 150)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > -6 and abs(x) < 34 + 0.6 * max(y, 0):
            continue                                     # keep the camera lane and stage clear
        s = rng.uniform(3, 8) * (1 + r / 120)
        F.box((x, y, rng.uniform(0.2, 1.0)), (s, s * rng.uniform(0.6, 1.2), rng.uniform(0.8, 2.2)), puff,
              yaw=rng.uniform(0, 90))

    B.build()
    Pk.build()
    M.build()
    F.build(shadows=False)
    G.build(shadows=False)
    S.point((0.0, 2.0, 9.0), "#c9dcff", energy=500.0, radius=2.0)
