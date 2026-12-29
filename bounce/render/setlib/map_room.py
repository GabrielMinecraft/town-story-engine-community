"""map_room: a map room (saved set; metadata in map_room.json), two looks:
  default: the Runners' map room built for "the maze" (2026-11-20), kept exactly (_build_v1): a blue room, maps pinned
      on every wall, map towers to the ceiling, one green lamp.
  look "v2": true (2026-12-28, hand_on_the_wall): Gary's old map shop (_build_v2), described below.
Both keep the same room box, desk and chair (propinfo "desk" / "chair" spots).

A warm wooden shop. A big desk faces the camera (top x -4..4, y -4.4..-1.6, z 3.1) with a chair behind it
(propinfo seat "chair": a kid sits facing the camera). Indoor: walls and ceiling are cutaways.
  back wall (behind the desk, the main view): a carved sign "GARY'S MAPS", a huge framed map of THE MAZE (x -6..6,
      z 4.6..11.6: the town in its middle, a title, an N arrow) between an old framed photo of young Gary walking out
      of the maze ("1987" plate, x ~-8.6) and a stone with a white handprint cast in it on a little shelf (x ~8.6);
      map towers in both back corners.
  side walls: cubby shelves of rolled maps (z 0..8.8, x within 1.4 of the wall), pinned maps above, a warm sconce.
  front wall: the shop door (x -6, a bell over it) and a big window of warm daylight.
  floor: wide planks, a red rug in front of the desk (y -1..5.5), a globe on a stand (-10, -5.5), a wastebasket
      with crumpled paper by the chair (-5.2, -8.2). On the desk: a brass desk lamp, a counter bell, a compass, an
      inkwell, a pen cup (use {"prop": "map_pile", "on": "desk"} for the maps).
Kept clear for staging: the chair (0, -6.4), beside it (3.2, -6.6) for a map_stack prop, the desk's front corners,
and the floor in front of the desk out to the door.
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
    and its ink lines each sit a step (INK) further out, all under the next layer's paper."""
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
        base = 0.05 + LAYER * layer
        at(rng.choice(paper), u, base + 0.015, z, w, 0.03, h)
        for k in range(4):
            horiz = rng.random() < 0.5
            L = rng.uniform(0.4, 0.9) * (w if horiz else h)
            at(inks, u + rng.uniform(-w / 3, w / 3), base + 0.03 + INK * (k + 0.5), z + rng.uniform(-h / 3, h / 3),
               L if horiz else 0.07, 0.01, 0.07 if horiz else L)
        at(pin, u, base + 0.03 + INK * 4 + 0.03, z + h / 2 - 0.15, 0.2, 0.05, 0.2)


def _roll(B, c, axis, r, L, m, sides=8):
    """A rolled map: an 8-sided prism of radius r, length L, lying along axis 'x' or 'y', centred on c."""
    vs, fs = [], []
    for e in (-L / 2, L / 2):
        for k in range(sides):
            a = 2 * math.pi * k / sides
            u, z = r * math.cos(a), r * math.sin(a)
            vs.append((c[0] + e, c[1] + u, c[2] + z) if axis == "x" else (c[0] + u, c[1] + e, c[2] + z))
    for k in range(sides):
        k2 = (k + 1) % sides
        fs.append((k, k2, sides + k2, sides + k))
    fs.append(tuple(reversed(range(sides))))
    fs.append(tuple(sides + k for k in range(sides)))
    B.mesh(vs, fs, m)


def _maze_cells(cols, rows, seed):
    """A perfect maze (depth-first): returns the set of open walls {((c, r), (c2, r2)), ...}."""
    rng = random.Random(seed)
    seen, stack, open_ = {(0, 0)}, [(0, 0)], set()
    while stack:
        c, r = stack[-1]
        nb = [(c + dc, r + dr) for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= c + dc < cols and 0 <= r + dr < rows and (c + dc, r + dr) not in seen]
        if not nb:
            stack.pop()
            continue
        n = rng.choice(nb)
        open_.add(frozenset(((c, r), n)))
        seen.add(n)
        stack.append(n)
    return open_


