"""square_nye: the town square at midnight on New Year's Eve (LEAP Year, 2026-12-22), on town_hall_steps.

town_hall_steps.build(..., nye=True): snow on the ground, warm amber hall windows, the meeting sign reads "HAPPY NEW
YEAR!", and the tower's own clock face removed: put the plan prop {"prop": "tower_clock:11:59", "pos": [0, -18.3,
24.7]} there (gold glowing dial, hands_keys; it flashes brighter at 12:00). 15 kitchen chairs facing +y in rows y 4 /
9 / 14 at x -10, -5, 0, 5, 10 (y 14 = nearest the camera); stand people on them with beat "perch": {name: 1.7}. The
"JUMP AT TWELVE!" banner on two posts at y 0.45 (base z 7.4), amber string lights on four poles (x +-23, y -0.5 / 24)
with two diagonals over the chairs, a cocoa table screen-left at (17, 10). Look town_night. Shoot from the plaza
side (+y): cameras behind the actors sit inside the steps.
"""
import importlib.util
import os


def build(rng, lk):
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("setlib_town_hall_steps", os.path.join(here, "town_hall_steps.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build(rng, lk, nye=True)
