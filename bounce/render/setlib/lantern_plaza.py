"""lantern_plaza: the town square on Mid-Autumn night (saved set; metadata in lantern_plaza.json). Night by default.

Actors on a warm brick plaza around the origin. Strings of red, yellow and orange lanterns hang across the plaza
between bamboo poles (z ~9), shop-houses with lit windows ring it, trees and street lamps, and a huge full moon
hangs low in the sky behind the stage (-y), so a medium shot from the front shows it over the rooftops.
From kietsmall161203-arch's fork (2026-12-25).
"""
import math

import maze_kit as M
import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane

MOON = (34.0, -330.0, 105.0, 52.0)      # x, y, z (bottom), scale (diameter = 2 * scale)


def _lights(points, color, soft=1.0, shadow=False):
    try:
        import bpy
        for (x, y, z, e) in points:
            L = bpy.data.lights.new("tt_light", "POINT")
            L.energy = e
            L.color = color
            L.shadow_soft_size = soft
            L.use_shadow = shadow
            ob = bpy.data.objects.new("tt_light", L)
            bpy.context.scene.collection.objects.link(ob)
            ob.location = (x, y, z)
    except Exception:
        pass


def build(rng, lk):
    m = M.materials(lk)
    night = lk.get("name") != "day"
    plane("tt_grass", -700, -700, 700, 700, 0.0, m["grass"])
    G = Batch("tt_ground")
    G.box((0, 14.0, 0.04), (76, 72, 0.08), S.tex_mat("tt_plaza", "concrete", tile=12.0, tint="#86685a", tint_mix=0.5, bright=0.7 if night else 0.95, rough=0.9, normal=0.5))
    G.box((0, 0.0, 0.05), (30, 18, 0.08), S.tex_mat("tt_plaza_in", "concrete", tile=12.0, tint="#94705e", tint_mix=0.5, bright=0.76 if night else 1.0, rough=0.9, normal=0.5))
    G.box((0, 95.0, 0.035), (12, 90, 0.07), S.concrete_mat("tt_road", "#6b6460"))
    G.build(shadows=False)

    # shop-houses all around the plaza (behind the stage, the sides and behind the camera)
    Hs = Batch("tt_town")
    spots = [(-30, -30, 0, 1.0), (-15, -32, 0, 1.15), (0, -33, 0, 1.0), (15, -32, 0, 1.1), (30, -30, 0, 1.0),
             (-46, -14, 270, 1.0), (46, -14, 90, 1.0), (-46, 6, 270, 1.1), (46, 6, 90, 0.9),
             (-20, 34, 180, 1.0), (20, 34, 180, 1.0), (-48, 28, 270, 1.0), (48, 28, 90, 1.0),
             (-45, -52, 0, 1.2), (44, -54, 0, 1.2), (-10, -56, 0, 1.3), (14, -58, 0, 1.2)]
    M.houses(Hs, m, rng, spots, night)
    leaf, trunk = mat("tt_leaf", "#2f7d34", 0.85), mat("tt_trunk", "#6b4423", 0.8)
    for (x, y, s) in ((-38, -22, 1.1), (38, -22, 1.0), (-38, 18, 1.2), (38, 18, 1.1), (-24, -24, 0.9),
                      (24, -24, 0.95), (-58, -36, 1.3), (58, -38, 1.2), (-30, 46, 1.2), (30, 46, 1.1)):
        K._round_tree(Hs, x, y, s, leaf, trunk, rng)
    Hs.build()

    # bamboo poles and lantern strings across the plaza
    pole = mat("tt_pole", "#a77b3e", 0.7)
    cord = mat("tt_cord", "#2b1d12", 0.8)
    cols = [emit_mat("tt_lan_%d" % i, c, 2.2 if night else 0.5)
            for i, c in enumerate(("#ef4444", "#facc15", "#f97316", "#ef4444", "#fb7185"))]
    gold = mat("tt_lan_cap", "#facc15", 0.5)
    L = Batch("tt_lanterns")
    rows = (-16.0, -6.0, 5.0)
    for y in rows:
        for sx in (-1, 1):
            L.box((sx * 27.0, y, 5.0), (0.45, 0.45, 10.0), pole)
        n = 22
        for k in range(n + 1):
            x = -27.0 + 54.0 * k / n
            sag = 1.6 * (1 - (2 * k / n - 1) ** 2)
            z = 9.6 - sag
            if k < n:
                x2 = -27.0 + 54.0 * (k + 1) / n
                sag2 = 1.6 * (1 - (2 * (k + 1) / n - 1) ** 2)
                L.box(((x + x2) / 2, y, (z + 9.6 - sag2) / 2), (54.0 / n + 0.1, 0.08, 0.08), cord,
                      yaw=0.0)
            if 0 < k < n:
                c = cols[(k + int(y)) % len(cols)]
                L.box((x, y, z - 0.6), (0.9, 0.9, 1.1), c)
                L.box((x, y, z - 0.02), (0.6, 0.6, 0.18), gold)
                L.box((x, y, z - 1.2), (0.6, 0.6, 0.18), gold)
    L.build()
    # street lamps
    lamp_pole, bulb = mat("tt_lamp_pole", "#334155", 0.5), emit_mat("tt_bulb", "#ffe8a3", 5.0 if night else 0.8)
    LB = Batch("tt_lamps")
    lamp_pts = [(-22, 14), (22, 14), (-22, -20), (22, -20)]
    for (x, y) in lamp_pts:
        LB.box((x, y, 4.5), (0.35, 0.35, 9.0), lamp_pole)
        LB.box((x, y, 9.2), (1.2, 1.2, 0.6), bulb)
    LB.build()

    # the big full moon over the rooftops
    x, y, z, sc = MOON
    r = proplib.build("full_moon")
    r.location = (x, y, z)
    r.scale = (sc, sc, sc)

    if night:
        warm = (1.0, 0.62, 0.38)
        _lights([(x_, y_, 7.5, 260.0) for y_ in rows for x_ in (-18.0, -6.0, 6.0, 18.0)], warm, 1.5)
        _lights([(x_, y_, 8.5, 600.0) for (x_, y_) in lamp_pts], (1.0, 0.88, 0.68), 1.0)
        # soft moonlit fills so faces read (toward the camera side), like the playground
        _lights([(-7.0, 12.0, 7.0, 1200.0), (7.0, 12.0, 7.0, 1200.0), (0.0, 4.0, 9.0, 600.0), (0.0, -3.0, 7.0, 700.0)],
                (0.8, 0.84, 1.0), 6.0)
