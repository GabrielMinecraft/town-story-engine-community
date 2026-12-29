"""maze_deadend: the dead end at the maze's outer wall, with the tiny door nobody ever saw (saved set; metadata in
maze_deadend.json). Night by default.

The hall (x -10..10) runs from +y and stops at the outer wall (y -14..-10) behind the actors. Low in that wall, at
x = 0, a tiny stone-framed door (3.6 x 5.6) under a red NO RUNNING plaque, half hidden by ivy. The door leaf is a plan
prop: {"prop": "door_leaf", "pos": [-1.8, -10.2, 0], "path": [[t, -1.8, -10.2, 0], [t2, -1.8, -10.2, -100]]} swings it
open. Beyond the door: open grass (outside the maze). Built for "the maze" (2026-11-20).

Look key "v2": true (2026-12-28; combines with "overgrown" / "claw_marks" and day / dusk / night): the same hall,
walls, openings (left y 40..52, right y 70..82), end wall, tiny door, plaque and door-leaf spot, made a scary
landmark. On the end wall (face y -10): a big carved crest with a cracked, frowning stone face (x 0, z ~10-25; its
eyes glow faint cyan at night, dimmer at dusk), a long crack through it, claw marks (x -6, z ~10 and x 7, z ~6), a
torn map pinned up left of the door (x -7.9..-4.7, z 3.5..6), chunky ivy pouring over the coping, bolder stone,
the v2 coping and keystone. Hall walls by the end: scratched tally marks (left wall, y -7.6..-2.6, z 2-5.5), claw
marks (left y -1, right y 2), an empty lantern bracket (right wall, y -4). On the floor: kid-friendly rubble in both
corners (x +-5.7..10, y -10..-6.3, up to ~1.5 tall), a fallen coping block (-5.6, -7.2), the fallen lantern still
glowing faintly (5.2, -5.8) with glass bits, a torn map scrap; the floor between x -4.5..4, y -6..40 stays flat
(<= 0.3). Light: one lantern pool (left wall, y -4), the hall lanterns further back, deep shadow at the end; low
mist patches at night / dusk; a moon high over the end wall at night.
"""
import math
import random

import maze_kit as M
from sets import Batch, plane, mat, emit_mat


def build(rng, lk):
    m = M.materials(lk)
    night = m["night"]
    v2 = m["v2"]
    plane("md_grass", -700, -700, 700, 700, 0.0, m["grass"])
    G = Batch("md_floor")
    G.box((0, 150, 0.03), (600, 320, 0.06), m["dirt"])
    for k in range(30):
        x = rng.choice((-1, 1)) * rng.uniform(6.5, 9.6)
        y = rng.uniform(-8, 140)
        s = rng.uniform(0.4, 1.3)
        G.box((x, y, s / 2), (s, s * rng.uniform(0.8, 1.4), s), m["groove"], yaw=rng.uniform(0, 90))
    G.build(shadows=False)
    B = Batch("md_maze")
    lant = M.corridor(B, m, rng, -10.0, 150.0, gaps_left=[(40.0, 52.0)], gaps_right=[(70.0, 82.0)], seed=41)
    M.tiny_door_wall(B, m, -14.0, -10.0, face=1)
    for (x, w, L) in ((-3.6, 2.2, 14), (3.9, 2.6, 18), (-7.5, 3.0, 22), (7.6, 2.4, 12), (0.0, 6.0, 9)):   # ivy hides it
        B.box((x, -9.8, M.H - L / 2), (w, 0.3, L), m["ivy"])
        B.box((x + 0.5, -9.6, M.H - L + 1), (1.2, 0.5, 1.2), m["ivy2"])
    if v2:
        _end_wall_v2(B, m)
    B.build()
    T = Batch("md_outside")                           # outside the maze, seen through the door
    leaf, trunk = mat("md_leaf", "#3f9a3a", 0.85), mat("md_trunk", "#7a4f2c", 0.8)
    import sets_school as K
    tm, tr = (M.tree_mats(), random.Random(66)) if v2 else (None, None)
    for (x, y, s) in ((-6, -30, 1.2), (8, -40, 1.0), (-14, -56, 1.3), (3, -70, 1.1)):
        if v2:
            M.tree_v2(T, x, y, s, tr, tm)
        else:
            K._round_tree(T, x, y, s, leaf, trunk, rng)
    T.build()
    if v2:                                            # v2: the right-hand end lantern has fallen to the floor
        lant = [p for p in lant if p[1] > 4] + [(-10.0, -4.0, 8.0, 1, 0)]
        M.lanterns(lant, night, energy=240.0, v2=True, lit=m["lit"])
        _side_walls_v2(m)
        _floor_v2(m)
        if night:
            M.fill_lights([(-6, 16, 9, 430), (6, 16, 9, 430), (0, 5, 11, 170), (0, -5, 14, 70)])
        M.mood(lk, moon=(0.1, -1.0, 0.95))
        return
    lant = [p for p in lant if p[1] > 4] + [(-10.0, -4.0, 8.0, 1, 0), (10.0, -4.0, 8.0, -1, 0)]
    M.lanterns(lant, night, energy=240.0)
    if night:
        M.fill_lights([(-6, 12, 9, 520), (6, 12, 9, 520), (0, 3, 11, 260), (0, -4, 7, 220)])


