"""maze_hall: inside the maze, a long stone hall (saved set; metadata in maze_hall.json). Night by default.

The hall runs along y through the origin, 20 studs wide (x -10..10) between 36-stud walls, with a side opening on
the left wall (y -36..-24) and on the right wall (y 20..32) for turning corners. Beyond each wall a parallel hall,
then the random maze. Side walls are cutaways, so side angles see the next hall instead of a wall. Wall lanterns
every ~22 studs; at night soft moon fills keep faces readable. Use plan props for the statue / puddle / fallen slab
/ sliding walls (proplib: statue_broken, puddle, fallen_slab, maze_slab). Built for "the maze" (2026-11-20).

Look key "v2": true (2026-12-28, hand_on_the_wall; combines with "overgrown" / "claw_marks" and day / dusk / night):
bolder stone with a coping, string courses and flush stonework (odd blocks, chips, cracks, stains, quoins at the
openings), a worn dirt path and flat grass at the wall feet, bigger iron lanterns (lit at dusk too), a cooler
moonlight key, blue mist and a big moon toward -y at night, an orange low sun and purple sky at dusk. Landmarks, all
clear of the staging (walls and openings unchanged): pilasters and banners on the hall faces only at y < -44 / y > 82;
flush carvings high up (z >= 18) in the staged stretch: a sun medallion (left wall, y -15) and a red shield (right
wall, y -14) in hall A, a niche relief (left wall, y 33) and two blue shields (right wall, y 50 / 66) in hall B; a
broken signpost at (-7, -58), a statue niche (right wall, y -77.5), and at the far end (y -150) a carved maze
medallion, two banners and two braziers. Plan props: use "maze_slab:overgrown:v2" so the slabs match.
"""
import random

import maze_kit as M
from sets import Batch, plane, occluder


def build(rng, lk):
    m = M.materials(lk)
    night = m["night"]
    plane("mh_grass", -700, -700, 700, 700, 0.0, m["grass"])
    G = Batch("mh_floor")
    G.box((0, 0, 0.03), (600, 600, 0.06), m["dirt"])
    for k in range(40):                                           # pebbles and rubble along the walls
        x = rng.choice((-1, 1)) * rng.uniform(6.5, 9.6)
        y = rng.uniform(-140, 140)
        s = rng.uniform(0.4, 1.3)
        G.box((x, y, s / 2), (s, s * rng.uniform(0.8, 1.4), s), m["groove"], yaw=rng.uniform(0, 90))
    G.build(shadows=False)
    B = Batch("mh_maze")
    lant = M.corridor(B, m, rng, -150.0, 150.0, gaps_left=[(-36.0, -24.0)], gaps_right=[(20.0, 32.0)], seed=31)
    M.wall(B, m, -13.0, -153.0, 13.0, -150.0)                       # far end of the hall
    B.build()
    if m["v2"]:
        M.lanterns(lant, night, energy=240.0, v2=True, lit=m["lit"])
        _landmarks_v2(m)
    else:
        M.lanterns(lant, night, energy=240.0)
    if night:
        M.fill_lights([(-6, 12, 9, 520), (6, 12, 9, 520), (0, 3, 11, 260), (0, -8, 8, 260)])
    if m["v2"]:
        M.mood(lk, moon=(0.2, -1.0, 0.46))


def _carve_medallion(B, m, F, u, z, s=1.0):
    """A carved sun medallion, flush (<= 0.25 off the face): pale rays (turned squares), a ring, a dark centre."""
    for ang in (0, 22.5, 45, 67.5):
        M.fbox(B, F, u, 0.06, z, 5.2 * s, 0.12, 5.2 * s, m["stone_l"], ang=ang)
    M.fbox(B, F, u, 0.15, z, 3.6 * s, 0.1, 3.6 * s, m["cap"], ang=45)
    M.fbox(B, F, u, 0.15, z, 3.6 * s, 0.1, 3.6 * s, m["cap"])
    M.fbox(B, F, u, 0.22, z, 1.6 * s, 0.06, 1.6 * s, m["stone_d"], ang=45)


def _shield(B, m, F, u, z, cloth, s=1.0):
    """A painted stone shield, flush (<= 0.25): a gold rim, the colour field, a pale chevron."""
    M.fbox(B, F, u, 0.06, z, 4.0 * s, 0.12, 3.6 * s, m["gold"])
    M.fbox(B, F, u, 0.06, z - 2.2 * s, 2.6 * s, 0.12, 2.6 * s, m["gold"], ang=45)
    M.fbox(B, F, u, 0.14, z, 3.4 * s, 0.08, 3.1 * s, cloth)
    M.fbox(B, F, u, 0.14, z - 2.0 * s, 2.1 * s, 0.08, 2.1 * s, cloth, ang=45)
    for a in (-1, 1):
        M.fbox(B, F, u + a * 0.7 * s, 0.2, z - 0.6 * s, 0.5 * s, 0.06, 2.4 * s, m["cloth_w"], ang=a * 40)


def _niche(B, m, F, u, z0, z1, w, proud):
    """A statue niche frame on a wall face: two side posts, an arched head of stepped blocks, a dark back."""
    M.fbox(B, F, u, 0.03, (z0 + z1) / 2, w, 0.06, z1 - z0, m["chipd"])
    for a in (-1, 1):
        M.fbox(B, F, u + a * (w / 2 + 0.5), proud / 2, (z0 + z1) / 2, 1.0, proud, z1 - z0, m["cap"])
    for k, (du, dz) in enumerate(((0.0, 1.6), (1.3, 1.25), (2.3, 0.55))):
        for a in ((-1, 1) if du else (1,)):
            M.fbox(B, F, u + a * du * w / 5.2, proud / 2, z1 + dz, 1.5, proud, 1.1, m["cap"] if k else m["quoin"])
    M.fbox(B, F, u, proud / 2, z0 - 0.4, w + 2.2, proud, 0.8, m["cap"])


