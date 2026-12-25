"""driveway_snow: the `driveway` house (brick garage gable + wing) in snow at dawn (Over the Moon, 2026-12-15).

Same layout as `driveway` (actors on the driveway around the origin, garage behind at y -26, street in front), with
a snow lawn, a shovelled pale driveway with snow ridges, snow caps on both roofs, plough berms at the kerbs, snowy
pines and procedural snowy houses round about. A different house from Leo's (yards_snow).
"""
import sets as S


def build(rng, lk):
    S._driveway_set(rng, season="snow")
