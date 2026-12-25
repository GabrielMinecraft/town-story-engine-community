"""xmas_home: a cosy living room on Christmas Eve (saved set; metadata in xmas_home.json). Fireplace with stockings
on the back wall, snowy window, sofa, rug, a clock on the wall. Walls are cutaways. Tree/presents are props."""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat
import importlib.util
import os

_sp = importlib.util.spec_from_file_location("xt", os.path.join(os.path.dirname(os.path.abspath(__file__)), "xmas_town.py"))
_xt = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(_xt)
X, Y, H = 14.0, 10.0, 11.0


def build(rng, lk):
    dark = bool(lk.get("lights_out"))
    plane("xh_floor", -X - 20, -Y - 20, X + 20, Y + 20, 0.0,
          _noise_mat("xh_floor", "#a8713f", "#8f5c32", scale=6.0, rough=0.5, bump=0.1, detail=2))
    wallm, low, trim = mat("xh_wall", "#2f6b57", 0.85), mat("xh_low", "#7d4a2a", 0.6), mat("xh_trim", "#fff3dc", 0.5)
    gold = mat("xh_gold", "#ffd34d", 0.35)

    def wall(name, c, size, p, n, extra=None):
        B = Batch(name)
        B.box((c[0], c[1], H / 2), (size[0], size[1], H), wallm)
        B.box((c[0], c[1], 1.5), (size[0] + .1, size[1] + .1, 3), low)
        B.box((c[0], c[1], 3.1), (size[0] + .2, size[1] + .2, .3), trim)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        y = -Y
        brick, dk = mat("xh_brick", "#9b4a3c", 0.85), mat("xh_dark", "#1a0f0c", 0.9)
        B.box((0, y + .9, 3), (8.4, 1.8, 6), brick)
        B.box((0, y + .9, 8.6), (5.6, 1.6, 5), brick)
        B.box((0, y + 1.3, 2.2), (4.4, 1.2, 4.0), dk)
        B.box((0, y + 1.2, 6.2), (9.6, 2.6, .5), low)
        for k in range(5):
            B.box((-1.2 + k * .6, y + 1.95, .9 + (k % 2) * .5), (.5, .2, 1.0 + (k % 3) * .5),
                  emit_mat("xh_fire%d" % (k % 2), ("#ff8a2a", "#ffd04a")[k % 2], 3.5))
        for k, c in enumerate(("#d62839", "#2e9e5b", "#d62839", "#ff77b7")):
            x = -3.4 + k * 2.27
            B.box((x, y + 2.6, 5.0), (.8, .35, 1.7), mat("xh_st%d" % k, c, 0.8))
            B.box((x + .25, y + 2.6, 4.2), (1.3, .35, .6), mat("xh_st%d" % k, c, 0.8))
            B.box((x, y + 2.62, 5.8), (1.0, .42, .4), trim)
        _xt.clock_face(B, (0, y + 1.75, 8.9), 1.45, 11 if lk.get("clock", "11:58") == "11:58" else 0,
                       58 if lk.get("clock", "11:58") == "11:58" else 0, glow=.9)
        B.box((9.2, y + .1, 6), (5.4, .3, 5), trim)                       # snowy window
        B.box((9.2, y + .22, 6), (4.8, .2, 4.4), emit_mat("xh_night", "#24427e", 1.0))
        B.box((9.2, y + .36, 6), (.25, .2, 4.4), trim)
        B.box((9.2, y + .36, 6), (4.8, .2, .25), trim)
        for k in range(16):
            B.box((7.1 + (k * 37 % 42) / 10, y + .35, 4 + (k * 53 % 40) / 10), (.16, .05, .16), emit_mat("xh_flake", "#ffffff", 1.4))
        for s in (-1, 1):
            B.box((9.2 + s * 3.1, y + .5, 5.8), (1.1, .5, 6.2), mat("xh_curtain", "#b3202a", 0.85))
        for k in range(21):                                              # lights along the wall
            B.box((-13 + k * 1.3, y + .4, 10.1 - .5 * math.sin(math.pi * (k % 5) / 5)), (.35, .35, .45),
                  mat("xh_boff", "#4a5272", .4) if dark else emit_mat("xh_b%d" % (k % 4), ("#ff4d4d", "#ffd84d", "#4dff88", "#58b8ff")[k % 4], 3))

    def left(B):
        B.box((-X + .2, 1, 4), (.3, 4.8, 8), trim)
        B.box((-X + .35, 1, 3.8), (.3, 4, 7.4), mat("xh_door", "#b3202a", 0.5))
        B.box((-X + .6, 2.4, 3.7), (.3, .35, .35), gold)
        for k, z in ((-6, 6.5), (6.5, 6.5)):
            B.box((-X + .15, k, z), (.2, 2.8, 2.2), gold)
            B.box((-X + .28, k, z), (.1, 2.3, 1.7), mat("xh_pic", "#8ecae6", 0.7))

    def right(B):
        for k, z in ((-5, 6.5), (0, 7), (5, 6.5)):
            B.box((X - .15, k, z), (.2, 2.6, 2.4), gold)
            B.box((X - .28, k, z), (.1, 2.1, 1.9), mat("xh_pic%d" % k, "#ffd6a5", 0.7))
        B.box((X - 1.3, 2, 1.0), (2.4, 8.4, 2.0), mat("xh_sofa", "#3a5fa8", 0.9))
        B.box((X - .5, 2, 2.6), (1.0, 8.4, 3.0), mat("xh_sofa", "#3a5fa8", 0.9))

    wall("xh_back", (0, -Y - .25), (2 * X, .5), (0, -Y, 0), (0, 1, 0), back)
    wall("xh_front", (0, Y + .25), (2 * X, .5), (0, Y, 0), (0, -1, 0))
    wall("xh_left", (-X - .25, 0), (.5, 2 * Y), (-X, 0, 0), (1, 0, 0), left)
    wall("xh_right", (X + .25, 0), (.5, 2 * Y), (X, 0, 0), (-1, 0, 0), right)
    R = Batch("xh_rug")
    R.cone((0, 0, 0), 7, 7, .06, mat("xh_rug", "#c1323b", 0.95), sides=30)
    R.cone((0, 0, 0), 5.6, 5.6, .08, mat("xh_rug2", "#fff3dc", 0.95), sides=30)
    R.cone((0, 0, 0), 4.8, 4.8, .10, mat("xh_rug3", "#2e8b57", 0.95), sides=30)
    R.build(shadows=False)
    C = Batch("xh_ceiling")
    C.box((0, 0, H + .2), (2 * X + 40, 2 * Y + 40, .4), mat("xh_ceiling", "#f3e4c8", 0.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, 2, H - .5), (7, 7), 260.0 if dark else 850.0, "#9fb4ff" if dark else "#ffe2b8", square=True)
    S.point((0, -6.4, 2.2), "#ff9a3c", 260.0, .5).data.use_shadow = False
