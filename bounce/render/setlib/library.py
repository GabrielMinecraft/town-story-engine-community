"""library: a grand, spooky old library (saved set; metadata in library.json). From janivalajit-tech's fork (2026-12-25), for
mystery and horror: dark warm light, a red carpet, walls of real Roblox bookshelves, glowing lanterns.

Layout (studs, camera side is +y): a hall x -16..16, y -44..14, ceiling 26.
- Red carpet with gold edges down the middle (x -3..3), the stage at the front (y -8..8).
- Both side walls: real Roblox bookshelves (model 15077805709, 6 wide x 9 tall) stacked 2 high, with a gallery rail.
- Two blocks of free-standing shelves each side (aisles at y -6, -18, -30): hiding places for chases.
- Far end (y -44): a giant gold door with a 2x2 panel of 4 EMPTY slots (a lock puzzle) under an arch.
- Front-left: the librarian's round desk with a bell and a green lamp (desk top z 3.4 at (-7, 4)).
- Lanterns hang over the carpet every 10 studs (warm glow + light).
Walls, door wall and ceiling are cutaways, so every camera angle works.
"""
import math
import random

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat

X0, X1, Y0, Y1, H = -16.0, 16.0, -44.0, 14.0, 26.0
SHELF = "15077805709"          # real Roblox bookshelf (Creator Store), 6 x 2 x 9 studs


def _shelves_along(x, y0, y1, yaw, rows=2, rng=None):
    """A wall of bookshelves from y0 to y1 at x, `rows` high, facing yaw."""
    y = y0 + 3.0
    while y <= y1 - 3.0:
        for r in range(rows):
            K.place(SHELF, (x, y, r * 9.0), yaw=yaw, scale=1.0)
        y += 6.0


def _shelf_row(x0, x1, y, yaw):
    """A free-standing double row of shelves across x (back to back), facing +y and -y."""
    x = x0 + 3.0
    while x <= x1 - 3.0:
        K.place(SHELF, (x, y + 1.0, 0.0), yaw=180, occ=True)
        K.place(SHELF, (x, y - 1.0, 0.0), yaw=0, occ=True)
        x += 6.0


