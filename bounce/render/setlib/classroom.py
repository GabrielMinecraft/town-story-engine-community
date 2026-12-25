"""classroom: indoor school classroom (saved set; metadata in classroom.json).

Green chalkboard + teacher's podium/desk at the back (y -11), student desks on the sides/back,
bright windows on screen-left, lockers/bookshelf on screen-right. All walls and ceiling are cutaways.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway


def build(rng, lk):
    X0, X1, Y0, Y1, H = -15.0, 15.0, -12.0, 14.0, 11.0
    floor = _noise_mat("cr_floor", "#c69258", "#b37f46", scale=6.0, rough=0.45, bump=0.08, detail=2)
    plane("cr_floor", X0 - 20, Y0 - 20, X1 + 20, Y1 + 20, 0.0, floor)

    wall = mat("cr_wall", "#f2ead8", 0.85)
    wain = mat("cr_wain", "#5d7a6e", 0.65)
    trim = mat("cr_trim", "#fffaf0", 0.5)
    sky = emit_mat("cr_window", "#d8ecff", 1.8)
    board = mat("cr_board", "#1f4d36", 0.7)
    chalk_frame = mat("cr_cframe", "#8c5a32", 0.55)
    wood = mat("cr_wood", "#b87b44", 0.55)
    metal = mat("cr_metal", "#4b5563", 0.35)
    chair_c = mat("cr_chair", "#355c7d", 0.55)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 2.0), (size[0], size[1], 4.0), wain)
        B.box((cx, cy, 4.0 + (H - 4.0) / 2), (size[0], size[1], H - 4.0), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        # Chalkboard + tray
        B.box((0.0, Y0 + 0.35, 6.2), (14.5, 0.25, 5.2), chalk_frame)
        B.box((0.0, Y0 + 0.48, 6.2), (13.8, 0.12, 4.6), board)
        B.box((0.0, Y0 + 0.65, 3.7), (14.5, 0.45, 0.25), chalk_frame)
        # Clock above chalkboard
        B.cone((0.0, Y0 + 0.4, 9.7), 0.9, 0.9, 0.2, trim, sides=20)
        B.box((0.0, Y0 + 0.55, 9.7), (0.08, 0.08, 0.55), metal)
        B.box((0.2, Y0 + 0.55, 9.7), (0.4, 0.08, 0.08), metal)
        # Side posters
        for sx, col in ((-10.5, "#e76f51"), (10.5, "#2a9d8f")):
            B.box((sx, Y0 + 0.35, 6.5), (3.4, 0.15, 4.2), trim)
            B.box((sx, Y0 + 0.43, 6.5), (3.0, 0.1, 3.8), mat("cr_post_" + col, col, 0.7))

    def left(B):
        for y in (-5.0, 2.0, 9.0):
            B.box((X0 + 0.3, y, 6.2), (0.25, 4.8, 4.8), trim)
            B.box((X0 + 0.42, y, 6.2), (0.12, 4.2, 4.2), sky)
            B.box((X0 + 0.48, y, 6.2), (0.08, 0.2, 4.2), trim)

    def right(B):
        # Classroom bookshelf along right wall
        B.box((X1 - 1.0, 1.0, 3.2), (1.8, 12.0, 6.4), wood)
        book_cols = [mat("cr_bk%d" % i, c, 0.7) for i, c in enumerate(("#c0392b", "#2980b9", "#f39c12", "#27ae60"))]
        for row in (1.6, 3.4, 5.2):
            for k in range(10):
                B.box((X1 - 1.0, -4.0 + k * 1.1, row), (1.2, 0.65, 1.1), book_cols[k % 4])

    wall_group("cr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("cr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("cr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), left)
    wall_group("cr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), right)

    # Teacher desk (back-right) + student desks (flanking the center stage so actors stay clear)
    D = Batch("cr_desks")
    D.box((5.8, -8.5, 2.4), (5.0, 2.4, 0.3), wood)
    for dx in (-2.2, 2.2):
        for dy in (-0.9, 0.9):
            D.box((5.8 + dx, -8.5 + dy, 1.15), (0.3, 0.3, 2.3), metal)

    for sx in (-10.0, -5.0, 5.0, 10.0):
        for sy in (5.5, 10.0):
            D.box((sx, sy, 2.2), (3.0, 2.0, 0.25), wood)
            for lx in (-1.2, 1.2):
                for ly in (-0.8, 0.8):
                    D.box((sx + lx, sy + ly, 1.05), (0.2, 0.2, 2.1), metal)
            D.box((sx, sy + 1.8, 1.3), (1.6, 1.4, 0.22), chair_c)
            D.box((sx, sy + 2.45, 2.2), (1.6, 0.22, 1.8), chair_c)
    D.build()

    C = Batch("cr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 40, Y1 - Y0 + 40, 0.4), mat("cr_ceil", "#faf7f0", 0.85))
    for y in (-4.0, 5.0):
        C.box((0.0, y, H - 0.15), (10.0, 1.2, 0.2), emit_mat("cr_lamp", "#fff8e8", 3.5))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, 0.0, H - 0.5), (10.0, 12.0), 1100.0, "#fff6e6", shadow=True, square=False)
    K.area_light((X0 + 1.0, 1.0, 6.0), (14.0, 5.0), 550.0, "#d8ecff", shadow=False, rot=(math.radians(90), 0, math.radians(-90)))
