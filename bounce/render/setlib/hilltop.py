"""hilltop: grassy hilltop overlook with stepped slopes, wooden rail, boulders and pines (metadata in hilltop.json).

Flat acting plateau at z = 0 around the origin, surrounded by stepped grass slopes dropping away,
a rustic wooden fence along the ridge behind the actors (y -10), pine trees on the lower slopes,
and distant town/mountain silhouettes so the horizon never looks empty.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, _noise_mat, plane, grass_mat


def build(rng, lk):
    grass = grass_mat("ht_grass")
    slope_g = _noise_mat("ht_slope", "#4a8c3f", "#3a7332", scale=12.0, rough=0.88, bump=0.12)
    path_m = _noise_mat("ht_path", "#b89f7d", "#9e8564", scale=10.0, rough=0.9, bump=0.18)
    rock = _noise_mat("ht_rock", "#7d8590", "#616873", scale=6.0, rough=0.9, bump=0.25)
    wood = mat("ht_wood", "#8a5a36", 0.78)
    leaf = mat("ht_leaf", "#2f6b36", 0.8)
    trunk = mat("ht_trunk", "#5c3d28", 0.85)

    # Lower valley floor + stepped hill plateau
    plane("ht_valley", -450, -450, 450, 450, -14.0, slope_g)
    B = Batch("ht_terraces")
    B.box((0.0, 0.0, -1.5), (46.0, 34.0, 3.0), grass)       # top plateau (z = 0)
    B.box((0.0, -2.0, -5.0), (74.0, 56.0, 4.0), slope_g)    # middle terrace
    B.box((0.0, -4.0, -10.5), (112.0, 86.0, 7.0), slope_g)  # lower terrace
    # Winding stone/dirt path across the ridge
    B.box((0.0, 0.0, 0.03), (7.5, 32.0, 0.06), path_m)
    # Wooden guardrail along the back cliff edge (y = -13)
    for x in range(-18, 19, 4):
        B.box((x, -13.0, 1.3), (0.5, 0.5, 2.6), wood)
    B.box((0.0, -13.0, 2.1), (38.0, 0.35, 0.35), wood)
    B.box((0.0, -13.0, 1.0), (38.0, 0.35, 0.35), wood)
    # Rocks & boulders on the edges
    for (rx, ry, rz, sx, sy, sz) in (
        (-15.0, -9.0, 0.9, 3.2, 2.6, 1.8),
        (16.0, -10.0, 1.1, 3.8, 3.0, 2.2),
        (-19.0, 6.0, 0.7, 2.4, 2.0, 1.4),
        (18.0, 8.0, 0.8, 2.8, 2.4, 1.6),
    ):
        B.box((rx, ry, rz), (sx, sy, sz), rock)
    B.build()

    # Pine trees on the lower slopes and distant mountains
    T = Batch("ht_trees")
    for (tx, ty, tz, sc) in (
        (-26.0, -22.0, -3.0, 1.3), (26.0, -24.0, -3.0, 1.4),
        (-34.0, -12.0, -3.0, 1.1), (34.0, -10.0, -3.0, 1.2),
        (-28.0, 14.0, -3.0, 1.2), (29.0, 15.0, -3.0, 1.15),
        (-46.0, -36.0, -7.0, 1.7), (46.0, -38.0, -7.0, 1.8),
    ):
        T.box((tx, ty, tz + 2.0 * sc), (1.0 * sc, 1.0 * sc, 4.0 * sc), trunk)
        T.cone((tx, ty, tz + 4.0 * sc), 3.4 * sc, 0.2, 5.0 * sc, leaf, sides=7)
        T.cone((tx, ty, tz + 7.2 * sc), 2.6 * sc, 0.15, 4.2 * sc, leaf, sides=7)
    T.build()

    # Distant mountain ridge on the horizon
    M = Batch("ht_mountains")
    mt_c = mat("ht_mt", "#4c5b6e", 0.95)
    for k, (mx, my, mw, mh) in enumerate((
        (-120, -190, 90, 58), (-35, -210, 110, 74), (55, -200, 100, 64), (140, -185, 95, 52)
    )):
        M.cone((mx, my, -14.0), mw * 0.6, 2.0, mh, mt_c, sides=6)
    M.build()
