"""plank_fence: Mayor Plank's yard and his endless fence (I'm BOARD, 2026-12-14; metadata in plank_fence.json).

A sunny green yard; the fence runs along y -6 behind the actors from far screen-right (x -300) to x 14, turns the
corner and runs off toward the horizon (x 14, y -6 .. -300) over the rolling grass. Every plank is a person who said
"I'm bored": the near ones (x -16..14) have worried little faces, one in five sad. A gap is left at x 0 (between two
posts) for a plank creature to stand in ("board:plank:mustache" at (0, -6, 0), yaw 0). Plank's house sits
screen-right behind the fence; a wheelbarrow of fresh boards by the corner. Cameras behind the fence (-y) see
only plank backs: shoot from +y. To see the fence run to the horizon, shoot from screen-right (az about -40..-60).
"""
import math

import proplib
import creatures
import sets_school as K
from sets import Batch, mat, _noise_mat, plane, grass_mat

FENCE_Y, CORNER_X, GAP_X = -6.0, 14.0, 0.0
PITCH = 1.12                                   # plank spacing


def build(rng, lk):
    plane("pf_grass", -500, -500, 500, 500, 0.0, grass_mat("pf_grass"))
    dirt = _noise_mat("pf_path", "#b89f7d", "#9e8564", scale=8.0, rough=0.9, bump=0.15)
    plank_c, rail_c, post_c = mat("pf_plank", "#b08355", 0.8), mat("pf_rail", "#8a6038", 0.8), mat("pf_post", "#6b4a2c", 0.8)
    hill = mat("pf_hill", "#5aa047", 0.9)

    G = Batch("pf_ground")
    G.box((0.0, 4.0, 0.02), (5.0, 30.0, 0.04), dirt)                            # path up to the fence
    G.build()

    # far planks: plain (one merged mesh); near planks get faces (creature boards)
    F = Batch("pf_fence")
    x = -300.0
    while x <= CORNER_X:
        if abs(x - GAP_X) > PITCH * 0.6 and not (-16.0 <= x <= CORNER_X - 0.5):
            F.box((x, FENCE_Y, 1.8), (1.0, 0.24, 3.6), plank_c)
        x += PITCH
    y = FENCE_Y - PITCH
    while y >= -300.0:                                                           # the run to the horizon
        F.box((CORNER_X, y, 1.8), (0.24, 1.0, 3.6), plank_c)
        y -= PITCH
    for z in (0.9, 2.7):                                                         # rails behind the planks
        F.box(((-300.0 + CORNER_X) / 2, FENCE_Y - 0.25, z), (CORNER_X + 300.0, 0.2, 0.3), rail_c)
        F.box((CORNER_X + 0.25, (FENCE_Y - 300.0) / 2, z), (0.2, 300.0, 0.3), rail_c)
    for px in [p for p in range(-300, 15, 8)]:
        F.box((px, FENCE_Y - 0.45, 2.0), (0.5, 0.5, 4.0), post_c)
    for py in range(-14, -301, -8):
        F.box((CORNER_X + 0.45, py, 2.0), (0.5, 0.5, 4.0), post_c)
    F.build()
    x = -16.0 + 0.0
    i = 0
    while x <= CORNER_X - 0.5:
        if abs(x - GAP_X) > PITCH * 0.6:
            k = proplib.Kit("pf_face_plank")
            creatures.board(k, kind="plank", sad=(i % 5 == 2))
            k.root.location = (x, FENCE_Y, 0.0)
            k.root.rotation_euler = (0, 0, math.radians(rng.uniform(-2, 2)))
            i += 1
        x += PITCH

    H = Batch("pf_hills")                                                        # rolling hills the fence climbs
    for (hx, hy, r, h) in ((40.0, -120.0, 60.0, 10.0), (-30.0, -160.0, 80.0, 14.0), (90.0, -220.0, 90.0, 18.0),
                           (-120.0, -110.0, 70.0, 9.0)):
        H.cone((hx, hy, -0.5), r, r * 0.35, h, hill, sides=16)
    H.build()

    K.place(K.M["houses"][2], (-36.0, -28.0, 0.0), yaw=160, scale=1.0)            # Plank's house (screen-right)
    for (x, y, s) in ((-52.0, -16.0, 1.1), (30.0, 12.0, 0.9), (-24.0, 14.0, 1.0)):
        K.place("17280628013", (x, y, 0.0), yaw=rng.uniform(0, 360), scale=s, occ=True)
    for x in (-10.0, 8.0):
        K.place("bush", (x, FENCE_Y + 1.6, 0.0), yaw=rng.uniform(0, 360), scale=0.7, occ=True)
    # a wheelbarrow of fresh boards by the corner
    wb = proplib.Kit("pf_barrow")
    wb.box((2.4, 1.6, 0.8), (10.0, -2.5, 1.2), "#4b5563", bevel=0.12)
    wb.cyl(0.45, 0.25, (11.4, -2.5, 0.45), "#111318", rot=(0, 90, 90))
    for sx in (-1, 1):
        wb.box((2.2, 0.12, 0.12), (8.4, -2.5 + sx * 0.6, 1.3), "#6b4a2c", rot=(0, 15, 0))
    for j, kind in enumerate(("surf", "plank", "snow")):
        sub = proplib.Kit("pf_barrow_" + kind)
        creatures.board(sub, kind=kind, flat=True, sad=True)
        sub.root.parent = wb.root
        sub.root.location = (10.0 + (j - 1) * 0.3, -2.5 - (j - 1) * 0.1, 1.55 + j * 0.25)
        sub.root.rotation_euler = (0, 0, math.radians(80 + j * 15))
