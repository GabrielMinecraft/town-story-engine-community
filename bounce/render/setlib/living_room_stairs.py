"""living_room_stairs: inside a family house: entry hall + living room (saved set; metadata in living_room_stairs.json).

Behind the actors (y -12): a wooden staircase rising from x 0 to a landing on the left, with a white banister and
an upstairs doorway; a big window with curtains on the right, a sofa under it (seats sofa1-3), a coffee table on a
rug. Left wall: the front door with a coat rack. Right wall: TV on a low cabinet, a plant, framed pictures. Beige
walls over white wainscoting, wood floor. Indoor: every wall and the ceiling are cutaways. Built for home scenes
with a house that has an upstairs.
From risstxx8-hue's fork (2026-12-13).
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway, box, occluder

X0, X1, Y0, Y1, H = -16.0, 16.0, -12.0, 10.0, 13.0
STEPS, RUN, RISE, SD = 12, 1.1, 0.8, 3.6          # staircase: steps, run, rise, depth (along y)
SX0 = 0.5                                          # x of the first step's front edge (stairs climb toward -x)


def build(rng, lk):
    planks = _noise_mat("lr_planks", "#b07a4a", "#9c6a3e", scale=6.0, rough=0.45, bump=0.1, detail=2)
    plane("lr_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    wall, wain = mat("lr_wall", "#ecd9b8", 0.8), mat("lr_wain", "#fbf7ee", 0.6)
    trim = mat("lr_trim", "#ffffff", 0.5)
    wood = mat("lr_wood", "#7a4a26", 0.45)
    dark_wood = mat("lr_dwood", "#5a3418", 0.45)
    sky = emit_mat("lr_window", "#d9efff", 1.7)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.8), (size[0], size[1], 3.6), wain)
        B.box((cx, cy, 3.6 + (H - 3.6) / 2), (size[0], size[1], H - 3.6), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        B.box((X0 + 1.6, Y0 + 0.3, H - 1.6), (2.8, 0.12, 3.2), mat("lr_upstairs", "#3b2a1e", 0.8))   # upstairs door
        B.box((X0 + 1.6, Y0 + 0.25, H - 1.6), (3.3, 0.1, 3.6), trim)
        B.box((8.0, Y0 + 0.3, 6.6), (8.6, 0.2, 6.0), trim)                                     # big window
        B.box((8.0, Y0 + 0.42, 6.6), (8.0, 0.1, 5.4), sky)
        B.box((8.0, Y0 + 0.5, 6.6), (0.2, 0.1, 5.4), trim)
        B.box((8.0, Y0 + 0.5, 6.6), (8.0, 0.1, 0.2), trim)
        cur = mat("lr_curtain", "#b91c1c", 0.9)
        for x in (3.2, 12.8):
            B.box((x, Y0 + 0.7, 6.0), (1.6, 0.4, 7.6), cur)
        B.box((8.0, Y0 + 0.8, 10.0), (11.0, 0.2, 0.25), mat("lr_rod", "#d4a017", 0.3))
        for (x, z, w, h, c) in ((-4.5, 7.6, 2.6, 2.0, "#f9a8d4"), (-8.5, 9.6, 2.2, 2.8, "#93c5fd"),
                                (-12.0, 11.0, 2.4, 1.8, "#fde68a")):                            # frames up the stairs
            B.box((x, Y0 + 0.3, z), (w + 0.5, 0.15, h + 0.5), dark_wood)
            B.box((x, Y0 + 0.4, z), (w, 0.1, h), mat("lr_photo_" + c[1:], c, 0.6))

    def left(B):                                                                               # front door + coats
        B.box((X0 + 0.3, 4.0, 4.0), (0.2, 4.8, 8.4), trim)
        B.box((X0 + 0.42, 4.0, 3.9), (0.12, 4.0, 7.8), wood)
        for z in (2.2, 5.6):
            B.box((X0 + 0.52, 4.0, z), (0.06, 3.0, 2.4), dark_wood)
        B.box((X0 + 0.55, 4.0, 8.4), (0.06, 3.0, 0.5), mat("lr_door_glass", "#cfe8ff", 0.1, emit=0.6))
        B.box((X0 + 0.65, 2.4, 3.9), (0.3, 0.3, 0.3), mat("lr_knob", "#d4a017", 0.25))
        B.box((X0 + 0.4, -3.0, 6.6), (0.2, 4.0, 0.4), dark_wood)                               # coat rack
        for y, c in ((-4.4, "#1d4ed8"), (-3.0, "#15803d"), (-1.6, "#f59e0b")):
            B.box((X0 + 0.8, y, 5.4), (0.6, 1.1, 2.4), mat("lr_coat_" + c[1:], c, 0.85))
        B.box((X0 + 1.6, 4.0, 0.03), (2.6, 4.0, 0.06), mat("lr_mat", "#6b4f3a", 0.95))        # door mat

    def right(B):                                                                              # TV wall
        B.box((X1 - 1.2, -1.0, 1.1), (2.2, 9.0, 2.2), dark_wood)
        B.box((X1 - 0.5, -1.0, 5.4), (0.4, 8.0, 4.6), mat("lr_tv", "#111827", 0.2))
        B.box((X1 - 0.75, -1.0, 5.4), (0.1, 7.4, 4.0), emit_mat("lr_tv_screen", "#4aa3ff", 1.3))
        B.box((X1 - 0.8, -2.5, 5.8), (0.05, 2.0, 1.6), emit_mat("lr_tv_sun", "#ffe066", 1.6))
        for (y, z, c) in ((7.0, 7.0, "#60a5fa"), (7.0, 3.8, "#f472b6"), (-8.5, 7.5, "#34d399")):  # pictures
            B.box((X1 - 0.3, y, z), (0.15, 2.6, 2.0), dark_wood)
            B.box((X1 - 0.4, y, z), (0.1, 2.1, 1.5), mat("lr_pic_" + c[1:], c, 0.6))

    def front(B):
        B.box((0.0, Y1 - 0.3, 6.6), (6.6, 0.2, 5.0), trim)
        B.box((0.0, Y1 - 0.42, 6.6), (6.0, 0.1, 4.4), sky)

    wall_group("lr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("lr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0), front)
    wall_group("lr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), left)
    wall_group("lr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1 - 2.4, 0, 0), (-1, 0, 0), right)

    # staircase along the back wall, climbing toward -x to a landing against the left wall
    St = Batch("lr_stairs")
    body = mat("lr_stair_body", "#fbf7ee", 0.6)
    yc = Y0 + SD / 2
    for i in range(STEPS):
        xa = SX0 - (i + 1) * RUN
        top = (i + 1) * RISE
        St.box((xa + RUN / 2, yc, top / 2), (RUN, SD, top), body)
        St.box((xa + RUN / 2 + 0.05, yc + 0.05, top + 0.08), (RUN + 0.2, SD + 0.1, 0.16), wood)
    xl = SX0 - STEPS * RUN                                                    # landing
    St.box(((X0 + xl) / 2, yc, STEPS * RISE / 2), (xl - X0, SD, STEPS * RISE), body)
    St.box(((X0 + xl) / 2, yc + 0.05, STEPS * RISE + 0.08), (xl - X0, SD + 0.1, 0.16), wood)
    rail_y = Y0 + SD + 0.05
    for i in range(STEPS):                                                    # balusters
        x = SX0 - (i + 0.5) * RUN
        z0 = (i + 1) * RISE
        St.box((x, rail_y - 0.25, z0 + 1.6), (0.16, 0.16, 3.2), trim)
    for k in range(4):                                                        # landing rail balusters
        x = xl - 0.4 - k * (xl - X0 - 0.8) / 3
        St.box((x, rail_y - 0.25, STEPS * RISE + 1.6), (0.16, 0.16, 3.2), trim)
    St.box((xl - (xl - X0) / 2, rail_y - 0.25, STEPS * RISE + 3.3), (xl - X0, 0.3, 0.25), dark_wood)
    St.box((SX0 - 0.3, rail_y - 0.25, 2.2), (0.6, 0.6, 4.4), dark_wood)        # newel post
    St.box((SX0 - 0.3, rail_y - 0.25, 4.5), (0.8, 0.8, 0.3), dark_wood)
    cutaway(St.build(), (0, Y0 + SD + 0.6, 0), (0, 1, 0), margin=0.0)
    ang = math.atan2(RISE, RUN)
    L = STEPS * math.hypot(RUN, RISE)
    xm = SX0 - STEPS * RUN / 2 - 0.3
    zm = STEPS * RISE / 2 + 3.3
    rail = box("lr_handrail", (xm, rail_y - 0.25, zm), (L, 0.3, 0.25), dark_wood, bevel=0.05)
    rail.rotation_euler = (0, ang, 0)
    stringer = box("lr_stringer", (xm + 0.2, rail_y, STEPS * RISE / 2 - 0.35), (L + 0.6, 0.2, 1.1), wood, bevel=0.03)
    stringer.rotation_euler = (0, ang, 0)

    # sofa under the window, coffee table on a rug, plant, floor lamp
    F = Batch("lr_sofa")
    sofa = mat("lr_sofa", "#475569", 0.85)
    cushion = mat("lr_cushion", "#64748b", 0.85)
    F.box((8.0, Y0 + 2.6, 1.0), (10.0, 3.4, 2.0), sofa)
    F.box((8.0, Y0 + 1.2, 3.0), (10.0, 0.9, 3.0), sofa)
    for x in (3.4, 12.6):
        F.box((x, Y0 + 2.6, 2.4), (0.9, 3.4, 1.4), sofa)
    for x in (5.4, 8.0, 10.6):
        F.box((x, Y0 + 2.9, 2.2), (2.5, 2.8, 0.45), cushion)
    for x, c in ((4.6, "#f59e0b"), (11.4, "#ef4444")):
        F.box((x, Y0 + 1.8, 3.0), (1.2, 0.4, 1.2), mat("lr_pillow_" + c[1:], c, 0.85))
    F.build()
    R = Batch("lr_rug")
    R.box((8.0, -4.0, 0.03), (11.0, 7.0, 0.06), mat("lr_rug", "#b45309", 0.95))
    R.box((8.0, -4.0, 0.05), (9.4, 5.4, 0.06), mat("lr_rug_in", "#f2d6a2", 0.95))
    R.build()
    T = Batch("lr_table")
    T.box((8.0, -4.8, 1.25), (5.0, 2.6, 0.3), dark_wood)
    for x in (6.0, 10.0):
        for y in (-5.7, -3.9):
            T.box((x, y, 0.55), (0.3, 0.3, 1.1), dark_wood)
    T.box((7.0, -4.8, 1.5), (1.4, 1.0, 0.2), mat("lr_book", "#2563eb", 0.6))
    T.cone((9.2, -4.8, 1.4), 0.4, 0.35, 0.7, mat("lr_mug", "#fbfbf8", 0.3), 10)
    occluder(T.build())
    P = Batch("lr_plant")
    P.cone((X1 - 2.0, 6.5, 0.0), 1.0, 0.8, 1.8, mat("lr_pot", "#c2410c", 0.7), 10)
    leaf = mat("lr_leaf", "#2f9e44", 0.8)
    for k in range(6):
        a = k * math.pi / 3
        P.cone((X1 - 2.0 + 0.5 * math.cos(a), 6.5 + 0.5 * math.sin(a), 1.8), 0.7, 0.1, 3.0 + (k % 3) * 0.6, leaf, 6, a)
    occluder(P.build())
    Lm = Batch("lr_lamp")
    Lm.cone((-6.5, -8.0, 0.0), 0.9, 0.9, 0.2, dark_wood, 12)
    Lm.box((-6.5, -8.0, 3.2), (0.2, 0.2, 6.2), mat("lr_lamp_pole", "#a8a29e", 0.3))
    Lm.cone((-6.5, -8.0, 6.0), 1.2, 0.7, 1.4, emit_mat("lr_shade", "#fff1d0", 1.4), 12)
    occluder(Lm.build())

    C = Batch("lr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("lr_ceiling", "#fbf6ee", 0.8))
    C.cone((4.0, -2.0, H - 0.3), 1.4, 0.5, 0.3, emit_mat("lr_ceil_lamp", "#fff3d6", 2.2), sides=12)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((2.0, -2.0, H - 0.4), (10.0, 10.0), 1300.0, "#fff2dc", shadow=True, square=True)
    K.area_light((8.0, Y0 + 1.0, 6.6), (8.0, 5.0), 300.0, "#dcefff", shadow=False, rot=(math.radians(90), 0, 0))
    S.point((-6.5, -8.0, 6.5), "#ffd9a0", 150.0, 1.0)
