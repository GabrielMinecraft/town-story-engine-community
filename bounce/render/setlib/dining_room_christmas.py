"""dining_room_christmas: the family dining room on Christmas Eve night (saved set; metadata in
dining_room_christmas.json). Clean Your PLATE, 2026-12-21. A re-dress of `dining_room_thanksgiving`: the same room
box (x -18..18, y -13..11, ceiling 11) and the same table (20 x 5 at (0, -6), top z 3.05).

+x = screen-left, camera on +y.
- Table: cream cloth, red runner. The runner lane y -6.0 from x 6 to -8.6 is CLEAR (a plate slides along it) and
  ends on a gold charger (r 0.95, top z 3.11) at the head end (-8.6, -6.0), with an "AUNT LADLE" tent card behind
  it. White plates are NOT built in (plan props). Low dishes on the front strip (y -4.5): bread basket x 9, roast
  x 3, gravy boat x -1. Two short candles at (9.5, -7.2) and (3.8, -7.2). A cup at each of the three places; Leo's
  place (6.5, -7.8) also has a placemat and a fork (his plate is on his lap).
- Chairs: three, behind the table at y -10 facing +y: x 6.5, 0.5, -6 (propinfo.SEATS chair1-3). None at the head.
- Back wall: the EXIT window at x -11 and a second window at x 0 (openings 4.8 x 4.2, centre z 6.0). Both are real
  holes with a night view 3.4 studs behind the glass (night_kit card when the look has windows "night": snowy
  roofs, moon; a snowman low in the x 0 window), so there is room to fly something between glass and view. At
  x +9.3 a framed family photo, at x +12.6 a wreath. String lights + a dark pine swag along the top.
- Screen-right wall (x -18): a doorway y -8.6..-4.6, 8 tall, white trim, onto a warm-lit kitchen (tile floor to
  x -25, y -12.6..-0.6, counters + stove on its far wall): walk in from about (-21, -6.6).
- Sideboard (walnut, top z 3.2) in the screen-right back corner, centre (-15.9, -11.9), with the TOWER OF FORTY
  plates at (-16.8, -11.9) (top ~9.2, leaning a little toward the room) and a stew pot at (-15.2, -11.9).
- A small dark-pine Christmas tree with lights and a few gifts at (15.5, -10) (an occluder).
- No saturated green anywhere (a bright green pea is the hero prop): pine / garland are #2f4a3a.

`dining_room_christmas_open` (setlib/dining_room_christmas_open.py) = build(..., window_open=True): the exit window
burst open (both sashes swung outward, the curtains thrown wide).
"""
import math

import night_kit as NK
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway

X0, X1, Y0, Y1, H = -18.0, 18.0, -13.0, 11.0, 11.0
WAIN = 3.4                                   # wainscot height
WIN_W, WIN_H, WIN_Z = 4.8, 4.2, 6.0          # window openings (centre height WIN_Z)
EXIT_X, MID_X = -11.0, 0.0                   # the exit window (behind the head mark) and the middle window
VIEW_Y = Y0 - 3.9                            # the night view behind the windows (3.4 behind the wall's outside)
DOOR_Y, DOOR_H = (-8.6, -4.6), 8.0           # the doorway in the x -18 wall
KIT_X, KIT_Y = -25.0, (-12.6, -0.6)          # the kitchen behind it: far wall x, y range
PINE = "#2f4a3a"


