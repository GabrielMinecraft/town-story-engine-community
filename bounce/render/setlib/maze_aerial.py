"""maze_aerial: the whole town and the maze ring around it, for aerial shots (saved set; metadata in
maze_aerial.json).

The town (houses, trees, a plaza at the origin) fills x/y -56..56, walled in by the maze's inner wall with the great
gate on the -y side. The maze (a real random maze, 16-stud cells, 36-stud walls) fills the ring out to +-232, and
open fields with hills lie beyond. For the aerial: a beat "frames": [{"name": "maze_ring", "pos": [0, 0, 0],
"size": [470, 470, 36]}] and a shot {"on": "prop:maze_ring", "size": "wide", "height": "top"}.
Built for "the maze" (2026-11-20).

Look key "v2": true (2026-12-28, hand_on_the_wall; with aerial / day / dusk / night): the same walls and maze, and
the town as a bright island: a pale cobbled square (x/y -17..17) with the fountain at the origin, round flower
beds, pale flagstone streets (x = +-30, y = +-31 and the gate road), lush lawns, colourful gabled houses (same
spots), mixed trees, round towers with red roofs on the inner wall's corners and middles, the gate's arch and
bell-cote, the v2 copings (crisp pale lines from above). Dusk keeps the sun a little higher here (24 deg, so the
36-stud walls don't drown the town in shadow) and the haze starts far out.
"""
import math
import random

import maze_kit as M
import sets as S
import sets_school as K
from sets import Batch, plane, mat


def build(rng, lk):
    m = M.materials(lk)
    night = m["night"]
    v2 = m["v2"]
    plane("ma_grass", -1500, -1500, 1500, 1500, 0.0, m["grass"])
    G = Batch("ma_ground")
    for (cx, cy, sx, sy) in ((0, 144, 470, 176), (0, -144, 470, 176), (144, 0, 176, 112), (-144, 0, 176, 112)):
        G.box((cx, cy, 0.03), (sx, sy, 0.06), m["dirt"])
    if v2:
        _ground_v2(G, m)
    else:
        G.box((0, 0, 0.04), (30, 30, 0.08), S.concrete_mat("ma_plaza", "#cdbfa8"))
        G.box((0, -34, 0.04), (8, 40, 0.08), S.concrete_mat("ma_road", "#bfb3a0"))
    G.build(shadows=False)
    B = Batch("ma_maze")
    M.grid(B, m, rng, -232.0, -232.0, 232.0, 232.0, 16.0, clear=[(-57, -57, 57, 57)], seed=61, ivy_p=0.0)
    for (x0, y0, x1, y1) in ((-57.5, 54.5, 57.5, 57.5), (-57.5, -57.5, -54.5, 57.5), (54.5, -57.5, 57.5, 57.5),
                             (-57.5, -57.5, -7.0, -54.5), (7.0, -57.5, 57.5, -54.5)):      # inner wall + gate
        M.wall(B, m, x0, y0, x1, y1)
    if v2:
        _towers_v2(B, m)
    B.build()
    Hs = Batch("ma_town")
    spots = []
    for gx in (-40, -20, 20, 40):
        for gy in (-40, -22, 22, 40):
            spots.append((gx, gy, 0 if gy < 0 else 180, 0.9))
    for gx in (-40, 40):
        spots.append((gx, 0, 90 if gx > 0 else 270, 0.9))
    M.houses(Hs, m, rng, spots, night)
    leaf, trunk = mat("ma_leaf", "#3f9a3a", 0.85), mat("ma_trunk", "#7a4f2c", 0.8)
    if v2:
        _trees_v2(Hs, m, spots)
    else:
        for k in range(26):
            x, y = rng.uniform(-52, 52), rng.uniform(-52, 52)
            if abs(x) < 17 and abs(y) < 17:
                continue
            K._round_tree(Hs, x, y, rng.uniform(0.8, 1.2), leaf, trunk, rng)
    hill = mat("ma_hill", "#4f9e3a", 0.9)
    for k in range(14):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(330, 600)
        Hs.cone((math.cos(a) * r, math.sin(a) * r, 0), rng.uniform(60, 120), 15, rng.uniform(20, 45), hill, 12)
    Hs.build()
    if v2:
        M.fountain(m, 0.0, 0.0, 0.85)
        M.mood(lk, moon=(0.25, -1.0, 0.5), elev=24.0 if lk.get("name") == "dusk" else None, far=True)


