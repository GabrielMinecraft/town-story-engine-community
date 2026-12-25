"""Cat + bald check: python bounce/run.py bounce/scenes/cattest.py --fps 24 --sheet-only -> one still per check.

Frames 1-9: each cat style up close (all fours from the side and the front, sit, stand, every coat, a #hex coat).
Frames 10-17: a cat trotting past (the legs should swing in diagonal pairs, then settle when it stops).
Frames 18-19: a kid with hair holding clippers, then the same kid bald (verb "bald": hair / hats hidden, face kept).
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C  # noqa

STYLES = [("cat", 90.0), ("cat", 20.0), ("cat:grey:sit", 20.0), ("cat:black", 50.0), ("cat:white:angry", 25.0),
          ("cat:tabby", 70.0), ("cat:#94745e:sit", 25.0), ("cat:tabby:stand", 20.0), ("cat:grey:stand:angry", 20.0)]
TROT = 8                                                   # frames of the trot
FPS = 24


def _creature(S, style, x, y, sc, yaw=20.0, path=None):
    keys = path or [(t / 12.0, x, y, yaw, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]
    S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=sc, path=keys, style=style))


def build():
    n = len(STYLES) + TROT + 2
    S = anim.Scene("cattest", duration=n / FPS, set_name=os.environ.get("SET", "park"))
    k = 0
    for j, (style, yaw) in enumerate(STYLES):
        x, y = -40.0 + j * 10.0, -14.0
        _creature(S, style, x, y, 1.0, yaw)
        C.shot(S, k / FPS, dict(pos=(x, y, 0.0), size=(3.2, 3.2, 4.0)), size="medium", height="chest", az=30,
               move="hold")
        k += 1
    # the trot: across the frame for 6 frames, then standing for 2
    t0 = k / FPS                                           # facing +y (yaw 0) and running along +y
    path = [(0.0, 0.0, 18.0, 0.0, 0.0, 0.0), (t0, 0.0, 18.0, 0.0, 0.0, 0.0)]
    for i in range(1, TROT + 1):
        y = 18.0 + 0.3 * min(i, TROT - 2)                  # 7 studs/s, then it stops for the last 2 frames
        path.append((t0 + i / FPS, 0.0, y, 0.0, 0.0, 0.0))
    path.append((S.duration + 1.0, 0.0, path[-1][2], 0.0, 0.0, 0.0))
    _creature(S, "cat:tabby", 0.0, 18.0, 1.0, 0.0, path=path)
    S.cut(t0, tx=0.0, ty=19.0, tz=1.4, dist=12.0, az=90.0, el=4.0, fov=40.0)         # side-on
    k += TROT
    # bald: a kid with hair holds the clippers, then the hair is gone
    S.actor("kid", avatar="red", x=30.0, y=0.0, yaw=0)
    a = S.actors[-1]
    a.held = [["clippers", 0.0, S.duration]]
    a.bare_head = [[(k + 1) / FPS, S.duration]]
    C.shot(S, k / FPS, a, size="medium", height="chest", az=15, move="hold")
    return S
