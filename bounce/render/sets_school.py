"""Story sets for everyday kid life (Blender side): school hallway, cafeteria, bedroom, park, school front.

Built by sets.build(name, ...) for names in sets.SCHOOL_SETS. Metadata (lanes, spots, surfaces, ambience) lives
in core/setinfo.py. Conventions as in sets.py: studs, actors around the origin, the default camera on +y.

Indoor rooms: every wall (with everything mounted on it) and the ceiling are separate cutaway groups
(sets.cutaway): a group is hidden on frames where the camera is behind it, so any shot angle sees into the room.
Colour plan: saturated, harmonious, never empty. Cool big surfaces (blue/teal lockers,
mint walls), warm accents (wood doors, cork boards, orange/yellow posters), white trim, glossy floors.
"""
import math
import random

import bpy

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, _brick_mat, box, plane, point, lowpoly_pine, cutaway, hexcol
from sets import occluder, grass_mat, concrete_mat, asphalt_mat

M = {}   # model ids (assets/models, preview with bounce/tools/model_preview.py)
M.update(bus="9680600452", caf_table="14012601044", tray="14281230139", desk="13060448511",
         mailbox="16368315268", fence="115166383514065", hedge="14355085874", vending="10904552162",
         playground="118079122259276", park_bench="9717664338", picnic="393609716", bin="9523877223",
         lamp="15077974482", trophy="11518282299", trophy2="246291205", flowers="9053621191",
         bookshelf="15077805709", alarm="109259926195185", clock="116789605263815",
         houses=("8881398029", "9870718323", "8990504731"), bush="1353190583", bush2="5003870763")


# ------------------------------------------------------------------ helpers


