"""small_island: sandy tropical island surrounded by blue ocean, dock & palm trees (metadata in small_island.json).

Flat acting area at z = 0 around the origin, grassy center mound, sandy beach rim,
blue ocean water plane at z = -1.2, a wooden dock on screen-right, palm trees, rocks, and a distant lighthouse.
"""
import math

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, plane, grass_mat


def _palm(B, x, y, h, lean_x, lean_y, trunk_m, frond_m):
    segs = 5
    px, py = x, y
    for i in range(segs):
        t = (i + 1) / segs
        nx = x + lean_x * (t ** 1.4)
        ny = y + lean_y * (t ** 1.4)
        pz = -0.3 + i * (h / segs)
        B.box(((px + nx) / 2, (py + ny) / 2, pz + h / (2 * segs)), (0.75, 0.75, h / segs + 0.15), trunk_m)
        px, py = nx, ny
    top_z = h - 0.2
    for a in range(0, 360, 60):
        rad = math.radians(a)
        fx = px + math.cos(rad) * 2.4
        fy = py + math.sin(rad) * 2.4
        B.box((fx, fy, top_z - 0.25), (3.8, 1.1, 0.25), frond_m, yaw=rad)


def build(rng, lk):
    ocean = _noise_mat("si_ocean", "#1d7fa8", "#15658a", scale=18.0, rough=0.18, bump=0.14)
    sand = _noise_mat("si_sand", "#ebd197", "#dec07e", scale=10.0, rough=0.92, bump=0.1)
    grass = grass_mat("si_grass")
    wood = mat("si_wood", "#8f5d38", 0.75)
    trunk = mat("si_trunk", "#785134", 0.85)
    frond = mat("si_frond", "#3a8c42", 0.72)
    rock = _noise_mat("si_rock", "#6b7280", "#525864", scale=5.0, rough=0.9, bump=0.2)

    # Ocean all around
    plane("si_water", -500, -500, 500, 500, -1.2, ocean)

    # Island base (beach + center grass)
    I = Batch("si_island")
    I.cone((0.0, 0.0, -1.3), 28.0, 24.5, 1.32, sand, sides=24)
    I.cone((0.0, -1.0, 0.0), 13.5, 12.8, 0.12, grass, sides=20)
    # Wooden dock extending to the right into the ocean
    I.box((27.0, -2.0, -0.15), (14.0, 4.2, 0.35), wood)
    for px in (21.5, 25.5, 29.5, 33.5):
        for py in (-3.8, -0.2):
            I.box((px, py, -0.8), (0.45, 0.45, 2.2), wood)
    # Coastal rocks
    for (rx, ry, rz, sx, sy, sz) in (
        (-18.0, -11.0, -0.1, 3.6, 2.8, 2.0),
        (-15.5, -13.0, -0.3, 2.4, 2.2, 1.4),
        (16.0, -13.0, -0.2, 3.2, 2.6, 1.8),
        (-19.0, 9.0, -0.3, 2.8, 2.4, 1.5),
    ):
        I.box((rx, ry, rz), (sx, sy, sz), rock)
    I.build()

    # Palm trees framing the sides (leaving center stage clear)
    P = Batch("si_palms")
    _palm(P, -13.0, -9.0, 8.5, 1.8, 0.6, trunk, frond)
    _palm(P, 13.0, -10.0, 9.2, -1.6, 0.8, trunk, frond)
    _palm(P, -14.5, 8.5, 7.8, 1.2, -0.9, trunk, frond)
    P.build()

    # Distant lighthouse islet in the background so horizon feels deep
    L = Batch("si_distant")
    L.cone((-65.0, -120.0, -1.2), 14.0, 10.0, 2.0, rock, sides=12)
    L.cone((-65.0, -120.0, 0.8), 2.8, 1.9, 14.0, mat("si_lh_w", "#f5f5f5", 0.6), sides=12)
    L.box((-65.0, -120.0, 15.6), (2.8, 2.8, 2.0), emit_mat("si_lh_lamp", "#ffe28a", 4.0))
    L.build()
