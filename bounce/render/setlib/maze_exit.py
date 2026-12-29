"""maze_exit: outside the maze at sunrise, right by the tiny door (saved set; metadata in maze_exit.json). Dusk look
(it reads as sunrise).

The maze's outer wall (y -11..-8) runs behind the actors with the tiny door at x = 0 (frame on the outside, no
sign). Screen-right of the door (x 9..21) a small pizza shop facing the camera: red-and-white awning, a big PIZZA
sign on the roof, an open window (x 11..17, z 2.6..6.6) with a warm-lit counter inside, so a person standing at
(14, -2.5) is seen inside eating. Open grass, flowers, low hills and a dirt road toward +y; the random maze beyond
the wall. Door leaf: plan prop "door_leaf" at [-1.8, -7.8, 0], yaw 0 shut / 100 open (swings out toward +y).
Built for "the maze" (2026-11-20).

Look key "v2": true (2026-12-28, hand_on_the_wall; use it with "look": "day", which v2 turns into a sunrise: a low
peach sun, a pink-to-blue sky, a warm haze, the day's blue ambient so faces stay right). The same wall, tiny door,
frame and pizza shop, dressed up: bolder stone with a coping and flush stonework (<= 0.12 off the face where Gary's
palm runs, x -16..0), a keystone over the door frame, an iron lantern over the door (z ~7.3-10), a weathered
"KEEP OUT" board on the wall right of the door (x 4..7.2, z 6.8..8.2), pilasters only beyond x -28 and x 28, a
bench (x -28..-21, y ~-6) and an old lamp post (-19.5, -6.5) past the end of Gary's walk, a worn path with
stepping stones from the door to the road, grass and flowers at the wall foot (flat where people walk), flower
clumps, pebbles and puddles out in the field (clear of x -20..8, y -8..6, the shop and the road), mixed trees.
"""
import math
import random

import maze_kit as M
import sets as S
import sets_school as K
from sets import Batch, plane, mat, emit_mat


