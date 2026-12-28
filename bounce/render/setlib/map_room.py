"""map_room: the Runners' map room, where the slowest kid draws every map (saved set; metadata in map_room.json).

A warm wooden room. A big desk faces the camera (top x -4..4, y -4.4..-1.6, z 3.1) with a chair behind it
(propinfo seat "chair": a kid sits facing the camera); maps pinned all over the walls; tall stacks of maps up to
the ceiling along the back and side walls; a hanging lamp. Indoor: walls and ceiling are cutaways.
Use props on the desk: {"prop": "map_pile", "on": "desk"}. Built for "the maze" (2026-11-20).
"""
import math
import random

import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat

X0, X1, Y0, Y1, H = -14.0, 14.0, -12.0, 10.0, 13.5


def _lib(name, x, y, z=0.0, yaw=0.0, scale=1.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def _maps_on(B, rng, axis, c, lo, hi, z0, z1, face, paper, inks, n):
    """Pin n paper maps on a wall plane (axis 'y': wall at y=c facing +-y; 'x': wall at x=c).

    No two flat faces share a depth (they'd z-fight): a map goes one layer (LAYER) in front of every map it overlaps,
    and its ink lines each sit a step (INK) further out, all under the next layer's paper. The rng calls keep their
    old order, so the maps stay where they were."""
    LAYER, INK = 0.12, 0.015
    pin = mat("mr_pin", "#dc2626", 0.4)

    def at(mm, u, d, z, su, sd, sz):             # wall coords (along, out from the wall, up) -> a box
        if axis == "y":
            B.box((u, c + face * d, z), (su, sd, sz), mm)
        else:
            B.box((c + face * d, u, z), (sd, su, sz), mm)

    placed = []
    for _ in range(n):
        u, z = rng.uniform(lo + 1.2, hi - 1.2), rng.uniform(z0, z1)
        w, h = rng.uniform(1.6, 2.6), rng.uniform(1.3, 2.0)
        layer = 1 + max([l for (pu, pz, pw, ph, l) in placed
                         if abs(u - pu) < (w + pw) / 2 and abs(z - pz) < (h + ph) / 2], default=-1)
        placed.append((u, z, w, h, layer))
        base = 0.05 + LAYER * layer               # the paper's back face, out from the wall
        at(rng.choice(paper), u, base + 0.015, z, w, 0.03, h)
        for k in range(4):
            horiz = rng.random() < 0.5
            L = rng.uniform(0.4, 0.9) * (w if horiz else h)
            at(inks, u + rng.uniform(-w / 3, w / 3), base + 0.03 + INK * (k + 0.5), z + rng.uniform(-h / 3, h / 3),
               L if horiz else 0.07, 0.01, 0.07 if horiz else L)
        at(pin, u, base + 0.03 + INK * 4 + 0.03, z + h / 2 - 0.15, 0.2, 0.05, 0.2)


def build(rng, lk):
    rng = random.Random(77)
    try:
        floor = _noise_mat("mr_floor", "#9a6a43", "#8a5d3a", scale=6.0, rough=0.6, bump=0.1)
    except Exception:
        floor = mat("mr_floor", "#9a6a43", 0.6)
    plane("mr_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)
    wallc, low = mat("mr_wall", "#6f8fa6", 0.85), mat("mr_low", "#7a5230", 0.7)
    paper = [mat("mr_paper%d" % i, c, 0.85) for i, c in enumerate(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa"))]
    ink = mat("mr_ink", "#3b2f2f", 0.8)

    def wall_group(name, center, size, p, n, maps=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.5), (size[0], size[1], 3.0), low)
        B.box((cx, cy, 3.0 + (H - 3.0) / 2), (size[0], size[1], H - 3.0), wallc)
        if maps:
            maps(B)
        cutaway(B.build(), p, n)

    wall_group("mr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0),
               lambda B: _maps_on(B, rng, "y", Y0, X0, X1, 4.5, 11.5, 1, paper, ink, 26))
    wall_group("mr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0),
               lambda B: _maps_on(B, rng, "y", Y1, X0, X1, 4.5, 11.5, -1, paper, ink, 18))
    wall_group("mr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0),
               lambda B: _maps_on(B, rng, "x", X0, Y0, Y1, 4.5, 11.5, 1, paper, ink, 20))
    wall_group("mr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0),
               lambda B: _maps_on(B, rng, "x", X1, Y0, Y1, 4.5, 11.5, -1, paper, ink, 20))
    # the desk (facing the camera) and the chair behind it
    D = Batch("mr_desk")
    wood, dark = mat("mr_desk", "#8b5a2b", 0.6), mat("mr_desk_dark", "#5c3a1c", 0.6)
    D.box((0, -3.0, 2.95), (8.4, 3.2, 0.3), wood)
    for (x, y) in ((-3.9, -1.6), (3.9, -1.6), (-3.9, -4.4), (3.9, -4.4)):
        D.box((x, y, 1.4), (0.4, 0.4, 2.8), dark)
    D.box((0, -1.5, 1.9), (8.0, 0.2, 1.8), dark)                       # modesty panel toward the camera
    D.box((0, -6.4, 1.45), (2.0, 2.0, 0.3), wood)                      # chair
    for (x, y) in ((-0.8, -5.6), (0.8, -5.6), (-0.8, -7.2), (0.8, -7.2)):
        D.box((x, y, 0.7), (0.25, 0.25, 1.4), dark)
    D.box((0, -7.3, 2.7), (2.0, 0.25, 2.4), wood)
    D.box((-3.0, -3.4, 3.4), (0.5, 0.5, 0.6), mat("mr_cup", "#2563eb", 0.4))   # pen cup
    for dx in (-0.12, 0.0, 0.14):
        D.box((-3.0 + dx, -3.4, 3.9), (0.08, 0.08, 0.9), mat("mr_pen%d" % int(dx * 100), "#111827", 0.5))
    D.build()
    # stacks of maps up to the ceiling
    for (x, y, s) in ((-12.0, -10.4, 1.38), (-9.0, -10.6, 1.3), (-12.2, -6.5, 1.38), (9.4, -10.5, 1.38),
                      (12.2, -10.0, 1.3), (12.3, -6.2, 1.38), (-12.4, 1.0, 1.2), (12.4, 2.0, 1.25), (6.5, -10.8, 1.1)):
        _lib("map_stack", x, y, 0.0, rng.uniform(-10, 10), s)
    _lib("map_stack", -6.0, -10.7, 0.0, 5, 0.75)
    # ceiling + hanging lamp + light
    C = Batch("mr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("mr_ceiling", "#d9c9a6", 0.8))
    C.box((0, -3.0, H - 1.5), (0.1, 0.1, 3.0), mat("mr_cord", "#111111", 0.5))
    C.cone((0, -3.0, H - 3.4), 1.3, 0.4, 0.9, mat("mr_shade", "#166534", 0.5), sides=14)
    C.box((0, -3.0, H - 3.5), (0.6, 0.6, 0.3), emit_mat("mr_bulb", "#fff1c1", 8.0))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    S.point((0, -3.0, H - 4.0), "#ffd9a0", 900.0, 0.6)
    K.area_light((0, 3.0, H - 0.4), (10.0, 8.0), 380.0, "#fff1dc", shadow=False, square=True)
    S.point((0, 6.0, 7.0), "#ffffff", 140.0, 1.0)
