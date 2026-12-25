"""bakery_street: a sunny town street (saved set; metadata in bakery_street.json). Ported from deividolivera219-tech's fork (2026-12-22).

Actors on a wide sidewalk around the origin. Behind them (-y) a row of shops: the bakery in the middle (BAKERY sign,
striped awning, bread in the window, open door), colourful shops on both sides. Trees and lamps along the curb,
the road on the camera side (+y) with houses across it.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, concrete_mat, asphalt_mat, grass_mat, cutaway


def shop(B, x, w, h, wall, trim, glass, awn=None, sign=None, rng=None):
    Y = -9.0
    B.box((x, Y - 4.0, h / 2), (w, 8.0, h), wall)
    B.box((x, Y + 0.05, h - 0.4), (w + 0.2, 0.5, 0.8), trim)                                  # cornice
    B.box((x - w * 0.18, Y + 0.12, 2.9), (w * 0.5, 0.2, 3.6), trim)                            # shop window frame
    B.box((x - w * 0.18, Y + 0.2, 2.9), (w * 0.46, 0.12, 3.2), glass)
    B.box((x + w * 0.3, Y + 0.12, 2.6), (2.8, 0.2, 5.2), trim)                                 # door frame
    B.box((x + w * 0.3, Y + 0.16, 2.5), (2.4, 0.2, 5.0), mat("door_dark", "#3b2a22", 0.6))
    for k in range(int(w // 4)):                                                               # upper windows
        wx = x - w / 2 + 2.2 + k * 4.0
        if wx > x + w / 2 - 1.5:
            break
        B.box((wx, Y + 0.1, h - 3.4), (2.2, 0.2, 2.6), trim)
        B.box((wx, Y + 0.18, h - 3.4), (1.8, 0.12, 2.2), glass)
    if awn:
        for k in range(int(w / 1.2)):
            B.box((x - w / 2 + 0.6 + k * 1.2, Y + 1.3, 6.2), (1.2, 2.6, 0.25), awn[k % 2], yaw=0)


def build(rng, lk):
    plane("bs_grass", -900, -900, 900, 900, -0.02, grass_mat("bs_grass"))
    concrete = concrete_mat("bs_concrete")
    asphalt = asphalt_mat("bs_asphalt")
    G = Batch("bs_ground")
    G.box((0, -1.0, 0.08), (900.0, 16.0, 0.16), concrete)                       # sidewalk y -9 .. 7
    for k in range(-80, 81):
        G.box((k * 5.0, -1.0, 0.165), (0.1, 16.0, 0.01), mat("joint", "#a9a5b0", 0.9))
    G.box((0, 7.2, 0.12), (900.0, 0.5, 0.24), mat("curb", "#e2dfe6", 0.8))
    G.box((0, 17.0, 0.03), (900.0, 19.0, 0.06), asphalt)                        # road y 7.5 .. 26.5
    for k in range(-50, 51):
        G.box((k * 9.0, 17.0, 0.07), (4.0, 0.3, 0.02), mat("white_line", "#f6f6f4", 0.55))
    G.box((0, 29.0, 0.08), (900.0, 5.0, 0.16), concrete)
    G.build()
    glass = emit_mat("bs_glass", "#cfeaff", 0.9)
    trim = mat("bs_trim", "#ffffff", 0.5)
    B = Batch("bs_shops")
    cols = ["#f4a261", "#8ecae6", "#b5e48c", "#ffafcc", "#cdb4db", "#ffd166", "#90e0ef"]
    x = -60.0
    while x < 62:
        w = rng.uniform(9.0, 12.0)
        cx = x + w / 2
        if x < 9.7 and x + w > -5.7:                  # leave the middle for the bakery
            if x + w > -5.7 and x < -5.7 and -5.7 - x > 6.0:
                w = -5.7 - x                          # squeeze one in right up to the bakery
                cx = x + w / 2
            else:
                x = 9.7
                continue
        shop(B, cx, w, rng.uniform(11, 15), mat("bs_wall%d" % int(cx), rng.choice(cols), 0.8), trim, glass,
             awn=[mat("aw_a", "#ef4444", 0.6), mat("aw_b", "#ffffff", 0.6)] if rng.random() < 0.4 else
             [mat("aw_c", "#2a9d8f", 0.6), mat("aw_d", "#ffffff", 0.6)])
        x += w + 0.2
    # the bakery (x -5.5 .. 9.5): cream walls, brown trim, red/white awning, BAKERY sign, bread in the window
    bw = mat("bk_wall", "#fff1d6", 0.75)
    brown = mat("bk_brown", "#8b5a2b", 0.6)
    shop(B, 2.0, 15.0, 15.0, bw, brown, emit_mat("bk_glass", "#ffe8b8", 1.0),
         awn=[mat("bk_aw_r", "#d62828", 0.6), mat("bk_aw_w", "#ffffff", 0.6)])
    B.box((2.0, -8.6, 8.6), (11.0, 0.5, 2.4), brown)                            # sign board
    bread = mat("bread", "#c98a3a", 0.7)
    for k in range(5):                                                         # loaves on the window shelf
        B.box((-2.6 + k * 1.1, -8.4, 2.0), (0.9, 0.6, 0.5), bread)
        B.box((-2.6 + k * 1.1, -8.4, 3.4), (0.9, 0.6, 0.5), bread)
    B.box((-0.4, -8.5, 1.7), (6.6, 0.8, 0.15), mat("shelf", "#e9d8b4", 0.6))
    B.box((-0.4, -8.5, 3.1), (6.6, 0.8, 0.15), mat("shelf", "#e9d8b4", 0.6))
    sign = K.text("BAKERY", (2.0, -8.25, 8.6), 1.7, "#fff7e0", emit=0.4)
    cutaway(B.build() + [sign], (0, -9.0, 0), (0, 1, 0))  # a reverse shot from inside the shop row sees through it
    # houses across the road (seen in reverse shots)
    H = Batch("bs_houses")
    for k in range(-6, 7):
        hx = k * 14.0
        c = rng.choice(cols)
        H.box((hx, 38.0, 4.5), (10.0, 8.0, 9.0), mat("bh%d" % k, c, 0.8))
        H.box((hx, 38.0, 10.0), (11.0, 9.0, 2.0), mat("roof", "#7f2d1e", 0.7))
        H.box((hx, 33.9, 3.0), (2.2, 0.2, 2.2), glass)
    H.build()
    # trees and lamps along the curb, both sides
    T = Batch("bs_trees")
    leaf, leaf2, trunk = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8), mat("tree_trunk", "#7a4a2c", 0.9)
    for k in range(-6, 7):
        if k == 0:
            continue
        K._round_tree(T, k * 13.0, 31.0, 1.0, rng.choice((leaf, leaf2)), trunk, rng)
    T.build()
    for k in range(-4, 5):
        K.place("lamp", (k * 13.0 - 0.5, 6.4, 0.1), yaw=0, scale=0.9, occ=True)
    for k in range(-30, 31):                                                   # far backdrop trees
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(90, 250)
        T2 = Batch("bs_far%d" % k)
        K._round_tree(T2, math.cos(a) * r, math.sin(a) * r - 40, rng.uniform(2.0, 3.0), rng.choice((leaf, leaf2)), trunk, rng)
        T2.build(shadows=False)
