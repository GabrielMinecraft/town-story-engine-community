"""xmas_town: snowy Christmas town square at night under the great clock tower (saved set; metadata in xmas_town.json).

Actors around the origin; shops with lit doors and windows behind (-y) and to the sides; the clock tower rises at
(0, -44) with a glowing face. The big tree and presents are PROPS (xmas_tree, gift_pile), so a story can move them.
Look key "lights_out": True = every light in town is out. "clock": "11:58" | "12:00" sets the tower's hands.
"""
import math

import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, _noise_mat


def clock_face(B, c, r, hh, mm, axis_y=1, glow=3.0, back="#fff0c0"):
    """Round clock facing +y (axis_y=1) built from flat pieces. Returns nothing; adds to batch B."""
    x, y, z = c
    face, ink, rim = emit_mat("cf_face", back, glow), mat("cf_ink", "#2a1740", 0.5), mat("cf_rim", "#c98f2b", 0.35)
    n = 32
    for k in range(n):                                             # disc + rim from thin slabs
        a = math.pi * (k + .5) / n
        h = math.sin(a) * r
        w = math.pi / n * r * math.sin(a) + .02
        B.box((x + math.cos(a) * r * .985, y, z), (max(w, .05), .3, 2 * h), face)
    for k in range(36):
        a = 2 * math.pi * k / 36
        B.box((x + math.cos(a) * r, y + .1 * axis_y, z + math.sin(a) * r), (r * .16, .6, r * .16), rim)
    for k in range(12):
        a = math.pi * k / 6
        s = r * (.13 if k % 3 == 0 else .08)
        B.box((x + math.sin(a) * r * .82, y + .2 * axis_y, z + math.cos(a) * r * .82), (s, .12, s), ink)
    for ang, ln, w in ((mm * 6, .72, .055), (hh * 30 + mm / 2, .48, .085)):
        a = math.radians(ang)
        for j in range(14):
            d = r * ln * (j + .5) / 14
            B.box((x - math.sin(a) * d * axis_y, y + .32 * axis_y, z + math.cos(a) * d), (r * w, .12, r * w), ink)


