"""sky_clouds: high above the clouds (saved set; metadata in sky_clouds.json). Over the Moon, 2026-12-15.

A sea of chunky white clouds 30 studs below the actors (pale pink undersides), a few cloud towers around, and a
hazy snow plane far below. Look `sky_high` (brighter, cooler blue). Slide `cloud` props past the actors for the
rising illusion (the actors only bob).
"""
import math

from sets import Batch, mat, plane

SEA = -30.0


def build(rng, lk):
    plane("sc_far", -900, -900, 900, 900, -160.0, mat("sc_far", "#dfe8f4", 0.9))
    white, pink = mat("sc_cloud", "#fbfcff", 0.95), mat("sc_cloud_under", "#f3d6de", 0.95)
    B = Batch("sc_sea")
    for k in range(260):                                     # the sea: overlapping flat-topped puffs
        a = rng.uniform(0, 2 * math.pi)
        d = 25.0 + (rng.random() ** 0.7) * 300.0
        x, y = d * math.cos(a), d * math.sin(a)
        r = rng.uniform(10, 26)
        h = rng.uniform(3, 7)
        z = SEA + rng.uniform(-3, 3)
        B.cone((x, y, z - 2.0), r * 0.85, r, 2.0, pink, sides=7, rot=rng.uniform(0, 1))
        B.cone((x, y, z), r, r * 0.7, h, white, sides=7, rot=rng.uniform(0, 1))
    for k in range(14):                                      # cloud towers rising out of the sea, off to the sides
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(70, 180)
        x, y = d * math.cos(a), d * math.sin(a)
        if y > 20 and abs(x) < 60:                           # keep the camera side (+y) open
            continue
        z = SEA
        for s in range(rng.randint(2, 4)):
            r = rng.uniform(9, 16) * (1.0 - 0.18 * s)
            B.cone((x + rng.uniform(-3, 3), y + rng.uniform(-3, 3), z), r, r * 0.75, r * 0.8, white, sides=7,
                   rot=rng.uniform(0, 1))
            z += r * 0.7
    B.build()
