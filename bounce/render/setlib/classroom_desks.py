"""classroom_desks: a school classroom (saved set; metadata in classroom_desks.json).

Student desks with attached chairs face the camera side (+y) in two rows on each side of a centre aisle (seats
desk1-8); the green chalkboard ("TEST ON FRIDAY!") and the teacher's desk are on the front wall (y 11, seen in
reverse shots). Back wall: cork board with papers, alphabet strip, clock, cubbies with coloured bins. Left wall:
three windows with blinds. Right wall: the door and posters. Indoor: every wall and the ceiling are cutaways.
Built for more realistic school scenes.
From risstxx8-hue's fork (2026-12-13).
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, occluder

X0, X1, Y0, Y1, H = -16.0, 16.0, -13.0, 11.0, 12.0
DESK_X = (-11.0, -5.5, 5.5, 11.0)
CHAIR_Y = (-2.8, -7.8)


def build(rng, lk):
    floor = K.checker_mat("cl_floor", "#e9e4d8", "#c9d3e3", 2.5, rough=0.25)
    plane("cl_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)
    wall, low = mat("cl_wall", "#f4ecd8", 0.8), mat("cl_low", "#5b8db8", 0.6)
    trim = mat("cl_trim", "#ffffff", 0.5)
    sky = emit_mat("cl_window", "#cfeaff", 1.7)
    cols = [mat("cl_poster_" + c[1:], c, 0.6) for c in
            ("#f87171", "#fbbf24", "#34d399", "#60a5fa", "#c084fc", "#f472b6", "#fb923c", "#ffffff")]

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.6), (size[0], size[1], 3.2), low)
        B.box((cx, cy, 3.2 + (H - 3.2) / 2), (size[0], size[1], H - 3.2), wall)
        B.box((cx, cy, 3.25), (size[0] + 0.02, size[1] + 0.02, 0.2), trim)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        y = Y0 + 0.3
        B.box((-5.0, y, 6.4), (12.0, 0.2, 4.6), mat("cl_cork", "#b98a5a", 0.9))              # cork board
        B.box((-5.0, y - 0.05, 6.4), (12.6, 0.15, 5.2), mat("cl_frame", "#7a4a26", 0.5))
        for k in range(9):
            B.box((-10.0 + k * 1.25 + rng.uniform(-0.2, 0.2), y + 0.15, 6.4 + rng.uniform(-1.4, 1.4)),
                  (1.0, 0.05, 1.3), rng.choice(cols))
        for k in range(13):                                                                    # alphabet strip
            B.box((-15.0 + k * 2.4, y + 0.1, 9.6), (2.1, 0.06, 1.0), cols[k % 7])
            B.box((-15.0 + k * 2.4, y + 0.15, 9.6), (0.6, 0.04, 0.6), trim)
        for k in range(10):                                                                    # cubbies
            x = 4.0 + k * 1.15
            B.box((x, y + 0.7, 1.6), (1.05, 1.4, 3.0), mat("cl_cubby", "#e7d3b0", 0.7))
            for z in (0.8, 2.3):
                B.box((x, y + 1.3, z), (0.85, 0.5, 0.9), cols[(k + int(z)) % 7])
        K.posters(B, rng, 5.0, 15.0, y + 0.05, 5.0, 8.2, 1, cols, every=(3.2, 4.0))

    def left(B):                                                                               # windows + blinds
        for y in (-8.0, -1.0, 6.0):
            B.box((X0 + 0.3, y, 6.4), (0.2, 5.4, 5.2), trim)
            B.box((X0 + 0.42, y, 6.4), (0.1, 4.8, 4.6), sky)
            for k in range(6):
                B.box((X0 + 0.55, y, 8.4 - k * 0.55), (0.05, 4.8, 0.12), mat("cl_blind", "#f8fafc", 0.6))

    def right(B):                                                                              # door + posters
        B.box((X1 - 0.3, 6.0, 4.5), (0.2, 5.4, 9.0), trim)
        B.box((X1 - 0.42, 6.0, 4.3), (0.18, 4.4, 8.4), mat("cl_door", "#b9773f", 0.55))
        B.box((X1 - 0.55, 5.2, 6.2), (0.06, 1.4, 2.4), mat("cl_door_glass", "#bfe3ff", 0.1, emit=0.4))
        B.box((X1 - 0.6, 7.6, 4.1), (0.2, 0.5, 0.18), mat("cl_handle", "#cbd5e1", 0.3))
        for (y, z, c) in ((-3.0, 6.5, 2), (-8.0, 6.0, 4), (-0.5, 7.4, 5)):
            B.box((X1 - 0.3, y, z), (0.08, 2.8, 3.4), cols[c])
            B.box((X1 - 0.36, y, z + 0.3), (0.05, 1.6, 1.4), cols[(c + 3) % 8])

    def front(B):                                                                              # chalkboard wall
        y = Y1 - 0.3
        B.box((-2.0, y, 6.0), (18.0, 0.2, 5.6), mat("cl_board_frame", "#8b5e3c", 0.6))
        B.box((-2.0, y - 0.12, 6.0), (17.2, 0.1, 4.8), mat("cl_board", "#2f5d46", 0.9))
        B.box((-2.0, y - 0.45, 3.25), (17.2, 0.8, 0.15), mat("cl_tray", "#8b5e3c", 0.6))
        for k in range(4):
            B.box((-8.0 + k * 1.1, y - 0.55, 3.4), (0.7, 0.15, 0.15), trim)
        B.box((10.5, y, 8.5), (2.6, 0.2, 2.0), cols[1])

    wall_group("cl_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("cl_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0), front)
    wall_group("cl_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), left)
    wall_group("cl_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), right)
    chalk = K.text("TEST ON FRIDAY!", (-2.0, Y1 - 0.5, 7.0), 1.6, "#f8fafc", rot=(math.radians(90), 0, 0), emit=0.6)
    chalk2 = K.text("2 + 2 = 4", (-2.0, Y1 - 0.5, 4.8), 1.1, "#fde68a", rot=(math.radians(90), 0, 0), emit=0.5)
    cutaway([chalk, chalk2], (0, Y1, 0), (0, -1, 0))
    K.place("clock", (0.0, Y0 + 0.4, 9.3), yaw=0, scale=0.8)

    # student desks (chairs face +y, the desk top in front of the sitter)
    top, leg = mat("cl_desk_top", "#d9a066", 0.45), mat("cl_desk_leg", "#64748b", 0.35)
    seat = mat("cl_seat", "#2563eb", 0.5)
    for x in DESK_X:
        for cy in CHAIR_Y:
            D = Batch("cl_desk")
            dy = cy + 1.9
            D.box((x, dy, 2.95), (3.4, 2.2, 0.22), top)
            for sx in (-1.4, 1.4):
                D.box((x + sx, dy, 1.45), (0.18, 0.18, 2.9), leg)
            D.box((x, dy + 0.7, 2.3), (3.0, 0.8, 0.12), leg)                     # book shelf under the top
            D.box((x, cy, 1.45), (2.0, 2.0, 0.2), seat)
            D.box((x, cy - 0.95, 2.8), (2.0, 0.2, 2.4), seat)
            for sx in (-0.85, 0.85):
                for sy in (-0.85, 0.85):
                    D.box((x + sx, cy + sy, 0.7), (0.14, 0.14, 1.4), leg)
            if rng.random() < 0.6:
                D.box((x + rng.uniform(-0.8, 0.8), dy, 3.12), (1.2, 0.9, 0.12), rng.choice(cols))   # a book
            occluder(D.build())
    T = Batch("cl_teacher_desk")                                               # teacher's desk near the board
    T.box((9.5, 7.2, 2.9), (6.0, 2.8, 0.3), mat("cl_tdesk", "#7a4a26", 0.45))
    T.box((9.5, 7.2, 1.4), (5.6, 2.4, 2.7), mat("cl_tdesk_body", "#8b5a2b", 0.5))
    T.cone((7.6, 7.2, 3.05), 0.45, 0.4, 0.8, mat("cl_cup", "#ef4444", 0.4), 10)
    T.box((10.8, 7.2, 3.25), (1.6, 1.2, 0.4), mat("cl_papers", "#f8fafc", 0.7))
    T.cone((12.0, 7.0, 3.05), 0.55, 0.0, 0.7, mat("cl_apple", "#dc2626", 0.4), 10)
    occluder(T.build())

    C = Batch("cl_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("cl_ceiling", "#f1f5f9", 0.8))
    for x in (-7.0, 7.0):
        for y in (-6.0, 3.0):
            C.box((x, y, H - 0.12), (5.0, 2.0, 0.2), emit_mat("cl_panel", "#f8fbff", 1.6))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -1.5, H - 0.4), (14.0, 12.0), 1150.0, "#f6fbff", shadow=True)
    K.area_light((X0 + 1.0, -1.0, 6.4), (18.0, 5.0), 400.0, "#dcefff", shadow=False, rot=(0, math.radians(90), 0))
