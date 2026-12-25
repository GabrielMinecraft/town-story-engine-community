"""clock_room: the room at the top of the clock tower (saved set; metadata in clock_room.json). The giant glowing clock
face seen from inside on the back wall, turning-looking brass gears, shelves of glowing jars on every wall. The
giant winding key is a prop (giant_key). Look key "jars_empty": True = every jar opened and dark."""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat
import importlib.util
import os

_sp = importlib.util.spec_from_file_location("xt", os.path.join(os.path.dirname(os.path.abspath(__file__)), "xmas_town.py"))
_xt = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(_xt)
X, Y, H = 15.0, 11.0, 17.0


def gear(B, c, r, m, axis="y", teeth=12, t=.6):
    x, y, z = c
    n = 24
    for k in range(n):
        a = math.pi * (k + .5) / n
        w, h = math.pi / n * r * math.sin(a) + .02, 2 * r * math.sin(a)
        if axis == "y":
            B.box((x + math.cos(a) * r, y, z), (max(w, .06), t, h), m)
        else:
            B.box((x, y + math.cos(a) * r, z), (t, max(w, .06), h), m)
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        u, v = math.cos(a) * r * 1.06, math.sin(a) * r * 1.06
        s = r * .24
        B.box((x + u, y, z + v) if axis == "y" else (x, y + u, z + v), (s, t, s) if axis == "y" else (t, s, s), m)


def jar(B, x, y, z, col, lid, s=1.0, empty=False):
    B.cone((x, y, z), .55 * s, .55 * s, 1.25 * s, mat("cr_glass", "#8ea6c8", 0.1) if empty else
           emit_mat("cr_jar" + col.strip("#"), col, 1.9), sides=12)
    if not empty:
        B.cone((x, y, z + .2 * s), .57 * s, 0, .8 * s, emit_mat("cr_tree", "#2fae62", 1.0), sides=5)
        B.cone((x, y, z + 1.25 * s), .48 * s, .48 * s, .24 * s, lid, sides=12)


def build(rng, lk):
    empty = bool(lk.get("jars_empty"))
    plane("cr_floor", -X - 20, -Y - 20, X + 20, Y + 20, 0.0,
          _noise_mat("cr_floor", "#6b4a35", "#573a28", scale=5.0, rough=0.6, bump=0.12, detail=2))
    st, st2 = mat("cr_wall", "#544a78", 0.9), mat("cr_wall2", "#443a66", 0.9)
    brass, bdk, wood = mat("cr_brass", "#d9a033", 0.35), mat("cr_brass2", "#9a6420", 0.4), mat("cr_wood", "#7a4d2c", 0.7)
    cols = ("#ffd166", "#ff8fab", "#8fe3ff", "#c6ff8f")

    def wall(name, c, size, p, n, extra):
        B = Batch(name)
        B.box((c[0], c[1], H / 2), (size[0], size[1], H), st)
        for z in range(0, 17, 4):
            B.box((c[0], c[1], z + .2), (size[0] + .12, size[1] + .12, .4), st2)
        extra(B)
        cutaway(B.build(), p, n)

    def shelves(B, along, c, lo, hi, side):
        for z in (2.2, 4.9, 7.6, 10.3):
            mid, L = (lo + hi) / 2, hi - lo
            if along == "x":
                B.box((mid, c + side * .9, z), (L, 1.8, .25), wood)
            else:
                B.box((c + side * .9, mid, z), (1.8, L, .25), wood)
            n = int(L / 1.75)
            for k in range(n):
                u = lo + (k + .5) * L / n
                j = rng.randrange(4)
                jar(B, *((u, c + side * .9) if along == "x" else (c + side * .9, u)), z + .12, cols[j], brass, empty=empty)

    def back(B):
        _xt.clock_face(B, (0, -Y + .2, 9.6), 6.2, 0, 0, glow=1.5, back="#ffe3a0")
        shelves(B, "x", -Y, -X + .6, -7.4, 1)
        shelves(B, "x", -Y, 7.4, X - .6, 1)
        gear(B, (-6.6, -Y + .9, 14.2), 2.2, bdk)
        gear(B, (6.8, -Y + .9, 14.0), 2.6, brass)

    wall("cr_back", (0, -Y - .25), (2 * X, .5), (0, -Y, 0), (0, 1, 0), back)
    wall("cr_front", (0, Y + .25), (2 * X, .5), (0, Y, 0), (0, -1, 0), lambda B: shelves(B, "x", Y, -10, 10, -1))
    wall("cr_left", (-X - .25, 0), (.5, 2 * Y), (-X, 0, 0), (1, 0, 0),
         lambda B: (shelves(B, "y", -X, -7, 9, 1), gear(B, (-X + .8, 0, 14), 2.5, brass, "x")))
    wall("cr_right", (X + .25, 0), (.5, 2 * Y), (X, 0, 0), (-1, 0, 0),
         lambda B: (shelves(B, "y", X, -7, 9, -1), gear(B, (X - .8, 2, 14), 2.7, bdk, "x")))
    C = Batch("cr_ceiling")
    C.box((0, 0, H + .2), (2 * X + 40, 2 * Y + 40, .4), st2)
    for x in (-10, 0, 10):
        C.box((x, 0, H - .5), (.9, 2 * Y, .9), wood)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, 3, H - .8), (8, 8), 900.0, "#ffe9c4", square=True)
    S.point((0, -7.5, 9), "#ffd070", 700.0, 1.5).data.use_shadow = False
    S.point((-10, 2, 6), "#8fd0ff", 260.0, 1.0).data.use_shadow = False
    S.point((10, 2, 6), "#ff9fc0", 260.0, 1.0).data.use_shadow = False
