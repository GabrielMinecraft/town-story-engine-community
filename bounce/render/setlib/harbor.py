"""harbor: the town dock with the pirate ship moored right behind the actors (saved set; metadata in harbor.json).

Actors on the wooden quay around the origin. The ship lies along x behind them (hull y -28..-13, deck at z 7): black
sails with a skull, its deck stacked with stolen couches, bathtubs and gold, a gangplank at x 14..18. Barrels, crates
and lanterns at the sides, water all round the quay, harbor houses far off. The ship is a cutaway: a camera behind it
sees the actors with the ship hidden. The +y side is clear for the camera.
Built for "Lock Up" (2026-12-05).
"""
import math

import pirate_kit as P
import sets as S
from sets import Batch, mat


def build(rng, lk):
    m = P.materials()
    P.water(m, -3.5)
    D = Batch("hb_dock")
    P.planks(D, m, rng, -34.0, 34.0, -11.0, 70.0)
    for x in range(-32, 33, 8):                                   # pilings along the water's edge
        D.cone((x, -11.4, -4.5), 0.75, 0.75, 5.6, m["wood"], 10)
        D.cone((x, -11.4, 1.1), 0.85, 0.85, 0.25, m["rope"], 10)
    for s in (-1, 1):
        for y in range(-3, 70, 9):
            D.cone((s * 33.6, y, -4.5), 0.7, 0.7, 5.8, m["wood"], 10)
    for x in (-22.0, 24.0):
        P.lantern(D, m, x, -9.4, h=7.0)
    D.build()
    # ---- the pirate ship
    H = Batch("hb_ship")
    for z0, z1, half, depth, key in ((-4.0, -1.5, 21.0, 10.0, "hull2"), (-1.5, 1.5, 23.0, 13.0, "hull"),
                                     (1.5, 4.5, 25.0, 14.5, "hull2"), (4.5, 7.0, 26.0, 15.0, "hull")):
        H.box((0, -20.5, (z0 + z1) / 2), (half * 2, depth, z1 - z0), m[key])
        H.box((0, -20.5 + depth / 2 + 0.05, z1 - 0.1), (half * 2, 0.25, 0.25), m["trim"])
    for x in range(-18, 11, 7):                                   # gun ports
        H.box((x, -13.0, 5.7), (1.7, 0.2, 1.5), m["trim"])
        H.box((x, -12.9, 5.7), (1.2, 0.2, 1.0), m["dark"])
    H.box((-22.0, -21.0, 9.5), (10.0, 13.0, 5.0), m["hull"])      # stern castle (screen right)
    H.box((-22.0, -14.4, 12.1), (10.4, 0.4, 0.4), m["trim"])
    for x in (-25.0, -22.0, -19.0):
        H.box((x, -14.45, 9.6), (1.7, 0.15, 2.0), m["glow"])
    H.box((29.0, -20.5, 5.6), (7.0, 6.0, 2.4), m["hull"])         # bow and bowsprit
    H.box((35.0, -20.5, 7.4), (11.0, 0.7, 0.7), m["wood"])
    P.railing(H, m, -17.0, -13.6, 13.0, -13.6, z=7.0, h=1.3)
    P.railing(H, m, 19.0, -13.6, 26.0, -13.6, z=7.0, h=1.3)
    # stolen loot stacked on deck
    P.couch(H, m, -12.5, -15.6, 7.0, 0)
    P.couch(H, m, -12.0, -15.8, 9.4, 2)
    P.bathtub(H, m, -5.5, -15.4, 7.0)
    P.couch(H, m, 1.5, -15.7, 7.0, 1)
    P.bathtub(H, m, 1.8, -15.8, 9.6)
    P.bathtub(H, m, 9.5, -15.5, 7.0)
    P.gold_pile(H, m, rng, 22.5, -16.0, 7.0, r=2.4)
    # gangplank down to the quay
    ship = H.build()
    g = S.box("hb_gangplank", (16.0, -9.4, 3.5), (3.6, 10.6, 0.35), m["planks"][0], bevel=0)
    g.rotation_euler[0] = math.radians(-41)
    ship.append(g)
    ship += P.mast(m, -8.0, -22.0, 7.0, 31.0, 13.0, 21.0, 12.0, with_skull=True)
    ship += P.mast(m, 10.0, -22.0, 7.0, 26.0, 11.0, 19.0, 10.0)
    S.cutaway(ship, (0.0, -13.0, 0.0), (0.0, 1.0, 0.0))
    # ---- quay clutter at the sides
    for x, y, s in ((-17.0, -8.0, 1.0), (-19.3, -7.2, 0.85), (20.5, -5.0, 1.0), (-24.0, 6.0, 1.0)):
        P.barrel(m, x, y, 0.0, s)
    for x, y, s, yaw in ((-13.5, -8.8, 2.2, 15), (22.8, -7.4, 2.8, -10), (26.0, 4.0, 2.2, 30)):
        P.crate(m, x, y, 0.0, s, yaw)
    P.crate(m, 22.8, -7.4, 2.8, 1.8, 20)
    # ---- harbor houses on the far shore and behind the camera side
    T = Batch("hb_town")
    walls = [mat("hb_wall_%d" % i, c, 0.85) for i, c in enumerate(("#d9b08c", "#8fb0c9", "#c98f8f", "#cfc58f"))]
    roof = mat("hb_roof", "#7a3b34", 0.8)
    for i in range(34):
        a = math.radians(i * 360 / 34 + rng.uniform(-3, 3))
        r = rng.uniform(95, 130)
        x, y, h = math.cos(a) * r, math.sin(a) * r, rng.uniform(9, 20)
        T.box((x, y, -3.5 + 1.0), (18, 18, 2.0), m["seam"])
        T.box((x, y, -2.0 + h / 2), (11, 11, h), rng.choice(walls))
        T.cone((x, y, -2.0 + h), 9.0, 0.0, 5.0, roof, 4, rot=math.pi / 4)
        for dx, dy in ((0, 5.6), (0, -5.6), (5.6, 0), (-5.6, 0)):
            T.box((x + dx, y + dy, h * 0.4), (2.0 if dy else 0.15, 2.0 if dx else 0.15, 2.2), m["glow"])
    T.build(shadows=False)
