"""Living drawings (the "Drawings Come Alive" story): creatures that look like a kid drew them, and one that doesn't.

Styles, used like every other creature (plan beat "turkeys": [{"id": "d", "style": "doodle_dog", ...}]):
  doodle_dog   five legs of different lengths, one ear, wonky eyes; opens its mouth on "talk". "doodle_dog:pee" lifts
               the fifth leg
  stickman     a stick figure with a paper-ball head and straight arms: "stickman[:0..3]" picks the face and lean,
               "stickman:roll" is curled up, centred on its own middle so "pitch_keys" roll it along
  dragon       Inferno, the perfect one: horns, spikes, big wings, glowing eyes. "dragon:cry" = the same with tears
  potato_cat   a potato with both eyes on one side, whiskers and stubby legs. "potato_cat:scream" = mouth wide open

Moving parts are pivots with an "anim" mode that render/sets.py plays: "always", "talk" (only in the entry's "talk"
windows) or "move" (only while the creature travels).
From samjennings975-oss's fork (2026-12-22).
"""
import math

import bpy

INK, PAPER = "#1b1b22", "#fbfaf4"
STYLES = ("doodle_dog", "stickman", "dragon", "potato_cat")


def pivot(k, loc, parts, mode, axis=0, amp=20.0, rate=2.0, phase=0.0, rest=(0, 0, 0), parent=None):
    """Hang `parts` (placed relative to loc) on an empty that swings by `amp` degrees around `axis`."""
    p = bpy.data.objects.new("doodle_pivot", None)
    bpy.context.scene.collection.objects.link(p)
    p.parent = parent or k.root
    p.location = loc
    p.rotation_euler = [math.radians(a) for a in rest]
    p["anim"], p["axis"], p["amp"], p["rate"], p["phase"] = mode, axis, float(amp), float(rate), float(phase)
    p["rest"] = [math.radians(a) for a in rest]
    for o in parts:
        o.parent = p
    return p


def animate(root_objs, fps, path, talk, t_end):
    """Key every pivot on every frame (called from sets.prop)."""
    pivs = [o for o in root_objs if "anim" in o.keys()]
    if not pivs:
        return

    def speed(t):
        for a, b in zip(path, path[1:]):
            if a[0] <= t <= b[0]:
                return math.hypot(b[1] - a[1], b[2] - a[2]) / max(1e-6, b[0] - a[0])
        return 0.0
    for i in range(int(t_end * fps) + 2):
        t = i / fps
        moving, talking = speed(t) > 0.4, any(a <= t < b for a, b in talk)
        for o in pivs:
            s = math.sin(2 * math.pi * (o["rate"] * t + o["phase"]))
            if o["anim"] == "talk":
                v = abs(s) if talking else 0.0
            elif o["anim"] == "move":
                v = s if moving else 0.0
            else:
                v = s
            r = list(o["rest"])
            r[o["axis"]] += math.radians(o["amp"] * v)
            o.rotation_euler = r
            o.keyframe_insert("rotation_euler", frame=i + 1)


def _eye(k, loc, r, look=(0.0, 0.0)):
    x, y, z = loc
    k.sphere(r * 1.14, (x, y - 0.05, z), INK, scale=(1, 0.5, 1), rough=0.6)
    k.sphere(r, (x, y, z), "#ffffff", scale=(1, 0.55, 1), rough=0.3)
    k.sphere(r * 0.42, (x + look[0] * r, y + r * 0.5, z + look[1] * r), INK, scale=(1, 0.5, 1), rough=0.2)