def build(rng, lk, window_open=False):
    night = NK.windows(lk)
    try:
        planks = _noise_mat("dx_planks", "#a8683a", "#96592f", scale=6.0, rough=0.5, bump=0.1, detail=2)
    except Exception:
        planks = mat("dx_planks", "#a8683a", 0.5)
    plane("dx_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, planks)
    wallm, wain = mat("dx_wall", "#f1e3c4", 0.8), mat("dx_wain", "#7b262b", 0.6)
    trim = mat("dx_trim", "#fff8ec", 0.5)
    walnut, walnut2 = mat("dx_walnut", "#5a3a24", 0.5), mat("dx_walnut_dark", "#47301f", 0.5)
    pine, pine2 = mat("dx_pine", PINE, 0.85), mat("dx_pine2", "#375544", 0.85)
    gold = mat("dx_gold", "#d4a017", 0.3)
    red = mat("dx_red", "#a3202a", 0.7)
    curtain = mat("dx_curtain", "#7d2a33", 0.9)
    bulbs = [emit_mat("dx_bulb_warm", "#ffe2a8", 5.0), emit_mat("dx_bulb_red", "#ff5546", 5.0),
             emit_mat("dx_bulb_gold", "#ffc23a", 5.0)]
    wire = mat("dx_wire", "#2a2622", 0.7)

    def wall(B, along, fixed, a0, a1, inward, holes=()):
        """A 0.5-thick wall along x (at y = fixed) or y (at x = fixed), wainscot below WAIN, with rectangular
        holes (a_lo, a_hi, z_lo, z_hi) and a chair rail on the room side (inward = +1 / -1 along the other axis)."""
        def put(lo, hi, z0, z1, m, thick=0.5, off=0.0):
            if hi - lo < 1e-6 or z1 - z0 < 1e-6:
                return
            c, w = (lo + hi) / 2, hi - lo
            if along == "x":
                B.box((c, fixed + off, (z0 + z1) / 2), (w, thick, z1 - z0), m)
            else:
                B.box((fixed + off, c, (z0 + z1) / 2), (thick, w, z1 - z0), m)

        def column(lo, hi, z0, z1):
            put(lo, hi, z0, min(z1, WAIN), wain)
            put(lo, hi, max(z0, WAIN), z1, wallm)
            if z0 < WAIN < z1:                                                   # chair rail
                put(lo, hi, WAIN - 0.02, WAIN + 0.24, trim, thick=0.12, off=inward * 0.27)
            if z0 < 0.01:                                                       # skirting board
                put(lo, hi, 0.0, 0.45, trim, thick=0.1, off=inward * 0.27)

        at = a0
        for h0, h1, z0, z1 in sorted(holes):
            column(at, h0, 0.0, H)
            column(h0, h1, 0.0, z0)
            column(h0, h1, z1, H)
            at = h1
        column(at, a1, 0.0, H)

    def lights_run(B, pts, y=None, x=None, step=0.75, k0=0):
        """String lights + a dark pine swag hung from hooks `pts` [(a, z)] along a wall (y fixed: runs along x)."""
        k = k0
        for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
            n = max(2, int(round(abs(a1 - a0) / step)))
            for i in range(n):
                u = (i + 0.5) / n
                a, z = a0 + (a1 - a0) * u, z0 + (z1 - z0) * u - 0.55 * math.sin(math.pi * u)
                if y is not None:
                    B.box((a, y, z), (abs(a1 - a0) / n + 0.15, 0.3, 0.42), pine2 if k % 2 else pine)
                    B.box((a, y + (0.2 if y < 0 else -0.2), z - 0.3), (0.24, 0.24, 0.3), bulbs[_bulb(k)])
                else:
                    B.box((x, a, z), (0.3, abs(a1 - a0) / n + 0.15, 0.42), pine2 if k % 2 else pine)
                    B.box((x + (0.2 if x < 0 else -0.2), a, z - 0.3), (0.24, 0.24, 0.3), bulbs[_bulb(k)])
                k += 1
        return k

    def window(B, wx, opened, seed, snowman=False):
        """A casement window in the back wall: trim, sill, two sashes (shut, or swung outward), curtains, and the
        view 3.4 studs behind it (night card or an evening sky) boxed in so no angle sees past it."""
        hw, hh = WIN_W / 2, WIN_H / 2
        yc = Y0 - 0.25
        for sx in (-1, 1):                                                       # casing: stiles + rails (they line
            B.box((wx + sx * (hw + 0.13), yc + 0.1, WIN_Z), (0.34, 0.8, WIN_H + 0.6), trim)   # the hole too)
        for sz in (-1, 1):
            B.box((wx, yc + 0.1, WIN_Z + sz * (hh + 0.13)), (WIN_W + 0.6, 0.8, 0.34), trim)
        B.box((wx, Y0 + 0.3, WIN_Z - hh - 0.32), (WIN_W + 1.0, 0.6, 0.16), trim)                  # sill
        # the two sashes: hinged on the outer stiles, 0 = shut, opening outward (-y)
        sw = hw - 0.06
        for sx, ang in ((-1, 66.0 if opened else 0.0), (1, 54.0 if opened else 0.0)):
            hx, hy = wx + sx * (hw - 0.04), yc - 0.05
            dx, dy = -sx * math.cos(math.radians(ang)), -math.sin(math.radians(ang))
            yaw = math.degrees(math.atan2(dy, dx))

            def bar(s0, s1, z, hgt, t=0.14):
                c = (s0 + s1) / 2
                B.box((hx + dx * c, hy + dy * c, z), (s1 - s0, t, hgt), trim, yaw=yaw)
            bar(0.0, 0.2, WIN_Z, WIN_H - 0.12)                                   # hinge stile
            bar(sw - 0.2, sw, WIN_Z, WIN_H - 0.12)                               # meeting stile
            for z in (WIN_Z - hh + 0.16, WIN_Z + hh - 0.16):
                bar(0.2, sw - 0.2, z, 0.2)
            bar(0.2, sw - 0.2, WIN_Z + 0.5, 0.12, t=0.1)                         # one glazing bar
        # curtains on a rod, room side
        B.box((wx, Y0 + 0.45, WIN_Z + hh + 0.75), (WIN_W + 2.6, 0.14, 0.14), walnut2)
        for sx in (-1, 1):
            B.box((wx + sx * (hw + 1.3), Y0 + 0.45, WIN_Z + hh + 0.75), (0.26, 0.26, 0.26), gold)
            top = (wx + sx * (hw + 0.55), Y0 + 0.45, WIN_Z + hh + 0.7)
            if opened:                                   # thrown wide: bottoms kicked out to the side and into the room
                lean, out, length = (0.62 if sx < 0 else 0.48), 0.22, 5.0
            else:
                lean, out, length = 0.0, 0.0, 5.3
            n = math.sqrt(1.0 + lean * lean + out * out)
            uz = (sx * lean / n, out / n, -1.0 / n)                              # down the cloth
            ux = (1.0, 0.0, sx * lean) if lean else (1.0, 0.0, 0.0)
            m = math.sqrt(sum(v * v for v in ux))
            ux = tuple(v / m for v in ux)
            uy = (uz[1] * ux[2] - uz[2] * ux[1], uz[2] * ux[0] - uz[0] * ux[2], uz[0] * ux[1] - uz[1] * ux[0])
            for j, (off, th) in enumerate(((-0.36, 0.3), (0.0, 0.42), (0.36, 0.3))):          # three folds
                c = tuple(top[i] + ux[i] * off + uz[i] * length / 2 for i in range(3))
                B.obox(c, ux, uy, uz, (0.4, th, length), curtain)
        # the view: a box behind the wall (x +-5, z 2.4..9.8), every face glowing so it reads in any light
        vw, vz0, vz1 = 5.0, 2.4, 9.8
        ch, cz = 5.6, 6.2                                                        # the card: 9 x 5.6 at z 3.4..9.0
        if night:
            sky_top, ground = _em("#0a1236", 1.0), _em("#b6c6ea", 0.8)
            side = _em("#132458", 1.0)
            bands = [(c, 1.0) for c in NK.SKY]
        else:                                                                    # other looks: early evening
            sky_top, ground = _em("#33488f", 1.2), _em("#dfe6f4", 1.0)
            side = _em("#5a6fb4", 1.2)
            bands = [("#33488f", 1.2), ("#5a6fb4", 1.2), ("#9a9fd4", 1.3), ("#f0b9a8", 1.4)]
        gz = cz - ch / 2 + 0.14 * ch                                             # the card's ground line
        yb = VIEW_Y - 0.05
        B.box((wx, yb, (cz + ch / 2 + vz1) / 2), (2 * vw, 0.04, vz1 - cz - ch / 2), sky_top)
        B.box((wx, yb, (vz0 + gz) / 2), (2 * vw, 0.04, gz - vz0), ground)
        for k, (c, e) in enumerate(bands):                                       # the sky, edge to edge
            z1 = cz + ch / 2 - k * (ch / len(bands))
            z0 = max(z1 - ch / len(bands), gz)
            B.box((wx, yb, (z0 + z1) / 2), (2 * vw, 0.04, z1 - z0 + 0.02), _em(c, e))
        for sx in (-1, 1):                                                       # the box: sides, top, bottom
            B.box((wx + sx * (vw + 0.05), (VIEW_Y + Y0 - 0.5) / 2, (vz0 + vz1) / 2),
                  (0.1, Y0 - 0.5 - VIEW_Y, vz1 - vz0), side)
        B.box((wx, (VIEW_Y + Y0 - 0.5) / 2, vz1 + 0.05), (2 * vw + 0.2, Y0 - 0.5 - VIEW_Y, 0.1), sky_top)
        B.box((wx, (VIEW_Y + Y0 - 0.5) / 2, vz0 - 0.05), (2 * vw + 0.2, Y0 - 0.5 - VIEW_Y, 0.1), ground)
        if night:
            NK.window_card(B, (wx + 1.0, VIEW_Y, cz), 9.0, ch, (0, 1, 0), seed=seed, stars=12)
        if snowman:                                      # the neighbour's snowman, low on the screen-right side
            sx_, y_ = wx - 1.35, VIEW_Y + 0.09
            snow = _em("#e6ecfb" if night else "#ffffff", 0.95)
            z = gz - 0.1
            for r in (0.62, 0.46, 0.34):
                _disc(B, sx_, y_, z + r, r, snow)
                z += 2 * r * 0.86
            head = z - 0.34 * 0.86 * 2 + 0.34
            coal = _em("#141a2e", 1.0)
            for ex in (-0.12, 0.12):
                _disc(B, sx_ + ex, y_ + 0.01, head + 0.08, 0.05, coal, n=8)
            _disc(B, sx_, y_ + 0.01, head - 0.05, 0.06, _em("#ff8a2a", 1.4), n=8)
            for bz in (0.25, 0.0):
                _disc(B, sx_, y_ + 0.01, head - 0.62 + bz, 0.05, coal, n=8)
            B.box((sx_, y_ + 0.01, head + 0.36), (0.62, 0.02, 0.1), coal)        # hat
            B.box((sx_, y_ + 0.01, head + 0.6), (0.4, 0.02, 0.4), coal)

    def back(B):
        hw, hh = WIN_W / 2, WIN_H / 2
        wall(B, "x", Y0 - 0.25, X0, X1, +1,
             holes=[(x - hw, x + hw, WIN_Z - hh, WIN_Z + hh) for x in (EXIT_X, MID_X)])
        window(B, EXIT_X, window_open, seed=11)
        window(B, MID_X, False, seed=5, snowman=True)
        # the family photo (where the third window was) and a wreath
        px, pz = 9.3, 6.3
        B.box((px, Y0 + 0.08, pz), (3.8, 0.16, 3.0), walnut2)
        B.box((px, Y0 + 0.15, pz), (3.3, 0.1, 2.5), mat("dx_photo_mat", "#f6efe0", 0.8))
        B.box((px, Y0 + 0.2, pz), (2.7, 0.06, 1.9), mat("dx_photo", "#c9a57a", 0.8))
        for dx, hgt, c in ((-0.75, 1.3, "#7a4a3a"), (-0.05, 1.45, "#3b5a7a"), (0.6, 1.0, "#b0463c")):   # 3 figures
            B.box((px + dx, Y0 + 0.24, pz - 0.95 + hgt / 2 - 0.2), (0.5, 0.04, hgt - 0.4), mat("dx_fig" + c[1:], c, 0.8))
            B.box((px + dx, Y0 + 0.24, pz - 0.95 + hgt - 0.1), (0.36, 0.04, 0.36), mat("dx_skin", "#f1c9a0", 0.8))
        wx, wz, R = 12.7, 6.4, 0.95
        for i in range(16):                                                      # wreath: a ring of pine lumps
            a = 2 * math.pi * i / 16
            ca, sa = math.cos(a), math.sin(a)
            B.obox((wx + R * ca, Y0 + 0.22, wz + R * sa), (-sa, 0, ca), (0, 1, 0), (ca, 0, sa),
                   (0.55, 0.34, 0.5), pine2 if i % 2 else pine)
        for i in range(6):                                                       # gold berries
            a = 2 * math.pi * i / 6 + 0.5
            B.box((wx + R * math.cos(a), Y0 + 0.42, wz + R * math.sin(a)), (0.16, 0.1, 0.16), gold)
        for sx in (-1, 1):                                                       # a red bow at the bottom
            B.box((wx + sx * 0.28, Y0 + 0.44, wz - R), (0.5, 0.12, 0.34), red)
            B.box((wx + sx * 0.2, Y0 + 0.44, wz - R - 0.42), (0.16, 0.1, 0.5), red)
        B.box((wx, Y0 + 0.48, wz - R), (0.2, 0.12, 0.2), red)
        hooks = [(X0 + 0.8 + k * (X1 - X0 - 1.6) / 6, 10.25) for k in range(7)]
        lights_run(B, hooks, y=Y0 + 0.2)

    def right_wall(B):                                   # screen-right: the doorway + the kitchen behind it
        d0, d1 = DOOR_Y
        wall(B, "y", X0 - 0.25, Y0, Y1, +1, holes=[(d0, d1, 0.0, DOOR_H)])
        for y in (d0, d1):                                                       # casing (lines the opening too)
            s = -1 if y == d0 else 1
            B.box((X0 - 0.15, y + s * 0.13, (DOOR_H + 0.3) / 2), (0.8, 0.34, DOOR_H + 0.3), trim)
        B.box((X0 - 0.15, (d0 + d1) / 2, DOOR_H + 0.13), (0.8, d1 - d0 + 0.6, 0.34), trim)
        B.box((X0 - 0.25, (d0 + d1) / 2, 0.03), (0.6, d1 - d0, 0.06), walnut2)   # threshold
        ky0, ky1 = KIT_Y
        kw = mat("dx_kit_wall", "#d9ecec", 0.75)
        tiles = K.checker_mat("dx_kit_tile", "#f3ede2", "#e4dcc9", 2.2, rough=0.25)
        xa, xb = KIT_X, X0 - 0.5
        B.box(((xa + xb) / 2, (ky0 + ky1) / 2, 0.02), (xb - xa, ky1 - ky0, 0.04), tiles)
        B.box((xa - 0.25, (ky0 + ky1) / 2, H / 2), (0.5, ky1 - ky0 + 1.0, H), kw)               # far wall
        for y in (ky0 - 0.25, ky1 + 0.25):                                       # end walls
            B.box(((xa + xb) / 2, y, H / 2), (xb - xa, 0.5, H), kw)
        cab, top = mat("dx_kit_cab", "#5b7a8c", 0.55), mat("dx_kit_counter", "#2f2a28", 0.3)
        door, steel = mat("dx_kit_door", "#4a6476", 0.5), mat("dx_kit_steel", "#c7ccd1", 0.25, spec=0.6)
        cy, cl = (ky0 + ky1) / 2, ky1 - ky0
        B.box((xa + 0.9, cy, 1.5), (1.8, cl, 3.0), cab)                          # base cabinets on the far wall
        B.box((xa + 0.95, cy, 3.15), (2.0, cl, 0.3), top)
        B.box((xa + 0.06, cy, 4.3), (0.12, cl, 2.0), mat("dx_kit_splash", "#eef3f0", 0.35))
        for y in (-11.0, -8.6, -4.4, -2.0):                                      # cabinet doors + upper cabinets
            B.box((xa + 1.83, y, 1.5), (0.06, 2.0, 2.4), door)
        for y in (-10.6, -2.6):
            B.box((xa + 0.5, y, 7.4), (1.0, 3.6, 2.8), cab)
            B.box((xa + 1.03, y, 7.4), (0.06, 3.2, 2.4), door)
        sy = (d0 + d1) / 2                                                       # the stove, straight through the door
        B.box((xa + 0.95, sy, 1.55), (1.96, 2.6, 3.1), steel)
        B.box((xa + 1.95, sy, 1.5), (0.06, 2.1, 1.5), emit_mat("dx_oven_glow", "#ff9a3c", 2.2))
        B.box((xa + 1.97, sy, 2.6), (0.08, 2.2, 0.12), mat("dx_kit_handle", "#3a3f46", 0.3))
        B.box((xa + 0.95, sy, 3.33), (1.9, 2.5, 0.08), mat("dx_cooktop", "#1f2937", 0.3))
        B.box((xa + 0.5, sy, 7.0), (1.0, 3.0, 0.5), steel)                       # hood
        B.cone((xa + 0.95, sy + 0.55, 3.37), 0.48, 0.48, 0.55, mat("dx_kit_pan", "#b0463c", 0.4), sides=14)
        B.cone((xa + 0.95, sy - 0.6, 3.37), 0.4, 0.4, 0.3, steel, sides=14)
        KC = Batch("dx_kitchen_ceiling")                                         # hides with the room ceiling
        KC.box(((xa + xb) / 2, cy, H - 0.1), (xb - xa, cl, 0.2), mat("dx_kit_ceil", "#fbf6ee", 0.8))
        cutaway(KC.build(shadows=False), (0, 0, H), (0, 0, -1))
        lights_run(B, [(Y0 + 0.8, 10.25), (DOOR_Y[0] - 1.0, 10.25), (DOOR_Y[1] + 1.0, 10.25), (2.6, 10.25),
                       (Y1 - 0.8, 10.25)], x=X0 + 0.2, k0=3)

    def left_wall(B):                                    # screen-left: a picture, string lights
        wall(B, "y", X1 + 0.25, Y0, Y1, -1)
        B.box((X1 - 0.08, -1.0, 6.4), (0.16, 4.2, 3.0), walnut2)
        B.box((X1 - 0.16, -1.0, 6.4), (0.1, 3.6, 2.4), mat("dx_pic_snow", "#dfe8f2", 0.8))
        B.box((X1 - 0.2, -1.0, 5.75), (0.06, 3.6, 1.1), mat("dx_pic_hill", "#f7f9fc", 0.8))
        B.box((X1 - 0.22, -0.2, 6.5), (0.06, 0.9, 0.9), mat("dx_pic_barn", "#a3352e", 0.8))
        lights_run(B, [(Y0 + 0.8, 10.25), (-7.0, 10.25), (-1.0, 10.25), (5.0, 10.25), (Y1 - 0.8, 10.25)],
                   x=X1 - 0.2, k0=1)

    def front_wall(B):                                   # behind the camera: two pictures (reverse angles)
        wall(B, "x", Y1 + 0.25, X0, X1, -1)
        for x, c in ((-7.0, "#33507a"), (7.0, "#8a3a34")):
            B.box((x, Y1 - 0.08, 6.4), (4.0, 0.16, 3.0), walnut2)
            B.box((x, Y1 - 0.16, 6.4), (3.4, 0.1, 2.4), mat("dx_fpic" + c[1:], c, 0.8))
            B.box((x, Y1 - 0.2, 5.8), (3.4, 0.06, 1.2), mat("dx_fpic_low", "#e9e2d0", 0.8))
        lights_run(B, [(X0 + 0.8 + k * (X1 - X0 - 1.6) / 6, 10.25) for k in range(7)], y=Y1 - 0.2, k0=2)

    for name, fn, p, n in (("dx_back", back, (0, Y0, 0), (0, 1, 0)), ("dx_front", front_wall, (0, Y1, 0), (0, -1, 0)),
                           ("dx_doorwall", right_wall, (X0, 0, 0), (1, 0, 0)),
                           ("dx_leftwall", left_wall, (X1, 0, 0), (-1, 0, 0))):
        B = Batch(name)
        fn(B)
        cutaway(B.build(), p, n)

    # ---------------------------------------------------------------- rug, table, chairs
    R = Batch("dx_rug")
    R.box((0.0, -7.0, 0.03), (25.0, 10.0, 0.06), mat("dx_rug_edge", "#e3d5b4", 0.95))
    R.box((0.0, -7.0, 0.05), (24.0, 9.0, 0.06), mat("dx_rug", "#2f3d5e", 0.95))
    R.build(shadows=False)

    T = Batch("table")
    T.box((0, -6.0, 2.8), (20.0, 5.0, 0.4), walnut)
    for x in (-9.3, 9.3):
        for y in (-8.0, -4.0):
            T.box((x, y, 1.3), (0.5, 0.5, 2.6), walnut)
    cloth = mat("dx_cloth", "#f4ecd8", 0.85)
    T.box((0, -6.0, 3.02), (20.4, 5.4, 0.06), cloth)                             # top z 3.05
    for y in (-8.7, -3.3):                                                       # the cloth's drop (0.55)
        T.box((0, y, 2.76), (20.4, 0.06, 0.55), cloth)
    for x in (-10.2, 10.2):
        T.box((x, -6.0, 2.76), (0.06, 5.4, 0.55), cloth)
    T.box((0, -6.0, 3.055), (20.5, 1.4, 0.03), red)                              # runner, top z 3.07
    for x in (-10.26, 10.26):
        T.box((x, -6.0, 2.72), (0.05, 1.4, 0.7), red)
        T.box((x, -6.0, 2.4), (0.06, 1.4, 0.1), gold)
    # her place: the gold charger (top z 3.11) + the name card
    T.cone((-8.6, -6.0, 3.07), 0.95, 0.95, 0.04, gold, sides=28)
    card = mat("dx_card", "#fffdf5", 0.8)
    cx_, cy_, tilt = -8.6, -7.0, math.radians(18)
    for s in (-1, 1):                                                            # tent card 2.4 x 0.8
        up = (0.0, -s * math.sin(tilt), math.cos(tilt))
        nrm = (0.0, s * math.cos(tilt), math.sin(tilt))
        c = (cx_, cy_ + s * 0.13, 3.05 + 0.4 * math.cos(tilt))
        T.obox(c, (1, 0, 0), nrm, up, (2.4, 0.03, 0.82), card)
        if s > 0:                                                                # a gold line under the name
            g = tuple(c[i] + nrm[i] * 0.022 - up[i] * 0.27 for i in range(3))
            T.obox(g, (1, 0, 0), nrm, up, (1.9, 0.012, 0.04), gold)
    # candles (short: under a seated face) on the back half, clear of the lane
    wax, flame, brass = mat("dx_wax", "#fff3e0", 0.5), emit_mat("dx_flame", "#ffb347", 7.0), gold
    for x in (9.5, 3.8):
        T.cone((x, -7.2, 3.05), 0.3, 0.2, 0.14, brass, sides=12)
        T.box((x, -7.2, 3.19 + 0.3), (0.2, 0.2, 0.6), wax)
        T.box((x, -7.2, 3.79 + 0.11), (0.12, 0.12, 0.22), flame)
    # the three places: a cup each; Leo's (no plate: it is on his lap) has a placemat and a fork
    glass, silver = mat("dx_cup", "#cfe6ef", 0.15), mat("dx_silver", "#c7ccd1", 0.25, spec=0.6)
    for x in (6.5, 0.5, -6.0):
        T.cone((x + 1.25, -7.25, 3.05), 0.17, 0.2, 0.5, glass, sides=10)
    T.box((6.5, -7.8, 3.06), (2.1, 1.3, 0.02), mat("dx_placemat", "#d2bf98", 0.9))
    T.box((7.25, -7.8, 3.085), (0.09, 0.8, 0.03), silver)
    T.box((7.25, -7.48, 3.085), (0.2, 0.24, 0.03), silver)
    # the front strip (y -4.5): low dishes only
    white = mat("dx_china", "#fbfbf8", 0.3)
    T.cone((3.0, -4.5, 3.05), 1.0, 1.05, 0.08, white, sides=20)                  # roast on a platter (top ~3.9)
    roast, crust = mat("dx_roast", "#7a3e1d", 0.5), mat("dx_roast_crust", "#5a2d12", 0.5)
    T.box((3.0, -4.5, 3.45), (1.2, 0.75, 0.65), roast)
    T.box((3.0, -4.5, 3.8), (1.0, 0.6, 0.08), crust)
    for dx, dy, c in ((-0.8, 0.25, "#e8742a"), (-0.75, -0.3, "#f3e6c4"), (0.8, 0.3, "#f3e6c4"), (0.78, -0.25, "#e8742a")):
        T.cone((3.0 + dx, -4.5 + dy, 3.13), 0.17, 0.15, 0.16, mat("dx_side" + c[1:], c, 0.6), sides=8)
    T.cone((-1.0, -4.5, 3.05), 0.3, 0.3, 0.06, white, sides=12)                  # gravy boat (top ~3.6)
    T.box((-1.0, -4.5, 3.33), (0.95, 0.5, 0.45), white)
    T.box((-1.0, -4.5, 3.555), (0.8, 0.36, 0.02), mat("dx_gravy", "#5a2d12", 0.3))
    T.box((-1.58, -4.5, 3.48), (0.26, 0.24, 0.1), white)                          # spout
    T.box((-0.42, -4.5, 3.36), (0.22, 0.1, 0.3), white)                           # handle
    wicker = mat("dx_wicker", "#b98a4e", 0.8)                                     # bread basket (top ~3.75)
    T.cone((9.0, -4.5, 3.05), 0.6, 0.85, 0.45, wicker, sides=12)
    roll = mat("dx_roll", "#d9a45a", 0.7)
    for dx, dy in ((-0.32, 0.12), (0.3, 0.2), (0.02, -0.3), (0.0, 0.05)):
        T.cone((9.0 + dx, -4.5 + dy, 3.42 if (dx, dy) != (0.0, 0.05) else 3.55), 0.3, 0.2, 0.22, roll, sides=8)
    T.build()

    t = K.center_caps(K.text("AUNT LADLE", (0, 0, 0), 0.3, "#7a1f24", extrude=0.012,
                             rot=(math.radians(90) - tilt, 0, math.radians(180))))
    t.location = (cx_, cy_ + 0.13 + 0.02 * math.cos(tilt), t.location.z + 3.05 + 0.44 * math.cos(tilt))

    Cc = Batch("chairs")
    for x in (6.5, 0.5, -6.0):
        Cc.box((x, -10.0, 1.4), (2.0, 1.8, 0.3), walnut)                         # seat top 1.55
        Cc.box((x, -10.85, 2.9), (2.0, 0.3, 3.0), walnut)
        for dx in (-0.85, 0.85):
            for dy in (-0.75, 0.75):
                Cc.box((x + dx, -10.0 + dy, 0.63), (0.26, 0.26, 1.26), walnut2)
    Cc.build()

    # ---------------------------------------------------------------- sideboard, the tower of forty, the pot
    Sb = Batch("sideboard")
    Sb.box((-15.9, -12.1, 1.55), (3.4, 1.8, 3.1), walnut)                        # front y -11.2, back on the wall
    Sb.box((-15.9, -12.05, 3.15), (3.6, 1.9, 0.1), walnut2)                      # top z 3.2
    for dx in (-0.85, 0.85):
        Sb.box((-15.9 + dx, -11.17, 1.6), (1.45, 0.06, 2.3), walnut2)            # doors
        Sb.box((-15.9 + dx * 0.16, -11.12, 1.8), (0.1, 0.08, 0.4), gold)         # handles
    Sb.build()
    Tw = Batch("plate_tower")
    plate = mat("dx_plate", "#fbfbf8", 0.3)
    rim = mat("dx_plate_edge", "#dfe3ea", 0.4)
    for i in range(40):                                                          # 40 x 0.15 = 6.0 tall (top 9.2)
        u = i / 39.0
        ox = 0.36 * u * u + 0.05 * math.sin(i * 1.9)                             # leans toward the room (+x)
        oy = 0.04 * math.sin(i * 2.7 + 1.0)
        Tw.cone((-16.8 + ox, -11.9 + oy, 3.2 + i * 0.15), 0.42, 0.62, 0.11, plate, sides=18, rot=i * 0.4)
        Tw.cone((-16.8 + ox, -11.9 + oy, 3.2 + i * 0.15 + 0.11), 0.62, 0.6, 0.035, rim, sides=18, rot=i * 0.4)
    Tw.build()
    Pt = Batch("sideboard_pot")
    enamel, lidm = mat("dx_pot", "#8f1f26", 0.35), mat("dx_pot_lid", "#7a1a20", 0.35)
    Pt.cone((-15.1, -11.9, 3.2), 0.68, 0.78, 0.95, enamel, sides=18)
    Pt.cone((-15.1, -11.9, 4.15), 0.82, 0.3, 0.2, lidm, sides=18)
    Pt.box((-15.1, -11.9, 4.42), (0.26, 0.26, 0.16), mat("dx_pot_knob", "#1f1b1a", 0.4))
    for sx in (-1, 1):
        Pt.box((-15.1 + sx * 0.86, -11.9, 3.95), (0.22, 0.5, 0.12), mat("dx_pot_knob", "#1f1b1a", 0.4))
    Pt.build()

    # ---------------------------------------------------------------- the small tree + gifts (screen-left corner)
    tx, ty = 15.5, -10.0
    Tr = Batch("xmas_tree")
    Tr.cone((tx, ty, 0.0), 0.75, 0.6, 0.7, mat("dx_tree_pot", "#8f1f26", 0.5), sides=12)
    Tr.cone((tx, ty, 0.7), 0.3, 0.3, 1.0, mat("dx_trunk", "#4a2f1c", 0.9), sides=8)
    tiers = ((2.25, 1.5, 2.6), (1.85, 3.4, 2.3), (1.4, 5.0, 2.1), (0.95, 6.5, 1.9))   # radius, base z, height
    k = 0
    for r, z, hgt in tiers:
        Tr.cone((tx, ty, z), r, r * 0.22, hgt, pine if k % 2 == 0 else pine2, sides=12, rot=k * 0.3)
        nb = 9 if r > 1.5 else 6
        for i in range(nb):                                                      # bulbs round each tier
            a = 2 * math.pi * i / nb + k * 0.7
            for u in (0.18, 0.6):
                rr = r * (1 - 0.78 * u) + 0.06
                Tr.box((tx + rr * math.cos(a + u), ty + rr * math.sin(a + u), z + hgt * u),
                       (0.22, 0.22, 0.22), bulbs[_bulb(i + k + int(u * 10))])
        k += 1
    Tr.box((tx, ty, 8.6), (0.7, 0.2, 0.7), emit_mat("dx_star", "#ffd23f", 4.0), yaw=45)
    Tr.box((tx, ty, 8.6), (0.5, 0.22, 0.5), emit_mat("dx_star", "#ffd23f", 4.0))
    for (gx, gy, sz, c, rb) in ((13.3, -8.6, 1.2, "#a3202a", "#f4ecd8"), (14.5, -7.7, 0.9, "#f4ecd8", "#a3202a"),
                                (12.9, -10.4, 1.0, "#d4a017", "#7b262b"), (16.4, -7.6, 1.1, "#2f3d5e", "#d4a017")):
        Tr.box((gx, gy, sz / 2), (sz, sz, sz), mat("dx_gift" + c[1:], c, 0.6), yaw=gx * 37 % 30)
        Tr.box((gx, gy, sz / 2 + 0.01), (sz * 0.22, sz + 0.04, sz + 0.04), mat("dx_ribbon" + rb[1:], rb, 0.5),
               yaw=gx * 37 % 30)
    S.occluder(Tr.build())

    # ---------------------------------------------------------------- ceiling + lights
    C = Batch("dx_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("dx_ceil", "#fbf6ee", 0.8))
    C.cone((0, -6.0, H - 0.3), 1.6, 0.6, 0.3, emit_mat("dx_chandelier", "#ffe0a8", 1.6 if night else 4.0), sides=12)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))        # the fixture is flush: never in front of a face

    S.point((0, -6.0, 7.0), "#ffcf8a", 600.0, 1.0)
    K.area_light((0, -2.0, H - 0.4), (8.0, 8.0), 1200.0, "#ffe8cc", shadow=True, square=True)
    for x in (9.5, 3.8):                                                         # candle glow
        NK.keep(S.point((x, -7.2, 4.3), "#ffb060", 90.0, 0.3))
    NK.keep(S.point((tx - 0.8, ty + 1.6, 4.6), "#ffd27a", 220.0, 1.0))           # tree lights
    NK.keep(K.area_light(((KIT_X + X0) / 2, (DOOR_Y[0] + DOOR_Y[1]) / 2, H - 0.6), (4.5, 7.0), 700.0, "#ffd9a8",
                         shadow=False))                                          # the kitchen stays lit
    if night:
        NK.keep(K.area_light((-1.0, -6.5, H - 0.5), (16.0, 6.0), 520.0, "#ffd6a0", shadow=False))   # tungsten key
        NK.keep(K.area_light((0, Y0 + 0.9, 9.4), (30.0, 1.2), 160.0, "#ffd9a0", shadow=False,
                             rot=(math.radians(90), 0, 0)))                      # the string lights' wash
        for wx in (EXIT_X, MID_X):
            NK.moonlight((wx, Y0 + 0.8, WIN_Z), (WIN_W, WIN_H), 170.0, (math.radians(90), 0, 0))
        NK.front_fill((0.0, Y1 - 1.0, 6.5), (X1 - X0 - 4.0, 6.0), 420.0, "#b9b6ee")
    else:
        K.area_light((0, Y0 + 1.0, 6.0), (30.0, 5.0), 400.0, "#ffd9a0", shadow=False, rot=(math.radians(90), 0, 0))


_EM = {}


def _em(color, strength):
    key = (color, strength)
    if key not in _EM or _EM[key].name not in S.bpy.data.materials:
        _EM[key] = emit_mat("dx_view_%s" % color.strip("#"), color, strength)
    return _EM[key]


def _bulb(k):
    """Bulb colour index: mostly warm white, a few red and gold."""
    return 1 if k % 5 == 2 else (2 if k % 7 == 4 else 0)


def _disc(B, x, y, z, r, material, n=20):
    """A flat disc on a back-wall view, facing +y."""
    vs = [(x, y, z)] + [(x + r * math.cos(2 * math.pi * k / n), y, z + r * math.sin(2 * math.pi * k / n))
                        for k in range(n)]
    B.mesh(vs, [(0, 1 + (k + 1) % n, 1 + k) for k in range(n)], material)
