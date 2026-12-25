"""dino_plain: a wide open prehistoric plain on the Roblox baseplate (saved set from negro0935's fork; metadata in
dino_plain.json).

Made for giant creatures: nothing stands within 230 studs of the origin, so a camera can back off 100+ studs to
frame a long-neck three school buses long. Far away: big voxel pines, fern clumps, stepped brown hills and a
cartoon volcano behind the action (-y) with a glowing top and a puff of smoke. Kid-safe, no lava on the ground.
"""
import math

import sets as S
from sets import Batch, mat, emit_mat


def _hill(B, x, y, w, h, m, steps=4):
    for k in range(steps):
        f = 1.0 - k / steps
        B.box((x, y, h * k / steps + h / steps / 2), (w * f, w * 0.7 * f, h / steps), m)


def build(rng, lk):
    S.baseplate(size=2400.0)
    B = Batch("dino_plain")
    leaf, leaf2, trunk = mat("leaf", "#3f9c3c", 0.8), mat("leaf2", "#2f7d32", 0.8), mat("trunk", "#6b4630", 0.8)
    rock, rock2 = mat("rock", "#9a7b5c", 0.9), mat("rock2", "#7d634a", 0.9)
    glow, smoke = emit_mat("volcano_glow", "#ff8a1f", 3.0), mat("smoke", "#d9d9de", 0.9)
    # the volcano: far behind the action, a little screen-right, so wides from +y have it on the horizon
    vx, vy = 80.0, -560.0
    for k in range(7):
        f = 1.0 - k / 8.0
        B.box((vx, vy, 9.0 * k + 4.5), (150 * f, 120 * f, 9.0), rock if k % 2 else rock2)
    B.box((vx, vy, 63.5), (34, 26, 1.2), glow)
    for (dx, dz, s) in ((0, 72, 16), (8, 86, 20), (-4, 102, 24)):
        B.box((vx + dx, vy, dz), (s, s * 0.8, s * 0.7), smoke)
    # stepped hills around the horizon
    for i in range(16):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(480, 640)
        _hill(B, math.cos(a) * r, math.sin(a) * r, rng.uniform(60, 120), rng.uniform(20, 45),
              rock if i % 2 else rock2)
    # big pines and ferns in a ring 240-420 studs out
    for i in range(160):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(240, 420)
        x, y = math.cos(a) * r, math.sin(a) * r
        if rng.random() < 0.7:
            S.voxel_pine(B, x, y, rng.uniform(2.6, 4.6), leaf if i % 3 else leaf2, trunk, rot=rng.uniform(-0.3, 0.3))
        else:                                                   # a fern clump: fanned leaf slabs
            for k in range(5):
                ang = k * 72 + rng.uniform(-15, 15)
                B.box((x, y, 0.6 + k * 0.5), (2.2, 14.0, 0.6), leaf2, math.radians(ang))
    B.build()
