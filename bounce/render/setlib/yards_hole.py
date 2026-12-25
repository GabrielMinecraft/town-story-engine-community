"""yards_hole: yards_snow after Bea bursts through the roof (Over the Moon, 2026-12-15).

The same set with a jagged HOLE in the front slope of Leo's roof (x -4.0 .. -0.2, centre (-2.1, -16.5, 12.8)):
broken shingles and snow chunks round the edge, rafters and the dark attic inside. Start a flyer inside it at
z ~10 and fly out. The flat PERCH is right beside it (screen-left, top (1.9, -16.4, 13.0)), the dormer beyond.
"""
import sets as S


def build(rng, lk):
    S._yards_set(rng, season="snow", hole=True)
