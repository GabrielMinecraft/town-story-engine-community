"""maze_gate: the town square in front of the maze's great gate (saved set; metadata in maze_gate.json).

Actors on the town plaza around the origin. Behind them (-y) the maze's outer wall (36 studs tall, y -17..-14) with
the great gate (x -7..7) between two tall pillars under a stone arch; through the gate a straight hall runs into the
maze, and a real random maze fills everything beyond the wall. Behind the camera (+y): the town (houses, trees,
lamps) and, far off, the maze wall again on the other side ("it wraps all the way around us").
The gate doors are props so they can slide shut: plan props {"prop": "maze_door", "pos": [-10.6, -15.5, 0], ...}
with a path to x -3.6 (left) / 3.6 (right). Start line painted at y -6. Looks: day (default), dusk, night.
Built for "the maze" (2026-11-20).

Look key "v2": true (2026-12-28, hand_on_the_wall; with day / dusk / night): the same walls, gate, openings and
start line, dressed up. The gate: a real arch (voussoirs and a keystone) over the opening, an attic with a bell-cote
and a bronze bell on top (z ~46-57, centred on the gate: "the bell rang"), the pillars raised to z 48 with carved
plinths, flutes and capitals, braziers on top (lit at dusk / night), big iron lanterns, red and blue banners on the
plaza face (x +-24 / +-40, z 19-33), pilasters every 16 (x +-16, +-32 ...), flower beds at the wall foot. The square:
cobbles (x -35..35, y -14..46), a fountain at (0, 33) (r ~6.6, ~9 tall; an occluder), benches facing it at
(+-13.5, 33), four market stalls (x +-25..28 at y ~2 and ~27; occluders), round flower beds at (+-12.5, 24.5),
corner beds, ornate lamp posts (same spots), bunting / string lights from the lamps to the road, a flagstone road,
colourful gabled houses and mixed trees (same spots). The actors' area (x -12..12, y -16..6), the kids' run to y 22
and the life lanes (y 12, 18) stay open. Dusk: a lower, stronger orange sun, purple sky and a sun disc; night: cool
moonlight, blue mist, a moon over the maze (-y).
"""
import math
import random

import maze_kit as M
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, occluder

WY0, WY1 = -17.0, -14.0          # outer wall (y range)
GX = 7.0                         # gate half-width


