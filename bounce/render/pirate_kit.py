"""Shared pieces for the pirate sets (setlib/harbor.py, setlib/ship_deck.py): planks, water, barrels, crates, masts,
black sails with a skull, and set-dressing loot (couches, bathtubs, gold). Built for "Lock Up" (2026-12-05)."""
import math

import sets as S
import sets_school as K
from sets import Batch, plane, mat, emit_mat, _noise_mat


def materials():
    return dict(
        planks=[mat("pk_plank_%d" % i, c, 0.8) for i, c in enumerate(("#a8743f", "#9a6836", "#b27f49"))],
        seam=mat("pk_seam", "#4a2f1a", 0.9),
        hull=mat("pk_hull", "#6e4524", 0.75),
        hull2=mat("pk_hull2", "#4f301a", 0.75),
        trim=mat("pk_trim", "#d9a441", 0.45),
        wood=mat("pk_wood", "#7a4f2c", 0.7),
        dark=mat("pk_dark", "#2b1c12", 0.8),
        iron=mat("pk_iron", "#3b3f46", 0.4),
        sail=mat("pk_sail", "#23222b", 0.85),
        bone=mat("pk_bone", "#f4f0e2", 0.6),
        rope=mat("pk_rope", "#c9a66b", 0.9),
        gold=mat("pk_gold", "#ffc928", 0.25, emit=0.25),
        white=mat("pk_white", "#f3f4f6", 0.25),
        couch=[mat("pk_couch_r", "#c2413b", 0.85), mat("pk_couch_g", "#3f8f5f", 0.85),
               mat("pk_couch_b", "#3b6fc2", 0.85)],
        glow=emit_mat("pk_glow", "#ffcf6e", 2.4),
        water=_noise_mat("pk_water", "#14557a", "#1f7596", scale=14.0, rough=0.18, bump=0.6, detail=3),
    )


def planks(B, m, rng, x0, x1, y0, y1, z=0.0, w=1.6):
    """A plank floor with its top at z; boards run along x with dark seams."""
    B.box(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.35), (x1 - x0, y1 - y0, 0.5), m["seam"])
    y = y0
    while y < y1 - 0.05:
        d = min(w, y1 - y)
        x = x0
        while x < x1 - 0.05:
            ln = min(rng.uniform(7, 13), x1 - x)
            B.box((x + ln / 2, y + d / 2, z - 0.1), (ln - 0.08, d - 0.1, 0.2), rng.choice(m["planks"]))
            x += ln
        y += d


def water(m, z):
    plane("pk_water", -900, -900, 900, 900, z, m["water"])


def barrel(m, x, y, z=0.0, s=1.0):
    B = Batch("pk_barrel")
    B.cone((x, y, z), 0.95 * s, 1.15 * s, 1.3 * s, m["wood"], 12)
    B.cone((x, y, z + 1.3 * s), 1.15 * s, 0.95 * s, 1.3 * s, m["wood"], 12)
    for h in (0.35, 2.15):
        B.cone((x, y, z + h * s), 1.12 * s, 1.12 * s, 0.18 * s, m["iron"], 12)
    obs = B.build()
    S.occluder(obs)
    return obs


def crate(m, x, y, z=0.0, s=2.2, yaw=0.0):
    B = Batch("pk_crate")
    B.box((x, y, z + s / 2), (s, s, s), m["planks"][2], yaw=yaw)
    for h in (0.12, s - 0.12):
        B.box((x, y, z + h), (s + 0.12, s + 0.12, 0.24), m["wood"], yaw=yaw)
    obs = B.build()
    S.occluder(obs)
    return obs


def lantern(B, m, x, y, h=6.0, z=0.0):
    B.box((x, y, z + h / 2), (0.35, 0.35, h), m["dark"])
    B.box((x, y, z + h + 0.55), (0.8, 0.8, 0.9), m["glow"])
    B.box((x, y, z + h + 1.15), (1.1, 1.1, 0.25), m["iron"])


def couch(B, m, x, y, z, i=0):
    c = m["couch"][i % 3]
    B.box((x, y, z + 0.8), (5.0, 2.2, 1.0), c)
    B.box((x, y - 0.85, z + 1.9), (5.0, 0.6, 1.9), c)
    for s in (-1, 1):
        B.box((x + s * 2.35, y, z + 1.55), (0.6, 2.2, 0.8), c)
        B.box((x + s * 2.0, y + 0.7, z + 0.15), (0.35, 0.35, 0.3), m["dark"])


