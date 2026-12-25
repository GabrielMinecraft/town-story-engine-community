"""Chicken check: python bounce/run.py bounce/scenes/chickentest.py --fps 24 --sheet-only -> one still per check.

Frames: each chicken style up close, then a kid-sized chicken next to a kid for scale, then a small farm-size flock.
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C  # noqa

STYLES = [("chicken", 20.0), ("chicken", 160.0), ("chicken:brown", 20.0), ("chicken:black:angry", 20.0),
          ("chicken:rooster", 70.0), ("chicken:brown:rooster:angry", 20.0)]


def _chicken(S, style, x, y, sc, yaw=20.0):
    keys = [(t / 12.0, x, y, yaw, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]
    S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=sc, path=keys, style=style))


def build():
    n = len(STYLES) + 2
    S = anim.Scene("chickentest", duration=n / 24, set_name=os.environ.get("SET", "park"))
    k = 0
    for j, (style, yaw) in enumerate(STYLES):
        x, y = -30.0 + j * 12.0, -14.0
        _chicken(S, style, x, y, 1.0, yaw)
        C.shot(S, k / 24, dict(pos=(x, y, 0.0), size=(2.5, 2.5, 4.1)), size="medium", height="chest", az=30,
               move="hold")
        k += 1
    kid = S.actor("kid", avatar="red", x=-2.0, y=10.0, yaw=0)
    _chicken(S, "chicken", 2.0, 10.0, 1.0, 0.0)
    C.shot(S, k / 24, dict(pos=(0.0, 10.0, 0.0), size=(6.0, 2.5, 5.0)), size="wide", height="chest", az=0,
           move="hold")
    k += 1
    for i, (dx, dy, st) in enumerate(((0, 0, "chicken"), (1.6, 0.8, "chicken:brown"), (-1.5, 1.0, "chicken:black"),
                                      (0.6, -1.4, "chicken:rooster"))):
        _chicken(S, st, 8.0 + dx, 0.0 + dy, 0.45, i * 70.0)
    S.actor("farmer", avatar="dad", x=5.0, y=0.0, yaw=90)
    C.shot(S, k / 24, dict(pos=(7.0, 0.0, 0.0), size=(6.0, 4.0, 5.0)), size="wide", height="chest", az=0,
           move="hold")
    return S
