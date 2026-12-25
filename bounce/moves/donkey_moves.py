"""The donkey's acting (pure python, no Blender): a list of cues -> where it is and how every joint is bent, per frame.

Plan beat "turkeys": [{"id": "d", "style": "donkey", "at": [x, y, yaw], "talk": [["w3", "w9"]],
                       "acts": [[when, what, ...], ...]}]         when = "wN", "wN+0.3" or seconds
  ["w2", "walk", x, y, speed]      trots there (speed 5); "run" gallops (speed 13); "plod" drags its feet (speed 2.6)
  ["w2", "slide", x, y, seconds]   glides there without moving its legs, slowing down
  ["w2", "crawl", x, y, speed]     drags itself along on its belly
  ["w4", "slip", seconds]          all four legs scrabble in different directions
  ["w6", "splat"]                  flat on its belly, one leg to each corner of the map
  ["w8", "stand"] ["w8", "sit"] ["w8", "rear", seconds] ["w8", "shake", seconds] ["w8", "hop", height]
  ["w8", "stomp"] ["w8", "point"]  one front hoof: a stamp, or held out in front
  ["w8", "turn", yaw]   ["w8", "look", turn, nod]        turn + = its left, nod + = down
  ["w8", "face", "angry" | "flat" | "scared" | "sad" | "normal" | "proud"]
A beat that starts with a cue at 0 opens already in that pose. The stand-in used for framing is stand_in().
From samjennings975-oss's fork (2026-12-22).
"""
import math

LEGS = ("FL", "FR", "BL", "BR")
BODY = 2.0                                   # height of the belly line above the hooves when it stands
STAND = dict({l + c: 0.0 for l in LEGS for c in "sr"}, bz=0.0, bp=0.0, br=0.0, nk=0.0, nt=0.0, hd=0.0, ht=0.0)
FACE = {"normal": dict(brow=0, lid=0.12, ear=0, pup=1.0), "angry": dict(brow=24, lid=0.3, ear=38, pup=0.9),
        "flat": dict(brow=2, lid=0.52, ear=22, pup=1.0), "scared": dict(brow=-18, lid=0.0, ear=-12, pup=0.6),
        "sad": dict(brow=-20, lid=0.35, ear=55, pup=1.0), "proud": dict(brow=-6, lid=0.45, ear=-6, pup=1.0)}
SPLAT = dict(FLs=38, FRs=38, BLs=-38, BRs=-38, FLr=86, FRr=86, BLr=86, BRr=86, bz=-1.62, bp=0, nk=8, hd=-10)
SIT = dict(bp=38, bz=-0.72, BLs=52, BRs=52, BLr=14, BRr=14, FLs=-36, FRs=-36, nk=22, hd=12)
REAR = dict(bp=52, bz=1.05, BLs=-50, BRs=-50, FLs=40, FRs=62, nk=30, hd=8)
PERIOD = dict(brow=0.2, lid=0.16, ear=0.32, pup=0.15, nk=0.3, nt=0.3, hd=0.26, ht=0.3, bz=0.24, bp=0.26, br=0.26)


