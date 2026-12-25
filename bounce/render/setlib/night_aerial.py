"""night_aerial: high over the snowy town at midnight, standing in the Old Year's left palm (saved set; metadata in
night_aerial.json). LEAP Year, 2026-12-22.

The floor is the palm (`oy_palm`, built here at actor scale, top at z 0): ~14 wide (x) x 11 deep (y), four fingers
curled up along -x (screen-right) into a ~2-stud lip, the thumb rising ~5 at the back (-y), the heel, wrist and the
grey robe cuff along +x (screen-left), a ~1-stud lip on the camera side (+y). The piece is open-backed: never shoot
from beyond its -y / +x edges.

85 studs below (z -85): the snowy town at night: a grid of streets with string-light dots, houses with snowy roofs
and lit amber windows on about half, pines, and the square (centre (0, -15)) with rows of chairs and a gold clock
tower whose face glows (the brightest thing down there). Leo's street runs along +x (where the Old Year came from:
he walks screen left -> right, toward -x); Mr. Fogg's house at (46, 6) is the dark one with a hole in its roof.
The navy star sky comes from the look (`night_sky`); a moon hangs far out on the camera side (+y). Light: moonlight
from above (the look's sun), a warm town glow from below-front on the palm and the faces, a soft cool front fill.

Without the palm (the fall, the giant from below): "look": {"base": "night_sky", "palm": false} hides nothing in the
town but leaves out the palm piece.
"""
import math

import proplib
import sets_school as K
from sets import Batch, mat, emit_mat, plane

TOWN_Z = -85.0
SQUARE = (0.0, -15.0)
FOGG_HOUSE = (46.0, 6.0)
SKIN, SKIN2, CREASE = "#e7b896", "#f0c7a6", "#c99577"
ROBE, ROBE_DARK = "#9aa0ab", "#6b707b"


