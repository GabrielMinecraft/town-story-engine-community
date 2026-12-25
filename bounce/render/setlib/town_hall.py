"""town_hall: inside the town hall meeting room (I'm BOARD, 2026-12-14; metadata in town_hall.json).

A raised wooden stage at the back (-y, top z 1.5, front edge y -9) with the mayor's podium, a projector screen
showing a fence slide, a big wall clock and the town flag; rows of wooden pews facing the stage on both sides of a
centre aisle (x -2.6..2.6); tall bright windows on both side walls; double doors at the front (+y, y 16) with gold
handles at z ~3 (put the "padlock" prop on them). All walls and the ceiling are cutaways, so every angle works.
The board pile goes on the floor screen-left of the stage (+x ~ 9, y ~ -7). Pew seats: core/propinfo.py SEATS.
"""
import math

import proplib
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway

X0, X1, Y0, Y1, H = -17.0, 17.0, -18.0, 16.0, 15.0
STAGE_Z, STAGE_Y = 1.5, -9.0                 # stage top height and front edge
PEW_ROWS = (-4.0, 0.5, 5.0, 9.5)             # pew centre lines (y)
PEW_X = (-7.0, 7.0)                          # left / right blocks (centre x)


def build(rng, lk):
    floor = _noise_mat("th_floor", "#a8743f", "#94622f", scale=5.0, rough=0.45, bump=0.08, detail=2)
    plane("th_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)

    wall = mat("th_wall", "#f4ecd8", 0.85)
    wain = mat("th_wain", "#6b4226", 0.6)
    trim = mat("th_trim", "#fffaf0", 0.5)
    sky = emit_mat("th_window", "#dcefff", 1.9)
    wood = mat("th_wood", "#8b5a2b", 0.55)
    stage_wood = _noise_mat("th_stage", "#7a4a24", "#6b3f1e", scale=4.0, rough=0.5, bump=0.06, detail=2)
    curtain = mat("th_curtain", "#9f1d2b", 0.85)
    gold = mat("th_gold", "#eab308", 0.25)
    flag_g, flag_w = mat("th_flag_g", "#15803d", 0.7), mat("th_flag_w", "#f8fafc", 0.7)
    slide_bg, slide_sky = mat("th_slide_bg", "#f8fafc", 0.8), emit_mat("th_slide_sky", "#bfe3ff", 0.6)
    slide_fence = mat("th_slide_fence", "#a0703c", 0.8)

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 2.0), (size[0], size[1], 4.0), wain)
        B.box((cx, cy, 4.0 + (H - 4.0) / 2), (size[0], size[1], H - 4.0), wall)
        B.box((cx, cy, 4.1), (size[0] + 0.1, size[1] + 0.2, 0.25), trim)               # chair rail
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back(B):                                                   # behind the stage: curtains, screen frame, flags
        for sx in (-1, 1):
            B.box((sx * 12.5, Y0 + 0.6, STAGE_Z + 6.0), (6.0, 0.4, 12.0), curtain)
        B.box((0.0, Y0 + 0.6, H - 1.3), (34.0, 0.5, 2.6), curtain)                      # valance
        for sx in (-1, 1):                                          # town flags on poles
            B.box((sx * 9.0, Y0 + 1.5, STAGE_Z + 3.5), (0.15, 0.15, 7.0), gold)
            B.box((sx * 9.0 + sx * 1.1, Y0 + 1.5, STAGE_Z + 5.9), (2.2, 0.06, 1.4), flag_g)
            B.box((sx * 9.0 + sx * 1.1, Y0 + 1.55, STAGE_Z + 5.9), (0.8, 0.06, 0.8), flag_w)

    def side(x, facing):
        def f(B):
            for y in (-12.0, -3.0, 6.0):
                B.box((x + facing * 0.3, y, 8.0), (0.25, 4.0, 8.0), trim)
                B.box((x + facing * 0.42, y, 8.0), (0.12, 3.4, 7.4), sky)
                B.box((x + facing * 0.5, y, 8.0), (0.08, 0.2, 7.4), trim)              # mullion
                B.box((x + facing * 0.5, y, 8.0), (0.08, 3.4, 0.2), trim)
            for y in (-16.0, -7.5, 1.5, 10.5):                                          # pilasters
                B.box((x + facing * 0.35, y, H / 2), (0.7, 1.2, H), trim)
        return f

    def front(B):                                                  # double doors with gold handles
        B.box((0.0, Y1 - 0.3, 5.0), (8.0, 0.4, 10.0), trim)
        for sx in (-1, 1):
            B.box((sx * 1.7, Y1 - 0.55, 4.6), (3.3, 0.3, 9.2), wood)
            B.box((sx * 1.7, Y1 - 0.72, 6.6), (2.5, 0.06, 3.0), mat("th_door_inset", "#744a24", 0.6))
            B.box((sx * 1.7, Y1 - 0.72, 2.6), (2.5, 0.06, 2.6), mat("th_door_inset", "#744a24", 0.6))
            B.box((sx * 0.45, Y1 - 0.85, 3.1), (0.2, 0.3, 1.2), gold)                  # handles (padlock goes here)
        B.box((0.0, Y1 - 0.4, 10.6), (6.0, 0.3, 1.2), trim)
        for sx in (-11.0, 11.0):                                    # notice boards beside the doors
            B.box((sx, Y1 - 0.3, 6.0), (4.0, 0.2, 3.0), mat("th_cork", "#c08a4c", 0.9))
            for i, c in enumerate(("#fde68a", "#bfdbfe", "#fecaca")):
                B.box((sx - 1.1 + i * 1.1, Y1 - 0.45, 6.0 + (0.3 if i % 2 else -0.2)), (0.9, 0.05, 1.2),
                      mat("th_note_" + c, c, 0.8))

    wall_group("th_back", (0, Y0 - 0.25), (X1 - X0, 0.5), (0, Y0, 0), (0, 1, 0), back)
    wall_group("th_front", (0, Y1 + 0.25), (X1 - X0, 0.5), (0, Y1, 0), (0, -1, 0), front)
    wall_group("th_left", (X0 - 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X0, 0, 0), (1, 0, 0), side(X0, 1))
    wall_group("th_right", (X1 + 0.25, (Y0 + Y1) / 2), (0.5, Y1 - Y0), (X1, 0, 0), (-1, 0, 0), side(X1, -1))

    # the stage: a raised platform with a front lip and centre steps
    St = Batch("th_stage")
    St.box((0.0, (Y0 + STAGE_Y) / 2, STAGE_Z / 2), (X1 - X0, STAGE_Y - Y0, STAGE_Z), stage_wood)
    St.box((0.0, STAGE_Y - 0.1, STAGE_Z - 0.1), (X1 - X0, 0.25, 0.25), trim)
    for i in range(3):                                              # steps down the middle
        h = STAGE_Z * (3 - i) / 4
        St.box((0.0, STAGE_Y + 0.45 + i * 0.9, h / 2), (4.0, 0.9, h), stage_wood)
    St.build()

    # the screen with Mayor Plank's fence slide on it
    K.place("11223713520", (0.0, Y0 + 1.3, STAGE_Z + 3.2), yaw=0, scale=0.55)
    Sl = Batch("th_slide")
    sy = Y0 + 1.75
    Sl.box((0.0, sy, STAGE_Z + 6.7), (10.4, 0.06, 5.6), slide_bg)
    Sl.box((0.0, sy + 0.04, STAGE_Z + 7.5), (10.0, 0.05, 3.6), slide_sky)
    for i in range(14):                                             # a fence drawn on the slide
        x = -4.6 + i * 0.7
        Sl.box((x, sy + 0.08, STAGE_Z + 5.6), (0.45, 0.05, 2.4), slide_fence)
    Sl.box((0.0, sy + 0.1, STAGE_Z + 6.1), (9.6, 0.05, 0.25), slide_fence)
    Sl.box((0.0, sy + 0.1, STAGE_Z + 5.0), (9.6, 0.05, 0.25), slide_fence)
    Sl.build()
    K.text("FENCES: PART 7", (0.0, sy + 0.12, STAGE_Z + 8.9), 0.7, "#1f2937")

    # big wall clock on the curtain (screen-right of the screen): face toward +y, hands at 3 o'clock
    ck = proplib.Kit("th_clock")
    cx, cy, cz = -10.5, Y0 + 1.05, STAGE_Z + 9.2
    ck.cyl(1.7, 0.25, (cx, cy, cz), "#fdfcf7", rot=(90, 0, 0), sides=32, rough=0.4)
    ck.torus(1.7, 0.16, (cx, cy + 0.05, cz), "#3b2a1a", rot=(90, 0, 0), rough=0.4)
    for i in range(12):
        a = math.radians(i * 30)
        ck.box((0.12, 0.05, 0.32 if i % 3 == 0 else 0.18), (cx + 1.35 * math.sin(a), cy + 0.14, cz + 1.35 * math.cos(a)),
               "#1f2937", rot=(0, -i * 30, 0), bevel=0.0)
    ck.box((0.12, 0.06, 0.95), (cx, cy + 0.17, cz + 0.42), "#111111", bevel=0.0)          # minute hand at 12
    ck.box((0.75, 0.06, 0.14), (cx - 0.33, cy + 0.2, cz), "#111111", bevel=0.0)           # hour hand at 3
    ck.sphere(0.12, (cx, cy + 0.22, cz), "#b45309")

    # the podium on the stage
    K.place("4575790760", (3.5, -12.0, STAGE_Z), yaw=0, scale=0.85, occ=True)

    # pews facing the stage on both sides of the aisle
    for y in PEW_ROWS:
        for x in PEW_X:
            K.place("605485203", (x, y, 0.0), yaw=180, scale=0.95, occ=True)

    C = Batch("th_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X0 + 40, Y1 - Y0 + 40, 0.4), mat("th_ceil", "#faf6ec", 0.85))
    for y in (-10.0, 0.0, 10.0):
        C.box((0.0, y, H - 0.3), (2.4, 2.4, 0.4), emit_mat("th_lamp", "#fff4dc", 3.5))   # pendant lamps
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
    K.area_light((0, -2.0, H - 0.6), (20.0, 26.0), 1500.0, "#fff3e0", shadow=True, square=False)
    K.area_light((0, -13.0, H - 2.0), (16.0, 5.0), 600.0, "#ffe9c7", shadow=False)        # stage wash
    for x, rz in ((X0 + 1.0, -90), (X1 - 1.0, 90)):
        K.area_light((x, -3.0, 8.0), (20.0, 7.0), 420.0, "#dcefff", shadow=False,
                     rot=(math.radians(90), 0, math.radians(rz)))
