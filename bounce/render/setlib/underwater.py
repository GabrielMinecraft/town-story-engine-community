"""underwater: the river bed (saved set; metadata in underwater.json). Blue haze ("underwater" look in render/sets.py),
sand, swaying-looking weeds, rocks, corals and columns of bubbles. Float actors with "flying".
From samjennings975-oss's fork (2026-12-21).
"""
import math

from sets import Batch, emit_mat, mat, plane, _noise_mat


def build(rng, lk):
    plane("uw_sand", -400, -400, 400, 400, 0.0,
          _noise_mat("uw_sand", "#d9c58c", "#c9b278", scale=14.0, rough=0.95, bump=0.15))
    B = Batch("uw")
    rocks = [mat("uw_rock%d" % i, c, 0.9) for i, c in enumerate(("#6f8794", "#58707e"))]
    weeds = [mat("uw_weed%d" % i, c, 0.8) for i, c in enumerate(("#2f9e58", "#54b84a", "#1f7f5c"))]
    corals = [mat("uw_coral%d" % i, c, 0.7) for i, c in enumerate(("#ff6f91", "#ffb347", "#b388ff"))]
    bubble = emit_mat("uw_bubble", "#c9f1ff", 0.9)

    def spot(near):
        while True:
            x, y = rng.uniform(-26, 26), rng.uniform(-34, near)
            if math.hypot(x, y) > 5.5:
                return x, y
    for k in range(26):
        x, y = spot(-4)
        r = rng.uniform(0.7, 2.4)
        B.cone((x, y, -0.2), r, r * 0.55, r * 1.1, rng.choice(rocks), 7, rng.uniform(0, 1))
    for k in range(75):
        x, y = spot(-3.5)
        h, m, ph = rng.randint(4, 10), rng.choice(weeds), rng.uniform(0, 6)
        for j in range(h):
            B.box((x + 0.28 * math.sin(ph + j * 0.8), y, 0.4 + j * 0.75), (0.5, 0.14, 0.85), m, rng.uniform(-15, 15))
    for k in range(22):
        x, y = spot(-4)
        m = rng.choice(corals)
        for j in range(4):
            B.cone((x + rng.uniform(-0.7, 0.7), y + rng.uniform(-0.7, 0.7), 0), 0.28, 0.2, rng.uniform(0.8, 2.2), m, 7)
    for k in range(9):
        x, y = spot(-3)
        for j in range(8):
            r = rng.uniform(0.1, 0.28)
            z = 0.8 + j * 1.35 + rng.uniform(-0.3, 0.3)
            B.cone((x + rng.uniform(-0.4, 0.4), y, z), r * 0.6, r, r * 0.8, bubble, 8)
            B.cone((x, y, z + 0.0), r * 0.6, r, r * 0.8, bubble, 8)
    B.build()