# ------------------------------------------------------------------ v2

FE = (0.0, -10.0, 1.0, 0.0, 0.0, 1.0)            # the end wall's hall face (u = x, n toward +y)
FL = (-10.0, 0.0, 0.0, 1.0, 1.0, 0.0)            # left hall wall's face (u = y, n toward +x)
FR = (10.0, 0.0, 0.0, 1.0, -1.0, 0.0)            # right hall wall's face
IVY = ((-3.6, 2.2, 14), (3.9, 2.6, 18), (-7.5, 3.0, 22), (7.6, 2.4, 12), (0.0, 6.0, 9))


def _crest(B, m, cz):
    """The dead end's crest: a dark jagged star, a pale octagon, a frowning stone face with glowing eyes, a crack."""
    eye = emit_mat("md2_eye", "#7fe9ff", 4.0 if m["night"] else (1.6 if m["dusk"] else 0.0))
    for ang in (0, 30, 60):
        M.fbox(B, FE, 0.0, 0.05, cz, 11.0, 0.1, 11.0, m["stone_d"], ang=ang)
    M.fbox(B, FE, 0.0, 0.12, cz, 8.6, 0.1, 8.6, m["stone_l"], ang=45)
    M.fbox(B, FE, 0.0, 0.12, cz, 8.6, 0.1, 8.6, m["stone_l"])
    M.fbox(B, FE, 0.0, 0.17, cz, 7.6, 0.06, 7.6, m["stone_w"], ang=22.5)
    for sx in (-1, 1):
        M.fbox(B, FE, sx * 1.75, 0.24, cz + 2.3, 2.9, 0.12, 0.75, m["cap"], ang=sx * 16)    # angry brows
        M.fbox(B, FE, sx * 1.75, 0.22, cz + 0.8, 2.0, 0.12, 1.4, m["chipd"])             # eye sockets
        M.fbox(B, FE, sx * 1.6, 0.29, cz + 0.65, 0.75, 0.04, 0.6, eye)                   # the glow deep in them
    M.fbox(B, FE, 0.0, 0.24, cz - 0.8, 1.0, 0.12, 1.8, m["cap"])                          # nose
    M.fbox(B, FE, 0.0, 0.22, cz - 2.6, 4.8, 0.12, 1.0, m["chipd"])                        # the grimace
    for k in range(6):
        M.fbox(B, FE, -2.0 + k * 0.8, 0.27, cz - 2.25 if k % 2 else cz - 2.95, 0.45, 0.06, 0.45, m["cap"], ang=45)
    r = random.Random(424)
    for (u, z, ang, n_) in ((1.1, cz + 8.5, 18, 7), (-0.6, cz - 2.0, -25, 4)):             # the crack and a branch
        for _k in range(n_):
            seg = r.uniform(1.3, 2.4)
            M.fbox(B, FE, u, 0.16, z - seg / 2, 0.32, 0.34, seg, m["crack2"], ang=ang)
            u += math.sin(math.radians(ang)) * seg
            z -= math.cos(math.radians(ang)) * seg
            ang = -ang * r.uniform(0.7, 1.2)


