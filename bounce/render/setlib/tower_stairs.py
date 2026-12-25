"""tower_stairs: the endless stone staircase inside the clock tower (saved set). Steps climb along +x at 0.5 stud per
stud from x = -14: height(x) = (x + 14) / 2. Use the plan verb "climb". Back wall at y = -4 with windows and lanterns."""
import sets as S
from sets import Batch, mat, emit_mat, cutaway


def build(rng, lk):
    st, st2, step = mat("ts_wall", "#5b5184", 0.9), mat("ts_wall2", "#4a4170", 0.9), mat("ts_step", "#a79fc4", 0.85)
    edge = mat("ts_edge", "#c8c1de", 0.8)
    B = Batch("ts_steps")
    for k in range(-20, 80):
        x, z = -14 + k, (k + 1) * .5
        B.box((x + .5, 0, z - 20), (1.0, 7.4, 40), step)
        B.box((x + .08, 0, z - .06), (.18, 7.5, .14), edge)
    face = mat("ts_face", "#7d73a3", 0.9)
    for k in range(-10, 44):                                     # stone blocks + a brass handrail on the open side
        for j in range(1, 9):
            B.box((-13 + k * 1.9 + (j % 2) * .95, 3.72, k * .95 - j * 1.15 + .2), (1.75, .12, 1.0), face)
    B.build()
    W = Batch("ts_back")
    W.box((20, -4.2, 20), (140, .8, 90), st)
    for k in range(-8, 28):
        for j in range(12):
            if (k * 7 + j * 3) % 4 == 0:
                W.box((-14 + k * 3.4 + (j % 2) * 1.7, -3.78, k * 1.7 - 6 + j * 1.7), (3.0, .12, 1.4), st2)
    for k in range(-1, 9):
        x = -10 + k * 8
        z = (x + 14) / 2
        W.box((x, -3.6, z + 7.4), (.5, .7, 1.0), emit_mat("ts_lantern", "#ffc35a", 4.0))
        W.box((x, -3.6, z + 8.05), (.8, .9, .25), mat("ts_iron", "#1e1b2e", .4))
        W.box((x + 4, -3.7, z + 9), (2.4, .2, 4.4), emit_mat("ts_night", "#2a4a92", 1.0))
        W.box((x + 4, -3.6, z + 9), (.2, .3, 4.4), st2)
        if -3 < x < 34:
            S.point((x, -2, z + 6.6), "#ffb95a", 520.0, .5).data.use_shadow = False
    cutaway(W.build(), (0, -4, 0), (0, 1, 0))
