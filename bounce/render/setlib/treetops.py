"""treetops: a town built in the treetops above a sea of fog (saved set; metadata in treetops.json).

Actors stand on a big wooden deck around the origin (top at z = 0). Its tree trunk rises behind it (-y) into a
blocky green canopy. Two more decks sit across the gaps at x = +-26 (deck edges at x = +-10 and +-20), with vines
hanging in each gap (x = +-15) to swing on. Below everything, at z = -4, is a white sea of fog with lumps drifting
on it; monsters rise out of it (creature style "bogeyman" with "z_keys"). Far trees and decks fade into the haze.
The +y side (camera side) stays open so every shot looks across the deck and down into the fog.
"""
import math

import sets as S
from sets import Batch, mat, emit_mat, _noise_mat, plane

DECK_Z = 0.0
FOG_Z = -4.0


def _deck(B, P, x, y, w, d, wood, dark, post, back_rail=True):
    """Plank deck with its top at z 0: alternating plank strips, a thick under-beam, rail on the back edge."""
    B.box((x, y, -0.55), (w + 0.4, d + 0.4, 0.9), dark)
    n = int(d / 1.4)
    for k in range(n):
        yy = y - d / 2 + 0.7 + k * (d / n)
        P.box((x, yy, -0.06), (w, d / n - 0.12, 0.14), wood if k % 2 else dark)
    for sx in (-1, 1):                                   # corner posts
        for sy in ((-1,) if back_rail else ()):
            B.box((x + sx * (w / 2 - 0.3), y + sy * (d / 2 - 0.3), 1.6), (0.5, 0.5, 3.2), post)
    if back_rail:
        B.box((x, y - d / 2 + 0.3, 3.0), (w, 0.35, 0.35), post)
        B.box((x, y - d / 2 + 0.3, 1.7), (w, 0.25, 0.25), post)
        for k in range(1, int(w / 2.5)):
            B.box((x - w / 2 + k * 2.5, y - d / 2 + 0.3, 1.5), (0.3, 0.3, 3.0), post)
    for sx in (-1, 1):                                   # struts down to the trunk side
        B.box((x + sx * (w / 2 - 1.5), y - d / 2 + 1.0, -3.0), (0.6, 0.6, 5.0), post)


def _tree(B, L, x, y, top, trunk, leaf, leaf2, r=12.0, w=4.5, bottom=-60.0):
    B.box((x, y, (top + bottom) / 2), (w, w, top - bottom), trunk)
    for k, (dz, rr) in enumerate(((0.0, 1.0), (5.0, 0.8), (9.5, 0.55))):
        m = leaf if k % 2 == 0 else leaf2
        L.cone((x, y, top - 4 + dz), r * rr, r * rr * 0.55, 6.0, m, sides=8, rot=0.3 * k)
    for sx in (-1, 1):                                   # a couple of side branches
        B.box((x + sx * (w / 2 + 2.5), y, top - 8), (5.0, 1.0, 1.0), trunk)


