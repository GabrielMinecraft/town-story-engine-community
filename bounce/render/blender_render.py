"""Blender side of the bounce engine: renders a baked scene (JSON from core/anim.py Scene.bake) to PNG frames.

    blender -b --python bounce/render/blender_render.py -- <bake.json> <outdir> [--res 540x960] [--samples 16]
            [--frames a-b[:N] | --pick 1,40,80] [--blur 0.5] [--dof 0] [--quality auto|preview|final] [--look day|night|interior]
            [--threads N]

Uses the project's R6 avatars (assets/avatars/<name>, real Roblox meshes) through blender/rbx_import.py.
EEVEE, Standard view transform, Roblox "Future"-like look (render/sets.py LOOKS): sun with a 2 deg penumbra,
blue-violet ambient, compositor bloom + saturation/contrast grade, distance haze, auto depth of field.

--dof   0 (default) = automatic from the look: background blur by shot size (framed height at the camera
          target): wides sharp, mediums ~3 px, close-ups ~6 px by day; night 5/8.5/11 px (at 540 wide).
        >0 = fixed physical f-stop (old behaviour), <0 = off.
--quality  preview (fast, ~0.2 s/frame at 540x960) | final (more shadow rays, raytraced GI, AO). auto = final
          when the width is >= 1080 or --samples >= 32.
--look  override the set's look. bake.json may also carry "look": "<name>" or {key: value} overrides.
"""
import json
import math
import os
import random
import re
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BOUNCE = os.path.dirname(HERE)
ROOT = os.path.dirname(BOUNCE)
sys.path.insert(0, os.path.join(ROOT, "blender"))
sys.path.insert(0, HERE)
import rbx_import  # noqa: E402
import sets as bsets  # noqa: E402  (bounce/render/sets.py)

argv = sys.argv[sys.argv.index("--") + 1:]
bake_path, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


RES = [int(v) for v in opt("--res", "540x960").split("x")]
SAMPLES = int(opt("--samples", 16))
BLUR = float(opt("--blur", 0.5))
DOF = float(opt("--dof", 0))          # 0 = auto from the look, >0 fixed f-stop, <0 off
FR = opt("--frames", None)
QUALITY = opt("--quality", "auto")
THREADS = int(opt("--threads", 0))    # 0 = Blender picks (all cores); >0 fixed, for several renders side by side
if QUALITY == "auto":
    QUALITY = "final" if (RES[0] >= 1080 or SAMPLES >= 32) else "preview"
FACES = os.path.join(ROOT, "assets", "generated", "faces")

data = json.load(open(bake_path))
frames = data["frames"]
# per-joint euler order (limbs "XZY" = Roblox CFrame.Angles(raise, twist, swing)); old bakes: all "XYZ"
JOINT_ORDER = data.get("joint_order", {})
SET_NAME = data.get("set", "baseplate")
LOOK = bsets.look_for(SET_NAME, opt("--look", None) or data.get("look"))
if data.get("sun_az") is not None:     # beat "sun_az": this shot looks against the sun, so the sun moves round
    LOOK = dict(LOOK, sun=dict(LOOK["sun"], az=float(data["sun_az"])))     # (kimcm86's fork)
if data.get("mirror"):                 # "mirror": "dark": the bedrooms' mirror is empty dark glass (sets_school)
    LOOK = dict(LOOK, mirror=data["mirror"])
