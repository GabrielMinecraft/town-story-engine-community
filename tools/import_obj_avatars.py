"""Turn a Roblox avatar export (one OBJ holding many R15 avatars + <material>_diff.png textures) into engine
characters: assets/avatars_classic/<prefix><nn>/ (avatar.json, body.png, face.png). From noahchowdhury963-hue's fork.

    python tools/import_obj_avatars.py <folder with character.obj + textures/> [--prefix pa]

Use it for your OWN avatars (exported from Roblox Studio); it writes <prefix>_pack.json with the names it made.
Each avatar's R15 pieces are regrouped into the six R6 parts the engine animates (Torso, Head, arms, legs):
legs = pieces standing on the ground and the column above them, arms = pieces outside the legs, the head = what
sits above the upper torso. Arms exported in an A-pose are rotated straight down around the shoulder. Hair, hats
and layered clothing ride on the part they sit on. A classic head (517 verts) gets its own face baked into the
engine's face-decal layout, so expressions can swap on it; other heads keep their face ("fixed_face": the renderer
never swaps expressions onto them).
Avatars are scaled so the neck sits 4 studs above the feet, like the engine's R6 characters.
"""
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "avatars_classic")


def load_obj(path):
    V, VT, VN, chunks, cur = [], [], [], [], None
    with open(path) as f:
        for l in f:
            if l.startswith("v "):
                V.append(l.split()[1:4])
            elif l.startswith("vt "):
                VT.append(l.split()[1:3])
            elif l.startswith("vn "):
                VN.append(l.split()[1:4])
            elif l.startswith("usemtl"):
                cur = {"m": l.split()[1][:-3] if l.split()[1].endswith("Mtl") else l.split()[1], "f": []}
                chunks.append(cur)
            elif l.startswith("f ") and cur is not None:
                cur["f"].append([tuple(int(y) - 1 if y else -1 for y in x.split("/")) for x in l.split()[1:]])
    V, VT, VN = np.array(V, float), np.array(VT, float), np.array(VN, float)
    for c in chunks:
        idx = np.unique([t[0] for fa in c["f"] for t in fa])
        p = V[idx]
        c["lo"], c["hi"] = p.min(0), p.max(0)
        c["mid"] = (c["lo"] + c["hi"]) / 2
        c["n"] = len(c["f"])
        c["w"] = c["hi"][0] - c["lo"][0]
        tri = np.array([[V[t[0]] for t in fa[:3]] for fa in c["f"]])
        c["cent"] = tri.mean(1)                       # per face centroid
    return V, VT, VN, chunks


def classify(G, V):
    """G: chunks of one avatar. Returns dict chunk-id -> part, plus the skeleton numbers (OBJ units)."""
    y0 = min(c["lo"][1] for c in G)
    feet = [c for c in G if c["lo"][1] - y0 < 0.35 and c["w"] < 3.6]
    if len(feet) < 2:
        return None
    cx = float(np.mean([c["mid"][0] for c in feet]))
    cz = float(np.mean([c["mid"][2] for c in feet]))
    fdx = float(np.mean([abs(c["mid"][0] - cx) for c in feet]))
    fw = float(np.mean([c["w"] for c in feet]))
    hmax = max(c["hi"][1] for c in G) - y0
    part = {}
    for c in G:
        dx = c["mid"][0] - cx
        if abs(abs(dx) - fdx) < 0.45 and c["w"] < 3.6 and c["hi"][1] - y0 < 0.62 * hmax:
            part[id(c)] = "Right Leg" if dx > 0 else "Left Leg"
    legs = [c for c in G if id(c) in part]
    hip = max(c["hi"][1] for c in legs) - y0
    arm_x = fdx + 0.5 * fw
    for c in G:
        if id(c) in part:
            continue
        dx = c["mid"][0] - cx
        if abs(dx) > arm_x and c["w"] < 3.6 and c["lo"][1] - y0 > 0.2 * hmax:
            part[id(c)] = "Right Arm" if dx > 0 else "Left Arm"
    tors = [c for c in G if id(c) not in part and abs(c["mid"][0] - cx) < 0.5 and c["w"] < 7.0
            and -1.0 < c["lo"][1] - y0 - hip < 2.2 and c["hi"][1] - y0 < 0.92 * hmax]
    if not tors:
        return None
    neck = max(c["hi"][1] for c in tors) - y0
    tw = max(c["w"] for c in tors if c["hi"][1] - y0 >= neck - 0.01) / 2   # upper torso half width
    for c in G:
        if id(c) in part:
            continue
        part[id(c)] = "Head" if c["mid"][1] - y0 > neck - 0.5 else "Torso"
    return dict(part=part, y0=y0, cx=cx, cz=cz, hip=hip, neck=neck, tw=tw, hmax=hmax)


