"""school_yard: the lawn in front of a cartoon school (saved set; metadata in school_yard.json).

The school itself is NOT part of the set, so a story can bend, eat or flatten it. Put it there as a prop:
{"prop": "toon_school" | "toon_school_bit" | "toon_school_bit2" | "school_rubble", "pos": [0, -28, 0]}.
From samjennings975-oss's fork (2026-12-22).
"""
import math

import sets_school as K
from sets import Batch, concrete_mat, grass_mat, lowpoly_pine, mat, plane


def build(rng, lk):
    plane("sy_lawn", -900, -900, 900, 900, 0.0, grass_mat("sy_lawn"))
    path = concrete_mat("sy_path")
    G = Batch("sy_ground")
    G.box((0, -10.0, 0.04), (7.0, 26.0, 0.08), path)
    G.box((0, 6.0, 0.05), (300.0, 7.0, 0.1), path)
    fence = mat("sy_fence", "#f8fafc", 0.6)
    for k in range(-30, 31):
        if abs(k) > 1:
            G.box((k * 3.0, -46.0, 1.4), (0.5, 0.3, 2.8), fence)
    for sx in (-1, 1):
        for z in (0.9, 2.0):
            G.box((sx * 48.0, -46.0, z), (90.0, 0.2, 0.35), fence)
    beds = [mat("sy_fl%d" % i, c, 0.8) for i, c in enumerate(("#ff5d8f", "#ffd23f", "#b388ff", "#ffffff"))]
    for k in range(120):
        x, y = rng.uniform(-45, 45), rng.uniform(-42, -8)
        if abs(x) > 5:
            G.cone((x, y, 0.0), 0.28, 0.0, 0.45, rng.choice(beds), 6)
    G.build()
    T = Batch("sy_trees")
    leaf, leaf2 = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8)
    pine, trunk = mat("pine", "#2f6b48", 0.85), mat("tree_trunk", "#7a4a2c", 0.9)
    for x, y in ((-24, -20), (24, -22), (-30, -34), (31, -36), (-38, -14), (38, -12), (-52, -28), (54, -30)):
        K._round_tree(T, x, y, rng.uniform(1.1, 1.5), rng.choice((leaf, leaf2)), trunk, rng)
    for k in range(110):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(75, 190)
        x, y = math.cos(a) * r, math.sin(a) * r
        if rng.random() < 0.6:
            K._round_tree(T, x, y, rng.uniform(1.4, 2.4), rng.choice((leaf, leaf2)), trunk, rng)
        else:
            lowpoly_pine(T, x, y, rng.uniform(1.6, 2.6), pine, trunk, rot=rng.uniform(0, 1))
    T.build()
    for i, x in enumerate((-74.0, -34.0, 34.0, 74.0)):
        K.place(K.M["houses"][i % 3], (x, -80.0, 0), yaw=0, scale=0.8, shadows=False)
    for i, x in enumerate((-60.0, -15.0, 30.0, 75.0)):
        K.place(K.M["houses"][i % 3], (x, 62.0, 0), yaw=180, scale=0.9, shadows=False)
