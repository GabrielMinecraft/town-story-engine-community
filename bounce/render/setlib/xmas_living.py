"""xmas_living: a cozy Christmas living room at home (saved set; metadata in xmas_living.json).

Back wall (y -13): a brick fireplace with a glowing fire (centre x -4) and a wooden MANTEL shelf on top (top
z 5.1, x -8..0, y -12.7..-11.1) with four stockings hanging under it; a snowy window back-left (x -13).
Back-right: a tall Christmas tree (x 9, y -8) with lights, ornaments and a gold star; its top tier ends at
z 9.4 (stand a little figure on it with "lift": 9.4 at [9, -7.6]). Middle: a low coffee table (top z 2.0, x -3..3,
y -4.5..-1.5) on a red rug, wrapped presents under the tree, a couch along the left wall and stairs going up
along the left wall (bottom step at y 2, top at y -9). Furniture tops for props: SURFACES["xmas_living"].
Use look "room" for the morning, "night" for when the house sleeps (the fire and tree lights still glow).
Indoor: every wall and the ceiling are cutaways.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway

X0, X1, Y0, Y1, H = -18.0, 18.0, -13.0, 11.0, 12.0


def build(rng, lk):
    planks = _noise_mat("xl_planks", "#9a5f36", "#8a522c", scale=6.0, rough=0.5, bump=0.1, detail=2)
    plane("xl_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    wall, wain = mat("xl_wall", "#2f6b4f", 0.8), mat("xl_wain", "#f3e6cf", 0.6)
    trim = mat("xl_trim", "#fff8ec", 0.5)
    brick = S._brick_mat("xl_brick", "#9b3b2e", "#86321f")
    wood, dwood = mat("xl_wood", "#7a4526", 0.5), mat("xl_dwood", "#4e2a17", 0.6)
    night = emit_mat("xl_winnight", "#24365e", 0.8)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.75), (size[0], size[1], 3.5), wain)
        B.box((cx, cy, 3.5 + (H - 3.5) / 2), (size[0], size[1], H - 3.5), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        # fireplace: brick chest, black firebox, glowing fire, mantel shelf, stockings
        B.box((-4.0, Y0 + 0.9, 2.4), (7.0, 1.8, 4.8), brick)
        B.box((-4.0, Y0 + 1.6, 1.5), (3.6, 0.6, 2.6), mat("xl_firebox", "#16110f", 0.9))
        B.box((-4.0, Y0 + 1.75, 0.6), (2.4, 0.5, 0.6), emit_mat("xl_fire", "#ff7a1a", 7.0))
        B.box((-4.0, Y0 + 1.75, 1.15), (1.4, 0.4, 0.7), emit_mat("xl_fire2", "#ffc04a", 8.0))
        B.box((-4.0, Y0 + 1.1, 4.95), (8.2, 2.2, 0.3), wood)                 # the mantel shelf (top z 5.1)
        for i, (x, c) in enumerate(((-6.9, "#d0242b"), (-5.0, "#16a34a"), (-3.0, "#d0242b"), (-1.1, "#16a34a"))):
            sm = mat("xl_stock%d" % i, c, 0.8)
            B.box((x, Y0 + 2.25, 3.9), (0.8, 0.3, 1.6), sm)
            B.box((x + 0.3, Y0 + 2.25, 3.2), (1.3, 0.3, 0.6), sm)
            B.box((x, Y0 + 2.25, 4.65), (0.95, 0.34, 0.35), trim)
        # garland along the mantel
        for k in range(18):
            x = -7.9 + k * 7.8 / 17
            B.box((x, Y0 + 2.25, 4.75 + 0.18 * math.sin(k * 1.1)), (0.6, 0.2, 0.35), mat("xl_garl", "#166534", 0.7))
            if k % 3 == 1:
                B.box((x, Y0 + 2.4, 4.6), (0.22, 0.22, 0.22), emit_mat("xl_bulb%d" % (k % 2), ("#ffd166", "#ff6b6b")[k % 2], 4.0))
        # snowy window back-left
        B.box((-13.0, Y0 + 0.3, 6.5), (5.0, 0.2, 5.4), trim)
        B.box((-13.0, Y0 + 0.42, 6.5), (4.4, 0.1, 4.8), night)
        B.box((-13.0, Y0 + 0.5, 6.5), (0.2, 0.1, 4.8), trim)
        B.box((-13.0, Y0 + 0.5, 6.5), (4.4, 0.1, 0.2), trim)
        B.box((-13.0, Y0 + 0.55, 4.2), (4.6, 0.3, 0.3), mat("xl_snowsill", "#f7fbff", 0.5))

    wall_group("xl_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("xl_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("xl_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("xl_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0))

    # Christmas tree back-right
    T = Batch("xl_tree")
    TX, TY = 9.0, -8.0
    T.box((TX, TY, 0.6), (1.2, 1.2, 1.2), dwood)
    greens = [mat("xl_tree%d" % i, c, 0.7) for i, c in enumerate(("#14532d", "#166534", "#15803d"))]
    tiers = ((3.8, 1.0, 3.4), (3.0, 3.6, 3.0), (2.2, 5.9, 2.4), (1.3, 7.8, 1.6))
    for i, (r, z, h) in enumerate(tiers):
        T.cone((TX, TY, z), r, 0.35 if i < 3 else 0.32, h, greens[i % 3], sides=8)
    T.box((TX, TY, 9.35), (0.7, 0.7, 0.1), greens[0])                    # flat tip a little figure can stand on
    cols = ("#ef4444", "#facc15", "#3b82f6", "#e879f9", "#f97316", "#22d3ee")
    for k in range(34):
        a = rng.uniform(0, 2 * math.pi)
        zt = rng.uniform(1.4, 8.6)
        r = 3.8 * (1 - (zt - 1.0) / 9.2) * 0.92 + 0.15
        T.box((TX + r * math.cos(a), TY + r * math.sin(a), zt), (0.32, 0.32, 0.32),
              emit_mat("xl_light%d" % (k % 6), cols[k % 6], 3.0 if k % 2 else 0.0))
    T.box((TX, TY - 0.3, 10.05), (0.9, 0.2, 0.9), emit_mat("xl_star", "#ffd23f", 5.0), yaw=45)
    T.build()
    # presents under the tree
    P = Batch("xl_presents")
    for (x, y, s, c, rib) in ((6.2, -4.6, 1.3, "#dc2626", "#facc15"), (8.0, -4.0, 1.0, "#2563eb", "#f8fafc"),
                              (11.6, -4.8, 1.5, "#16a34a", "#dc2626"), (12.8, -3.6, 0.9, "#a855f7", "#facc15")):
        P.box((x, y, s / 2), (s, s, s), mat("xl_gift" + c[1:], c, 0.6))
        P.box((x, y, s / 2), (s + 0.04, 0.22, s + 0.04), mat("xl_rib" + rib[1:], rib, 0.4))
        P.box((x, y, s / 2), (0.22, s + 0.04, s + 0.04), mat("xl_rib" + rib[1:], rib, 0.4))
    P.build()
    # rug + coffee table
    F = Batch("xl_furn")
    F.box((0, -1.0, 0.03), (12.0, 9.0, 0.06), mat("xl_rug", "#b91c1c", 0.9))
    F.box((0, -1.0, 0.07), (10.8, 7.8, 0.04), mat("xl_rug2", "#7f1d1d", 0.9))
    F.box((0, -3.0, 1.85), (6.0, 3.0, 0.3), wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.box((sx * 2.6, -3.0 + sy * 1.1, 0.85), (0.4, 0.4, 1.7), dwood)
    # couch along the left wall
    couch = mat("xl_couch", "#7c3aed", 0.85)
    F.box((-14.8, 0.0, 1.0), (3.4, 9.0, 2.0), couch)
    F.box((-16.2, 0.0, 2.6), (1.2, 9.0, 3.2), couch)
    for sy in (-1, 1):
        F.box((-14.8, sy * 4.9, 1.6), (3.4, 0.8, 3.2), couch)
    F.box((-14.0, -2.0, 2.4), (1.0, 1.6, 1.6), mat("xl_pillow", "#fde68a", 0.8), yaw=15)
    # stairs up along the left wall, from the front (y 2) to the back (y -9)
    for i in range(11):
        y = 2.0 - i * 1.0
        F.box((-11.0, y, 0.45 * (i + 1) / 2), (3.0, 1.0, 0.45 * (i + 1)), wood)
    F.box((-9.5, -3.5, 5.6), (0.2, 11.0, 0.25), dwood)                  # rail
    for i in range(0, 11, 2):
        F.box((-9.5, 2.0 - i * 1.0, 0.45 * (i + 1) + 0.9), (0.15, 0.15, 1.8), trim)
    F.build()
    S.point((-4.0, Y0 + 3.0, 1.6), "#ff8a3d", 900.0, 1.5)              # firelight
    S.point((TX, TY + 2.0, 6.0), "#ffd9a0", 500.0, 1.5)                # tree glow
    C = Batch("xl_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("xl_ceil", "#fbf6ee", 0.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -1.0, H - 0.4), (9.0, 9.0), 900.0 if lk.get("night") is None else 900.0, "#ffe8cc",
                 shadow=True, square=True)