def bathtub(B, m, x, y, z):
    B.box((x, y, z + 0.55), (4.4, 2.2, 0.4), m["white"])
    for s in (-1, 1):
        B.box((x, y + s * 1.0, z + 1.35), (4.4, 0.3, 1.5), m["white"])
        B.box((x + s * 2.05, y, z + 1.35), (0.3, 2.2, 1.5), m["white"])
        B.box((x + s * 1.7, y + 0.8, z + 0.17), (0.45, 0.45, 0.35), m["gold"])
    B.box((x - 1.9, y, z + 2.45), (0.2, 0.2, 0.7), m["iron"])
    B.box((x - 1.6, y, z + 2.75), (0.7, 0.2, 0.2), m["iron"])


def gold_pile(B, m, rng, x, y, z, r=2.0, n=60):
    B.cone((x, y, z), r, r * 0.2, r * 0.55, m["gold"], 10)
    for _ in range(n):
        a, d = rng.uniform(0, 6.283), rng.uniform(0, r * 1.15)
        B.cone((x + math.cos(a) * d, y + math.sin(a) * d, z + max(0.0, (r - d) * 0.5)), 0.28, 0.28, 0.14,
               m["gold"], 8, rot=a)


def skull(m, x, y, z, s=1.0):
    """Skull and crossbones facing +y, centred on (x, z), standing just proud of y."""
    obs = []
    for tilt in (28, -28):
        b = S.box("pk_bone", (x, y, z - 1.4 * s), (7.0 * s, 0.2, 0.7 * s), m["bone"], bevel=0)
        b.rotation_euler[1] = math.radians(tilt)
        obs.append(b)
    for name, dx, dz, w, h, d, key in (("head", 0, 1.1, 4.0, 3.2, 0.35, "bone"), ("jaw", 0, -0.9, 2.4, 1.1, 0.35, "bone"),
                                       ("eye", -0.85, 0.9, 1.0, 1.1, 0.45, "dark"), ("eye", 0.85, 0.9, 1.0, 1.1, 0.45, "dark"),
                                       ("nose", 0, -0.1, 0.45, 0.55, 0.45, "dark"), ("gap", -0.45, -1.0, 0.15, 0.8, 0.45, "dark"),
                                       ("gap", 0.45, -1.0, 0.15, 0.8, 0.45, "dark")):
        obs.append(S.box("pk_skull_" + name, (x + dx * s, y + 0.1, z + dz * s), (w * s, d, h * s), m[key], bevel=0.12))
    return obs


def mast(m, x, y, z0, h, sail_w, sail_z, sail_h, with_skull=False):
    """A mast with a yard and a black sail hung just in front of it. Returns its objects (for cutaways)."""
    B = Batch("pk_mast")
    B.cone((x, y, z0), 0.8, 0.45, h, m["wood"], 10)
    for zz in (sail_z + sail_h / 2, sail_z - sail_h / 2):
        B.box((x, y + 0.55, zz), (sail_w + 1.4, 0.45, 0.45), m["wood"])
    B.box((x, y + 0.85, sail_z), (sail_w, 0.25, sail_h - 0.5), m["sail"])
    B.cone((x, y, z0 + h - 5.0), 1.5, 1.9, 1.6, m["hull2"], 10)               # crow's nest
    B.box((x + 1.6, y, z0 + h + 0.2), (3.0, 0.15, 1.8), m["sail"])              # flag
    obs = B.build()
    if with_skull:
        obs += skull(m, x, y + 1.05, sail_z, s=min(sail_w / 11.0, sail_h / 7.5))
    return obs


def railing(B, m, x0, y0, x1, y1, z=0.0, h=1.7, step=2.4):
    ln = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n = max(1, int(ln / step))
    for k in range(n + 1):
        f = k / n
        B.box((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, z + h / 2), (0.4, 0.4, h), m["wood"])
    B.box(((x0 + x1) / 2, (y0 + y1) / 2, z + h), (ln + 0.4, 0.55, 0.35), m["hull2"], yaw=yaw)
