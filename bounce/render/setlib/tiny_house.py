"""tiny_house: inside a tiny, empty, roofless wooden shack (saved set; metadata in tiny_house.json).

A 16 x 14 plank room with bare wooden walls 7 high and NO roof (open sky above), one crate in a corner, a crooked
door in the back wall. Walls cut away when the camera is behind them, so any angle works.
"""
import math

import sets as S
from sets import Batch, mat, plane, grass_mat, lowpoly_pine, _noise_mat, cutaway


def build(rng, lk):
    plane("lawn", -900, -900, 900, 900, -0.02, grass_mat("lawn"))
    planks = _noise_mat("th_floor", "#a07a52", "#8c6a46", scale=6.0, rough=0.8, bump=0.25, detail=2)
    wood = _noise_mat("th_wall", "#8a6a4a", "#76583c", scale=8.0, rough=0.9, bump=0.3, detail=2)
    dark = mat("th_dark", "#3a2a1c", 0.9)
    X, Y, H = 8.0, 7.0, 7.0
    F = Batch("th_floor")
    F.box((0.0, 0.0, 0.05), (2 * X, 2 * Y, 0.1), planks)
    for k in range(-7, 8):
        F.box((k * 1.1, 0.0, 0.105), (0.08, 2 * Y, 0.01), dark)
    F.box((-6.0, -5.0, 1.0), (2.0, 2.0, 2.0), _noise_mat("th_crate", "#b98c5a", "#a87c4c", scale=5.0, rough=0.8))
    F.build()

    def wall(name, c, size, p, n, door=False):
        B = Batch(name)
        B.box((c[0], c[1], H / 2), (size[0], size[1], H), wood)
        if door:
            B.box((c[0] + 2.5, c[1] + 0.3, 2.5), (2.6, 0.2, 5.0), dark)
        for k in range(8):                                     # plank seams
            off = -size[0] / 2 + 1 + k * 2.0 if size[0] > size[1] else 0
            offy = -size[1] / 2 + 1 + k * 2.0 if size[1] > size[0] else 0
            B.box((c[0] + off, c[1] + offy, H / 2), (0.12 if size[0] > size[1] else size[0] + 0.05,
                  size[1] + 0.05 if size[0] > size[1] else 0.12, H), dark)
        cutaway(B.build(), p, n)

    wall("th_back", (0.0, -Y - 0.25), (2 * X, 0.5), (0.0, -Y, 0.0), (0.0, 1.0, 0.0), door=True)
    wall("th_front", (0.0, Y + 0.25), (2 * X, 0.5), (0.0, Y, 0.0), (0.0, -1.0, 0.0))
    wall("th_left", (-X - 0.25, 0.0), (0.5, 2 * Y), (-X, 0.0, 0.0), (1.0, 0.0, 0.0))
    wall("th_right", (X + 0.25, 0.0), (0.5, 2 * Y), (X, 0.0, 0.0), (-1.0, 0.0, 0.0))
    T = Batch("th_pines")
    leaf, trunk = mat("pine", "#2f6b48", 0.85), mat("pine_trunk", "#5a3a28", 0.9)
    for i in range(90):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(40, 260)
        lowpoly_pine(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.6, 3.4), leaf, trunk, rot=rng.uniform(0, 1))
    T.build()
