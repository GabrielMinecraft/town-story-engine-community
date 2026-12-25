"""void_black: nothing at all, a black screen (saved set; metadata in void_black.json).
From samjennings975-oss's fork (2026-12-22).
"""
from sets import box, emit_mat


def build(rng, lk):
    box("void", (0, 0, 0), (400.0, 400.0, 400.0), emit_mat("void_black", "#000000", 0.0), bevel=0)
