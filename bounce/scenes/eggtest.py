"""Egg check: python bounce/run.py bounce/scenes/eggtest.py --fps 24 --sheet-only -> one still per check.

Frames: each egg style up close (plain, a kid's hair, the Mayor's hat, Grandma), then Grandma and Dex standing next
to their eggs for scale, then the eggs from behind.
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C  # noqa

STYLES = [("egg", 20.0), ("egg:#38bdf8", 20.0), ("egg:hat", 20.0), ("egg:grandma", 20.0), ("egg:grandma", 70.0)]


def _egg(S, style, x, y, sc, yaw=20.0):
    keys = [(t / 12.0, x, y, yaw, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]
    S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=sc, path=keys, style=style))


def build():
    n = len(STYLES) + 2
    S = anim.Scene("eggtest", duration=n / 24, set_name=os.environ.get("SET", "school_front"))
    k = 0
    for j, (style, yaw) in enumerate(STYLES):
        x, y = -40.0 + j * 10.0, 1.0
        _egg(S, style, x, y, 1.0, yaw)
        C.shot(S, k / 24, dict(pos=(x, y, 0.0), size=(3.0, 3.0, 4.5)), size="medium", height="chest", az=20,
               move="hold")
        k += 1
    S.actor("grandma", avatar="grandma", x=6.0, y=1.0, yaw=0)
    _egg(S, "egg:grandma", 9.5, 1.0, 1.0, 0.0)
    S.actor("dex", avatar="dex", x=14.0, y=1.0, yaw=0)
    _egg(S, "egg:#38bdf8", 17.5, 1.0, 1.0, 0.0)
    C.shot(S, k / 24, dict(pos=(11.75, 1.0, 0.0), size=(14.0, 2.5, 5.0)), size="wide", height="chest", az=0,
           move="hold")
    k += 1
    C.shot(S, k / 24, dict(pos=(11.75, 1.0, 0.0), size=(14.0, 2.5, 5.0)), size="wide", height="chest", az=180,
           move="hold")
    return S
