"""kitchen: a real standalone home kitchen (saved set; metadata in kitchen.json).

Counter run + stove + sink/window along the back wall (y -9), a tall fridge on the right wall, a center island
with a hanging light, pale cabinets, tile floor. Indoor: every wall and the ceiling are cutaways.

Night looks (lk "windows": "night", e.g. kitchen_night): a night window card over the sink, the pendants low,
moonlight from the window. `kitchen_doorway` (setlib/kitchen_doorway.py) = build(..., doorway=True): a doorway in
the screen-right wall (x -14, y -5..-1, 4 x 7.5) onto a dark hall, a real oven cavity in the base cabinets behind
the `oven_front` prop (place it at (0, -7.2, 0)), a wall socket on the backsplash at (2.4, -7.27, 3.9), and no
fruit bowl (its red apple broke Don't Stay Up's red-means-12:00 rule).
"""
import math

import night_kit as NK
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway

DOOR_Y = (-5.0, -1.0)       # kitchen_doorway: the doorway in the x -14 wall (y range), 7.5 tall
DOOR_H = 7.5
OVEN = (-1.7, 1.7, 0.25, 2.8)   # kitchen_doorway: the oven cavity in the base cabinets (x0, x1, z0, z1)
SOCKET = (2.4, -7.27, 3.9)


