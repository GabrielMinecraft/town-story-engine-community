"""Maze kit (2026-11-20, "the maze"): shared pieces for the maze sets in render/setlib/maze_*.py.

    mats = M.materials(lk)
    M.wall(B, mats, x0, y0, x1, y1, H)               axis-aligned stone wall block (grooves + cap + moss foot)
    M.ivy(B, mats, rng, x0, x1, y, z1, face)          ivy curtains on a wall face running along x (face +1/-1 = +y/-y)
    M.ivy_x(B, mats, rng, y0, y1, x, z1, face)        same for a wall face running along y (face = +x/-x)
    M.grid(B, mats, rng, x0, y0, x1, y1, cell, H, clear=[rects], seed)   a real random maze filling the rectangle
    M.lanterns(points, night)                         wall lanterns (emissive) + point lights at night
    M.houses(B, mats, rng, spots)                     simple Roblox houses for the town

Walls are 36 studs tall ("as tall as skyscrapers" next to 5-stud kids), 3 thick, grey stone with darker grooves
every 4 studs, a pale cap, moss at the foot and ivy curtains.

Overgrown (opt-in, from Adria418's fork, 2026-12-25): look key "overgrown": true gives weathered stone (water streaks,
damp creeping up), richer grass and dirt, thick ivy, creepers, moss, bushes, ferns, flowers and roots on the hall walls,
litter and grass on the hall floor, and greenery in every maze cell so aerials never show bare dirt. "claw_marks": true
(with it) cuts claw marks into the hall walls. Off by default, so the maze sets of finished videos look the same.

v2 (opt-in, 2026-12-28, hand_on_the_wall): look key "v2": true (materials() sets m["v2"]; combines with "overgrown",
"claw_marks" and day / dusk / night). It never moves a wall, an opening or a gap. wall() gets a chunky pale coping
(top z 37), a drip course and string courses at z 12 / 24 (0.12 proud); a bolder stone (wider, darker mortar); flush
detail from stonework() (odd blocks lined up with the texture's bricks, chips, cracks, stains, quoins; <= 0.12 off
the face, so palms still ride the walls), pilasters() for faces nobody touches, chunkier ivy, corridor() pilasters
only at y < -44 / y > 82 (PIL_Y) and hall_floor() (a flat worn path, grass at the wall feet, nothing over 0.3 in the
lane), bigger iron lanterns (lanterns(..., v2=True), lit at dusk too), house_v2() cottages, tree_v2(), fountain(),
stall(), flower_bed(), bunting(), lamp_post(), banner(), brazier(), and mood(lk) for the light: a cool moonlight key,
blue mist and a moon at night; a low orange sun, purple sky and sun disc at dusk; sunrise=True for a day look at
dawn. Its randomness has its own streams: a v2 set keeps the same ivy / overgrowth / claw-mark layout. Props:
"maze_slab:v2" / "maze_door:v2" (proplib) match the v2 walls. Without "v2" every set builds exactly as before.
"""
import math
import random

from sets import Batch, mat, emit_mat, _noise_mat, _brick_mat

H = 36.0
T = 3.0


class _Plain(Exception):
    """materials(): not overgrown, use the plain stone / dirt / grass."""


