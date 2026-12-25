"""apartment_hall: a long apartment corridor at night, red walls, dim ceiling lights (saved set; metadata in apartment_hall.json).

The corridor runs along x (-44..44), 12 wide (y -6..6). Doors are on the back wall (y = -6): flat doors with
number plates (901, 903, 905...) every 12 studs, and an EMPTY doorway at x 0 (room 902) with a warm
lit room behind it: put a "door_leaf" prop in it (pos [-1.8, -5.9, 0], hinged at its x 0 edge; swing it open with a
path yaw of -100). Ceiling panels glow every 8 studs; a green EXIT sign at the far end (-x).
The front wall (y = +6) is cut away when the camera is behind it. From kietsmall161203-arch's fork (2026-12-25).
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane

L, Y, H = 44.0, 6.0, 9.0
DOOR_X = 0.0


def build(rng, lk):
    carpet = S._noise_mat("hl_carpet", "#5a1620", "#4a111a", scale=5.0, rough=0.95, bump=0.05, detail=2) \
        if hasattr(S, "_noise_mat") else mat("hl_carpet", "#561620", 0.95)
    plane("hl_floor", -L - 10, -Y - 10, L + 10, Y + 10, 0.0, carpet)
    red, dark = mat("hl_wall", "#a3222a", 0.8), mat("hl_wain", "#3a0d12", 0.7)
    trim = mat("hl_trim", "#e8dccb", 0.5)

    # back wall with an opening at DOOR_X (x -1.9..1.9, z 0..5.8)
    B = Batch("hl_back")
    yb = -Y - 0.25
    d0, d1, dh = DOOR_X - 1.9, DOOR_X + 1.9, 5.8
    B.box(((-L + d0) / 2, yb, H / 2), (d0 + L, 0.5, H), red)
    B.box(((d1 + L) / 2, yb, H / 2), (L - d1, 0.5, H), red)
    B.box((DOOR_X, yb, (dh + H) / 2), (d1 - d0, 0.5, H - dh), red)
    for (a, b) in ((-L, d0), (d1, L)):                                   # dark wainscot + chair rail
        B.box(((a + b) / 2, -Y + 0.02, 1.5), (b - a, 0.06, 3.0), dark)
        B.box(((a + b) / 2, -Y + 0.06, 3.05), (b - a, 0.12, 0.2), trim)
    door = mat("hl_door", "#5b3a24", 0.6)
    frame = mat("hl_frame", "#2b1a10", 0.6)
    knob = mat("hl_knob", "#d4a017", 0.3)
    plate = mat("hl_plate", "#c9a227", 0.35)
    nums = []
    for k, x in enumerate((-36, -24, -12, 12, 24, 36)):
        B.box((x, -Y + 0.1, 2.9), (4.2, 0.12, 6.1), frame)
        B.box((x, -Y + 0.18, 2.85), (3.6, 0.12, 5.7), door)
        B.box((x + 1.3, -Y + 0.32, 2.7), (0.3, 0.2, 0.3), knob)
        B.box((x, -Y + 0.26, 4.9), (1.3, 0.05, 0.55), plate)
        nums.append((x, "%d" % (901 + 2 * k if x < 0 else 904 + 2 * (k - 3))))
    # frame around the open doorway + the lit room behind it
    B.box((d0 - 0.15, -Y + 0.1, dh / 2), (0.3, 0.3, dh + 0.3), frame)
    B.box((d1 + 0.15, -Y + 0.1, dh / 2), (0.3, 0.3, dh + 0.3), frame)
    B.box((DOOR_X, -Y + 0.1, dh + 0.15), (d1 - d0 + 0.6, 0.3, 0.3), frame)
    B.box((DOOR_X + 2.6, -Y + 0.26, 4.9), (1.3, 0.05, 0.55), plate)
    nums.append((DOOR_X + 2.6, "902"))
    room = mat("hl_room", "#e9c89a", 0.8)
    B.box((DOOR_X, -Y - 7.0, H / 2), (12.0, 0.4, H), room)                # the room inside 902
    B.box((DOOR_X - 6.0, -Y - 3.5, H / 2), (0.4, 7.0, H), room)
    B.box((DOOR_X + 6.0, -Y - 3.5, H / 2), (0.4, 7.0, H), room)
    B.box((DOOR_X, -Y - 3.5, -0.02), (12.0, 7.0, 0.1), mat("hl_room_floor", "#9c6b43", 0.7))
    B.box((DOOR_X + 2.5, -Y - 6.6, 3.5), (3.0, 0.2, 2.2), mat("hl_room_art", "#4f86c6", 0.6))
    B.build()
    for (x, n) in nums:
        K.text(n, (x, -Y + 0.31, 4.9), 0.42, "#2b1a10", rot=(math.radians(90), 0, 0))
    S.point((DOOR_X, -Y - 3.5, 6.5), "#ffcc88", 260.0, 1.5)

    # end walls, EXIT sign, ceiling with light panels
    E = Batch("hl_ends")
    E.box((-L - 0.25, 0, H / 2), (0.5, 2 * Y, H), red)
    E.box((L + 0.25, 0, H / 2), (0.5, 2 * Y, H), red)
    E.box((-L + 0.1, 0, 7.2), (0.1, 3.0, 1.0), emit_mat("hl_exit", "#23d160", 3.0))
    E.build()
    C = Batch("hl_ceiling")
    C.box((0, 0, H + 0.2), (2 * L + 20, 2 * Y + 20, 0.4), mat("hl_ceil", "#2a2226", 0.9))
    panel = emit_mat("hl_panel", "#ffd9c4", 2.4)
    for x in range(-40, 41, 8):
        C.box((x, 0, H - 0.05), (3.6, 1.2, 0.1), panel)
    C.build(shadows=False)
    for x in range(-40, 41, 16):
        o = S.point((x, 0.0, H - 0.8), "#ff9a8a", 160.0, 1.2)
        o.data.use_shadow = False
    S.point((0.0, 5.0, 6.0), "#7f8cff", 90.0, 3.0).data.use_shadow = False     # cool fill so faces read

    # front wall (camera side), cut away when the camera is behind it
    F = Batch("hl_front")
    F.box((0, Y + 0.25, H / 2), (2 * L, 0.5, H), red)
    F.box((0, Y - 0.02, 1.5), (2 * L, 0.06, 3.0), dark)
    S.cutaway(F.build(), (0, Y, 0), (0, -1, 0))
