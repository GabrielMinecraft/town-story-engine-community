"""Rotten Egg kit check: python bounce/run.py bounce/scenes/eggkit.py --fps 24 --sheet-only -> one still per check.

Frames: the Mayor bent over tying his shoe (pose "tie_shoe"), the Mayor's egg (teal hat band), the parked bus with its
door open and Dex on the top step (sets_school.BUS_STEP), the same from the side, houseflies buzzing round an egg.
"""
import math, os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools"),
                os.path.join(B, "render")]
import anim, shots as C, act as A  # noqa

BUS = (-14.0, -9.5)                       # bus root (front toward +x); its door step is at BUS + BUS_STEP
STEP = (12.0, 4.75, 1.6)                  # = sets_school.BUS_STEP (no bpy import here)


def _creature(S, style, x, y, sc, yaw=0.0, z=0.0, hover=0.0):
    keys = [(t / 12.0, x + (0.6 * math.sin(t * 1.3) if hover else 0.0), y + (0.5 * math.cos(t * 1.7) if hover else 0.0),
             yaw + (t * 25.0 if hover else 0.0), z + hover * math.sin(t * 2.1), 0.0)
            for t in range(int(S.duration * 12) + 2)]
    S.props.append(dict(kind="turkey", pos=(x, y, z), yaw=yaw, scale=sc, path=keys, style=style))


def build():
    n = 5
    S = anim.Scene("eggkit", duration=0.5 + n / 24, set_name="school_front")
    k = 0
    mayor = S.actor("mayor", avatar="mayor", x=-40.0, y=1.0, yaw=60)
    A.pose(mayor, 0.0, "tie_shoe", dur=0.01)
    C.shot(S, 0.5 + k / 24, mayor, size="medium", height="chest", az=40, move="hold"); k += 1
    _creature(S, "egg:hat", -30.0, 1.0, 1.0, 20.0)
    C.shot(S, 0.5 + k / 24, dict(pos=(-30.0, 1.0, 0.0), size=(3.0, 3.0, 4.5)), size="medium", height="chest", az=20,
           move="hold"); k += 1
    S.props.append(dict(kind="bus", pos=(BUS[0], BUS[1], 0.06), yaw=0.0, door=True))
    dex = S.actor("dex", avatar="dex", x=BUS[0] + STEP[0], y=BUS[1] + STEP[1], yaw=0)
    dex.layer(lambda actor, t: {"root.z": STEP[2]})
    A.pose(dex, 0.0, "both_arms_up", dur=0.01, face="smug")
    C.shot(S, 0.5 + k / 24, dex, size="wide", height="chest", az=0, move="hold"); k += 1
    C.shot(S, 0.5 + k / 24, dex, size="medium", height="chest", az=-55, move="hold"); k += 1
    _creature(S, "egg:grandma", 20.0, 1.0, 1.0, 10.0)
    for i in range(4):
        _creature(S, "housefly", 20.0 + 1.6 * math.cos(i * 1.6), 1.0 + 1.6 * math.sin(i * 1.6), 0.2, i * 80.0,
                  z=3.3 + 0.5 * i, hover=0.3)
    C.shot(S, 0.5 + k / 24, dict(pos=(20.0, 1.0, 0.0), size=(3.5, 3.5, 5.5)), size="medium", height="chest", az=15,
           move="hold")
    return S
