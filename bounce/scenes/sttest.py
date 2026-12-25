"""Sleep Tight kit check: python bounce/run.py bounce/scenes/sttest.py --fps 24 --sheet-only -> one still per check.

Frames (each thing is only visible on its own frame, all near the middle of the set): the Bedbug Queen at scale 2
(angry, open mouth, asleep, asleep under the quilt), bed_bare with the quilt on it and a kid asleep under it, the same
kid mid big-kick (quilt in the air), a kid holding the pillow, Dad with the storybook, a throw at the release.
Default SET=bedroom, LOOK=night.
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, act as A, propinfo  # noqa
import use as U  # noqa
import plan_story as P  # noqa

QUEENS = ["queen", "queen:open", "queen:sleep", "queen:blanket:sleep"]
FR = 1 / 24


def only(k):
    """vis list: shown on frame k only."""
    return [[0.0, k == 0]] + ([[k * FR - 0.005, True]] if k else []) + [[(k + 1) * FR - 0.005, False]]


def build():
    n = len(QUEENS) + 5
    S = anim.Scene("sttest", duration=n / 24, set_name=os.environ.get("SET", "bedroom"))
    S.look = os.environ.get("LOOK", "night")
    k = 0
    for style in QUEENS:
        x, y, sc = 0.0, -4.0, 2.0
        keys = [(t / 12.0, x, y, 20.0, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]
        S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=20.0, scale=sc, path=keys, style=style, vis=only(k)))
        C.shot(S, k * FR, dict(pos=(x, y, 0.0), size=(6.0, 8.0, 9.0)), size="medium", height="chest", az=25,
               move="hold")
        k += 1
    bx, by = 0.0, -3.0                                   # bed + quilt + a kid asleep under it (head toward -x)
    vis2 = [[0.0, False], [k * FR - 0.005, True], [(k + 2) * FR - 0.005, False]]
    S.props.append(dict(kind="lib", prop="bed_bare", name="bed", pos=(bx, by, 0.0), yaw=0,
                        size=propinfo.size("bed_bare"), vis=vis2))
    S.props.append(dict(kind="lib", prop="blanket", name="blanket", pos=(bx + 0.9, by, 2.0), yaw=0,
                        size=propinfo.size("blanket"), vis=vis2,
                        path=[(0.0, bx + 0.9, by, 0.0, 2.0, 0.0), ((k + 1) * FR - 0.01, bx + 0.9, by, 0.0, 2.0, 0.0),
                              ((k + 1) * FR, bx + 3.0, by + 1.0, 20.0, 6.5, 35.0)]))
    kid = S.actor("kid", avatar="red", x=bx, y=by, yaw=0)
    kid.visible = [(0.0, False), (k * FR - 0.005, True), ((k + 2) * FR - 0.005, False)]
    U.lie(kid, 0.0, bx + 0.6, by, 2.1, -90.0, dur=0.01, face="sleep")
    C.shot(S, k * FR, dict(pos=(bx, by, 0.0), size=(7.0, 4.0, 3.5)), size="medium", height="high", az=20, move="hold")
    k += 1
    P.kick(S, kid, k * FR - 0.3, k * FR - 0.2, big=k * FR + 0.02)
    C.shot(S, k * FR, dict(pos=(bx, by, 0.0), size=(7.0, 4.0, 6.0)), size="medium", height="chest", az=20,
           move="hold")
    k += 1
    for item, av in (("pillow", "red"), ("storybook", "dad")):
        a = S.actor("h_" + item, avatar=av, x=0.0, y=0.0, yaw=0)
        a.visible = [(0.0, False), (k * FR - 0.005, True), ((k + 1) * FR - 0.005, False)]
        A.pose(a, 0.0, {"rarm.swing": 80, "rarm.raise": -6})
        a.held = [[item, 0.0, S.duration]]
        C.shot(S, k * FR, a, size="medium", height="chest", az=-25, move="hold", pose_t=S.duration)
        k += 1
    th = S.actor("thrower", avatar="red", x=0.0, y=0.0, yaw=0)
    th.visible = [(0.0, False), (k * FR - 0.005, True)]
    P.throw(S, th, k * FR + 0.02, {"item": "pillow"})
    C.shot(S, k * FR, th, size="medium", height="chest", az=-30, move="hold")
    k += 1
    return S
