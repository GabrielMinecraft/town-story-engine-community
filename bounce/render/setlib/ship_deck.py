"""ship_deck: on board Captain Crustbeard's ship (saved set; metadata in ship_deck.json).

Actors on the plank deck around the origin. The captain's cabin is at the back (front wall y -10) with an OPEN doorway
at x -1.8..1.8: hang the door with the plan prop "door_leaf" at [-1.8, -9.9, 0], yaw 0 shut / 100 open. Inside: a
lit room with a gold pile. Two masts with black sails (skull on the big one), stolen couches, bathtubs and gold along
the sides, rails all round, the sea beyond. The cabin is a cutaway; the +y side is clear for the camera.
Built for "Lock Up" (2026-12-05).
"""
import math

import pirate_kit as P
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat


def build(rng, lk):
    m = P.materials()
    P.water(m, -9.0)
    D = Batch("sd_deck")
    P.planks(D, m, rng, -24.0, 24.0, -20.0, 62.0)
    D.box((0, 21.0, -4.5), (48.6, 82.6, 8.0), m["hull2"])                       # hull below the deck
    P.railing(D, m, -23.7, -19.7, -23.7, 21.7)
    P.railing(D, m, 23.7, -19.7, 23.7, 21.7)
    P.railing(D, m, -23.7, -19.7, -9.0, -19.7)
    P.railing(D, m, 9.0, -19.7, 23.7, -19.7)
    D.build()
    F = Batch("sd_front_rail")                          # camera side: hidden when the camera is beyond ~y 12
    P.railing(F, m, -23.7, 61.7, 23.7, 61.7)
    P.railing(F, m, -23.7, 21.7, -23.7, 61.7)
    P.railing(F, m, 23.7, 21.7, 23.7, 61.7)
    S.cutaway(F.build(), (0.0, 55.0, 0.0), (0.0, -1.0, 0.0))
    # ---- captain's cabin
    C = Batch("sd_cabin")
    yf = -10.3                                                                 # front wall centre
    for x0, x1, z0, z1 in ((-8.0, -1.8, 0.0, 9.0), (1.8, 8.0, 0.0, 9.0), (-1.8, 1.8, 5.7, 9.0)):
        C.box(((x0 + x1) / 2, yf, (z0 + z1) / 2), (x1 - x0, 0.6, z1 - z0), m["hull"])
    for s in (-1, 1):
        C.box((s * 2.05, -9.95, 2.95), (0.45, 0.2, 5.9), m["trim"])            # door frame
        C.box((s * 5.0, -9.95, 3.8), (2.4, 0.15, 2.4), m["trim"])              # windows
        C.box((s * 5.0, -9.88, 3.8), (2.0, 0.15, 2.0), m["glow"])
        C.box((s * 5.0, -9.8, 3.8), (0.18, 0.1, 2.0), m["trim"])
        C.box((s * 7.7, -14.5, 4.5), (0.6, 8.4, 9.0), m["hull"])               # side walls
    C.box((0, -9.95, 5.95), (4.55, 0.2, 0.45), m["trim"])
    C.box((0, -18.5, 4.5), (16.0, 0.6, 9.0), m["hull2"])                       # back wall
    C.box((0, -14.4, 9.3), (17.0, 9.2, 0.6), m["hull2"])                       # roof
    C.box((0, -9.75, 9.4), (17.2, 0.3, 0.35), m["trim"])
    C.box((0, -14.3, 0.06), (14.8, 7.6, 0.08), mat("sd_rug", "#8f1d2c", 0.9))
    C.box((0, -18.1, 4.0), (6.0, 0.1, 4.0), emit_mat("sd_inside", "#ffb85c", 0.9))
    P.gold_pile(C, m, rng, -1.2, -15.0, 0.1, r=2.0)
    P.railing(C, m, -7.8, -10.2, 7.8, -10.2, z=9.6, h=1.4)
    cabin = C.build()
    cabin.append(K.text("CAPTAIN", (0, -9.9, 7.4), 1.35, "#ffd23f", emit=0.8))
    S.cutaway(cabin, (0.0, -10.0, 0.0), (0.0, 1.0, 0.0))
    # ---- masts and sails
    P.mast(m, -13.0, -13.0, 0.0, 34.0, 13.0, 19.0, 12.0, with_skull=True)
    P.mast(m, 14.0, -14.0, 0.0, 29.0, 11.0, 17.0, 10.0)
    # ---- stolen loot and ship clutter along the sides
    L = Batch("sd_loot")
    P.couch(L, m, -19.0, -9.0, 0.0, 0)
    P.couch(L, m, -18.6, -9.2, 2.5, 2)
    P.bathtub(L, m, 19.0, -9.5, 0.0)
    P.couch(L, m, 19.2, -9.6, 2.5, 1)
    P.bathtub(L, m, -19.5, -16.0, 0.0)
    P.gold_pile(L, m, rng, 11.5, -8.0, 0.0, r=2.0)
    for x in (-21.5, 21.5):
        P.lantern(L, m, x, 2.0, h=6.0)
    for x in (-10.0, 10.0):
        P.lantern(L, m, x, -19.2, h=5.0)
    L.build()
    for x, y, s in ((-12.0, -8.5, 1.0), (-21.0, -2.0, 1.0), (21.0, 8.0, 1.0), (-20.5, 12.0, 0.85)):
        P.barrel(m, x, y, 0.0, s)
    for x, y, s, yaw in ((16.5, -4.5, 2.4, 20), (21.0, -2.5, 2.0, -15), (-21.0, 5.0, 2.4, 10)):
        P.crate(m, x, y, 0.0, s, yaw)
    # ---- the town on the horizon
    T = Batch("sd_town")
    walls = [mat("sd_wall_%d" % i, c, 0.85) for i, c in enumerate(("#d9b08c", "#8fb0c9", "#c98f8f"))]
    for i in range(40):
        a = math.radians(i * 9 + rng.uniform(-3, 3))
        r = rng.uniform(130, 180)
        x, y, h = math.cos(a) * r, math.sin(a) * r, rng.uniform(8, 18)
        T.box((x, y, -9.0 + h / 2), (12, 12, h), rng.choice(walls))
        T.cone((x, y, -9.0 + h), 10.0, 0.0, 5.0, m["hull2"], 4, rot=math.pi / 4)
    T.build(shadows=False)