def build(rng, lk):
    dark = bool(lk.get("lights_out"))
    snow = _noise_mat("snow", "#e4ecff", "#ffffff", scale=10.0, rough=0.55, bump=0.2, detail=4)
    plane("snow", -500, -500, 500, 500, 0.0, snow)
    path = _noise_mat("snow_path", "#aebbd6", "#c4cfe4", scale=30.0, rough=0.7, bump=0.1)
    G = Batch("xt_ground")
    G.cone((0, -6, 0), 24, 24, .06, path, sides=36)
    G.box((0, 12, .03), (10, 60, .06), path)
    G.build(shadows=False)
    cap = mat("snowcap", "#f4f8ff", 0.5)
    trim = mat("xt_trim", "#fff7ea", 0.6)
    glow = mat("xt_window_off", "#27345c", 0.3) if dark else emit_mat("xt_window", "#ffcb66", 2.4)
    door_cols = ("#b3202a", "#1f7a4c", "#24508f", "#8b3fa8")
    bulbs = [mat("xt_bulb_off", "#4a5272", 0.4)] if dark else [emit_mat("xt_bulb%d" % i, c, 3.0) for i, c in enumerate(
        ("#ff4d4d", "#ffd84d", "#4dff88", "#58b8ff"))]
    walls = [mat("xt_wall%d" % i, c, 0.8) for i, c in enumerate(("#a8433f", "#3f6f8f", "#c98a4b", "#5e8a5a", "#80619e"))]
    roofs = [mat("xt_roof%d" % i, c, 0.8) for i, c in enumerate(("#5a3140", "#2d3d5c", "#4a3a2c"))]
    B = Batch("xt_houses")

    def house(x, y, w, h, i, face):
        """face: 'y' front toward +y, 'r' toward +x (left row), 'l' toward -x (right row)."""
        d = 12.0
        wm, rm, dm = walls[i % 5], roofs[i % 3], mat("xt_door%d" % (i % 4), door_cols[i % 4], 0.5)

        def P(u, out, z, su, so, sz, m):                       # u along the front, out = away from the wall
            if face == "y":
                B.box((x + u, y + out, z), (su, so, sz), m)
            else:
                s = 1 if face == "r" else -1
                B.box((x + s * out, y + u, z), (so, su, sz), m)
        P(0, -d / 2, h / 2, w, d, h, wm)
        for k in range(5):                                     # stepped gable roof with snow
            ww = (w + 2) * (1 - k / 5.5)
            P(0, -d / 2, h + .6 + k * 1.2, ww, d + 1.4, 1.2, rm)
            P(0, -d / 2, h + 1.3 + k * 1.2, ww + .1, d + 1.7, .28, cap)
        P(-w * .27, .1, 3.2, 3.6, .3, 6.4, trim)
        P(-w * .27, .22, 3.0, 2.9, .3, 5.8, dm)
        P(-w * .27 + 1, .45, 2.9, .3, .2, .3, mat("xt_knob", "#ffd34d", 0.3))
        for (u, z) in ((w * .2, 3.8), (w * .2, h - 2.4), (-w * .27, h - 2.4)):
            P(u, .1, z, 3.4, .3, 3.2, trim)
            P(u, .2, z, 2.8, .3, 2.6, glow)
            P(u, .3, z, .2, .3, 2.6, trim)
        n = int(w / 1.3)
        for k in range(n + 1):                                 # string lights along the eaves
            P(-w / 2 + k * w / n, .45, h - .1 - .35 * math.sin(math.pi * ((k % 4) / 4)), .42, .42, .5, bulbs[k % len(bulbs)])

    for i, x in enumerate((-50, -34, -18.5, 18.5, 34, 50)):
        house(x, -36 - (abs(x) > 40) * 4, 13.5, 11 + (i * 7 % 4), i, "y")
    for i, y in enumerate((-22, -6, 10, 26)):
        house(-40, y, 13, 11 + (i * 5 % 4), i + 1, "r")
        house(40, y, 13, 11 + (i * 3 % 4), i + 3, "l")
    for i, x in enumerate((-46, -30, -14, 14, 30, 46)):       # the street behind the camera (reverse shots)
        s = 1
        B.box((x, 56, 6), (13, 12, 12), walls[(i + 2) % 5])
        for k in range(5):
            B.box((x, 56, 12.6 + k * 1.2), (15 * (1 - k / 5.5), 13, 1.2), roofs[i % 3])
            B.box((x, 56, 13.3 + k * 1.2), (15 * (1 - k / 5.5) + .1, 13.4, .28), cap)
        for u in (-3.4, 3.4):
            B.box((x + u, 49.8, 6), (3, .3, 3), glow)
    # the clock tower
    st, st2 = mat("xt_stone", "#8d86a8", 0.85), mat("xt_stone2", "#6d668c", 0.85)
    B.box((0, -48, 17), (13, 13, 34), st)
    B.box((0, -48, 1.2), (15, 15, 2.4), st2)
    for z in (13, 26.5, 41):
        B.box((0, -48, z), (14.4, 14.4, 1.1), st2)
        B.box((0, -48, z + .7), (14.6, 14.6, .3), cap)
    B.box((0, -48, 34), (13.4, 13.4, 14), st)
    for k in range(9):
        B.box((0, -48, 42.4 + k * 1.5), (13.6 * (1 - k / 9.5), 13.6 * (1 - k / 9.5), 1.5), roofs[1])
        B.box((0, -48, 43.2 + k * 1.5), (13.6 * (1 - k / 9.5) + .1, 13.6 * (1 - k / 9.5) + .1, .22), cap)
    B.box((0, -41.3, 4), (5, .4, 8), mat("xt_tdoor", "#5a3a20", 0.6))
    hh, mm = (11, 58) if lk.get("clock", "11:58") == "11:58" else (0, 0)
    clock_face(B, (0, -41.1, 34), 5.6, hh, mm, glow=1.3 if dark else 2.4)
    for x in (-4, 4):
        B.box((x, -41.4, 20), (1.6, .3, 4), glow)
    # lamp posts
    iron = mat("xt_iron", "#20243a", 0.4)
    for (x, y) in ((-15, -14), (15, -14), (-19, 7), (19, 7)):
        B.box((x, y, 4), (.4, .4, 8), iron)
        B.box((x, y, 8.3), (1.1, 1.1, 1.3), glow)
        B.box((x, y, 9.1), (1.5, 1.5, .3), cap)
        if not dark:
            S.point((x, y, 7.8), "#ffc56b", 700.0, .6).data.use_shadow = False
    leaf, trunk = mat("xt_pine", "#1d4d3b", 0.9), mat("xt_trunk", "#4a3222", 0.9)
    for i in range(46):                                        # dark pines and white hills all around
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(72, 120)
        S.lowpoly_pine(B, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.6, 2.8), leaf, trunk, rng.uniform(0, 1))
    hill = mat("xt_hill", "#93a3cf", 0.9)
    for i in range(14):
        a = 2 * math.pi * i / 14 + .2
        B.cone((math.cos(a) * 190, math.sin(a) * 190, -4), 60, 6, rng.uniform(36, 70), hill, sides=7, rot=i)
    B.build()
    if not dark:
        S.point((0, 10, 13), "#ffd9a0", 1500.0, 2.0).data.use_shadow = False
