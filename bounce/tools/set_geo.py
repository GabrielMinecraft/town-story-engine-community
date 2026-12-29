"""Set geometry for `check`: the triangles of a set's dressing (trees, benches, bins, lamps, walls, hills...), so shot
checks can see it without Blender. Added 2026-12-16: `check` used to see only actors and plan props, and cameras
inside trees / hills / doors or behind a bench back only showed up on the contact sheets (staging-issues.md).

    import set_geo
    g = set_geo.get("park", log=print)     # builds bounce/out/setgeo/park.npz once (Blender, ~10-30 s), then cached
    act = g.active(cam_pos, hidden_occ)     # which pieces are drawn on this frame (cutaways, occluders)
    hit = g.first_hit(p, q, act)            # (distance from p, label) of the first drawn surface on p->q, or None
    g.name(label)                           # "Blocky Park Bench", "park_trees", "lr_ceiling"...

The cache holds every drawn triangle within MARGIN studs of the set's stage (big ones split, the rest dropped), each
with a label = the top-level object it came from. See-through materials (glass, alpha < 0.6, transmission) are left
out. Walls/ceilings registered with sets.cutaway() and free-standing props registered with sets.occluder() keep
their group, because the renderer hides them per frame / per shot (sets.update_cutaways,
sets.precompute_shot_hides): active() applies the same rules. Ray tests are exact (Moller-Trumbore) after a coarse
grid lookup. The cache is rebuilt when a set source file changes (SOURCES + setlib/<set>.py/.json). Run directly to
(re)build:

    python bounce/tools/set_geo.py park playground [--force]
    python bounce/tools/set_geo.py maze_hall --look '{"overgrown": true, "v2": true}'

Looks (#95): a beat's look keys that add set pieces (v2, overgrown, claw_marks, neighbour_clock...; everything but
light and grade, core/setlooks.py dressing()) are measured on their own, into <set>__<slug>.npz, so `check` sees the
v2 dressing in the beats that use it. get(name, look=beat look) / build(name, look=...); light-only looks (dusk,
night) use the set's own measurement.
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
CACHE = os.path.join(B, "out", "setgeo")
VERSION = 3
MARGIN = 45.0                 # studs around the set's stage that get measured
Z_RANGE = (-16.0, 44.0)
SPLIT = 12.0                  # triangles longer than this are split (ground planes), and the outside ones dropped
CELL = 4.0                    # coarse lookup grid (studs)
NEAR = 0.12                   # rays start just past the lens' near clip (0.1 studs)
SOURCES = ("sets.py", "sets_school.py", "proplib.py", "pirate_kit.py", "maze_kit.py")

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def base_name(name):
    """The set that is actually built (sets.build): a *_night variant has the same geometry."""
    return name[:-6] if name.endswith("_night") and name != "baseplate_night" else name


def look_dressing(name, look):
    """(dressing keys, slug) of a beat's look: the keys that can add set pieces (v2, overgrown, claw_marks...,
    core/setlooks.py dressing()), so a set is measured once per dressing; light-only looks (dusk, night,
    exposure...) share the set's own geometry. ({}, "") for those."""
    sys.path.insert(0, os.path.join(B, "core"))
    import setlooks
    dr = setlooks.dressing(setlooks.norm(base_name(name), look))
    return (dr, setlooks.slug(base_name(name), dr)) if dr else ({}, "")


def _key(name, look=None):
    s = look_dressing(name, look)[1] if look else ""
    return base_name(name) + ("__" + s if s else "")


def _signature(base):
    rd = os.path.join(B, "render")
    files = [os.path.join(rd, f) for f in SOURCES]
    files += [os.path.join(rd, "setlib", base + e) for e in (".py", ".json")]
    try:                                    # a variant set built on another one (setlib json "builds_on")
        parent = json.load(open(os.path.join(rd, "setlib", base + ".json"), encoding="utf8")).get("builds_on")
    except (OSError, ValueError):
        parent = None
    if parent:
        files += [os.path.join(rd, "setlib", parent + e) for e in (".py", ".json")]
    sig = [VERSION]
    for f in files:
        if os.path.exists(f):
            st = os.stat(f)
            sig.append([os.path.basename(f), int(st.st_mtime), st.st_size])
    return sig


def _region(base):
    sys.path.insert(0, os.path.join(B, "core"))
    import setinfo
    x0, y0, x1, y1 = setinfo.get(base).get("stage", (-20, -20, 20, 20))
    return [x0 - MARGIN, y0 - MARGIN, Z_RANGE[0]], [x1 + MARGIN, y1 + MARGIN, Z_RANGE[1]]


# ------------------------------------------------------------------ check side (pure python + numpy)

