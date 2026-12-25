"""fogg_room: Mr. Fogg's living room at night (saved set; metadata in fogg_room.json). LEAP Year, 2026-12-22.

living_room.build(..., fogg=True): the same room shape as Leo's living room (so the 11:59 / 11:40 wall-clock shots
match), but a lonelier one: grey-green walls, no tree, no gifts, no stockings or garland, the fire out (ash and a
grate), a brown rug, a small old TV on a stand screen-right (screen toward the armchair, blue glow), a tall bookshelf
in the screen-left back corner, a coat rack with his mail cap. The side table + lamp + a mug sit at x +3.4, beside
the armchair. The armchair and the wall clock are plan props: {"prop": "armchair:olive", "pos": [0, -2]} and
{"prop": "house_clock:11:59", "pos": [6.8, -11.6, 5.37]} (the same spot as in Leo's living room). Night: look
"cozy_night" (the set's own json look); the TV blue + one dim lamp carry the room.
"""
import importlib.util
import os


def build(rng, lk):
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("setlib_living_room", os.path.join(here, "living_room.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build(rng, lk, fogg=True)