def build(rng, lk):
    wood, dark = mat("deck_wood", "#a8743f", 0.7), mat("deck_dark", "#8a5a30", 0.75)
    post = mat("deck_post", "#6e4524", 0.8)
    trunk = _noise_mat("tt_trunk", "#6a4426", "#4f321c", scale=8.0, rough=0.9, bump=0.4)
    leaf, leaf2 = mat("tt_leaf", "#2f7d43", 0.8), mat("tt_leaf2", "#3f9450", 0.8)
    vine, vleaf = mat("tt_vine", "#3d6b2a", 0.8), mat("tt_vleaf", "#57a83a", 0.7)
    fog = _noise_mat("tt_fog", "#aeb9bb", "#7f8d91", scale=5.0, rough=0.95, bump=0.6, detail=6)
    puff = mat("tt_puff", "#c4cdcf", 0.95)
    glow = emit_mat("tt_lantern", "#ffcf6e", 3.0)

    plane("fog", -900, -900, 900, 900, FOG_Z, fog)
    F = Batch("fog_puffs")
    for i in range(260):                                 # blocky fog lumps drifting on the fog sea
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(6, 170)
        x, y = math.cos(a) * r, math.sin(a) * r
        s = rng.uniform(3, 9) * (1 + r / 120)
        F.box((x, y, FOG_Z + rng.uniform(0.1, 0.9)), (s, s * rng.uniform(0.6, 1.2), rng.uniform(0.6, 1.8)),
              puff, yaw=rng.uniform(0, 90))
    F.build(shadows=False)

    B, P, L = Batch("tt_wood"), Batch("tt_planks"), Batch("tt_leaves")
    # main deck + its tree; side decks across the gaps
    _deck(B, P, 0.0, 0.0, 20.0, 14.0, wood, dark, post)
    _tree(B, L, 0.0, -10.5, 26.0, trunk, leaf, leaf2, r=15.0, w=5.5)
    for sx in (-1, 1):
        _deck(B, P, sx * 26.0, -1.0, 12.0, 12.0, wood, dark, post)
        _tree(B, L, sx * 27.0, -9.5, 24.0 + sx, trunk, leaf, leaf2, r=11.0, w=4.5)
    # little hut on the left deck's back corner (a town, not just platforms)
    B.box((-29.5, -4.0, 2.6), (5.0, 3.6, 5.2), dark)
    L.cone((-29.5, -4.0, 5.2), 4.0, 0.0, 2.6, mat("tt_roof", "#b5452f", 0.7), sides=4, rot=math.pi / 4)
    B.box((-29.5, -2.15, 1.6), (1.6, 0.12, 3.0), post)
    # lanterns on the posts
    G = Batch("tt_glow")
    for (x, y) in ((-9.7, -6.7), (9.7, -6.7), (-16.3, -6.7), (16.3, -6.7), (-35.7, -6.7), (35.7, -6.7)):
        G.box((x, y, 3.6), (0.6, 0.6, 0.7), glow)
    # vines in the gaps (and a few more around): a long rope with leaf tufts
    for (x, y, z0) in ((-15.0, 0.0, 3.0), (15.0, 0.0, 3.0), (-15.5, -3.5, 5.0), (15.5, -3.0, 6.0),
                       (-4.0, -7.5, 8.0), (5.0, -7.0, 9.0)):
        top = 30.0
        B.box((x, y, (top + z0) / 2), (0.32, 0.32, top - z0), vine)
        for k in range(int((top - z0) / 3)):
            B.box((x + (0.3 if k % 2 else -0.3), y, z0 + 1.5 + k * 3), (0.7, 0.5, 0.6), vleaf)
        B.box((x, y, z0 - 0.3), (0.6, 0.6, 0.6), vine)                    # knot at the end
    # canopy branch that the gap vines hang from
    for sx in (-1, 1):
        B.box((sx * 15.0, -1.5, 30.2), (14.0, 1.4, 1.4), trunk)
    # far forest: trees rising from the fog, some with decks; keep the camera lane (+y) clear
    for i in range(80):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(42, 170)
        x, y = math.cos(a) * r, math.sin(a) * r
        if y > 0 and abs(x) < 30 + 0.5 * y:
            continue
        top = rng.uniform(14, 34)
        _tree(B, L, x, y, top, trunk, leaf, leaf2, r=rng.uniform(8, 14), w=rng.uniform(3.5, 5.5))
        if rng.random() < 0.45:
            dz = rng.uniform(-2.0, 6.0)
            B.box((x, y + 4.0, dz - 0.4), (rng.uniform(7, 11), 7.0, 0.8), dark)
    for sx in (-1, 1):                                   # near flank trees beside the camera lane (frame edges)
        _tree(B, L, sx * 44.0, 26.0, 28.0, trunk, leaf, leaf2, r=12.0)
    B.build()
    P.build()
    L.build()
    G.build(shadows=False)
    S.point((0.0, -2.0, 7.0), "#ffd9a0", energy=600.0, radius=1.5)
