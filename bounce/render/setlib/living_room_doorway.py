"""living_room_doorway: the `living_room` with a kitchen doorway in the back wall (saved set; metadata in
living_room_doorway.json). Don't Stay Up, 2026-12-17.

living_room.build(..., doorway=True): the back-wall window narrowed to 5 wide and moved to x +3; a doorway 3.4 wide
x 8.8 tall at x -4.6 (between the window and the fireplace, which spans x -13.7..-7.3); behind it a few studs of the
kitchen (tile floor, a base cabinet + counter and a wall cabinet on the screen-right side, x -8.8..-0.4,
y -19..-12.5) with room for a statue at about (-4.6, -15) (plan: a `clock_man:frozen` creature there). The side
table + lamp move to the other couch end (x +4.6) so they don't stand in the doorway view. Everything else (tree,
fireplace, mantel at z 5.6, stockings, garland, rug) is the same as living_room; the couch is still a plan prop at
(0, -2). Night: "look": "cozy_night".
"""
import importlib.util
import os


def build(rng, lk):
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("setlib_living_room", os.path.join(here, "living_room.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build(rng, lk, doorway=True)