def area_light(loc, size, energy, color="#fff6ea", shadow=True, rot=(0.0, 0.0, 0.0), square=False):
    L = bpy.data.lights.new("area", "AREA")
    L.energy = energy
    L.color = hexcol(color)[:3]
    if square:
        L.shape = "SQUARE"
        L.size = size[0]
    else:
        L.shape = "RECTANGLE"
        L.size, L.size_y = size
    L.use_shadow = shadow
    ob = bpy.data.objects.new("area", L)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def checker_mat(name, c1, c2, tile, rough=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.5
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.inputs["Color1"].default_value = hexcol(c1)
    ck.inputs["Color2"].default_value = hexcol(c2)
    ck.inputs["Scale"].default_value = 1.0 / tile / 2.0
    nt.links.new(tc.outputs["Object"], ck.inputs["Vector"])
    nt.links.new(ck.outputs["Color"], b.inputs["Base Color"])
    return m


def text(body, loc, size, color, rot=(math.radians(90), 0, math.radians(180)), extrude=0.06, emit=0.0, align="CENTER",
         font_bold=True):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    for path in (r"C:\Windows\Fonts\ARLRDBD.TTF", r"C:\Windows\Fonts\arialbd.ttf",
                 S.os.path.join(S.ROOT, "assets", "fonts", "Montserrat-800.ttf")):
        if not S.os.path.exists(path):                 # Windows fonts are missing on Mac/Linux: use the bundled one
            continue
        try:
            cu.font = bpy.data.fonts.load(path, check_existing=True)
            break
        except Exception:
            continue
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.data.materials.append(emit_mat("txt", color, emit) if emit else mat("txt", color, 0.5))
    return ob


def center_caps(ob):
    """Shift a text() object so its capital letters sit centred on its z (signs, labels). align_y alone centres the
    font's line box, which differs per font (Arial Rounded on Windows, Montserrat elsewhere); this measures a capital
    "H" in the same font and size instead, so descenders (g, y, commas) hang below like on a real sign."""
    ref = text("H", (0, 0, 0), ob.data.size, "#ffffff", rot=tuple(ob.rotation_euler), extrude=ob.data.extrude)
    ref.data.font = ob.data.font
    bpy.context.view_layer.update()
    ev = ref.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    zs = [(ev.matrix_world @ v.co).z for v in me.vertices]
    ev.to_mesh_clear()
    cu = ref.data
    bpy.data.objects.remove(ref)
    bpy.data.curves.remove(cu)
    if zs:
        ob.location.z -= (min(zs) + max(zs)) / 2
    return ob


def mirror(loc, w, h, yaw=0.0, dark=False):
    """Real mirror: metallic glass + a planar light probe (EEVEE renders true reflections on it).
    dark=True (plan / beat "mirror": "dark"; relaxdosevl1's fork): an EMPTY dark glass with a cold sheen and no
    probe, so nobody shows in it (horror: "he wasn't in the mirror")."""
    m = bpy.data.materials.new("mirror")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    if dark:
        b.inputs["Base Color"].default_value = hexcol("#0b1219")
        b.inputs["Metallic"].default_value = 0.0
        b.inputs["Roughness"].default_value = 0.2
        for k, v in (("Specular IOR Level", 0.85), ("Emission Color", hexcol("#1b3347")), ("Emission Strength", 0.35)):
            if k in b.inputs:                       # names differ across Blender versions
                b.inputs[k].default_value = v
        return box("mirror", loc, (w, 0.05, h), m, yaw=yaw, bevel=0)
    b.inputs["Base Color"].default_value = (0.92, 0.95, 0.98, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.0
    ob = box("mirror", loc, (w, 0.05, h), m, yaw=yaw, bevel=0)
    try:
        pr = bpy.data.lightprobes.new("mirror_probe", "PLANE")
        po = bpy.data.objects.new("mirror_probe", pr)
        bpy.context.scene.collection.objects.link(po)
        po.location = (loc[0], loc[1], loc[2])
        po.rotation_euler = (math.radians(-90), 0, math.radians(yaw))     # probe normal (+Z) -> into the room (+y)
        po.scale = (w / 2, h / 2, 1)
    except Exception as e:
        print("planar probe unavailable:", e)
    return ob


def P():
    return S._models()


def place(key, loc, yaw=0, scale=1.0, shadows=True, occ=False):
    """occ=True: free-standing prop, hidden whenever it would block the shot's subject (sets.occluder)."""
    mid = M[key] if key in M else key
    r = P().place(mid, loc, yaw=yaw, scale=scale, shadows=shadows)
    if occ:
        occluder([r])
    return r


def posters(B, rng, x0, x1, y, z0, z1, facing, cols, every=(6, 10)):
    """Bright posters / pennants between z0 and z1 along a wall at y (facing +1: front toward +y)."""
    x = x0 + rng.uniform(0, 3)
    while x < x1 - 2:
        w, h = rng.uniform(2.0, 3.2), rng.uniform(2.4, 3.4)
        z = rng.uniform(z0 + h / 2, max(z0 + h / 2, z1 - h / 2))
        c = rng.choice(cols)
        B.box((x, y + facing * 0.04, z), (w, 0.08, h), c)
        inner = rng.choice(cols)
        if inner is not c:
            B.box((x, y + facing * 0.09, z + rng.uniform(-0.3, 0.3)), (w * 0.55, 0.05, h * 0.4), inner)
        x += rng.uniform(*every)


# ------------------------------------------------------------------ school hallway

HX, WY, HH = 64.0, 9.0, 12.0


def _lockers(B, x0, x1, y, facing, body, door_c, dark, metal, w=1.5, h=7.2, d=1.3):
    """A bank of lockers from x0 to x1 standing against the wall at y; facing = +1 (front toward +y) or -1."""
    n = int((x1 - x0) // w)
    cy = y + facing * d / 2
    fy = y + facing * d
    B.box(((x0 + x1) / 2, cy, 0.25), (n * w, d, 0.5), dark)                       # kick base
    B.box(((x0 + x1) / 2, cy, h + 0.15), (n * w + 0.2, d + 0.15, 0.3), body)       # top cap
    for i in range(n):
        x = x0 + w * (i + 0.5)
        B.box((x, cy, 0.5 + (h - 0.5) / 2), (w - 0.06, d, h - 0.5), body)
        B.box((x, fy + facing * 0.04, 0.5 + (h - 0.5) / 2), (w - 0.22, 0.08, h - 0.8), door_c)
        for k in range(3):                                                         # vents
            B.box((x, fy + facing * 0.09, h - 0.9 - k * 0.32), (w * 0.55, 0.04, 0.1), dark)
        B.box((x + 0.42 * (1 if i % 2 else -1) * 0.8, fy + facing * 0.12, 3.6), (0.16, 0.12, 0.7), metal)
        B.box((x, fy + facing * 0.09, h - 2.1), (0.45, 0.04, 0.25), metal)       # number plate


def _door(B, x, y, facing, wood, trim, glass, plate):
    B.box((x, y + facing * 0.1, 4.5), (5.4, 0.2, 9.0), trim)
    B.box((x, y + facing * 0.22, 4.25), (4.2, 0.18, 8.5), wood)
    B.box((x - 0.6, y + facing * 0.33, 6.2), (1.4, 0.06, 2.4), glass)
    B.box((x + 1.45, y + facing * 0.4, 4.1), (0.5, 0.2, 0.18), plate)
    B.box((x, y + facing * 0.15, 9.6), (2.2, 0.12, 0.8), plate)                 # room sign


def school_hall(rng, lk):
    lights = lk.get("lights", 1.0)
    night = bool(lk.get("night"))
    floor = checker_mat("hall_floor", "#f3ead6", "#a9bfdc", 3.0, rough=0.16)
    plane("hall_floor", -HX - 30, -WY - 40, HX + 30, WY + 40, 0.0, floor)   # runs past the cut walls
    cream = mat("wall_upper", "#f6efe0", 0.75)
    paint_s = mat("wall_lower_s", "#4f9fdc", 0.6)
    paint_n = mat("wall_lower_n", "#3fc0a8", 0.6)
    trim = mat("trim", "#ffffff", 0.5)
    lock_s, door_s = mat("locker_s", "#2f6fe0", 0.38), mat("locker_s_door", "#3b7cf0", 0.32)
    lock_n, door_n = mat("locker_n", "#13a594", 0.38), mat("locker_n_door", "#19b8a5", 0.32)
    dark, metal = mat("locker_dark", "#1d2433", 0.6), mat("metal", "#c9ced8", 0.25)
    wood, plate = mat("door_wood", "#b9773f", 0.55), mat("plate", "#2c3442", 0.5)
    glass = emit_mat("door_glass", "#bfe2ff", 0.9 if not night else 0.15)
    cork, red = mat("cork", "#d29a5c", 0.85), mat("alarm_red", "#e23a32", 0.4)
    pcols = [mat("poster%d" % i, c, 0.6) for i, c in enumerate(
        ("#ff6f3c", "#ffc93c", "#ff4f8b", "#7b5cff", "#2ec4ff", "#5bd16a", "#ffffff"))]
    paper = [mat("paper%d" % i, c, 0.8) for i, c in enumerate(("#fff3b0", "#ffd1e8", "#c9f2ff", "#d8ffcf", "#ffffff"))]

    groups = {}
    for side, (y, f, paint, lb, ld) in {"s": (-WY, 1, paint_s, lock_s, door_s),
                                        "n": (WY, -1, paint_n, lock_n, door_n)}.items():
        B = Batch("wall_" + side)
        B.box((0, y - f * 0.25, 2.75), (2 * HX, 0.5, 5.5), paint)
        B.box((0, y - f * 0.25, 5.5 + (HH - 5.5) / 2), (2 * HX, 0.5, HH - 5.5), cream)
        B.box((0, y + f * 0.02, 5.5), (2 * HX, 0.25, 0.35), trim)
        B.box((0, y + f * 0.02, 0.2), (2 * HX, 0.12, 0.4), dark)
        doors = (-40.0, -12.0, 22.0, 48.0) if side == "s" else (-28.0, 6.0, 34.0)
        gaps = sorted([(d - 3.2, d + 3.2, "door") for d in doors] +
                      ([(9.0, 16.0, "board"), (-56.0, -51.0, "fountain")] if side == "s" else
                       [(-8.0, 0.0, "trophy"), (18.0, 24.0, "board"), (50.0, 55.0, "vending")]))
        x = -HX + 2.0
        for g0, g1, kind in gaps + [(HX - 2.0, HX, "end")]:
            if g0 - x > 2.0:
                _lockers(B, x, g0 - 0.3, y, f, lb, ld, dark, metal)
                posters(B, rng, x, g0, y, 7.9, 11.4, f, pcols)
            mid = (g0 + g1) / 2
            if kind == "door":
                _door(B, mid, y, f, wood, trim, glass, plate)
            elif kind == "board":
                B.box((mid, y + f * 0.1, 5.2), (g1 - g0 - 0.6, 0.2, 4.4), trim)
                B.box((mid, y + f * 0.2, 5.2), (g1 - g0 - 1.0, 0.12, 4.0), cork)
                notes = []                      # overlapping notes at one depth z-fight: a note goes one layer
                for k in range(9):              # (0.05) in front of every note it overlaps (same rng order as before)
                    nx, nz = mid + rng.uniform(-2.4, 2.4), 5.2 + rng.uniform(-1.4, 1.4)
                    nw, nh, pm = rng.uniform(0.7, 1.2), rng.uniform(0.8, 1.3), rng.choice(paper)
                    layer = 1 + max([l for (ox, oz, ow, oh, l) in notes
                                     if abs(nx - ox) < (nw + ow) / 2 and abs(nz - oz) < (nh + oh) / 2], default=-1)
                    notes.append((nx, nz, nw, nh, layer))
                    B.box((nx, y + f * (0.29 + 0.05 * layer), nz), (nw, 0.02, nh), pm)
                posters(B, rng, g0, g1, y, 8.2, 11.4, f, pcols, every=(4, 5))
            elif kind == "fountain":
                B.box((mid, y + f * 0.7, 3.0), (2.6, 1.4, 0.8), metal)
                B.box((mid, y + f * 0.4, 1.4), (1.2, 0.8, 2.6), metal)
                posters(B, rng, g0, g1, y, 6.5, 11.0, f, pcols, every=(4, 5))
            elif kind == "trophy":
                B.box((mid, y + f * 0.9, 1.6), (g1 - g0, 1.8, 3.2), wood)
                B.box((mid, y + f * 0.9, 6.0), (g1 - g0, 1.8, 0.25), wood)
                B.box((mid, y + f * 0.9, 8.6), (g1 - g0, 1.8, 0.3), wood)
                B.box((mid, y + f * 0.9, 4.5), (g1 - g0 - 0.2, 1.6, 0.15), metal)
                posters(B, rng, g0, g1, y, 9.2, 11.6, f, pcols, every=(4, 5))
            x = g1 + 0.3
        objs = B.build()
        # mounted models / lights per wall
        if side == "s":
            objs.append(place("alarm", (-17.0, y + 0.3, 8.6), yaw=90, scale=1.2))
            for bx in (-46.0, 16.8, 54.0):
                bb = Batch("bin")
                bb.box((bx, y + 1.0, 1.4), (1.6, 1.6, 2.8), mat("bin", "#4a5568", 0.5))
                bb.box((bx, y + 1.0, 2.85), (1.7, 1.7, 0.15), mat("bin_lid", "#2b3240", 0.5))
                objs += bb.build()
            objs.append(box("alarm_box", (-17.0, y + 0.3, 4.6), (0.8, 0.4, 1.1), red, bevel=0.03))
            objs.append(box("clock_face", (-12.0, y + 0.12, 10.6), (1.6, 0.12, 1.6), mat("clock", "#ffffff", 0.4),
                            bevel=0.3))
        else:
            objs.append(place("vending", (52.5, y - 2.2, 0.0), yaw=180, scale=1.0))
            for k, tx in enumerate((-6.5, -4.0, -1.5)):
                objs.append(place("trophy" if k % 2 else "trophy2", (tx, y - 0.9, 6.15), yaw=180, scale=0.55))
            gl = mat("case_glass", "#dff3ff", 0.05)
            gl.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.15
            try:
                gl.surface_render_method = "BLENDED"
            except Exception:
                pass
            objs.append(box("case_glass", (-4.0, y - 1.82, 7.3), (8.0, 0.06, 2.6), gl, bevel=0))
        groups[side] = objs
    # cut at the locker fronts (a camera inside the locker depth would otherwise see a wall of locker)
    cutaway(groups["s"], (0, -WY + 1.6, 0), (0, 1, 0))
    cutaway(groups["n"], (0, WY - 1.6, 0), (0, -1, 0))
    # end walls: double doors with daylight windows + EXIT signs
    sky_c = "#cfeaff" if not night else "#24346e"
    win = emit_mat("end_window", sky_c, 1.6 if not night else 0.5)
    exitm = emit_mat("exit", "#ff3030", 3.0)
    blue_door = mat("end_door", "#3a6fd8", 0.45)
    for sgn in (-1, 1):
        B = Batch("end")
        xw = sgn * HX
        B.box((xw + sgn * 0.25, 0, HH / 2), (0.5, 2 * WY, HH), mat("end_wall", "#f6efe0", 0.75))
        for k in (-1, 1):
            B.box((xw - sgn * 0.15, k * 2.1, 4.3), (0.2, 4.0, 8.6), blue_door)
            B.box((xw - sgn * 0.3, k * 2.1, 5.8), (0.1, 2.6, 4.0), win)
        for k in (-1, 1):
            B.box((xw - sgn * 0.12, k * 6.3, 7.0), (0.15, 3.2, 5.0), win)
        B.box((xw - sgn * 0.3, 0, 9.8), (0.2, 2.6, 0.9), exitm)
        objs = B.build()
        cutaway(objs, (xw, 0, 0), (-sgn, 0, 0))
        if night:
            point((xw - sgn * 1.5, 0, 9.5), "#ff4040", 120.0, 0.5)
    # ceiling + light panels
    C = Batch("ceiling")
    C.box((0, 0, HH + 0.2), (2 * HX + 60, 2 * WY + 80, 0.4), mat("ceiling", "#f4f4f6", 0.8))
    for gx in range(-10, 11, 2):
        for gy in (-6.0, -3.0, 0.0, 3.0, 6.0):
            C.box((gx * 6.0 + 3.0, gy, HH - 0.02), (0.08, 18.0, 0.04), mat("grid", "#d9dbe2", 0.8))
    panel = emit_mat("panel", "#fffaf0", 3.5 * lights if lights > 0.2 else 0.25)
    for k in range(-5, 6):
        C.box((k * 11.5, 0.0, HH - 0.05), (7.0, 2.2, 0.1), panel)
    cobjs = C.build(shadows=False)
    cutaway(cobjs, (0, 0, HH), (0, 0, -1))
    for k in range(-5, 6):
        area_light((k * 11.5, 0.0, HH - 0.3), (7.0, 2.2), 900.0 * lights, "#fff4e6", shadow=(abs(k) <= 2))
    if night:
        for sgn in (-1, 1):
            area_light((sgn * (HX - 2.0), 0.0, 6.0), (2 * WY, HH), 600.0, "#7f97ff", shadow=False,
                       rot=(0, sgn * math.radians(90), 0))


# ------------------------------------------------------------------ cafeteria


def cafeteria(rng, lk):
    lights = lk.get("lights", 1.0)
    X0, X1, Y0, Y1, H = -32.0, 32.0, -16.0, 16.0, 13.0
    plane("caf_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0,
          checker_mat("caf_floor", "#f6efe2", "#f2b880", 4.0, rough=0.2))
    cream = mat("caf_upper", "#fff4e2", 0.75)
    band = mat("caf_band", "#ff9a3c", 0.6)
    trim = mat("trim", "#ffffff", 0.5)
    steel = mat("steel", "#cdd3dc", 0.22)
    teal = mat("counter_front", "#22b3a4", 0.45)
    win = emit_mat("caf_window", "#cfeaff", 1.6)
    pcols = [mat("cposter%d" % i, c, 0.6) for i, c in enumerate(
        ("#ff5d5d", "#ffd23c", "#4fc3ff", "#7ee081", "#b48cff", "#ffffff"))]

    def wall(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        sx, sy = size
        B.box((cx, cy, 2.6), (sx, sy, 5.2), band)
        B.box((cx, cy, 5.2 + (H - 5.2) / 2), (sx, sy, H - 5.2), cream)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):                                       # serving line wall (y = Y0): kitchen pass, menu board
        B.box((4.0, Y0 + 0.3, 6.0), (24.0, 0.3, 4.0), mat("kitchen", "#e8ecf2", 0.3))
        for k in range(4):
            B.box((-6.0 + k * 6.5, Y0 + 0.6, 6.4), (5.6, 0.6, 0.15), steel)
        B.box((4.0, Y0 + 0.35, 10.2), (16.0, 0.3, 3.6), mat("menu", "#1f4d3a", 0.7))
        B.box((4.0, Y0 + 0.3, 10.2), (16.6, 0.25, 4.2), mat("menu_frame", "#8a5a33", 0.6))
        for k in range(4):
            B.box((-1.0 + k * 3.4, Y0 + 0.55, 9.4), (2.6, 0.05, 0.25), rng.choice(pcols))
        posters(B, rng, -30.0, -10.0, Y0 + 0.15, 6.5, 11.5, 1, pcols, every=(5, 7))
        posters(B, rng, 15.0, 30.0, Y0 + 0.15, 6.5, 11.5, 1, pcols, every=(5, 7))

    def side_windows(x, f):
        def fn(B):
            for k in range(4):
                yy = Y0 + 5.0 + k * 7.5
                B.box((x + f * 0.2, yy, 7.2), (0.1, 5.0, 5.0), win)
                B.box((x + f * 0.25, yy, 4.5), (0.6, 5.6, 0.3), trim)
        return fn

    wall("caf_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall("caf_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0),
         lambda B: posters(B, rng, X0 + 2, X1 - 2, Y1 - 0.15, 6.5, 11.5, -1, pcols, every=(6, 9)))
    wall("caf_left", (X0 - 0.25, 0), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), side_windows(X0, 1))
    wall("caf_right", (X1 + 0.25, 0), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), side_windows(X1, -1))
    # serving counter (front face at y = -5.0), sneeze guard, food pans
    B = Batch("counter")
    B.box((4.0, -5.8, 1.6), (20.0, 1.6, 3.2), teal)
    B.box((4.0, -5.8, 3.3), (20.6, 1.9, 0.2), steel)
    B.box((4.0, -6.1, 4.6), (19.0, 0.06, 0.08), steel)
    B.box((4.0, -5.0, 0.15), (20.0, 0.1, 0.3), mat("counter_kick", "#1b6f67", 0.5))
    foods = [mat("food%d" % i, c, 0.5) for i, c in enumerate(("#ffb43c", "#69c45a", "#c9774a", "#ffe066",
                                                               "#ff6b5d", "#f4f0e6"))]
    for k in range(8):
        B.box((-4.5 + k * 2.3, -5.9, 3.45), (2.0, 1.2, 0.12), steel)
        B.box((-4.5 + k * 2.3, -5.9, 3.55), (1.8, 1.0, 0.12), foods[k % len(foods)])
    for k in range(5):
        B.box((-5.0 + k * 0.4, -5.1, 3.5 + k * 0.05), (2.4, 1.6, 0.05), mat("tray_c", "#ff7a59", 0.5))
    cutaway(B.build(), (0, -6.7, 0), (0, 1, 0))
    gl = mat("guard", "#e8f6ff", 0.05)
    gl.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.18
    try:
        gl.surface_render_method = "BLENDED"
    except Exception:
        pass
    cutaway([box("guard", (4.0, -6.2, 5.0), (19.0, 0.05, 1.8), gl, bevel=0)], (0, -6.7, 0), (0, 1, 0))
    # tables with trays, bins, vending machines
    for ty in (5.0, 11.5):
        for tx in (-21.5, 21.5):
            grp = [place("caf_table", (tx, ty, 0.0), yaw=0)]
            for k in range(3):
                px = tx + rng.uniform(-5.5, 5.5)
                py = ty + rng.choice((-1.2, 1.2))
                grp.append(place("tray", (px, py, 3.15), yaw=rng.uniform(-10, 10), scale=1.1, shadows=False))
                bx = Batch("lunch")
                bx.box((px - 0.3, py, 3.35), (0.6, 0.6, 0.3), rng.choice(foods))
                bx.box((px + 0.45, py + 0.2, 3.45), (0.35, 0.35, 0.5), rng.choice(pcols))
                grp += bx.build(shadows=False)
            occluder(grp)
    for k, (bx, c) in enumerate(((-28.0, "#3b82f6"), (-25.5, "#22c55e"), (27.5, "#3b82f6"))):
        bb = Batch("bins")
        bb.box((bx, 14.3, 1.6), (2.0, 2.0, 3.2), mat("cbin%d" % k, c, 0.45))
        bb.build()
    place("vending", (22.0, 14.5, 0.0), yaw=180, occ=True)
    place("vending", (18.5, 14.5, 0.0), yaw=180, occ=True)
    C = Batch("caf_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("ceiling", "#f4f4f6", 0.8))
    panel = emit_mat("panel", "#fffaf0", 3.5 * lights)
    for gx in (-21.0, -7.0, 7.0, 21.0):
        for gy in (-8.0, 2.0, 11.0):
            C.box((gx, gy, H - 0.05), (6.0, 2.2, 0.1), panel)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    for gx in (-21.0, -7.0, 7.0, 21.0):
        for gy in (-8.0, 2.0, 11.0):
            area_light((gx, gy, H - 0.3), (6.0, 2.2), 700.0 * lights, "#fff4e6", shadow=(abs(gx) < 10 and gy < 5))


# ------------------------------------------------------------------ bedroom


def bedroom_classic(rng, lk, clock_window=False):
    """The original bright kid's bedroom (mint walls, yellow stripe, pink rug); leo_room builds on it.
    Night looks (lk "windows": "night", e.g. room_night): a night window card (clock_window: the neighbour's red
    12:00 clock in it, leo_room), the ceiling lamp off, moonlight through the window, the desk lamp stays on."""
    import night_kit as NK
    nightwin = NK.windows(lk)
    X, Y, H = 12.0, 10.0, 10.0
    planks = _noise_mat("planks", "#c98f58", "#b77c48", scale=6.0, rough=0.5, bump=0.1, detail=2)
    plane("room_floor", -X - 20, -Y - 20, X + 20, Y + 20, 0.0, planks)
    wallm = mat("room_wall", "#bfe6dc", 0.8)
    stripe = mat("room_stripe", "#ffd166", 0.6)
    trim = mat("trim", "#ffffff", 0.5)
    pcols = [mat("rposter%d" % i, c, 0.6) for i, c in enumerate(
        ("#ff6f59", "#4361ee", "#ffd23f", "#7b2cbf", "#06d6a0", "#ffffff"))]

    def wall(name, c, size, p, n, extra=None):
        B = Batch(name)
        B.box((c[0], c[1], H / 2), (size[0], size[1], H), wallm)
        B.box((c[0], c[1], 3.4), (size[0] + 0.02, size[1] + 0.02, 0.5), stripe)
        B.box((c[0], c[1], 0.25), (size[0] + 0.04, size[1] + 0.04, 0.5), trim)
        objs = B.build()
        if extra:
            objs += extra()
        cutaway(objs, p, n)

    def back():                                  # y = -Y: mirror (centre), window (right), posters
        out = []
        out.append(mirror((0.0, -Y + 0.46, 4.6), 3.6, 7.2, dark=lk.get("mirror") == "dark"))
        fr = Batch("mirror_frame")
        wood = mat("frame_wood", "#8a5a33", 0.5)
        fr.box((0.0, -Y + 0.25, 4.6), (4.2, 0.3, 7.8), wood)
        out += fr.build()
        wb = Batch("window")
        if nightwin:
            NK.window_card(wb, (7.0, -Y + 0.34, 5.6), 5.0, 4.4, (0, 1, 0), seed=5, clock=clock_window,
                           moon=not clock_window)
        else:
            wb.box((7.0, -Y + 0.3, 5.6), (5.0, 0.1, 4.4), emit_mat("bedroom_sky", "#bfe6ff", 1.8))
        wb.box((7.0, -Y + 0.35, 5.6), (5.4, 0.2, 0.25), trim)
        wb.box((7.0, -Y + 0.35, 5.6), (0.25, 0.2, 4.8), trim)
        wb.box((4.1, -Y + 0.5, 5.4), (1.0, 0.4, 6.0), mat("curtain", "#ff5d73", 0.8))
        wb.box((9.9, -Y + 0.5, 5.4), (1.0, 0.4, 6.0), mat("curtain", "#ff5d73", 0.8))
        posters(wb, rng, -10.5, -3.0, -Y + 0.1, 4.2, 8.8, 1, pcols, every=(3.4, 4.0))
        out += wb.build()
        return out

    def left():                                  # x = -X: bed
        bb = Batch("bed")
        bb.box((-X + 3.4, -3.0, 0.9), (6.4, 10.5, 1.8), mat("bed_frame", "#8a5a33", 0.6))
        bb.box((-X + 3.4, -3.0, 2.1), (6.0, 10.0, 0.8), mat("mattress", "#ffffff", 0.7))
        bb.box((-X + 3.4, -1.6, 2.6), (6.2, 7.4, 0.3), mat("blanket", "#3f7be0", 0.75))
        bb.box((-X + 3.4, -7.0, 2.8), (4.0, 1.6, 0.8), mat("pillow", "#fff8e6", 0.8))
        bb.box((-X + 0.4, -3.0, 2.8), (0.5, 10.6, 5.6), mat("headboard", "#8a5a33", 0.6))
        for k in range(3):
            bb.box((-X + 0.1, 3.0 + k * 2.6, 7.0), (0.08, 2.0, 2.6), rng.choice(pcols))
        return bb.build()

    def right():                                 # x = +X: desk, shelf, lamp
        out = [place("bookshelf", (X - 1.4, -6.5, 0.0), yaw=-90, scale=0.9)]
        db = Batch("desk")
        wood = mat("desk_wood", "#e0a868", 0.5)
        db.box((X - 1.8, 2.5, 3.0), (3.2, 6.0, 0.3), wood)
        for dy in (-0.3, 5.3):
            db.box((X - 1.8, dy, 1.45), (3.0, 0.3, 2.9), wood)
        db.box((X - 1.6, 1.0, 3.9), (1.2, 1.6, 1.4), mat("monitor", "#202631", 0.4))
        db.box((X - 2.0, 1.0, 3.9), (0.05, 1.4, 1.1), emit_mat("screen", "#5ec8ff", 1.2))
        db.box((X - 1.8, 4.3, 3.5), (0.6, 0.6, 0.7), mat("lamp", "#ffcf4d", 0.5))
        for k in range(3):
            db.box((X - 0.1, -1.0 + k * 3.0, 7.0), (0.08, 2.2, 2.8), rng.choice(pcols))
        out += db.build()
        lamp = point((X - 1.8, 4.3, 4.6), "#ffcf8a", 120.0, 0.4)
        if nightwin:                             # night: the desk lamp is the warm key (not dimmed)
            NK.keep(lamp).data.energy = 260.0
        return out

    wall("room_back", (0, -Y - 0.25), (2 * X, 0.5), (0, -Y, 0), (0, 1, 0), back)
    def front():                                 # y = +Y: bedroom door, posters, hamper (seen in the mirror POV)
        fb = Batch("room_front_dressing")
        fb.box((-6.0, Y - 0.15, 4.0), (4.6, 0.3, 8.2), trim)
        fb.box((-6.0, Y - 0.3, 3.9), (3.8, 0.2, 7.8), mat("room_door", "#f2f2ee", 0.5))
        fb.box((-4.7, Y - 0.45, 3.8), (0.25, 0.2, 0.25), mat("knob", "#d4a017", 0.3))
        posters(fb, rng, -2.0, 10.5, Y - 0.1, 4.2, 8.8, -1, pcols, every=(3.2, 4.0))
        fb.box((8.0, Y - 1.5, 1.2), (2.2, 2.2, 2.4), mat("hamper", "#7bdff2", 0.7))
        return fb.build()

    wall("room_front", (0, Y + 0.25), (2 * X, 0.5), (0, Y, 0), (0, -1, 0), front)
    wall("room_left", (-X - 0.25, 0), (0.5, 2 * Y), (-X, 0, 0), (1, 0, 0), left)
    wall("room_right", (X + 0.25, 0), (0.5, 2 * Y), (X, 0, 0), (-1, 0, 0), right)
    rb = Batch("rug")
    rb.cone((0.0, -2.0, 0.0), 4.6, 4.6, 0.06, mat("rug", "#ff8fab", 0.95), sides=28)
    rb.cone((0.0, -2.0, 0.0), 3.0, 3.0, 0.08, mat("rug2", "#ffd6e0", 0.95), sides=28)
    rb.build(shadows=False)
    bb = Batch("beanbag")                        # the beanbag Leo saves for his best friend (cold_turkey)
    bb.cone((-5.2, 2.0, 0.0), 1.6, 1.3, 1.1, mat("beanbag", "#f2c230", 0.85), sides=14)
    bb.cone((-5.2, 2.0, 1.1), 1.3, 0.5, 0.6, mat("beanbag", "#f2c230", 0.85), sides=14)
    bb.build()
    tb = Batch("toys")
    tb.box((5.5, 6.5, 1.0), (3.0, 2.0, 2.0), mat("toybox", "#ef476f", 0.6))
    tb.box((5.5, 6.5, 2.05), (3.1, 2.1, 0.15), mat("toybox_lid", "#ffd166", 0.6))
    tb.cone((3.2, 6.8, 0.0), 0.8, 0.8, 1.6, mat("ball", "#06d6a0", 0.5), sides=12)
    tb.build()
    C = Batch("room_ceiling")
    C.box((0, 0, H + 0.2), (2 * X + 40, 2 * Y + 40, 0.4), mat("ceiling", "#fbfbfb", 0.8))
    C.cone((0.0, 0.0, H - 0.25), 1.6, 1.4, 0.25, emit_mat("ceil_lamp", "#fff7e8", 0.15 if nightwin else 2.5), sides=20)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    area_light((0.0, 0.0, H - 0.4), (5.0, 5.0), 900.0, "#fff1e0", shadow=True, square=True)
    if nightwin:
        NK.moonlight((7.0, -Y + 1.0, 5.6), (5.0, 4.4), 420.0, (math.radians(90), 0, 0))
        NK.front_fill((0.0, Y - 1.0, 6.0), (2 * X - 4.0, 6.0))
    else:
        area_light((7.0, -Y + 1.0, 5.6), (5.0, 4.4), 500.0, "#d9efff", shadow=False, rot=(math.radians(90), 0, 0))


def bedroom(rng, lk):
    """Cozy kid's bedroom: soft blue walls over cream panelling, string lights, a puffy duvet bed with a headboard,
    a nightstand lamp, a shelf of toys, a corkboard of photos, a rectangular rug. Same layout as bedroom_classic
    (mirror centre-back, window back-right, bed on the left wall, desk + bookshelf on the right, door front-left),
    so the bed/desk tops and the `bed` seat in core/propinfo.py and the carpet region fit both.
    Night looks (lk "windows": "night", room_night): a night window card, string lights at ~20 %, the ceiling lamp
    off, moonlight through the window and the laptop's blue glow on whoever is at the desk side."""
    import night_kit as NK
    nightwin = NK.windows(lk)
    X, Y, H = 12.0, 10.0, 10.0
    planks = _noise_mat("planks", "#d2a477", "#c19266", scale=6.0, rough=0.5, bump=0.1, detail=2)
    plane("room_floor", -X - 20, -Y - 20, X + 20, Y + 20, 0.0, planks)
    wallm = mat("room_wall", "#c3d3ea", 0.85)
    wain = mat("room_wain", "#f6efe2", 0.7)
    trim = mat("trim", "#ffffff", 0.5)
    wood = mat("frame_wood", "#a8774c", 0.5)
    bulb = emit_mat("string_bulb", "#ffa938", 0.45 if nightwin else 2.2)
    wire = mat("string_wire", "#3a3a3a", 0.6)

    def wall(name, c, size, p, n, extra=None):
        B = Batch(name)
        B.box((c[0], c[1], H / 2), (size[0], size[1], H), wallm)
        B.box((c[0], c[1], 1.6), (size[0] + 0.02, size[1] + 0.02, 3.2), wain)
        B.box((c[0], c[1], 3.25), (size[0] + 0.04, size[1] + 0.04, 0.2), trim)
        B.box((c[0], c[1], 0.25), (size[0] + 0.04, size[1] + 0.04, 0.5), trim)
        objs = B.build()
        if extra:
            objs += extra()
        cutaway(objs, p, n)

    def string_lights(B, a, b, z, sag=0.6, n=14):  # a drooping wire of warm bulbs from a to b (x, y on the wall)
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zz = z - sag * math.sin(math.pi * t)
            B.box((x, y, zz + 0.12), (0.08, 0.08, 0.2), wire)
            B.cone((x, y, zz - 0.2), 0.14, 0.1, 0.3, bulb, sides=6)

    def back():                                  # y = -Y: mirror (centre), window (right), corkboard (left), lights
        out = [mirror((0.0, -Y + 0.46, 4.6), 3.6, 7.2, dark=lk.get("mirror") == "dark")]
        wb = Batch("window")
        wb.box((0.0, -Y + 0.25, 4.6), (4.2, 0.3, 7.8), wood)                    # mirror frame
        if nightwin:
            NK.window_card(wb, (7.0, -Y + 0.34, 5.6), 5.0, 4.4, (0, 1, 0), seed=2)
        else:
            wb.box((7.0, -Y + 0.3, 5.6), (5.0, 0.1, 4.4), emit_mat("bedroom_sky", "#c9e6ff", 1.8))
        wb.box((7.0, -Y + 0.35, 5.6), (5.4, 0.2, 0.25), trim)
        wb.box((7.0, -Y + 0.35, 5.6), (0.25, 0.2, 4.8), trim)
        wb.box((7.0, -Y + 0.4, 3.35), (5.8, 0.5, 0.2), trim)                    # sill
        curtain = mat("curtain", "#f3d27a", 0.85)
        for cx in (4.1, 9.9):
            wb.box((cx, -Y + 0.5, 5.6), (1.1, 0.4, 5.6), curtain)
        wb.box((7.0, -Y + 0.6, 8.5), (7.4, 0.12, 0.12), wood)                   # curtain rod
        wb.box((-6.5, -Y + 0.15, 6.2), (4.0, 0.2, 2.8), mat("cork", "#c49a6c", 0.9))   # corkboard + photos
        wb.box((-6.5, -Y + 0.1, 6.2), (4.3, 0.15, 3.1), wood)
        for i, (px, pz, c) in enumerate(((-7.8, 6.8, "#f6c1cf"), (-6.6, 5.7, "#9fd3c7"), (-5.4, 6.7, "#ffe08a"),
                                         (-7.2, 5.5, "#b8c4f2"), (-5.6, 5.4, "#ffffff"))):
            wb.box((px, -Y + 0.3, pz), (0.9, 0.05, 0.75), mat("photo%d" % i, c, 0.6))
        string_lights(wb, (-X + 0.3, -Y + 0.35), (X - 0.3, -Y + 0.35), 9.3, sag=0.5, n=24)
        out += wb.build()
        return out

    def left():                                  # x = -X: bed (head at the back wall), shelf of toys, nightstand
        bb = Batch("bed")
        bx = -X + 3.4
        bb.box((bx, -3.0, 0.9), (6.4, 10.5, 1.8), mat("bed_frame", "#f2ebe0", 0.6))
        bb.box((bx, -3.0, 2.1), (6.0, 10.0, 0.8), mat("mattress", "#ffffff", 0.7))
        duvet, fold = mat("duvet", "#7f9fd6", 0.9), mat("duvet_fold", "#fdf6ea", 0.9)
        bb.box((bx, -0.9, 2.65), (6.3, 6.6, 0.45), duvet)                        # puffy duvet over the foot
        bb.box((bx, -4.5, 2.7), (6.3, 0.9, 0.5), fold)                           # folded-back top edge
        for py, c in ((-6.6, "#fff8ec"), (-6.4, "#f6c1cf")):
            bb.box((bx + (1.4 if c == "#fff8ec" else -1.4), py, 2.85), (2.6, 1.6, 0.75), mat("pillow" + c[1:], c, 0.85))
        bb.box((bx, -8.45, 2.8), (6.6, 0.4, 5.6), mat("headboard", "#e7dccb", 0.7))   # headboard on the back end
        bb.box((bx, -8.45, 5.75), (5.6, 0.4, 0.5), mat("headboard_top", "#d9cbb4", 0.7))
        bear = mat("bear", "#b07a4f", 0.9)                                       # teddy by the pillows
        bb.cone((bx - 1.6, -5.2, 2.5), 0.55, 0.45, 0.9, bear, sides=10)
        bb.cone((bx - 1.6, -5.2, 3.35), 0.42, 0.35, 0.6, bear, sides=10)
        for ex in (-0.3, 0.3):
            bb.cone((bx - 1.6 + ex, -5.2, 3.9), 0.16, 0.16, 0.12, bear, sides=8)
        sh = mat("shelf", "#f2ebe0", 0.6)                                        # wall shelf over the bed
        bb.box((-X + 0.6, -2.0, 7.0), (1.0, 6.0, 0.2), sh)
        bb.box((-X + 0.6, -4.2, 7.55), (0.7, 0.7, 0.9), mat("toy_robot", "#9aa7b8", 0.4))
        bb.cone((-X + 0.6, -2.6, 7.1), 0.3, 0.05, 1.6, mat("toy_rocket", "#e85d5d", 0.5), sides=8)
        for k, c in enumerate(("#4f8fa6", "#f2c230", "#8bbf3f", "#e0782a")):    # books
            bb.box((-X + 0.6, -0.8 + k * 0.35, 7.6), (0.8, 0.28, 1.0 + 0.1 * (k % 2)), mat("sbook%d" % k, c, 0.7))
        nb = mat("nightstand", "#a8774c", 0.55)                                  # nightstand + lamp at the bed foot
        bb.box((-X + 1.4, 3.7, 1.25), (2.2, 2.0, 2.5), nb)
        bb.box((-X + 2.52, 3.7, 1.5), (0.05, 1.6, 0.8), mat("drawer", "#c79a6e", 0.5))
        bb.cone((-X + 1.4, 3.7, 2.5), 0.35, 0.2, 0.8, mat("lamp_base", "#f2ebe0", 0.4), sides=10)
        bb.cone((-X + 1.4, 3.7, 3.3), 0.8, 0.45, 0.8, emit_mat("lamp_shade", "#ffe2a8", 2.5), sides=14)
        out = bb.build()
        point((-X + 1.4, 3.7, 3.7), "#ffcf8a", 150.0, 0.4)
        return out

    def right():                                 # x = +X: desk with lamp + laptop, bookshelf, pictures
        out = [place("bookshelf", (X - 1.4, -6.5, 0.0), yaw=-90, scale=0.9)]
        db = Batch("desk")
        dwood = mat("desk_wood", "#f2ebe0", 0.5)
        db.box((X - 1.8, 2.5, 3.0), (3.2, 6.0, 0.3), dwood)
        for dy in (-0.3, 5.3):
            db.box((X - 1.8, dy, 1.45), (3.0, 0.3, 2.9), dwood)
        db.box((X - 1.9, 1.5, 3.2), (1.4, 2.0, 0.1), mat("laptop", "#c9ccd2", 0.3))
        db.box((X - 1.2, 1.5, 3.9), (0.08, 2.0, 1.3), mat("laptop", "#c9ccd2", 0.3))
        db.box((X - 1.26, 1.5, 3.9), (0.03, 1.8, 1.1), emit_mat("screen", "#9fd0ff", 1.6 if nightwin else 1.0))
        if nightwin:                                                             # the laptop's blue glow
            NK.keep(point((X - 2.4, 1.5, 4.3), "#6fb0ff", 160.0, 0.6))
        db.box((X - 1.8, 4.3, 3.5), (0.6, 0.6, 0.7), mat("lamp", "#7f9fd6", 0.5))
        db.cone((X - 1.8, 4.3, 3.85), 0.6, 0.35, 0.6, emit_mat("desk_lamp", "#ffe8c0", 2.0), sides=12)
        db.cone((X - 2.3, 0.0, 3.15), 0.25, 0.25, 0.6, mat("pencil_cup", "#f2c230", 0.5), sides=8)
        frames = (("#9fd3c7", -1.0), ("#f6c1cf", 2.4))
        for c, fy in frames:
            db.box((X - 0.1, fy, 7.0), (0.1, 2.4, 2.0), wood)
            db.box((X - 0.18, fy, 7.0), (0.06, 2.0, 1.6), mat("art" + c[1:], c, 0.7))
        out += db.build()
        point((X - 1.8, 4.3, 4.6), "#ffcf8a", 120.0, 0.4)
        return out

    def front():                                 # y = +Y: bedroom door, growth chart, hamper (seen in the mirror)
        fb = Batch("room_front_dressing")
        fb.box((-6.0, Y - 0.15, 4.0), (4.6, 0.3, 8.2), trim)
        fb.box((-6.0, Y - 0.3, 3.9), (3.8, 0.2, 7.8), mat("room_door", "#f2f2ee", 0.5))
        fb.box((-4.7, Y - 0.45, 3.8), (0.25, 0.2, 0.25), mat("knob", "#d4a017", 0.3))
        fb.box((-2.6, Y - 0.1, 4.5), (0.9, 0.1, 6.0), mat("growth_chart", "#fdf6ea", 0.7))
        for k in range(6):
            fb.box((-2.6, Y - 0.17, 2.0 + k * 1.0), (0.5, 0.05, 0.08), mat("tick", "#7f9fd6", 0.6))
        for c, fx in (("#b8c4f2", 3.0), ("#ffe08a", 6.4)):
            fb.box((fx, Y - 0.1, 6.6), (2.4, 0.1, 2.0), wood)
            fb.box((fx, Y - 0.18, 6.6), (2.0, 0.06, 1.6), mat("fart" + c[1:], c, 0.7))
        fb.cone((8.0, Y - 1.5, 0.0), 1.1, 1.2, 2.4, mat("hamper", "#d9cdb8", 0.85), sides=12)
        string_lights(fb, (-X + 0.3, Y - 0.35), (X - 0.3, Y - 0.35), 9.3, sag=0.5, n=24)
        return fb.build()

    wall("room_back", (0, -Y - 0.25), (2 * X, 0.5), (0, -Y, 0), (0, 1, 0), back)
    wall("room_front", (0, Y + 0.25), (2 * X, 0.5), (0, Y, 0), (0, -1, 0), front)
    wall("room_left", (-X - 0.25, 0), (0.5, 2 * Y), (-X, 0, 0), (1, 0, 0), left)
    wall("room_right", (X + 0.25, 0), (0.5, 2 * Y), (X, 0, 0), (-1, 0, 0), right)
    rb = Batch("rug")                                        # rug = the carpet region (-4.5,-6.5)-(4.5,2.5)
    rb.box((0.0, -2.0, 0.03), (9.0, 9.0, 0.06), mat("rug", "#9fbf9a", 0.95))
    rb.box((0.0, -2.0, 0.05), (7.6, 7.6, 0.06), mat("rug2", "#f6efe2", 0.95))
    rb.box((0.0, -2.0, 0.07), (5.0, 5.0, 0.06), mat("rug3", "#c3d3ea", 0.95))
    rb.build(shadows=False)
    bb = Batch("beanbag")                                    # beanbag (cold_turkey)
    bb.cone((-5.2, 2.0, 0.0), 1.6, 1.3, 1.1, mat("beanbag", "#e9a3b4", 0.85), sides=14)
    bb.cone((-5.2, 2.0, 1.1), 1.3, 0.5, 0.6, mat("beanbag", "#e9a3b4", 0.85), sides=14)
    bb.build()
    tb = Batch("toys")
    tb.box((5.5, 6.5, 1.0), (3.0, 2.0, 2.0), mat("toybox", "#a8774c", 0.6))
    tb.box((5.5, 6.5, 2.05), (3.1, 2.1, 0.15), mat("toybox_lid", "#c79a6e", 0.6))
    for k, c in enumerate(("#e85d5d", "#f2c230", "#7f9fd6")):                 # blocks on top
        tb.box((4.6 + k * 0.9, 6.5, 2.5), (0.7, 0.7, 0.7), mat("block%d" % k, c, 0.5), yaw=15 * k)
    tb.build()
    C = Batch("room_ceiling")
    C.box((0, 0, H + 0.2), (2 * X + 40, 2 * Y + 40, 0.4), mat("ceiling", "#fbfbfb", 0.8))
    C.cone((0.0, 0.0, H - 0.25), 1.6, 1.4, 0.25, emit_mat("ceil_lamp", "#fff2dc", 0.15 if nightwin else 2.5), sides=20)
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    area_light((0.0, 0.0, H - 0.4), (5.0, 5.0), 850.0, "#ffecd6", shadow=True, square=True)
    if nightwin:
        NK.moonlight((7.0, -Y + 1.0, 5.6), (5.0, 4.4), 420.0, (math.radians(90), 0, 0))
        NK.front_fill((0.0, Y - 1.0, 6.0), (2 * X - 4.0, 6.0))
    else:
        area_light((7.0, -Y + 1.0, 5.6), (5.0, 4.4), 450.0, "#d9efff", shadow=False, rot=(math.radians(90), 0, 0))
    point((0.0, -Y + 1.5, 8.8), "#ffd89a", 120.0, 2.0)                       # string-light glow


# ------------------------------------------------------------------ park


def _round_tree(B, x, y, s, leaf, trunk, rng):
    B.cone((x, y, 0), 0.5 * s, 0.4 * s, 3.2 * s, trunk, 6)
    for k in range(3):
        ox, oy = rng.uniform(-1, 1) * s, rng.uniform(-1, 1) * s
        z = (3.0 + k * 1.3) * s
        r = (2.8 - k * 0.5) * s
        B.cone((x + ox, y + oy, z), r, r * 0.9, 1.4 * s, leaf, 9, rng.uniform(0, 1))
        B.cone((x + ox, y + oy, z + 1.4 * s), r * 0.9, r * 0.35, 1.2 * s, leaf, 9, rng.uniform(0, 1))


BENCH_SEAT = 1.75      # top of park_bench_box's seat slats (propinfo SEATS "bench" h = this + the floor under it)


def park_bench_box(loc, yaw=0.0, length=7.0):
    """A built park bench (rebuilt 2026-12-23 from Adria418's fork; replaces the catalogue model): 3 wood seat slats
    (top BENCH_SEAT), a 2-slat backrest on the far side (-y at yaw 0: the sitter faces +y, the camera), black iron
    legs and armrests. 7 x 2.4 x 3.4 studs. An occluder: hidden on frames it would block the subject."""
    x0, y0, z0 = loc
    wood, iron = mat("bench_wood", "#a8662f", 0.6), mat("bench_iron", "#26262b", 0.45)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    B = Batch("bench")
    P = lambda lx, ly, z: (x0 + lx * c - ly * s_, y0 + lx * s_ + ly * c, z0 + z)  # noqa: E731
    for ly in (-0.55, 0.0, 0.55):                                             # seat slats
        B.box(P(0, ly, BENCH_SEAT - 0.15), (length, 0.45, 0.3), wood, yaw=yaw)
    for z in (2.35, 3.0):                                                     # backrest slats
        B.box(P(0, -0.95, z), (length, 0.18, 0.45), wood, yaw=yaw)
    for lx in (-length / 2 + 0.5, length / 2 - 0.5):
        B.box(P(lx, 0.5, 0.72), (0.3, 0.3, 1.45), iron, yaw=yaw)               # front leg
        B.box(P(lx, -0.95, 1.55), (0.3, 0.3, 3.1), iron, yaw=yaw)              # back leg up to the backrest
        B.box(P(lx, -0.2, 2.3), (0.25, 1.6, 0.22), iron, yaw=yaw)              # armrest
        B.box(P(lx, 0.5, 2.0), (0.25, 0.25, 0.6), iron, yaw=yaw)
    occluder(B.build())


def picnic_table_box(loc, yaw=0.0):
    """A built picnic table with its two benches, all on legs, 7 x 6 x 2.9 studs (rebuilt 2026-12-23 from Adria418's
    fork; replaces the catalogue model). An occluder."""
    x0, y0, z0 = loc
    wood = mat("picnic_wood", "#b07040", 0.65)
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    B = Batch("picnic")
    P = lambda lx, ly, z: (x0 + lx * c - ly * s_, y0 + lx * s_ + ly * c, z0 + z)  # noqa: E731
    B.box(P(0, 0, 2.75), (7.0, 2.6, 0.3), wood, yaw=yaw)                     # table top
    for ly in (-2.3, 2.3):
        B.box(P(0, ly, 1.55), (7.0, 1.0, 0.25), wood, yaw=yaw)                 # benches
    for lx in (-2.8, 2.8):
        for ly in (-0.9, 0.9):
            B.box(P(lx, ly, 1.3), (0.3, 0.3, 2.6), wood, yaw=yaw)              # table legs
        for ly in (-2.3, 2.3):
            B.box(P(lx, ly, 0.72), (0.3, 0.3, 1.44), wood, yaw=yaw)            # bench legs
        B.box(P(lx, 0, 1.0), (0.25, 5.4, 0.25), wood, yaw=yaw)                 # cross brace
    occluder(B.build())


def park(rng, lk):
    lawn = grass_mat("park_lawn")
    plane("park_lawn", -900, -900, 900, 900, 0.0, lawn)
    path = _noise_mat("park_path", "#e6d6b8", "#efe2c6", scale=30.0, rough=0.9, speck="#b9a888", bump=0.1)
    G = Batch("paths")
    G.box((0, 0, 0.04), (400.0, 6.0, 0.08), path)
    G.box((-30.0, -40.0, 0.04), (6.0, 80.0, 0.08), path)
    G.box((26.0, 30.0, 0.04), (6.0, 60.0, 0.08), path)
    G.cone((28.0, -24.0, 0.0), 9.0, 9.0, 0.12, mat("pond_rim", "#c9c2b3", 0.8), sides=28)
    G.cone((28.0, -24.0, 0.0), 8.2, 8.2, 0.16, mat("pond", "#3aa7e8", 0.08), sides=28)
    beds = [mat("bed%d" % i, c, 0.8) for i, c in enumerate(("#ff5d8f", "#ffd23f", "#b388ff", "#ff8c42"))]
    for (x, y) in ((-12.0, 6.5), (14.0, 6.5), (-12.0, -6.5), (40.0, 6.5)):
        G.box((x, y, 0.2), (6.0, 2.2, 0.4), mat("soil", "#6a3e2a", 0.95))
        for k in range(10):
            G.cone((x + rng.uniform(-2.6, 2.6), y + rng.uniform(-0.8, 0.8), 0.35), 0.35, 0.0, 0.5,
                   rng.choice(beds), 6)
    G.build()
    place("playground", (2.0, -40.0, 0.0), yaw=0, scale=0.42)
    for x in (-22.0, -6.0, 10.0, 34.0):                 # propinfo SEATS park "bench1".."bench4"
        park_bench_box((x, -4.6, 0.0), yaw=0)
    for x in (-18.0, 18.0):
        place("bin", (x + 3.0, -4.5, 0.0), yaw=0, occ=True)
    for (x, y) in ((-16.0, 16.0), (14.0, 18.0), (40.0, 14.0)):
        picnic_table_box((x, y, 0.0), yaw=rng.uniform(-20, 20))
    for x in (-40.0, -8.0, 22.0, 52.0):
        place("lamp", (x, 4.2, 0.1), yaw=0, scale=0.9, occ=True)
        place("lamp", (x + 16, -4.2, 0.1), yaw=180, scale=0.9, occ=True)
    T = Batch("park_trees")
    leaf = mat("tree_leaf", "#3fa548", 0.8)
    leaf2 = mat("tree_leaf2", "#5cc24a", 0.8)
    pine = mat("pine", "#2f6b48", 0.85)
    trunk = mat("tree_trunk", "#7a4a2c", 0.9)
    for i in range(70):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(22, 90)
        x, y = math.cos(a) * r, math.sin(a) * r
        if abs(y) < 9 or (abs(x - 2) < 26 and -62 < y < -18) or math.hypot(x - 28, y + 24) < 12:
            continue
        if y > 0 and abs(x) < 10 + 0.3 * y:
            continue
        if rng.random() < 0.65:
            _round_tree(T, x, y, rng.uniform(1.0, 1.6), rng.choice((leaf, leaf2)), trunk, rng)
        else:
            lowpoly_pine(T, x, y, rng.uniform(1.3, 2.0), pine, trunk, rot=rng.uniform(0, 1))
    for i in range(110):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(100, 300)
        _round_tree(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.8, 3.0), rng.choice((leaf, leaf2, pine)),
                    trunk, rng)
    T.build()
    for i, x in enumerate((-160.0, -80.0, 0.0, 80.0, 160.0)):
        place(M["houses"][i % 3], (x, -150.0, 0), yaw=0, scale=1.1, shadows=False)
        place(M["houses"][(i + 1) % 3], (x + 40, 160.0, 0), yaw=180, scale=1.1, shadows=False)