def build(rng, lk):
    rng = random.Random(1849)
    try:
        floor = _noise_mat("lb_floor", "#5a3a22", "#4a2f1b", scale=5.0, rough=0.55, bump=0.12)
    except Exception:
        floor = mat("lb_floor", "#5a3a22", 0.55)
    plane("lb_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)
    red, gold = mat("lb_carpet", "#b3121b", 0.9), mat("lb_gold", "#d4a017", 0.3)
    wall, trim = mat("lb_wall", "#3b2418", 0.8), mat("lb_trim", "#6b3f22", 0.6)

    F = Batch("lb_carpet")                                   # carpet + gold edges
    F.box((0, (Y0 + Y1) / 2, 0.04), (6.0, Y1 - Y0, 0.08), red)
    for sx in (-3.15, 3.15):
        F.box((sx, (Y0 + Y1) / 2, 0.06), (0.3, Y1 - Y0, 0.12), gold)
    F.build()

    def wall_group(name, centre, size, p, n, extra=None):
        B = Batch(name)
        B.box((centre[0], centre[1], H / 2), (size[0], size[1], H), wall)
        B.box((centre[0], centre[1], 18.6), (size[0] + 0.2, size[1] + 0.2, 0.6), trim)    # gallery rail line
        if extra:
            extra(B)
        objs = B.build()
        cutaway(objs, p, n)
        return objs

    wall_group("lb_left", (X0 - 0.5, (Y0 + Y1) / 2), (1.0, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("lb_right", (X1 + 0.5, (Y0 + Y1) / 2), (1.0, Y1 - Y0), (X1, 0, 0), (-1, 0, 0))
    wall_group("lb_front", (0, Y1 + 0.5), (X1 - X0, 1.0), (0, Y1, 0), (0, -1, 0))

    # the far wall with the giant gold door: frame, arch, 2 leaves and the 2x2 lock with 4 empty slots
    def door(B):
        y = Y0 + 0.6
        dark = mat("lb_door", "#2a1a10", 0.7)
        hole = mat("lb_slot", "#0b0705", 0.9)
        B.box((0, y + 0.2, 8.0), (12.0, 0.6, 16.0), dark)                      # door leaves
        B.box((0, y + 0.55, 8.0), (0.25, 0.3, 16.0), gold)                     # the seam
        for sx in (-6.4, 6.4):
            B.box((sx, y + 0.4, 8.5), (1.0, 1.2, 17.0), gold)                  # frame sides
        for k in range(9):                                                     # stepped arch
            a = math.pi * k / 8
            B.box((-6.4 * math.cos(a), y + 0.4, 17.0 + 3.0 * math.sin(a)), (1.6, 1.2, 1.0), gold)
        B.box((0, y + 0.8, 9.0), (5.2, 0.5, 5.2), gold)                        # the lock plate
        for (lx, lz) in ((-1.25, 10.25), (1.25, 10.25), (-1.25, 7.75), (1.25, 7.75)):
            B.box((lx, y + 1.0, lz), (1.9, 0.3, 1.9), hole)                    # 4 empty book slots
        B.box((0, y + 0.8, 13.2), (2.6, 0.5, 2.6), gold)                       # shackle of the padlock
        B.box((0, y + 1.0, 13.2), (1.4, 0.4, 1.4), mat("lb_door", "#2a1a10", 0.7))

    wall_group("lb_back", (0, Y0 - 0.5), (X1 - X0, 1.0), (0, Y0, 0), (0, 1, 0), door)

    # side walls of real Roblox bookshelves, two high, facing into the hall
    _shelves_along(X0 + 1.2, Y0 + 1, Y1 - 1, yaw=90)
    _shelves_along(X1 - 1.2, Y0 + 1, Y1 - 1, yaw=-90)
    x = X0 + 4.0                                     # the entrance wall too (reverse shots look this way)
    front = []
    while x <= X1 - 4.0:
        for r in range(2):
            front.append(K.place(SHELF, (x, Y1 - 1.2, r * 9.0), yaw=0))
        x += 6.0
    cutaway(front, (0, Y1 - 2.2, 0), (0, -1, 0))      # hidden like the front wall when the camera is behind them
    # free-standing stacks: aisles to hide in, both sides of the carpet, behind the stage
    for yy in (-14.0, -26.0, -36.0):
        _shelf_row(X0 + 3.0, -5.0, yy, 0)
        _shelf_row(5.0, X1 - 3.0, yy, 0)
    # shelves flanking the door
    for sx in (-10.5, 10.5):
        for r in range(2):
            K.place(SHELF, (sx, Y0 + 1.4, r * 9.0), yaw=180)

    # the librarian's round desk (front-left) with a bell and a green banker's lamp
    D = Batch("lb_desk")
    dw = mat("lb_deskwood", "#7a4a26", 0.5)
    D.cone((-7.0, 4.0, 0.0), 3.4, 3.4, 3.2, dw, sides=16)
    D.cone((-7.0, 4.0, 3.2), 3.7, 3.7, 0.25, mat("lb_desktop", "#4a2a14", 0.4), sides=16)
    D.cone((-6.0, 3.4, 3.45), 0.45, 0.1, 0.55, gold, sides=10)                 # the bell
    D.box((-8.2, 4.6, 3.6), (0.2, 0.2, 1.4), gold)                             # lamp stem
    D.box((-8.2, 4.6, 4.4), (1.4, 0.7, 0.5), mat("lb_lampshade", "#166534", 0.35))
    for k in range(5):                                                         # a stack of books
        D.box((-5.6, 5.2, 3.55 + 0.32 * k), (1.3, 0.9, 0.3),
              mat("lb_book%d" % k, ("#7f1d1d", "#1e3a8a", "#14532d", "#78350f", "#4c1d95")[k], 0.6), yaw=rng.uniform(-15, 15))
    D.build()
    S.point((-8.2, 4.6, 4.0), "#ffe4a0", 140.0, 0.3)

    # hanging lanterns over the carpet: warm glow (bloom) + light, the only strong light in the room
    L = Batch("lb_lanterns")
    for y in range(10, int(Y0), -10):
        L.box((0, y, H - 3.0), (0.12, 0.12, 6.0), mat("lb_chain", "#111111", 0.5))
        L.box((0, y, H - 6.6), (1.4, 1.4, 1.6), mat("lb_lantern", "#2b1a0e", 0.5))
        L.box((0, y, H - 6.6), (1.0, 1.6, 1.0), emit_mat("lb_flame", "#ffcf7a", 12.0))
        L.box((0, y, H - 6.6), (1.6, 1.0, 1.0), emit_mat("lb_flame", "#ffcf7a", 12.0))
        S.point((0, y, H - 7.2), "#ffbf6a", 2600.0, 0.8)
    L.build(shadows=False)
    # wall sconces between shelf stacks (small glows along the sides)
    for y in range(6, int(Y0), -12):
        for sx in (X0 + 0.6, X1 - 0.6):
            B = Batch("lb_sconce")
            B.box((sx, y, 19.6), (0.5, 0.5, 0.9), emit_mat("lb_sconce", "#ffd48a", 10.0))
            B.build(shadows=False)
            S.point((sx + (1.0 if sx < 0 else -1.0), y, 19.4), "#ffbf6a", 260.0, 0.4)

    C = Batch("lb_ceiling")
    C.box((0, (Y0 + Y1) / 2, H + 0.3), (X1 - X0 + 40, Y1 - Y0 + 40, 0.6), mat("lb_ceiling", "#24160e", 0.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, 0.0, H - 0.6), (14.0, 20.0), 220.0, "#ffd9b0", shadow=False)   # soft fill so faces read