def build(rng, lk):
    m = M.materials(lk)
    night = m["night"]
    v2 = m["v2"]
    plane("mg_grass", -700, -700, 700, 700, 0.0, m["grass"])
    G = Batch("mg_ground")
    G.box((0, -150, 0.03), (520, 270, 0.06), m["dirt"])                      # maze floor
    if v2:
        _ground_v2(G, m)
    else:
        G.box((0, 3.0, 0.04), (70, 34, 0.08), S.concrete_mat("mg_plaza", "#5f5850" if night else "#cdbfa8"))
        G.box((0, 60.0, 0.035), (12, 90, 0.07), S.concrete_mat("mg_road", "#bfb3a0"))
    G.box((0, -6.0, 0.1), (13.0, 0.5, 0.06), mat("mg_line", "#ffffff", 0.5))   # Runners' start line
    for x in (-6.5, 6.5):
        G.box((x, -6.0, 0.1), (0.5, 1.4, 0.06), mat("mg_line", "#ffffff", 0.5))
    G.build(shadows=False)

    B = Batch("mg_walls")
    # outer wall with the gate gap, pillars and arch
    M.wall(B, m, -262.0, WY0, -GX - 3.0, WY1)
    M.wall(B, m, GX + 3.0, WY0, 262.0, WY1)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * GX, sx * (GX + 3.5)))
        B.box(((x0 + x1) / 2, (WY0 + WY1) / 2, (M.H + 6) / 2), (x1 - x0, 5.5, M.H + 6), m["stone"])
        B.box(((x0 + x1) / 2, (WY0 + WY1) / 2, M.H + 6.4), (x1 - x0 + 1, 6.5, 0.8), m["cap"])
    B.box((0, (WY0 + WY1) / 2, M.H + 2.5), (2 * GX + 1, 5.5, 5.0), m["stone"])          # arch beam over the gate
    B.box((0, WY1 + 0.1, M.H + 2.5), (2 * GX - 2, 0.3, 2.8), m["groove"])
    B.box((0, -24.0, 0.06), (2 * GX, 14, 0.06), m["dirt"])
    # the hall straight in through the gate
    M.wall(B, m, -GX - 3.0, -98.0, -GX, -48.0)
    M.wall(B, m, -GX - 3.0, -40.0, -GX, WY0)
    M.wall(B, m, GX, -98.0, GX + 3.0, WY0)
    M.wall(B, m, -GX - 3.0, -101.0, GX + 3.0, -98.0)
    M.ivy(B, m, rng, -262, -GX - 3.5, WY1, M.H, 1, n=40)
    M.ivy(B, m, rng, GX + 3.5, 262, WY1, M.H, 1, n=40)
    M.ivy_x(B, m, rng, -96, WY0, GX, M.H, -1, n=4)
    M.ivy_x(B, m, rng, -96, -48, -GX, M.H, 1, n=3)
    for (x, z, w, h) in ((-26, 9, 0.5, 6), (31, 14, 0.4, 8), (-60, 20, 0.5, 5), (75, 6, 0.4, 7)):   # cracks
        B.box((x, WY1 + 0.1, z), (w, 0.2, h), m["crack"])
    # the real maze beyond the wall, and far behind the town (it surrounds us)
    M.grid(B, m, rng, -232.0, -241.0, 232.0, WY0, 16.0, clear=[(-12, -104, 12, WY1 + 1)], seed=11, outer=False)
    M.grid(B, m, rng, -232.0, 150.0, 232.0, 342.0, 16.0, seed=12)
    if v2:
        _gate_v2(B, m)
    B.build()

    # town: houses around the plaza and along the road (behind the camera at az 0)
    Hs = Batch("mg_town")
    spots = [(-44, 2, 270, 1.0), (44, 2, 90, 1.0), (-44, 26, 270, 1.1), (46, 28, 90, 0.9),
             (-20, 48, 0, 1.0), (20, 48, 0, 1.0), (-22, 78, 0, 1.1), (22, 80, 0, 1.0),
             (-62, 60, 270, 1.0), (64, 62, 90, 1.0), (-70, 100, 0, 1.2), (70, 104, 0, 1.0),
             (-28, 112, 0, 1.0), (30, 116, 0, 1.0), (-90, 20, 270, 1.0), (92, 18, 90, 1.0)]
    M.houses(Hs, m, rng, spots, night)
    leaf, trunk = mat("mg_leaf", "#3f9a3a", 0.85), mat("mg_trunk", "#7a4f2c", 0.8)
    tm, tr = (M.tree_mats(), random.Random(77)) if v2 else (None, None)
    for (x, y, s) in ((-32, 12, 1.1), (33, 14, 1.0), (-30, 36, 1.2), (32, 38, 1.1), (-8, 64, 1.0), (9, 70, 1.1),
                      (-50, 84, 1.2), (52, 88, 1.0), (-80, 48, 1.3), (82, 50, 1.2), (-36, -8, 1.0), (37, -9, 1.1)):
        if v2:
            M.tree_v2(Hs, x, y, s, tr, tm)
        else:
            K._round_tree(Hs, x, y, s, leaf, trunk, rng)
    Hs.build()
    pole = mat("mg_pole", "#334155", 0.5)
    L = Batch("mg_lamps")
    lamp_pts = [(-26, 16), (26, 16), (-7, 40), (7, 40)]
    bulb = emit_mat("mg_bulb", "#ffe8a3", 6.0 if night else (3.0 if v2 and m["lit"] else 0.8))
    for (x, y) in lamp_pts:
        if v2:
            M.lamp_post(L, m, x, y, bulb)
            continue
        L.box((x, y, 4.5), (0.35, 0.35, 9.0), pole)
        L.box((x, y, 9.2), (1.2, 1.2, 0.6), bulb)
    L.build()
    if v2:
        _square_v2(m, bulb)
    # lanterns on the pillars and the wall (warm pools of light at dusk / night)
    pts = [(sx * (GX + 1.75), WY1 + 2.8, 9.0, 0, 1) for sx in (-1, 1)]
    if v2:                                         # v2: on the pillars' own face (the old ones float 1.5 off it)
        pts = [(sx * (GX + 1.75), WY1 + 1.25, 9.0, 0, 1) for sx in (-1, 1)]
    pts += [(x, WY1, 8.0, 0, 1) for x in (-40, -24, 24, 40)]
    pts += [(sx * GX, y, 8.0, -sx, 0) for sx in (-1, 1) for y in (-30, -62, -88)]
    M.lanterns(pts, night or lk.get("name") == "dusk", energy=320.0, v2=v2)
    if night:
        M.fill_lights([(-8, 14, 9, 380), (8, 14, 9, 380), (0, 4, 10, 180), (0, -9, 8, 220)])
    if night or (v2 and m["lit"]):
        try:
            import bpy
            for (x, y) in lamp_pts:
                Lt = bpy.data.lights.new("mg_lamp", "POINT")
                Lt.energy = 700.0 if night else 450.0
                Lt.color = (1.0, 0.9, 0.7)
                ob = bpy.data.objects.new("mg_lamp", Lt)
                bpy.context.scene.collection.objects.link(ob)
                ob.location = (x, y, 8.5)
        except Exception:
            pass
    if v2:
        M.mood(lk, moon=(0.25, -1.0, 0.5))