def track(start, acts, talk, dur, fps=24):
    """-> (keys [(t, x, y, yaw, z, pitch)], joints [{channel: value} per frame])"""
    tg = dict(STAND, **FACE["normal"])
    acts = sorted(acts, key=lambda a: a[0])
    val, vel = dict(tg), {k: 0.0 for k in tg}
    x, y, yaw = start
    mv = None                                 # the move under way
    osc = {}                                  # name -> (t0, t1)
    yaw_t, dist, todo, first = yaw, 0.0, list(acts), True
    keys, joints, sub = [], [], 10
    dt = 1.0 / fps / sub
    hop = None

    def pose(p, legs_only=False):
        for k in STAND:
            tg[k] = p.get(k, 0.0)

    for i in range(int(round(dur * fps)) + 2):
        for s in range(sub):
            t = i / fps + s * dt
            while todo and todo[0][0] <= t + 1e-6:
                a = todo.pop(0)
                w = a[1]
                if w in ("walk", "run", "plod", "crawl", "slide"):
                    d = math.hypot(a[2] - x, a[3] - y)
                    dflt = dict(walk=5.0, run=13.0, plod=2.6, crawl=2.2, slide=0.8)[w]
                    v = a[4] if len(a) > 4 else dflt
                    T = v if w == "slide" else d / v
                    mv = (w, t, max(T, 0.05), x, y, a[2], a[3])
                    if w != "slide":
                        yaw_t = math.degrees(math.atan2(-(a[2] - x), a[3] - y))
                        if w != "crawl":
                            pose(dict(nk=26, hd=6) if w == "plod" else dict(nk=6))
                    if w == "crawl":
                        pose(SPLAT)
                elif w == "slip":
                    osc["slip"] = (t, t + a[2])
                    pose(dict(bz=-0.35, nk=-12, hd=-6))
                elif w == "splat":
                    osc.pop("slip", None)
                    pose(SPLAT)
                    for l in LEGS:                         # a slap, not a stretch
                        vel[l + "r"] += 500
                elif w == "stand":
                    pose({})
                elif w == "sit":
                    pose(SIT)
                elif w == "rear":
                    osc["rear"] = (t, t + a[2])
                    pose(REAR)
                    todo.append((t + a[2], "stand"))
                    todo.sort(key=lambda q: q[0])
                elif w == "shake":
                    osc["shake"] = (t, t + a[2])
                elif w == "nods":
                    osc["nods"] = (t, t + a[2])
                elif w == "hop":
                    hop = (t, a[2] if len(a) > 2 else 1.0)
                elif w == "stomp":
                    osc["stomp"] = (t, t + 0.5)
                elif w == "point":
                    tg["FRs"] = 82.0
                elif w == "turn":
                    yaw_t = a[2]
                elif w == "look":
                    tg["nt"], tg["hd"] = a[2], (a[3] if len(a) > 3 else 0.0)
                elif w == "face":
                    tg.update(FACE[a[2]])
                else:
                    raise ValueError("donkey: unknown cue %r" % (w,))
                if a[0] <= 1e-6 and first:                 # opens in this pose
                    val.update(tg)
                    vel = {k: 0.0 for k in vel}
                    if w in ("walk", "run", "plod", "crawl", "turn"):
                        yaw = yaw_t
            first = False
            add = {}
            if mv:
                w, t0, T, x0, y0, x1, y1 = mv
                u = min(1.0, (t - t0) / T)
                e = 1 - (1 - u) ** 2.2 if w == "slide" else u
                nx, ny = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
                dist += math.hypot(nx - x, ny - y)
                x, y = nx, ny
                if w in ("walk", "run", "plod"):
                    stride, amp = dict(walk=(3.4, 30), run=(6.2, 48), plod=(2.6, 20))[w]
                    ph = 2 * math.pi * dist / stride
                    k = min(1.0, (t - t0) / 0.15, max(0.0, (t0 + T - t) / 0.12)) if u < 1 else 0.0
                    if t0 <= 1e-6:
                        k = min(1.0, max(0.0, (t0 + T - t) / 0.12))
                    if w == "run":
                        lag = dict(FL=0.0, FR=0.5, BL=2.9, BR=3.4)
                        add["bp"] = 7 * k * math.sin(ph + 0.8)
                        add["bz"] = 0.45 * k * max(0.0, math.sin(ph))
                    else:
                        lag = dict(FL=0.0, BR=0.35, FR=math.pi, BL=math.pi + 0.35)
                        add["bz"] = (0.1 if w == "walk" else 0.05) * k * abs(math.sin(ph))
                        add["br"] = (2.5 if w == "walk" else 3.5) * k * math.sin(ph)
                    for l in LEGS:
                        add[l + "s"] = amp * k * math.sin(ph + lag[l])
                    add["nk"] = (5 if w != "plod" else 7) * k * math.sin(2 * ph if w != "run" else ph + 2)
                elif w == "crawl":
                    ph = 2 * math.pi * dist / 1.3
                    for l, o in (("FL", 0), ("BR", 0.6), ("FR", math.pi), ("BL", math.pi + 0.6)):
                        add[l + "s"] = 34 * math.sin(ph + o)
                    add["br"] = 7 * math.sin(ph)
                    add["nt"] = 10 * math.sin(ph)
                if u >= 1:
                    mv = None
            for name, (t0, t1) in osc.items():
                if not t0 <= t < t1:
                    continue
                k = min(1.0, (t - t0) / 0.08, (t1 - t) / 0.1)
                q = t - t0
                if name == "slip":
                    for l, o, r in (("FL", 0.0, 1), ("FR", 2.1, 1.3), ("BL", 4.0, 1.2), ("BR", 5.3, 0.9)):
                        add[l + "s"] = add.get(l + "s", 0) + 52 * k * math.sin(2 * math.pi * 2.9 * r * q + o)
                        add[l + "r"] = 18 * k * (1 + math.sin(2 * math.pi * 2.3 * q + 2 * o))
                    add["br"] = 13 * k * math.sin(2 * math.pi * 1.7 * q)
                    add["bp"] = 9 * k * math.sin(2 * math.pi * 2.2 * q + 1)
                    add["nt"] = 24 * k * math.sin(2 * math.pi * 1.9 * q)
                elif name == "shake":
                    add["br"] = 17 * k * math.sin(2 * math.pi * 5.5 * q)
                    add["ht"] = 26 * k * math.sin(2 * math.pi * 5.5 * q - 1.1)
                    add["ear"] = 30 * k * math.sin(2 * math.pi * 5.5 * q - 2)
                elif name == "nods":
                    add["hd"] = 9 * k * math.sin(2 * math.pi * 1.6 * q)
                    add["nk"] = 5 * k * math.sin(2 * math.pi * 1.6 * q + 0.6)
                elif name == "rear":
                    add["FLs"] = 34 * k * math.sin(2 * math.pi * 2.4 * q)
                    add["FRs"] = -34 * k * math.sin(2 * math.pi * 2.4 * q)
                elif name == "stomp":
                    add["FRs"] = 55 * math.sin(math.pi * min(1.0, q / 0.3)) if q < 0.3 else 0.0
            z = 0.0
            if hop:
                q = (t - hop[0]) / (0.36 * math.sqrt(max(0.2, hop[1])))
                if q < 1:
                    z = hop[1] * 4 * q * (1 - q)
                else:
                    hop = None
            for k_ in val:                                     # every joint chases its target on a damped spring
                wn = 2 * math.pi / PERIOD.get(k_, 0.24)
                zeta = 0.5 if k_ not in ("lid", "pup") else 0.9
                vel[k_] += (wn * wn * (tg[k_] - val[k_]) - 2 * zeta * wn * vel[k_]) * dt
                val[k_] += vel[k_] * dt
            dy = (yaw_t - yaw + 180) % 360 - 180
            yaw += dy * min(1.0, 9.0 * dt)
            if s == 0:
                out = {k_: val[k_] + add.get(k_, 0.0) for k_ in val}
                for l in LEGS:
                    out[l + "r"] = min(92.0, out[l + "r"])
                out["bz"] = max(-1.66, out["bz"]) + 0.02 * math.sin(t * 4.2)
                talking = any(a_ <= t < b_ for a_, b_ in talk)
                out["jaw"] = (4 + 24 * abs(math.sin(t * math.pi * 4.3))) if talking else 0.0
                out["hd"] += 5 - 7 * abs(math.sin(t * math.pi * 2.15)) if talking else 5 + 1.5 * math.sin(t * 1.7)
                out["tail"] = 22 * math.sin(t * 5.0) + (18 * math.sin(t * 31) if "shake" in osc and osc["shake"][0] <= t < osc["shake"][1] else 0)
                bl = (t + 0.9) % 2.7                             # blinks
                if bl < 0.12:
                    out["lid"] = 1.0
                keys.append((round(t, 5), x, y, yaw, z, 0.0))
                joints.append({k_: round(v, 3) for k_, v in out.items()})
    return keys, joints


def stand_in(S, name, keys, scale=1.0, ahead=2.6):
    """An invisible person who follows the donkey's head, so shots, checks and follow cameras can treat it as cast."""
    a = S.actor(name, avatar="red", x=keys[0][1], y=keys[0][2], yaw=keys[0][3])
    for t, x, y, yaw, z, _p in keys:
        r = math.radians(yaw)
        a.key(t, {"root.x": x - math.sin(r) * ahead * scale, "root.y": y + math.cos(r) * ahead * scale, "root.yaw": yaw},
              "linear")
    a.visible = [(0.0, False)]
    a.donkey = True
    return a
