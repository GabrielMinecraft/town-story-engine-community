"""cabin: the old man's cottage in the evening (saved set; metadata in cabin.json).

A small wooden room. The fire burns in the back wall (x -5), a low stool stands by it (propinfo seat "stool"), a workbench
is in front of the stool, and it is snowing outside the window. Walls and ceiling are cutaways.
From samjennings975-oss's fork (2026-12-22).
"""
import math

import bpy

import sets as S
import sets_school as K
import winter_kit as W
from sets import Batch, box, cutaway, emit_mat, mat, plane, _noise_mat

X0, X1, Y0, Y1, H = -13.0, 13.0, -9.0, 10.0, 12.0


def build(rng, lk):
    m = W.mats(lk)
    plane("cb_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, _noise_mat("cb_floor", "#7d5233", "#6d462b", scale=8.0, rough=0.6, bump=0.1))
    log, log2, plank = mat("cb_log", "#9b6a42", 0.8), mat("cb_log2", "#8a5c38", 0.8), mat("cb_plank", "#5e3d27", 0.8)

    def wall(name, axis, c, lo, hi, p, n, extra=None):
        B = Batch(name)
        for k in range(8):
            z, L, mid = 0.75 + k * 1.5, hi - lo, (lo + hi) / 2
            size = (L, 0.6, 1.42) if axis == "y" else (0.6, L, 1.42)
            B.box((mid, c, z) if axis == "y" else (c, mid, z), size, log if k % 2 else log2)
            B.box((mid, c, z + 0.75) if axis == "y" else (c, mid, z + 0.75), (L, 0.5, 0.1) if axis == "y" else (0.5, L, 0.1), plank)
        obs = extra(B) if extra else []
        cutaway(B.build() + (obs or []), p, n)

    def back(B):
        st = [m["stone"], m["stone2"], mat("cb_st3", "#a3a7b3", 0.9)]
        for k in range(60):                                                # the stone chimney breast
            row, col = divmod(k, 6)
            x = -5 - 4.0 + col * 1.6 + (0.5 if row % 2 else 0)
            z = 0.6 + row * 1.2
            if abs(x + 5) < 2.2 and z < 4.6:
                continue
            B.box((x, Y0 + 0.9, z), (1.52, 1.5, 1.12), st[(k * 7 + row) % 3])
        B.box((-5, Y0 + 0.55, 2.6), (4.8, 0.5, 5.2), mat("cb_soot", "#1d1715", 0.95))
        B.box((-5, Y0 + 1.5, 5.6), (9.6, 2.2, 0.6), m["dark"])                # mantel
        for x, c in ((-8.2, "#c0392b"), (-6.8, "#2e86c1"), (-2.4, "#d4ac0d")):
            B.box((x, Y0 + 1.6, 6.4), (0.8, 0.6, 1.1), mat("cb_mug" + c, c, 0.4))
        for i, (dx, r) in enumerate(((-0.9, 15), (0.8, -14), (0, 4))):
            B.box((-5 + dx, Y0 + 1.5, 0.4 + 0.35 * (i == 2)), (2.6, 0.55, 0.55), m["dark"], r)
        B.box((5.5, Y0 + 0.35, 6.2), (5.4, 0.3, 4.4), m["trim"])               # window: night and snow outside
        B.box((5.5, Y0 + 0.45, 6.2), (4.7, 0.25, 3.7), emit_mat("cb_night", "#27407c", 0.9))
        for dx, dz in ((-1.6, 1.0), (-0.7, -0.6), (0.6, 0.9), (1.6, -0.2), (1.2, 1.4), (-1.9, -1.2), (0.2, -1.3)):
            B.box((5.5 + dx, Y0 + 0.62, 6.2 + dz), (0.13, 0.05, 0.13), emit_mat("cb_flake", "#ffffff", 1.6))
        B.box((5.5, Y0 + 0.62, 6.2), (0.22, 0.2, 3.7), m["trim"])
        B.box((5.5, Y0 + 0.62, 6.2), (4.7, 0.2, 0.22), m["trim"])
        B.box((5.5, Y0 + 0.75, 4.35), (4.4, 0.5, 0.3), m["cap"])
        for sx in (-1, 1):
            B.box((5.5 + sx * 2.9, Y0 + 0.7, 6.0), (1.0, 0.4, 5.2), mat("cb_curtain", "#b03a48", 0.8))
        return []
    wall("cb_back", "y", Y0, X0, X1, (0, Y0, 0), (0, 1, 0), back)
    wall("cb_front", "y", Y1, X0, X1, (0, Y1, 0), (0, -1, 0))
    wall("cb_left", "x", X0, Y0, Y1, (X0, 0, 0), (1, 0, 0),
         lambda B: [B.box((X0 + 0.5, -2 + 2.1 * k, 7.5), (0.3, 0.3, 0.5), m["dark"]) for k in range(3)] and
         [B.box((X0 + 0.6, -2 + 2.1 * k, 6.0), (0.4, 1.3, 2.8), mat("cb_coat%d" % k, c, 0.8)) for k, c in enumerate(("#355c7d", "#6c5b7b", "#8d5524"))] and [])
    wall("cb_right", "x", X1, Y0, Y1, (X1, 0, 0), (-1, 0, 0),
         lambda B: [B.box((X1 - 0.5, 1.0, 2.8), (0.3, 4.0, 5.6), m["dark"]), B.box((X1 - 0.65, 1.0, 2.7), (0.2, 3.4, 5.0), m["wood"])] and [])
    D = Batch("cb_things")
    D.cone((-1.5, 0.5, 0.0), 6.0, 6.0, 0.06, mat("cb_rug", "#a93f3f", 0.95), 28)
    D.cone((-1.5, 0.5, 0.0), 4.9, 4.9, 0.08, mat("cb_rug2", "#e8d3a7", 0.95), 28)
    D.cone((-1.5, 0.5, 0.0), 4.4, 4.4, 0.1, mat("cb_rug3", "#a93f3f", 0.95), 28)
    D.box((0, -2.6, 1.3), (2.6, 2.2, 0.35), m["wood"])                            # stool
    for x in (-1, 1):
        for y in (-3.4, -1.8):
            D.box((x, y, 0.6), (0.3, 0.3, 1.2), m["dark"])
    for k in range(9):                                                            # stacked firewood
        D.cone((-11.2 + (k % 3) * 0.9, Y0 + 1.6, 0.35 + (k // 3) * 0.75), 0.4, 0.4, 0.7, m["wood"], 8)
    D.box((9.6, -6.6, 1.6), (4.0, 3.0, 3.2), mat("cb_chest", "#7a4f2e", 0.7))
    D.box((9.6, -6.6, 3.35), (4.2, 3.2, 0.4), m["dark"])
    D.build()
    C = Batch("cb_ceiling")
    C.box((0, 0, H + 0.2), (90, 80, 0.4), plank)
    for x in (-8, 0, 8):
        C.box((x, 0, H - 0.5), (0.9, Y1 - Y0, 1.0), m["dark"])
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    flame = [emit_mat("cb_fire%d" % i, c, e) for i, (c, e) in enumerate((("#ff5a14", 6.0), ("#ff9a1f", 8.0), ("#ffe27a", 10.0)))]
    for i in range(9):                                                            # flickering flames
        r = 0.75 - 0.2 * (i % 3)
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0.0, depth=2.0, location=(0, 0, 0))
        o = bpy.context.active_object
        o.data.materials.append(flame[i % 3])
        o.visible_shadow = False
        for f in range(1, 290, 3):
            h = 0.75 + 0.4 * math.sin(f * 0.5 + i * 2.1) + 0.25 * rng.random()
            o.location = (-5 + (i // 3 - 1) * 1.0 + 0.1 * math.sin(f * 0.3 + i), Y0 + 1.5 + 0.15 * (i % 3), 0.75 + h * (1.0 - 0.2 * (i % 3)))
            o.scale = (1, 1, h * (1.0 - 0.2 * (i % 3)))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    S.point((-5, Y0 + 3.2, 2.6), "#ff9240", 1500.0, 0.8)
    S.point((-2, 4.0, 9.0), "#ffc890", 620.0, 1.2)
    K.area_light((2, 5.0, H - 1.0), (10.0, 8.0), 260.0, "#ffd9ac", shadow=False, square=True)
