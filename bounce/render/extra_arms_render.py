"""Draws the second pair of arms and the thing on the back (core/extra_arms.py; Mauuuu111's fork). Used by
blender_render.py."""
import math
import bpy
import bmesh

GREY = "#a9ada6"


def _box(name, size, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.12, col=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.48), segments=4, profile=0.6, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def _ball(name, size, mat, parent, loc, col):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.5)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.parent, ob.location = parent, loc
    return ob


def _empty(name, parent, loc, col):
    e = bpy.data.objects.new(name, None)
    col.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


class Kit:
    """All the extra objects of one character."""

    def __init__(self, name, rig, bsets, need_rider, any_wrap=False, items=None, hand_item=None):
        scene = bpy.context.scene
        self.col = bpy.data.collections.new(name + "_extra_arms")       # own collection: its visibility is set here
        scene.collection.children.link(self.col)
        torso = rig["parts"]["Torso"]
        skin = bsets.mat(name + "_grey", GREY, 0.62)
        dark = bsets.mat(name + "_grey_dark", "#7d817c", 0.7)
        self.joint, self.real, self.pale, self.rider, self.items = {}, [], [], [], []
        self.wrap = []
        for side, sx in (("Left Arm", -1), ("Right Arm", 1)):
            src = rig["parts"][side]
            j = _empty(name + "_low_" + side, torso, (sx * 0.93, -0.06, -0.12), self.col)
            j.rotation_mode = "XZY"
            self.joint[side] = j
            o = bpy.data.objects.new(name + "_low_mesh_" + side, src.data)
            self.col.objects.link(o)
            o.parent = j
            o.location = src.location
            o.scale = (0.86, 0.86, 0.9)
            self.real.append(o)
            c = src.location
            g = _box(name + "_pale_" + side, (0.74, 0.74, 1.75), skin, j, (c[0], c[1], c[2] + 0.02), bevel=0.16, col=self.col)
            self.pale.append(g)
            for k in range(3):                                  # three blunt fingers
                self.pale.append(_box(name + "_finger", (0.2, 0.3, 0.72), skin, j,
                                      (c[0] + (k - 1) * 0.25, c[1] + 0.05, c[2] - 1.12), bevel=0.09, col=self.col))
            it = (items or {}).get(side)
            if it and hand_item:
                self.items += hand_item(it, o)
        if any_wrap:                                            # elbow pose: along the side, then across the belly
            for sx, z in ((-1, 0.12), (1, -0.42)):
                g = _empty(name + "_wrap", torso, (0, 0, z), self.col)
                obs = [_box(name + "_wa", (0.56, 1.75, 0.6), skin, g, (sx * 1.27, 0.0, 0), bevel=0.2, col=self.col)]
                f = _empty(name + "_wrapf", g, (sx * 1.25, 0.84, 0), self.col)
                obs.append(_box(name + "_wf", (1.45, 0.52, 0.56), skin, f, (-sx * 0.6, 0, 0), bevel=0.2, col=self.col))
                for k in range(3):
                    obs.append(_box(name + "_wn", (0.62, 0.26, 0.17), skin, f, (-sx * 1.5, 0.02, (k - 1) * 0.2), bevel=0.07, col=self.col))
                self.wrap.append((sx, f, obs))
        for key, side in (("UL", "Left Arm"), ("UR", "Right Arm")):      # items in the normal (upper) hands
            it = (items or {}).get(key)
            if it and hand_item:
                self.items += hand_item(it, rig["parts"][side])
        if need_rider:
            self._rider(name, torso, skin, dark, bsets)

    def _rider(self, name, torso, skin, dark, bsets):
        R = self.rider
        root = _empty(name + "_rider", torso, (0, -0.86, 0.0), self.col)
        black = bsets.mat(name + "_r_black", "#07080a", 0.35)
        white = bsets.emit_mat(name + "_r_eye", "#fdfbe8", 1.5)
        tooth = bsets.mat(name + "_r_tooth", "#f1ecd2", 0.45, emit=0.25)
        R.append(_box(name + "_rb", (1.6, 0.8, 1.8), skin, root, (0, 0, -0.05), bevel=0.38, col=self.col))
        for k in range(5):                                      # bony ridge
            R.append(_ball(name + "_rs", (0.34, 0.3, 0.3), dark, root, (0, -0.36, 0.62 - 0.32 * k), self.col))
            for sx in (-1, 1):                                  # ribs
                if 0 < k < 4:
                    R.append(_box(name + "_ri", (0.55, 0.12, 0.09), dark, root, (sx * 0.4, -0.37, 0.56 - 0.32 * k), (0, sx * 0.35, 0), bevel=0.04, col=self.col))
        for sx in (-1, 1):                                      # shoulders run into the lower arms, legs clamp the waist
            R.append(_box(name + "_rsh", (0.62, 0.9, 0.62), skin, root, (sx * 0.98, 0.42, 0.02), bevel=0.24, col=self.col))
            R.append(_box(name + "_rl", (0.42, 1.25, 0.46), skin, root, (sx * 0.86, 0.45, -0.95), (0.25, 0, 0), bevel=0.18, col=self.col))
        h = self.rhead = _empty(name + "_rhead", root, (0, -0.2, 0.95), self.col)
        R.append(_ball(name + "_rh", (1.5, 1.2, 1.5), skin, h, (0, -0.05, 0.42), self.col))
        f = -0.6                                                # the face looks backwards (away from the wearer)
        for sx in (-1, 1):
            R.append(_ball(name + "_re", (0.46, 0.26, 0.54), black, h, (sx * 0.3, f + 0.1, 0.62), self.col))
            R.append(_ball(name + "_rp", (0.15, 0.1, 0.15), white, h, (sx * 0.29, f - 0.03, 0.6), self.col))
        for k in range(11):                                     # a grin that is much too wide
            u = (k - 5) / 5.0
            x, z, y = 0.56 * u, 0.06 + 0.24 * u * u, f + 0.06 + 0.2 * u * u
            R.append(_ball(name + "_rm", (0.2, 0.14, 0.3 - 0.12 * abs(u)), black, h, (x, y, z), self.col))
            if abs(u) < 0.95:
                for up in (-1, 1):
                    R.append(_box(name + "_rt", (0.09, 0.07, 0.105 - 0.04 * abs(u)), tooth, h, (x, y - 0.06, z + up * (0.06 - 0.02 * abs(u))), bevel=0.02, col=self.col))

    def pose(self, st, frame):
        r = math.radians
        ls, lr, rs, rr, l1, r1 = st["pose"]
        for side, e, k in (("Left Arm", (r(ls), r(lr), 0), l1), ("Right Arm", (r(rs), r(-rr), 0), r1)):
            j = self.joint[side]
            j.rotation_euler = e
            j.scale = (1, 1, k)
            j.keyframe_insert("rotation_euler", frame=frame)
            j.keyframe_insert("scale", frame=frame)
        if self.rider:
            turn, tilt, peek = st["head"]
            p = abs(peek)
            self.rhead.rotation_euler = (0, r(tilt), r(turn + 180 * p))
            self.rhead.location = (0.98 * peek, -0.2 + 0.1 * p, 0.95 + 0.3 * p)
            self.rhead.keyframe_insert("rotation_euler", frame=frame)
            self.rhead.keyframe_insert("location", frame=frame)
        for sx, f, _o in self.wrap:                             # slides in from outside
            f.location.x = sx * (1.25 + 1.3 * (1 - st["wrap"]))
            f.keyframe_insert("location", frame=frame)

    def show(self, st, vis):
        wr = st["wrap"] > 0.02
        on = vis and st["show"] and not wr
        for _sx, _f, obs in self.wrap:
            for o in obs:
                o.hide_render = not (vis and wr)
        for o in self.real:
            o.hide_render = not (on and not st["pale"])
        for o in self.pale:
            o.hide_render = not (on and st["pale"])
        for o in self.items:
            o.hide_render = not on
        for o in self.rider:
            o.hide_render = not (vis and st["rider"])
