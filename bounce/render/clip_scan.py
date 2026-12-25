"""Does anything go through anything? Runs inside blender_render.py when CLIP_CHECK=<out.json> (tools/clip_check.py):
the real scene is built, but instead of drawing, every few frames each visible body part, held / worn item, creature
and moving prop is tested against the floor, the walls, the props and each other. From ypv6wbr4mt-a11y's fork.

Body parts are boxes shrunk by a tolerance; depth = the largest shrink that still touches. Only things in the picture
count. Things that move are found by where they are on the first, middle and last frames (our renderer moves many
things from a frame handler, not with keyframes).
"""
import json

from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LEVELS = (0.08, 0.16, 0.26, 0.38)            # studs a part must be inside something before it is reported
BOX_F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
SKIP = ("spark", "star", "fw_", "firework", "confetti", "puff", "ring", "dust", "smoke", "trail", "glow", "haze", "sky",
        "pit", "chunk", "cloud", "speed", "flash", "impact", "icosphere", "aura", "snow", "rain", "zzz", "shadow",
        "sign", "beam", "orb", "fire", "spray", "splash", "bubble", "leaf", "petal")


def _obox(ob, shrink, m=None):
    """World corners of the object's own box, each side moved in by `shrink` studs."""
    m = m or ob.matrix_world
    c = [Vector(v) for v in ob.bound_box]
    lo = Vector([min(v[i] for v in c) for i in range(3)])
    hi = Vector([max(v[i] for v in c) for i in range(3)])
    sc = m.to_scale()
    for i in range(3):
        d = min(shrink / max(1e-6, abs(sc[i])), (hi[i] - lo[i]) * 0.45)
        lo[i] += d
        hi[i] -= d
    return [m @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def _aabb(pts):
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def _touch(a, b, pad=0.0):
    return all(a[0][i] <= b[1][i] + pad and b[0][i] <= a[1][i] + pad for i in range(3))


def _mesh_tree(ob):
    me = ob.data
    m = ob.matrix_world
    vs = [m @ v.co for v in me.vertices]
    if not vs or not me.polygons:
        return None
    return BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons]), _aabb(vs)


def _depth(pts_of, tree):
    d = 0.0
    for s in LEVELS:
        if not BVHTree.FromPolygons(pts_of(s), BOX_F).overlap(tree):
            break
        d = s
    return d


def _root(ob):
    while ob.parent:
        ob = ob.parent
    return ob


