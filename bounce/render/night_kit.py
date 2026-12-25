"""Night kit (Don't Stay Up, 2026-12-17): night window cards and lamp helpers for the home interiors.

The night looks (sets.LOOKS room_night / kitchen_night / cozy_night) carry `windows: "night"` and `lamps: 0.3`;
a set asks this kit what to draw:

    import night_kit as NK
    if NK.windows(lk):                                   # the look wants night windows
        NK.window_card(B, (7.0, -9.67, 5.6), 5.0, 4.4, (0, 1, 0), seed=3)        # instead of the day sky box
    NK.keep(S.point(...))                                # this light is not dimmed by the look's `lamps`

window_card draws a flat night view on a wall plane, a few hundredths of a stud thick: a dark-blue gradient sky,
stars, an optional moon, a row of houses with snow-white roofs and a few warm windows, snow on the ground.
clock=True (Leo's window) makes the nearest house's gable carry a big wall clock glowing red at 12:00.
Everything is emission (no lights), so the card reads the same in any room light and casts no colour.
"""
import math
import random

import sets as S
from sets import emit_mat


def windows(lk):
    """True when the look wants night window cards (only the night home looks set it)."""
    return (lk or {}).get("windows") == "night"


def lamps(lk):
    return float((lk or {}).get("lamps", 1.0))


def keep(ob):
    """Tag a light so sets.build does not scale it by the look's `lamps` (fire, tree, desk lamp, moonlight)."""
    if ob is not None:
        ob["night_keep"] = True
    return ob


def moonlight(loc, size, energy, rot, color="#8fa8ff"):
    """A soft cool area light through a window (night_keep)."""
    import sets_school as K
    return keep(K.area_light(loc, size, energy, color, shadow=False, rot=rot))


def front_fill(loc, size, energy=550.0, color="#aab6ff"):
    """Soft cool fill from the camera side (+y), facing -y (night_keep): at night the window light comes from
    behind the actors, so without it faces turned to the camera only get the ambient (dark skin went flat)."""
    import sets_school as K
    return keep(K.area_light(loc, size, energy, color, shadow=False, rot=(math.radians(-90), 0, 0)))


_MATS = {}


def _em(color, strength, alpha=1.0):
    key = (color, strength, alpha)
    if key not in _MATS or _MATS[key].name not in S.bpy.data.materials:
        _MATS[key] = emit_mat("nwin_%s" % color.strip("#"), color, strength, alpha)
    return _MATS[key]


SKY = ("#0a1236", "#0f1d52", "#18306e", "#25448a")       # top -> horizon
STAR, MOON = "#e4eaff", "#f3efd6"
ROOF, ROOF_SHADE, WALL, WALL2 = "#d4def5", "#9fb2dc", "#16204a", "#1d2a58"
GROUND, LIT, DARK_WIN = "#b6c6ea", "#ffcf7a", "#0c1430"