def build(rng, lk):
    m = M.materials(lk)
    v2 = m["v2"]
    plane("mx_grass", -900, -900, 900, 900, 0.0, m["grass"])
    G = Batch("mx_ground")
    if v2:
        _ground_v2(G, m)
    else:
        G.box((0, 60, 0.03), (6.0, 140, 0.06), m["dirt"])                        # road from the door
    G.box((15, 6, 0.04), (16, 8, 0.08), S.concrete_mat("mx_patio", "#d6c7ad"))   # patio in front of the shop
    flower = [mat("mx_fl_%d" % i, c, 0.6) for i, c in enumerate(("#f472b6", "#facc15", "#ffffff", "#a78bfa"))]
    for k in range(120):
        x, y = rng.uniform(-70, 70), rng.uniform(-6, 80)
        if abs(x) < 4 or (6 < x < 24 and y < 12):
            continue
        G.box((x, y, 0.35), (0.5, 0.5, 0.5), rng.choice(flower))
    G.build(shadows=False)
    B = Batch("mx_maze")
    M.tiny_door_wall(B, m, -11.0, -8.0, face=1, sign=False)
    M.ivy(B, m, rng, -262, -3, -8.0, M.H, 1, n=40)
    M.ivy(B, m, rng, 3, 7.5, -8.0, M.H, 1, n=1)
    M.ivy(B, m, rng, 22.5, 262, -8.0, M.H, 1, n=38)            # no ivy through the pizza shop (x 9..21)
    M.grid(B, m, rng, -232.0, -235.0, 232.0, -11.0, 16.0, seed=51, outer=False)
    if v2:
        _wall_v2(B, m)
    B.build()
    # pizza shop
    P = Batch("mx_shop")
    wallc, trim = mat("mx_shop_wall", "#fff1d6", 0.8), mat("mx_shop_trim", "#b91c1c", 0.6)
    white = mat("mx_white", "#ffffff", 0.6)
    x0, x1, y0, y1, h, T = 9.0, 21.0, -7.4, 2.0, 9.0, 0.5    # back sits just in front of the maze wall (y -8)
    wx0, wx1, wz0, wz1 = 11.0, 17.0, 2.6, 6.6                 # window opening
    dx0, dx1, dz1 = 18.0, 20.0, 5.4                           # door opening
    P.box(((x0 + x1) / 2, y0 + T / 2, h / 2), (x1 - x0, T, h), wallc)                      # back
    for x in (x0 + T / 2, x1 - T / 2):
        P.box((x, (y0 + y1) / 2, h / 2), (T, y1 - y0, h), wallc)                           # sides
    yf = y1 - T / 2                                                                         # front wall: solid
    for (a0, a1, z0, z1) in ((x0, wx0, 0, h), (wx1, dx0, 0, h), (dx1, x1, 0, h),           # around the openings
                             (wx0, wx1, 0, wz0), (wx0, wx1, wz1, h), (dx0, dx1, dz1, h)):
        P.box(((a0 + a1) / 2, yf, (z0 + z1) / 2), (a1 - a0, T, z1 - z0), wallc)
    P.box(((wx0 + wx1) / 2, y1 + 0.05, wz0 - 0.15), (wx1 - wx0 + 0.6, 0.6, 0.3), trim)      # window sill
    P.box(((dx0 + dx1) / 2, y1 - 0.2, dz1 / 2), (dx1 - dx0 - 0.1, 0.25, dz1), m["wood"])    # door, set in its frame
    P.box((dx1 - 0.45, y1 - 0.02, dz1 * 0.5), (0.25, 0.2, 0.25), mat("mx_knob", "#facc15", 0.3))
    P.box(((x0 + x1) / 2, (y0 + y1) / 2 + 0.4, h + 0.4), (x1 - x0 + 1.4, y1 - y0 + 1.6, 0.8), trim)   # roof
    for k in range(8):                                     # striped awning, hung IN FRONT of the wall
        P.box((wx0 + 0.375 + k * 0.75, y1 + 1.2, wz1 + 0.6), (0.75, 2.2, 0.25), trim if k % 2 else white)
    P.box((14.0, -2.2, 2.4), (6.0, 1.4, 0.4), mat("mx_counter", "#7c4a24", 0.6))            # counter inside
    P.box((14.0, -2.2, 1.2), (5.6, 1.2, 2.4), mat("mx_counter2", "#a16207", 0.7))
    P.box(((x0 + x1) / 2, y0 + T + 0.12, 6.4), (8.0, 0.2, 1.8), mat("mx_menu", "#1f2937", 0.6))   # menu board
    for i in range(3):
        P.box((12.0 + i * 2.7, y0 + T + 0.25, 6.4), (2.0, 0.05, 0.25), mat("mx_menu_txt", "#fde68a", 0.5))
    P.box((15.0, (y0 + y1) / 2, h - 0.1), (10.0, 7.0, 0.15), emit_mat("mx_ceiling_glow", "#ffe1a8", 1.0))
    P.box(((x0 + x1) / 2, (y0 + y1) / 2, 0.06), (x1 - x0 - 1, y1 - y0 - 1, 0.06), mat("mx_floor", "#e5e7eb", 0.4))
    P.box((15.0, 3.0, h + 2.6), (8.0, 0.6, 2.6), trim)            # roof sign, on the roof's front edge
    P.build()
    K.text("PIZZA", (15.0, 3.38, h + 2.6), 1.9, "#fde047", emit=1.5)   # in front of the roof edge (seen from below)
    # pizza slice icon on the sign
    try:
        import bpy
        L = bpy.data.lights.new("mx_shop_light", "POINT")
        L.energy = 450.0
        L.color = (1.0, 0.85, 0.6)
        ob = bpy.data.objects.new("mx_shop_light", L)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = (14.0, -1.5, 7.0)
    except Exception:
        pass
    # hills and trees out in the fields
    Hl = Batch("mx_hills")
    hill = mat("mx_hill", "#4f9e3a", 0.9)
    for (x, y, r, hh) in ((-120, 200, 90, 30), (60, 260, 120, 40), (200, 160, 80, 26), (-240, 120, 100, 34)):
        Hl.cone((x, y, 0), r, r * 0.25, hh, hill, 14)
    leaf, trunk = mat("mx_leaf", "#3f9a3a", 0.85), mat("mx_trunk", "#7a4f2c", 0.8)
    tm, tr = (M.tree_mats(), random.Random(55)) if v2 else (None, None)
    for (x, y, s) in ((-16, 10, 1.2), (-28, 30, 1.4), (30, 26, 1.1), (-9, 52, 1.0), (16, 64, 1.3), (44, 8, 1.2),
                      (-46, 6, 1.3), (60, 40, 1.4), (-60, 48, 1.2)):
        if v2:
            M.tree_v2(Hl, x, y, s, tr, tm)
        else:
            K._round_tree(Hl, x, y, s, leaf, trunk, rng)
    Hl.build()
    if v2:
        _dressing_v2(m)
        M.mood(lk, moon=(0.2, -1.0, 0.9), sunrise=lk.get("name") == "day")


# ------------------------------------------------------------------ v2

WALL_F = (0.0, -8.0, 1.0, 0.0, 0.0, 1.0)            # the wall's outside face (u = x, n toward +y)


