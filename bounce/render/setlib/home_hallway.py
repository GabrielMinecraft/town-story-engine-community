"""home_hallway: an upstairs hallway with bedroom doors, and a real staircase down to the front hall (saved set;
metadata in home_hallway.json). Rebuilt 2026-12-17 (Don't Stay Up) with two floors: the old set was one level, with a
banister over nothing and a `stairs` prop on the same floor, so nobody could stand downstairs.

Upstairs (z = 0, unchanged): the hall runs along x (like school_hall) from x -20 to 20; bedroom doors line both long
walls (y ~= +-3), a runner rug down the middle, family photos, a wall sconce, a window at the x 20 end.
The landing is the x -20 end of the hall. From there a full-width staircase (15 steps, rise 0.5, tread 1.0) runs down
along -x to the front hall: the steps go from x -20 (top, z -0.5) to x -35 (bottom, z -7.5).
Downstairs (z = -8.0): the front hall, x -48 to -35: the front door, coat hooks and a mat on the x -48 end wall.
Stand someone downstairs with a beat "perch": {"theo": -8.0} at about (-40, 0); the foot of the stairs is x ~ -36.5.
Looking down the stairs from the landing (camera near x -18, high) sees the whole flight and the front hall.

Indoor: the long walls (both floors), the front-hall end wall and the ceiling are cutaways, so any angle works.
"""
import math

import night_kit as NK
import sets_school as K
from sets import Batch, mat, emit_mat, _noise_mat, plane, cutaway, point

DOOR_X = (-12.0, 4.0)   # door centers used on both sides upstairs
DROP = 8.0              # the front hall is this far below the upstairs floor
STEPS = 15              # rise DROP / (STEPS + 1) = 0.5, tread 1.0
X_FOOT = -20.0 - STEPS  # x -35: the bottom step's far edge, where the front-hall floor starts
X_END = -48.0           # the front-hall end wall (front door)


