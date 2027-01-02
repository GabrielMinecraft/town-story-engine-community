"""school_yard: a spacious lawn; optional Field Day dressing (school_yard.json).

The default has NO school, so a story can bend, eat or flatten one. Put it there as a prop:
{"prop": "toon_school" | "toon_school_bit" | "toon_school_bit2" | "school_rubble", "pos": [0, -28, 0]}.
For a normal school event, use beat "look": {"field_day": true}. That look has a
permanent school at (0, -37); do not ALSO put a toon_school prop there. Four
six-stud lanes end at y=8, under a 24-stud finish gate. Add
"finish_ribbon": true to that beat's look for its red ribbon, and omit it in
the next beat to remove just the ribbon at a cut. Do not also place the
8.4-stud finish_ribbon library prop. This ribbon cannot tear or move *within*
a beat; that needs a separately animated prop.
From samjennings975-oss's fork (2026-12-22).
"""
import math

import proplib
import sets as S
import sets_school as K
from sets import Batch, concrete_mat, grass_mat, lowpoly_pine, mat, plane


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0):
    root = proplib.build(name)
    root.location = (x, y, z)
    root.rotation_euler = (0, 0, math.radians(yaw))
    root.scale = (scale, scale, scale)
    return root


def _field_day(finish_ribbon=False):
    """Keep the racing corridor clear; all tall dressing sits beyond x +/- 18."""
    # School is a recognizable, already tested prop rather than a generic wall.
    # It sits behind the whole approach, and only exists with this look key.
    _lib("toon_school", 0, -37, scale=1.2)
    white = mat("sy_chalk", "#fffaf0", 0.95)
    navy = mat("sy_finish_navy", "#1e3a5f", 0.65)
    gold = mat("sy_day_gold", "#facc15", 0.38)
    steel = mat("sy_day_steel", "#e2e8f0", 0.45)
    blue = mat("sy_day_blue", "#2563eb", 0.48)
    C = Batch("sy_field_chalk")
    # Four 6-stud lanes, long enough to film an actual chase or short race.
    for x in (-12, -6, 0, 6, 12):
        C.box((x, -4.5, 0.145), (0.12, 31.0, 0.045), white)
    for y in (-20, 8):
        C.box((0, y, 0.155), (24.5, 0.22 if y < 0 else 0.35, 0.045), white)
    C.build(shadows=False)

    # Keep the posts/banner in both looks: only the ribbon can disappear at
    # a cut. No duplicate of the narrower library finish_ribbon prop.
    F = Batch("sy_finish_gate")
    green = mat("sy_finish_green", "#16a34a", 0.6)
    dark = mat("sy_finish_dark", "#111827", 0.6)
    for x in (-12.25, 12.25):
        F.box((x, 8, 2.3), (0.35, 0.35, 4.6), steel)
    F.box((0, 8, 4.3), (24.85, 0.2, 1.0), green)
    for i in range(-11, 12):
        F.box((i, 8, 4.3), (0.88, 0.22, 0.45), dark if i % 2 else white)
    F.build()
    if finish_ribbon:
        R = Batch("sy_finish_ribbon")
        R.box((0, 8, 2.7), (24.2, 0.06, 0.14), mat("sy_finish_red", "#ef4444", 0.65))
        R.build()

    # Spectators on the left, awards on the right; neither blocks a +y camera
    # looking along the race. Rows face the track (+x), not the school.
    for y in (-19, -9):
        S.occluder([_lib("bleachers", -28, y, yaw=-90)])
    T = Batch("sy_awards")
    T.box((25, 0, 2.9), (9.0, 3.2, 0.28), blue)
    T.box((25, 0, 2.46), (9.1, 3.3, 0.65), mat("sy_cloth", "#1d4ed8", 0.7))
    for x in (21.0, 29.0):
        for y in (-1.2, 1.2):
            T.box((x, y, 1.15), (0.28, 0.28, 2.3), steel)
    S.occluder(T.build())
    for x in (22.5, 25, 27.5):
        _lib("trophy", x, 0, z=3.05, scale=1.6)

    D = Batch("sy_day_dressing")
    orange = mat("sy_cones", "#fb6b26", 0.75)
    for x in (-17, 17):
        for y in (-18, -9, 0, 8):
            D.box((x, y, 0.08), (1.1, 1.1, 0.16), navy)
            D.cone((x, y, 0.16), 0.45, 0.1, 1.1, orange, sides=8)
            D.box((x, y, 0.67), (0.68, 0.68, 0.13), white)
    # Tall FIELD DAY landmark at the school-side edge, off the runners' route.
    D.box((23, -16, 4.0), (0.4, 0.4, 8.0), steel)
    D.box((23, -16, 8.2), (11, 0.45, 2.5), blue)
    D.box((23, -16, 9.55), (11.4, 0.55, 0.32), gold)
    D.build()
    K.text("FIELD DAY", (23, -15.69, 8.2), 1.25, "#fff8dd", emit=0.25)

    # Pennants are high and OUTSIDE the track: no crossbar over faces, low
    # follow cameras, or the finish. A wide reverse still sees their colours.
    B = Batch("sy_day_bunting")
    colors = [mat("sy_flag_%d" % i, c, 0.6) for i, c in
              enumerate(("#f43f5e", "#facc15", "#38bdf8", "#a855f7"))]
    for sx in (-1, 1):
        x = sx * 20.0
        for y in (-22, -7, 9):
            B.box((x, y, 5.0), (0.25, 0.25, 10.0), steel)
        for y0, y1 in ((-22, -7), (-7, 9)):
            B.box((x, (y0 + y1) / 2, 9.25), (0.07, y1 - y0, 0.07), steel)
            for i in range(int((y1 - y0) / 1.3)):
                y = y0 + (i + 0.5) * (y1 - y0) / int((y1 - y0) / 1.3)
                B.cone((x, y, 8.35), 0.12, 0.52, 0.8, colors[i % 4], sides=3)
    B.build(shadows=False)