# ------------------------------------------------------------------ v2


def _ground_v2(G, m):
    """Cobbles for the square (the old plaza rectangle plus the fountain's end), a pale ring round the fountain,
    flagstones before the gate and down the road, a worn flat path through the gate hall."""
    G.box((0, 3.0, 0.04), (70, 34, 0.08), m["cobble"])
    G.box((0, 33.0, 0.04), (48, 26, 0.08), m["cobble"])
    G.cone((0, 33.0, 0.0), 10.5, 10.5, 0.1, m["cobble2"], 24)
    G.box((0, -11.5, 0.045), (16, 5.0, 0.09), m["flag2"])                    # before the gate
    G.box((0, 75.0, 0.035), (12, 58, 0.07), m["flag"])                       # the road
    for sx in (-1, 1):                                                       # kerbs along the road
        G.box((sx * 6.3, 75.0, 0.12), (0.6, 58, 0.24), m["stone_l"])
    M.hall_floor(m, -GX, GX, -97.0, -17.5, seed=11)


def _gate_v2(B, m):
    """The grand gate: pillars raised and carved, an attic with a real arch and keystone, a bell-cote, braziers,
    banners and pilasters on the plaza face, stonework, beds at the wall foot. Nothing in the opening, nothing on the
    leaves' path (y -16.5..-14.5), nothing on the plaza where people stand."""
    r = random.Random(1103)
    yf = (WY0 + WY1) / 2 + 2.75                                  # the pillars' / beam's plaza face (y -12.75)
    for sx in (-1, 1):
        cx = sx * (GX + 1.75)
        B.box((cx, (WY0 + WY1) / 2, 45.0), (3.5, 5.5, 5.6), m["stone"])            # raised to 47.8
        B.box((cx, (WY0 + WY1) / 2, 48.2), (4.5, 6.5, 0.9), m["cap"])
        B.box((cx, yf + 0.2, 1.3), (4.3, 0.4, 2.6), m["cap"])                      # plinth
        B.box((cx, yf + 0.1, 3.0), (3.9, 0.2, 0.8), m["capd"])
        for dx in (-0.8, 0.8):                                                      # flutes
            B.box((cx + dx, yf + 0.03, 18.0), (0.5, 0.06, 28.0), m["stone_d"])
        B.box((cx, yf + 0.15, 32.2), (3.9, 0.3, 0.6), m["capd"])                   # capital
        B.box((cx, yf + 0.22, 33.8), (4.4, 0.45, 2.0), m["cap"])
        M.brazier(B, m, cx, (WY0 + WY1) / 2, 48.65, 1.2)
    # attic over the arch, with the coping
    B.box((0, (WY0 + WY1) / 2, 43.0), (2 * GX + 0.2, 5.0, 4.0), m["stone"])
    B.box((0, (WY0 + WY1) / 2, 45.5), (2 * GX + 1.2, 6.0, 1.0), m["cap"])
    # the arch on the plaza face: voussoirs round a semicircle springing at z 36 from x +-7, a big keystone
    n = 11
    for k in range(n):
        th = math.pi * (k + 0.5) / n
        ux, uz = (math.cos(th), 0.0, math.sin(th)), (-math.sin(th), 0.0, math.cos(th))
        key = k == n // 2
        rr = 7.6 + (0.3 if key else 0.0)
        c = (rr * math.cos(th), yf + 0.35, 36.0 + rr * math.sin(th))
        B.obox(c, ux, (0.0, 1.0, 0.0), uz, (2.2 if key else 1.6, 0.9 if key else 0.7, 2.5 if key else 2.05),
               m["quoin"] if key or k % 2 else m["cap"])
    for sx in (-1, 1):                                            # imposts where the arch springs
        B.box((sx * 7.6, yf + 0.3, 35.6), (2.4, 0.6, 0.8), m["cap"])
    for (a, b, su, sz) in ((0, 0, 6.6, 0.5), (0, 2.2, 3.8, 0.5), (-2.0, 1.1, 0.5, 2.7), (2.0, 1.1, 0.5, 2.7),
                           (0, 1.3, 1.2, 1.2)):                   # a gold maze emblem in the tympanum
        B.box((a, yf + 0.12, 37.4 + b), (su, 0.18, sz), m["gold"])
    # the bell-cote on the attic: two piers, a beam, a little gabled roof, the bronze bell on a yoke
    yc = (WY0 + WY1) / 2
    for sx in (-1, 1):
        B.box((sx * 3.3, yc, 50.0), (1.4, 2.6, 8.0), m["stone"])
        B.box((sx * 3.3, yc, 46.4), (2.0, 3.2, 0.8), m["cap"])
    B.box((0, yc, 54.4), (8.6, 3.2, 0.9), m["cap"])
    B.gable(-4.6, 4.6, yc + 2.0, yc - 2.0, 54.85, 2.6, mat("mg2_belroof", "#b8432f", 0.7), over=0.3)
    B.box((0, yc, 52.4), (5.6, 0.6, 0.6), m["wood3"])                          # yoke
    B.box((0, yc, 51.7), (0.5, 0.5, 0.9), m["iron2"])
    B.cone((0, yc, 48.3), 1.9, 1.15, 2.4, m["bronze"], 14)                     # the bell
    B.cone((0, yc, 50.7), 1.15, 0.45, 0.65, m["bronze"], 14)
    B.cone((0, yc, 48.0), 2.05, 2.05, 0.35, m["bronze"], 14)                   # its lip
    B.box((0, yc, 47.6), (0.6, 0.6, 0.8), m["iron2"])                          # clapper
    # banners above the wall lanterns, pilasters between, stonework and flower beds along the plaza face
    F = (0.0, WY1, 1.0, 0.0, 0.0, 1.0)
    for x, cl in ((-40, m["ban_b"]), (-24, m["ban_r"]), (24, m["ban_r"]), (40, m["ban_b"])):
        M.banner(B, m, F, float(x), 33.0, 14.0, cl)
    for (a, b) in ((-150.0, -12.0), (12.0, 150.0)):
        M.pilasters(B, m, F, a, b, step=16.0, phase=0.0)
        M.stonework(B, m, r, F, a, b, dense=0.8, quoins=False)
    for sx in (-1, 1):                                            # the gate hall's faces: flush stonework
        M.stonework(B, m, r, (sx * GX, 0.0, 0.0, 1.0, -sx, 0.0), -97.0, WY0, dense=0.7, quoins=True)
    for c in (24.0, 40.0, 56.0):
        for sx in (-1, 1):
            M.flower_bed(B, m, r, sx * c, WY1 + 0.95, 12.6, 1.9)
    for (a, b) in ((-150.0, -64.0), (64.0, 150.0)):
        M.wall_foot(B, m, r, F, a, b, depth=1.8)