# plan "stable_background": true = a steadier background, for less flicker frame to frame: no haze, softer bloom,
# no fast GI, no shadow jitter, smooth school brick, cutaway walls opened for a whole shot, signs without the pop-in
# (from RollyPanda's fork, 2026-12-23)
STABLE = bool(data.get("stable_background"))
CUT_HIDES = None                  # stable_background: per-shot cutaway hides (set once the frames are known)
if STABLE:
    LOOK = dict(LOOK, haze=None, stable_background=True, bloom=min(0.24, LOOK.get("bloom", 0)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:                     # Blender 4.2-4.5 call it BLENDER_EEVEE_NEXT (tfburgosamador-spec's fork)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.fps = data["fps"]
if THREADS > 0:          # parallel segment renders each take every core by default and fight over them
    scene.render.threads_mode = "FIXED"
    scene.render.threads = THREADS
scene.frame_start, scene.frame_end = 1, len(frames)
if FR:
    FR, _step = (FR.split(":") + ["1"])[:2]      # "a-b" or "a-b:3" (every 3rd frame, for quick staging tests)
    a, b = FR.split("-")
    scene.frame_start, scene.frame_end = int(a), int(b)
    scene.frame_step = max(1, int(_step))
ee = scene.eevee
ee.taa_render_samples = SAMPLES
final = QUALITY == "final"
for attr, val in (("use_shadows", True), ("use_raytracing", final), ("shadow_ray_count", 3 if final else 1),
                  ("shadow_step_count", 12 if final else 6), ("use_fast_gi", not STABLE),
                  ("fast_gi_distance", 6.0), ("shadow_resolution_scale", 1.0 if final else 0.5),
                  ("bokeh_max_size", 60.0), ("gi_diffuse_bounces", 2)):
    try:
        setattr(ee, attr, val)
    except Exception:
        pass
try:
    ee.ray_tracing_options.resolution_scale = "2"
except Exception:
    pass
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
scene.render.use_motion_blur = BLUR > 0
if BLUR > 0:
    scene.render.motion_blur_shutter = BLUR
    try:
        ee.motion_blur_steps = 2
    except Exception:
        pass
scene.render.image_settings.file_format = "PNG"
try:
    bpy.context.preferences.system.anisotropic_filter = "FILTER_16"   # keeps the stud grid crisp to the horizon
except Exception:
    pass
scene.render.film_transparent = False

# ------------------------------------------------------------------ camera (first: billboards track it)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24.0
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
cam.rotation_mode = "QUATERNION"

# ------------------------------------------------------------------ set
SET = bsets.build(SET_NAME, scene, LOOK)
SET_LIGHTS = [l for l in bpy.data.lights if l.users]   # the set's own lamps (a beat "lightshow" dims only these)
if STABLE:
    for light in bpy.data.lights:
        if hasattr(light, "use_shadow_jitter"):
            light.use_shadow_jitter = False
for p in data.get("props", []):
    if STABLE and p.get("kind") == "sign":
        p["static_panel"] = True
    _r = bsets.prop(p, data["fps"])
    if _r is not None and p.get("kind") == "lib" and (p.get("hands") or p.get("vis")):   # clocks: hands_keys + dials
        import proplib
        proplib.key_clock(_r, p.get("hands") or [], data["fps"], p.get("vis"))
bsets.finish(LOOK)

# ------------------------------------------------------------------ actors
rigs = {}
own_faces = {}                                          # actor -> the character's own faces/ folder (build_avatar "faces")
for name, avatar in data["actors"].items():
    cdir = os.path.join(ROOT, "assets", "avatars_classic", avatar)      # real catalogue shirts/pants
    adir = cdir if os.path.isdir(cdir) and not os.environ.get("PAINTED") else os.path.join(ROOT, "assets", "avatars", avatar)
    if os.path.isdir(os.path.join(adir, "faces")):
        own_faces[name] = os.path.join(adir, "faces")
    rig = rbx_import.import_avatar(adir, name)
    rig["root"].rotation_mode = "XYZ"
    sc = data.get("scales", {}).get(name)             # plan.json "scales": drawn smaller/bigger from the feet
    if sc:
        rig["root"].scale = (sc, sc, sc)
    rigs[name] = rig
    head = rig["parts"].get("Head")                     # plan verb "bald": hair / hats / glasses = the meshes the
    rig["head_acc"] = [ob for ob in rig["collection"].objects   # avatar hangs straight off the head (the face is
                       if ob.type == "MESH" and head is not None and ob.parent is head]   # painted on it)
    for ob in rig["collection"].objects:
        if ob.type == "MESH":
            ob.visible_shadow = avatar != "shadow"      # a living shadow casts none of its own

import aura as baura  # noqa: E402  (bounce/render/aura.py: plan "aura" energy fields; nothing without the key)
baura.build(rigs, data)

# hand props (phone / camera) on the right hand, shown in their windows; belly shell for heavy characters
HELD = {}
WORN = set()         # id() of the HELD object lists that are worn (hats, wrist items): render/clip_scan.py
BELLY = {}
BELLY_ROUND = {}     # actor -> the Cast modifier that rounds a belly grown past 1.0 (see the belly shell below)


def _hand_item(kind, arm):
    import bmesh  # noqa
    def bx(name, size, loc, color, emit=0.0):
        me = bpy.data.meshes.new(name)
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(bsets.emit_mat(name, color, emit) if emit else bsets.mat(name, color, 0.35))
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.parent = arm
        ob.location = loc
        return ob
    if kind not in ("phone", "camera"):           # prop library item, gripped per core/propinfo.py
        import proplib
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
        import propinfo
        loc, rot = propinfo.grip(kind)
        root = proplib.build(kind, parent=arm)
        root.location = loc
        root.rotation_euler = tuple(math.radians(a) for a in rot)
        return [root] + [o for o in root.children_recursive if not o.hide_render]   # skip spare clock dials
    if kind == "phone":       # held at the hand, screen toward the face
        return [bx("phone", (0.55, 0.12, 0.95), (0, 0.18, -1.2), "#15161a"),
                bx("phone_screen", (0.45, 0.03, 0.8), (0, 0.11, -1.2), "#7dd3fc", 1.2),
                bx("phone_case", (0.58, 0.06, 0.98), (0, 0.26, -1.2), "#f472b6")]
    return [bx("camera_body", (1.0, 0.6, 0.65), (-0.3, 0.45, -1.15), "#2b2d33"),
            bx("camera_lens", (0.45, 0.45, 0.45), (-0.3, 0.9, -1.15), "#111111"),
            bx("camera_ring", (0.5, 0.06, 0.5), (-0.3, 1.12, -1.15), "#c0c4cc"),
            bx("camera_flash", (0.3, 0.1, 0.18), (-0.55, 0.78, -0.8), "#f8fafc", 0.6)]


for aname, items in (data.get("held") or {}).items():
    for kind, t0, t1 in items:
        left = ":left" in str(kind)                 # "saucepan:left" = held in the LEFT hand (same grip)
        arm = rigs[aname]["parts"].get("Left Arm" if left else "Right Arm")
        if arm is None:
            continue
        HELD.setdefault(aname, []).append((_hand_item(str(kind).replace(":left", ""), arm), t0, t1))


def _worn_item(kind, head):
    """A prop-library item worn on the head (a hat): sits on the top of the head mesh and moves with it. "wrist"
    items (propinfo, the wristwatch) go round the bottom of the arm passed in instead (wear z = up from the end)."""
    import proplib
    from mathutils import Vector as _V
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
    import propinfo
    info = propinfo.PROPS.get(propinfo.base(kind), {})
    bb = [_V(c) for c in head.bound_box]
    cx = (min(c.x for c in bb) + max(c.x for c in bb)) / 2
    cy = (min(c.y for c in bb) + max(c.y for c in bb)) / 2
    top = min(c.z for c in bb) if info.get("wrist") else max(c.z for c in bb)
    off = info.get("wear", (0.0, 0.0, 0.0))
    root = proplib.build(kind, parent=head)
    root.location = (cx + off[0], cy + off[1], top + off[2])
    if info.get("face"):                     # on the face (glow_eyes): the front of the head, scaled to its size
        w = max(c.x for c in bb) - min(c.x for c in bb)
        h = max(c.z for c in bb) - min(c.z for c in bb)
        root.location = (cx, max(c.y for c in bb), (min(c.z for c in bb) + max(c.z for c in bb)) / 2)
        root.scale = (min(w, 1.25), 1.0, h)
    return [root] + [o for o in root.children_recursive if not o.hide_render]       # skip spare clock dials


for aname, items in (data.get("worn") or {}).items():          # hats (plan verb "wear"); watches on the left wrist
    head = rigs[aname]["parts"].get("Head")
    if head is None:
        continue
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
    import propinfo
    for kind, t0, t1 in items:
        wrist = propinfo.PROPS.get(propinfo.base(kind), {}).get("wrist")
        part = rigs[aname]["parts"].get("Left Arm") if wrist else head
        HELD.setdefault(aname, []).append((_worn_item(kind, part or head), t0, t1))
        WORN.add(id(HELD[aname][-1][0]))

# rubbed-out limbs (plan verb "erase"): a copy of the limb that stops short, swapped in at its time
# (samjennings975-oss's fork)
ERASED = {}
for aname, cuts in (data.get("erased") or {}).items():
    for part, t0 in cuts:
        limb = rigs[aname]["parts"][part]
        me = limb.data.copy()
        zs = [v.co.z for v in me.vertices]
        cut = min(zs) + 0.42 * (max(zs) - min(zs))
        for v in me.vertices:
            v.co.z = max(v.co.z, cut)
        short = bpy.data.objects.new(limb.name + "_erased", me)
        short.parent, short.matrix_local = limb.parent, limb.matrix_local.copy()
        rigs[aname]["collection"].objects.link(short)
        ERASED.setdefault(aname, []).append((limb, short, t0))

# head flames (plan "flames", verbs flame / flicker / hat_off / hat_on; negro0935's fork): a glowing teardrop on top
# of the head, sized by the baked "flame"; "hat" 0 hides the hats so the flame sits on the hair
FLAMES = {}
HAT_WORDS = ("beanie", "hat", "cap", "helmet", "hood", "crown")


def _flame_mesh():
    import bmesh
    me = bpy.data.meshes.new("flame_drop")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    for v in bm.verts:                       # teardrop: round bottom, pointed top, base at z = 0
        z = v.co.z
        if z > 0:
            k = (1 - z) ** 1.4
            v.co.x *= k
            v.co.y *= k
            v.co.z = z * 2.4
        v.co.z += 1.0
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _flame_kit(aname, rig):
    from mathutils import Matrix as _M
    bpy.context.view_layer.update()
    head = rig["parts"].get("Head")
    if head is None:
        return
    hb = [head.matrix_world @ Vector(c) for c in head.bound_box]
    cx, cy = sum(c.x for c in hb) / 8, sum(c.y for c in hb) / 8
    hz1 = max(c.z for c in hb)
    top_all, top_bare, hats = hz1, hz1, []
    for ob in rig["collection"].objects:
        if ob.type != "MESH" or ob.parent is not head:
            continue
        z1 = max((ob.matrix_world @ Vector(c)).z for c in ob.bound_box)
        is_hat = any(w in ob.name.lower() for w in HAT_WORDS)
        if is_hat:
            hats.append(ob)
        top_all = max(top_all, z1)
        if not is_hat:
            top_bare = max(top_bare, z1)
    top_all, top_bare = min(top_all, hz1 + 1.6), min(top_bare, hz1 + 1.6)
    me = bpy.data.meshes["flame_drop"] if "flame_drop" in bpy.data.meshes else _flame_mesh()
    outer_m = bsets.emit_mat("flame_outer", "#ff4a00", 3.2, alpha=0.75)
    inner_m = bsets.emit_mat("flame_inner", "#ffd84a", 5.0)
    if not me.materials:
        me.materials.append(outer_m)
    piv = bpy.data.objects.new("%s_flamepiv" % aname, None)
    scene.collection.objects.link(piv)
    piv.parent = head
    piv.matrix_world = _M.Translation((cx, cy, top_all - 0.25))
    root = bpy.data.objects.new("%s_flame" % aname, None)
    scene.collection.objects.link(root)
    root.parent = piv
    objs = []
    for nm, m, sc, z in (("outer", outer_m, (0.48, 0.48, 0.68), 0.0), ("inner", inner_m, (0.26, 0.26, 0.4), 0.02)):
        o = bpy.data.objects.new("%s_flame_%s" % (aname, nm), me)
        scene.collection.objects.link(o)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = m
        o.parent = root
        o.location = (0, 0, z)
        o.scale = sc
        o.visible_shadow = False
        objs.append(o)
    FLAMES[aname] = dict(root=root, objs=objs, hats=hats, drop=top_all - top_bare,
                         phase=(sum(map(ord, aname)) % 97) / 9.7)


def _flame_update(name, st, vis, t_now):
    k = FLAMES[name]
    v = st.get("flame", data.get("flames") or 0.0)
    hat = st.get("hat", 1)
    for o in k["hats"]:
        o.hide_render = (not vis) or not hat
    ph = k["phase"]
    wob = 1.0 + 0.09 * math.sin(t_now * 15.0 + ph) + 0.06 * math.sin(t_now * 23.0 + 2 * ph)
    w = max(0.001, v ** 0.6) * (1.0 + 0.05 * math.sin(t_now * 19.0 + ph))
    k["root"].scale = (w, w, max(0.001, v) * wob)
    k["root"].location = (0, 0, -k["drop"] if not hat else 0.0)
    k["root"].rotation_euler = (math.radians(4 * math.sin(t_now * 11 + ph)), math.radians(5 * math.sin(t_now * 7 + ph)), 0)
    for o in k["objs"]:
        o.hide_render = (not vis) or v <= 0.02


if data.get("flames") is not None or any("flame" in st for fr in frames for st in fr["actors"].values()):
    for aname, rig in rigs.items():
        _flame_kit(aname, rig)
else:
    for aname, rig in rigs.items():           # hats can come off without flames too
        if any("hat" in fr["actors"].get(aname, {}) for fr in frames):
            _flame_kit(aname, rig)
            data.setdefault("_noflame", set()).add(aname)

# a second pair of arms (plan verb "extra_arms", core/extra_arms.py; Mauuuu111's fork)
EXTRA_ARMS = {}
for aname, rig in rigs.items():
    _st4 = [fr["actors"][aname]["extra_arms"] for fr in frames if "extra_arms" in fr["actors"].get(aname, {})]
    if _st4:
        import extra_arms_render
        EXTRA_ARMS[aname] = extra_arms_render.Kit(aname, rig, bsets, any(s["rider"] for s in _st4),
                                                  any(s["wrap"] > 0 for s in _st4),
                                                  (data.get("extra_arms_items") or {}).get(aname), _hand_item)

# plan "outfit": {"man": ["scarf:#c0392b", "boots"]}: worn all beat, hung on the body part it belongs to
# (proplib.outfit_parts; samjennings975-oss's fork)
for aname, items in (data.get("outfit") or {}).items():
    import proplib
    if aname not in rigs:
        continue
    for it in items:
        kind, _, arg = it.partition(":")
        for part, root in proplib.outfit_parts(kind, arg, rigs[aname]["parts"]):
            root.parent = rigs[aname]["parts"][part]
            for o in [root] + list(root.children_recursive):
                if o.name not in rigs[aname]["collection"].objects:
                    rigs[aname]["collection"].objects.link(o)

for aname, rig in rigs.items():
    if any("girth" in fr["actors"].get(aname, {}) for fr in frames[:: max(1, len(frames) // 40)] + frames[-1:]):
        tor = rig["parts"]["Torso"]
        shell = bpy.data.objects.new(tor.name + "_belly", tor.data)      # same mesh + shirt texture, widened
        scene.collection.objects.link(shell)
        shell.parent = rig["joints"]["Torso"]
        shell.location = tor.location
        shell.rotation_euler = tor.rotation_euler
        shell.hide_render = True
        BELLY[aname] = shell
        # `grow` past a full belly (girth 1-2): round the shell toward a ball as it swells.
        # Only added when this actor goes past 1.0, so older videos (sink bellies, <= 1.0) render exactly as before.
        if max(fr["actors"].get(aname, {}).get("girth", 0.0) for fr in frames) > 1.0:
            sub = shell.modifiers.new("belly_sub", "SUBSURF")
            sub.subdivision_type = "SIMPLE"                      # keeps the box and its shirt UVs, adds verts to bend
            sub.levels = sub.render_levels = 3
            cast = shell.modifiers.new("belly_round", "CAST")
            cast.cast_type = "SPHERE"
            cast.factor = 0.0
            cast.use_radius_as_size = False
            BELLY_ROUND[aname] = cast
        rig["collection"].objects.link(shell) if shell.name not in rig["collection"].objects else None

# promise lights (from noahchowdhury963-hue's fork): baked "orb" [mode 0 off / 1 glow / 2 black, brightness, seconds
# since the mode changed]: a glowing ball with rays and orbiting sparkles over the head (black = a churning dark ball
# with a purple rim and smoke wisps). Plan verb "orb".
ORBS = {}


def _orb_nodes(nm):
    m = bpy.data.materials.new(nm)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m["no_haze"] = True
    return m, nt, nt.nodes, nt.links


def _math(N, L, op, a, b=None, clamp=False):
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


def _radial(N, L):
    """Object-space radius r (0 at the centre, 1 at the plane edge) and angle (radians)."""
    tc = N.new("ShaderNodeTexCoord")
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(tc.outputs["Object"], ln.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    ang = _math(N, L, "ARCTAN2", sep.outputs[1], sep.outputs[0])
    return ln.outputs["Value"], ang, tc


def _falloff(N, L, r, p):
    return _math(N, L, "POWER", _math(N, L, "SUBTRACT", 1.0, r, clamp=True), p)


def _glow_mat(nm, col, additive=True, power=2.6, smoky=False):
    """Camera-facing soft glow: additive light (or a darkening smoke when additive=False)."""
    m, nt, N, L = _orb_nodes(nm)
    r, ang, tc = _radial(N, L)
    fall = _falloff(N, L, r, power)
    if smoky:                                    # churning smoke: 4D noise breaks the disc up
        noi = N.new("ShaderNodeTexNoise")
        noi.noise_dimensions = "4D"
        noi.inputs["Scale"].default_value = 2.2
        noi.inputs["Detail"].default_value = 5.0
        L.new(tc.outputs["Object"], noi.inputs["Vector"])
        m["noise"] = noi.name
        fall = _math(N, L, "MULTIPLY", fall, _math(N, L, "MULTIPLY", _math(N, L, "POWER", noi.outputs["Fac"], 1.5), 2.4))
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = bsets.hexcol(col)
    tr = N.new("ShaderNodeBsdfTransparent")
    gain = _math(N, L, "MULTIPLY", fall, 1.0)
    gain_node = gain.node
    if additive:
        L.new(gain, em.inputs["Strength"])
        add = N.new("ShaderNodeAddShader")
        L.new(tr.outputs[0], add.inputs[0])
        L.new(em.outputs[0], add.inputs[1])
        L.new(add.outputs[0], out.inputs["Surface"])
    else:
        em.inputs["Strength"].default_value = 1.0
        mix = N.new("ShaderNodeMixShader")
        L.new(_math(N, L, "MINIMUM", gain, 0.92), mix.inputs[0])
        L.new(tr.outputs[0], mix.inputs[1])
        L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
    return m, em, gain_node


def _ray_mat(nm, col, n_rays):
    """Soft light rays (n_rays spokes) fading out from the centre; 'phase' turns them."""
    m, nt, N, L = _orb_nodes(nm)
    r, ang, _ = _radial(N, L)
    ph = N.new("ShaderNodeValue")
    a = _math(N, L, "ADD", _math(N, L, "MULTIPLY", ang, float(n_rays)), ph.outputs[0])
    a2 = _math(N, L, "ADD", _math(N, L, "MULTIPLY", ang, float(n_rays + 3)), _math(N, L, "MULTIPLY", ph.outputs[0], -1.7))
    s1 = _math(N, L, "POWER", _math(N, L, "ADD", 0.5, _math(N, L, "MULTIPLY", _math(N, L, "SINE", a), 0.5)), 7.0)
    s2 = _math(N, L, "POWER", _math(N, L, "ADD", 0.5, _math(N, L, "MULTIPLY", _math(N, L, "SINE", a2), 0.5)), 11.0)
    rays = _math(N, L, "ADD", s1, _math(N, L, "MULTIPLY", s2, 0.6))
    fall = _falloff(N, L, r, 1.8)
    inner = _math(N, L, "MINIMUM", _math(N, L, "MULTIPLY", r, 4.0), 1.0)      # no rays inside the ball
    v = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", rays, fall), inner)
    gain = _math(N, L, "MULTIPLY", v, 1.0)
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = bsets.hexcol(col)
    L.new(gain, em.inputs["Strength"])
    tr = N.new("ShaderNodeBsdfTransparent")
    add = N.new("ShaderNodeAddShader")
    L.new(tr.outputs[0], add.inputs[0])
    L.new(em.outputs[0], add.inputs[1])
    L.new(add.outputs[0], out.inputs["Surface"])
    return m, em, gain.node, ph


def _ball_mat(nm):
    """The ball itself: swirling 4D noise inside, bright fresnel rim; colours / strength set per frame."""
    m, nt, N, L = _orb_nodes(nm)
    tc = N.new("ShaderNodeTexCoord")
    noi = N.new("ShaderNodeTexNoise")
    noi.noise_dimensions = "4D"
    noi.inputs["Scale"].default_value = 2.6
    noi.inputs["Detail"].default_value = 4.0
    L.new(tc.outputs["Object"], noi.inputs["Vector"])
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = N.new("ShaderNodeMix")
    ramp.data_type = "RGBA"
    swirl = _math(N, L, "POWER", noi.outputs["Fac"], 2.2)
    edge = lw.outputs["Facing"]
    mixf = _math(N, L, "MINIMUM", _math(N, L, "ADD", _math(N, L, "MULTIPLY", edge, 0.8),
                                       _math(N, L, "MULTIPLY", swirl, 0.9)), 1.0)
    L.new(mixf, next(s for s in ramp.inputs if s.identifier == 'Factor_Float'))
    em = N.new("ShaderNodeEmission")
    L.new(next(s for s in ramp.outputs if s.identifier == 'Result_Color'), em.inputs["Color"])
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 1.0
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(mix.outputs[0], out.inputs["Surface"])
    return m, dict(em=em, a=next(s for s in ramp.inputs if s.identifier == 'A_Color'), b=next(s for s in ramp.inputs if s.identifier == 'B_Color'), noise=noi, mix=mix)


def _orb_obj(nm, mesh_op, mat, parent, billboard=False, **kw):
    mesh_op(**kw)
    o = bpy.context.active_object
    o.name = nm
    if mesh_op is not bpy.ops.mesh.primitive_plane_add:
        bpy.ops.object.shade_smooth()
    for c in list(o.users_collection):
        c.objects.unlink(o)
    scene.collection.objects.link(o)
    o.data.materials.append(mat)
    o.parent = parent
    o.location = (0, 0, 0)
    o.visible_shadow = False
    try:
        o.visible_diffuse = o.visible_glossy = False
    except Exception:
        pass
    o.hide_render = True
    if billboard:
        c = o.constraints.new("TRACK_TO")
        c.target = cam
        c.track_axis = "TRACK_Z"
        c.up_axis = "UP_Y"
    return o


def _orb_kit(aname, rig):
    joint = rig["joints"]["Head"]
    piv = bpy.data.objects.new("%s_orbpiv" % aname, None)
    scene.collection.objects.link(piv)
    piv.parent = joint
    piv.location = (0, 0, 2.45)
    sph, ico, pln = bpy.ops.mesh.primitive_uv_sphere_add, bpy.ops.mesh.primitive_ico_sphere_add, bpy.ops.mesh.primitive_plane_add
    k = {}
    m, k["ball"] = _ball_mat("%s_orb_ball" % aname)
    k["ball_o"] = _orb_obj("%s_orb_ball" % aname, sph, m, piv, segments=40, ring_count=24, radius=0.38)
    mc = bsets.emit_mat("%s_orb_core" % aname, "#fffdf2", 14.0)
    k["core_m"] = mc
    k["core_o"] = _orb_obj("%s_orb_core" % aname, sph, mc, piv, segments=24, ring_count=14, radius=0.17)
    m, k["glow_em"], k["glow_g"] = _glow_mat("%s_orb_glow" % aname, "#ffc24a")
    k["glow_o"] = _orb_obj("%s_orb_glow" % aname, pln, m, piv, billboard=True, size=2.0)
    m, k["rays_em"], k["rays_g"], k["rays_ph"] = _ray_mat("%s_orb_rays" % aname, "#ffe08a", 8)
    k["rays_o"] = _orb_obj("%s_orb_rays" % aname, pln, m, piv, billboard=True, size=2.0)
    m, k["smoke_em"], k["smoke_g"] = _glow_mat("%s_orb_smoke" % aname, "#0a0612", additive=False, power=1.1, smoky=True)
    k["smoke_o"] = _orb_obj("%s_orb_smoke" % aname, pln, m, piv, billboard=True, size=2.0)
    m, k["rim_em"], k["rim_g"] = _glow_mat("%s_orb_rim" % aname, "#7a3cff")
    k["rim_o"] = _orb_obj("%s_orb_rim" % aname, pln, m, piv, billboard=True, size=2.0)
    # sparkles (glow) / wisps (black): tiny bits on tilted orbits
    k["bits"] = []
    rng = random.Random(sum(map(ord, aname)) * 31)
    for j in range(9):
        mb = bsets.emit_mat("%s_orb_bit%d" % (aname, j), "#fff6c8", 22.0)
        o = _orb_obj("%s_orb_bit%d" % (aname, j), ico, mb, piv, subdivisions=1, radius=0.045)
        k["bits"].append(dict(o=o, m=mb, r=rng.uniform(0.55, 0.95), sp=rng.uniform(0.35, 0.8) * rng.choice((-1, 1)),
                              ph=rng.uniform(0, 6.283), tilt=rng.uniform(-0.9, 0.9), tw=rng.uniform(3.0, 7.0),
                              rise=rng.uniform(0.0, 1.0)))
    ld = bpy.data.lights.new("%s_orblight" % aname, "POINT")
    ld.color = (1.0, 0.8, 0.45)
    ld.energy = 0.0
    ld.shadow_soft_size = 0.4
    try:
        ld.use_shadow = False
    except Exception:
        pass
    lo = bpy.data.objects.new("%s_orblight" % aname, ld)
    scene.collection.objects.link(lo)
    lo.parent = piv
    k.update(piv=piv, lamp=lo)
    return k


def _emit_strength(mat, v, col=None):
    for n in mat.node_tree.nodes:
        if n.type == "EMISSION":
            n.inputs["Strength"].default_value = v
            if col:
                n.inputs["Color"].default_value = bsets.hexcol(col)


_probe = frames[:: max(1, len(frames) // 60)] + frames[-1:]
for aname, rig in rigs.items():
    if any("orb" in fr["actors"].get(aname, {}) for fr in _probe):
        ORBS[aname] = _orb_kit(aname, rig)


# fire on a person (fire kit, noahchowdhury963-hue's fork): baked "fire" [mode, size k, seconds since the mode changed]
# modes 0 off, 1 orange flame in the right hand, 2 blue flame in the hand, 3 orange body on fire, 4 blue body fire
FIRES = {}


def _follow_empty(nm, target, off):
    e = bpy.data.objects.new(nm, None)
    scene.collection.objects.link(e)
    c = e.constraints.new("COPY_LOCATION")
    c.target = target
    c.use_offset = True
    e.location = off
    return e


def _fire_kit(aname, rig):
    import proplib as pl
    fist = bpy.data.objects.new("%s_fist" % aname, None)
    scene.collection.objects.link(fist)
    fist.parent = rig["joints"]["Right Arm"]
    fist.location = (0, 0, -2.05)
    hand = _follow_empty("%s_handfire" % aname, fist, (0, 0, 0.1))
    body = _follow_empty("%s_bodyfire" % aname, rig["joints"]["Torso"], (0, 0, 0))
    k = dict(hand=hand, body=body, sets={})
    for col in ("orange", "blue"):
        hp = [pl.flame_plane("%s_hf_%s%d" % (aname, col, i), pl.flame_material(col, seed=s), hand, (0, 0, 0), w, h)
              for i, (s, w, h) in enumerate(((0.0, 1.1, 1.9), (5.3, 0.7, 1.3)))]
        bp = [pl.flame_plane("%s_bf_%s%d" % (aname, col, i), pl.flame_material(col, seed=s, gain=4.5), body, (x, y - 1.8, z), w, h)
              for i, (x, y, z, s, w, h) in enumerate(((-2.0, -0.6, -3.4, 0.0, 4.4, 10.0), (2.0, -0.6, -3.4, 3.1, 4.4, 10.0),
                                                        (0.0, -1.4, -3.4, 7.7, 6.5, 14.0), (-1.1, -1.0, 0.3, 12.4, 3.2, 7.0),
                                                        (1.1, -1.0, 0.4, 3.1, 3.2, 6.5), (-2.6, 0.2, -1.0, 5.3, 2.4, 5.5),
                                                        (2.6, 0.2, -1.0, 9.1, 2.4, 5.5), (-0.7, 0.9, -3.4, 2.2, 1.8, 3.6),
                                                        (0.8, 0.9, -3.4, 6.6, 1.8, 3.4)))]
        bp.append(pl.flame_plane("%s_bg_%s" % (aname, col), pl.glow_material(col, 1.1), body, (0, -1.6, -6.0), 13.0, 13.0))
        hp.append(pl.flame_plane("%s_hg_%s" % (aname, col), pl.glow_material(col, 1.6), hand, (0, -0.3, -0.9), 2.6, 2.6))
        k["sets"][col] = dict(hand=hp, body=bp)
    ld = bpy.data.lights.new("%s_firelight" % aname, "POINT")
    ld.energy = 0.0
    ld.shadow_soft_size = 0.5
    lo = bpy.data.objects.new("%s_firelight" % aname, ld)
    scene.collection.objects.link(lo)
    k["lamp"] = lo
    return k


for aname, rig in rigs.items():
    if any("fire" in fr["actors"].get(aname, {}) for fr in _probe):
        FIRES[aname] = _fire_kit(aname, rig)


def _fire_update(name, st, vis, t_now):
    F = FIRES[name]
    mode, kv, since = st.get("fire", [0, 0.0, 99.0])
    pop = min(1.0, since / 0.25) if since < 99 else 1.0
    pop = max(pop, 0.02)
    k = max(0.05, kv)
    for col in ("orange", "blue"):
        on_hand = vis and ((mode == 1 and col == "orange") or (mode == 2 and col == "blue"))
        on_body = vis and ((mode == 3 and col == "orange") or (mode == 4 and col == "blue"))
        for o in F["sets"][col]["hand"]:
            o.hide_render = not on_hand
        for o in F["sets"][col]["body"]:
            o.hide_render = not on_body
    breath = 1.0 + 0.08 * math.sin(t_now * 9.0) + 0.05 * math.sin(t_now * 23.0)
    lamp = F["lamp"]
    lamp.data.energy = 0.0
    if mode in (1, 2):
        s = k * pop * breath
        F["hand"].scale = (s, s, s)
        lamp.location = F["hand"].matrix_world.translation
        lamp.data.color = (1.0, 0.55, 0.2) if mode == 1 else (0.3, 0.6, 1.0)
        lamp.data.energy = 140.0 * k * k * pop
    elif mode in (3, 4):
        s = k * pop * breath
        F["body"].scale = (s, s, s)
        lamp.location = F["body"].matrix_world.translation
        lamp.data.color = (1.0, 0.5, 0.15) if mode == 3 else (0.3, 0.55, 1.0)
        lamp.data.energy = 2600.0 * k * pop


def _orb_update(name, st, vis, t_now):
    O = ORBS[name]
    mode, kv, since = st.get("orb", [0, 0.0, 99.0])
    show = vis and mode in (1, 2)
    glow, black = show and mode == 1, show and mode == 2
    for key, on in (("ball_o", show), ("core_o", glow), ("glow_o", glow), ("rays_o", glow),
                    ("smoke_o", black), ("rim_o", black)):
        O[key].hide_render = not on
    for b in O["bits"]:
        b["o"].hide_render = not show
    O["lamp"].data.energy = 0.0
    if not show:
        return
    u = min(1.0, since / 0.32)                                 # pop in: overshoot then settle
    pop = 1.0 if since >= 0.32 else (math.sin(u * math.pi * 0.5) * 1.18 if u < 0.8 else 1.18 - 0.18 * (u - 0.8) / 0.2)
    pop = max(pop, 0.02)
    O["piv"].location = (0, 0, 2.45 + 0.09 * math.sin(t_now * 2 * math.pi / 1.7))
    k = max(0.0, kv)
    breath = 1.0 + 0.06 * math.sin(t_now * 2 * math.pi / 1.3) + 0.025 * math.sin(t_now * 17.0)
    B = O["ball"]
    B["noise"].inputs["W"].default_value = t_now * (0.55 if glow else 0.9)
    if glow:
        B["a"].default_value = bsets.hexcol("#ffae2e")
        B["b"].default_value = bsets.hexcol("#fff6d2")
        B["em"].inputs["Strength"].default_value = (3.2 + 0.7 * k) * breath
        B["mix"].inputs[0].default_value = 0.82
        O["ball_o"].scale = (pop * (0.9 + 0.1 * min(k, 3.0)),) * 3
        _emit_strength(O["core_m"], (16.0 + 4.0 * k) * breath)
        O["core_o"].scale = (pop * breath,) * 3
        g = min(2.5, 1.25 * (1.0 + 0.2 * k ** 0.75)) * pop
        O["glow_o"].scale = (g, g, g)
        O["glow_g"].inputs[1].default_value = (1.5 + 0.35 * k) * breath
        rr = min(3.3, 2.0 * (1.0 + 0.13 * k ** 0.8)) * pop
        O["rays_o"].scale = (rr, rr, rr)
        O["rays_g"].inputs[1].default_value = (0.8 + 0.3 * k) * (0.85 + 0.15 * math.sin(t_now * 5.3))
        O["rays_ph"].outputs[0].default_value = t_now * 0.45
        O["lamp"].data.color = (1.0, 0.8, 0.45)
        O["lamp"].data.energy = 48.0 * max(k, 0.3) ** 0.6 * pop * breath
    else:                                                      # black: churning dark ball, purple edge, smoke
        B["a"].default_value = bsets.hexcol("#040208")
        B["b"].default_value = bsets.hexcol("#2c0f5c")
        B["em"].inputs["Strength"].default_value = 1.2 + 0.3 * math.sin(t_now * 3.1)
        B["mix"].inputs[0].default_value = 1.0
        O["ball_o"].scale = (pop * (1.05 + 0.04 * math.sin(t_now * 7.0)),) * 3
        s = 1.35 * pop * (1.0 + 0.05 * math.sin(t_now * 2.3))
        O["smoke_o"].scale = (s, s, s)
        O["smoke_g"].inputs[1].default_value = 2.6
        sm = O["smoke_o"].active_material
        sm.node_tree.nodes[sm["noise"]].inputs["W"].default_value = t_now * 0.7
        rm = 1.25 * pop
        O["rim_o"].scale = (rm, rm, rm)
        O["rim_g"].inputs[1].default_value = 2.4 + 0.6 * math.sin(t_now * 4.0)
        O["lamp"].data.color = (0.55, 0.3, 1.0)
        O["lamp"].data.energy = 7.0 * pop
    for b in O["bits"]:
        if glow:
            a = b["ph"] + b["sp"] * t_now * 2 * math.pi
            r = b["r"] * pop * (1.0 + 0.08 * min(k, 4.0))
            x, y = r * math.cos(a), r * math.sin(a)
            b["o"].location = (x, y * math.cos(b["tilt"]), y * math.sin(b["tilt"]) + 0.05 * math.sin(t_now * 3 + b["ph"]))
            tw = abs(math.sin(t_now * b["tw"] + b["ph"])) ** 3
            b["o"].scale = (0.35 + 1.0 * tw,) * 3
            _emit_strength(b["m"], 10.0 + 30.0 * tw, "#fff6c8")
        else:                                                  # wisps drift up around the ball and fade
            a = b["ph"] + 0.35 * b["sp"] * t_now * 2 * math.pi
            cyc = (t_now * 0.45 + b["rise"]) % 1.0
            r = (0.45 + 0.35 * cyc) * pop
            b["o"].location = (r * math.cos(a), r * math.sin(a), -0.2 + 0.9 * cyc)
            b["o"].scale = (0.9 * (1.0 - cyc) + 0.15,) * 3
            _emit_strength(b["m"], 4.0 * (1.0 - cyc), "#6a30d8")


# cooties bug kit (baked "bug" 0..3): green spots climb the body (0-1), antennae pop out (2), wings flap (3)
BUGS = {}


def _bug_kit(aname, rig):
    import bmesh
    import random as _r
    from mathutils import Vector as _V
    rng = _r.Random(sum(map(ord, aname)) * 7919)
    spot_m = bsets.mat("cootie_spot", "#5fd13f", 0.45)
    dark_m = bsets.mat("cootie_spot_dk", "#3c9a2a", 0.5)
    me = bpy.data.meshes.new("cootie_spot")                         # one shared flattened-sphere mesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(spot_m)
    spots = []
    plan = [("Left Arm", 0.00, 0.40, 8), ("Torso", 0.25, 0.70, 10), ("Right Arm", 0.40, 0.80, 7),
            ("Left Leg", 0.50, 0.85, 5), ("Right Leg", 0.55, 0.90, 5), ("Head", 0.70, 1.00, 6)]
    for part, u0, u1, n in plan:
        ob = rig["parts"].get(part)
        if ob is None:
            continue
        bb = [_V(c) for c in ob.bound_box]
        lo = _V((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
        hi = _V((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
        for k in range(n):
            fz = (k + rng.uniform(0.1, 0.9)) / n                    # bottom -> top, so they "climb"
            if part == "Head":
                fz = 0.25 + 0.5 * fz
            z = lo.z + (hi.z - lo.z) * (0.06 + 0.88 * fz)
            face = rng.choice(("front", "front", "left", "right", "back")) if part != "Head" else rng.choice(("left", "right", "back", "front_side"))
            fx, fy = rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)
            x = lo.x + (hi.x - lo.x) * fx
            y = lo.y + (hi.y - lo.y) * fy
            r = rng.uniform(0.11, 0.2) * (0.8 if part == "Head" else 1.0)
            sc = [r, r, r]
            if face in ("front", "front_side"):
                y, sc[1] = hi.y + 0.01, r * 0.3
                if face == "front_side":
                    x = lo.x + (hi.x - lo.x) * rng.choice((0.12, 0.88))
            elif face == "back":
                y, sc[1] = lo.y - 0.01, r * 0.3
            elif face == "left":
                x, sc[0] = lo.x - 0.01, r * 0.3
            else:
                x, sc[0] = hi.x + 0.01, r * 0.3
            s = bpy.data.objects.new("%s_spot" % aname, me)
            s.data = me
            scene.collection.objects.link(s)
            s.parent = ob
            s.location = (x, y, z)
            s.scale = sc
            if rng.random() < 0.3:                                  # a few darker spots (per-object material)
                s.material_slots[0].link = "OBJECT"
                s.material_slots[0].material = dark_m
            s.hide_render = True
            spots.append((s, u0 + (u1 - u0) * fz))
    head = rig["parts"].get("Head")
    ant = []
    if head is not None:
        bb = [_V(c) for c in head.bound_box]
        top = max(c.z for c in bb)
        cy = (min(c.y for c in bb) + max(c.y for c in bb)) / 2
        stem_m, tip_m = bsets.mat("cootie_ant", "#1f2937", 0.5), bsets.mat("cootie_tip", "#5fd13f", 0.4)
        for sx in (-1, 1):
            piv = bpy.data.objects.new("%s_antpiv" % aname, None)
            scene.collection.objects.link(piv)
            piv.parent = head
            piv.location = (sx * 0.35, cy + 0.1, top - 0.15)
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 22), 0)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=1.5, location=(0, 0, 0.75))
            st = bpy.context.active_object
            st.data.materials.append(stem_m)
            st.parent = piv
            st.location = (0, 0, 0.75)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.2, location=(0, 0, 1.55))
            tp = bpy.context.active_object
            tp.data.materials.append(tip_m)
            tp.parent = piv
            tp.location = (0, 0, 1.55)
            for o in (st, tp):
                o.hide_render = True
            ant.append((piv, [st, tp]))
    tor = rig["parts"].get("Torso")
    wings = []
    if tor is not None:
        bb = [_V(c) for c in tor.bound_box]
        back = min(c.y for c in bb)
        ztop = max(c.z for c in bb)
        wing_m = bsets.emit_mat("cootie_wing", "#d9f7ff", 0.35)
        vein_m = bsets.mat("cootie_vein", "#7dd3fc", 0.4)
        for sx in (-1, 1):
            piv = bpy.data.objects.new("%s_wingpiv" % aname, None)
            scene.collection.objects.link(piv)
            piv.parent = tor
            piv.location = (sx * 0.25, back - 0.15, ztop - 0.35)
            parts = []
            for j, (L, Wd, dz) in enumerate(((2.6, 1.3, 0.35), (1.9, 0.9, -0.75))):   # big upper + small lower wing
                bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.5)   # oval wing
                w = bpy.context.active_object
                bpy.ops.object.shade_smooth()
                w.scale = (L, 0.05, Wd)
                w.location = (sx * (L / 2 + 0.1), 0, dz)
                w.rotation_euler = (0, math.radians(sx * (-18 if j == 0 else 15)), 0)
                w.data.materials.append(wing_m)
                w.parent = piv
                bpy.ops.mesh.primitive_cube_add(size=1.0)
                v = bpy.context.active_object
                v.scale = (L * 0.9, 0.07, 0.07)
                v.location = w.location
                v.rotation_euler = w.rotation_euler
                v.data.materials.append(vein_m)
                v.parent = piv
                parts += [w, v]
            for o in parts:
                o.hide_render = True
            wings.append((piv, parts, sx))
    BUGS[aname] = dict(spots=spots, ant=ant, wings=wings)


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("bug", 0) > 0 for fr in frames):
        _bug_kit(aname, rig)


# body kit (ported from deividolivera219-tech's fork, 2026-12-22): baked "buff" (-1 skinny .. 0 .. 1+ muscly giant),
# "pants" (1 = shorts at the ankles, boxers on show), "abs" (six-pack), "balloons" (n balloons under the shirt).
# Only built for actors whose frames carry one of these keys, so other videos render exactly as before.
BODY = {}
BODY_KEYS = ("buff", "pants", "abs", "balloons")


def _hex(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(1, v)) * 255) for v in c[:3])


def _body_kit(aname, rig):
    import bmesh
    parts, joints = rig["parts"], rig["joints"]
    tor = parts["Torso"]
    kit = dict(orig={}, shell=None, bis=[], boxers=None, piles=[], abs=[], balloons=[], skin=None, legmat={},
               base=float(data.get("scales", {}).get(aname) or 1.0))      # plan "scales": buff scales on top of it
    joints_set = set(joints.values())
    kit["tacc"] = [(ob, ob.scale.copy(), ob.location.copy()) for ob in tor.children        # 3D clothes on the torso
                   if ob.type == "MESH" and ob not in joints_set]
    for pn in ("Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        if pn in parts:
            kit["orig"][pn] = (joints[pn].location.copy(), parts[pn].location.copy(), parts[pn].scale.copy())
    shell = bpy.data.objects.new(tor.name + "_buff", tor.data)          # same mesh + shirt, scaled per frame
    scene.collection.objects.link(shell)
    shell.parent = joints["Torso"]
    shell.location = tor.location
    shell.rotation_euler = tor.rotation_euler
    shell.hide_render = True
    kit["shell"] = shell
    for pn in ("Left Arm", "Right Arm"):                                # biceps: a short fat copy of the upper arm
        if pn in parts:
            b = bpy.data.objects.new(parts[pn].name + "_bicep", parts[pn].data)
            scene.collection.objects.link(b)
            b.parent = joints[pn]
            b.hide_render = True
            kit["bis"].append((pn, b))
    skin = rig["data"].get("parts", {}).get("Head", {}).get("color", [0.96, 0.8, 0.69])
    kit["skin"] = bsets.mat(aname + "_legskin", _hex(skin), 0.6)
    dark = bsets.mat(aname + "_abs", _hex([v * 0.8 for v in skin]), 0.55)

    def box(name, size, color_mat, parent, loc):
        me = bpy.data.meshes.new(name)
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(color_mat)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.parent = parent
        ob.location = loc
        bev = ob.modifiers.new("bevel", "BEVEL")
        bev.width = min(size) * 0.25
        bev.segments = 2
        ob.hide_render = True
        return ob
    # boxers (white with a red waistband) around the hips; denim piles at the ankles
    kit["boxers"] = [box(aname + "_boxers", (1.0, 1.0, 1.0), bsets.mat("boxers_white", "#f4f4f5", 0.6), tor, (0, 0, -1.3)),
                     box(aname + "_band", (1.0, 1.0, 1.0), bsets.mat("boxers_band", "#dc2626", 0.5), tor, (0, 0, -1.02))]
    denim = bsets.mat("pants_pile", "#34548a", 0.8)
    for pn in ("Left Leg", "Right Leg"):
        if pn in parts:
            kit["piles"].append((pn, box(aname + "_pile", (1.0, 1.0, 1.0), denim, parts[pn], (0, 0, -0.75))))
    for r in range(3):                                                   # six-pack on the front of the torso
        for c in (-1, 1):
            kit["abs"].append(box(aname + "_ab", (0.42, 0.08, 0.36), dark, shell, (c * 0.24, 0.52, -0.55 + 0.42 * r)))
    pal = ("#ef4444", "#3b82f6", "#facc15", "#22c55e", "#ec4899", "#f97316", "#a855f7", "#06b6d4")
    spots = [(0.0, 0.75, -0.2, 0.62), (-0.62, 0.55, 0.35, 0.5), (0.62, 0.6, 0.3, 0.52), (-0.2, 0.7, 0.75, 0.45),
             (0.35, 0.72, -0.75, 0.48), (-0.55, 0.62, -0.6, 0.46), (0.75, 0.15, -0.1, 0.45), (-0.78, 0.1, 0.0, 0.45)]
    for k, (x, y, z, r) in enumerate(spots):
        me = bpy.data.meshes.new(aname + "_balloon")
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=r)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(bsets.mat("balloon_%d" % k, pal[k % len(pal)], 0.25))
        ob = bpy.data.objects.new(aname + "_balloon", me)
        scene.collection.objects.link(ob)
        ob.parent = tor
        ob.location = (x, y, z)
        ob.scale = (1.0, 0.8, 1.1)
        ob.hide_render = True
        kit["balloons"].append(ob)
    for pn in ("Left Leg", "Right Leg"):
        if pn in parts and parts[pn].material_slots:
            kit["legmat"][pn] = parts[pn].material_slots[0].material
    BODY[aname] = kit


def _body_update(aname, st, vis):
    kit, rig = BODY[aname], rigs[aname]
    parts, joints = rig["parts"], rig["joints"]
    b = st.get("buff", 0.0)
    if b >= 0:
        wx, wy, ta, tl, s = 1 + 0.5 * b, 1 + 0.5 * b, 1 + 0.45 * b, 1 + 0.35 * b, 1 + 0.22 * b
    else:
        k = min(1.0, -b)
        wx, wy, ta, tl, s = 1 - 0.6 * k, 1 - 0.55 * k, 1 - 0.68 * k, 1 - 0.66 * k, 1 + 0.05 * k
    changed = abs(b) > 0.01
    s *= kit["base"]
    rig["root"].scale = (s, s, s)
    tor = parts["Torso"]
    tor.hide_render = (not vis) or changed
    kit["shell"].hide_render = (not vis) or not changed
    kit["shell"].scale = (wx, wy, 1.0)
    for ob, s0, l0 in kit["tacc"]:
        ob.scale = (s0.x * wx, s0.y * wy, s0.z)
        ob.location = (l0.x * wx, l0.y * wy, l0.z)
    for pn, (jl, pl, ps) in kit["orig"].items():
        sg = 1 if jl.x >= 0 else -1
        if "Arm" in pn:
            joints[pn].location = (sg * (wx + (0.22 * min(1.0, -b) if b < 0 else 0.0)), jl.y, jl.z)
            la = 1 + 0.12 * max(0.0, b)                                 # a bit longer when buff
            parts[pn].location = (sg * ta / 2, pl.y, pl.z * la)
            parts[pn].scale = (ta, ta, la)
        else:
            lx = sg * (tl / 2 if b > 0 else 0.5 * wx)
            joints[pn].location = (lx, jl.y, jl.z)
            parts[pn].location = (0.0, pl.y, pl.z)
            parts[pn].scale = (tl, tl, 1.0)
    for pn, bi in kit["bis"]:
        show = vis and b > 0.15
        bi.hide_render = not show
        if show:
            g = min(1.0, b)
            sg = 1 if kit["orig"][pn][0].x >= 0 else -1
            bi.location = (sg * ta / 2, 0.22 * g, kit["orig"][pn][1].z + 0.2)
            bi.scale = (ta * (1 + 0.12 * g), ta * (1 + 0.5 * g), 0.5)
    pants = vis and st.get("pants", 0.0) > 0.5
    lw = max(abs(joints["Left Leg"].location.x), abs(joints["Right Leg"].location.x)) * 2 + tl if "Left Leg" in joints else 2
    bx, band = kit["boxers"]
    for ob, h, z in ((bx, 0.62, -1.3), (band, 0.18, -1.02)):
        ob.hide_render = not pants
        ob.scale = (max(lw, 2 * wx) + 0.12, wy + 0.12, h)
        ob.location = (0, 0, z)
    for pn, ob in kit["piles"]:
        ob.hide_render = not pants
        ob.scale = ((tl + 0.35) / tl, (tl + 0.35) / tl, 0.42)
    for pn, m in kit["legmat"].items():
        slot = parts[pn].material_slots[0]
        if pants:
            slot.link = "OBJECT"
            slot.material = kit["skin"]
        else:
            slot.link = "DATA"
    ab = vis and st.get("abs", 0.0) > 0.5
    for ob in kit["abs"]:
        ob.hide_render = not ab
    nb = int(round(st.get("balloons", 0.0))) if vis else 0
    for k, ob in enumerate(kit["balloons"]):
        ob.hide_render = k >= nb


for aname, rig in rigs.items():
    if any(any(k in fr["actors"].get(aname, {}) for k in BODY_KEYS) for fr in frames):
        _body_kit(aname, rig)


def _bug_update(name, st, vis, t_now):
    k = BUGS[name]
    g = st.get("bug", 0.0)
    for s, thr in k["spots"]:
        s.hide_render = (not vis) or min(g, 1.0) < thr + 1e-3 or g <= 0.0
    a = max(0.0, min(1.0, (g - 1.4) / 0.5))                          # antennae grow out (with a little overshoot)
    for piv, objs in k["ant"]:
        sc = a * (1.0 + 0.25 * math.sin(math.pi * a)) if a < 1 else 1.0
        piv.scale = (1.0, 1.0, max(0.001, sc))
        for o in objs:
            o.hide_render = (not vis) or a <= 0.02
    w = max(0.0, min(1.0, (g - 2.4) / 0.5))
    for piv, objs, sx in k["wings"]:
        flap = 28.0 * math.sin(t_now * 2 * math.pi * 7.0)              # buzz
        piv.rotation_euler = (0, math.radians(sx * flap), math.radians(sx * 35))
        piv.scale = (max(0.001, w), 1.0, max(0.001, w))
        for o in objs:
            o.hide_render = (not vis) or w <= 0.02


# 2026-12-12: baked "stone" 0..1 turns a person to gray stone from the feet up (legs 0-0.4,
# torso + arms 0.4-0.75, head + hair/hats 0.75-1). Each body material gets an object-linked copy whose base colour is
# mixed toward a stone grey (the original's brightness, so clothes and the face still read) below a level in the
# part's own height that the frame handler moves.
STONE = {}
STONE_RANGES = {"Left Leg": (0.0, 0.4), "Right Leg": (0.0, 0.4), "Torso": (0.4, 0.75), "Left Arm": (0.45, 0.75),
                "Right Arm": (0.45, 0.75), "Head": (0.75, 1.0)}


def _stone_material(m, lo, hi, ice=False):
    m2 = m.copy()
    nt = m2.node_tree
    P = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if P is None:
        return m2, None
    N, L = nt.nodes, nt.links.new
    base = P.inputs["Base Color"]
    if base.is_linked:
        src = base.links[0].from_socket
    else:
        rgb = N.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = tuple(base.default_value)
        src = rgb.outputs[0]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    zn = N.new("ShaderNodeMapRange")                      # height in the part, 0 (bottom) .. 1 (top)
    zn.inputs[1].default_value, zn.inputs[2].default_value = lo, hi
    L(sep.outputs[2], zn.inputs[0])
    mask = N.new("ShaderNodeMapRange")                    # 1 below the stone line, 0 above (soft 6 % edge)
    mask.clamp = True
    mask.inputs[1].default_value, mask.inputs[2].default_value = -0.06, 0.0
    mask.inputs[3].default_value, mask.inputs[4].default_value = 1.0, 0.0
    L(zn.outputs[0], mask.inputs[0])
    bw = N.new("ShaderNodeRGBToBW")
    L(src, bw.inputs[0])
    tone = N.new("ShaderNodeMapRange")                    # keep the light/dark pattern, squeezed into stone greys
    tone.inputs[3].default_value, tone.inputs[4].default_value = (0.45, 1.0) if ice else (0.42, 0.85)   # light
    # stone: dark clothes change too; ice is lighter still
    L(bw.outputs[0], tone.inputs[0])
    tint = N.new("ShaderNodeMix")
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    tint.inputs[0].default_value = 1.0
    L(tone.outputs[0], tint.inputs[6])
    tint.inputs[7].default_value = (0.62, 0.86, 1.0, 1.0) if ice else (0.86, 0.85, 0.80, 1.0)   # pale ice blue
    # (Adria418's fork) or a warm sandstone grey
    rough = P.inputs["Roughness"]
    if ice and not rough.is_linked:                       # ice is glassy where it has reached
        rr = N.new("ShaderNodeMapRange")
        rr.inputs[3].default_value, rr.inputs[4].default_value = rough.default_value, 0.08
        L(mask.outputs[0], rr.inputs[0])
        L(rr.outputs[0], rough)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L(mask.outputs[0], mix.inputs[0])
    L(src, mix.inputs[6])
    L(tint.outputs[2], mix.inputs[7])
    L(mix.outputs[2], base)
    return m2, mask


def _stone_kit(aname, rig, ice=False):
    from mathutils import Vector as _V
    parts = {ob: part for part, ob in rig["parts"].items()}
    out = []
    for ob in rig["collection"].objects:
        if ob.type != "MESH" or ob.name.endswith("_belly"):
            continue
        u0, u1 = STONE_RANGES.get(parts.get(ob), (0.75, 1.0))     # hair / hats / accessories go with the head
        bb = [_V(c) for c in ob.bound_box]
        lo, hi = min(c.z for c in bb), max(c.z for c in bb)
        if hi - lo < 1e-4:
            continue
        for slot in ob.material_slots:
            if slot.material is None or not slot.material.use_nodes:
                continue
            m2, mask = _stone_material(slot.material, lo, hi, ice)
            slot.link = "OBJECT"
            slot.material = m2
            if mask is not None:
                out.append((mask, u0, u1))
    STONE[aname] = out


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("stone", 0) > 0 for fr in frames):
        _stone_kit(aname, rig, any(fr["actors"].get(aname, {}).get("ice") for fr in frames))


# verbs become / unbecome "how": "creep" (plan_story._become_twins, bake "become_creep"): both bodies are drawn while
# the new look climbs from the feet in three steps (legs, then the body and arms, then the head with its hair and
# hats); the frame handler hides the new body's parts it hasn't reached and the old body's parts it has.
# Each part's step (0 legs, 1 body + arms, 2 head); the bake's "steps" are the frames they change on (core/become.py
# CREEP_STEPS of "dur"), the same frames plan_story's puffs peak on.
CREEP_AT = {"Left Leg": 0, "Right Leg": 0, "Torso": 1, "Left Arm": 1, "Right Arm": 1, "Head": 2}


def _creep_parts(rig):
    own = {ob: p for p, ob in rig["parts"].items()}
    own.update({ob: p for p, ob in (rig.get("joints") or {}).items() if ob not in own})
    out = []
    for ob in rig["collection"].objects:
        o, part = ob, None
        while o is not None and part is None:
            part = own.get(o)
            o = o.parent
        out.append((ob, CREEP_AT.get(part, CREEP_AT["Head"])))   # hair / hats / accessories go with the head
    return out


CREEP = [(cr, _creep_parts(rigs[cr["new"]]), _creep_parts(rigs[cr["old"]]))
         for cr in data.get("become_creep") or [] if cr.get("new") in rigs and cr.get("old") in rigs]


def _creep_update(i):
    """i: the 0-based frame (time i / fps)."""
    for cr, new_parts, old_parts in CREEP:
        st = cr["steps"]
        if not st[0] <= i < st[0] + max(1, int(round(cr["dur"] * data["fps"]))):
            continue
        for ob, k in new_parts:
            if i < st[k]:
                ob.hide_render = True
        for ob, k in old_parts:
            if i >= st[k]:
                ob.hide_render = True
        for objs, _t0, _t1 in HELD.get(cr["old"], []):   # what they hold: on the new look only
            for o in objs:
                o.hide_render = True


def _stone_update(name, st):
    g = st.get("stone", 0.0)
    for mask, u0, u1 in STONE[name]:
        f = max(0.0, min(1.0, (g - u0) / (u1 - u0)))
        lvl = f * 1.06 - 0.06 if f < 1.0 else 1.2           # the line climbs past the top at f = 1
        mask.inputs[1].default_value, mask.inputs[2].default_value = lvl, lvl + 0.06


# fading and colour drain (baked per actor "fade" / "grey" 0..1, per frame "world_grey"; plan_story fade/unfade,
# grey/color, "world_grey"). Each kit gives the actor its own material copies (statues already made them) and
# returns the sockets the frame handler drives: an alpha multiplier (fade) or a colour-to-grey mix factor (grey).
FADE, GREY, WORLD_GREY = {}, {}, []


def _alpha_sockets(nt):
    got = []
    for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
        al = b.inputs["Alpha"]
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation, mul.use_clamp = "MULTIPLY", True
        if al.is_linked:
            nt.links.new(al.links[0].from_socket, mul.inputs[0])
        else:
            mul.inputs[0].default_value = al.default_value
        mul.inputs[1].default_value = 1.0
        nt.links.new(mul.outputs[0], al)
        got.append(mul.inputs[1])
    return got


def _desat_sockets(nt):
    """Mix each Base Color toward its luminance (RGB to BW): returns the mix factors (0 = colour, 1 = grey). Not a
    Hue/Saturation node: saturation 0 keeps the brightest channel, so orange walls and green grass went near white."""
    got = []
    for b in [n for n in nt.nodes if n.type in ("BSDF_PRINCIPLED", "EMISSION", "BACKGROUND", "BSDF_DIFFUSE")]:
        sock = b.inputs.get("Base Color") or b.inputs.get("Color")
        if sock is None:
            continue
        if sock.is_linked:
            src = sock.links[0].from_socket
        else:
            rgb = nt.nodes.new("ShaderNodeRGB")
            rgb.outputs[0].default_value = tuple(sock.default_value)
            src = rgb.outputs[0]
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(src, bw.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[0].default_value = 0.0
        nt.links.new(src, mix.inputs[6])
        nt.links.new(bw.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], sock)
        got.append(mix.inputs[0])
    return got


def _actor_kit(rig, make, blended=False):
    cache, ins = {}, []
    for ob in rig["collection"].objects:
        if ob.type != "MESH":
            continue
        for slot in ob.material_slots:
            m = slot.material
            if m is None or not m.use_nodes:
                continue
            if m.name not in cache:
                mc = m if slot.link == "OBJECT" else m.copy()
                if blended:
                    try:
                        mc.surface_render_method = "BLENDED"          # smooth see-through, not dithered
                    except Exception:
                        pass
                cache[m.name] = (mc, make(mc.node_tree))
            mc, got = cache[m.name]
            slot.link = "OBJECT"
            slot.material = mc
            ins.extend(x for x in got if x not in ins)
    return ins


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("fade", 0) > 0 for fr in frames):
        FADE[aname] = _actor_kit(rig, _alpha_sockets, blended=True)
    if any(fr["actors"].get(aname, {}).get("grey", 0) > 0 for fr in frames):
        GREY[aname] = _actor_kit(rig, _desat_sockets)

if any(fr.get("world_grey", 0) > 0 for fr in frames):
    _extras = set(data.get("extras", []))
    _cast = set()                                           # the cast and what they hold keep their own colour
    for _n, _r in rigs.items():
        if _n not in _extras:
            _cast.update(o.name for o in _r["collection"].objects)
    for _n in HELD:
        for _objs, _t0, _t1 in HELD[_n]:
            _cast.update(o.name for o in _objs)
    _cast_mats = {s.material.name for o in bpy.data.objects if o.name in _cast
                  for s in getattr(o, "material_slots", []) if s.material is not None}
    _done = set()
    for ob in bpy.data.objects:
        if ob.name in _cast or ob.type not in ("MESH", "CURVE", "FONT"):
            continue
        for slot in ob.material_slots:
            m = slot.material
            if m is None or not m.use_nodes:
                continue
            if m.name in _cast_mats:                        # shared with someone in the cast: grey a copy only
                m = m.copy()
                slot.link = "OBJECT"
                slot.material = m
            if m.name in _done:
                continue
            _done.add(m.name)
            WORLD_GREY.extend(_desat_sockets(m.node_tree))
    if scene.world and scene.world.use_nodes:
        WORLD_GREY.extend(_desat_sockets(scene.world.node_tree))


# hair kit (from davidhagan3211-stack's fork): baked "hairs" (how many single curly cartoon hairs stand on top of the
# head; each springs up with a wobble as the count passes it) and "hair_bald" (0/1: the avatar's own HAIR accessories
# are hidden, i.e. shaved; the plan verb "bald" hides every head accessory instead). Colours: bake "hair".
HAIR = {}
HAIR_RE = re.compile(r"hair|cut|bun|pony|braid|bang|fringe|mohawk|afro|curl|locs|wig|mullet|pigtail|dread", re.I)
HAIR_SPOTS = [(0.0, 0.0), (-0.45, 0.15), (0.45, -0.1), (-0.15, -0.45), (0.25, 0.42), (-0.55, -0.35),
              (0.6, 0.3), (0.05, 0.6), (-0.4, 0.55), (0.5, -0.5), (-0.65, 0.0), (0.15, -0.65)]


def _tube_mesh(name, pts, radii, material, sides=10):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        tan = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        ref = Vector((0, 1, 0)) if abs(tan.y) < 0.9 else Vector((1, 0, 0))
        u = tan.cross(ref).normalized()
        v = tan.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides))
                                   * radii[i]) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    return me


