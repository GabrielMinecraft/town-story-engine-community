"""living_room: a cosy living room on Christmas morning (saved set; metadata in living_room.json). Over the Moon,
2026-12-15.

Room for the red couch in the middle facing the camera (place it per beat as a plan prop at (0, -2): seats and the
jump-rope tether use the beat's couch prop), a Christmas tree with the gift pile screen-left
(+x), a brick fireplace with stockings screen-right (-x), a back-wall window with the dawn sky and the gold moon in
it, a rug, a side table + lamp. Ceiling at 11 studs: it is a cutaway that only hides when the camera is ABOVE it, so
low cameras looking up keep it (Bea bonks her head on it). Every wall is a cutaway too.

Night looks (lk "windows": "night", e.g. cozy_night): a night window card (stars, moon, snowy roofs), the ceiling
light low; the tree lights and the fire keep their full glow. `living_room_doorway` (setlib/living_room_doorway.py)
= build(..., doorway=True) (Don't Stay Up, 2026-12-17): the window narrowed to 5 wide at x +3 and a kitchen doorway
3.4 x 8.8 at x -4.6 in the back wall, with a tiled kitchen nook behind it (a cabinet, room for a statue at about
(-4.6, -15)).
"""
import math

import night_kit as NK
import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat

H = 11.0
DOOR_X, DOOR_W, DOOR_H = -4.6, 3.4, 8.8      # living_room_doorway: the back-wall doorway to the kitchen
NOOK_Y = -19.0                               # ... and the kitchen nook's back wall


def _lib(name, x, y, yaw=0.0, scale=1.0, z=0.0):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    r.scale = (scale, scale, scale)
    return r


