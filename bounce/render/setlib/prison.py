"""prison: the old town prison's cell block, on a tour (saved set; metadata in prison.json).

A long hall along x. The back wall (y -8) is a row of barred cells (doors open at x = CELLS + 1.6; slide a
`cell_door` prop from x+3.6 to x+1.6 at y -8 to shut one), a second tier of cells above on a railed walkway, cream
paint peeling over a blue-grey dado, a skylight down the roof, hanging lamps, a NO FOOD BEYOND THIS POINT sign.
Front wall (y 14), end walls (x +-46) and the roof are cutaways. From wwrzky568t-boop's fork (2026-12-25).

Dark looks (look "hall_night", e.g. "the lights went out"): the lamps dim and red siren lights come on.
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat

CELLS = [-30.0, -21.0, -12.0, -3.0, 6.0, 15.0, 24.0, 33.0]     # cell centres (x); each 8 wide, 7 deep
Y0 = -8.0                                                      # the barred cell fronts


def _bars(B, x0, x1, y, z0, z1, iron, step=0.45):
    n = int((x1 - x0) / step)
    for i in range(n + 1):
        B.box((x0 + i * (x1 - x0) / max(n, 1), y, (z0 + z1) / 2), (0.16, 0.16, z1 - z0), iron)
    for z in (z0 + 0.15, (z0 + z1) / 2, z1 - 0.15):
        B.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.26, 0.24), iron)


def build(rng, lk):
    dark = bool(lk.get("night"))
    X0, X1, Y1, H = -46.0, 46.0, 14.0, 20.0
    try:
        floor = _noise_mat("pr_floor", "#9aa1a8", "#8a9098", scale=6.0, rough=0.3, bump=0.06)
    except Exception:
        floor = mat("pr_floor", "#9aa1a8", 0.3)
    plane("pr_floor", X0 - 40, -40, X1 + 40, Y1 + 40, 0.0, floor)
    cream = _noise_mat("pr_cream", "#efe2b0", "#e4d49a", scale=4.0, rough=0.85, bump=0.08)
    peel = mat("pr_peel", "#cfd8dc", 0.9)
    dado = mat("pr_dado", "#6f8a9c", 0.7)
    iron = mat("pr_iron", "#3a414c", 0.35)
    cellin = mat("pr_cellin", "#b9ae8a", 0.9)
    trim = mat("pr_trim", "#5b4636", 0.7)
    bunk = mat("pr_bunk", "#6b7280", 0.5)
    blanket = mat("pr_blanket", "#8b5e3c", 0.9)

    # back wall: cells on two tiers
    B = Batch("pr_cells")
    B.box((0, Y0 - 8.0, H / 2), (X1 - X0, 0.6, H), cream)                     # very back of the cells
    for x in CELLS:
        B.box((x, Y0 - 3.8, 0.05), (7.6, 7.2, 0.1), cellin)                    # cell floor
        B.box((x - 1.5, Y0 - 6.3, 1.1), (3.2, 2.2, 0.35), bunk)                # bunk
        B.box((x - 1.5, Y0 - 6.3, 1.35), (3.0, 2.0, 0.25), blanket)
        for dx, dy in ((-3.0, -5.3), (-3.0, -7.3), (0.0, -5.3), (0.0, -7.3)):
            B.box((x + dx, Y0 + dy + 0.2, 0.6), (0.25, 0.25, 1.2), bunk)
        B.box((x + 2.6, Y0 - 6.8, 0.6), (1.0, 1.0, 1.2), mat("pr_loo", "#e5e7eb", 0.3))   # little sink/loo
        _bars(B, x - 3.9, x - 0.2, Y0, 0.0, 7.8, iron)                         # fixed bars (left 3.7 studs)
        B.box((x - 0.05, Y0, 3.9), (0.3, 0.4, 7.8), iron)                      # door frame posts
        B.box((x + 3.7, Y0, 3.9), (0.3, 0.4, 7.8), iron)
        B.box((x + 1.8, Y0, 7.9), (4.0, 0.4, 0.4), iron)
    for k, x in enumerate(CELLS + [CELLS[-1] + 9.0]):                          # dividers between cells
        xd = x - 4.5
        B.box((xd, Y0 - 3.8, 4.0), (1.0, 7.6, 8.0), cream)
        B.box((xd, Y0 + 0.25, 1.2), (1.1, 0.6, 2.4), dado)
    B.box((X0 + 6.0, Y0 - 3.8, 4.0), (12.0 - 10.0, 7.6, 8.0), cream)
    B.box((0, Y0 - 3.8, 8.3), (X1 - X0, 8.2, 0.6), cream)                     # tier-1 ceiling / walkway slab
    B.box((0, Y0 + 1.6, 8.3), (X1 - X0, 3.2, 0.45), mat("pr_walk", "#7b848c", 0.6))   # walkway out over the hall
    for i in range(int((X1 - X0) / 2.0)):                                      # walkway railing
        B.box((X0 + 1 + i * 2.0, Y0 + 3.1, 9.3), (0.14, 0.14, 1.8), iron)
    B.box((0, Y0 + 3.1, 10.2), (X1 - X0, 0.18, 0.18), iron)
    B.box((0, Y0 + 3.1, 9.5), (X1 - X0, 0.12, 0.12), iron)
    for x in CELLS:                                                            # upper cells (fronts only)
        B.box((x, Y0 - 2.0, 12.5), (7.6, 0.2, 7.0), mat("pr_upper_in", "#3b3a36", 0.9))
        _bars(B, x - 3.8, x + 3.8, Y0 - 0.2, 8.6, 15.6, iron, step=0.5)
        B.box((x - 4.5, Y0 - 1.0, 12.4), (1.0, 2.2, 7.6), cream)
    B.box((0, Y0 - 1.0, 17.8), (X1 - X0, 2.4, 4.4), cream)
    for x in (-37.0, 40.0):                                                    # pillars at the hall ends
        B.box((x, Y0 - 3.8, H / 2), (3.0, 8.0, H), cream)
    B.box((0, Y0 + 0.35, 0.3), (X1 - X0, 0.1, 0.6), dado)
    shell = B.build()

    def wall_group(name, center, size, p, n, extra=None):
        W = Batch(name)
        cx, cy = center
        W.box((cx, cy, 2.0), (size[0], size[1], 4.0), dado)
        W.box((cx, cy, 4.0 + (H - 4.0) / 2), (size[0], size[1], H - 4.0), cream)
        if extra:
            extra(W)
        cutaway(W.build(), p, n)

    def end_l(W):                                                              # heavy gate at the far left end
        W.box((X0 + 0.45, 0.0, 5.0), (0.3, 10.0, 10.0), trim)
        for i in range(12):
            W.box((X0 + 0.7, -4.5 + i * 0.82, 5.0), (0.18, 0.18, 10.0), iron)
    wall_group("pr_front", (0, Y1 + 0.3), (X1 - X0, 0.6), (0, Y1, 0), (0, -1, 0))
    wall_group("pr_left", (X0 - 0.3, 3.0), (0.6, 22.0), (X0, 0, 0), (1, 0, 0), end_l)
    wall_group("pr_right", (X1 + 0.3, 3.0), (0.6, 22.0), (X1, 0, 0), (-1, 0, 0))
    for (x, y, w, h) in ((-26.5, Y0 + 0.36, 2.6, 1.6), (9.0, Y0 + 0.36, 1.8, 2.4), (28.0, Y0 + 0.36, 2.2, 1.2)):
        Bp = Batch("pr_peel_%d" % int(x))                                       # peeling paint patches
        Bp.box((x, y, 5.8), (w, 0.05, h), peel)
        Bp.build()

    # roof with a skylight strip down the middle
    C = Batch("pr_roof")
    C.box((0, 3.0, H + 0.3), (X1 - X0 + 60, 50.0, 0.6), mat("pr_roofc", "#d9d2bd", 0.8))
    C.box((0, 2.0, H - 0.05), (X1 - X0 - 4, 5.0, 0.12), emit_mat("pr_sky", "#eaf4ff", 0.4 if dark else 1.6))
    for i in range(int((X1 - X0) / 4.0)):
        C.box((X0 + 2 + i * 4.0, 2.0, H - 0.3), (0.35, 5.4, 0.5), mat("pr_beam", "#8a3b2a", 0.6))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))

    # sign like the real tour: NO FOOD BEYOND THIS POINT (on the walkway front, readable from the hall)
    Sg = Batch("pr_sign")
    Sg.box((-8.0, Y0 + 3.35, 7.2), (9.6, 0.15, 1.6), mat("pr_signbg", "#fafafa", 0.6))
    Sg.build()
    K.text("NO FOOD BEYOND THIS POINT", (-8.0, Y0 + 3.45, 7.0), 0.62, "#b91c1c")
    K.text("CELL BLOCK D", (20.0, Y0 + 3.3, 7.05), 0.9, "#1f2937")

    # hanging lamps down the hall
    L = Batch("pr_lamps")
    glow = emit_mat("pr_lamp", "#fff1c9", 0.5 if dark else 3.0)
    for x in range(-40, 41, 10):
        L.box((x, 3.0, H - 2.6), (0.08, 0.08, 5.0), iron)
        L.cone((x, 3.0, H - 5.4), 0.2, 1.2, 0.8, mat("pr_shade", "#1f2937", 0.4), sides=12)
        L.box((x, 3.0, H - 5.55), (0.8, 0.8, 0.12), glow)
    L.build(shadows=False)
    lv = lk.get("lights", 1.0)
    for x in (-24.0, 0.0, 24.0):
        K.area_light((x, 3.0, H - 6.0), (12.0, 8.0), 900.0 * lv, "#fff3dc", shadow=True, square=True)
    S.point((0, 9.0, 7.0), "#fff6ea", 200.0 * lv, 1.0)
    for x in CELLS:                                                            # a little light inside each cell
        S.point((x, Y0 - 3.5, 6.0), "#ffe9b8", 25.0 * lv, 0.5)
    if dark:                                                                   # siren: red lights + red lamps
        R = Batch("pr_siren")
        for x in (-30.0, -6.0, 18.0, 38.0):
            R.cone((x, Y0 + 3.4, 10.9), 0.45, 0.3, 0.6, emit_mat("pr_siren_lamp", "#ff1a1a", 8.0), sides=12)
            S.point((x, Y0 + 5.0, 10.0), "#ff2a1a", 900.0, 1.0)
        R.build(shadows=False)
        S.point((0, 8.0, 9.0), "#ff3b2a", 600.0, 2.0)
