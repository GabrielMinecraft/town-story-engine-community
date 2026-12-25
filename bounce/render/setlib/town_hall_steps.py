"""town_hall_steps: the town hall from outside (I'm BOARD, 2026-12-14; metadata in town_hall_steps.json).

A white columned town hall with a clock tower behind the actors (-y). Eight steep front steps (each 0.5 up, 1.0 deep)
run from the plaza (z 0 at y -2) up to the porch (z 4.0, y -10 .. -14) and the big double doors (y -14.3), with
the meeting sign beside them. Actors stand on the plaza around the origin; a skater rides down the steps toward +y
(step k: y -2 - k .. -3 - k, top z 0.5 * (k + 1)). Lamps, trees and houses around the plaza.
Cameras behind the actors (-y, az ~150-210) sit inside the stone steps (solid frames): shoot from the plaza side.
"""
import math

import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, grass_mat

STEP_H, STEP_D, N_STEPS = 0.5, 1.0, 8
STEP_Y0 = -2.0                     # front edge of the bottom step
PORCH_Z = STEP_H * N_STEPS         # 4.0
FACADE_Y = -14.3


def step_z(y):
    """Top of the stairs under a point at y (0 on the plaza, PORCH_Z on the porch)."""
    if y >= STEP_Y0:
        return 0.0
    k = int((STEP_Y0 - y) // STEP_D)
    return min(PORCH_Z, STEP_H * (k + 1))


CHAIR_ROWS = (4.0, 9.0, 14.0)                 # square_nye: 3 rows x 5 kitchen chairs (y 14 = the row nearest the
CHAIR_XS = (-10.0, -5.0, 0.0, 5.0, 10.0)      # camera), all facing +y; stand people on them with "perch" 1.7
TOWER_CLOCK = (0.0, -18.3, 24.7)              # square_nye: where the plan's "tower_clock" prop goes (dial centre z 27.5)


def build(rng, lk, nye=False):
    if nye:                                   # LEAP Year: New Year's Eve at midnight, snow on the ground
        plane("ths_grass", -400, -400, 400, 400, -0.02, _noise_mat("ths_snow", "#eef3fb", "#d9e2f0", scale=4.0,
                                                                   rough=0.9, bump=0.08, detail=2))
    else:
        plane("ths_grass", -400, -400, 400, 400, -0.02, grass_mat("ths_grass"))
    paving = _noise_mat("ths_paving", "#cfc8bc", "#b9b2a6", scale=3.0, rough=0.8, bump=0.12, detail=3)
    stone = _noise_mat("ths_stone", "#ece6da", "#dcd5c7", scale=6.0, rough=0.7, bump=0.06, detail=2)
    white, trim = mat("ths_white", "#f5f1e8", 0.7), mat("ths_trim", "#ffffff", 0.5)
    roof = mat("ths_roof", "#4b5563", 0.7)
    wood, gold = mat("ths_door", "#7c4a22", 0.55), mat("ths_gold", "#eab308", 0.25)
    glass = emit_mat("ths_glass_nye", "#ffc477", 1.6) if nye else emit_mat("ths_glass", "#bcd7f0", 0.6)
    sign = mat("ths_sign", "#1e3a5f", 0.6)

    G = Batch("ths_ground")
    G.box((0.0, 14.0, 0.02), (60.0, 34.0, 0.04), paving)                      # the plaza in front
    G.box((0.0, -20.0, 0.02), (90.0, 30.0, 0.04), paving)
    G.build()

    St = Batch("ths_steps")
    for k in range(N_STEPS):                                                   # steps, each a full-depth block
        y0 = STEP_Y0 - k * STEP_D
        top = STEP_H * (k + 1)
        St.box((0.0, (y0 + FACADE_Y) / 2, top / 2), (26.0, y0 - FACADE_Y, top), stone)
        St.box((0.0, y0 - 0.05, top - 0.03), (26.0, 0.12, 0.06), trim)      # nosing
    for sx in (-1, 1):                                                         # side walls of the stairs
        St.box((sx * 13.6, (STEP_Y0 + FACADE_Y) / 2, PORCH_Z / 2 + 0.4), (1.2, STEP_Y0 - FACADE_Y, PORCH_Z + 0.8), white)
    St.build()

    F = Batch("ths_facade")
    W, Hf = 44.0, 18.0
    F.box((0.0, FACADE_Y - 10.0, PORCH_Z + Hf / 2), (W, 20.0, Hf), white)       # the hall
    F.box((0.0, FACADE_Y - 10.0, PORCH_Z + Hf + 0.4), (W + 1.5, 21.0, 0.8), trim)
    for x in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5):                              # columns on the porch
        if abs(x) < 3:
            continue
        F.box((x, -11.5, PORCH_Z + 0.4), (2.0, 2.0, 0.8), trim)
        F.box((x, -11.5, PORCH_Z + 6.6), (1.5, 1.5, 11.6), stone)
        F.box((x, -11.5, PORCH_Z + 12.6), (2.0, 2.0, 0.6), trim)
    F.box((0.0, -11.5, PORCH_Z + 13.4), (26.0, 3.2, 1.0), trim)              # entablature
    for i in range(8):                                                         # stepped pediment
        F.box((0.0, -11.6, PORCH_Z + 14.2 + i * 0.6), (24.0 - i * 3.0, 3.0, 0.6), white)
    for sx in (-1, 1):                                                         # double doors
        F.box((sx * 1.6, FACADE_Y + 0.15, PORCH_Z + 3.9), (3.1, 0.3, 7.8), wood)
        F.box((sx * 0.4, FACADE_Y + 0.35, PORCH_Z + 3.0), (0.2, 0.25, 1.1), gold)
    F.box((0.0, FACADE_Y + 0.05, PORCH_Z + 4.2), (7.2, 0.2, 8.6), trim)
    for x in (-17.0, -12.0, 12.0, 17.0):                                       # windows
        for z in (PORCH_Z + 4.0, PORCH_Z + 11.0):
            F.box((x, FACADE_Y + 0.05, z), (3.0, 0.2, 4.4), trim)
            F.box((x, FACADE_Y + 0.15, z), (2.4, 0.1, 3.8), glass)
    # clock tower
    F.box((0.0, FACADE_Y - 8.0, PORCH_Z + Hf + 5.0), (8.0, 8.0, 10.0), white)
    F.box((0.0, FACADE_Y - 8.0, PORCH_Z + Hf + 10.4), (9.0, 9.0, 0.8), trim)
    F.cone((0.0, FACADE_Y - 8.0, PORCH_Z + Hf + 10.8), 6.2, 0.2, 6.0, roof, sides=4, rot=math.radians(45))
    F.build()
    import proplib                                                             # the clock face (toward +y)
    if not nye:                               # square_nye: the plan's gold "tower_clock" prop goes here instead
        ck = proplib.Kit("ths_clock")
        cz, cy = PORCH_Z + Hf + 5.5, FACADE_Y - 3.95
        ck.cyl(2.6, 0.2, (0.0, cy, cz), "#fdfcf7", rot=(90, 0, 0), sides=32)
        ck.torus(2.6, 0.22, (0.0, cy + 0.05, cz), "#1f2937", rot=(90, 0, 0))
        ck.box((0.16, 0.08, 1.6), (0.0, cy + 0.16, cz + 0.7), "#111111", bevel=0.0)
        ck.box((1.2, 0.08, 0.2), (-0.5, cy + 0.18, cz), "#111111", bevel=0.0)

    # the meeting sign beside the doors (readable from the plaza)
    F2 = Batch("ths_sign")
    F2.box((7.0, FACADE_Y + 0.35, PORCH_Z + 3.6), (5.6, 0.2, 3.6), sign)
    F2.box((7.0, FACADE_Y + 0.3, PORCH_Z + 3.6), (5.9, 0.15, 3.9), gold)
    F2.box((7.0, FACADE_Y + 0.2, PORCH_Z + 0.9), (0.3, 0.3, 1.8), gold)
    F2.build()
    lines = ((("HAPPY", 0.9), ("NEW YEAR!", 0.75)) if nye else
             (("TOWN MEETING", 0.62), ("EVERY SATURDAY", 0.5), ("ATTENDANCE REQUIRED", 0.42), ("- MAYOR PLANK", 0.42)))
    for i, (line, sz) in enumerate(lines):
        K.text(line, (7.0, FACADE_Y + 0.5, PORCH_Z + (4.5 - i * 1.2 if nye else 4.85 - i * 0.82)), sz, "#fde68a")
    K.text("TOWN HALL", (0.0, -10.0, PORCH_Z + 13.4), 1.3, "#1f2937")

    for x in (-16.0, 16.0):                                                    # lamps, trees, bushes around the plaza
        K.place("lamp", (x, 2.0, 0.0), yaw=180, scale=0.9, occ=True)
    for (x, y, s) in ((-26.0, 4.0, 0.9), (26.0, 6.0, 1.0), (-34.0, -8.0, 1.1), (34.0, -6.0, 1.0)):
        K.place("17280628013", (x, y, 0.0), yaw=rng.uniform(0, 360), scale=s, occ=True)
    for x in (-20.0, -15.0, 15.0, 20.0):
        K.place("bush", (x, -3.0, 0.0), yaw=rng.uniform(0, 360), scale=0.9, occ=True)
    for (key, x, y, yaw) in ((K.M["houses"][0], -50.0, 30.0, 180), (K.M["houses"][1], 52.0, 34.0, 180),
                             (K.M["houses"][2], -60.0, -40.0, 90)):
        K.place(key, (x, y, 0.0), yaw=yaw, scale=1.0)
    if nye:
        _nye(rng)
        return
    K.area_light((0.0, 6.0, 14.0), (30.0, 20.0), 500.0, "#fff6e6", shadow=False)


