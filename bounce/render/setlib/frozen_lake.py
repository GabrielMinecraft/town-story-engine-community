"""frozen_lake: the lake in winter, seen from the bank (saved set; metadata in frozen_lake.json).

The snowy bank is on screen-left (x < -4), the ice runs right and away from the default camera, and the village with its
smoking chimneys stands on the far shore (y about -95). Actors step from the bank (x -10) onto the ice (x > -3).
From samjennings975-oss's fork (2026-12-22).
"""
import math

import winter_kit as W
from sets import Batch


def build(rng, lk):
    m = W.mats(lk)
    c = (46.0, -26.0)
    W.lake(m, rng, W.shoreline(c[0], c[1], 50.0, 58.0), c)
    W.scratches(m, rng, ((8, -2), (24, -10), (12, -40)))
    B = Batch("fl_things")
    for k in range(9):                                      # rocks and a fence along the bank, clear of the way in
        y = -9.0 - k * 6.5
        W.rock(B, m, -5.0 + rng.uniform(-1.4, 0.6), y, rng.uniform(0.9, 2.1))
    W.fence(B, m, -20, -9, -11, -14)
    W.fence(B, m, -11, -14, -10, -40)
    B.build()
    T = Batch("fl_trees")
    for _ in range(150):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(60, 150)
        x, y = c[0] + math.cos(a) * r, c[1] + math.sin(a) * r * 1.1
        if (x > -9 and x < 104 and y > -96 and y < 44) or (-42 < x < 78 and y < -84 and y > -150) or (x < 0 and y > 4 and x > -24):
            continue
        W.pine(T, m, x, y, rng.uniform(1.0, 2.0), rng)
    for x, y, s in ((-17, -20, 1.5), (-23, -12, 1.8), (-26, -27, 1.6), (-19, -34, 1.9), (-30, -4, 1.7), (-32, 10, 1.6)):
        W.pine(T, m, x, y, s, rng)
    T.build()
    W.village(m, rng, 14.0, -99.0)
    W.mountains(m, rng)
    W.snowfall(rng)