def scan(scene, cam, rigs, held, worn, data, out, step=2):
    """held: actor -> [(objects, t0, t1)] (hand items AND worn items); worn: ids of the object lists that are worn
    (hats, wrist items: they sit on their wearer, so they never count as going through that person)."""
    frames = data["frames"]
    n_fr = len(frames)
    parts, owned = {}, set()
    for name, rig in rigs.items():
        parts[name] = {p: ob for p, ob in rig["parts"].items() if ob is not None and ob.type == "MESH"}
        for ob in rig["collection"].objects:
            owned.add(ob.name)
            if ob.type == "MESH" and ob not in parts[name].values() and max(ob.dimensions) > 0.5:
                parts[name]["hat/hair " + ob.name] = ob
    items = {}
    for name, lst in held.items():
        for objs, t0, t1 in lst:
            ms = [o for o in objs if o.type == "MESH"]
            for o in objs:
                owned.add(o.name)
            items.setdefault(name, []).append((objs[0].name if objs else "item", ms, t0, t1, id(objs) in worn))
    world = [o for o in scene.objects if o.type == "MESH" and o.name not in owned
             and not any(s in o.name.lower() for s in SKIP)]
    probe = {}                                        # where everything is on the first, middle and last frames
    for f in sorted({1, max(1, n_fr // 2), n_fr}):
        scene.frame_set(f)
        for o in world:
            probe.setdefault(o.name, []).append((tuple(round(v, 3) for row in o.matrix_world for v in row),
                                                 o.hide_render))
    moving = {n for n, ps in probe.items() if len(set(ps)) > 1}
    scene.frame_set(1)                                # everything in its place before the still things are measured
    cache = {}
    for o in world:
        if o.name not in moving:
            r = _mesh_tree(o)
            if r:
                cache[o.name] = r
    hits = {}

    def seen(pts):
        for p in pts:
            v = world_to_camera_view(scene, cam, p)
            if v.z > 0.2 and 0.0 <= v.x <= 1.0 and 0.0 <= v.y <= 1.0:
                return True
        return False

    def add(a, b, d, f):
        h = hits.setdefault((a, b), dict(a=a, b=b, depth=0.0, f0=f, f1=f, n=0, at=f))
        h["f1"], h["n"] = f, h["n"] + 1
        if d > h["depth"]:
            h["depth"], h["at"] = d, f

    for f in range(1, n_fr + 1, step):
        scene.frame_set(f)
        st = frames[f - 1]["actors"]
        live = [n for n in parts if n in st and st[n].get("vis", True)]
        dyn = {}
        for o in world:
            if o.name in moving and not o.hide_render:
                r = _mesh_tree(o)
                if r:
                    dyn[o.name] = r
        solid = [(o, cache.get(o.name) or dyn.get(o.name)) for o in world if not o.hide_render]
        solid = [(o, t) for o, t in solid if t and t[1][1][2] > 0.12]      # flat floors and road paint = "the ground"
        boxes = {}
        for n in live:
            for p, ob in parts[n].items():
                if ob.hide_render:
                    continue
                c = _obox(ob, 0.0)
                if seen(c):
                    boxes[(n, p)] = (ob, c, _aabb(c))
        for (n, p), (ob, c, bb) in boxes.items():     # bodies against the floor, walls, props, creatures
            low = min(v.z for v in c)
            if low < -0.12 and not st[n].get("sink"):  # sinking into the floor on purpose (plan "sink") is fine
                add("%s %s" % (n, p), "the ground", -low, f)
            for o, (tree, obb) in solid:
                if _touch(bb, obb):
                    d = _depth(lambda s, ob=ob: _obox(ob, s), tree)
                    if d:
                        add("%s %s" % (n, p), _root(o).name if o.parent else o.name, d, f)
        ks = list(boxes)
        for i, a in enumerate(ks):                    # bodies against other bodies
            for b in ks[i + 1:]:
                if a[0] == b[0] or not _touch(boxes[a][2], boxes[b][2]):
                    continue
                d = 0.0
                for s in LEVELS:
                    if not BVHTree.FromPolygons(_obox(boxes[a][0], s / 2), BOX_F).overlap(
                            BVHTree.FromPolygons(_obox(boxes[b][0], s / 2), BOX_F)):
                        break
                    d = s
                if d:
                    add("%s %s" % a, "%s %s" % b, d, f)
        t_now = (f - 1) / data["fps"]
        for n in live:                                # held and worn items against bodies and the world
            for top, ms, t0, t1, is_worn in items.get(n, []):
                if not t0 <= t_now <= t1:
                    continue
                for o in ms:
                    if o.hide_render:
                        continue
                    r = _mesh_tree(o)
                    c = _obox(o, 0.0)
                    if not r or not seen(c):
                        continue
                    for (m, p), (ob, _c, bb) in boxes.items():
                        if p.startswith("hat/hair") or m == n and (is_worn or p.endswith("Arm")):
                            continue                  # gripped by the hand / sitting on its wearer
                        if _touch(r[1], bb):
                            d = _depth(lambda s, ob=ob: _obox(ob, s), r[0])
                            if d:
                                add("%s's %s" % (n, top), "%s %s" % (m, p), d, f)
                    if r[1][0][2] < -0.08:
                        add("%s's %s" % (n, top), "the ground", -r[1][0][2], f)
        groups = {}
        for o, t in solid:                            # creatures / moving props against the set and each other
            if o.name in moving:
                groups.setdefault(_root(o).name, []).append((o, t))
        for g, obs in groups.items():
            for o, (tree, obb) in obs:
                c = _obox(o, 0.0)
                if not seen(c):
                    continue
                if obb[0][2] < -0.12:
                    add(g, "the ground", -obb[0][2], f)
                for o2, (tree2, obb2) in solid:
                    g2 = _root(o2).name
                    if g2 == g or "door" in g or (o2.name in moving and g2 < g) or not _touch(obb, obb2):
                        continue
                    d = _depth(lambda s, o=o: _obox(o, s), tree2)
                    if d:
                        add(g, g2 if o2.parent else o2.name, d, f)
    res = sorted(hits.values(), key=lambda h: -h["depth"])
    json.dump(res, open(out, "w"), indent=1)
    print("CLIPSCAN", len(res), "->", out)
