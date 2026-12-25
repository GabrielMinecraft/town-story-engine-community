"""kitchen_doorway: the `kitchen` set for Don't Stay Up (saved set; metadata in kitchen_doorway.json), 2026-12-17.

Same room as `kitchen` (kitchen.build(..., doorway=True)), plus:
- a doorway in the screen-right wall (x -14, y -5..-1, 4 wide x 7.5 tall) onto a dark hall (Zoe appears in it);
- a real oven cavity in the base cabinets (x -1.7..1.7, z 0.25..2.8, back at y -8.6) behind the `oven_front`
  prop: put {"prop": "oven_front", "pos": [0, -7.2, 0]} in every beat (the door opens into the cavity);
- a wall socket on the backsplash at (2.4, -7.27, 3.9) (the oven_front's plugged-in plug + cord reach it);
- no fruit bowl (it had a red apple, and red only means 12:00 in that story).
Night: "look": "kitchen_night" (night window card over the sink, pendants low, moonlight).
"""
import importlib.util
import os


def build(rng, lk):
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("setlib_kitchen", os.path.join(here, "kitchen.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build(rng, lk, doorway=True)