def _scribble(k, pts, loc, color, r=0.05):
    """A wobbly crayon line through pts (x, z) on a front-facing surface at loc."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        L, a = math.hypot(x1 - x0, z1 - z0), math.degrees(math.atan2(z1 - z0, x1 - x0))
        k.box((L + r, r, r * 1.6), (loc[0] + (x0 + x1) / 2, loc[1], loc[2] + (z0 + z1) / 2), color, rot=(0, -a, 0),
              bevel=0.02)


def doodle_dog(k, pee=False):
    coat, dark = "#c98a4b", "#7a4a24"
    k.box((1.55, 2.9, 1.35), (0, -0.1, 1.95), coat, rot=(4, 5, 0), bevel=0.35)                 # lopsided body
    for y, z in ((0.7, 0.35), (0.0, 0.1), (-0.8, 0.3)):                                        # crayon strokes
        for sx in (-1, 1):
            k.box((0.05, 0.75, 0.1), (sx * 0.8, y, 1.95 + z), dark, rot=(35, 0, 0), bevel=0.02)
    legs = ((-0.55, 0.95, 1.45, 0.42, 0.0), (0.5, 1.05, 1.45, 0.26, 0.5), (-0.6, -1.0, 1.45, 0.24, 0.35),
            (0.6, -0.9, 1.45, 0.46, 0.85), (0.98, 0.15, 1.6, 0.32, 0.2))                      # the fifth: on the side
    for i, (x, y, z, w, ph) in enumerate(legs):
        lift = i == 4 and pee
        rest = (0, -78, 0) if lift else (0, -14 if i == 4 else 0, 0)
        c = "#e0a562" if i == 4 else coat
        pivot(k, (x, y, z), [k.box((w, w, z), (0, 0, -z / 2), c, bevel=0.1),
                             k.box((w + 0.16, w + 0.3, 0.2), (0, 0.1, -z + 0.1), PAPER, bevel=0.07)],
              "move", 0, 42, 3.4, ph, rest)
    k.box((1.75, 1.35, 1.4), (0.08, 1.75, 3.05), coat, rot=(0, -7, 0), bevel=0.35)             # big head
    k.box((0.95, 0.7, 0.55), (0.08, 2.6, 2.78), "#f0d3a4", rot=(0, -7, 0), bevel=0.2)          # snout
    k.sphere(0.23, (0.16, 2.98, 3.02), INK, rough=0.3)
    _eye(k, (-0.38, 2.42, 3.38), 0.4, (0.25, -0.1))                                             # one huge, one tiny
    _eye(k, (0.52, 2.42, 3.28), 0.24, (-0.2, 0.1))
    for x, z, a, w in ((-0.38, 3.82, 3, 0.85), (0.55, 3.55, -4, 0.55)):                          # bored flat lids
        k.box((w, 0.5, 0.2), (x, 2.42, z), coat, rot=(0, a, 0), bevel=0.05)
    k.box((0.4, 0.5, 1.05), (-0.9, 1.65, 3.25), dark, rot=(0, 16, 0), bevel=0.13)              # its only ear
    pivot(k, (0.08, 2.15, 2.55), [k.box((0.85, 0.75, 0.2), (0, 0.4, -0.08), "#e9c48f", bevel=0.08),
                                  k.box((0.55, 0.55, 0.06), (0, 0.38, 0.04), "#e8566f", bevel=0.02)],
          "talk", 0, -30, 2.0)
    pivot(k, (0, -1.45, 2.4), [k.box((0.2, 0.75, 0.2), (0, -0.3, 0.05), coat, rot=(-30, 0, 0), bevel=0.06),
                               k.box((0.2, 0.7, 0.2), (0.1, -0.75, 0.5), coat, rot=(-70, 0, 12), bevel=0.06)],
          "always", 2, 26, 1.6)


FACES = (
    dict(eyes=((-0.24, 0.16, 0.10), (0.26, 0.12, 0.10)), mouth=((-0.3, -0.24), (0.3, -0.2)), lean=0),
    dict(eyes=((-0.28, 0.10, 0.15), (0.2, 0.22, 0.07)), mouth=((-0.3, -0.18), (0, -0.36), (0.32, -0.12)), lean=8),
    dict(eyes=((-0.1, 0.2, 0.09), (0.34, 0.06, 0.13)), mouth=((-0.25, -0.34), (0, -0.16), (0.3, -0.34)), lean=-9),
    dict(eyes=((-0.3, 0.24, 0.07), (0.16, 0.24, 0.16)), mouth=((-0.2, -0.26), (0.1, -0.2), (0.3, -0.32)), lean=5),
)


def stickman(k, kind=0, roll=False):
    f = FACES[kind % 4]
    if roll:                                                          # curled into a wheel round its own middle
        k.torus(1.05, 0.12, (0, 0, 0), INK, rot=(0, 90, 0), rough=0.8)
        k.sphere(0.62, (0, 0.75, 0.75), PAPER, rough=0.8)
        for x in (-0.2, 0.24):
            k.sphere(0.1, (x, 1.25, 1.08), INK)
        for a in (30, 100, 190):
            k.box((0.14, 0.14, 1.5), (0, 0.4 * math.cos(math.radians(a)), 0.4 * math.sin(math.radians(a))), INK,
                  rot=(a, 0, 0), bevel=0.04)
        return
    hip, neck = 1.75, 3.35
    for sx, ph in ((-1, 0.0), (1, 0.5)):
        L = hip * (1.0 + 0.04 * kind * sx)
        pivot(k, (0.05 * sx, 0, hip), [k.cyl(0.1, L, (0, 0, -L / 2), INK, rough=0.8, sides=10),
                                       k.box((0.2, 0.5, 0.12), (0, 0.15, -L + 0.06), INK, bevel=0.04)],
              "move", 0, 34, 2.6, ph, (0, -sx * 13, 0))
    k.cyl(0.11, neck - hip + 0.1, (0, 0, (neck + hip) / 2), INK, rough=0.8, sides=10)
    for sx in (-1, 1):                                                # dead straight arms: no elbows
        pivot(k, (0, 0, 2.95), [k.cyl(0.09, 1.55, (sx * 0.78, 0, 0), INK, rot=(0, 90, 0), rough=0.8, sides=10),
                                k.sphere(0.17, (sx * 1.6, 0, 0), INK, rough=0.8)],
              "always", 1, 7, 1.1 + 0.2 * kind, 0.25 * (sx + kind), (0, sx * (8 - 14 * (kind % 3)), 0))
    head = [k.sphere(0.8, (0, 0, 0.72), INK, scale=(1.0, 0.5, 1.0), rough=0.8),
            k.sphere(0.73, (0, 0.09, 0.72), PAPER, scale=(1.0, 0.5, 1.0), rough=0.9)]
    for x, z, r in f["eyes"]:
        head.append(k.sphere(r, (x, 0.44, 0.72 + z), INK, scale=(1, 0.4, 1)))
    before = set(k.root.children)
    _scribble(k, f["mouth"], (0, 0.44, 0.72), INK, 0.07)
    head += [o for o in k.root.children if o not in before]
    pivot(k, (0, 0, neck), head, "always", 1, 5, 0.9, 0.3 * kind, (0, f["lean"], 0))


def dragon(k, cry=False):
    red, deep, gold, horn = "#d3202a", "#8d0f1c", "#f6b52e", "#f4ead2"
    k.sphere(2.0, (0, -0.9, 2.9), red, scale=(0.95, 1.35, 1.05), rough=0.3, segs=40)             # body
    k.sphere(1.75, (0, -0.35, 2.75), gold, scale=(0.78, 1.25, 0.98), rough=0.35, segs=40)        # belly
    for j in range(5):
        k.box((1.9 - 0.12 * abs(j - 2), 0.12, 0.08), (0, 1.62 - 0.1 * abs(j - 2), 1.75 + j * 0.5), "#c98a1c", bevel=0.02)
    for sx in (-1, 1):
        k.sphere(0.85, (sx * 1.45, -0.6, 1.4), red, scale=(0.75, 1.1, 1.2), rough=0.3)           # thighs
        k.box((0.9, 1.7, 0.45), (sx * 1.5, 0.15, 0.25), deep, bevel=0.15)                         # feet
        for c in (-0.3, 0, 0.3):
            k.cyl(0.13, 0.5, (sx * 1.5 + c, 1.15, 0.2), horn, rot=(-90, 0, 0), r2=0.02, sides=8)
        k.box((0.4, 1.3, 0.4), (sx * 1.35, 1.2, 3.0), red, rot=(-20, 0, sx * -10), bevel=0.12)   # arms
        for c in (-0.14, 0.14):
            k.cyl(0.09, 0.4, (sx * 1.45 + c, 1.95, 2.72), horn, rot=(-100, 0, 0), r2=0.02, sides=8)
    for j in range(6):                                                                           # S-curved neck
        k.sphere(0.95 - 0.06 * j, (0, 0.1 + 0.16 * j, 4.4 + 0.42 * j), red, rough=0.3)
        k.sphere(0.8 - 0.06 * j, (0, 0.34 + 0.16 * j, 4.36 + 0.42 * j), gold, rough=0.35)
    k.box((1.7, 1.6, 1.3), (0, 1.2, 7.2), red, bevel=0.35)                                       # head
    k.box((1.25, 1.5, 0.62), (0, 2.45, 7.08), red, bevel=0.2)                                     # snout
    for sx in (-1, 1):
        k.sphere(0.11, (sx * 0.32, 3.18, 7.28), INK)                                             # nostrils
        for j, y in enumerate((2.05, 2.45, 2.85)):
            k.cyl(0.1, 0.4, (sx * 0.5, y, 6.68), "#ffffff", rot=(180, 0, 0), r2=0.01, sides=8)      # teeth
        if cry:
            k.sphere(0.42, (sx * 0.5, 1.95, 7.55), "#ffffff", scale=(1, 0.6, 1.15), rough=0.15)
            k.sphere(0.22, (sx * 0.46, 2.17, 7.45), INK, scale=(1, 0.5, 1.2), rough=0.1)
            k.sphere(0.08, (sx * 0.40, 2.28, 7.6), "#ffffff")
            k.box((0.8, 0.25, 0.18), (sx * 0.5, 2.05, 8.1), deep, rot=(0, sx * 26, 0), bevel=0.05)
            for j in range(4):                                                                   # fat tears
                pivot(k, (sx * 0.75, 2.2, 7.2), [k.sphere(0.24, (sx * (0.15 + 0.16 * j), 0.1, -0.55 * j), "#4fc3ff",
                      scale=(0.8, 0.8, 1.35), rough=0.08, emit=0.25)], "always", 1, 9, 3.0, 0.2 * j)
        else:
            k.sphere(0.36, (sx * 0.55, 1.95, 7.5), "#ffe14a", scale=(1, 0.55, 0.85), rough=0.2, emit=1.6)
            k.box((0.1, 0.1, 0.5), (sx * 0.52, 2.16, 7.5), INK, bevel=0.02)
            k.box((0.95, 0.35, 0.24), (sx * 0.55, 2.0, 7.86), deep, rot=(0, sx * -22, 0), bevel=0.06)
        k.cyl(0.26, 1.7, (sx * 0.65, 0.35, 8.35), horn, rot=(38, sx * 14, 0), r2=0.03, sides=12)    # horns
        k.cyl(0.16, 0.8, (sx * 0.95, 0.7, 7.2), horn, rot=(70, sx * 40, 0), r2=0.02, sides=10)
    pivot(k, (0, 1.7, 6.72), [k.box((1.15, 1.45, 0.3), (0, 0.75, -0.12), red, bevel=0.12),
                              k.box((0.9, 1.25, 0.08), (0, 0.72, 0.06), "#7c0f22", bevel=0.02),
                              k.box((0.42, 1.0, 0.1), (0, 0.75, 0.12), "#ff6f91", bevel=0.04)],
          "talk", 0, -42, 1.6)
    for j in range(9):                                                                          # back spikes
        z, y = (8.0 - 0.52 * j, 0.35 - 0.3 * j) if j < 6 else (4.6 - 0.75 * (j - 5), -1.6 - 0.7 * (j - 5))
        k.cyl(0.3, 0.8, (0, y, z), gold, rot=(55, 0, 0), r2=0.02, sides=6)
    tail = [k.sphere(0.95 - 0.12 * j, (0.1 * j * j * 0.3, -0.65 * j, 0.1 * j), red, rough=0.3) for j in range(7)]
    tail.append(k.cyl(0.65, 1.1, (1.1, -4.6, 0.75), gold, rot=(90, 0, 0), r2=0.02, sides=4))
    pivot(k, (0, -2.9, 2.0), tail, "always", 2, 16, 0.6)
    for sx in (-1, 1):                                                                           # wings
        parts = [k.box((3.6, 0.28, 0.28), (sx * 1.8, 0, 0.35), deep, rot=(0, sx * -14, 0), bevel=0.08)]
        for j, (a, L) in enumerate(((-6, 4.7), (22, 4.3), (50, 3.6), (76, 2.7))):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            parts.append(k.box((L, 0.16, 0.16), (sx * (0.4 + ca * L / 2), -0.08, 0.5 - sa * L / 2), deep,
                               rot=(0, sx * a, 0), bevel=0.05))
        me = bpy.data.meshes.new("dragon_web")
        tip = [(0.4 + math.cos(math.radians(a)) * L, 0.5 - math.sin(math.radians(a)) * L)
               for a, L in ((-6, 4.7), (8, 3.7), (22, 4.3), (36, 3.3), (50, 3.6), (63, 2.6), (76, 2.7))]
        vs = [(sx * 0.2, 0, 0.4)] + [(sx * x, 0, z) for x, z in tip]
        me.from_pydata(vs, [], [(0, i, i + 1) for i in range(1, len(tip))])
        import proplib
        me.materials.append(proplib._m("#ff7a2e", 0.5, 0.15))
        web = bpy.data.objects.new("dragon_web", me)
        bpy.context.scene.collection.objects.link(web)
        web.parent = k.root
        parts.append(web)
        pivot(k, (sx * 1.1, -1.3, 4.6), parts, "always", 2, sx * 24, 1.5, 0.0, (12, 0, sx * -14))


def potato_cat(k, scream=False):
    skin, spot = "#c9a063", "#94703b"
    k.sphere(1.45, (0, 0, 1.75), skin, scale=(1.05, 0.82, 0.95), rough=0.85, segs=36)             # the potato
    k.sphere(1.1, (0.42, -0.05, 2.45), skin, scale=(0.95, 0.8, 0.85), rough=0.85, segs=32)
    for x, z, r in ((-0.95, 1.3, 0.13), (0.3, 0.85, 0.1), (-0.6, 0.75, 0.09), (1.05, 1.4, 0.11), (-0.25, 2.75, 0.1)):
        k.sphere(r, (x, 0.93 - 0.25 * abs(x), z), spot, scale=(1.2, 0.5, 0.8), rough=0.9)
    r1, r2 = (0.52, 0.4) if scream else (0.42, 0.3)
    _eye(k, (0.45, 0.93, 2.85), r1, (-0.25, 0.2) if scream else (0.0, 0.0))                       # both on one side
    _eye(k, (1.08, 0.72, 2.3), r2, (0.25, -0.25) if scream else (0.0, 0.0))
    for x, lean, h in ((-0.15, -22, 0.75), (1.0, 24, 0.5)):                                      # odd ears
        k.cyl(0.36, h, (x, 0, 3.35 if x < 0.5 else 3.2), skin, rot=(0, lean, 0), r2=0.02, sides=4)
    if scream:
        k.sphere(0.62, (-0.18, 0.98, 1.55), INK, scale=(0.95, 0.45, 1.15), rough=0.8)
        pivot(k, (-0.18, 1.2, 1.25), [k.sphere(0.34, (0, 0, 0), "#ff5d7a", scale=(1, 0.5, 0.9))], "always", 1, 30, 7.0)
        for x in (-0.42, 0.06):
            k.cyl(0.09, 0.25, (x, 1.22, 2.05), "#ffffff", rot=(180, 0, 0), r2=0.01, sides=6)
    else:
        _scribble(k, ((-0.62, 0.05), (-0.38, -0.12), (-0.16, 0.02), (0.06, -0.12), (0.3, 0.05)), (0, 1.2, 1.6), INK, 0.08)
        k.sphere(0.12, (-0.16, 1.22, 1.85), "#ff7f9f")
    for sx, zs in ((-1, (1.95, 1.7)), (1, (1.75, 1.45, 1.6))):                                    # 2 whiskers + 3
        for i, z in enumerate(zs):
            k.box((0.85, 0.05, 0.05), (-0.16 + sx * 0.95, 1.05, z), INK, rot=(0, sx * (8 - 12 * i), sx * -12), bevel=0.01)
    for i, (x, y, w) in enumerate(((-0.7, 0.3, 0.2), (0.6, 0.35, 0.3), (-0.5, -0.5, 0.26), (0.7, -0.45, 0.18))):
        pivot(k, (x, y, 0.65), [k.box((w, w, 0.65), (0, 0, -0.32), INK, bevel=0.05)], "move", 0, 45, 3.6, i * 0.3)
    pivot(k, (-1.1, -0.5, 1.6), [k.cyl(0.08, 1.3, (-0.35, -0.2, 0.55), INK, rot=(15, -32, 0), sides=8)],
          "always", 1, 24, 3.0 if scream else 0.9)


def build(k, style, arg):
    if style == "doodle_dog":
        doodle_dog(k, pee="pee" in arg)
    elif style == "stickman":
        stickman(k, kind=next((int(a) for a in arg if a.isdigit()), 0), roll="roll" in arg)
    elif style == "dragon":
        dragon(k, cry="cry" in arg)
    elif style == "potato_cat":
        potato_cat(k, scream="scream" in arg)
