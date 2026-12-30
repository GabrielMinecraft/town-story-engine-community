"""A set's dressing as a floor plan, for the dashboard's stage editor: horizontal sections through the measured
triangles (bounce/tools/set_geo.py), flattened to 2D segments the browser can draw and test against.

    python tools/stage_geo.py park
        -> {"set": "park", "measured": true, "slices": [...], "pieces": [{"name", "cut", "segs": [[x0,y0,x1,y1,z]]}]}
    python tools/stage_geo.py park --build      # allow the one-time Blender measure (~10-30 s) if it isn't cached

Why sections and not a silhouette: a set flattened whole is a solid blob (every floor and roof lands on top of the
space you are trying to put people in). A section at body height draws only what someone can walk into - bench backs,
railings, desks, walls - which is also exactly what the editor warns about, so the warnings always match the picture.
Each segment carries the height it was cut at, so a chest-height camera can be blocked by a wall and ignore a bench.

Run by tools/dashsrv/stage.py as a subprocess (like tools/beat_info.py), because set_geo needs numpy and the dashboard
itself stays standard-library only. Never builds unless asked: shot_check.py reads the cache with
build_missing=False too, so neither one quietly starts Blender.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "bounce")

SLICES = (1.0, 1.75, 2.5, 3.25, 4.0)   # studs above the floor: knee, thigh, chest, shoulder, over a low wall
GRID = 0.25                            # segment ends are rounded to this before de-duplicating
MAX_SEGS = 14000                       # a plan this busy is already unreadable; draw the nearest ones and say so


def _sections(geo):
    """Triangle x plane intersections at every slice height: (segments Nx4, the z each came from)."""
    import numpy as np
    v0, e1, e2 = geo.v0, geo.e1, geo.e2
    a, b, c = v0, v0 + e1, v0 + e2
    out, zs, labs = [], [], []
    for z in SLICES:
        za, zb, zc = a[:, 2] - z, b[:, 2] - z, c[:, 2] - z
        # a triangle meets the plane when its corners are not all on one side
        hit = ~((za > 0) & (zb > 0) & (zc > 0)) & ~((za < 0) & (zb < 0) & (zc < 0))
        if not hit.any():
            continue
        A, Bv, C = a[hit], b[hit], c[hit]
        ends = []
        for (p, q) in ((A, Bv), (Bv, C), (C, A)):
            dz = q[:, 2] - p[:, 2]
            with np.errstate(divide="ignore", invalid="ignore"):
                t = np.where(dz != 0, (z - p[:, 2]) / dz, np.nan)
            on = np.isfinite(t) & (t >= 0) & (t <= 1)
            pt = p[:, :2] + t[:, None] * (q[:, :2] - p[:, :2])
            ends.append(np.where(on[:, None], pt, np.nan))
        # each crossed triangle gives two crossing points: the first two that exist are the section segment
        E = np.stack(ends, axis=1)                       # (n, 3 edges, 2)
        ok = np.isfinite(E[:, :, 0])
        order = np.argsort(~ok, axis=1, kind="stable")   # existing crossings first
        E = np.take_along_axis(E, order[:, :, None], axis=1)
        good = ok.sum(axis=1) >= 2
        if not good.any():
            continue
        seg = np.concatenate([E[good, 0], E[good, 1]], axis=1)
        keep = np.linalg.norm(seg[:, 2:] - seg[:, :2], axis=1) > 1e-6
        out.append(seg[keep])
        zs.append(np.full(int(keep.sum()), z))
        labs.append(geo.tlab[hit][good][keep])
    if not out:
        return np.zeros((0, 4)), np.zeros(0), np.zeros(0, dtype=int)
    return np.concatenate(out), np.concatenate(zs), np.concatenate(labs)


def plan(name, build=False, log=lambda *_: None):
    sys.path[:0] = [os.path.join(B, "tools"), os.path.join(B, "core")]
    import set_geo
    import numpy as np
    if not build and not set_geo.fresh(name):
        return dict(set=name, measured=False,
                    why="this set has not been measured yet", can_build=True)
    geo = set_geo.get(name, log=log, build_missing=build)
    if geo is None:
        return dict(set=name, measured=False,
                    why="the set could not be measured (Blender is needed once per set)", can_build=False)
    seg, z, lab = _sections(geo)
    # a cutaway wall is hidden by the renderer whenever the camera is on its outside, so it is drawn but never
    # counted as blocking a shot; an actor still cannot stand in it
    kinds = {}
    for k, g in enumerate(geo.groups):
        kinds[k] = g.get("kind")
    pieces, total, cut_off = [], 0, False
    for li in np.unique(lab):
        m = lab == li
        s = np.round(seg[m] / GRID) * GRID
        zz = z[m]
        alive = np.linalg.norm(s[:, 2:] - s[:, :2], axis=1) > GRID / 2   # rounded away to a point: nothing to draw
        s, zz = s[alive], zz[alive]
        flip = (s[:, 0] > s[:, 2]) | ((s[:, 0] == s[:, 2]) & (s[:, 1] > s[:, 3]))   # one end order, so A-B == B-A
        s = np.where(flip[:, None], s[:, [2, 3, 0, 1]], s)
        key = np.unique(np.concatenate([s, zz[:, None]], axis=1), axis=0)
        if total + len(key) > MAX_SEGS:
            key = key[:max(0, MAX_SEGS - total)]
            cut_off = True
        if not len(key):
            continue
        total += len(key)
        gi = int(geo.label_group[int(li)])
        pieces.append(dict(name=geo.name(int(li)), cut=kinds.get(gi) == "cutaway",
                           segs=[[round(float(v), 2) for v in row] for row in key]))
        if cut_off:
            break
    xs = seg.reshape(-1, 2) if len(seg) else np.zeros((0, 2))
    return dict(set=name, measured=True, slices=list(SLICES), pieces=pieces, segments=total, truncated=cut_off,
                bounds=[round(float(xs[:, 0].min()), 1), round(float(xs[:, 1].min()), 1),
                        round(float(xs[:, 0].max()), 1), round(float(xs[:, 1].max()), 1)] if len(xs) else None)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__.strip())
        return 2
    build = "--build" in sys.argv
    try:
        print(json.dumps(plan(args[0], build=build, log=lambda *a: print(*a, file=sys.stderr))))
    except Exception as e:  # noqa: BLE001  (the dashboard shows this text to the user)
        print(json.dumps(dict(set=args[0], measured=False, why=str(e), can_build=False)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
