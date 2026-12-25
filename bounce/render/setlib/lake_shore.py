"""lake_shore: the long road round the frozen lake (saved set; metadata in lake_shore.json).

The snowy road runs along x at y 0 in front, the ice begins at y -5 behind it and the village is on the far shore.
Walk along the road; skate behind it (y -9 to -30).
From samjennings975-oss's fork (2026-12-22).
"""
import math

import winter_kit as W
from sets import Batch


def build(rng, lk):
    m = W.mats(lk)
    c = (0.0, -52.0)
    W.lake(m, rng, W.shoreline(c[0], c[1], 95.0, 46.5, seed=8), c)
    W.scratches(m, rng, ((-14, -14), (14, -16), (0, -34)))
    B = Batch("ls_things")
    B.box((0, 0.6, 0.07), (400, 5.0, 0.06), m["trodden"])
    for k in range(90):                                     # footprints and ruts
        B.box((rng.uniform(-60, 60), rng.uniform(-1.4, 2.6), 0.105), (rng.uniform(0.3, 0.6), 0.3, 0.02), m["snow"], rng.uniform(-20, 20))
    for x in (-76, -52, 45, 69):
        W.lamp_post(B, m, x + 7, -3.4)
    for k in range(26):
        x = rng.uniform(-70, 70)
        W.rock(B, m, x, -4.6 + rng.uniform(-0.5, 0.3), rng.uniform(0.4, 0.75))
    B.build()
    T = Batch("ls_trees")
    for _ in range(130):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(50, 150)
        x, y = c[0] + math.cos(a) * r * 1.5, c[1] + math.sin(a) * r
        if (abs(x) < 104 and -102 < y < 34) or (abs(x) < 64 and y < -90):
            continue
        W.pine(T, m, x, y, rng.uniform(1.0, 2.0), rng)
    T.build()
    W.village(m, rng, 0.0, -106.0)
    W.mountains(m, rng, y=-340)
    W.snowfall(rng)
