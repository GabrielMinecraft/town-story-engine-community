"""dining_room_christmas_open: dining_room_christmas after Aunt Ladle bursts out through the window (Clean Your
PLATE, 2026-12-21; metadata in dining_room_christmas_open.json).

The same room (dining_room_christmas.build(..., window_open=True)) with the EXIT window at x -11 burst open: both
sashes swung outward, the curtains thrown wide, the night view behind it unchanged. Fly someone out through the
opening (x -13.4..-8.6, z 3.9..8.1, wall at y -13); the view card is at y -16.9.
"""
import importlib.util
import os


def build(rng, lk):
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("setlib_dining_room_christmas",
                                                  os.path.join(here, "dining_room_christmas.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build(rng, lk, window_open=True)