# ------------------------------------------------------------------ school front (sidewalk, road, school)


def school_front(rng, lk):
    lawn = grass_mat("sf_lawn")
    concrete = concrete_mat("sf_concrete")
    asphalt = asphalt_mat("sf_asphalt")
    plane("sf_lawn", -900, -900, 900, 900, 0.0, lawn)
    yellow, white = mat("yline", "#f2c230", 0.6), mat("white", "#f6f6f4", 0.55)
    G = Batch("sf_ground")
    G.box((0, 0.25, 0.08), (900.0, 9.5, 0.16), concrete)                      # main sidewalk y -4.5 .. 5
    for k in range(-60, 61):
        G.box((k * 6.0, 0.25, 0.175), (0.12, 9.5, 0.01), mat("joint", "#a9a5b0", 0.9))   # clear of the top
    G.box((0, -4.7, 0.12), (900.0, 0.5, 0.24), mat("curb", "#e2dfe6", 0.8))
    G.box((0, -13.5, 0.03), (900.0, 17.0, 0.06), asphalt)                     # road y -22 .. -5
    G.box((0, -13.3, 0.07), (900.0, 0.25, 0.02), yellow)
    G.box((0, -13.75, 0.07), (900.0, 0.25, 0.02), yellow)
    for k in range(-40, 41):
        G.box((k * 9.0, -5.8, 0.07), (4.0, 0.25, 0.02), white)
    for k in range(10):                                                       # crosswalk at x = 34
        G.box((34.0, -6.5 - k * 1.6, 0.075), (6.0, 0.8, 0.02), white)
    G.box((0, -24.0, 0.08), (900.0, 4.0, 0.16), concrete)                     # far sidewalk
    G.box((0, -31.0, 0.08), (12.0, 10.0, 0.16), concrete)                     # walk to the doors
    G.build()
    # school building: two storeys of red brick, white trim, rows of windows, entrance with canopy
    if lk.get("stable_background"):               # plan "stable_background": plain brick (no shimmer at distance)
        brick = mat("school_masonry_smooth", "#b85449", 0.88)
    else:
        brick = _brick_mat("school_brick", "#c4523f", "#b14634", "#efe2da", scale=1.4)
    trim = mat("trim", "#ffffff", 0.5)
    glass = emit_mat("school_glass", "#bfe3ff", 1.1)
    frame = mat("frame", "#f4f4f4", 0.5)
    Y0, W, H = -36.0, 150.0, 24.0
    B = Batch("school")
    B.box((0, Y0 - 12.0, H / 2), (W, 24.0, H), brick)
    B.box((0, Y0 + 0.1, H + 0.6), (W + 1.0, 1.2, 1.2), trim)
    B.box((0, Y0 + 0.1, 11.8), (W, 0.6, 0.5), trim)
    for z in (6.0, 17.6):                          # the same columns on both floors, 9.8 apart (a clear wall gap
        for x in [sx * (13.0 + 9.8 * n) for sx in (-1, 1) for n in range(7)]:   # between), none by the door or sign
            B.box((x, Y0 + 0.08, z), (4.4, 0.25, 4.6), frame)
            B.box((x, Y0 + 0.2, z), (3.8, 0.1, 4.0), glass)
            B.box((x, Y0 + 0.24, z), (0.18, 0.1, 4.0), frame)
            B.box((x, Y0 + 0.5, z - 2.5), (4.8, 1.0, 0.3), trim)
    # entrance: pillars, canopy, glass doors, steps
    B.box((0, Y0 + 0.2, 4.8), (11.0, 0.4, 9.6), frame)
    for k in (-1, 1):
        B.box((k * 2.4, Y0 + 0.46, 4.3), (4.4, 0.1, 8.6), glass)   # front face 0.1 proud of the frame (was coplanar: z-fighting)
        B.box((k * 0.5, Y0 + 0.62, 4.6), (0.18, 0.1, 1.4), frame)   # door handles
        B.box((k * 6.6, Y0 + 5.0, 5.5), (1.2, 1.2, 11.0), trim)
    B.box((0, Y0 + 0.58, 4.3), (0.3, 0.1, 8.6), frame)             # middle post between the doors
    B.box((0, Y0 + 3.0, 11.2), (16.0, 7.0, 0.8), trim)
    for k in range(3):                                             # 3 real steps, the highest at the door
        B.box((0, Y0 + 1.6 + k * 1.4, 0.36 - k * 0.1), (12.0 + k * 1.0, 1.4, 0.72 - k * 0.2), concrete)
    B.box((0, Y0 + 0.3, 15.6), (20.4, 0.3, 3.4), mat("school_sign", "#1d4ed8", 0.5))   # clear of the windows
    B.build()
    text("MAPLE HILL SCHOOL", (0, Y0 + 0.5, 15.6), 1.75, "#ffffff", rot=(math.radians(90), 0, math.radians(180)))
    # grounds between the road and the school: hedges, flagpole, sign, trees, bike rack, bus
    flag = Batch("flag")
    flag.box((-22.0, -29.0, 9.0), (0.35, 0.35, 18.0), mat("pole", "#d9dde5", 0.3))
    flag.box((-20.2, -29.0, 16.4), (3.4, 0.08, 2.2), mat("flag", "#ef4444", 0.6))
    flag.box((-21.3, -29.0, 16.95), (1.2, 0.09, 1.1), mat("flag2", "#2563eb", 0.6))
    flag.box((24.0, -27.5, 2.6), (12.0, 0.6, 3.4), mat("signboard", "#14532d", 0.6))
    # sign posts: 0.5 deep inside the 0.6-deep board, so where they run up into it no faces share a plane (z-fighting)
    flag.box((19.0, -27.5, 0.8), (0.6, 0.5, 1.6), concrete)
    flag.box((29.0, -27.5, 0.8), (0.6, 0.5, 1.6), concrete)
    for k in range(6):
        flag.box((-40.0 + k * 1.4, -29.5, 1.0), (0.15, 2.4, 2.0), mat("rack", "#64748b", 0.4))
    flag.build()
    text("WELCOME BACK!", (24.0, -27.15, 3.0), 1.1, "#fde047", rot=(math.radians(90), 0, math.radians(180)))
    for x in (-62.0, -48.0, 46.0, 62.0):
        place("hedge", (x, -30.0, 0.1), yaw=0, scale=0.6)
    school_bus((58.0, -18.0, 0.06), yaw=180)            # parked bus at the curb, far right
    T = Batch("sf_trees")
    leaf, leaf2 = mat("tree_leaf", "#3fa548", 0.8), mat("tree_leaf2", "#5cc24a", 0.8)
    trunk = mat("tree_trunk", "#7a4a2c", 0.9)
    for x in (-74.0, -36.0, 38.0, 76.0):
        _round_tree(T, x, -29.0, 1.3, leaf, trunk, rng)
    # near side (+y): front lawns, trees, houses (reverse shots look this way)
    for x in (-100.0, -78.0, -56.0, -36.0, 38.0, 58.0, 80.0, 102.0):
        _round_tree(T, x + rng.uniform(-3, 3), 11.0 + rng.uniform(-1, 2), rng.uniform(1.1, 1.5),
                    rng.choice((leaf, leaf2)), trunk, rng)
    for i in range(120):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(130, 320)
        _round_tree(T, math.cos(a) * r, math.sin(a) * r, rng.uniform(1.8, 3.0), rng.choice((leaf, leaf2)), trunk, rng)
    T.build()
    for i, x in enumerate((-130.0, -75.0, -20.0, 35.0, 90.0, 145.0)):
        place(M["houses"][i % 3], (x, 82.0, 0), yaw=180, scale=1.0)
    for x in (-62.0, -36.0, 40.0, 66.0):
        place("lamp", (x, 4.4, 0.18), yaw=180, scale=0.9, occ=True)
    place("bin", (-30.0, 4.0, 0.16), occ=True)
    bs = Batch("busstop")                                 # bus stop: pole + sign + bench
    bs.box((12.0, -3.8, 4.0), (0.2, 0.2, 8.0), mat("pole2", "#94a3b8", 0.3))
    bs.box((12.0, -3.8, 7.4), (1.6, 0.1, 1.2), mat("busstop", "#facc15", 0.5))
    bs.build()
    park_bench_box((30.0, 3.9, 0.16), yaw=0)            # faces +y like the park's: SEATS "bench" yaw 0
    for x in (-40.0, 70.0):
        place("mailbox", (x, 4.2, 0.16), yaw=180, occ=True)