def _curly_hair_mesh(name, material):
    """One cartoon hair, base at the origin: a stem straight up, then a curl over to the side (+x)."""
    pts, radii = [], []
    stem, cr = 1.05, 0.27
    for i in range(8):
        s = i / 7
        pts.append((0.06 * math.sin(math.pi * s), 0.0, stem * s))
        radii.append(0.085 - 0.012 * s)
    for i in range(1, 15):
        a = math.pi - 1.65 * math.pi * i / 14
        pts.append((cr + cr * math.cos(a), 0.0, stem + cr * math.sin(a)))
        radii.append(0.073 - 0.025 * i / 14)
    return _tube_mesh(name, pts, radii, material)


def _rest_bbox(ob, space=None):
    """World (or `space` object's local) bounding box of ob at the rest pose -> (lo, hi) Vectors."""
    mw = ob.matrix_world if space is None else space.matrix_world.inverted() @ ob.matrix_world
    cs = [mw @ Vector(c) for c in ob.bound_box]
    return (Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))),
            Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))))


def _hair_kit(aname, rig, info):
    bpy.context.view_layer.update()
    head = rig["parts"].get("Head")
    if head is None:
        return
    lie_m = bsets.mat("%s_liehair" % aname, info.get("lie_color", info.get("color", "#2a1d16")), 0.45, spec=0.5)
    own = [ob for a, ob in rig.get("accessories", []) if a.get("part") == "Head"
           and a.get("hair", bool(HAIR_RE.search(a.get("name", ""))))]
    hlo, hhi = _rest_bbox(head, head)                       # head-local box
    top_bald = hhi.z - 0.06
    top_hair = max([top_bald] + [_rest_bbox(o, head)[1].z - 0.12 for o in own])
    cx, cy = (hlo.x + hhi.x) / 2, (hlo.y + hhi.y) / 2
    rx, ry = (hhi.x - hlo.x) / 2 * 0.55, (hhi.y - hlo.y) / 2 * 0.55
    n = int(math.ceil(max(fr["actors"].get(aname, {}).get("hairs", 0.0) for fr in frames) - 1e-3))
    hairs = []
    if n > 0:
        me = _curly_hair_mesh("%s_liehair" % aname, lie_m)
        for i in range(min(n, len(HAIR_SPOTS))):
            piv = bpy.data.objects.new("%s_hairpiv%d" % (aname, i), None)
            scene.collection.objects.link(piv)
            piv.parent = head
            sx, sy = HAIR_SPOTS[i]
            piv.location = (cx + sx * rx, cy + sy * ry, top_bald)
            piv.rotation_euler = (0, 0, 0 if i == 0 else math.radians((i * 137) % 360))
            ob = bpy.data.objects.new("%s_liehair%d" % (aname, i), me)
            scene.collection.objects.link(ob)
            ob.parent = piv
            ob.hide_render = True
            hairs.append((piv, ob, cx + sx * rx, cy + sy * ry))
    full = []                                    # when each hair last reached full height, for its wobble
    for i in range(len(hairs)):
        last, seq, prev = None, [], 0.0
        for fr in frames:
            h = fr["actors"].get(aname, {}).get("hairs", 0.0)
            if h >= i + 1 - 1e-3 and prev < i + 1 - 1e-3:
                last = fr["t"]
            if h < i + 1e-3:
                last = None
            seq.append(last)
            prev = h
        full.append(seq)
    HAIR[aname] = dict(hairs=hairs, own=own, top=(top_bald, top_hair), full=full)