def _square_v2(m, bulb):
    """The town square: fountain, benches, market stalls, flower beds, bunting and string lights, crates."""
    r = random.Random(2207)
    occluder(M.fountain(m, 0.0, 33.0, 1.0))
    for sx in (-1, 1):
        K.park_bench_box((sx * 13.5, 33.0, 0.0), yaw=90.0 * sx)
    for (x, y, yaw, cl) in ((-27.5, 2.0, -90, m["ban_r"]), (27.5, 1.0, 90, m["ban_b"]),
                            (-25.5, 27.0, -90, m["flowers"][4]), (26.0, 28.0, 90, m["ban_g"])):
        St = Batch("mg2_stall")
        M.stall(St, m, x, y, yaw, cl, r)
        for k in range(3):                                         # crates and a barrel beside it
            ox, oy = (-1 if x < 0 else 1) * r.uniform(1.0, 2.6), (4.2 + k * 1.3) * (1 if k % 2 else -1)
            St.box((x + ox, y + oy, 0.6), (1.2, 1.2, 1.2), m["wood2"], yaw=r.uniform(0, 30))
        St.cone((x + (-1 if x < 0 else 1) * 1.8, y - 5.4, 0), 0.8, 0.8, 1.8, m["wood3"], 10)
        occluder(St.build())
    Fb = Batch("mg2_beds")
    for sx in (-1, 1):
        M.flower_bed(Fb, m, r, sx * 12.5, 24.5, 3.8, 3.8, round_=True)
        M.flower_bed(Fb, m, r, sx * 31.0, -9.2, 6.0, 2.6)
        M.flower_bed(Fb, m, r, sx * 9.0, 44.0, 5.0, 2.4)
    Fb.build()
    Bt = Batch("mg2_bunting")
    lit = emit_mat("mg2_bulbs", "#ffd88a", 5.0 if m["lit"] else 0.6)
    for (a, b, sag) in (((-26, 16, 9.7), (-7, 40, 9.7), 1.6), ((7, 40, 9.7), (26, 16, 9.7), 1.6),
                        ((-7, 40, 9.7), (7, 40, 9.7), 0.8), ((-14, 47, 8.4), (14, 47, 8.4), 1.4),
                        ((-16, 79, 8.6), (16, 80, 8.6), 1.4)):
        M.bunting(Bt, m, a, b, sag=sag, bulbs=lit)
    Bt.build(shadows=False)
