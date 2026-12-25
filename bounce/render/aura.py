"""Auras: a glowing energy field around a person (plan.json beat "aura", core/fx.py aura_spec). Adapted 2026-12-23
from sahilstha0007's fork (bounce/render/aura.py, branch lookism-r6; MIT).

The bake carries {actor: {"color": "#rrggbb", "t0", "t1", "fade"}} (beat seconds). Per actor:
    - a fan of tall flat flame shards on the far side of the body (the side away from the camera, never in front of
      the face), each turned to the camera so it reads as a drawn flame
    - a glowing ring and a softer disc on the floor under the feet
    - a soft round glow behind the body
    - twelve sparks rising and circling the body
    - a coloured point light at the chest (tints them and the floor around them)
Everything hangs off the actor's root (follows the walk, the facing and plan "scales") and is moved per frame by
update() from blender_render._apply_frame: the shards breathe, the sparks climb, the ring and light pulse. It flares
up over "fade" seconds from t0 (no fade-in when it starts with the beat) and dies down before t1.

Fix vs the fork: the far-side angle is worked out in the world but the pieces sit in the root's space, which turns
with the actor; the fork placed them by the world angle, so a turned actor got flames in front of the face.
"""
import math

import bpy

import sets as bsets

SHARD_N = 12
EMBER_N = 12
LIGHT_W = 350.0        # point light at the chest at full strength (W); the fork's 7 W was invisible in our sets
STATES = {}
_KITS = {}


# ------------------------------------------------------------------ meshes and materials (shared per colour)

def _disc_mesh(n=40):
    vs = [(0.0, 0.0, 0.0)] + [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0.0) for k in range(n)]
    me = bpy.data.meshes.new("aura_disc")
    me.from_pydata(vs, [], [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)])
    return me


def _ring_mesh(n=40, inner=0.55):
    vs = []
    for k in range(n):
        a = 2 * math.pi * k / n
        vs += [(inner * math.cos(a), inner * math.sin(a), 0.0), (math.cos(a), math.sin(a), 0.0)]
    me = bpy.data.meshes.new("aura_ring")
    me.from_pydata(vs, [], [(2 * k, (2 * k + 2) % (2 * n), (2 * k + 3) % (2 * n), 2 * k + 1) for k in range(n)])
    return me


def _spark_mesh():
    """An elongated octahedron: a rising spark that reads from any angle."""
    vs = [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)]
    fs = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    me = bpy.data.meshes.new("aura_spark")
    me.from_pydata(vs, [], fs)
    return me


def _flame_mesh():
    """A flat diamond pointing up (+Y), facing +Z; turned to the camera it reads as a drawn flame."""
    me = bpy.data.meshes.new("aura_flame")
    me.from_pydata([(0, -1, 0), (0.3, -0.2, 0), (0, 1, 0), (-0.3, -0.2, 0)], [], [(0, 1, 2, 3)])
    return me