# ------------------------------------------------------------------ v2

STREETS = ((-32.5, -54.0, -27.5, 54.0), (27.5, -54.0, 32.5, 54.0), (-54.0, -33.5, 54.0, -28.5),
           (-54.0, 28.5, 54.0, 33.5), (-4.0, -56.0, 4.0, -17.0))


def _ground_v2(G, m):
    G.box((0, 0, 0.015), (110, 110, 0.03), m["grass2"])                        # lawns
    G.box((0, 0, 0.05), (34, 34, 0.1), m["cobble2"])                          # the square
    for (x0, y0, x1, y1) in STREETS:
        G.box(((x0 + x1) / 2, (y0 + y1) / 2, 0.045), (x1 - x0, y1 - y0, 0.09), m["flag"])
    G.box((0, -34, 0.04), (8, 40, 0.08), m["flag"])
    r = random.Random(404)
    for (x, y) in ((-10, -10), (10, -10), (-10, 10), (10, 10)):
        M.flower_bed(G, m, r, x, y, 4.4, 4.4, round_=True)
    for (x, y, w, d) in ((-17.5, 0, 1.6, 22), (17.5, 0, 1.6, 22), (0, 17.5, 22, 1.6)):   # beds round the square
        M.flower_bed(G, m, r, x, y, w, d)


def _towers_v2(B, m):
    """Round towers with red cone roofs on the inner wall (corners and middles), and the gate's arch / bell-cote."""
    roof = mat("ma2_roof", "#d0432f", 0.7)
    for (x, y) in ((-56, -56), (56, -56), (-56, 56), (56, 56), (-56, 0), (56, 0), (0, 56)):
        B.cone((x, y, 0), 6.0, 5.6, 44.0, m["stone"], 12)
        B.cone((x, y, 44.0), 6.8, 6.8, 1.2, m["cap"], 12)
        B.cone((x, y, 45.2), 7.2, 0.0, 11.0, roof, 12)
        B.box((x, y, 56.6), (0.4, 0.4, 2.6), m["iron2"])
        B.box((x + 0.9, y, 57.4), (1.6, 0.12, 1.0), m["ban_b"])               # a little flag on top
    for sx in (-1, 1):                                                         # the gate: pillars, arch, bell
        B.box((sx * 8.75, -56.0, 24.0), (3.5, 5.5, 48.0), m["stone"])
        B.box((sx * 8.75, -56.0, 48.4), (4.5, 6.5, 0.9), m["cap"])
        M.brazier(B, m, sx * 8.75, -56.0, 48.85, 1.2)
    B.box((0, -56.0, 40.5), (15.0, 5.0, 9.0), m["stone"])
    B.box((0, -56.0, 45.5), (16.0, 6.0, 1.0), m["cap"])
    for k in range(11):
        th = math.pi * (k + 0.5) / 11
        B.obox((7.6 * math.cos(th), -53.15, 36.0 + 7.6 * math.sin(th)), (math.cos(th), 0, math.sin(th)), (0, 1, 0),
               (-math.sin(th), 0, math.cos(th)), (1.6, 0.7, 2.05), m["quoin"] if k % 2 else m["cap"])
    for sx in (-1, 1):
        B.box((sx * 3.3, -56.0, 50.0), (1.4, 2.6, 8.0), m["stone"])
    B.box((0, -56.0, 54.4), (8.6, 3.2, 0.9), m["cap"])
    B.gable(-4.6, 4.6, -54.0, -58.0, 54.85, 2.6, roof, over=0.3)
    B.cone((0, -56.0, 48.3), 1.9, 1.15, 2.4, m["bronze"], 14)


def _trees_v2(Hs, m, spots):
    """Trees in the gaps: not on the square, the streets or a house."""
    r = random.Random(907)
    tm = M.tree_mats()
    houses = [(x - 8, y - 8, x + 8, y + 8) for (x, y, _yaw, _s) in spots]
    keep = list(STREETS) + houses + [(-19, -19, 19, 19)]
    n = 0
    for _ in range(400):
        if n >= 34:
            break
        x, y = r.uniform(-51, 51), r.uniform(-51, 51)
        if any(a - 2.5 < x < c + 2.5 and b - 2.5 < y < d + 2.5 for (a, b, c, d) in keep):
            continue
        M.tree_v2(Hs, x, y, r.uniform(0.8, 1.2), r, tm)
        n += 1