def town_night(rng, z=TOWN_Z, spread=260.0):
    snow = mat("na_snow", "#b9c6de", 0.7)
    plane("na_ground", -spread * 2, -spread * 2, spread * 2, spread * 2, z, snow)
    walls = [mat("na_wall%d" % i, c, 0.8) for i, c in enumerate(("#b8604f", "#d8c49c", "#6f86ad", "#a3b57a", "#c896b6"))]
    roof = mat("na_roof", "#dde6f4", 0.6)
    road = mat("na_road", "#59627a", 0.9)
    lit = emit_mat("na_window", "#ffc46b", 6.0)
    dark_win = mat("na_window_dark", "#1b2233", 0.4)
    bulbs = [emit_mat("na_bulb%d" % i, c, 8.0) for i, c in enumerate(("#ffd166", "#ff6b6b", "#7bdff2", "#b5f27b"))]
    pine, trunk = mat("na_pine", "#24493a", 0.8), mat("na_trunk", "#4a2f1c", 0.8)
    B = Batch("na_town")
    L = Batch("na_lights")
    for k in range(-6, 7):                                   # streets + string-light dots along them
        B.box((k * 40.0, 0.0, z + 0.05), (6.0, spread * 2, 0.1), road)
        B.box((0.0, k * 40.0, z + 0.05), (spread * 2, 6.0, 0.1), road)
        if abs(k) <= 3:
            for j in range(-30, 31):
                L.box((k * 40.0 + 3.4, j * 4.0, z + 0.6), (0.5, 0.5, 0.5), bulbs[(j + k) % 4])
                L.box((j * 4.0, k * 40.0 + 3.4, z + 0.6), (0.5, 0.5, 0.5), bulbs[(j - k) % 4])
    sq0, sq1 = SQUARE
    for i in range(-6, 6):
        for j in range(-6, 6):
            cx0, cy0 = i * 40.0 + 20.0, j * 40.0 + 20.0
            if abs(cx0 - sq0) < 25 and abs(cy0 - sq1) < 25:
                continue                                     # the square's block
            for q in range(rng.randint(2, 4)):
                cx = cx0 + rng.uniform(-11, 11)
                cy = cy0 + rng.uniform(-11, 11)
                if math.hypot(cx - FOGG_HOUSE[0], cy - FOGG_HOUSE[1]) < 12:
                    continue
                w, d, h = rng.uniform(6, 10), rng.uniform(6, 9), rng.uniform(5, 8)
                B.box((cx, cy, z + h / 2), (w, d, h), walls[rng.randrange(len(walls))])
                B.box((cx, cy, z + h + 0.9), (w + 0.8, d + 0.8, 1.8), roof)
                for fx in (-0.25, 0.25):                     # two windows on the front (+y) and one side
                    on = rng.random() < 0.55
                    B.box((cx + fx * w, cy + d / 2 + 0.05, z + h * 0.6), (1.4, 0.12, 1.4), lit if on else dark_win)
                B.box((cx + w / 2 + 0.05, cy, z + h * 0.6), (0.12, 1.4, 1.4), lit if rng.random() < 0.5 else dark_win)
            for q in range(3):
                px, py = i * 40.0 + rng.uniform(4, 36), j * 40.0 + rng.uniform(4, 36)
                if abs(px - sq0) < 18 and abs(py - sq1) < 18:
                    continue
                B.box((px, py, z + 1.0), (0.8, 0.8, 2.0), trunk)
                B.cone((px, py, z + 2.0), 3.0, 0.0, 7.0, pine, sides=6, rot=rng.uniform(0, 1))
    # Mr. Fogg's house: the only dark windows on Leo's street, a black hole torn in the roof
    fx_, fy_ = FOGG_HOUSE
    B.box((fx_, fy_, z + 3.5), (9.0, 8.0, 7.0), walls[2])
    B.box((fx_, fy_, z + 7.9), (9.8, 8.8, 1.8), roof)
    B.box((fx_ + 1.0, fy_ + 0.5, z + 8.85), (3.4, 3.0, 0.2), mat("na_hole", "#07080c", 0.9))
    for k in range(5):                                       # broken roof bits round the hole
        B.box((fx_ + 1.0 + rng.uniform(-2.4, 2.4), fy_ + 0.5 + rng.uniform(-2.2, 2.2), z + 9.0),
              (rng.uniform(0.5, 1.0), rng.uniform(0.4, 0.8), 0.4), mat("na_roof_bit", "#5a4636", 0.8))
    for fx in (-2.2, 2.2):
        B.box((fx_ + fx, fy_ + 4.05, z + 4.2), (1.4, 0.12, 1.4), dark_win)
    B.build()
    L.build(shadows=False)
    _square(rng, z)


def _square(rng, z):
    """The town square from 85 up: a pale plaza, rows of chairs (dots), a ring of string lights, the gold clock tower
    (~4 x 4 x 15 with a glowing face on every side and a pointed roof)."""
    sx, sy = SQUARE
    P = Batch("na_square")
    P.box((sx, sy, z + 0.08), (34.0, 34.0, 0.16), mat("na_plaza", "#cfc6b5", 0.85))
    chair = mat("na_chair", "#7a4b2a", 0.8)
    for r in range(5):                                       # rows of kitchen chairs facing the tower
        for c in range(-6, 7):
            P.box((sx + c * 2.2, sy + 4.0 + r * 2.4, z + 0.7), (1.0, 1.0, 1.2), chair)
    gold = emit_mat("na_tower_face", "#ffcc4d", 7.0)
    stone = mat("na_tower", "#8a7f74", 0.85)
    tx, ty = sx, sy - 7.0
    P.box((tx, ty, z + 7.5), (4.2, 4.2, 15.0), stone)
    for (dx, dy, w, d) in ((0, 2.15, 3.0, 0.15), (0, -2.15, 3.0, 0.15), (2.15, 0, 0.15, 3.0), (-2.15, 0, 0.15, 3.0)):
        P.box((tx + dx, ty + dy, z + 12.0), (w, d, 3.0), gold)
    P.cone((tx, ty, z + 15.0), 3.4, 0.0, 5.0, mat("na_tower_roof", "#4a5568", 0.7), sides=4, rot=math.radians(45))
    P.box((sx, sy + 17.5, z + 6.0), (14.0, 0.3, 2.2), emit_mat("na_banner", "#ff5a5a", 2.0))   # the JUMP banner
    P.build()
    R = Batch("na_square_lights")
    bulbs = [emit_mat("na_sbulb%d" % i, c, 9.0) for i, c in enumerate(("#ffd166", "#ff6b6b", "#7bdff2"))]
    for k in range(48):
        a = 2 * math.pi * k / 48
        R.box((sx + 16.5 * math.cos(a), sy + 16.5 * math.sin(a), z + 4.0), (0.7, 0.7, 0.7), bulbs[k % 3])
    R.build(shadows=False)
    K.area_light((tx, ty + 6.0, z + 14.0), (6.0, 6.0), 4000.0, "#ffcf70", shadow=False)        # its glow on the plaza


