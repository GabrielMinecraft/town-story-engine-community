"""Mouse check: python bounce/run.py bounce/scenes/mousetest.py --fps 24 --sheet-only -> one still per check.

Frames: each mouse style up close, then a kid-sized standing mouse next to a kid for scale, then real-size mice by a
grown-up's feet.
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C  # noqa

STYLES = [("mouse", 25.0), ("mouse", 120.0), ("mouse:brown", 25.0), ("mouse:white:angry", 25.0),
          ("mouse:stand", 25.0), ("mouse:brown:stand:angry", 25.0)]


def _mouse(S, style, x, y, sc, yaw=20.0):
    keys = [(t / 12.0, x, y, yaw, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]
    S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=sc, path=keys, style=style))


def build():
    n = len(STYLES) + 2
    S = anim.Scene("mousetest", duration=n / 24, set_name=os.environ.get("SET", "park"))
    k = 0
    for j, (style, yaw) in enumerate(STYLES):
        x, y = -30.0 + j * 12.0, -14.0
        _mouse(S, style, x, y, 1.0, yaw)
        C.shot(S, k / 24, dict(pos=(x, y, 0.0), size=(3.0, 3.0, 4.2)), size="medium", height="chest", az=30,
               move="hold")
        k += 1
    S.actor("kid", avatar="red", x=-2.0, y=10.0, yaw=0)
    _mouse(S, "mouse:stand", 2.0, 10.0, 1.0, 0.0)
    C.shot(S, k / 24, dict(pos=(0.0, 10.0, 0.0), size=(6.0, 2.5, 5.0)), size="wide", height="chest", az=0,
           move="hold")
    k += 1
    S.actor("grownup", avatar="dad", x=5.0, y=0.0, yaw=90)
    for i, (dx, dy, st) in enumerate(((1.5, 0.3, "mouse"), (2.2, -0.6, "mouse:brown"), (2.6, 0.7, "mouse:white"))):
        _mouse(S, st, 5.0 + dx, 0.0 + dy, 0.2, 90.0 + i * 60.0)
    C.shot(S, k / 24, dict(pos=(6.5, 0.0, 0.0), size=(4.0, 3.0, 5.0)), size="wide", height="chest", az=0,
           move="hold")
    return S
