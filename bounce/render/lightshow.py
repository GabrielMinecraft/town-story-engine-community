"""Light shows (beat "lightshow"; from ypv6wbr4mt-a11y's fork): the set's lamps flicker, go off, or a red alarm pulses.

    {"kind": "flicker", "at", "until", "depth": 0.8}     power trouble: the set's lamps and the sky light stutter
    {"kind": "off", "at", "until", "level": 0.2}         lights down to `level` (0 = black, 1 = unchanged)
    {"kind": "alarm", "at", "until", "pos": [[x, y, z], ...], "energy": 5000, "rate": 1.6}   red lamps pulse

Only the set's own lamps dim (blender_render passes the lights that existed right after the set was built), so
props' glows, auras and effect flashes keep their light. Without the key nothing here runs.
"""
import math
import random

import bpy

import sets as S


def _world_strengths():
    """The world's Background nodes whose Strength we can key: the sky the camera sees AND the ambient light that
    lights the set (our worlds mix the two with a Light Path)."""
    w = bpy.context.scene.world
    if not (w and w.use_nodes):
        return []
    return [q for q in w.node_tree.nodes if q.type == "BACKGROUND" and not q.inputs["Strength"].is_linked]


def build(shows, fps, n, lamps):
    """shows: [{kind, at, until (segment seconds), ...}]; n frames; lamps: the set's lights (bpy Light datablocks)."""
    lamps = [(l, l.energy) for l in lamps if l.users and not (l.animation_data and l.animation_data.action)]
    bgs = [(q, q.inputs["Strength"].default_value) for q in _world_strengths()]
    rng = random.Random(9)
    dim = [1.0] * n
    for e in shows:
        f0, f1 = max(0, int(e["at"] * fps)), min(n, int(e["until"] * fps) + 1)
        kind = e.get("kind", "flicker")
        if kind == "flicker":
            v = 1.0
            for f in range(f0, f1):
                if (f - f0) % 2 == 0:
                    v = 1.0 - e.get("depth", 0.8) * rng.choice((0, 0, 0.4, 0.8, 1.0))
                dim[f] = min(dim[f], v)
        elif kind == "off":
            for f in range(f0, f1):
                dim[f] = min(dim[f], e.get("level", 0.2))
        elif kind == "alarm":
            for k, p in enumerate(e.get("pos") or [[0, 0, 12]]):
                ob = S.point(tuple(p), "#ff2a1a", 0.0, 2.0)
                ob.data.use_shadow = False
                for f in range(n):
                    on = f0 <= f < f1
                    ph = (f - f0) / fps * 2 * math.pi * e.get("rate", 1.6) + k * 0.5
                    ob.data.energy = e.get("energy", 5000) * (0.12 + 0.88 * max(0.0, math.sin(ph)) ** 0.7) if on else 0.0
                    ob.data.keyframe_insert("energy", frame=f + 1)
        else:
            raise ValueError('"lightshow" kind must be flicker, off or alarm, not %r' % kind)
    if min(dim, default=1.0) < 1.0:
        ex0 = bpy.context.scene.view_settings.exposure
        for f in range(n):
            for l, w in lamps:
                l.energy = w * dim[f]
                l.keyframe_insert("energy", frame=f + 1)
            vs = bpy.context.scene.view_settings          # self-lit materials too: the whole picture a little darker
            vs.exposure = ex0 + math.log2(0.35 + 0.65 * dim[f])
            vs.keyframe_insert("exposure", frame=f + 1)
            for q, amb in bgs:
                q.inputs["Strength"].default_value = amb * (0.2 + 0.8 * dim[f])     # never fully black: faces stay readable
                q.inputs["Strength"].keyframe_insert("default_value", frame=f + 1)
