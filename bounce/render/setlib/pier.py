"""pier: a long, narrow wooden pier out over open water (saved set; metadata in pier.json).

The pier runs along x: its END is at x = -14 (screen RIGHT with the default camera on +y), open sea beyond it;
it runs back toward the shore at x = +160 (screen left). Deck top at z 0, 9 wide (y -4.5..4.5), water at z -3.5
all round. Pilings along both sides every 8 studs, rope posts and lamp posts along the edges, a life ring on a
post near the end, a buoy and a far-off sailboat out at sea, the harbor town on the far shore. Nothing stands on
the deck itself, so a line of people fits along y = 0 and a belly slide fits along y = 2.5.
Put a person at the very end: x -13.0. "Off the pier": slide past x -14 and drop to the water (z -3.5).
Built for "Go Ahead" (2026-12-06).
"""
import math

import pirate_kit as P
from sets import Batch, mat

END = -14.0          # x of the pier's end (open water beyond)
HALF = 4.5           # half width (y)
WATER = -3.5         # water surface z


def build(rng, lk):
    m = P.materials()
    P.water(m, WATER)
    D = Batch("pr_deck")
    P.planks(D, m, rng, END, 160.0, -HALF, HALF)
    for x in range(int(END) + 1, 161, 8):                       # pilings down to the water on both sides
        for s in (-1, 1):
            D.cone((x, s * (HALF + 0.2), WATER - 1.0), 0.7, 0.7, 4.6, m["wood"], 10)
            D.cone((x, s * (HALF + 0.2), 0.0), 0.75, 0.75, 0.9, m["wood"], 10)     # post stub above the deck
            D.cone((x, s * (HALF + 0.2), 0.75), 0.82, 0.82, 0.2, m["rope"], 10)
    for s in (-1, 1):                                            # the end's corner posts stand a little taller
        D.cone((END + 0.5, s * (HALF + 0.2), 0.0), 0.8, 0.8, 1.8, m["wood"], 10)
        D.cone((END + 0.5, s * (HALF + 0.2), 1.6), 0.9, 0.9, 0.22, m["rope"], 10)
    D.box((END - 0.15, 0.0, -0.45), (0.3, HALF * 2 + 0.6, 0.9), m["seam"])               # end beam (face of the deck)
    for x in (12.0, 44.0, 76.0, 108.0):                         # lamp posts along the -y edge (away from the camera)
        P.lantern(D, m, x, -(HALF + 0.2), h=7.0)
    D.build()
    # life ring on a short post near the end (camera side kept low: it sits on the -y edge)
    R = Batch("pr_ring")
    R.box((-6.0, -(HALF + 0.15), 1.6), (0.35, 0.35, 3.2), m["wood"])
    ring_w, ring_r = mat("pr_ring_w", "#f8fafc", 0.5), mat("pr_ring_r", "#ef4444", 0.5)
    for k in range(12):
        a = 2 * math.pi * k / 12
        R.box((-6.0 + math.cos(a) * 0.9, -(HALF + 0.35), 2.6 + math.sin(a) * 0.9), (0.55, 0.25, 0.55),
              ring_r if k % 3 == 0 else ring_w, yaw=0)
    R.build()
    # out at sea: a red-and-white buoy, a sailboat far away
    B = Batch("pr_sea")
    B.cone((-46.0, 12.0, WATER - 0.3), 1.6, 1.2, 2.0, mat("pr_buoy_r", "#dc2626", 0.5), 12)
    B.cone((-46.0, 12.0, WATER + 1.7), 1.2, 0.5, 1.4, m["white"], 12)
    B.box((-150.0, -60.0, WATER + 1.0), (14.0, 5.0, 2.4), m["hull"])
    B.box((-150.0, -60.0, WATER + 8.0), (0.5, 0.5, 12.0), m["wood"])
    sail = mat("pr_sail", "#f8fafc", 0.7)
    B.cone((-147.5, -60.0, WATER + 3.2), 4.0, 0.2, 10.5, sail, 3, rot=math.pi / 2)
    B.build(shadows=False)
    # the shore: a sandy strip and the harbor town far behind the pier's land end (+x) and across the bay
    T = Batch("pr_town")
    T.box((190.0, 0.0, WATER + 1.5), (60.0, 400.0, 3.0), mat("pr_sand", "#e9d8a6", 0.9))
    walls = [mat("pr_wall_%d" % i, c, 0.85) for i, c in enumerate(("#d9b08c", "#8fb0c9", "#c98f8f", "#cfc58f"))]
    roof = mat("pr_roof", "#7a3b34", 0.8)
    for i in range(30):
        a = math.radians(-70 + i * 140 / 29 + rng.uniform(-2, 2))
        r = rng.uniform(210, 260)
        x, y, h = math.cos(a) * r, math.sin(a) * r, rng.uniform(9, 22)
        T.box((x, y, WATER + 1.0), (18, 18, 2.0), m["seam"])
        T.box((x, y, -2.0 + h / 2), (11, 11, h), rng.choice(walls))
        T.cone((x, y, -2.0 + h), 9.0, 0.0, 5.0, roof, 4, rot=math.pi / 4)
    T.build(shadows=False)
