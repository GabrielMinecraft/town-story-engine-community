"""Per-shot camera checks for one built segment (no rendering). Added 2026-11-19 after the old-video review
(bounce/review/OLD_VIDEO_ISSUES.md items 12-18): these problems got through every earlier check.

    msgs = check(S)          # S = an anim.Scene built by story.build(i)

Flags, per shot (sampled just after the cut and at its middle):
  BACK    the posed face is turned more than 70 deg from the lens in plan view (Roblox faces are decals: side/back = no face)
  BLOCK   another character or a box prop sits between the lens and the subject's head
  INSIDE  the camera is inside a character or a box prop
  EDGE    the subject's head is cut off or pushed to the frame edge
  CUT     a lead's body hangs half out of the frame (the only subject, or in a group shot someone the beat's "do"
          lines are about: S.leads); a bystander or an extra only gets a warning, body_cuts(); seiussfy3's fork
  TINY    the subject fills less than 12 % of the frame height (TINY; a group shot isn't judged per person, so
          camera/shots.py frame() never pulls a group "wide" back past it)
  CLIP    bodies overlap a creature, or extras overlap cast/each other (the old check skipped extras)

Set dressing (2026-12-16, bounce/tools/set_geo.py; skipped when the set's geometry isn't measured yet):
  BLOCK / INSIDE  a set piece (tree, bench, bin, lamp, wall, hill, door...) is between the lens and the subject's
          head, or the camera is inside one (a solid-colour frame). Walls the renderer cuts away and free-standing
          props it hides for the shot (sets.cutaway / sets.occluder) are left out, like in the render.
  COVER   foreground set pieces hide much of a subject's body (a toy box, a bed side) or fill much of the frame
          (a giant bench back); pieces at the subject's own depth (a shop counter) are framing and don't count
Signs (2026-12-16; one video flopped with its counter off-camera):
  SIGN    a floating sign is never fully in frame, facing the lens, big enough to read and unblocked in any shot
          while it is up; or it is cut off by the frame edge in a shot that shows it
"""
import math

ASPECT = 9 / 16.0
TINY = 0.12              # TINY below this share of the frame height (camera/shots.py frame() keeps group wides above)


def _sub(a, b):
    return [a[k] - b[k] for k in range(3)]


def _dot(a, b):
    return sum(a[k] * b[k] for k in range(3))


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1e-9
    return [x / n for x in a]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _seg_box(p, q, lo, hi):
    """Parameter u in [0, 1] where segment p->q first enters the box, or None."""
    t0, t1 = 0.0, 1.0
    for k in range(3):
        d = q[k] - p[k]
        if abs(d) < 1e-9:
            if p[k] < lo[k] or p[k] > hi[k]:
                return None
            continue
        a, b = (lo[k] - p[k]) / d, (hi[k] - p[k]) / d
        if a > b:
            a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return None
    return t0


def _inside(p, lo, hi):
    return all(lo[k] < p[k] < hi[k] for k in range(3))