def _back_out(u):
    c1 = 1.70158 * 1.6
    return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2


def _hair_update(name, st, vis, t_now, fi):
    k = HAIR[name]
    bald = st.get("hair_bald", 0.0) >= 0.5
    if bald:
        for o in k["own"]:
            o.hide_render = True
    h = st.get("hairs", 0.0)
    top = k["top"][0] if (bald or not k["own"]) else k["top"][1]
    for i, (piv, ob, x, y) in enumerate(k["hairs"]):
        u = max(0.0, min(1.0, h - i))
        ob.hide_render = (not vis) or u <= 0.02
        if u <= 0.02:
            continue
        s = _back_out(u) if u < 1 else 1.0
        piv.scale = (max(0.05, 0.6 + 0.4 * s), max(0.05, 0.6 + 0.4 * s), max(0.001, s))
        piv.location = (x, y, top)
        t_full = k["full"][i][fi] if fi < len(k["full"][i]) else None
        wob = 0.0
        if t_full is not None and t_now >= t_full:
            dt = t_now - t_full
            wob = 22.0 * math.exp(-dt * 5.0) * math.sin(dt * 2 * math.pi * 4.5)
        piv.rotation_euler = (0.0, math.radians(wob), piv.rotation_euler[2])


for _an, _rig in rigs.items():
    if any(("hairs" in fr["actors"].get(_an, {}) or "hair_bald" in fr["actors"].get(_an, {})) for fr in frames):
        _hair_kit(_an, _rig, (data.get("hair") or {}).get(_an, {}))


