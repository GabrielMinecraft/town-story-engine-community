"""Stuck Like That kit check: python bounce/run.py bounce/scenes/slttest.py --fps 24 --sheet-only -> one still each.

Frames: stone 0.3 (feet and legs), 0.6 (up to the chest), 1.0 (a statue with a stuck "silly" face); the silly face
close; the giant fan (two frames: the blades turn); a gust of wind (streaks + leaves) at two moments; broccoli and the
math worksheet in hand.
"""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, act as A  # noqa
import plan_story as P  # noqa

F = 1 / 24.0


def build():
    S = anim.Scene("slttest", duration=12 * F, set_name=os.environ.get("SET", "park"))
    k = 0
    for i, (lvl, face) in enumerate(((0.3, "yawn"), (0.6, "sneeze"), (1.0, "silly"))):
        a = S.actor("s%d" % i, avatar=("dad", "mom", "red")[i], x=-12.0 + i * 6.0, y=0.0, yaw=0)
        P.stone_to(a, 0.0, lvl, 0.0)
        a.face(0.0, face)
        C.shot(S, k * F, a, size="medium", height="chest", az=15, move="hold")
        k += 1
    leo = S.actor("leo", avatar="red", x=8.0, y=0.0, yaw=0)
    leo.face(0.0, "silly")
    C.shot(S, k * F, leo, size="close", height="chest", az=0, move="hold")
    k += 1
    S.props.append(dict(kind="lib", prop="giant_fan", name="fan", pos=(20.0, -6.0, 0.0), yaw=0, size=(8.9, 4.0, 10.6),
                        spin=[[0.0, 2.3]]))
    fan = dict(pos=(20.0, -6.0, 0.0), size=(9.0, 4.0, 10.6))
    for _ in range(2):
        C.shot(S, k * F, fan, size="medium", height="chest", az=20, move="hold")
        k += 1
    g = S.actor("gusty", avatar="mia", x=36.0, y=0.0, yaw=0)
    g.face(0.0, "shock")
    S.effect(k * F - 0.3, "gust", pos=(36.0, 0.0, 3.0), dir=(-1.0, 0.2), dur=0.9, width=10.0, length=22.0, n=26,
             leaves=14, height=6.0)
    for _ in range(2):
        C.shot(S, k * F, g, size="wide", height="chest", az=0, move="hold")
        k += 1
    h1 = S.actor("h1", avatar="nora", x=50.0, y=0.0, yaw=0)
    A.pose(h1, 0.0, {"rarm.swing": 70})
    S.props.append(dict(kind="lib", prop="broccoli", name="broccoli", pos=(48.6, 1.2, 2.6), yaw=0, size=(0.9, 0.9, 1.3)))
    S.props.append(dict(kind="lib", prop="worksheet", name="worksheet", pos=(51.6, 1.2, 2.2), yaw=0,
                        size=(1.5, 0.12, 1.9)))
    C.shot(S, k * F, h1, size="medium", height="chest", az=0, move="hold")
    k += 1
    S.duration = k * F
    return S