def _landmarks_v2(m):
    r = random.Random(3117)
    B = Batch("mh_v2_marks")
    FL = (-10.0, 0.0, 0.0, 1.0, 1.0, 0.0)                    # left wall's hall face (u = y, n toward +x)
    FR = (10.0, 0.0, 0.0, 1.0, -1.0, 0.0)                    # right wall's hall face
    FE = (0.0, -150.0, 1.0, 0.0, 0.0, 1.0)                   # the far end wall's face (u = x)
    # in the staged stretch (y -40..75): flush and high up only
    _carve_medallion(B, m, FL, -15.0, 25.0)                   # hall A
    _shield(B, m, FR, -14.5, 26.0, m["ban_r"])
    _niche(B, m, FL, 33.0, 18.0, 29.0, 4.0, 0.25)             # hall B: a niche relief past the braced hands (y <= 25.4)
    for (dz, su, sz) in ((26.6, 1.3, 1.3), (24.2, 1.7, 3.0), (21.2, 1.2, 3.0)):   # the relief figure (0.22 proud)
        M.fbox(B, FL, 33.0, 0.12, dz, su, 0.2, sz, m["stone_l"])
    _shield(B, m, FR, 50.0, 26.0, m["ban_b"])
    _shield(B, m, FR, 66.0, 26.0, m["ban_b"], s=0.9)
    # beyond the staging: banners above the lanterns, a statue niche, the far end
    for y in (-50.0, -94.0, 104.0, 126.0):
        M.banner(B, m, FL, y, 33.0, 14.0, m["ban_r"] if y < 0 else m["ban_g"])
        M.banner(B, m, FR, y, 33.0, 14.0, m["ban_b"] if y < 0 else m["ban_r"])
    _niche(B, m, FR, -77.5, 3.2, 15.0, 4.4, 0.8)
    st = m["stone_l"]
    B.box((8.6, -77.5, 1.6), (2.4, 3.6, 3.2), m["cap"])                   # the statue: plinth, a blocky guardian
    for (dx, dz, sx, sy, sz) in ((0, 4.3, 1.0, 1.0, 2.2), (0, 6.9, 1.2, 2.2, 3.0), (0, 9.2, 1.2, 1.2, 1.2),
                                 (-0.2, 7.0, 0.8, 0.8, 2.8)):
        B.box((8.7 + dx, -77.5, dz), (sx, sy, sz), st)
    for a in (-1, 1):
        B.box((8.7, -77.5 + a * 1.45, 7.0), (0.8, 0.7, 2.8), st)
    B.box((8.1, -76.2, 7.5), (0.25, 0.25, 7.0), m["iron2"])                # its spear
    B.box((8.1, -76.2, 11.2), (0.5, 0.5, 0.9), m["iron2"])
    # the far end: a big carved maze medallion between two banners, braziers at its foot
    for ang in (0, 45):
        M.fbox(B, FE, 0.0, 0.1, 20.0, 13.0, 0.2, 13.0, m["stone_l"], ang=ang)
    M.fbox(B, FE, 0.0, 0.25, 20.0, 10.0, 0.1, 10.0, m["cap"])
    for (a, b, su, sz) in ((0, 4.2, 8.4, 0.7), (0, -4.2, 8.4, 0.7), (-4.2, 0, 0.7, 8.4), (4.2, 0.6, 0.7, 7.2),
                           (0, 2.4, 5.0, 0.6), (-2.4, 0, 0.6, 4.2), (2.4, -0.6, 0.6, 3.0), (0, -2.4, 4.4, 0.6),
                           (0.4, 0.4, 2.4, 0.5)):                       # a little maze cut into it
        M.fbox(B, FE, a, 0.32, 20.0 + b, su, 0.08, sz, m["stone_d"])
    for u in (-8.0, 8.0):
        M.banner(B, m, FE, u, 34.0, 18.0, m["ban_r"])
    lights = [M.brazier(B, m, sx * 7.0, -147.5, 0.0, 1.3) for sx in (-1, 1)]
    B.build()
    # a broken signpost out of the way (y -58, by the left wall)
    S_ = Batch("mh_v2_sign")
    w2, w3 = m["wood2"], m["wood3"]
    S_.obox((-7.45, -58.0, 2.9), (0.17, 0.0, 0.985), (0.985, 0.0, -0.17), (0.0, 1.0, 0.0), (5.8, 0.45, 0.45), w3)
    S_.box((-7.2, -58.0, 5.0), (0.55, 3.6, 0.8), w2, yaw=8)
    S_.box((-7.2, -59.6, 5.0), (0.55, 0.9, 0.9), w2, yaw=53)
    S_.obox((-7.0, -57.6, 3.2), (0.0, 0.94, -0.34), (1.0, 0.0, 0.0), (0.0, 0.34, 0.94), (3.0, 0.5, 0.7), w2)
    S_.box((-6.2, -56.4, 0.15), (0.6, 2.6, 0.3), w2, yaw=30)               # the snapped-off arm on the ground
    occluder(S_.build())
    if m["lit"]:
        for p in lights:
            M.light(p, (1.0, 0.6, 0.3), 900.0, 1.5)