# holes: anyone sunk into the floor stands in a visible pit (dark hole + cracked rim chunks) that follows them.
# The depth is the baked "sink" (plan_story sink / stomp / plow); a body that is only low (lying after a fall,
# crouching, landing a jump) is not sunk. Bakes from before "sink" was baked fall back to how low the root is.
HOLES = {}
SINK_BAKED = bool(data.get("sink_baked"))


def _pit_depth(st):
    return st.get("sink", 0.0) if SINK_BAKED else -st["loc"][2]


def _make_hole(aname):
    import random as _r
    import zlib as _z
    rng = _r.Random(_z.crc32(aname.encode()) & 0xffff)    # hash() is salted per process: same shape in every job
    root = bpy.data.objects.new(aname + "_hole", None)
    scene.collection.objects.link(root)
    pit = bpy.data.meshes.new("pit")
    n, R = 20, 1.0
    vs = [(0.0, 0.0, 0.0)] + [(R * math.cos(2 * math.pi * k / n) * rng.uniform(0.9, 1.1),
                                R * math.sin(2 * math.pi * k / n) * rng.uniform(0.9, 1.1), 0.0) for k in range(n)]
    fs = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    pit.from_pydata(vs, [], fs)
    pit.materials.append(bsets.mat("pit", "#1b1512", 0.95))
    po = bpy.data.objects.new("pit", pit)
    scene.collection.objects.link(po)
    po.parent = root
    po.location = (0, 0, 0.03)
    objs = [po]
    rim = [bsets.mat("rim_a", "#8a7f78", 0.85), bsets.mat("rim_b", "#5c534d", 0.85)]
    for k in range(14):                                   # broken floor chunks tilted around the edge
        a = 2 * math.pi * k / 14 + rng.uniform(-0.15, 0.15)
        me = bpy.data.meshes.new("chunk")
        sx, sy, sz = rng.uniform(0.18, 0.32), rng.uniform(0.12, 0.22), rng.uniform(0.06, 0.12)
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(rng.choice(rim))
        c = bpy.data.objects.new("chunk", me)
        scene.collection.objects.link(c)
        c.parent = root
        r = 1.05 + rng.uniform(-0.05, 0.12)
        c.location = (r * math.cos(a), r * math.sin(a), 0.07)
        c.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), a)
        objs.append(c)
    HOLES[aname] = (root, objs)