def _ground_v2(G, m):
    """A worn path from the door to the road with stepping stones, grassy edges, pebbles and puddles."""
    r = random.Random(808)
    y = -8.0
    while y < 130:                                                               # the path, a little wavy
        ln = r.uniform(5, 8)
        G.box((r.uniform(-0.4, 0.4), y + ln / 2, 0.035), (r.uniform(5.2, 6.4), ln + 0.5, 0.07), m["path"],
              yaw=r.uniform(-3, 3))
        y += ln
    for k, yy in enumerate((-6.6, -4.4, -2.1, 0.3, 2.8)):                         # stepping stones
        G.box(((0.5 if k % 2 else -0.5), yy, 0.08), (1.9, 1.5, 0.1), m["flag2"], yaw=r.uniform(-12, 12))
    for _ in range(140):                                                         # tufts along the path edges
        sx, yy = r.choice((-1, 1)), r.uniform(4, 128)
        bl = r.uniform(0.4, 1.1)
        G.box((sx * r.uniform(2.9, 3.6), yy, bl / 2), (0.16, 0.16, bl), r.choice(m["leafv2"]), yaw=r.uniform(0, 90))
    for _ in range(60):                                                          # pebbles
        x, yy = r.uniform(-3, 3), r.uniform(6, 120)
        sz = r.uniform(0.3, 0.7)
        G.box((x, yy, 0.1), (sz, sz * 0.8, 0.14), r.choice((m["pebble"], m["pebble2"])), yaw=r.uniform(0, 90))
    for (x, yy, w, d) in ((1.2, 16, 2.4, 3.2), (-1.0, 41, 2.0, 2.8), (0.6, 73, 2.6, 3.4)):
        G.box((x, yy, 0.08), (w, d, 0.01), m["puddle2"], yaw=r.uniform(0, 60))


def _wall_v2(B, m):
    r = random.Random(919)
    for (a, b) in ((-140.0, -2.3), (2.3, 140.0)):
        M.stonework(B, m, r, WALL_F, a, b, dense=0.8, quoins=False)
    M.pilasters(B, m, WALL_F, -140.0, -28.0, step=16.0, phase=-32.0)
    M.pilasters(B, m, WALL_F, 28.0, 140.0, step=16.0, phase=32.0)
    for (a, b, tall) in ((-140.0, -20.0, True), (-20.0, -2.4, False), (2.4, 8.5, False), (21.5, 140.0, True)):
        M.wall_foot(B, m, r, WALL_F, a, b, depth=1.7 if tall else 1.2, tall=tall)
    # the weathered KEEP OUT board right of the door, on two iron straps
    M.fbox(B, WALL_F, 5.6, 0.14, 7.5, 3.4, 0.28, 1.5, mat("mx2_board", "#c9a46a", 0.8), ang=3)
    M.fbox(B, WALL_F, 5.6, 0.16, 6.95, 3.3, 0.3, 0.12, m["wood3"], ang=3)
    for du in (-1.3, 1.3):
        M.fbox(B, WALL_F, 5.6 + du, 0.3, 7.5, 0.22, 0.06, 1.6, m["iron2"], ang=3)
    K.text("KEEP OUT", (5.6, -8.0 + 0.3, 7.5), 0.55, "#5a2e14", rot=(math.radians(90), math.radians(-3), math.radians(180)))


def _dressing_v2(m):
    from sets import occluder
    M.lanterns([(0.0, -8.0, 8.3, 0, 1), (26.0, -8.0, 8.0, 0, 1)], m["night"], energy=260.0, v2=True,
               lit=m["lit"])
    D = Batch("mx2_dressing")
    glow = emit_mat("mx2_lampglow", "#ffe2a0", 3.0 if m["lit"] else 0.5)
    M.lamp_post(D, m, -19.5, -6.5, glow, h=8.0)
    occluder(D.build())
    K.park_bench_box((-24.5, -5.9, 0.0), yaw=0.0)
    r = random.Random(313)
    F = Batch("mx2_flowers")                                                     # flower clumps out in the field
    for _ in range(70):
        x, y = r.uniform(-60, 60), r.uniform(-4, 70)
        if abs(x) < 5 or (-22 < x < 9 and y < 8) or (5 < x < 25 and y < 13):
            continue
        fl = r.choice(m["flowers"])
        for _k in range(r.randint(3, 6)):
            px, py, st = x + r.uniform(-0.8, 0.8), y + r.uniform(-0.8, 0.8), r.uniform(0.5, 1.1)
            F.box((px, py, st / 2), (0.12, 0.12, st), m["leafv2"][1])
            F.box((px, py, st + 0.15), (0.5, 0.5, 0.3), fl, yaw=r.uniform(0, 90))
        F.box((x, y, 0.3), (1.4, 1.2, 0.6), r.choice(m["leafv2"]), yaw=r.uniform(0, 90))
    F.build(shadows=False)
    if m["lit"]:
        M.light((-19.5, -6.5, 7.8), (1.0, 0.85, 0.6), 300.0, 1.0)