def _prop_at(p, t):
    """(x, y, z, yaw) of a prop at time t: follows its path keys [t, x, y, yaw(, z ...)] when it moves."""
    x, y, z = p["pos"]
    yaw = p.get("yaw", 0.0)
    ks = sorted(p.get("path") or [], key=lambda k: k[0])
    if not ks:
        return x, y, z, yaw
    val = lambda k: (k[1], k[2], k[4] if len(k) > 4 else z, k[3])
    if t <= ks[0][0]:
        return val(ks[0])
    for a, b in zip(ks, ks[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            return tuple(va + (vb - va) * u for va, vb in zip(val(a), val(b)))
    return val(ks[-1])


def _visible_prop(p, t):
    vis = True
    for tv, on in p.get("vis") or [[0.0, True]]:
        if t >= tv:
            vis = on
    return vis


def _prop_boxes(S, t):
    out = []
    for p in S.props:
        if p.get("kind") in ("box", "lib") and not p.get("ridden") and _visible_prop(p, t):
            x, y, z, yaw = _prop_at(p, t)
            sx, sy, sz = p["size"]
            ks = [k for k in sorted(p.get("path") or [], key=lambda k: k[0]) if len(k) > 6]
            if ks:                                     # path keys with a 7th value (scale, absolute, as the renderer
                prev = ([k for k in ks if k[0] <= t] or ks[:1])[-1]    # keys it): the prop grows / shrinks, so
                nxt = next((k for k in ks if k[0] > t), prev)          # its box does too (ypv6wbr4mt-a11y's fork)
                u = (t - prev[0]) / (nxt[0] - prev[0]) if nxt[0] > prev[0] else 0.0
                sc = (prev[6] + (nxt[6] - prev[6]) * max(0.0, min(1.0, u))) / float(p.get("scale") or 1.0)
                sx, sy, sz = sx * sc, sy * sc, sz * sc
            if abs(((yaw + 45) % 180) - 45) > 45:          # turned ~90 deg: swap the footprint
                sx, sy = sy, sx
            if sz < 0.3 or p.get("clear"):     # flat things on the floor (mud, paper) and see-through ones
                continue                       # (glass, bars: propinfo.CLEAR or prop "clear": true) never block
            out.append(((p.get("name") or "prop") + "@(%.0f,%.0f)" % (x, y), [x - sx / 2, y - sy / 2, z], [x + sx / 2, y + sy / 2, z + sz]))
    return out


def _creatures(S, t):
    """(name, lo, hi) for visible turkey/pigeon props at time t (plan_story.add_turkeys: vis + path keys)."""
    out = []
    for p in S.props:
        if p.get("kind") != "turkey":
            continue
        vis = True
        for tv, on in p.get("vis", [[0.0, True]]):
            if t >= tv:
                vis = on
        if not vis:
            continue
        ks = sorted(p.get("path") or [(0.0, p["pos"][0], p["pos"][1], 0.0, 0.0)], key=lambda k: k[0])
        cur = ks[0]
        for a, b in zip(ks, ks[1:]):
            if a[0] <= t <= b[0]:
                u = (t - a[0]) / max(1e-6, b[0] - a[0])
                cur = tuple(a[i] + (b[i] - a[i]) * u for i in range(5)) if len(a) > 4 else a
                break
            if t > b[0]:
                cur = b
        x, y = cur[1], cur[2]
        z = cur[4] if len(cur) > 4 else 0.0
        sc = p.get("scale", 1.0)
        h = (1.1 * sc, 1.1 * sc, 3.2 * sc)
        if str(p.get("style")).split(":")[0] == "pigeon":         # long and low (sets_school.pigeon): x +/-1.06, beak +2.1 .. tail -2.9
            yw = math.radians(cur[3] if len(cur) > 3 else p.get("yaw", 0.0))
            pts = [(lx * math.cos(yw) - ly * math.sin(yw), lx * math.sin(yw) + ly * math.cos(yw))
                   for lx in (-1.06, 1.06) for ly in (-2.9, 2.1)]
            lo = [x + min(q[0] for q in pts) * sc, y + min(q[1] for q in pts) * sc, z]
            hi = [x + max(q[0] for q in pts) * sc, y + max(q[1] for q in pts) * sc, z + 3.3 * sc]
            out.append(("pigeon", lo, hi, p.get("carrier")))
            continue
        if str(p.get("style", "")).startswith("present"):
            h = (1.3 * sc, 1.2 * sc, 3.0 * sc)
        if str(p.get("style", "")).startswith("bunny"):     # render/creatures.py bunny, to the ear tips: sitting 3.3
            stand = "stand" in str(p.get("style")).split(":")   # long x 2 wide x 4.6, stand 2 x 2 x 5.7 (no yaw here:
            h = (1.0 * sc, 1.0 * sc, 5.7 * sc) if stand else (1.65 * sc, 1.65 * sc, 4.6 * sc)   # the long side both ways)
        if str(p.get("style", "")).startswith("giant"):      # body only: toes and fists are meant to be touched
            h = (2.2 * sc, 1.2 * sc, 8.8 * sc)
        st = str(p.get("style", ""))
        if st.startswith("board"):                         # a lying board is low and long, an upright
            low = any(k in st.split(":") for k in ("flat", "skate", "keys"))   # one thin and tall
            along_x = abs(math.sin(math.radians(cur[3] if len(cur) > 3 else 0.0))) > 0.7   # long side's direction
            if low:
                h = (1.4 * sc, 0.55 * sc, 0.6 * sc) if along_x else (0.55 * sc, 1.4 * sc, 0.6 * sc)
            else:
                h = (0.7 * sc, 0.4 * sc, 3.7 * sc)
        out.append((p.get("style", "turkey"), [x - h[0], y - h[1], z], [x + h[0], y + h[1], z + h[2]],
                    p.get("carrier")))
    return out


COVER_BODY = 0.35        # foreground set pieces may hide at most this much of a subject's on-screen body
COVER_FRAME = 0.4        # ... or fill this much of the frame (calibrated on three finished videos)
SIGN_MIN = 0.025         # sign letters must be at least this fraction of the frame height (~48 px of 1920)
SIGN_EDGE_ON = 60        # deg: past this the sign is seen from its thin edge (or its back)


def _bounds(a, t, **kw):
    """Actor.bounds() drawn at the actor's plan "scales" size: the renderer scales the rig from the feet, but
    bounds() ignores a plan "scales" (an actor at 0.8 read 20% too tall). A recipe "scale"
    bounds() already applies: b["scaled"]."""
    b = a.bounds(t, **kw)
    sc = getattr(a, "scale", 1.0) or 1.0
    if b.get("scaled") or abs(sc - 1.0) < 1e-6:
        return b
    o = a.world(t)["loc"]
    f = lambda q: tuple(o[i] + (q[i] - o[i]) * sc for i in range(3))   # noqa: E731
    return dict(min=f(b["min"]), max=f(b["max"]), head=f(b["head"]), top=o[2] + (b["top"] - o[2]) * sc)


def _geo(S):
    """The set's measured geometry (set_geo) in the beat's own look (a look's v2 / overgrown dressing is measured on
    its own), or None. Never builds here: make_video.py check builds first."""
    try:
        import set_geo
        name = getattr(S, "set", None) or "baseplate"
        g = set_geo.get(name, log=lambda *_: None, build_missing=False, look=getattr(S, "look", None))
        # a look not measured yet (a scripted story check didn't build): the set's own pieces are better than none
        return g if g is not None else set_geo.get(name, log=lambda *_: None, build_missing=False)
    except Exception:  # noqa: BLE001  (no numpy / unreadable cache: the other checks still run)
        return None


def _occ_hidden(geo, cam, t0, t1, fps=24):
    """Occluder groups the renderer hides for this shot (sets.precompute_shot_hides: any frame of the cut whose
    camera -> target line, stopped 1.2 short of the target, crosses the group's box)."""
    out = set()
    occ = geo.occluders()
    if not occ:
        return out
    n = max(1, int(round((t1 - t0) * fps)))
    for j in range(n):
        s = cam.sample(t0 + j / fps)
        p, tg = s["pos"], s.get("target")
        if tg is None:
            continue
        d = _norm(_sub(tg, p))
        end = [tg[k] - d[k] * 1.2 for k in range(3)]
        for k, lo, hi in occ:
            if k not in out and _seg_box(p, end, lo, hi) is not None:
                out.add(k)
    return out


def _view(cam, t):
    s = cam.sample(t)
    p, tgt, fov = list(s["pos"]), list(s["target"]), s["fov"]
    fwd = _norm(_sub(tgt, p))
    right = _norm(_cross(fwd, [0, 0, 1]))
    up = _cross(right, fwd)
    return p, fwd, right, up, math.tan(math.radians(fov) / 2)


def _project(pt, view):
    """-> (depth, x, y) with x, y in -0.5..0.5 of the frame (None when behind the camera)."""
    p, fwd, right, up, th = view
    rel = _sub(pt, p)
    d = _dot(rel, fwd)
    if d <= 0.1:
        return None
    return d, _dot(rel, right) / (d * th * ASPECT) / 2, _dot(rel, up) / (d * th) / 2


def _fg_hits(geo, act, view, X, Y, depth, near):
    """Rays through frame points (X, Y in -0.5..0.5): (hit mask, labels) for upright set surfaces nearer than
    near * depth along the view axis. Floors, ceilings and table tops don't count (they frame a shot)."""
    import numpy as np
    p, fwd, right, up, th = view
    dirs = (np.array(fwd)[None, :] + np.outer(X * 2 * th * ASPECT, right) + np.outer(Y * 2 * th, up))
    norms = np.linalg.norm(dirs, axis=1)
    dist, labs, nz = geo.first_hits(p, dirs / norms[:, None], near * depth * norms, act)
    return np.isfinite(dist) & (nz < 0.8), labs


def _cover(geo, act, cam, t, subs):
    """Foreground set dressing -> [(fraction, set piece, what, key)]: COVER_BODY of a subject's on-screen body hidden by
    something in the nearer 70% of the way to them (a toy box, a bed side), or COVER_FRAME of the whole frame
    filled by something in the nearer half (a giant bench back, a solid-colour frame). Pieces at the subject's own
    depth (a shop counter, the house under someone on the roof) are framing, not cover."""
    import numpy as np
    view = _view(cam, t)
    out, depth = [], None
    for a in subs:
        b = _bounds(a, t)
        ph = _project(list(b["head"]), view)
        if ph is None or ph[0] < 1.5:
            continue
        depth = ph[0] if depth is None else min(depth, ph[0])
        corners = [_project([b[kx][0], b[ky][1], b[kz][2]], view) for kx in ("min", "max") for ky in ("min", "max")
                   for kz in ("min", "max")]
        corners = [c for c in corners if c is not None]
        if not corners:
            continue
        x0, x1 = max(-0.48, min(c[1] for c in corners)), min(0.48, max(c[1] for c in corners))
        y0, y1 = max(-0.48, min(c[2] for c in corners)), min(0.48, max(c[2] for c in corners))
        if x1 - x0 < 0.02 or y1 - y0 < 0.02:
            continue
        X, Y = [v.ravel() for v in np.meshgrid(np.linspace(x0, x1, 5), np.linspace(y0, y1, 8))]
        hit, labs = _fg_hits(geo, act, view, X, Y, ph[0], 0.7)
        if hit.any() and hit.mean() >= COVER_BODY:
            names = [geo.name(lb) for lb in labs[hit]]
            out.append((float(hit.mean()), max(set(names), key=names.count), "hides %d%% of %s's body" % (
                round(hit.mean() * 100), a.name), a.name))
    if depth is not None:
        X, Y = [v.ravel() for v in np.meshgrid(np.linspace(-0.44, 0.44, 7), np.linspace(-0.46, 0.46, 12))]
        hit, labs = _fg_hits(geo, act, view, X, Y, depth, 0.5)
        if hit.any() and hit.mean() >= COVER_FRAME:
            names = [geo.name(lb) for lb in labs[hit]]
            out.append((float(hit.mean()), max(set(names), key=names.count),
                        "fills %d%% of the frame in the foreground" % round(hit.mean() * 100), ""))
    return out


def _sign_at(sg, t):
    x, y, z = sg["pos"]
    for (tt, px, py, pz) in sg.get("ride") or ():
        if tt > t:
            break
        x, y, z = px, py, pz
    return [x, y, z]


def _sign_view(S, sg, cam, t, geo, act):
    """-> (problem or None, cut off by the frame edge?) for one sign seen from cam at time t."""
    view = _view(cam, t)
    p = view[0]
    c = _sign_at(sg, t)
    sz = sg.get("size", 1.0)
    w = 0.6 * len(str(sg.get("text") or "")) * sz       # the lettering, measured on rendered frames (the
    h = 0.85 * sz                                       # panel is wider): a cropped rim is fine, cropped letters not
    if sg.get("hearts") is not None:                    # a heart meter: the hearts are the lettering
        w, h = 1.55 * (sg["hearts"] + (sg.get("empty") or 0)) * sz, 1.25 * sz
    yaw = math.radians(sg.get("yaw", 0.0))
    ax = [math.cos(yaw), math.sin(yaw), 0.0]
    pc = _project(c, view)
    if pc is None:
        return "behind the camera", False
    corners = [_project([c[0] + sx * ax[0] * w / 2, c[1] + sx * ax[1] * w / 2, c[2] + sz_ * h / 2], view)
               for sx in (-1, 1) for sz_ in (-1, 1)]
    centre_in = abs(pc[1]) < 0.5 and abs(pc[2]) < 0.5
    all_in = all(q is not None and abs(q[1]) <= 0.5 and abs(q[2]) <= 0.5 for q in corners)
    if not all_in:
        return ("cut off by the frame edge" if centre_in else "out of frame"), centre_in
    nrm = [-math.sin(yaw), math.cos(yaw)]
    v = _norm([p[0] - c[0], p[1] - c[1], 0.0])
    ang = math.degrees(math.acos(max(-1.0, min(1.0, nrm[0] * v[0] + nrm[1] * v[1]))))
    if ang > SIGN_EDGE_ON:
        return "turned %d deg from the lens (set its \"yaw\" to the camera's az)" % ang, False
    frac = h / (pc[0] * 2 * view[4])
    if frac < SIGN_MIN:
        return "letters too small to read (%.1f%% of the frame height)" % (frac * 100), False
    for o in S.actors:
        if not o.visible_at(t):
            continue
        ob = _bounds(o, t, hair=0.0)
        u = _seg_box(p, c, [v_ + 0.15 for v_ in ob["min"]], [v_ - 0.15 for v_ in ob["max"]])
        if u is not None and 0.02 < u < 0.9:
            return "blocked by %s" % o.name, False
    if geo is not None:
        d = _sub(c, p)
        L = math.sqrt(_dot(d, d))
        if L > 1.0:
            u_ = _norm(d)
            hit = geo.first_hit(p, [c[k] - u_[k] * 0.6 for k in range(3)], act)
            if hit:
                return "blocked by the set's %s" % geo.name(hit[1]), False
    return None, False


def _sign_problems(S, cuts, geo, hidden):
    msgs = []
    for sg in [q for q in S.props if q.get("kind") == "sign"]:
        vis = sorted(sg.get("vis") or [[0.0, True]], key=lambda v: v[0])
        windows, on_at = [], None                            # the times the sign is up (after its pop-in)
        for tv, on in vis + [[S.duration, False]]:
            if on and on_at is None:
                on_at = max(tv, sg.get("show", 0.0) + 0.22)
            elif not on and on_at is not None:
                if tv - on_at > 0.05:
                    windows.append((on_at, tv))
                on_at = None
        if sum(w1 - w0 for w0, w1 in windows) < 0.4:      # a flash (a counter ticking 1-2-3): judged by the last
            continue
        txt = str(sg.get("text") or ("<3 " * (sg.get("hearts") or 0)).strip() or "?")
        good, why, crops = False, {}, []
        for k, (t0, cam) in enumerate(cuts):
            t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
            for w0, w1 in windows:
                a, b = max(t0, w0), min(t1, w1)
                if b - a < 0.12:
                    continue
                cropped = False
                for t in (a + 0.04, (a + b) / 2, b - 0.04):
                    act = geo.active(cam.sample(t)["pos"], hidden.get(k, ())) if geo is not None else None
                    prob, crop = _sign_view(S, sg, cam, t, geo, act)
                    if prob is None:
                        good = True
                    else:
                        why[prob.split(" (")[0]] = prob
                    cropped = cropped or crop
                if cropped:
                    crops.append("shot %.1f-%.1fs SIGN: \"%s\" has letters cut off by the frame edge (keep \"over\" "
                                 "signs <= 0.55, shorten the text, frame it wider, or \"screen\": true)" % (t0, t1, txt))
        if not good:
            msgs.append("SIGN: \"%s\" is never fully on screen, facing the lens and readable while it is up (%s): "
                        "add a shot that frames it, or make it a screen sign (\"screen\": true)"
                        % (txt, "; ".join(sorted(why.values())[:3]) or "no shot"))
        msgs += crops
    return msgs


def _shot_problems(S, t, cam, subj, others, geo=None, act=None):
    s = cam.sample(t)
    p, tgt, fov = list(s["pos"]), list(s["target"]), s["fov"]
    b = _bounds(subj, t)
    head = list(b["head"])
    out = []
    fwd = _norm(_sub(tgt, p))
    right = _norm(_cross(fwd, [0, 0, 1]))
    up = _cross(right, fwd)
    rel = _sub(head, p)
    depth = _dot(rel, fwd)
    th = math.tan(math.radians(fov) / 2)
    if b["top"] < 0.3:                           # gone under the floor on purpose (swallowed): nothing to judge, not
        return out                               # even EDGE (kietsmall161203-arch's fork)
    if depth <= 0.1:
        return ["EDGE: %s is behind the camera" % subj.name]
    yv = _dot(rel, up) / (depth * th) / 2            # -0.5..0.5 of frame height
    xv = _dot(rel, right) / (depth * th * ASPECT) / 2
    if abs(yv) > 0.47 or abs(xv) > 0.47:
        out.append("EDGE: %s's head is out of frame" % subj.name)
    elif abs(xv) > 0.36:
        out.append("EDGE: %s's head is at the frame edge" % subj.name)
    zlo = max(b["min"][2], 0.0)
    span = b["top"] - zlo
    lying = (b["max"][2] - b["min"][2]) < 3.0 and b["min"][2] > -0.3
    frac = span / (depth * 2 * th)
    if b["top"] < 0.3:                       # gone under the floor on purpose: nothing to judge
        return out
    if frac < TINY and not lying:
        out.append("TINY: %s fills %d%% of the frame height" % (subj.name, round(frac * 100)))
    if not lying:
        fx, fy, _fz = subj.head_forward(t)        # the rendered head, not the feet: point/look can turn it away
        if math.hypot(fx, fy) > 1e-6:
            f = _norm([fx, fy, 0.0])              # keep BACK's existing horizontal camera angle and threshold
        else:                                   # head pointing straight up/down has no defined horizontal facing
            yaw = subj.world(t)["yaw"]
            f = [-math.sin(yaw), math.cos(yaw)]   # preserve the previous check for this degenerate case
            if math.cos(math.radians(subj.sample(t).get("torso.pitch", 0.0))) < 0:
                f = [-f[0], -f[1]]
        v = _norm([p[0] - head[0], p[1] - head[1], 0.0])
        ang = math.degrees(math.acos(max(-1, min(1, f[0] * v[0] + f[1] * v[1]))))
        if ang > 70:                      # 70+ deg: a profile of a Roblox head reads as the back of it
            out.append("BACK: %s faces %d deg away from the lens (side/back of the head)" % (subj.name, ang))
    for o in others:
        if not o.visible_at(t):
            continue
        ob = _bounds(o, t, hair=0.0)
        lo, hi = [v + 0.15 for v in ob["min"]], [v - 0.15 for v in ob["max"]]
        if _inside(p, lo, hi):
            out.append("INSIDE: the camera is inside %s" % o.name)
            continue
        u = _seg_box(p, head, lo, hi)
        touching = any(c0 <= t <= c1 and {o.name, subj.name} == set(pair)        # hugging / drawing on / carrying:
                       for (pair, c0, c1) in getattr(S, "contacts", []))           # an overlap is the point
        if u is not None and 0.02 < u < 0.9 and not touching:
            out.append("BLOCK: %s stands between the lens and %s" % (o.name, subj.name))
    for name, lo, hi in _prop_boxes(S, t):
        if _inside(p, lo, hi):
            out.append("INSIDE: the camera is inside %s" % name)
        else:
            u = _seg_box(p, head, lo, hi)
            if u is not None and 0.02 < u < 0.9:
                out.append("BLOCK: %s is between the lens and %s" % (name, subj.name))
    if geo is not None and act is not None:
        d = _sub(head, p)
        L = math.sqrt(_dot(d, d))
        if L > 1.4:                          # stop short of the head: people stand in doorways, against walls, on seats
            u_ = _norm(d)
            hit = geo.first_hit(p, [head[k] - u_[k] * 0.8 for k in range(3)], act)
            if hit:
                dist, lab = hit
                if dist < 1.5:
                    out.append("INSIDE: the camera is in or right against the set's %s (a solid-colour frame)"
                               % geo.name(lab))
                else:
                    out.append("BLOCK: the set's %s is between the lens and %s (%.1f studs from the camera)"
                               % (geo.name(lab), subj.name, dist))
    return out


def blocked(S, cam, t0, t1, kinds=("BLOCK", "INSIDE", "EDGE: %s's head is out")):
    """True when `check` would report one of `kinds` for this shot (cam from t0 to t1) on any of its subjects: the
    same test, so the automatic camera never picks a shot that check then fails (plan_story._auto_shots; idea from
    Taher640's fork). Samples the start and the middle, like check."""
    info = getattr(cam, "info", None) or {}
    subs = [a for a in info.get("subjects", []) if a.visible_at(t0 + 0.05)]
    if not subs:
        return False
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    geo = _geo(S)
    hidden = _occ_hidden(geo, cam, t0, t1) if geo is not None else set()
    for t in (min(t1 - 0.02, t0 + 0.15), (t0 + t1) / 2):
        act = geo.active(cam.sample(t)["pos"], hidden) if geo is not None else None
        for subj in subs:
            others = [a for a in cast if a is not subj and a is not info.get("fg")]
            for m in _shot_problems(S, t, cam, subj, others, geo, act):
                if m.startswith(tuple(k % subj.name if "%s" in k else k for k in kinds)):
                    return True
    return False


OFFSETS = (0, 40, -40, 80, -80)      # degrees round from the planned az, in the order the angle search tries them
STRICT = ("BLOCK", "INSIDE", "EDGE: %s's head is out", "BACK")   # the search's first pass; the second drops BACK
PASSES = (STRICT, STRICT[:3])         # (a profile beats a blocked face)


def angle_search(try_angle, offsets=OFFSETS, passes=PASSES):
    """The angle search: for each pass in order, each azimuth offset in order, try_angle(daz, pass) -> a result or
    None (it undoes its own try). -> (the first result, its daz), or (None, None) when every angle fails. The
    automatic shots (plan_story._auto_shots: kinds of blocked() as passes) and the angles fixer (plan_angles.py: its
    own tests) both use it. Idea from Taher640's fork."""
    for pas in passes:
        for daz in offsets:
            r = try_angle(daz, pas)
            if r is not None:
                return r, daz
    return None, None


def cam_view(cam, t):
    """(az, el, frame size, target) of a camera at t: degrees round and up from the target, and the frame's height at
    the target (distance x field of view), so a zoom counts like a dolly."""
    v = cam.sample(t)
    (px, py, pz), tg = v["pos"], v["target"]
    dx, dy, dz = px - tg[0], py - tg[1], pz - tg[2]
    d = max(1e-6, (dx * dx + dy * dy + dz * dz) ** 0.5)
    az = math.degrees(math.atan2(-dx, dy))
    el = math.degrees(math.asin(max(-1.0, min(1.0, dz / d))))
    return az, el, 2 * d * math.tan(math.radians(v["fov"]) / 2), tg


def same_angle(a, b):
    """Two views close enough that a cut between them reads as a jump cut: under 20 degrees round, 10 up or down,
    25 % closer or further, the same spot (2 studs). None if they're the same view (a beat carrying one shot on), else
    a short description. Camera rule from blackkingdom204-eng's fork: never the same angle twice in a row."""
    daz = abs((a[0] - b[0] + 180.0) % 360.0 - 180.0)
    de = abs(a[1] - b[1])
    dr = max(a[2], b[2]) / max(1e-6, min(a[2], b[2]))
    dt = sum((p - q) ** 2 for p, q in zip(a[3], b[3])) ** 0.5
    if daz < 1.0 and de < 1.0 and dr < 1.03 and dt < 0.3:
        return None
    if daz < 20.0 and de < 10.0 and dr < 1.25 and dt < 2.0:
        return "%.0f deg round, %.0f up/down, %.0f%% closer/further" % (daz, de, (dr - 1) * 100)
    return None


def angle_repeats(S):
    """Warnings for cuts inside a beat to (nearly) the same angle: alternate the side, height or size."""
    cuts = sorted(S.cuts, key=lambda c: c[0])
    out = []
    for (t0, c0), (t1, c1) in zip(cuts, cuts[1:]):
        why = same_angle(cam_view(c0, max(t0, t1 - 0.05)), cam_view(c1, t1 + 0.05))
        if why:
            out.append("cut at %.2fs goes to nearly the same angle (%s): change the side, height or size" % (t1, why))
    return out


def lead_in_shot(S, subj, subs):
    """Is subj a lead of this shot, whose body must stay in the frame? The only subject of a shot, or in a group shot
    one of the beat's leads (S.leads, plan_story.build_beat: whoever a "do" line is about or aimed at). Extras never
    are."""
    if getattr(subj, "extra", False):
        return False
    return len(subs) == 1 or subj.name in (getattr(S, "leads", None) or ())


def body_cuts(S, leads=False):
    """A subject whose body centre sits past 38 % from the middle of the frame, so half the body hangs out of it, in
    group shots too, where EDGE only judges the group. Sampled like check. The CUT rule from seiussfy3's fork.
    leads=False: the warnings, for bystanders in a group shot and extras (old videos frame them tight on purpose);
    leads=True: the problems, for the shot's leads (lead_in_shot), which check() reports (idea still #100: a kid
    cut off at the left edge)."""
    out, seen = [], set()
    cuts = sorted(S.cuts, key=lambda c: c[0])
    for k, (t0, cam) in enumerate(cuts):
        t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
        info = getattr(cam, "info", None) or {}
        subs = [a for a in info.get("subjects", []) if a.visible_at(t0 + 0.05)]
        for subj in [a for a in subs if lead_in_shot(S, a, subs) == leads]:
            for t in (min(t1 - 0.02, t0 + 0.15), (t0 + t1) / 2):
                s = cam.sample(t)
                p, fov = list(s["pos"]), s["fov"]
                fwd = _norm(_sub(list(s["target"]), p))
                right = _norm(_cross(fwd, [0, 0, 1]))
                b = _bounds(subj, t)
                if b["top"] < 0.3:
                    continue
                rel = _sub([(b["min"][q] + b["max"][q]) / 2 for q in range(3)], p)
                d = _dot(rel, fwd)
                if d <= 0.1:
                    continue
                xm = _dot(rel, right) / (d * math.tan(math.radians(fov) / 2) * ASPECT) / 2
                if abs(xm) > 0.38 and (k, subj.name) not in seen:
                    seen.add((k, subj.name))
                    out.append("shot %.1f-%.1fs CUT: %s's body is half out of the frame (its middle at %d%% of the "
                               "width): frame wider, or move them in" % (t0, t1, subj.name, round((xm + 0.5) * 100)))
    return out


LINE_BODY = 1.0          # studs: half a body's width (the shoulders), as the lens sees someone in front
LINE_HEAD = 0.6          # studs: half a head's width, the subject's, at its own depth
LINE_MIN = 1.5           # studs: never less than plan_story._blocked's radius, which turns a hand-written shot away


def line_hits(cam, t, subs, others, contacts=()):
    """Who in `others` stands in line between cam and a subject's head at t: on the ground plane, at the front one's
    depth, off the line by less than LINE_BODY + LINE_HEAD scaled to that depth + 0.2 (their body covers the head in
    the picture or nearly does; at least LINE_MIN), and tall enough to reach the line (a high camera sees over someone
    small). People meant to touch (contacts) are left out. -> [dict(t, front, back, off, clear, u, n)]: off = signed
    studs from the line (+ = toward n, the line's left on the ground), clear = how far off it they'd need to be."""
    out = []
    p = list(cam.sample(t)["pos"])
    for subj in subs:
        hb = _bounds(subj, t)
        if hb["top"] < 0.3:
            continue
        head = hb["head"]
        dx, dy = head[0] - p[0], head[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1.0:
            continue
        n = (-dy / L, dx / L)
        for o in others:
            if o is subj or not o.visible_at(t):
                continue
            if any(c0 <= t <= c1 and {o.name, subj.name} == set(pair) for (pair, c0, c1) in contacts):
                continue
            ob = _bounds(o, t, hair=0.0)
            ox, oy = (ob["min"][0] + ob["max"][0]) / 2, (ob["min"][1] + ob["max"][1]) / 2
            u = ((ox - p[0]) * dx + (oy - p[1]) * dy) / (L * L)
            if not 0.05 < u < 0.95:
                continue
            if ob["max"][2] < p[2] + u * (head[2] - p[2]) - 0.6:
                continue                                 # the lens looks over them
            off = (ox - p[0]) * n[0] + (oy - p[1]) * n[1]
            clear = max(LINE_MIN, LINE_BODY + LINE_HEAD * u + 0.2)
            if abs(off) < clear:
                out.append(dict(t=t, front=o.name, back=subj.name, off=off, clear=clear, u=u, n=n))
    return out


def lined_up(S):
    """People lined up with a shot's camera (staging-issues: "two people at the same x (or y) are collinearity traps:
    most BLOCK reports trace back to that"), shot by shot, sampled like check, every cast member against every
    subject (an over-the-shoulder's shoulder left out). Two kinds:
      "line"   in the shot as it is (line_hits): a face covered, or nearly;
      "turned" a hand-written shot plan_story turned off its "az" because someone stood in line from the planned
               angle (cam.info["turned"]: the hits from that angle and how far it turned): the angle you chose
               isn't the one drawn.
    Not counted as problems (BLOCK is the problem); `check` lists them, plan_nudge.py moves the marks.
    -> [dict(kind, k, t0, t1, t, front, back, off, clear, u, n[, turn])]"""
    S.prepare()
    out, seen = [], set()
    cuts = sorted(S.cuts, key=lambda c: c[0])
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    for k, (t0, cam) in enumerate(cuts):
        t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
        info = getattr(cam, "info", None) or {}
        turned = info.get("turned") or {}
        hits = [dict(h, kind="turned", turn=turned["az"]) for h in turned.get("hits", [])]
        subs = [a for a in info.get("subjects", []) if a.visible_at(t0 + 0.05)]
        others = [a for a in cast if a is not info.get("fg")]
        for t in (min(t1 - 0.02, t0 + 0.15), (t0 + t1) / 2):
            hits += [dict(h, kind="line") for h in line_hits(cam, t, subs, others, getattr(S, "contacts", []))]
        for h in hits:
            if (k, h["front"], h["back"]) not in seen:
                seen.add((k, h["front"], h["back"]))
                out.append(dict(h, k=k, t0=t0, t1=t1))
    return out


def check(S, fps=12):
    S.prepare()
    msgs = []
    cuts = sorted(S.cuts, key=lambda c: c[0])
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    geo = _geo(S)
    hidden = {}                                 # cut index -> occluder groups the renderer hides for that shot
    for k, (t0, cam) in enumerate(cuts):
        t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
        if geo is not None:
            hidden[k] = _occ_hidden(geo, cam, t0, t1)
        info = getattr(cam, "info", None) or {}
        subs = [a for a in info.get("subjects", []) if a.visible_at(t0 + 0.05)]
        if not subs:
            continue
        seen = set()
        acts = {}
        covers = {}
        for t in (min(t1 - 0.02, t0 + 0.15), (t0 + t1) / 2):
            if geo is not None:
                acts[t] = geo.active(cam.sample(t)["pos"], hidden[k])
                for fr, nm, what, key in _cover(geo, acts[t], cam, t, subs):   # worst per subject / frame
                    if fr > covers.get(key, (0.0,))[0]:
                        covers[key] = (fr, nm, what)
        for fr, nm, what in covers.values():
            msgs.append("shot %.1f-%.1fs COVER: the set's %s %s" % (t0, t1, nm, what))
        for subj in subs:                       # every subject of a group shot must read (face, not blocked)
            others = [a for a in cast if a is not subj and a is not info.get("fg")]   # ots: the shoulder is meant
            for t in (min(t1 - 0.02, t0 + 0.15), (t0 + t1) / 2):
                for m in _shot_problems(S, t, cam, subj, others, geo, acts.get(t)):
                    if len(subs) > 1 and m.startswith(("TINY", "EDGE: %s's head is at" % subj.name)):
                        continue                # group shots: size/edge judged on the group, not each member
                    key = (m.split(":")[0], subj.name, m.split(" ")[1])
                    if key not in seen:
                        seen.add(key)
                        msgs.append("shot %.1f-%.1fs %s" % (t0, t1, m))
    msgs += body_cuts(S, leads=True)            # a lead half out of the frame (bystanders and extras: a warning)
    # every named prop must be seen: centre in frame, big enough, in at least one shot (the line names it)
    seen_ok, missing = set(), []
    for pr in S.props:
        if pr.get("kind") not in ("lib", "box") or not pr.get("said"):   # only props this beat's line names
            continue
        (x, y, z), (sx, sy, sz) = pr["pos"], pr["size"]
        c = [x, y, z + sz / 2]
        if pr.get("path"):                                 # moving prop: judged where it is during each shot
            c = None
        best = 0.0
        for k, (t0, cam) in enumerate(cuts):
            t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
            for t in (t0 + 0.1, (t0 + t1) / 2):
                if pr.get("path"):
                    px_, py_, pz_, _ = _prop_at(pr, t)
                    c = [px_, py_, pz_ + sz / 2]
                smp = cam.sample(t)
                p, tgt, fov = smp["pos"], smp["target"], smp["fov"]
                fwd = _norm(_sub(tgt, p))
                right = _norm(_cross(fwd, [0, 0, 1]))
                up = _cross(right, fwd)
                rel = _sub(c, p)
                d = _dot(rel, fwd)
                if d <= 0.2:
                    continue
                th = math.tan(math.radians(fov) / 2)
                yv = _dot(rel, up) / (d * th) / 2
                xv = _dot(rel, right) / (d * th * ASPECT) / 2
                if abs(yv) < 0.38 and abs(xv) < 0.38:
                    best = max(best, max(sx, sy, sz) / (d * 2 * th))
        if best >= 0.07:
            seen_ok.add(pr["name"])
        elif pr["name"] not in missing:
            missing.append(pr["name"])
    for nm in missing:
        if nm not in seen_ok:
            msgs.append("PROP: %s is never clearly in frame (the line names it): add a shot on \"prop:%s\"" % (nm, nm))
    msgs += _sign_problems(S, cuts, geo, hidden)
    # collisions the old check skipped: extras, and anyone vs creatures
    ext = {q.name for q in S.actors if getattr(q, "extra", False)}
    crowd = []
    for (t, a, b, ov) in S.collisions(skip_extras=False):
        if a in ext and b in ext:
            crowd.append((ov, a, b, t))
        elif a in ext or b in ext:
            msgs.append("CLIP: %s + %s overlap at %.2fs (%.2f studs)" % (a, b, t, ov))
    if crowd:                                   # one line per segment: the crowd is packed too tight
        ov, a, b, t = max(crowd)
        msgs.append("CLIP: %d pairs of extras/crowd members pass through each other (worst %s + %s, %.2f studs "
                    "at %.2fs): spread the crowd" % (len(crowd), a, b, ov, t))
    n = int(round(S.duration * fps))
    worst = {}
    for i in range(n):
        t = i / fps
        crs = _creatures(S, t)
        if not crs:
            continue
        for a in S.actors:
            if not a.visible_at(t):
                continue
            bb = _bounds(a, t, hair=0.0)
            lo, hi = [v + 0.35 for v in bb["min"]], [v - 0.35 for v in bb["max"]]
            for name, clo, chi, carrier in crs:
                if carrier == a.name or (isinstance(carrier, (list, tuple)) and a.name in carrier):
                    continue                             # carried by / meant to touch this actor ("touch": [names])
                ov = min(min(hi[q], chi[q]) - max(lo[q], clo[q]) for q in range(3))
                if ov > 0.25 and ov > worst.get((a.name, name), (0, 0))[1]:
                    worst[(a.name, name)] = (t, ov)
    for (a, c), (t, ov) in worst.items():
        msgs.append("CLIP: %s overlaps a %s at %.2fs (%.2f studs)" % (a, c, t, ov))
    return msgs


# ------------------------------------------------------------------ tests (no Blender: the plain baseplate)
def test_clip(beats, cast=("leo", "mia", "gus")):
    """A throwaway clip folder (zz_*, never logged) with plan.json and a plain timings.json (2.6 words a second), for
    tests that build beats with plan_story. The caller deletes it."""
    import json
    import tempfile
    d = tempfile.mkdtemp(prefix="zz_shotcheck_")
    beats = [dict({"text": "one two three four five six", "set": "baseplate", "life": [0, 0]}, **b) for b in beats]
    words = [w for b in beats for w in b["text"].split()]
    with open(d + "/plan.json", "w", encoding="utf8") as f:
        json.dump({"cast": {c: "red" for c in cast}, "beats": beats}, f)
    with open(d + "/timings.json", "w", encoding="utf8") as f:
        json.dump({"words": words, "times": [[k / 2.6, (k + 1) / 2.6] for k in range(len(words))],
                   "duration": len(words) / 2.6 + 0.5}, f)
    return d


def _scene(beat):
    import os
    import shutil
    import plan_story as PS
    d = test_clip([beat])
    try:
        os.environ["SEG"] = "0"
        S = PS.build_beat(PS.Plan(d), 0)
        S.prepare()
        return S
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest():
    """python bounce/tools/shot_check.py --check: posed face direction, the CUT rule (a lead fails, a bystander or
    an extra warns), people lined up with the camera, and a group "wide" kept above TINY."""
    pointer_facing_selftest()
    # CUT: two people 8 studs apart in a group shot that spans the frame; leo acts, mia only stands there
    pair = {"place": {"leo": [-4, 0, 0], "mia": [4, 0, 0]}, "do": [{"who": "leo", "do": "wave", "at": "w1"}],
            "shots": [{"at": 0, "on": ["leo", "mia"], "size": "medium", "width": 1.3}]}   # middles at ~40 %
    S = _scene(pair)
    probs, warns = check(S), body_cuts(S)
    assert any(" CUT: leo" in m for m in probs), probs
    assert not any(" CUT: mia" in m for m in probs) and any(" CUT: mia" in m for m in warns), (probs, warns)
    assert not any(" CUT: leo" in m for m in warns), warns
    leo = next(a for a in S.actors if a.name == "leo")
    assert lead_in_shot(S, leo, [leo]) and lead_in_shot(S, leo, [leo, leo])
    leo.extra = True
    assert not lead_in_shot(S, leo, [leo]), "an extra is never a lead: its CUT only warns"
    # lined up: gus right in front of mia from the shot's planned angle -> the shot turned, and lined_up says why
    S = _scene({"place": {"gus": [0.6, 4, 0], "mia": [0, 0, 0]}, "shots": [{"at": 0, "on": "mia"}]})
    hits = lined_up(S)
    assert [(h["kind"], h["front"], h["back"]) for h in hits] == [("turned", "gus", "mia")], hits
    assert abs(hits[0]["turn"]) == 45 and abs(abs(hits[0]["off"]) - 0.6) < 0.3, hits
    S = _scene({"place": {"gus": [3.5, 4, 0], "mia": [0, 0, 0]}, "shots": [{"at": 0, "on": "mia"}]})
    assert lined_up(S) == [], "3.5 studs to the side is clear"
    # a "wide" of three people spread 30 studs: everyone above TINY (it used to make them ~8 %)
    wide = {"place": {"leo": [-15, 0, 0], "mia": [0, 0, 0], "gus": [15, 0, 0]},
            "shots": [{"at": 0, "on": ["leo", "mia", "gus"], "size": "wide"}]}
    S = _scene(wide)
    import shots as C                                    # (on the path once plan_story is loaded)
    cam = S.cuts[0][1]
    t = 0.2
    for a in S.actors:
        b = _bounds(a, t)
        s = cam.sample(t)
        fwd = _norm(_sub(list(s["target"]), list(s["pos"])))
        depth = _dot(_sub(list(b["head"]), list(s["pos"])), fwd)
        frac = (b["top"] - max(b["min"][2], 0.0)) / (depth * 2 * math.tan(math.radians(s["fov"]) / 2))
        assert frac >= TINY, (a.name, frac)
    v = C.frame(S, list(S.actors), t, size="medium")     # not "wide": framed as before, the group fills the width
    v2 = C.frame(S, list(S.actors), t, size="wide")
    assert v2["dist"] < v["dist"], (v["dist"], v2["dist"])
    become_selftest()
    print("shot_check rules: ok")


def pointer_facing_selftest():
    """A bad pointing shot used to pass BACK because the pointer's feet were facing the camera (#105)."""
    def pointed(target, yaw=0, az=0):
        return _scene({"place": {"leo": [0, 0, yaw], "mia": [target[0], target[1], 130]},
                       "do": [{"who": "leo", "do": "point", "xy": target, "at": 0}],
                       "shots": [{"at": 0, "on": "leo", "size": "medium", "world_az": True, "az": az}]})

    bad = pointed([0, -8])
    leo = next(a for a in bad.actors if a.name == "leo")
    t = bad.duration / 2
    assert abs(leo.world(t)["yaw"]) < 1e-6, "feet still face the lens"
    assert any(" BACK: leo" in m for m in check(bad)), "pointing behind must flag BACK"
    assert blocked(bad, bad.cuts[0][1], 0, bad.duration, kinds=("BACK",)), "angle search sees the same problem"

    side = pointed([0, -8], az=-90)             # the camera moved to the side that the posed head actually faces
    assert not any(" BACK: leo" in m for m in check(side)), "the turned face, not the feet, should justify this shot"
    assert not blocked(side, side.cuts[0][1], 0, side.duration, kinds=("BACK",)), "angle search accepts the corrected side"

    good = pointed([5, 5], yaw=-50)              # pointer already facing the target, both cheated toward the camera
    assert not any(" BACK: leo" in m for m in check(good)), "a pointer facing the target first should pass"
    assert not blocked(good, good.cuts[0][1], 0, good.duration, kinds=("BACK",)), "good angle is not rejected"

    # An arbitrary compound pose (root yaw, torso twist/lean and head turn/tilt) must use the real rig's +Y axis.
    import anim
    leo = next(a for a in good.actors if a.name == "leo")
    w = leo.world(good.duration / 2)
    head_axes = next(axes for name, _c, axes, _h in anim.part_boxes(w, leo.parts) if name == "Head")
    assert all(abs(a - b) < 1e-8 for a, b in zip(leo.head_forward(good.duration / 2), head_axes[1])), head_axes
    print("pointer facing: ok")


def _head_out(body, t, ps, pf, f):
    """A point of body's head (a box round it, up to the hair / hat allowance) outside every puff on render frame f,
    or None when the cloud hides it all (core/poof.covers)."""
    import poof
    bb = body.bounds(t)
    hx, hy, hz = bb["head"]
    half = body.parts["Head"][1]
    w = max(half[0], half[1])                            # turned any way: the box round it
    for dx in (-w, 0.0, w):
        for dy in (-w, 0.0, w):
            for z in (hz - half[2], hz, hz + half[2], bb["top"]):
                if not poof.covers(ps, pf, f, (hx + dx, hy + dy, z)):
                    return (round(dx, 2), round(dy, 2), round(z, 2))
    return None


def become_selftest():
    """Verbs become / unbecome (core/become.py): the stand-in body takes over on the word, never both at once, on the
    same spot; check judges the new look; the look carries into the next beat and comes back; the picture check and
    the continuity check see who is on screen."""
    import os
    import shutil
    import become
    import continuity_check
    import picture_check
    import plan_story as PS
    become.selftest()
    beats = [{"place": {"leo": [0, 0, 0], "mia": [6, 0, 0]},
              "do": [{"who": "leo", "do": "become", "into": "dad", "at": "w2"},
                     {"who": "leo", "do": "turn", "yaw": 180, "at": "w3"}],
              "shots": [{"at": 0, "on": "leo"}, {"at": "w4", "on": "leo", "az": 0, "world_az": True}]},
             {"place": {"leo": [0, 0, 0], "mia": [6, 0, 0]}, "shots": [{"at": 0, "on": ["leo", "mia"]}]},
             {"place": {"leo": [0, 0, 0], "mia": [6, 0, 0]},
              "do": [{"who": "leo", "do": "unbecome", "how": "creep", "dur": 1.0, "at": "w2"}],
              "shots": [{"at": 0, "on": ["leo", "mia"]}]},
             {"place": {"leo": [0, 0, 0], "mia": [6, 0, 0]}, "shots": [{"at": 0, "on": ["leo", "mia"]}]}]
    d = test_clip(beats)
    try:
        plan = PS.Plan(d)
        scenes = []
        for i in range(len(beats)):
            os.environ["SEG"] = str(i)
            S = PS.build_beat(plan, i)
            S.prepare()
            scenes.append(S)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    S = scenes[0]
    by = {a.name: a for a in S.actors}
    leo, tw = by["leo"], by["leo~dad"]
    assert leo.avatar == "red" and tw.avatar == "dad" and tw.become_of == "leo"
    tb = plan.p["beats"][0]["_wt"][2] - plan.p["beats"][0]["_t0"]     # the word, beat time
    for k in range(int(S.duration * 24)):                 # exactly one body on every frame; never before the word
        t = k / 24
        assert leo.visible_at(t) != tw.visible_at(t), t
        assert tw.visible_at(t) == (t >= tb - 1e-6), (t, tb)
        assert leo.world(t)["loc"] == tw.world(t)["loc"] and leo.world(t)["yaw"] == tw.world(t)["yaw"], t
    assert not S.collisions(), "the stand-in never bumps the person it stands in for"
    assert {"leo", "leo~dad"} <= S.leads
    assert any(e.get("name") == "ui_pop" for e in S.effects)
    clouds = [e for e in S.effects if e["kind"] == "poof_cloud"]
    sw = next(k for k in range(int(S.duration * 24) + 2) if tw.visible_at(k / 24))     # the switch frame
    assert len(clouds) == 1 and abs(clouds[0]["peak"] - sw / 24) < 1e-9, (clouds, sw)   # fullest on the switch
    assert clouds[0]["t"] < clouds[0]["peak"] - 1.5 / 24, "already swelling two frames before"
    import poof
    c = clouds[0]
    ps, pf = poof.puffs(c, 24), poof.peak_frame(c, 24)
    assert pf == sw + 1, "render frames are 1-based"
    for body in (leo, tw):                               # every point of both looks' heads (hair and hats too) is
        for f in (sw - 1, sw):                           # inside a puff on the frame before the switch and on it
            assert not _head_out(body, f / 24, ps, pf, f + 1), (body.name, f)
        assert _head_out(body, (sw + 8) / 24, ps, pf, sw + 9), "and the face is back once it has thinned out"
    assert poof.puffs(c, 24) == ps and poof.puffs(dict(c, seed=c["seed"] + 1), 24) != ps, "seeded: re-renders match"
    sizes = sorted(p["rad"] / c["r"] for p in ps if not p["core"])
    assert sizes[0] < 0.27 and sizes[-1] > 0.47 and len({round(p["c"][2], 2) for p in ps}) > len(ps) * 0.85, \
        "mixed sizes, off the rows"
    assert len({p["start"] for p in ps}) > 1 and len({p["fade"] for p in ps}) > 1, "out of step"
    probs = check(S)
    assert any(m.startswith("BACK: leo~dad") or " BACK: leo~dad" in m for m in probs), probs   # judged as the new look
    assert scenes[1].actors[0].avatar == "dad" and not any("~" in a.name for a in scenes[1].actors), "carried in"
    S2 = scenes[2]
    by2 = {a.name: a for a in S2.actors}
    assert by2["leo"].avatar == "dad" and by2["leo~red"].avatar == "red", sorted(by2)
    cr = S2.become_creep[0]
    assert (cr["new"], cr["old"]) == ("leo~red", "leo"), cr
    puffs = sorted((e for e in S2.effects if e["kind"] == "poof_cloud"), key=lambda e: e["peak"])
    assert [round(e["peak"] * 24) for e in puffs] == cr["steps"], (puffs, cr)     # a puff on each step's frame
    assert puffs[0]["z1"] < puffs[2]["z0"] + 1.0 and puffs[2]["z1"] > puffs[1]["z1"], "legs low, head high"
    head_ps = poof.puffs(puffs[2], 24)
    hf = cr["steps"][2]
    for body in (by2["leo"], by2["leo~red"]):            # the head step hides both heads on its frames
        for f in (hf - 1, hf):
            assert not _head_out(body, f / 24, head_ps, hf + 1, f + 1), (body.name, f)
    body_ps, bf = poof.puffs(puffs[1], 24), cr["steps"][1]   # the body step hides the torso and the arms
    for body in (by2["leo"], by2["leo~red"]):
        for f in (bf - 1, bf):
            bb = body.bounds(f / 24)
            (x0, y0, _z), (x1, y1, _z1) = bb["min"], bb["max"]
            zb = bb["head"][2] - body.parts["Head"][1][2]
            for z in (puffs[1]["z0"] + 0.4, (puffs[1]["z0"] + zb) / 2, zb - 0.15):
                for px in (x0 - 0.05, (x0 + x1) / 2, x1 + 0.05):     # just outside: the drawn arm tips
                    for py in (y0 - 0.05, (y0 + y1) / 2, y1 + 0.05):
                        assert poof.covers(body_ps, bf + 1, f + 1, (px, py, z)), (body.name, f, px, py, z)
    leg_ps = poof.puffs(puffs[0], 24)                    # the legs' puff never reaches the face
    bb = by2["leo"].bounds(cr["steps"][0] / 24)
    low_face = bb["head"][2] - by2["leo"].parts["Head"][1][2]
    assert max(p["c"][2] + p["vz"] for p in leg_ps) < low_face, "legs puff covers only the legs"
    tc = cr["t0"] + 0.5 * cr["dur"]
    assert not by2["leo"].visible_at(tc) and by2["leo~red"].visible_at(tc), "check sees one body while it climbs"
    fr = S2.bake(24)["frames"][int(tc * 24) + 1]["actors"]
    assert fr["leo"]["vis"] and fr["leo~red"]["vis"], "both drawn while the new look climbs (blender_render)"
    assert [a.avatar for a in scenes[3].actors if a.name == "leo"] == ["red"], "back for good"
    pl = dict(plan.p, beats=[dict(b, text="the normal one") for b in plan.p["beats"]])
    old = picture_check.VOCAB
    picture_check.VOCAB = [{"words": ["normal"], "need": ["char:dad"]}]
    try:
        miss = [bool(m) for _i, m, _w, _x in picture_check.check_plan(pl)]
    finally:
        picture_check.VOCAB = old
    assert miss == [False, False, False, True], miss
    warns = continuity_check.check(plan.p["beats"], scenes)
    assert not any("REAPPEAR" in w or "LOOK" in w for w in warns), warns
    S4 = _scene({"place": {"leo": [0, 0, 0]}, "avatars": {"leo": "dad"}})
    assert any("LOOK: leo ends beat 0 as dad" in w for w in continuity_check.check(
        [{"set": "baseplate"}, {"set": "baseplate"}], [S4, scenes[3]])), "a look change with no become warns"
    print("become / unbecome: ok")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--check"]:
        selftest()
        sys.exit(0)
    sys.exit("python bounce/tools/shot_check.py --check: the CUT, lined-up and group-wide rules")

