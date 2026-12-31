"""Turn an avatar spec (avatars/<name>.json) into render-ready files:

    assets/avatars/<name>/avatar.json   geometry + joints + attachments (Roblox space, studs)
    assets/avatars/<name>/body.png      composited R6 clothing atlas
    assets/avatars/<name>/face.png      face decal
    assets/avatars/<name>/acc_<id>.png  accessory textures

Everything comes from real Roblox data: the R6 body/head meshes and compositing
meshes from the local Roblox install, and catalog items from asset delivery.

usage: python build_avatar.py avatars/red.json
       python build_avatar.py --user SomeRobloxName [short_name]    copy what that account wears
"""
import glob
import io
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

from rbx import composite, fetch, rbxm
from rbx.mesh import parse_mesh

ROOT = os.path.dirname(os.path.abspath(__file__))

# R6 rig: part centre, and the joint pivot it rotates around (both relative to Torso centre, studs)
R6 = {
    "Torso":     dict(mesh="torso",    center=(0, 0, 0),      pivot=(0, 0, 0),      parent=None),
    "Head":      dict(mesh=None,       center=(0, 1.5, 0),    pivot=(0, 1, 0),      parent="Torso"),
    "Left Arm":  dict(mesh="leftarm",  center=(-1.5, 0, 0),   pivot=(-1, 0.5, 0),   parent="Torso"),
    "Right Arm": dict(mesh="rightarm", center=(1.5, 0, 0),    pivot=(1, 0.5, 0),    parent="Torso"),
    "Left Leg":  dict(mesh="leftleg",  center=(-0.5, -2, 0),  pivot=(-0.5, -1, 0),  parent="Torso"),
    "Right Leg": dict(mesh="rightleg", center=(0.5, -2, 0),   pivot=(0.5, -1, 0),   parent="Torso"),
}

# accessory attachment points: name -> (part, position in that part's local space)
ATTACH = {
    "HatAttachment": ("Head", (0, 0.6, 0)), "HairAttachment": ("Head", (0, 0.6, 0)),
    "FaceFrontAttachment": ("Head", (0, 0, -0.6)), "FaceCenterAttachment": ("Head", (0, 0, 0)),
    "NeckAttachment": ("Torso", (0, 1, 0)), "BodyFrontAttachment": ("Torso", (0, 0, -0.5)),
    "BodyBackAttachment": ("Torso", (0, 0, 0.5)), "LeftCollarAttachment": ("Torso", (-1, 1, 0)),
    "RightCollarAttachment": ("Torso", (1, 1, 0)), "WaistFrontAttachment": ("Torso", (0, -1, -0.5)),
    "WaistCenterAttachment": ("Torso", (0, -1, 0)), "WaistBackAttachment": ("Torso", (0, -1, 0.5)),
    "LeftShoulderAttachment": ("Left Arm", (0, 1, 0)), "RightShoulderAttachment": ("Right Arm", (0, 1, 0)),
    "LeftGripAttachment": ("Left Arm", (0, -1, 0)), "RightGripAttachment": ("Right Arm", (0, -1, 0)),
}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def geo(m, scale=(1, 1, 1), offset=(0, 0, 0), rot=None, shift=(0, 0, 0)):
    V = np.array(m["verts"], dtype=np.float64) * np.array(scale) + np.array(offset)
    N = np.array(m["normals"], dtype=np.float64)
    if rot is not None:
        Rm = np.array(rot).reshape(3, 3)
        V = V @ Rm.T
        N = N @ Rm.T
    V = V + np.array(shift)
    return dict(verts=np.round(V, 5).tolist(), normals=np.round(N, 4).tolist(),
                uvs=np.round(np.array(m["uvs"]), 5).tolist(), faces=[list(f) for f in m["faces"]])


