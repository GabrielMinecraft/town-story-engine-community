"""Beat effects check (plan "fx", core/fx.py): python bounce/run.py bounce/scenes/beatfxtest.py --fps 24 --sheet-only

  0.6 s  toy-block debris bursts beside Leo, with a medium shake and a flash: pieces arc out, tumble, bounce, slide
         and settle flat on the floor (no corners in the air), and stay
  1.5 s  wood debris on the other side, "stay": 1.2 -> shrinks away at 2.7 s
  1.8 s  a red tint fades in (light), out at 3.0 s
  2.2 s  a vignette fades in and holds to the end (no "until": no fade out at the cut)
Also prints the problems a wrong entry gives (what make_video check would list).
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, fx as FX  # noqa

FX_SPEC = [
    {"type": "debris", "at": 0.6, "pos": [2.2, 0.5, 1.5], "kind": "blocks", "n": 16},
    {"type": "shake", "at": 0.6, "amount": "medium"},
    {"type": "flash", "at": 0.6, "amount": "light"},
    {"type": "debris", "at": 1.5, "pos": [-2.6, 0.0, 2.0], "kind": "wood", "n": 10, "stay": 1.2, "up": 0.7},
    {"type": "tint", "at": 1.8, "until": 3.0, "color": "#ff3b30", "amount": "light"},
    {"type": "vignette", "at": 2.2, "amount": "big"},
]


def build():
    S = anim.Scene("beatfxtest", duration=3.4, set_name=os.environ.get("SET", "park"))
    S.actor("leo", avatar="red", x=0.0, y=0.0, yaw=0)
    FX.from_plan(S, FX_SPEC, lambda w: float(w), 0.0)
    C.shot(S, 0.0, dict(pos=(0.0, 0.0, 0.0), size=(9.0, 4.0, 5.0)), size="wide", height="chest", az=15, move="hold")
    FX.apply_shakes(S, C)
    print("fx problems:", S.fx_problems)
    print("a wrong entry:", FX.problems([{"type": "debris", "kind": "jelly", "n": 99}, {"type": "shake",
                                         "amount": 2}, {"type": "tint", "color": "red"}]))
    print("plan-level shake:", FX.problems([{"type": "shake"}], plan_level=True))
    return S
