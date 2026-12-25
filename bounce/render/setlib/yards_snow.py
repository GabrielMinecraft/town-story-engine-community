"""yards_snow: Leo's snowy front yard + Mr. Grump's yard next door at Christmas dawn (Over the Moon, 2026-12-15).

Leo's cream house behind the actors (front wall y -12): red door + wreath on a porch (0, -10.3), chimney, a hollow
attic DORMER on the front slope screen-left (window sill (7, -13.4, 10.6)), a flat snowy PERCH beside the hole spot
(top (1.9, -16.4, 13.0)); garage + driveway screen-left (+x). Mr. Grump's yard screen-right (-x) behind a low picket
fence at x -13.5, with a 6 x 6 x 1 lawn PIT at x -24 .. -18, y -3 .. 3 (the lawn_patch prop sits in it, base z -1).
Snowy street in front (+y), snowy houses and pines all round. The roof is whole here: yards_hole has the hole.
All marks: sets.YARD. Built by sets._yards_set.
"""
import sets as S


def build(rng, lk):
    S._yards_set(rng, season="snow", hole=False)
