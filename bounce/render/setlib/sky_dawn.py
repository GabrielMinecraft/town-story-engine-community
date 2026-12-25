"""sky_dawn: open dawn sky for people floating up (saved set; metadata in sky_dawn.json). Over the Moon, 2026-12-15.

No ground near the actors: the snowy town lies far below (z -90: snow, house blocks with white roofs, pines), so a
camera looking down sees the town shrinking and a camera looking up sees only the pink-to-blue dawn sky (look
`dawn`). Actors float around the origin at any height; put the moon (moon_face creature) far behind at -y.
"""
import math

from sets import Batch, mat, plane

DROP = -90.0


def town_below(rng, z=DROP, spread=260.0):
    snow = mat("sd_snow", "#eef3fa", 0.7)
    plane("sd_ground", -spread * 2, -spread * 2, spread * 2, spread * 2, z, snow)
    walls = [mat("sd_wall%d" % i, c, 0.8) for i, c in enumerate(("#c96f5a", "#e8d6b0", "#7d93b8", "#b7c98a", "#d9a7c7"))]
    roof = mat("sd_roof", "#f7fafd", 0.6)
    road = mat("sd_road", "#8b95a5", 0.9)
    pine, trunk = mat("sd_pine", "#2f5d46", 0.8), mat("sd_trunk", "#5b3a22", 0.8)
    B = Batch("sd_town")
    for k in range(-6, 7):                                   # a grid of streets
        B.box((k * 40.0, 0.0, z + 0.05), (6.0, spread * 2, 0.1), road)
        B.box((0.0, k * 40.0, z + 0.05), (spread * 2, 6.0, 0.1), road)
    for i in range(-6, 6):
        for j in range(-6, 6):
            for q in range(rng.randint(2, 4)):
                cx = i * 40.0 + 20.0 + rng.uniform(-11, 11)
                cy = j * 40.0 + 20.0 + rng.uniform(-11, 11)
                w, d, h = rng.uniform(6, 10), rng.uniform(6, 9), rng.uniform(5, 8)
                B.box((cx, cy, z + h / 2), (w, d, h), walls[rng.randrange(len(walls))])
                B.box((cx, cy, z + h + 0.9), (w + 0.8, d + 0.8, 1.8), roof)
            for q in range(3):
                px, py = i * 40.0 + rng.uniform(4, 36), j * 40.0 + rng.uniform(4, 36)
                B.box((px, py, z + 1.0), (0.8, 0.8, 2.0), trunk)
                B.cone((px, py, z + 2.0), 3.0, 0.0, 7.0, pine, sides=6, rot=rng.uniform(0, 1))
    B.build()


def build(rng, lk):
    town_below(rng)