def ball_head(size, rings=40, segs=80):
    """A round head (ellipsoid, size = (width, height, depth) studs, Roblox axes: y up, front = -z) with the face
    decal projected straight onto the front half: the whole face image fills the front hemisphere, so the image's
    edges sit on the silhouette. The back half maps to the image's corner pixel (see-through: just the head colour).
    Front and back are separate vertex sets (duplicated at the seam) so no triangle blends the two mappings."""
    rx, ry, rz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    verts, normals, uvs, faces = [], [], [], []
    for half, (p0, p1) in (("front", (-90.0, 90.0)), ("back", (90.0, 270.0))):
        base, n = len(verts), segs // 2
        for i in range(rings + 1):
            th = np.radians(-90.0 + 180.0 * i / rings)
            for j in range(n + 1):
                ph = np.radians(p0 + (p1 - p0) * j / n)
                x, y, z = rx * np.cos(th) * np.sin(ph), ry * np.sin(th), -rz * np.cos(th) * np.cos(ph)
                nv = np.array([x / rx ** 2, y / ry ** 2, z / rz ** 2])
                verts.append([x, y, z]); normals.append((nv / (np.linalg.norm(nv) or 1)).tolist())
                uvs.append([0.5 - x / (2 * rx), 0.5 - y / (2 * ry)] if half == "front" else [0.0, 0.0])
        for i in range(rings):
            for j in range(n):
                a, b = base + i * (n + 1) + j, base + (i + 1) * (n + 1) + j
                faces += [[a, b, a + 1], [a + 1, b, b + 1]]
    return dict(verts=np.round(np.array(verts), 5).tolist(), normals=np.round(np.array(normals), 5).tolist(),
                uvs=np.round(np.array(uvs), 5).tolist(), faces=faces)


EAR_PINK_UV = (0.03, 0.97)       # the ears' inside takes its colour from this corner of every face picture
EAR_PINK = (240, 160, 190, 255)
EAR_SWATCH = 64                  # px of a 1024 face: big enough to keep its colour when the texture is shrunk


def ear_swatch(path):
    """Paint the ears' inner pink in the bottom-left corner of a built character's face picture. Only the built
    copies get it (the source faces stay clean for the dashboard); the corner is outside the ball head's outline."""
    im = Image.open(path).convert("RGBA")
    s = max(1, round(EAR_SWATCH * im.width / 1024))
    im.paste(EAR_PINK, (0, im.height - s, s, im.height))
    im.save(path)


def ball_ears(size, e):
    """Two cat ears built onto a ball head: thick triangles (outside = the head colour via the face image's
    see-through corner; the inside triangle on the front = EAR_PINK_UV), their bases sunk into the head so they
    can't float. e (recipe "head" -> "ears"): x = base centre from the middle, base = base width, height, tilt =
    how far the tip leans out, thick, sink = how deep the base goes in below the surface (all studs, head axes)."""
    rx, ry = size[0] / 2.0, size[1] / 2.0
    surf = lambda x: ry * np.sqrt(max(0.0, 1 - (x / rx) ** 2))                   # noqa: E731  top of the ball at x
    verts, normals, uvs, faces = [], [], [], []

    def quad(pts, n, uv):                       # flat face: its own vertices, one normal
        b = len(verts)
        verts.extend(pts); normals.extend([n] * len(pts)); uvs.extend([uv] * len(pts))
        faces.extend([[b, b + i, b + i + 1] for i in range(1, len(pts) - 1)])

    t = e.get("thick", 0.3) / 2.0
    for side in (-1.0, 1.0):
        xc, bw, h = side * e.get("x", 0.55 * rx), e.get("base", 0.7 * rx), e.get("height", 0.9 * ry)
        x0, x1 = xc - side * bw / 2, xc + side * bw / 2                         # inner, outer base corner
        sk = e.get("sink", 0.25)
        tri = [(x0, surf(x0) - sk), (x1, surf(x1) - sk), (xc + side * e.get("tilt", 0.3), surf(xc) + h)]
        if side > 0:
            tri = [tri[1], tri[0], tri[2]]                                     # keep the winding the same both sides
        front = [[x, y, -t] for x, y in tri]
        back = [[x, y, t] for x, y in tri]
        quad(front, [0, 0, -1], [0.0, 0.0])
        quad(back[::-1], [0, 0, 1], [0.0, 0.0])
        for i in range(3):                                                     # the three edges
            a, b = i, (i + 1) % 3
            ex, ey = tri[b][0] - tri[a][0], tri[b][1] - tri[a][1]
            nn = np.array([ey, -ex, 0.0]); nn /= np.linalg.norm(nn) or 1
            quad([front[a], back[a], back[b], front[b]], nn.tolist(), [0.0, 0.0])
        cx, cy = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3     # the pink inside, a smaller triangle
        inner = [[cx + (x - cx) * 0.62, cy + (y - cy) * 0.62 + 0.05, -t - 0.01] for x, y in tri]
        quad(inner, [0, 0, -1], list(EAR_PINK_UV))
    return dict(verts=verts, normals=normals, uvs=uvs, faces=faces)


