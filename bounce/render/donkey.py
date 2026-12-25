"""The donkey (Blender side): a chunky blocky donkey on joints. Its acting comes from moves/donkey_moves.py.

Stands about 5.2 tall (ears 6.6) at scale 1, faces +y. Options: "donkey:scarf" wears a green scarf,
"donkey:snow" has snow on its back and head.
From samjennings975-oss's fork (2026-12-22).
"""
import math

import bpy

COAT, DARK, PALE, HOOF, INSIDE = "#8d8791", "#5d5763", "#e9e0d6", "#3b3640", "#e8a9a4"


def _piv(name, parent, loc):
    p = bpy.data.objects.new("dk_" + name, None)
    bpy.context.scene.collection.objects.link(p)
    p.parent, p.location = parent, loc
    p["dk"] = name
    return p


def build(k, opts=()):
    def on(piv, *obs):
        for o in obs:
            o.parent = piv
        return piv
    body = _piv("body", k.root, (0, 0, 2.0))
    on(body, k.box((2.0, 3.9, 1.75), (0, -0.1, 0.8), COAT, bevel=0.32),
       k.box((1.7, 3.3, 0.5), (0, -0.1, 0.1), PALE, bevel=0.2),
       k.box((1.3, 0.3, 1.1), (0, 1.8, 0.75), PALE, bevel=0.12),
       k.box((0.34, 3.5, 0.12), (0, -0.2, 1.69), DARK, bevel=0.05),                         # stripe down the back
       k.box((2.06, 0.34, 1.0), (0, 0.95, 1.25), DARK, bevel=0.05))                          # and across the shoulders
    for nm, sx, y in (("FL", -1, 1.3), ("FR", 1, 1.3), ("BL", -1, -1.5), ("BR", 1, -1.5)):
        on(_piv(nm, body, (sx * 0.62, y, 0.2)), k.box((0.66, 0.7, 1.75), (0, 0, -0.85), COAT, bevel=0.12),
           k.box((0.68, 0.72, 0.4), (0, 0, -1.42), PALE, bevel=0.08),
           k.box((0.76, 0.84, 0.5), (0, 0.04, -1.95), HOOF, bevel=0.1))
    tail = on(_piv("tail", body, (0, -2.0, 1.35)), k.box((0.24, 0.24, 1.3), (0, -0.12, -0.6), COAT, rot=(-12, 0, 0), bevel=0.06),
              k.box((0.42, 0.42, 0.6), (0, -0.28, -1.35), DARK, rot=(-12, 0, 0), bevel=0.12))
    neck = on(_piv("neck", body, (0, 1.45, 1.15)), k.box((1.05, 1.2, 1.9), (0, 0.45, 0.5), COAT, rot=(-42, 0, 0), bevel=0.2),
              k.box((0.36, 0.4, 2.0), (0, 0.02, 0.92), DARK, rot=(-42, 0, 0), bevel=0.1))    # mane
    head = _piv("head", neck, (0, 1.05, 1.2))
    on(head, k.box((1.5, 1.6, 1.45), (0, 0.25, 0.35), COAT, bevel=0.28),
       k.box((1.24, 1.15, 0.72), (0, 1.35, 0.0), PALE, bevel=0.22),                         # muzzle
       k.box((0.5, 0.6, 0.36), (0, 0.2, 1.12), DARK, rot=(12, 0, 0), bevel=0.12))            # fringe
    for sx in (-1, 1):
        on(head, k.sphere(0.085, (sx * 0.28, 1.92, 0.14), HOOF, scale=(1, 0.5, 1.2)),            # nostrils
           k.sphere(0.41, (sx * 0.42, 0.96, 0.72), "#ffffff", scale=(0.92, 0.5, 1.12), rough=0.25))
        on(_piv("pup" + "LR"[sx > 0], head, (sx * 0.38, 1.13, 0.68)),
           k.sphere(0.2, (0, 0, 0), "#111111", scale=(1, 0.45, 1.15), rough=0.15),
           k.sphere(0.065, (0.06, 0.08, 0.09), "#ffffff", rough=0.2))
        on(_piv("lid" + "LR"[sx > 0], head, (sx * 0.42, 0.98, 1.2)),
           k.box((0.86, 0.5, 1.0), (0, 0, -0.5), "#7a7480", bevel=0.1))
        on(_piv("brow" + "LR"[sx > 0], head, (sx * 0.42, 1.22, 1.3)), k.box((0.78, 0.2, 0.17), (0, 0, 0), HOOF, bevel=0.05))
        on(_piv("ear" + "LR"[sx > 0], head, (sx * 0.46, 0.0, 0.95)),
           k.box((0.46, 0.3, 1.6), (0, 0, 0.75), COAT, bevel=0.14), k.box((0.26, 0.1, 1.2), (0, 0.13, 0.74), INSIDE, bevel=0.04),
           k.box((0.4, 0.32, 0.3), (0, 0, 1.45), DARK, bevel=0.12))
    on(_piv("jaw", head, (0, 0.8, -0.3)), k.box((1.08, 1.05, 0.3), (0, 0.5, -0.12), PALE, bevel=0.12),
       k.box((0.86, 0.85, 0.08), (0, 0.5, 0.05), "#8c2f3a", bevel=0.02), k.box((0.6, 0.12, 0.16), (0, 0.92, 0.1), "#ffffff", bevel=0.03))
    if "scarf" in opts:
        on(neck, k.box((1.36, 1.55, 0.55), (0, 0.32, 0.3), "#2f9e58", rot=(-42, 0, 0), bevel=0.16),
           k.box((0.4, 0.2, 1.1), (0.4, 1.06, -0.35), "#2f9e58", rot=(-8, 0, 0), bevel=0.06),
           k.box((0.42, 0.22, 0.16), (0.4, 1.12, -0.68), "#ffffff", rot=(-8, 0, 0), bevel=0.03))
    if "snow" in opts:
        for x, y, r in ((0.3, 0.7, 0.5), (-0.5, -0.2, 0.55), (0.4, -1.1, 0.5), (-0.2, -1.6, 0.4)):
            on(body, k.sphere(r, (x, y, 1.72), "#ffffff", scale=(1.2, 1.2, 0.42), rough=0.7))
        on(head, k.sphere(0.45, (-0.1, 0.1, 1.15), "#ffffff", scale=(1.2, 1.1, 0.5), rough=0.7))
        on(head, k.sphere(0.24, (0.1, 1.5, 0.55), "#ffffff", scale=(1.3, 1.2, 0.5), rough=0.7))


