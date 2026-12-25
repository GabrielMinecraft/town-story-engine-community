"""city_alley: brick urban alleyway between multi-story buildings (metadata in city_alley.json).

Textured cobblestone/asphalt floor, left and right brick buildings with lit windows, AC units,
crates & dumpster on the edges, streetlamp glow, and a cross-street at the far end (y -26).
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, _brick_mat, plane, cutaway


def build(rng, lk):
    night = lk["name"] == "night" or bool(lk.get("night"))
    pave = _noise_mat("ca_pave", "#4d525c", "#3a3e47", scale=14.0, rough=0.82, bump=0.22)
    curb = mat("ca_curb", "#9ca3af", 0.75)
    plane("ca_ground", -120, -120, 120, 120, 0.0, pave)

    brick_l = _brick_mat("ca_brick_l", "#9e5042", "#874236", "#d2c4bc", scale=1.5)
    brick_r = _brick_mat("ca_brick_r", "#7b5e4c", "#664c3d", "#c8bcb4", scale=1.5)
    trim = mat("ca_trim", "#2f3640", 0.6)
    win_mat = emit_mat("ca_win", "#ffe2a8" if night else "#b8d8f0", 2.2 if night else 0.9)
    crate = mat("ca_crate", "#a8733d", 0.78)
    dump = mat("ca_dump", "#2d6a4f", 0.55)
    pole = mat("ca_pole", "#2b2f36", 0.4)
    bulb = emit_mat("ca_bulb", "#ffd98e", 6.5)

    # Sidewalks along both alley walls
    S_curb = Batch("ca_sidewalks")
    S_curb.box((-9.2, 0.0, 0.2), (3.2, 52.0, 0.4), curb)
    S_curb.box((9.2, 0.0, 0.2), (3.2, 52.0, 0.4), curb)
    S_curb.build()

    def build_bldg(name, side, bmat, p, n):
        B = Batch(name)
        bx = side * 16.5
        B.box((bx, -2.0, 14.0), (11.5, 50.0, 28.0), bmat)
        # Roof cornice
        B.box((bx - side * 0.4, -2.0, 28.4), (12.4, 51.0, 0.9), trim)
        # Windows on alley-facing wall
        face_x = bx - side * 5.8
        for wy in (-18.0, -9.0, 0.0, 9.0, 18.0):
            for wz in (7.5, 14.5, 21.5):
                B.box((face_x, wy, wz), (0.35, 3.8, 4.4), trim)
                B.box((face_x - side * 0.08, wy, wz), (0.2, 3.2, 3.8), win_mat)
        # Alley door + AC units
        B.box((face_x, -4.5, 3.2), (0.35, 3.0, 6.4), trim)
        for ay in (-13.5, 4.5):
            B.box((face_x - side * 0.5, ay, 10.5), (1.2, 1.8, 1.2), trim)
        cutaway(B.build(), p, n)

    build_bldg("ca_left", -1, brick_l, (-10.5, 0, 0), (1, 0, 0))
    build_bldg("ca_right", 1, brick_r, (10.5, 0, 0), (-1, 0, 0))

    # Props along the edges (crates, dumpster, streetlamps)
    P = Batch("ca_props")
    P.box((-8.2, -11.0, 1.4), (2.4, 4.2, 2.8), dump)
    P.box((-8.2, -11.0, 2.95), (2.6, 4.4, 0.3), trim)
    for (cx, cy, cs) in ((8.2, -8.5, 1.8), (8.4, -6.2, 1.4), (-8.4, 6.0, 1.6)):
        P.box((cx, cy, cs * 0.5), (cs, cs, cs), crate)
    for lx, ly in ((-8.6, -16.0), (8.6, 2.0)):
        P.box((lx, ly, 5.5), (0.35, 0.35, 11.0), pole)
        P.box((lx + (-0.8 if lx > 0 else 0.8), ly, 10.9), (1.8, 0.3, 0.3), pole)
        P.box((lx + (-1.5 if lx > 0 else 1.5), ly, 10.55), (0.9, 0.7, 0.4), bulb)
    P.build()

    # Distant cross-street building at the far end so the alley doesn't end in void
    F = Batch("ca_far")
    F.box((0.0, -44.0, 12.0), (48.0, 10.0, 24.0), brick_l)
    for fx in (-14.0, -6.0, 2.0, 10.0):
        F.box((fx, -38.9, 10.0), (3.4, 0.25, 4.0), win_mat)
    F.build()

    if night:
        S.point((-7.0, -16.0, 9.8), "#ffd594", 950.0, 1.4)
        S.point((7.0, 2.0, 9.8), "#ffd594", 950.0, 1.4)
        S.point((0.0, 8.0, 8.0), "#9db8ff", 700.0, 4.0)
