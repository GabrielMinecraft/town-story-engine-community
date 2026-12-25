"""snow_hill: a snowy ski slope (I'm BOARD, 2026-12-14; metadata in snow_hill.json).

A flat snowy ledge at z 0 around the origin with the slope dropping away toward +y (the camera side) in steps, so
something sliding toward the camera zooms downhill; snowy pines on both sides, a ski-lift line and white mountains
behind (-y). Same layout idea as hilltop, in snow.
"""
import math

import sets_school as K
from sets import Batch, mat, _noise_mat, plane


def build(rng, lk):
    snow = _noise_mat("sh_snow", "#eef4ff", "#ffffff", scale=10.0, rough=0.55, bump=0.25, detail=5)
    snow2 = _noise_mat("sh_snow2", "#e3ecfa", "#f6f9ff", scale=14.0, rough=0.6, bump=0.2, detail=4)
    rock = _noise_mat("sh_rock", "#7d8590", "#616873", scale=6.0, rough=0.9, bump=0.25)
    plane("sh_valley", -450, -450, 450, 450, -16.0, snow2)
    B = Batch("sh_terraces")
    B.box((0.0, -10.0, -1.5), (60.0, 34.0, 3.0), snow)                 # the ledge (z 0), y -27 .. 7
    for k in range(1, 6):                                              # the run drops toward +y
        B.box((0.0, 7.0 + k * 6.0 - 3.0, -1.5 - k * 2.4), (70.0 + k * 8, 6.2, 3.0), snow if k % 2 else snow2)
    B.box((0.0, 70.0, -14.0), (160.0, 60.0, 4.0), snow2)
    for (rx, ry, rz, sx, sy, sz) in ((-18.0, -8.0, 0.8, 3.0, 2.6, 1.8), (19.0, -12.0, 1.0, 3.6, 3.0, 2.0)):
        B.box((rx, ry, rz), (sx, sy, sz), rock)
        B.box((rx, ry, rz + sz / 2 + 0.15), (sx * 0.9, sy * 0.9, 0.3), snow)
    B.build()
    for (x, y, z, s) in ((-22.0, -18.0, 0.0, 0.55), (24.0, -20.0, 0.0, 0.6), (-30.0, -4.0, 0.0, 0.5),
                         (30.0, -2.0, 0.0, 0.5), (-34.0, 16.0, -4.0, 0.6), (36.0, 20.0, -6.0, 0.6),
                         (-16.0, -30.0, 0.0, 0.7), (14.0, -32.0, 0.0, 0.65)):
        K.place("2620742046", (x, y, z), yaw=rng.uniform(0, 360), scale=s, occ=True)
    L = Batch("sh_lift")                                               # ski-lift towers + cable behind
    for (x, y) in ((-40.0, -40.0), (-10.0, -60.0), (20.0, -80.0)):
        L.box((x, y, 7.0), (0.8, 0.8, 14.0), mat("sh_lift", "#475569", 0.5))
        L.box((x, y, 14.0), (4.0, 0.6, 0.6), mat("sh_lift", "#475569", 0.5))
    L.build()
    M = Batch("sh_mountains")
    for (mx, my, mw, mh) in ((-120, -200, 90, 70), (-30, -230, 120, 90), (70, -210, 100, 75), (160, -190, 90, 60)):
        M.cone((mx, my, -16.0), mw * 0.6, 2.0, mh, mat("sh_mt", "#dfe7f3", 0.8), sides=6)
    M.build()