def _glow_mat(name, color):
    """Soft round glow: emission fading to clear at the rim."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = bsets.hexcol(color)
    em.inputs["Strength"].default_value = 3.4
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.06
    rng.inputs["From Max"].default_value = 0.5
    rng.inputs["To Min"].default_value = 0.85
    rng.inputs["To Max"].default_value = 0.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])
    nt.links.new(sub.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], rng.inputs["Value"])
    nt.links.new(rng.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:  # noqa: BLE001  (older Blender: blend_method)
        m.blend_method = "BLEND"
    return m


def _kit(color):
    """Meshes + materials per colour (two people with the same aura share them)."""
    tag = color.lstrip("#").lower()
    if tag not in _KITS:
        mats = (bsets.emit_mat("aura_flame_%s" % tag, color, 3.2, alpha=0.85),
                bsets.emit_mat("aura_ring_%s" % tag, color, 3.0, alpha=0.7),
                bsets.emit_mat("aura_core_%s" % tag, color, 2.6, alpha=0.4),
                bsets.emit_mat("aura_spark_%s" % tag, color, 4.2))
        meshes = []
        for me, m in zip((_flame_mesh(), _ring_mesh(), _disc_mesh(), _spark_mesh()), mats):
            me.materials.append(m)
            meshes.append(me)
        glow = _disc_mesh()
        glow.materials.append(_glow_mat("aura_glow_%s" % tag, color))
        _KITS[tag] = (meshes, glow, bsets.hexcol(color)[:3])
    return _KITS[tag]


# ------------------------------------------------------------------ build / update

def _new(mesh, parent, name, loc=(0, 0, 0), scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.scale = scale
    ob.visible_shadow = False
    return ob


def _face_camera(ob):
    cam = bpy.context.scene.camera
    if cam is not None:
        c = ob.constraints.new("TRACK_TO")
        c.target = cam
        c.track_axis = "TRACK_Z"
        c.up_axis = "UP_Y"


def build(rigs, data):
    """Make the aura pieces for everyone in data["aura"] (nothing when the bake has no "aura")."""
    for name, sp in (data.get("aura") or {}).items():
        rig = rigs.get(name)
        if rig is None or name in STATES:
            continue
        (flame_me, ring_me, disc_me, spark_me), glow_me, rgb = _kit(sp["color"])
        root = rig["root"]
        shards = []
        for i in range(SHARD_N):
            ob = _new(flame_me, root, "%s_aura_flame%d" % (name, i))
            _face_camera(ob)
            shards.append(dict(ob=ob, ph=i / SHARD_N, h=2.1 + 0.9 * ((i * 7) % 5) / 4.0))   # tips past the head
        ring = _new(ring_me, root, name + "_aura_ring", loc=(0, 0, 0.045))
        core = _new(disc_me, root, name + "_aura_core", loc=(0, 0, 0.055))
        glow = _new(glow_me, root, name + "_aura_glow")
        _face_camera(glow)
        sparks = [dict(ob=_new(spark_me, root, "%s_aura_spark%d" % (name, i)), a=2 * math.pi * i / EMBER_N + 0.13 * i,
                       r=0.95 + 0.35 * (i % 3) / 2.0, rise=0.24 + 0.06 * (i % 4), ph=i / EMBER_N,
                       sz=0.10 + 0.03 * (i % 3)) for i in range(EMBER_N)]
        light = bpy.data.lights.new(name + "_aura_light", "POINT")
        light.color = rgb
        light.shadow_soft_size = 1.1
        light.use_shadow = False
        lob = bpy.data.objects.new(name + "_aura_light", light)
        bpy.context.scene.collection.objects.link(lob)
        lob.parent = root
        lob.location = (0, 0, 3.1)
        STATES[name] = dict(sp=sp, shards=shards, ring=ring, core=core, glow=glow, sparks=sparks, light=light,
                            phase=sum(map(ord, name)) * 0.37)


def strength(sp, t):
    """0..1: how strong the aura is at beat time t (flares up over "fade" from t0, dies down to t1)."""
    if t < sp["t0"] - 1e-6 or t > sp["t1"]:
        return 0.0
    f = max(1e-3, sp.get("fade", 0.25))
    up = 1.0 if sp["t0"] <= 0.01 else min(1.0, (t - sp["t0"]) / f)
    down = min(1.0, (sp["t1"] - t) / f)
    u = max(0.0, min(up, down))
    return u * u * (3 - 2 * u)


def update(name, st, vis, t, cam_pos):
    """Per frame: place and pulse the pieces of name's aura (st = the actor's baked frame state)."""
    a = STATES.get(name)
    if a is None:
        return
    k = strength(a["sp"], t) if vis else 0.0
    obs = [s["ob"] for s in a["shards"]] + [a["ring"], a["core"], a["glow"]] + [e["ob"] for e in a["sparks"]]
    if k < 0.02:
        for ob in obs:
            ob.hide_render = True
        a["light"].energy = 0.0
        return
    g = st.get("girth", 0.0) or 0.0
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 1.9 * t + a["phase"])
    loc = st.get("loc", (0, 0, 0))
    away = math.atan2(loc[1] - cam_pos[1], loc[0] - cam_pos[0]) - st.get("yaw", 0.0)   # far side, in root space
    for i, s in enumerate(a["shards"]):
        ang = away + math.radians(-118.0 + 236.0 * i / max(1, SHARD_N - 1))
        ang += 0.12 * math.sin(2 * math.pi * 0.6 * t + s["ph"] * 6.28)
        h = s["h"] * (0.8 + 0.3 * (0.5 + 0.5 * math.sin(2 * math.pi * 2.3 * t + s["ph"] * 6.28))) * k
        rad = 1.70 + 0.12 * g + 0.05 * math.sin(t * 3.1 + s["ph"] * 6.28)
        s["ob"].location = (math.cos(ang) * rad, math.sin(ang) * rad, 0.12 + h)
        s["ob"].scale = ((0.45 + 0.06 * g) * k, max(1e-3, h), 1.0)
        s["ob"].hide_render = False
    r = 1.35 * (1.0 + 0.05 * pulse) * k
    a["ring"].scale = (r, r, 1.0)
    c = 1.2 * (1.0 + 0.1 * pulse) * k
    a["core"].scale = (c, c, 1.0)
    a["glow"].location = (math.cos(away) * 1.1, math.sin(away) * 1.1, 2.5)
    gs = 5.6 * (1.0 + 0.07 * pulse) * k
    a["glow"].scale = (gs, gs, 1.0)
    for ob in (a["ring"], a["core"], a["glow"]):
        ob.hide_render = False
    a["light"].energy = LIGHT_W * (0.7 + 0.45 * pulse) * k
    for e in a["sparks"]:
        u = (t * e["rise"] + e["ph"]) % 1.0
        ang = e["a"] + t * 1.3
        rad = e["r"] * (1.0 - 0.4 * u)
        sc = e["sz"] * (0.35 + 0.65 * math.sin(math.pi * u)) * (0.75 + 0.25 * pulse) * k
        e["ob"].location = (math.cos(ang) * rad, math.sin(ang) * rad, 0.25 + 5.4 * u)
        e["ob"].scale = (sc * 0.55, sc * 0.55, sc * 2.2)
        e["ob"].hide_render = sc < 0.012