def merge(a, b):
    n = len(a["verts"])
    return dict(verts=a["verts"] + [list(map(float, v)) for v in b["verts"]], normals=a["normals"] + b["normals"],
                uvs=a["uvs"] + [list(u) for u in b["uvs"]], faces=a["faces"] + [[i + n for i in f] for f in b["faces"]])


def fit_pair(v, k, move):
    """Fit a left/right pair in one mesh (cat ears): each side (by the sign of x) is scaled by k about its own
    base (bottom centre), then moved: move[0] toward the middle (mirrored per side), move[1] up, move[2] toward
    -z (the face side). Returns rounded vertex lists."""
    v = v.copy()
    for side in (v[:, 0] < 0, v[:, 0] >= 0):
        if not side.any():
            continue
        s = v[side]
        base = np.array([(s[:, 0].min() + s[:, 0].max()) / 2, s[:, 1].min(), (s[:, 2].min() + s[:, 2].max()) / 2])
        s = base + (s - base) * k
        sign = -1.0 if base[0] > 0 else 1.0                    # toward the middle
        s += np.array([sign * move[0], move[1], -move[2]])
        v[side] = s
    return np.round(v, 5).tolist()


def head_box(spec):
    """(centre y in torso space, half size (w, h, d)) of the head, from the recipe's "head" key (None = classic).
    The head's bottom sits 0.1 into the neck, like the classic head (centre 1.5, half height 0.6)."""
    h = spec.get("head")
    if not h:
        return None
    w, ht, d = h["size"]
    return 0.9 + ht / 2.0, (w / 2.0, ht / 2.0, d / 2.0)


def save_image(data, path):
    Image.open(io.BytesIO(data) if isinstance(data, bytes) else data).convert("RGBA").save(path)


