"""elevator: inside a lift car (saved set; metadata in elevator.json). Ported from deividolivera219-tech's fork (2026-12-22).

A 13 x 12 stud steel car around the origin. Back wall (-y): the closed sliding doors, a floor display above them.
Screen-right wall (x = -X, the camera sees +x on its left): the button panel at shoulder height with round lit
buttons. Handrails on the side walls, a light panel in the ceiling. Indoor: every wall and the ceiling are cutaways.
"""
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway


def build(rng, lk):
    X, Y, H = 6.5, 6.0, 10.0
    plane("el_floor", -X - 20, -Y - 20, X + 20, Y + 20, 0.0, K.checker_mat("el_floor", "#4b5563", "#6b7280", 1.5)
          if hasattr(K, "checker_mat") else mat("el_floor", "#5b6270", 0.5))
    steel = mat("el_steel", "#c3c9d2", 0.28)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.7
    dark = mat("el_dark", "#8f97a3", 0.3)
    rail = mat("el_rail", "#e5e7eb", 0.2)

    def wall(name, c, size, p, n, extra=None):
        B = Batch(name)
        B.box((c[0], c[1], H / 2), size + (H,), steel)
        B.box((c[0], c[1], 0.3), (size[0] + 0.02, size[1] + 0.02, 0.6), dark)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):
        for x in (-1.55, 1.55):                                    # the two door panels
            B.box((x, -Y + 0.3, 3.9), (3.0, 0.15, 7.6), dark)
        B.box((0, -Y + 0.35, 3.9), (0.08, 0.2, 7.6), mat("el_gap", "#1f2937", 0.5))
        B.box((0, -Y + 0.3, 8.4), (2.6, 0.15, 1.1), mat("el_disp", "#111827", 0.3))
        B.box((-3.6, -Y + 0.3, 5.2), (0.6, 0.15, 6.0), rail)

    def side_panel(B):                                             # x = -X: button panel (screen-right)
        B.box((-X + 0.3, 2.2, 4.6), (0.2, 1.6, 3.6), mat("el_panel", "#9ca3af", 0.25))
        lit = emit_mat("el_btn_lit", "#fbbf24", 2.5)
        off = mat("el_btn", "#f3f4f6", 0.3)
        for r in range(5):
            for c in range(2):
                B.box((-X + 0.42, 1.85 + c * 0.7, 3.4 + r * 0.55), (0.12, 0.42, 0.38), lit if (r, c) == (2, 1) else off)
        B.box((-X + 0.45, 2.2, 6.1), (0.1, 1.2, 0.5), mat("el_alarm", "#dc2626", 0.4))
        B.box((-X + 0.4, 0, 3.4), (0.2, 9.0, 0.25), rail)

    def other(B):
        B.box((X - 0.4, 0, 3.4), (0.2, 9.0, 0.25), rail)

    wall("el_back", (0, -Y - 0.25), (2 * X, 0.5), (0, -Y, 0), (0, 1, 0), back)
    wall("el_front", (0, Y + 0.25), (2 * X, 0.5), (0, Y, 0), (0, -1, 0))
    wall("el_left", (-X - 0.25, 0), (0.5, 2 * Y), (-X, 0, 0), (1, 0, 0), side_panel)
    wall("el_right", (X + 0.25, 0), (0.5, 2 * Y), (X, 0, 0), (-1, 0, 0), other)
    K.text("3", (0, -Y + 0.42, 8.4), 0.8, "#ef4444", emit=3.0)
    C = Batch("el_ceiling")
    C.box((0, 0, H + 0.2), (2 * X + 40, 2 * Y + 40, 0.4), mat("el_ceil", "#d1d5db", 0.6))
    C.box((0, 0, H - 0.1), (6.0, 6.0, 0.15), emit_mat("el_light", "#f8fafc", 1.6))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, 0, H - 0.4), (6.0, 6.0), 600.0, "#f4f8ff", shadow=True, square=True)
