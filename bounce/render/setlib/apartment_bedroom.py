"""apartment_bedroom: a bedroom at 2 a.m., on the 9th floor (saved set; metadata in apartment_bedroom.json). Night by default.

The normal bedroom (bed on the left, desk with a glowing computer on the right) with the lamps off, and the back
wall (y = -10) rebuilt with a real WINDOW HOLE at x 3..9, z 3.2..8: through it you see the city far below (lit
windows, street lights) under a night sky with a moon. Outside the window there is a ledge (z 3.0, y -10.9) where a
prop (the cat) can sit and be seen through the glass-less frame. Cool moonlight comes in through the window.
From kietsmall161203-arch's fork (2026-12-25).
"""
import math

import bpy

import proplib
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane

X, Y, H = 12.0, 10.0, 10.0
WIN = (3.0, 9.0, 3.2, 8.0)          # window hole: x0, x1, z0, z1 on the back wall
LEDGE = (6.0, -Y - 0.9, 3.0)         # outside ledge top centre (the cat sits here)


def _remove(prefixes):
    gone = set()
    for ob in list(bpy.data.objects):
        if any(ob.name.startswith(p) for p in prefixes):
            gone.add(ob.name)
            bpy.data.objects.remove(ob, do_unlink=True)
    for c in S.CUTAWAYS:
        c["objs"] = [o for o in c["objs"] if _alive(o)]


def _alive(o):
    try:
        o.name
        return True
    except ReferenceError:
        return False