def _map(B, m, u, z):
    """A torn old maze map pinned to the wall (flush): parchment with a torn-off corner, ink lines, a red X."""
    pap, ink = mat("md2_paper", "#ead7a6", 0.85), mat("md2_ink", "#6b4a2a", 0.8)
    red = mat("md2_red", "#c0392b", 0.6)
    M.fbox(B, FE, u - 0.45, 0.05, z, 2.3, 0.04, 2.5, pap, ang=-4)
    M.fbox(B, FE, u + 1.05, 0.05, z - 0.45, 0.9, 0.04, 1.6, pap, ang=-4)                  # the top-right is torn off
    M.fbox(B, FE, u + 0.75, 0.05, z + 0.55, 0.6, 0.04, 0.6, pap, ang=35)
    M.fbox(B, FE, u + 1.1, 0.055, z - 1.55, 0.55, 0.03, 1.2, pap, ang=14)                 # a strip hanging loose
    for (a, b, su, sz) in ((-0.4, 0.9, 2.0, 0.09), (-1.4, 0.0, 0.09, 1.9), (-0.5, -0.9, 1.9, 0.09),
                           (0.4, 0.2, 0.09, 1.4), (-0.7, 0.3, 0.09, 0.9), (0.9, -0.3, 0.8, 0.09), (-0.2, -0.3, 1.0, 0.09)):
        M.fbox(B, FE, u + a, 0.08, z + b, su, 0.02, sz, ink, ang=-4)
    for ang in (45, -45):
        M.fbox(B, FE, u + 0.95, 0.09, z - 0.75, 0.75, 0.02, 0.14, red, ang=ang)
    M.fbox(B, FE, u - 1.3, 0.16, z + 1.05, 0.32, 0.22, 0.32, red)                         # the pin


def _end_wall_v2(B, m):
    r = random.Random(4141)
    for (a, b) in ((-10.0, -2.4), (2.4, 10.0)):
        M.stonework(B, m, r, FE, a, b, dense=1.4, quoins=False)
    _crest(B, m, 17.0)
    rc = random.Random(77)
    M.scratches(B, m, rc, FE, -6.0, 10.5, size=1.4)
    M.scratches(B, m, rc, FE, 7.0, 6.2, size=1.1)
    _map(B, m, -6.3, 4.8)
    for (a, b) in ((-9.8, -2.6), (2.6, 9.8)):
        M.wall_foot(B, m, r, FE, a, b, depth=1.3, tall=True, flowers=False)
    leaves = m["leafv2"]
    for (x, w, L) in IVY:                           # the ivy grows thick and pours over the coping
        for _k in range(int(w * 1.6) + 2):                                      # clumps spilling over the top
            sz = r.uniform(0.9, 1.8)
            B.box((x + r.uniform(-w / 2 - 0.4, w / 2 + 0.4), r.uniform(-13.5, -9.6), 37.0 + sz * 0.3),
                  (sz, sz, sz * 0.7), r.choice(leaves), yaw=r.uniform(0, 90))
        for _k in range(int(L / 2.2)):
            sz = r.uniform(0.8, 1.7)
            M.fbox(B, FE, x + r.uniform(-w / 2, w / 2), 0.5, 36.0 - r.uniform(0, L), sz, sz * 0.7, sz,
                   r.choice(leaves), ang=r.uniform(0, 45))
        for _k in range(2):
            vl = r.uniform(3, 7)
            M.fbox(B, FE, x + r.uniform(-w / 2, w / 2), 0.4, 36.0 - L - vl / 2 + 0.5, 0.22, 0.22, vl, m["vine"],
                   ang=r.uniform(-6, 6))


def _side_walls_v2(m):
    """Tally marks, claw marks and the empty lantern bracket on the hall walls by the end (cut away with them)."""
    from sets import cutaway
    for sx, F in ((-1, FL), (1, FR)):
        W = Batch("md2_side_%s" % ("L" if sx < 0 else "R"))
        rc = random.Random(90 + sx)
        if sx < 0:
            for row, (z, groups) in enumerate(((4.6, 4), (2.6, 3))):          # someone was counting the days
                for g in range(groups + 1):
                    u0 = -7.6 + g * 1.25
                    for k in range(4 if g < groups else 2):
                        M.fbox(W, F, u0 + k * 0.24, 0.012, z, 0.1, 0.02, 1.3, m["gouge"], ang=rc.uniform(-4, 4))
                        M.fbox(W, F, u0 + k * 0.24 + 0.07, 0.014, z, 0.04, 0.02, 1.3, m["chip"])
                    if g < groups:
                        M.fbox(W, F, u0 + 0.36, 0.016, z, 0.1, 0.02, 1.7, m["gouge"], ang=58)
            M.scratches(W, m, rc, F, -1.0, 7.5, size=1.2)
        else:
            M.scratches(W, m, rc, F, 2.0, 11.0, size=1.3)
            M.fbox(W, F, -4.0, 0.06, 8.0, 0.9, 0.12, 1.6, m["iron2"])           # the empty bracket
            M.fbox(W, F, -4.0, 0.6, 8.6, 0.2, 1.1, 0.2, m["iron2"])
            M.fbox(W, F, -4.0, 1.1, 8.25, 0.14, 0.14, 0.7, m["iron2"], ang=24)
        cutaway(W.build(), (sx * 10.0, 0, 0), (-sx, 0, 0), margin=0.6)