def window_card(B, center, w, h, normal, seed=1, moon=True, houses=True, clock=False, stars=10, tower=False):
    """Night view on a wall: `center` of the glass (its back face), w x h studs, `normal` = the axis-aligned
    direction into the room (e.g. (0, 1, 0) on a back wall). Layers stack 0.006 apart toward the room (total
    < 0.04), so put center just behind the window's mullions / trim. B: a sets.Batch (the wall's group)."""
    nx, ny, nz = normal
    ux, uy, uz = -ny, nx, 0.0                    # screen-right as seen from inside the room (z x n)
    cx, cy, cz = center

    def P(u, v, layer):
        d = 0.004 + layer * 0.006
        return (cx + u * ux + d * nx, cy + u * uy + d * ny, cz + v + d * nz)

    def rect(u0, v0, u1, v1, layer, mtl):
        u0, u1 = max(u0, -w / 2), min(u1, w / 2)
        v0, v1 = max(v0, -h / 2), min(v1, h / 2)
        if u1 <= u0 or v1 <= v0:
            return
        c = P((u0 + u1) / 2, (v0 + v1) / 2, layer)
        du, dv, t = u1 - u0, v1 - v0, 0.004
        size = (abs(ux) * du + abs(nx) * t, abs(uy) * du + abs(ny) * t, dv)
        B.box(c, size, mtl)

    def poly(pts, layer, mtl):                   # a flat polygon (u, v) facing the room, clipped to the card
        pts = [(min(max(u, -w / 2), w / 2), min(max(v, -h / 2), h / 2)) for u, v in pts]
        vs = [P(u, v, layer) for u, v in pts]
        B.mesh(vs, [tuple(range(len(vs)))], mtl)

    def disc(u, v, r, layer, mtl, n=24):
        vs = [P(u, v, layer)] + [P(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n),
                                   layer) for k in range(n)]
        B.mesh(vs, [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)], mtl)

    rng = random.Random(seed)
    hw, hh = w / 2, h / 2
    for k, col in enumerate(SKY):                # sky bands, top -> horizon
        v1 = hh - k * h / len(SKY)
        rect(-hw, v1 - h / len(SKY) - 0.01, hw, v1, 0, _em(col, 1.0))
    s = min(w, h)
    for _ in range(stars):                       # stars in the upper half
        u, v = rng.uniform(-hw + 0.2, hw - 0.2), rng.uniform(0.05 * h, hh - 0.15)
        r = s * rng.uniform(0.012, 0.022)
        rect(u - r, v - r, u + r, v + r, 1, _em(STAR, 2.2))
    if moon:
        disc(-hw + 0.24 * w if clock else hw - 0.22 * w, hh - 0.2 * h, 0.075 * s + 0.08, 1, _em(MOON, 2.4))
    g = -hh + 0.14 * h                           # ground line
    rect(-hw, -hh, hw, g, 2, _em(GROUND, 0.8))
    if tower:                                    # LEAP Year: the town's clock tower far off, its face glowing gold
        tu, tw_, th = -0.2 * w, 0.075 * w, 0.46 * h   # screen-left (the moon is top screen-right)
        rect(tu - tw_ / 2, g - 0.01, tu + tw_ / 2, g + th, 2.5, _em("#2c3350", 1.0))
        poly([(tu - tw_ * 0.62, g + th - 0.01), (tu + tw_ * 0.62, g + th - 0.01), (tu, g + th + 0.12 * h)], 2.5,
             _em("#232a44", 1.0))
        disc(tu, g + th * 0.78, tw_ * 0.36, 3.5, _em("#ffcc4d", 3.2))
    if houses:
        n = 2 if w < 4.0 else 3
        x = -hw - 0.1 * w
        for i in range(n):                       # a row of houses: walls, snowy gable roofs, warm windows
            bw = w * rng.uniform(0.32, 0.42)
            bh = h * rng.uniform(0.16, 0.24)
            u0, u1 = x, x + bw
            if clock and i == n - 1:             # leave the screen-right side for the clock house
                break
            rect(u0, g - 0.01, u1, g + bh, 3, _em(WALL if i % 2 else WALL2, 1.0))
            ov, rh = 0.06 * bw, bh * 0.75
            poly([(u0 - ov, g + bh - 0.02), (u1 + ov, g + bh - 0.02), ((u0 + u1) / 2, g + bh + rh)], 4,
                 _em(ROOF, 0.9))
            poly([(u0 + 0.1 * bw, g + bh - 0.02), (u1 - 0.1 * bw, g + bh - 0.02), ((u0 + u1) / 2, g + bh + rh * 0.6)],
                 5, _em(ROOF_SHADE, 0.9))
            for j in range(2):
                wu = u0 + bw * (0.3 + 0.4 * j)
                ws = 0.11 * bw
                lit = rng.random() < 0.6
                rect(wu - ws / 2, g + bh * 0.3, wu + ws / 2, g + bh * 0.3 + ws * 1.2, 4,
                     _em(LIT if lit else DARK_WIN, 1.6 if lit else 1.0))
            x = u1 + w * rng.uniform(0.02, 0.08)
    if clock:
        _clock_house(rect, poly, disc, w, h, g)


CLOCK_RED, CLOCK_GLOW, CLOCK_HAND, CLOCK_RIM = "#ff4a3a", "#ff2a2a", "#1a0806", "#3a2a24"


def _clock_house(rect, poly, disc, w, h, g):
    """The neighbour's house close by on the screen-right: a tall gable end with a big wall clock at 12:00,
    glowing red (the colour rule: every 12:00 dial is red)."""
    hw, hh = w / 2, h / 2
    u0, u1 = hw - 0.46 * w, hw + 0.08 * w
    top = g + 0.42 * h
    rect(u0, g - 0.01, u1, top, 3, _em(WALL2, 1.0))
    ov = 0.05 * w
    poly([(u0 - ov, top - 0.02), (u1 + ov, top - 0.02), ((u0 + u1) / 2, top + 0.2 * h)], 4, _em(ROOF, 0.9))
    poly([(u0 + 0.06 * w, top - 0.02), (u1 - 0.06 * w, top - 0.02), ((u0 + u1) / 2, top + 0.13 * h)], 5,
         _em(ROOF_SHADE, 0.9))
    cu, cv = (u0 + min(u1, hw)) / 2 - 0.02 * w, g + 0.16 * h        # the clock on the wall: below the centre
    r = 0.14 * min(w, h)                                             # transom of a 2x2-pane window
    disc(cu, cv, r * 1.55, 4, _em(CLOCK_GLOW, 1.6, alpha=0.35))      # glow halo
    disc(cu, cv, r * 1.1, 5, _em(CLOCK_RIM, 1.0))
    disc(cu, cv, r, 6, _em(CLOCK_RED, 3.2))
    for k in range(12):                          # hour ticks
        a = math.radians(90 - 30 * k)
        L = 0.2 * r if k % 3 == 0 else 0.12 * r
        tu, tv = cu + (r - L / 2 - 0.04 * r) * math.cos(a), cv + (r - L / 2 - 0.04 * r) * math.sin(a)
        t = 0.05 * r
        rect(tu - t, tv - t, tu + t, tv + t, 7, _em(CLOCK_HAND, 1.0))
    rect(cu - 0.07 * r, cv - 0.05 * r, cu + 0.07 * r, cv + 0.82 * r, 7, _em(CLOCK_HAND, 1.0))   # minute hand (12)
    rect(cu - 0.11 * r, cv - 0.05 * r, cu + 0.11 * r, cv + 0.55 * r, 7, _em(CLOCK_HAND, 1.0))   # hour hand (12)
    disc(cu, cv, 0.1 * r, 8, _em(CLOCK_HAND, 1.0), n=12)
    for j, wu in enumerate((u0 + 0.14 * w, )):                       # one lit window under the clock
        rect(wu - 0.04 * w, g + 0.04 * h, wu + 0.04 * w, g + 0.12 * h, 4, _em(LIT, 1.5))