BUS_STEP = (12.0, 4.3 + 0.45, 1.6)   # door=True: top step (bus-local x, y, z) where someone stands "in the bus door"


def school_bus(loc=(0, 0, 0), yaw=0.0, door=False):
    """Blocky Roblox-style school bus, front toward +x at yaw 0, 38 x 8.6 x 10.5 studs. Returns the root empty.
    door=True (2026-12-14): the +y-side door stands open (a dark doorway, the two glass leaves folded
    back) with two steps sticking out of it; BUS_STEP is the top step, where a kid stands in the doorway."""
    root = bpy.data.objects.new("bus", None)
    bpy.context.scene.collection.objects.link(root)
    yel, blk = mat("bus_yellow", "#ffb81c", 0.45), mat("bus_black", "#1b1b1f", 0.5)
    glass = mat("bus_glass", "#1f3550", 0.08, emit=0.05, spec=0.9)
    white, red = mat("bus_white", "#f4f4f2", 0.5), mat("bus_red", "#e02424", 0.4)
    chrome, light = mat("bus_chrome", "#d6dbe2", 0.2), emit_mat("bus_light", "#fff2c0", 3.0)
    B = Batch("bus_body")
    L, W, H, z0 = 30.0, 8.6, 8.4, 1.6
    B.box((-2.0, 0, z0 + H / 2), (L, W, H), yel)                         # cabin
    B.box((-2.0, 0, z0 + H + 0.25), (L - 0.4, W - 0.4, 0.5), white)       # roof
    B.box((15.5, 0, z0 + 2.4), (5.0, W - 0.6, 4.8), yel)                  # hood
    B.box((18.1, 0, z0 + 1.0), (0.6, W + 0.2, 1.2), blk)                  # bumper
    B.box((-17.3, 0, z0 + 1.0), (0.6, W + 0.2, 1.2), blk)
    B.box((13.05, 0, z0 + 6.6), (0.12, W - 1.4, 3.2), glass)              # windshield
    for side in (-1, 1):
        y = side * (W / 2 + 0.03)
        for k in range(8):                                              # passenger windows
            B.box((-14.5 + k * 3.35, y, z0 + 6.4), (2.7, 0.08, 2.6), glass)
        for zz in (z0 + 4.4, z0 + 2.6, z0 + 0.9):                        # black rub rails
            B.box((-2.0, y, zz), (L, 0.1, 0.32), blk)
        if door and side > 0:                                            # open door: dark doorway + folded leaves
            B.box((12.0, y + 0.01, z0 + 3.6), (2.4, 0.1, 7.2), mat("bus_inside", "#141418", 0.9))
            B.box((12.0, y + 0.03, z0 + 7.3), (2.6, 0.12, 0.25), chrome)                  # door header
            for sx in (-1, 1):
                B.box((12.0 + sx * 1.3, y + 0.7, z0 + 3.6), (0.1, 1.3, 7.0), glass)       # leaves folded out
                B.box((12.0 + sx * 1.3, y + 0.7, z0 + 3.6), (0.16, 1.4, 0.2), chrome)
            step = mat("bus_step", "#3a3d44", 0.7)
            B.box((12.0, y + 0.45, 1.6 - 0.35), (2.4, 0.9, 0.7), step)                    # top step (z 1.6)
            B.box((12.0, y + 1.35, 0.8 - 0.37), (2.4, 0.9, 0.74), step)                   # bottom step (z 0.8)
            for zz, yy in ((1.6, y + 0.03), (0.8, y + 0.93)):
                B.box((12.0, yy, zz - 0.02), (2.4, 0.08, 0.06), mat("bus_edge", "#facc15", 0.5))   # yellow nosing
        else:
            B.box((12.0, y, z0 + 4.2), (1.6, 0.1, 6.6), glass)           # door
    B.box((-17.25, 0, z0 + 6.4), (0.1, W - 2.0, 2.6), glass)             # back window
    for side in (-1, 1):
        B.box((18.0, side * 3.2, z0 + 2.6), (0.15, 1.0, 0.8), light)      # headlights
        B.box((13.0, side * 4.0, z0 + H + 0.15), (0.5, 0.8, 0.4), red)    # roof lamps
        B.box((-17.0, side * 4.0, z0 + H + 0.15), (0.5, 0.8, 0.4), red)
    B.box((-6.0, -(W / 2 + 0.6), z0 + 5.0), (0.15, 1.2, 1.2), red)        # stop arm
    B.box((-2.0, 0, z0 - 0.3), (L + 2.0, W - 1.0, 0.6), blk)              # chassis
    for o in B.build():
        o.parent = root
    for wx in (12.5, -11.0):                                              # wheels
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.7, depth=1.2,
                                                location=(wx, side * (W / 2 - 0.3), 1.7),
                                                rotation=(math.radians(90), 0, 0))
            w = bpy.context.active_object
            w.data.materials.append(blk)
            w.parent = root
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.8, depth=1.25,
                                                location=(wx, side * (W / 2 - 0.3), 1.7),
                                                rotation=(math.radians(90), 0, 0))
            h = bpy.context.active_object
            h.data.materials.append(chrome)
            h.parent = root
    t = text("SCHOOL BUS", (14.2, 0, z0 + H - 0.4), 1.0, "#111111", rot=(math.radians(90), 0, math.radians(90)))
    t.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(yaw))
    return root