def bake_face(head_chunk, VT, atlas, eng_head, size=512):
    """Paint the avatar's face (from its atlas) into the engine's face-decal UV layout."""
    W, H = atlas.size
    A = np.asarray(atlas.convert("RGBA")).astype(np.float32)
    out = np.zeros((size, size, 4), np.float32)
    order, seen = [], {}
    for fa in head_chunk["f"]:
        for t in fa:
            if t[0] not in seen:
                seen[t[0]] = len(order)
                order.append(t)
    euv = np.array(eng_head["uvs"])
    skin = []
    for fa in head_chunk["f"]:
        ids = [seen[t[0]] for t in fa]
        src = np.array([[VT[t[1]][0] * W, (1 - VT[t[1]][1]) * H] for t in fa])
        dst = np.array([[euv[i][0] * size, euv[i][1] * size] for i in ids])
        for p in src:
            px = A[int(np.clip(p[1], 0, H - 1)), int(np.clip(p[0], 0, W - 1))]
            skin.append(px[:3])
        if dst.min() < -1 or dst.max() > size + 1:
            continue
        x0, y0 = np.floor(dst.min(0)).astype(int)
        x1, y1 = np.ceil(dst.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a, b, c = dst
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
        l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not m.any():
            continue
        sx = l1 * src[0, 0] + l2 * src[1, 0] + l3 * src[2, 0]
        sy = l1 * src[0, 1] + l2 * src[1, 1] + l3 * src[2, 1]
        sx = np.clip(sx, 0, W - 1).astype(int)
        sy = np.clip(sy, 0, H - 1).astype(int)
        px = A[sy, sx]
        sub = out[y0:y1 + 1, x0:x1 + 1]
        sub[m] = px[m]
        sub[m, 3] = 255
    skin = np.median(np.array(skin), 0) / 255.0
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA"), [float(v) for v in skin]


def build(G, V, VT, VN, info, eng_head, texdir, name, tex_name):
    s = info["neck"] / 4.0                          # OBJ units per stud
    y0, cx, cz = info["y0"], info["cx"], info["cz"]
    tw = info["tw"] / s

    def stud(p):                                    # OBJ -> studs, feet centre at 0
        return np.array([(p[0] - cx) / s, (p[1] - y0) / s, (p[2] - cz) / s])

    groups = {}
    for c in G:
        groups.setdefault(info["part"][id(c)], []).append(c)
    if not all(k in groups for k in ("Left Leg", "Right Leg", "Head", "Torso")):
        return None
    hip = info["hip"] / s
    neck = 4.0
    # skeleton (studs, feet at 0): torso centre at 3 (engine), pivots from the geometry
    pts = {k: np.array([stud(V[t[0]]) for c in v for fa in c["f"] for t in fa]) for k, v in groups.items()}
    piv = {"Torso": np.array([0, 3.0, 0])}
    for side, sx in (("Left", -1), ("Right", 1)):
        L = pts[side + " Leg"]
        piv[side + " Leg"] = np.array([L[:, 0].mean(), hip, L[:, 2].mean()])
        if side + " Arm" in pts:
            Am = pts[side + " Arm"]
            top = Am[:, 1].max()
            piv[side + " Arm"] = np.array([sx * tw, min(top, neck) - 0.5, Am[:, 2].mean()])
    head_lo = pts["Head"][:, 1].min()
    piv["Head"] = np.array([0, neck, 0])

    # arms: rotate an A-pose straight down about the shoulder (around z)
    rot = {}
    for side, sx in (("Left", -1), ("Right", 1)):
        k = side + " Arm"
        if k not in pts:
            continue
        P = pts[k]
        low = P[P[:, 1] < P[:, 1].min() + 0.4]
        hand = low.mean(0)
        sh = piv[k]
        v = hand - sh
        ang = math.atan2(v[0], -v[1])               # 0 = straight down; + = hand out to +x
        target = sx * math.radians(3)               # a hair outward, so hands clear the hips
        a = target - ang
        rot[k] = (a, sh)

    parts, accessories = {}, []

    def emit(k, chunks_, frame_center, as_head=False):
        verts, uvs, nrms, faces, key = [], [], [], [], {}
        ca, cb = rot.get(k, (0.0, None))
        for c in chunks_:
            for fa in c["f"]:
                ids = []
                for t in fa:
                    kk = (t[0], t[1], t[2])
                    if kk not in key:
                        p = stud(V[t[0]])
                        n = VN[t[2]] if t[2] >= 0 and len(VN) else np.array([0, 1, 0])
                        if cb is not None:
                            d = p - cb
                            cs, sn = math.cos(ca), math.sin(ca)
                            p = cb + np.array([d[0] * cs - d[1] * sn, d[0] * sn + d[1] * cs, d[2]])
                            n = np.array([n[0] * cs - n[1] * sn, n[0] * sn + n[1] * cs, n[2]])
                        key[kk] = len(verts)
                        verts.append([round(float(x), 5) for x in (p - frame_center)])
                        uv = VT[t[1]] if t[1] >= 0 else (0, 0)
                        uvs.append([round(float(uv[0]), 5), round(1 - float(uv[1]), 5)])
                        nrms.append([round(float(x), 4) for x in n])
                    ids.append(key[kk])
                for j in range(1, len(ids) - 1):
                    faces.append([ids[0], ids[j], ids[j + 1]])
        return verts, uvs, nrms, faces

    centers = {}
    for k in ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        if k not in groups:
            continue
        if k == "Torso":
            centers[k] = np.array([0, 3.0, 0])
        elif k == "Head":
            centers[k] = np.array([0, neck + 0.6, 0])
        elif "Leg" in k:
            centers[k] = piv[k] - np.array([0, 1.0, 0])
        else:
            centers[k] = piv[k] - np.array([0, 0.5, 0])
    atlas = Image.open(os.path.join(texdir, tex_name + "_diff.png"))
    head_body = [c for c in groups["Head"] if c["m"] == G[0]["m"] and c["n"] == 846 and len(
        {t[0] for fa in c["f"] for t in fa}) == 517]
    face_png, skin = None, None
    if head_body:
        face_png, skin = bake_face(head_body[0], VT, atlas, eng_head)
    for k, cs in groups.items():
        body = [c for c in cs if c["m"] == G[0]["m"] and not (k == "Head" and head_body and c is head_body[0])]
        others = [c for c in cs if c not in body and not (head_body and c is head_body[0])]
        rel = centers[k] - np.array([0, 3.0, 0])             # relative to torso centre
        pv = piv[k] - np.array([0, 3.0, 0])
        if k == "Head" and head_body:
            others = [c for c in cs if c is not head_body[0]]
            # classic head: the engine's own head topology, our geometry, face-decal UVs
            order, seen = [], set()
            for fa in head_body[0]["f"]:
                for t in fa:
                    if t[0] not in seen:
                        seen.add(t[0])
                        order.append(t)
            P = np.array([stud(V[t[0]]) for t in order]) - centers[k]
            parts[k] = dict(center=[float(x) for x in rel], pivot=[float(x) for x in pv], parent="Torso",
                            texture="face.png", verts=P.round(5).tolist(), normals=eng_head["normals"],
                            uvs=eng_head["uvs"], faces=eng_head["faces"], color=skin)
        else:
            src = body if body else cs[:1]
            v, u, n, f = emit(k, src, centers[k])
            parts[k] = dict(center=[float(x) for x in rel], pivot=[float(x) for x in pv],
                            parent=None if k == "Torso" else "Torso", texture="body.png",
                            verts=v, normals=n, uvs=u, faces=f)
            if not body:
                others = cs[1:]
        if k == "Torso":
            parts[k]["center"], parts[k]["pivot"] = [0, 0, 0], [0, 0, 0]
        if k == "Head" and not head_body:
            parts[k]["fixed_face"] = True
        for j, c in enumerate(others):
            v, u, n, f = emit(k, [c], centers[k])
            own = c["m"] != G[0]["m"] and os.path.exists(os.path.join(texdir, c["m"] + "_diff.png"))
            accessories.append(dict(id=len(accessories), name="%s piece %d" % (k, j), part=k,
                                    texture=("acc_%s.png" % c["m"]) if own else "body.png",
                                    tint=[1.0, 1.0, 1.0], verts=v, normals=n, uvs=u, faces=f,
                                    _tex=c["m"] if own else None))
    if "Left Arm" not in parts or "Right Arm" not in parts:
        return None
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    atlas.convert("RGBA").save(os.path.join(d, "body.png"))
    if face_png:
        face_png.save(os.path.join(d, "face.png"))
    for a in accessories:
        t = a.pop("_tex")
        if t:
            shutil.copyfile(os.path.join(texdir, t + "_diff.png"), os.path.join(d, a["texture"]))
    data = dict(name=name, rig="R6", height=1.0, parts=parts, accessories=accessories,
                source="avatar pack import (%s)" % tex_name, fixed_face=not bool(head_body))
    json.dump(data, open(os.path.join(d, "avatar.json"), "w"))
    return data


def main():
    src = sys.argv[1]
    prefix = sys.argv[sys.argv.index("--prefix") + 1] if "--prefix" in sys.argv else "pa"
    V, VT, VN, chunks = load_obj(os.path.join(src, "character.obj"))
    texdir = os.path.join(src, "textures")
    eng_head = json.load(open(os.path.join(OUT, "zoe", "avatar.json")))["parts"]["Head"]
    mats = {}
    for c in chunks:
        mats.setdefault(c["m"], []).append(c)
    avatars = [m for m, cs in mats.items() if len(cs) >= 12 and os.path.exists(os.path.join(texdir, m + "_diff.png"))]
    loose = [c for m, cs in mats.items() if len(cs) < 12 for c in cs]
    # loose accessory pieces join the nearest avatar (by feet position)
    anchors = {}
    for m in avatars:
        G = mats[m]
        anchors[m] = np.array([np.mean([c["mid"][0] for c in G]), np.mean([c["mid"][2] for c in G])])
    for c in loose:
        if c["hi"][0] - c["lo"][0] > 30:            # ground / scenery
            continue
        d = {m: np.linalg.norm(c["mid"][[0, 2]] - a) for m, a in anchors.items()}
        m = min(d, key=d.get)
        if d[m] < 6 and os.path.exists(os.path.join(texdir, c["m"] + "_diff.png")):
            mats[m].append(c)
    made = []
    for i, m in enumerate(sorted(avatars, key=lambda m: (round(anchors[m][1] / 10), anchors[m][0]))):
        G = mats[m]
        info = classify(G, V)
        name = "%s%02d" % (prefix, len(made) + 1)
        if not info:
            print("skip", m, "(could not find the body)")
            continue
        data = build(G, V, VT, VN, info, eng_head, texdir, name, m)
        if not data:
            print("skip", m, "(missing parts)")
            continue
        print(name, m, "face" if not data["fixed_face"] else "fixed face", "accessories", len(data["accessories"]))
        made.append(name)
    json.dump(made, open(os.path.join(OUT, "%s_pack.json" % prefix), "w"))


if __name__ == "__main__":
    main()
