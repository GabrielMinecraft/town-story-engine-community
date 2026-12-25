"""mansion: a huge white mansion on a hilltop lawn (saved set; metadata in mansion.json). From philmmmm-maker's fork (2026-12-25).

Actors on the front path around the origin, looking up at the mansion behind them (-y): three storeys, columns,
gold door, rows of warm windows, hedges, lamps and a fountain. A tiny roofless wooden shack stands far off on
screen-left at (-110, 6) for a "the mansion at home" reveal shot (spot shot on {"x": -110, "y": 6}).
"""
import math

import sets as S
from sets import Batch, mat, emit_mat, plane, grass_mat, concrete_mat, lowpoly_pine, _noise_mat


def shack(B, x, y):
    """A tiny sad wooden shack: 10 x 8, walls 6 high, NO roof, a crooked door."""
    wood = _noise_mat("shack_wood", "#8a6a4a", "#76583c", scale=8.0, rough=0.9, bump=0.3, detail=2)
    dark = mat("shack_dark", "#3a2a1c", 0.9)
    W, D, H = 10.0, 8.0, 6.0
    B.box((x, y - D / 2, H / 2), (W, 0.5, H), wood)
    B.box((x - W / 2, y, H / 2), (0.5, D, H), wood)
    B.box((x + W / 2, y, H / 2), (0.5, D, H), wood)
    B.box((x - 3.0, y + D / 2, H / 2), (4.0, 0.5, H), wood)
    B.box((x + 3.4, y + D / 2, H / 2), (3.2, 0.5, H), wood)
    B.box((x + 0.2, y + D / 2 + 0.3, 2.4), (2.4, 0.2, 4.8), dark)        # crooked door
    for k in range(5):                                                   # plank lines
        B.box((x - W / 2 + 1 + k * 2.0, y + D / 2 + 0.28, H / 2), (0.15, 0.1, H), dark)


def build(rng, lk):
    lawn = grass_mat("lawn")
    plane("lawn", -900, -900, 900, 900, 0.0, lawn)
    stone = concrete_mat("path", "#e9e4dc")
    white = mat("mansion_white", "#f7f4ee", 0.5)
    cream = mat("mansion_cream", "#ece4d4", 0.6)
    roofm = _noise_mat("mansion_roof", "#3b4a63", "#455672", scale=60.0, rough=0.7, bump=0.2)
    gold = mat("gold", "#e6b422", 0.25, spec=0.9)
    glow = emit_mat("mansion_window", "#ffd98a", 1.6)
    hedge = _noise_mat("hedge", "#2f7a3a", "#3b8f45", scale=20.0, rough=0.9, bump=0.5)
    water = mat("water", "#5ec8f2", 0.05, emit=0.2, spec=0.9)
    G = Batch("ms_ground")
    G.box((0.0, 4.0, 0.04), (14.0, 60.0, 0.08), stone)                    # front path to the steps
    G.box((0.0, -20.0, 0.04), (70.0, 6.0, 0.08), stone)                   # terrace
    G.build()
    # ---- the mansion (front face at y = -24)
    Y0, W, D, H = -24.0, 84.0, 30.0, 30.0
    B = Batch("mansion")
    B.box((0.0, Y0 - D / 2, H / 2), (W, D, H), white)
    B.box((0.0, Y0 - D / 2 + 2, H + 6.0), (30.0, 24.0, 12.0), cream)     # centre tower
    for side in (-1, 1):                                                  # two wings
        B.box((side * 52.0, Y0 - 12.0, 11.0), (24.0, 22.0, 22.0), white)
    for k in range(4):                                                    # floor bands
        B.box((0.0, Y0 + 0.15, 0.6 + k * 10.0), (W + 0.4, 0.4, 0.6), cream)
    for row in range(3):                                                  # 3 storeys of glowing windows
        z = 5.5 + row * 10.0
        for k in range(-5, 6):
            if row == 0 and abs(k) < 2:
                continue
            x = k * 7.2
            B.box((x, Y0 + 0.2, z), (3.6, 0.3, 5.4), cream)
            B.box((x, Y0 + 0.4, z), (3.0, 0.2, 4.8), glow)
    for k in range(-3, 4):                                                # tower windows
        B.box((k * 4.0, Y0 - D / 2 + 14.2, H + 6.0), (2.2, 0.2, 3.6), glow)
    for k in (-9.0, -4.5, 4.5, 9.0):                                     # front columns
        B.box((k, Y0 + 3.0, 10.0), (1.6, 1.6, 20.0), white)
    B.box((0.0, Y0 + 3.0, 20.6), (22.0, 6.4, 1.2), cream)                 # portico roof
    B.box((0.0, Y0 + 0.4, 4.2), (5.6, 0.4, 8.4), gold)                    # big gold door
    for k in range(3):                                                    # steps
        B.box((0.0, Y0 + 4.5 + k * 1.2, 0.3 + k * 0.0), (24.0 - k * 2, 1.2, 0.6 - k * 0.15), white)
    B.box((0.0, Y0 - D / 2, H + 0.6), (W + 2, D + 2, 1.2), roofm)
    B.box((0.0, Y0 - D / 2 + 2, H + 12.6), (32.0, 26.0, 1.2), roofm)
    for side in (-1, 1):
        B.box((side * 52.0, Y0 - 12.0, 22.6), (26.0, 24.0, 1.2), roofm)
    # hedges, fountain, lamps
    for side in (-1, 1):
        for k in range(6):
            B.box((side * (10.5 + k * 5.0), -14.0, 1.6), (4.4, 2.6, 3.2), hedge)
    B.box((0.0, -12.0, 0.8), (8.0, 8.0, 1.6), white)
    B.box((0.0, -12.0, 1.62), (7.0, 7.0, 0.1), water)
    B.box((0.0, -12.0, 3.0), (1.2, 1.2, 4.0), white)
    pole, bulb = mat("ms_pole", "#2b2b33", 0.4), emit_mat("ms_bulb", "#fff0c0", 4.0)
    for side in (-1, 1):
        for y in (-6.0, 10.0):
            B.box((side * 9.0, y, 3.5), (0.35, 0.35, 7.0), pole)
            B.box((side * 9.0, y, 7.2), (1.0, 1.0, 1.0), bulb)
    shack(B, -110.0, 6.0)
    B.build()
    # ---- trees all around
    T = Batch("ms_pines")
    leaf, trunk = mat("pine", "#2f6b48", 0.85), mat("pine_trunk", "#5a3a28", 0.9)
    for (x, y, s) in ((-78.0, -30.0, 2.2), (80.0, -34.0, 2.4), (-44.0, 18.0, 1.4), (46.0, 16.0, 1.5),
                      (-70.0, 10.0, 1.6), (72.0, 8.0, 1.7), (-48.0, -2.0, 1.2), (-74.0, -14.0, 1.5)):
        lowpoly_pine(T, x, y, s, leaf, trunk, rot=rng.uniform(0, 1))
    for i in range(110):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(110, 320)
        lowpoly_pine(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(2.0, 3.6), leaf, trunk, rot=rng.uniform(0, 1))
    T.build()