def pigeon(loc=(0, 0, 0), yaw=0.0, scale=1.0, hat=False):
    """Blocky Roblox-style pigeon, faces +y at yaw 0, ~3.3 studs tall and ~4.6 long at scale 1 (plans use ~0.35).
    Its own build, not a grey turkey (it read as one): a plump HORIZONTAL body leaning forward, a small
    head low on a short thick neck with the green/purple sheen, blue-grey wings with two black bars, a flat tail
    straight out the back with a dark tip, a dark beak with the white cere, orange eyes on the sides, short pink
    legs. Root empty (named "turkey": plan_story/shot_check treat pigeons as turkey props).
    hat (style "pigeon:hat"): a little black top hat with a teal band (samjennings975-oss's fork)."""
    root = bpy.data.objects.new("turkey", None)
    bpy.context.scene.collection.objects.link(root)
    body, belly = mat("pg_body", "#9aa3b0", 0.7), mat("pg_belly", "#aeb5c0", 0.7)
    wing, head = mat("pg_wing", "#a9b2c0", 0.7), mat("pg_head", "#5c6677", 0.7)
    dark, bar = mat("pg_dark", "#4a5160", 0.7), mat("pg_bar", "#1d2027", 0.6)
    green, purple = mat("pg_green", "#3a9d7a", 0.35), mat("pg_purple", "#7d4fa0", 0.35)   # the neck sheen
    pink, beak = mat("pg_pink", "#d9707e", 0.5), mat("pg_beak", "#34363b", 0.5)
    white, eye, blk = mat("tk_white", "#ffffff", 0.4), mat("pg_eye", "#f07a20", 0.4), mat("tk_black", "#111111", 0.4)
    B = Batch("pigeon")
    for sx in (-1, 1):
        B.box((sx * 0.35, 0.3, 0.42), (0.18, 0.18, 0.7), pink)                  # short legs
        B.box((sx * 0.35, 0.55, 0.05), (0.42, 0.6, 0.1), pink)                  # feet
    B.box((0, -0.1, 1.35), (1.7, 2.7, 1.3), body)                               # the plump body, lying long
    B.box((0, 0.95, 1.5), (1.55, 0.95, 1.45), belly)                            # puffed chest, leaning forward
    B.box((0, -1.3, 1.5), (1.25, 0.8, 0.85), body)                              # rump, down to the tail
    B.box((0, -2.05, 1.6), (1.0, 1.3, 0.22), body)                              # flat tail, straight out the back
    B.box((0, -2.75, 1.6), (1.05, 0.3, 0.24), bar)                              # its dark tip band
    for sx in (-1, 1):
        B.box((sx * 0.9, -0.3, 1.55), (0.22, 2.2, 1.0), wing)                   # folded wings
        for wy in (-0.25, -0.75):
            B.box((sx * 1.03, wy, 1.5), (0.05, 0.2, 0.85), bar)                 # the two black wing bars
        B.box((sx * 0.85, -1.55, 1.65), (0.2, 0.7, 0.75), dark)                 # dark wing tips over the rump
    B.box((0, 1.15, 2.15), (1.1, 0.95, 0.45), green)                            # short thick neck: green ...
    B.box((0, 1.2, 2.5), (1.0, 0.9, 0.3), purple)                               # ... then purple
    B.box((0, 1.35, 2.95), (0.8, 0.85, 0.7), head)                              # small head, low
    B.box((0, 1.92, 2.85), (0.22, 0.4, 0.18), beak)                             # beak
    B.box((0, 1.82, 2.98), (0.26, 0.16, 0.1), white)                            # the white cere at its base
    for sx in (-1, 1):
        B.box((sx * 0.41, 1.55, 3.02), (0.04, 0.24, 0.24), eye)                 # eyes on the sides of the head
        B.box((sx * 0.43, 1.57, 3.02), (0.03, 0.11, 0.11), blk)
    if hat:                                                                     # top hat on the small head
        B.box((0, 1.3, 3.35), (1.2, 1.2, 0.1), blk)                             # brim
        B.box((0, 1.3, 3.53), (0.78, 0.78, 0.26), mat("pg_hatband", "#22b8c4", 0.5))
        B.box((0, 1.3, 3.98), (0.76, 0.76, 0.66), blk)                          # crown
    for o in B.build():
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(yaw))
    root.scale = (scale, scale, scale)
    return root


