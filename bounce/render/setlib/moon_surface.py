"""moon_surface: standing on the Man in the Moon (saved set; metadata in moon_surface.json). Over the Moon, 2026-12-15.

A close-up patch of the moon: the top of a huge pale-gold sphere (radius 70, top at z 0 under the actors), glowing,
with crater dimples, curving away so the horizon drops off in every direction; the dawn sky behind (look
`sky_high`). Real-size actors stand on it (Grandpa waving his ticket). A few tiny people further back (built here,
small and far, so they read as "everyone he kept").
"""
import math

from sets import Batch, mat, emit_mat

R = 70.0


def _cap(B, material, r, cz, lat0, lat1, nlat=14, nlon=48):
    """Sphere band between polar angles lat0..lat1 (0 = top), centre (0, 0, cz)."""
    verts, faces = [], []
    for i in range(nlat + 1):
        th = lat0 + (lat1 - lat0) * i / nlat
        for j in range(nlon):
            ph = 2 * math.pi * j / nlon
            verts.append((r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), cz + r * math.cos(th)))
    for i in range(nlat):
        for j in range(nlon):
            a, b = i * nlon + j, i * nlon + (j + 1) % nlon
            faces.append((a, b, b + nlon, a + nlon))
    B.mesh(verts, faces, material)


def build(rng, lk):
    gold = emit_mat("ms_gold", "#ffe7a0", 1.1)
    dark = mat("ms_crater", "#e2c068", 0.7)
    B = Batch("ms_moon")
    _cap(B, gold, R, -R, 0.0, math.radians(70))
    for k in range(40):                                      # crater dimples: darker rings flat on the surface
        th = math.radians(rng.uniform(4, 55))
        ph = rng.uniform(0, 2 * math.pi)
        x, y = R * math.sin(th) * math.cos(ph), R * math.sin(th) * math.sin(ph)
        if abs(x) < 6 and -6 < y < 10:                       # keep the standing spot clean
            continue
        z = -R + R * math.cos(th) + 0.05
        r = rng.uniform(1.5, 5.0)
        B.cone((x, y, z - 0.3), r, r * 0.8, 0.45, dark, sides=12)
    B.build()
    T = Batch("ms_tiny")                                     # tiny people far back on the surface
    cols = ("#e63946", "#457b9d", "#2a9d8f", "#f4a261", "#8338ec", "#ffbe0b")
    for k in range(14):
        ph = math.radians(rng.uniform(200, 340))             # behind the actors (-y side)
        th = math.radians(rng.uniform(14, 30))
        x, y = R * math.sin(th) * math.cos(ph), R * math.sin(th) * math.sin(ph)
        z = -R + R * math.cos(th)
        c = cols[k % len(cols)]
        T.box((x, y, z + 0.55), (0.7, 0.45, 1.1), mat("ms_tiny%d" % (k % len(cols)), c, 0.8))
        T.box((x, y, z + 1.35), (0.5, 0.5, 0.5), mat("ms_skin", "#f2c9a0", 0.8))
        T.box((x + 0.45, y, z + 1.4), (0.2, 0.2, 0.7), mat("ms_tiny%d" % (k % len(cols)), c, 0.8))   # a waving arm
    T.build()
