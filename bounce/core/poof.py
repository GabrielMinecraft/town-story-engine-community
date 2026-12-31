"""The smoke cloud that hides a become (effect "poof_cloud"): where each puff sits, how big it is and how it swells
and thins, without Blender, so render/sets.py draws exactly what shot_check --check tests.

    e = {"pos": [x, y], "z0", "z1", "r", "peak": seconds, "grow": frames, "fade": frames, "seed": int}
    ps = puffs(e, fps)            [puff dict], the same for the same e (seeded by plan_story from the person,
                                  the beat and the step, so re-renders match)
    at(p, f)                      (centre (x, y, z), radius, height radius) on render frame f (1-based), or None

A cartoon poof, not a stack: a chain of big core puffs up the middle (they're what hides the face), wrapped in
puffs of mixed sizes (a few big, many medium, some small) jittered all round the column, each squashed a little
differently, with small ones poking out for a bumpy outline. Every puff is full on the frame before the peak and
on the peak (the switch); before that each swells on its own curve from its own start, after it each shrinks and
drifts out and up at its own pace.
"""
import math
import random

BIG, MEDIUM, SMALL = (0.48, 0.62), (0.3, 0.44), (0.16, 0.26)    # shell puff radii, share of r


def peak_frame(e, fps):
    """The render frame (1-based: time i / fps is frame i + 1) the cloud hides the switch on."""
    return int(round(float(e["peak"]) * fps)) + 1


def puffs(e, fps):
    x, y = float(e["pos"][0]), float(e["pos"][1])
    z0, z1, r = float(e["z0"]), float(e["z1"]), float(e["r"])
    h = max(0.2, z1 - z0)
    rng = random.Random(int(e.get("seed", 0)))
    pf = peak_frame(e, fps)
    grow, fade = max(2, int(e.get("grow", 4))), max(2, int(e.get("fade", 6)))
    out = []

    def add(dx, dy, zc, rad, flat, core=False):
        vz = rad * flat
        lim = max(0.35 * rad, min(zc - z0, z1 - zc) + 0.3 * rad)   # stays (about) inside its band: a creep step
        vz = min(vz, lim) if not core else vz                     # covers only the part that changes
        d = math.hypot(dx, dy)
        ang = math.atan2(dy, dx) if d > 1e-6 else rng.uniform(-math.pi, math.pi)
        spread = rng.uniform(0.25, 0.75) * r
        out.append(dict(
            c=(x + dx, y + dy, zc), rad=rad, vz=vz,
            start=pf - 1 - grow + rng.randint(0, grow - 2), curve=rng.uniform(0.6, 1.7), s0=rng.uniform(0.1, 0.3),
            hold=rng.randint(0, 1), fade=max(2, int(round(fade * rng.uniform(0.7, 1.4)))), shrink=rng.uniform(1.0, 1.9),
            drift=(math.cos(ang) * spread, math.sin(ang) * spread, rng.uniform(0.25, 0.9) * (1.0 + 0.3 * h / r)),
            core=core))

    # the core: big puffs up the middle, overlapping (each step under 2/3 of the one below's height radius)
    zc = z0 + rng.uniform(0.25, 0.4) * 0.7 * r
    while True:
        rad = rng.uniform(0.64, 0.8) * r
        flat = rng.uniform(0.8, 0.96)
        zk = min(zc, z1 - 0.3 * rad)
        add(rng.uniform(-0.1, 0.1) * r, rng.uniform(-0.1, 0.1) * r, zk, rad, flat, core=True)
        a0 = rng.uniform(-math.pi, math.pi)          # its rim: five mixed puffs round it (out to the column's edge,
        for j in range(5):                           # so arms held out are covered too), each a little off
            a = a0 + j * 2 * math.pi / 5 + rng.uniform(-0.3, 0.3)
            dist = rng.uniform(0.48, 0.58) * r
            add(math.cos(a) * dist, math.sin(a) * dist, zk + rng.uniform(-0.2, 0.2) * rad * flat,
                rng.uniform(0.44, 0.6) * r, rng.uniform(0.72, 0.95))
        if zc >= z1 - 0.3 * rad:
            break
        zc += rng.uniform(0.45, 0.65) * rad * flat
    # the shell: mixed sizes jittered round the column
    n = int(round(9 * h / r)) + 7
    for k in range(n):
        u = rng.random()
        lo, hi = BIG if u < 0.15 else MEDIUM if u < 0.7 else SMALL
        rad = rng.uniform(lo, hi) * r
        a = rng.uniform(-math.pi, math.pi)
        far = rng.uniform(0.62, 0.92) if lo == SMALL[0] else rng.uniform(0.3, 0.66)
        add(math.cos(a) * far * r, math.sin(a) * far * r, z0 + (k + rng.uniform(0.0, 1.0)) * h / n, rad,
            rng.uniform(0.7, 1.0))
    for _ in range(rng.randint(2, 4)):                    # bumps along the top
        a = rng.uniform(-math.pi, math.pi)
        rad = rng.uniform(*SMALL if rng.random() < 0.6 else MEDIUM) * r
        add(math.cos(a) * 0.4 * r, math.sin(a) * 0.4 * r, z1 - rng.uniform(0.0, 0.25) * rad, rad, rng.uniform(0.75, 0.95))
    return out


def at(p, f, pf):
    """(centre, radius, height radius) of puff p on render frame f (pf: peak_frame), or None when it isn't there."""
    full_from = pf - 1
    if f < p["start"]:
        return None
    if f < full_from:                                     # swelling, on its own curve
        u = (f - p["start"] + 1) / float(full_from - p["start"] + 1)
        k, drift = p["s0"] + (0.92 - p["s0"]) * u ** p["curve"], 0.0
    elif f <= pf + p["hold"]:                             # full: the frame before the switch and the switch (and
        k, drift = 1.0, 0.0                               # for some, one more)
    else:
        u = (f - pf - p["hold"]) / float(p["fade"])
        if u >= 1.0:
            return None
        k, drift = (1.0 - u) ** p["shrink"], u ** 0.8
    cx, cy, cz = p["c"]
    dx, dy, dz = p["drift"]
    return (cx + dx * drift, cy + dy * drift, cz + dz * drift), p["rad"] * k, p["vz"] * k


def last_frame(p, pf):
    return pf + p["hold"] + p["fade"]


def covers(ps, pf, f, pt):
    """Is point pt inside some puff on frame f? (Inside an opaque puff = hidden from every camera outside it.)"""
    for p in ps:
        s = at(p, f, pf)
        if s is None:
            continue
        (cx, cy, cz), rad, vz = s
        if rad <= 0 or vz <= 0:
            continue
        if ((pt[0] - cx) / rad) ** 2 + ((pt[1] - cy) / rad) ** 2 + ((pt[2] - cz) / vz) ** 2 <= 1.0:
            return True
    return False
