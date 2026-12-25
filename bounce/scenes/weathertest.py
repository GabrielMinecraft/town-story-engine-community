"""Weather check (snow / rain, core/fx.py + render/fxlib.py): two people on a set with the effect on.

    FX=snow|rain|none  AMOUNT=light|medium  SET=driveway_snow  CAST=zoe,kai  python bounce/run.py bounce/scenes/weathertest.py --fps 4 --sheet-only

Rendered at 4 fps: 6 camera angles x 2 pictures each, the two 0.25 s apart, so the sheet shows how far things move.
FX=none draws the same pictures without the effect (to compare against and to time the cost).
"""
import os
import sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim, shots as C, fx as FX  # noqa

ANGLES = (("wide", "chest", 0), ("medium", "chest", 30), ("close", "chest", -20),
          ("wide", "high", 60), ("medium", "ground", -40), ("close", "chest", 25))
STEP = 0.5          # seconds per angle (2 pictures at 4 fps)


def build():
    kind = os.environ.get("FX", "snow")
    a, b = (os.environ.get("CAST", "zoe,kai").split(",") + ["kai"])[:2]
    S = anim.Scene("weathertest_" + kind, duration=len(ANGLES) * STEP, set_name=os.environ.get("SET", "driveway_snow"))
    if os.environ.get("LOOK"):
        S.look = os.environ["LOOK"]
    one = S.actor(a, avatar=a, x=-1.6, y=0.0, yaw=12)
    two = S.actor(b + "_2", avatar=b, x=1.9, y=0.4, yaw=-18)
    for i, (size, h, az) in enumerate(ANGLES):
        C.shot(S, i * STEP, [one, two] if size != "close" else (one if i == 2 else two), size=size, height=h, az=az,
               move="hold")
    if kind != "none":
        FX.add(S, {"type": kind, "amount": os.environ.get("AMOUNT", "light")}, abs0=float(os.environ.get("ABS0", "20")))
    else:
        S.fx_heads = True       # same bake as with the effect
    return S
