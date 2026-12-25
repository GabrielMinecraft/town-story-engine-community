"""yards_spring: Leo's house and Mr. Grump's yard last spring (Over the Moon flashback, 2026-12-15).

The yards_snow layout with no snow anywhere: green lawns (no lawn pit), leafy trees, bushes and flower beds by the
porch, no wreath, glass (not lit) windows, warm saturated `spring` look. Porch (0, -10.3, 0.9).
"""
import sets as S


def build(rng, lk):
    S._yards_set(rng, season="spring", hole=False)
