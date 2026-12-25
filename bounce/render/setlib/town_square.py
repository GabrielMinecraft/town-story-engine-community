"""town_square: the town square with the big clock tower (saved set; metadata in town_square.json). Day look.

The clock tower stands behind the actors (-y): base x -6..6, y -30..-20, 44 studs tall with a pointed roof and
a bell arch. Its clock (radius 5) faces the camera at (0, -19.7, 31); hands are lib props (clock_hand, yaw 90,
pitch = -clock angle). Wide stone steps lead up to an arched door (steps y -19.5..-13, top z 2.5). A row of
colourful shops (awnings, windows) closes the square on both sides of the tower (y -22), benches, lamp posts,
planters and trees around a concrete plaza; a park lawn toward the camera.
From noahchowdhury963-hue's fork (2026-12-23).
"""
import math

import proplib
import sets as S
import sets_school as K
from sets import Batch, plane, mat, emit_mat

TOWER_Y = -20.0          # front face of the tower
CLOCK = (0.0, -19.7, 31.0)
CLOCK_R = 5.0


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0, pitch=0.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def build(rng, lk):
    plane("ts_lawn", -900, -900, 900, 900, 0.0, S.grass_mat("ts_lawn"))
    plaza = S.concrete_mat("ts_plaza", "#d9d2c5")
    G = Batch("ts_ground")
    G.box((0, -6, 0.05), (110, 34, 0.1), plaza)
    G.box((0, 40, 0.04), (8, 60, 0.08), plaza)                                   # path toward the camera
    trim = mat("ts_kerb", "#a8a29e", 0.8)
    G.box((0, 11.2, 0.15), (110, 0.6, 0.3), trim)
    G.build()
    # ---- clock tower
    T = Batch("ts_tower")
    stone, stone2 = mat("ts_stone", "#c9b79c", 0.85), mat("ts_stone2", "#b39f82", 0.85)
    roof, dark = mat("ts_roof", "#7f1d1d", 0.7), mat("ts_dark", "#3f3a36", 0.9)
    T.box((0, -25, 22), (12, 10, 44), stone)
    for z in range(2, 44, 6):                                                   # stone bands
        T.box((0, -25, z), (12.4, 10.4, 0.5), stone2)
    for x in (-6.2, 6.2):                                                       # corner pillars
        T.box((x, TOWER_Y - 0.2, 22), (1.2, 1.2, 44), stone2)
    T.box((0, -25, 44.5), (13.5, 11.5, 1.0), stone2)                            # cornice
    T.cone((0, -25, 45), 8.5, 0.3, 14, roof, 4, 0.125)                          # pointed roof
    T.box((0, TOWER_Y + 0.05, 40), (5, 0.3, 5), dark)                           # bell arch opening
    T.cone((0, TOWER_Y - 1.0, 38.6), 1.5, 0.9, 2.2, mat("ts_bell", "#d4a017", 0.3), 10)    # the bell
    T.box((0, TOWER_Y + 0.1, 5.5), (4.6, 0.3, 7), mat("ts_door", "#6b3e1f", 0.7))           # door on the landing
    T.box((0, TOWER_Y + 0.15, 9.3), (5.4, 0.4, 0.6), stone2)
    # wide steps up to the door
    for i in range(5):                                                         # top step = landing height 2.5
        h, yf = 2.5 - 0.5 * i, -18.0 + 1.3 * i
        T.box((0, (-20.0 + yf) / 2, h / 2), (12, yf + 20.0, h), stone2 if i % 2 else stone)
    T.build()
    _lib("clock_face", CLOCK[0], CLOCK[1], CLOCK[2] - CLOCK_R, 0, CLOCK_R)
    # ---- shops around the square
    P = Batch("ts_shops")
    cols = ("#f9a8d4", "#fde68a", "#a7f3d0", "#bfdbfe", "#fca5a5", "#ddd6fe", "#fed7aa")
    aw = ("#dc2626", "#2563eb", "#16a34a", "#9333ea", "#ea580c")
    glass = emit_mat("ts_window", "#fff3c4", 0.6)
    wood = mat("ts_wood", "#7c4a24", 0.7)
    k = 0
    for side in (-1, 1):
        x = side * 10.0
        while abs(x) < 70:
            w = rng.choice((9.0, 10.0, 11.0))
            cx = x + side * w / 2
            h = rng.choice((12.0, 14.0, 16.0))
            c = mat("ts_shop%d" % k, cols[k % len(cols)], 0.8)
            P.box((cx, -27, h / 2), (w - 0.3, 10, h), c)
            P.box((cx, -21.9, h + 0.4), (w, 0.8, 0.8), trim)
            P.box((cx, -21.85, 3.2), (w * 0.55, 0.2, 3.6), glass)                     # shop window
            P.box((cx + side * w * 0.33, -21.85, 2.4), (1.8, 0.25, 4.8), wood)      # door
            for wx in (-w * 0.25, w * 0.25):                                         # upstairs windows
                P.box((cx + wx, -21.85, h - 4.5), (2.0, 0.2, 2.6), glass)
            a = mat("ts_awn%d" % k, aw[k % len(aw)], 0.6)
            for j in range(int(w * 0.6 / 0.8)):                                     # striped awning
                P.box((cx - w * 0.3 + 0.4 + j * 0.8, -20.8, 6.2), (0.8, 2.2, 0.25),
                      a if j % 2 else mat("ts_white", "#ffffff", 0.6))
            x += side * w
            k += 1
    P.build()
    # ---- plaza furniture
    for x in (-18.0, 18.0):
        K.place("park_bench", (x, -10.5, 0.0), yaw=0, occ=True)
    for x in (-28.0, -12.0, 12.0, 28.0):
        K.place("lamp", (x, -14.5, 0.1), yaw=0, scale=0.9, occ=True)
    L = Batch("ts_planters")
    leaf, trunk = mat("ts_leaf", "#3fa548", 0.8), mat("ts_trunk", "#7a4a2c", 0.9)
    pot = mat("ts_pot", "#a16207", 0.8)
    for (x, y) in ((-34, -8), (34, -8), (-40, 6), (40, 6)):
        L.box((x, y, 0.6), (3.2, 3.2, 1.2), pot)
        K._round_tree(L, x, y, 1.1, leaf, trunk, rng)
    for i in range(60):                                                         # park trees toward the camera
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(30, 160)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y < 14 or abs(x) < 8 + 0.3 * y:
            continue
        K._round_tree(L, x, y, rng.uniform(1.0, 1.7), leaf, trunk, rng)
    L.build()
