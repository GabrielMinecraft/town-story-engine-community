"""Grow / deflate check (Clean Your Plate kit): python bounce/run.py bounce/scenes/growtest.py --fps 24 --sheet-only

Three people on the baseplate at fixed belly sizes (0.6, 1.2, 1.6), then one who swells from 0 to 2.0 and back.
Look for: the belly reads as round (not a wide box) past ~1.0, the shirt texture isn't smeared, arms and head stay
attached, and the widest one still has a readable face.
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C, use as U  # noqa


def keys(a, ks):
    a.girth_keys = [(0.0, ks[0][1], 0.0)] + [(t, g, d) for (t, g, d) in ks[1:]]


def build():
    S = anim.Scene("growtest", duration=4.0, set_name=os.environ.get("SET", "baseplate"))
    dad = S.actor("dad", avatar="dad", x=5.0, y=0.0, yaw=0)
    mom = S.actor("mom", avatar="mom", x=0.0, y=0.0, yaw=0)
    lad = S.actor("ladle", avatar="lunchlady", x=-5.5, y=0.0, yaw=0)
    kid = S.actor("champ", avatar="kai", x=12.0, y=0.0, yaw=0)
    keys(dad, [(0.0, 0.6, 0.0), (1.0, 1.2, 0.6)])
    keys(mom, [(0.0, 0.0, 0.0)])
    keys(lad, [(0.0, 1.6, 0.0), (3.0, 1.9, 0.4)])
    keys(kid, [(0.0, 0.0, 0.0), (2.0, 2.0, 0.8), (3.2, 0.0, 0.5)])
    for a in S.actors:
        U.alive_layer(a, 0, 4)
    C.shot(S, 0.0, [dad, mom, lad], size="wide", height="chest", az=0, world_az=True, move="hold")
    C.shot(S, 1.0, dad, size="medium", height="chest", az=25, move="hold", pose_t=1.8)
    C.shot(S, 1.7, lad, size="medium", height="chest", az=-30, move="hold")
    C.shot(S, 2.2, kid, size="medium", height="chest", az=0, move="hold", pose_t=2.9)
    C.shot(S, 3.0, [dad, lad], size="wide", height="chest", az=0, world_az=True, move="hold", pose_t=3.6)
    C.shot(S, 3.5, lad, size="medium", height="chest", az=80, move="hold", pose_t=3.8)
    return S
