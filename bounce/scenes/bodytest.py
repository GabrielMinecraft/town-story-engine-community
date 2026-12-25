"""Body kit check: python bounce/run.py bounce/scenes/bodytest.py --fps 24 --sheet-only -> one still per check.

Frames: buff 1 (a muscly giant), thin -1 (skinny as a stick), pants down (boxers on show), abs on a half-buff body,
6 balloons under the shirt, buff 1 on someone drawn at plan "scales" 0.8 (stays smaller than the first one), a
float_away mid-air, then the dog poses lie / buff / plank. Look for: arms and legs stay attached, the shirt texture
isn't smeared, the face stays readable, the boxers sit at the hips and the denim piles at the ankles.
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, use as U, plan_story as P  # noqa

PEOPLE = [("red", {"buff": 1.0}), ("mia", {"buff": -1.0}), ("ben", {"pants": 1.0}),
          ("kai", {"buff": 0.6, "abs": 1.0}), ("theo", {"balloons": 6.0}), ("jax", {"buff": 1.0})]
DOGS = ["dog:lie", "dog:buff", "dog:plank"]


def build():
    n = len(PEOPLE) + 1 + len(DOGS)
    S = anim.Scene("bodytest", duration=n / 24, set_name=os.environ.get("SET", "baseplate"))
    k = 0
    for j, (av, st) in enumerate(PEOPLE):
        a = S.actor(av, avatar=av, x=-14.0 + j * 5.6, y=0.0, yaw=0)        # the clear middle of the baseplate
        if os.environ.get("BACK") == av:            # BACK=kai: that one from behind (where the six-pack must NOT be)
            C.shot(S, k / 24, a, size="medium", height="chest", az=200, move="hold")
            k += 1
            n += 1
            S.duration = n / 24
        if av == "jax":
            a.scale = 0.8
        for key, val in st.items():
            P.body_to(a, 0.0, key, val, 0.0)
        U.alive_layer(a, 0, S.duration)
        C.shot(S, k / 24, a, size="medium", height="chest", az=20, move="hold")
        k += 1
    f = S.actor("floater", avatar="lily", x=0.0, y=-12.0, yaw=0)
    P.body_to(f, 0.0, "buff", -1.0, 0.0)
    P.float_away(f, -1.0, 2.2, 6.0, 0.0, 0.0)                  # already 1 s into the drift on frame 1
    C.shot(S, k / 24, dict(pos=(0.0, -12.0, 5.0), size=(4.0, 4.0, 6.0)), size="wide", height="chest", az=0,
           move="hold")
    k += 1
    for j, style in enumerate(DOGS):
        x = -8.0 + j * 8.0
        S.props.append(dict(kind="turkey", pos=(x, -22.0, 0.0), yaw=30.0, scale=1.0, style=style,
                            path=[(t / 12.0, x, -22.0, 30.0, 0.0, 0.0) for t in range(int(S.duration * 12) + 2)]))
        C.shot(S, k / 24, dict(pos=(x, -22.0, 0.0), size=(3.0, 4.0, 3.5)), size="medium", height="chest", az=30,
               move="hold")
        k += 1
    return S
