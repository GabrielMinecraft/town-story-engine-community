"""snow_village: the snowy village square (saved set; metadata in snow_village.json). Cottages on three sides, lamps, a well.
From samjennings975-oss's fork (2026-12-22).
"""
import math

import winter_kit as W
from sets import Batch, plane


def build(rng, lk):
    m = W.mats(lk)
    plane("sv_snow", -900, -900, 900, 900, 0.0, m["snow"])
    B = Batch("sv_things")
    B.cone((0, 0, 0.0), 19, 19, 0.05, m["trodden"], 28)
    for x, y in ((-12, -9), (12, -9), (-17, 6), (17, 6)):
        W.lamp_post(B, m, x, y)
    B.cone((9.5, -13, 0), 2.2, 2.2, 2.2, m["stone"], 10)                  # the well
    for x in (7.7, 11.3):
        B.box((x, -13, 3.6), (0.4, 0.4, 5.0), m["wood"])
    B.cone((9.5, -13, 5.8), 3.4, 0, 2.2, m["cap"], 4, math.pi / 4)
    B.build()
    for i, (x, y, yaw, s) in enumerate(((-15, -23, 8, 1.15), (1, -26, 0, 1.2), (18, -24, -8, 1.15), (-29, -8, 62, 1.1), (30, -8, -62, 1.1),
                                        (-32, 14, 95, 1.1), (33, 14, -95, 1.1), (-24, -46, 10, 1.2), (12, -50, 0, 1.2), (34, -44, -14, 1.2),
                                        (-34, 60, 170, 1.1), (30, 62, -170, 1.1))):
        W.cottage(m, rng, x, y, yaw, s, wall=m["walls"][i % 6], smoke=y < 0)
    T = Batch("sv_trees")
    for _ in range(90):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(62, 140)
        W.pine(T, m, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.2, 2.1), rng)
    for x, y, s in ((-7, -21.5, 0.9), (10.5, -21, 0.8), (-23, -17, 1.1), (25, -18, 1.1)):
        W.pine(T, m, x, y, s, rng)
    T.build()
    W.mountains(m, rng)
    W.snowfall(rng, box_=(-26, -24, 26, 20))