def _lamp_off():
    for ob in list(bpy.data.objects):            # the ceiling lamp and the daylight window light (area lights)
        if ob.type == "LIGHT" and ob.data.type == "AREA":
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in list(bpy.data.objects):            # the glowing ceiling lamp disc goes
        if ob.type == "MESH" and ob.data.materials and ob.data.materials[0].name.startswith("ceil_lamp"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for c in S.CUTAWAYS:
        c["objs"] = [o for o in c["objs"] if _alive(o)]
    for ob in list(bpy.data.objects):            # the desk lamp's warm point light
        if ob.type == "LIGHT" and ob.name.startswith("glow"):
            x, y, z = ob.location
            if abs(x - (X - 1.8)) < 0.5 and abs(y - 4.3) < 0.5:
                bpy.data.objects.remove(ob, do_unlink=True)


def _point(loc, color, energy, radius=1.0, shadow=True):
    ob = S.point(loc, color, energy, radius)
    ob.data.use_shadow = shadow
    return ob


def build(rng, lk):
    K.bedroom(rng, lk)
    _remove(("room_back", "window", "mirror", "mirror_frame", "mirror_probe"))
    _lamp_off()

    # back wall with a window hole (the camera never goes behind it, so no cutaway)
    wallm = mat("pt_wall", "#bfe6dc", 0.8)
    trim = mat("pt_trim", "#ffffff", 0.5)
    x0, x1, z0, z1 = WIN
    W = Batch("pt_back")
    yb, th = -Y - 0.25, 0.5
    W.box(((-X + x0) / 2, yb, H / 2), (x0 + X, th, H), wallm)
    W.box(((x1 + X) / 2, yb, H / 2), (X - x1, th, H), wallm)
    W.box(((x0 + x1) / 2, yb, z0 / 2), (x1 - x0, th, z0), wallm)
    W.box(((x0 + x1) / 2, yb, (z1 + H) / 2), (x1 - x0, th, H - z1), wallm)
    W.box((0, -Y + 0.02, 0.25), (2 * X, 0.04, 0.5), trim)
    wood = mat("pt_frame", "#e8e1d6", 0.5)
    W.box(((x0 + x1) / 2, -Y + 0.05, z0 - 0.15), (x1 - x0 + 0.8, 0.9, 0.3), wood)    # inside sill
    W.box(((x0 + x1) / 2, -Y + 0.02, z1 + 0.12), (x1 - x0 + 0.5, 0.6, 0.25), wood)
    W.box((x0 - 0.12, -Y + 0.02, (z0 + z1) / 2), (0.25, 0.6, z1 - z0 + 0.5), wood)
    W.box((x1 + 0.12, -Y + 0.02, (z0 + z1) / 2), (0.25, 0.6, z1 - z0 + 0.5), wood)
    W.box(((x0 + x1) / 2, -Y - 0.25, z0 + (z1 - z0) * 0.66), (x1 - x0, 0.12, 0.12), wood)   # transom bar
    lx, ly, lz = LEDGE
    W.box((lx, ly, lz - 0.2), (x1 - x0 + 1.4, 1.4, 0.4), mat("pt_ledge", "#8d939c", 0.8))       # outside ledge
    # curtains, pulled to the sides
    cur = mat("pt_curtain", "#5b6ee1", 0.85)
    W.box((x0 - 0.9, -Y + 0.45, 5.4), (1.1, 0.4, 6.4), cur)
    W.box((x1 + 0.9, -Y + 0.45, 5.4), (1.1, 0.4, 6.4), cur)
    W.box(((x0 + x1) / 2, -Y + 0.5, 8.75), (x1 - x0 + 3.2, 0.2, 0.2), mat("pt_rod", "#c0c0c0", 0.3))
    # a clock and a poster on the back wall
    W.box((-6.0, -Y + 0.08, 6.6), (1.6, 0.1, 1.6), mat("pt_clock", "#222631", 0.4))
    pcols = [mat("pt_poster%d" % i, c, 0.6) for i, c in enumerate(("#ff6f59", "#ffd23f", "#06d6a0"))]
    W.box((-1.4, -Y + 0.06, 5.6), (2.6, 0.08, 3.4), pcols[0])
    W.box((-1.4, -Y + 0.1, 5.8), (1.4, 0.05, 1.4), pcols[1])
    W.build()
    K.text("02:00", (-6.0, -Y + 0.16, 6.6), 0.55, "#ff4d4d", rot=(math.radians(90), 0, 0), emit=6.0)

    # the city far below (9th floor): building blocks with lit windows, street lights, a dark ground
    plane("pt_city_ground", -400, -400, 400, -12, -40.0, mat("pt_ground", "#0c1018", 0.9))
    C = Batch("pt_city")
    bmat = [mat("pt_bld%d" % i, c, 0.85) for i, c in enumerate(("#1b2130", "#222a3b", "#171c28", "#262c3a"))]
    lit = [emit_mat("pt_win%d" % i, c, e) for i, (c, e) in enumerate((("#ffd38a", 2.2), ("#ffe9b8", 1.6), ("#9fd3ff", 1.4)))]
    r = rng
    for row, yy in enumerate((-40, -62, -88, -118, -150)):
        x = -90 + r.uniform(0, 8)
        while x < 110:
            w, d = r.uniform(8, 16), r.uniform(8, 14)
            top = r.uniform(-30, -6) if row < 2 else r.uniform(-24, 12)
            C.box((x, yy, (top - 40) / 2), (w, d, top + 40), r.choice(bmat))
            # lit windows on the front face
            for fz in range(int(-38), int(top) - 1, 3):
                for fx in range(int(-w / 2) + 1, int(w / 2), 2):
                    if r.random() < 0.32:
                        C.box((x + fx, yy + d / 2 + 0.05, fz + 0.8), (0.9, 0.1, 1.1), r.choice(lit))
            x += w + r.uniform(2, 6)
    for k in range(18):                                   # street lights in a line far below
        C.box((-80 + k * 10, -30, -39.5), (0.5, 0.5, 0.5), emit_mat("pt_street", "#ffb347", 8.0))
    C.build(shadows=False)
    moon = proplib.build("full_moon")
    moon.location, moon.scale = (-40.0, -260.0, 30.0), (16.0, 16.0, 16.0)

    # light: moonlight through the window (cool), the computer screen glow, a dim fill so faces read
    _point(((x0 + x1) / 2, -Y - 4.0, 7.5), "#9fb6ff", 420.0, 2.0)
    _point((X - 2.6, 1.0, 4.2), "#5ec8ff", 60.0, 0.6, shadow=False)
    _point((0.0, 6.0, 7.0), "#8090ff", 120.0, 3.0, shadow=False)