def build(rng, lk, doorway=False):
    X0, X1, Y0, Y1, H = -14.0, 14.0, -9.0, 7.0, 9.5
    nightwin = NK.windows(lk)
    tile = K.checker_mat("kit_tile", "#f3ede2", "#e4dcc9", 2.2, rough=0.25)
    plane("kit_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, tile)
    wall = mat("kit_wall", "#d9ecec", 0.75)
    cab = mat("kit_cab", "#5b7a8c", 0.55)
    cab_top = mat("kit_counter", "#2f2a28", 0.3)
    backsplash = mat("kit_splash", "#eef3f0", 0.35)
    trim = mat("kit_trim", "#fbfbf8", 0.5)
    sky = emit_mat("kit_window", "#cfe8ff", 1.6)
    steel = mat("kit_steel", "#c7ccd1", 0.25, spec=0.6)
    dark = mat("kit_dark", "#1f2937", 0.3)
    handle = mat("kit_handle", "#9aa4ad", 0.3, spec=0.6)

    def wall_group(name, center, size, p, n, extra=None, full=True):
        B = Batch(name)
        cx, cy = center
        if full:
            B.box((cx, cy, H / 2), size + (H,), wall)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):                                            # counter run, stove, sink + window, upper cabinets
        if doorway:                                         # base cabinets around a real oven cavity
            ox0, ox1, oz0, oz1 = OVEN
            L = X1 - X0 - 2.0
            for xa, xb in ((-L / 2, ox0), (ox1, L / 2)):
                B.box(((xa + xb) / 2, Y0 + 0.9, 1.5), (xb - xa, 1.8, 3.0), cab)
            B.box((0, Y0 + 0.9, oz0 / 2), (ox1 - ox0, 1.8, oz0), cab)
            B.box((0, Y0 + 0.9, (oz1 + 3.0) / 2), (ox1 - ox0, 1.8, 3.0 - oz1), cab)
            inside = mat("kit_oven_in", "#15181d", 0.6)
            yc = Y0 + 1.1                                   # cavity y -8.6 (the old door = its back) .. -7.2
            for sx in (-1, 1):                              # lining: sides, floor, roof
                B.box((sx * (ox1 - 0.05), yc, (oz0 + oz1) / 2), (0.1, 1.4, oz1 - oz0), inside)
            B.box((0, yc, oz0 + 0.05), (ox1 - ox0, 1.4, 0.1), inside)
            B.box((0, yc, oz1 - 0.05), (ox1 - ox0, 1.4, 0.1), inside)
            for z in (1.05, 1.85):                          # two racks
                for k in range(7):
                    B.box((-1.35 + k * 0.45, yc, z), (0.05, 1.2, 0.05), steel)
                B.box((0, yc + 0.55, z), (3.2, 0.05, 0.05), steel)
        else:
            B.box((0, Y0 + 0.9, 1.5), (X1 - X0 - 2.0, 1.8, 3.0), cab)             # base cabinets
        B.box((0, Y0 + 0.9, 3.15), (X1 - X0 - 1.6, 2.0, 0.3), cab_top)            # countertop
        B.box((0, Y0 + 0.9, 4.0), (X1 - X0 - 2.0, 1.6, 1.4), backsplash)          # backsplash tile band
        # stove (center)
        B.box((0, Y0 + 0.95, 3.22), (3.4, 1.8, 0.08), dark)                       # cooktop
        for bx in (-1.1, 1.1):
            for by in (-0.5, 0.5):
                B.cone((bx, Y0 + 0.95 + by, 3.27), 0.42, 0.42, 0.03, mat("burner", "#111827", 0.4), sides=16)
        B.box((0, Y0 + 0.35, 1.4), (3.2, 0.1, 2.6), dark)                         # oven door
        B.box((0, Y0 + 0.3, 2.55), (3.0, 0.06, 0.12), handle)                     # oven handle
        # sink (left of stove) + window above
        B.box((-5.0, Y0 + 0.9, 3.17), (2.4, 1.4, 0.18), steel)
        B.box((-5.0, Y0 + 0.92, 3.1), (2.0, 1.1, 0.22), mat("basin", "#8b96a0", 0.35))
        B.box((-5.0, Y0 + 0.55, 3.7), (0.12, 0.9, 0.9), steel)                    # faucet neck
        B.box((-5.0, Y0 + 0.2, 4.1), (0.6, 0.12, 0.12), steel)                    # faucet spout
        B.box((-5.0, Y0 + 0.3, 6.0), (3.6, 0.2, 3.4), trim)
        if nightwin:
            NK.window_card(B, (-5.0, Y0 + 0.4, 6.0), 3.0, 2.8, (0, 1, 0), seed=4, stars=7)
        else:
            B.box((-5.0, Y0 + 0.42, 6.0), (3.0, 0.1, 2.8), sky)
        if doorway:                                                              # wall socket (a duplex outlet)
            sx_, sy_, sz_ = SOCKET
            B.box((sx_, sy_, sz_), (0.6, 0.06, 0.85), mat("kit_socket", "#f4f3ee", 0.4))
            for dz in (-0.18, 0.18):
                for dx in (-0.09, 0.09):
                    B.box((sx_ + dx, sy_ + 0.03, sz_ + dz), (0.05, 0.02, 0.16), mat("kit_slot", "#2a2a2a", 0.6))
        for i in range(-6, 7, 3):                                                # upper cabinets (gap over sink)
            if -2 <= i <= 2:
                continue
            x = i * 1.5
            B.box((x, Y0 + 0.5, 6.6), (2.6, 1.0, 2.6), cab)
            B.box((x, Y0 + 0.03, 6.6), (2.3, 0.06, 2.3), mat("cab_door", "#4a6476", 0.5))

    def right(B):                                                                 # tall fridge + pantry
        B.box((X1 - 1.4, -2.0, 4.0), (2.8, 3.0, 8.0), steel)
        B.box((X1 - 1.4, -0.52, 4.0), (0.06, 0.06, 7.6), handle)
        B.box((X1 - 1.4, -3.45, 4.0), (0.06, 0.06, 7.6), handle)
        B.box((X1 - 0.9, -2.0, 8.05), (2.4, 2.6, 0.1), mat("fridge_line", "#8b96a0", 0.3))
        B.box((X1 - 1.4, 3.0, 2.5), (2.6, 2.2, 5.0), cab)                         # pantry cupboard
        B.box((X1 - 0.08, 3.0, 2.5), (0.06, 1.8, 4.6), handle)

    wall_group("kit_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("kit_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    if doorway:
        wall_group("kit_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0),
                   lambda B: _doorway_wall(B, X0, Y0, Y1, H, wall, trim), full=False)
    else:
        wall_group("kit_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0))
    wall_group("kit_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1 - 2.8, 0, 0), (-1, 0, 0), right)

    # island (center, a surface for props; also where everyone naturally stands)
    I = Batch("island")
    I.box((0, -2.0, 1.5), (6.0, 3.0, 3.0), cab)
    I.box((0, -2.0, 3.15), (6.4, 3.4, 0.3), cab_top)
    I.build()

    # hanging pendant lights over the island
    P = Batch("pendants")
    for x in (-1.6, 1.6):
        P.box((x, -2.0, 7.4), (0.06, 0.06, 1.6), mat("cord", "#2a2a2a", 0.6))
        P.cone((x, -2.0, 6.4), 0.55, 0.3, 0.6, emit_mat("pendant", "#ffe3a8", 0.5 if nightwin else 2.0), sides=12)
    P.build()
    K.area_light((0, -2.0, H - 0.5), (7.0, 4.0), 900.0, "#fff3e0", shadow=True, square=False)
    if nightwin:                                                                 # cool fill from the window
        NK.moonlight((-5.0, Y0 + 1.6, 6.0), (3.0, 2.8), 520.0, (math.radians(90), 0, 0))
        NK.front_fill((0.0, Y1 - 1.0, 6.0), (X1 - X0 - 4.0, 5.0), 500.0)
    else:
        K.area_light((-5.0, Y0 + 1.5, 5.5), (3.0, 2.5), 400.0, "#dff0ff", shadow=False)

    # floor mat + a fruit bowl for life
    B2 = Batch("rug")
    B2.box((0, 1.0, 0.03), (4.5, 2.6, 0.06), mat("kit_rug", "#c7876b", 0.8))
    B2.build()
    if not doorway:                      # kitchen_doorway: no fruit bowl (red = 12:00 in Don't Stay Up)
        bowl = Batch("fruit_bowl")
        bowl.cone((-2.0, -2.0, 3.3), 0.55, 0.55, 0.3, mat("bowl", "#e2e8f0", 0.4), sides=16)
        for i, c in enumerate(("#f59e0b", "#ef4444", "#84cc16")):
            a = i * 2.1
            bowl.cone((-2.0 + 0.3 * math.cos(a), -2.0 + 0.3 * math.sin(a), 3.55), 0.26, 0.24, 0.3,
                      mat("fruit%d" % i, c, 0.5), sides=10)
        bowl.build()

    C = Batch("kit_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("kit_ceil", "#fbf6ee", 0.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))


def _doorway_wall(B, X0, Y0, Y1, H, wall, trim):
    """The x -14 wall with a doorway (y DOOR_Y, DOOR_H tall) and a dark hall behind it (runs along y, back wall
    4.5 studs beyond). All one cutaway group: it hides with the wall when the camera is outside."""
    d0, d1 = DOOR_Y
    xc = X0 - 0.25
    for ya, yb in ((Y0, d0), (d1, Y1)):                                         # the wall on both sides
        B.box((xc, (ya + yb) / 2, H / 2), (0.5, yb - ya, H), wall)
    B.box((xc, (d0 + d1) / 2, (DOOR_H + H) / 2), (0.5, d1 - d0, H - DOOR_H), wall)   # header
    for y in (d0 - 0.12, d1 + 0.12):                                            # door casing (room side)
        B.box((X0 + 0.04, y, (DOOR_H + 0.2) / 2), (0.12, 0.3, DOOR_H + 0.2), trim)
    B.box((X0 + 0.04, (d0 + d1) / 2, DOOR_H + 0.1), (0.12, d1 - d0 + 0.54, 0.3), trim)
    for y in (d0, d1):                                                          # jamb liners (the wall's thickness)
        B.box((xc, y + (0.03 if y == d0 else -0.03), DOOR_H / 2), (0.5, 0.06, DOOR_H), trim)
    B.box((xc, (d0 + d1) / 2, DOOR_H - 0.03), (0.5, d1 - d0, 0.06), trim)
    hall = mat("kit_hall", "#3b4458", 0.8)                                       # the dark hall
    hall_floor = mat("kit_hall_floor", "#5a4634", 0.6)
    XB = X0 - 5.0                                                              # hall back wall
    B.box((XB - 0.25, (Y0 + Y1) / 2, H / 2), (0.5, Y1 - Y0, H), hall)
    for y in (Y0 - 0.25, Y1 + 0.25):                                            # hall ends
        B.box(((XB + X0 - 0.5) / 2, y, H / 2), (X0 - 0.5 - XB, 0.5, H), hall)
    B.box(((XB + X0 - 0.5) / 2, (Y0 + Y1) / 2, 0.02), (X0 - 0.5 - XB, Y1 - Y0, 0.04), hall_floor)
    HC = Batch("kit_hall_ceiling")                                              # hides with the room ceiling
    HC.box(((XB + X0 - 0.5) / 2, (Y0 + Y1) / 2, H - 0.05), (X0 - 0.5 - XB, Y1 - Y0, 0.1), hall)
    cutaway(HC.build(shadows=False), (0, 0, H), (0, 0, -1))
    B.box((XB + 0.06, -6.0, 3.6), (0.12, 3.4, 7.2), mat("kit_hall_door", "#2c3344", 0.7))   # a door across the hall
    B.box((XB + 0.1, -3.0, 5.0), (0.1, 1.6, 1.3), mat("kit_hall_pic", "#4b5a78", 0.7))      # a picture