def build(rng, lk):
    plane("sy_lawn", -900, -900, 900, 900, 0.0, grass_mat("sy_lawn"))
    path = concrete_mat("sy_path")
    G = Batch("sy_ground")
    G.box((0, -10.0, 0.04), (7.0, 26.0, 0.08), path)
    G.box((0, 6.0, 0.05), (300.0, 7.0, 0.1), path)
    fence = mat("sy_fence", "#f8fafc", 0.6)
    for k in range(-30, 31):
        if abs(k) > 1:
            G.box((k * 3.0, -46.0, 1.4), (0.5, 0.3, 2.8), fence)
    for sx in (-1, 1):
        for z in (0.9, 2.0):
            G.box((sx * 48.0, -46.0, z), (90.0, 0.2, 0.35), fence)
    beds = [mat("sy_fl%d" % i, c, 0.8) for i, c in enumerate(("#ff5d8f", "#ffd23f", "#b388ff", "#ffffff"))]
    for k in range(120):
        x, y = rng.uniform(-45, 45), rng.uniform(-42, -8)
        if abs(x) > 5:
            G.cone((x, y, 0.0), 0.28, 0.0, 0.45, rng.choice(beds), 6)
    G.build()
    T = Batch("sy_trees")
    leaf, leaf2 = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8)
    pine, trunk = mat("pine", "#2f6b48", 0.85), mat("tree_trunk", "#7a4a2c", 0.9)
    for x, y in ((-24, -20), (24, -22), (-30, -34), (31, -36), (-38, -14), (38, -12), (-52, -28), (54, -30)):
        K._round_tree(T, x, y, rng.uniform(1.1, 1.5), rng.choice((leaf, leaf2)), trunk, rng)
    for k in range(110):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(75, 190)
        x, y = math.cos(a) * r, math.sin(a) * r
        if rng.random() < 0.6:
            K._round_tree(T, x, y, rng.uniform(1.4, 2.4), rng.choice((leaf, leaf2)), trunk, rng)
        else:
            lowpoly_pine(T, x, y, rng.uniform(1.6, 2.6), pine, trunk, rot=rng.uniform(0, 1))
    T.build()
    for i, x in enumerate((-74.0, -34.0, 34.0, 74.0)):
        K.place(K.M["houses"][i % 3], (x, -80.0, 0), yaw=0, scale=0.8, shadows=False)
    if lk.get("field_day"):
        # The reverse faces a second school building, not a lone suburban
        # house; retain the original neighbourhood in the default look.
        _lib("toon_school", 0, 55, yaw=180, scale=1.3)
        _field_day(finish_ribbon=lk.get("finish_ribbon", False))
    else:
        for i, x in enumerate((-60.0, -15.0, 30.0, 75.0)):
            K.place(K.M["houses"][i % 3], (x, 62.0, 0), yaw=180, scale=0.9, shadows=False)
