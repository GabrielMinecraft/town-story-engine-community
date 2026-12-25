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
"""
import math
import random

from sets import Batch, mat, emit_mat, _noise_mat, _brick_mat

H = 36.0
T = 3.0


class _Plain(Exception):
    """materials(): not overgrown, use the plain stone / dirt / grass."""


def _rich_stone(name, c1, c2, mortar, scale=0.17):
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
    br.inputs["Mortar Size"].default_value = 0.04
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
    return dict(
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


def wall(B, m, x0, y0, x1, y1, h=H, grooves=False):
    cx, cy, sx, sy = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0), abs(y1 - y0)
    B.box((cx, cy, h / 2), (sx, sy, h), m["stone"])
    B.box((cx, cy, h + 0.4), (sx + 0.6, sy + 0.6, 0.8), m["cap"])
    B.box((cx, cy, 0.6), (sx + 0.5, sy + 0.5, 1.2), m["moss"])
    B.box((cx, cy, 2.2), (sx + 0.2, sy + 0.2, 2.0), m["grime"])           # damp dark band above the moss
    if grooves:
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
    for _ in range(max(1, int(L / 5.0 * dense))):                       # ivy curtains from the top
        u = rng.uniform(lo, hi)
        ln = rng.uniform(7, h * 0.85)
        w = rng.uniform(2.0, 5.0)
        fbox(B, F, u, 0.2, h - ln / 2, w, 0.4, ln, rng.choice(leaves))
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
    for _ in range(n):
        x = rng.uniform(min(x0, x1) + 1.5, max(x0, x1) - 1.5)
        L = rng.uniform(6, z1 * 0.8)
        w = rng.uniform(1.5, 3.5)
        B.box((x, y + face * 0.15, z1 - L / 2), (w, 0.3, L), m["ivy"] if rng.random() < 0.6 else m["ivy2"])
        for k in range(3):                                   # leafy clumps
            B.box((x + rng.uniform(-w / 2, w / 2), y + face * 0.3, z1 - rng.uniform(0, L)), (1.1, 0.5, 1.1), m["ivy2"])


def ivy_x(B, m, rng, y0, y1, x, z1, face, n=None):
    n = n or max(1, int(abs(y1 - y0) / 7))
    for _ in range(n):
        y = rng.uniform(min(y0, y1) + 1.5, max(y0, y1) - 1.5)
        L = rng.uniform(6, z1 * 0.8)
        w = rng.uniform(1.5, 3.5)
        B.box((x + face * 0.15, y, z1 - L / 2), (0.3, w, L), m["ivy"] if rng.random() < 0.6 else m["ivy2"])
        for k in range(3):
            B.box((x + face * 0.3, y + rng.uniform(-w / 2, w / 2), z1 - rng.uniform(0, L)), (0.5, 1.1, 1.1), m["ivy2"])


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
        if near and rng.random() < ivy_p:
            if a1 - a0 > b1 - b0:
                ivy(B, m, rng, a0, a1, b1, h, 1, n=1)
            else:
                ivy_x(B, m, rng, b0, b1, a1, h, 1, n=1)
    return segs


def lanterns(points, night, energy=260.0):
    """Wall lanterns: points (x, y, z, face_dx, face_dy). Emissive box always; a point light only at night."""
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
    """Simple chunky houses: spots (x, y, yaw_deg in 0/90/180/270, scale). Front door faces local +y."""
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
    if sign:
        red = mat("mz_sign_red", "#dc2626", 0.5)
        B.box((0, yf + face * 0.2, DOOR_H + 1.9), (4.6, 0.25, 1.5), red)
        B.box((0, yf + face * 0.12, DOOR_H + 1.9), (4.9, 0.12, 1.8), mat("mz_sign_rim", "#f8fafc", 0.5))
        rot = (1.5708, 0, 3.14159) if face > 0 else (1.5708, 0, 0)
        K.text("NO RUNNING", (0, yf + face * 0.36, DOOR_H + 1.9), 0.62, "#ffffff", rot=rot)
