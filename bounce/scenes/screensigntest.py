"""Screen sign check: python bounce/run.py bounce/scenes/screensigntest.py --fps 24 --sheet-only

Screen signs (plan "signs" with "screen", drawn by tools/post.py on the finished frames) next to a normal 3D sign:
  0.0-1.4 s  wide, orbiting: the 3D sign "3D SIGN" over Nora; screen "1/3" riding over Leo's head (it follows him
             on screen as the camera orbits), "TOP SIGN" at the top
  1.4-3.0 s  a close push on Leo: his head sign stays above him and inside the frame; the long "bottom" sign shrinks
             to fit the frame width; "TOP SIGN" stays clear of the title caption
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera"), os.path.join(B, "tools")]
import anim, shots as C  # noqa


def build():
    S = anim.Scene("screensigntest", duration=3.0, set_name=os.environ.get("SET", "park"))
    leo = S.actor("leo", avatar="red", x=-1.6, y=0.0, yaw=0)
    S.actor("nora", avatar="nora", x=1.8, y=0.5, yaw=-15)
    S.props.append(dict(kind="sign", text="3D SIGN", pos=(1.8, 0.5, 6.4), vis=[[0.0, True]], show=0.0,
                        color="#22c55e", size=0.7, name="sign", yaw=0.0, ride=None))
    S.screen_signs.append(dict(text="1/3", show=0.3, vis=[[0.0, False], [0.3, True]], color="#facc15", size=1.0,
                               at=True, over="leo"))
    S.screen_signs.append(dict(text="TOP SIGN", show=0.6, vis=[[0.0, False], [0.6, True]], color="#ef4444",
                               size=0.8, at="top"))
    S.screen_signs.append(dict(text="A VERY LONG SIGN THAT CANNOT FIT", show=1.6, vis=[[0.0, False], [1.6, True]],
                               color="#3b82f6", size=1.0, at="bottom"))
    S.caption(0.0, 3.0, "Screen signs never get blocked", "title")
    C.shot(S, 0.0, dict(pos=(0.0, 0.25, 0.0), size=(6.0, 2.5, 5.0)), size="wide", height="chest", az=0,
           move="orbit", amount=0.6)
    C.shot(S, 1.4, leo, size="medium", height="chest", az=-20, move="push", amount=0.4)
    return S