def _big_map(B, y, mats):
    """The huge framed map of THE MAZE on the back wall (face +y at wall plane y). Returns its text objects."""
    frame, paper, ink, red = mats["frame"], mats["paper_big"], mats["ink"], mats["red"]
    x0, x1, z0, z1 = -6.0, 6.0, 4.6, 11.6
    B.box((0, y + 0.15, (z0 + z1) / 2), (x1 - x0, 0.3, z1 - z0), frame)                  # frame backing
    B.box((0, y + 0.32, (z0 + z1) / 2), (x1 - x0 - 0.8, 0.04, z1 - z0 - 0.8), paper)      # the paper
    cols, rows = 11, 6
    mx0, mx1, mz0, mz1 = -5.2, 5.2, 5.25, 10.0
    cw, chh = (mx1 - mx0) / cols, (mz1 - mz0) / rows
    open_ = _maze_cells(cols, rows, 1987)
    t, d = 0.09, y + 0.36
    town = {(5, 2), (5, 3)}
    for c in range(cols):
        for r in range(rows):
            for (dc, dr) in ((1, 0), (0, 1)):
                n = (c + dc, r + dr)
                if n[0] >= cols or n[1] >= rows or frozenset(((c, r), n)) in open_:
                    continue
                if (c, r) in town and n in town:
                    continue
                if dc:                                                                  # wall on the cell's right
                    x = mx0 + (c + 1) * cw
                    B.box((x, d, mz0 + (r + 0.5) * chh), (t, 0.02, chh + t), ink)
                else:                                                                   # wall above the cell
                    z = mz0 + (r + 1) * chh
                    B.box((mx0 + (c + 0.5) * cw, d, z), (cw + t, 0.02, t), ink)
    for (a, b) in ((mx0, (mx0 + mx1) / 2 - cw / 2), ((mx0 + mx1) / 2 + cw / 2, mx1)):     # border, a gate at the bottom
        B.box(((a + b) / 2, d, mz0), (b - a + t, 0.02, t), ink)
    B.box(((mx0 + mx1) / 2, d, mz1), (mx1 - mx0 + t, 0.02, t), ink)
    for x in (mx0, mx1):
        B.box((x, d, (mz0 + mz1) / 2), (t, 0.02, mz1 - mz0 + t), ink)
    tx, tz = mx0 + 5.5 * cw, mz0 + 3.0 * chh                                              # the town in the middle
    for (dx, dz, col) in ((-0.25, -0.35, "roof_r"), (0.2, -0.3, "roof_b"), (-0.2, 0.3, "roof_g"), (0.25, 0.35, "roof_r")):
        B.box((tx + dx, d, tz + dz), (0.32, 0.02, 0.32), mats[col])
    B.box((tx, d + 0.01, tz), (0.12, 0.02, 0.12), red)
    B.box((6.0 - 1.1, d, 10.55), (0.09, 0.02, 0.7), ink)                                 # N arrow
    for a in (35, -35):
        B.mesh(*_slant(6.0 - 1.1 + (0.1 if a > 0 else -0.1), d, 10.82, 0.09, 0.4, a), ink)
    title = K.center_caps(K.text("THE MAZE", (-0.6, y + 0.37, 10.6), 0.62, "#2b1f1a", extrude=0.01))
    north = K.center_caps(K.text("N", (6.0 - 1.1, y + 0.37, 11.15), 0.32, "#2b1f1a", extrude=0.01))
    return [title, north]


