"""dining_room: everyday family dining room + kitchen counter (saved set; metadata in dining_room.json).

Long dinner table behind the actors (y -5), kitchen counter on screen-right, daylight windows with curtains,
framed pictures, a fruit bowl and flowers, potted plants. Indoor: every wall and the ceiling are cutaways.
Same layout as `dining_room_thanksgiving` (the holiday copy), so the table top and chair1-5 seats in
core/propinfo.py fit both.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway


def build(rng, lk):
    X0, X1, Y0, Y1, H = -18.0, 18.0, -13.0, 11.0, 11.0
    planks = _noise_mat("dr_planks", "#b98a5a", "#a87a4c", scale=6.0, rough=0.5, bump=0.1, detail=2)
    plane("dr_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    wall, wain = mat("dr_wall", "#d8e2d2", 0.8), mat("dr_wain", "#f2efe6", 0.6)
    trim = mat("trim", "#fffdf8", 0.5)
    sky = emit_mat("dr_window", "#d6ecff", 1.6)
    curtain = mat("dr_curtain", "#4f6f8f", 0.85)
    frame = mat("dr_frame", "#3b3a36", 0.5)
    arts = [mat("dr_art%d" % i, c, 0.7) for i, c in enumerate(("#7fb3c8", "#e8c66a", "#9cc49a"))]

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 2.0), (size[0], size[1], 4.0), wain)
        B.box((cx, cy, 4.0 + (H - 4.0) / 2), (size[0], size[1], H - 4.0), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):                                    # daylight windows with curtains, pictures and a clock between
        B.box((0, Y0 + 0.3, 4.05), (X1 - X0, 0.2, 0.25), trim)                  # chair rail
        for x in (-11.0, 0.0, 11.0):
            B.box((x, Y0 + 0.3, 6.0), (5.4, 0.2, 4.8), trim)
            B.box((x, Y0 + 0.42, 6.0), (4.8, 0.1, 4.2), sky)
            B.box((x, Y0 + 0.5, 6.0), (0.2, 0.1, 4.2), trim)
            B.box((x, Y0 + 0.5, 7.0), (4.8, 0.1, 0.15), trim)
            for s in (-1, 1):                                                    # curtains either side
                B.box((x + s * 3.2, Y0 + 0.6, 6.3), (1.1, 0.25, 5.6), curtain)
            B.box((x, Y0 + 0.65, 9.2), (7.8, 0.15, 0.15), frame)                 # curtain rod
        for x, art in ((-5.5, arts[0]), (5.5, arts[1])):                          # framed pictures
            B.box((x, Y0 + 0.3, 6.4), (2.6, 0.15, 2.0), frame)
            B.box((x, Y0 + 0.4, 6.4), (2.2, 0.1, 1.6), art)
        B.box((X0 + 2.5, Y0 + 0.3, 6.4), (1.8, 0.15, 2.4), frame)
        B.box((X0 + 2.5, Y0 + 0.4, 6.4), (1.4, 0.1, 2.0), arts[2])

    def right(B):                                   # kitchen counter + cabinets on x = +X1
        B.box((X1 - 1.5, 3.0, 1.7), (3.0, 12.0, 3.4), mat("cabinet", "#f4f2ec", 0.5))
        B.box((X1 - 1.5, 3.0, 3.5), (3.2, 12.2, 0.3), mat("counter_top", "#5d6166", 0.3))
        B.box((X1 - 0.6, 3.0, 7.6), (1.2, 12.0, 3.0), mat("cabinet", "#f4f2ec", 0.5))
        B.box((X1 - 1.2, -1.0, 3.9), (1.0, 1.6, 0.5), mat("cutboard", "#c58a50", 0.6))
        B.cone((X1 - 1.3, 6.5, 3.65), 0.45, 0.4, 1.0, mat("kettle", "#c94f3d", 0.35), sides=12)

    wall_group("dr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("dr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("dr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("dr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1 - 3.2, 0, 0), (-1, 0, 0), right)
    # dinner table along x behind the actors (bare wood, placemats; top at z 3.05 like the holiday copy)
    T = Batch("table")
    wood = mat("table_wood", "#8a5a34", 0.45)
    T.box((0, -6.0, 2.85), (20.0, 5.0, 0.4), wood)
    for x in (-9.3, -3.1, 3.1, 9.3):                                        # sturdy legs (8), up to the top's
        for y in (-8.1, -3.9):                                              # underside (2.65)
            T.box((x, y, 1.325), (0.6, 0.6, 2.65), wood)
    for y in (-3.75, -8.25):                                                # apron rails between the legs
        T.box((0, y, 2.45), (19.4, 0.25, 0.5), wood)
    plate, mat_c = mat("plate", "#fbfbf8", 0.3), mat("placemat", "#a9b8c4", 0.8)
    glass = mat("glass", "#cfe6ef", 0.1)
    for x in range(-8, 9, 4):
        for y in (-7.8, -4.2):
            T.box((x, y, 3.06), (1.9, 1.5, 0.03), mat_c)
            T.cone((x, y, 3.07), 0.65, 0.65, 0.06, plate, sides=16)
            T.cone((x + 0.95, y + (0.5 if y > -6 else -0.5), 3.07), 0.16, 0.18, 0.45, glass, sides=8)
    bowl = mat("bowl", "#f7f4ee", 0.3)                                       # fruit bowl in the middle
    T.cone((0, -6.0, 3.06), 0.6, 1.1, 0.45, bowl, sides=16)
    for (dx, dy, c) in ((-0.35, 0.1, "#d8342c"), (0.35, -0.1, "#8bbf3f"), (0.0, 0.3, "#f2c230"),
                        (0.1, -0.3, "#e0782a")):
        T.cone((dx, -6.0 + dy, 3.45), 0.28, 0.28, 0.42, mat("fruit_" + c[1:], c, 0.4), sides=8)
    vase = mat("vase", "#4f8fa6", 0.3)                                        # flowers
    for x in (-5.5, 5.5):
        T.cone((x, -6.0, 3.06), 0.3, 0.22, 0.9, vase, sides=10)
        for k, c in enumerate(("#f2f0ea", "#f6c1cf", "#f2c230")):
            a = k * 2.1
            T.cone((x + 0.25 * math.cos(a), -6.0 + 0.25 * math.sin(a), 4.05), 0.18, 0.22, 0.22,
                   mat("flower%d" % k, c, 0.6), sides=8)
        T.box((x, -6.0, 4.0), (0.08, 0.08, 0.3), mat("stem", "#4b7b3b", 0.6))
    for x in range(-8, 9, 4):                                                # chairs on the far side
        T.box((x, -10.0, 1.4), (1.8, 1.8, 0.3), wood)
        T.box((x, -10.85, 2.8), (1.8, 0.3, 2.8), wood)
        for lx in (-0.75, 0.75):                                             # four chair legs
            for ly in (-10.75, -9.25):
                T.box((x + lx, ly, 0.63), (0.22, 0.22, 1.26), wood)
    T.build()
    T = Batch("plants")                                                      # potted plants in the corners
    pot, leaf = mat("pot", "#d9d4c7", 0.5), mat("plant_leaf", "#4f8a4a", 0.7)
    for (x, y, s) in ((-15.5, -10.5, 1.2), (-15.0, 8.0, 1.0)):
        T.cone((x, y, 0.0), s * 0.6, s * 0.8, s * 1.2, pot, sides=10)
        T.cone((x, y, s * 1.2), s * 0.9, s * 0.2, s * 2.4, leaf, sides=8)
    T.build()
    S.point((0, -6.0, 7.0), "#fff1dc", 600.0, 1.0)
    C = Batch("dr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("ceiling", "#fbf9f4", 0.8))
    C.cone((0, -6.0, H - 0.3), 1.6, 0.6, 0.3, emit_mat("chandelier", "#fff4e0", 4.0), sides=12)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -2.0, H - 0.4), (8.0, 8.0), 1200.0, "#fff3e6", shadow=True, square=True)
    K.area_light((0, Y0 + 1.0, 6.0), (30.0, 5.0), 500.0, "#e4f1ff", shadow=False, rot=(math.radians(90), 0, 0))
