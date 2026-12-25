"""paper_world: the inside of a child's drawing (saved set; metadata in paper_world.json).

A sheet of paper on a wooden desk, as big as a town: crayon house, sun, tree and dog drawn flat on it, giant crayons
lying around. Actors stand on the page like drawings that got up. The far wall is a soft bedroom blur.
From samjennings975-oss's fork (2026-12-22).
"""
import math

from sets import Batch, emit_mat, mat, plane, _noise_mat


def build(rng, lk):
    plane("pw_desk", -900, -900, 900, 900, -0.4, _noise_mat("pw_desk", "#b9793f", "#a56a34", scale=5.0, rough=0.7, bump=0.05))
    B = Batch("pw")
    B.box((0, -12.0, -0.2), (62.0, 78.0, 0.38), mat("pw_paper", "#fbfaf4", 0.95))
    line = mat("pw_line", "#a9d3f5", 0.9)
    for k in range(18):
        B.box((0, -48.0 + k * 4.2, 0.0), (62.0, 0.16, 0.03), line)
    B.box((-25.0, -12.0, 0.0), (0.2, 78.0, 0.035), mat("pw_margin", "#ff9aa8", 0.9))

    def stroke(pts, color, w=0.45, name=None):
        m = mat("pw_" + color.strip("#"), color, 0.95)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L, a = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
            for j in (-1, 1):                                                   # doubled, wobbly crayon
                B.box(((x0 + x1) / 2 + j * 0.12, (y0 + y1) / 2 + rng.uniform(-0.15, 0.15), 0.03), (L + w, w * 0.7, 0.04), m,
                      a + rng.uniform(-1.5, 1.5))
    # far away from the camera is "up" on the page (-y), x is mirrored for the viewer
    stroke([(20, -14), (8, -14), (8, -25), (20, -25), (20, -14)], "#ef4444")                          # house
    stroke([(21.5, -25), (14, -33), (6.5, -25)], "#7c3aed")
    stroke([(15.5, -14), (15.5, -19), (12.5, -19), (12.5, -14)], "#2563eb")
    sun = [(-14 + 4 * math.cos(a), -36 + 4 * math.sin(a)) for a in [i * math.pi / 8 for i in range(17)]]
    stroke(sun, "#f59e0b")
    for i in range(8):
        a = i * math.pi / 4
        stroke([(-14 + 5.4 * math.cos(a), -36 + 5.4 * math.sin(a)), (-14 + 7.4 * math.cos(a), -36 + 7.4 * math.sin(a))], "#f59e0b")
    stroke([(-15, -13), (-15, -20)], "#92400e", 0.8)                                                     # tree
    stroke([(-15 + 3.6 * math.cos(a), -23 + 3.2 * math.sin(a)) for a in [i * math.pi / 6 for i in range(13)]], "#22a34a", 0.7)
    stroke([(x * 2.0 - 26, -12.4 + (0.9 if x % 2 else 0)) for x in range(27)], "#22a34a")                # grass
    for i, (x, y, yaw, c) in enumerate(((-39, -22, 70, "#ef4444"), (-37, -4, 100, "#2563eb"), (39, -16, 95, "#22a34a"),
                                        (42, -34, 60, "#facc15"))):                                      # crayons
        B.box((x, y, 1.2), (20.0, 3.0, 3.0), mat("pw_cr%d" % i, c, 0.6), yaw)
        cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        B.box((x + cs * 11.0, y + sn * 11.0, 1.2), (2.6, 2.0, 2.0), mat("pw_cr%d" % i, c, 0.6), yaw)
    B.box((0, -190.0, 160.0), (900.0, 2.0, 420.0), mat("pw_wall", "#ffdfe9", 0.95))                       # bedroom wall
    for k in range(-14, 15):
        B.box((k * 22.0, -188.5, 160.0), (9.0, 1.0, 420.0), mat("pw_stripe", "#ffcfe0", 0.95))
    B.box((70.0, -186.0, 74.0), (70.0, 3.0, 60.0), mat("pw_frame", "#ffffff", 0.6))
    B.box((70.0, -184.5, 74.0), (62.0, 2.0, 52.0), emit_mat("pw_window", "#cdeaff", 1.0))
    B.build()