def _rich_stone(name, c1, c2, mortar, scale=0.17, mortar_size=0.04):
    """Weathered maze stone: big blocks with per-block tone variation, chipped rough surface (bump), dark water
    streaks running down, lighter sun-bleached patches, and green-grey damp creeping up from the ground."""
    import bpy
    from sets import hexcol
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.92
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    L.new(sep.outputs["X"], add.inputs[0]); L.new(sep.outputs["Y"], add.inputs[1])
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(add.outputs[0], comb.inputs["X"]); L.new(sep.outputs["Z"], comb.inputs["Y"])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(comb.outputs[0], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = hexcol(c1)
    br.inputs["Color2"].default_value = hexcol(c2)
    br.inputs["Mortar"].default_value = hexcol(mortar)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 1.1
    br.inputs["Row Height"].default_value = 0.42
    br.offset, br.squash = 0.5, 1.0
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    # fine grain (rough chiselled surface) and big weathering blotches
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 3.5; fine.inputs["Detail"].default_value = 8.0
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.08; big.inputs["Detail"].default_value = 3.0
    L.new(tc.outputs["Object"], big.inputs["Vector"])
    # vertical water streaks: noise stretched along z
    smp = N.new("ShaderNodeMapping"); smp.inputs["Scale"].default_value = (1.6, 1.6, 0.06)
    L.new(tc.outputs["Object"], smp.inputs["Vector"])
    stk = N.new("ShaderNodeTexNoise"); stk.inputs["Scale"].default_value = 1.0; stk.inputs["Detail"].default_value = 2.0
    L.new(smp.outputs["Vector"], stk.inputs["Vector"])
    sr = N.new("ShaderNodeValToRGB")
    sr.color_ramp.elements[0].position, sr.color_ramp.elements[0].color = 0.55, (1, 1, 1, 1)
    sr.color_ramp.elements[1].position, sr.color_ramp.elements[1].color = 0.75, hexcol("#5d6063")
    L.new(stk.outputs["Fac"], sr.inputs[0])
    br2 = N.new("ShaderNodeValToRGB")                                     # bleached / darker blotches
    br2.color_ramp.elements[0].position, br2.color_ramp.elements[0].color = 0.35, hexcol("#8d9093")
    br2.color_ramp.elements[1].position, br2.color_ramp.elements[1].color = 0.68, (1, 1, 1, 1)
    L.new(big.outputs["Fac"], br2.inputs[0])
    m1 = N.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs[0].default_value = 1.0
    L.new(br.outputs["Color"], m1.inputs[6]); L.new(br2.outputs["Color"], m1.inputs[7])
    m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs[0].default_value = 0.8
    L.new(m1.outputs[2], m2.inputs[6]); L.new(sr.outputs["Color"], m2.inputs[7])
    fr = N.new("ShaderNodeValToRGB")                                       # grain speckle
    fr.color_ramp.elements[0].position, fr.color_ramp.elements[0].color = 0.3, hexcol("#9fa2a4")
    fr.color_ramp.elements[1].position, fr.color_ramp.elements[1].color = 0.7, (1, 1, 1, 1)
    L.new(fine.outputs["Fac"], fr.inputs[0])
    m3 = N.new("ShaderNodeMix"); m3.data_type = "RGBA"; m3.blend_type = "MULTIPLY"; m3.inputs[0].default_value = 1.0
    L.new(m2.outputs[2], m3.inputs[6]); L.new(fr.outputs["Color"], m3.inputs[7])
    # damp green-grey creeping up from the ground (z 0..5), broken up by the blotch noise
    gz = N.new("ShaderNodeMapRange"); gz.inputs[1].default_value = 0.0; gz.inputs[2].default_value = 6.0
    gz.inputs[3].default_value = 0.75; gz.inputs[4].default_value = 0.0
    L.new(sep.outputs["Z"], gz.inputs[0])
    gm = N.new("ShaderNodeMath"); gm.operation = "MULTIPLY"
    L.new(gz.outputs[0], gm.inputs[0]); L.new(big.outputs["Fac"], gm.inputs[1])
    m4 = N.new("ShaderNodeMix"); m4.data_type = "RGBA"; m4.blend_type = "MIX"
    L.new(gm.outputs[0], m4.inputs[0]); L.new(m3.outputs[2], m4.inputs[6])
    m4.inputs[7].default_value = hexcol("#4f6648")
    L.new(m4.outputs[2], b.inputs["Base Color"])
    # bump: mortar lines + chiselled grain
    hb = N.new("ShaderNodeMath"); hb.operation = "MULTIPLY_ADD"
    L.new(fine.outputs["Fac"], hb.inputs[0]); hb.inputs[1].default_value = 0.35
    L.new(br.outputs["Fac"], hb.inputs[2])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55; bp.inputs["Distance"].default_value = 0.05
    L.new(hb.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _rich_ground(name, cols, scale=1.0, bump=0.3, rough=0.92):
    """Ground with three layers of noise (big patches, mid clumps, fine speckles) and bump: grass or dirt."""
    import bpy
    from sets import hexcol
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.2
    except KeyError:
        pass
    tc = N.new("ShaderNodeTexCoord")
    prev = None
    for k, (sc, ca, cb, lo, hi) in enumerate(cols):
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = sc * scale
        nz.inputs["Detail"].default_value = 6.0
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        r = N.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = lo, hexcol(ca)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = hi, hexcol(cb)
        L.new(nz.outputs["Fac"], r.inputs[0])
        if prev is None:
            prev = r.outputs["Color"]
            first = nz
        else:
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY" if k == 2 else "OVERLAY"
            mx.inputs[0].default_value = 0.65 if k == 1 else 1.0
            L.new(prev, mx.inputs[6]); L.new(r.outputs["Color"], mx.inputs[7])
            prev = mx.outputs[2]
            last = nz
    L.new(prev, b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.05
    L.new(last.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def materials(lk):
    night = lk.get("name") == "night" or bool(lk.get("night"))
    over = bool(lk.get("overgrown"))
    try:
        if not over:
            raise _Plain
        stone = _rich_stone("mz_stone", "#7f8489", "#9a9d9f", "#4a4e52", scale=0.17)        # ~6 x 2.5 stud blocks
        dirt = _rich_ground("mz_dirt", [(0.05, "#8c6d48", "#b08f63", 0.3, 0.7), (0.6, "#7a5e3e", "#c2a074", 0.3, 0.7),
                                        (6.0, "#8a8480", "#ffffff", 0.25, 0.55)], bump=0.35)
        grass = _rich_ground("mz_grass", [(0.03, "#4c9a34", "#78c24e", 0.3, 0.7), (0.5, "#3f8a2c", "#8fcf5a", 0.3, 0.7),
                                          (5.0, "#7d9a5a", "#ffffff", 0.2, 0.55)], bump=0.4)
        rock1 = _rich_ground("mz_rock1", [(0.4, "#6f7377", "#9a9da0", 0.3, 0.7), (3.0, "#7d8084", "#b0b3b5", 0.3, 0.7),
                                          (14.0, "#8a8d90", "#ffffff", 0.25, 0.6)], bump=0.6)
        rock2 = _rich_ground("mz_rock2", [(0.4, "#5f6266", "#868a8d", 0.3, 0.7), (3.0, "#6d6f70", "#9a9c9e", 0.3, 0.7),
                                          (14.0, "#8a8d90", "#ffffff", 0.25, 0.6)], bump=0.6)
        rock3 = _rich_ground("mz_rock3", [(0.4, "#7d756a", "#a39a8c", 0.3, 0.7), (3.0, "#6f6a62", "#b3aa9b", 0.3, 0.7),
                                          (14.0, "#8a8d90", "#ffffff", 0.25, 0.6)], bump=0.6)
    except _Plain:
        try:
            stone = _brick_mat("mz_stone", "#7f8489", "#979a9c", "#4f5357", scale=0.17)    # ~6 x 2.5 stud blocks
            dirt = _noise_mat("mz_dirt", "#9a7b55", "#b08f63", scale=14.0, rough=0.95, bump=0.2)
            grass = _noise_mat("mz_grass", "#58a83c", "#6dbf48", scale=18.0, rough=0.9, bump=0.15)
        except Exception:
            stone, dirt = mat("mz_stone", "#9a9c9f", 0.9), mat("mz_dirt", "#a3845a", 0.95)
            grass = mat("mz_grass", "#5fb043", 0.9)
        rock1 = rock2 = rock3 = mat("mz_rock", "#7d8084", 0.9)
    except Exception:
        stone, dirt, grass = mat("mz_stone", "#9a9c9f", 0.9), mat("mz_dirt", "#a3845a", 0.95), mat("mz_grass", "#5fb043", 0.9)
        rock1 = rock2 = rock3 = mat("mz_rock", "#7d8084", 0.9)
    d = dict(
        stone=stone, dirt=dirt, grass=grass, night=night, overgrown=over, claws=over and bool(lk.get("claw_marks")),
        groove=mat("mz_groove", "#5d6066", 0.95),
        cap=mat("mz_cap", "#b9bcbf", 0.85),
        moss=mat("mz_moss", "#3f7d36", 0.95),
        grime=mat("mz_grime", "#5f665c", 0.95),
        ivy=mat("mz_ivy", "#2f8f3a", 0.9),
        ivy2=mat("mz_ivy2", "#46a842", 0.9),
        crack=mat("mz_crack", "#4b4e53", 0.95),
        wood=mat("mz_wood", "#8a5a35", 0.7),
        iron=mat("mz_iron", "#3a3f47", 0.5),
        glow=emit_mat("mz_lantern", "#ffcf6a", 5.0),
        leaf1=mat("mz_leaf1", "#2c7430", 0.85), leaf2=mat("mz_leaf2", "#4a9638", 0.85),
        leaf3=mat("mz_leaf3", "#6aae45", 0.85), vine=mat("mz_vine", "#3a5a28", 0.9),
        root=mat("mz_root", "#5b4330", 0.9), gouge=mat("mz_gouge", "#26282c", 0.98),
        chip=mat("mz_chip", "#a3a6a8", 0.9), mosspatch=mat("mz_mosspatch", "#35662c", 0.98),
        fl_w=mat("mz_fl_w", "#f3f1e4", 0.7), fl_y=mat("mz_fl_y", "#f2c94c", 0.7),
        fl_p=mat("mz_fl_p", "#a979d6", 0.7), puddle=mat("mz_puddle", "#1d2a33", 0.05),
        rock1=rock1, rock2=rock2, rock3=rock3,
    )
    d["v2"] = False
    if lk.get("v2"):
        _v2_materials(d, lk)
    return d


def wall(B, m, x0, y0, x1, y1, h=H, grooves=False):
    cx, cy, sx, sy = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0), abs(y1 - y0)
    B.box((cx, cy, h / 2), (sx, sy, h), m["stone"])
    if m.get("v2"):                                                     # v2: chunky coping, drip course, string
        B.box((cx, cy, h + 0.5), (sx + 1.0, sy + 1.0, 1.0), m["cap"])   # courses (0.12 proud: hands are fine)
        B.box((cx, cy, h - 0.35), (sx + 0.4, sy + 0.4, 0.7), m["capd"])
        for z in (12.0, 24.0):
            if z < h - 2:
                B.box((cx, cy, z), (sx + 0.24, sy + 0.24, 0.55), m["course"])
    else:
        B.box((cx, cy, h + 0.4), (sx + 0.6, sy + 0.6, 0.8), m["cap"])
    B.box((cx, cy, 0.6), (sx + 0.5, sy + 0.5, 1.2), m["moss"])
    B.box((cx, cy, 2.2), (sx + 0.2, sy + 0.2, 2.0), m["grime"])           # damp dark band above the moss
    if grooves and not m.get("v2"):
        for k in range(1, int(h / 4)):
            B.box((cx, cy, k * 4.0), (sx + 0.16, sy + 0.16, 0.22), m["groove"])


def fbox(B, F, u, n, z, su, sn, sz, mt, ang=0.0):
    """Box in a wall's frame F = (ox, oy, tx, ty, nx, ny): u along the wall, n out of the face, z up; ang turns it
    in the wall's plane (degrees) for diagonal vines and claw marks."""
    ox, oy, tx, ty, nx, ny = F
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = []
    for dn in (-sn / 2, sn / 2):
        for du, dz in ((-su / 2, -sz / 2), (su / 2, -sz / 2), (su / 2, sz / 2), (-su / 2, sz / 2)):
            ru, rz = du * c - dz * s_, du * s_ + dz * c
            pts.append((ox + tx * (u + ru) + nx * (n + dn), oy + ty * (u + ru) + ny * (n + dn), z + rz))
    vs, fs = B.parts.setdefault(mt, ([], []))
    o = len(vs)
    vs.extend(pts)
    fs.extend([(o, o + 1, o + 2, o + 3), (o + 7, o + 6, o + 5, o + 4)])
    for k in range(4):
        a, b = k, (k + 1) % 4
        fs.append((o + b, o + a, o + 4 + a, o + 4 + b))


def overgrow(B, m, rng, F, u0, u1, h=H, dense=1.0):
    """Thick overgrowth on one wall face (frame F, see fbox) between u0 and u1: ivy curtains pouring from the top
    with leafy clumps and loose hanging vines, creepers snaking up from the ground, moss patches, and at the foot
    bushes, ferns, tall grass, small white / yellow / purple flowers and old roots."""
    leaves = (m["leaf1"], m["leaf2"], m["leaf3"])
    L = abs(u1 - u0)
    lo, hi = min(u0, u1) + 1.0, max(u0, u1) - 1.0
    for i in range(max(1, int(L / 5.0 * dense))):                       # ivy curtains from the top
        u = rng.uniform(lo, hi)
        ln = rng.uniform(7, h * 0.85)
        w = rng.uniform(2.0, 5.0)
        # v2: overlapping curtains each a step further out and up (they all sat at 0.4 and ended at h, and z-fought)
        st = 0.004 * i if m.get("v2") else 0.0                          # no rng used: the layout stays
        fbox(B, F, u, 0.2 + st, h - ln / 2 + st, w, 0.4, ln, rng.choice(leaves))
        for _k in range(int(ln / 2.2)):                                 # leafy clumps on the curtain
            sz = rng.uniform(0.7, 1.7)
            fbox(B, F, u + rng.uniform(-w / 2, w / 2), 0.45, h - rng.uniform(0, ln), sz, sz * 0.8, sz,
                 rng.choice(leaves), ang=rng.uniform(0, 45))
        for _k in range(rng.randint(1, 3)):                             # loose vines hanging below the curtain
            vl = rng.uniform(2, 7)
            fbox(B, F, u + rng.uniform(-w / 2, w / 2), 0.35, h - ln - vl / 2 + 0.5, 0.22, 0.22, vl, m["vine"],
                 ang=rng.uniform(-6, 6))
    for _ in range(max(1, int(L / 9.0 * dense))):                       # creepers climbing from the ground
        u, z, ang = rng.uniform(lo, hi), 0.5, rng.uniform(-25, 25)
        for _k in range(rng.randint(4, 9)):
            seg = rng.uniform(1.6, 3.0)
            fbox(B, F, u, 0.18, z + seg / 2, 0.25, 0.25, seg, m["vine"], ang=ang)
            if rng.random() < 0.7:
                lf = rng.uniform(0.5, 0.9)
                fbox(B, F, u + rng.uniform(-0.4, 0.4), 0.35, z + seg / 2, lf, 0.3, lf, rng.choice(leaves), ang=45)
            u -= math.sin(math.radians(ang)) * seg
            z += math.cos(math.radians(ang)) * seg
            ang = max(-35, min(35, ang + rng.uniform(-20, 20)))
    for _ in range(max(1, int(L / 8.0 * dense))):                       # moss patches on the stone
        fbox(B, F, rng.uniform(lo, hi), 0.06, rng.uniform(3, h * 0.6), rng.uniform(1.5, 4.0), 0.12,
             rng.uniform(1.0, 2.6), m["mosspatch"])
    for _ in range(max(2, int(L / 2.5 * dense))):                       # foot of the wall: bushes, ferns, grass
        u = rng.uniform(lo, hi)
        r = rng.random()
        if r < 0.35:
            for _k in range(rng.randint(3, 5)):
                sz = rng.uniform(1.0, 2.2)
                fbox(B, F, u + rng.uniform(-1.2, 1.2), rng.uniform(0.6, 1.8), sz * 0.45 + rng.uniform(0, 0.8),
                     sz, sz, sz * 0.9, rng.choice(leaves), ang=rng.uniform(0, 40))
        elif r < 0.6:
            for _k in range(rng.randint(4, 7)):                         # fern / grass blades
                bl = rng.uniform(1.0, 2.6)
                fbox(B, F, u + rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1.6), bl / 2, 0.22, 0.12, bl,
                     rng.choice(leaves), ang=rng.uniform(-30, 30))
        elif r < 0.85:
            fl = rng.choice((m["fl_w"], m["fl_y"], m["fl_p"]))
            for _k in range(rng.randint(2, 4)):
                st = rng.uniform(0.6, 1.4)
                uu, nn = u + rng.uniform(-0.8, 0.8), rng.uniform(0.5, 1.6)
                fbox(B, F, uu, nn, st / 2, 0.1, 0.1, st, m["leaf2"])
                fbox(B, F, uu, nn, st + 0.12, 0.38, 0.38, 0.22, fl)
        else:
            for _k in range(rng.randint(2, 3)):                         # old roots out of the stone
                fbox(B, F, u + rng.uniform(-1, 1), 0.3, rng.uniform(0.3, 1.2), rng.uniform(2, 4), 0.35, 0.35,
                     m["root"], ang=rng.uniform(-25, 25))


def scratches(B, m, rng, F, u, z, size=1.0):
    """Claw marks: 4 thin parallel slashes cut into the stone (flush with the wall, never sticking out). Each slash
    is a slightly curved groove, pointed at both ends and widest in the middle, with a pale scraped edge on one side.
    size 1 = about 4 studs long."""
    ang = rng.uniform(-30, -10) * rng.choice((1, -1))
    bend = rng.uniform(4, 9) * rng.choice((1, -1))
    n_seg = 7
    for k in range(4):
        off = (k - 1.5) * 0.42 * size
        ln = size * rng.uniform(3.6, 4.6) * (0.8 if k in (0, 3) else 1.0)
        shift = rng.uniform(-0.25, 0.25) * size                         # fingers don't line up perfectly
        for i in range(n_seg):
            t = (i + 0.5) / n_seg
            w = 0.16 * size * math.sin(math.pi * t) ** 0.7 + 0.02         # pointed ends, widest in the middle
            a_ = math.radians(ang + bend * (t - 0.5))
            along = (t - 0.5) * ln + shift
            du = off * math.cos(math.radians(ang)) + along * -math.sin(a_)
            dz = -off * math.sin(math.radians(ang)) + along * math.cos(a_)
            seg = ln / n_seg * 1.08
            fbox(B, F, u + du, 0.012, z + dz, w, 0.02, seg, m["gouge"], ang=math.degrees(a_))
            fbox(B, F, u + du + w * 0.55, 0.014, z + dz, w * 0.35, 0.02, seg, m["chip"], ang=math.degrees(a_))
    for _ in range(3):                                                   # a few stone chips on the ground below
        c = rng.uniform(0.15, 0.3)
        fbox(B, F, u + rng.uniform(-1.2, 1.2), rng.uniform(0.4, 1.2), c / 2, c, c, c, m["chip"], ang=rng.uniform(0, 45))


def floor_litter(B, m, rng, x0, x1, y0, y1, dense=1.0, patches=True):
    """The hall floor: worn path in the middle, grass tufts and weeds, scattered stones, fallen leaves, dark damp
    patches and puddles."""
    leaves = (m["leaf1"], m["leaf2"], m["leaf3"])
    A = abs((x1 - x0) * (y1 - y0))
    for _ in range(int(A / 14 * dense)):                                # grass tufts
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if abs(x) < (x1 - x0) * 0.18 and rng.random() < 0.8:            # the worn path stays bare
            continue
        for _k in range(rng.randint(3, 6)):
            bl = rng.uniform(0.5, 1.4)
            B.box((x + rng.uniform(-0.4, 0.4), y + rng.uniform(-0.4, 0.4), bl / 2), (0.14, 0.14, bl),
                  rng.choice(leaves), yaw=rng.uniform(0, 90))
    for _ in range(int(A / 30 * dense)):                                # stones
        sz = rng.uniform(0.25, 0.9)
        B.box((rng.uniform(x0, x1), rng.uniform(y0, y1), sz * 0.3), (sz, sz * rng.uniform(0.7, 1.3), sz * 0.6),
              m["groove"] if rng.random() < 0.6 else m["cap"], yaw=rng.uniform(0, 90))
    for _ in range(int(A / 10 * dense)):                                # fallen leaves
        B.box((rng.uniform(x0, x1), rng.uniform(y0, y1), 0.08), (0.45, 0.3, 0.04),
              rng.choice((m["leaf2"], m["leaf3"], m["root"])), yaw=rng.uniform(0, 180))
    for _ in range(int(A / 120 * dense) + 1 if patches else 0):          # damp dark patches
        B.box((rng.uniform(x0, x1), rng.uniform(y0, y1), 0.065), (rng.uniform(2, 5), rng.uniform(2, 6), 0.02),
              m["grime"], yaw=rng.uniform(0, 90))
    for _ in range(int(A / 220 * dense) + 1 if patches else 0):          # puddles
        B.box((rng.uniform(x0 + 2, x1 - 2), rng.uniform(y0, y1), 0.075), (rng.uniform(1.5, 3.5), rng.uniform(2, 4), 0.02),
              m["puddle"], yaw=rng.uniform(0, 90))


def meadow(B, m, rng, x0, x1, y0, y1, avoid=(), dense=1.0):
    """Lush ground cover: tall grass clumps of mixed greens and heights, clover patches, dandelions, scattered
    rocks with chips around them and a few mossy boulders. avoid: rects (x0, y0, x1, y1) kept clear (paths)."""
    leaves = (m["leaf1"], m["leaf2"], m["leaf3"])
    A = abs((x1 - x0) * (y1 - y0))

    def free(x, y):
        return not any(a0 <= x <= a1 and b0 <= y <= b1 for (a0, b0, a1, b1) in avoid)
    for _ in range(int(A / 6 * dense)):                                 # grass clumps
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not free(x, y):
            continue
        h0 = rng.uniform(0.5, 1.6)
        for _k in range(rng.randint(4, 8)):
            bl = h0 * rng.uniform(0.6, 1.3)
            B.box((x + rng.uniform(-0.45, 0.45), y + rng.uniform(-0.45, 0.45), bl / 2), (0.13, 0.1, bl),
                  rng.choice(leaves), yaw=rng.uniform(0, 180))
    for _ in range(int(A / 160 * dense)):                               # clover / low leafy patches
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not free(x, y):
            continue
        for _k in range(rng.randint(8, 16)):
            B.box((x + rng.uniform(-1.6, 1.6), y + rng.uniform(-1.6, 1.6), 0.12), (0.4, 0.4, 0.14), m["leaf1"],
                  yaw=rng.uniform(0, 90))
        for _k in range(rng.randint(1, 4)):
            px, py = x + rng.uniform(-1.4, 1.4), y + rng.uniform(-1.4, 1.4)
            B.box((px, py, 0.35), (0.08, 0.08, 0.6), m["leaf2"])
            B.box((px, py, 0.68), (0.3, 0.3, 0.12), rng.choice((m["fl_w"], m["fl_y"])))
    for _ in range(int(A / 70 * dense)):                                # rocks of all sizes
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not free(x, y):
            continue
        sz = rng.uniform(0.3, 1.2) if rng.random() < 0.85 else rng.uniform(1.8, 3.2)
        mt = rng.choice((m["rock1"], m["rock2"], m["rock3"]))
        B.box((x, y, sz * 0.32), (sz, sz * rng.uniform(0.7, 1.2), sz * 0.65), mt, yaw=rng.uniform(0, 90))
        B.box((x + sz * 0.15, y - sz * 0.1, sz * 0.6), (sz * 0.6, sz * 0.55, sz * 0.4), mt, yaw=rng.uniform(0, 90))
        if sz > 1.5:                                                     # big ones get moss caps and grass at the foot
            B.box((x, y, sz * 0.66), (sz * 0.7, sz * 0.6, 0.18), m["mosspatch"], yaw=rng.uniform(0, 90))
            for _k in range(5):
                bl = rng.uniform(0.6, 1.4)
                B.box((x + rng.uniform(-sz, sz) * 0.6, y + rng.uniform(-sz, sz) * 0.6, bl / 2), (0.13, 0.1, bl),
                      rng.choice(leaves), yaw=rng.uniform(0, 180))


def ivy(B, m, rng, x0, x1, y, z1, face, n=None):
    """Hanging ivy curtains on the face of a wall that runs along x at y (face +1: the +y side)."""
    n = n or max(1, int(abs(x1 - x0) / 7))
    for i in range(n):
        x = rng.uniform(min(x0, x1) + 1.5, max(x0, x1) - 1.5)
        L = rng.uniform(6, z1 * 0.8)
        w = rng.uniform(1.5, 3.5)
        st = 0.004 * i if m.get("v2") else 0.0               # v2: overlapping curtains (two greens) step apart
        B.box((x, y + face * (0.15 + st), z1 - L / 2 + st), (w, 0.3, L), m["ivy"] if rng.random() < 0.6 else m["ivy2"])
        for k in range(3):                                   # leafy clumps
            B.box((x + rng.uniform(-w / 2, w / 2), y + face * 0.3, z1 - rng.uniform(0, L)), (1.1, 0.5, 1.1), m["ivy2"])
        if m.get("v2"):
            _ivy_v2(B, m, (x, y + face * 0.3), (1, 0), w, L, z1, nrm=(0, face))


def _ivy_v2(B, m, c, t, w, L, z1, nrm=(0.0, 0.0)):
    """v2: chunkier ivy: big two-tone leaf blocks down the curtain and a ragged leafy fringe at its foot (~0.55-0.7
    off the face). Own random stream, so the curtains themselves don't move. nrm = the face's outward direction:
    each block steps out by its own 0.011 so no two overlapping leaves (or an old clump, front at 0.55) share a
    front face; they all used to sit at exactly 0.55 and z-fought (review note, 2026-12-29)."""
    r = random.Random(int(c[0] * 37 + c[1] * 91 + L * 13))
    for k in range(int(L / 2.6) + 2):
        a, z, sz = r.uniform(-w / 2 - 0.4, w / 2 + 0.4), z1 - r.uniform(0, L), r.uniform(1.3, 2.1)
        d = 0.025 + 0.011 * k                                # front 0.575 + 0.011 per block: no two share a plane
        B.box((c[0] + t[0] * a + nrm[0] * d, c[1] + t[1] * a + nrm[1] * d, z),
              (sz if t[0] else 0.5, 0.5 if t[0] else sz, sz * 0.85), m["leafv2"][k % 3], yaw=0)
    for k in range(3):                                       # ragged fringe at the bottom
        a = r.uniform(-w / 2, w / 2)
        d = 0.0305 + 0.011 * k                               # halfway between the blocks' steps
        B.box((c[0] + t[0] * a + nrm[0] * d, c[1] + t[1] * a + nrm[1] * d, z1 - L - r.uniform(0.2, 1.4)),
              (1.0 if t[0] else 0.45, 0.45 if t[0] else 1.0, r.uniform(1.0, 2.2)), m["leafv2"][(k + 1) % 3])


def ivy_x(B, m, rng, y0, y1, x, z1, face, n=None):
    n = n or max(1, int(abs(y1 - y0) / 7))
    for i in range(n):
        y = rng.uniform(min(y0, y1) + 1.5, max(y0, y1) - 1.5)
        L = rng.uniform(6, z1 * 0.8)
        w = rng.uniform(1.5, 3.5)
        st = 0.004 * i if m.get("v2") else 0.0               # v2: overlapping curtains (two greens) step apart
        B.box((x + face * (0.15 + st), y, z1 - L / 2 + st), (0.3, w, L), m["ivy"] if rng.random() < 0.6 else m["ivy2"])
        for k in range(3):
            B.box((x + face * 0.3, y + rng.uniform(-w / 2, w / 2), z1 - rng.uniform(0, L)), (0.5, 1.1, 1.1), m["ivy2"])
        if m.get("v2"):
            _ivy_v2(B, m, (x + face * 0.3, y), (0, 1), w, L, z1, nrm=(face, 0))


def _hits(x0, y0, x1, y1, rects):
    for (a0, b0, a1, b1) in rects:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False


def grid(B, m, rng, x0, y0, x1, y1, cell=16.0, h=H, clear=(), seed=5, outer=True, ivy_p=0.25):
    """A perfect maze (randomised depth-first search) over cells of `cell` studs filling x0..x1, y0..y1. Wall
    segments that touch a `clear` rect (x0, y0, x1, y1) are skipped (hand-built halls, the town, the camera side)."""
    r = random.Random(seed)
    nx, ny = max(1, int(round((x1 - x0) / cell))), max(1, int(round((y1 - y0) / cell)))
    seen = [[False] * ny for _ in range(nx)]
    open_e, open_n = set(), set()                  # (i, j): wall east of / north of cell (i, j) removed
    stack = [(r.randrange(nx), r.randrange(ny))]
    seen[stack[0][0]][stack[0][1]] = True
    while stack:
        i, j = stack[-1]
        nb = [(i + di, j + dj, di, dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= i + di < nx and 0 <= j + dj < ny and not seen[i + di][j + dj]]
        if not nb:
            stack.pop()
            continue
        a, b, di, dj = r.choice(nb)
        if di == 1:
            open_e.add((i, j))
        elif di == -1:
            open_e.add((a, b))
        elif dj == 1:
            open_n.add((i, j))
        else:
            open_n.add((a, b))
        seen[a][b] = True
        stack.append((a, b))
    for k in range(nx * ny // 9):                  # a few loops: real mazes are not perfect trees
        i, j = r.randrange(nx - 1) if nx > 1 else 0, r.randrange(ny)
        open_e.add((i, j))
    segs = []
    for i in range(nx):
        for j in range(ny):
            cx0, cy0 = x0 + i * cell, y0 + j * cell
            if i < nx - 1 and (i, j) not in open_e:
                segs.append((cx0 + cell - T / 2, cy0 - T / 2, cx0 + cell + T / 2, cy0 + cell + T / 2))
            if j < ny - 1 and (i, j) not in open_n:
                segs.append((cx0 - T / 2, cy0 + cell - T / 2, cx0 + cell + T / 2, cy0 + cell + T / 2))
    if outer:
        segs += [(x0 - T / 2, y0 - T / 2, x1 + T / 2, y0 + T / 2), (x0 - T / 2, y1 - T / 2, x1 + T / 2, y1 + T / 2),
                 (x0 - T / 2, y0 - T / 2, x0 + T / 2, y1 + T / 2), (x1 - T / 2, y0 - T / 2, x1 + T / 2, y1 + T / 2)]
    if m.get("overgrown"):
        grid_ground(m, x0, y0, nx, ny, cell, clear, seed)
    for (a0, b0, a1, b1) in segs:
        if _hits(a0, b0, a1, b1, clear):
            continue
        near = min(abs(a0), abs(a1), abs(b0), abs(b1)) < 70
        wall(B, m, a0, b0, a1, b1, h, grooves=near)
        if m.get("v2") and near:
            wall_faces(B, m, a0, b0, a1, b1, h, seed=int(a0 * 7 + b0 * 13 + seed), dense=0.6)
        if near and rng.random() < ivy_p:
            if a1 - a0 > b1 - b0:
                ivy(B, m, rng, a0, a1, b1, h, 1, n=1)
            else:
                ivy_x(B, m, rng, b0, b1, a1, h, 1, n=1)
    return segs


def lanterns(points, night, energy=260.0, v2=False, lit=None):
    """Wall lanterns: points (x, y, z, face_dx, face_dy). Emissive box always; a point light only at night.
    v2=True: bigger iron lanterns on a wall plate and bracket (cage posts, pyramid roof, finial) and warmer, softer
    light pools; lit (None = night) says whether they carry real lights (v2 sets light them at dusk too)."""
    if v2:
        return _lanterns_v2(points, night if lit is None else lit, night, energy)
    B = Batch("mz_lanterns")
    iron = mat("mz_lant_iron", "#2f343b", 0.5)
    glow = emit_mat("mz_lant_glow", "#ffcf6a", 6.0 if night else 1.5)
    for (x, y, z, fx, fy) in points:
        B.box((x + fx * 0.5, y + fy * 0.5, z), (0.9, 0.9, 1.3), glow)
        B.box((x + fx * 0.5, y + fy * 0.5, z + 0.8), (1.2, 1.2, 0.3), iron)
        B.box((x + fx * 0.25, y + fy * 0.25, z - 0.2), (0.3 + abs(fy) * 0.3, 0.3 + abs(fx) * 0.3, 0.2), iron)
    B.build()
    if night:
        try:
            import bpy
            for (x, y, z, fx, fy) in points:
                L = bpy.data.lights.new("mz_lant", "POINT")
                L.energy = energy
                L.color = (1.0, 0.78, 0.45)
                L.shadow_soft_size = 0.8
                ob = bpy.data.objects.new("mz_lant", L)
                bpy.context.scene.collection.objects.link(ob)
                ob.location = (x + fx * 1.6, y + fy * 1.6, z)
        except Exception:
            pass


def fill_lights(points, color=(0.72, 0.8, 1.0)):
    """Soft shadowless moon fills so faces read at night: (x, y, z, energy)."""
    try:
        import bpy
        for (x, y, z, e) in points:
            L = bpy.data.lights.new("mz_fill", "POINT")
            L.energy = e
            L.color = color
            L.shadow_soft_size = 6.0
            L.use_shadow = False
            ob = bpy.data.objects.new("mz_fill", L)
            bpy.context.scene.collection.objects.link(ob)
            ob.location = (x, y, z)
    except Exception:
        pass


HOUSE_COLS = ("#f4d58d", "#9fd3e6", "#f2a7a0", "#c9e4a6", "#e8d1f2", "#ffffff")
ROOF_COLS = ("#b5452f", "#3f5f8a", "#6b4a2f", "#2f6b4a")


def houses(B, m, rng, spots, night=False):
    """Simple chunky houses: spots (x, y, yaw_deg in 0/90/180/270, scale). Front door faces local +y.
    v2 (m["v2"]): colourful gabled cottages, one or two storeys: framed windows with shutters and flower boxes, a
    door with a little porch roof and a step, corner boards, a chimney (see house_v2)."""
    if m.get("v2"):
        mats = _house_mats(night or m.get("lit"))
        for (x, y, yaw, s) in spots:
            house_v2(B, m, rng, x, y, yaw, s, mats)
        return
    win = emit_mat("mz_window", "#ffd98a", 2.4 if night else 0.6)
    for (x, y, yaw, s) in spots:
        w, d, h = 12 * s, 10 * s, 8 * s
        if yaw % 180:
            w, d = d, w
        body = mat("mz_house_%d" % (len(HOUSE_COLS) and rng.randrange(len(HOUSE_COLS))), rng.choice(HOUSE_COLS), 0.8)
        roof = mat("mz_roof", rng.choice(ROOF_COLS), 0.75)
        B.box((x, y, h / 2), (w, d, h), body)
        for k in range(3):                                          # stepped roof (blocky, Roblox style)
            B.box((x, y, h + 0.6 + k * 1.2), (w + 1 - k * (w / 4), d + 1 - (k * d / 4 if yaw % 180 else 0),
                                                1.2), roof)
        fx, fy = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[int(yaw) % 360]
        for off in (-0.28, 0.28):
            px = x + fx * (d / 2 + 0.05) + (fy * off * w if fy else 0)
            py = y + fy * (d / 2 + 0.05) + (fx * off * w if fx else 0)
            if fx:
                px, py = x + fx * (w / 2 + 0.05), y + off * d
            B.box((px, py, h * 0.55), (0.3 if fx else 2.2 * s, 2.2 * s if fx else 0.3, 2.0 * s), win)
        dx = x + fx * ((w if fx else d) / 2 + 0.06)
        dy = y + fy * ((d if fy else w) / 2 + 0.06)
        B.box((dx, dy, 1.8 * s), (0.3 if fx else 1.8 * s, 1.8 * s if fx else 0.3, 3.6 * s), m["wood"])


def grid_ground(m, x0, y0, nx, ny, cell, clear=(), seed=5):
    """Greenery for every maze path, so aerial shots never show bare dirt: mossy strips along the wall feet,
    grass clumps, clover and a few rocks in each cell. Its own random stream (the rest of the set is unchanged)
    and its own mesh without shadows (cheap)."""
    r = random.Random(seed * 7919 + 13)
    G = Batch("mz_grid_green_%d" % seed)
    leaves = (m["leaf1"], m["leaf2"], m["leaf3"])
    rocks = (m["rock1"], m["rock2"], m["rock3"])
    for i in range(nx):
        for j in range(ny):
            cx0, cy0 = x0 + i * cell, y0 + j * cell
            if _hits(cx0, cy0, cx0 + cell, cy0 + cell, clear):
                continue
            for _ in range(r.randint(1, 3)):                     # moss strip hugging one wall foot
                side = r.randrange(4)
                L, w = r.uniform(4, 11), r.uniform(1.8, 3.4)
                t = r.uniform(cell * 0.2, cell * 0.8)
                if side < 2:
                    x, y, sx, sy = cx0 + t, cy0 + (2.2 if side == 0 else cell - 2.2), L, w
                else:
                    x, y, sx, sy = cx0 + (2.2 if side == 2 else cell - 2.2), cy0 + t, w, L
                G.box((x, y, 0.06), (sx, sy, 0.06), m["grass"])
                for _k in range(r.randint(2, 5)):                # grass poking out of it
                    bl = r.uniform(0.6, 1.5)
                    G.box((x + r.uniform(-sx, sx) * 0.45, y + r.uniform(-sy, sy) * 0.45, bl / 2), (0.3, 0.3, bl),
                          r.choice(leaves), yaw=r.uniform(0, 90))
            for _ in range(r.randint(1, 3)):                     # grass clumps out in the path
                x, y = cx0 + r.uniform(2.5, cell - 2.5), cy0 + r.uniform(2.5, cell - 2.5)
                for _k in range(r.randint(3, 6)):
                    bl = r.uniform(0.6, 1.6)
                    G.box((x + r.uniform(-0.7, 0.7), y + r.uniform(-0.7, 0.7), bl / 2), (0.3, 0.25, bl),
                          r.choice(leaves), yaw=r.uniform(0, 180))
            if r.random() < 0.6:                                 # grassy patch out in the path
                x, y = cx0 + r.uniform(4, cell - 4), cy0 + r.uniform(4, cell - 4)
                G.box((x, y, 0.08), (r.uniform(2.5, 5.5), r.uniform(2.5, 5.5), 0.08), m["grass"], yaw=r.uniform(0, 90))
                if r.random() < 0.5:
                    G.box((x, y, 0.3), (0.35, 0.35, 0.14), r.choice((m["fl_w"], m["fl_y"])))
            for _ in range(r.randint(1, 3)):                     # rocks
                sz = r.uniform(0.6, 1.6) if r.random() < 0.85 else r.uniform(1.9, 3.0)
                x, y = cx0 + r.uniform(2.2, cell - 2.2), cy0 + r.uniform(2.2, cell - 2.2)
                G.box((x, y, sz * 0.3), (sz, sz * r.uniform(0.7, 1.2), sz * 0.6), r.choice(rocks), yaw=r.uniform(0, 90))
                if sz > 1.5:
                    G.box((x, y, sz * 0.62), (sz * 0.7, sz * 0.6, 0.16), m["mosspatch"], yaw=r.uniform(0, 90))
    G.build(shadows=False)


def corridor(B, m, rng, y0, y1, half=10.0, gaps_left=(), gaps_right=(), cut=True, seed=21, grid_y=None,
             overgrowth=1.0):
    """A straight hall along y through the origin (x -half..half), 3-stud walls with openings (y ranges), a
    parallel hall beyond each wall (so a cutaway shows more maze, not void) and the random maze beyond that.
    The two side walls are cutaways: hidden whenever the camera is behind them (side angles work)."""
    from sets import cutaway

    def side(sx, gaps):
        W = Batch("mz_side_%s" % ("L" if sx < 0 else "R"))
        x0, x1 = sorted((sx * half, sx * (half + T)))
        ys = [y0] + [v for g in sorted(gaps) for v in g] + [y1]
        F = (sx * half, 0.0, 0.0, 1.0, -sx, 0.0)                     # inner face: u = y, n toward the hall
        for a, b in zip(ys[::2], ys[1::2]):
            wall(W, m, x0, a, x1, b)
            if m.get("v2"):                                          # v2: flush stonework on both faces, quoins
                rv = random.Random(seed * 101 + int(a) * 3 + (1 if sx > 0 else 0))     # at the openings; pilasters
                stonework(W, m, rv, F, a, b, quoins=True)                              # only far from the staging
                Fo = (sx * (half + T), 0.0, 0.0, 1.0, sx, 0.0)
                stonework(W, m, rv, Fo, a, b, dense=0.5, quoins=False)
                for (pa, pb) in ((a, min(b, PIL_Y[0])), (max(a, PIL_Y[1]), b)):
                    if pb - pa > 8:
                        pilasters(W, m, F, pa + 4, pb - 4, step=22.0, phase=5.0)    # between the lanterns
            if not m.get("overgrown"):
                ivy_x(W, m, rng, a, b, sx * half, H, -sx, n=max(1, int((b - a) / 14)))
                continue
            near = (max(a, -90), min(b, 90))
            if near[1] - near[0] > 2:
                overgrow(W, m, rng, F, near[0], near[1], dense=overgrowth)
                y = near[0] + rng.uniform(4, 12)
                while m.get("claws") and y < near[1] - 4:
                    scratches(W, m, rng, F, y, rng.uniform(4, 12), size=rng.uniform(0.8, 1.2))
                    y += rng.uniform(14, 30)
            far = [(a, max(a, -90)), (min(b, 90), b)]
            for fa, fb in far:
                if fb - fa > 2:
                    ivy_x(W, m, rng, fa, fb, sx * half, H, -sx, n=max(1, int((fb - fa) / 14)))
        if cut:
            cutaway(W.build(), (sx * half, 0, 0), (-sx, 0, 0), margin=0.6)
        else:
            W.build()

    side(-1, gaps_left)
    side(1, gaps_right)
    if m.get("overgrown"):
        Fl = Batch("mz_floor_litter")
        floor_litter(Fl, m, rng, -half + 0.5, half - 0.5, max(y0, -90.0), min(y1, 90.0), dense=overgrowth)
        meadow(Fl, m, rng, -half + 0.5, half - 0.5, max(y0, -90.0), min(y1, 90.0),
               avoid=[(-half * 0.3, -999, half * 0.3, 999)], dense=0.5 * overgrowth)
        Fl.build(shadows=False)
    if m.get("v2"):
        hall_floor(m, -half, half, max(y0, -140.0), min(y1, 140.0), seed=seed)
    gy0, gy1 = grid_y or (y0, y1)
    outer = half + T + 16.0                              # parallel halls are 16 wide
    r = random.Random(seed)
    for sx in (-1, 1):                                   # cross walls in the parallel halls
        y = gy0 + r.uniform(8, 30)
        while y < gy1 - 8:
            a, b = sorted((sx * (half + T), sx * outer))
            if abs(y) > 14:
                wall(B, m, a, y - T / 2, b, y + T / 2)
            y += r.uniform(26, 60)
    for sx in ((-1, 1) if m.get("overgrown") else ()):    # greenery in the parallel halls too
        a, b = sorted((sx * (half + T), sx * outer))
        grid_ground(m, a, gy0, 1, max(1, int((gy1 - gy0) / 16)), 16.0, (), seed + 90 + sx)
    grid(B, m, rng, outer, gy0, outer + 16 * 13, gy1, 16.0, seed=seed + 1)
    grid(B, m, rng, -outer - 16 * 13, gy0, -outer, gy1, 16.0, seed=seed + 2)
    lant = [(sx * half, y, 8.0, -sx, 0) for sx in (-1, 1) for y in range(int(y0) + 12, int(y1) - 6, 22)
            if not any(g0 - 2 < y < g1 + 2 for g0, g1 in (gaps_left if sx < 0 else gaps_right))]
    return lant


DOOR_W, DOOR_H = 3.6, 5.6          # the tiny door in the outer wall (a kid fits; tiny next to a 36-stud wall)


def tiny_door_wall(B, m, y0, y1, x_extent=262.0, face=1, sign=True):
    """Outer wall slab y0..y1 across x with the tiny door opening at x = 0, a stone frame on the `face` side
    (+1 = the +y side) and, if sign, a red NO RUNNING plaque over it. The door leaf itself is a plan prop
    ("door_leaf", hinge at its x = 0 edge) so it can swing open."""
    import sets_school as K
    hw = DOOR_W / 2
    wall(B, m, -x_extent, y0, -hw, y1)
    wall(B, m, hw, y0, x_extent, y1)
    B.box((0, (y0 + y1) / 2, DOOR_H + (H - DOOR_H) / 2), (DOOR_W + 0.02, y1 - y0, H - DOOR_H), m["stone"])
    yf = y1 if face > 0 else y0
    fr = mat("mz_frame", "#6b7076", 0.85)
    for sx in (-1, 1):
        B.box((sx * (hw + 0.35), yf + face * 0.25, DOOR_H / 2), (0.7, 0.5, DOOR_H), fr)
    B.box((0, yf + face * 0.25, DOOR_H + 0.35), (DOOR_W + 1.4, 0.5, 0.7), fr)
    B.box((0, (y0 + y1) / 2, 0.05), (DOOR_W, y1 - y0, 0.1), m["groove"])              # threshold
    if m.get("v2"):                                    # the coping runs on over the door; a keystone over the frame
        B.box((0, (y0 + y1) / 2, H + 0.5), (DOOR_W + 0.2, y1 - y0 + 1.0, 1.0), m["cap"])
        B.box((0, (y0 + y1) / 2, H - 0.35), (DOOR_W + 0.2, y1 - y0 + 0.4, 0.7), m["capd"])
        B.box((0, yf + face * 0.3, DOOR_H + 1.15), (1.3, 0.6, 1.3), m["cap"])
        for sx in (-1, 1):
            B.box((sx * 1.25, yf + face * 0.28, DOOR_H + 0.95), (1.2, 0.56, 0.9), m["cap"])
    if sign:
        red = mat("mz_sign_red", "#dc2626", 0.5)
        B.box((0, yf + face * 0.2, DOOR_H + 1.9), (4.6, 0.25, 1.5), red)
        B.box((0, yf + face * 0.12, DOOR_H + 1.9), (4.9, 0.12, 1.8), mat("mz_sign_rim", "#f8fafc", 0.5))
        rot = (1.5708, 0, 3.14159) if face > 0 else (1.5708, 0, 0)
        K.text("NO RUNNING", (0, yf + face * 0.36, DOOR_H + 1.9), 0.62, "#ffffff", rot=rot)


# ====================================================================== v2 (look key "v2": true, 2026-12-28)
# Everything below only runs when a set's look has "v2": true (materials() sets m["v2"]). It never moves a wall,
# an opening or a gap: it adds flush detail (<= 0.15 proud on wall faces), copings, pilasters away from the staging,
# ground cover that stays flat in the lanes, landmarks, and lighting/mood. All its randomness comes from its own
# random streams, so a v2 set keeps the same ivy / overgrowth / claw-mark layout as without it.

PIL_Y = (-44.0, 82.0)       # maze_hall: pilasters on the hall faces only at y < -44 or y > 82 (palms and slabs between)
_BW, _RH, _SC = 1.1, 0.42, 0.17      # the stone's brick texture (_rich_stone): brick width, row height, scale
_MS = 0.05                            # v2 mortar size (texture units)


def _cobble_mat(name, cols, gap, scale=0.55, bump=0.6):
    """Cobbles: Voronoi cells in xy (object space), each cell one of `cols` tones, dark gaps between, domed bump."""
    import bpy
    from sets import hexcol
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.88
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale * 1.3, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    ve = N.new("ShaderNodeTexVoronoi"); ve.voronoi_dimensions = "2D"; ve.feature = "DISTANCE_TO_EDGE"
    ve.inputs["Randomness"].default_value = 0.8
    L.new(mp.outputs["Vector"], ve.inputs["Vector"])
    vc = N.new("ShaderNodeTexVoronoi"); vc.voronoi_dimensions = "2D"; vc.feature = "F1"
    vc.inputs["Randomness"].default_value = 0.8
    L.new(mp.outputs["Vector"], vc.inputs["Vector"])
    sc = N.new("ShaderNodeSeparateColor"); L.new(vc.outputs["Color"], sc.inputs[0])
    tone = N.new("ShaderNodeValToRGB")
    els = tone.color_ramp.elements
    tone.color_ramp.interpolation = "CONSTANT"
    while len(els) < len(cols):
        els.new(0.5)
    for k, (e, c) in enumerate(zip(els, cols)):
        e.position, e.color = k / len(cols), hexcol(c)
    L.new(sc.outputs[0], tone.inputs[0])
    edge = N.new("ShaderNodeMapRange"); edge.inputs[1].default_value = 0.02; edge.inputs[2].default_value = 0.1
    L.new(ve.outputs["Distance"], edge.inputs[0])
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 2.5
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    fr = N.new("ShaderNodeValToRGB")
    fr.color_ramp.elements[0].position, fr.color_ramp.elements[0].color = 0.3, hexcol("#b9bbbd")
    fr.color_ramp.elements[1].position, fr.color_ramp.elements[1].color = 0.7, (1, 1, 1, 1)
    L.new(fine.outputs["Fac"], fr.inputs[0])
    m1 = N.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs[0].default_value = 1.0
    L.new(tone.outputs["Color"], m1.inputs[6]); L.new(fr.outputs["Color"], m1.inputs[7])
    m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"
    L.new(edge.outputs[0], m2.inputs[0]); m2.inputs[6].default_value = hexcol(gap)
    L.new(m1.outputs[2], m2.inputs[7])
    L.new(m2.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.08
    L.new(edge.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _flag_mat(name, c1, c2, mortar, scale=0.3):
    """Big flagstones on the ground (a brick pattern in xy), mortar lines and a little bump."""
    import bpy
    from sets import hexcol
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = hexcol(c1)
    br.inputs["Color2"].default_value = hexcol(c2)
    br.inputs["Mortar"].default_value = hexcol(mortar)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.04
    br.inputs["Brick Width"].default_value = 1.6
    br.inputs["Row Height"].default_value = 0.9
    br.offset = 0.5
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    L.new(br.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; bp.inputs["Distance"].default_value = 0.05
    L.new(br.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _tone(name, c, k=0.85):
    """A stone tone with a little grain (two close shades of c), for odd blocks and carvings."""
    c2 = "#%02x%02x%02x" % tuple(int(int(c[i:i + 2], 16) * k) for i in (1, 3, 5))
    try:
        return _noise_mat(name, c, c2, scale=70.0, rough=0.9, bump=0.35)
    except Exception:
        return mat(name, c, 0.9)


def _v2_materials(d, lk):
    """materials() for v2: bolder stone (darker, wider mortar), a warm pale coping, ground and dressing materials."""
    over = d["overgrown"]
    name = lk.get("name")
    d["v2"] = True
    d["dusk"] = name == "dusk"
    d["lit"] = bool(d["night"] or d["dusk"])                  # lanterns, windows and braziers carry light
    try:
        if over:
            d["stone"] = _rich_stone("mz2_stone", "#878d94", "#afafa8", "#51555b", scale=_SC, mortar_size=_MS)
        else:
            d["stone"] = _rich_stone("mz2_stone", "#959ba3", "#bbb7ad", "#5d6168", scale=_SC, mortar_size=_MS)
        d["cap"] = _noise_mat("mz2_cap", "#cfc8b8", "#b4ad9e", scale=35.0, rough=0.85, bump=0.35)
        d["path"] = _rich_ground("mz2_path", [(0.05, "#a8865b", "#c9a878", 0.3, 0.7), (0.6, "#987650", "#d6b88a", 0.3, 0.7),
                                              (6.0, "#8a8480", "#ffffff", 0.25, 0.55)], bump=0.3)
        d["grass2"] = _rich_ground("mz2_grass", [(0.04, "#4fa83a", "#7ccc4c", 0.3, 0.7), (0.5, "#449a32", "#94d45c", 0.3, 0.7),
                                                 (5.0, "#7d9a5a", "#ffffff", 0.2, 0.55)], bump=0.4)
        d["cobble"] = _cobble_mat("mz2_cobble", ("#b9ab95", "#a39886", "#c9bba2", "#9a8f80", "#b4a48c"), "#5b5247")
        d["cobble2"] = _cobble_mat("mz2_cobble2", ("#ddd2bd", "#cfc3ab", "#e6dcc8", "#c7b9a0"), "#7a6e60", scale=0.75)
        d["flag"] = _flag_mat("mz2_flag", "#c8bca6", "#b3a68f", "#6f665a")
        d["flag2"] = _flag_mat("mz2_flag2", "#a99f90", "#968c7e", "#5d564d", scale=0.45)
    except Exception:
        d["stone"] = d["stone"]
        d["cap"] = mat("mz2_cap", "#c9c3b5", 0.85)
        d["path"], d["grass2"] = mat("mz2_path", "#b89668", 0.95), mat("mz2_grass", "#5fb043", 0.9)
        d["cobble"] = d["cobble2"] = mat("mz2_cobble", "#b5a891", 0.9)
        d["flag"] = d["flag2"] = mat("mz2_flag", "#c2b6a0", 0.9)
    d.update(
        capd=mat("mz2_capd", "#5d6167", 0.9), course=mat("mz2_course", "#7b7f85", 0.9),
        stone_l=_tone("mz2_stone_l", "#9f9d97"), stone_d=_tone("mz2_stone_d", "#747880"),
        stone_w=_tone("mz2_stone_w", "#a0968a"), chipd=mat("mz2_chip", "#34383d", 0.95),
        crack2=mat("mz2_crack", "#2b2e32", 0.95), stain=mat("mz2_stain", "#6f7470", 0.95),
        quoin=mat("mz2_quoin", "#b9b4a8", 0.88), moss2=mat("mz2_moss", "#3f8a34", 0.95),
        leafv2=(mat("mz2_leaf1", "#2e7d32", 0.85), mat("mz2_leaf2", "#43a047", 0.85), mat("mz2_leaf3", "#7cb342", 0.85)),
        iron2=mat("mz2_iron", "#2a2e35", 0.45), gold=mat("mz2_gold", "#e3b341", 0.35),
        bronze=mat("mz2_bronze", "#b7792f", 0.35), wood2=mat("mz2_wood", "#9a6436", 0.7),
        wood3=mat("mz2_wood3", "#6e4526", 0.8), soil=mat("mz2_soil", "#5a3d26", 0.95),
        water=mat("mz2_water", "#4cb4e6", 0.05, emit=0.35 if d["lit"] else 0.15),
        spray=mat("mz2_spray", "#cdefff", 0.1, emit=0.6),
        pebble=mat("mz2_pebble", "#8f8c86", 0.9), pebble2=mat("mz2_pebble2", "#b4afa5", 0.9),
        puddle2=mat("mz2_puddle", "#2c4453", 0.04),
        flowers=tuple(mat("mz2_fl%d" % i, c, 0.6) for i, c in enumerate(
            ("#ff5c8a", "#ffd23f", "#ffffff", "#9b6cff", "#ff8a3d", "#4fc3f7"))),
        ban_r=mat("mz2_ban_r", "#b3263a", 0.75), ban_b=mat("mz2_ban_b", "#2f4fa8", 0.75),
        ban_g=mat("mz2_ban_g", "#2e7d4f", 0.75), cloth_w=mat("mz2_cloth_w", "#f5efe0", 0.8),
        flame=emit_mat("mz2_flame", "#ff7a1a", 3.2 if d["lit"] else 1.2),
        flame2=emit_mat("mz2_flame2", "#ffb52e", 4.0 if d["lit"] else 1.5),
        coal=mat("mz2_coal", "#3a2a22", 0.9),
    )


def _brick_spans(u_tex, z):
    """The texture brick around (u_tex, z): (u_lo, u_hi, z_lo, z_hi) of its stone face (inside the mortar)."""
    r = int(math.floor(z * _SC / _RH))
    off = 0.5 * _BW if r % 2 == 0 else 0.0
    n = math.floor((u_tex * _SC + off) / _BW)
    return ((n * _BW - off + _MS) / _SC, ((n + 1) * _BW - off - _MS) / _SC,
            (r * _RH + _MS) / _SC, ((r + 1) * _RH - _MS) / _SC)


def stonework(B, m, r, F, u0, u1, h=H, dense=1.0, quoins=True):
    """v2 detail on one wall face (frame F, see fbox) between u0 and u1, all within 0.12 of the face (palms ride
    these walls): odd-coloured blocks lined up with the texture's own bricks, chipped corners, zig-zag cracks, dark
    water stains under the coping and, if quoins, pale corner stones at both ends."""
    ox, oy, tx, ty, nx, ny = F
    sg = tx + ty                                   # +-1: u_tex = ox + oy + sg * u
    lo, hi = min(u0, u1), max(u0, u1)
    L = hi - lo
    if L < 2:
        return

    def brick_at(u, z):
        a, b, z0, z1 = _brick_spans(ox + oy + sg * u, z)
        a, b = sorted(((a - ox - oy) * sg, (b - ox - oy) * sg))
        return a, b, z0, z1
    for _ in range(int(L / 6.0 * dense)):          # odd blocks: lighter / darker / warmer stones, a touch proud
        u, z = r.uniform(lo + 1, hi - 1), r.uniform(3.8, h - 2.6)
        a, b, z0, z1 = brick_at(u, z)
        if a < lo + 0.3 or b > hi - 0.3:
            continue
        mt = r.choice((m["stone_l"], m["stone_d"], m["stone_w"], m["stone_l"]))
        fbox(B, F, (a + b) / 2, 0.04, (z0 + z1) / 2, b - a, 0.1, z1 - z0, mt)
        if r.random() < 0.35:                      # a chipped corner on it
            cu = a + 0.45 if r.random() < 0.5 else b - 0.45
            fbox(B, F, cu, 0.1, z1 - 0.35, 0.9, 0.04, 0.7, m["chipd"])
    for _ in range(int(L / 9.0 * dense)):          # chipped corners on plain stones
        u, z = r.uniform(lo + 1, hi - 1), r.uniform(2.6, h - 2.6)
        a, b, z0, z1 = brick_at(u, z)
        if a < lo or b > hi:
            continue
        cu = a + 0.4 if r.random() < 0.5 else b - 0.4
        cz = z0 + 0.3 if r.random() < 0.5 else z1 - 0.3
        fbox(B, F, cu, 0.02, cz, 0.8, 0.04, 0.6, m["chipd"])
    for _ in range(int(L / 26.0 * dense) + (1 if L > 12 else 0)):     # cracks
        u, z = r.uniform(lo + 2, hi - 2), r.uniform(5, h - 6)
        ang = r.uniform(15, 40) * r.choice((1, -1))
        for _k in range(r.randint(3, 5)):
            seg = r.uniform(1.2, 2.4)
            fbox(B, F, u, 0.03, z - seg / 2, 0.16, 0.05, seg, m["crack2"], ang=ang)
            u += math.sin(math.radians(ang)) * seg
            z -= math.cos(math.radians(ang)) * seg
            ang = -ang * r.uniform(0.6, 1.2)
            if not lo + 0.5 < u < hi - 0.5:
                break
    for _ in range(int(L / 16.0 * dense)):         # water stains running down from the coping
        u, ln, w = r.uniform(lo + 1, hi - 1), r.uniform(4, 15), r.uniform(0.8, 2.2)
        fbox(B, F, u, 0.02, h - 0.7 - ln / 2, w, 0.04, ln, m["stain"])
        fbox(B, F, u + r.uniform(-w / 3, w / 3), 0.025, h - 0.7 - ln - 1.2, w * 0.35, 0.04, 2.6, m["stain"])
    if quoins:                                     # corner stones at the ends, long and short in turn
        for k in range(int(h / (_RH / _SC))):
            z0, z1 = (k * _RH + _MS) / _SC, ((k + 1) * _RH - _MS) / _SC
            ln = 3.0 if k % 2 else 1.9
            for end, d_ in ((lo, 1), (hi, -1)):
                if ln + 0.5 < L / 2:
                    fbox(B, F, end + d_ * ln / 2, 0.05, (z0 + z1) / 2, ln, 0.1, z1 - z0, m["quoin"])


def wall_faces(B, m, a0, b0, a1, b1, h=H, seed=0, dense=1.0):
    """stonework() on both long faces of an axis-aligned wall block (the random maze walls)."""
    r = random.Random(seed)
    if a1 - a0 >= b1 - b0:
        for y, ny in ((b1, 1), (b0, -1)):
            stonework(B, m, r, (0.0, y, 1.0, 0.0, 0.0, float(ny)), a0, a1, h, dense, quoins=False)
    else:
        for x, nx in ((a1, 1), (a0, -1)):
            stonework(B, m, r, (x, 0.0, 0.0, 1.0, float(nx), 0.0), b0, b1, h, dense, quoins=False)


def pilasters(B, m, F, u0, u1, step=20.0, phase=0.0, w=2.6, d=1.1, h=H):
    """v2: buttress pilasters standing d off a wall face every `step` studs (at phase + k * step) between u0 and u1:
    a stone shaft, a pale plinth and capital. Only for faces nobody walks along with a hand on the wall."""
    lo, hi = min(u0, u1), max(u0, u1)
    k = math.ceil((lo - phase) / step)
    while phase + k * step <= hi:
        u = phase + k * step
        fbox(B, F, u, d / 2, h / 2, w, d, h, m["stone"])
        fbox(B, F, u, (d + 0.5) / 2, 1.6, w + 0.8, d + 0.5, 3.2, m["cap"])
        fbox(B, F, u, (d + 0.4) / 2, h - 1.6, w + 0.6, d + 0.4, 1.1, m["cap"])
        fbox(B, F, u, (d + 0.2) / 2, h - 2.6, w + 0.3, d + 0.2, 0.6, m["capd"])
        k += 1


def wall_foot(B, m, r, F, u0, u1, depth=1.6, tall=True, flowers=True):
    """v2: a green strip along a wall's foot (flat grass, then tufts, moss and, if tall, ferns and flowers).
    tall=False keeps everything under 0.3 (the hall lanes: only flat grass and short tufts)."""
    lo, hi = min(u0, u1), max(u0, u1)
    L = hi - lo
    fbox(B, F, (lo + hi) / 2, depth / 2, 0.075, L, depth, 0.03, m["grass2"])
    for _ in range(int(L / (1.2 if tall else 1.8))):
        u, n = r.uniform(lo, hi), r.uniform(0.15, depth * (0.9 if tall else 0.6))
        bl = r.uniform(0.6, 1.8) if tall else r.uniform(0.12, 0.28)
        for _k in range(r.randint(2, 4)):                  # each blade a step out: a tuft's blades shared one plane
            fbox(B, F, u + r.uniform(-0.3, 0.3), n + 0.03 * _k, bl / 2, 0.2, 0.14, bl, r.choice(m["leafv2"]),
                 ang=r.uniform(-25, 25))
    if tall and flowers:
        for _ in range(int(L / 5)):
            u, n = r.uniform(lo, hi), r.uniform(0.4, depth)
            fl = r.choice(m["flowers"])
            for _k in range(r.randint(2, 4)):
                st = r.uniform(0.6, 1.3)
                uu, nn = u + r.uniform(-0.6, 0.6), n + r.uniform(-0.3, 0.3)
                fbox(B, F, uu, nn, st / 2, 0.12, 0.12, st, m["leafv2"][1])
                fbox(B, F, uu, nn, st + 0.15, 0.5, 0.5, 0.3, fl)


def hall_floor(m, x0, x1, y0, y1, seed=0):
    """v2 hall floor (its own mesh, no shadows): a worn, flat dirt path down the middle, grass strips at both wall
    feet (flat, with tufts under 0.3 only in the last half stud by the wall), small flat stones, moss and puddles.
    Nothing between x0 + 0.5 and x1 - 0.5 is taller than 0.3 (kids run there)."""
    r = random.Random(seed * 53 + 7)
    G = Batch("mz2_hall_floor")
    y = y0
    while y < y1:                                       # the worn path, a little wavy
        ln = r.uniform(5, 9)
        G.box((r.uniform(-0.7, 0.7), y + ln / 2, 0.064), (r.uniform(6.0, 8.0), ln + 0.6, 0.008), m["path"],
              yaw=r.uniform(-3, 3))
        y += ln
    for sx in (-1, 1):                                  # grass at the wall feet
        xa = sx * (abs(x1) - 0.05)
        G.box((xa - sx * 0.9, (y0 + y1) / 2, 0.072), (1.8, y1 - y0, 0.012), m["grass2"])
        for _ in range(int((y1 - y0) / 1.1)):
            yy, bl = r.uniform(y0, y1), r.uniform(0.12, 0.28)
            G.box((xa - sx * r.uniform(0.08, 0.45), yy, bl / 2), (0.16, 0.16, bl), r.choice(m["leafv2"]),
                  yaw=r.uniform(0, 90))
        for _ in range(int((y1 - y0) / 7)):             # moss creeping out from the foot
            G.box((xa - sx * r.uniform(1.2, 2.6), r.uniform(y0, y1), 0.074), (r.uniform(0.8, 2.0), r.uniform(1.5, 4.0),
                  0.012), m["moss2"], yaw=r.uniform(-20, 20))
    A = (x1 - x0) * (y1 - y0)
    for _ in range(int(A / 26)):                        # small flat stones (<= 0.16 tall)
        sz = r.uniform(0.25, 0.8)
        G.box((r.uniform(x0 + 1, x1 - 1), r.uniform(y0, y1), 0.08), (sz, sz * r.uniform(0.6, 1.2), 0.16),
              r.choice((m["pebble"], m["pebble2"])), yaw=r.uniform(0, 90))
    for _ in range(int(A / 420) + 1):                   # puddles (flat)
        G.box((r.uniform(x0 + 2, x1 - 2), r.uniform(y0, y1), 0.078), (r.uniform(1.4, 3.2), r.uniform(1.8, 4.0), 0.01),
              m["puddle2"], yaw=r.uniform(0, 90))
    G.build(shadows=False)


def _lanterns_v2(points, lit, night, energy):
    """v2 wall lanterns: an iron wall plate, a bracket arm, a caged glass box with a pyramid roof and a finial, ~1.5
    off the wall at most. Lit: warm soft point lights (1.6x the old energy)."""
    B = Batch("mz2_lanterns")
    iron = mat("mz2_lant_iron", "#262a31", 0.45)
    glow = emit_mat("mz2_lant_glow", "#ffc35a", 7.0 if lit else 1.4)
    for (x, y, z, fx, fy) in points:
        sx, sy = -fy, fx

        def P(o, s, dz):
            return (x + fx * o + sx * s, y + fy * o + sy * s, z + dz)

        def sz(o, s, zz):
            return (abs(fx) * o + abs(fy) * s, abs(fy) * o + abs(fx) * s, zz)
        B.box(P(0.08, 0, 0.6), sz(0.16, 1.2, 2.4), iron)                    # wall plate
        B.box(P(0.55, 0, 1.55), sz(1.1, 0.24, 0.24), iron)                  # bracket arm
        B.box(P(0.45, 0, 1.0), sz(0.2, 0.2, 1.0), iron)                     # its brace
        o = 0.85
        B.box(P(o, 0, 0), sz(0.92, 0.92, 1.35), glow)
        B.box(P(o, 0, -0.78), sz(1.2, 1.2, 0.22), iron)
        B.box(P(o, 0, 0.76), sz(1.24, 1.24, 0.2), iron)
        for a in (-0.52, 0.52):
            for b in (-0.52, 0.52):
                B.box(P(o + a, b, 0), sz(0.14, 0.14, 1.45), iron)
        B.cone(P(o, 0, 0.86), 0.92, 0.0, 0.65, iron, 4, math.pi / 4)        # roof
        B.box(P(o, 0, 1.62), sz(0.2, 0.2, 0.3), iron)                       # finial
        B.box(P(o, 0, -1.0), sz(0.3, 0.3, 0.25), iron)
    B.build()
    if lit:
        try:
            import bpy
            for (x, y, z, fx, fy) in points:
                Lt = bpy.data.lights.new("mz2_lant", "POINT")
                Lt.energy = energy * 1.6
                Lt.color = (1.0, 0.72, 0.38)
                Lt.shadow_soft_size = 1.2
                ob = bpy.data.objects.new("mz2_lant", Lt)
                bpy.context.scene.collection.objects.link(ob)
                ob.location = (x + fx * 1.9, y + fy * 1.9, z + 0.2)
        except Exception:
            pass


# ---------------------------------------------------------------- v2 town

HOUSE_V2 = ("#ffd166", "#8ecae6", "#f6a6b8", "#b5e08f", "#cdb4f0", "#ffb38a", "#fff1c1", "#93dccf", "#f7c9a3")
ROOF_V2 = ("#d64545", "#2f6fbf", "#e07b28", "#2a9d8f", "#8e4bb5", "#c2410c", "#3b5ba5", "#c23b6b")
SHUT_V2 = ("#2f6fbf", "#2a9d8f", "#d64545", "#5b3fa0", "#3c8d4f", "#e07b28")


def _house_mats(lit):
    return dict(
        body=[mat("mz2_house_%d" % i, c, 0.8) for i, c in enumerate(HOUSE_V2)],
        roof=[mat("mz2_roof_%d" % i, c, 0.7) for i, c in enumerate(ROOF_V2)],
        shut=[mat("mz2_shut_%d" % i, c, 0.6) for i, c in enumerate(SHUT_V2)],
        trim=mat("mz2_trim", "#fbf7ef", 0.6), found=mat("mz2_found", "#8d8a84", 0.9),
        brick=mat("mz2_chim", "#a0523d", 0.85), dark=mat("mz2_roofdark", "#3b2f2a", 0.8),
        glass=emit_mat("mz2_win_lit", "#ffd27a", 2.6) if lit else mat("mz2_win", "#9fd3ec", 0.12, emit=0.25),
        door=[mat("mz2_door_%d" % i, c, 0.6) for i, c in enumerate(("#8a5a35", "#b23a3a", "#2f5f8a", "#3c7d4f"))],
        knob=mat("mz2_knob", "#e3b341", 0.3), box=mat("mz2_fbox", "#7a4a2a", 0.8),
        flowers=[mat("mz2_hfl_%d" % i, c, 0.6) for i, c in enumerate(("#ff5c8a", "#ffd23f", "#ffffff", "#9b6cff"))],
        leaf=mat("mz2_hleaf", "#3f9a3a", 0.85))


class _LF:
    """A local frame for building furniture: u right, v forward (the front faces +v), z up; yaw like Batch.box."""

    def __init__(self, B, x, y, yaw):
        self.B, self.x, self.y, self.yaw = B, x, y, yaw
        self.c, self.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def P(self, u, v, z):
        return (self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c, z)

    def V(self, u, v, z):
        return (u * self.c - v * self.s, u * self.s + v * self.c, z)

    def box(self, u, v, z, su, sv, sz, mt, yaw=0.0):
        self.B.box(self.P(u, v, z), (su, sv, sz), mt, yaw=self.yaw + yaw)

    def mesh(self, pts, faces, mt):
        self.B.mesh([self.P(*p) for p in pts], faces, mt)

    def obox(self, c, ux, uy, uz, size, mt):
        self.B.obox(self.P(*c), self.V(*ux), self.V(*uy), self.V(*uz), size, mt)


def _window(F, u, v, z, s, along_u, out, hm, r, box=True):
    """A framed window on a house face: frame, glowing / glassy pane, cross bars, shutters, sill, flower box."""
    def bx(a, n, zz, sa, sn, sz, mt):
        if along_u:
            F.box(u + a, v + out * n, zz, sa, sn, sz, mt)
        else:
            F.box(u + out * n, v + a, zz, sn, sa, sz, mt)
    bx(0, 0.06, z, 2.1 * s, 0.22, 2.5 * s, hm["trim"])
    bx(0, 0.12, z, 1.6 * s, 0.2, 2.0 * s, hm["glass"])
    bx(0, 0.2, z, 0.16 * s, 0.12, 2.0 * s, hm["trim"])
    bx(0, 0.2, z, 1.6 * s, 0.12, 0.16 * s, hm["trim"])
    sh = r.choice(hm["shut"])
    for sd in (-1, 1):
        bx(sd * 1.5 * s, 0.1, z, 0.75 * s, 0.14, 2.3 * s, sh)
    bx(0, 0.25, z - 1.35 * s, 2.4 * s, 0.5, 0.22, hm["trim"])
    if box:
        bx(0, 0.45, z - 1.75 * s, 2.0 * s, 0.6, 0.55 * s, hm["box"])
        for k in range(4):
            bx((k - 1.5) * 0.5 * s, 0.45, z - 1.35 * s, 0.42 * s, 0.42, 0.4 * s, r.choice(hm["flowers"]))
        bx(0, 0.5, z - 1.45 * s, 2.0 * s, 0.4, 0.25 * s, hm["leaf"])


def house_v2(B, m, rng, x, y, yaw, s, hm):
    """v2 cottage at (x, y), front facing local +y turned by yaw (0/90/180/270 like houses()), scale s: a stone
    footing, a bright body (one or two storeys), white corner boards, a gabled roof with overhang and ridge, a brick
    chimney, a door with frame, porch roof and step, framed windows with shutters and flower boxes on the front and
    sides. Its own random stream (from the spot), so every house keeps its look."""
    r = random.Random(int(x * 31 + y * 17 + 5))
    F = _LF(B, x, y, yaw)
    W = 12.0 * s * r.choice((0.9, 1.0, 1.15))
    D = 10.0 * s
    two = r.random() < 0.5
    h = (11.5 if two else 7.0) * s
    body, roof = r.choice(hm["body"]), r.choice(hm["roof"])
    F.box(0, 0, 0.4 * s, W + 0.5, D + 0.5, 0.8 * s, hm["found"])
    F.box(0, 0, h / 2, W, D, h, body)
    for su in (-1, 1):
        for sv in (-1, 1):
            F.box(su * (W / 2 - 0.25), sv * (D / 2 - 0.25), h / 2, 0.7, 0.7, h, hm["trim"])
    F.box(0, 0, h + 0.15, W + 0.3, D + 0.3, 0.3, hm["trim"])
    if two:
        F.box(0, 0, h * 0.5, W + 0.25, D + 0.25, 0.35, hm["trim"])
    rise, over = D * 0.42, 0.9 * s
    F.mesh([(-W / 2, D / 2, h), (W / 2, D / 2, h), (W / 2, 0, h + rise), (-W / 2, 0, h + rise), (-W / 2, -D / 2, h),
            (W / 2, -D / 2, h)], [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)], body)
    a, b = D / 2 + over, rise + over * rise / (D / 2)
    Lr = math.hypot(a, b)
    for sv in (1, -1):
        dv, dz = -sv * a / Lr, b / Lr
        nv, nz = sv * b / Lr, a / Lr
        c = (0, sv * a / 2 + nv * 0.25, h - over * rise / (D / 2) + b / 2 + nz * 0.25)
        F.obox(c, (1, 0, 0), (0, dv, dz), (0, nv, nz), (W + 2 * over, Lr, 0.5), roof)
    F.box(0, 0, h + rise + 0.25, W + 2 * over + 0.2, 0.8, 0.5, hm["dark"])
    cu = r.choice((-1, 1)) * W * 0.28
    F.box(cu, -D * 0.22, h + rise * 0.55 + 1.2, 1.5 * s, 1.5 * s, rise * 0.9 + 2.4, hm["brick"])
    F.box(cu, -D * 0.22, h + rise + 1.8 + 0.5 * s, 1.9 * s, 1.9 * s, 0.4, hm["dark"])
    ud = r.choice((0.0, -W * 0.25, W * 0.25))
    F.box(ud, D / 2 + 0.08, 2.0 * s, 2.4 * s, 0.25, 4.1 * s, hm["trim"])
    F.box(ud, D / 2 + 0.16, 1.85 * s, 1.7 * s, 0.22, 3.7 * s, r.choice(hm["door"]))
    F.box(ud + 0.5 * s, D / 2 + 0.32, 1.8 * s, 0.25, 0.25, 0.25, hm["knob"])
    F.box(ud, D / 2 + 0.7, 0.2, 3.0 * s, 1.4, 0.4, hm["found"])
    F.obox((ud, D / 2 + 0.75, 4.55 * s), (1, 0, 0), (0, 0.94, -0.34), (0, 0.34, 0.94), (3.2 * s, 1.7, 0.3), roof)
    for zz in ((2.9 * s, 8.0 * s) if two else (3.2 * s,)):
        us = [u for u in (-W * 0.32, 0.0, W * 0.32) if abs(u - ud) > 2.8 * s or zz > 4 * s]
        if zz > 4 * s:
            us = (-W * 0.26, W * 0.26) if W < 12 * s else (-W * 0.32, 0.0, W * 0.32)
        for u in us:
            _window(F, u, D / 2, zz + (1.0 * s if zz < 4 * s else 0), s, True, 1, hm, r)
        for su in (-1, 1):
            _window(F, su * W / 2, 0.0, zz + (1.0 * s if zz < 4 * s else 0), s, False, su, hm, r, box=False)


def tree_v2(B, x, y, s, r, mats):
    """v2 trees: mostly round leafy trees in three greens, some in blossom, some blocky pines."""
    import sets_school as K
    from sets import voxel_pine
    k = r.random()
    if k < 0.16:
        voxel_pine(B, x, y, s * 0.75, mats["pine"], mats["trunk"])
    else:
        leaf = mats["blossom"] if k < 0.3 else r.choice(mats["leaf"])
        K._round_tree(B, x, y, s, leaf, mats["trunk"], r)


def tree_mats():
    return dict(leaf=[mat("mz2_tl_%d" % i, c, 0.85) for i, c in enumerate(("#3f9a3a", "#58b443", "#2f8a3e"))],
                blossom=mat("mz2_blossom", "#f7a8c4", 0.8), pine=mat("mz2_pine", "#2f7a44", 0.85),
                trunk=mat("mz2_trunk", "#7a4f2c", 0.8))


def fountain(m, x, y, s=1.0):
    """v2 town fountain (its own mesh; returns the objects so the set can make it an occluder): an octagonal stone
    basin with a pale rim, water, a pedestal with an upper bowl, falling water, a spout and a gold finial.
    ~12.4 * s across, ~9 * s tall."""
    B = Batch("mz2_fountain")
    st, rim, wat, spr = m["stone_l"], m["cap"], m["water"], m["spray"]
    B.cone((x, y, 0), 6.6 * s, 6.6 * s, 0.35, m["flag2"], 8, math.pi / 8)            # step
    B.cone((x, y, 0.35), 5.8 * s, 5.8 * s, 1.0 * s, st, 8, math.pi / 8)               # basin wall
    B.cone((x, y, 0.35), 5.2 * s, 5.2 * s, 1.05 * s, wat, 8, math.pi / 8)             # water inside it
    ap, el = 5.8 * s * math.cos(math.pi / 8), 2 * 5.8 * s * math.sin(math.pi / 8)
    for k in range(8):                                                                  # the rim, edge by edge
        a = k * math.pi / 4
        B.box((x + (ap - 0.35 * s) * math.cos(a), y + (ap - 0.35 * s) * math.sin(a), 0.35 + 1.25 * s),
              (0.9 * s, el + 0.5, 0.55 * s), rim, yaw=math.degrees(a))
    B.cone((x, y, 1.0 * s), 1.1 * s, 0.85 * s, 3.8 * s, st, 8)                         # pedestal
    B.cone((x, y, 4.8 * s), 1.0 * s, 2.8 * s, 0.9 * s, rim, 10)                        # upper bowl
    B.cone((x, y, 5.6 * s), 2.45 * s, 2.45 * s, 0.12, wat, 10)
    B.cone((x, y, 5.7 * s), 0.55 * s, 0.4 * s, 1.6 * s, st, 8)                         # spout column
    B.cone((x, y, 7.3 * s), 0.75 * s, 0.75 * s, 0.4 * s, m["gold"], 8)
    B.cone((x, y, 7.7 * s), 0.75 * s, 0.0, 1.1 * s, m["gold"], 8)                       # gold finial
    for k in range(8):                                                                  # water falling from the bowl
        a = k * math.pi / 4 + 0.2
        B.box((x + 2.55 * s * math.cos(a), y + 2.55 * s * math.sin(a), 1.4 * s + 2.0 * s), (0.35 * s, 0.35 * s, 4.0 * s),
              spr, yaw=math.degrees(a))
    for k in range(4):                                                                  # spray arcs from the spout
        a = k * math.pi / 2 + 0.6
        for j in range(4):
            t = (j + 0.5) / 4
            B.box((x + (0.6 + 1.6 * t) * s * math.cos(a), y + (0.6 + 1.6 * t) * s * math.sin(a),
                   (7.2 + 1.2 * math.sin(math.pi * t) - 1.4 * t) * s), (0.3 * s, 0.3 * s, 0.4 * s), spr)
    return B.build()


def stall(B, m, x, y, yaw, stripe, r):
    """v2 market stall, front toward local +y: a wooden counter with crates of fruit, four posts, a striped awning
    sloping to the front with a scalloped edge, a name board. ~6.4 wide x 3.6 deep x 6.6 tall."""
    F = _LF(B, x, y, yaw)
    wd, w3 = m["wood2"], m["wood3"]
    F.box(0, 0.2, 1.3, 6.0, 2.4, 2.6, wd)
    F.box(0, 1.45, 1.3, 6.1, 0.12, 2.3, w3)
    for k in range(5):
        F.box(-2.4 + k * 1.2, 1.53, 1.3, 0.12, 0.08, 2.3, wd)
    F.box(0, 0.2, 2.68, 6.3, 2.7, 0.16, w3)
    fruit = (m["flowers"][0], m["flowers"][1], m["flowers"][4], m["leafv2"][2], mat("mz2_apple", "#d62828", 0.5))
    for k in range(4):                                                                  # crates of fruit
        u = -2.25 + k * 1.5
        F.box(u, 0.6, 3.05, 1.3, 1.1, 0.55, m["wood2"])
        mt = fruit[(k + r.randrange(5)) % 5]
        for a in (-0.35, 0.0, 0.35):
            for b in (-0.25, 0.25):
                F.box(u + a, 0.6 + b, 3.45, 0.34, 0.34, 0.34, mt)
    for su in (-1, 1):
        for sv in (-1, 1):
            F.box(su * 3.0, sv * 1.6 + 0.2, 3.1 if sv < 0 else 2.6, 0.3, 0.3, 6.2 if sv < 0 else 5.2, w3)
    for k in range(8):                                                                  # striped awning
        mt = stripe if k % 2 == 0 else m["cloth_w"]
        F.obox((-2.8 + k * 0.8, 0.6, 5.85), (1, 0, 0), (0, 0.94, -0.33), (0, 0.33, 0.94), (0.8, 4.2, 0.14), mt)
        F.box(-2.8 + k * 0.8, 2.6, 5.05, 0.8, 0.12, 0.7, mt)
    F.box(0, -1.45, 6.6, 4.2, 0.2, 1.1, w3)
    F.box(0, -1.35, 6.6, 3.6, 0.1, 0.7, m["cloth_w"])


def flower_bed(B, m, r, x, y, w, d, round_=False):
    """v2 raised flower bed: a stone kerb, soil, leafy clumps and bright flower heads (~1.6 tall at most)."""
    if round_:
        B.cone((x, y, 0), w / 2, w / 2, 0.6, m["stone_l"], 10)
        B.cone((x, y, 0.6), w / 2 - 0.35, w / 2 - 0.35, 0.05, m["soil"], 10)
        n = int(w * w / 2.2)
    else:
        B.box((x, y, 0.3), (w, d, 0.6), m["stone_l"])
        B.box((x, y, 0.62), (w - 0.6, d - 0.6, 0.05), m["soil"])
        n = int(w * d / 1.1)
    for _ in range(n):
        if round_:
            a, rr = r.uniform(0, 6.283), (w / 2 - 0.6) * math.sqrt(r.random())
            px, py = x + rr * math.cos(a), y + rr * math.sin(a)
        else:
            px, py = x + r.uniform(-w / 2 + 0.5, w / 2 - 0.5), y + r.uniform(-d / 2 + 0.5, d / 2 - 0.5)
        if r.random() < 0.45:
            sz = r.uniform(0.6, 1.1)
            B.box((px, py, 0.65 + sz * 0.4), (sz, sz, sz * 0.8), r.choice(m["leafv2"]), yaw=r.uniform(0, 90))
        else:
            st = r.uniform(0.5, 1.0)
            B.box((px, py, 0.65 + st / 2), (0.12, 0.12, st), m["leafv2"][1])
            B.box((px, py, 0.7 + st), (0.55, 0.55, 0.32), r.choice(m["flowers"]), yaw=r.uniform(0, 90))


def _seg(B, a, b, w, mt):
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-6:
        return
    ux = (dx / L, dy / L, dz / L)
    hz = math.hypot(ux[0], ux[1])
    uy = (-ux[1] / hz, ux[0] / hz, 0.0) if hz > 1e-6 else (0.0, 1.0, 0.0)
    uz = (ux[1] * uy[2] - ux[2] * uy[1], ux[2] * uy[0] - ux[0] * uy[2], ux[0] * uy[1] - ux[1] * uy[0])
    B.obox(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), ux, uy, uz, (L, w, w), mt)


def bunting(B, m, a, b, sag=1.4, bulbs=None):
    """v2 bunting between two points: a sagging line with bright triangular flags, and (bulbs: an emissive
    material) little lights between them for dusk / night."""
    L = math.dist(a[:2], b[:2])
    n = max(3, int(L / 1.5))
    cols = m["flowers"] + (m["ban_b"],)
    pts = []
    for k in range(n + 1):
        t = k / n
        pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                    a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)))
    line = m["iron2"]
    hx, hy = (b[0] - a[0]) / max(L, 1e-6), (b[1] - a[1]) / max(L, 1e-6)
    for k in range(n):
        _seg(B, pts[k], pts[k + 1], 0.08, line)
        p, q = pts[k], pts[k + 1]
        c = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2)
        if k % 2 == 0 or bulbs is None:
            B.mesh([(c[0] - hx * 0.45, c[1] - hy * 0.45, c[2]), (c[0] + hx * 0.45, c[1] + hy * 0.45, c[2]),
                    (c[0], c[1], c[2] - 1.05)], [(0, 1, 2)], cols[k % len(cols)])
        else:
            B.box((c[0], c[1], c[2] - 0.25), (0.3, 0.3, 0.38), bulbs)


def lamp_post(B, m, x, y, glow, h=9.0):
    """v2 street lamp: a stone plinth, a dark tapered post with collars, a lantern head with a pyramid roof."""
    ir = m["iron2"]
    B.box((x, y, 0.4), (1.3, 1.3, 0.8), m["stone_l"])
    B.cone((x, y, 0.8), 0.32, 0.2, h - 1.4, ir, 8)
    for z in (1.2, h * 0.55):
        B.cone((x, y, z), 0.45, 0.45, 0.3, ir, 8)
    B.box((x, y, h - 0.55), (1.0, 1.0, 0.2), ir)
    B.box((x, y, h + 0.2), (0.85, 0.85, 1.3), glow)
    for a in (-0.45, 0.45):
        for b in (-0.45, 0.45):
            B.box((x + a, y + b, h + 0.2), (0.12, 0.12, 1.4), ir)
    B.cone((x, y, h + 0.85), 0.9, 0.0, 0.7, ir, 4, math.pi / 4)
    B.box((x, y, h + 1.65), (0.2, 0.2, 0.3), ir)


def banner(B, m, F, u, z_top, length, cloth, emblem=True):
    """v2 hanging banner on a wall face (frame F): an iron pole on two brackets, a cloth with a pale trim and a
    swallow-tailed foot and a gold emblem. Stands <= 0.6 off the face."""
    fbox(B, F, u, 0.42, z_top, 4.6, 0.2, 0.2, m["iron2"])
    for a in (-2.0, 2.0):
        fbox(B, F, u + a, 0.22, z_top + 0.1, 0.2, 0.44, 0.2, m["iron2"])
        fbox(B, F, u + a * 1.17, 0.42, z_top, 0.35, 0.35, 0.35, m["gold"])
    fbox(B, F, u, 0.3, z_top - length / 2, 3.6, 0.1, length, cloth)
    for a in (-1.7, 1.7):
        fbox(B, F, u + a, 0.34, z_top - length / 2, 0.25, 0.1, length, m["cloth_w"])
    for a in (-0.95, 0.95):
        fbox(B, F, u + a, 0.3, z_top - length - 0.9, 1.7, 0.1, 1.9, cloth, ang=12 if a > 0 else -12)
    if emblem:
        fbox(B, F, u, 0.37, z_top - length * 0.38, 1.9, 0.06, 1.9, m["gold"], ang=45)
        fbox(B, F, u, 0.4, z_top - length * 0.38, 1.0, 0.06, 1.0, cloth, ang=45)
        fbox(B, F, u, 0.43, z_top - length * 0.38, 0.4, 0.06, 0.4, m["gold"], ang=45)


def brazier(B, m, x, y, z, s=1.0):
    """v2 brazier: an iron bowl on a short stem and three flame tongues (bright when m["lit"])."""
    B.cone((x, y, z), 0.6 * s, 0.4 * s, 0.6 * s, m["iron2"], 8)
    B.cone((x, y, z + 0.6 * s), 0.7 * s, 1.5 * s, 0.9 * s, m["iron2"], 10)
    B.cone((x, y, z + 1.45 * s), 1.3 * s, 1.3 * s, 0.1, m["coal"], 10)
    for k, (a, rr, hh) in enumerate(((0.0, 0.0, 2.4), (2.1, 0.55, 1.6), (4.2, 0.55, 1.7), (1.0, 0.6, 1.3))):
        fx, fy = x + rr * s * math.cos(a), y + rr * s * math.sin(a)
        B.cone((fx, fy, z + 1.5 * s), 0.55 * s, 0.0, hh * s, m["flame"] if k else m["flame2"], 6, a)
    return (x, y, z + 2.6 * s)


def light(loc, color, energy, radius=1.0, shadow=True):
    try:
        import bpy
        Lt = bpy.data.lights.new("mz2_light", "POINT")
        Lt.energy, Lt.color, Lt.shadow_soft_size = energy, color, radius
        Lt.use_shadow = shadow
        ob = bpy.data.objects.new("mz2_light", Lt)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc
        return ob
    except Exception:
        return None


# ---------------------------------------------------------------- v2 mood (sun, sky, haze, moon)

DUSK_SKY = [(0.0, "#ffd27a"), (0.035, "#ff8f4a"), (0.11, "#f0587a"), (0.3, "#9a40b0"), (0.6, "#4a2a8c"),
            (1.0, "#1d1854")]
DUSK_CLOUDS = [(0.5, "#c8649a"), (0.75, "#ffc08a")]
SUNRISE_SKY = [(0.0, "#ffd7b0"), (0.05, "#ffc2a6"), (0.15, "#f3c3d6"), (0.38, "#9cc4f0"), (1.0, "#4b86dc")]
SUNRISE_CLOUDS = [(0.5, "#f4c2bf"), (0.75, "#fff6ec")]


def _disc(name, loc, normal, radius, material, sides=32):
    B = Batch(name)
    B.cone((0, 0, 0), radius, radius, 0.01, material, sides)
    from mathutils import Vector
    obs = B.build(shadows=False)
    for ob in obs:
        ob.location = loc
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Vector(normal).to_track_quat("Z", "Y")
        ob.visible_shadow = False
        try:
            ob.visible_diffuse = ob.visible_glossy = False     # a sky picture: lights nothing
        except Exception:
            pass
    return obs


def sky_disc(direction, radius_deg, color, strength, halo=None, dist=1800.0, craters=False):
    """A big glowing disc in the sky (moon or sun) dist studs out along direction, facing the origin; halo:
    (colour, size x, alpha) a soft ring behind it."""
    from sets import emit_mat as em
    d = direction
    n = math.sqrt(sum(v * v for v in d))
    d = (d[0] / n, d[1] / n, d[2] / n)
    back = (-d[0], -d[1], -d[2])
    R = dist * math.tan(math.radians(radius_deg))
    _disc("mz2_skydisc", (d[0] * dist, d[1] * dist, d[2] * dist), back, R, em("mz2_disc", color, strength))
    if craters:
        cm = em("mz2_crater", "#cfcab8", strength * 0.8)
        for (a, b, rr) in ((0.3, 0.25, 0.22), (-0.35, -0.1, 0.16), (0.05, -0.42, 0.12), (-0.1, 0.4, 0.1)):
            up = (0.0, 0.0, 1.0)
            sx = (d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0])
            ln = math.sqrt(sum(v * v for v in sx)) or 1.0
            sx = tuple(v / ln for v in sx)
            sz = (sx[1] * d[2] - sx[2] * d[1], sx[2] * d[0] - sx[0] * d[2], sx[0] * d[1] - sx[1] * d[0])
            p = tuple(d[i] * (dist - 2.0) + (sx[i] * a + sz[i] * b) * R for i in range(3))
            _disc("mz2_crater", p, back, R * rr, cm, 16)
    if halo:                                            # opaque rings a little brighter than the sky behind
        for j, (hc, k) in enumerate(halo):
            dd = dist + 20 * (j + 1)
            _disc("mz2_halo", (d[0] * dd, d[1] * dd, d[2] * dd), back, R * k, em("mz2_halo", hc, 1.0), 48)


def mood(lk, moon=(0.22, -1.0, 0.5), sunrise=False, elev=None, far=False):
    """v2 lighting per look, set after sets.build made the sun and sky (call it from a set's build):
    night = a cooler, lower moonlight key, a blue-grey mist in the distance and a big moon (moon: its direction);
    dusk = a stronger, lower orange sun (longer shadows), a purple-to-orange sky, a rose haze;
    day = a touch more sun; sunrise=True (with a day look) = a low peach sun, a pink-to-blue sky, a warm haze
    (the ambient stays the day's blue: an orange key with a purple ambient turns faces magenta).
    elev: the sun's (moon's) elevation instead of the look's v2 one; far=True (aerials): the haze starts far out."""
    try:
        import bpy
        from mathutils import Vector
        import sets as S
    except Exception:
        return
    name = lk.get("name")
    night = name == "night" or bool(lk.get("night"))
    suns = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN"]

    def aim(o, az, el):
        a, e = math.radians(az), math.radians(el)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e),
                                        math.sin(e))).to_track_quat("Z", "Y")
    s0 = lk.get("sun", {})
    if night:
        for o in suns:
            o.data.color = S.hexcol("#a9bfff")[:3]
            o.data.energy = s0.get("energy", 4.5) * 0.9
            aim(o, s0.get("az", 35.0), elev or 42.0)
        if lk.get("haze"):
            lk["haze"] = dict(color="#223a5e", start=38.0, scale=120.0, max=0.72)
        sky_disc(moon, 1.5, "#fbf6e2", 2.2, halo=(("#1b2944", 1.5), ("#111b30", 2.3)), craters=True)
    elif name == "dusk":
        for o in suns:
            o.data.color = S.hexcol("#ff9440")[:3]
            o.data.energy = s0.get("energy", 3.2) * 1.3
            aim(o, s0.get("az", -70.0), elev or 10.0)
        S.sky(bpy.context.scene, "day", dict(lk, sky=DUSK_SKY, clouds=DUSK_CLOUDS))
        if lk.get("haze"):
            lk["haze"] = dict(color="#e2808c", start=55.0, scale=150.0, max=0.6)
        a = math.radians(s0.get("az", -70.0))
        sky_disc((-math.sin(a), math.cos(a), math.tan(math.radians(6.0))), 2.4, "#ffe08a", 3.0,
                 halo=(("#ffb36a", 1.4), ("#ff9460", 2.0)))
    elif sunrise:
        for o in suns:
            o.data.color = S.hexcol("#ffd6a6")[:3]
            o.data.energy = s0.get("energy", 2.75) * 1.1
            aim(o, s0.get("az", -38.0), elev or 20.0)
        S.sky(bpy.context.scene, "day", dict(lk, sky=SUNRISE_SKY, clouds=SUNRISE_CLOUDS))
        if lk.get("haze"):
            lk["haze"] = dict(color="#f3d8cc", start=70.0, scale=180.0, max=0.55)
    else:
        for o in suns:
            o.data.energy = s0.get("energy", 2.75) * 1.08
            if elev:
                aim(o, s0.get("az", -38.0), elev)
    if far and lk.get("haze"):
        lk["haze"] = dict(lk["haze"], start=350.0, scale=700.0, max=0.4)
