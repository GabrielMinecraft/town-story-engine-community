"""city_street: a busy downtown street (saved set; metadata in city_street.json).

Actors stand on a wide sidewalk (y -5 .. 14). Behind them (-y): a four-lane road with parked cars, a crosswalk and
an intersection at x = -40, then a row of shops and apartment blocks (ground-floor shop fronts with awnings and
signs, rows of windows above) and a skyline of glass towers further back. The near side (+y, seen in reverse shots)
has its own row of shops at y = 14, cut away whenever the camera is behind it. Street furniture: lamps, trees in
planters, a glass bus shelter, a bench, bins, a hydrant, traffic lights. Built for city stories.
From risstxx8-hue's fork (2026-12-13).
"""
import math

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, occluder, _brick_mat, concrete_mat, asphalt_mat

ROT_POS_Y = (math.radians(90), 0, math.radians(180))     # text facing +y (toward the default camera)
ROT_NEG_Y = (math.radians(90), 0, 0)                      # text facing -y (near-side signs)

SHOPS = ["PIZZA", "CAFE", "BANK", "TOYS", "BURGERS", "BOOKS", "GYM", "MARKET", "SUSHI", "SHOES", "DONUTS",
         "PHARMACY", "GAMES", "BAKERY", "FLOWERS", "TACOS", "ICE CREAM", "PETS", "MOVIES", "CANDY"]
AWNINGS = ["#ef4444", "#22c55e", "#3b82f6", "#f59e0b", "#a855f7", "#ec4899", "#14b8a6", "#f97316"]


class Mats:
    def __init__(self, night):
        self.night = night
        self.walls = [
            _brick_mat("cs_brick_red", "#b5533f", "#a4483a", "#e9ddd5", scale=1.5),
            _brick_mat("cs_brick_brown", "#8a5a44", "#7b4f3c", "#d8cbc0", scale=1.5),
            mat("cs_cream", "#efe4c9", 0.8),
            mat("cs_grey", "#b9bec7", 0.75),
            mat("cs_sand", "#d8b98e", 0.8),
            mat("cs_blue", "#9cc3df", 0.7),
            mat("cs_slate", "#5b6573", 0.7),
            mat("cs_mint", "#b9e4d2", 0.8),
        ]
        self.trim = mat("cs_trim", "#f5f5f2", 0.5)
        self.dark = mat("cs_dark", "#1f2937", 0.45)
        self.metal = mat("cs_metal", "#9aa3ae", 0.3)
        if night:
            self.glass = emit_mat("cs_glass_lit", "#ffd58a", 1.6)
            self.glass_off = mat("cs_glass_off", "#1e293b", 0.1)
            self.shop_glass = emit_mat("cs_shop_lit", "#fff1c9", 2.2)
        else:
            self.glass = mat("cs_glass", "#7fb0d8", 0.08, emit=0.25)
            self.glass_off = mat("cs_glass2", "#5f8fbd", 0.08, emit=0.15)
            self.shop_glass = mat("cs_shop_glass", "#c9e7f5", 0.06, emit=0.55)
        self.awn = [mat("cs_awn_" + c[1:], c, 0.7) for c in AWNINGS]
        self.awn_w = mat("cs_awn_white", "#fbfbf8", 0.7)
        self.goods = [mat("cs_goods_" + c[1:], c, 0.6) for c in
                      ("#f87171", "#fbbf24", "#34d399", "#60a5fa", "#c084fc", "#f472b6", "#fb923c")]
        self.roof = mat("cs_roof", "#6b7280", 0.9)
        self.tower = [mat("cs_tower_a", "#5d88b5", 0.1, emit=0.2), mat("cs_tower_b", "#7aa6c9", 0.12, emit=0.2),
                      mat("cs_tower_c", "#8fb7cf", 0.15, emit=0.18), mat("cs_tower_d", "#a9b8c8", 0.35)]
        if night:
            self.tower = [emit_mat("cs_tower_n%d" % i, c, 0.55) for i, c in
                          enumerate(("#25324a", "#2c3c58", "#1f2a40", "#33425f"))]
        self.tower_band = mat("cs_tower_band", "#e5e7eb", 0.4)