def turkey(loc=(0, 0, 0), yaw=0.0, scale=1.0, style="turkey"):
    """Blocky Roblox-style turkey, faces +y at yaw 0, ~3.6 studs tall (a kid-sized character). Root empty.
    style "pigeon": pigeon() (its own build)."""
    if str(style).split(":")[0] == "pigeon":               # "pigeon:hat" = in a top hat
        return pigeon(loc, yaw, scale, hat="hat" in str(style).split(":")[1:])
    root = bpy.data.objects.new("turkey", None)
    bpy.context.scene.collection.objects.link(root)
    brown, dark = mat("tk_brown", "#7a4a26", 0.7), mat("tk_dark", "#4e2e16", 0.7)
    orange, red = mat("tk_orange", "#f39a1e", 0.5), mat("tk_red", "#d9262c", 0.5)
    yel, white, blk = mat("tk_yellow", "#f6c445", 0.5), mat("tk_white", "#ffffff", 0.4), mat("tk_black", "#111111", 0.4)
    B = Batch("turkey")
    B.box((0, 0, 1.75), (1.9, 2.1, 1.7), brown)                    # body
    B.box((0, 0.2, 2.5), (1.6, 1.6, 0.4), brown)
    B.box((0, 0.95, 2.75), (0.7, 0.7, 1.2), brown)                 # neck
    B.box((0, 1.1, 3.45), (0.85, 0.85, 0.8), dark)                 # head
    B.box((0, 1.65, 3.4), (0.3, 0.45, 0.25), orange)               # beak
    B.box((0, 1.6, 3.05), (0.22, 0.2, 0.55), red)                  # wattle
    for sx in (-1, 1):
        B.box((sx * 0.3, 1.5, 3.62), (0.2, 0.06, 0.2), white)      # eyes
        B.box((sx * 0.3, 1.53, 3.62), (0.1, 0.04, 0.12), blk)
        B.box((sx * 1.0, 0.0, 1.85), (0.3, 1.4, 1.1), dark)        # wings
        B.box((sx * 0.45, 0.1, 0.45), (0.22, 0.22, 0.9), orange)   # legs
        B.box((sx * 0.45, 0.35, 0.06), (0.5, 0.7, 0.12), orange)   # feet
    cols = [red, orange, yel, brown, yel, orange, red]
    for k in range(7):                                             # fan tail
        a = math.radians(-75 + k * 25)
        r_ = 1.9
        cx, cz = math.sin(a) * r_, 2.3 + math.cos(a) * r_
        for j, c in enumerate((cols[k], dark)):
            B.box((cx * (1 - 0.18 * j), -1.15 - 0.05 * j, cz - (cz - 2.3) * 0.18 * j),
                  (0.75, 0.15, 2.2 - 0.6 * j), c, yaw=0)
    for o in B.build():
        o.parent = root
    # tilt each fan feather outward
    root.location = loc
    root.rotation_euler = (0, 0, math.radians(yaw))
    root.scale = (scale, scale, scale)
    return root


def build(name, rng, lk):
    {"school_hall": school_hall, "cafeteria": cafeteria, "bedroom": bedroom, "bedroom_classic": bedroom_classic, "park": park,
     "school_front": school_front}[name](rng, lk)