def build(rng, lk):
    X0, X1, W, H = -20.0, 20.0, 5.5, 8.5     # upstairs hall runs along x; walls at y = +-W
    ZL = -DROP
    planks = _noise_mat("hh_floor", "#b88955", "#a9793f", scale=7.0, rough=0.45, bump=0.08, detail=2)
    plane("hh_floor", X0, -W - 10, X1 + 20, W + 10, 0.0, planks)                            # upstairs
    plane("hh_floor_down", X_END - 10, -W - 10, X0, W + 10, ZL, planks)                    # front hall
    wall = mat("hh_wall", "#e7dcc8", 0.75)
    wain = mat("hh_wain", "#ffffff", 0.5)
    door_c = mat("hh_door", "#6b4a33", 0.55)
    frame = mat("hh_frame", "#f7f2e8", 0.5)
    knob = mat("hh_knob", "#c9a227", 0.3, spec=0.6)
    rail = mat("hh_rail", "#5a3d2a", 0.5)
    baluster = mat("hh_baluster", "#f1ece0", 0.4)
    tread = mat("hh_tread", "#9c6b3e", 0.45)
    riser = mat("hh_riser", "#f4efe4", 0.55)
    runner = mat("hh_runner", "#7a2e2e", 0.8)
    nightwin = NK.windows(lk)                  # night looks (room_night): night window cards, sconces at half
    glow = emit_mat("hh_frame_glow", "#ffe3a8", 0.9 if nightwin else 1.8)

    def door(B, x, side, z0=0.0):                              # side: +1 or -1 (which wall)
        y = side * (W - 0.08)
        B.box((x, y, z0 + 2.9), (3.0, 0.16, 6.2), frame)
        B.box((x, y - side * 0.05, z0 + 2.85), (2.5, 0.08, 5.8), door_c)
        B.box((x + side * 0.9, y - side * 0.1, z0 + 3.0), (0.16, 0.16, 0.16), knob)

    def photo(B, x, side, z):
        y = side * (W - 0.06)
        B.box((x, y, z), (1.3, 0.1, 1.6), frame)
        B.box((x, y - side * 0.03, z), (1.0, 0.06, 1.3), mat("hh_pic%d" % int(x * 10 + z), "#cbd5e1", 0.6))

    def long_wall(name, side, extra):
        """One long wall (y = side * W) over both floors: the upstairs hall plus the two-storey stairwell."""
        B = Batch(name)
        yc = side * (W + 0.25)
        L = X1 - X0
        B.box((0, yc, 2.0), (L, 0.5, 4.0), wain)                                              # upstairs
        B.box((0, yc, 4.0 + (H - 4.0) / 2), (L, 0.5, H - 4.0), wall)
        Ls, xs = X0 - X_END, (X0 + X_END) / 2                                                 # stairwell
        B.box((xs, yc, ZL + 2.0), (Ls, 0.5, 4.0), wain)
        B.box((xs, yc, ZL + 4.0 + (H - ZL - 4.0) / 2), (Ls, 0.5, H - ZL - 4.0), wall)
        B.box((0, yc, -DROP / 2), (L, 0.5, DROP), wall)                                       # under the upstairs floor
        for i in range(STEPS):                                                                # skirting up the stairs
            B.box((X0 - i - 0.5, side * (W - 0.06), -0.5 * (i + 1) + 0.35), (1.05, 0.12, 0.7), wain)
        x0r, z0r, x1r, z1r = X0 + 0.6, 3.1, X_FOOT - 0.6, ZL + 3.1                            # wall handrail
        dx, dz = x1r - x0r, z1r - z0r
        ln = math.hypot(dx, dz)
        B.obox(((x0r + x1r) / 2, side * (W - 0.25), (z0r + z1r) / 2), (dx / ln, 0, dz / ln), (0, 1, 0),
               (-dz / ln, 0, dx / ln), (ln, 0.22, 0.22), rail)
        extra(B)
        cutaway(B.build(), (0, side * W, 0), (0, -side, 0))

    def near(B):                                               # y = -W: two doors + photos upstairs, coat hooks down
        for dx in DOOR_X:
            door(B, dx, -1)
        photo(B, -4.0, -1, 4.6)
        photo(B, 10.0, -1, 4.8)
        B.box((-16.0, -(W - 0.05), 4.2), (1.0, 0.06, 0.6), glow)                               # wall sconce glow
        photo(B, -27.0, -1, ZL + 9.5)                                                          # photos up the stairs
        photo(B, -31.0, -1, ZL + 7.6)
        B.box((-42.0, -(W - 0.08), ZL + 5.2), (4.0, 0.16, 0.3), rail)                         # coat hook rail
        for i, c in enumerate(("#2563eb", "#dc2626", "#16a34a")):
            B.box((-43.3 + i * 1.3, -(W - 0.45), ZL + 4.2), (0.9, 0.6, 1.8), mat("hh_coat%d" % i, c, 0.85))

    def far(B):                                                # y = +W: two doors + photos upstairs, a sconce down
        for dx in DOOR_X:
            door(B, dx, 1)
        photo(B, -2.0, 1, 5.0)
        photo(B, 12.0, 1, 4.6)
        photo(B, -29.0, 1, ZL + 8.6)
        B.box((-41.0, W - 0.05, ZL + 5.6), (1.0, 0.06, 0.6), glow)

    long_wall("hh_near", -1, near)
    long_wall("hh_far", 1, far)

    E = Batch("hh_end")                                        # x1 end upstairs: a tall window, the hall dead-ends
    E.box((X1 + 0.25, 0, H / 2), (0.5, 2 * W, H), wall)
    E.box((X1, 0, 5.2), (0.3, 2.2, 4.4), frame)
    if nightwin:
        NK.window_card(E, (X1 - 0.17, 0, 5.2), 1.8, 4.0, (-1, 0, 0), seed=7, stars=6)
    else:
        E.box((X1 - 0.05, 0, 5.2), (0.22, 1.8, 4.0), emit_mat("hh_window", "#dcecff", 1.4))
    cutaway(E.build(), (X1, 0, 0), (-1, 0, 0))

    F = Batch("hh_front")                                      # x -48: the front hall's end wall, two storeys
    F.box((X_END - 0.25, 0, ZL + 2.0), (0.5, 2 * W, 4.0), wain)
    F.box((X_END - 0.25, 0, ZL + 4.0 + (H - ZL - 4.0) / 2), (0.5, 2 * W, H - ZL - 4.0), wall)
    F.box((X_END + 0.02, 0, ZL + 3.2), (0.2, 3.4, 6.6), frame)                                # front door
    F.box((X_END + 0.1, 0, ZL + 3.15), (0.12, 2.8, 6.2), door_c)
    if nightwin:
        NK.window_card(F, (X_END + 0.17, 0, ZL + 4.9), 1.6, 1.2, (1, 0, 0), seed=8, moon=False, houses=False,
                       stars=3)
    else:
        F.box((X_END + 0.17, 0, ZL + 4.9), (0.06, 1.6, 1.2), emit_mat("hh_door_glass", "#9db8d9", 0.6))
    F.box((X_END + 0.22, -1.0, ZL + 3.1), (0.16, 0.16, 0.16), knob)
    F.box((X_END + 0.1, 0, ZL + 12.6), (0.2, 3.2, 3.2), frame)                                # round-top window
    if nightwin:
        NK.window_card(F, (X_END + 0.2, 0, ZL + 12.6), 2.7, 2.7, (1, 0, 0), seed=9, houses=False, stars=7)
    else:
        F.box((X_END + 0.16, 0, ZL + 12.6), (0.12, 2.7, 2.7), emit_mat("hh_fan", "#dcecff", 1.2))
    cutaway(F.build(), (X_END, 0, 0), (1, 0, 0))

    S = Batch("hh_stairs")                                     # the flight: solid steps, a runner, newel posts
    for i in range(STEPS):
        top = -0.5 * (i + 1)
        x = X0 - i - 0.5
        S.box((x, 0, (top + ZL) / 2), (1.0, 2 * W - 0.1, top - ZL), riser)
        S.box((x - 0.05, 0, top - 0.05), (1.1, 2 * W - 0.1, 0.1), tread)                      # nosing
        S.box((x, 0, top + 0.02), (1.0, 2.6, 0.04), runner)
    S.box((X0 + 0.1, 0, -0.27), (0.2, 2 * W - 0.1, 0.54), riser)                              # top riser
    S.box((X0 + 0.1, 0, -0.05), (0.3, 2 * W - 0.1, 0.1), tread)                                # landing edge
    for y in (-(W - 0.5), W - 0.5):
        S.box((X0 + 0.3, y, 1.7), (0.5, 0.5, 3.4), baluster)                                  # top newels
        S.box((X0 + 0.3, y, 3.5), (0.62, 0.62, 0.3), rail)
        S.box((X_FOOT - 0.4, y, ZL + 1.7), (0.5, 0.5, 3.4), baluster)                         # bottom newels
        S.box((X_FOOT - 0.4, y, ZL + 3.5), (0.62, 0.62, 0.3), rail)
    S.build()

    B2 = Batch("hh_rug")                                       # runner rug upstairs, a mat by the front door
    B2.box((0, 0, 0.03), (X1 - X0 - 10.0, 2.0, 0.06), runner)
    for x in range(int(X0) + 6, int(X1) - 5, 4):
        B2.box((x, 0, 0.07), (0.3, 1.7, 0.02), mat("hh_rug_stripe", "#e8c77e", 0.7))
    B2.box((X_END + 2.0, 0, ZL + 0.03), (2.0, 3.6, 0.06), mat("hh_doormat", "#7c5a3a", 0.95))
    B2.build()

    K.area_light((-6.0, 0, H - 0.5), (3.0, 3.0), 650.0, "#fff3e0", shadow=True, square=True)
    K.area_light((8.0, 0, H - 0.5), (3.0, 3.0), 650.0, "#fff3e0", shadow=True, square=True)
    K.area_light((-30.0, 0, H - 0.5), (3.0, 3.0), 900.0, "#fff3e0", shadow=True, square=True)   # stairwell
    K.area_light((-41.0, 0, ZL + 8.0), (2.5, 2.5), 500.0, "#fff3e0", shadow=True, square=True)  # front hall
    if nightwin:                                               # moonlight down the hall, the two sconces glowing
        NK.moonlight((X1 - 1.0, 0, 5.2), (1.8, 4.0), 380.0, (0, math.radians(90), 0))
        NK.keep(point((-16.0, -(W - 0.6), 4.4), "#ffcf8a", 60.0, 0.4))
        NK.keep(point((-41.0, W - 0.6, ZL + 5.8), "#ffcf8a", 60.0, 0.4))

    C = Batch("hh_ceiling")
    C.box((0, 0, H + 0.2), (X1 - X_END + 60, 2 * W + 60, 0.4), mat("hh_ceil", "#fbf6ee", 0.8))
    cutaway(C.build(shadows=False), (0, 0, H), (0, 0, -1))
