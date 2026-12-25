"""Look at code-built props and creatures from all around: one labelled contact sheet per item.

    python bounce/tools/prop_orbit.py prop:saucepan [prop:party_horn:out creature:giant:old_year:hand ...]
                                      [--out <dir>] [--size 512]

Specs are the same as tools/object_preview.py: prop:<name>[:options] (render/proplib.py) and
creature:<name>[:options] (render/creatures.py, turkeys/pigeons). Each item is built alone at the origin and
shot from 8 views: front (+y is the front), 3/4 front right, right (+x), 3/4 back right, back, left (-x),
high 3/4 front left (looking down ~45 deg) and top-down (front at the bottom). Every view is framed on the item's
measured geometry, so a hand prop and a 100-stud giant both fill the frame. Neutral grey background, a key sun
plus fill and rim, so back views are lit.

Writes <out>/<spec with ':' -> '__'>.jpg (4 x 2 tiles, the spec and its measured size in studs in the header) and
prints each path. Default <out>: bounce/out/orbit/ (git-ignored). Runs Blender once for the whole list.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path.insert(0, HERE)

# (label, tile file, camera direction from the item: x, y, z). +y is the item's front, +x its right.
VIEWS = [
    ("front", "front", (0.0, 1.0, 0.12)),
    ("3/4 front R", "q_front_r", (0.71, 0.71, 0.18)),
    ("right (+x)", "right", (1.0, 0.0, 0.12)),
    ("3/4 back R", "q_back_r", (0.71, -0.71, 0.18)),
    ("back", "back", (0.0, -1.0, 0.12)),
    ("left (-x)", "left", (-1.0, 0.0, 0.12)),
    ("high 3/4 front L", "high", (-0.6, 0.8, 1.0)),
    ("top (front down)", "top", (0.0, 0.0, 1.0)),
]
MARGIN = 0.88          # the item spans this much of the frame (the rest is margin)

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def sheet_name(spec):
    import object_preview
    return object_preview.file_name(spec)[:-4] + ".jpg"


def _font(px):
    from PIL import ImageFont
    for f in ("Montserrat-800.ttf", "Fredoka-var.ttf"):
        p = os.path.join(ROOT, "assets", "fonts", f)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, px)
            except OSError:
                pass
    return ImageFont.load_default()


def make_sheet(spec, tiles_dir, dims, out_path, size):
    from PIL import Image, ImageDraw
    cols, rows, head = 4, 2, max(40, size // 10)
    sheet = Image.new("RGB", (cols * size, head + rows * size), (28, 29, 33))
    d = ImageDraw.Draw(sheet)
    big, small = _font(int(head * 0.5)), _font(max(14, size // 22))
    title = spec + ("   %.2f x %.2f x %.2f studs (x, y, z)" % tuple(dims) if dims else "   (no size)")
    d.text((12, head // 2), title, fill=(255, 255, 255), font=big, anchor="lm")
    for k, (label, fname, _) in enumerate(VIEWS):
        x, y = (k % cols) * size, head + (k // cols) * size
        p = os.path.join(tiles_dir, fname + ".png")
        if os.path.exists(p):
            sheet.paste(Image.open(p).convert("RGB").resize((size, size)), (x, y))
        else:
            d.text((x + size // 2, y + size // 2), "no picture", fill=(255, 120, 120), font=small, anchor="mm")
        tb = d.textbbox((x + 8, y + 8), label, font=small)
        d.rectangle((tb[0] - 5, tb[1] - 4, tb[2] + 5, tb[3] + 4), fill=(20, 20, 24))
        d.text((x + 8, y + 8), label, fill=(255, 255, 255), font=small)
        d.rectangle((x, y, x + size - 1, y + size - 1), outline=(28, 29, 33), width=2)
    sheet.save(out_path, quality=90)


def orbit(specs, outdir, size=512, log=print):
    """Render the sheets; returns {spec: sheet path} for the ones that worked."""
    import importlib.util
    import shutil
    s_ = importlib.util.spec_from_file_location("settings", os.path.join(ROOT, "settings.py"))
    st = importlib.util.module_from_spec(s_)
    s_.loader.exec_module(st)
    outdir = os.path.abspath(outdir)
    tiles = os.path.join(outdir, "_tiles")
    os.makedirs(tiles, exist_ok=True)
    for s in specs:
        shutil.rmtree(os.path.join(tiles, sheet_name(s)[:-4]), ignore_errors=True)
    job = os.path.join(tiles, "_job.json")
    json.dump(dict(tiles=tiles, specs=specs, size=size), open(job, "w"))
    r = subprocess.run([st.blender_exe(), "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", job],
                       capture_output=True, text=True, encoding="utf8", errors="replace")
    sizes = {}
    for ln in (r.stdout or "").splitlines():
        if ln.startswith("SIZE "):
            _, s, dims = ln.split(" ", 2)
            sizes[s] = json.loads(dims)
        elif ln.startswith("FAIL "):
            log("  " + ln)
    done = {}
    for s in specs:
        td = os.path.join(tiles, sheet_name(s)[:-4])
        if not os.path.isdir(td) or not os.listdir(td):
            continue
        p = os.path.join(outdir, sheet_name(s))
        make_sheet(s, td, sizes.get(s), p, size)
        done[s] = p
    if r.returncode != 0 and not done:
        log("  Blender failed: " + " | ".join((r.stdout + r.stderr).strip().splitlines()[-6:]))
    return done


if not IN_BLENDER:
    if __name__ == "__main__":
        import argparse
        ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
        ap.add_argument("specs", nargs="+", help="prop:<name>[:opts] or creature:<name>[:opts]")
        ap.add_argument("--out", default=os.path.join(B, "out", "orbit"))
        ap.add_argument("--size", type=int, default=512, help="tile size in pixels (default 512)")
        a = ap.parse_args()
        bad = [s for s in a.specs if s.partition(":")[0] not in ("prop", "creature")]
        if bad:
            sys.exit("specs start with prop: or creature: (got %s)" % ", ".join(bad))
        got = orbit(a.specs, a.out, a.size)
        for s in a.specs:
            print(got.get(s, "FAILED: " + s))
        sys.exit(0 if len(got) == len(a.specs) else 1)
else:
    import math
    from mathutils import Matrix, Vector
    import object_preview as OP

    def cam_axes(d):
        """Camera X (screen right), Y (screen up), Z (back toward the camera) for a camera looking along -d."""
        z = Vector(d).normalized()
        if abs(z.z) > 0.999:                       # straight down: the item's front (+y) at the bottom
            return Vector((-1, 0, 0)), Vector((0, -1, 0)) * (1 if z.z > 0 else -1), z
        x = Vector((0, 0, 1)).cross(z).normalized()
        return x, z.cross(x), z

    def fit(cam, pts, c, d):
        """Place the camera on direction d so the projected points fill MARGIN of the square frame, centred.
        The camera sits at c + X*cx + Y*cy + Z*D. For a given (cx, cy) the smallest D that keeps every point
        inside the frame is exact: D >= pz + max(|px - cx|, |py - cy|) / tan(half fov). Then recentre and repeat."""
        X, Y, Z = cam_axes(d)
        cam.matrix_world = Matrix((X, Y, Z)).transposed().to_4x4()
        rel = [((p - c).dot(X), (p - c).dot(Y), (p - c).dot(Z)) for p in pts]
        t = math.tan(HALF_FOV) * MARGIN
        cx = cy = 0.0
        for _ in range(10):
            D = max(pz + max(abs(px - cx), abs(py - cy)) / t for px, py, pz in rel)
            u = [(px - cx) / (D - pz) for px, py, pz in rel]
            v = [(py - cy) / (D - pz) for px, py, pz in rel]
            um, vm = (min(u) + max(u)) / 2, (min(v) + max(v)) / 2
            cx, cy = cx + um * D, cy + vm * D
        D = max(pz + max(abs(px - cx), abs(py - cy)) / t for px, py, pz in rel)
        cam.location = c + X * cx + Y * cy + Z * D

    job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
    sc, cam, keep = OP.setup_scene(job["size"], bg=(0.46, 0.47, 0.5))
    cam.data.lens = 70                      # longer than object_preview's 50 mm: less stretch on near parts
    HALF_FOV = math.atan(18.0 / 70)
    key = sc.objects["sun"]
    key.rotation_euler = (math.radians(50), 0, math.radians(30))        # from front-right, high
    for name, energy, rot in (("fill", 1.3, (60, 0, 200)), ("rim", 1.0, (75, 0, 120))):
        lt = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        lt.data.energy = energy
        lt.rotation_euler = tuple(math.radians(a) for a in rot)
        sc.collection.objects.link(lt)
        keep.add(name)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

    for spec in job["specs"]:
        OP.clear_items(sc, keep)
        err = OP.build_item(spec)
        if err:
            print("FAIL", spec, err)
            continue
        pts = OP.item_points(sc, keep, verts=True)
        if not pts:
            print("FAIL", spec, "no geometry")
            continue
        lo, hi = OP.bounds(pts)
        c, dims = (lo + hi) / 2, hi - lo
        td = os.path.join(job["tiles"], sheet_name(spec)[:-4])
        os.makedirs(td, exist_ok=True)
        for label, fname, d in VIEWS:
            fit(cam, pts, c, d)
            sc.render.filepath = os.path.join(td, fname + ".png")
            bpy.ops.render.render(write_still=True)
        print("SIZE", spec, json.dumps([round(v, 2) for v in dims]))
