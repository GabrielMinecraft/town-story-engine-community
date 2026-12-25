"""stranger_den: a dark round room far away, hourglasses on the shelves and photos of the town pinned to the wall."""
import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, _noise_mat

X, Y, H = 13.0, 9.0, 13.0


def build(rng, lk):
    plane("sd_floor", -40, -40, 40, 40, 0.0, _noise_mat("sd_floor", "#2c2740", "#221e33", scale=5, rough=.6, bump=.1, detail=2))
    st, wood = mat("sd_wall", "#2f2a48", .9), mat("sd_wood", "#4a3327", .7)
    white, sand = mat("sd_white", "#efe8d8", .8), emit_mat("sd_sand", "#ffb93c", 2.6)

    def photo(B, x, z, k):
        B.box((x, -Y + .12, z), (2.6, .1, 3.0), white)
        sky = mat("sd_sky%d" % (k % 3), ("#3c5a9c", "#6b4a8c", "#2f7a78")[k % 3], .7)
        B.box((x, -Y + .2, z + .25), (2.2, .1, 2.1), sky)
        if k % 2:                                             # little houses
            for j in range(3):
                B.box((x - .7 + j * .7, -Y + .28, z - .4), (.55, .08, .7 + .3 * (j % 2)), mat("sd_h%d" % j, ("#a8433f", "#c98a4b", "#5e8a5a")[j], .8))
        else:                                                 # the clock tower
            B.box((x, -Y + .28, z), (.6, .08, 1.5), mat("sd_tower", "#a79fc4", .8))
            B.box((x, -Y + .34, z + .5), (.4, .06, .4), emit_mat("sd_dot", "#fff0c0", 1.2))
        B.box((x, -Y + .3, z + 1.4), (.22, .12, .22), mat("sd_pin", "#e0242c", .4))

    B = Batch("sd_back")
    B.box((0, -Y - .3, H / 2), (2 * X, .6, H), st)
    for i, x in enumerate((-9.6, -6.4, -3.2, 0, 3.2, 6.4, 9.6)):
        for j, z in enumerate((5.0, 8.6)):
            photo(B, x + .3 * (j - .5), z + .25 * (i % 2), i + j)
    cutaway(B.build(), (0, -Y, 0), (0, 1, 0))
    for sx in (-1, 1):
        W = Batch("sd_side")
        W.box((sx * (X + .3), 0, H / 2), (.6, 2 * Y, H), st)
        for z in (3.0, 6.4):
            W.box((sx * (X - .8), 0, z), (1.6, 14, .25), wood)
            for y in (-5, -2, 1, 4):
                c = (sx * (X - .8), y)
                W.box((*c, z + .25), (1.1, 1.1, .2), wood)
                W.cone((*c, z + .35), .45, .06, .8, sand, sides=10)
                W.cone((*c, z + 1.15), .06, .45, .8, mat("sd_glass", "#b9c6e6", .1), sides=10)
                W.box((*c, z + 2.05), (1.1, 1.1, .2), wood)
        cutaway(W.build(), (sx * X, 0, 0), (-sx, 0, 0))
    K.area_light((0, 4, H - 1), (6, 6), 1100.0, "#c3b8ff", square=True)
    S.point((-6, 3, 5), "#ffb040", 900.0, .8).data.use_shadow = False
    S.point((7, 0, 7), "#ffb040", 700.0, .8).data.use_shadow = False
