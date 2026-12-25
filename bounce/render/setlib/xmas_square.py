"""xmas_square: a small snowy town square on Christmas Eve (saved set; metadata in xmas_square.json).

Actors stand on the snowy square around the origin. Behind them (-y) is the town's Naughty List board: two posts,
a big parchment panel (front at y = -6.6, panel from z 2.2 to 9.6) with "NAUGHTY LIST" across the top. Names go
on it as signs with "pos": [x, -6.3, z] (rows at z ~7.6, 6.4, 5.2). A big decorated tree stands back-left, a clock
tower back-right (hands at 12), houses with glowing windows and string lights ring the square, snowmen and lamp
posts stand at the sides. Best with the "night" look; "blackout" is the same square with the lights gone out.
The +y side (camera side) stays open.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane

BOARD_Y = -7.0


def build(rng, lk):
    snow = _noise_mat("xs_snow", "#e6eefc", "#ffffff", scale=10.0, rough=0.55, bump=0.25, detail=5)
    plane("snow", -900, -900, 900, 900, 0.0, snow)
    path = _noise_mat("xs_path", "#c4cfe2", "#d6e0ef", scale=30.0, rough=0.7, bump=0.15)
    wood, dwood = mat("xs_wood", "#7a4a2c", 0.6), mat("xs_dwood", "#5a3520", 0.7)
    parch = _noise_mat("xs_parch", "#efe0b8", "#dcc690", scale=6.0, rough=0.8, bump=0.1)
    snowcap = mat("xs_snowcap", "#f7fbff", 0.5)
    win = emit_mat("xs_window", "#ffcf73", 2.4)
    bulbs = [emit_mat("xs_bulb_r", "#ff3b3b", 4.0), emit_mat("xs_bulb_g", "#3bff6a", 4.0),
             emit_mat("xs_bulb_b", "#4aa8ff", 4.0), emit_mat("xs_bulb_y", "#ffd23f", 4.0)]
    walls = [mat("xs_w1", "#b8433a", 0.7), mat("xs_w2", "#3f6e9e", 0.7), mat("xs_w3", "#4f8a5b", 0.7),
             mat("xs_w4", "#c9a25a", 0.7), mat("xs_w5", "#8e5aa8", 0.7)]
    roofm = mat("xs_roof", "#3a2a24", 0.7)
    stone = mat("xs_stone", "#8d8f99", 0.8)
    face = emit_mat("xs_clock", "#fff4d6", 1.6)
    black = mat("xs_black", "#1a1a1a", 0.6)
    coal = mat("xs_coal", "#151515", 0.6)
    carrot = mat("xs_carrot", "#ff7a1a", 0.5)
    scarf = mat("xs_scarf", "#d8262c", 0.6)
    sball = mat("xs_sball", "#f4f8ff", 0.6)

    G = Batch("xs_ground")
    G.box((0, -2.0, 0.04), (40.0, 18.0, 0.08), path)
    G.build()

    B, L = Batch("xs_build"), Batch("xs_lights")

    # the Naughty List board
    for sx in (-1, 1):
        B.box((sx * 5.3, BOARD_Y, 5.2), (0.8, 0.8, 10.4), dwood)
    B.box((0, BOARD_Y, 6.0), (10.4, 0.5, 8.2), wood)             # frame
    B.box((0, BOARD_Y + 0.3, 5.9), (9.4, 0.12, 7.4), parch)       # parchment (front at y ~ -6.6)
    B.box((0, BOARD_Y, 10.4), (11.4, 1.2, 0.5), dwood)            # little roof
    B.box((0, BOARD_Y, 10.75), (11.6, 1.4, 0.25), snowcap)
    for k in range(10):                                           # string lights on the board's roof edge
        L.box((-5.0 + k * 1.1, BOARD_Y + 0.65, 10.05), (0.28, 0.28, 0.35), bulbs[k % 4])
    K.text("NAUGHTY LIST", (0, BOARD_Y + 0.42, 8.85), 1.05, "#c0161c")

    # clock tower back-right, hands at twelve
    CX, CY = 15.0, -14.0
    B.box((CX, CY, 9.0), (5.0, 5.0, 18.0), stone)
    B.box((CX, CY, 18.6), (6.0, 6.0, 1.2), roofm)
    L.cone((CX, CY, 19.2), 4.2, 0.0, 4.5, roofm, sides=4, rot=math.pi / 4)
    B.box((CX, CY + 2.55, 14.0), (3.6, 0.15, 3.6), face)
    B.box((CX, CY + 2.7, 14.7), (0.3, 0.1, 1.5), black)           # minute hand
    B.box((CX + 0.05, CY + 2.72, 14.5), (0.4, 0.1, 1.0), black)   # hour hand
    B.box((CX, CY + 2.7, 14.0), (0.5, 0.12, 0.5), black)

    # houses around the square: glowing windows, snowy roofs, string lights along the eaves
    def house(x, y, w, d, h, wall, yaw_front=1):
        B.box((x, y, h / 2), (w, d, h), wall)
        B.box((x, y, h + 0.4), (w + 1.0, d + 1.0, 0.8), roofm)
        B.box((x, y, h + 0.9), (w + 1.2, d + 1.2, 0.4), snowcap)
        fy = y + yaw_front * (d / 2 + 0.06)
        for k in (-1, 1):
            B.box((x + k * w / 4, fy, h * 0.55), (w / 5, 0.1, h / 4), win)
        B.box((x, fy, 1.6), (w / 6, 0.12, 3.2), dwood)
        n = int(w / 1.2)
        for k in range(n):
            L.box((x - w / 2 + 0.6 + k * (w / n), fy + yaw_front * 0.55, h - 0.1), (0.3, 0.3, 0.35), bulbs[k % 4])

    for k, (x, y, w, h) in enumerate(((-34, -22, 12, 9), (-20, -26, 11, 11), (-4, -30, 13, 10),
                                      (30, -24, 12, 10), (44, -16, 10, 8), (-46, -14, 10, 9))):
        house(x, y, w, 9, h, walls[k % len(walls)])
    for k, (x, y) in enumerate(((-56, 14), (58, 16), (-70, -2), (72, 0))):
        house(x, y, 12, 9, 9, walls[(k + 2) % len(walls)])

    # blocky snowmen at the sides
    def snowman(x, y, yaw=0.0):
        B.box((x, y, 1.1), (2.2, 2.2, 2.2), sball, yaw=yaw)
        B.box((x, y, 3.0), (1.6, 1.6, 1.6), sball, yaw=yaw)
        B.box((x, y, 4.4), (1.2, 1.2, 1.2), sball, yaw=yaw)
        B.box((x, y, 3.85), (1.75, 1.75, 0.3), scarf, yaw=yaw)
        B.box((x, y, 5.2), (1.0, 1.0, 0.4), coal, yaw=yaw)
        B.box((x, y, 5.6), (0.7, 0.7, 0.8), coal, yaw=yaw)
        a = math.radians(yaw)
        fx, fy = -math.sin(a), math.cos(a)
        B.box((x + fx * 0.75, y + fy * 0.75, 4.35), (0.22, 0.6, 0.22), carrot, yaw=yaw)
        for s in (-1, 1):
            B.box((x + fx * 0.62 + s * 0.28 * fy, y + fy * 0.62 - s * 0.28 * fx, 4.65), (0.18, 0.12, 0.18),
                  coal, yaw=yaw)
    snowman(-12.0, -3.0, 20.0)
    snowman(11.0, -4.0, -25.0)
    snowman(-24.0, -12.0, 10.0)

    B.build()
    L.build(shadows=False)

    # big decorated tree back-left, lamps, pines all around (clear of the camera lane)
    K.place("16638069675", (-15.0, -12.0, 0.0), yaw=0, scale=0.7)
    for x in (-16.0, 17.0):
        K.place("lamp", (x, 4.0, 0.05), yaw=180, scale=0.9, occ=True)
    for i in range(60):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(38, 140)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > -4 and abs(x) < 30 + 0.3 * max(y, 0):
            continue
        K.place("2620742046", (x, y, 0.0), yaw=rng.uniform(0, 360), scale=rng.uniform(0.35, 0.6),
                shadows=r < 70, occ=r < 80)
    S.point((0.0, -3.0, 8.0), "#ffd9a0", energy=700.0, radius=1.5)          # warm light on the board
    S.point((-15.0, -8.0, 6.0), "#ffcf73", energy=300.0, radius=1.0)