def _floor_v2(m):
    r = random.Random(5150)
    D = Batch("md2_rubble")
    for (cx, cy) in ((-8.2, -8.3), (8.3, -8.1)):                                  # rubble piled in the corners
        for _ in range(11):
            s = r.uniform(0.7, 1.9)
            D.box((cx + r.uniform(-1.5, 1.5), cy + r.uniform(-1.2, 1.2), s * 0.4), (s, s * r.uniform(0.7, 1.2), s * 0.8),
                  r.choice((m["stone_l"], m["stone_d"], m["cap"], m["stone_w"])), yaw=r.uniform(0, 90))
    D.obox((-5.6, -7.2, 0.75), (0.94, 0.34, 0.0), (-0.32, 0.88, 0.34), (0.12, -0.33, 0.94), (3.4, 1.6, 1.0), m["cap"])
    for _ in range(14):                                                           # chips spread out a little
        s = r.uniform(0.15, 0.3)
        D.box((r.uniform(-9, 9), r.uniform(-9.5, -3.5), s / 2), (s, s, s), m["stone_l"], yaw=r.uniform(0, 90))
    # the fallen lantern, on its side, still glowing a little; glass bits around it
    ember = emit_mat("md2_ember", "#ffb04a", 2.4 if m["lit"] else 0.6)
    c, s_ = math.cos(math.radians(30)), math.sin(math.radians(30))
    ax, ay, az = (-s_, c, 0.0), (0.0, 0.0, 1.0), (c, s_, 0.0)
    lx, ly = 5.2, -5.8
    D.obox((lx, ly, 0.55), ax, ay, az, (0.95, 0.95, 1.3), ember)
    for (du, dv) in ((-0.48, -0.48), (-0.48, 0.48), (0.48, -0.48), (0.48, 0.48)):
        D.obox((lx + ax[0] * du, ly + ax[1] * du, 0.55 + dv), ax, ay, az, (0.12, 0.12, 1.4), m["iron2"])
    D.obox((lx + az[0] * 0.85, ly + az[1] * 0.85, 0.55), ax, ay, az, (1.25, 1.25, 0.35), m["iron2"])
    D.obox((lx + az[0] * 1.2, ly + az[1] * 1.2, 0.55), ax, ay, az, (0.7, 0.7, 0.4), m["iron2"])
    D.obox((lx - az[0] * 0.75, ly - az[1] * 0.75, 0.55), ax, ay, az, (1.1, 1.1, 0.2), m["iron2"])
    glass = mat("md2_glass", "#d6eef5", 0.1)
    for _ in range(7):
        D.box((lx + r.uniform(-1.6, 1.6), ly + r.uniform(-1.4, 1.4), 0.1), (r.uniform(0.15, 0.35), 0.2, 0.04), glass,
              yaw=r.uniform(0, 90))
    D.box((-4.6, -8.6, 0.11), (1.1, 0.8, 0.02), mat("md2_paper", "#ead7a6", 0.85), yaw=25)   # a scrap of the map
    D.build()
    if m["lit"]:
        M.light((lx + 0.3, ly + 0.8, 0.9), (1.0, 0.62, 0.32), 70.0, 0.5)
    if m["night"] or m["dusk"]:                                                   # low mist pooling at the end
        mm = emit_mat("md2_mist", "#9db4d6" if m["night"] else "#e6a8b0", 0.28 if m["night"] else 0.22, alpha=0.045)
        Mi = Batch("md2_mist")
        for _ in range(18):                        # each puff: thin discs shrinking upward, so the edges fade
            x, y, rad = r.uniform(-8.5, 8.5), r.uniform(-9.5, 16.0), r.uniform(2.6, 4.4)
            for i in range(6):
                k = 1.0 - i * 0.15
                Mi.cone((x, y, 0.12 + i * 0.24), rad * k, rad * k, 0.02, mm, 20)
        Mi.build(shadows=False)