def oy_palm():
    """The Old Year's left palm at actor scale: the floor at z 0 (see the module docstring)."""
    k = proplib.Kit("oy_palm")
    k.box((14.0, 11.0, 3.2), (0.0, 0.0, -1.6), SKIN, rough=0.75, bevel=1.1)                       # the palm
    k.box((12.0, 9.0, 0.2), (0.0, 0.0, -0.02), SKIN2, rough=0.7, bevel=0.08)                       # its pad
    for (x, y, L_, a) in ((-1.0, 1.6, 9.0, 8), (0.5, -1.2, 8.0, -14), (3.4, 0.4, 5.0, 62)):        # creases
        k.box((L_, 0.22, 0.06), (x, y, 0.11), CREASE, rot=(0, 0, a), rough=0.8, bevel=0.0)
    for j, y in enumerate((-3.9, -1.3, 1.3, 3.9)):                                                 # fingers: -x lip
        h = (2.0, 2.4, 2.3, 1.8)[j]
        k.box((3.0, 2.45, 3.6), (-8.0, y, -1.2), SKIN, rough=0.75, bevel=1.0)                       # base knuckle
        k.box((2.4, 2.3, h + 1.0), (-8.6, y, h / 2 + 0.2), SKIN, rot=(0, 18, 0), rough=0.75, bevel=0.9)  # curled up
        k.box((1.0, 1.4, 0.2), (-8.9, y, h + 0.65), "#f3dccb", rot=(0, 18, 0), rough=0.4, bevel=0.08)  # nail
    k.box((3.4, 3.0, 4.2), (2.4, -6.6, 0.4), SKIN, rot=(-14, 0, 0), rough=0.75, bevel=1.1)         # thumb base
    k.box((2.8, 2.6, 3.2), (2.2, -7.1, 3.6), SKIN, rot=(-6, 0, 0), rough=0.75, bevel=1.0)          # thumb tip ~5 up
    k.box((12.0, 1.0, 1.2), (0.0, 5.25, 0.25), SKIN, rough=0.75, bevel=0.45)                       # camera-side lip
    k.box((5.0, 10.0, 5.0), (7.5, 0.0, -1.4), SKIN, rough=0.75, bevel=1.6)                         # the heel
    k.box((8.0, 8.6, 6.6), (11.5, 0.0, -3.0), SKIN, rough=0.75, bevel=1.6)                         # wrist
    k.cyl(6.6, 5.0, (15.5, 0.0, -3.0), ROBE_DARK, rot=(0, 90, 0), r2=7.0, sides=28, rough=0.9, bevel=0.2)  # cuff
    k.cyl(7.0, 26.0, (31.0, 0.0, -5.0), ROBE, rot=(0, 96, 0), r2=7.6, sides=28, rough=0.9, bevel=0.0)   # sleeve
    return k.root


def build(rng, lk):
    town_night(rng)
    if (lk or {}).get("palm", True):
        oy_palm()
        # the warm town glow from below-front on the palm and the faces; a soft cool fill from the camera side
        K.area_light((0.0, 26.0, -10.0), (24.0, 10.0), 2600.0, "#ffb070", shadow=False,
                     rot=(math.radians(-112), 0, 0))
        K.area_light((0.0, 22.0, 9.0), (20.0, 8.0), 900.0, "#aab6ff", shadow=False, rot=(math.radians(-76), 0, 0))
    k = proplib.Kit("na_moon")                                                                    # the moon, far out
    k.sphere(22.0, (60.0, 520.0, 190.0), "#fff3c4", emit=3.0, rough=0.9)