def _lib(name, x, y, z=0.0, yaw=0.0):
    import proplib
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    return r


def _nye(rng):
    """square_nye (LEAP Year): the kitchen chairs, the JUMP AT TWELVE! banner on two posts, string lights on poles
    round the plaza, a cocoa table, and warm light over the crowd. The snowbank is a plan prop (the ending)."""
    import sets as S
    for y in CHAIR_ROWS:
        for x in CHAIR_XS:
            _lib("kitchen_chair", x, y, yaw=rng.uniform(-4, 4))
    pole = mat("ths_pole", "#2b2f36", 0.5)
    P = Batch("ths_nye_poles")
    for x in (-7.6, 7.6):                                       # the banner's posts, just in front of the steps
        P.box((x, 0.4, 5.2), (0.25, 0.25, 10.4), pole)
    P.box((0.0, 0.4, 10.3), (15.4, 0.12, 0.12), pole)
    corners = [(-23.0, -0.5), (23.0, -0.5), (23.0, 24.0), (-23.0, 24.0)]
    for x, y in corners:                                        # string-light poles round the plaza
        P.box((x, y, 6.6), (0.3, 0.3, 13.2), pole)
    P.build()
    _lib("jump_banner", 0.0, 0.45, z=7.4)
    wire, bulb = mat("ths_wire", "#1f2328", 0.6), emit_mat("ths_bulb", "#ffb547", 6.0)
    L = Batch("ths_nye_lights")

    def strand(a, b, z, sag, n):                            # no bulb at the ends: they'd sit inside the pole
        for k in range(1, n):                               # (and repeat where strands meet)
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zz = z - sag * math.sin(math.pi * t)
            L.box((x, y, zz + 0.1), (0.06, 0.06, 0.2), wire)
            L.cone((x, y, zz - 0.2), 0.17, 0.1, 0.34, bulb, sides=6)
    for a, b in zip(corners, corners[1:] + corners[:1]):
        strand(a, b, 13.0, 1.0, 26)
    strand(corners[0], corners[2], 13.0, 1.0, 34)             # two diagonals high over the chairs (clear of heads
    strand(corners[1], corners[3], 13.0, 1.0, 34)             # in the low wides)
    L.build(shadows=False)
    T = Batch("ths_nye_table")                                  # the cocoa table, screen-left of the rows
    T.box((17.0, 10.0, 1.9), (4.0, 2.0, 0.16), mat("ths_cloth", "#b91c1c", 0.8))
    for sx in (-1, 1):
        T.box((17.0 + sx * 1.8, 10.0, 0.92), (0.16, 1.7, 1.84), pole)      # top inside the cloth, not flush
    T.build()
    for i, dx in enumerate((-1.2, -0.4, 0.5, 1.3)):
        _lib("mug", 17.0 + dx, 10.0 + (0.3 if i % 2 else -0.3), z=1.99, yaw=rng.uniform(0, 360))
    for x, y in ((0.0, 7.0), (0.0, 18.0)):                     # warm light from the strings over the crowd
        S.point((x, y, 10.5), "#ffb86b", 900.0, 6.0)
    K.area_light((0.0, 26.0, 9.0), (26.0, 6.0), 180.0, "#c8d4ff", shadow=False)   # a cool fill on the faces