class Geo:
    def __init__(self, path):
        import numpy as np
        d = np.load(path, allow_pickle=False)
        meta = json.loads(str(d["meta"]))
        self.labels = meta["labels"]                     # [[name, group], ...], index = label (0 = unused)
        self.groups = meta["groups"]
        self.label_group = np.array([g for _n, g in self.labels], dtype=np.int64)
        T = d["tris"].astype(np.float64)
        self.tlab = d["tlab"].astype(np.int64)
        self.v0 = T[:, 0]
        self.e1 = T[:, 1] - T[:, 0]
        self.e2 = T[:, 2] - T[:, 0]
        # coarse grid: cell -> triangles touching it (boxes padded by 0.5 so sampling every 0.5 never skips one)
        lo = np.floor((T.min(axis=1) - 0.5) / CELL).astype(np.int64)
        hi = np.floor((T.max(axis=1) + 0.5) / CELL).astype(np.int64)
        n = hi - lo + 1
        cnt = n.prod(axis=1)
        tri = np.repeat(np.arange(len(T)), cnt)
        k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        nx, ny = n[tri, 0], n[tri, 1]
        cx = lo[tri, 0] + k % nx
        cy = lo[tri, 1] + (k // nx) % ny
        cz = lo[tri, 2] + k // (nx * ny)
        key = self._key(cx, cy, cz)
        order = np.argsort(key, kind="stable")
        self.cell_tri = tri[order]
        key = key[order]
        self.cell_keys, self.cell_start = np.unique(key, return_index=True)
        self.cell_end = np.append(self.cell_start[1:], len(key))

    @staticmethod
    def _key(cx, cy, cz):
        return ((cx + 4096) << 26) | ((cy + 4096) << 13) | (cz + 4096)

    def name(self, label):
        return self.labels[int(label)][0]

    def active(self, cam_pos, hidden_occ=()):
        """bool per label: drawn when the camera is at cam_pos (cutaways) with these occluder groups hidden."""
        import numpy as np
        hide = np.zeros(len(self.groups) + 1, dtype=bool)  # index -1 (static pieces) stays False
        for k, g in enumerate(self.groups):
            if g["kind"] == "cutaway":
                planes = [(g["p"], g["n"])] + [tuple(x) for x in g.get("also", [])]
                hide[k] = all(sum((cam_pos[i] - p[i]) * n[i] for i in range(3)) < g["m"] for p, n in planes)
            elif k in hidden_occ:
                hide[k] = True
        act = ~hide[self.label_group]
        act[0] = False
        return act

    def occluders(self):
        return [(k, g["lo"], g["hi"]) for k, g in enumerate(self.groups) if g["kind"] == "occluder"]

    def _near(self, p, d, L):
        """Triangles in the coarse cells along the ray p + s*d, s in [0, L]."""
        import numpy as np
        s = np.arange(0.0, L + 0.5, 0.5)
        c = np.floor((p[None, :] + d[None, :] * s[:, None]) / CELL).astype(np.int64)
        keys = np.unique(self._key(c[:, 0], c[:, 1], c[:, 2]))
        i = np.searchsorted(self.cell_keys, keys)
        i = i[(i < len(self.cell_keys))]
        i = i[np.isin(self.cell_keys[i], keys)]
        if not len(i):
            return np.zeros(0, dtype=np.int64)
        return np.unique(np.concatenate([self.cell_tri[a:b] for a, b in zip(self.cell_start[i], self.cell_end[i])]))

    def _ray(self, p, d, L, act, skip):
        """(distance, label, hit point) of the nearest drawn triangle on the ray, or None."""
        import numpy as np
        idx = self._near(p, d, L)
        if not len(idx):
            return None
        idx = idx[act[self.tlab[idx]]]
        if not len(idx):
            return None
        v0, e1, e2 = self.v0[idx], self.e1[idx], self.e2[idx]
        P = np.cross(d[None, :], e2)
        det = (e1 * P).sum(axis=1)
        ok = np.abs(det) > 1e-12
        inv = 1.0 / np.where(ok, det, 1.0)
        tv = p[None, :] - v0
        u = (tv * P).sum(axis=1) * inv
        Q = np.cross(tv, e1)
        v = (Q * d[None, :]).sum(axis=1) * inv
        t = (e2 * Q).sum(axis=1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= skip) & (t <= L)
        if not hit.any():
            return None
        j = int(np.argmin(np.where(hit, t, np.inf)))
        n = np.cross(e1[j], e2[j])
        return float(t[j]), int(self.tlab[idx[j]]), p + d * t[j], n / (np.linalg.norm(n) or 1.0)

    def first_hit(self, p, q, act, skip=NEAR):
        """(distance from p, label) of the first drawn set surface on the segment p->q, or None."""
        import numpy as np
        p, q = np.asarray(p, dtype=np.float64), np.asarray(q, dtype=np.float64)
        L = float(np.linalg.norm(q - p))
        if L <= skip:
            return None
        r = self._ray(p, (q - p) / L, L, act, skip)
        return None if r is None else (r[0], r[1])

    def first_hits(self, p, dirs, lengths, act, skip=NEAR):
        """Many rays from p: per ray (distance, label, |normal z|) of the first drawn surface (distance inf if none;
        |normal z| near 1 = a floor, ceiling or table top)."""
        import numpy as np
        p = np.asarray(p, dtype=np.float64)
        n = len(dirs)
        dist, labs, nz = np.full(n, np.inf), np.zeros(n, dtype=np.int64), np.full(n, np.nan)
        for i in range(n):
            r = self._ray(p, np.asarray(dirs[i], dtype=np.float64), float(lengths[i]), act, skip)
            if r is not None:
                dist[i], labs[i], nz[i] = r[0], r[1], abs(r[3][2])
        return dist, labs, nz


_LOADED = {}


def _settings():
    import importlib.util
    spec = importlib.util.spec_from_file_location("settings", os.path.join(ROOT, "settings.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def cache_path(name, look=None):
    """bounce/out/setgeo/<set>.npz; a look that adds set pieces has its own: <set>__<dressing slug>.npz
    (maze_hall__overgrown-v2.npz)."""
    return os.path.join(CACHE, _key(name, look) + ".npz")


def fresh(name, look=None):
    p = cache_path(name, look)
    if not os.path.exists(p):
        return False
    try:
        import numpy as np
        meta = json.loads(str(np.load(p, allow_pickle=False)["meta"]))
        return meta.get("sig") == json.loads(json.dumps(_signature(base_name(name))))
    except Exception:
        return False


def build(name, log=print, force=False, look=None):
    """Measure the set in Blender (one process per set and dressing). look: a beat's look; only its dressing keys
    count (look_dressing). Returns True when the cache is ready."""
    base = base_name(name)
    dr, slug = look_dressing(base, look) if look else ({}, "")
    if not force and fresh(base, dr):
        return True
    os.makedirs(CACHE, exist_ok=True)
    lo, hi = _region(base)
    job = dict(set=base, lo=lo, hi=hi, out=cache_path(base, dr), sig=_signature(base), look=dr or None)
    try:
        exe = _settings().blender_exe()
    except Exception as e:  # noqa: BLE001
        log("set geometry: no Blender (%s): set dressing not checked" % e)
        return False
    log("measuring set %s%s for the shot check (one time, ~10-30 s)..." % (base, " in look " + slug if slug else ""))
    r = subprocess.run([exe, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", json.dumps(job)],
                       capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode != 0 or not os.path.exists(job["out"]) or "SET_GEO_OK" not in r.stdout:
        err = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()][-5:]
        log("set geometry for %s%s FAILED: %s" % (base, " (look %s)" % slug if slug else "", " | ".join(err)))
        return False
    _LOADED.pop(_key(base, dr), None)
    return True


def get(name, log=print, build_missing=True, look=None):
    """Geo for a set (in a beat's look: its dressing keys get their own measurement), or None (no Blender, the
    build failed). Builds the cache when missing or out of date."""
    base = base_name(name)
    dr = look_dressing(base, look)[0] if look else {}
    key = _key(base, dr)
    if key in _LOADED:
        return _LOADED[key]
    if not fresh(base, dr) and not (build_missing and build(base, log, look=dr)):
        _LOADED[key] = None
        return None
    try:
        _LOADED[key] = Geo(cache_path(base, dr))
    except Exception as e:  # noqa: BLE001
        log("set geometry for %s unreadable (%s): set dressing not checked" % (key, e))
        _LOADED[key] = None
    return _LOADED[key]


# ------------------------------------------------------------------ Blender side: build the set, export triangles

def _see_through(m):
    if m is None or not m.node_tree:
        return False
    for n in m.node_tree.nodes:
        if n.type == "BSDF_TRANSPARENT":
            return True
        if n.type == "BSDF_PRINCIPLED":
            a = n.inputs.get("Alpha")
            if a is not None and not a.is_linked and a.default_value < 0.6:
                return True
            tw = n.inputs.get("Transmission Weight") or n.inputs.get("Transmission")
            if tw is not None and not tw.is_linked and tw.default_value > 0.5:
                return True
    return False


def _clean(nm):
    """Readable name: Roblox models (model_<id>) by their model.json name, Blender's .001 suffixes dropped."""
    import re
    nm = re.sub(r"\.\d{3}$", "", nm)
    m = re.fullmatch(r"model_(\d+)", nm)
    if m:
        mj = os.path.join(ROOT, "assets", "models", m.group(1), "model.json")
        try:
            nm = json.load(open(mj, encoding="utf8")).get("name") or nm
        except (OSError, ValueError):
            pass
    elif nm.startswith("prop_"):
        nm = nm[5:]
    return nm or "set piece"


def _blender_main():
    import numpy as np
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    sys.path.insert(0, os.path.join(B, "render"))
    import sets as bsets

    job = json.loads(sys.argv[sys.argv.index("--") + 1])
    lo = np.array(job["lo"], dtype=np.float64)
    hi = np.array(job["hi"], dtype=np.float64)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bsets.build(job["set"], scene, bsets.look_for(job["set"], job.get("look")))   # no finish(): haze adds nothing solid
    bpy.context.view_layer.update()

    groups, gid = [], {}
    for g in bsets.CUTAWAYS:
        k = len(groups)
        groups.append(dict(kind="cutaway", p=list(g["p"]), n=list(g["n"]), m=g["m"],
                           also=[[list(p), list(n)] for p, n in g.get("also", [])]))
        for o in g["objs"]:
            for oo in bsets._all_children(o):
                gid.setdefault(oo.name, k)
    for g in bsets.OCCLUDERS:
        k = len(groups)
        groups.append(dict(kind="occluder", lo=list(g["lo"]), hi=list(g["hi"])))
        for o in g["objs"]:
            for oo in bsets._all_children(o):
                gid.setdefault(oo.name, k)

    labels, label_of = [["", -1]], {}
    tris_all, lab_all = [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != "MESH":
            continue
        orig = ob.original
        holder = inst.parent.original if inst.is_instance and inst.parent else orig
        if orig.hide_render or holder.hide_render:
            continue
        root = holder
        while root.parent is not None:
            root = root.parent
        g = gid.get(orig.name, gid.get(holder.name, gid.get(root.name, -1)))
        key = (_clean(root.name), g)
        if key not in label_of:
            label_of[key] = len(labels)
            labels.append([key[0], g])
        try:
            me = ob.to_mesh()
        except RuntimeError:
            continue
        if me is None:
            continue
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        if nt:
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            tv = np.empty(nt * 3, dtype=np.int64)
            me.loop_triangles.foreach_get("vertices", tv)
            mi = np.empty(nt, dtype=np.int64)
            me.loop_triangles.foreach_get("material_index", mi)
            M = np.array(inst.matrix_world, dtype=np.float64)
            w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            clear = np.array([_see_through(s.material) for s in ob.material_slots] or [False])
            keep = ~clear[np.clip(mi, 0, len(clear) - 1)]
            t = w[tv.reshape(-1, 3)][keep]
            if len(t):
                tris_all.append(t)
                lab_all.append(np.full(len(t), label_of[key], dtype=np.int64))
        ob.to_mesh_clear()

    T = np.concatenate(tris_all) if tris_all else np.zeros((0, 3, 3))
    Lb = np.concatenate(lab_all) if lab_all else np.zeros(0, dtype=np.int64)

    def inside(T):
        return np.all((T.max(axis=1) >= lo) & (T.min(axis=1) <= hi), axis=1)

    ok = inside(T)
    T, Lb = T[ok], Lb[ok]
    while len(T):                                         # split big triangles (ground planes), drop the outside
        edge = np.max(np.linalg.norm(T - np.roll(T, 1, axis=1), axis=2), axis=1)
        big = edge > SPLIT
        if not big.any():
            break
        Tb, Lbb = T[big], Lb[big]
        a, b, c = Tb[:, 0], Tb[:, 1], Tb[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        sub = np.concatenate([np.stack(x, axis=1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
        sl = np.tile(Lbb, 4)
        ok = inside(sub)
        T, Lb = np.concatenate([T[~big], sub[ok]]), np.concatenate([Lb[~big], sl[ok]])
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    T, Lb = T[area > 1e-6], Lb[area > 1e-6]                # degenerate slivers never block anything
    meta = dict(labels=labels, groups=groups, sig=job["sig"], set=job["set"])
    tmp = job["out"] + ".tmp.npz"
    np.savez_compressed(tmp, tris=T.astype(np.float32), tlab=Lb.astype(np.int32), meta=np.array(json.dumps(meta)))
    os.replace(tmp, job["out"])
    print("SET_GEO_OK", job["set"], "triangles", len(T), "labels", len(labels) - 1, "groups", len(groups))


if IN_BLENDER:
    _blender_main()
elif __name__ == "__main__":
    argv, look = sys.argv[1:], None
    if "--look" in argv:
        i = argv.index("--look")
        sys.path.insert(0, os.path.join(B, "core"))
        import setlooks
        look = setlooks.parse(argv[i + 1])
        del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    bad = [n for n in args if not build(n, force="--force" in argv, look=look)]
    sys.exit(1 if bad else 0)
