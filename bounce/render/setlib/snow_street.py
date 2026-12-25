"""snow_street: a snowed-in neighborhood street (saved set; metadata in snow_street.json).

Actors stand on the snowy street around the origin. Behind them (-y) a row of houses with glowing windows, snowy
roofs, porches and front doors faces the camera (fronts at y ~ -9.5); deep snow banks line the street, and the
front yards are full of snowmen with colourful scarves. Back-right stands the school,
snowed in, with a "SCHOOL CLOSED" sign (sign front at x ~ 22, y ~ -9.3, z 3.2). Lamp posts and snowy pines.
Use "dusk" for the last light before dark, "night" after. The +y side (camera side) stays open.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane

SNOWMEN = ((-15.0, -6.0, 15.0, "#3b82f6"), (-8.5, -7.0, -10.0, "#22c55e"), (8.0, -6.5, 12.0, "#a855f7"),
           (-27.0, -7.0, 5.0, "#f59e0b"), (31.0, -6.0, -15.0, "#ec4899"), (-38.0, -6.5, 20.0, "#14b8a6"))


def build(rng, lk):
    snow = _noise_mat("ss_snow", "#e6eefc", "#ffffff", scale=10.0, rough=0.55, bump=0.25, detail=5)
    plane("snow", -900, -900, 900, 900, 0.0, snow)
    road = _noise_mat("ss_road", "#c4cfe2", "#d6e0ef", scale=30.0, rough=0.7, bump=0.15)
    wood, dwood = mat("ss_wood", "#7a4a2c", 0.6), mat("ss_dwood", "#5a3520", 0.7)
    snowcap = mat("ss_snowcap", "#f7fbff", 0.5)
    win = emit_mat("ss_window", "#ffcf73", 2.4)
    walls = [mat("ss_w1", "#b8433a", 0.7), mat("ss_w2", "#3f6e9e", 0.7), mat("ss_w3", "#4f8a5b", 0.7),
             mat("ss_w4", "#c9a25a", 0.7), mat("ss_w5", "#8e5aa8", 0.7), mat("ss_w6", "#d9d4c7", 0.7)]
    roofm = mat("ss_roof", "#3a2a24", 0.7)
    brick = mat("ss_brick", "#a5523c", 0.8)
    coal = mat("ss_coal", "#151515", 0.6)
    carrot = mat("ss_carrot", "#ff7a1a", 0.5)
    sball = mat("ss_sball", "#f4f8ff", 0.6)
    bank = mat("ss_bank", "#f2f6ff", 0.6)

    G = Batch("ss_ground")
    G.box((0, 0.5, 0.04), (300.0, 9.0, 0.08), road)              # the plowed street
    G.build()

    B = Batch("ss_build")
    # snow banks along both sides of the street (back bank low so it never hides actors' feet in a wide)
    for x in range(-60, 61, 6):
        B.box((x + rng.uniform(-1, 1), -4.6, 0.35), (6.5, 1.6, 0.7 + rng.uniform(0, 0.3)), bank)
    # houses facing the street
    def house(x, y, w, d, h, wall):
        B.box((x, y, h / 2), (w, d, h), wall)
        B.box((x, y, h + 0.4), (w + 1.0, d + 1.0, 0.8), roofm)
        B.box((x, y, h + 0.95), (w + 1.2, d + 1.2, 0.5), snowcap)
        fy = y + d / 2 + 0.06
        for k in (-1, 1):
            B.box((x + k * w / 4, fy, h * 0.6), (w / 5, 0.1, h / 4), win)
        B.box((x, fy, 1.7), (w / 6, 0.12, 3.4), dwood)               # front door
        B.box((x, fy + 1.0, 0.25), (w / 3, 2.0, 0.5), wood)          # porch step
        B.box((x, fy + 1.0, 0.55), (w / 3 + 0.2, 2.2, 0.12), snowcap)
    for k, (x, w, h) in enumerate(((-36, 12, 9), (-20, 11, 10), (-5, 12, 9), (10, 11, 10), (48, 12, 9), (-52, 11, 9))):
        house(x, -14.0, w, 9, h, walls[k % len(walls)])
    # the school, snowed in, back-right
    SX, SY = 27.0, -16.0
    B.box((SX, SY, 6.0), (18.0, 12.0, 12.0), brick)
    B.box((SX, SY, 12.3), (19.0, 13.0, 0.6), snowcap)
    for k in range(-2, 3):
        B.box((SX + k * 3.4, SY + 6.05, 8.5), (2.2, 0.1, 2.2), emit_mat("ss_schoolwin", "#3a4a66", 0.2))
    B.box((SX, SY + 6.05, 2.4), (4.0, 0.12, 4.8), mat("ss_schooldoor", "#2a3550", 0.6))
    B.box((SX, SY + 7.0, 1.6), (18.0, 2.0, 3.2), bank)               # snow drift buried the door
    B.box((22.0, -9.5, 3.2), (6.2, 0.3, 1.8), mat("ss_signboard", "#f5f5f4", 0.5))
    for sx in (-1, 1):
        B.box((22.0 + sx * 2.8, -9.6, 1.5), (0.3, 0.3, 3.0), dwood)
    K.text("SCHOOL CLOSED", (22.0, -9.3, 3.0), 0.75, "#c0161c")
    K.text("SCHOOL", (SX, SY + 6.15, 11.0), 1.3, "#f7fbff")

    # snowmen in the yards, each with a different scarf (they used to be people)
    def snowman(x, y, yaw, scarf_col):
        scarf = mat("ss_scarf_" + scarf_col[1:], scarf_col, 0.6)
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
    for (x, y, yaw, c) in SNOWMEN:
        snowman(x, y, yaw, c)
    B.build()

    for x in (-17.0, 17.0):
        K.place("lamp", (x, -3.0, 0.05), yaw=180, scale=0.9, occ=True)
    for i in range(70):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(30, 140)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > -22 and abs(x) < 70:
            continue
        K.place("2620742046", (x, y, 0.0), yaw=rng.uniform(0, 360), scale=rng.uniform(0.35, 0.6),
                shadows=r < 70, occ=r < 80)
    S.point((-17.0, -3.0, 7.0), "#ffcf73", energy=400.0, radius=1.0)
    S.point((17.0, -3.0, 7.0), "#ffcf73", energy=400.0, radius=1.0)
