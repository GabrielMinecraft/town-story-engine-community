"""fogg_house: Mr. Fogg's house at midnight (LEAP Year, 2026-12-22), on the yards_hole set.

The same yards with the roof HOLE (x -4.0 .. -0.2, centre (-2.1, -16.5, 12.8)), re-dressed as Fogg's: a plain brown
door, no wreath, every window dark, the porch light off, and warm lamp light pouring UP out of the hole (a point light
plus a spot aimed at the Old Year's face, at about (0, -62, 108) when he stands at (0, -60) at scale 14). Look
`town_night`. Plan props on top: `mailbox` at the path (a "FOGG" sign on it), the `mailbag` on the porch, the
`armchair:olive` in the hole. The yards have no back: keep every camera on the street side (+y).
"""
import sets as S


def build(rng, lk):
    S._yards_set(rng, season="snow", hole=True, fogg=True)