def building(B, M, rng, x0, x1, yf, f, h, sign, texts):
    """One building from x0 to x1, facade on y = yf facing f (+1: toward +y, -1: toward -y)."""
    D = 16.0
    w = x1 - x0
    cx = (x0 + x1) / 2
    wall = rng.choice(M.walls)
    B.box((cx, yf - f * D / 2, h / 2), (w, D, h), wall)
    # ground floor shop front
    gh = 9.0
    B.box((cx, yf + f * 0.15, gh / 2), (w - 0.6, 0.3, gh), M.dark)
    B.box((cx, yf + f * 0.32, 3.9), (w - 2.4, 0.12, 6.6), M.shop_glass)
    for k in range(1, int(w // 6) + 1):                                    # window mullions
        xm = x0 + 1.2 + k * (w - 2.4) / (int(w // 6) + 1)
        B.box((xm, yf + f * 0.4, 3.9), (0.25, 0.12, 6.6), M.dark)
    for zs in (2.2, 4.4):                                                     # shelves + goods seen through the glass
        B.box((cx, yf + f * 0.36, zs), (w - 3.0, 0.06, 0.18), M.dark)
        xg = x0 + 2.0
        while xg < x1 - 2.0:
            gw = rng.uniform(0.5, 1.2)
            B.box((xg + gw / 2, yf + f * 0.37, zs + 0.5), (gw, 0.05, rng.uniform(0.5, 0.9)), rng.choice(M.goods))
            xg += gw + rng.uniform(0.15, 0.6)
    dx = cx + rng.uniform(-w / 4, w / 4)
    B.box((dx, yf + f * 0.45, 3.4), (3.2, 0.15, 6.4), M.dark)               # door frame
    B.box((dx, yf + f * 0.52, 3.3), (2.6, 0.1, 6.0), M.glass_off)
    B.box((dx + 0.9, yf + f * 0.62, 3.2), (0.12, 0.12, 1.2), M.metal)        # handle
    # awning: stripes + valance
    aw = rng.randrange(len(M.awn))
    n = max(3, int(w // 2.2))
    for k in range(n):
        xs = x0 + 0.5 + (k + 0.5) * (w - 1.0) / n
        B.box((xs, yf + f * 2.0, 7.55), ((w - 1.0) / n + 0.01, 3.8, 0.3), M.awn[aw] if k % 2 == 0 else M.awn_w)
    B.box((cx, yf + f * 3.9, 7.2), (w - 1.0, 0.15, 0.9), M.awn[aw])
    # sign board over the awning
    sw = min(w - 3.0, 4.0 + 1.15 * len(sign))
    B.box((cx, yf + f * 0.35, 8.9), (sw, 0.4, 2.2), M.dark)
    texts.append((sign, (cx, yf + f * 0.6, 8.9), 1.35, rng.choice(("#fde047", "#ffffff", "#fca5a5", "#93c5fd"))))
    B.box((cx, yf + f * 0.2, gh + 0.25), (w, 0.6, 0.5), M.trim)
    # upper floors: window rows
    fl = 7.0
    nwin = max(2, int(w // 5.0))
    z = gh + 4.0
    while z + 3.0 < h - 1.5:
        for k in range(nwin):
            xw = x0 + (k + 0.5) * w / nwin
            B.box((xw, yf + f * 0.1, z), (3.0, 0.3, 4.0), M.trim)
            B.box((xw, yf + f * 0.2, z), (2.5, 0.12, 3.5), M.glass if rng.random() < 0.8 else M.glass_off)
            B.box((xw, yf + f * 0.28, z), (0.16, 0.1, 3.5), M.trim)
            B.box((xw, yf + f * 0.4, z - 2.1), (3.4, 0.8, 0.3), M.trim)
        z += fl
    B.box((cx, yf - f * D / 2 + f * 0.3, h + 0.5), (w + 0.6, D + 0.6, 1.0), M.trim)   # cornice
    if rng.random() < 0.6:                                                   # rooftop AC / water tank
        B.box((cx + rng.uniform(-w / 4, w / 4), yf - f * D / 2, h + 1.8), (3.0, 3.0, 1.8), M.metal)
    if rng.random() < 0.25:
        tx, ty = cx + rng.uniform(-w / 4, w / 4), yf - f * (D * 0.6)
        B.cone((tx, ty, h + 1.0), 2.2, 2.2, 3.5, mat("cs_tank", "#8b5e3c", 0.8), 10)
        B.cone((tx, ty, h + 4.5), 2.4, 0.2, 1.5, M.roof, 10)


def street_row(B, M, rng, x0, x1, yf, f, gaps, texts, hmin=20.0, hmax=56.0):
    x = x0
    while x < x1:
        w = rng.choice((16.0, 18.0, 20.0, 22.0, 24.0, 28.0))
        if any(g0 < x + w and x < g1 for g0, g1 in gaps):
            x = max(g1 for g0, g1 in gaps if g0 < x + w and x < g1)
            continue
        h = rng.uniform(hmin, hmax)
        building(B, M, rng, x, x + w - 0.4, yf, f, h, rng.choice(SHOPS), texts)
        x += w


def car(x, y, yaw, color, rng, night):
    """A blocky parked car (one occluder group), nose toward +x before yaw."""
    C = Batch("cs_car")
    body = mat("cs_car_" + color[1:], color, 0.25, spec=0.6)
    glass = mat("cs_car_glass", "#253446", 0.05, spec=0.8)
    tyre = mat("cs_tyre", "#17181b", 0.8)
    rim = mat("cs_rim", "#c7ccd3", 0.3)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def P(px, py, pz):
        return (x + px * c - py * s, y + px * s + py * c, pz)
    C.box(P(0, 0, 1.55), (9.0, 4.2, 1.7), body, yaw)
    C.box(P(-0.6, 0, 3.05), (5.0, 3.8, 1.5), body, yaw)
    C.box(P(-0.6, 0, 3.05), (5.1, 3.6, 1.2), glass, yaw)
    C.box(P(-0.6, 0, 3.05), (4.6, 3.9, 1.2), glass, yaw)
    for px in (-2.9, 2.9):
        for py in (-2.0, 2.0):
            C.box(P(px, py, 0.85), (1.9, 0.7, 1.7), tyre, yaw)
            C.box(P(px, py * 1.08, 0.85), (1.0, 0.2, 1.0), rim, yaw)
    hl = emit_mat("cs_headlight", "#fff7d6", 2.5 if night else 0.8)
    tl = emit_mat("cs_taillight", "#ff3b3b", 1.5)
    for py in (-1.4, 1.4):
        C.box(P(4.52, py, 1.9), (0.1, 0.9, 0.5), hl, yaw)
        C.box(P(-4.52, py, 1.9), (0.1, 0.9, 0.5), tl, yaw)
    C.box(P(4.6, 0, 1.0), (0.2, 4.0, 0.5), mat("cs_bumper", "#3f444c", 0.5), yaw)
    C.box(P(-4.6, 0, 1.0), (0.2, 4.0, 0.5), mat("cs_bumper", "#3f444c", 0.5), yaw)
    occluder(C.build())


def planter_tree(x, y, rng, M):
    T = Batch("cs_tree")
    T.box((x, y, 0.9), (4.0, 4.0, 1.5), mat("cs_planter", "#a8a29e", 0.85))
    T.box((x, y, 1.62), (3.4, 3.4, 0.1), mat("cs_soil", "#4b3621", 0.95))
    leaf = mat("cs_leaf", "#3f9e46", 0.8)
    K._round_tree(T, x, y, 1.05, leaf, mat("cs_trunk", "#6b4428", 0.9), rng)
    occluder(T.build())


def traffic_light(x, y, yaw, night, label=None, texts=None):
    L = Batch("cs_tlight")
    pole = mat("cs_tl_pole", "#374151", 0.4)
    L.box((x, y, 6.0), (0.45, 0.45, 12.0), pole)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ax, ay = x + 4.0 * c, y + 4.0 * s
    L.box(((x + ax) / 2, (y + ay) / 2, 11.6), (8.0, 0.35, 0.35), pole, yaw)
    L.box((ax, ay, 10.3), (1.3, 1.1, 3.6), mat("cs_tl_box", "#facc15", 0.5), yaw)
    for k, col in enumerate(("#ef4444", "#f59e0b", "#22c55e")):
        on = (k == 2)
        m = emit_mat("cs_tl_" + col[1:] + ("_on" if on else ""), col, 3.0 if on else 0.25)
        L.box((ax - 0.6 * s, ay + 0.6 * c, 11.4 - k * 1.1), (0.75, 0.12, 0.75), m, yaw)
    L.box((x, y, 8.6), (3.6, 0.15, 0.9), mat("cs_street_sign", "#15803d", 0.5), yaw)
    occluder(L.build())


def bus_shelter(x, y, M, night):
    Bs = Batch("cs_shelter")
    frame = mat("cs_sh_frame", "#334155", 0.35)
    pane = emit_mat("cs_sh_glass", "#d6ecff", 0.5, alpha=0.35)
    Bs.box((x, y - 1.6, 4.0), (9.0, 0.15, 7.0), pane)
    for xx in (x - 4.5, x + 4.5):
        Bs.box((xx, y - 1.6, 4.0), (0.3, 0.3, 8.0), frame)
        Bs.box((xx, y, 4.0), (0.15, 3.0, 7.0), pane)
        Bs.box((xx, y + 1.5, 4.0), (0.3, 0.3, 8.0), frame)
    Bs.box((x, y, 8.1), (9.8, 3.8, 0.35), frame)
    Bs.box((x - 3.0, y - 1.45, 4.3), (2.6, 0.1, 4.6), emit_mat("cs_ad", "#fb7185", 1.0))
    Bs.box((x + 1.0, y - 1.0, 1.4), (5.0, 1.2, 0.3), mat("cs_sh_bench", "#64748b", 0.4))
    for xx in (x - 1.0, x + 3.0):
        Bs.box((xx, y - 1.0, 0.7), (0.25, 0.8, 1.4), frame)
    Bs.box((x + 5.6, y + 1.2, 5.0), (0.2, 0.2, 10.0), M.metal)                # bus stop sign
    Bs.box((x + 5.6, y + 1.2, 9.4), (1.6, 0.12, 1.4), mat("cs_busstop", "#2563eb", 0.5))
    occluder(Bs.build())


def build(rng, lk):
    night = lk["name"] == "night" or bool(lk.get("night"))
    M = Mats(night)
    asphalt = asphalt_mat("cs_asphalt")
    concrete = concrete_mat("cs_concrete", tint="#cfcbd3")
    plane("cs_ground", -900, -900, 900, 900, 0.0, asphalt)
    white, yellow = mat("cs_white", "#f4f4f2", 0.55), mat("cs_yellow", "#f2c230", 0.6)
    joint = mat("cs_joint", "#a3a0a8", 0.9)
    curb = mat("cs_curb", "#dedbe2", 0.8)

    XI0, XI1 = -51.0, -29.0          # cross street (intersection) x range
    G = Batch("cs_ground_b")
    for (ya, yb) in ((-5.0, 60.0), (-33.0, -27.0)):                           # near (runs under the near row) and far sidewalks
        for (xa, xb) in ((-400.0, XI0), (XI1, 400.0)):
            G.box(((xa + xb) / 2, (ya + yb) / 2, 0.08), (xb - xa, yb - ya, 0.16), concrete)
            k0 = int(math.ceil(xa / 6.0))
            for k in range(k0, int(xb // 6.0) + 1):
                G.box((k * 6.0, (ya + yb) / 2, 0.165), (0.12, yb - ya, 0.01), joint)
        G.box((0, ya + 0.25 if ya > -10 else yb - 0.25, 0.12), (800.0, 0.5, 0.24), curb)
    G.box((-40.0, 37.0, 0.03), (XI1 - XI0, 46.0, 0.06), asphalt)               # cross street between the near blocks
    for k in range(-50, 51):                                                   # lane dashes
        if XI0 - 2 < k * 8.0 < XI1 + 2:
            continue
        for yl in (-10.5, -21.5):
            G.box((k * 8.0, yl, 0.035), (3.5, 0.25, 0.02), white)
    for yl in (-15.8, -16.2):
        G.box((0, yl, 0.035), (800.0, 0.22, 0.02), yellow)
    for k in range(11):                                                        # crosswalks on both sides of the cross street
        for xc in (XI1 + 2.5, XI0 - 2.5):
            G.box((xc, -6.5 - k * 1.85, 0.04), (4.0, 0.95, 0.02), white)
    for k in range(-6, 7):                                                     # crosswalk across the cross street
        G.box((-40.0 + k * 1.6, -3.0 + 0, 0.04), (0.8, 3.5, 0.02), white)
    G.build()

    # far row (behind the actors) + skyline
    texts_far, texts_near = [], []
    F = Batch("cs_far")
    street_row(F, M, rng, -260.0, 260.0, -33.0, +1, [(XI0, XI1)], texts_far)
    for i in range(26):                                                        # glass towers
        tx = -300 + i * 24 + rng.uniform(-6, 6)
        ty = rng.uniform(-150, -70)
        th = rng.uniform(70, 170)
        tw = rng.uniform(16, 30)
        tm = M.tower[i % len(M.tower)]
        F.box((tx, ty, th / 2), (tw, tw, th), tm)
        for z in range(10, int(th), 9):
            F.box((tx, ty, z), (tw + 0.3, tw + 0.3, 0.6), M.tower_band)
        F.box((tx, ty, th + 1.0), (tw * 0.6, tw * 0.6, 2.0), M.roof)
        if rng.random() < 0.3:
            F.box((tx, ty, th + 6.0), (0.4, 0.4, 10.0), M.metal)
    F.build()
    for (t, loc, sz, col) in texts_far:
        K.text(t, loc, sz, col, rot=ROT_POS_Y, emit=1.2 if night else 0.0)

    # near row (+y side): cut away when the camera is behind its facade
    N = Batch("cs_near")
    street_row(N, M, rng, -260.0, 260.0, 14.0, -1, [(XI0, XI1)], texts_near)
    near = N.build()
    for (t, loc, sz, col) in texts_near:
        near.append(K.text(t, loc, sz, col, rot=ROT_NEG_Y, emit=1.2 if night else 0.0))
    cutaway(near, (0, 14.0, 0), (0, -1, 0), margin=1.0)

    # parked cars along both curbs, clear behind the actors
    colours = ("#dc2626", "#2563eb", "#f8fafc", "#111827", "#facc15", "#16a34a", "#9ca3af", "#f97316", "#7c3aed")
    for x in (-150.0, -122.0, -96.0, -70.0, 26.0, 52.0, 88.0, 120.0, 150.0):
        car(x + rng.uniform(-2, 2), -7.6, 0.0, rng.choice(colours), rng, night)
    for x in (-130.0, -84.0, 40.0, 96.0, 140.0):
        car(x + rng.uniform(-2, 2), -24.4, 180.0, rng.choice(colours), rng, night)
    car(-22.0, -13.0, 180.0, "#facc15", rng, night)                            # a taxi waiting at the light
    car(-60.0, -19.0, 0.0, "#2563eb", rng, night)

    # street furniture on the actors' sidewalk
    for x in (-24.0, 18.0, 60.0, -80.0, 100.0):
        planter_tree(x, -3.2, rng, M)
    for x in (-62.0, 40.0, 80.0, -110.0):
        planter_tree(x, 11.0, rng, M)
    for x in (-18.0, 30.0, 72.0, -70.0, 120.0):
        K.place("lamp", (x, -4.0, 0.16), yaw=0, scale=0.9, occ=True)
    bus_shelter(30.0, -3.0, M, night)
    K.place("bin", (12.0, -3.8, 0.16), occ=True)
    K.place("park_bench", (52.0, 12.2, 0.16), yaw=180, occ=True)
    H = Batch("cs_hydrant")
    red = mat("cs_hydrant", "#dc2626", 0.4)
    H.cone((-12.0, -3.9, 0.16), 0.45, 0.4, 1.6, red, 10)
    H.cone((-12.0, -3.9, 1.76), 0.5, 0.15, 0.5, red, 10)
    H.box((-12.0, -3.9, 1.1), (1.4, 0.35, 0.35), red)
    occluder(H.build())
    traffic_light(XI1 + 1.0, -4.3, 180.0, night)
    traffic_light(XI0 - 1.0, -28.0, 0.0, night)
    if night:
        for x in (-18.0, 30.0, 72.0):
            S.point((x, -3.0, 9.0), "#ffd9a0", 400.0, 1.0)