def build(rng, lk, doorway=False, fogg=False):
    X0, X1, Y0, Y1 = -17.0, 17.0, -12.0, 11.0
    nightwin = NK.windows(lk)
    try:
        planks = _noise_mat("lr_planks", "#9a5f36", "#87512c", scale=6.0, rough=0.5, bump=0.1, detail=2)
    except Exception:
        planks = mat("lr_planks", "#9a5f36", 0.5)
    plane("lr_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    if fogg:                                        # fogg_room: a drab grey-green room, no Christmas
        wall, wain = mat("fr_wall", "#a7b5a0", 0.8), mat("fr_wain", "#3d4a3f", 0.6)
    else:
        wall, wain = mat("lr_wall", "#e9dcc4", 0.8), mat("lr_wain", "#2f5d4a", 0.6)
    trim = mat("lr_trim", "#fff8ec", 0.5)

    def wall_group(name, center, size, p, n, extra=None, gap=None):
        B = Batch(name)
        cx, cy = center
        if gap:                                     # a doorway (x0, x1, top) in a wall that runs along x
            ga, gb, gt = gap
            for xa, xb in ((cx - size[0] / 2, ga), (gb, cx + size[0] / 2)):
                c, w = (xa + xb) / 2, xb - xa
                B.box((c, cy, 1.6), (w, size[1], 3.2), wain)
                B.box((c, cy, 3.2 + (H - 3.2) / 2), (w, size[1], H - 3.2), wall)
                B.box((c, cy, 3.25), (w + (0.05 if xa < ga else 0.0), size[1] + 0.1, 0.25), trim)
            B.box(((ga + gb) / 2, cy, (gt + H) / 2), (gb - ga, size[1], H - gt), wall)
        else:
            B.box((cx, cy, 1.6), (size[0], size[1], 3.2), wain)
            B.box((cx, cy, 3.2 + (H - 3.2) / 2), (size[0], size[1], H - 3.2), wall)
            B.box((cx, cy, 3.25), (size[0] + 0.05, size[1] + 0.1, 0.25), trim)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):                                    # the window (dawn sky + the moon), the fireplace, a garland
        wx, wz, ww, wh = (3.0, 7.0, 5.0, 4.8) if doorway else (0.0, 7.0, 7.0, 4.8)
        B.box((wx, Y0 + 0.3, wz), (ww + 0.6, 0.25, wh + 0.6), trim)
        if nightwin:
            NK.window_card(B, (wx, Y0 + 0.43, wz), ww, wh, (0, 1, 0), seed=6, stars=12,
                           tower=bool((lk or {}).get("tower_window")))   # LEAP Year: the gold clock tower
        else:
            for k, (c, e) in enumerate((("#f7b6c2", 1.5), ("#d9b8e0", 1.4), ("#9dbbee", 1.4))):  # pink low, blue high
                B.box((wx, Y0 + 0.44, wz - wh / 2 + wh / 6 + k * wh / 3), (ww, 0.08, wh / 3 + 0.02),
                      emit_mat("lr_sky%d" % k, c, e))
            mx, my, mz, r, n = wx + (1.1 if doorway else 1.6), Y0 + 0.52, wz + 0.9, 0.95, 24      # the moon: a disc
            verts = [(mx, my, mz)] + [(mx + r * math.cos(2 * math.pi * k / n), my,
                                       mz + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
            B.mesh(verts, [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)], emit_mat("lr_moon", "#ffe28a", 3.0))
        if doorway:
            _kitchen_nook(B, Y0)
        for snow_z in (wz - wh / 2 + 0.15,):                                                    # snow on the sill
            B.box((wx, Y0 + 0.6, snow_z), (ww, 0.4, 0.3), mat("lr_snow", "#f4f7fb", 0.6))
        B.box((wx, Y0 + 0.55, wz), (0.2, 0.15, wh), trim)                                       # window cross
        B.box((wx, Y0 + 0.55, wz), (ww, 0.15, 0.2), trim)
        # fireplace screen-right (-x)
        fx = -10.5
        brick = mat("lr_brick", "#a5452f", 0.85)
        B.box((fx, Y0 + 1.0, 2.6), (6.4, 2.0, 5.2), brick)
        B.box((fx, Y0 + 2.05, 1.6), (3.4, 0.2, 2.8), mat("lr_hearth_dark", "#24130c", 0.9))
        if fogg:                                    # the fire is out: cold ash and a grate
            B.box((fx, Y0 + 1.6, 1.0), (2.6, 1.0, 0.2), mat("fr_ash", "#5a5550", 0.95))
            for gx in (-0.9, -0.3, 0.3, 0.9):
                B.box((fx + gx, Y0 + 2.0, 1.4), (0.1, 0.1, 1.0), mat("fr_grate", "#1a1a1a", 0.4))
        else:
            B.box((fx, Y0 + 1.6, 2.0), (2.6, 1.0, 1.4), emit_mat("lr_fire", "#ff8a2a", 5.0))
        B.box((fx, Y0 + 1.6, 1.2), (2.8, 1.2, 0.4), mat("lr_logs", "#5b341a", 0.8))
        B.box((fx, Y0 + 1.3, 5.4), (7.2, 2.8, 0.45), mat("lr_mantel", "#5a3820", 0.6))
        for i, c in enumerate(() if fogg else ("#d62828", "#2a9d8f", "#d62828")):              # stockings
            x = fx - 2.2 + i * 2.2
            B.box((x, Y0 + 2.75, 4.6), (0.8, 0.3, 1.3), mat("lr_stock%d" % i, c, 0.8))
            B.box((x - 0.25, Y0 + 2.75, 3.95), (1.2, 0.3, 0.5), mat("lr_stock%d" % i, c, 0.8))
            B.box((x, Y0 + 2.8, 5.15), (0.95, 0.35, 0.3), mat("lr_cuff", "#ffffff", 0.8))
        for k in range(0 if fogg else 34):                                                      # garland + bulbs
            x = X0 + 1 + k * (X1 - X0 - 2) / 33
            z = 10.2 + 0.35 * math.sin(k * 0.9)
            B.box((x, Y0 + 0.4, z), (1.0, 0.3, 0.4), mat("lr_garland", "#2d6a4f", 0.8))
            col = ("#ff4d4d", "#ffd23f", "#4dabff", "#5ce65c")[k % 4]
            B.box((x, Y0 + 0.62, z - 0.35), (0.25, 0.25, 0.3), emit_mat("lr_bulb%d" % (k % 4), col, 4.0))

    def side(B, x):                                 # a framed picture on each side wall
        B.box((x, -3.0, 6.5), (0.15, 3.2, 2.4), mat("lr_frame", "#5a3820", 0.6))
        B.box((x + (0.1 if x < 0 else -0.1), -3.0, 6.5), (0.1, 2.7, 1.9), mat("lr_pic", "#89c2d9", 0.7))

    wall_group("lr_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back,
               gap=(DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2, DOOR_H) if doorway else None)
    wall_group("lr_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0))
    wall_group("lr_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0),
               lambda B: side(B, X0 + 0.1))
    wall_group("lr_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0),
               lambda B: side(B, X1 - 0.1))

    R = Batch("lr_rug")                                                                         # rug under the couch
    rc1, rc2 = ("#5b4a3a", "#8a7a62") if fogg else ("#8e2c3a", "#c9a66b")
    R.box((0.0, 0.0, 0.05), (13.0, 9.0, 0.1), mat("lr_rug" + ("_f" if fogg else ""), rc1, 0.95))
    R.box((0.0, 0.0, 0.07), (11.6, 7.6, 0.1), mat("lr_rug_in" + ("_f" if fogg else ""), rc2, 0.95))
    R.box((0.0, 0.0, 0.09), (10.2, 6.2, 0.1), mat("lr_rug" + ("_f" if fogg else ""), rc1, 0.95))
    R.build(shadows=False)

    # the couch is NOT built here: place it per beat as a plan prop at (0, -2) ({"prop": "couch", "pos": [0, -2]})
    # so tethers ("from": "couch") and seats ("couch_l"/"couch_m"/"couch_r", moves/chain.prop_seat) can find it
    if fogg:
        _fogg_dressing(rng)
    else:
        _lib("xmas_tree", 10.5, -7.5, 0.0, 0.5)                                                 # ~9.3 tall
        _lib("gift_pile", 9.0, -3.6, 0.0, 0.42)
    T = Batch("lr_sidetable")                                                                   # side table + lamp
    wood = mat("lr_table", "#6e3b1f", 0.5)
    tx = 4.6 if doorway else (3.4 if fogg else -4.6)   # doorway: the other couch end; fogg: beside the armchair
    T.box((tx, -2.2, 1.6), (1.8, 1.8, 0.25), wood)
    for dx in (-0.7, 0.7):
        for dy in (-0.7, 0.7):
            T.box((tx + dx, -2.2 + dy, 0.75), (0.2, 0.2, 1.5), wood)
    T.build()
    _lib("lamp", tx, -2.2, 0.0, 0.8, z=1.72)
    if fogg:
        _lib("mug", tx - 0.45, -1.75, 0.0, 0.8, z=1.72)

    C = Batch("lr_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("lr_ceiling", "#fbf6ee", 0.8))
    if not fogg:          # LEAP Year: no fixture in Fogg's room: the giant's hand bursts the ceiling right there
        C.cone((0, -2.0, H - 0.3), 1.4, 0.5, 0.3, emit_mat("lr_light", "#ffe6b8", 1.0 if nightwin else 3.0),
               sides=12)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))

    K.area_light((0, -1.0, H - 0.4), (9.0, 9.0), 600.0 if fogg else 1000.0, "#ffe8cc", shadow=True, square=True)
    if fogg:                                       # one dim lamp + the TV's blue glow carry the room
        NK.keep(S.point((tx, -2.2, 3.6), "#ffcf8a", 140.0, 0.6))
        NK.keep(S.point((FOGG_TV[0] + 1.6, FOGG_TV[1] + 0.6, 2.8), "#7fb2ff", 520.0, 1.0))
        if nightwin:
            NK.moonlight((0.0, Y0 + 1.0, 7.0), (7.0, 4.8), 260.0, (math.radians(90), 0, 0))
            NK.front_fill((0.0, Y1 - 1.0, 6.5), (X1 - X0 - 4.0, 6.0), 420.0, "#b4b4f0")
        return
    fire = S.point((-10.5, Y0 + 3.5, 2.2), "#ff9a3c", 450.0, 1.2)                              # fireplace glow
    tree = S.point((10.5, -6.0, 5.0), "#ffd27a", 260.0, 1.0)                                    # tree lights
    if nightwin:                                   # night: the tree and the fire carry the room (not dimmed)
        NK.keep(fire).data.energy = 650.0
        NK.keep(tree).data.energy = 380.0
        NK.moonlight((3.0 if doorway else 0.0, Y0 + 1.0, 7.0), (5.0 if doorway else 7.0, 4.8), 300.0,
                     (math.radians(90), 0, 0))
        NK.front_fill((0.0, Y1 - 1.0, 6.5), (X1 - X0 - 4.0, 6.0), 450.0, "#b4b4f0")
    else:
        K.area_light((0, Y0 + 1.0, 7.0), (8.0, 5.0), 300.0, "#f4c8d6", shadow=False, rot=(math.radians(90), 0, 0))
    if doorway:                                    # the kitchen nook behind the doorway: cool, even light
        K.area_light((DOOR_X, (Y0 + NOOK_Y) / 2, H - 0.6), (5.0, 4.0), 260.0 * (0.4 if nightwin else 1.0),
                     "#e4ecff", shadow=False, square=False)


FOGG_TV = (-6.4, -1.2)                       # fogg_room: the TV's centre (x, y); its screen faces +x, toward the chair


def _fogg_dressing(rng):
    """fogg_room (LEAP Year, 2026-12-22): Mr. Fogg's lonely living room instead of the Christmas dressing: a small
    old TV on a stand screen-right (its screen faces +x, toward the armchair at (0, -2), blue glow), a tall bookshelf
    in the screen-left back corner where the tree was, a coat rack by it. The armchair is a plan prop like the
    couch: {"prop": "armchair:olive", "pos": [0, -2]}."""
    tx, ty = FOGG_TV
    wood, dark = mat("fr_wood", "#5a3a22", 0.55), mat("fr_tv", "#2b2b30", 0.45)
    T = Batch("fr_tv")
    T.box((tx, ty, 1.1), (1.6, 2.6, 2.2), wood)                                          # the stand
    T.box((tx + 0.81, ty, 1.1), (0.04, 2.2, 1.7), mat("fr_wood_dk", "#3f2817", 0.6))     # its doors
    T.box((tx, ty, 3.25), (1.9, 3.0, 2.1), dark)                                         # the TV box
    T.box((tx + 0.97, ty, 3.25), (0.05, 2.5, 1.65), emit_mat("fr_screen", "#8fc0ff", 2.2))  # the screen (glows)
    for s in (-1, 1):                                                                    # rabbit ears
        T.obox((tx - 0.2, ty + s * 0.4, 5.0), (1, 0, 0), (0, 0.87, -s * 0.5), (0, s * 0.5, 0.87), (0.08, 0.08, 1.6),
               dark)
    T.build()
    bx, by = 10.8, -10.3                                                                 # bookshelf, back corner
    Sh = Batch("fr_shelf")                         # an open case: back panel, sides, top, bottom, shelves, books
    # (no two faces share a plane: the back sits between the sides and under the top, or they z-fight)
    Sh.box((bx, by - 0.55, 3.43), (3.96, 0.2, 6.86), mat("fr_shelf_in", "#2e1d10", 0.8))
    for sx in (-1, 1):
        Sh.box((bx + sx * 2.15, by, 3.6), (0.3, 1.3, 7.2), wood)
    Sh.box((bx, by, 7.05), (4.0, 1.3, 0.3), wood)
    cols = ["#8e2c3a", "#2f5d4a", "#c9a66b", "#3b4f7a", "#6b4a2a", "#9a8f7a"]
    for s in range(4):
        z = 0.5 + s * 1.65
        Sh.box((bx, by + 0.1, z), (4.0, 1.1, 0.12), wood)
        x = bx - 1.85
        while x < bx + 1.5:
            w, h = rng.uniform(0.22, 0.42), rng.uniform(0.9, 1.3)
            Sh.box((x + w / 2, by + 0.25, z + 0.06 + h / 2), (w, 0.75, h), mat("fr_book%d" % (s % 6),
                                                                              cols[rng.randrange(len(cols))], 0.8))
            x += w + 0.04
    Sh.build()
    C = Batch("fr_coatrack")                                                             # coat rack + his mail cap
    C.box((7.6, -10.6, 3.2), (0.25, 0.25, 6.4), wood)
    C.box((7.6, -10.6, 0.15), (1.6, 1.6, 0.3), wood)
    C.box((7.6, -10.35, 5.0), (1.5, 0.5, 2.6), mat("fr_coat", "#4a5d7a", 0.9))
    C.box((7.6, -10.6, 6.55), (1.0, 1.0, 0.4), mat("fr_cap", "#3b4f7a", 0.7))
    C.build()


def _kitchen_nook(B, Y0):
    """Behind the back-wall doorway (living_room_doorway): door casing, a few studs of kitchen (tile floor, a base
    cabinet + counter + wall cabinet, a window-less wall), room for a statue at about (DOOR_X, -15). Part of the back
    wall's cutaway group, so it hides with the wall when the camera is behind it."""
    d0, d1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
    trim = mat("lr_trim", "#fff8ec", 0.5)
    for x in (d0 - 0.15, d1 + 0.15):                                            # door casing (room side)
        B.box((x, Y0 + 0.05, (DOOR_H + 0.3) / 2), (0.35, 0.15, DOOR_H + 0.3), trim)
    B.box((DOOR_X, Y0 + 0.05, DOOR_H + 0.15), (DOOR_W + 0.7, 0.15, 0.35), trim)
    for x in (d0, d1):                                                          # jamb liners
        B.box((x + (0.03 if x == d0 else -0.03), Y0 - 0.25, DOOR_H / 2), (0.06, 0.5, DOOR_H), trim)
    B.box((DOOR_X, Y0 - 0.25, DOOR_H - 0.03), (DOOR_W, 0.5, 0.06), trim)
    nx0, nx1, ny1 = DOOR_X - 4.2, DOOR_X + 4.2, Y0 - 0.5                        # the nook: x -8.8..-0.4, y -19..-12.5
    kw = mat("lr_nook_wall", "#d9ecec", 0.75)                                    # (the kitchen's wall colour)
    B.box(((nx0 + nx1) / 2, NOOK_Y - 0.25, H / 2), (nx1 - nx0 + 1.0, 0.5, H), kw)
    for x in (nx0 - 0.25, nx1 + 0.25):
        B.box((x, (NOOK_Y + ny1) / 2, H / 2), (0.5, ny1 - NOOK_Y, H), kw)
    tiles = K.checker_mat("lr_nook_tile", "#f3ede2", "#e4dcc9", 2.2, rough=0.25)
    B.box(((nx0 + nx1) / 2, (NOOK_Y + ny1) / 2, 0.03), (nx1 - nx0, ny1 - NOOK_Y, 0.06), tiles)
    NC = Batch("lr_nook_ceiling")                                               # hides with the room ceiling
    NC.box(((nx0 + nx1) / 2, (NOOK_Y + ny1) / 2, H - 0.1), (nx1 - nx0 + 1.0, ny1 - NOOK_Y, 0.2),
           mat("lr_nook_ceil", "#fbf6ee", 0.8))
    cutaway(NC.build(shadows=False), (0, 0, H), (0, 0, -1))
    cab, top = mat("lr_nook_cab", "#5b7a8c", 0.55), mat("lr_nook_counter", "#2f2a28", 0.3)
    cx = nx0 + 1.9                                                              # one base cabinet + counter, a wall
    B.box((cx, NOOK_Y + 0.9, 1.5), (3.2, 1.8, 3.0), cab)                         # cabinet above it (screen-right
    B.box((cx, NOOK_Y + 0.95, 3.15), (3.5, 2.0, 0.3), top)                       # of the statue spot)
    B.box((cx, NOOK_Y + 0.5, 6.6), (3.0, 1.0, 2.6), cab)
    for dz in (1.5, 6.6):
        B.box((cx, NOOK_Y + 1.82 if dz < 3 else NOOK_Y + 1.02, dz), (2.6, 0.06, 2.2 if dz < 3 else 2.2),
              mat("lr_nook_door", "#4a6476", 0.5))