for aname in (rigs if data.get("pits", True) else ()):
    if any(_pit_depth(fr["actors"][aname]) > 0.08 for fr in frames if aname in fr["actors"]):
        _make_hole(aname)

GROUND = {}      # (round x, round y) -> top of the floor there (sidewalks and paths sit above z = 0)


def _ground_z(x, y):
    """Height of the walkable surface around (x, y): rays straight down at the hole's rim (outside the body),
    ignoring characters; the highest floor hit below 0.6 wins. Cached per 0.25 stud."""
    key = (round(x * 4), round(y * 4))
    if key in GROUND:
        return GROUND[key]
    dg = bpy.context.evaluated_depsgraph_get()
    rig_objs = {o.name for r in rigs.values() for o in r["collection"].objects}
    best = 0.0
    for dx, dy in ((1.9, 0), (-1.9, 0), (0, 1.9), (0, -1.9)):
        ok, loc, _n, _i, ob, _m = scene.ray_cast(dg, (x + dx, y + dy, 0.6), (0, 0, -1), distance=1.2)
        if ok and ob is not None and ob.name not in rig_objs and not ob.name.startswith(("pit", "chunk")):
            best = max(best, loc[2])
    GROUND[key] = best
    return best

# face swaps: one image node per head material, swapped by a frame handler
face_nodes = {}
for name, rig in rigs.items():
    head = rig["parts"]["Head"]
    for slot in head.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                face_nodes[name] = (n, n.image)
    if (rig.get("data") or {}).get("fixed_face"):   # imported head with its own face (tools/import_obj_avatars.py)
        face_nodes.pop(name, None)
