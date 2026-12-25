"""river: the riverbank outside town (saved set; metadata in river.json).

The river runs away from the default camera (along y) from x = 6.5 to x = 24, its water 0.5 below the grass, with a
sandy edge, reeds, rocks, a wooden bridge and the town's houses behind. Actors stand on the left bank (x < 6) and
fish toward +x (yaw -55 keeps their faces on camera); river creatures live around x = 13 and rise with "z_keys".
From samjennings975-oss's fork (2026-12-21).
"""
import math

import sets_school as K
from sets import Batch, lowpoly_pine, mat, plane, _noise_mat

X0, X1, WATER = 6.5, 24.0, -0.5


def build(rng, lk):
    lawn = _noise_mat("rv_lawn", "#5fbf4a", "#4fae40", scale=22.0, rough=0.95, speck="#7bd25f", bump=0.08)
    plane("rv_bank_l", -900, -900, X0, 900, 0.0, lawn)
    plane("rv_bank_r", X1, -900, 900, 900, 0.0, lawn)
    water = _noise_mat("rv_water", "#2f9fe6", "#49b8f2", scale=6.0, rough=0.12, bump=0.05)
    plane("rv_water", X0 - 1, -900, X1 + 1, 900, WATER, water)
    G = Batch("rv_ground")
    sand, foam = mat("rv_sand", "#ecd6a0", 0.95), mat("rv_foam", "#dff4ff", 0.4)
    for x in (X0 - 0.6, X1 + 0.6):
        G.box((x, 0, -0.44), (1.8, 900.0, 1.0), sand)
    for k in range(60):                                                       # ripples
        x, y = rng.uniform(X0 + 1.5, X1 - 1.5), rng.uniform(-90, 14)
        G.box((x, y, WATER + 0.015), (0.16, rng.uniform(1.2, 3.2), 0.03), foam)
    grey = [mat("rv_rock%d" % i, c, 0.9) for i, c in enumerate(("#9aa3ad", "#7f8994"))]
    for k in range(26):
        side = rng.choice((-1, 1))
        y = rng.uniform(-70, -7)
        r = rng.uniform(0.5, 1.3)
        G.cone(((X0 if side < 0 else X1) + rng.uniform(-0.5, 0.9), y, -0.6), r, r * 0.6, r * 1.1, rng.choice(grey), 6,
               rng.uniform(0, 1))
    reed, tip = mat("rv_reed", "#4d9b3c", 0.85), mat("rv_reedtip", "#7a4a2c", 0.9)
    for k in range(70):
        x = (X0 if k % 2 else X1) + rng.uniform(-0.3, 1.0)
        y = rng.uniform(-60, -7)
        h = rng.uniform(1.6, 3.0)
        G.box((x, y, h / 2 - 0.5), (0.12, 0.12, h), reed)
        G.box((x, y, h - 0.4), (0.24, 0.24, 0.6), tip)
    beds = [mat("rv_fl%d" % i, c, 0.8) for i, c in enumerate(("#ff5d8f", "#ffd23f", "#b388ff", "#ffffff"))]
    for k in range(90):
        x, y = rng.uniform(-45, X0 - 2), rng.uniform(-45, -6)
        G.cone((x, y, 0.0), 0.28, 0.0, 0.45, rng.choice(beds), 6)
    wood, dark = mat("rv_wood", "#b07a45", 0.85), mat("rv_wood_dk", "#8a5a30", 0.9)
    for k in range(27):                                                       # bridge across, behind the action
        x = X0 - 3 + k * 0.9
        z = 1.0 + 1.8 * math.sin(math.pi * k / 26)
        G.box((x, -34.0, z), (0.8, 6.0, 0.3), wood)
        if k % 3 == 0:
            for y in (-36.8, -31.2):
                G.box((x, y, z + 1.0), (0.35, 0.35, 2.2), dark)
        for y in (-36.8, -31.2):
            G.box((x, y, z + 2.0), (0.95, 0.25, 0.25), dark)
    G.build()
    T = Batch("rv_trees")
    leaf, leaf2 = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8)
    pine, trunk = mat("pine", "#2f6b48", 0.85), mat("tree_trunk", "#7a4a2c", 0.9)
    for k in range(95):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(26, 120)
        x, y = math.cos(a) * r, math.sin(a) * r
        if X0 - 6 < x < X1 + 6 or y > 8 or (x < 0 and y > -22 and x > -34) or (-118 < y < -84 and x < X0):
            continue
        if rng.random() < 0.65:
            K._round_tree(T, x, y, rng.uniform(1.0, 1.7), rng.choice((leaf, leaf2)), trunk, rng)
        else:
            lowpoly_pine(T, x, y, rng.uniform(1.3, 2.1), pine, trunk, rot=rng.uniform(0, 1))
    for k in range(80):
        x, y = rng.uniform(-260, 260), rng.uniform(-300, -120)
        if X0 - 6 < x < X1 + 6:
            continue
        K._round_tree(T, x, y, rng.uniform(1.8, 3.0), rng.choice((leaf, leaf2, pine)), trunk, rng)
    T.build()
    for i, x in enumerate((-88.0, -48.0, -8.0)):                             # the town
        K.place(K.M["houses"][i % 3], (x, -112.0, 0), yaw=0, scale=0.8, shadows=False)
