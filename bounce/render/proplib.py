"""Prop library (Blender side): chunky, bevelled, Roblox-style props built from code. Sizes and hand grips:
core/propinfo.py. Every builder makes its parts around a root empty: base at z = 0, front facing +y, 1 unit = 1 stud.

    root = build("cookie_jar")            # -> empty with the parts parented to it
    root = build("house_clock:cracked:7:40")   # options after ":" (builders in OPTS), a time "H:MM" anywhere
"""
import math
import os
import random
import re

import bmesh
import bpy

import sets as S

_MATS = {}


def _m(color, rough=0.5, emit=0.0, spec=0.35):
    key = (color, rough, emit)
    if key not in _MATS:
        _MATS[key] = S.mat("prop_%s" % color.strip("#"), color, rough, emit, spec)
    return _MATS[key]


class Kit:
    def __init__(self, name):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.name = name

    def _ob(self, bm, color, loc, rot, rough, emit, bevel, smooth):
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        me.materials.append(_m(color, rough, emit))
        ob = bpy.data.objects.new(self.name + "_part", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = self.root
        ob.location = loc
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
        if bevel:
            md = ob.modifiers.new("bevel", "BEVEL")
            md.width = bevel
            md.segments = 2
            md.limit_method = "ANGLE"
        return ob

    def box(self, size, loc, color, rot=(0, 0, 0), rough=0.5, emit=0.0, bevel=0.05):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, min(size) * 0.3), False)

    def cyl(self, r, h, loc, color, rot=(0, 0, 0), r2=None, sides=24, rough=0.5, emit=0.0, bevel=0.03, smooth=True):
        """Cylinder / frustum centred on loc (axis = local z before rot)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                              radius2=r if r2 is None else r2, depth=h)
        return self._ob(bm, color, loc, rot, rough, emit, min(bevel, h * 0.3, r * 0.3), smooth)

    def blob(self, r, loc, color, scale=(1, 1, 1), rot=(0, 0, 0), subdiv=1, rough=0.85, emit=0.0):
        """Flat-shaded icosphere: a chunky faceted puff (clouds, snow lumps)."""
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, False)

    def prism(self, pts, h, loc, color, rot=(0, 0, 0), rough=0.5, emit=0.0):
        """A flat shape (2D points in local x/y, any outline incl. concave) extruded h along local z, centred on loc.
        rot (90, 0, 0) stands it up facing +/-y."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, y, -h / 2)) for x, y in pts])
        ret = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
            v.co.z += h
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, False)

    def tube(self, pts, r, color, sides=10, rough=0.6, emit=0.0, joints=True):
        """A bendy rope / root through the points: a cylinder per segment, a ball at each joint."""
        from mathutils import Vector
        obs = []
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b)
            d = b - a
            ob = self.cyl(r, d.length, tuple((a + b) / 2), color, sides=sides, rough=rough, emit=emit, bevel=0.0)
            ob.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
            obs.append(ob)
        if joints:
            for p in pts[1:-1]:
                obs.append(self.sphere(r, tuple(p), color, rough=rough, emit=emit))
        return obs

    def torus(self, R, r, loc, color, rot=(0, 0, 0), seg=28, ring=10, rough=0.6, emit=0.0):
        bm = bmesh.new()
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            row = []
            for j in range(ring):
                b = 2 * math.pi * j / ring
                x = (R + r * math.cos(b)) * math.cos(a)
                y = (R + r * math.cos(b)) * math.sin(a)
                z = r * math.sin(b)
                row.append(bm.verts.new((x, y, z)))
            rows.append(row)
        for i in range(seg):
            for j in range(ring):
                a, b = rows[i][j], rows[(i + 1) % seg][j]
                c, d = rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]
                bm.faces.new((a, b, c, d))
        return self._ob(bm, color, loc, rot, rough, emit, 0.0, True)

    def sphere(self, r, loc, color, scale=(1, 1, 1), rough=0.5, emit=0.0, segs=20):   # segs: smoother (the fish)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs * 3 // 5, radius=r)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        return self._ob(bm, color, loc, (0, 0, 0), rough, emit, 0.0, True)


# ------------------------------------------------------------------ hand props

def controller(k):
    k.box((1.1, 0.55, 0.32), (0, 0, 0.16), "#2b2f3a", bevel=0.12)
    for sx in (-1, 1):
        k.box((0.36, 0.5, 0.36), (sx * 0.52, -0.15, 0.16), "#2b2f3a", rot=(0, 0, sx * 18), bevel=0.14)
    k.cyl(0.11, 0.12, (-0.28, 0.08, 0.36), "#111318")                           # sticks
    k.cyl(0.11, 0.12, (0.12, -0.1, 0.36), "#111318")
    for (x, y, c) in ((0.38, 0.14, "#ef4444"), (0.48, 0.04, "#3b82f6"), (0.28, 0.04, "#22c55e"), (0.38, -0.06, "#facc15")):
        k.cyl(0.05, 0.06, (x, y, 0.34), c, bevel=0.01)
    k.box((0.3, 0.12, 0.04), (0, 0.12, 0.33), "#60a5fa", emit=0.8, bevel=0.01)  # light bar


def mug(k):
    k.cyl(0.32, 0.8, (0, 0, 0.4), "#f8fafc", sides=24)
    k.cyl(0.27, 0.05, (0, 0, 0.78), "#5b3a1e", bevel=0.0)                       # coffee
    k.torus(0.2, 0.06, (0.36, 0, 0.42), "#f8fafc", rot=(90, 0, 0))
    k.cyl(0.325, 0.12, (0, 0, 0.5), "#ef4444", bevel=0.01)                      # stripe


def knife(k):
    k.box((0.16, 0.8, 0.12), (0, -0.55, 0.06), "#3a2416", bevel=0.05)            # handle
    k.box((0.2, 0.08, 0.16), (0, -0.13, 0.06), "#9ca3af", bevel=0.02)            # bolster
    k.box((0.22, 1.05, 0.03), (0, 0.45, 0.06), "#e5e7eb", rough=0.2, bevel=0.01)  # blade
    k.box((0.12, 0.25, 0.03), (0.04, 0.95, 0.06), "#e5e7eb", rot=(0, 0, 20), rough=0.2, bevel=0.01)


def soda(k):
    k.cyl(0.26, 0.95, (0, 0, 0.475), "#dc2626", sides=24, rough=0.3)
    k.cyl(0.2, 0.05, (0, 0, 0.97), "#d1d5db", rough=0.25)
    k.cyl(0.265, 0.25, (0, 0, 0.55), "#f8fafc", bevel=0.0)                       # label band


def toothbrush(k):
    k.box((0.12, 1.2, 0.1), (0, 0, 0.05), "#38bdf8", bevel=0.04)
    k.box((0.16, 0.32, 0.12), (0, 0.55, 0.15), "#f8fafc", bevel=0.03)            # bristles
    k.box((0.14, 0.2, 0.05), (0, 0.6, 0.24), "#7dd3fc", bevel=0.02)             # toothpaste


def clippers(k):
    """Hair clippers (IpYosh's fork): navy body upright, a teal grip panel, a cream switch, a silver blade with
    teeth on top. Pair with verb "bald" for a haircut gone wrong."""
    k.box((0.5, 0.42, 1.15), (0, 0, 0.575), "#22273e", bevel=0.12)
    k.box((0.39, 0.08, 0.8), (0, 0.205, 0.65), "#16b9b1", bevel=0.03)
    k.box((0.16, 0.07, 0.23), (0, 0.252, 0.78), "#fff5e4")
    k.box((0.62, 0.47, 0.17), (0, 0, 1.21), "#adc3d3")
    for j in range(-3, 4):
        k.box((0.055, 0.25, 0.17), (0.089 * j, 0.082, 1.365), "#32394b", bevel=0.01)


def ticket(k):
    k.box((1.0, 0.03, 0.5), (0, 0, 0.25), "#fbbf24", bevel=0.01)
    k.box((0.04, 0.035, 0.5), (0.3, 0, 0.25), "#b45309", bevel=0.0)
    k.box((0.5, 0.035, 0.12), (-0.15, 0, 0.32), "#7c2d12", bevel=0.0)


def golden_key(k):
    """Oversized shiny gold key standing up: ring on top (stood upright like the mug handle), shaft, two teeth."""
    gold, bright, dark = "#fbbf24", "#fde68a", "#b7791f"
    k.torus(0.30, 0.085, (0, 0, 1.02), gold, rot=(90, 0, 0), seg=32, ring=12, rough=0.24, emit=0.22)
    k.torus(0.18, 0.035, (0, -0.015, 1.02), bright, rot=(90, 0, 0), seg=32, ring=10, rough=0.2, emit=0.35)
    k.box((0.16, 0.16, 0.68), (0, 0, 0.41), gold, bevel=0.045, rough=0.22, emit=0.18)       # shaft, ends in the ring
    k.box((0.36, 0.16, 0.14), (0.10, 0, 0.20), gold, bevel=0.035, rough=0.22, emit=0.18)    # teeth
    k.box((0.14, 0.16, 0.24), (0.19, 0, 0.01), dark, bevel=0.025, rough=0.25, emit=0.12)


def remote(k):
    k.box((0.36, 1.2, 0.16), (0, 0, 0.08), "#1f2937", bevel=0.08)
    k.cyl(0.07, 0.04, (0, 0.42, 0.17), "#ef4444", bevel=0.01)
    for i in range(3):
        for j in range(2):
            k.box((0.08, 0.08, 0.03), (-0.07 + j * 0.14, 0.1 - i * 0.16, 0.17), "#9ca3af", bevel=0.01)


def remote_floor(k):
    remote(k)


def cookie(k):
    k.cyl(0.28, 0.12, (0, 0, 0.06), "#c98a4b", sides=20, bevel=0.04)
    rng = random.Random(3)
    for _ in range(5):
        k.box((0.06, 0.06, 0.04), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.13), "#3b2314", bevel=0.01)


def salad_fork(k):
    k.box((0.07, 0.55, 0.05), (0, -0.2, 0.05), "#cbd5e1", bevel=0.01)
    for (x, y, z, c) in ((0, 0.12, 0.1, "#4ade80"), (-0.13, 0.2, 0.08, "#22c55e"), (0.13, 0.19, 0.09, "#86efac"),
                         (0.02, 0.3, 0.13, "#16a34a")):
        k.box((0.24, 0.2, 0.12), (x, y, z), c, bevel=0.05)


def tape_roll(k):
    """A fat roll of silver tape with a loose end."""
    k.torus(0.52, 0.23, (0, 0, 0.75), "#b9bec7", rot=(90, 0, 0), rough=0.3)
    k.torus(0.27, 0.07, (0, 0, 0.75), "#a8763e", rot=(90, 0, 0))
    k.box((0.9, 0.45, 0.07), (0.55, 0, 1.45), "#c9ced6", rot=(0, 18, 0), rough=0.3, bevel=0.0)


def pizza_slice(k):
    me = bmesh.new()
    v = [me.verts.new(p) for p in ((-0.5, 0.7, 0), (0.5, 0.7, 0), (0, -0.7, 0))]
    me.faces.new(v)
    ret = bmesh.ops.extrude_face_region(me, geom=me.faces[:])
    for vv in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        vv.co.z = 0.08
    k._ob(me, "#f59e0b", (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.02, False)
    k.box((1.0, 0.18, 0.14), (0, 0.66, 0.07), "#d97706", bevel=0.06)             # crust
    for (x, y) in ((-0.15, 0.3), (0.15, 0.25), (0.0, -0.05), (0.05, 0.45)):
        k.cyl(0.09, 0.03, (x, y, 0.1), "#b91c1c", bevel=0.0)                     # pepperoni


def half_sandwich(k):
    """One diagonal half of a square lunch sandwich, cut edge and fillings visible from +y.

    Flat on a table at z=0; its hand grip tilts the broad toasted face toward the camera.
    The triangular silhouette stays readable in a small insert or when offered to another kid.
    """
    tri = ((-0.82, -0.74), (0.82, -0.74), (-0.82, 0.90))
    inset = ((-0.75, -0.67), (0.67, -0.67), (-0.75, 0.75))
    k.prism(tri, 0.16, (0, 0, 0.08), "#b97037", rough=0.9)       # bottom crust
    k.prism(inset, 0.16, (0, 0, 0.24), "#fff0c7", rough=0.95)
    k.prism(tri, 0.08, (0, 0, 0.36), "#86b83c", rough=0.9)      # leafy green peeks out
    k.prism(inset, 0.05, (0, 0, 0.425), "#f5c84d", rough=0.8)   # cheese
    k.prism(inset, 0.08, (0, 0, 0.49), "#d9574d", rough=0.85)   # tomato
    k.prism(inset, 0.17, (0, 0, 0.615), "#fff0c7", rough=0.95)
    k.prism(tri, 0.09, (0, 0, 0.745), "#d99a57", rough=0.88)   # thick toasted top
    # A little uneven lettuce along the cut, rather than a solid green slab.
    for x, y in ((0.55, -0.48), (0.13, -0.05), (-0.35, 0.44)):
        k.blob(0.12, (x, y, 0.36), "#55a940", scale=(1.3, 0.8, 0.35), rough=0.9)
    for x, y in ((-0.48, -0.4), (0.18, -0.42), (-0.43, 0.3)):
        k.blob(0.10, (x, y, 0.79), "#bd7843", scale=(1.8, 0.9, 0.12), rough=0.9)


def homework(k):
    k.box((1.3, 1.7, 0.08), (0, 0, 0.04), "#2563eb", bevel=0.03)                 # notebook cover
    k.box((1.2, 1.6, 0.04), (0.02, 0, 0.09), "#f8fafc", bevel=0.01)
    for i in range(6):
        k.box((1.0, 0.025, 0.005), (0.05, 0.6 - i * 0.22, 0.112), "#93c5fd", bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.3, -0.1, 0.16), "#facc15", rot=(0, 0, 30), bevel=0.02)  # pencil


def homework_desk(k):
    for i, (dx, dy, r) in enumerate(((0, 0, 0), (0.25, 0.1, 12), (-0.3, -0.05, -9))):
        k.box((1.2, 1.55, 0.02), (dx, dy, 0.012 + i * 0.022), "#f8fafc", rot=(0, 0, r), bevel=0.0)
    k.box((0.08, 0.9, 0.08), (0.5, 0.2, 0.1), "#facc15", rot=(0, 0, 30), bevel=0.02)


# ------------------------------------------------------------------ table / floor props

def lamp(k):
    k.cyl(0.55, 0.15, (0, 0, 0.075), "#374151", bevel=0.05)
    k.cyl(0.08, 2.2, (0, 0, 1.25), "#9ca3af")
    k.cyl(0.65, 0.8, (0, 0, 2.7), "#fde68a", r2=0.38, rough=0.8, emit=0.6)
    k.sphere(0.2, (0, 0, 2.45), "#fff7d6", emit=2.0)


def lamp_broken(k):
    k.cyl(0.55, 0.15, (-0.6, 0.2, 0.075), "#374151", bevel=0.05)                  # base on its side
    k.cyl(0.08, 2.0, (0.2, -0.1, 0.12), "#9ca3af", rot=(0, 90, 25))               # pole lying down
    k.cyl(0.65, 0.8, (1.2, -0.4, 0.45), "#fde68a", r2=0.38, rot=(80, 0, 40), rough=0.8)   # shade tipped over
    rng = random.Random(7)
    for _ in range(6):                                                             # bulb glass shards
        s = rng.uniform(0.1, 0.22)
        k.box((s, s * 0.7, 0.03), (rng.uniform(-1.2, 1.4), rng.uniform(-1.0, 1.0), 0.02), "#e0f2fe",
              rot=(0, 0, rng.uniform(0, 90)), rough=0.15, bevel=0.0)


def mud(k):
    k.cyl(1.4, 0.04, (0, 0, 0.02), "#5b3a1e", sides=14, rough=0.9, bevel=0.0)
    k.cyl(0.8, 0.045, (1.2, 0.6, 0.022), "#4a2e17", sides=11, rough=0.9, bevel=0.0)
    for i in range(4):                                                              # muddy footprints leading off
        side = 0.35 if i % 2 else -0.35
        k.box((0.45, 0.75, 0.02), (1.6 + i * 0.75, -0.6 + side * 0.3, 0.012), "#5b3a1e", rot=(0, 0, -70), rough=0.9,
              bevel=0.0)


def cookie_jar(k):
    k.cyl(0.6, 1.2, (0, 0, 0.6), "#bfe3f5", rough=0.15, sides=28)                  # glass
    k.cyl(0.66, 0.2, (0, 0, 1.3), "#b45309", sides=28)                             # lid
    k.sphere(0.16, (0, 0, 1.48), "#92400e")
    k.box((0.7, 0.04, 0.35), (0, 0.6, 0.65), "#fef3c7", bevel=0.02)                # label
    k.box((0.5, 0.045, 0.08), (0, 0.61, 0.7), "#b45309", bevel=0.0)


def plates_broken(k):
    rng = random.Random(11)
    for _ in range(9):
        s = rng.uniform(0.3, 0.7)
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-1.1, 1.1)
        k.box((s, s * 0.6, 0.05), (x, y, 0.03), "#f8fafc", rot=(rng.uniform(-8, 8), 0, rng.uniform(0, 180)), rough=0.7,
              bevel=0.01)
        k.box((s * 0.9, 0.04, 0.055), (x, y + s * 0.25, 0.035), "#2563eb", rot=(0, 0, rng.uniform(0, 180)), bevel=0.0)
    k.cyl(0.5, 0.06, (1.0, -0.8, 0.03), "#f8fafc", r2=0.4, rough=0.7)               # one plate still whole


def tray(k):
    k.box((1.8, 1.3, 0.1), (0, 0, 0.05), "#ff7a59", bevel=0.05)
    for sx in (-1, 1):
        k.box((0.08, 1.3, 0.16), (sx * 0.86, 0, 0.12), "#e8663f", bevel=0.03)
    k.cyl(0.35, 0.08, (-0.45, 0.15, 0.14), "#f8fafc", rough=0.6)                     # plate
    k.sphere(0.24, (-0.45, 0.15, 0.24), "#fbbf24", scale=(1, 1, 0.5))               # mac and cheese
    k.box((0.55, 0.4, 0.22), (0.35, 0.25, 0.21), "#7cb342", bevel=0.06)              # salad cup
    k.box((0.3, 0.3, 0.45), (0.45, -0.35, 0.32), "#f8fafc", bevel=0.05)              # milk carton
    k.box((0.31, 0.31, 0.12), (0.45, -0.35, 0.4), "#3b82f6", bevel=0.02)
    k.box((0.5, 0.35, 0.1), (-0.3, -0.35, 0.15), "#c98a4b", bevel=0.04)              # cookie


def plate_stack(k, opts=(), hm=None):
    """Five stacked plates. "plate_stack:peas": ten plain white dinner plates, ~1.75 tall, each
    one nudged off the one below so a bright green pea peeks out at every rim (the peas fan across the +y side)."""
    if "peas" in opts:
        return _pea_stack(k)
    for i in range(5):
        k.cyl(0.75, 0.08, (0, 0, 0.05 + i * 0.1), "#f8fafc", r2=0.65, rough=0.7)
        k.cyl(0.76, 0.02, (0, 0, 0.08 + i * 0.1), "#60a5fa", bevel=0.0)


def pizza_box(k):
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)  # open lid
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    k.cyl(1.05, 0.08, (0, 0, 0.34), "#d97706")
    k.cyl(0.95, 0.06, (0, 0, 0.39), "#f59e0b")
    for a in range(8):
        r = 0.55 if a % 2 else 0.3
        k.cyl(0.13, 0.04, (r * math.cos(a), r * math.sin(a), 0.43), "#b91c1c", bevel=0.0)


def nest(k):
    for i in range(3):
        k.torus(0.7 - i * 0.05, 0.16, (0, 0, 0.18 + i * 0.13), ("#7a5230", "#8b6238", "#6b4423")[i])
    k.cyl(0.62, 0.12, (0, 0, 0.12), "#6b4423")
    for (x, y) in ((-0.18, 0.1), (0.15, 0.12), (0.0, -0.18)):
        k.sphere(0.17, (x, y, 0.32), "#bfdbfe", scale=(1, 1, 1.3))                   # eggs


def night_light(k):
    k.box((0.5, 0.15, 0.5), (0, 0, 0.25), "#f8fafc", bevel=0.06)
    k.sphere(0.2, (0, 0.1, 0.3), "#fff3a0", scale=(1, 0.6, 1), emit=4.0)


def alarm_clock(k, opts=(), hm=None):
    """A chunky retro twin-bell alarm clock, face toward +y (the Clock Man story, 2026-12-03). "alarm_clock:7:40" sets
    the hands (pivots "clockmin" / "clockhour", hands_keys) and the colour rule (clock_look); plain = hands at 12, no glow."""
    body = "#e8e2d5"
    gold = "#d4af37"
    k.box((1.5, 0.55, 1.5), (0, 0, 0.85), body, bevel=0.22)                           # case
    _dial_plates(k, (0, 0.3, 0.85), 0.62, hm or (12, 0), plain="#f8f3e4", depth=0.08,  # face plate
                 look=None if hm else "plain")
    k.torus(0.62, 0.07, (0, 0.33, 0.85), gold, rot=(90, 0, 0))                         # bezel
    _hand_pivots(k, (0, 0.36, 0.85), hm or (12, 0), ((0.48, 0.07, 0.0), (0.34, 0.09, 0.0)), box=True)
    k.sphere(0.05, (0, 0.36, 0.85), "#111318")                                         # centre pin
    for sx in (-1, 1):                                                                 # twin bells
        k.sphere(0.45, (sx * 0.62, 0.0, 1.78), gold, scale=(1, 1, 0.9), rough=0.3)
    k.cyl(0.05, 0.3, (0, 0, 2.05), "#9ca3af", sides=8)                                 # bell hammer post
    k.sphere(0.1, (0, 0, 2.2), "#111318")
    for sx in (-1, 1):                                                                 # splayed feet
        k.box((0.14, 0.14, 0.3), (sx * 0.55, -0.08, 0.15), gold, rot=(0, 0, sx * 20), bevel=0.04)


def console(k):
    k.box((3.0, 1.4, 1.2), (0, 0, 0.6), "#8b5a2b", rough=0.7)                    # TV stand
    k.box((2.8, 0.25, 1.6), (0, -0.2, 2.0), "#111318", rough=0.3, bevel=0.06)     # TV
    k.box((2.5, 0.05, 1.35), (0, -0.06, 2.0), "#38bdf8", emit=1.2, bevel=0.0)     # game on screen
    k.box((1.6, 0.06, 0.35), (0, -0.04, 2.25), "#22c55e", emit=1.4, bevel=0.0)
    k.box((0.9, 0.8, 0.25), (0.6, 0.1, 1.33), "#f8fafc", bevel=0.06)              # console


def skateboard(k):
    k.box((0.8, 2.6, 0.08), (0, 0, 0.36), "#7c3aed", bevel=0.04)
    k.box((0.78, 2.4, 0.01), (0, 0, 0.405), "#1f2937", bevel=0.0)                 # grip tape
    for y in (-0.85, 0.85):
        k.box((0.6, 0.12, 0.12), (0, y, 0.26), "#9ca3af", bevel=0.02)
        for x in (-0.33, 0.33):
            k.cyl(0.12, 0.12, (x, y, 0.13), "#facc15", rot=(0, 90, 0))


def bike(k):
    for y in (-1.6, 1.6):
        k.torus(0.8, 0.12, (0, y, 0.92), "#111318", rot=(0, 90, 0))
        k.cyl(0.08, 0.2, (0, y, 0.92), "#9ca3af", rot=(0, 90, 0))
        for a in range(0, 180, 45):                                                   # spokes
            k.box((0.03, 1.5, 0.03), (0, y, 0.92), "#d1d5db", rot=(a, 0, 0), bevel=0.0)
    col = "#ef4444"
    k.box((0.14, 2.1, 0.14), (0, 0.1, 1.75), col, rot=(-8, 0, 0), bevel=0.05)        # top tube
    k.box((0.14, 1.8, 0.14), (0, -0.6, 1.25), col, rot=(38, 0, 0), bevel=0.05)        # down tube
    k.box((0.14, 0.14, 1.3), (0, -0.55, 1.55), col, rot=(-15, 0, 0), bevel=0.05)      # seat tube
    k.box((0.14, 0.14, 1.2), (0, 1.35, 1.45), col, rot=(18, 0, 0), bevel=0.05)        # fork
    k.box((0.4, 0.8, 0.14), (0, -0.75, 2.27), "#1f2937", bevel=0.06)                   # seat
    k.box((1.4, 0.12, 0.12), (0, 1.15, 2.2), "#1f2937", bevel=0.04)                    # handlebar
    k.cyl(0.18, 0.2, (0, -0.1, 0.92), "#9ca3af", rot=(0, 90, 0))                        # pedals hub


def car(k):
    """Family car, open top (a convertible) so the people in it show; front = +y. Wide enough for two blocky people
    side by side: moves/use.py drive seats them at x -1.15 / +1.15, y 0.6 (front) / -1.9 (back), on cushions whose
    top is 2.05. Rebuilt 2026-12-23 from Adria418's fork."""
    body, dark = "#2563eb", "#1e3a8a"
    W = 6.2
    k.box((W, 9.0, 1.6), (0, 0, 1.4), body, rough=0.35, bevel=0.25)                      # body
    k.box((W - 0.4, 2.4, 0.5), (0, 3.3, 2.35), body, rough=0.35, bevel=0.2)              # hood
    k.box((W - 0.4, 1.6, 0.4), (0, -3.6, 2.3), body, rough=0.35, bevel=0.2)              # trunk
    for sx in (-1, 1):                                                                    # door tops
        k.box((0.35, 5.0, 0.45), (sx * (W / 2 - 0.18), -0.65, 2.4), body, rough=0.35, bevel=0.12)
    k.box((W - 0.5, 0.2, 1.1), (0, 1.9, 2.9), "#bae6fd", rough=0.05, bevel=0.05, rot=(-20, 0, 0))   # windshield
    for sx in (-1, 1):
        for y in (2.9, -2.9):                                                             # wheels + hubs
            k.cyl(0.85, 0.6, (sx * (W / 2 - 0.1), y, 0.85), "#111827", rot=(0, 90, 0), sides=20, rough=0.8, bevel=0.05)
            k.cyl(0.42, 0.64, (sx * (W / 2 - 0.1), y, 0.85), "#cbd5e1", rot=(0, 90, 0), sides=14, rough=0.3, bevel=0.0)
        k.box((0.5, 0.25, 0.35), (sx * (W / 2 + 0.25), 1.7, 2.75), dark, bevel=0.06)          # side mirror arm
        k.box((0.06, 0.32, 0.28), (sx * (W / 2 + 0.52), 1.7, 2.75), "#e0f2fe", rough=0.02, emit=0.15, bevel=0.0)
        k.box((0.8, 0.12, 0.35), (sx * 2.1, 4.52, 1.6), "#fef9c3", emit=1.5, bevel=0.03)     # headlights
        k.box((0.8, 0.12, 0.3), (sx * 2.1, -4.52, 1.7), "#ef4444", emit=1.0, bevel=0.03)     # tail lights
    for y in (0.6, -1.9):                                                                 # seats inside
        k.box((W - 0.8, 1.4, 0.5), (0, y, 1.8), "#f5f5f4", bevel=0.1)
        k.box((W - 0.8, 0.35, 1.3), (0, y - 0.75, 2.5), "#e7e5e4", bevel=0.1)
    k.cyl(0.5, 0.08, (-1.15, 2.0, 3.0), "#111827", rot=(70, 0, 0), sides=18, bevel=0.0)  # steering wheel


def swing_set(k):
    wood, rope = "#8b5a2b", "#d6c4a8"
    for x in (-4.8, 4.8):
        for dy in (-1.6, 1.6):
            k.box((0.35, 0.35, 7.3), (x, dy * 0.5, 3.4), wood, rot=(math.degrees(math.atan2(dy, 7.0)) * -1, 0, 0),
                  bevel=0.06)
    k.box((10.0, 0.4, 0.4), (0, 0, 6.9), wood, bevel=0.06)
    for x in (-2.2, 2.2):
        for dx in (-0.55, 0.55):
            k.cyl(0.05, 5.2, (x + dx, 0, 4.25), rope, sides=8)
        k.box((1.4, 0.6, 0.12), (x, 0, 1.6), "#ef4444" if x < 0 else "#3b82f6", bevel=0.04)   # seats


def bleachers(k):
    for i in range(4):
        z = 0.9 + i * 1.0
        y = 2.0 - i * 1.3
        k.box((12.0, 1.0, 0.18), (0, y, z), "#cbd5e1", rough=0.3, bevel=0.03)              # bench plank
        k.box((12.0, 0.12, z - 0.1), (0, y + 0.55, (z - 0.1) / 2), "#64748b", bevel=0.0)      # riser
    for x in (-5.8, -2, 2, 5.8):
        k.box((0.2, 5.4, 0.2), (x, 0.0, 2.2), "#475569", rot=(-37, 0, 0), bevel=0.03)


def stairs(k):
    for i in range(6):
        k.box((5.0, 1.0, 0.5 * (i + 1)), (0, 2.5 - i * 1.0, 0.25 * (i + 1)), "#d6d3d1", rough=0.8, bevel=0.04)
    for x in (-2.6, 2.6):
        k.box((0.15, 6.4, 0.15), (x, 0, 3.4), "#9ca3af", rot=(-26, 0, 0), bevel=0.04)       # rails
        for i in range(4):
            k.box((0.12, 0.12, 1.2), (x, 2.2 - i * 1.6, 0.5 * (2 + i * 1.6) + 0.6), "#9ca3af", bevel=0.03)


# ------------------------------------------------------------------ cooties props (2026-11-19)

def marker(k):
    # chunky cartoon marker (about 1.7x real size, so it reads in a medium shot)
    k.cyl(0.24, 1.9, (0, 0, 0.95), "#f8fafc", sides=16, bevel=0.05)                    # barrel
    k.cyl(0.26, 0.7, (0, 0, 2.15), "#16a34a", sides=16, bevel=0.05)                     # cap
    k.cyl(0.25, 0.3, (0, 0, 0.6), "#16a34a", sides=16, bevel=0.03)                      # colour band
    k.cyl(0.11, 0.24, (0, 0, 2.62), "#16a34a", r2=0.04, sides=12, bevel=0.0)            # nib


def pool_noodle(k):
    k.cyl(0.32, 5.0, (0, 1.9, 0.32), "#f472b6", rot=(90, 0, 0), sides=10, rough=0.7, bevel=0.06)
    k.cyl(0.12, 5.02, (0, 1.9, 0.32), "#be185d", rot=(90, 0, 0), sides=10, bevel=0.0)   # hollow core


def oven_mitt(k):
    k.box((0.75, 0.6, 1.0), (0, 0, 0.5), "#ef4444", rough=0.9, bevel=0.22)
    k.box((0.3, 0.45, 0.55), (0.42, 0.05, 0.62), "#ef4444", rot=(0, 25, 0), rough=0.9, bevel=0.12)  # thumb
    k.box((0.8, 0.65, 0.25), (0, 0, 0.05), "#fde68a", rough=0.9, bevel=0.08)            # cuff


def mailbag(k):
    k.box((1.5, 0.6, 1.2), (0, 0, 0.6), "#1e3a8a", rough=0.8, bevel=0.15)
    k.box((1.52, 0.62, 0.45), (0, 0.02, 1.0), "#1e40af", rough=0.8, bevel=0.1)          # flap
    for i, c in enumerate(("#f8fafc", "#fde68a", "#f8fafc")):                            # letters poking out
        k.box((0.5, 0.06, 0.4), (-0.4 + i * 0.4, -0.1, 1.3), c, rot=(0, 0, 6 - i * 6), bevel=0.01)


def microphone(k):
    k.cyl(0.6, 0.12, (0, 0, 0.06), "#1f2937", sides=20)
    k.cyl(0.07, 4.2, (0, 0, 2.15), "#4b5563", sides=10, bevel=0.0)
    k.cyl(0.12, 0.6, (0, 0.1, 4.35), "#111827", rot=(-25, 0, 0), sides=12)
    k.sphere(0.2, (0, 0.25, 4.65), "#9ca3af", rough=0.3)


def soccer_ball(k):
    k.sphere(0.65, (0, 0, 0.65), "#f8fafc", rough=0.4)
    for i in range(12):                                   # small dark patches spread over the whole ball
        th = math.acos(1 - 2 * (i + 0.5) / 12)
        ph = math.pi * (1 + 5 ** 0.5) * i
        x, y, z = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
        k.sphere(0.13, (0.6 * x, 0.6 * y, 0.65 + 0.6 * z), "#111827", rough=0.4)


def cereal_bowl(k):
    k.cyl(0.65, 0.5, (0, 0, 0.25), "#60a5fa", r2=0.8, sides=24, bevel=0.04)
    k.cyl(0.72, 0.06, (0, 0, 0.47), "#fef3c7", sides=24, bevel=0.0)                     # milk
    for i in range(9):
        a = i * 0.7
        k.torus(0.1, 0.04, (math.cos(a) * 0.4 * (i % 3) / 2, math.sin(a) * 0.4 * (i % 3) / 2, 0.52),
                ("#f59e0b", "#ef4444", "#22c55e")[i % 3], seg=10, ring=6)
    k.box((0.12, 1.1, 0.06), (0.35, 0.2, 0.62), "#d1d5db", rot=(20, 0, 30), rough=0.25, bevel=0.02)  # spoon


def wedding_arch(k):
    for x in (-3.4, 3.4):
        k.box((0.4, 0.4, 6.0), (x, 0, 3.0), "#f8fafc", bevel=0.08)
    for i in range(9):                                                                   # arched top
        a = math.radians(180 * i / 8)
        k.box((0.5, 0.5, 0.9), (-3.4 * math.cos(a), 0, 6.0 + 1.6 * math.sin(a)), "#f8fafc", rot=(0, -90 + 180 * i / 8, 0), bevel=0.08)
    for i in range(14):                                                                  # flowers
        a = math.radians(180 * i / 13)
        k.sphere(0.32, (-3.4 * math.cos(a), 0.25, 6.0 + 1.6 * math.sin(a)), ("#f9a8d4", "#fde68a", "#f8fafc")[i % 3])
    for x in (-3.4, 3.4):
        for j in range(4):
            k.sphere(0.28, (x, 0.25, 1.2 + j * 1.3), ("#f9a8d4", "#86efac")[j % 2])


def rocking_chair(k):
    wood = "#92400e"
    for x in (-0.9, 0.9):
        k.box((0.2, 2.6, 0.2), (x, 0, 0.15), wood, rot=(0, 0, 0), bevel=0.06)           # rockers
        k.box((0.2, 0.2, 1.4), (x, 0.8, 0.85), wood, bevel=0.05)
        k.box((0.2, 0.2, 3.4), (x, -0.8, 1.9), wood, rot=(-8, 0, 0), bevel=0.05)
        k.box((0.18, 1.6, 0.18), (x, 0.05, 2.3), wood, bevel=0.05)                     # arms
    k.box((2.0, 1.8, 0.25), (0, 0, 1.55), wood, bevel=0.06)                             # seat
    k.box((1.6, 0.18, 2.0), (0, -0.85, 2.9), wood, rot=(-8, 0, 0), bevel=0.06)          # back
    k.box((1.7, 1.5, 0.2), (0, 0.05, 1.75), "#dc2626", rough=0.9, bevel=0.08)           # cushion


def shelf_photo(k):
    k.box((3.0, 0.9, 0.18), (0, 0, 0), "#a16207", bevel=0.04)
    k.box((1.0, 0.12, 1.2), (-0.6, 0.0, 0.7), "#78350f", rot=(-8, 0, 0), bevel=0.04)    # frame
    k.box((0.8, 0.04, 1.0), (-0.6, 0.07, 0.7), "#93c5fd", rot=(-8, 0, 0), bevel=0.0)    # photo
    k.box((0.3, 0.05, 0.45), (-0.6, 0.1, 0.6), "#ef4444", rot=(-8, 0, 0), bevel=0.0)    # kid in the photo
    k.box((0.22, 0.05, 0.22), (-0.6, 0.1, 0.92), "#facc15", rot=(-8, 0, 0), bevel=0.0)


def sandbox(k):
    for (sx, sy, x, y) in ((9.0, 0.6, 0, 3.9), (9.0, 0.6, 0, -3.9), (0.6, 8.4, 4.2, 0), (0.6, 8.4, -4.2, 0)):
        k.box((sx, sy, 0.9), (x, y, 0.45), "#a16207", rough=0.8, bevel=0.08)
    k.box((7.8, 7.2, 0.5), (0, 0, 0.3), "#f2d48a", rough=1.0, bevel=0.0)                # sand
    k.box((1.0, 1.0, 0.8), (-2.5, 1.5, 0.75), "#ef4444", rot=(0, 0, 20), bevel=0.12)    # toy bucket
    k.box((0.4, 1.2, 0.15), (2.0, -1.8, 0.6), "#3b82f6", rot=(10, 0, -30), bevel=0.05)  # spade
    for i in range(5):                                                                   # mounds
        k.sphere(0.9, (-2.6 + i * 1.3, -0.6 + (i % 2) * 1.4, 0.45), "#ebc877", scale=(1, 1, 0.45), rough=1.0)


def slide(k):
    k.box((3.0, 3.0, 0.3), (0, -3.0, 5.0), "#f59e0b", bevel=0.08)                       # deck
    for (x, y) in ((-1.4, -4.4), (1.4, -4.4), (-1.4, -1.6), (1.4, -1.6)):
        k.cyl(0.18, 5.0, (x, y, 2.5), "#2563eb", sides=12)
    for i in range(6):                                                                   # ladder
        k.box((2.0, 0.2, 0.2), (0, -4.6, 0.8 * (i + 1)), "#2563eb", bevel=0.05)
    k.box((2.4, 8.0, 0.25), (0, 2.4, 2.6), "#ef4444", rot=(-35, 0, 0), bevel=0.06)       # chute
    for x in (-1.25, 1.25):
        k.box((0.18, 8.0, 0.6), (x, 2.4, 2.9), "#dc2626", rot=(-35, 0, 0), bevel=0.05)
    for x in (-1.4, 1.4):
        k.box((0.15, 3.0, 0.15), (x, -3.0, 6.2), "#2563eb", bevel=0.04)                 # rails


def jungle_gym(k):
    blue, yel = "#2563eb", "#facc15"
    for x in (-3.0, 0.0, 3.0):
        for y in (-1.5, 1.5):
            k.cyl(0.14, 5.0, (x, y, 2.5), blue, sides=10)
    for z in (1.6, 3.2, 4.8):
        for y in (-1.5, 1.5):
            k.cyl(0.11, 6.0, (0, y, z), yel, rot=(0, 90, 0), sides=10)
        for x in (-3.0, 0.0, 3.0):
            k.cyl(0.11, 3.0, (x, 0, z), yel, rot=(90, 0, 0), sides=10)


def exam_bed(k):
    k.box((2.6, 6.0, 0.5), (0, 0, 2.6), "#93c5fd", rough=0.7, bevel=0.12)                # padded top
    k.box((2.7, 6.1, 0.2), (0, 0, 2.3), "#e5e7eb", bevel=0.05)
    for (x, y) in ((-1.1, -2.6), (1.1, -2.6), (-1.1, 2.6), (1.1, 2.6)):
        k.box((0.25, 0.25, 2.2), (x, y, 1.1), "#9ca3af", bevel=0.04)
    k.box((2.4, 1.6, 0.2), (0, -2.3, 3.1), "#bfdbfe", rot=(-20, 0, 0), bevel=0.08)       # pillow end
    k.box((2.5, 5.8, 0.04), (0, 0.3, 2.87), "#f8fafc", rough=0.9, bevel=0.0)           # paper sheet


def medical_cabinet(k):
    k.box((4.0, 1.6, 3.2), (0, 0, 1.6), "#f8fafc", bevel=0.06)
    k.box((4.1, 1.7, 0.15), (0, 0, 3.25), "#cbd5e1", bevel=0.04)
    for x in (-1.0, 1.0):
        k.box((1.85, 0.06, 2.8), (x, 0.82, 1.6), "#e2e8f0", bevel=0.02)
        k.box((0.12, 0.1, 0.6), (x * 0.2, 0.88, 1.8), "#94a3b8", bevel=0.02)
    k.box((1.2, 0.1, 1.2), (0, 0.85, 4.6), "#f8fafc", bevel=0.04)                       # red cross sign
    k.box((0.8, 0.12, 0.25), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.box((0.25, 0.12, 0.8), (0, 0.9, 4.6), "#ef4444", bevel=0.0)
    k.cyl(0.3, 0.7, (1.3, 0, 3.7), "#fbbf24", sides=12)                                  # jar of lollipops
    for i in range(4):
        k.sphere(0.13, (1.15 + i * 0.1, 0.1 * (i % 2), 4.25), ("#ef4444", "#22c55e", "#3b82f6", "#f472b6")[i])



# ------------------------------------------------------------------ the maze (2026-11-20)

STONE, STONE2, GROOVE, IVY = "#8a8e93", "#9da0a3", "#55595e", "#2f8f3a"


def maze_door(k, opts=(), hm=None):
    """One leaf of the great gate, 7.4 wide (x) x 2 thick (y) x 36 tall (slides sideways to shut).
    2026-12-28 (hand_on_the_wall): built with the maze sets' own kit (render/maze_kit.py) so it is the same stone as
    the gate's pillars and arch (brick texture, pale cap, moss foot, damp band), and still reads as a GATE: three heavy
    iron bands with big rivets on both faces, an iron edge strip down each side (where the leaves meet), a big iron
    ring handle on each face and some ivy. Same footprint as before (propinfo size 7.4 x 2 x 36).
    "maze_door:overgrown" = the overgrown halls' weathered stone. ":s<N>" = another ivy layout (the two leaves).
    ":v2" = the v2 maze sets' stone and coping colour (look key "v2": true, render/maze_kit.py); same footprint."""
    import maze_kit as M
    over = "overgrown" in opts
    seed = next((int(o[1:]) for o in opts if re.fullmatch(r"s\d+", o)), 3)
    rng = random.Random(seed)
    m = M.materials({"overgrown": over, "v2": "v2" in opts})
    W, D, Hh = 7.4, 2.0, M.H
    B = M.Batch("maze_door")
    B.box((0, 0, Hh / 2), (W, D, Hh), m["stone"])
    B.box((0, 0, Hh + 0.4), (W + 0.4, D + 0.6, 0.8), m["cap"])                     # cap stone
    B.box((0, 0, 0.6), (W + 0.3, D + 0.5, 1.2), m["moss"])                          # moss foot
    B.box((0, 0, 2.2), (W + 0.1, D + 0.2, 2.0), m["grime"])                         # damp band
    for z in (6.0, 18.0, 30.0):                                                     # iron bands, round the leaf
        B.box((0, 0, z), (W + 0.1, D + 0.5, 1.3), m["iron"])                       # (+0.05 a side: shut, the
    for sx in (-1, 1):                                                              # leaves overlap ~0.2 already)
        B.box((sx * (W / 2 - 0.15), 0, Hh / 2), (0.4, D + 0.4, Hh - 0.2), m["iron"])   # iron edge strips
    for face in (1, -1):
        for _ in range(2):                                                          # ivy curtains from the cap
            x, L, w = rng.uniform(-2.2, 2.2), rng.uniform(7, 16), rng.uniform(1.4, 2.4)
            B.box((x, face * (D / 2 + 0.4), Hh - L / 2), (w, 0.3, L), m["ivy"] if rng.random() < 0.6 else m["ivy2"])
            for _k in range(3):
                B.box((x + rng.uniform(-w / 2, w / 2), face * (D / 2 + 0.55), Hh - rng.uniform(0, L)),
                      (1.0, 0.45, 1.0), m["ivy2"])
    for ob in B.build():
        ob.parent = k.root
    for face in (1, -1):
        y = face * (D / 2 + 0.3)
        for z in (6.0, 18.0, 30.0):                                                 # rivets on the bands
            for x in (-2.6, 0.0, 2.6):
                k.sphere(0.48, (x, y, z), "#2b2f36", rough=0.4)
        k.torus(1.5, 0.28, (0.0, face * (D / 2 + 0.55), 10.4), "#2b2f36", rot=(90, 0, 0), seg=24, ring=8,
                rough=0.35)                                                         # ring handle
        k.box((1.1, 0.5, 1.1), (0.0, face * (D / 2 + 0.35), 11.9), "#3a3f47", rough=0.4, bevel=0.08)   # its mount


def maze_slab(k, opts=(), hm=None):
    """A moving maze wall segment, 16 long (x) x 3 thick (y) x 36 tall (slides across a hall at night).
    2026-12-28 (hand_on_the_wall): built with the maze sets' own kit (render/maze_kit.py) so it IS a piece of the hall
    walls: the same brick-textured stone, pale cap, moss foot, damp band and ivy curtains on both long faces.
    "maze_slab:overgrown" matches the overgrown halls (look "overgrown": true): their weathered stone, thick ivy
    curtains with leafy clumps, loose vines, creepers and moss patches, but none of the walls' foot bushes (they would
    poke ~2 studs out of a sliding slab). ":s<N>" = another random ivy layout (two slabs in one shot needn't match).
    Its texture is in object space, so the bricks travel with the slab.
    ":v2" = the v2 maze sets' walls (look key "v2": true): their stone, chunky coping (17 x 4 at z 36..37), string
    courses (+0.12 a side) and flush stonework (<= 0.12); the 16 x 3 x 36 body is unchanged."""
    import maze_kit as M
    over = "overgrown" in opts
    seed = next((int(o[1:]) for o in opts if re.fullmatch(r"s\d+", o)), 7)
    rng = random.Random(seed)
    m = M.materials({"overgrown": over, "v2": "v2" in opts})
    B = M.Batch("maze_slab")
    M.wall(B, m, -8.0, -1.5, 8.0, 1.5)
    if m["v2"]:
        M.wall_faces(B, m, -8.0, -1.5, 8.0, 1.5, seed=seed * 31 + 5, dense=0.8)
    for face in (1, -1):
        if not over:
            M.ivy(B, m, rng, -8.0, 8.0, face * 1.5, M.H, face, n=2)
            continue
        F = (0.0, face * 1.5, float(face), 0.0, 0.0, float(face))          # u along x, n out of this face
        leaves = (m["leaf1"], m["leaf2"], m["leaf3"])
        for _ in range(3):                                                   # ivy curtains from the cap
            u, ln, w = rng.uniform(-6.5, 6.5), rng.uniform(9, 30), rng.uniform(2.0, 4.5)
            M.fbox(B, F, u, 0.2, M.H - ln / 2, w, 0.4, ln, rng.choice(leaves))
            for _k in range(int(ln / 2.2)):
                sz = rng.uniform(0.7, 1.6)
                M.fbox(B, F, u + rng.uniform(-w / 2, w / 2), 0.45, M.H - rng.uniform(0, ln), sz, sz * 0.8, sz,
                       rng.choice(leaves), ang=rng.uniform(0, 45))
            for _k in range(rng.randint(1, 3)):
                vl = rng.uniform(2, 6)
                M.fbox(B, F, u + rng.uniform(-w / 2, w / 2), 0.35, M.H - ln - vl / 2 + 0.5, 0.22, 0.22, vl,
                       m["vine"], ang=rng.uniform(-6, 6))
        u, z, ang = rng.uniform(-6, 6), 0.5, rng.uniform(-20, 20)             # one creeper from the foot
        for _k in range(rng.randint(4, 7)):
            seg = rng.uniform(1.6, 2.8)
            M.fbox(B, F, u, 0.18, z + seg / 2, 0.25, 0.25, seg, m["vine"], ang=ang)
            if rng.random() < 0.7:
                lf = rng.uniform(0.5, 0.9)
                M.fbox(B, F, u + rng.uniform(-0.4, 0.4), 0.35, z + seg / 2, lf, 0.3, lf, rng.choice(leaves), ang=45)
            u -= math.sin(math.radians(ang)) * seg
            z += math.cos(math.radians(ang)) * seg
            ang = max(-30, min(30, ang + rng.uniform(-20, 20)))
        for _ in range(2):                                                   # moss patches on the stone
            M.fbox(B, F, rng.uniform(-6, 6), 0.06, rng.uniform(3, 20), rng.uniform(1.5, 3.5), 0.12,
                   rng.uniform(1.0, 2.4), m["mosspatch"])
    for ob in B.build():
        ob.parent = k.root


def door_leaf(k):
    """The tiny door's wooden leaf, hinged at x = 0 and extending to +x (swing it with path yaw)."""
    k.box((3.5, 0.3, 5.5), (1.8, 0, 2.75), "#7c4a24", rough=0.7, bevel=0.06)
    for z in (1.0, 4.4):
        k.box((3.6, 0.42, 0.35), (1.8, 0, z), "#3a3f47", rough=0.45, bevel=0.04)
    k.sphere(0.2, (3.1, 0.28, 2.7), "#facc15", rough=0.3)


def statue_broken(k):
    """A broken stone statue on a pedestal: legs and half a torso standing, the head on the ground."""
    k.box((4.0, 4.0, 2.4), (0, 0, 1.2), STONE2, rough=0.9, bevel=0.15)
    k.box((4.4, 4.4, 0.4), (0, 0, 2.5), STONE, rough=0.9, bevel=0.1)
    for x in (-0.6, 0.6):
        k.box((1.0, 1.0, 3.0), (x, 0, 4.2), STONE2, rough=0.9, bevel=0.1)
    k.box((2.4, 1.2, 2.0), (0, 0, 6.6), STONE2, rough=0.9, bevel=0.1)
    k.box((1.2, 1.1, 0.8), (-0.4, 0.1, 7.9), STONE2, rot=(0, 25, 10), rough=0.9, bevel=0.1)
    k.box((1.0, 1.0, 1.0), (1.5, 0.2, 3.2), STONE2, rot=(30, 10, 0), rough=0.9, bevel=0.1)
    k.box((1.6, 1.6, 1.6), (2.6, 2.0, 0.8), STONE2, rot=(15, 0, 35), rough=0.9, bevel=0.2)
    for x in (2.3, 2.9):
        k.box((0.3, 0.1, 0.3), (x, 2.75, 1.05), "#3b3f45", rot=(15, 0, 35), rough=0.9, bevel=0.0)
    k.box((1.5, 0.35, 6.0), (-1.4, 2.0, 4.0), IVY, rough=0.9, bevel=0.05)


def puddle(k):
    """A dark, shiny puddle with two ripple rings (the stomps make it ripple)."""
    k.cyl(2.2, 0.05, (0, 0, 0.04), "#1e3a5f", rough=0.05, bevel=0.0, sides=28)
    k.cyl(1.4, 0.06, (0.4, -0.5, 0.045), "#27507d", rough=0.04, bevel=0.0, sides=24)
    k.torus(1.0, 0.05, (0.3, 0.2, 0.08), "#9cc3e6", rough=0.1)
    k.torus(1.6, 0.04, (0.3, 0.2, 0.08), "#7ea7cf", rough=0.1)


def fallen_slab(k):
    """A big wall slab fallen against the wall behind it (-y), leaving a low gap underneath to hide in."""
    k.box((9.0, 1.6, 9.5), (0, -1.8, 3.6), STONE, rot=(-48, 0, 0), rough=0.9, bevel=0.12)
    for (x, y, sz) in ((-4.0, 1.2, 1.2), (4.2, 0.8, 1.0), (3.4, 2.0, 0.7), (-3.0, 2.1, 0.6)):
        k.box((sz, sz, sz), (x, y, sz / 2), STONE2, rot=(0, 0, 25), rough=0.9, bevel=0.1)
    k.box((2.0, 0.4, 5.0), (-2.5, -0.2, 6.0), IVY, rot=(-48, 0, 0), rough=0.9, bevel=0.05)


def _maze_lines(k, w, h, y, z0, color="#3b2f2f", seed=3):
    r = random.Random(seed)
    for i in range(7):
        horiz = r.random() < 0.5
        L = r.uniform(0.25, 0.7) * (w if horiz else h)
        x, z = r.uniform(-w / 2 + 0.1, w / 2 - 0.1), r.uniform(z0 - h / 2 + 0.1, z0 + h / 2 - 0.1)
        sx, sz = (L, 0.05) if horiz else (0.05, L)
        x = max(-w / 2 + sx / 2, min(w / 2 - sx / 2, x))
        z = max(z0 - h / 2 + sz / 2, min(z0 + h / 2 - sz / 2, z))
        k.box((sx, 0.02, sz), (x, y, z), color, rough=0.8, bevel=0.0)


MAP_INK, MAP_RED, MAP_PAPER = "#2b1f1a", "#dc2626", "#f3e3bf"
# the maze walls drawn on the map, in reader coords (u = the reader's right, v = up, from the sheet's centre):
# (u0, v0, u1, v1), axis-aligned. The red route runs up the middle corridor, then turns LEFT once.
_MAP_WALLS = ((-0.68, -0.52, 0.68, -0.52), (-0.68, 0.30, 0.68, 0.30), (-0.68, -0.52, -0.68, 0.30),
              (0.68, -0.52, 0.68, 0.30), (-0.28, -0.52, -0.28, -0.12), (0.08, -0.52, 0.08, 0.15),
              (-0.68, 0.15, -0.28, 0.15), (-0.28, 0.15, -0.28, 0.30), (0.35, -0.30, 0.68, -0.30),
              (0.35, -0.10, 0.35, 0.30), (-0.50, -0.30, -0.28, -0.30), (0.08, 0.15, 0.20, 0.15),
              (0.50, 0.05, 0.68, 0.05))
_MAP_ROUTE = ((-0.10, -0.46), (-0.10, 0.03), (-0.58, 0.03))        # start at the gate, up, then a left turn


def _map_face(k, piv, s, y, z0):
    """One readable face of map_paper. s = +1: the face toward +y (its reader stands at +y, so their right is -x);
    s = -1: the face toward -y. Everything is parented to piv (the flip pivot)."""
    import sets_school

    def X(u):
        return -s * u

    parts = []
    for (u0, v0, u1, v1) in _MAP_WALLS:                                           # the maze, ink lines
        sx, sz = (abs(u1 - u0) + 0.045, 0.045) if v0 == v1 else (0.045, abs(v1 - v0) + 0.045)
        parts.append(k.box((sx, 0.012, sz), (X((u0 + u1) / 2), y, z0 + (v0 + v1) / 2), MAP_INK, rough=0.8,
                           bevel=0.0))
    for (a, b) in zip(_MAP_ROUTE, _MAP_ROUTE[1:]):                                # the red route, thick
        (u0, v0), (u1, v1) = a, b
        sx, sz = (abs(u1 - u0) + 0.09, 0.09) if v0 == v1 else (0.09, abs(v1 - v0) + 0.09)
        parts.append(k.box((sx, 0.016, sz), (X((u0 + u1) / 2), y + s * 0.003, z0 + (v0 + v1) / 2), MAP_RED,
                           rough=0.6, bevel=0.0))
    u, v = _MAP_ROUTE[0]                                                          # start: a red dot at the gate
    parts.append(k.cyl(0.08, 0.02, (X(u), y + s * 0.005, z0 + v), MAP_RED, rot=(90, 0, 0), sides=16, bevel=0.0))
    u, v = _MAP_ROUTE[-1]                                                         # the end: a red X
    for a in (45, -45):
        parts.append(k.box((0.24, 0.018, 0.07), (X(u - 0.05), y + s * 0.005, z0 + v), MAP_RED, rot=(0, a, 0),
                           rough=0.6, bevel=0.0))
    au = 0.56                                                                     # the big N arrow, top right
    parts.append(k.box((0.06, 0.014, 0.30), (X(au), y, z0 + 0.20), MAP_INK, bevel=0.0))
    for a in (35, -35):                                                           # the head: a "^" over the shaft
        parts.append(k.box((0.06, 0.014, 0.17), (X(au) + (0.045 if a > 0 else -0.045), y, z0 + 0.30), MAP_INK,
                           rot=(0, -a, 0), bevel=0.0))
    rot = (math.radians(90), 0, math.radians(180)) if s > 0 else (math.radians(90), 0, 0)
    n = sets_school.center_caps(sets_school.text("N", (X(au), y + s * 0.01, z0 + 0.46), 0.17, MAP_INK,
                                                 rot=rot, extrude=0.008))
    title = sets_school.center_caps(sets_school.text("GARY'S MAP", (X(-0.14), y + s * 0.01, z0 + 0.44), 0.15,
                                                     MAP_INK, rot=rot, extrude=0.008))
    for o in parts + [n, title]:
        o.parent = piv


def map_paper(k, opts=(), hm=None):
    """A hand-drawn paper map of the maze, 1.5 wide x 1.15 tall (held up in the fist, its plane = xz, centre z 0.58).
    Default: the original sheet (random ink lines, no words). "map_paper:v2" (2026-12-28, hand_on_the_wall): readable
    at phone size, the same art on BOTH faces (each reads the right way from its own side, so an over-the-shoulder
    insert works too): the title "GARY'S MAP", a big N arrow top right, the maze in ink and a thick red route from a
    red dot at the gate, up, then one LEFT turn to a red X.
    "map_paper:v2:upside" = that sheet turned upside down (N arrow pointing down, the title upside down): Leo's."""
    z0 = 0.58
    k.box((1.5, 0.04, 1.15), (0, 0, z0), MAP_PAPER, rough=0.85, bevel=0.0)
    if "v2" not in opts:
        _maze_lines(k, 1.4, 1.05, 0.03, z0)
        return
    piv = _empty(k, "map_flip")
    _map_face(k, piv, 1, 0.026, z0)
    _map_face(k, piv, -1, -0.026, z0)
    if "upside" in opts:                    # half a turn about the sheet's normal (y), around its centre
        piv.rotation_euler = (0, math.pi, 0)
        piv.location = (0, 0, 2 * z0)


def map_stack(k):
    """A tall wobbly stack of paper maps (stack several to reach a ceiling)."""
    r = random.Random(9)
    z = 0.0
    while z < 9.6:
        t = r.uniform(0.25, 0.6)
        k.box((2.4, 1.8, t), (r.uniform(-0.15, 0.15), r.uniform(-0.12, 0.12), z + t / 2),
              r.choice(("#f3e3bf", "#efe0bb", "#f8ecd0", "#e9d6aa")), rot=(0, 0, r.uniform(-6, 6)), rough=0.9, bevel=0.0)
        z += t
    k.box((2.0, 0.02, 1.4), (0.1, 0.92, 9.0), "#f3e3bf", rot=(70, 0, 8), rough=0.9, bevel=0.0)


def map_pile(k):
    """Maps spread on a desk, the same corner circled in red on every one (top at z ~0.3)."""
    r = random.Random(4)
    for i in range(6):
        x, y = r.uniform(-1.1, 1.1), r.uniform(-0.6, 0.6)
        k.box((1.5, 1.15, 0.04), (x, y, 0.05 + i * 0.045), "#f3e3bf", rot=(0, 0, r.uniform(-20, 20)), rough=0.9, bevel=0.0)
        k.torus(0.18, 0.025, (x + 0.45, y - 0.3, 0.09 + i * 0.045), "#dc2626", rough=0.6)


def pizza_box_open(k):
    """An open pizza box, lid up, completely empty except crumbs."""
    k.box((2.4, 2.4, 0.3), (0, 0, 0.15), "#d4a373", rough=0.8)
    k.box((2.2, 2.2, 0.04), (0, 0, 0.31), "#c08a5a", rough=0.85, bevel=0.0)
    k.box((2.4, 0.06, 2.4), (0, -1.2, 1.3), "#d4a373", rot=(-15, 0, 0), rough=0.8)
    k.box((1.2, 0.07, 0.5), (0, -1.22, 1.6), "#dc2626", rot=(-15, 0, 0), rough=0.8)
    for (x, y) in ((0.3, 0.2), (-0.5, -0.1), (0.1, -0.6)):
        k.box((0.12, 0.12, 0.06), (x, y, 0.35), "#b45309", rough=0.9, bevel=0.0)


def finish_ribbon(k):
    """Two posts with a finish banner on top and a ribbon across (race finish line)."""
    for x in (-4.0, 4.0):
        k.box((0.35, 0.35, 4.6), (x, 0, 2.3), "#f8fafc", rough=0.5, bevel=0.05)
    k.box((8.4, 0.2, 1.0), (0, 0, 4.3), "#16a34a", rough=0.6, bevel=0.05)
    k.box((8.0, 0.06, 0.14), (0, 0, 2.7), "#ef4444", rough=0.6, bevel=0.0)
    for x in range(-3, 4):
        k.box((0.45, 0.22, 0.45), (x * 1.1, 0.02, 4.3), "#111827" if x % 2 else "#ffffff", rough=0.6, bevel=0.0)


# ------------------------------------------------------------------ money (2026-12-23, from mo10salih-ops's fork)

def cash(k):
    """A fanned stack of green dollar bills (hand)."""
    for i, a in enumerate((-14, 0, 14)):
        k.box((1.7, 0.03, 0.85), (0.0, -0.04 * i, 0.5), "#4ade80" if i % 2 else "#22c55e", rot=(0, a, 0), bevel=0.01)
    k.box((0.6, 0.05, 0.6), (0, 0.04, 0.5), "#166534", bevel=0.0)          # middle bill's seal
    k.box((0.24, 0.12, 0.9), (0, -0.04, 0.5), "#fde68a", bevel=0.0)        # paper band


def money_pile(k):
    """Bills scattered on the ground with two banded stacks (floor)."""
    rng = random.Random(7)
    for _ in range(14):
        k.box((0.9, 0.45, 0.03), (rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), 0.02 + rng.uniform(0, 0.04)),
              rng.choice(("#22c55e", "#4ade80", "#16a34a")), rot=(0, 0, rng.uniform(0, 180)), bevel=0.0)
    for (x, y, h) in ((-0.4, 0.2, 0.35), (0.5, -0.3, 0.25)):
        k.box((0.9, 0.45, h), (x, y, h / 2 + 0.05), "#22c55e", bevel=0.02)
        k.box((0.18, 0.47, h + 0.01), (x, y, h / 2 + 0.05), "#fde68a", bevel=0.0)


# ------------------------------------------------------------------ party and park props (2026-12-23, from
# davidhagan3211-stack's fork)

def balloon_bunch(k):
    """Five party balloons on strings joined at a knot at z 0 (the hand end); they bob above."""
    cols = ("#ef4444", "#3b82f6", "#facc15", "#22c55e", "#f472b6")
    spots = ((0.0, 0.0, 5.6), (-0.9, 0.2, 5.0), (0.9, -0.1, 5.1), (-0.4, -0.3, 4.3), (0.5, 0.3, 4.4))
    for c, (x, y, z) in zip(cols, spots):
        k.sphere(0.55, (x, y, z), c, scale=(1, 1, 1.25), rough=0.25)
        k.box((0.1, 0.1, 0.12), (x, y, z - 0.72), c, rough=0.4, bevel=0.0)
        k.box((0.04, 0.04, z - 0.75), (x * 0.5, y * 0.5, (z - 0.75) / 2), "#f8fafc", rough=0.6, bevel=0.0)


def _balloon(k, color):
    k.sphere(0.8, (0, 0, 4.2), color, scale=(1, 1, 1.25), rough=0.25)
    k.box((0.14, 0.14, 0.16), (0, 0, 3.1), color, rough=0.4, bevel=0.0)
    k.box((0.05, 0.05, 3.1), (0, 0, 1.55), "#f8fafc", rough=0.6, bevel=0.0)


def balloon(k):
    """One red party balloon on its string (string end at z 0)."""
    _balloon(k, "#ef4444")


def balloon_yellow(k):
    """One yellow party balloon on its string (string end at z 0)."""
    _balloon(k, "#facc15")


def cake(k):
    """A party cake on a gold stand with five lit candles (birthday_cake is the plain pink one)."""
    k.cyl(1.7, 0.9, (0, 0, 0.45), "#fde68a", sides=28, bevel=0.04)
    k.cyl(1.2, 0.8, (0, 0, 1.3), "#f9a8d4", sides=28, bevel=0.04)
    k.cyl(1.25, 0.2, (0, 0, 1.75), "#f8fafc", sides=28, bevel=0.02)
    for i in range(5):
        a = 2 * math.pi * i / 5
        k.box((0.14, 0.14, 0.7), (0.6 * math.cos(a), 0.6 * math.sin(a), 2.2), ("#3b82f6", "#ef4444")[i % 2], bevel=0.0)
        k.sphere(0.13, (0.6 * math.cos(a), 0.6 * math.sin(a), 2.65), "#fff3a0", scale=(1, 1, 1.5), emit=4.0)


def scissors(k):
    """Big cartoon scissors (hand; 3x the fork's, so they read in a hand and on the floor): blades along +y."""
    k.box((0.3, 2.7, 0.09), (0.15, 1.5, 0.18), "#e5e7eb", rot=(0, 0, 8), rough=0.2, bevel=0.03)        # blades
    k.box((0.3, 2.7, 0.09), (-0.15, 1.5, 0.18), "#cbd5e1", rot=(0, 0, -8), rough=0.2, bevel=0.03)
    k.cyl(0.09, 0.14, (0, 0.2, 0.2), "#64748b", sides=12, bevel=0.0)                                   # pivot
    k.torus(0.48, 0.12, (0.48, -0.75, 0.18), "#ef4444", seg=16, ring=8)                                 # red handles
    k.torus(0.48, 0.12, (-0.48, -0.75, 0.18), "#ef4444", seg=16, ring=8)


def fence_panel(k):
    """One section of a white picket fence (made to be smashed and thrown about)."""
    for x in (-1.6, -0.8, 0.0, 0.8, 1.6):
        k.box((0.4, 0.2, 2.8), (x, 0.0, 1.4), "#f8fafc", bevel=0.08)
        k.cyl(0.28, 0.35, (x, 0.0, 2.95), "#f8fafc", r2=0.01, sides=4, bevel=0.0)
    for z in (0.8, 2.1):
        k.box((4.0, 0.16, 0.28), (0.0, -0.1, z), "#e2e8f0", bevel=0.04)


def balcony(k):
    """A railed balcony on two posts; its floor is 6 studs up (railing at +y). Stand it against a wall."""
    for x in (-2.4, 2.4):
        k.box((0.6, 0.6, 5.6), (x, -0.8, 2.8), "#cbd5e1", bevel=0.1)
    k.box((6.0, 3.0, 0.5), (0, 0, 5.75), "#e2e8f0", bevel=0.12)
    for x in (-2.8, -1.9, -0.95, 0.0, 0.95, 1.9, 2.8):
        k.box((0.18, 0.18, 1.4), (x, 1.35, 6.7), "#334155", bevel=0.04)
    k.box((6.0, 0.3, 0.25), (0, 1.35, 7.45), "#334155", bevel=0.06)


def toy_car(k):
    """A chunky blue kid-sized car (about a kid's height; front = +y)."""
    k.box((3.4, 6.0, 1.4), (0, 0, 1.3), "#2563eb", bevel=0.4)
    k.box((3.0, 3.0, 1.3), (0, -0.3, 2.55), "#bfdbfe", bevel=0.4)
    for x in (-1.7, 1.7):
        for y in (-2.0, 2.0):
            k.cyl(0.75, 0.6, (x, y, 0.75), "#111827", rot=(0, 90, 0), sides=16)


def park_bench(k):
    """An orange wooden park bench, back at -y (sit on it facing +y)."""
    for x in (-2.2, 2.2):
        k.box((0.35, 1.4, 1.5), (x, 0, 0.75), "#334155")
    k.box((5.2, 1.6, 0.3), (0, 0, 1.6), "#b45309", bevel=0.08)
    k.box((5.2, 0.3, 1.4), (0, -0.8, 2.6), "#b45309", bevel=0.08)


# ------------------------------------------------------------------ props from noahchowdhury963-hue's fork (2026-12-23)

def pizza_box_closed(k):     # closed box for carrying (lid shut, red logo on top)
    k.box((2.4, 2.4, 0.42), (0, 0, 0.21), "#d4a373", rough=0.8, bevel=0.03)
    k.box((2.42, 2.42, 0.06), (0, 0, 0.44), "#c8945f", rough=0.8)
    k.box((1.3, 0.55, 0.03), (0, 0.2, 0.48), "#dc2626", rough=0.7)
    k.box((0.7, 0.18, 0.03), (0, -0.35, 0.48), "#dc2626", rough=0.7)


def clock_face(k):
    """A town-clock face, radius 1, centre at z = 1, facing +y: cream dial, iron rim, 12 bold ticks (bigger at
    12/3/6/9). Scale it up (a tower clock is ~5). Hands are separate props (clock_hand)."""
    k.cyl(1.0, 0.3, (0, -0.15, 1.0), "#fdf6e3", rot=(90, 0, 0), sides=40, rough=0.6)
    k.torus(1.0, 0.07, (0, 0.02, 1.0), "#2b2b33", rot=(90, 0, 0), seg=40, ring=8, rough=0.4)
    k.cyl(1.12, 0.22, (0, -0.25, 1.0), "#b7863a", rot=(90, 0, 0), sides=40, rough=0.45)     # gold bezel behind
    for i in range(12):
        ph = math.radians(i * 30)
        big = i % 3 == 0
        r = 0.8 if big else 0.84
        k.box((0.07 if not big else 0.11, 0.04, 0.2 if big else 0.12),
              (-math.sin(ph) * r, 0.02, 1.0 + math.cos(ph) * r), "#1f2937", rot=(0, -i * 30, 0), bevel=0.0)
    for i in range(60):
        if i % 5:
            ph = math.radians(i * 6)
            k.box((0.025, 0.03, 0.05), (-math.sin(ph) * 0.9, 0.02, 1.0 + math.cos(ph) * 0.9), "#475569",
                  rot=(0, -i * 6, 0), bevel=0.0)


def clock_hand(k):
    """A clock hand, pivot at the origin, pointing up local +z (length 1), flat in local y. Place it with yaw 90
    on a face that looks toward +y: then path pitch = -(clock angle), e.g. minute 40 -> pitch 120."""
    k.box((0.06, 0.09, 1.0), (0, 0, 0.38), "#1f2937", rough=0.35, bevel=0.01)
    k.box((0.06, 0.16, 0.16), (0, 0, 0.88), "#1f2937", rot=(45, 0, 0), rough=0.35, bevel=0.0)
    k.cyl(0.09, 0.1, (0.06, 0, 0), "#b7863a", rot=(0, 90, 0), rough=0.35)


def birdseed(k):
    """A paper sack of birdseed, top rolled open, seeds spilling (held in the fist)."""
    k.box((0.8, 0.5, 1.0), (0, 0, 0.5), "#d6b98c", rough=0.9, bevel=0.05)
    k.box((0.82, 0.52, 0.12), (0, 0, 1.0), "#c4a574", rough=0.9, bevel=0.03)
    k.box((0.5, 0.02, 0.35), (0, 0.26, 0.55), "#16a34a", rough=0.7, bevel=0.0)
    for (x, y) in ((-0.2, 0.05), (0.1, -0.1), (0.25, 0.12), (-0.05, 0.15)):
        k.box((0.08, 0.08, 0.06), (x, y, 1.05), "#e8c26a", rough=0.8, bevel=0.0)


def stopwatch(k):
    """A chunky stopwatch (held up to look at)."""
    k.cyl(0.32, 0.14, (0, 0, 0.35), "#e5e7eb", rot=(90, 0, 0), rough=0.3)
    k.cyl(0.26, 0.02, (0, 0.08, 0.35), "#ffffff", rot=(90, 0, 0), rough=0.4)
    k.box((0.03, 0.02, 0.2), (0, 0.1, 0.43), "#dc2626", bevel=0.0)
    k.box((0.12, 0.12, 0.1), (0, 0, 0.72), "#9ca3af", bevel=0.02)


def backpack(k):
    """A school backpack lying on its back (a trip hazard)."""
    k.box((1.4, 1.8, 0.7), (0, 0, 0.35), "#2563eb", rough=0.7, bevel=0.15)
    k.box((1.0, 0.8, 0.3), (0, 0.4, 0.75), "#1d4ed8", rough=0.7, bevel=0.1)
    for x in (-0.45, 0.45):
        k.box((0.18, 1.4, 0.08), (x, -0.1, 0.03), "#111827", rough=0.8, bevel=0.0)


def duck_night_light(k):
    """A little glowing duck night-light on a round base (glows in the dark)."""
    k.cyl(0.42, 0.14, (0, 0, 0.07), "#f8fafc", rough=0.5)
    k.sphere(0.36, (0, 0, 0.42), "#ffe066", scale=(1.25, 0.95, 0.85), emit=3.2)        # body
    k.sphere(0.24, (0.28, 0, 0.78), "#ffe066", emit=3.2)                               # head
    k.box((0.2, 0.16, 0.08), (0.52, 0, 0.74), "#fb923c", emit=1.2, bevel=0.02)         # beak
    k.sphere(0.045, (0.42, 0.13, 0.84), "#111111")
    k.sphere(0.045, (0.42, -0.13, 0.84), "#111111")
    k.sphere(0.13, (-0.38, 0, 0.56), "#ffe066", scale=(1.0, 0.7, 0.6), emit=3.2)       # tail


def sky_lights(k):
    """The ending sky: hundreds of small promise lights drifting over the town (place it at the town centre)."""
    import random as _r
    rng = _r.Random(7)
    cols = ("#ffe08a", "#ffd166", "#fff1b8", "#ffc46b", "#fde68a")
    for i in range(170):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(6, 75) ** 0.9
        x, y = math.cos(a) * r, -abs(math.sin(a)) * r * 1.2 - 4
        z = rng.uniform(0, 38)                 # placed 14 studs up: spheres from z 14 to 52
        k.sphere(rng.uniform(0.22, 0.5), (x, y, z), rng.choice(cols), emit=rng.uniform(5, 9))


def promise_poster(k):
    """A notice board on two posts with the mayor's poster: FIND A HIDDEN LIGHT / WIN A YEAR OF FREE PIZZA."""
    import sets_school as SS
    wood = "#8b5a2b"
    for x in (-2.3, 2.3):
        k.box((0.35, 0.35, 6.4), (x, 0, 3.2), wood, rough=0.8)
    k.box((5.4, 0.3, 4.4), (0, 0, 4.4), "#6b4423", rough=0.8)                       # board
    k.box((4.6, 0.08, 3.8), (0, 0.2, 4.4), "#fff7e0", rough=0.9, bevel=0.0)          # paper
    k.box((4.6, 0.1, 0.55), (0, 0.22, 6.0), "#dc2626", rough=0.7, bevel=0.0)         # red header bar
    k.sphere(0.42, (-1.3, 0.3, 4.55), "#ffd34d", emit=3.0)                            # a drawn light
    k.cyl(0.62, 0.06, (1.35, 0.27, 4.55), "#f59e0b", rot=(90, 0, 0), bevel=0.0)      # pizza
    k.cyl(0.52, 0.06, (1.35, 0.3, 4.55), "#fbbf24", rot=(90, 0, 0), bevel=0.0)
    for (dx, dz) in ((-0.2, 0.15), (0.2, -0.1), (0.05, 0.3), (-0.15, -0.25)):
        k.cyl(0.09, 0.05, (1.35 + dx, 0.34, 4.55 + dz), "#b91c1c", rot=(90, 0, 0), bevel=0.0)
    for body, z, size, col in (("WANTED", 6.0, 0.42, "#ffffff"), ("FIND A HIDDEN LIGHT", 5.35, 0.36, "#1f2937"),
                               ("WIN A YEAR OF", 3.45, 0.34, "#1f2937"), ("FREE PIZZA!", 2.95, 0.46, "#dc2626")):
        t = SS.text(body, (0, 0.31, z), size, col, rot=(math.radians(90), 0, math.radians(180)), extrude=0.02)
        t.parent = k.root


# ------------------------------------------------------------------ fire kit (2026-12-23, from noahchowdhury963-hue's fork)
# Chunky low-poly cartoon flames: faceted glowing tongues that stretch, squash and turn every frame (FLICKERS, driven by
# blender_render), soft glow planes that face the camera (BILLBOARDS) and a warm point light. Used by the fire props
# below and by the plan verb "fire" (a flame in the hand / a whole body on fire).
BILLBOARDS = []        # glow planes: blender_render points each one at the camera
FLICKERS = []          # (object, base_scale, phase): wobbled every frame by blender_render's _fire_time
FIRE_COLS = {
    "orange": ("#f25a1c", "#ff9d24", "#ffe14d"),
    "blue": ("#2f63ff", "#58a8ff", "#bdf0ff"),
}
_FIRE_MATS = {}


def _fm(N, L, op, a, b=None, clamp=False):
    n = N.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


def lowpoly_mat(hexcol):
    """Flat-coloured glowing facets: each flat side gets its own shade, so the low-poly shape reads."""
    if hexcol in _FIRE_MATS:
        return _FIRE_MATS[hexcol]
    m = bpy.data.materials.new("lpfire_" + hexcol)
    m.use_nodes = True
    m["no_haze"] = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    shade = _fm(N, L, "SUBTRACT", 1.0, _fm(N, L, "MULTIPLY", lw.outputs["Facing"], 0.42))
    rgb = N.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = S.hexcol(hexcol)
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    L.new(rgb.outputs[0], mul.inputs[0])
    L.new(shade, mul.inputs["Scale"])
    em = N.new("ShaderNodeEmission")
    L.new(mul.outputs[0], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.25
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])
    _FIRE_MATS[hexcol] = m
    return m


def _lp_tongue(bm, rng, cx, cy, rad, hgt, slot, sides=5):
    """One chunky low-poly flame tongue (a faceted teardrop) added to bm, base at (cx, cy, 0)."""
    prof = ((0.0, 0.62), (0.24, 1.0), (0.52, 0.68), (0.78, 0.3))
    lean = (rng.uniform(-0.25, 0.25) * rad, rng.uniform(-0.25, 0.25) * rad)
    rot0 = rng.uniform(0, 6.28)
    rings = []
    for j, (t, rf) in enumerate(prof):
        ring = []
        for i in range(sides):
            a = rot0 + 2 * math.pi * i / sides + j * 0.45
            r = rad * rf * rng.uniform(0.85, 1.12)
            ring.append(bm.verts.new((cx + math.cos(a) * r + lean[0] * t, cy + math.sin(a) * r + lean[1] * t,
                                      hgt * t)))
        rings.append(ring)
    tip = bm.verts.new((cx + lean[0] * 1.4, cy + lean[1] * 1.4, hgt))
    bot = bm.verts.new((cx, cy, 0.0))
    fs = [bm.faces.new([bot, rings[0][(i + 1) % sides], rings[0][i]]) for i in range(sides)]
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]
        for i in range(sides):
            fs.append(bm.faces.new([a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]]))
    top = rings[-1]
    fs += [bm.faces.new([top[i], top[(i + 1) % sides], tip]) for i in range(sides)]
    for f in fs:
        f.material_index = slot
        f.smooth = False


def lowpoly_flame(name, color, seed, parent, loc, w, h):
    """A chunky low-poly 3D flame w wide and h tall, base at loc: a big outer tongue, orange ones round it, yellow
    ones low in front of the base (visible from any side). Flickers and slowly turns (FLICKERS)."""
    rng = random.Random(int(seed * 100) + len(FLICKERS) * 7)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    _lp_tongue(bm, rng, 0, 0, 0.62, 1.0, 0)
    for i in range(3):
        a = rng.uniform(0, 6.28) / 3 + 2.09 * i
        _lp_tongue(bm, rng, math.cos(a) * 0.42, math.sin(a) * 0.42, 0.4, rng.uniform(0.55, 0.72), 1)
    for i in range(4):
        a = rng.uniform(0, 1.5) + 1.57 * i
        _lp_tongue(bm, rng, math.cos(a) * 0.62, math.sin(a) * 0.62, 0.26, rng.uniform(0.3, 0.42), 2, sides=4)
    bm.to_mesh(me)
    bm.free()
    for c in FIRE_COLS[color]:
        me.materials.append(lowpoly_mat(c))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    base = (w * 0.45, w * 0.45, h * 0.9)
    ob.scale = base
    ob.visible_shadow = False
    FLICKERS.append((ob, base, rng.uniform(0, 6.28)))
    return ob


def flame_material(color="orange", seed=0.0, gain=3.6):
    """A low-poly flame spec for flame_plane (gain is unused; kept so the calls read the same as the fork's)."""
    return ("lowpoly", color, seed)


def glow_material(color="orange", gain=1.0):
    """Soft round light haze (camera-facing plane, additive) around a fire."""
    key = ("glow", color, gain)
    if key in _FIRE_MATS:
        return _FIRE_MATS[key]
    m = bpy.data.materials.new("fireglow_%s" % color)
    m.use_nodes = True
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m["no_haze"] = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    tc = N.new("ShaderNodeTexCoord")
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(tc.outputs["Object"], ln.inputs[0])
    f = _fm(N, L, "POWER", _fm(N, L, "SUBTRACT", 1.0, ln.outputs["Value"], clamp=True), 2.2)
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = S.hexcol("#ff7a1c" if color == "orange" else "#3d8bff")
    L.new(_fm(N, L, "MULTIPLY", f, gain), em.inputs["Strength"])
    tr = N.new("ShaderNodeBsdfTransparent")
    add = N.new("ShaderNodeAddShader")
    L.new(tr.outputs[0], add.inputs[0])
    L.new(em.outputs[0], add.inputs[1])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(add.outputs[0], out.inputs["Surface"])
    _FIRE_MATS[key] = m
    return m


def flame_plane(name, mat, parent, loc, w, h):
    """One flame: a w x h camera-facing plane whose bottom sits at loc (or a low-poly 3D flame)."""
    if isinstance(mat, tuple):
        return lowpoly_flame(name, mat[1], mat[2], parent, loc, w, h)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for vx, vy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        bm.verts.new((vx, vy, 0))
    bm.faces.new(bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = (loc[0], loc[1], loc[2] + h / 2)
    ob.scale = (w / 2, h / 2, 1)
    ob.visible_shadow = False
    try:
        ob.visible_diffuse = ob.visible_glossy = False
    except Exception:
        pass
    BILLBOARDS.append(ob)
    return ob


def fire_light(k, loc, color="orange", energy=900.0, radius=1.0):
    ld = bpy.data.lights.new(k.name + "_light", "POINT")
    ld.color = (1.0, 0.55, 0.2) if color == "orange" else (0.35, 0.6, 1.0)
    ld.energy = energy
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(k.name + "_light", ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.parent = k.root
    lo.location = loc
    return lo


def _flames(k, color, spots, seed=1):
    """spots: [(x, y, z, w, h), ...] -> flames sharing a few materials (different seeds so they don't match)."""
    rng = random.Random(seed)
    for i, (x, y, z, w, h) in enumerate(spots):
        flame_plane("%s_flame%d" % (k.name, i), flame_material(color, seed=rng.choice((0.0, 3.1, 7.7, 12.4))),
                    k.root, (x, y, z), w, h)


def _pit(k, color, big=False):
    stone = ("#6b6f76", "#5a5e64", "#7c8087")
    for i in range(18):                                   # ring of chunky stones
        a = 2 * math.pi * i / 18
        k.box((1.5, 1.1, 0.9), (math.cos(a) * 4.2, math.sin(a) * 4.2, 0.45), stone[i % 3],
              rot=(0, 0, math.degrees(a) + 90), rough=0.9)
    k.cyl(3.7, 0.25, (0, 0, 0.12), "#2a1a12", rough=1.0)                               # ash bed
    rng = random.Random(4)
    for i in range(14):                                   # glowing coals
        a, r = rng.uniform(0, 6.28), rng.uniform(0.3, 3.0)
        k.box((0.7, 0.6, 0.35), (math.cos(a) * r, math.sin(a) * r, 0.35), "#ff6a1a" if color == "orange" else "#4fa3ff",
              rot=(0, 0, rng.uniform(0, 90)), emit=2.5)
    sc = 2.4 if big else 1.4
    spots = [(0, 0, 0.2, 4.4 * sc, 7.5 * sc), (-1.6, 0.6, 0.2, 3.0 * sc, 5.2 * sc), (1.7, -0.4, 0.2, 3.2 * sc, 5.6 * sc),
             (0.6, 1.5, 0.2, 2.6 * sc, 4.4 * sc), (-0.8, -1.6, 0.2, 2.8 * sc, 4.8 * sc)]
    _flames(k, color, spots, seed=3)
    flame_plane(k.name + "_glow", glow_material(color, 0.9), k.root, (0, 0, -3 * sc), 14 * sc, 14 * sc)
    fire_light(k, (0, 0, 4 * sc), color, energy=2500.0 * sc * sc, radius=2.0)


def fire_pit(k):
    """The fire pit in the middle of town: stone ring, coals, a big living fire (origin = ground centre)."""
    _pit(k, "orange")


def fire_pit_big(k):
    """The fire pit erupting: twice as tall, blinding."""
    _pit(k, "orange", big=True)


def _ring(k, color, R=34.0):
    n = int(R * 1.7)
    spots = []
    rng = random.Random(int(R))
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n
        rr = R + rng.uniform(-0.8, 0.8)
        spots.append((math.cos(a) * rr, math.sin(a) * rr, 0.0, rng.uniform(5.5, 7.5), rng.uniform(8.0, 12.5)))
    _flames(k, color, spots, seed=11)
    for i in range(max(6, int(R / 3))):
        a = 2 * math.pi * i / max(6, int(R / 3))
        flame_plane("%s_glow%d" % (k.name, i), glow_material(color, 0.7), k.root, (math.cos(a) * R, math.sin(a) * R, -6.0), 22, 22)
    for i in range(8):
        a = 2 * math.pi * i / 8
        fire_light(k, (math.cos(a) * R, math.sin(a) * R, 4.0), color, energy=1800.0, radius=3.0)


def fire_ring(k):
    """A wall of fire around the whole town (radius 34 studs, centre = town centre)."""
    _ring(k, "orange")


def fire_ring_near(k):
    """The ring closing in: radius 20."""
    _ring(k, "orange", 20.0)


def fire_ring_close(k):
    """The ring ten steps away: radius 12."""
    _ring(k, "orange", 12.0)


def fire_ring_blue(k):
    """The ring turning blue at the end (radius 12)."""
    _ring(k, "blue", 12.0)


def building_fire(k):
    """Flames and dark smoke pouring off a building front (origin = ground at the door; spreads 10 wide)."""
    spots = [(-4, 0, 0, 5, 9), (0, 0, 0, 6, 11), (4, 0, 0, 5, 9), (-2, -1, 7, 5, 8), (2.5, -1, 8, 5, 9), (0, -1.5, 13, 6, 9)]
    _flames(k, "orange", spots, seed=21)
    for i, (x, z, r) in enumerate(((-3, 22, 2.0), (1, 25, 2.4), (3.5, 21, 1.8), (-1, 29, 2.7), (2, 33, 2.3))):
        k.sphere(r, (x, -2, z), ("#6e6a68", "#7d7977", "#615d5b")[i % 3], rough=1.0)
    fire_light(k, (0, 2, 6), "orange", energy=6000.0, radius=4.0)


def burnt_handprint(k):
    """A black burned handprint on a door (flat on the local x-z plane, facing -y; origin = palm centre)."""
    c = "#0b0908"
    k.box((0.95, 0.06, 1.0), (0, 0, 0), c, bevel=0.02)
    for i, (dx, l) in enumerate(((-0.36, 0.62), (-0.12, 0.78), (0.12, 0.82), (0.36, 0.66))):
        k.box((0.2, 0.06, l), (dx, 0, 0.5 + l / 2 - 0.05), c, bevel=0.02)
    k.box((0.22, 0.06, 0.62), (-0.62, 0, -0.05), c, rot=(0, -40, 0), bevel=0.02)
    k.box((1.25, 0.03, 1.5), (0, 0.02, 0.35), "#3a1406", rough=1.0, emit=0.0, bevel=0.0)   # scorch halo
    for dx, dz in ((-0.5, -0.55), (0.45, -0.5), (0.0, 1.15)):
        k.box((0.12, 0.05, 0.12), (dx, -0.02, dz), "#ff6a1a", emit=4.0, bevel=0.0)       # still-glowing embers


def broom(k):
    """A street broom (held)."""
    k.cyl(0.07, 4.2, (0, 0, 0), "#9a6b3c", rough=0.8)
    k.box((1.1, 0.35, 0.35), (0, 0, -2.15), "#6b4a2b", rough=0.8)
    k.box((1.2, 0.4, 0.75), (0, 0, -2.65), "#d9b45a", rough=1.0)


def candle_holder(k):
    """A brass candle holder with a candle (stands on a surface; origin = its base)."""
    k.cyl(0.55, 0.12, (0, 0, 0.06), "#c08a2e", rough=0.3)
    k.cyl(0.12, 1.1, (0, 0, 0.65), "#c08a2e", rough=0.3)
    k.cyl(0.4, 0.12, (0, 0, 1.2), "#c08a2e", rough=0.3, r2=0.3)
    k.cyl(0.18, 0.9, (0, 0, 1.7), "#f5efe0", rough=0.7)


def candle_holder_melted(k):
    """The same holder melted into a glowing puddle."""
    k.sphere(0.9, (0, 0, 0.05), "#d69a3a", scale=(1.4, 1.0, 0.18), rough=0.2, emit=0.8)
    k.sphere(0.3, (0.2, 0.1, 0.25), "#c08a2e", scale=(1, 1, 0.8), rough=0.3)
    k.box((0.25, 0.3, 0.12), (-0.5, 0.2, 0.15), "#f5efe0", rot=(0, 0, 30), rough=0.7)


def ash_pile(k):
    """Grey ash heaps for sweeping."""
    rng = random.Random(9)
    for i in range(7):
        k.sphere(rng.uniform(0.5, 1.0), (rng.uniform(-2, 2), rng.uniform(-1.2, 1.2), 0), rng.choice(("#5b5856", "#6d6a67", "#4a4644")),
                 scale=(1.3, 1.0, 0.35), rough=1.0)


def fireball(k):
    """A thrown ball of fire (orange)."""
    k.sphere(0.45, (0, 0, 0), "#ffcf6b", emit=12.0)
    _flames(k, "orange", [(0, 0, -1.0, 2.2, 3.0)], seed=31)
    fire_light(k, (0, 0, 0), "orange", energy=500.0, radius=0.5)


def fireball_blue(k):
    """A small blue flame, thrown."""
    k.sphere(0.25, (0, 0, 0), "#dff6ff", emit=14.0)
    _flames(k, "blue", [(0, 0, -0.6, 1.2, 1.8)], seed=37)
    fire_light(k, (0, 0, 0), "blue", energy=250.0, radius=0.4)


def flame(k):
    """A single big standing flame (for small fires anywhere)."""
    _flames(k, "orange", [(0, 0, 0, 3.0, 5.0)], seed=41)
    fire_light(k, (0, 0, 2.5), "orange", energy=600.0, radius=1.0)


# ------------------------------------------------------------------ story props (2026-12-23, from Taher640's fork)

def school_desk(k):
    """A school desk with its own chair: the chair sits at local y=-1.1, the desktop at +y (verb sit "on":
    "school_desk"). Its "desk" in the fork; renamed so it never clashes with a set's "desk" surface."""
    k.box((4.0, 2.2, 0.18), (0, 0.8, 2.05), "#c98b4b", bevel=0.05)
    for sx in (-1.75, 1.75):
        for sy in (-0.15, 1.75):
            k.box((0.18, 0.18, 2.0), (sx, sy, 1.0), "#8a5a2b", bevel=0.02)
    k.box((4.0, 0.12, 1.0), (0, 1.85, 1.55), "#c98b4b", bevel=0.02)   # modesty panel hides dangling legs
    k.box((1.7, 1.6, 0.18), (0, -1.1, 1.05), "#3b82f6", bevel=0.04)
    k.box((1.7, 0.16, 1.2), (0, -1.85, 1.65), "#3b82f6", bevel=0.03)
    for sx in (-0.7, 0.7):
        k.box((0.12, 0.12, 1.0), (sx, -1.1, 0.5), "#6b7280")
    k.box((1.4, 1.8, 0.04), (0.6, 0.7, 2.16), "#f8fafc", bevel=0.0)


def gem(k):
    """A faceted cyan power crystal: pointed top and bottom, bright core."""
    k.cyl(1.10, 1.60, (0, 0, 1.40), "#22d3ee", r2=0.0, sides=6, rough=0.15, emit=0.7, bevel=0.02)
    k.cyl(0.0, 1.20, (0, 0, 0.60), "#22d3ee", r2=1.10, sides=6, rough=0.15, emit=0.7, bevel=0.02)
    k.cyl(0.55, 0.90, (0, 0, 1.35), "#a5f3fc", r2=0.0, sides=6, rough=0.1, emit=1.6, bevel=0.01)


def envelope(k):
    """A chunky cream envelope with a gold seal (hand)."""
    k.box((1.8, 1.2, 0.12), (0, 0, 0.12), "#f5e9c9", bevel=0.06)
    k.box((1.65, 0.08, 0.035), (0, 0.52, 0.205), "#d9c69a", bevel=0.01)
    k.box((0.78, 0.08, 0.035), (0, 0.0, 0.205), "#d9c69a", bevel=0.01)
    k.sphere(0.13, (0, 0, 0.25), "#f5c542", emit=0.25)


def treasure_chest(k):
    """Closed wooden chest with gold bands and a glowing front emblem."""
    k.box((3.8, 2.2, 1.65), (0, 0, 0.85), "#81502d", bevel=0.16)
    k.box((3.95, 2.3, 0.22), (0, 0, 1.72), "#d69a45", bevel=0.06)
    k.box((3.8, 2.2, 0.62), (0, 0, 2.12), "#9a6033", bevel=0.12)
    for x in (-1.35, 1.35):
        k.box((0.18, 2.28, 2.25), (x, 0, 1.15), "#e8b84e", bevel=0.035)
    k.box((0.72, 0.12, 0.65), (0, -1.16, 1.15), "#facc15", emit=0.45, bevel=0.05)
    k.sphere(0.19, (0, -1.25, 1.18), "#fff2a6", emit=1.0)


def silver_key(k):
    """Oversized silver key, readable in a portrait close-up (hand)."""
    k.cyl(0.42, 0.14, (-0.62, 0, 0.16), "#cbd5e1", rot=(90, 0, 0), bevel=0.035)
    k.cyl(0.22, 0.16, (-0.62, 0, 0.16), "#64748b", rot=(90, 0, 0), bevel=0.025)
    k.box((1.25, 0.18, 0.16), (0.12, 0, 0.16), "#dbe4ee", bevel=0.06)
    k.box((0.20, 0.18, 0.38), (0.55, 0, -0.02), "#cbd5e1", bevel=0.035)
    k.box((0.20, 0.18, 0.28), (0.90, 0, 0.03), "#cbd5e1", bevel=0.035)


# ------------------------------------------------------------------ the presents story (2026-12-04)

def soap(k):
    k.box((1.1, 0.7, 0.55), (0, 0, 0.3), "#f9a8d4", rough=0.35, bevel=0.24)
    k.box((0.6, 0.04, 0.22), (0, 0.36, 0.3), "#fdf2f8", bevel=0.01)
    for (x, z, r) in ((-0.35, 0.78, 0.2), (0.05, 0.9, 0.14), (0.4, 0.74, 0.17)):
        k.sphere(r, (x, 0, z), "#e0f2fe", rough=0.1, emit=0.3)                           # bubbles


def fruitcake(k):
    k.box((1.7, 1.0, 0.95), (0, 0, 0.5), "#8a4b22", rough=0.8, bevel=0.2)
    k.box((1.72, 1.02, 0.16), (0, 0, 1.0), "#fef3c7", rough=0.6, bevel=0.05)
    r = random.Random(5)
    for i in range(14):
        k.sphere(0.12, (r.uniform(-0.7, 0.7), 0.5, r.uniform(0.2, 0.82)), ("#ef4444", "#22c55e", "#facc15")[i % 3])
    for x in (-0.45, 0.0, 0.45):
        k.sphere(0.16, (x, 0.05, 1.14), "#dc2626", rough=0.25)


def socks(k):
    for sx, c in ((-0.45, "#22c55e"), (0.45, "#22c55e")):
        k.box((0.55, 0.3, 1.1), (sx, 0, 0.9), c, rot=(0, sx * 18, 0), rough=0.95, bevel=0.14)
        k.box((0.95, 0.32, 0.5), (sx * 1.6, 0, 0.28), c, rough=0.95, bevel=0.2)            # foot
        k.box((0.6, 0.33, 0.24), (sx * 0.72, 0, 1.48), "#f8fafc", rot=(0, sx * 18, 0), bevel=0.06)
        k.box((0.58, 0.32, 0.16), (sx * 0.9, 0, 0.95), "#ef4444", rot=(0, sx * 18, 0), bevel=0.02)


def _macaroni(k, cx, cy, cz, ang):
    k.torus(0.13, 0.075, (cx, cy, cz), "#fbbf24", rot=(90, ang, 0), seg=10, ring=6, rough=0.4)


def macaroni_necklace(k):
    """Dry elbow macaroni on a red string, a big painted heart noodle at the bottom. Faces +y, base z = 0."""
    k.torus(0.66, 0.03, (0, -0.02, 0.9), "#b91c1c", rot=(90, 0, 0))
    for i in range(18):
        a = 2 * math.pi * i / 18
        _macaroni(k, 0.66 * math.cos(a), 0.02, 0.9 + 0.66 * math.sin(a), (i * 47) % 180)
    for sx in (-1, 1):
        k.sphere(0.19, (sx * 0.13, 0.08, 0.27), "#ef4444")
    k.box((0.3, 0.2, 0.3), (0, 0.08, 0.13), "#ef4444", rot=(0, 45, 0), bevel=0.05)


def macaroni_hat(k):
    k.cyl(1.0, 0.12, (0, 0, 0.06), "#2563eb")
    k.cyl(0.7, 1.25, (0, 0, 0.72), "#2563eb", r2=0.5)
    r = random.Random(8)
    for i in range(26):
        a = 2 * math.pi * i / 13
        z = 0.35 if i < 13 else 0.9
        rr = 0.7 - 0.16 * (z - 0.1)
        _macaroni(k, rr * math.cos(a), rr * math.sin(a), z + r.uniform(-0.08, 0.08), r.uniform(0, 180))
    for a in range(0, 360, 45):
        _macaroni(k, 0.9 * math.cos(math.radians(a)), 0.9 * math.sin(math.radians(a)), 0.19, a)
    k.sphere(0.22, (0, 0, 1.48), "#fbbf24")


def glue_bottle(k):
    k.box((0.75, 0.55, 1.2), (0, 0, 0.6), "#f8fafc", bevel=0.18)
    k.box((0.6, 0.04, 0.5), (0, 0.29, 0.62), "#f97316", bevel=0.01)
    k.cyl(0.18, 0.45, (0, 0, 1.4), "#f97316", r2=0.07)


def macaroni_pile(k):
    r = random.Random(12)
    k.box((2.2, 1.4, 0.04), (0, 0, 0.02), "#93c5fd", bevel=0.0)
    for i in range(34):
        k.torus(0.13, 0.075, (r.uniform(-1.0, 1.0), r.uniform(-0.6, 0.6), 0.12 + (i % 4) * 0.04), "#fbbf24",
                rot=(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 180)), seg=10, ring=6)


def _gift(k, x, y, z, s, color, rib, yaw=0.0):
    k.box((s, s, s * 0.85), (x, y, z + s * 0.425), color, rot=(0, 0, yaw), bevel=s * 0.05)
    k.box((s * 0.18, s * 1.03, s * 0.87), (x, y, z + s * 0.43), rib, rot=(0, 0, yaw), bevel=0.0)
    k.box((s * 1.03, s * 0.18, s * 0.87), (x, y, z + s * 0.43), rib, rot=(0, 0, yaw), bevel=0.0)
    for sx in (-1, 1):
        k.torus(s * 0.15, s * 0.055, (x + sx * s * 0.15, y, z + s * 0.97), rib, rot=(90, sx * 30, yaw), seg=14, ring=6)


_WRAP = (("#e11d48", "#facc15"), ("#2563eb", "#f8fafc"), ("#16a34a", "#ef4444"), ("#7e22ce", "#facc15"),
         ("#f97316", "#2563eb"), ("#ec4899", "#a7f3d0"), ("#f8fafc", "#e11d48"), ("#0891b2", "#fde68a"))


def gift_box(k):
    _gift(k, 0, 0, 0, 1.3, "#2563eb", "#facc15")


def gift_pile(k):
    """A heap of dozens of wrapped presents, 14 wide, ~4.5 tall."""
    r = random.Random(21)
    for z, n, w, d in ((0.0, 18, 6.2, 2.0), (1.25, 12, 4.6, 1.5), (2.45, 7, 3.0, 1.0), (3.5, 3, 1.4, 0.4)):
        for i in range(n):
            col = i % (n // 2 if n > 6 else n)
            cols = n // 2 if n > 6 else n
            x = -w + 2 * w * (col + 0.5) / cols + r.uniform(-0.2, 0.2)
            y = (d * 0.6 if i < cols else -d * 0.6) if n > 6 else r.uniform(-d, d)
            c, rb = _WRAP[r.randrange(len(_WRAP))]
            _gift(k, x, y, z, r.uniform(1.05, 1.4), c, rb, r.uniform(-18, 18))


def xmas_tree(k):
    """A giant town-square tree, ~20 studs tall, with baubles and a gold star."""
    k.cyl(0.9, 2.4, (0, 0, 1.2), "#78350f", sides=14, rough=0.9)
    tiers = ((6.2, 5.6, 4.4), (5.0, 5.0, 7.8), (3.8, 4.6, 11.2), (2.6, 4.2, 14.4))
    r = random.Random(33)
    for R_, h, z in tiers:
        k.cyl(R_, h, (0, 0, z), "#15803d", r2=R_ * 0.18, sides=20, rough=0.9, bevel=0.1)
        for i in range(14):
            a = 2 * math.pi * i / 14 + r.uniform(-0.2, 0.2)
            u = r.uniform(0.08, 0.7)
            rr = R_ * (1 - 0.82 * u) + 0.12
            k.sphere(0.34, (rr * math.cos(a), rr * math.sin(a), z - h / 2 + h * u),
                     ("#ef4444", "#facc15", "#38bdf8", "#f472b6")[i % 4], rough=0.2, emit=0.8)
    for a in range(0, 180, 36):
        k.box((2.6, 0.3, 0.45), (0, 0, 17.4), "#fde047", rot=(0, a, 0), emit=2.5, bevel=0.05)


def paper_scraps(k):
    r = random.Random(44)
    for i in range(22):
        c, rb = _WRAP[r.randrange(len(_WRAP))]
        k.box((r.uniform(0.4, 0.9), r.uniform(0.3, 0.7), 0.04), (r.uniform(-2.6, 2.6), r.uniform(-1.6, 1.6), 0.04 + i * 0.004),
              c if i % 2 else rb, rot=(r.uniform(-8, 8), r.uniform(-8, 8), r.uniform(0, 180)), bevel=0.0)


def birthday_cake(k):
    k.cyl(1.2, 0.8, (0, 0, 0.4), "#f9a8d4", rough=0.5)
    k.cyl(1.24, 0.18, (0, 0, 0.82), "#ffffff", rough=0.4)
    k.cyl(0.85, 0.55, (0, 0, 1.17), "#7c3f1d", rough=0.6)
    k.cyl(0.89, 0.15, (0, 0, 1.47), "#ffffff", rough=0.4)
    for i, c in enumerate(("#ef4444", "#3b82f6", "#22c55e", "#facc15", "#a855f7")):
        x = -0.6 + 0.3 * i
        k.cyl(0.07, 0.55, (x, 0, 1.82), c, bevel=0.01)
        k.sphere(0.11, (x, 0, 2.2), "#ffb020", scale=(1, 1, 1.5), emit=3.0)


def cake_smashed(k):
    k.cyl(1.25, 0.55, (0, 0, 0.27), "#f9a8d4", rough=0.5)
    r = random.Random(7)
    for i in range(26):
        c = ("#ffffff", "#7c3f1d", "#f9a8d4")[i % 3]
        k.sphere(r.uniform(0.15, 0.42), (r.uniform(-2.0, 2.0), r.uniform(-0.9, 0.9), r.uniform(0.15, 0.75)), c,
                 scale=(1.2, 1, 0.7), rough=0.6)


def balloon_strings(k):
    """Strings fanning up from a fist (the origin) to three floaters' feet (STRING_ENDS)."""
    from mathutils import Vector
    for end in ((0.5, 0.0, 6.5), (3.9, 0.0, 8.0), (7.3, 0.0, 5.8)):
        d = Vector(end)
        o = k.box((0.12, 0.12, d.length), tuple(d / 2), "#ffffff", emit=0.35, bevel=0.0)
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
        k.torus(0.4, 0.09, end, "#ffffff", emit=0.35, seg=14, ring=6)


# ------------------------------------------------------------------ pirates (2026-12-05)


def couch(k):
    c, d = "#c2413b", "#a5322f"
    k.box((5.0, 2.2, 0.9), (0, 0, 0.75), c, rough=0.9, bevel=0.2)
    k.box((5.0, 0.6, 1.8), (0, -0.85, 1.85), c, rough=0.9, bevel=0.22)
    for s in (-1, 1):
        k.box((0.65, 2.3, 0.9), (s * 2.35, 0, 1.45), d, rough=0.9, bevel=0.22)
        k.box((1.8, 1.5, 0.35), (s * 0.98, 0.2, 1.35), "#d9534f", rough=0.95, bevel=0.14)
        for y in (-0.75, 0.75):
            k.box((0.3, 0.3, 0.35), (s * 2.2, y, 0.17), "#3b2414", bevel=0.05)


def bathtub(k):
    w = "#f3f4f6"
    k.box((4.4, 2.2, 0.4), (0, 0, 0.55), w, rough=0.2, bevel=0.15)
    for s in (-1, 1):
        k.box((4.4, 0.32, 1.5), (0, s * 0.98, 1.35), w, rough=0.2, bevel=0.14)
        k.box((0.32, 2.2, 1.5), (s * 2.05, 0, 1.35), w, rough=0.2, bevel=0.14)
        for y in (-0.8, 0.8):
            k.sphere(0.24, (s * 1.7, y, 0.22), "#ffc928", rough=0.3)
    k.box((3.7, 1.6, 0.12), (0, 0, 1.75), "#7dd3fc", rough=0.15, bevel=0.0)
    for x, y, r in ((-0.9, 0.1, 0.42), (-0.2, -0.3, 0.32), (0.6, 0.25, 0.37), (1.2, -0.1, 0.26)):
        k.sphere(r, (x, y, 2.0), "#ffffff", rough=0.4)
    k.cyl(0.1, 0.8, (-1.95, 0, 2.4), "#9ca3af")
    k.box((0.7, 0.18, 0.18), (-1.65, 0, 2.75), "#9ca3af", bevel=0.05)


def fridge(k):
    k.box((2.8, 2.2, 6.0), (0, 0, 3.0), "#e5e7eb", rough=0.3, bevel=0.2)
    k.box((2.7, 0.1, 0.1), (0, 1.12, 4.1), "#6b7280", bevel=0.0)
    for z, h in ((5.0, 1.0), (2.9, 1.4)):
        k.box((0.18, 0.28, h), (-1.0, 1.22, z), "#6b7280", bevel=0.05)
    for x, z, c in ((0.5, 3.2, "#ef4444"), (0.9, 2.4, "#3b82f6"), (0.2, 5.1, "#facc15")):
        k.box((0.4, 0.08, 0.4), (x, 1.14, z), c, bevel=0.03)


def loose_bed(k):
    for x in (-2.8, 2.8):
        for y in (-1.5, 1.5):
            k.box((0.35, 0.35, 0.9), (x, y, 0.45), "#7c4a24", bevel=0.05)
    k.box((6.2, 3.6, 0.5), (0, 0, 1.05), "#8b5a2b", bevel=0.1)
    k.box((6.0, 3.4, 0.7), (0, 0, 1.65), "#f8fafc", rough=0.95, bevel=0.22)
    k.box((4.0, 3.55, 0.45), (0.9, 0, 1.9), "#3b82f6", rough=0.95, bevel=0.18)
    k.box((1.2, 2.4, 0.45), (-2.3, 0, 2.2), "#ffffff", rough=0.95, bevel=0.2)
    k.box((0.35, 3.8, 2.6), (-3.2, 0, 1.9), "#7c4a24", bevel=0.12)
    k.box((0.35, 3.8, 1.5), (3.2, 0, 1.35), "#7c4a24", bevel=0.12)


def mailbox(k):
    k.box((0.4, 0.4, 3.0), (0, 0, 1.5), "#7c4a24", bevel=0.06)
    k.box((1.5, 2.2, 1.1), (0, 0, 3.55), "#2563eb", rough=0.4, bevel=0.2)
    k.cyl(0.75, 2.2, (0, 0, 4.05), "#2563eb", rot=(90, 0, 0), sides=20)
    k.box((0.12, 0.2, 1.3), (0.85, 0.3, 4.3), "#ef4444", bevel=0.02)
    k.box((0.14, 0.7, 0.45), (0.86, 0.55, 4.75), "#ef4444", bevel=0.03)
    k.box((0.9, 0.1, 0.5), (0, 1.15, 3.5), "#ffffff", bevel=0.02)


def gold_heap(k):
    r = random.Random(11)
    k.cyl(1.7, 1.0, (0, 0, 0.5), "#f5b301", r2=0.4, sides=14, rough=0.3, emit=0.15)
    for _ in range(70):
        a, d = r.uniform(0, 6.28), r.uniform(0, 2.1)
        k.cyl(0.27, 0.12, (math.cos(a) * d, math.sin(a) * d, max(0.08, (1.8 - d) * 0.6)), "#ffd23f",
              rot=(r.uniform(-30, 30), r.uniform(-30, 30), 0), sides=10, rough=0.25, emit=0.2)
    k.sphere(0.3, (0.2, 0.5, 1.15), "#ef4444", rough=0.15, emit=0.3)
    k.sphere(0.24, (-0.7, 0.3, 0.85), "#22c55e", rough=0.15, emit=0.3)


def loot_sack(k):
    k.sphere(0.75, (0, 0, 0.75), "#c8a165", scale=(1, 0.85, 0.95), rough=0.95)
    k.cyl(0.25, 0.4, (0, 0, 1.55), "#c8a165", r2=0.4)
    k.torus(0.28, 0.08, (0, 0, 1.42), "#7c4a24")
    for x, z in ((-0.2, 1.85), (0.15, 1.9), (0.0, 2.05)):
        k.cyl(0.23, 0.1, (x, 0, z), "#ffd23f", rot=(75, 0, x * 90), sides=12, emit=0.3)
    k.cyl(0.28, 0.08, (0, 0.65, 0.75), "#ffd23f", rot=(90, 0, 0), emit=0.3)


def top_hat(k):
    k.cyl(1.05, 0.18, (0, 0, 0.1), "#17171c", rough=0.6)
    k.cyl(0.7, 1.5, (0, 0, 0.9), "#17171c", rough=0.6)
    k.cyl(0.72, 0.3, (0, 0, 0.45), "#22d3ee", rough=0.5)


def pirate_hat(k):
    c = "#17171c"
    k.box((2.5, 1.3, 0.25), (0, 0, 0.15), c, bevel=0.1)
    k.box((1.5, 1.1, 0.9), (0, 0, 0.65), c, bevel=0.3)
    for s in (-1, 1):
        k.box((1.0, 1.15, 0.25), (s * 1.1, 0, 0.55), c, rot=(0, s * -35, 0), bevel=0.1)
        k.box((0.8, 0.08, 0.13), (0, 0.6, 0.55), "#ffffff", rot=(0, s * 28, 0), bevel=0.02)
    k.sphere(0.24, (0, 0.58, 0.8), "#ffffff", scale=(1, 0.5, 1))


def shoes(k):
    for x, yaw in ((-0.7, 18), (0.75, -25)):
        k.box((0.85, 1.6, 0.35), (x, 0, 0.22), "#ffffff", rot=(0, 0, yaw), bevel=0.12)
        k.box((0.8, 1.2, 0.5), (x, -0.08, 0.6), "#ef4444", rot=(0, 0, yaw), bevel=0.2)
        k.box((0.5, 0.45, 0.12), (x, 0.1, 0.9), "#ffffff", rot=(0, 0, yaw), bevel=0.03)


def doorframe(k):
    """A free-standing doorway in a bit of wall (opening x -1.8..1.8, 5.7 tall). Hang "door_leaf" at x -1.8."""
    wall, trim = "#e8d5b5", "#7c4a24"
    for s in (-1, 1):
        k.box((2.6, 0.6, 8.0), (s * 3.15, -0.2, 4.0), wall, rough=0.9, bevel=0.04)
        k.box((0.4, 0.9, 5.9), (s * 2.02, -0.1, 2.95), trim, bevel=0.06)
    k.box((3.7, 0.6, 2.2), (0, -0.2, 6.9), wall, rough=0.9, bevel=0.04)
    k.box((4.5, 0.9, 0.4), (0, -0.1, 5.95), trim, bevel=0.06)


def door_knob(k):
    gold = "#ffc928"
    k.cyl(0.52, 0.12, (0, 0, 0), gold, rot=(90, 0, 0), rough=0.25, emit=0.1)
    k.cyl(0.14, 0.4, (0, 0.2, 0), gold, rot=(90, 0, 0), rough=0.25)
    k.box((1.15, 0.22, 0.28), (-0.35, 0.45, 0), gold, rough=0.25, emit=0.15, bevel=0.1)


# ------------------------------------------------------------------ sneezes (2026-12-06)


def pie(k):
    """A cream pie with cherries: crust rim, cream swirls on top. 1.6 wide; scale it up for a giant bakery pie."""
    crust, dark = "#d6a05a", "#b9803d"
    k.cyl(0.8, 0.34, (0, 0, 0.17), crust, r2=0.72, sides=28, rough=0.8)
    k.torus(0.74, 0.09, (0, 0, 0.36), dark, seg=28, ring=8, rough=0.8)
    for i in range(14):                                                      # crimped edge
        a = 2 * math.pi * i / 14
        k.sphere(0.1, (0.76 * math.cos(a), 0.76 * math.sin(a), 0.38), crust, scale=(1, 1, 0.8), rough=0.8)
    k.cyl(0.68, 0.1, (0, 0, 0.38), "#fff7ed", rough=0.6)
    for (x, y, r) in ((0, 0, 0.32), (0.38, 0.18, 0.2), (-0.34, 0.22, 0.2), (0.12, -0.38, 0.2), (-0.3, -0.26, 0.18)):
        k.sphere(r, (x, y, 0.46), "#fffaf2", scale=(1, 1, 0.75), rough=0.55)
        k.sphere(r * 0.45, (x, y, 0.46 + r * 0.7), "#ffffff", rough=0.5)
    for (x, y) in ((0, 0), (0.38, 0.18), (-0.34, 0.22), (0.12, -0.38), (-0.3, -0.26)):
        k.sphere(0.1, (x, y, 0.82 if (x, y) == (0, 0) else 0.68), "#dc2626", rough=0.2)


def tissue_box(k):
    """A tissue box with a tissue poking out of the top (held upright in the fist)."""
    k.box((1.2, 0.8, 0.7), (0, 0, 0.35), "#38bdf8", rough=0.6, bevel=0.08)
    for x in (-0.36, 0.0, 0.36):                                             # little cloud print
        k.sphere(0.12, (x, 0.41, 0.36), "#f0f9ff", scale=(1, 0.25, 1), rough=0.6)
    k.box((0.7, 0.3, 0.04), (0, 0, 0.71), "#0c4a6e", bevel=0.0)
    for (x, z, r, sc) in ((0.0, 0.95, 0.3, (1.1, 0.45, 1.0)), (-0.18, 1.2, 0.24, (1, 0.4, 1.1)),          # the tissue
                          (0.16, 1.28, 0.22, (1, 0.4, 1.2)), (0.0, 1.45, 0.17, (1, 0.4, 1.1))):
        k.sphere(r, (x, 0.0, z), "#ffffff", scale=sc, rough=0.95, emit=0.15)


def fancy_hat(k):
    """A huge floppy pink sun hat with a giant flower and a feather: the most gossip-worthy hat in town.
    Worn on the head (verb "wear"); the brim sits at z = 0."""
    k.cyl(1.9, 0.12, (0, 0, 0.06), "#f472b6", sides=36, rough=0.75)
    k.torus(1.86, 0.09, (0, 0, 0.1), "#ec4899", seg=36, ring=8, rough=0.75)
    k.cyl(0.98, 0.95, (0, 0, 0.55), "#f472b6", r2=0.82, sides=28, rough=0.75)
    k.cyl(0.82, 0.12, (0, 0, 1.06), "#f472b6", r2=0.6, sides=28, rough=0.75)
    k.cyl(1.0, 0.28, (0, 0, 0.3), "#7c3aed", sides=28, rough=0.5)              # ribbon band
    for a in range(0, 360, 60):                                              # the giant flower on the front
        k.sphere(0.34, (0.5 * math.cos(math.radians(a)), 1.02, 0.55 + 0.5 * math.sin(math.radians(a))),
                 "#facc15", scale=(1, 0.4, 1), rough=0.5)
    k.sphere(0.26, (0, 1.12, 0.55), "#f97316", rough=0.4)
    for (x, z, r, rot) in ((-0.75, 1.5, 0.95, -24), (-1.05, 1.35, 0.75, -40)):              # two tall plumes
        o = k.sphere(r, (x, -0.1, z), "#22d3ee" if rot == -24 else "#a78bfa", scale=(0.32, 0.12, 1.0), rough=0.6)
        o.rotation_euler = (0, math.radians(rot), 0)


def sneeze_cloud(k):
    """A cartoon sneeze: a puffy cloud with a tapering tail of smaller puffs behind it (it flies toward +y)."""
    for (x, y, z, r) in ((0, 0, 0.7, 0.62), (0.55, -0.1, 0.62, 0.48), (-0.55, -0.05, 0.6, 0.5), (0.25, 0.15, 1.1, 0.42),
                         (-0.25, 0.1, 1.08, 0.4), (0.0, 0.35, 0.55, 0.45), (0.0, -0.45, 0.75, 0.38),
                         (0.1, -0.95, 0.72, 0.28), (-0.05, -1.35, 0.7, 0.2), (0.05, -1.65, 0.7, 0.13)):
        k.sphere(r, (x, y, z), "#f1f5f9", rough=0.9, emit=0.25)


def hill(k):
    """A big grassy hill (a half-buried dome) with bushes and a little tree on top. ~36 wide, 9 tall."""
    k.sphere(1.0, (0, 0, -2.0), "#4fa83d", scale=(18.0, 10.0, 11.0), rough=0.95)
    r = random.Random(17)
    for i in range(16):
        a = r.uniform(0, 2 * math.pi)
        u = r.uniform(0.35, 0.92)
        x, y = 18.0 * u * math.cos(a), 10.0 * u * math.sin(a)
        z = -2.0 + 11.0 * math.sqrt(max(0.0, 1 - u * u))
        k.sphere(r.uniform(0.7, 1.3), (x, y, z), ("#3f8f33", "#5cbf48", "#468f3a")[i % 3], scale=(1, 1, 0.8), rough=0.95)
    k.cyl(0.4, 3.0, (2.0, 0.0, 10.0), "#7c4a24", rough=0.9)
    k.sphere(1.8, (2.0, 0.0, 12.4), "#2f7d32", rough=0.95)
    for (x, y) in ((-6, 6.5), (5, 7.5), (-10, 4), (11, 3.5)):
        k.sphere(0.25, (x, y, -2.0 + 11.0 * math.sqrt(max(0.0, 1 - (x / 18) ** 2 - (y / 10) ** 2))), "#facc15", rough=0.5)


# 2026-12-07: the wooden spoon everyone carries, its two snapped halves, a blocky park tree

SPOON, SPOON_DARK = "#c8894a", "#9a6331"


def wooden_spoon(k):
    """A chunky cartoon wooden spoon held upright (~2x real size so it reads in a medium shot): handle along z, bowl
    on top facing +y."""
    k.cyl(0.14, 2.3, (0, 0, 1.15), SPOON, sides=12, rough=0.7, bevel=0.04)                  # handle
    k.cyl(0.17, 0.18, (0, 0, 0.09), SPOON_DARK, sides=12, rough=0.7, bevel=0.03)             # end cap
    k.sphere(1.0, (0, 0.02, 2.75), SPOON, scale=(0.48, 0.2, 0.62), rough=0.65)               # bowl
    k.sphere(1.0, (0, 0.13, 2.75), SPOON_DARK, scale=(0.36, 0.1, 0.48), rough=0.8)           # bowl hollow


def spoon_handle(k):
    """The bottom half of a snapped wooden spoon: a short handle with a jagged, splintered top."""
    k.cyl(0.14, 1.2, (0, 0, 0.6), SPOON, sides=12, rough=0.7, bevel=0.04)
    k.cyl(0.17, 0.18, (0, 0, 0.09), SPOON_DARK, sides=12, rough=0.7, bevel=0.03)
    for x, y, h, a in ((-0.06, 0.03, 0.42, 9), (0.07, -0.02, 0.3, -12), (0.0, 0.07, 0.22, 4)):
        k.box((0.1, 0.09, h), (x, y, 1.2 + h / 2), "#e2b07a", rot=(a, a / 2, 0), rough=0.8, bevel=0.01)


def spoon_head(k):
    """The top half of a snapped wooden spoon (lying flat: the bowl and a splintered stub), for the floor."""
    k.sphere(1.0, (0, 0.6, 0.2), SPOON, scale=(0.48, 0.62, 0.2), rough=0.65)
    k.sphere(1.0, (0, 0.6, 0.31), SPOON_DARK, scale=(0.36, 0.48, 0.1), rough=0.8)
    k.cyl(0.14, 1.0, (0, -0.4, 0.16), SPOON, rot=(90, 0, 0), sides=12, rough=0.7, bevel=0.04)
    for x, a in ((-0.05, 14), (0.06, -10)):
        k.box((0.09, 0.32, 0.09), (x, -1.0, 0.18), "#e2b07a", rot=(0, 0, a), rough=0.8, bevel=0.01)


def tree(k):
    """A blocky park tree (~11 tall): a thick brown trunk you can knock on, a stacked green canopy."""
    k.box((1.4, 1.4, 6.0), (0, 0, 3.0), "#7c4a24", rough=0.9, bevel=0.2)                    # trunk
    for x, y, a in ((-0.9, 0.0, 30), (0.85, 0.2, -35)):
        k.box((0.5, 0.5, 1.8), (x, y, 5.4), "#7c4a24", rot=(0, a, 0), rough=0.9, bevel=0.1)  # branches
    for (x, y, z, s, c) in ((0, 0, 7.6, 3.6, "#2f7d32"), (-1.6, 0.6, 7.0, 2.4, "#3f8f33"),
                            (1.7, -0.4, 7.2, 2.5, "#3f8f33"), (0.3, 0.4, 9.4, 2.6, "#4fa83d")):
        k.box((s, s, s * 0.8), (x, y, z), c, rough=0.95, bevel=0.35)


# 2026-12-07: a bed with nothing on it, the quilt that gets kicked across the room, a pillow to throw,
# Dad's bedtime storybook

QUILT, QUILT_LITE = "#3f7be0", "#7aa8f0"


def bed_bare(k):
    """loose_bed without its blanket (the quilt is the separate "blanket" prop, so it can be kicked off). Mattress top
    z = 2.0; headboard at -x. 6.8 x 3.8."""
    for x in (-2.8, 2.8):
        for y in (-1.5, 1.5):
            k.box((0.35, 0.35, 0.9), (x, y, 0.45), "#7c4a24", bevel=0.05)
    k.box((6.2, 3.6, 0.5), (0, 0, 1.05), "#8b5a2b", bevel=0.1)
    k.box((6.0, 3.4, 0.7), (0, 0, 1.65), "#f8fafc", rough=0.95, bevel=0.22)
    k.box((1.2, 2.4, 0.45), (-2.3, 0, 2.2), "#ffffff", rough=0.95, bevel=0.2)                # pillow
    k.box((0.35, 3.8, 2.6), (-3.2, 0, 1.9), "#7c4a24", bevel=0.12)
    k.box((0.35, 3.8, 1.5), (3.2, 0, 1.35), "#7c4a24", bevel=0.12)


def blanket(k):
    """A flat patchwork quilt (4.4 x 4.0, base at z 0) with a white turned-down edge at +x. Lay it on bed_bare at z 2.0
    (x +0.9) to tuck someone in; fly it along a path (pitch/yaw) when it gets kicked off."""
    k.box((4.4, 4.0, 0.22), (0, 0, 0.11), QUILT, rough=0.95, bevel=0.08)
    for i, x in enumerate((-1.5, -0.5, 0.5)):
        for j, y in enumerate((-1.4, 0.0, 1.4)):
            if (i + j) % 2 == 0:
                k.box((0.9, 1.2, 0.05), (x, y, 0.235), QUILT_LITE, rough=0.95, bevel=0.02)
    k.box((0.7, 4.05, 0.3), (1.85, 0, 0.17), "#f8fafc", rough=0.9, bevel=0.1)                 # turned-down edge


def pillow(k):
    """A puffy white pillow, held upright in the fist (1.6 wide, 1.1 tall), a blue stripe so it reads in flight."""
    k.box((1.6, 0.55, 1.1), (0, 0, 0.55), "#fff8e6", rough=0.95, bevel=0.25)
    k.box((1.62, 0.57, 0.16), (0, 0, 0.55), "#93c5fd", rough=0.95, bevel=0.05)


def storybook(k):
    """A chunky bedtime storybook held upright, cover (+y) toward the camera: navy with a yellow moon and stars."""
    k.box((1.5, 0.3, 1.15), (0, 0, 0.575), "#1e3a8a", rough=0.6, bevel=0.06)
    k.box((1.4, 0.24, 1.05), (0.04, -0.01, 0.575), "#fffbeb", rough=0.9, bevel=0.02)          # pages at the edge
    k.box((1.52, 0.18, 1.17), (0, 0.07, 0.575), "#1e3a8a", rough=0.6, bevel=0.06)             # front cover
    k.sphere(0.28, (0.2, 0.18, 0.7), "#facc15", scale=(1, 0.3, 1), emit=0.4)                  # moon
    k.sphere(0.24, (0.3, 0.2, 0.76), "#1e3a8a", scale=(1, 0.3, 1))                            # (crescent bite)
    for (x, z) in ((-0.4, 0.95), (-0.25, 0.4), (0.5, 0.25)):
        k.sphere(0.07, (x, 0.18, z), "#fde68a", emit=0.6)


def glow_eyes(k):
    """Two glowing yellow-green eyes in the dark (under a bed), facing +y, 1.5 apart, centre z 0.35, with slit pupils."""
    for sx in (-1, 1):
        k.sphere(0.32, (sx * 0.75, 0.0, 0.35), "#d9f99d", scale=(1.25, 0.4, 0.8), emit=4.0, rough=0.3)
        k.box((0.1, 0.08, 0.42), (sx * 0.72, 0.13, 0.35), "#111111", bevel=0.02)


def egg(k):
    """2026-12-09: a big cartoon egg, standing upright (0.8 wide, 1.05 tall, base at z 0). Held in the
    fist or placed on the floor / a desk."""
    k.sphere(0.4, (0, 0, 0.5), "#fff7e8", scale=(1, 1, 1.28), rough=0.45, emit=0.08)
    k.sphere(0.07, (0.18, 0.3, 0.72), "#ffffff", scale=(1, 0.4, 1.4), rough=0.2, emit=0.4)      # shine


def meatloaf(k):
    """The cafeteria meatloaf: a sad grey-brown slab on a plate with a ketchup stripe, held flat like a
    tray (1.6 wide)."""
    k.cyl(0.8, 0.08, (0, 0, 0.04), "#f8fafc", r2=0.7, sides=28, rough=0.7)                       # plate
    k.box((1.05, 0.65, 0.5), (0, 0, 0.33), "#6b4a32", rough=0.95, bevel=0.12)                    # the loaf
    k.box((1.0, 0.25, 0.06), (0, 0, 0.6), "#c2261b", rough=0.4, bevel=0.03)                      # ketchup stripe
    for (x, y) in ((-0.3, 0.2), (0.25, -0.18), (0.05, 0.22)):                                    # lumps
        k.sphere(0.09, (x, y, 0.58), "#4a3020", rough=0.95)
    k.sphere(0.07, (0.42, 0.33, 0.62), "#16a34a")                                                # a lone pea


def crown(k):
    """The Dare King's gold paper-style crown (worn, verb "wear"; base at z 0, 1.5 wide) with red gems."""
    gold, gold2 = "#facc15", "#eab308"
    k.cyl(0.78, 0.45, (0, 0, 0.22), gold, sides=10, rough=0.35)
    k.cyl(0.66, 0.47, (0, 0, 0.23), gold2, sides=10, rough=0.35)                                  # inside
    for i in range(5):
        a = 2 * math.pi * i / 5 + math.pi / 2
        k.box((0.42, 0.14, 0.55), (0.72 * math.cos(a), 0.72 * math.sin(a), 0.68), gold,
              rot=(0, 0, math.degrees(a) + 90), rough=0.35, bevel=0.05)
        k.sphere(0.11, (0.74 * math.cos(a), 0.74 * math.sin(a), 0.98), gold, rough=0.3)
    for i in range(5):
        a = 2 * math.pi * (i + 0.5) / 5 + math.pi / 2
        k.sphere(0.12, (0.8 * math.cos(a), 0.8 * math.sin(a), 0.25), "#dc2626", scale=(1, 1, 1.2), rough=0.2,
                 emit=0.3)


def feathers(k):
    """A fistful of spare white chicken feathers (held upright, a fan of 5 plumes, ~1.4 tall)."""
    for (x, rot, h) in ((-0.32, -28, 1.0), (-0.16, -14, 1.2), (0.0, 0, 1.35), (0.16, 14, 1.2), (0.32, 28, 1.0)):
        o = k.sphere(0.2, (x * 0.9 + math.sin(math.radians(rot)) * h * 0.5, 0, 0.25 + h * 0.5), "#fbfaf5",
                     scale=(1, 0.3, h * 2.6), rough=0.9, emit=0.12)
        o.rotation_euler = (0, math.radians(rot), 0)
        k.box((0.04, 0.04, h * 0.9), (x * 0.9 + math.sin(math.radians(rot)) * h * 0.45, 0.07, 0.2 + h * 0.45),
              "#e2ddd0", rot=(0, rot, 0), bevel=0.0)
    k.box((0.5, 0.35, 0.3), (0, 0, 0.12), "#fbbf24", bevel=0.08)                                 # a yellow band


def soccer_goal(k):
    """2026-12-09: a kids' soccer goal, mouth open toward +y (9 wide, 4.5 tall, 3 deep): white posts and
    crossbar, a white net grid on the back and the top. The mouth's centre is at (0, 1.5, 2.2)."""
    white, net = "#f8fafc", "#e5e7eb"
    for x in (-4.5, 4.5):
        k.box((0.32, 0.32, 4.5), (x, 1.5, 2.25), white, rough=0.4, bevel=0.06)                   # posts
        k.box((0.18, 3.0, 0.18), (x, 0.0, 0.09), white, rough=0.4, bevel=0.03)                   # ground bars
        k.box((0.16, 0.16, 5.0), (x, 0.0, 2.25), white, rot=(-37, 0, 0), rough=0.4, bevel=0.03)  # back stays
    k.box((9.3, 0.32, 0.32), (0, 1.5, 4.5), white, rough=0.4, bevel=0.06)                        # crossbar
    k.box((9.0, 0.18, 0.18), (0, -1.5, 0.09), white, rough=0.4, bevel=0.03)
    for i in range(13):                                                                           # net, back
        x = -4.5 + 9.0 * i / 12
        k.box((0.05, 0.05, 4.2), (x, -1.3, 2.1), net, rot=(-20, 0, 0), bevel=0.0)
    for j in range(7):
        z = 0.3 + 4.0 * j / 6
        k.box((9.0, 0.05, 0.05), (0, -1.5 + 2.6 * (z / 4.5) ** 1.0 * 0.55, z), net, bevel=0.0)
    for j in range(5):                                                                            # net, top
        y = 1.5 - 2.4 * j / 4
        k.box((9.0, 0.05, 0.05), (0, y, 4.45 - 0.25 * j / 4), net, bevel=0.0)


def giant_fan(k):
    """2026-12-12: Mayor Gust's giant wind fan on a stand, blowing toward +y. ~10.5 tall, 8.6 wide
    cage; hub centre at (0, 0.3, 6.2). The blades sit on a child empty named "fanspin" that spins about local y when
    the prop has "spin" keys ([[t, revs per second], ...], see sets.py)."""
    steel, dark, red, gold = "#9aa3ad", "#374151", "#dc2626", "#facc15"
    hz = 6.2
    k.box((4.6, 3.2, 0.6), (0, -0.4, 0.3), dark, bevel=0.15)                                     # base
    k.box((1.0, 1.0, hz - 0.4), (0, -0.6, hz / 2), steel, bevel=0.12)                            # pole
    k.box((2.0, 2.2, 2.0), (0, -1.1, hz), dark, bevel=0.3)                                       # motor
    k.cyl(1.0, 1.6, (0, -2.6, hz), dark, rot=(90, 0, 0), rough=0.6)                              # motor back
    for y in (-0.5, 1.1):                                                                        # cage rings
        k.torus(4.3, 0.14, (0, y, hz), steel, rot=(90, 0, 0), seg=40, ring=8, rough=0.35)
    k.torus(2.4, 0.08, (0, 1.1, hz), steel, rot=(90, 0, 0), seg=32, ring=6, rough=0.35)
    for i in range(12):                                                                          # front grille spokes
        a = 360.0 * i / 12
        r = math.radians(a)
        k.box((0.1, 0.1, 4.3), (2.15 * math.cos(r), 1.15, hz + 2.15 * math.sin(r)), steel,
              rot=(0, 90 - a, 0), bevel=0.0)
    k.cyl(0.55, 0.3, (0, 1.2, hz), red, rot=(90, 0, 0), emit=0.15)                               # grille badge
    spin = bpy.data.objects.new("fanspin", None)
    bpy.context.scene.collection.objects.link(spin)
    spin.parent = k.root
    spin.location = (0, 0.3, hz)
    parts = [k.cyl(0.75, 0.7, (0, 0, 0), gold, rot=(90, 0, 0), rough=0.35)]                      # hub
    for i in range(3):                                                                           # 3 fat blades
        a = 120.0 * i + 90
        r = math.radians(a)
        parts.append(k.box((3.4, 0.18, 1.6), (2.0 * math.cos(r), 0, 2.0 * math.sin(r)), red,
                           rot=(18, -a, 0), rough=0.4, bevel=0.25))
    for ob in parts:
        ob.parent = spin


def broccoli(k):
    """One fat broccoli floret held up on its stalk (0.9 wide, 1.3 tall), bumpy green crown."""
    k.cyl(0.18, 0.7, (0, 0, 0.35), "#9ccf6a", r2=0.24, sides=10, rough=0.8)                    # stalk
    for (x, y, z, r) in ((0, 0, 0.95, 0.36), (-0.27, 0.05, 0.85, 0.26), (0.27, -0.03, 0.86, 0.27),
                         (0.02, 0.24, 0.85, 0.25), (-0.05, -0.24, 0.88, 0.25), (0.14, 0.12, 1.12, 0.22),
                         (-0.16, -0.08, 1.1, 0.22)):
        k.sphere(r, (x, y, z), "#2f7d32" if r > 0.3 else "#3f8f33", rough=0.95)


def worksheet(k):
    """A math worksheet held up, face toward +y: white page, a big red "?" and problem lines."""
    k.box((1.5, 0.06, 1.9), (0, 0, 0.95), "#fdfdf7", rough=0.9, bevel=0.01)
    for j in range(5):
        k.box((0.9, 0.02, 0.07), (-0.15, 0.04, 1.6 - 0.25 * j), "#475569", bevel=0.0)          # problem lines
    k.box((0.13, 0.02, 0.32), (0.5, 0.04, 0.62), "#dc2626", bevel=0.0)                         # red "?" stem
    k.box((0.13, 0.02, 0.13), (0.5, 0.04, 0.33), "#dc2626", bevel=0.0)
    k.box((0.36, 0.02, 0.12), (0.47, 0.04, 0.86), "#dc2626", rot=(0, -20, 0), bevel=0.0)


def rock(k):
    """One of Leo's rocks, a fist-sized lumpy grey chunk with a lighter speckle (held, or set on the stage)."""
    k.sphere(0.36, (0, 0, 0.3), "#8b8f98", scale=(1.15, 0.95, 0.85), rough=0.95)
    k.sphere(0.24, (0.18, 0.08, 0.42), "#7b7f88", scale=(1.0, 0.9, 0.8), rough=0.95)
    k.sphere(0.2, (-0.2, -0.06, 0.24), "#9a9ea6", scale=(1.0, 0.9, 0.8), rough=0.95)
    k.sphere(0.07, (0.05, 0.3, 0.42), "#d6d3d1", rough=0.6)                                    # quartz speckle


def rock_pile(k):
    """Leo's whole collection dumped out (2.2 wide): a heap of mixed grey / brown / pink rocks."""
    rnd = random.Random(42)
    cols = ("#8b8f98", "#a8a29e", "#78716c", "#9ca3af", "#b9a7a0", "#6b7280")
    for i in range(26):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 1.0)
        x, y = r * math.cos(a), r * math.sin(a) * 0.7
        s = rnd.uniform(0.17, 0.28)
        k.sphere(s, (x, y, s * 0.8 + (1.0 - r) * 0.35), cols[i % len(cols)], scale=(1.15, 1.0, 0.85), rough=0.95)


def rock_bag(k):
    """Leo's bulging rock backpack on the floor (1.3 wide), lumps pressing through, rocks in the open top."""
    k.box((1.3, 0.8, 1.5), (0, 0, 0.75), "#2563eb", rough=0.8, bevel=0.3)
    k.box((0.95, 0.2, 0.65), (0, 0.45, 0.55), "#1d4ed8", rough=0.8, bevel=0.12)              # front pocket
    for (x, z) in ((-0.35, 1.05), (0.3, 0.85), (0.05, 1.25)):
        k.sphere(0.22, (x, 0.32, z), "#2563eb", scale=(1.0, 0.6, 1.0), rough=0.8)            # lumps
    for (x, y) in ((-0.2, 0.0), (0.2, -0.1), (0.0, 0.15)):
        k.sphere(0.2, (x, y, 1.55), "#8b8f98", scale=(1.1, 1.0, 0.85), rough=0.95)            # rocks on top
    for sx in (-1, 1):
        k.box((0.14, 0.1, 1.2), (sx * 0.4, -0.44, 0.8), "#111827", bevel=0.04)                 # straps


def padlock(k):
    """The chunky gold padlock on a chain across the town hall's door handles (2.6 wide chain, lock 0.9)."""
    gold, steel = "#eab308", "#9ca3af"
    # interlocking oval links (0.36 apart = one link's inner length), alternating flat / upright, sagging from the
    # handles at x +-1.3 down to the lock; the two middle links (flat) pass through the upright shackle
    R, r, stretch, pitch, z0, sag = 0.14, 0.035, 1.7, 0.36, 3.24, 0.12
    for side in (-1, 1):
        for i in range(4):
            x = side * (0.2 + i * pitch)
            z = z0 + sag * (x / 1.3) ** 2
            tilt = -math.degrees(math.atan(2 * sag * x / 1.3 ** 2))                           # follow the sag
            ob = k.torus(R, r, (x, 0.02, z), steel, rot=(0 if i % 2 == 0 else 90, tilt, 0), rough=0.3)
            ob.scale = (stretch, 1.0, 1.0)
    k.torus(0.26, 0.07, (0, 0.02, 3.05), gold, rot=(90, 0, 0), rough=0.25)                       # shackle
    k.box((0.7, 0.35, 0.6), (0, 0.02, 2.62), gold, rough=0.25, bevel=0.1)                        # body
    k.cyl(0.08, 0.05, (0, 0.21, 2.55), "#78350f", rot=(90, 0, 0), sides=12)                      # keyhole


def door_key(k):
    """Mayor Plank's big gold door key (1.2 long), readable on a phone."""
    gold = "#eab308"
    k.torus(0.22, 0.07, (0, -0.42, 0.08), gold, rough=0.25)                                       # bow
    k.box((0.12, 0.75, 0.1), (0, 0.12, 0.08), gold, rough=0.25, bevel=0.03)                       # shaft
    for y, w in ((0.38, 0.28), (0.18, 0.2)):
        k.box((w, 0.1, 0.1), (0.1 + w / 2 - 0.05, y, 0.08), gold, rough=0.25, bevel=0.02)          # teeth


def _wall_clock(k, hour):
    """The town hall's big wall clock (3.8 wide, face toward +y), hour hand on `hour`, minute hand on 12.
    Hang it in front of the set's own clock: pos (-10.5, -16.8, 8.9) (its centre is 1.9 up from the origin)."""
    cz = 1.9
    k.cyl(1.75, 0.2, (0, 0, cz), "#fdfcf7", rot=(90, 0, 0), sides=32, rough=0.4)
    k.torus(1.78, 0.17, (0, 0.05, cz), "#3b2a1a", rot=(90, 0, 0), rough=0.4)
    for i in range(12):
        a = math.radians(i * 30)
        k.box((0.12, 0.05, 0.34 if i % 3 == 0 else 0.18), (-1.4 * math.sin(a), 0.12, cz + 1.4 * math.cos(a)),
              "#1f2937", rot=(0, -i * 30, 0), bevel=0.0)
    k.box((0.12, 0.06, 1.0), (0, 0.16, cz + 0.45), "#111111", bevel=0.0)                          # minute hand
    a = math.radians(hour * 30)
    k.box((0.16, 0.06, 0.8), (-0.4 * math.sin(a), 0.2, cz + 0.4 * math.cos(a)), "#111111", rot=(0, -hour * 30, 0),
          bevel=0.0)                                                                                # hour hand
    k.sphere(0.13, (0, 0.22, cz), "#b45309")


def wall_clock_0(k):
    _wall_clock(k, 0)


def wall_clock_1(k):
    _wall_clock(k, 1)


def wall_clock_2(k):
    _wall_clock(k, 2)


def wall_clock_3(k):
    _wall_clock(k, 3)


def board_pile(k):
    """The heap of people-boards by the stage (3.6 x 3.0): planks, a surfboard, a snowboard, lying crossed,
    each with its worried little face. Dad's skateboard is a separate creature tossed on top."""
    import creatures
    # (kind, x, y, z, yaw, tilt-x, tilt-y, sad): a messy heap, boards crossing and leaning on each other so the
    # faces show from every side; the top ones tip toward the outside
    # layers 0.48 apart: a board's eyes stand ~0.22 off its face, so the board above must clear them
    for kind, x, y, z, yaw, tx, ty, sad in (
            ("plank", -0.7, 0.3, 0.0, 10, 0, 0, False), ("plank", 0.8, -0.4, 0.0, -35, 0, 0, True),
            ("surf", 0.0, 0.2, 0.48, 80, 3, -2, False), ("surf", -1.1, -0.3, 0.3, -15, 0, 5, True),
            ("plank", -0.3, -0.6, 0.96, -70, -3, 4, False), ("plank", 0.9, 0.1, 0.9, 105, 2, -5, False),
            ("snow", 0.4, 0.5, 1.42, 25, 4, 3, True)):
        sub = Kit("pile_" + kind)
        creatures.board(sub, kind=kind, flat=True, sad=sad)
        sub.root.parent = k.root
        sub.root.location = (x, y, z)
        sub.root.rotation_euler = (math.radians(tx), math.radians(ty), math.radians(yaw))


# ------------------------------------------------------------------ prizes, sky and snow (2026-12-15)

RAINBOW = ("#ef4444", "#f97316", "#facc15", "#22c55e", "#3b82f6", "#a855f7")
SNOW, SNOW_SHADE = "#f5f9ff", "#dde8f6"
GRASS, GRASS_LITE, GRASS_DARK = "#3fc43f", "#6fdc5a", "#2c9a33"
DIRT, DIRT_DARK, ROOT = "#6b4423", "#523218", "#c9a26b"


def _glass(color="#e0f2fe", alpha=0.22):
    """Clear glass: a glossy see-through material (blended)."""
    key = ("glass", color, alpha)
    if key not in _MATS:
        m = S.mat("prop_glass_%s" % color.strip("#"), color, 0.04)
        m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(m, attr, val)
                break
            except Exception:
                continue
        _MATS[key] = m
    return _MATS[key]


def _flat_emit(ob, color, strength=1.0):
    """Swap a part to a pure emissive material (sign panels: readable in any light, like plan "signs")."""
    key = ("emit", color, strength)
    if key not in _MATS:
        _MATS[key] = S.emit_mat("prop_e_%s" % color.strip("#"), color, strength)
    ob.data.materials[0] = _MATS[key]
    return ob


def _star_pts(r, inner=0.45, n=5):
    return [((r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / n),
             (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / n)) for i in range(2 * n)]


def _star(k, r, loc, color, depth=0.08, emit=0.3):
    """A chunky 5-point star standing up, facing +y."""
    return k.prism(_star_pts(r), depth, loc, color, rot=(90, 0, 0), rough=0.3, emit=emit)


def trophy(k):
    """The race kid's gold cup (hand prop, ~0.9 wide incl. handles, 1.25 tall): wooden base, stem, two loop handles,
    a star on the front. Shares the moon's gold on purpose (the brief)."""
    gold, gold2 = "#f6c343", "#d99a1e"
    k.box((0.8, 0.6, 0.24), (0, 0, 0.12), "#5b3a1e", rough=0.7, bevel=0.07)                     # base
    k.box((0.46, 0.04, 0.12), (0, 0.31, 0.12), gold, bevel=0.0)                                 # plaque
    k.cyl(0.26, 0.1, (0, 0, 0.29), gold2, r2=0.18, rough=0.3)                                   # foot
    k.cyl(0.07, 0.3, (0, 0, 0.48), gold2, sides=12, rough=0.3)                                  # stem
    k.sphere(0.12, (0, 0, 0.56), gold, rough=0.25)
    k.cyl(0.17, 0.58, (0, 0, 0.92), gold, r2=0.43, sides=28, rough=0.22, emit=0.25)              # cup
    k.torus(0.42, 0.05, (0, 0, 1.21), gold2, rough=0.25)                                         # rim
    k.cyl(0.38, 0.03, (0, 0, 1.2), "#a8721a", sides=28, bevel=0.0)                               # inside
    for sx in (-1, 1):
        k.torus(0.19, 0.055, (sx * 0.42, 0, 0.95), gold, rot=(90, 0, 0), rough=0.25)              # handles
    _star(k, 0.15, (0, 0.33, 0.95), "#fff7d6", depth=0.06, emit=0.6)


def lottery_ticket(k):
    """Grandpa's lottery ticket (hand prop, held up, face +y): white card, red print, a big gold star."""
    k.box((1.3, 0.05, 0.8), (0, 0, 0.4), "#fbfbf6", rough=0.7, bevel=0.02)
    for z in (0.06, 0.74):
        k.box((1.24, 0.06, 0.07), (0, 0, z), "#dc2626", bevel=0.0)                              # red bands
    k.box((0.6, 0.06, 0.13), (-0.28, 0, 0.58), "#dc2626", bevel=0.0)                           # "LOTTO"
    for j in range(2):                                                                           # number rows
        for i in range(3):
            k.cyl(0.07, 0.06, (-0.47 + i * 0.19, 0, 0.36 - j * 0.16), "#dc2626", rot=(90, 0, 0), sides=12, bevel=0.0)
    k.box(( 0.025, 0.06, 0.62), (0.08, 0, 0.4), "#e5a3a3", bevel=0.0)                           # tear line
    _star(k, 0.24, (0.36, 0, 0.4), "#f5b301", depth=0.09, emit=0.35)


def kazoo(k):
    """Bea's kazoo (hand prop, ~2x real size so it reads): a bright yellow tube along y with a red-capped turret."""
    yel, org = "#fde047", "#f59e0b"
    k.cyl(0.13, 1.3, (0, 0, 0.2), yel, r2=0.19, rot=(90, 0, 0), sides=18, rough=0.3)            # narrow end -y
    for y, r in ((-0.65, 0.14), (0.65, 0.2)):
        k.torus(r, 0.035, (0, y, 0.2), org, rot=(90, 0, 0), seg=18, ring=6, rough=0.3)
    k.cyl(0.13, 0.22, (0, 0.12, 0.4), yel, sides=16, rough=0.3)                                  # turret
    k.cyl(0.16, 0.07, (0, 0.12, 0.52), "#ef4444", sides=16, rough=0.3)                           # cap


def whistle(k):
    """The Referee's whistle (hand prop, ~2x real size so it reads; modelled on Roblox's own PE Whistle gear): a
    silver flat-topped mouthpiece along -y, the round chamber behind it (axis x), a dark slot on top, a lanyard ring
    at the back (+y)."""
    sil, dk = "#a9b0ba", "#2a2e35"
    k.cyl(0.22, 0.34, (0, 0.12, 0.22), sil, rot=(0, 90, 0), sides=24, rough=0.22)              # round chamber
    k.box((0.34, 0.62, 0.2), (0, -0.19, 0.34), sil, rough=0.22, bevel=0.04)                    # mouthpiece, flat top
    k.box((0.24, 0.04, 0.09), (0, -0.5, 0.34), dk, rough=0.6, bevel=0.0)                       # mouth opening
    k.box((0.2, 0.13, 0.03), (0, -0.03, 0.445), dk, rough=0.6, bevel=0.0)                      # the slot on top
    k.cyl(0.226, 0.02, (0.175, 0.12, 0.22), "#9aa1ab", rot=(0, 90, 0), sides=24, rough=0.3, bevel=0.0)  # rim
    k.torus(0.075, 0.022, (0, 0.38, 0.3), sil, rot=(0, 90, 0), seg=18, ring=6, rough=0.25)     # lanyard ring


def unicorn(k):
    """Bea's unicorn plush (hand prop, hugged; ~1.3 wide, 2.1 tall): a sitting white plush, rainbow mane and tail,
    gold horn, facing +y."""
    W, P, gold = "#fbfaff", "#f9a8d4", "#f6c343"
    k.sphere(0.5, (0, -0.05, 0.55), W, scale=(1.0, 0.9, 1.05), rough=0.95)                       # body
    for sx in (-1, 1):
        k.sphere(0.18, (sx * 0.27, 0.33, 0.18), W, scale=(1, 1.3, 0.9), rough=0.95)              # front legs
        k.sphere(0.12, (sx * 0.27, 0.53, 0.14), "#d8b4fe", rough=0.6)                            # hooves
        k.sphere(0.22, (sx * 0.4, -0.12, 0.22), W, scale=(1, 1.2, 0.8), rough=0.95)              # haunches
    k.sphere(0.42, (0, 0.12, 1.22), W, rough=0.95)                                               # head
    k.sphere(0.26, (0, 0.46, 1.08), W, scale=(1, 1, 0.82), rough=0.95)                           # snout
    for sx in (-1, 1):
        k.sphere(0.05, (sx * 0.1, 0.7, 1.1), P, rough=0.6)                                       # nostrils
        k.sphere(0.08, (sx * 0.19, 0.44, 1.34), "#111111", rough=0.2)                            # eyes
        k.sphere(0.03, (sx * 0.17, 0.51, 1.37), "#ffffff", emit=0.5)
        k.sphere(0.09, (sx * 0.3, 0.38, 1.15), P, scale=(1, 0.5, 0.8), rough=0.8)                # cheeks
        k.cyl(0.11, 0.28, (sx * 0.24, 0.02, 1.62), W, r2=0.02, rot=(0, sx * 18, 0), sides=10)    # ears
    k.cyl(0.11, 0.55, (0, 0.34, 1.8), gold, r2=0.015, rot=(-25, 0, 0), sides=14, rough=0.25, emit=0.3)   # horn
    for i, c in enumerate(RAINBOW):                                                              # mane down the back
        a = math.radians(-10 - i * 24)
        k.sphere(0.15, (0, 0.12 + 0.44 * math.sin(a), 1.22 + 0.44 * math.cos(a)), c, rough=0.8)
    for i, c in enumerate(RAINBOW[::2]):                                                         # tail
        k.sphere(0.15, (0.05 * i, -0.55 - 0.08 * i, 0.4 + 0.08 * i), c, scale=(1, 1, 1.3), rough=0.8)


def _slime_jar(k, lid):
    purple, lilac = "#a020f0", "#c77dff"
    k.cyl(0.42, 0.75, (0, 0, 0.44), purple, sides=24, rough=0.15)                                # slime inside
    for (x, y, z, r) in ((0.15, 0.25, 0.5, 0.1), (-0.2, 0.22, 0.7, 0.08), (0.05, 0.3, 0.3, 0.07)):
        k.sphere(r, (x, y, z), lilac, rough=0.1, emit=0.3)                                       # bubbles
    for (x, z) in ((-0.1, 0.55), (0.22, 0.75), (-0.28, 0.35), (0.3, 0.42)):
        k.sphere(0.035, (x, 0.43, z), "#fff3b0", emit=2.0)                                       # glitter
    g = k.cyl(0.47, 1.0, (0, 0, 0.5), "#e0f2fe", sides=24, rough=0.05, bevel=0.05)               # the glass
    g.data.materials[0] = _glass()
    k.torus(0.45, 0.05, (0, 0, 1.0), "#e0f2fe", seg=24, ring=6, rough=0.1)                       # rim
    k.box((0.07, 0.03, 0.6), (-0.25, 0.44, 0.55), "#ffffff", rot=(0, 0, -30), emit=1.2, bevel=0.0)   # shine
    if lid:
        k.cyl(0.52, 0.24, (0, 0, 1.1), "#ec4899", sides=24, rough=0.4, bevel=0.06)               # lid
        for i in range(12):
            a = 2 * math.pi * i / 12
            k.box((0.05, 0.05, 0.2), (0.52 * math.cos(a), 0.52 * math.sin(a), 1.1), "#db2777",
                  rot=(0, 0, math.degrees(a)), bevel=0.0)
    else:                                                                                        # oozing over the rim
        k.sphere(0.42, (0, 0, 0.88), purple, scale=(1, 1, 0.55), rough=0.15)
        for (x, y, z, r) in ((0.0, 0.05, 1.12, 0.26), (0.32, 0.28, 0.98, 0.17), (0.42, 0.36, 0.72, 0.11),
                             (-0.25, 0.32, 1.0, 0.15), (-0.3, 0.38, 0.8, 0.09)):
            k.sphere(r, (x, y, z), purple, scale=(1, 1, 1.15), rough=0.15)
        k.sphere(0.06, (0.08, 0.2, 1.3), "#fff3b0", emit=2.0)


def slime_jar(k):
    """A clear jar of glittery purple slime with a pink lid (hand prop)."""
    _slime_jar(k, True)


def slime_jar_open(k):
    """The same jar, lid off, slime bulging and oozing over the rim."""
    _slime_jar(k, False)


def santa_hat(k):
    """Dad's Santa hat (worn, verb "wear"): white fur band, a red cone that flops over to the side, white pompom."""
    red, W = "#d61f1f", "#fbfbfb"
    k.cyl(0.84, 0.36, (0, 0, 0.18), W, sides=28, rough=0.95, bevel=0.12)                        # fur band
    k.torus(0.84, 0.13, (0, 0, 0.2), W, seg=28, ring=8, rough=0.95)
    k.cyl(0.76, 0.75, (0, 0, 0.72), red, r2=0.46, sides=24, rough=0.8)                           # body
    p = (0.0, -0.05, 1.08)
    for (r1, r2, L, a) in ((0.46, 0.33, 0.5, 30), (0.33, 0.2, 0.5, 75), (0.2, 0.11, 0.45, 120)):  # the flop
        d = (math.sin(math.radians(a)), 0.0, math.cos(math.radians(a)))
        k.sphere(r1, p, red, rough=0.8)
        k.cyl(r1, L, (p[0] + d[0] * L / 2, p[1], p[2] + d[2] * L / 2), red, r2=r2, rot=(0, a, 0), sides=18, rough=0.8)
        p = (p[0] + d[0] * L, p[1], p[2] + d[2] * L)
    k.sphere(0.25, (p[0] + 0.05, p[1], p[2] - 0.05), W, rough=0.95)                             # pompom


# ------------------------------------------------------------------ New Year's props (2026-12-22)

def saucepan(k):
    """A steel saucepan held out by its long handle (hand prop; "saucepan:left" = in the left hand): the handle runs
    from the fist along +y and meets the pan (r 0.6, 0.75 tall) just under the rim, so the pan hangs below the fist
    (the fist stays at the origin). Two of them + "clap" = banging pots."""
    steel, steel2, black = "#aeb5bf", "#8d949e", "#1f1f22"
    dz = -0.25                                                                                 # pan centre under the handle
    k.box((0.2, 1.0, 0.16), (0, 0.5, 0.0), black, rough=0.5, bevel=0.06)                      # handle
    k.cyl(0.6, 0.75, (0, 1.6, dz), steel, sides=24, rough=0.25)                               # body
    k.torus(0.6, 0.05, (0, 1.6, dz + 0.37), steel2, seg=24, ring=6, rough=0.25)               # rim
    k.cyl(0.52, 0.03, (0, 1.6, dz + 0.34), "#3b3f45", sides=24, rough=0.6, bevel=0.0)         # the dark inside
    k.cyl(0.56, 0.05, (0, 1.6, dz - 0.36), steel2, sides=24, rough=0.3, bevel=0.0)            # base


def party_horn(k, opts=(), hm=None):
    """A New Year's blowout horn (hand prop, held at the mouth with the "shush" pose): a gold mouthpiece along +y
    from the fist and a round striped paper tube, all in the y-z plane. "party_horn" = rolled up: the tube runs
    forward off the collar and curls down into a tight flat spiral (2 turns) hanging under it; "party_horn:out" =
    blown: the tube shoots out ~2.4 long, tapering and drooping a little, and the last bit stays curled under."""
    import math
    gold, pink, white = "#facc15", "#ec4899", "#fdf2f8"
    k.cyl(0.1, 0.5, (0, 0.25, 0), gold, rot=(90, 0, 0), r2=0.13, sides=14, rough=0.3, emit=0.15)  # mouthpiece
    k.cyl(0.16, 0.12, (0, 0.55, 0), pink, rot=(90, 0, 0), sides=16, rough=0.5)                     # collar

    def spiral(c, r0, r1, turns, n):
        """Points on a flat spiral round c=(y, z), starting at its top and going forward (+y) then down."""
        return [(0.0, c[0] + (r0 + (r1 - r0) * t) * math.cos(math.pi / 2 - t * turns * 2 * math.pi),
                 c[1] + (r0 + (r1 - r0) * t) * math.sin(math.pi / 2 - t * turns * 2 * math.pi))
                for t in (i / n for i in range(n + 1))]

    if "out" in opts:
        L, drop = 2.4, 0.28                                       # the straight-ish run: length, droop at its end
        run = [(0.0, 0.61 + L * t, -drop * t * t) for t in (i / 24 for i in range(25))]
        ey, ez = run[-1][1], run[-1][2]
        dz = 2 * drop / L                                         # the slope at the end of the run (down)
        r0 = 0.2                                                  # the curl starts heading along the run
        c = (ey - r0 * dz / math.hypot(1, dz), ez - r0 / math.hypot(1, dz))   # below and just behind the end
        a0 = math.atan2(ez - c[1], ey - c[0])
        curl = [(0.0, c[0] + r * math.cos(a), c[1] + r * math.sin(a))
                for t in (i / 14 for i in range(1, 15))
                for r, a in [(r0 * (1 - 0.55 * t), a0 - t * 1.3 * 2 * math.pi)]]
        pts, r_of = run + curl, lambda i: 0.12 - 0.04 * i / (len(run) + len(curl))
    else:
        pts = [(0.0, 0.61, 0.0)] + spiral((0.61, -0.36), 0.36, 0.1, 2.0, 56)
        r_of = lambda i: 0.065
    # One smooth swept tube: a ring of vertices at every point, one mesh per stripe (3 steps long), the stripes
    # sharing their end rings so the seams are clean.
    from mathutils import Vector
    P, X, sides = [Vector(p) for p in pts], Vector((1, 0, 0)), 16
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = t.cross(X)
        rings.append([p + r_of(i) * (math.cos(a) * X + math.sin(a) * n)
                      for a in (j * 2 * math.pi / sides for j in range(sides))])
    for s0 in range(0, len(P) - 1, 3):
        bm = bmesh.new()
        vs = [[bm.verts.new(v) for v in rings[i]] for i in range(s0, min(s0 + 3, len(P) - 1) + 1)]
        for ra, rb in zip(vs, vs[1:]):
            for j in range(sides):
                bm.faces.new((ra[j], ra[(j + 1) % sides], rb[(j + 1) % sides], rb[j]))
        k._ob(bm, pink if (s0 // 3) % 2 == 0 else white, (0, 0, 0), (0, 0, 0), 0.6, 0.0, 0.0, True)
    k.sphere(r_of(len(P) - 1), tuple(pts[-1]), pink if ((len(P) - 2) // 3) % 2 == 0 else white, rough=0.6)  # tip


def jump_banner(k):
    """The square's "JUMP AT TWELVE!" banner (placed; faces +y, base at z 0: hang it with its base z, ~9): a red cloth
    14 wide x 2.6 tall, gold hems, white letters, rope ties at the corners."""
    import sets_school
    W, H = 14.0, 2.6
    red, gold, rope = "#c81e3a", "#facc15", "#8a6a3c"
    k.box((W, 0.08, H), (0, 0, H / 2), red, rough=0.9, bevel=0.0)
    for z in (0.08, H - 0.08):
        k.box((W, 0.12, 0.14), (0, 0.02, z), gold, rough=0.5, emit=0.2, bevel=0.0)
    for x, dx in ((W / 2, 0.5), (-W / 2, -0.5)):
        for z, dz in ((H - 0.1, 0.4), (0.1, -0.3)):
            k.tube([(x - dx * 0.2, 0.02, z - dz * 0.2), (x + dx, 0.02, z + dz)], 0.05, rope, sides=8, joints=False)
    t = sets_school.center_caps(sets_school.text("JUMP AT TWELVE!", (0.0, 0.07, H / 2), 1.3, "#ffffff", extrude=0.02,
                                                 emit=1.4))
    t.parent = k.root


def pocket_phone(k):
    """A phone ringing in a coat pocket (placed; faces +y, base at z 0): a dark phone 0.7 x 1.15 with a
    bright screen reading "LEO" over a green answer button, and a small soft blue point light in front of the screen
    that spills onto the coat (it rides the prop's path). Put it at someone's hip just in front of the body and buzz
    it with a jittery prop "path"."""
    import sets_school
    k.box((0.7, 0.1, 1.15), (0, 0, 0.575), "#111827", rough=0.4, bevel=0.06)
    k.box((0.6, 0.02, 1.0), (0, 0.055, 0.6), "#7dd3fc", emit=2.2, bevel=0.0)                   # lit screen
    k.cyl(0.11, 0.02, (0, 0.07, 0.24), "#22c55e", rot=(90, 0, 0), emit=2.5, bevel=0.0)          # answer button
    _part_light(k.root, "#7dd3fc", 120.0, (0, 0.7, 0.6))                                          # the glow on the coat
    t = sets_school.center_caps(sets_school.text("LEO", (0.0, 0.075, 0.72), 0.3, "#0f172a", extrude=0.01))
    t.parent = k.root


def robe_pass(k):
    """The Old Year's robe filling a window as he walks past outside (faces +y, 2.6 x 4.8, base at z 0):
    grey cloth with darker folds and a slice of his gold sash. Slide it across between a window card and its cross
    bars (living_room: y -11.5, z 4.6, x -2.3..+2.3 keeps it inside the 7-wide glass)."""
    W, H = 2.6, 4.8
    k.box((W, 0.03, H), (0, 0, H / 2), "#868a94", rough=0.95, emit=0.18, bevel=0.0)
    for x in (-0.75, 0.15, 0.95):                                                                # folds
        k.box((0.16, 0.035, H), (x, 0.005, H / 2), "#555963", rough=0.95, emit=0.05, bevel=0.0)
    k.box((W * 1.3, 0.04, 0.55), (0, 0.01, 3.2), "#d4a017", rot=(0, 28, 0), rough=0.4, emit=0.25, bevel=0.0)  # sash
    k.box((W, 0.04, 0.22), (0, 0.01, 1.2), "#a08660", rough=0.8, bevel=0.0)                      # rope belt


def coffee_table(k):
    """A low wooden coffee table (3.6 x 1.8, top z 1.2: put mugs at z 1.2), four turned legs, a lower shelf."""
    wood, dark = "#8a5a35", "#6e4527"
    k.box((3.6, 1.8, 0.18), (0, 0, 1.11), wood, rough=0.5, bevel=0.06)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.2, 0.2, 1.06), (sx * 1.55, sy * 0.7, 0.53), dark, rough=0.55, bevel=0.04)   # top inside the slab
    k.box((3.2, 1.4, 0.1), (0, 0, 0.32), dark, rough=0.6, bevel=0.02)                          # shelf


def kitchen_chair(k):
    """A wooden kitchen chair carried to the square (faces +y; seat top z 1.7, propinfo seat_h): people stand on it
    for the countdown (z 1.7) and hop off at twelve. 2.0 x 2.0 x 4.1, two back slats on the -y side."""
    wood, wood2 = "#a0683a", "#8a5730"
    k.box((2.0, 2.0, 0.22), (0, 0, 1.59), wood, rough=0.6, bevel=0.06)                       # seat
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.22, 0.22, 1.5), (sx * 0.82, sy * 0.82, 0.75), wood2, rough=0.6, bevel=0.04)
        k.box((0.22, 0.22, 2.6), (sx * 0.82, -0.86, 2.9), wood2, rough=0.6, bevel=0.04)         # back posts (into the seat)
    for z in (2.6, 3.6):
        k.box((1.6, 0.16, 0.45), (0, -0.86, z), wood, rough=0.6, bevel=0.05)                   # back slats
    k.box((1.5, 0.14, 0.14), (0, 0.82, 0.45), wood2, rough=0.6, bevel=0.02)                   # a stretcher


def ceiling_hole(k):
    """The hole the Old Year tears in Mr. Fogg's ceiling (placed just under the ceiling, e.g. z 10.9; it faces DOWN):
    a jagged opening ~6 across showing the night sky and a star, torn plaster flaps and broken lath round the rim
    hanging down. Swap it on with "show" at the word; plaster_chunk props on paths fall from it."""
    rng = __import__("random").Random(11)
    pts = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        r = 3.0 * (0.78 + 0.3 * rng.random())
        pts.append((r * math.cos(a), r * math.sin(a)))
    k.prism(pts, 0.04, (0, 0, -0.02), "#0b1430", emit=0.6, rough=0.9)                        # the sky through it
    k.box((0.25, 0.25, 0.03), (0.8, -0.6, -0.06), "#ffffff", emit=3.0, bevel=0.0)              # a star
    plaster, lath = "#efe8dc", "#7a5a3a"
    for i, (x, y) in enumerate(pts):
        a = math.degrees(math.atan2(y, x))
        k.box((1.4, 0.7, 0.12), (x * 1.05, y * 1.05, -0.25), plaster, rot=(rng.uniform(-35, 35), rng.uniform(20, 55),
                                                                            a), rough=0.9, bevel=0.03)
        if i % 3 == 0:
            k.box((0.12, 1.8, 0.1), (x * 0.95, y * 0.95, -0.55), lath, rot=(rng.uniform(30, 60), 0, a), rough=0.8,
                  bevel=0.0)


def plaster_chunk(k):
    """A broken lump of ceiling plaster (~0.9 across) with a bit of lath stuck to it: falling debris on paths."""
    k.box((0.9, 0.7, 0.22), (0, 0, 0.11), "#efe8dc", rot=(8, -12, 20), rough=0.9, bevel=0.05)
    k.box((0.5, 0.4, 0.18), (0.25, 0.2, 0.28), "#e2d9c8", rot=(-15, 10, 40), rough=0.9, bevel=0.04)
    k.box((0.1, 0.9, 0.08), (-0.2, 0.0, 0.3), "#7a5a3a", rot=(0, 0, 35), rough=0.8, bevel=0.0)


def rooftop(k):
    """A snowy roof slab with its gable end and two lit windows below (~10 wide, 6 deep, 6 tall, faces +y): slide
    several up on paths past the fallers for "falling past the rooftops"."""
    wall, snow, trim = "#b8604f", "#f1f5fb", "#5b3a29"
    k.box((10.0, 6.0, 2.6), (0, 0, 1.3), wall, rough=0.85, bevel=0.1)
    k.prism([(-5.6, 0), (5.6, 0), (0, 3.2)], 6.6, (0, 0, 2.6), snow, rot=(90, 0, 0), rough=0.6)   # snowy gable roof
    k.prism([(-5.0, 0), (5.0, 0), (0, 2.8)], 0.1, (0, 3.32, 2.6), trim, rot=(90, 0, 0), rough=0.7)
    for x in (-2.6, 2.6):
        k.box((1.5, 0.12, 1.4), (x, 3.03, 1.3), "#ffc46b", emit=4.0, bevel=0.0)                  # lit windows
    k.box((1.3, 1.3, 3.2), (3.2, -1.0, 4.4), "#8e3b2e", rough=0.85, bevel=0.08)                  # a chimney
    k.box((1.5, 1.5, 0.35), (3.2, -1.0, 6.05), snow, rough=0.6, bevel=0.1)


def chimney(k):
    """A tall brick chimney stack with a snow cap and a dark flue (2.4 x 2.4 x 5.5): slides past the fallers."""
    brick, mortar, snow = "#9c4433", "#c9b8a8", "#f1f5fb"
    k.box((2.2, 2.2, 5.0), (0, 0, 2.5), brick, rough=0.9, bevel=0.08)
    for z in (1.0, 2.0, 3.0, 4.0):
        k.box((2.24, 2.24, 0.08), (0, 0, z), mortar, rough=0.9, bevel=0.0)
    k.box((2.5, 2.5, 0.4), (0, 0, 5.15), snow, rough=0.6, bevel=0.12)
    k.box((1.1, 1.1, 0.1), (0, 0, 5.36), "#1a1414", rough=0.9, bevel=0.0)


ARMCHAIRS = {"olive": ("#6f7a4c", "#5b6540"), "rose": ("#b5525e", "#9a4350"), "blue": ("#4a6a9a", "#3d5a85"),
             "brown": ("#7a5236", "#664429")}


def armchair(k, opts=(), hm=None):
    """2026-12-22: an overstuffed armchair facing +y, 3.2 wide x 3.0 deep x 3.6 tall, seat cushion top at
    z ~1.55 (propinfo seat_h: sit with {"do": "sit", "on": "armchair"}). "armchair[:olive|rose|blue|brown]" (olive =
    Mr. Fogg's, rose = Grandma's). Rolled arms, a tall back with a cushion, four short wooden feet."""
    c, c2 = ARMCHAIRS[next((o for o in opts if o in ARMCHAIRS), "olive")]
    wood = "#4a2e1a"
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.14, 0.28, (sx * 1.3, sy * 1.15, 0.14), wood, r2=0.1, sides=10, rough=0.5, bevel=0.0)
    k.box((3.2, 2.9, 1.0), (0, 0.0, 0.78), c2, rough=0.9, bevel=0.25)                       # base
    k.box((2.25, 2.3, 0.38), (0, 0.25, 1.38), c, rough=0.9, bevel=0.16)                     # seat cushion
    k.box((3.2, 0.75, 2.45), (0, -1.08, 2.4), c2, rough=0.9, bevel=0.3)                     # back
    k.box((2.2, 0.42, 1.7), (0, -0.55, 2.4), c, rough=0.9, bevel=0.18)                      # back cushion
    for sx in (-1, 1):
        k.box((0.55, 2.8, 1.0), (sx * 1.33, 0.05, 1.72), c2, rough=0.9, bevel=0.2)          # arms
        k.cyl(0.33, 2.85, (sx * 1.33, 0.08, 2.22), c, rot=(90, 0, 0), sides=16, rough=0.9, bevel=0.04)  # rolls
        k.box((0.75, 0.12, 0.75), (sx * 1.33, 1.5, 2.08), c2, rough=0.9, bevel=0.12)        # roll fronts
    for j in range(5):                                                                      # buttons on the back
        k.sphere(0.06, (-0.7 + j * 0.35, -0.33, 2.85 - (j % 2) * 0.45), c2, rough=0.6)


PARTY_HATS = {"gold": ("#facc15", "#e11d48"), "pink": ("#f472b6", "#fde047"), "blue": ("#3b82f6", "#facc15"),
              "green": ("#22c55e", "#f8fafc"), "purple": ("#a855f7", "#facc15"), "red": ("#ef4444", "#f8fafc")}


def party_hat(k, opts=(), hm=None):
    """2026-12-22: a cone party hat (worn, verb "wear"): "party_hat[:gold|pink|blue|green|purple|red]
    [:crooked]". A shiny cone 1.55 tall on a 0.62 base, two stripes and a rim in the trim colour, a pompom on top.
    crooked = knocked sideways (tipped ~24 deg toward +x), for after the snowbank landing."""
    body, trim = PARTY_HATS[next((o for o in opts if o in PARTY_HATS), "gold")]
    piv = _empty(k, "hat_tilt")
    H, R0, R1 = 1.55, 0.62, 0.05

    def r_at(z):
        return R0 + (R1 - R0) * z / H

    obs = [k.cyl(R0, H, (0, 0, H / 2), body, r2=R1, sides=28, rough=0.35, bevel=0.0)]
    for z in (0.42, 0.92):                                                                       # stripes
        obs.append(k.cyl(r_at(z - 0.07) + 0.02, 0.14, (0, 0, z), trim, r2=r_at(z + 0.07) + 0.02, sides=28,
                         rough=0.4, bevel=0.0))
    obs.append(k.torus(R0, 0.07, (0, 0, 0.04), trim, seg=28, ring=8, rough=0.4))                 # rim
    obs.append(k.sphere(0.21, (0, 0, H + 0.08), trim, rough=0.9))                                # pompom
    for a in (20, 140, 260):                                                                     # a few dots
        z = 0.67
        r = r_at(z) + 0.02
        obs.append(k.sphere(0.07, (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), trim,
                            rough=0.4))
    for o in obs:
        o.parent = piv
    if "crooked" in opts:
        piv.rotation_euler = (0, math.radians(24), 0)
        piv.location = (0.28, 0.0, -0.08)


def _grass_blades(k, pts, h, color, tilt):
    """A row of chunky grass blades (thin boxes) at pts, hanging/standing h long, tilted by tilt (deg, x, y)."""
    for (x, y, z) in pts:
        k.box((0.12, 0.07, h), (x, y, z), color, rot=tilt, rough=0.85, bevel=0.02)


def lawn_patch(k):
    """Mr. Grump's lawn (6 x 6, top at z ~1.0): mowed bright-green turf on a slab of brown dirt, roots and dirt clods
    hanging underneath (reads from below when it's lifted). Set it flush in the snow with pos z -0.95."""
    rng = random.Random(61)
    k.box((5.9, 5.9, 0.68), (0, 0, 0.34), DIRT, rough=0.95, bevel=0.14)                         # dirt
    k.box((6.0, 6.0, 0.34), (0, 0, 0.8), GRASS, rough=0.9, bevel=0.1)                           # turf
    for i in range(6):                                                                          # mowing stripes
        k.box((0.98, 5.8, 0.04), (-2.45 + i * 0.98, 0, 0.975), GRASS_LITE if i % 2 else GRASS, rough=0.9, bevel=0.0)
    for _ in range(22):                                                                         # tufts on top
        x, y = rng.uniform(-2.7, 2.7), rng.uniform(-2.7, 2.7)
        k.cyl(0.1, 0.24, (x, y, 1.08), GRASS_DARK, r2=0.0, sides=5, rough=0.9, bevel=0.0, smooth=False)
    for s in (-1, 1):                                                                           # grass fringe on the edges
        _grass_blades(k, [(-2.75 + 0.5 * i, s * 3.02, 0.72) for i in range(12)], 0.4, GRASS_DARK, (s * -12, 0, 0))
        _grass_blades(k, [(s * 3.02, -2.75 + 0.5 * i, 0.72) for i in range(12)], 0.4, GRASS_DARK, (0, s * 12, 0))
    for _ in range(14):                                                                         # dirt clods underneath
        k.sphere(rng.uniform(0.3, 0.6), (rng.uniform(-2.4, 2.4), rng.uniform(-2.4, 2.4), 0.02), DIRT_DARK,
                 scale=(1.2, 1.0, 0.5), rough=0.95)
    for _ in range(8):                                                                          # pebbles
        k.sphere(0.13, (rng.uniform(-2.6, 2.6), rng.uniform(-2.6, 2.6), -0.08), "#9a8f84", rough=0.9)
    for _ in range(16):                                                                         # roots hanging down
        x, y = rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)
        L = rng.uniform(0.5, 1.0)
        pts = [(x, y, 0.05)]
        for j in range(3):
            x += rng.uniform(-0.2, 0.2)
            y += rng.uniform(-0.2, 0.2)
            pts.append((x, y, 0.05 - L * (j + 1) / 3))
        k.tube(pts, 0.045 if L > 0.75 else 0.035, ROOT, sides=6, rough=0.9)
    for s in (-1, 1):                                                                           # roots poking out the sides
        for i in range(3):
            k.cyl(0.04, 0.5, (rng.uniform(-2.2, 2.2), s * 3.05, 0.3), ROOT, rot=(90 + s * 25, 0, 0), sides=6, bevel=0.0)
            k.cyl(0.04, 0.5, (s * 3.05, rng.uniform(-2.2, 2.2), 0.25), ROOT, rot=(0, 90 - s * 25, 0), sides=6, bevel=0.0)


def lawn_hat(k):
    """The lawn slab, flopped over Mr. Grump's head (worn, verb "wear"): a grass cap with soft flaps draping down the
    sides and back, dirt showing under the edges, a short grass fringe over his brows (the face stays clear)."""
    rng = random.Random(62)
    h = 0.78                                                                                     # half-width (head ~1.3)
    w = 2 * h
    k.box((w - 0.1, w - 0.1, 0.2), (0, 0, 0.1), DIRT, rough=0.95, bevel=0.08)                   # dirt underside
    k.box((w, w, 0.28), (0, 0, 0.32), GRASS, rough=0.9, bevel=0.12)                             # grass top
    th = 80.0
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    # drooping grass flaps: (hinge, down-the-flap u, flap length, along-x?, rot), a dirt strip on each torn edge
    for (hinge, u, L, along_y, rot) in (
            ((h, 0, 0.36), (c, 0, -s), 0.85, True, (0, th, 0)),
            ((-h, 0, 0.36), (-c, 0, -s), 0.85, True, (0, -th, 0)),
            ((0, -h, 0.36), (0, -c, -s), 1.15, False, (th, 0, 0))):
        size = (L, w, 0.22) if along_y else (w, L, 0.22)
        k.box(size, tuple(hinge[i] + u[i] * L / 2 for i in range(3)), GRASS, rot=rot, rough=0.9, bevel=0.1)
        dsz = (0.2, w - 0.04, 0.25) if along_y else (w - 0.04, 0.2, 0.25)
        k.box(dsz, tuple(hinge[i] + u[i] * (L + 0.04) for i in range(3)), DIRT, rot=rot, rough=0.95, bevel=0.08)
        k.tube([tuple(hinge[i] + u[i] * (L + 0.1) for i in range(3)),
                tuple(hinge[i] + u[i] * (L + 0.38) + (0.05 if i == 0 else 0) for i in range(3))], 0.03, ROOT, sides=6)
    for (x, y) in ((h, -h), (-h, -h)):                                                          # soft back corners
        k.sphere(0.24, (x, y, 0.2), GRASS, scale=(1, 1, 1.3), rough=0.9)
    for i in range(4):                                                                           # mowing stripes
        k.box((w / 4 - 0.02, w - 0.1, 0.03), (-h + w / 8 + i * w / 4, 0, 0.475), GRASS_LITE if i % 2 else GRASS,
              rough=0.9, bevel=0.0)
    for i in range(11):                                                                          # fringe over the brows
        x = -h + 0.08 + (w - 0.16) * i / 10
        L = 0.2 + 0.07 * (i % 3 == 1)
        k.cyl(0.075, L, (x, h + 0.08, 0.36 - L / 2), GRASS_DARK if i % 2 else GRASS, r2=0.0, rot=(180 + 15, 0, 0),
              sides=5, rough=0.9, bevel=0.0, smooth=False)
    for _ in range(11):                                                                          # tufts
        k.cyl(0.08, 0.24, (rng.uniform(-h + 0.1, h - 0.1), rng.uniform(-h + 0.1, h - 0.1), 0.58), GRASS_DARK, r2=0.0,
              sides=5, bevel=0.0, smooth=False)


def snowbank(k):
    """A big soft snowbank (~14 x 6, 4 tall) for the chain to crash into: lumpy white mounds, blue-white in shade."""
    rng = random.Random(71)
    k.sphere(1.0, (0, 0, -0.6), SNOW, scale=(6.6, 2.8, 4.6), rough=0.7)
    for i in range(9):
        x = -5.6 + i * 1.4 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(1.3, 2.0) * (1 - abs(x) / 14)
        k.sphere(r, (x, rng.uniform(-1.2, 1.2), 2.2 * (1 - abs(x) / 8.5) + 0.3), SNOW if i % 3 else SNOW_SHADE,
                 scale=(1.2, 1.0, 0.8), rough=0.7)
    for _ in range(10):                                                                          # loose clumps
        a = rng.uniform(0, 2 * math.pi)
        k.blob(rng.uniform(0.3, 0.55), (6.6 * math.cos(a), 3.0 * math.sin(a), 0.15), SNOW_SHADE, scale=(1, 1, 0.7))


def moon_crater(k):
    """A ring of thrown-up snow (12 across, 1.8 tall) where the moon lands; the moon sits in the middle (inner
    radius ~4.6). Brown dirt thrown up on the inner lip."""
    rng = random.Random(81)
    k.cyl(4.7, 0.05, (0, 0, 0.03), "#b9c7da", sides=36, rough=0.8, bevel=0.0)                   # packed floor
    rim = k.torus(5.3, 0.85, (0, 0, 0.35), SNOW, seg=36, ring=10, rough=0.7)
    rim.scale = (1, 1, 1.2)
    k.torus(4.6, 0.32, (0, 0, 0.3), DIRT, seg=36, ring=8, rough=0.95).scale = (1, 1, 0.8)        # dirt lip
    for i in range(26):                                                                          # thrown-up chunks
        a = 2 * math.pi * i / 26 + rng.uniform(-0.08, 0.08)
        rr = rng.uniform(4.9, 5.9)
        sz = rng.uniform(0.7, 1.4)
        k.box((sz, sz * 0.8, sz * 0.7), (rr * math.cos(a), rr * math.sin(a), 0.7 + rng.uniform(0, 0.5)),
              SNOW if i % 3 else SNOW_SHADE, rot=(rng.uniform(-30, 30), 25, math.degrees(a)), rough=0.7, bevel=0.2)
    for _ in range(16):                                                                          # spray beyond the rim
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(6.3, 7.4)
        k.blob(rng.uniform(0.2, 0.45), (rr * math.cos(a), rr * math.sin(a), 0.1), SNOW, scale=(1, 1, 0.6))
    for _ in range(8):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(5.6, 6.8)
        k.blob(0.18, (rr * math.cos(a), rr * math.sin(a), 0.1), DIRT_DARK, scale=(1, 1, 0.6))


def _cloud(k, w, seed):
    """Chunky faceted cloud w wide (base at z 0): white puffs on a flat pale-pink underside."""
    rng = random.Random(seed)
    s = w / 10.0
    k.blob(1.0, (0, 0, 0.75 * s), "#f9c9d6", scale=(w * 0.47, 1.9 * s, 0.75 * s), rough=0.9, emit=0.25)   # underside
    n = max(3, int(w / 2.2))
    for i in range(n):
        x = -w * 0.38 + w * 0.76 * i / (n - 1)
        r = (1.55 + 0.6 * (1 - abs(x) / (w / 2))) * s * rng.uniform(0.9, 1.1)
        k.blob(r, (x, rng.uniform(-0.3, 0.3) * s, 1.3 * s + r * 0.35), "#ffffff", rough=0.9, emit=0.35,
               rot=(0, 0, rng.uniform(0, 60)))
    for x in (-0.13 * w, 0.12 * w):                                                              # the top puffs
        k.blob(2.0 * s, (x, 0.1 * s, 2.6 * s), "#ffffff", rough=0.9, emit=0.35, rot=(0, 0, rng.uniform(0, 60)))


def cloud(k):
    _cloud(k, 10.0, 1)


def cloud_big(k):
    _cloud(k, 18.0, 2)


def cloud_small(k):
    _cloud(k, 6.0, 3)


def snowy_pine(k):
    """A tall snowy pine (8 wide, 14.5 tall): 4 faceted green tiers, each with a thick snow cap and snow lumps on
    the rim. Slide a row of them down past the chain for "the treetops"."""
    green, green2 = "#1f6b3a", "#2a7d45"
    k.box((1.2, 1.2, 2.6), (0, 0, 1.3), "#6b4423", rough=0.9, bevel=0.15)
    for i, (R, z0, h) in enumerate(((4.0, 2.0, 4.8), (3.2, 4.9, 4.4), (2.4, 7.6, 4.0), (1.6, 10.2, 4.3))):
        k.cyl(R, h, (0, 0, z0 + h / 2), green if i % 2 == 0 else green2, r2=0.0, sides=8, rough=0.9, bevel=0.0,
              smooth=False)
        f = 0.5 if i < 3 else 0.6                                                                # top part capped
        k.cyl(R * f * 1.07, h * f, (0, 0, z0 + h * (1 - f) + h * f / 2), SNOW, r2=0.0, sides=8, rough=0.7,
              bevel=0.0, smooth=False)
        for j in range(4):                                                                       # lumps on the rim
            a = math.radians(22.5 + 90 * j + i * 30)
            k.blob(0.35 + 0.08 * R, (R * 0.8 * math.cos(a), R * 0.8 * math.sin(a), z0 + 0.45), SNOW, scale=(1.3, 1.3, 0.6))


def window_frame(k):
    """A house-front window (8.8 wide, ~9.3 tall, front +y): blue siding around an open, warm-lit opening (x -2.2..2.2,
    z 2.4..6.0, no glass or bars so the room behind reads), white trim, a snowy sill, curtains tied back, a wreath
    above. Stand it in front of a room set to shoot through it."""
    wall, groove, trim = "#6f97c4", "#5a80ab", "#f8fafc"
    warm = "#ffcf7a"
    for (w, h, x, z) in ((2.2, 8.6, -3.3, 4.3), (2.2, 8.6, 3.3, 4.3), (4.4, 2.4, 0, 1.2), (4.4, 2.6, 0, 7.3)):
        k.box((w, 0.5, h), (x, 0, z), wall, rough=0.85, bevel=0.03)
    for z in [0.5 + 0.6 * i for i in range(14)]:                                                 # siding grooves
        if 2.2 < z < 6.2:
            for x in (-3.3, 3.3):
                k.box((2.2, 0.04, 0.06), (x, 0.26, z), groove, bevel=0.0)
        else:
            k.box((8.8, 0.04, 0.06), (0, 0.26, z), groove, bevel=0.0)
    for x in (-2.38, 2.38):                                                                      # trim
        k.box((0.36, 0.8, 4.1), (x, 0.12, 4.2), trim, bevel=0.06)
    k.box((5.3, 0.9, 0.45), (0, 0.15, 6.25), trim, bevel=0.08)                                   # header
    k.box((5.5, 1.3, 0.3), (0, 0.35, 2.25), trim, bevel=0.08)                                    # sill
    k.box((5.4, 1.2, 0.3), (0, 0.4, 2.48), SNOW, rough=0.7, bevel=0.14)                          # snow on the sill
    k.box((5.2, 0.8, 0.26), (0, 0.2, 6.55), SNOW, rough=0.7, bevel=0.12)                         # snow on the header
    for x in (-2.0, -0.6, 1.1, 2.2):
        k.blob(0.28, (x, 0.75, 2.6), SNOW, scale=(1.4, 1, 0.6))
    for (sx, w, h, x, z) in ((1, 0.12, 3.6, -2.14, 4.2), (1, 0.12, 3.6, 2.14, 4.2), (0, 4.4, 0.12, 0, 5.94),
                             (0, 4.4, 0.12, 0, 2.46)):                                           # warm-lit reveal
        _flat_emit(k.box((w, 0.5, h), (x, -0.1, z), warm, bevel=0.0), warm, 1.4)
    for sx in (-1, 1):                                                                           # tied-back curtains
        k.box((0.6, 0.12, 3.4), (sx * 1.85, -0.35, 4.25), "#c0392b", rough=0.9, emit=0.15, bevel=0.05)
        k.box((0.7, 0.16, 0.16), (sx * 1.8, -0.3, 3.7), "#facc15", bevel=0.04)
    k.torus(0.78, 0.3, (0, 0.45, 7.45), "#1f7a3a", rot=(90, 0, 0), seg=24, ring=8, rough=0.9)   # wreath
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        k.sphere(0.11, (0.78 * math.cos(a), 0.78, 7.45 + 0.78 * math.sin(a)), "#dc2626", rough=0.3)
    for sx in (-1, 1):
        k.box((0.4, 0.15, 0.32), (sx * 0.2, 0.8, 6.75), "#dc2626", rot=(0, sx * 20, 0), bevel=0.08)   # bow
        k.box((0.14, 0.12, 0.6), (sx * 0.17, 0.8, 6.4), "#dc2626", rot=(0, sx * -15, 0), bevel=0.03)
    k.box((9.4, 1.8, 0.35), (0, 0.4, 8.75), "#5b3a29", bevel=0.08)                               # eave
    k.box((9.3, 1.7, 0.4), (0, 0.4, 9.1), SNOW, rough=0.7, bevel=0.18)


def _height_counter(k, label, frac):
    """The floating height counter: a sign panel (same look as plan "signs": dark panel, gold rim, glowing white text)
    with a vertical scale bar to its right, filled up to `frac`, ticks at 1K / 2K and a gold moon icon at 3,000 FT.
    ~10.6 wide, 9.4 tall, base at z 0, faces +y (the moon icon centre is at z ~8.35)."""
    import sets_school
    # +x is screen-LEFT from the +y camera side: the panel sits at +x, the bar on the screen-right (-x)
    bx = -3.3                                                                                    # the bar's x
    _flat_emit(k.box((7.2, 0.3, 2.2), (1.6, 0, 4.0), "#111827", bevel=0.35), "#111827", 1.0)
    _flat_emit(k.box((7.5, 0.2, 2.5), (1.6, -0.04, 4.0), "#facc15", bevel=0.4), "#facc15", 1.5)
    t = sets_school.center_caps(sets_school.text(label, (1.6, 0.2, 4.0), 1.1, "#ffffff", emit=2.5))
    t.parent = k.root
    z0, z1 = 0.3, 7.0
    _flat_emit(k.box((1.0, 0.3, z1 - z0 + 0.4), (bx, 0, (z0 + z1) / 2), "#111827", bevel=0.3), "#111827", 1.0)
    _flat_emit(k.box((1.2, 0.2, z1 - z0 + 0.6), (bx, -0.04, (z0 + z1) / 2), "#facc15", bevel=0.35), "#facc15", 1.5)
    zf = z0 + (z1 - z0) * frac
    _flat_emit(k.box((0.6, 0.36, zf - z0), (bx, 0, (z0 + zf) / 2), "#4ade80", bevel=0.15), "#4ade80", 1.8)
    for n in (1, 2):
        z = z0 + (z1 - z0) * n / 3
        _flat_emit(k.box((1.05, 0.4, 0.12), (bx, 0, z), "#ffffff", bevel=0.0), "#ffffff", 2.0)
        lab = sets_school.text("%dK" % n, (bx - 0.75, 0.2, z), 0.6, "#ffffff", emit=2.0, align="LEFT")
        lab.parent = k.root
    _flat_emit(k.prism([(0, 0), (0.6, 0.36), (0.6, -0.36)], 0.3, (bx + 0.55, 0.1, zf), "#ef4444",
                       rot=(90, 0, 0)), "#ef4444", 2.0)                                          # "you are here"
    mz = z1 + 1.35
    _flat_emit(k.cyl(1.05, 0.24, (bx, 0, mz), "#fcd34d", rot=(90, 0, 0), sides=32, bevel=0.06), "#fcd34d", 2.2)
    for (dx, dz, r) in ((-0.35, 0.3, 0.22), (0.38, -0.12, 0.17), (-0.05, -0.45, 0.13)):              # moon craters
        _flat_emit(k.cyl(r, 0.1, (bx + dx, 0.14, mz + dz), "#d99a1e", rot=(90, 0, 0), sides=14, bevel=0.0),
                   "#d99a1e", 1.6)
    lab = sets_school.text("3K", (bx - 1.25, 0.2, mz), 0.6, "#ffffff", emit=2.0, align="LEFT")
    lab.parent = k.root


def height_counter(k):
    _height_counter(k, "1,000 FT", 1 / 3)


def height_counter_2k(k):
    _height_counter(k, "2,000 FT", 2 / 3)


def height_counter_3k(k):
    _height_counter(k, "3,000 FT", 1.0)


def jump_rope_end(k):
    """A snapped jump-rope end (3 long, lying on the floor along x): a wooden handle and a red rope ending in frayed
    strands at +x. Pitch it up (path) to dangle it."""
    wood, red = "#c08a4e", "#dc2626"
    k.cyl(0.17, 1.0, (-1.0, 0, 0.17), wood, rot=(0, 90, 0), sides=14, rough=0.6, bevel=0.06)       # handle
    for x in (-1.52, -0.48):
        k.cyl(0.2, 0.12, (x, 0, 0.17), "#8a5a2b", rot=(0, 90, 0), sides=14, bevel=0.03)
    pts = [(-0.42, 0, 0.17), (-0.1, 0.25, 0.09), (0.35, 0.3, 0.08), (0.75, 0.0, 0.08), (1.1, -0.3, 0.08), (1.4, -0.2, 0.08)]
    k.tube(pts, 0.08, red, sides=10, rough=0.7)
    for a in (-35, -5, 25):                                                                      # frayed end
        r = math.radians(a)
        k.tube([(1.4, -0.2, 0.08), (1.4 + 0.3 * math.cos(r), -0.2 + 0.3 * math.sin(r), 0.07)], 0.03, "#f87171",
               sides=6, joints=False)


# ------------------------------------------------------------------ clocks (2026-12-17)
# The colour rule (the story depends on it): a clock showing 12:00 glows red, 7:40 glows warm white, any other time is
# a plain cream dial. Analog hands sit on pivot empties "clockmin" / "clockhour" (rotation about local y; 0 = 12,
# clockwise as the +y viewer sees it); the dial looks / digit groups are parts tagged "clock_show" (only the current
# one renders). key_clock() animates both from plan "hands_keys" (blender_render calls it after sets.prop).

CLOCK_RED, CLOCK_WHITE, CLOCK_CREAM = "#e8382c", "#fff4dc", "#e8dcc0"        # red = the Clock Man's 12:00 face
CLOCK_BRASS, CLOCK_INK, CLOCK_WOOD, CLOCK_TRIM = "#c9a227", "#0d0d10", "#3a2116", "#5c3a22"
_DIAL = {"red": (CLOCK_RED, 1.4), "white": (CLOCK_WHITE, 1.0)}                 # + "plain": (cream, no glow)
_SEG = {"red": ("#ff2a2a", 3.0), "white": (CLOCK_WHITE, 2.2), "plain": ("#cfe8f5", 1.3)}
_SEGS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
         "8": "abcdefg", "9": "abcdfg"}


def parse_time(s, default=None):
    """"7:40" (anywhere in a string) -> (7, 40); none -> default."""
    m = re.search(r"(\d{1,2}):(\d{2})", s or "")
    return (int(m.group(1)), int(m.group(2))) if m else default


def clock_look(hm):
    """The colour rule: (h, m) -> "red" (12:00), "white" (7:40) or "plain"."""
    h, m = hm
    return "red" if (h % 12, m) == (0, 0) else ("white" if (h % 12, m) == (7, 40) else "plain")


def _tag(ob, show):
    ob["clock_show"] = show
    ob.hide_render = ob.hide_viewport = False
    return ob


def _dial_plates(k, c, R, hm, plain=CLOCK_CREAM, depth=0.06, look=None):
    """One dial plate per look (red / white / plain), facing +y with its back at c; only `look` (default: the colour
    rule for hm) renders. key_clock() swaps them when the hands land."""
    cx, cy, cz = c
    look = look or clock_look(hm)
    for name, (col, em) in list(_DIAL.items()) + [("plain", (plain, 0.0))]:
        ob = _tag(k.cyl(R, depth, (cx, cy + depth / 2, cz), col, rot=(90, 0, 0), sides=40, rough=0.45, emit=em,
                        bevel=0.0), name)
        ob.hide_render = ob.hide_viewport = name != look
    k.root["clock_time"] = "%d:%02d" % hm
    k.root["clock_look"] = look


def _hand_angles(hm):
    h, m = hm
    return (h % 12) * 30.0 + m * 0.5, m * 6.0                                    # hour, minute (deg clockwise from 12)


def _hand_pivots(k, c, hm, hands, box=False, color=CLOCK_INK):
    """Minute + hour hands on pivot empties at c. hands = ((len, width, dy) minute, (len, width, dy) hour); box=True:
    plain bars (the alarm clock), else spade-tipped hands with a short tail."""
    cx, cy, cz = c
    for nm, deg, (L, W, dy) in zip(("clockmin", "clockhour"), _hand_angles(hm)[::-1], hands):
        pv = bpy.data.objects.new(nm, None)
        bpy.context.scene.collection.objects.link(pv)
        pv.parent = k.root
        pv.location = (cx, cy + dy, cz)
        pv.rotation_euler = (0, -math.radians(deg), 0)
        if box:
            parts = [k.box((W, 0.05, L), (0, 0, L / 2), color, bevel=0.02)]
        else:
            tail = L * 0.18
            parts = [k.prism([(-W / 2, -tail), (W / 2, -tail), (W / 2, L * 0.78), (W * 0.9, L * 0.8), (0, L),
                              (-W * 0.9, L * 0.8), (-W / 2, L * 0.78)], 0.05, (0, 0, 0), color, rot=(90, 0, 0),
                             rough=0.4)]
        for ob in parts:
            ob.parent = pv


def _clock_face(k, c, R, hm, ticks=True, plain=CLOCK_CREAM):
    """A round dial (radius R) facing +y, its back at c = (x, y, z centre): plates, bold ticks, hands, brass hub."""
    cx, cy, cz = c
    _dial_plates(k, c, R, hm, plain=plain)
    if ticks:
        for i in range(12):
            big = i % 3 == 0
            L, W = R * (0.24 if big else 0.13), R * (0.1 if big else 0.06)
            r, a = R * 0.88 - L / 2, math.radians(i * 30)
            k.box((W, 0.04, L), (cx - r * math.sin(a), cy + 0.08, cz + r * math.cos(a)), CLOCK_INK, rot=(0, -i * 30, 0),
                  bevel=0.0)
    _hand_pivots(k, c, hm, ((R * 0.8, R * 0.1, 0.16), (R * 0.54, R * 0.15, 0.11)))
    k.cyl(R * 0.09, 0.08, (cx, cy + 0.22, cz), CLOCK_BRASS, rot=(90, 0, 0), sides=16, rough=0.3, bevel=0.01)


def _seg_digits(k, hm, c, h, look=None, ghost=False):
    """Chunky 7-segment "H:MM" (or "HH:MM") centred on c, facing +y, digit height h. Lit groups are tagged
    "t:H:MM" (key_clock shows the one for the current time); ghost=True draws the dim unlit segments of all 4 digits."""
    cx, cy, cz = c
    w, t = h * 0.5, h * 0.16                                                   # 4 digits + colon ~2.9 h wide
    gap, colon = w * 0.45, w * 0.9
    xs = [-1.5 * w - gap - colon / 2, -0.5 * w - colon / 2, 0.5 * w + colon / 2, 1.5 * w + gap + colon / 2]
    txt = "%2d%02d" % hm
    look = look or clock_look(hm)
    col, em = _SEG["plain" if ghost else look]
    lv = h / 2 - t / 2
    geo = {"a": (0, lv, 1), "g": (0, 0, 1), "d": (0, -lv, 1), "b": (w / 2 - t / 2, h / 4, 0),
           "c": (w / 2 - t / 2, -h / 4, 0), "f": (-w / 2 + t / 2, h / 4, 0), "e": (-w / 2 + t / 2, -h / 4, 0)}
    parts = []
    for u0, ch in zip(xs, txt):
        segs = "abcdefg" if ghost else _SEGS.get(ch, "")
        for s in segs:
            du, dv, horiz = geo[s]
            size = (w - t * 1.1, 0.03, t) if horiz else (t, 0.03, h / 2 - t * 0.6)
            ob = k.box(size, (cx - (u0 + du), cy + (0.0 if ghost else 0.012), cz + dv), "#2a2226" if ghost else col,
                       bevel=0.0)
            parts.append(ob if ghost else _flat_emit(ob, col, em))
    if not ghost:
        for dv in (h * 0.2, -h * 0.2):                                                # the colon
            parts.append(_flat_emit(k.box((t, 0.03, t), (cx, cy + 0.012, cz + dv), col, bevel=0.0), col, em))
        for ob in parts:
            _tag(ob, "t:%d:%02d" % hm)
        k.root["seg_spec"] = [cx, cy, cz, h]
        k.root["clock_time"] = "%d:%02d" % hm
    return parts


def house_clock(k, opts=(), hm=None):
    """A generic round wall clock (3.3 wide, base at z 0, dial centre z 1.63, face +y, 0.65 deep: hang
    it with pos y = wall + 0.25): walnut case, brass bezel, cream dial, bold ticks, thick black hands on pivots.
    "house_clock:7:40" sets the time (default 10:10) and the colour rule; ":cracked" a white crack on the glass
    (upper right, clear of the hands at 7:40); ":mantel" a small domed wooden mantel clock (2.6 wide, 3.2 tall, sits on
    a shelf); ":pendulum" a wall clock with a pendulum box below (5.9 tall, dial centre z 4.25). School clock: scale
    1.4. Plan "hands_keys" spins the hands (see plan_story)."""
    hm = hm or (10, 10)
    if "mantel" in opts:
        R, cx, cy, cz = 0.8, 0.0, 0.45, 1.85
        for sx in (-1, 1):
            k.sphere(0.16, (sx * 1.0, 0.25, 0.12), CLOCK_BRASS, scale=(1, 1, 0.75), rough=0.35)    # ball feet
        k.box((2.6, 1.0, 0.32), (0, 0, 0.36), CLOCK_TRIM, rough=0.55, bevel=0.1)                  # plinth
        k.box((2.2, 0.9, 1.4), (0, 0, 1.2), CLOCK_WOOD, rough=0.55, bevel=0.1)                     # body
        k.cyl(1.1, 0.9, (0, 0, 1.85), CLOCK_WOOD, rot=(90, 0, 0), sides=40, rough=0.55, bevel=0.06)  # dome
        k.torus(1.1, 0.07, (0, 0.45, 1.85), CLOCK_TRIM, rot=(90, 0, 0), seg=40, ring=8)
        k.sphere(0.14, (0, 0, 3.02), CLOCK_BRASS, rough=0.3)                                        # finial
        k.box((1.4, 0.06, 0.12), (0, 0.46, 0.62), CLOCK_BRASS, rough=0.3, bevel=0.02)               # brass plate
    elif "pendulum" in opts:
        R, cx, cy, cz = 1.45, 0.0, 0.2, 4.25
        k.box((1.8, 0.5, 2.7), (0, -0.05, 1.35), CLOCK_WOOD, rough=0.55, bevel=0.1)                 # pendulum box
        k.box((1.2, 0.06, 2.0), (0, 0.21, 1.3), "#1d2830", rough=0.15, bevel=0.03)                  # dark glass
        for x in (-0.66, 0.66):
            k.box((0.12, 0.1, 2.2), (x, 0.22, 1.3), CLOCK_TRIM, bevel=0.03)
        k.box((0.07, 0.04, 1.4), (0, 0.27, 1.6), CLOCK_BRASS, rough=0.3, bevel=0.0)                 # rod (stopped)
        k.cyl(0.32, 0.08, (0, 0.29, 0.75), CLOCK_BRASS, rot=(90, 0, 0), sides=24, rough=0.25)       # bob
        k.cyl(R + 0.18, 0.4, (cx, 0.0, cz), CLOCK_WOOD, rot=(90, 0, 0), sides=40, rough=0.55)       # round case
    else:
        R, cx, cy, cz = 1.45, 0.0, 0.2, 1.63
        k.cyl(R + 0.18, 0.4, (cx, 0.0, cz), CLOCK_WOOD, rot=(90, 0, 0), sides=40, rough=0.55)
    k.torus(R + 0.03, 0.1 * R / 1.45 + 0.03, (cx, cy + 0.04, cz), CLOCK_BRASS, rot=(90, 0, 0), seg=40, ring=10,
            rough=0.3)                                                                              # bezel
    _clock_face(k, (cx, cy, cz), R, hm)
    if "cracked" in opts:     # crack lines on the glass (upper right, clear of the hands at 7:40): a dark line with a
        def P(deg, r, dz=0.0):  # white glint beside it, so it reads on the glowing white dial too
            a = math.radians(deg)
            return (cx - R * r * math.sin(a), cy + 0.3, cz + R * r * math.cos(a) + dz)
        s = R / 1.45
        for line in (((38, 0.97), (50, 0.74), (42, 0.55), (58, 0.36)), ((50, 0.74), (74, 0.68), (90, 0.83)),
                     ((42, 0.55), (22, 0.47), (12, 0.62)), ((74, 0.68), (80, 0.48))):
            k.tube([P(*p) for p in line], 0.028 * s, "#3f4a5a", sides=6, rough=0.3)
            k.tube([P(*p, dz=0.05 * s) for p in line], 0.016 * s, "#ffffff", sides=6, rough=0.2, emit=1.0)


def tower_clock(k, opts=(), hm=None):
    """The town-hall tower's clock face, glowing gold (5.6 wide, base at z 0, dial centre z 2.8, face +y,
    0.4 deep: in square_nye it sits on the tower front at (0, -18.3, 24.7)). Dark bronze hands on pivots, so plan
    "hands_keys" turn them; at 12:00 the dial swaps to a brighter gold (the midnight flash). Default time 11:59."""
    hm = hm or (11, 59)
    R, cx, cy, cz = 2.6, 0.0, 0.2, 2.8
    ink = "#2a1a08"
    k.cyl(R + 0.2, 0.4, (cx, 0.0, cz), "#8a6a1c", rot=(90, 0, 0), sides=40, rough=0.35)              # rim
    k.torus(R + 0.05, 0.14, (cx, cy + 0.04, cz), CLOCK_BRASS, rot=(90, 0, 0), seg=40, ring=10, rough=0.3)
    look = clock_look(hm)
    for name, em in (("plain", 1.6), ("white", 1.6), ("red", 4.0)):          # red = the 12:00 look: brighter
        ob = _tag(k.cyl(R, 0.06, (cx, cy + 0.04, cz), "#ffc94a", rot=(90, 0, 0), sides=40, rough=0.45, emit=em,
                        bevel=0.0), name)
        ob.hide_render = ob.hide_viewport = name != look
    k.root["clock_time"] = "%d:%02d" % hm
    k.root["clock_look"] = look
    for i in range(12):
        big = i % 3 == 0
        L, W = R * (0.2 if big else 0.11), R * (0.08 if big else 0.05)
        r, a = R * 0.88 - L / 2, math.radians(i * 30)
        k.box((W, 0.04, L), (cx - r * math.sin(a), cy + 0.08, cz + r * math.cos(a)), ink, rot=(0, -i * 30, 0),
              bevel=0.0)
    _hand_pivots(k, (cx, cy, cz), hm, ((R * 0.82, R * 0.09, 0.16), (R * 0.55, R * 0.13, 0.11)), color=ink)
    k.cyl(R * 0.08, 0.08, (cx, cy + 0.22, cz), CLOCK_BRASS, rot=(90, 0, 0), sides=16, rough=0.3, bevel=0.01)


def microwave(k, opts=(), hm=None):
    """A countertop microwave (3.2 wide, 1.9 deep, 1.9 tall, front +y): dark door window on the
    screen-left (+x), a control panel with a big 7-segment clock on the screen-right. "microwave:7:40" sets the time
    (default 11:59); the digits follow the colour rule and change with plan "hands_keys"."""
    hm = hm or (11, 59)
    body, dark = "#e5e7eb", "#1f2328"
    k.box((3.2, 1.9, 1.9), (0, 0, 0.95), body, rough=0.45, bevel=0.12)
    k.box((2.0, 0.06, 1.55), (0.5, 0.96, 0.95), "#cbd0d6", rough=0.4, bevel=0.04)                  # door
    k.box((1.55, 0.04, 1.1), (0.55, 0.99, 0.95), "#262b31", rough=0.1, bevel=0.03)                 # window
    k.box((0.1, 0.12, 1.2), (-0.38, 1.02, 0.95), "#9ca3af", rough=0.35, bevel=0.03)                # handle
    k.box((1.0, 0.04, 0.5), (-1.02, 0.97, 1.5), dark, rough=0.2, bevel=0.03)                       # display panel
    _seg_digits(k, hm, (-1.02, 0.99, 1.5), 0.32, ghost=True)
    _seg_digits(k, hm, (-1.02, 0.99, 1.5), 0.32)
    for j in range(3):                                                                              # keypad
        for i in range(3):
            k.box((0.2, 0.04, 0.14), (-0.78 - 0.24 * i, 0.97, 1.08 - 0.2 * j), "#9ca3af", bevel=0.02)
    k.box((0.68, 0.04, 0.16), (-1.02, 0.97, 0.42), "#22c55e", bevel=0.03)                          # start button
    for sx in (-1, 1):
        k.box((0.3, 0.3, 0.06), (sx * 1.3, 0.6, 0.03), "#374151", bevel=0.02)                      # feet


def wristwatch(k, opts=(), hm=None):
    """A watch worn on the left wrist (verb "wear", blender_render puts "wrist" items on the Left
    Arm): a band around the arm (1 x 1, centred on the origin) and a round face on the arm's +y side (forward when
    the arm hangs, up when it points ahead). "wristwatch:7:40" sets the time (default 10:10, colour rule);
    ":digital" swaps the analog face for a 7-segment one (Dad)."""
    hm = hm or (10, 10)
    band, case = "#1f2937", "#d1d5db"
    for (sx, sy, x, y) in ((1.3, 0.14, 0, 0.58), (1.3, 0.14, 0, -0.58), (0.14, 1.3, 0.58, 0), (0.14, 1.3, -0.58, 0)):
        k.box((sx, sy, 0.36), (x, y, 0), band, rough=0.7, bevel=0.04)
    if "digital" in opts:
        k.box((0.9, 0.16, 0.62), (0, 0.72, 0), "#111827", rough=0.3, bevel=0.06)
        k.box((0.74, 0.03, 0.4), (0, 0.8, 0), "#05070a", rough=0.1, bevel=0.0)
        _seg_digits(k, hm, (0, 0.815, 0), 0.22)
        return
    k.cyl(0.46, 0.14, (0, 0.72, 0), case, rot=(-90, 0, 0), sides=28, rough=0.3)
    _clock_face(k, (0, 0.79, 0), 0.38, hm)                     # the face lies in the arm's x/z plane, facing +y


def headset(k):
    """Theo's gaming headset (2.7 wide, 1.45 tall, open side down): padded headband, two big ear cups
    with green glow rings, a mic boom on the screen-left cup. Worn with verb "wear" (cups over the ears)."""
    shell, pad, glow = "#1f2937", "#111827", "#22c55e"
    pts = []
    for i in range(13):                                                                             # band: half-ellipse
        a = math.pi * i / 12
        pts.append((1.12 * math.cos(a), 0.0, 0.9 + 0.5 * math.sin(a)))
    k.tube(pts, 0.11, shell, sides=10, rough=0.5)
    k.tube(pts[3:10], 0.14, pad, sides=10, rough=0.8)                                              # top cushion
    for sx in (-1, 1):
        k.cyl(0.45, 0.34, (sx * 1.15, 0, 0.45), shell, rot=(0, 90, 0), sides=24, rough=0.45, bevel=0.08)   # cups
        k.cyl(0.4, 0.12, (sx * 0.96, 0, 0.45), pad, rot=(0, 90, 0), sides=24, rough=0.9)                   # cushions
        k.torus(0.3, 0.05, (sx * 1.33, 0, 0.45), glow, rot=(0, 90, 0), seg=24, ring=6, emit=2.0)          # glow ring
    k.tube([(1.3, 0.2, 0.3), (1.25, 0.6, 0.15), (0.9, 0.95, 0.12)], 0.05, shell, sides=8)            # mic boom
    k.sphere(0.1, (0.86, 0.98, 0.12), pad, rough=0.8)


def cookie_plate(k, opts=(), hm=None):
    """A plate of cookies for Santa (1.8 wide, 0.95 tall incl. the tag): white plate, a stack of choc
    chip cookies, a little folded "FOR SANTA" tent card at the front (+y). "cookie_plate:one":
    exactly ONE cookie left, and crumbs."""
    import sets_school
    k.cyl(0.9, 0.08, (0, 0, 0.05), "#f8fafc", r2=0.75, rough=0.4)
    k.torus(0.82, 0.04, (0, 0, 0.1), "#facc15", seg=32, ring=6, rough=0.3)                       # gold rim
    rnd = random.Random(7)
    cookies = ((-0.28, -0.1, 0.14, 0), (0.3, -0.12, 0.14, 0), (0.0, 0.2, 0.14, 0), (0.0, -0.18, 0.24, 8),
               (-0.1, 0.02, 0.32, -10))
    if "one" in opts:
        cookies = ((0.16, -0.12, 0.14, 0), )
        for (x, y, s) in ((-0.42, 0.12, 0.1), (-0.28, -0.3, 0.08), (-0.5, -0.12, 0.06), (-0.1, 0.3, 0.07),
                          (0.42, 0.28, 0.07), (-0.3, 0.02, 0.05), (0.05, -0.52, 0.06), (-0.55, 0.3, 0.05)):
            k.box((s, s, s * 0.6), (x, y, 0.1 + s * 0.3), ("#c98b4b", "#d9a95b", "#3b2416")[int(s * 100) % 3],
                  rot=(0, 0, s * 700), rough=0.8, bevel=0.01)                                      # crumbs
    for (x, y, z, tilt) in cookies:
        k.cyl(0.3, 0.08, (x, y, z), "#c98b4b", rot=(tilt, 0, 0), sides=16, rough=0.8, bevel=0.03)
        for _ in range(4):                                                                         # choc chips
            a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.05, 0.22)
            k.box((0.06, 0.06, 0.04), (x + r * math.cos(a), y + r * math.sin(a), z + 0.045), "#3b2416", bevel=0.0)
    for s in (-1, 1):                                                                              # tent card
        k.box((1.1, 0.03, 0.42), (0, 0.62 + s * 0.08, 0.28), "#fffdf5", rot=(s * 18, 0, 0), rough=0.8, bevel=0.0)
    t = sets_school.center_caps(sets_school.text("FOR SANTA", (0, 0.72, 0.29), 0.16, "#b45309", extrude=0.01,
                                                 rot=(math.radians(90 - 18), 0, math.radians(180))))
    t.parent = k.root


def wreath(k):
    """A door wreath (2.4 wide, 2.6 tall incl. the bow, hang it with base z; face +y): a leafy green
    ring, gold and white baubles, a gold bow on top. No red (red is for 12:00 dials only)."""
    g1, g2, gold, white = "#1f7a3a", "#2e8b47", "#e0b030", "#f8fafc"
    cz = 1.2
    k.torus(0.9, 0.28, (0, 0, cz), g1, rot=(90, 0, 0), seg=28, ring=8, rough=0.9)
    for i in range(16):                                                                            # leafy lumps
        a = 2 * math.pi * i / 16
        k.blob(0.24, (0.9 * math.cos(a), 0.12, cz + 0.9 * math.sin(a)), g2 if i % 2 else g1, scale=(1.2, 0.8, 1.0))
    for i in range(7):                                                                             # baubles
        a = 2 * math.pi * i / 7 + 0.4
        k.sphere(0.12, (0.92 * math.cos(a), 0.35, cz + 0.92 * math.sin(a)), (gold, white)[i % 2], rough=0.25)
    for sx in (-1, 1):                                                                             # gold bow
        k.box((0.5, 0.16, 0.36), (sx * 0.26, 0.38, cz + 1.0), gold, rot=(0, sx * 20, 0), rough=0.3, bevel=0.1)
        k.box((0.14, 0.12, 0.6), (sx * 0.18, 0.36, cz + 0.62), gold, rot=(0, sx * -15, 0), rough=0.3, bevel=0.04)
    k.sphere(0.13, (0, 0.42, cz + 1.0), gold, rough=0.3)


def bus_sign(k):
    """A "BUS 7:30" card for the school_front bus stop board (2.8 wide, 1.2 tall, 0.1 thick, face
    +y, glowing like plan "signs" so it reads at phone size). Put it at (12, -3.75 + 0.2, 6.8)."""
    import sets_school
    _flat_emit(k.box((2.8, 0.08, 1.2), (0, 0, 0.6), "#1f2937", bevel=0.06), "#1f2937", 1.0)
    _flat_emit(k.box((2.6, 0.1, 1.0), (0, 0.01, 0.6), "#fffdf5", bevel=0.05), "#fffdf5", 1.4)
    t = sets_school.center_caps(sets_school.text("BUS 7:30", (0, 0.07, 0.6), 0.62, "#111827", emit=1.0,
                                                 extrude=0.02))
    t.parent = k.root


def key_clock(root, keys, fps, vis=None):
    """Plan "hands_keys" for a built clock prop (any prop with "clockmin" / "clockhour" pivots or "clock_show" parts):
    keys [[t, "H:MM", extra_spins(, dur)], ...], t = landing time in seconds. The hands turn clockwise to the new time
    (plus 0-2 extra full turns, ease-out over dur: default 0.12 s for a tick, 0.35 s + 0.3 s per turn), and the dial
    look / digits switch on the landing frame. vis = the prop's [[t, shown], ...] (show/hide), merged in."""
    obs = [root] + list(root.children_recursive)
    pivots = [o for o in obs if o.name.split(".")[0] in ("clockmin", "clockhour")]
    shows = [o for o in obs if "clock_show" in o.keys()]
    if not pivots and not shows:
        return
    hm = parse_time(root.get("clock_time"), (12, 0))
    events = [(0.0, hm, root.get("clock_look") or clock_look(hm))]
    spec = root.get("seg_spec")
    fr = lambda t: int(round(t * fps)) + 1  # noqa: E731
    cur = dict(zip(("clockhour", "clockmin"), _hand_angles(hm)))
    hand_keys = {"clockhour": [(1, cur["clockhour"])], "clockmin": [(1, cur["clockmin"])]}
    last = 1
    for key in sorted(keys, key=lambda q: q[0]):
        t, tgt = float(key[0]), parse_time(str(key[1]))
        spins = int(key[2]) if len(key) > 2 else 0
        goal = dict(zip(("clockhour", "clockmin"), _hand_angles(tgt)))
        d = {n: (goal[n] - cur[n]) % 360.0 + 360.0 * spins for n in cur}
        dur = float(key[3]) if len(key) > 3 else (0.35 + 0.3 * spins if (spins or d["clockmin"] > 30) else 0.12)
        f1 = fr(t)
        f0 = max(last, min(f1 - 1, fr(t - dur)))
        for n in cur:
            hand_keys[n].append((f0, cur[n]))
            for f in range(f0 + 1, f1 + 1):
                u = (f - f0) / max(1, f1 - f0)
                hand_keys[n].append((f, cur[n] + d[n] * (1 - (1 - u) ** 3)))
            cur[n] += d[n]
        last = f1
        events.append((t, tgt, clock_look(tgt)))
        if spec and not any(o["clock_show"] == "t:%d:%02d" % tgt for o in shows):     # digits for the new time
            kk = Kit.__new__(Kit)
            kk.root, kk.name = root, root.name
            shows += _seg_digits(kk, tgt, tuple(spec[:3]), spec[3])
    for o in pivots:
        for f, deg in hand_keys[o.name.split(".")[0]]:
            o.rotation_euler = (0, -math.radians(deg), 0)
            o.keyframe_insert("rotation_euler", frame=f)
    vis = sorted(vis or [[0.0, True]], key=lambda q: q[0])
    times = sorted({e[0] for e in events} | {v[0] for v in vis})
    for o in shows:
        o.hide_viewport = False
        for T in times:
            _, ev_hm, look = [e for e in events if e[0] <= T][-1]
            shown = ([v[1] for v in vis if v[0] <= T] or [vis[0][1]])[-1]
            o.hide_render = not (shown and o["clock_show"] in (look, "t:%d:%02d" % ev_hm))
            for f in ((0, fr(T)) if T <= 0 else (fr(T),)):         # sets.prop keys t 0 on frames 0 and 1
                o.keyframe_insert("hide_render", frame=f)


OPTS = {"house_clock", "alarm_clock", "microwave", "wristwatch", "party_hat", "armchair", "party_horn", "tower_clock"}     # builders that take (k, opts, (h, m) | None)


# ------------------------------------------------------------------ sleepover props (2026-12-19)

def leaf_blower(k):
    """Handheld leaf blower: orange motor box in the fist, a long tube pointing away (+y) and a flared nozzle."""
    k.box((0.95, 1.15, 0.95), (0, 0, 0.48), "#f97316", rough=0.5, bevel=0.14)         # motor housing
    k.box((1.0, 0.55, 0.55), (0, -0.25, 0.85), "#1f2937", rough=0.6, bevel=0.1)       # engine cover
    k.box((0.22, 0.85, 0.24), (0, 0.05, 1.18), "#111827", rough=0.7, bevel=0.06)      # handle
    k.cyl(0.22, 2.6, (0, 1.85, 0.42), "#fb923c", rot=(90, 0, 0), sides=16, bevel=0.03)  # tube
    k.cyl(0.3, 0.45, (0, 3.3, 0.42), "#1f2937", rot=(90, 0, 0), r2=0.2, sides=16, bevel=0.02)  # nozzle


# ------------------------------------------------------------------ ported from deividolivera219-tech's fork (2026-12-22)

def bakery_oven(k):
    """Big bakery deck oven: steel body, glowing window, handle, knobs, a tray of loaves on top. Door faces +y."""
    k.box((3.2, 2.4, 3.4), (0, 0, 1.9), "#c7ccd4", rough=0.3, bevel=0.12)
    for x in (-1.3, 1.3):
        k.box((0.3, 0.3, 0.3), (x, 0.9, 0.15), "#3f4652", bevel=0.05)                          # feet
        k.box((0.3, 0.3, 0.3), (x, -0.9, 0.15), "#3f4652", bevel=0.05)
    k.box((2.5, 0.1, 1.6), (0, 1.22, 2.0), "#2b2f36", rough=0.3, bevel=0.06)                     # door
    k.box((1.9, 0.06, 1.0), (0, 1.28, 2.05), "#ff8a2a", emit=2.2, bevel=0.02)                     # fire glow
    k.box((2.1, 0.22, 0.16), (0, 1.38, 2.95), "#e5e7eb", rough=0.25, bevel=0.05)                  # handle
    for x in (-1.0, -0.5, 0.5, 1.0):
        k.cyl(0.13, 0.12, (x, 1.25, 3.3), "#111827", rot=(90, 0, 0))                             # knobs
    k.box((2.6, 1.8, 0.12), (0, 0, 3.66), "#9ca3af", rough=0.3)                                   # tray
    for x in (-0.8, 0.0, 0.8):
        k.sphere(0.4, (x, 0.0, 3.95), "#c98a3a", scale=(1.0, 0.6, 0.55))                         # loaves


def tree_roots(k):
    """A whole tree with its roots and a clump of dirt, for pulling one out of the ground: base at z 0, the roots
    hang below it (hidden under the ground until the tree is lifted)."""
    k.cyl(0.65, 6.5, (0, 0, 3.25), "#7a4a2c", r2=0.45, rough=0.9)
    for (x, y, z, r) in ((0, 0, 7.6, 2.6), (-1.6, 0.4, 6.8, 1.9), (1.7, -0.3, 6.9, 2.0), (0.3, 1.2, 8.8, 1.8),
                         (-0.5, -1.2, 8.4, 1.8)):
        k.sphere(r, (x, y, z), "#3fa548" if r > 2 else "#5cc24a", rough=0.85)
    k.sphere(1.3, (0, 0, -0.3), "#6a3e2a", scale=(1.2, 1.2, 0.7), rough=0.95)                    # dirt clump
    for a in range(0, 360, 45):
        ra = math.radians(a)
        k.cyl(0.14, 2.2, (math.cos(ra) * 0.9, math.sin(ra) * 0.9, -1.1), "#8a5a3a",
              rot=(math.degrees(0.6) * math.sin(ra), -math.degrees(0.6) * math.cos(ra), 0), r2=0.05)


def grape(k):
    """One single grape on a tiny stem (held between the fingers)."""
    k.sphere(0.26, (0, 0, 0.3), "#7c3aed", scale=(1.0, 1.0, 1.15), rough=0.25)
    k.cyl(0.03, 0.18, (0, 0, 0.62), "#4d7c0f")


def iv_stand(k):
    """Hospital drip: wheeled pole, hook, a bag of fluid with a label and the tube."""
    for a in range(0, 360, 72):
        ra = math.radians(a)
        k.box((0.12, 0.7, 0.1), (math.sin(ra) * 0.35, math.cos(ra) * 0.35, 0.15), "#9ca3af", rot=(0, 0, -a))
    k.cyl(0.06, 5.6, (0, 0, 2.95), "#d1d5db", rough=0.25)
    k.box((0.9, 0.06, 0.06), (0, 0, 5.7), "#d1d5db")
    k.box((0.75, 0.3, 1.1), (0.35, 0, 5.05), "#bfe3ff", emit=0.15, rough=0.15, bevel=0.12)       # bag
    k.box((0.5, 0.05, 0.35), (0.35, 0.16, 5.1), "#ffffff", bevel=0.02)                            # label
    k.cyl(0.035, 3.4, (0.35, 0, 2.8), "#e0f2fe", rough=0.2)                                      # tube


# ------------------------------------------------------------------ the fish town (from samjennings975-oss's fork, 2026-12-21)

def _rod(k, d):
    """Fishing rod held at the origin; d = 1: tip away from the holder, d = -1: held backwards (tip over the shoulder)."""
    c, s = math.cos(math.radians(32)), math.sin(math.radians(32))
    at = lambda u: (0, d * u * c, u * s)                                         # noqa: E731  point along the rod
    tilt = (-(90 - 32) * d, 0, 0)
    k.cyl(0.15, 1.7, at(0.1), "#7c4a24", rot=tilt, sides=12)                     # cork handle
    k.cyl(0.085, 5.6, at(3.2), "#ef4444", rot=tilt, r2=0.035, sides=10, bevel=0.0)
    k.cyl(0.3, 0.28, (0, at(0.7)[1], at(0.7)[2] - 0.3), "#cbd5e1", rot=(0, 90, 0), sides=16)   # reel
    _x, ty, tz = at(6.0)
    drop = 6.2 if d > 0 else 2.6
    k.cyl(0.025, drop, (0, ty, tz - drop / 2), "#f8fafc", sides=6, bevel=0.0)    # line
    if d > 0:
        k.sphere(0.26, (0, ty, tz - drop), "#ef4444")                             # float
        k.sphere(0.2, (0, ty, tz - drop + 0.2), "#ffffff")
    else:
        k.torus(0.2, 0.05, (0, ty, tz - drop - 0.2), "#cbd5e1", rot=(90, 0, 0), seg=16, ring=6)   # hook, in the air


def fishing_rod(k):
    _rod(k, 1)


def fishing_rod_backwards(k):
    _rod(k, -1)


def _hand_fish(k, body, fin):
    """A palm-sized cartoon fish seen from the side (nose toward +x)."""
    for sy in (-1, 1):
        k.sphere(0.17, (0.52, sy * 0.24, 0.72), "#ffffff", scale=(1, 0.6, 1), rough=0.2)
        k.sphere(0.09, (0.56, sy * 0.33, 0.72), "#111111", scale=(1, 0.5, 1), rough=0.2)
    k.sphere(0.6, (0.1, 0, 0.6), body, scale=(1.35, 0.5, 0.85), rough=0.3)
    k.box((0.55, 0.12, 0.55), (-0.85, 0, 0.6), fin, rot=(0, 45, 0), bevel=0.05)
    k.box((0.6, 0.1, 0.3), (0.05, 0, 1.12), fin, bevel=0.04)


def fish(k):
    _hand_fish(k, "#ff8a1f", "#ffd23f")


def fish_blue(k):
    _hand_fish(k, "#2f7df0", "#7dd3fc")


def fish_pink(k):
    _hand_fish(k, "#f25aa3", "#c084fc")

# ------------------------------------------------------------------ drawings come alive (from samjennings975-oss's fork, 2026-12-22)


def _doodle_lines(k, y, z, s=1.0, face=False):
    """A kid's crayon dog on a page. face=True: on an upright page (x, z), else flat on the floor (x, y)."""
    def ln(x0, v0, x1, v1, c="#7a4a24", w=0.07):
        L, a = math.hypot(x1 - x0, v1 - v0) * s, math.degrees(math.atan2(v1 - v0, x1 - x0))
        mx, mv = (x0 + x1) / 2 * s, (v0 + v1) / 2 * s
        if face:
            k.box((L, 0.03, w), (mx, y, z + mv), c, rot=(0, -a, 0), bevel=0.0)
        else:
            k.box((L, w, 0.03), (mx, y + mv, z), c, rot=(0, 0, a), bevel=0.0)
    for seg in ((-0.5, 0.1, 0.4, 0.2), (0.4, 0.2, 0.4, -0.15), (0.4, -0.15, -0.5, -0.2), (-0.5, -0.2, -0.5, 0.1)):
        ln(*seg)
    for x in (-0.45, -0.25, -0.05, 0.15, 0.35):
        ln(x, -0.18, x + 0.04, -0.6)
    for seg in ((0.4, 0.2, 0.75, 0.45), (0.75, 0.45, 0.8, 0.1), (0.8, 0.1, 0.4, 0.0), (-0.5, 0.1, -0.75, 0.4)):
        ln(*seg)


def sketchbook(k):
    k.box((3.4, 2.3, 0.16), (0, 0, 0.08), "#2563eb", bevel=0.04)
    for sx in (-1, 1):
        k.box((1.55, 2.1, 0.1), (sx * 0.82, 0, 0.2), "#fbfaf4", bevel=0.02)
    for j in range(7):
        k.torus(0.13, 0.03, (0, -0.85 + j * 0.28, 0.24), "#9ca3af", rot=(90, 0, 0), seg=12, ring=6)
    before = set(k.root.children)
    _doodle_lines(k, 0.0, 0.27, 0.8)
    for o in k.root.children:
        if o not in before:
            o.location.x += 0.82


def sketchpad(k):                                    # the same book, held up
    k.box((1.7, 0.14, 2.0), (0, 0, 1.0), "#2563eb", bevel=0.04)
    k.box((1.55, 0.06, 1.8), (0, -0.09, 1.0), "#fbfaf4", bevel=0.01)
    k.box((1.55, 0.06, 1.8), (0, 0.09, 1.0), "#fbfaf4", bevel=0.01)
    _doodle_lines(k, 0.14, 1.05, 0.85, face=True)


def dragon_drawing(k):                               # Kyle's perfect drawing of Inferno, held up
    k.box((2.6, 0.14, 3.0), (0, 0, 1.5), "#7c3aed", bevel=0.04)
    k.box((2.4, 0.06, 2.8), (0, 0.08, 1.5), "#fbfaf4", bevel=0.01)
    me = bpy.data.meshes.new("dragon_page")
    me.from_pydata([(1.15, 0.125, 0.2), (-1.15, 0.125, 0.2), (-1.15, 0.125, 2.8), (1.15, 0.125, 2.8)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    m = bpy.data.materials.new("dragon_page")
    m.use_nodes = True
    tex = m.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(S.ROOT, "assets", "textures", "inferno_drawing.png"), check_existing=True)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.9
    m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(m)
    ob = bpy.data.objects.new("dragon_page", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = k.root


def cat_drawing(k):                                  # Max's "cat", an upright sheet: facing +y
    k.box((2.6, 0.06, 3.0), (0, 0, 1.5), "#fbfaf4", bevel=0.01)
    pts = [(0.95 * math.cos(a) * (1 + 0.1 * math.sin(3 * a)), 0.75 * math.sin(a)) for a in
           [i * math.pi / 9 for i in range(19)]]
    for (x0, v0), (x1, v1) in zip(pts, pts[1:]):
        L, a = math.hypot(x1 - x0, v1 - v0), math.degrees(math.atan2(v1 - v0, x1 - x0))
        k.box((L + 0.05, 0.04, 0.1), ((x0 + x1) / 2, 0.05, 1.4 + (v0 + v1) / 2), "#94602a", rot=(0, -a, 0), bevel=0.0)
    for x, z, r in ((0.3, 1.75, 0.2), (0.62, 1.5, 0.13)):
        k.sphere(r, (x, 0.05, z), "#1b1b22", scale=(1, 0.2, 1))
        k.sphere(r * 0.6, (x, 0.09, z), "#ffffff", scale=(1, 0.2, 1))
    for x in (-0.5, -0.15, 0.2, 0.5):
        k.box((0.09, 0.04, 0.5), (x, 0.05, 0.5), "#1b1b22", bevel=0.0)
    for z in (1.15, 1.35):
        k.box((0.7, 0.04, 0.06), (-0.75, 0.06, z), "#1b1b22", rot=(0, (z - 1.25) * 90, 0), bevel=0.0)
    k.box((0.5, 0.04, 0.08), (-0.1, 0.06, 1.15), "#e11d48", rot=(0, 12, 0), bevel=0.0)


def _pencil(k, L, r=0.17, tip=True):
    k.cyl(r, L, (0, 0, L / 2 + 0.55), "#ffc21a", sides=6, bevel=0.01)
    k.cyl(r * 1.04, 0.18, (0, 0, L + 0.62), "#c0c4cc", sides=12)
    k.cyl(r, 0.25, (0, 0, L + 0.82), "#ff7f9f", sides=12)
    if tip:
        k.cyl(0.03, 0.42, (0, 0, 0.34), "#f0cfa0", r2=r, sides=6, bevel=0.0)
        k.cyl(0.005, 0.16, (0, 0, 0.08), "#22222a", r2=0.045, sides=6, bevel=0.0)
    else:                                            # snapped: a splintered end
        for a in range(5):
            k.cyl(0.01, 0.35, (0.09 * math.cos(a * 1.26), 0.09 * math.sin(a * 1.26), 0.4), "#f0cfa0", r2=0.07, sides=4, bevel=0.0)


def pencil(k):
    _pencil(k, 1.7)


def pencil_stub(k):
    _pencil(k, 0.35, tip=False)


def eraser(k):
    k.box((0.75, 0.45, 0.8), (0, 0, 0.4), "#ff8fab", bevel=0.12)
    k.box((0.8, 0.5, 0.6), (0, 0, 0.95), "#3b82f6", bevel=0.04)


def pee_puddle(k):
    k.cyl(1.0, 0.05, (0, 0, 0.03), "#ffe033", rough=0.1, sides=30, bevel=0.0)
    k.cyl(0.55, 0.05, (0.9, 0.35, 0.028), "#ffe033", rough=0.1, sides=24, bevel=0.0)


def pee_arc(k):                                      # from the dog's side (0, 0, 1.7) to the floor 2.2 to the +x
    for i in range(12):
        u = i / 11
        k.sphere(0.1, (2.2 * u, 0, 1.7 + 0.9 * u - 2.6 * u * u), "#ffe033", rough=0.1)


def _toon_school(k, bites=0):
    """Maple Hill School as a cartoon block, 26 x 10 x 15. bites: how many pieces the dragon has eaten (0-2)."""
    brick, trim, glass = "#c4523f", "#ffffff", "#bfe3ff"
    cols = [i for i in range(-3, 4) if not (bites >= 1 and i >= 2) and not (bites >= 2 and i <= -1)]
    for i in cols:
        x = i * 3.7
        h = 11.0 if not (bites and i in (1, 0)) else (7.5 if i == 1 else 9.0)
        k.box((3.72, 9.0, h), (x, 0, h / 2), brick, rough=0.8, bevel=0.03)
        if h == 11.0:
            k.box((3.75, 9.6, 0.6), (x, 0, 11.2), trim, bevel=0.05)
        for z in (3.2, 8.0):
            if i == 0 and z < 5 or z + 1.5 > h:
                continue
            k.box((2.5, 0.2, 2.7), (x, 4.52, z), trim, bevel=0.03)
            k.box((2.1, 0.2, 2.3), (x, 4.6, z), glass, emit=0.5, bevel=0.0)
        if bites and i in (0, 1, cols[0], cols[-1]):                       # torn edge
            for j in range(4):
                k.box((1.0, 1.0, 1.0), (x - 1.4 + j * 0.95, -2 + 1.4 * j, h + 0.2), brick, rot=(20 * j, 35 * j, 10), rough=0.8)
    if 0 in cols:
        k.box((3.0, 0.3, 4.6), (0, 4.6, 2.3), trim, bevel=0.03)
        k.box((2.5, 0.3, 4.1), (0, 4.7, 2.1), "#1d4ed8", bevel=0.02)
        k.box((4.2, 2.6, 0.4), (0, 5.6, 5.0), trim, bevel=0.06)
    if not bites:
        k.box((9.5, 0.4, 2.2), (0, 4.8, 9.6), "#1d4ed8", bevel=0.05)
        t = S_text("SCHOOL", (0, 5.05, 9.6), 1.7, "#ffffff")
        t.parent = k.root
        k.cyl(0.12, 5.0, (0, 0, 13.6), "#d9dde5", sides=10)
        k.box((2.4, 0.08, 1.4), (1.25, 0, 15.2), "#facc15", bevel=0.01)


def S_text(body, loc, size, color):
    import sets_school
    return sets_school.text(body, loc, size, color)


def toon_school(k):
    _toon_school(k, 0)


def toon_school_bit(k):
    _toon_school(k, 1)


def toon_school_bit2(k):
    _toon_school(k, 2)


def school_rubble(k):
    rng = random.Random(4)
    for i in range(46):
        x, y, s = rng.gauss(0, 6.0), rng.gauss(0, 2.6), rng.uniform(0.6, 1.9)
        c = rng.choice(("#c4523f", "#b14634", "#a83f2f", "#ffffff", "#9aa3ad"))
        k.box((s * 1.3, s, s * 0.8), (x, y, s * 0.35), c, rot=(rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(0, 180)),
              rough=0.85)
    k.box((3.0, 0.3, 4.6), (-1.0, 1.0, 2.3), "#ffffff", bevel=0.03)            # only the front door is left standing
    k.box((2.5, 0.4, 4.1), (-1.0, 1.0, 2.1), "#1d4ed8", bevel=0.02)
    k.box((6.0, 0.4, 2.0), (4.8, 3.6, 1.0), "#1d4ed8", rot=(-18, 9, 4), bevel=0.05)
    t = S_text("SCHO", (4.8, 3.95, 1.05), 1.5, "#ffffff")
    t.rotation_euler.rotate_axis("Z", math.radians(-9))
    t.parent = k.root


SKIN = "#f3c6a5"


def _fist(k, x, z, s=1.0):
    """A child's giant blocky fist, fingers curled toward +y, centred at (x, 0, z); the sleeve goes up."""
    k.box((7.0 * s, 5.0 * s, 6.4 * s), (x, -1.2 * s, z), SKIN, bevel=1.1 * s)
    for i in range(4):
        k.box((1.65 * s, 4.2 * s, 2.0 * s), (x - 2.55 * s + i * 1.7 * s, 1.6 * s, z - (1.6 - 0.25 * i) * s), SKIN,
              rot=(-12, 0, 0), bevel=0.6 * s)
        k.box((1.0 * s, 0.3 * s, 0.9 * s), (x - 2.55 * s + i * 1.7 * s, 3.75 * s, z - (1.9 - 0.25 * i) * s), "#ffdcc6", bevel=0.2 * s)
    k.box((2.0 * s, 4.6 * s, 2.1 * s), (x + 3.6 * s, 1.0 * s, z + 0.8 * s), SKIN, rot=(-10, 0, 24), bevel=0.7 * s)
    k.box((6.0 * s, 4.6 * s, 6.0 * s), (x, -2.4 * s, z + 5.5 * s), SKIN, rot=(14, 0, 0), bevel=1.0 * s)
    k.box((8.4 * s, 7.0 * s, 110.0 * s), (x, -16.2 * s, z + 61.0 * s), "#ff8ac2", rot=(14, 0, 0), bevel=0.8 * s)
    k.box((9.0 * s, 7.6 * s, 1.8 * s), (x, -3.0 * s, z + 8.4 * s), "#ffffff", rot=(14, 0, 0), bevel=0.6 * s)


def giant_pencil(k):                                 # tip at the origin
    n = 12.0
    for (r0, r1, h, z, c) in ((0.05, 0.42, 1.3, 0.65, "#22222a"), (0.42, 1.35, 2.6, 2.6, "#f0cfa0")):
        k.cyl(r0, h, (0, 1.6, z), c, r2=r1, sides=6, bevel=0.0)
    k.cyl(1.35, n, (0, 1.6, 3.9 + n / 2), "#ffc21a", sides=6, bevel=0.03)
    _fist(k, 0, 11.0)


def giant_eraser(k):                                 # rubbing face at z = 0
    k.box((6.0, 4.6, 5.0), (0, 1.0, 2.5), "#ff8fab", bevel=0.8)
    k.box((6.4, 5.0, 6.0), (0, 1.0, 7.0), "#3b82f6", bevel=0.2)
    _fist(k, 0, 10.0)

# ------------------------------------------------------------------ winter: the donkey and the ice (from samjennings975-oss's fork, 2026-12-22)


def _boot(k, blade=False, z=0.0):
    """A big brown boot round an R6 leg end; sole at z. With a blade it stands 0.35 higher."""
    k.box((1.14, 1.16, 0.95), (0, 0, z + 0.62), "#7a4526", bevel=0.12, rough=0.6)
    k.box((1.16, 0.75, 0.5), (0, 0.72, z + 0.38), "#7a4526", bevel=0.16, rough=0.6)
    k.box((1.24, 1.98, 0.18), (0, 0.27, z + 0.09), "#3b2417", bevel=0.05)
    k.box((1.24, 1.26, 0.24), (0, 0, z + 1.12), "#ead9bd", bevel=0.1, rough=0.95)
    for i in range(3):
        k.box((0.7, 0.1, 0.09), (0, 0.6 + 0.02 * i, z + 0.98 - i * 0.17), "#f3d36b", bevel=0.02)
    if blade:
        k.box((0.12, 2.3, 0.22), (0, 0.3, z - 0.2), "#dfe8f2", rough=0.15, bevel=0.02)
        k.box((0.14, 0.4, 0.34), (0, 1.5, z - 0.08), "#dfe8f2", rot=(38, 0, 0), rough=0.15, bevel=0.02)
        for y in (-0.35, 0.85):
            k.box((0.3, 0.26, 0.3), (0, y, z - 0.08), "#8b95a3", rough=0.3, bevel=0.03)


def outfit_parts(kind, arg, parts):
    """Plan "outfit" (whole beat, blender_render.py) -> [(body part, root)]: "scarf[:#colour]", "boots", "skates", "hat[:#colour]" on an R6 body (part-centred space)."""
    out = []
    if kind in ("boots", "skates"):
        for part in ("Left Leg", "Right Leg"):
            k = Kit("wear_" + kind)
            _boot(k, kind == "skates", -1.03)
            out.append((part, k.root))
    elif kind == "scarf":
        c, k = arg or "#d7263d", Kit("wear_scarf")
        k.box((1.66, 1.42, 0.42), (0, 0.02, 1.02), c, bevel=0.16, rough=0.95)
        k.box((0.46, 0.2, 1.35), (0.42, 0.62, 0.35), c, rot=(-3, 5, 0), bevel=0.07, rough=0.95)
        k.box((0.47, 0.22, 0.16), (0.36, 0.64, -0.05), "#ffffff", rot=(-3, 5, 0), bevel=0.03, rough=0.95)
        out.append(("Torso", k.root))
    elif kind == "hat":
        c, k = arg or "#2f6fb0", Kit("wear_hat")
        k.cyl(0.86, 0.6, (0, -0.05, 0.78), c, r2=0.6, sides=18, bevel=0.12, rough=0.95)
        k.cyl(0.92, 0.32, (0, -0.05, 0.5), "#ffffff", sides=18, bevel=0.1, rough=0.95)
        k.sphere(0.27, (0, -0.05, 1.22), "#ffffff", rough=0.95)
        out.append(("Head", k.root))
    else:
        raise ValueError("unknown thing to wear %r" % kind)
    return out


def boot(k):
    _boot(k)


def boot_skate(k):
    _boot(k, True, 0.33)


def skate_blade(k):
    k.box((0.14, 2.3, 0.3), (0, 0, 0.17), "#dfe8f2", rough=0.15, bevel=0.02)
    k.box((0.14, 0.45, 0.4), (0, 1.2, 0.33), "#dfe8f2", rot=(38, 0, 0), rough=0.15, bevel=0.02)
    for y in (-0.6, 0.6):
        k.box((0.34, 0.3, 0.3), (0, y, 0.45), "#a2572c", bevel=0.03)


def hammer(k):
    k.cyl(0.1, 1.9, (0, 0, 0.95), "#a8703f", sides=10)
    k.box((0.42, 1.05, 0.42), (0, 0.1, 1.95), "#8b95a3", rough=0.3, bevel=0.06)


def workbench(k):
    k.box((4.6, 2.0, 0.3), (0, 0, 2.25), "#a8703f", bevel=0.05)
    for x in (-2.0, 2.0):
        for y in (-0.75, 0.75):
            k.box((0.3, 0.3, 2.1), (x, y, 1.05), "#5b3a26", bevel=0.04)
    k.box((4.0, 0.2, 0.5), (0, 0.75, 1.8), "#5b3a26", bevel=0.03)


def danger_sign(k):
    k.box((0.36, 0.3, 4.6), (0, -0.1, 2.3), "#7a4f2e", bevel=0.05)
    k.box((4.4, 0.28, 2.5), (0, 0.12, 3.9), "#f2c230", bevel=0.08)
    k.box((4.7, 0.2, 2.8), (0, 0.06, 3.9), "#3b2417", bevel=0.08)
    for body, z, sz in (("DANGER!", 4.35, 0.95), ("ICE", 3.3, 0.95)):
        t = S_text(body, (0, 0.3, z), sz, "#b3201f")
        t.parent = k.root
    k.box((4.6, 0.6, 0.24), (0, 0.06, 5.36), "#ffffff", bevel=0.1)


def ice_crack(k):                                    # a star of cracks where someone landed; lies flat on the ice
    rng = random.Random(5)
    for i in range(9):
        a = i * 40 + rng.uniform(-14, 14)
        x = y = 0.0
        for j in range(rng.choice((2, 3, 4))):
            L = rng.uniform(0.6, 1.2)
            dx, dy = math.cos(math.radians(a)) * L, math.sin(math.radians(a)) * L
            k.box((L + 0.06, 0.13 - 0.025 * j, 0.02), (x + dx / 2, y + dy / 2, 0.02), "#f4fbff", rot=(0, 0, a), bevel=0.0)
            x, y, a = x + dx, y + dy, a + rng.uniform(-38, 38)


BUILDERS = {name: fn for name, fn in globals().items() if callable(fn) and name in (
    "clippers controller mug knife soda toothbrush ticket golden_key remote remote_floor cookie salad_fork pizza_slice half_sandwich tape_roll homework homework_desk lamp "
    "lamp_broken mud cookie_jar plates_broken plate_stack tray pizza_box nest night_light alarm_clock console skateboard bike car "
    "swing_set bleachers stairs marker pool_noodle oven_mitt mailbag microphone soccer_ball cereal_bowl wedding_arch "
    "rocking_chair shelf_photo sandbox slide jungle_gym exam_bed medical_cabinet maze_door maze_slab door_leaf "
    "statue_broken puddle fallen_slab map_paper map_stack map_pile pizza_box_open finish_ribbon cash money_pile school_desk gem envelope "
    "treasure_chest silver_key balloon_bunch balloon balloon_yellow cake scissors fence_panel balcony toy_car "
    "park_bench soap "
    "fire_pit fire_pit_big fire_ring fire_ring_near fire_ring_close fire_ring_blue building_fire burnt_handprint broom "
    "candle_holder candle_holder_melted ash_pile fireball fireball_blue flame "
    "pizza_box_closed clock_face clock_hand birdseed stopwatch backpack duck_night_light sky_lights promise_poster "
    "fruitcake socks "
    "macaroni_necklace macaroni_hat glue_bottle macaroni_pile gift_box gift_pile xmas_tree paper_scraps birthday_cake cake_smashed balloon_strings couch bathtub fridge loose_bed mailbox gold_heap loot_sack top_hat pirate_hat "
    "shoes doorframe door_knob pie tissue_box fancy_hat sneeze_cloud hill "
    "wooden_spoon spoon_handle spoon_head tree bed_bare blanket pillow storybook glow_eyes "
    "egg meatloaf crown feathers soccer_goal giant_fan broccoli worksheet "
    "rock rock_pile rock_bag padlock door_key board_pile wall_clock_0 wall_clock_1 wall_clock_2 wall_clock_3 "
    "trophy lottery_ticket kazoo whistle unicorn slime_jar slime_jar_open santa_hat lawn_hat lawn_patch snowbank moon_crater "
    "cloud cloud_big cloud_small snowy_pine window_frame height_counter height_counter_2k height_counter_3k "
    "jump_rope_end house_clock microwave wristwatch headset cookie_plate wreath bus_sign leaf_blower "
    "bakery_oven tree_roots grape iv_stand party_hat armchair party_horn saucepan jump_banner kitchen_chair coffee_table tower_clock ceiling_hole plaster_chunk rooftop pocket_phone robe_pass "
    "chimney").split()}


def build(name, parent=None):
    """name = "prop" or "prop:opt:opt" / "prop:7:40" (OPTS builders: variants + a time, in any order)."""
    base = name.split(":")[0]
    k = Kit("prop_" + base)
    if base in OPTS:
        hm = parse_time(name[len(base):])
        opts = [o for o in re.sub(r"\d{1,2}:\d{2}", "", name[len(base):]).split(":") if o]
        BUILDERS[base](k, opts, hm)
    else:
        BUILDERS[base](k)
    if parent is not None:
        k.root.parent = parent
    return k.root


# ------------------------------------------------------------------ sets track (2026-12-17): the oven
# front + the plug. Kept in their own section (other tracks own the clocks above). Keys: plan_story._oven_keys,
# render: sets._oven_parts. Named children the keys drive: "hinge_door" (empty, the door's bottom hinge: rotates
# about local x, 0 shut, -90 open toward +y), "part_<name>" empties (shown / hidden with their children: d12, d740,
# eyes, plugged), "press_btn" (empty, the clock buttons: nudged in on each press).

OVEN_RED, OVEN_WHITE = "#ff3b30", "#fff1d6"
_SEGS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
         "7": "abc", "8": "abcdefg", "9": "abcdfg", " ": ""}


def _empty(k, name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = parent or k.root
    e.location = loc
    return e


def _adopt(obs, parent):
    for ob in obs if isinstance(obs, (list, tuple)) else [obs]:
        ob.parent = parent
    return obs


def _seven_seg(k, text, cx, y, cz, h, color, emit, parent, thick=0.02):
    """Chunky 7-segment digits ("12:00", " 7:40") centred at (cx, y, cz), h tall, facing +y; read left to right
    from the front (+x is screen-LEFT, so the first character sits at +x)."""
    w, t = 0.55 * h, 0.14 * h
    pitch, colon = w + 0.32 * h, 0.4 * h
    chars = [c for c in text]
    widths = [colon if c == ":" else pitch for c in chars]
    sx = -sum(widths) / 2
    obs = []
    for c, cw in zip(chars, widths):
        mid = sx + cw / 2
        x = cx - mid                               # screen-right -> -x
        if c == ":":
            for dz in (-0.22 * h, 0.22 * h):
                obs.append(k.box((t, thick, t), (x, y, cz + dz), color, emit=emit, bevel=0.0))
        else:
            hw_, hh_ = w / 2, h / 2
            seg = {"a": ((w, t), (0, hh_ - t / 2)), "d": ((w, t), (0, -hh_ + t / 2)), "g": ((w, t), (0, 0)),
                   "f": ((t, hh_), (-hw_ + t / 2, hh_ / 2)), "b": ((t, hh_), (hw_ - t / 2, hh_ / 2)),
                   "e": ((t, hh_), (-hw_ + t / 2, -hh_ / 2)), "c": ((t, hh_), (hw_ - t / 2, -hh_ / 2))}
            for s in _SEGS.get(c, ""):
                (sw, sh), (ox, oz) = seg[s]
                obs.append(k.box((sw * 0.92 if sw > sh else sw, thick, sh * 0.9 if sh > sw else sh),
                                 (x - ox, y, cz + oz), color, emit=emit, bevel=0.0))
        sx += cw
    return _adopt(obs, parent)


def _part_light(parent, color, energy, loc):
    L = bpy.data.lights.new("oven_glow", "POINT")
    L.energy = energy
    L.color = S.hexcol(color)[:3]
    L.shadow_soft_size = 0.4
    ob = bpy.data.objects.new("oven_glow", L)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def oven_front(k):
    """A range's front for the kitchen (3.6 wide, 4.8 tall incl. the backguard; base z 0; local y 0 = the cabinet
    face, place it at (0, -7.2, 0) in kitchen / kitchen_doorway). Stainless door with a dark glass window and a bar
    handle on a bottom hinge ("hinge_door"); a backguard on the counter (z 3.3-4.6) with a black digital display
    (dim 88:88 ghosts; lit "12:00" red = part_d12, " 7:40" warm white = part_d740, both hidden until keyed) and four
    clock buttons ("press_btn"); two red keyhole eyes in the door glass (part_eyes, hidden until keyed); the plug in
    the wall socket at (2.4, -7.27, 3.9) with its cord looping to the backguard (part_plugged, shown until unplugged).
    plan.json keys: plan_story._oven_keys."""
    steel, dark_steel, glass = "#d3d8dd", "#2b3036", "#0b0f14"
    for (sx, sz, x, z) in ((3.6, 0.12, 0, 2.9), (3.6, 0.12, 0, 0.16), (0.12, 2.8, 1.76, 1.53), (0.12, 2.8, -1.76, 1.53)):
        k.box((sx, 0.05, sz), (x, 0.025, z), dark_steel, rough=0.4, bevel=0.02)     # surround around the opening
    hinge = _empty(k, "hinge_door", (0, 0.03, 0.26))
    d = [k.box((3.4, 0.14, 2.52), (0, 0.07, 1.26), steel, rough=0.28, bevel=0.06),
         k.box((2.66, 0.02, 1.34), (0, 0.145, 1.5), dark_steel, rough=0.3, bevel=0.0),
         k.box((2.46, 0.02, 1.14), (0, 0.155, 1.5), glass, rough=0.06, bevel=0.0),
         k.box((2.9, 0.16, 0.16), (0, 0.42, 2.22), "#aeb5bd", rough=0.25, bevel=0.06)]
    for x in (-1.3, 1.3):
        d.append(k.box((0.14, 0.3, 0.14), (x, 0.28, 2.22), "#aeb5bd", rough=0.25, bevel=0.03))
    _adopt(d, hinge)
    eyes = _empty(k, "part_eyes", (0, 0, 0), parent=hinge)
    for x in (-0.42, 0.42):                                                  # keyhole eyes in the glass
        e1 = k.cyl(0.13, 0.02, (x, 0.172, 1.66), "#ff2a2a", rot=(90, 0, 0), sides=16, emit=9.0, bevel=0.0)
        e2 = k.prism([(-0.05, 0.0), (0.05, 0.0), (0.1, -0.26), (-0.1, -0.26)], 0.02, (x, 0.172, 1.62), "#ff2a2a",
                     rot=(90, 0, 0), emit=9.0)
        _adopt([e1, e2], eyes)
    # backguard on the counter (back face at y -0.05: 0.05 in front of the kitchen's backsplash band)
    k.box((3.6, 0.25, 1.3), (0, 0.075, 3.95), "#c9ced4", rough=0.3, bevel=0.05)
    k.box((3.7, 0.3, 0.08), (0, 0.075, 4.62), dark_steel, rough=0.4, bevel=0.03)
    k.box((2.05, 0.03, 0.86), (0, 0.215, 3.98), "#07080a", rough=0.15, bevel=0.0)
    ghost = _empty(k, "oven_ghost")
    _seven_seg(k, "88:88", 0, 0.234, 3.98, 0.56, "#16191d", 0.0, ghost, thick=0.01)
    for name, text, col, em, light in (("part_d12", "12:00", OVEN_RED, 7.0, 30.0),
                                       ("part_d740", " 7:40", OVEN_WHITE, 4.0, 14.0)):
        p = _empty(k, name)
        _seven_seg(k, text, 0, 0.243, 3.98, 0.56, col, em, p)
        _part_light(p, col, light, (0, 0.9, 3.9))
    press = _empty(k, "press_btn")
    for x in (-1.42, 1.42):
        for z in (3.75, 4.2):
            _adopt(k.box((0.34, 0.08, 0.24), (x, 0.24, z), "#e8ebee", rough=0.4, bevel=0.04), press)
    plugged = _empty(k, "part_plugged")                                      # the plug in the wall socket + cord
    _adopt([k.box((0.3, 0.3, 0.4), (2.4, 0.11, 3.72), "#202124", rough=0.5, bevel=0.06)] +
           k.tube([(2.4, 0.12, 3.5), (2.34, 0.15, 3.39), (2.15, 0.13, 3.36), (1.96, 0.09, 3.42), (1.82, 0.06, 3.52)],
                  0.05, "#1c1c1c", sides=8), plugged)
    k.tube([(1.82, 0.06, 3.52), (1.74, 0.05, 3.56)], 0.05, "#1c1c1c", sides=8)          # where the cord leaves
    for g in (eyes, ) + tuple(o for o in k.root.children if o.name.split(".")[0] in ("part_d12", "part_d740")):
        for o in g.children_recursive:                                       # lit digits + eyes: off until keyed
            o.hide_render = True


def plug(k):
    """A black two-prong plug (held: prongs forward, +y) with a stub of cord out the back; the rest of the cord is
    a plan "tether" with "hand": "r" from the oven's backguard side (about (1.8, -7.15, 3.5)) to the holder's fist."""
    k.box((0.34, 0.46, 0.3), (0, 0, 0.15), "#202124", rough=0.5, bevel=0.07)
    for x in (-0.08, 0.08):
        k.box((0.05, 0.24, 0.13), (x, 0.34, 0.15), "#c9ced4", rough=0.25, bevel=0.0)
    k.tube([(0, -0.22, 0.15), (0, -0.36, 0.13), (0, -0.46, 0.1)], 0.05, "#1c1c1c", sides=8)


BUILDERS.update(oven_front=oven_front, plug=plug)

# ------------------------------------------------------------------ plate kit (2026-12-21)
# States are options after ":" (OPTS builders, like the clocks): "dinner_plate:mound", "giant_spoon:full",
# "fork:bite", "pie_tin:bite", "crumb_banner:strip", "plate_stack:peas", "cookie_plate:one". Swap states with two
# props and show / hide on a cut. The colour rule (the story depends on it): the pea is the ONLY green in any food.

PLATE, PLATE_WELL = "#fbfbf8", "#ecece6"
MASH, ROAST, GRAVY, CARROT, ROLL = "#f3e6c4", "#7a3e1d", "#5a2d12", "#e8742a", "#d9a45a"
PEA, CRUMB, SILVER, TIN = "#3ddc4a", "#d9a95b", "#dfe4ea", "#c6ccd2"
PIE_CRUST, PIE_DARK, PIE_FILL = "#d6a05a", "#b9803d", "#b3202a"                  # the `pie` crust, cherry filling


def _metal(ob, color=SILVER, rough=0.25, metallic=0.8):
    """Swap a part to polished metal (the spoon, the fork, the pie tins)."""
    key = ("metal", color, rough, metallic)
    if key not in _MATS:
        m = S.mat("prop_metal_%s" % color.strip("#"), color, rough)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = metallic
        _MATS[key] = m
    for o in ob if isinstance(ob, (list, tuple)) else [ob]:
        o.data.materials[0] = _MATS[key]
    return ob


def _lathe(k, prof, color, sides=28, rough=0.5, emit=0.0):
    """A surface of revolution about z from a profile [(r, z), ...] (an r of 0 closes that end): hollow plates, tins."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), z))
                          for i in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            if len(a) == 1 and len(b) > 1:
                bm.faces.new((a[0], b[i], b[j]))
            elif len(b) == 1 and len(a) > 1:
                bm.faces.new((a[i], b[0], a[j]))
            elif len(a) > 1:
                bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = k._ob(bm, color, (0, 0, 0), (0, 0, 0), rough, emit, 0.0, True)
    md = ob.modifiers.new("split", "EDGE_SPLIT")                 # smooth round the axis, crisp at the profile corners
    md.split_angle = math.radians(35)
    return ob


def _glint(k, r, loc, tilt=55):
    """A 4-point sparkle (pure white glow), leaning back so it reads from a high camera and from the front."""
    return _flat_emit(k.prism(_star_pts(r, inner=0.22, n=4), 0.02, loc, "#ffffff", rot=(tilt, 0, 0)), "#ffffff", 4.0)


def _plate(k, r=0.75, shiny=False, z=0.0, color=PLATE):
    """A white dinner plate, radius r, 0.14 tall: a foot, a raised rim, a shallow well (its floor at z + 0.06)."""
    rough = 0.04 if shiny else 0.3
    ob = _lathe(k, [(0, 0), (r * 0.58, 0), (r, 0.1), (r, 0.14), (r * 0.9, 0.135), (r * 0.62, 0.06), (0, 0.06)], color,
                rough=rough)
    ob.location = (0, 0, z)
    k.cyl(r * 0.6, 0.01, (0, 0, z + 0.063), PLATE_WELL, sides=28, rough=rough, bevel=0.0)        # the well's floor
    return ob


def _roast_cube(k, loc, s=0.42, yaw=24):
    """ONE bite of roast: a chunky brown cube with a darker glazed top."""
    x, y, z = loc
    k.box((s, s, s), (x, y, z + s / 2), ROAST, rot=(0, 0, yaw), rough=0.8, bevel=0.07)
    k.box((s * 0.8, s * 0.8, 0.05), (x, y, z + s), GRAVY, rot=(0, 0, yaw), rough=0.3, bevel=0.02)


def _food_heap(k, z0):
    """A normal helping (~0.5 tall): mash with a gravy pool, two roast slices, carrot coins."""
    k.sphere(0.36, (-0.16, -0.1, z0 + 0.16), MASH, scale=(1, 1, 0.62), rough=0.9)
    k.sphere(0.2, (-0.16, -0.1, z0 + 0.35), GRAVY, scale=(1, 1, 0.35), rough=0.25)
    k.box((0.5, 0.16, 0.32), (0.26, -0.14, z0 + 0.15), ROAST, rot=(62, 0, 18), rough=0.8, bevel=0.05)
    k.box((0.5, 0.16, 0.32), (0.32, 0.12, z0 + 0.2), ROAST, rot=(55, 0, 30), rough=0.8, bevel=0.05)
    for (x, y, zz, t) in ((-0.2, 0.4, 0.05, 0), (0.08, 0.44, 0.07, 14), (-0.42, 0.22, 0.06, -12)):
        k.cyl(0.14, 0.08, (x, y, z0 + zz), CARROT, rot=(t, 0, 0), sides=14, rough=0.6, bevel=0.02)


_MOUND = ((0.0, 0.7, 0.68, 0.52), (0.7, 1.3, 0.52, 0.36), (1.3, 1.7, 0.36, 0.24))     # tiers: z0, z1, r0, r1


def _food_mound(k, z0, half=False):
    """The mountain of food Aunt Ladle serves: three tiers of cream mash, roast slices leaning on it, carrot coins,
    gravy rivers, a bread roll on top (2.1 above z0). half: the bottom tier with a scooped, gravy-pooled top (1.0).
    No green anywhere."""
    tiers = _MOUND[:1] if half else _MOUND

    def rad(z):
        for a, b, ra, rb in tiers:
            if z <= b:
                return ra + (rb - ra) * (max(z, a) - a) / (b - a)
        return tiers[-1][3]

    def on(ang, z, out=0.02):
        a = math.radians(ang)
        return ((rad(z) + out) * math.cos(a), (rad(z) + out) * math.sin(a), z0 + z)

    for i, (a, b, ra, rb) in enumerate(tiers):
        k.cyl(ra, b - a, (0, 0, z0 + (a + b) / 2), MASH, r2=rb, sides=18, rough=0.9, bevel=0.0)
        n, lr = 8 - 2 * i, 0.2 - 0.04 * i
        for j in range(n):                                                    # lumps of mash round each tier's foot
            g = 2 * math.pi * j / n + 0.5 * i
            k.sphere(lr, ((ra - lr * 0.45) * math.cos(g), (ra - lr * 0.45) * math.sin(g), z0 + a + lr * 0.7), MASH,
                     scale=(1, 1, 0.8), rough=0.9)
    top, rt = tiers[-1][1], tiers[-1][3]
    if half:
        k.sphere(rt, (0, 0, z0 + top), MASH, scale=(1, 1, 0.5), rough=0.9)                       # scooped top
        k.sphere(rt * 0.6, (0.03, 0.04, z0 + top + 0.19), GRAVY, scale=(1, 1, 0.36), rough=0.25)   # gravy pool
        k.box((0.46, 0.13, 0.36), (-0.2, -0.16, z0 + top + 0.2), ROAST, rot=(70, 0, 35), rough=0.8, bevel=0.05)
        rivers = ((75, 0.18), (255, 0.3))
        slices = ((30, 0.4), (150, 0.46), (265, 0.4))
        coins = ((108, 0.3), (228, 0.3), (300, 0.34), (345, 0.28), (58, 0.24), (190, 0.5))
    else:
        k.sphere(rt * 1.2, (0, 0, z0 + top), GRAVY, scale=(1, 1, 0.5), rough=0.25)               # gravy cap
        k.sphere(0.27, (0, 0, z0 + top + 0.2), ROLL, scale=(1.14, 1.0, 0.82), rough=0.75)         # the roll on top
        k.box((0.3, 0.06, 0.05), (0, 0, z0 + top + 0.41), "#b9833f", rot=(0, 0, 30), rough=0.8, bevel=0.02)
        rivers = ((80, 0.3), (200, 0.6), (320, 0.18))
        slices = ((30, 0.4), (150, 0.46), (265, 0.4), (95, 1.0), (215, 1.04))
        coins = ((108, 0.3), (228, 0.3), (300, 0.34), (345, 0.28), (58, 0.24), (150, 1.0), (275, 0.98), (350, 1.02),
                 (20, 0.9), (40, 1.5), (160, 1.52), (280, 1.48))
    for ang, zend in rivers:                                                  # gravy rivers down the sides
        n = max(3, int((top - zend) / 0.3) + 1)
        pts = [on(ang + (7 if i % 2 else -7), top - (top - zend) * i / (n - 1), out=0.03) for i in range(n)]
        k.tube(pts, 0.075, GRAVY, sides=8, rough=0.25)
        k.sphere(0.11, pts[-1], GRAVY, scale=(1, 1, 1.25), rough=0.25)
    for ang, z in slices:                                                     # roast slices leaning on the mash
        k.box((0.46, 0.13, 0.4), on(ang, z, out=0.03), ROAST, rot=(13, 0, ang - 90), rough=0.8, bevel=0.05)
    for ang, z in coins:                                                      # carrot coins stuck on the slope
        k.cyl(0.14 if z < 1.3 else 0.12, 0.07, on(ang, z, out=0.03), CARROT, rot=(-77, 0, ang - 90), sides=14,
              rough=0.6, bevel=0.02)


def dinner_plate(k, opts=(), hm=None):
    """A white dinner plate, radius 0.75 (placed, or held flat by its near rim). States, one option after ":":
    (none) = empty; food = a normal helping; bite = ONE brown roast cube; mound = the mountain (2.25 tall: over a
    seated adult's head from across the table); half = the mound eaten down to half; pea = ONE bright green pea
    (r 0.22, oversized on purpose, glows a little); licked = empty and extra shiny, with sparkles."""
    licked = "licked" in opts
    _plate(k, shiny=licked)
    if licked:
        _glint(k, 0.2, (0.3, 0.2, 0.3))
        _glint(k, 0.12, (-0.36, -0.12, 0.24))
        k.box((0.5, 0.07, 0.012), (-0.1, 0.34, 0.068), "#ffffff", rot=(0, 0, 14), rough=0.05, emit=1.5, bevel=0.0)
    elif "food" in opts:
        _food_heap(k, 0.06)
    elif "bite" in opts:
        _roast_cube(k, (0.04, 0.0, 0.06))
    elif "mound" in opts:
        _food_mound(k, 0.06)
    elif "half" in opts:
        _food_mound(k, 0.06, half=True)
    elif "pea" in opts:
        k.sphere(0.22, (0, 0, 0.27), PEA, rough=0.3, emit=0.2)


def giant_spoon(k, opts=(), hm=None):
    """Aunt Ladle's giant silver serving spoon (hand prop, held upright by the bottom of the handle: handle along z,
    the bowl on top with its hollow toward +y). Bowl 0.95 across, handle 2.6, 3.8 tall: about 3x a ladle.
    "giant_spoon:full" = a blob of gravy in the bowl, with a drip."""
    parts = [k.box((0.2, 0.11, 2.3), (0, 0, 1.45), SILVER, bevel=0.05),                          # handle z 0.3-2.6
             k.sphere(1.0, (0, 0, 0.32), SILVER, scale=(0.21, 0.09, 0.32)),                        # flared end
             k.sphere(1.0, (0, 0.04, 3.2), SILVER, scale=(0.475, 0.22, 0.6))]                      # bowl z 2.6-3.8
    _metal(parts)
    _metal(k.sphere(1.0, (0, 0.17, 3.2), "#aeb6bf", scale=(0.38, 0.1, 0.5)), "#aeb6bf", 0.18)     # the hollow
    k.box((0.07, 0.03, 0.5), (-0.2, 0.25, 3.3), "#ffffff", rot=(0, 0, 0), rough=0.05, emit=1.2, bevel=0.0)   # shine
    if "full" in opts:
        k.sphere(1.0, (0, 0.2, 3.17), GRAVY, scale=(0.36, 0.2, 0.46), rough=0.2)                  # gravy blob
        k.sphere(0.1, (0.12, 0.28, 2.66), GRAVY, scale=(1, 1, 1.5), rough=0.2)                    # a drip
        k.sphere(0.07, (-0.12, 0.38, 3.34), "#8a5a3a", scale=(1, 0.5, 1.4), rough=0.1, emit=0.2)  # wet highlight


def fork(k, opts=(), hm=None):
    """A chunky silver dinner fork (hand prop, held upright like the spoons: handle along z, three tines on top;
    0.52 wide, 1.9 tall, ~2x real size so it reads). "fork:bite" = one brown roast cube speared on the tines (the
    last bite). Also works placed: lay it down with a path pitch of 90."""
    parts = [k.box((0.2, 0.1, 0.95), (0, 0, 0.62), SILVER, bevel=0.05),                          # handle
             k.sphere(1.0, (0, 0, 0.22), SILVER, scale=(0.17, 0.08, 0.22)),                        # rounded end
             k.box((0.52, 0.1, 0.32), (0, 0, 1.22), SILVER, bevel=0.06)]                           # shoulder
    for x in (-0.2, 0.0, 0.2):
        parts.append(k.box((0.11, 0.09, 0.56), (x, 0, 1.62), SILVER, bevel=0.03))                 # tines to z 1.9
    _metal(parts)
    if "bite" in opts:
        k.box((0.44, 0.44, 0.42), (0, 0, 1.6), ROAST, rot=(0, 0, 14), rough=0.8, bevel=0.07)
        k.box((0.36, 0.36, 0.05), (0, 0, 1.81), GRAVY, rot=(0, 0, 14), rough=0.3, bevel=0.02)


def _tin(k, shiny=False):
    """A pie tin, 1.9 across the rim, 0.34 tall: brushed aluminium, flat floor at z 0.05, flared wall, rolled rim."""
    ob = _lathe(k, [(0, 0), (0.64, 0), (0.9, 0.3), (0.95, 0.3), (0.95, 0.34), (0.86, 0.34), (0.6, 0.05), (0, 0.05)],
                TIN)
    _metal(ob, TIN, 0.12 if shiny else 0.38, 0.85)
    return ob


def pie_tin(k, opts=(), hm=None):
    """A pie tin for the pie-eating contest (placed, 1.9 across; scale ~1.3 for a contest-sized pie). States:
    (none) = empty and licked shiny; bite = one wedge of cherry pie left, and crumbs; full = a whole lattice pie
    (the `pie` crust). Add ":first" for a blue "1ST" rosette leaning on the front rim (+y)."""
    full, bite = "full" in opts, "bite" in opts
    _tin(k, shiny=not (full or bite))
    if full:
        k.cyl(0.82, 0.3, (0, 0, 0.21), PIE_CRUST, r2=0.86, sides=28, rough=0.8, bevel=0.0)        # the pie's body
        k.cyl(0.74, 0.06, (0, 0, 0.38), PIE_FILL, sides=28, rough=0.35, bevel=0.0)                # cherry filling
        for d in (-0.45, -0.15, 0.15, 0.45):                                                       # the lattice
            ln = 2 * math.sqrt(0.76 ** 2 - d ** 2)
            k.box((ln, 0.15, 0.06), (0, d, 0.43), PIE_CRUST, rough=0.8, bevel=0.02)
            k.box((0.15, ln, 0.06), (d, 0, 0.47), "#e0ae68", rough=0.8, bevel=0.02)
        k.torus(0.8, 0.09, (0, 0, 0.42), PIE_DARK, seg=28, ring=8, rough=0.8)
        for i in range(14):                                                                        # crimped edge
            a = 2 * math.pi * i / 14
            k.sphere(0.11, (0.82 * math.cos(a), 0.82 * math.sin(a), 0.45), PIE_CRUST, scale=(1, 1, 0.8), rough=0.8)
    elif bite:
        a0, a1 = math.radians(242), math.radians(298)                # the tip at the middle, the crust arc toward -y:
        arc = [(0.66 * math.cos(a0 + (a1 - a0) * i / 5), 0.66 * math.sin(a0 + (a1 - a0) * i / 5)) for i in range(6)]
        k.prism([(0, 0.06)] + arc, 0.06, (0, 0, 0.08), PIE_CRUST, rough=0.8)                      # (the cut sides
        k.prism([(0, 0.06)] + arc, 0.2, (0, 0, 0.21), PIE_FILL, rough=0.35)                       # show from +y)
        k.prism([(0, 0.06)] + arc, 0.06, (0, 0, 0.34), "#e0ae68", rough=0.8)
        for i in range(4):                                                                         # its crimped crust
            a = a0 + (a1 - a0) * i / 3
            k.sphere(0.12, (0.68 * math.cos(a), 0.68 * math.sin(a), 0.3), PIE_CRUST, scale=(1, 1, 1.5), rough=0.8)
        for (x, y, s) in ((0.36, 0.2, 0.1), (-0.3, 0.3, 0.08), (0.1, 0.42, 0.07), (-0.42, -0.02, 0.07),
                          (0.45, -0.1, 0.06), (-0.12, 0.2, 0.06)):
            k.box((s, s, s * 0.6), (x, y, 0.05 + s * 0.3), CRUMB, rot=(0, 0, s * 900), rough=0.8, bevel=0.01)
        k.sphere(0.12, (0.2, 0.05, 0.06), PIE_FILL, scale=(1.3, 1, 0.2), rough=0.3)               # a smear
    else:
        _glint(k, 0.2, (0.28, 0.1, 0.34))
        _glint(k, 0.12, (-0.34, -0.2, 0.3))
    if "first" in opts:
        import sets_school
        blue, gold = "#2563eb", "#facc15"
        for i in range(10):                                                                        # ruffle
            a = 2 * math.pi * i / 10
            k.sphere(0.13, (0.3 * math.cos(a), 1.0, 0.55 + 0.3 * math.sin(a)), blue, scale=(1, 0.4, 1), rough=0.5)
        k.cyl(0.3, 0.1, (0, 1.0, 0.55), gold, rot=(90, 0, 0), sides=20, rough=0.3, bevel=0.02)
        for sx in (-1, 1):
            k.box((0.16, 0.06, 0.5), (sx * 0.14, 0.99, 0.22), blue, rot=(0, sx * -16, 0), rough=0.5, bevel=0.02)
        t = sets_school.center_caps(sets_school.text("1ST", (0, 1.06, 0.55), 0.24, "#1e3a8a", extrude=0.01, emit=1.0))
        t.parent = k.root


def crumb_banner(k, opts=(), hm=None):
    """The pie contest's "LEAVE ONE CRUMB" banner (placed; hang it with its base z, it faces +y): a cream cloth card
    8 wide, 3 tall, red painted letters on two lines, hems, rope ties, one top corner (screen-right) peeling.
    "crumb_banner:strip" = the same on one line, 8 x 1.5."""
    import sets_school
    strip = "strip" in opts
    H, c = (1.5, 0.55) if strip else (3.0, 0.85)
    cloth, hem, red, rope = "#f4ecd8", "#dccfae", "#b3202a", "#8a6a3c"
    k.prism([(-4, 0), (4, 0), (4, H), (-4 + c, H), (-4, H - c)], 0.08, (0, 0, 0), cloth, rot=(90, 0, 0), rough=0.9)
    for z in (0.08, H - 0.08):                                                                    # stitched hems
        w = 8.0 if z < 1 else 8.0 - c
        k.box((w - 0.1, 0.1, 0.07), ((8.0 - w) / 2, 0, z), hem, rough=0.9, bevel=0.0)
    s = c / math.sqrt(2)                                                                           # the peeled corner
    k.prism([(-s, 0), (s, 0), (0, s)], 0.05, (-4 + c / 2, 0.07, H - c / 2), hem, rot=(90 + 40, -45, 0), rough=0.9)
    for (x, z, dx, dz) in ((4.0, H - 0.1, 0.5, 0.45), (4.0, 0.1, 0.5, -0.3), (-4.0, 0.1, -0.5, -0.3)):   # rope ties
        k.tube([(x - dx * 0.2, 0.02, z - dz * 0.2), (x + dx, 0.02, z + dz)], 0.05, rope, sides=8, joints=False)
        k.sphere(0.09, (x - dx * 0.2, 0.05, z - dz * 0.2), "#b9a98a", scale=(1, 0.5, 1), rough=0.6)   # eyelet
    k.tube([(-4.3, 0.02, H + 0.5), (-4.25, 0.1, H + 0.1), (-4.05, 0.2, H - 0.35)], 0.05, rope, sides=8)   # snapped
    lines = (("LEAVE ONE CRUMB", H / 2, 0.74), ) if strip else (("LEAVE ONE", H * 0.7, 1.05), ("CRUMB", H * 0.28, 1.2))
    for body, z, size in lines:
        t = sets_school.center_caps(sets_school.text(body, (0.12 if strip else 0.0, 0.06, z), size, red, extrude=0.02,
                                                     emit=0.9))
        t.parent = k.root


def _pea_stack(k):
    """plate_stack:peas: ten white plates, 0.17 apart, each resting on a pea that peeks out at its rim."""
    fan = (-52, 34, -14, 58, -36, 12, 46, -58, 22, -6)                # where each pea peeks out, deg off +y
    for i, off in enumerate(fan):
        a = math.radians(90 + off)
        z = i * 0.17
        ox, oy = -0.06 * math.cos(a), -0.06 * math.sin(a)             # the plate shies away from its pea
        ob = _plate(k, z=z)
        ob.location = (ox, oy, z)
        k.sphere(0.13, (0.69 * math.cos(a), 0.69 * math.sin(a), z + 0.2), PEA, rough=0.3, emit=0.25)
    k.sphere(0.13, (0.1, 0.12, 9 * 0.17 + 0.19), PEA, rough=0.3, emit=0.25)       # and one in the top plate


def cardigan_button(k):
    """One of Dad's cardigan buttons (placed / flying on a path; 0.35 across, standing on its edge, faces +y and
    -y): big glossy white, a raised rim, four holes, a brown thread cross on both faces."""
    white, thread = "#fbfbf8", "#6b4423"
    k.cyl(0.175, 0.07, (0, 0, 0.175), white, rot=(90, 0, 0), sides=24, rough=0.08, bevel=0.02)
    k.torus(0.15, 0.03, (0, 0, 0.175), white, rot=(90, 0, 0), seg=24, ring=6, rough=0.08)
    for sy in (-1, 1):
        for a in (45, -45):
            k.box((0.17, 0.02, 0.035), (0, sy * 0.04, 0.175), thread, rot=(0, a, 0), rough=0.8, bevel=0.0)
        for (x, z) in ((-0.055, -0.055), (0.055, -0.055), (-0.055, 0.055), (0.055, 0.055)):
            k.sphere(0.022, (x, sy * 0.04, 0.175 + z), "#3b2314", rough=0.8)
        k.box((0.02, 0.01, 0.1), (-0.09, sy * 0.042, 0.21), "#ffffff", rot=(0, 30, 0), emit=1.5, bevel=0.0)   # gloss


def pie_table(k):
    """The pie contest's long trestle table (placed; 16 long along x, 3.2 deep, top z 3.0): a plank top on three
    wooden A-frame trestles under a white cloth that hangs 1 stud down every side. Tins go on at z 3.0."""
    wood, wood2, W = "#8a5a2b", "#6f4520", "#fbfbf8"
    k.box((15.8, 3.0, 0.2), (0, 0, 2.84), wood, rough=0.8, bevel=0.04)
    k.box((16.2, 3.3, 0.06), (0, 0, 2.97), W, rough=0.85, bevel=0.02)                            # cloth: top z 3.0
    for sy in (-1, 1):
        k.box((16.2, 0.06, 1.0), (0, sy * 1.65, 2.5), W, rough=0.85, bevel=0.02)
        k.box((16.2, 0.07, 0.12), (0, sy * 1.65, 2.1), "#e7e2d6", rough=0.85, bevel=0.0)          # hem band
    for sx in (-1, 1):
        k.box((0.06, 3.3, 1.0), (sx * 8.1, 0, 2.5), W, rough=0.85, bevel=0.02)
    for x in (-6.0, 0.0, 6.0):                                                                     # trestles
        for sy in (-1, 1):
            k.box((0.32, 0.3, 2.86), (x, sy * 0.72, 1.4), wood, rot=(sy * 13, 0, 0), rough=0.8, bevel=0.05)
        k.box((0.24, 1.7, 0.22), (x, 0, 0.9), wood2, rough=0.8, bevel=0.04)
    k.box((12.2, 0.2, 0.2), (0, 0, 0.9), wood2, rough=0.8, bevel=0.04)                            # stretcher


OPTS.update({"dinner_plate", "giant_spoon", "fork", "pie_tin", "crumb_banner", "plate_stack", "cookie_plate"})
OPTS.add("glow_eyes")
OPTS.add("map_paper")
OPTS.add("maze_slab")
OPTS.add("maze_door")

# Each OPTS builder's options (#95), like render/creatures.py VARIANTS: read from the source without Blender
# (ast.literal_eval) by tools/asset_previews.py, so keep it a plain literal and in step with the builders. A group of
# one word is on/off; a longer group is pick one, its first word the default ("" = none of them). Tokens: "H:MM" = a
# time anywhere (the clocks), "#hex" = a colour #rrggbb, "sN" = a seed (s3, s12).
OPT_VARIANTS = {
    "house_clock": [["", "mantel", "pendulum"], ["cracked"], ["H:MM"]],
    "alarm_clock": [["H:MM"]], "tower_clock": [["H:MM"]], "microwave": [["H:MM"]],
    "wristwatch": [["digital"], ["H:MM"]],
    "party_hat": [["gold", "pink", "blue", "green", "purple", "red"], ["crooked"]],
    "armchair": [["olive", "rose", "blue", "brown"]], "party_horn": [["out"]],
    "dinner_plate": [["", "food", "bite", "mound", "half", "pea", "licked"]],
    "giant_spoon": [["full"]], "fork": [["bite"]], "pie_tin": [["", "full", "bite"], ["first"]],
    "crumb_banner": [["strip"]], "plate_stack": [["peas"]], "cookie_plate": [["one"]],
    "glow_eyes": [["red", "blue", "green", "purple", "yellow", "white", "orange", "#hex"], ["one"]],
    "map_paper": [["v2"], ["upside"]],
    "maze_slab": [["overgrown"], ["v2"], ["sN"]], "maze_door": [["overgrown"], ["v2"], ["sN"]],
}
BUILDERS.update(dinner_plate=dinner_plate, giant_spoon=giant_spoon, fork=fork, pie_tin=pie_tin,
                crumb_banner=crumb_banner, cardigan_button=cardigan_button, pie_table=pie_table)

# samjennings975-oss's fork: the fish town, drawings come alive, winter (2026-12-21/22)
BUILDERS.update({n_: globals()[n_] for n_ in (
    "fishing_rod fishing_rod_backwards fish fish_blue fish_pink sketchbook sketchpad dragon_drawing cat_drawing pencil "
    "pencil_stub eraser pee_puddle pee_arc toon_school toon_school_bit toon_school_bit2 school_rubble giant_pencil "
    "giant_eraser boot boot_skate skate_blade hammer workbench danger_sign ice_crack").split()})


# ------------------------------------------------------------------ bank, street and city props (2026-12-23, ported
# from ypv6wbr4mt-a11y's fork: their Shrinking Coins, Time Is Money, One Key and In This Academy props). Their file
# reassigns GOLD mid-way; these use their own _YPV_* colours so nothing above changes. Doors and levers move with the
# normal prop "path" keys (t, x, y, yaw[, z, pitch]): vault_door / cage_door swing by yaw about their hinge at x = 0,
# vault_lever pulls by pitch, glass_door slides, hover_car flies.

_YPV_GOLD, _YPV_GOLD2, _YPV_GOLDD = "#facc15", "#fbbf24", "#b7791f"


def _ypv_coin(k, x, y, z, r=0.32, tilt=(0, 0, 0)):
    k.cyl(r, 0.1, (x, y, z), _YPV_GOLD, rot=tilt, sides=20, rough=0.25, bevel=0.03)
    k.cyl(r * 0.62, 0.11, (x, y, z), _YPV_GOLD2, rot=tilt, sides=16, rough=0.3, bevel=0.0)


def coin(k):
    """One big cartoon gold coin, held up on edge (faces +y)."""
    k.cyl(0.42, 0.12, (0, 0, 0.42), _YPV_GOLD, rot=(90, 0, 0), sides=24, rough=0.22, bevel=0.04)
    k.cyl(0.27, 0.13, (0, 0, 0.42), _YPV_GOLD2, rot=(90, 0, 0), sides=20, rough=0.3, bevel=0.0)
    k.box((0.08, 0.14, 0.32), (0, 0, 0.42), _YPV_GOLDD, rough=0.4, bevel=0.0)


def coin_pile(k):
    """A heap of gold coins (about 2.6 wide, 1.3 tall)."""
    r = random.Random(7)
    for i in range(46):
        a, d = r.uniform(0, 2 * math.pi), r.uniform(0, 1.0) ** 0.7
        x, y = math.cos(a) * d * 1.2, math.sin(a) * d * 1.2
        z = 0.08 + (1 - d) * 1.1 * r.uniform(0.7, 1.0)
        _ypv_coin(k, x, y, z, tilt=(r.uniform(-25, 25), r.uniform(-25, 25), 0))


def coin_cart(k):
    """A banker's push cart: wooden tray on two big wheels, piled with gold coins, a purple-and-gold canopy and a
    push handle at the back (-y). About 4.4 wide, 4.2 deep, 6.4 tall."""
    wood, wood2, purple = "#9a5b2a", "#7c4520", "#7e22ce"
    k.box((4.0, 2.6, 1.0), (0, 0, 2.0), wood, rough=0.75, bevel=0.1)
    k.box((4.2, 2.8, 0.25), (0, 0, 2.55), wood2, rough=0.75, bevel=0.06)
    k.box((3.4, 0.08, 0.5), (0, 1.33, 2.0), _YPV_GOLD, rough=0.3, bevel=0.02)          # gold stripe on the front
    for x in (-2.15, 2.15):
        k.cyl(1.05, 0.3, (x, 0, 1.05), "#3f2a1a", rot=(0, 90, 0), sides=20, rough=0.8, bevel=0.06)
        k.cyl(0.35, 0.34, (x, 0, 1.05), _YPV_GOLD, rot=(0, 90, 0), sides=12, rough=0.3, bevel=0.03)
    k.box((0.25, 0.25, 1.5), (0, 1.1, 0.75), wood2, rough=0.8)                          # front leg (to the floor)
    r = random.Random(5)
    for i in range(40):                                                                 # heap of coins
        x, y = r.uniform(-1.7, 1.7), r.uniform(-1.0, 1.0)
        _ypv_coin(k, x, y, 2.7 + (1.0 - abs(x) / 1.7) * 0.8 * r.uniform(0.5, 1.0), r=0.3,
                  tilt=(r.uniform(-30, 30), r.uniform(-30, 30), 0))
    for (x, y) in ((-1.9, -1.2), (1.9, -1.2), (-1.9, 1.2), (1.9, 1.2)):                 # canopy poles
        k.box((0.16, 0.16, 3.0), (x, y, 4.1), _YPV_GOLD2, rough=0.4, bevel=0.03)
    k.box((4.4, 3.0, 0.3), (0, 0, 5.65), purple, rough=0.6, bevel=0.1)
    for i in range(9):                                                                  # scalloped trim
        k.box((0.42, 0.1, 0.4), (-1.9 + i * 0.475, 1.52, 5.35), _YPV_GOLD if i % 2 else purple, rough=0.5, bevel=0.03)
    k.box((1.6, 0.5, 0.6), (0, 0, 6.0), _YPV_GOLD, rough=0.3, bevel=0.1)                # crest
    k.box((3.0, 0.2, 0.2), (0, -2.0, 3.1), wood2, rough=0.7, bevel=0.05)                # push handle
    for x in (-1.4, 1.4):
        k.box((0.2, 0.9, 0.2), (x, -1.6, 2.85), wood2, rot=(25, 0, 0), rough=0.7, bevel=0.05)


def ledger(k):
    """A giant ledger, closed: thick maroon book with gold corners and a gold plate (held up, faces +y)."""
    k.box((1.9, 0.45, 2.4), (0, 0, 1.2), "#7f1d1d", rough=0.7, bevel=0.08)
    k.box((1.8, 0.4, 2.3), (0.06, 0, 1.2), "#fef3c7", rough=0.9, bevel=0.02)            # pages
    k.box((0.12, 0.47, 2.42), (-0.9, 0, 1.2), "#7f1d1d", rough=0.7, bevel=0.04)         # spine
    for (x, z) in ((-0.8, 0.15), (0.8, 0.15), (-0.8, 2.25), (0.8, 2.25)):
        k.box((0.3, 0.5, 0.3), (x, 0, z), _YPV_GOLD, rough=0.3, bevel=0.04)
    k.box((0.9, 0.06, 0.9), (0, 0.24, 1.35), _YPV_GOLD, rough=0.3, bevel=0.03)
    k.box((0.12, 0.08, 0.7), (0, 0.27, 1.35), "#7f1d1d", rough=0.5, bevel=0.0)


def ledger_open(k):
    """The giant ledger lying open on a desk: two big cream pages of red and black number rows (5.0 x 3.4)."""
    k.box((5.0, 3.4, 0.25), (0, 0, 0.12), "#7f1d1d", rough=0.7, bevel=0.06)
    for sx in (-1, 1):
        k.box((2.3, 3.1, 0.3), (sx * 1.22, 0, 0.3), "#fef3c7", rot=(0, sx * -4, 0), rough=0.9, bevel=0.04)
        for i in range(9):
            w = 1.4 if i % 3 else 1.9
            k.box((w, 0.08, 0.02), (sx * 1.22 - 0.1, 1.2 - i * 0.3, 0.47),
                  "#dc2626" if (i + (sx > 0)) % 3 == 0 else "#1f2937", rough=0.8, bevel=0.0)
    k.box((0.1, 3.2, 0.3), (0, 0, 0.35), "#5b1414", rough=0.6, bevel=0.0)
    k.box((0.12, 1.2, 0.12), (1.6, -0.3, 0.55), "#1f2937", rot=(0, 0, 35), rough=0.5, bevel=0.03)   # quill pen
    k.box((0.3, 0.9, 0.06), (1.95, 0.15, 0.62), "#f8fafc", rot=(0, 0, 35), rough=0.7, bevel=0.02)


def trash_can(k):
    """A green metal street trash can with a lid."""
    k.cyl(0.95, 2.6, (0, 0, 1.3), "#15803d", sides=18, rough=0.5, bevel=0.05)
    for z in (0.5, 1.3, 2.1):
        k.cyl(0.98, 0.12, (0, 0, z), "#166534", sides=18, rough=0.5, bevel=0.0)
    k.cyl(1.02, 0.18, (0, 0, 2.7), "#14532d", sides=18, rough=0.5, bevel=0.04)
    k.box((0.6, 0.2, 0.2), (0, 0, 2.85), "#14532d", rough=0.5, bevel=0.05)


def statue(k, stache=False):
    """A town founder's statue on a pedestal: a stone man in a long coat and hat, one hand on his chest (9.9 tall).
    statue_mustache: the same with a fresh black painted-on mustache."""
    st, st2 = "#8a8e93", "#9da0a3"
    k.box((4.0, 4.0, 2.4), (0, 0, 1.2), st2, rough=0.9, bevel=0.15)
    k.box((4.4, 4.4, 0.4), (0, 0, 2.5), st, rough=0.9, bevel=0.1)
    k.box((2.6, 0.08, 0.7), (0, 2.02, 1.4), "#a16207", rough=0.4, bevel=0.02)          # brass plaque
    for x in (-0.55, 0.55):
        k.box((0.95, 1.0, 2.2), (x, 0, 3.8), st2, rough=0.9, bevel=0.1)
    k.box((2.4, 1.3, 2.4), (0, 0, 6.1), st2, rough=0.9, bevel=0.1)                     # coat
    k.box((2.6, 1.4, 0.9), (0, 0, 4.9), st2, rough=0.9, bevel=0.1)                     # coat tails
    k.box((0.9, 1.0, 2.1), (-1.65, 0, 6.0), st2, rough=0.9, bevel=0.1)
    k.box((0.9, 0.9, 1.6), (1.25, 0.6, 6.5), st2, rot=(-60, 0, 20), rough=0.9, bevel=0.1)
    k.box((1.6, 1.4, 1.5), (0, 0, 8.05), st, rough=0.9, bevel=0.15)                    # head
    k.box((0.22, 0.05, 0.22), (-0.35, 0.72, 8.25), "#6b7280", rough=0.9, bevel=0.0)
    k.box((0.22, 0.05, 0.22), (0.35, 0.72, 8.25), "#6b7280", rough=0.9, bevel=0.0)
    k.box((1.8, 1.6, 0.25), (0, 0, 8.9), st2, rough=0.9, bevel=0.05)                   # hat brim
    k.box((1.2, 1.1, 0.9), (0, 0, 9.4), st2, rough=0.9, bevel=0.08)
    if stache:                                                                          # fresh black paint
        k.box((1.3, 0.12, 0.28), (0, 0.74, 7.88), "#111827", rough=0.25, bevel=0.06)
        for sx in (-1, 1):
            k.box((0.45, 0.12, 0.24), (sx * 0.78, 0.74, 8.0), "#111827", rot=(0, sx * -35, 0), rough=0.25, bevel=0.06)


def statue_mustache(k):
    statue(k, stache=True)


def paintbrush(k):
    """A big paintbrush dipped in black paint."""
    k.cyl(0.12, 1.6, (0, 0, 0.8), "#b45309", sides=10, bevel=0.03)
    k.box((0.42, 0.22, 0.25), (0, 0, 1.7), "#9ca3af", rough=0.3, bevel=0.03)
    k.box((0.4, 0.2, 0.55), (0, 0, 2.05), "#111827", rough=0.4, bevel=0.06)


def donut(k):
    """A jelly donut: sugared bun with red jelly peeking out."""
    k.sphere(0.48, (0, 0, 0.36), "#d97706", scale=(1, 1, 0.75), rough=0.8)
    k.sphere(0.5, (0, 0, 0.38), "#fef3c7", scale=(0.92, 0.92, 0.6), rough=0.95)
    k.sphere(0.16, (0, 0.42, 0.36), "#dc2626", rough=0.2)


def donut_box(k):
    """An open pink box of jelly donuts, held flat like a tray."""
    k.box((2.2, 1.6, 0.35), (0, 0, 0.17), "#f9a8d4", rough=0.7, bevel=0.05)
    k.box((2.2, 0.06, 1.4), (0, -0.82, 1.0), "#f9a8d4", rot=(-20, 0, 0), rough=0.7, bevel=0.03)
    for (x, y) in ((-0.65, -0.35), (0.0, -0.35), (0.65, -0.35), (-0.65, 0.4), (0.0, 0.4), (0.65, 0.4)):
        k.sphere(0.32, (x, y, 0.42), "#d97706", scale=(1, 1, 0.7), rough=0.8)
        k.sphere(0.1, (x, y + 0.28, 0.45), "#dc2626", rough=0.2)


def vault_door(k):
    """A giant round steel vault door leaf, hinged at its x = 0 edge (spans x 0..7.2, faces +y). Swing it with a path
    yaw (0 = shut; -100 = open toward +y)."""
    k.cyl(3.5, 1.0, (3.6, 0, 3.7), "#9ca3af", rot=(90, 0, 0), sides=40, rough=0.25, bevel=0.12)
    k.cyl(2.7, 1.1, (3.6, 0, 3.7), "#6b7280", rot=(90, 0, 0), sides=36, rough=0.3, bevel=0.06)
    k.torus(2.1, 0.18, (3.6, 0.6, 3.7), "#d1d5db", rot=(90, 0, 0), rough=0.2)
    k.cyl(0.45, 0.5, (3.6, 0.75, 3.7), "#e5e7eb", rot=(90, 0, 0), sides=20, rough=0.2, bevel=0.05)
    for a in range(0, 360, 60):                                                       # wheel spokes
        k.box((0.18, 0.18, 1.6), (3.6 + math.cos(math.radians(a)) * 0.8, 0.85, 3.7 + math.sin(math.radians(a)) * 0.8),
              "#e5e7eb", rot=(0, -a + 90, 0), rough=0.2, bevel=0.04)
    for a in range(0, 360, 30):                                                       # bolts round the rim
        k.cyl(0.16, 0.2, (3.6 + math.cos(math.radians(a)) * 3.1, 0.55, 3.7 + math.sin(math.radians(a)) * 3.1),
              _YPV_GOLD2, rot=(90, 0, 0), sides=10, rough=0.3, bevel=0.03)
    k.box((7.2, 0.4, 7.4), (3.6, -0.55, 3.7), "#4b5563", rough=0.35, bevel=0.1)       # square backing plate
    for z in (1.8, 5.6):                                                              # hinges
        k.box((0.9, 1.2, 0.8), (0.2, 0, z), "#4b5563", rough=0.4, bevel=0.08)


def vault_lever(k):
    """A big wall lever: steel plate (centred on the origin, so the pivot) with a red-knobbed handle sticking up.
    Hang it on a wall with pos z ~ 3; pull it by pitching the prop (path pitch)."""
    k.box((1.0, 0.3, 1.6), (0, -0.15, 0.0), "#4b5563", rough=0.4, bevel=0.06)
    k.cyl(0.1, 1.9, (0, 0.1, 0.95), "#d1d5db", sides=10, rough=0.2, bevel=0.03)
    k.sphere(0.32, (0, 0.1, 1.95), "#dc2626", rough=0.3)


def bread(k):
    """A crusty loaf (hand)."""
    k.box((1.4, 0.75, 0.55), (0, 0, 0.28), "#d38f45", rough=0.75, bevel=0.22)
    for dx in (-0.4, 0.0, 0.4):
        k.box((0.12, 0.8, 0.08), (dx, 0, 0.56), "#f3c27e", rot=(0, 0, 25), rough=0.8, bevel=0.03)


def glass_door(k):
    """A sliding glass door leaf: pale lit glass in a dark frame with a glowing handle strip (front +y)."""
    k.box((3.4, 0.12, 7.6), (0, 0, 3.8), "#bfe9ff", emit=0.9, rough=0.1, bevel=0.02)
    k.box((3.4, 0.3, 0.25), (0, 0, 7.75), "#0c1424", bevel=0.04)
    k.box((3.4, 0.3, 0.2), (0, 0, 0.1), "#0c1424", bevel=0.04)
    k.box((0.2, 0.3, 7.8), (-1.6, 0, 3.9), "#0c1424", bevel=0.04)
    k.box((0.2, 0.3, 7.8), (1.6, 0, 3.9), "#0c1424", bevel=0.04)
    k.box((0.1, 0.35, 2.2), (1.25, 0.05, 3.8), "#22e5ff", emit=4.0, bevel=0.02)


def hover_car(k):
    """A flying city car (move it on a path, z up in the air): sleek dark body, glass bubble, pink underglow,
    headlights at +y."""
    k.box((2.6, 5.6, 1.2), (0, 0, 1.0), "#232845", rough=0.3, bevel=0.4)
    k.box((2.2, 2.6, 0.9), (0, -0.3, 1.9), "#7fd8ff", emit=0.8, rough=0.1, bevel=0.35)
    k.box((2.4, 5.0, 0.15), (0, 0, 0.35), "#ff3ea5", emit=6.0, bevel=0.05)
    k.box((2.0, 0.15, 0.3), (0, 2.82, 1.1), "#fff4d6", emit=6.0, bevel=0.05)
    k.box((2.0, 0.15, 0.3), (0, -2.82, 1.1), "#ff2d55", emit=6.0, bevel=0.05)


def cell_bars(k):
    """A wall of jail-cell bars (9 wide, 9 tall, front +y)."""
    for i in range(9):
        k.cyl(0.13, 8.8, (-4.0 + i, 0, 4.5), "#3b4152", sides=8, rough=0.35)
    for z in (0.3, 4.6, 8.8):
        k.box((9.0, 0.36, 0.36), (0, 0, z), "#2b303f", rough=0.4)


def cage_door(k):
    """A barred cage door, hinged at x = 0 (spans x 0..4, 7.6 tall). Swing it with a path yaw (0 shut, 100 open).
    A wide middle gap keeps a face behind it readable."""
    steel = "#8f8aa8"
    for z in (0.35, 2.5, 7.4):
        k.box((4.0, 0.3, 0.3), (2.0, 0, z), steel, rough=0.3)
    for x in (0.1, 1.2, 2.8, 3.9):
        k.box((0.22, 0.22, 7.2), (x, 0, 3.9), steel, rough=0.3)
    k.box((0.7, 0.5, 0.9), (3.45, 0.1, 2.5), "#ffc21f", rough=0.25, emit=0.6)          # the lock plate
    k.box((0.14, 0.1, 0.36), (3.45, 0.38, 2.45), "#111111", bevel=0.02)


def watering_can(k):
    """A blue watering can, spout to +y (hand)."""
    k.cyl(0.42, 0.8, (0, 0, 0.4), "#4aa3df", rough=0.35)
    k.cyl(0.09, 1.1, (0, 0.8, 0.6), "#4aa3df", rot=(-50, 0, 0))
    k.torus(0.35, 0.06, (0, -0.4, 0.6), "#2f7fb8", rot=(0, 90, 0))


def _ypv_chandelier(k, on=True):
    """A huge crystal chandelier hanging DOWN from its origin (the ceiling hook) ~7.4 studs: gold rings of candles
    with hanging crystals and a glowing drop. Place it with pos z = the ceiling height."""
    gold = "#f0b93a"
    c = "#ffe9b0" if on else "#8c86a0"
    e = 2.4 if on else 0.0
    xtal = "#e8f4ff" if on else "#9aa2b8"
    k.cyl(.12, 3.0, (0, 0, -1.5), gold, rough=.3)
    k.sphere(.6, (0, 0, -3.0), gold, rough=.25)
    for R, z, n in ((3.4, -5.0, 12), (2.1, -3.9, 8)):
        k.torus(R, .16, (0, 0, z), gold, rough=.25, seg=24, ring=6, emit=.15)
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = R * math.cos(a), R * math.sin(a)
            k.cyl(.14, .7, (x, y, z + .5), "#fffaf0", sides=8)
            k.cyl(.17, .55, (x, y, z + 1.1), c, r2=.02, sides=6, emit=e)
            k.cyl(.02, 1.0, (x, y, z - .7), xtal, r2=.2, sides=5, emit=.8 if on else .05, rough=.1)
        for i in range(4):
            a = math.pi / 2 * i + .4
            k.box((R, .12, .12), (R / 2 * math.cos(a), R / 2 * math.sin(a), z + .2), gold, rot=(0, -14, math.degrees(a)))
    for i in range(7):
        k.cyl(.02, 1.1, (.55 * math.cos(i * .9), .55 * math.sin(i * .9), -5.4 - (i % 3) * .35), xtal, r2=.24, sides=5,
              emit=.9 if on else .05, rough=.1)
    k.sphere(.45, (0, 0, -6.9), "#dff2ff" if on else "#9aa2b8", emit=1.2 if on else .05, rough=.1)


def chandelier(k):
    _ypv_chandelier(k, True)


def chandelier_off(k):                               # lights out: the same chandelier, candles dark
    _ypv_chandelier(k, False)


def cell_door(k):
    """A sliding barred cell door (wwrzky568t-boop's fork), 3.8 wide x 7.6 tall, centred on x 0: slide it along x
    with a path (the prison set's cells). See-through: shots look through it."""
    iron = "#3f4652"
    for x in range(-4, 5):
        k.cyl(0.11, 7.4, (x * 0.44, 0, 3.8), iron, sides=8, rough=0.35, bevel=0.0)
    for z in (0.15, 3.6, 7.5):
        k.box((3.8, 0.28, 0.28), (0, 0, z), iron, rough=0.35, bevel=0.04)
    k.box((0.3, 0.4, 0.7), (1.45, 0.2, 3.6), "#1f2937", bevel=0.05)                       # lock box


def giant_key(k):
    """A great winding key on its brass drum (ypv6wbr4mt-a11y's fork; the clock_room set). The root is the centre
    of turning, so a path pitch spins it."""
    k.cyl(1.5, 0.8, (0, -0.9, 0), "#9a6420", rot=(90, 0, 0), sides=28)
    k.cyl(0.32, 2.2, (0, 0.2, 0), "#ffcf4d", rot=(90, 0, 0), rough=0.3)
    for q in (-1, 1):
        k.torus(0.95, 0.24, (q * 1.15, 1.3, 0), "#ffcf4d", rot=(90, 0, 0), rough=0.3)
    k.box((0.9, 0.45, 0.5), (0, 1.3, 0), "#ffcf4d", rough=0.3)


def key_stand(k):
    """The wooden stand with a toothed brass wheel that the giant_key sits in (ypv6wbr4mt-a11y's fork)."""
    k.box((3.4, 1.8, 0.5), (0, -1.0, 0.25), "#5c3a1c")
    for q in (-1, 1):
        k.box((0.5, 0.9, 3.4), (q * 1.35, -1.6, 1.8), "#7a4d2c")
    k.cyl(1.9, 0.5, (0, -1.9, 3.3), "#d9a033", rot=(90, 0, 0), sides=28, rough=0.35)
    for i in range(12):
        a = 2 * math.pi * i / 12
        k.box((0.5, 0.5, 0.5), (math.cos(a) * 2.0, -1.9, 3.3 + math.sin(a) * 2.0), "#d9a033",
              rot=(0, -math.degrees(a), 0), rough=0.35)


def candy_cane(k):
    """A red-and-white striped candy cane, held upright, the hook at the top (wwrzky568t-boop's fork)."""
    for i in range(6):
        k.cyl(0.13, 0.3, (0, 0, 0.15 + i * 0.3), "#e0242c" if i % 2 else "#ffffff", sides=12, bevel=0.0)
    k.torus(0.3, 0.13, (0.3, 0, 1.85), "#e0242c", rot=(90, 0, 0), seg=16, ring=8)
    k.box((0.3, 0.3, 0.3), (0.62, 0, 1.75), "#ffffff", bevel=0.1)


def sack(k):
    """A big green sack stuffed with presents poking out of the top (wwrzky568t-boop's fork)."""
    k.sphere(1.3, (0, 0, 1.25), "#3f7d2a", scale=(1.0, 0.85, 1.0), rough=0.9)
    k.cyl(0.45, 0.5, (0, 0, 2.5), "#3f7d2a", r2=0.3, sides=14, rough=0.9, bevel=0.05)
    k.torus(0.32, 0.08, (0, 0, 2.35), "#a16207", seg=16, ring=6)                        # rope
    for i, (x, c) in enumerate(((-0.35, "#ef4444"), (0.0, "#3b82f6"), (0.38, "#facc15"))):
        k.box((0.5, 0.5, 0.5), (x, 0.05, 2.85 + 0.12 * (i % 2)), c, rot=(0, 0, 15 * (i - 1)), bevel=0.06)


def lights_string(k):
    """A garland of glowing coloured bulbs, about 12 studs wide, sagging between its ends (ypv6wbr4mt-a11y's fork)."""
    for i in range(17):
        x = -6 + i * 0.75
        z = 0.9 - 0.9 * math.sin(math.pi * (i % 8) / 8)
        k.box((0.8, 0.06, 0.06), (x, 0, z + 0.25), "#1f4d33", bevel=0)
        k.sphere(0.24, (x, 0, z), ("#ff4d4d", "#ffd84d", "#4dff88", "#58b8ff")[i % 4], emit=3.0)


def _gingerbread(k, dough, burnt):
    icing = "#f8fafc"
    k.cyl(0.32, 0.14, (0, 0, 1.0), dough, rot=(90, 0, 0), sides=18)                     # head
    k.box((0.6, 0.14, 0.62), (0, 0, 0.5), dough, bevel=0.12)                            # body
    for sx in (-1, 1):
        k.box((0.4, 0.14, 0.2), (sx * 0.45, 0, 0.66), dough, rot=(0, sx * -20, 0), bevel=0.08)   # arms
        k.box((0.22, 0.14, 0.45), (sx * 0.17, 0, 0.12), dough, rot=(0, sx * -12, 0), bevel=0.08)  # legs
        k.sphere(0.05, (sx * 0.11, 0.08, 1.05), icing)                                   # eyes
    k.box((0.3, 0.03, 0.05), (0, 0.08, 0.9), icing, bevel=0.0)                          # smile
    for z in (0.65, 0.45):
        k.sphere(0.05, (0, 0.08, z), "#ef4444")                                          # buttons
    if burnt:
        k.box((0.25, 0.16, 0.2), (0.22, 0.0, 1.12), "#1c0f08", bevel=0.05)              # extra-burnt corner


def gingerbread(k):
    """A gingerbread man, held up (negro0935's fork). gingerbread_burnt = the burnt one."""
    _gingerbread(k, "#b8692e", False)


def gingerbread_burnt(k):
    _gingerbread(k, "#5a2e12", True)


def _globe(k, R, flakes=18, seed=5, base="#7c2d12", trim="#facc15"):
    """A snow globe of glass radius R on its base (bottom at z 0): a tiny tree and snowman inside, `flakes` of snow
    in the water (negro0935's fork)."""
    r = random.Random(seed)
    bh = 0.62 * R
    k.cyl(0.92 * R, bh, (0, 0, bh / 2), base, r2=0.78 * R, rough=0.5, bevel=0.04 * R)
    k.torus(0.86 * R, 0.07 * R, (0, 0, 0.22 * R), trim, rough=0.3)
    cz = bh + 0.72 * R
    k.cyl(0.74 * R, 0.08 * R, (0, 0, bh + 0.04 * R), "#ffffff", rough=0.9, bevel=0.0)       # snow floor
    for _ in range(4):
        k.sphere(0.22 * R, (r.uniform(-0.45, 0.45) * R, r.uniform(-0.45, 0.45) * R, bh + 0.08 * R), "#f8fafc",
                 scale=(1, 1, 0.35), rough=0.9)
    fz = bh + 0.08 * R
    k.cyl(0.07 * R, 0.25 * R, (0, -0.15 * R, fz + 0.12 * R), "#78350f", sides=8)            # the tiny tree
    for rr, zz in ((0.36, 0.38), (0.27, 0.66), (0.17, 0.9)):
        k.cyl(rr * R, 0.4 * R, (0, -0.15 * R, fz + zz * R), "#15803d", r2=0.02 * R, sides=12, bevel=0.0)
    k.sphere(0.06 * R, (0, -0.15 * R, fz + 1.12 * R), "#facc15", emit=1.5)
    k.sphere(0.2 * R, (0.42 * R, 0.2 * R, fz + 0.18 * R), "#ffffff", rough=0.9)              # tiny snowman
    k.sphere(0.14 * R, (0.42 * R, 0.2 * R, fz + 0.48 * R), "#ffffff", rough=0.9)
    k.box((0.04 * R, 0.12 * R, 0.04 * R), (0.42 * R, 0.33 * R, fz + 0.5 * R), "#f97316", bevel=0.0)
    for _ in range(flakes):                                                                   # snow in the water
        a, e, d = r.uniform(0, 6.283), r.uniform(-0.2, 1.2), r.uniform(0.15, 0.9) * R
        z = cz + (e - 0.45) * 0.95 * R
        d = min(d, math.sqrt(max(0.0, R * R * 0.8 - (z - cz) ** 2)))
        if z < fz + 0.1 * R:
            continue
        k.sphere(0.035 * R, (d * math.cos(a), d * math.sin(a), z), "#ffffff", emit=0.6)
    g = k.sphere(R, (0, 0, cz), "#e8f7ff", rough=0.03)
    g.data.materials[0] = _glass()
    return g


def snow_globe(k):
    """A snow globe held in a hand (~1.1 wide), the snow settled. snow_globe_shaken: a blizzard inside."""
    _globe(k, 0.55, flakes=10)


def snow_globe_shaken(k):
    _globe(k, 0.55, flakes=70, seed=8)


EYE_GLOW = {"red": "#ff3a24", "blue": "#2f9bff", "green": "#3dff7a", "purple": "#a855ff", "yellow": "#ffe23d",
            "white": "#f4f8ff", "orange": "#ff8a1a"}


def glow_eyes(k, opts, hm=None):
    """Glowing eyes over someone's face (the idea from ypv6wbr4mt-a11y's fork): worn with the verb "wear", like a
    hat, but sitting on the face. "glow_eyes:red" (red, blue, green, purple, yellow, white, orange or #hex; red by
    default), ":one" = only the right eye. Built for a 1 x 1 face; _worn_item scales it to the head."""
    c = next((o for o in opts if o.startswith("#")), None) or EYE_GLOW.get(next((o for o in opts if o in EYE_GLOW), "red"))
    for sx in ((1,) if "one" in opts else (-1, 1)):
        k.box((0.21, 0.1, 0.22), (sx * 0.17, 0.03, 0.05), c, emit=6.0, rough=0.3, bevel=0.04)
        k.box((0.08, 0.06, 0.09), (sx * 0.17, 0.08, 0.07), "#ffffff", emit=8.0, rough=0.3, bevel=0.02)   # hot centre


def police_car(k):
    """A boxy town police car, 6 wide x 13 long, nose to +y, red and blue light bar (glowing) on the roof
    (Mauuuu111's fork)."""
    W, D = "#f1f3f5", "#20242c"
    k.box((5.8, 13.0, 1.9), (0, 0, 1.75), D, rough=0.35, bevel=0.25)
    k.box((5.86, 5.2, 1.7), (0, -0.4, 1.8), W, rough=0.35, bevel=0.15)            # white doors
    k.box((5.0, 6.2, 1.7), (0, -0.7, 3.5), W, rough=0.35, bevel=0.35)             # cabin
    k.box((4.4, 0.16, 1.25), (0, 2.42, 3.5), "#1b2a3a", rough=0.1, bevel=0.05)    # windshield
    k.box((4.4, 0.16, 1.25), (0, -3.82, 3.5), "#1b2a3a", rough=0.1, bevel=0.05)
    for s in (1, -1):
        k.box((0.12, 2.5, 1.15), (s * 2.5, 0.8, 3.5), "#1b2a3a", rough=0.1, bevel=0.04)
        k.box((0.12, 2.3, 1.15), (s * 2.5, -2.0, 3.5), "#1b2a3a", rough=0.1, bevel=0.04)
        k.sphere(0.55, (s * 2.98, 0.8, 1.9), "#c9a227", scale=(0.1, 1, 1), rough=0.4)   # badge
        for y in (4.1, -4.1):
            k.cyl(1.15, 0.9, (s * 2.65, y, 1.15), "#15171b", rot=(0, 90, 0), rough=0.8)
            k.cyl(0.55, 0.96, (s * 2.65, y, 1.15), "#aeb4bd", rot=(0, 90, 0), rough=0.3)
        k.box((1.1, 0.2, 0.55), (s * 2.0, 6.5, 2.0), "#fff3c4", rough=0.2, emit=2.5, bevel=0.05)
        k.box((1.0, 0.2, 0.45), (s * 2.0, -6.5, 2.0), "#c81e1e", rough=0.3, emit=0.8, bevel=0.05)
    k.box((2.4, 0.18, 0.6), (0, 6.5, 1.9), "#3a3f48", rough=0.4, bevel=0.03)
    k.box((5.4, 0.4, 0.5), (0, 6.6, 1.0), "#3a3f48", rough=0.5, bevel=0.08)
    k.box((3.8, 0.8, 0.16), (0, -0.4, 4.4), "#30343c", rough=0.4, bevel=0.03)
    k.box((1.75, 0.75, 0.5), (0.95, -0.4, 4.7), "#ff2a2a", rough=0.2, emit=5.0, bevel=0.08)
    k.box((1.75, 0.75, 0.5), (-0.95, -0.4, 4.7), "#2a5cff", rough=0.2, emit=5.0, bevel=0.08)


def police_radio(k):
    """A chunky handheld police radio standing up: speaker grille, small red light, antenna, knobs (Mauuuu111)."""
    k.box((1.5, 0.8, 2.6), (0, 0, 1.3), "#23272f", rough=0.55, bevel=0.12)
    k.box((1.2, 0.1, 1.1), (0, 0.4, 0.85), "#3b414c", rough=0.6, bevel=0.03)
    for i in range(5):
        k.box((1.0, 0.08, 0.09), (0, 0.47, 0.5 + i * 0.18), "#0f1115", rough=0.8, bevel=0.0)
    k.box((1.1, 0.08, 0.6), (0, 0.42, 1.95), "#7fe3b0", rough=0.3, emit=1.4, bevel=0.03)
    k.sphere(0.13, (0.45, 0.44, 2.42), "#ff2a2a", emit=6.0)
    k.cyl(0.13, 2.0, (-0.5, 0, 3.5), "#15171b", rough=0.7)
    k.cyl(0.2, 0.35, (0.2, 0, 2.75), "#15171b", rough=0.6)
    k.cyl(0.2, 0.3, (0.55, 0, 2.7), "#15171b", rough=0.6)


def window_broken(k):
    """A school window in its own wall panel, one pane smashed (dark hole, crack lines), glass shards on the floor
    and the ball that did it (philmmmm-maker's fork)."""
    k.box((7.0, 0.5, 8.5), (0, 0, 4.25), "#e7dcc8", rough=0.85, bevel=0.05)                     # wall panel
    k.box((5.0, 0.62, 4.2), (0, 0, 5.0), "#f8fafc", rough=0.5, bevel=0.05)                      # frame
    for (x, z) in ((-1.15, 6.0), (1.15, 6.0), (1.15, 4.0)):
        k.box((2.1, 0.66, 1.85), (x, 0, z), "#9bd4f5", emit=0.6, rough=0.1, bevel=0.0)           # glass
    k.box((2.1, 0.66, 1.85), (-1.15, 0, 4.0), "#111827", rough=0.9, bevel=0.0)                  # smashed pane: hole
    for (x, z, r, l) in ((-1.15, 4.0, 30, 1.5), (-1.15, 4.0, -40, 1.4), (-1.15, 4.0, 95, 1.2),
                         (-0.4, 5.1, 60, 1.0), (-1.9, 5.0, -70, 0.9)):
        k.box((l, 0.7, 0.07), (x, 0, z), "#e5f6ff", rot=(0, r, 0), bevel=0.0)                   # jagged glass edges
    k.box((5.4, 0.9, 0.25), (0, 0.5, 2.85), "#f8fafc", rough=0.5, bevel=0.04)                   # sill
    rr = random.Random(7)
    for i in range(14):                                                                         # shards on the floor
        k.box((rr.uniform(0.25, 0.7), rr.uniform(0.2, 0.5), 0.06), (rr.uniform(-2.8, 1.5), rr.uniform(0.8, 3.0), 0.04),
              "#cdeeff", emit=0.4, rot=(0, 0, rr.uniform(0, 180)), bevel=0.0)
    k.cyl(0.5, 1.0, (1.6, 2.2, 0.5), "#f97316", rot=(90, 0, 0), sides=16, bevel=0.04)            # the ball that did it


def rain_cloud(k):
    """A small grey storm cloud (base at z 0) with rain streaks hanging below it, to float over someone sad
    (philmmmm-maker's fork). Place it over a head: the rain reaches ~4.6 below its base."""
    for (x, y, z, r) in ((0, 0, 0.9, 1.15), (-1.1, 0.1, 0.7, 0.85), (1.1, -0.1, 0.7, 0.9), (-0.5, -0.3, 1.5, 0.8),
                         (0.6, 0.2, 1.45, 0.75), (0, 0.5, 0.6, 0.8)):
        k.sphere(r, (x, y, z), "#6b7280", scale=(1, 0.8, 0.75), rough=0.9)
    rr = random.Random(3)
    for i in range(16):
        x, y = rr.uniform(-1.5, 1.5), rr.uniform(-0.9, 0.9)
        k.box((0.07, 0.07, rr.uniform(0.6, 1.1)), (x, y, -rr.uniform(0.6, 4.6)), "#93c5fd", emit=0.3, bevel=0.0)


def umbrella(k):
    """A red umbrella, open, held upright in the right hand: the handle's hook at z 0 (philmmmm-maker's fork)."""
    k.torus(0.18, 0.05, (0.18, 0, 0.1), "#111827", rot=(90, 0, 0))                       # hook handle
    k.cyl(0.06, 3.3, (0, 0, 1.75), "#1f2937", sides=10, bevel=0.0)                       # pole
    k.cyl(1.9, 0.75, (0, 0, 3.4), "#dc2626", r2=0.12, sides=8, rough=0.6, bevel=0.02)    # canopy
    k.cyl(0.05, 0.3, (0, 0, 3.9), "#111827", sides=8, bevel=0.0)                         # tip


def red_door(k):
    """A deep-red horror door with a dark frame, inset panels and a brass handle, 4.4 x 6.2 (arnavbisht1115-cmyk)."""
    k.box((4.35, 0.42, 6.15), (0.0, 0.0, 3.075), "#171923", rough=0.65, bevel=0.08)
    k.box((3.95, 0.30, 5.75), (0.0, 0.04, 3.0), "#991b1b", rough=0.55, bevel=0.07)
    k.box((3.45, 0.08, 5.25), (0.0, 0.22, 3.0), "#b91c1c", rough=0.48, bevel=0.04)
    for x in (-1.55, 1.55):
        for z in (1.0, 3.0, 5.0):
            k.box((0.12, 0.10, 0.55), (x, 0.29, z), "#374151", rough=0.5, bevel=0.02)
    k.box((0.55, 0.12, 0.12), (1.15, 0.34, 2.7), "#facc15", rough=0.25, emit=0.25, bevel=0.03)
    k.sphere(0.14, (1.35, 0.40, 2.7), "#facc15", rough=0.25, emit=0.2)


def server_screen(k):
    """A chunky server monitor on a short stand with a glowing cyan display and a dark frame (arnavbisht1115-cmyk)."""
    k.box((4.0, 0.34, 3.3), (0.0, 0.0, 2.2), "#111827", rough=0.45, bevel=0.12)
    k.box((3.55, 0.08, 2.82), (0.0, 0.20, 2.25), "#0b2942", rough=0.25, emit=0.12, bevel=0.04)
    k.box((0.08, 0.04, 2.4), (-1.35, 0.27, 2.25), "#38bdf8", rough=0.2, emit=0.8, bevel=0.01)
    k.box((2.2, 0.04, 0.08), (0.0, 0.27, 1.55), "#38bdf8", rough=0.2, emit=0.8, bevel=0.01)
    k.box((0.45, 0.25, 0.7), (0.0, 0.0, 0.35), "#374151", rough=0.6, bevel=0.04)


IRON, BRASS = "#1d1d23", "#c8962e"


def _diamond(k, w, loc, color, thick=0.16):
    k.box((thick, w, w), loc, color, rot=(45, 0, 0), rough=0.4, bevel=0.03)


def clock_hand_min(k):
    """A giant clock's minute hand (pearbearr's fork), 6.4 from the pivot (the root) to the tip, tail 1.6 behind:
    ornate iron with a brass cap. It lies in the y-z plane, pointing up: turn it with a path pitch."""
    k.box((0.16, 0.32, 5.8), (0, 0, 2.0), IRON, rough=0.4, bevel=0.03)
    _diamond(k, 1.0, (0, 0, 5.6), IRON)
    k.torus(0.34, 0.075, (0, 0, 3.0), IRON, rot=(0, 90, 0), seg=20, ring=8)
    k.cyl(0.5, 0.16, (0, 0, -1.25), IRON, rot=(0, 90, 0), sides=20)
    k.cyl(0.55, 0.36, (0, 0, 0), BRASS, rot=(0, 90, 0), sides=24, rough=0.3)


def clock_hand_hr(k):
    """The hour hand to go with it, 4.4 from the pivot to the tip, a broad spade tip (pearbearr's fork)."""
    k.box((0.16, 0.5, 3.6), (0, 0, 1.2), IRON, rough=0.4, bevel=0.03)
    _diamond(k, 1.35, (0, 0, 3.45), IRON)
    k.box((0.16, 0.22, 0.6), (0, 0, 4.4), IRON, rough=0.4, bevel=0.02)
    k.cyl(0.55, 0.16, (0, 0, -0.85), IRON, rot=(0, 90, 0), sides=20)
    k.cyl(0.42, 0.3, (0, 0, 0), BRASS, rot=(0, 90, 0), sides=24, rough=0.3)


def _switch(k, on):
    """A wall light switch, bigger than life, facing +y: put it against a back wall; z = its centre (negro0935)."""
    k.box((1.1, 0.12, 1.6), (0, 0, 0), "#f8fafc", bevel=0.06)
    k.box((0.36, 0.1, 0.66), (0, 0.06, 0), "#cbd5e1", bevel=0.02)
    k.box((0.24, 0.42, 0.3), (0, 0.2, 0.16 if on else -0.16), "#facc15" if on else "#94a3b8",
          rot=(28 if on else -28, 0, 0), bevel=0.03)
    for z in (-0.6, 0.6):
        k.cyl(0.06, 0.04, (0, 0.07, z), "#94a3b8", rot=(90, 0, 0), sides=10, bevel=0.0)


def light_switch(k):
    """A light switch, ON (toggle up). light_switch_off: the same, OFF: swap them with show / hide."""
    _switch(k, True)


def light_switch_off(k):
    _switch(k, False)


def stone(k):
    """A small rough stone to pick up and throw (arnavbisht1115-cmyk)."""
    k.sphere(0.48, (0.0, 0.0, 0.43), "#64748b", rough=0.95)
    k.box((0.62, 0.58, 0.22), (0.0, 0.0, 0.16), "#475569", rough=0.95, bevel=0.12)


def full_moon(k):
    """The full moon (kietsmall161203-arch's fork, 2026-12-25): a glowing pale disc with soft grey seas. Base at z 0,
    2 studs across: scale it up and hang it in the sky (the apartment_bedroom and lantern_plaza sets do)."""
    k.sphere(1.0, (0, 0, 1.0), "#fff1c2", emit=1.05, rough=0.9)
    for (x, z, r) in ((-0.3, 1.35, 0.28), (0.25, 1.2, 0.2), (0.05, 0.7, 0.32), (0.45, 0.75, 0.14), (-0.45, 0.85, 0.16)):
        k.sphere(r, (x, 0.86, z), "#d9c48e", scale=(1, 0.25, 1), emit=0.75, rough=0.9)


BUILDERS.update({n_: globals()[n_] for n_ in (
    "coin coin_pile coin_cart ledger ledger_open trash_can statue statue_mustache paintbrush donut donut_box "
    "vault_door vault_lever bread glass_door hover_car cell_bars cage_door watering_can chandelier chandelier_off full_moon glow_eyes cell_door giant_key key_stand candy_cane sack lights_string "
    "gingerbread gingerbread_burnt snow_globe snow_globe_shaken police_car police_radio window_broken rain_cloud "
    "umbrella red_door server_screen clock_hand_min clock_hand_hr light_switch light_switch_off stone").split()})