def _slant(x, y, z, w, L, ang):
    """A thin flat bar (w x L) in the xz plane at depth y, centred on (x, z), turned ang degrees (for arrowheads)."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = []
    for (u, v) in ((-w / 2, -L / 2), (w / 2, -L / 2), (w / 2, L / 2), (-w / 2, L / 2)):
        pts.append((x + u * c + v * s, y, z - u * s + v * c))
    vs = pts + [(px, py + 0.02, pz) for (px, py, pz) in pts]
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return vs, fs


def _photo_1987(B, y, mats):
    """An old framed grey photo of young Gary walking out of the maze, palm on the wall; a brass "1987" plate."""
    cx, cz, w, h = -8.6, 8.6, 2.6, 3.0
    B.box((cx, y + 0.12, cz), (w, 0.24, h), mats["frame"])
    B.box((cx, y + 0.26, cz), (w - 0.5, 0.03, h - 0.5), mats["ph_sky"])                   # pale sky
    B.box((cx, y + 0.29, cz - 0.45), (w - 0.5, 0.03, 1.6), mats["ph_wall"])               # the maze wall
    for k in range(3):                                                                    # its courses
        B.box((cx, y + 0.31, cz - 1.0 + k * 0.45), (w - 0.5, 0.01, 0.05), mats["ph_dark"])
    B.box((cx + 0.6, y + 0.31, cz - 0.75), (0.45, 0.02, 0.85), mats["ph_dark"])           # the tiny door
    B.box((cx - 0.3, y + 0.33, cz - 0.55), (0.32, 0.02, 0.5), mats["ph_fig"])             # Gary: legs
    B.box((cx - 0.3, y + 0.33, cz - 0.05), (0.42, 0.02, 0.5), mats["ph_fig"])             # body
    B.box((cx - 0.3, y + 0.33, cz + 0.37), (0.28, 0.02, 0.28), mats["ph_fig"])            # head
    B.box((cx - 0.62, y + 0.33, cz - 0.05), (0.32, 0.02, 0.12), mats["ph_fig"])           # arm out to the wall
    B.box((cx + 0.75, y + 0.31, cz + 0.75), (0.4, 0.02, 0.4), mats["ph_sun"])             # sunrise
    B.box((cx, y + 0.1, cz - h / 2 - 0.45), (1.5, 0.2, 0.55), mats["brass"])              # the plate
    t = K.center_caps(K.text("1987", (cx, y + 0.21, cz - h / 2 - 0.45), 0.36, "#3b2a12", extrude=0.01))
    return [t]


def _hand_stone(B, y, mats):
    """A little wall shelf with a block of maze stone on it, a white plaster handprint cast into its face."""
    cx, sz = 8.6, 6.0
    B.box((cx, y + 0.55, sz), (2.8, 1.1, 0.22), mats["frame"])                            # shelf board
    for dx in (-1.0, 1.0):
        B.box((cx + dx, y + 0.3, sz - 0.45), (0.2, 0.6, 0.7), mats["frame"])              # brackets
    B.box((cx, y + 0.6, sz + 0.11 + 0.85), (1.9, 0.85, 1.7), mats["stone"])               # the stone
    B.box((cx, y + 0.6, sz + 0.11 + 1.75), (2.0, 0.95, 0.12), mats["cap"])                # its little cap
    f = y + 0.6 + 0.43                                                                    # its face
    hz = sz + 0.11 + 0.75
    B.box((cx, f, hz), (0.6, 0.03, 0.62), mats["plaster"])                                # palm
    for (dx, L) in ((-0.22, 0.42), (-0.075, 0.52), (0.075, 0.55), (0.22, 0.45)):
        B.box((cx + dx, f, hz + 0.31 + L / 2), (0.12, 0.03, L), mats["plaster"])          # fingers
    B.mesh(*_slant(cx - 0.42, f - 0.01, hz - 0.02, 0.13, 0.42, 40), mats["plaster"])       # thumb
    return []


def _shelves(B, rng, x_wall, face, y0, y1, mats):
    """Cubby shelves of rolled maps against a side wall (x_wall, the room is toward face)."""
    D, Z = 1.4, (0.0, 2.2, 4.4, 6.6, 8.8)
    xi = x_wall + face * D / 2
    wood, dark = mats["shelf"], mats["frame"]
    B.box((x_wall + face * 0.08, (y0 + y1) / 2, Z[-1] / 2), (0.16, y1 - y0, Z[-1]), dark)        # back board
    for z in Z:
        B.box((xi, (y0 + y1) / 2, z + 0.06), (D, y1 - y0 + 0.2, 0.14), wood)                    # shelves
    n = int(round((y1 - y0) / 2.0))
    for k in range(n + 1):
        B.box((xi, y0 + k * (y1 - y0) / n, Z[-1] / 2), (D, 0.14, Z[-1]), wood)                 # uprights
    papers = (mats["paper0"], mats["paper1"], mats["paper2"], mats["paper3"])
    ties = (mats["red"], mats["tie_b"], mats["brass"])
    cw = (y1 - y0) / n
    for k in range(n):
        for j in range(len(Z) - 1):
            yc, zb = y0 + (k + 0.5) * cw, Z[j] + 0.13
            if rng.random() < 0.18:                                                            # a flat pile instead
                for q in range(rng.randint(3, 6)):
                    B.box((xi, yc + rng.uniform(-0.1, 0.1), zb + 0.08 + q * 0.13), (D - 0.25, cw - 0.45, 0.11),
                          rng.choice(papers))
                continue
            rolls = rng.randint(3, 6)
            for q in range(rolls):                                                             # rolls, ends out
                r = rng.uniform(0.2, 0.3)
                yy = yc - cw / 2 + 0.3 + (q % 3) * (cw - 0.6) / 2 + rng.uniform(-0.08, 0.08)
                zz = zb + r + (q // 3) * 0.5
                if zz + r > Z[j + 1] - 0.05:
                    continue
                L = rng.uniform(1.1, 1.5)
                xc = x_wall + face * (L / 2 + 0.2 + rng.uniform(0, 0.3))
                _roll(B, (xc, yy, zz), "x", r, L, rng.choice(papers))
                if rng.random() < 0.6:
                    _roll(B, (xc + face * rng.uniform(-0.2, 0.2), yy, zz), "x", r + 0.03, 0.12, rng.choice(ties))


def _build_v2(rng, lk):
    """Gary's map shop (2026-12-28): look "v2": true."""
    rng = random.Random(77)
    plane("mr_floor_out", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, -0.03, mat("mr_floor_out", "#7a5230", 0.7))
    mats = dict(
        frame=mat("mr_frame", "#4a2c16", 0.55), shelf=mat("mr_shelf", "#8a5a33", 0.65),
        paper_big=mat("mr_paper_big", "#f1e0b8", 0.85), ink=mat("mr_ink", "#2b1f1a", 0.8),
        red=mat("mr_red", "#c62828", 0.5), tie_b=mat("mr_tie_b", "#2b5fa8", 0.5),
        brass=mat("mr_brass", "#c9a14a", 0.35), roof_r=mat("mr_roof_r", "#c0392b", 0.6),
        roof_b=mat("mr_roof_b", "#2e6fb5", 0.6), roof_g=mat("mr_roof_g", "#3f9a3a", 0.6),
        ph_sky=mat("mr_ph_sky", "#c9c6bf", 0.9), ph_wall=mat("mr_ph_wall", "#8f8b84", 0.9),
        ph_dark=mat("mr_ph_dark", "#4d4a45", 0.9), ph_fig=mat("mr_ph_fig", "#3a3733", 0.9),
        ph_sun=mat("mr_ph_sun", "#ece8de", 0.9), stone=mat("mr_stone", "#8a8e93", 0.9),
        cap=mat("mr_cap", "#b9bcbf", 0.85), plaster=mat("mr_plaster", "#f4f1e8", 0.8),
        **{"paper%d" % i: mat("mr_paper%d" % i, c, 0.85)
           for i, c in enumerate(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa"))})
    paper = [mats["paper%d" % i] for i in range(4)]
    ink = mats["ink"]

    # the floor: wide planks in three tones, along x
    Fl = Batch("mr_planks")
    tones = [mat("mr_plank%d" % i, c, 0.6) for i, c in enumerate(("#9a6a43", "#8a5d3a", "#a67449"))]
    y = Y0
    while y < Y1 - 0.01:
        w = min(1.4, Y1 - y)
        x = X0 + rng.uniform(-3, 0)
        while x < X1:
            L = rng.uniform(5, 9)
            a, b = max(x, X0), min(x + L, X1)
            if b - a > 0.2:
                Fl.box(((a + b) / 2, y + w / 2, -0.01), (b - a - 0.06, w - 0.06, 0.04), rng.choice(tones))
            x += L
        y += w
    Fl.box((0, 0, -0.025), (X1 - X0, Y1 - Y0, 0.03), mat("mr_gap", "#3b2414", 0.9))         # dark gaps between
    rug, gold = mat("mr_rug", "#8e2a2a", 0.95), mat("mr_rug_gold", "#d4a94a", 0.9)
    Fl.box((0, 2.25, 0.025), (12.0, 6.5, 0.03), rug)
    for (cx, cy, sx, sy) in ((0, -0.7, 11.2, 0.25), (0, 5.2, 11.2, 0.25), (-5.6, 2.25, 0.25, 6.15), (5.6, 2.25, 0.25, 6.15)):
        Fl.box((cx, cy, 0.045), (sx, sy, 0.015), gold)                                             # border
    for k in range(4):                                                                            # diamonds
        Fl.box((-3.6 + k * 2.4, 2.25, 0.045), (0.9, 0.9, 0.015), gold, yaw=45)
    Fl.build(shadows=False)

    upper, low, rail = mat("mr_wall", "#3e6b5a", 0.85), mat("mr_low", "#5c3a1c", 0.7), mat("mr_rail", "#7a4f2c", 0.6)

    def wall_group(name, center, size, p, n, along, deco=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.5), (size[0], size[1], 3.0), low)                                        # wainscot
        B.box((cx, cy, 3.0 + (H - 3.0) / 2), (size[0], size[1], H - 3.0), upper)
        nx, ny = n[0], n[1]
        B.box((cx + nx * 0.3, cy + ny * 0.3, 3.05), (size[0] if along == "x" else 0.25,
                                                    size[1] if along == "y" else 0.25, 0.3), rail)   # chair rail
        lo_, hi_ = (X0, X1) if along == "x" else (Y0, Y1)
        u = lo_ + 1.2
        while u < hi_ - 0.6:                                                                      # panel battens
            if along == "x":
                B.box((u, cy + ny * 0.3, 1.5), (0.22, 0.2, 2.9), rail)
            else:
                B.box((cx + nx * 0.3, u, 1.5), (0.2, 0.22, 2.9), rail)
            u += 2.4
        extra = deco(B) if deco else []
        cutaway(B.build() + (extra or []), p, n)

    def back(B):
        yw = Y0
        sign = [K.center_caps(K.text("GARY'S MAPS", (0, yw + 0.33, 12.55), 0.72, "#f2c94c", extrude=0.03,
                                     emit=0.6))]
        B.box((0, yw + 0.15, 12.55), (8.8, 0.3, 1.2), mats["frame"])                             # sign board
        return sign + _big_map(B, yw, mats) + _photo_1987(B, yw, mats) + _hand_stone(B, yw, mats)

    def left(B):
        _shelves(B, rng, X0, 1, -9.6, 6.4, mats)
        _maps_on(B, rng, "x", X0, Y0, Y1, 10.0, 12.2, 1, paper, ink, 7)
        return []

    def right(B):
        _shelves(B, rng, X1, -1, -9.6, 6.4, mats)
        _maps_on(B, rng, "x", X1, Y0, Y1, 10.0, 12.2, -1, paper, ink, 7)
        return []

    def front(B):
        yw = Y1
        dx = -6.0                                                                                 # the shop door
        B.box((dx, yw - 0.2, 4.0), (4.4, 0.4, 8.0), mats["frame"])
        B.box((dx, yw - 0.45, 3.8), (3.6, 0.15, 7.4), mats["shelf"])
        B.box((dx, yw - 0.55, 5.4), (2.4, 0.06, 2.6), emit_mat("mr_daylight", "#f6dca0", 0.9))   # its glass
        B.box((dx + 1.3, yw - 0.6, 3.6), (0.25, 0.2, 0.25), mats["brass"])                       # knob
        B.box((dx, yw - 0.6, 8.2), (0.5, 0.5, 0.25), mats["brass"])                              # bell bracket
        B.cone((dx, yw - 0.9, 7.5), 0.35, 0.12, 0.55, mats["brass"], sides=10)                   # the shop bell
        wx0, wx1, wz0, wz1 = 2.5, 10.5, 3.6, 9.4                                                  # the window
        B.box(((wx0 + wx1) / 2, yw - 0.2, (wz0 + wz1) / 2), (wx1 - wx0 + 0.6, 0.4, wz1 - wz0 + 0.6), mats["frame"])
        B.box(((wx0 + wx1) / 2, yw - 0.42, (wz0 + wz1) / 2), (wx1 - wx0, 0.05, wz1 - wz0),
              emit_mat("mr_window", "#f6dca0", 0.9))
        for k in range(1, 4):
            B.box((wx0 + k * (wx1 - wx0) / 4, yw - 0.5, (wz0 + wz1) / 2), (0.18, 0.12, wz1 - wz0), mats["frame"])
        B.box(((wx0 + wx1) / 2, yw - 0.5, (wz0 + wz1) / 2), (wx1 - wx0, 0.12, 0.18), mats["frame"])
        B.box(((wx0 + wx1) / 2, yw - 0.7, wz0 - 0.15), (wx1 - wx0 + 0.8, 0.9, 0.25), mats["shelf"])   # sill
        return []

    wall_group("mr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), "x", back)
    wall_group("mr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0), "x", front)
    wall_group("mr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), "y", left)
    wall_group("mr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), "y", right)

    # the desk (facing the camera) and the chair behind it: same places and sizes as always (propinfo)
    D = Batch("mr_desk")
    wood, dark = mat("mr_desk", "#8b5a2b", 0.6), mat("mr_desk_dark", "#5c3a1c", 0.6)
    D.box((0, -3.0, 2.95), (8.4, 3.2, 0.3), wood)
    D.box((0, -3.0, 3.11), (7.6, 2.6, 0.02), mat("mr_blotter", "#2f5d4a", 0.8))               # green desk blotter
    for (x, y) in ((-3.9, -1.6), (3.9, -1.6), (-3.9, -4.4), (3.9, -4.4)):
        D.box((x, y, 1.4), (0.4, 0.4, 2.8), dark)
    D.box((0, -1.5, 1.9), (8.0, 0.2, 1.8), dark)                       # modesty panel toward the camera
    for x in (-2.6, 2.6):
        D.box((x, -1.38, 1.9), (2.4, 0.06, 1.2), wood)                 # its two drawer fronts
        D.box((x, -1.32, 1.9), (0.5, 0.08, 0.14), mats["brass"])
    D.box((0, -6.4, 1.45), (2.0, 2.0, 0.3), wood)                      # chair
    for (x, y) in ((-0.8, -5.6), (0.8, -5.6), (-0.8, -7.2), (0.8, -7.2)):
        D.box((x, y, 0.7), (0.25, 0.25, 1.4), dark)
    D.box((0, -7.3, 2.7), (2.0, 0.25, 2.4), wood)
    D.box((-3.0, -3.6, 3.4), (0.5, 0.5, 0.6), mat("mr_cup", "#2563eb", 0.4))   # pen cup
    for dx in (-0.12, 0.0, 0.14):
        D.box((-3.0 + dx, -3.6, 3.9), (0.08, 0.08, 0.9), mat("mr_pen%d" % int(dx * 100), "#111827", 0.5))
    D.box((-2.1, -2.2, 3.3), (0.4, 0.4, 0.4), mat("mr_inkwell", "#1b1b2a", 0.2))               # inkwell + quill
    D.mesh(*_quill(-2.0, -2.2, 3.5), mat("mr_quill", "#f7f4ea", 0.7))
    D.box((1.6, -4.0, 3.15), (2.2, 0.3, 0.06), mats["brass"])                                  # a brass ruler
    D.build()

    # round things: a globe, the desk lamp, the counter bell, a compass, a wastebasket, crumpled paper
    R = proplib.Kit("mr_round")
    R.cyl(1.0, 0.25, (-10.0, -5.5, 0.12), "#4a2c16", sides=16)                                 # globe stand
    R.cyl(0.18, 2.9, (-10.0, -5.5, 1.6), "#4a2c16", sides=10)
    R.sphere(1.3, (-10.0, -5.5, 4.35), "#2f6fb0", rough=0.4)
    for (dx, dy, dz, s) in ((0.6, 1.0, 0.4, 0.55), (-0.9, 0.85, -0.3, 0.5), (0.2, 1.15, -0.6, 0.4), (-0.4, -1.1, 0.5, 0.5)):
        R.sphere(s, (-10.0 + dx * 0.95, -5.5 + dy * 0.95, 4.35 + dz * 0.95), "#4f9a3a", scale=(1, 0.45, 0.8))
    R.torus(1.5, 0.07, (-10.0, -5.5, 4.35), "#c9a14a", rot=(90, 0, 70), seg=28, ring=8, rough=0.3)
    R.cyl(0.45, 0.12, (3.2, -4.0, 3.16), "#c9a14a", sides=16, rough=0.3)                       # desk lamp base
    R.box((0.14, 0.14, 1.6), (3.2, -4.0, 3.9), "#c9a14a", rot=(18, 0, 0), rough=0.3)            # its arm
    R.cyl(0.55, 0.6, (3.2, -3.7, 4.65), "#1f4d3a", r2=0.25, rot=(-30, 0, 0), sides=16, rough=0.4)  # green shade
    R.sphere(0.2, (3.2, -3.55, 4.4), "#fff1c1", emit=8.0)
    R.cyl(0.32, 0.08, (-3.4, -2.0, 3.15), "#5c3a1c", sides=16)                                 # counter bell base
    R.sphere(0.3, (-3.4, -2.0, 3.2), "#e0b84f", scale=(1, 1, 0.75), rough=0.25)
    R.cyl(0.05, 0.12, (-3.4, -2.0, 3.48), "#e0b84f", sides=8)
    R.cyl(0.42, 0.08, (2.3, -2.3, 3.16), "#c9a14a", sides=20, rough=0.3)                       # compass
    R.cyl(0.36, 0.02, (2.3, -2.3, 3.21), "#f4efe0", sides=20)
    R.box((0.06, 0.55, 0.03), (2.3, -2.3, 3.23), "#c62828", rot=(0, 0, 30))
    R.cyl(0.75, 1.5, (-5.2, -8.2, 0.75), "#7a5a3a", r2=0.9, sides=14, rough=0.9)               # wastebasket
    for (x, y, z, s) in ((-5.0, -8.0, 1.55, 0.36), (-5.5, -8.4, 1.5, 0.3), (-4.2, -7.3, 0.25, 0.3),
                         (-6.2, -6.8, 0.22, 0.26), (-3.7, -8.7, 0.24, 0.28), (-4.6, -6.4, 0.2, 0.22)):
        R.blob(s, (x, y, z), "#f3e3bf", rough=0.9)
    S.occluder([R.root])

    # map towers in the back corners (the tower that tips is a plan prop)
    for (x, y, s) in ((-12.0, -10.4, 1.38), (12.2, -10.0, 1.3)):
        _lib("map_stack", x, y, 0.0, rng.uniform(-10, 10), s)

    # ceiling with beams, the hanging lamp, sconces, light
    C = Batch("mr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("mr_ceiling", "#d9c9a6", 0.8))
    for x in range(-12, 13, 4):
        C.box((x, (Y0 + Y1) / 2, H - 0.3), (0.6, Y1 - Y0, 0.6), mats["frame"])
    for lx in (-4.6, 4.6):                                    # two hanging lamps over the desk's ends (the sign
        C.box((lx, -3.0, H - 1.5), (0.1, 0.1, 3.0), mat("mr_cord", "#111111", 0.5))      # stays clear between)
        C.cone((lx, -3.0, H - 3.4), 1.1, 0.35, 0.8, mat("mr_shade", "#b7791f", 0.4), sides=14)
        C.box((lx, -3.0, H - 3.5), (0.5, 0.5, 0.3), emit_mat("mr_bulb", "#fff1c1", 8.0))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    for sx in (-1, 1):                                                                            # wall sconces
        Sc = Batch("mr_sconce_%d" % sx)
        x = sx * (X1 - 0.35)
        Sc.box((x, -1.6, 10.0), (0.3, 0.5, 0.8), mats["brass"])
        Sc.box((x - sx * 0.35, -1.6, 10.55), (0.45, 0.45, 0.5), emit_mat("mr_sconce_glow", "#ffd58a", 6.0))
        cutaway(Sc.build(shadows=False), (sx * X1, 0, 0), (-sx, 0, 0))
        S.point((x - sx * 1.2, -1.6, 10.4), "#ffc777", 160.0, 0.5)
    for lx in (-4.6, 4.6):
        S.point((lx, -3.0, H - 4.0), "#ffd9a0", 480.0, 0.6)
    S.point((3.2, -3.2, 4.6), "#ffd9a0", 120.0, 0.3)                                          # desk lamp
    S.point((2.0, 6.5, 6.5), "#fff0d0", 220.0, 1.5)                                           # window spill
    K.area_light((0, 3.0, H - 0.4), (10.0, 8.0), 380.0, "#fff1dc", shadow=False, square=True)
    S.point((0, 6.0, 7.0), "#ffffff", 140.0, 1.0)


def _quill(x, y, z):
    """A feather quill standing in the inkwell, leaning back."""
    pts = [(x - 0.03, y, z), (x + 0.03, y, z), (x + 0.22, y - 0.35, z + 1.2), (x + 0.08, y - 0.3, z + 1.25)]
    vs = pts + [(px, py + 0.03, pz) for (px, py, pz) in pts]
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return vs, fs


def _build_v1(rng, lk):
    """The original Runners' map room (2026-11-20), kept exactly: the default look."""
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


def build(rng, lk):
    """Default: the original map room, unchanged. Look "v2": true: Gary's old map shop (see the module docstring)."""
    if lk.get("v2"):
        return _build_v2(rng, lk)
    return _build_v1(rng, lk)