face_imgs = {}
FACE_SET = data.get("face_set")                  # plan "face_set" / "face_rest" (from noahchowdhury963-hue's fork)
REST_FACES = data.get("rest_faces") or {}        # actor -> the face shown when no expression is keyed


def face_image(fname, actor=None):
    """The image for expression fname: the character's own (faces/ in its folder) if it has one, else the shared one."""
    own = own_faces.get(actor)
    p = os.path.join(own, fname + ".png") if own else None
    if not (p and os.path.exists(p)) and FACE_SET:     # plan "face_set": assets/generated/faces_<set>/ (from
        p = os.path.join(ROOT, "assets", "generated", "faces_" + FACE_SET, fname + ".png")   # noahchowdhury963-hue)
    if not (p and os.path.exists(p)):
        p = os.path.join(FACES, fname + ".png")
    if p not in face_imgs:
        face_imgs[p] = bpy.data.images.load(p, check_existing=True) if os.path.exists(p) else None
    return face_imgs[p]


# ------------------------------------------------------------------ compositor: bloom + grade


def build_compositor(lk):
    """Exposure -> bloom (glare) -> to sRGB -> saturation, contrast, lift -> back to linear.
    Grading in display space matches Roblox ColorCorrection (contrast pivots on mid grey)."""
    ng = bpy.data.node_groups.new("bounce_comp", "CompositorNodeTree")
    try:
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    except Exception:
        pass
    N, L = ng.nodes, ng.links.new
    rl = N.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]
    if lk.get("exposure"):
        ex = N.new("CompositorNodeExposure")
        ex.inputs["Exposure"].default_value = lk["exposure"]
        L(cur, ex.inputs["Image"])
        cur = ex.outputs["Image"]
    if lk.get("bloom"):
        g = N.new("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        try:
            g.inputs["Quality"].default_value = "High" if final else "Medium"
        except Exception:
            pass
        g.inputs["Threshold"].default_value = lk.get("bloom_threshold", 0.9)
        g.inputs["Smoothness"].default_value = 0.25
        g.inputs["Strength"].default_value = lk["bloom"]
        g.inputs["Size"].default_value = lk.get("bloom_size", 0.55)
        L(cur, g.inputs["Image"])
        cur = g.outputs["Image"]
    to = N.new("CompositorNodeConvertColorSpace")
    to.from_color_space, to.to_color_space = "Linear Rec.709", "sRGB"
    L(cur, to.inputs["Image"])
    cur = to.outputs["Image"]
    if abs(lk.get("sat", 1.0) - 1.0) > 1e-3:
        hs = N.new("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = lk["sat"]
        L(cur, hs.inputs["Image"])
        cur = hs.outputs["Image"]
    if abs(lk.get("contrast", 0.0)) > 1e-3:
        bc = N.new("CompositorNodeBrightContrast")
        bc.inputs["Contrast"].default_value = 100.0 * lk["contrast"]
        L(cur, bc.inputs["Image"])
        cur = bc.outputs["Image"]
    lift = lk.get("lift") or (0, 0, 0)
    if any(abs(v) > 1e-4 for v in lift):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "ADD"
        mx.inputs[0].default_value = 1.0
        L(cur, mx.inputs[6])
        mx.inputs[7].default_value = (lift[0], lift[1], lift[2], 1.0)
        cur = mx.outputs[2]
    back = N.new("CompositorNodeConvertColorSpace")
    back.from_color_space, back.to_color_space = "sRGB", "Linear Rec.709"
    L(cur, back.inputs["Image"])
    out = N.new("NodeGroupOutput")
    L(back.outputs["Image"], out.inputs[0])
    scene.compositing_node_group = ng
    try:
        scene.render.use_compositing = True
    except Exception:
        pass


build_compositor(LOOK)


# ------------------------------------------------------------------ DOF


def cam_quat(pos, target, roll):
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat("-Z", "Y")
    q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
    return q


def _interp(table, h):
    """table: ((framed_height, px), ...) descending heights."""
    if h >= table[0][0]:
        return table[0][1]
    for (h0, p0), (h1, p1) in zip(table, table[1:]):
        if h >= h1:
            u = (h0 - h) / (h0 - h1)
            return p0 + (p1 - p0) * u
    return table[-1][1]


def auto_fstop(D, fov_deg, px540, behind=12.0):
    """f-stop that blurs a background `behind` studs past the focus plane by px540 px (at 540 wide)."""
    if px540 <= 0.05:
        return 0.0
    f = 12.0 / math.tan(math.radians(fov_deg) / 2)     # mm, 24 mm sensor height
    Dm, Db = D * 1000.0, (D + behind) * 1000.0
    coc_mm = px540 * (RES[0] / 540.0) / RES[1] * 24.0
    N = f * f * (Db - Dm) / (coc_mm * Db * max(Dm - f, 1.0))
    return max(0.02, min(64.0, N))


if data.get("dof") is not None and DOF == 0:     # beat "dof" (-1 off, >0 f-stop) unless --dof was given
    DOF = float(data["dof"])                     # (kimcm86's fork)
dof_table = LOOK.get("dof")
use_dof = DOF > 0 or (DOF == 0 and bool(dof_table))
cam.data.dof.use_dof = use_dof
if DOF > 0:
    cam.data.dof.aperture_fstop = DOF

# ------------------------------------------------------------------ keyframes (one per frame for everything)
dof_log = []
for i, fr in enumerate(frames):
    f = i + 1
    c = fr["cam"]
    cam.location = c["pos"]
    cam.rotation_quaternion = cam_quat(c["pos"], c["target"], c["roll"])
    cam.data.angle = math.radians(c["fov"])
    cam.data.shift_x, cam.data.shift_y = c["sx"], c["sy"]
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
    cam.data.keyframe_insert("shift_x", frame=f)
    cam.data.keyframe_insert("shift_y", frame=f)
    if use_dof:
        D = (Vector(c["pos"]) - Vector(c["target"])).length
        cam.data.dof.focus_distance = D
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        if DOF == 0:
            h = 2 * D * math.tan(math.radians(c["fov"]) / 2)
            px = _interp(dof_table, h)
            N = auto_fstop(D, c["fov"], px)
            cam.data.dof.aperture_fstop = N if N > 0 else 64.0
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
            dof_log.append((f, round(h, 1), round(px, 1), round(N, 2)))
    for name, st in fr["actors"].items():
        rig = rigs[name]
        r = rig["root"]
        r.location = st["loc"]
        r.rotation_euler = (0, 0, st["yaw"])
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_euler", frame=f)
        if "scale" in st:                       # plan_story "size": the whole body scales about the feet
            s_ = st["scale"] * (data.get("scales", {}).get(name) or 1.0)    # (times plan "scales")
            r.scale = (s_, s_, s_)
            r.keyframe_insert("scale", frame=f)
        r.hide_render = not st.get("vis", True)
        r.keyframe_insert("hide_render", frame=f)
        for part, e in st["joints"].items():
            j = rig["joints"][part]
            j.rotation_mode = JOINT_ORDER.get(part, "XYZ")
            j.rotation_euler = e
            j.keyframe_insert("rotation_euler", frame=f)
        if name in EXTRA_ARMS:
            EXTRA_ARMS[name].pose(st["extra_arms"], f)
if dof_log:
    print("DOF (frame, framed h, px, f-stop):", dof_log[:: max(1, len(dof_log) // 8)])


# visibility of children follows root via a handler (hide_render does not inherit)
def _apply_frame(scn, *_):
    i = max(0, min(len(frames) - 1, scn.frame_current - 1))
    fr = frames[i]
    for name, st in fr["actors"].items():
        vis = st.get("vis", True)
        for ob in rigs[name]["collection"].objects:
            ob.hide_render = not vis
        t_now = (scn.frame_current - 1) / data["fps"]
        if any(t0 <= t_now < t1 for t0, t1 in (data.get("bald") or {}).get(name, [])):
            for ob in rigs[name]["head_acc"]:
                ob.hide_render = True
        for limb, short, t0 in ERASED.get(name, []):    # verb "erase": the short limb from its time on
            limb.hide_render = not vis or t_now >= t0
            short.hide_render = not vis or t_now < t0
        for objs, t0, t1 in HELD.get(name, []):
            show = vis and t0 <= t_now <= t1
            for o in objs:
                o.hide_render = not show
        if name in HOLES:
            root, objs = HOLES[name]
            depth = _pit_depth(st)
            show = vis and depth > 0.08
            for o in objs:
                o.hide_render = not show
            if show:
                rad = 1.35 + 0.25 * min(1.0, depth / 2.0) + 0.25 * st.get("girth", 0.0)
                root.location = (st["loc"][0], st["loc"][1], HOLE_Z.get((name, scn.frame_current), 0.0))
                root.scale = (rad, rad, 1.0)
        if name in BUGS:
            _bug_update(name, st, vis, t_now)
        if name in EXTRA_ARMS:
            EXTRA_ARMS[name].show(st["extra_arms"], vis)
        if name in FLAMES:
            _flame_update(name, dict(st, flame=0.0) if name in data.get("_noflame", ()) else st, vis, t_now)
        if name in ORBS:
            _orb_update(name, st, vis, t_now)
        if name in FIRES:
            _fire_update(name, st, vis, t_now)
        if name in HAIR:
            _hair_update(name, st, vis, t_now, i)
        if name in baura.STATES:
            baura.update(name, st, vis, t_now, fr["cam"]["pos"])
        if name in BODY:
            _body_update(name, st, vis)
        if name in STONE:
            _stone_update(name, st)
        if name in FADE:
            for sock in FADE[name]:
                sock.default_value = 1.0 - st.get("fade", 0.0)
        if name in GREY:
            for sock in GREY[name]:
                sock.default_value = st.get("grey", 0.0)
        if name in BELLY:
            g = st.get("girth", 0.0)
            BELLY[name].hide_render = (not vis) or g < 0.03
            if g <= 1.0:
                BELLY[name].scale = (1.0 + 0.22 * g, 1.0 + 1.25 * g, 0.92 - 0.05 * g)   # x wide, y = belly out
            else:                                    # swollen past full (grow): wider than deep, a little taller
                e = min(1.0, g - 1.0)
                BELLY[name].scale = (1.22 + 0.80 * e, 2.25 + 0.25 * e, 0.87 + 0.23 * e)
            if name in BELLY_ROUND:                  # box -> ball: starts rounding at 0.7, a ball from ~1.5 up
                BELLY_ROUND[name].factor = max(0.0, min(0.85, (g - 0.7) / 0.9))
        fn = st.get("face") or REST_FACES.get(name)
        if name in face_nodes:
            node, orig = face_nodes[name]
            node.image = (face_image(fn, name) if fn else None) or orig   # None = the avatar's own face
    if CREEP:                                        # become "creep": parts swap from the feet up
        _creep_update(scn.frame_current - 1)
    for sock in WORLD_GREY:
        sock.default_value = fr.get("world_grey", 0.0)
    _ropes_update(scn.frame_current)
    bsets.update_effects(scn.frame_current, data, fr)
    if CUT_HIDES is None:
        bsets.update_cutaways(fr["cam"]["pos"], fr["cam"].get("target"))
    else:                                           # stable_background: a cutaway wall stays open all shot
        bsets.apply_cutaway_hides(fr.get("cut", 0), CUT_HIDES)
    bsets.apply_shot_hides(fr.get("cut", 0), (scn.frame_current - 1) / data["fps"])   # per shot, never mid-shot


# ------------------------------------------------------------------ ropes (moves/chain.py Tether)
# bake["ropes"]: [{color, radius, slots, frames: [frame][polyline][point]}]. One POLY curve per slot (before the
# snap: 1 polyline; after: the anchor half + the waist half), point positions rewritten every frame in the handler.
ROPES = []


def _build_ropes():
    for k, rp in enumerate(data.get("ropes", [])):
        mtl = bpy.data.materials.new("rope%d" % k)
        mtl.use_nodes = True
        bsdf = mtl.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            h = rp.get("color", "#d32f2f").lstrip("#")
            bsdf.inputs["Base Color"].default_value = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)) + (1.0,)
            bsdf.inputs["Roughness"].default_value = 0.8
        npts = max((len(pl) for fr in rp["frames"] for pl in fr), default=2)
        curves = []
        for s in range(rp.get("slots", 2)):
            cu = bpy.data.curves.new("rope%d_%d" % (k, s), "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = rp.get("radius", 0.07)
            cu.bevel_resolution = 2
            cu.use_fill_caps = True
            sp = cu.splines.new("POLY")
            sp.points.add(npts - 1)
            ob = bpy.data.objects.new("rope%d_%d" % (k, s), cu)
            ob.data.materials.append(mtl)
            bpy.context.scene.collection.objects.link(ob)
            curves.append((ob, sp, npts))
        ROPES.append((rp, curves))


def _ropes_update(frame):
    for rp, curves in ROPES:
        fr = rp["frames"][max(0, min(len(rp["frames"]) - 1, frame - 1))]
        for s, (ob, sp, npts) in enumerate(curves):
            pl = fr[s] if s < len(fr) else None
            if not pl or len(pl) < 2:
                ob.hide_render = ob.hide_viewport = True
                continue
            ob.hide_render = ob.hide_viewport = False
            for i in range(npts):
                x, y, z = pl[min(i, len(pl) - 1)]          # shorter halves: the rest sits on the last point
                sp.points[i].co = (x, y, z, 1.0)
            ob.data.update_tag()


_build_ropes()
if data.get("lightshow"):            # beat "lightshow" (ypv6wbr4mt-a11y's fork); before the effects' own flashes
    import lightshow  # noqa: E402
    lightshow.build(data["lightshow"], data["fps"], len(frames), SET_LIGHTS)
for _L in data.get("lights") or []:  # beat "lights": plain lamps the plan adds (not the set's: a lightshow leaves them)
    _ob = bsets.point(tuple(_L["pos"]), _L.get("color", "#ffd9a0"), float(_L.get("energy", 600.0)),
                      float(_L.get("radius", 1.0)))
    _ob.data.use_shadow = bool(_L.get("shadow", True))
    _a, _u = _L.get("at"), _L.get("until")
    if _a is not None or _u is not None:             # on only from "at" to "until" (seconds from the beat start)
        _w = _ob.data.energy
        _f0 = int(round((_a or 0.0) * data["fps"]))
        _f1 = int(round(_u * data["fps"])) if _u is not None else len(frames)
        for _f in sorted({0, max(0, _f0 - 1), _f0, max(0, _f1 - 1), _f1}):
            _ob.data.energy = _w if _f0 <= _f < _f1 else 0.0
            _ob.data.keyframe_insert("energy", frame=_f + 1)   # keys one frame apart: on / off in one frame
bsets.build_effects(data)
bsets.precompute_shot_hides(frames, data["fps"])
CUT_HIDES = bsets.precompute_cutaway_hides(frames) if STABLE else None
HOLE_Z = {}                         # (actor, frame) -> floor height under that actor's hole
for _fi, _fr in enumerate(frames):
    for _n in HOLES:
        _st = _fr["actors"].get(_n)
        if _st and _pit_depth(_st) > 0.08:
            HOLE_Z[(_n, _fi + 1)] = _ground_z(_st["loc"][0], _st["loc"][1])
bpy.app.handlers.frame_change_pre.append(_apply_frame)

# fire kit (proplib, from noahchowdhury963-hue's fork): glow planes face the camera, low-poly flames flicker
import proplib as _pl  # noqa: E402
for _o in _pl.BILLBOARDS:
    if _o.name in bpy.data.objects and not _o.constraints.get("flame_face"):
        _c = _o.constraints.new("TRACK_TO")
        _c.name = "flame_face"
        _c.target = cam
        _c.track_axis = "TRACK_Z"
        _c.up_axis = "UP_Y"


def _fire_time(scn, *_):
    t = (scn.frame_current - 1) / data["fps"]
    for ob, base, ph in _pl.FLICKERS:            # stretch, squash and turn
        try:
            sz = 1.0 + 0.13 * math.sin(t * 8.0 + ph) + 0.06 * math.sin(t * 19.0 + ph * 2.0)
            sx = 1.0 - 0.06 * math.sin(t * 8.0 + ph) + 0.04 * math.sin(t * 13.0 + ph)
            ob.scale = (base[0] * sx, base[1] * (2.0 - sx), base[2] * sz)
            ob.rotation_euler[2] = ph + t * 1.1
        except ReferenceError:
            pass


if _pl.FLICKERS:
    bpy.app.handlers.frame_change_pre.append(_fire_time)

# linear interpolation between the per-frame keys (motion blur samples between frames)
for ob in list(bpy.data.objects) + [cam.data]:
    ad = getattr(ob, "animation_data", None)
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                if fc.data_path == "hide_render":
                    continue
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except AttributeError:  # Blender 5 layered actions
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            if fc.data_path == "hide_render":
                                for kp in fc.keyframe_points:
                                    kp.interpolation = "CONSTANT"
                                continue
                            for kp in fc.keyframe_points:
                                kp.interpolation = "LINEAR"

if os.environ.get("CLIP_CHECK"):     # tools/clip_check.py: look for things going through things, draw nothing
    import clip_scan  # noqa: E402  (ypv6wbr4mt-a11y's fork)
    clip_scan.scan(scene, cam, rigs, HELD, WORN, data, os.environ["CLIP_CHECK"], int(os.environ.get("CLIP_STEP", "2")))
    print("RENDERED none (clip check)")
    sys.exit(0)
os.makedirs(outdir, exist_ok=True)
scene.render.filepath = os.path.join(outdir, "")
scene.render.use_file_extension = True
print("LOOK", LOOK["name"], "quality", QUALITY, "dof", "auto" if DOF == 0 else DOF)
PICK = opt("--pick", None)            # "1,40,80": render only these frames (quick spot checks)
if PICK:
    for f in [int(v) for v in PICK.split(",")]:
        scene.frame_set(min(max(1, f), len(frames)))
        scene.render.filepath = os.path.join(outdir, "%04d" % scene.frame_current)
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
print("RENDERED", scene.frame_start, scene.frame_end, "->", outdir)