def animate(objs, joints):
    """Key every joint from donkey_moves.track()."""
    P = {o["dk"]: o for o in objs if "dk" in o.keys()}
    if not P:
        return
    rad = math.radians
    for i, j in enumerate(joints):
        f = i + 1
        b = P["body"]
        b.location = (0, 0, 2.0 + j["bz"])
        b.rotation_euler = (rad(j["bp"]), rad(j["br"]), 0)
        for nm in ("FL", "FR", "BL", "BR"):
            sx = 1 if nm[1] == "L" else -1
            P[nm].rotation_euler = (rad(j[nm + "s"]), rad(sx * j[nm + "r"]), 0)
        P["neck"].rotation_euler = (rad(-j["nk"]), 0, rad(j["nt"] * 0.4))
        P["head"].rotation_euler = (rad(-j["hd"]), rad(j["ht"]), rad(j["nt"] * 0.6))
        P["tail"].rotation_euler = (0, rad(j["tail"]), 0)
        P["jaw"].rotation_euler = (rad(-j["jaw"]), 0, 0)
        for s, sx in (("L", -1), ("R", 1)):
            P["ear" + s].rotation_euler = (rad(max(-15, j["ear"])), rad(sx * (14 + 0.35 * max(0, j["ear"]))), 0)
            P["brow" + s].rotation_euler = (0, rad(sx * -j["brow"]), 0)
            P["brow" + s].location.z = 1.3 - 0.007 * max(0, j["brow"]) - 0.2 * max(0.0, min(1, j["lid"]) - 0.3)
            lid = max(0.02, min(1.0, j["lid"]))
            P["lid" + s].scale = (1, 1, lid)
            p = j["pup"]
            P["pup" + s].scale = (p, 1, p)
            P["pup" + s].location.x = sx * 0.38 - 0.0035 * max(-40, min(40, j["nt"]))
            for n in ("brow", "lid", "pup", "ear"):
                P[n + s].keyframe_insert("rotation_euler", frame=f)
                P[n + s].keyframe_insert("location", frame=f)
                P[n + s].keyframe_insert("scale", frame=f)
        b.keyframe_insert("location", frame=f)
        for nm in ("body", "FL", "FR", "BL", "BR", "neck", "head", "tail", "jaw"):
            P[nm].keyframe_insert("rotation_euler", frame=f)
