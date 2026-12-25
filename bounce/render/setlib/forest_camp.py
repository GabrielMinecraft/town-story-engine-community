"""forest_camp: a dark pine clearing with a stone-ringed campfire at (0, -3), fallen branches at the sides and a
wall of pines all round (saved set; metadata in forest_camp.json). Warm firelight, cold moonlight."""
import math

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, plane

FIRE = (0.0, -3.0)


def build(rng, lk):
    ground = _noise_mat("forest_floor", "#1d3a24", "#2a4a2c", scale=14.0, rough=0.95, bump=0.35, detail=5)
    plane("forest_floor", -900, -900, 900, 900, 0.0, ground)
    dirt = _noise_mat("camp_dirt", "#3a2a1e", "#4a3826", scale=20.0, rough=0.95, bump=0.2)
    G = Batch("camp_ground")
    G.box((FIRE[0], FIRE[1], 0.03), (13.0, 11.0, 0.06), dirt, 0)
    G.build()
    leaf, trunk = mat("leaf", "#1f3a2e", 0.85), mat("trunk", "#4a2a20", 0.8)
    stone, log_m = mat("fire_stone", "#6f6d78", 0.85), mat("fire_log", "#5a3a22", 0.9)
    ember = emit_mat("ember", "#ff5a14", 5.0)
    B = Batch("camp")
    for i in range(10):                                       # stone ring
        a = i * math.tau / 10
        B.box((FIRE[0] + 2.1 * math.cos(a), FIRE[1] + 2.1 * math.sin(a), 0.4), (1.0, 0.9, 0.8), stone, math.degrees(a))
    for i, yaw in enumerate((15, 80, 140)):                   # burnt logs under the flame
        B.box((FIRE[0], FIRE[1], 0.35 + 0.15 * i), (3.2, 0.55, 0.55), log_m, yaw)
    B.box((FIRE[0], FIRE[1], 0.2), (2.0, 2.0, 0.3), ember, 0)
    for (x, y, yaw, L) in ((-15, -5, 25, 4.0), (-13, 1, -40, 3.2), (14, -6, -20, 3.6), (16, 0, 60, 3.0),
                           (-9, -11, 70, 3.4), (10, -12, 10, 3.0)):   # fallen branches
        B.box((x, y, 0.3), (L, 0.45, 0.45), log_m, yaw)
        B.box((x + 0.6, y + 0.5, 0.6), (L * 0.5, 0.3, 0.3), log_m, yaw + 35)
    for i in range(64):                                       # close pines ring the clearing
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(20, 34) if i < 26 else rng.uniform(34, 70)
        x, y = FIRE[0] + math.cos(a) * r, FIRE[1] + math.sin(a) * r
        if y > 14 and abs(x) < 7:
            continue                                          # keep the default camera lane open
        if 3 < x < 28 and -32 < y < -6:
            continue                                          # open ground for the action
        S.voxel_pine(B, x, y, rng.uniform(1.2, 2.0), leaf, trunk, rot=rng.uniform(-0.3, 0.3))
    for i in range(110):                                      # far ring (hazed)
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(75, 230)
        S.voxel_pine(B, math.cos(a) * r, math.sin(a) * r, rng.uniform(2.0, 3.6), leaf, trunk)
    B.build()
    S.point((FIRE[0], FIRE[1] + 1.0, 3.5), "#ff8a2a", 2400.0, 1.2)        # firelight on faces and ground
    S.point((FIRE[0], FIRE[1] + 6.0, 5.0), "#ff9a40", 900.0, 1.5)
    S.point((15.0, -17.0, 14.0), "#7f8fff", 9000.0, 4.0)                 # cold moon-glow over the fight ground