def build(spec_path, out_root=None):
    spec = json.load(open(spec_path))
    out = os.path.join(out_root or os.path.join(ROOT, "assets", "avatars"), spec["name"])
    os.makedirs(out, exist_ok=True)
    content = composite.roblox_content_dir()
    colors = {k: hex_rgb(v) for k, v in spec["body_colors"].items()}

    def template(asset, key):
        if not asset:
            return None
        if isinstance(asset, str):                                 # your own template picture (.png)
            for p in (asset, os.path.join(ROOT, asset)):           # absolute, or relative to the project
                if os.path.exists(p):
                    return open(p, "rb").read()
        root = rbxm.load(fetch.fetch(asset))[0]
        return fetch.fetch(root.props[key])

    if spec.get("outfit"):        # clean painted clothes in the house style (see rbx/outfit.py)
        from rbx import outfit
        atlas = outfit.paint_atlas(dict(spec["outfit"], skin=spec["body_colors"]["head"]), scale=2)
    else:                          # real catalog shirt and pants
        atlas = composite.build_atlas(colors, template(spec.get("shirt"), "ShirtTemplate"),
                                      template(spec.get("pants"), "PantsTemplate"), scale=2)
    atlas.save(os.path.join(out, "body.png"))

    face = spec.get("face")
    if isinstance(face, str) and os.path.exists(os.path.join(ROOT, face)):          # local image file
        save_image(os.path.join(ROOT, face), os.path.join(out, "face.png"))
    elif isinstance(face, str):
        save_image(os.path.join(ROOT, "assets", "generated", "faces", "neutral.png"), os.path.join(out, "face.png"))
    elif face:
        root = rbxm.load(fetch.fetch(face))[0]
        decal = root if root.class_name == "Decal" else root.find("Decal")
        save_image(fetch.fetch(decal.props["Texture"]), os.path.join(out, "face.png"))
    else:
        save_image(os.path.join(content, "textures", "face.png"), os.path.join(out, "face.png"))
    # "faces": a folder of this character's own expressions (<expression>.png, the same names as
    # assets/generated/faces). Copied to <out>/faces/; the renderer uses them before the shared faces.
    fdir = os.path.join(out, "faces")
    if os.path.isdir(fdir):
        shutil.rmtree(fdir)
    if spec.get("faces"):
        src = os.path.join(ROOT, spec["faces"])
        os.makedirs(fdir)
        for fn in sorted(os.listdir(src)):
            if fn.lower().endswith(".png"):
                shutil.copyfile(os.path.join(src, fn), os.path.join(fdir, fn))
    if (spec.get("head") or {}).get("ears"):          # built-in cat ears: their inside colour lives in each face
        for f in [os.path.join(out, "face.png")] + sorted(glob.glob(os.path.join(fdir, "*.png"))):
            ear_swatch(f)

    parts = {}
    for name, d in R6.items():
        if d["mesh"]:
            m = parse_mesh(open(os.path.join(content, "avatar", "meshes", d["mesh"] + ".mesh"), "rb").read())
            tex = "body.png"
        else:
            m = parse_mesh(open(os.path.join(content, "avatar", "heads", "head.mesh"), "rb").read())
            tex = "face.png"
        parts[name] = dict(center=d["center"], pivot=d["pivot"], parent=d["parent"], texture=tex, **geo(m))
    parts["Head"]["color"] = colors["head"]
    hb = head_box(spec)              # "head": {"shape": "ball", "size": [w, h, d], "acc_scale": k} (a mascot-style head)
    if hb:
        g = ball_head(spec["head"]["size"])
        if spec["head"].get("ears"):                 # built-in ears (no catalog ears fit a ball head)
            g = merge(g, ball_ears(spec["head"]["size"], spec["head"]["ears"]))
        parts["Head"].update(center=(0, hb[0], 0), **g)
    acc_k = spec.get("head", {}).get("acc_scale", 1.0) if hb else 1.0

    accessories = []
    for aid in spec.get("accessories", []):
        root = rbxm.load(fetch.fetch(aid))[0]
        handle = root.find(name="Handle")
        att = next((c for c in handle.children if c.class_name == "Attachment"), None)
        if att is None or att.name not in ATTACH:
            print("  ! accessory %s: unsupported attachment %s, skipped" % (aid, att and att.name))
            continue
        part, anchor = ATTACH[att.name]
        apos, arot = att.props.get("CFrame", ((0, 0, 0), rbxm.IDENT))
        sm = handle.find("SpecialMesh")
        if sm is not None:
            mesh_ref = sm.props.get("MeshId") or sm.props.get("MeshContent")      # newer files: *Content
            tex_ref = sm.props.get("TextureId") or sm.props.get("TextureContent")
            scale, offset = sm.props.get("Scale", (1, 1, 1)), sm.props.get("Offset", (0, 0, 0))
            tint = sm.props.get("VertexColor", (1, 1, 1))
        else:  # MeshPart handle
            mesh_ref = handle.props.get("MeshId") or handle.props.get("MeshContent")   # newer files: *Content
            tex_ref = handle.props.get("TextureID") or handle.props.get("TextureContent")
            size, init = handle.props.get("size") or handle.props.get("Size"), handle.props.get("InitialSize")
            scale = tuple(s / i for s, i in zip(size, init)) if size and init else (1, 1, 1)
            offset, tint = (0, 0, 0), (1, 1, 1)
        try:
            m = parse_mesh(fetch.fetch(mesh_ref))
        except Exception as e:
            print("  ! accessory %s (%s): %s, skipped" % (aid, root.name, str(e)[:80]))
            continue
        # handle frame = partFrame * anchor * inverse(attachment frame)
        Rinv = np.array(arot).reshape(3, 3).T
        shift = np.array(anchor) - Rinv @ np.array(apos)
        g = geo(m, scale=scale, offset=offset, rot=Rinv.reshape(9), shift=shift)
        if part == "Head" and acc_k != 1.0:          # a bigger head: grow hats/ears with it (about the head centre)
            g["verts"] = np.round(np.array(g["verts"]) * acc_k, 5).tolist()
        fit = spec.get("acc_fit", {}).get(str(aid))
        if fit:                                      # per-item fit: {"scale": k, "move": [in, up, forward]}
            g["verts"] = fit_pair(np.array(g["verts"]), fit.get("scale", 1.0), fit.get("move", (0, 0, 0)))
        tex = None
        if tex_ref:
            tex = "acc_%d.png" % aid
            save_image(fetch.fetch(tex_ref), os.path.join(out, tex))
        accessories.append(dict(id=aid, name=root.name, part=part, texture=tex, tint=list(tint), **g))
        print("  accessory %-28s -> %s  (%d verts, mesh v%s)" % (root.name, part, len(m["verts"]), m["version"]))

    with open(os.path.join(out, "avatar.json"), "w") as f:
        json.dump(dict(name=spec["name"], rig="R6", height=spec.get("height", 1.0), parts=parts, accessories=accessories,
                       **({"head_box": dict(center_y=hb[0], half=hb[1])} if hb else {})), f)
    print("built avatar '%s' -> %s" % (spec["name"], out))


