"""clock_top: out on the giant clock, high up on the clock tower (saved set; metadata in clock_top.json). Day.

A stone ledge (top z = 0, x -14..14, y -2.4..3) sticks out under a giant clock face (radius 6.5, centre
(0, -2.55, 7.2), facing the camera) on the tower wall (front y -2.6). Hands are lib props: clock_hand at
(0, -1.95, 7.2), yaw 90, scale 6 (minute) / 4 (hour); path pitch = -(clock angle in degrees), e.g. minute 40 ->
pitch 120 (tip at x +5.2, z 4.2, in reach of someone standing at x ~5). The town lies far below (z -70):
rooftops, the square, trees.
From noahchowdhury963-hue's fork (2026-12-23).
"""
import math

import proplib
import sets as S
import sets_school as K
from sets import Batch, plane, mat, emit_mat

CENTER = (0.0, -2.55, 7.2)
R = 6.5
LOW = -70.0


def build(rng, lk):
    plane("ct_land", -1500, -1500, 1500, 1500, LOW, S.grass_mat("ct_land"))
    T = Batch("ct_tower")
    stone, stone2 = mat("ct_stone", "#c9b79c", 0.85), mat("ct_stone2", "#b39f82", 0.85)
    T.box((0, -8.6, (LOW + 30) / 2), (30, 12, 30 - LOW), stone)                    # tower body, front y -2.6
    for z in range(int(LOW) + 4, 28, 6):
        T.box((0, -8.6, z), (30.6, 12.6, 0.6), stone2)
    for x in (-15.2, 15.2):
        T.box((x, -2.9, (LOW + 30) / 2), (1.6, 1.6, 30 - LOW), stone2)
    T.box((0, 0.3, -0.6), (28, 5.4, 1.2), stone2)                                  # the ledge (top z 0)
    for x in range(-13, 14, 2):                                                    # corbels under it
        T.box((x, 1.8, -1.8), (0.8, 2.2, 1.4), stone)
    T.box((0, 2.8, 0.45), (28, 0.4, 0.9), stone)                                   # low lip at the edge
    T.build()
    face = proplib.build("clock_face")
    face.location = (CENTER[0], -2.3, CENTER[2] - R)
    face.scale = (R, R, R)
    # the town far below
    D = Batch("ct_town")
    plaza = mat("ct_plaza", "#d9d2c5", 0.9)
    D.box((0, 30, LOW + 0.1), (120, 60, 0.2), plaza)
    roofs = [mat("ct_roof%d" % i, c, 0.8) for i, c in enumerate(("#b91c1c", "#9a3412", "#475569", "#1e3a8a",
                                                                  "#166534"))]
    walls = [mat("ct_wall%d" % i, c, 0.8) for i, c in enumerate(("#f9a8d4", "#fde68a", "#a7f3d0", "#bfdbfe",
                                                                  "#fed7aa", "#e5e7eb"))]
    for i in range(160):
        x, y = rng.uniform(-260, 260), rng.uniform(-40, 320)
        if abs(x) < 50 and y < 60:
            continue
        w, d, h = rng.uniform(8, 16), rng.uniform(8, 14), rng.uniform(8, 22)
        D.box((x, y, LOW + h / 2), (w, d, h), rng.choice(walls))
        D.box((x, y, LOW + h + 1.2), (w + 0.8, d + 0.8, 2.4), rng.choice(roofs))
    leaf, trunk = mat("ct_leaf", "#3fa548", 0.8), mat("ct_trunk", "#7a4a2c", 0.9)
    for i in range(140):
        x, y = rng.uniform(-300, 300), rng.uniform(-20, 360)
        s = rng.uniform(1.4, 2.4)
        D.cone((x, y, LOW), 0.5 * s, 0.4 * s, 3.2 * s, trunk, 6)
        D.cone((x, y, LOW + 3 * s), 2.8 * s, 0.6 * s, 3.4 * s, leaf, 9)
    D.build()
