"""party: a backyard birthday party (saved set; metadata in party.json). Ported from deividolivera219-tech's fork (2026-12-22).

Lawn around the origin. Behind the actors (-y): a party table at y -8.5 (cake, pizza boxes, cups), a big PARTY!
banner on the wooden fence, bunting flags and balloon bunches; the house on screen-left, a speaker and a gift pile on
screen-right. Fence and trees all around so every angle has something.
"""
import math

import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, grass_mat, cutaway


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def balloon_bunch(B, x, y, z, rng, cols, n=5):
    string = mat("bal_string", "#f8fafc", 0.6)
    B.box((x, y, z / 2), (0.05, 0.05, z), string)
    for k in range(n):
        a = k * 2 * math.pi / n + rng.uniform(-0.3, 0.3)
        bx, by, bz = x + 0.7 * math.cos(a), y + 0.7 * math.sin(a), z + rng.uniform(0.2, 1.2)
        B.cone((bx, by, bz - 0.6), 0.25, 0.62, 0.6, cols[k % len(cols)], sides=12)
        B.cone((bx, by, bz), 0.62, 0.0, 0.85, cols[k % len(cols)], sides=12)


def build(rng, lk):
    plane("pt_lawn", -900, -900, 900, 900, 0.0, grass_mat("pt_lawn"))
    cols = [mat("bal%d" % i, c, 0.25) for i, c in enumerate(("#ef4444", "#3b82f6", "#facc15", "#22c55e", "#ec4899",
                                                             "#a855f7", "#f97316"))]
    wood, wood2 = mat("fence", "#c08552", 0.8), mat("fence2", "#a86f42", 0.8)
    B = Batch("pt_fence")
    for side, (y, x0, x1) in enumerate(((-14.0, -40, 40), (34.0, -40, 40))):
        for k in range(int(x1 - x0)):
            B.box((x0 + k + 0.5, y, 2.2), (0.85, 0.25, 4.4), wood if k % 2 else wood2)
        B.box(((x0 + x1) / 2, y + 0.2, 3.4), (x1 - x0, 0.2, 0.35), wood2)
        B.box(((x0 + x1) / 2, y + 0.2, 1.2), (x1 - x0, 0.2, 0.35), wood2)
    for x in (-40.0, 40.0):
        for k in range(48):
            B.box((x, -14.0 + k + 0.5, 2.2), (0.25, 0.85, 4.4), wood if k % 2 else wood2)
    B.build()
    # banner on the fence
    ban = Batch("pt_banner")
    ban.box((0, -13.7, 6.0), (13.0, 0.2, 2.6), mat("banner", "#7c3aed", 0.6))
    for x in (-6.2, 6.2):
        ban.box((x, -13.75, 3.6), (0.3, 0.3, 7.2), mat("pole", "#f8fafc", 0.5))
    ban.build()
    K.text("PARTY!", (0, -13.5, 6.0), 1.9, "#fde047", emit=0.6)
    # bunting: little triangle flags on strings between poles
    bu = Batch("pt_bunting")
    poles = [(-16, -6), (-8, -11), (8, -11), (16, -6), (16, 8), (-16, 8)]
    for (x, y) in poles:
        bu.box((x, y, 4.2), (0.25, 0.25, 8.4), mat("pole", "#f8fafc", 0.5))
    for (x0, y0), (x1, y1) in zip(poles, poles[1:]):
        n = int(math.hypot(x1 - x0, y1 - y0) / 1.1)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for k in range(n):
            u = (k + 0.5) / n
            sag = 0.9 * math.sin(math.pi * u)
            bu.cone((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 7.9 - sag - 0.8), 0.0, 0.45, 0.8, cols[k % len(cols)],
                    sides=3, rot=math.radians(yaw))
    bu.build()
    # party table with a tablecloth, cups and plates (the birthday cake + pizza boxes are library props)
    T = Batch("pt_table")
    T.box((0, -8.5, 2.9), (12.0, 3.4, 0.3), mat("cloth", "#fbcfe8", 0.7))
    T.box((0, -8.5, 2.4), (12.2, 3.6, 0.8), mat("cloth_hang", "#f9a8d4", 0.7))
    for x in (-5.5, 5.5):
        for y in (-9.9, -7.1):
            T.box((x, y, 1.0), (0.3, 0.3, 2.0), mat("leg", "#ffffff", 0.5))
    for k in range(6):
        T.cone((-4.8 + k * 0.5, -7.4, 3.05), 0.18, 0.24, 0.6, cols[k % len(cols)], sides=10)
    table = T.build()                       # an occluder: hidden when it stands between the camera and the actors
    table += [_lib("birthday_cake", 0.0, -8.5, 3.05, scale=0.8),
              _lib("pizza_box_open", -3.4, -8.6, 3.05, yaw=0),
              _lib("pizza_box", 3.6, -8.6, 3.05),
              _lib("pizza_box", 3.6, -8.6, 3.55, yaw=12)]
    S.occluder(table)
    # balloons
    Bb = Batch("pt_balloons")
    for (x, y, z) in ((-7.0, -9.8, 5.5), (7.0, -9.8, 5.8), (-17, -5, 6.5), (17, -5, 6.2), (-18, 9, 6.0), (18, 9, 6.4),
                      (-12, 20, 6.0), (12, 21, 6.2)):
        balloon_bunch(Bb, x, y, z, rng, cols)
    Bb.build()
    # house on screen-left (x > 0 is screen-left for the default camera), gifts + speaker screen-right
    Hs = Batch("pt_house")
    Hs.box((30.0, -2.0, 6.0), (16.0, 24.0, 12.0), mat("pt_house", "#93c5fd", 0.8))
    Hs.box((21.9, -2.0, 3.0), (0.3, 3.0, 6.0), mat("pt_door", "#ffffff", 0.5))
    for y in (-10.0, 6.0):
        Hs.box((21.9, y, 5.5), (0.2, 4.0, 3.0), emit_mat("pt_win", "#cfeaff", 0.9))
    Hs.box((30.0, -2.0, 12.8), (17.0, 25.0, 1.6), mat("pt_roof", "#7f2d1e", 0.7))
    cutaway(Hs.build(), (22.0, 0, 0), (-1, 0, 0))       # a wide camera out past the house wall sees through it
    Hs = Batch("pt_gifts")
    gift = [mat("gift%d" % i, c, 0.5) for i, c in enumerate(("#ef4444", "#22c55e", "#3b82f6", "#facc15"))]
    for k, (x, y, s) in enumerate(((-13.0, -9.5, 1.4), (-11.6, -9.8, 1.0), (-12.4, -8.4, 0.9), (-12.3, -9.4, 0.8))):
        Hs.box((x, y, s / 2 + (1.3 if k == 3 else 0)), (s, s, s), gift[k % 4])
    Hs.box((-16.0, -10.5, 1.8), (1.8, 1.6, 3.6), mat("speaker", "#111827", 0.4))
    for z in (1.0, 2.6):
        Hs.cone((-16.0, -9.65, z), 0.55, 0.55, 0.1, mat("cone", "#374151", 0.5), sides=16, rot=0)
    Hs.build()
    # trees beyond the fence
    TT = Batch("pt_trees")
    leaf, leaf2, trunk = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8), mat("tree_trunk", "#7a4a2c", 0.9)
    for i in range(60):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(50, 160)
        K._round_tree(TT, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.4, 2.4), rng.choice((leaf, leaf2)), trunk, rng)
    TT.build()