ACCESSORY_TYPES = {8, 41, 42, 43, 44, 45, 46, 47}     # hat, hair, face, neck, shoulder, front, back, waist


def from_user(username, name=None):
    """Write avatars/<name>.json from what a Roblox account is currently wearing (public data), then build it.
    Body shape is always the classic R6 blocks; bundle body parts and animated heads are ignored."""
    import urllib.request

    def call(url, body=None):
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        return json.loads(urllib.request.urlopen(req, timeout=30).read())

    hit = call("https://users.roblox.com/v1/usernames/users", {"usernames": [username], "excludeBannedUsers": False})["data"]
    if not hit:
        sys.exit("No Roblox user named %r" % username)
    uid = hit[0]["id"]
    av = call("https://avatar.roblox.com/v2/avatar/users/%d/avatar" % uid)
    c3 = av.get("bodyColor3s") or {}
    col = lambda k: "#" + (c3.get(k) or "F5CDB0").lstrip("#")
    spec = dict(name=(name or username).lower(), source_user=hit[0]["name"],
                body_colors=dict(head=col("headColor3"), torso=col("torsoColor3"), left_arm=col("leftArmColor3"),
                                 right_arm=col("rightArmColor3"), left_leg=col("leftLegColor3"), right_leg=col("rightLegColor3")),
                shirt=None, pants=None, face="assets/generated/face_cartoon.png", accessories=[])
    skipped = []
    for a in av.get("assets", []):
        t = a["assetType"]["id"]
        if t == 11:
            spec["shirt"] = a["id"]
        elif t == 12:
            spec["pants"] = a["id"]
        elif t in ACCESSORY_TYPES:
            spec["accessories"].append(a["id"])
        elif t not in (48, 50, 51, 52, 53, 54, 55, 56, 61, 78):      # animations and emotes are not relevant
            skipped.append(a["assetType"]["name"])
    path = os.path.join(ROOT, "avatars", spec["name"] + ".json")
    json.dump(spec, open(path, "w"), indent=2)
    print("wrote %s (%d accessories; not used: %s)" % (path, len(spec["accessories"]), ", ".join(sorted(set(skipped))) or "nothing"))
    build(path)


if __name__ == "__main__":
    if sys.argv[1] == "--user":
        from_user(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        build(sys.argv[1])
