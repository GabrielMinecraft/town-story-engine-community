"""Still pictures of code-built props (render/proplib.py) and creatures (render/creatures.py).

    python bounce/tools/object_preview.py <outdir> prop:mug prop:slide creature:egg:grandma ...

One 400x400 PNG per item (<outdir>/<spec with ':' -> '__'>.png), framed 3/4 from the front (+y), plus
<outdir>/sizes.json with each item's measured size in studs (x, y, z). Runs Blender once for the whole list.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def file_name(spec):
    """'creature:egg:grandma' -> 'creature__egg__grandma.png' ('#' in colours dropped)."""
    return spec.replace(":", "__").replace("#", "") + ".png"


def render(outdir, specs, log=print):
    """Render specs; returns the specs that got no picture."""
    import importlib.util
    spec_ = importlib.util.spec_from_file_location("settings", os.path.join(ROOT, "settings.py"))
    st = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(st)
    os.makedirs(outdir, exist_ok=True)
    for s in specs:
        p = os.path.join(outdir, file_name(s))
        if os.path.exists(p):
            os.remove(p)
    job = os.path.join(outdir, "_job.json")
    json.dump(dict(outdir=os.path.abspath(outdir), specs=specs), open(job, "w"))
    r = subprocess.run([st.blender_exe(), "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", job],
                       capture_output=True, text=True, encoding="utf8", errors="replace")
    sizes_p = os.path.join(outdir, "sizes.json")
    sizes = json.load(open(sizes_p, encoding="utf8")) if os.path.exists(sizes_p) else {}
    for ln in (r.stdout or "").splitlines():
        if ln.startswith("SIZE "):
            _, s, dims = ln.split(" ", 2)
            # raw_decode, not loads: Blender's own log ("00:29.110  render | Saved: ...") can land on the same line
            # right after the list (its C logger and Python's print share stdout), which made loads() fail at random
            sizes[s] = json.JSONDecoder().raw_decode(dims.strip())[0]
        elif ln.startswith("FAIL "):
            log("  " + ln)
    json.dump(sizes, open(sizes_p, "w", encoding="utf8"), indent=0)
    missing = [s for s in specs if not os.path.exists(os.path.join(outdir, file_name(s)))]
    if r.returncode != 0 and len(missing) == len(specs):
        log("  Blender failed: " + " | ".join((r.stdout + r.stderr).strip().splitlines()[-6:]))
    return missing


if not IN_BLENDER:
    if __name__ == "__main__":
        if len(sys.argv) < 3:
            sys.exit(__doc__)
        sys.exit(1 if render(sys.argv[1], sys.argv[2:]) else 0)
else:
    # The Blender half. The helpers below are shared with tools/prop_orbit.py (which imports this file inside
    # Blender); the job loop at the bottom only runs when Blender runs this file itself.
    import math
    from mathutils import Vector

    sys.path.insert(0, os.path.join(ROOT, "blender"))
    sys.path.insert(0, os.path.join(B, "render"))
    import creatures  # noqa: E402
    import proplib  # noqa: E402

    LENS = 50
    HALF_FOV = math.atan(18.0 / LENS)

    def setup_scene(size, bg=(0.42, 0.46, 0.55)):
        """EEVEE, a square size x size frame, a flat world colour, one key sun and a 50 mm camera.
        Returns (scene, camera, names of the objects to keep between items)."""
        sc = bpy.context.scene
        engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
        sc.render.resolution_x = sc.render.resolution_y = size
        sc.eevee.taa_render_samples = 16
        sc.view_settings.view_transform = "Standard"
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = tuple(bg) + (1,)
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 3.0
        sun.rotation_euler = (math.radians(45), 0, math.radians(-35))
        sc.collection.objects.link(sun)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.data.lens = LENS
        cam.data.clip_start = 0.01
        cam.data.clip_end = 5000
        return sc, cam, {"sun", "cam"}

    def clear_items(sc, keep):
        for o in [o for o in sc.objects if o.name not in keep]:
            bpy.data.objects.remove(o, do_unlink=True)

    def build_item(spec):
        """Build 'prop:<name>' / 'creature:<name>' at the origin. Returns None, or the error text."""
        kind, _, name = spec.partition(":")
        try:
            if kind == "prop":
                proplib.build(name)
            elif creatures.is_bug(name):
                creatures.build(name)
            else:                                    # turkey / pigeon: the same rule as render/sets.py
                import sets_school
                sets_school.turkey(style=name)
        except Exception as e:  # one broken builder must not stop the rest
            return repr(e)[:200]
        return None

    def item_points(sc, keep, verts=False):
        """World-space points of every rendered mesh on frame 1: bounding-box corners, or (verts=True) the
        evaluated vertices themselves (tighter framing; falls back to corners for very dense meshes)."""
        sc.frame_set(1)
        dg = bpy.context.evaluated_depsgraph_get()
        pts = []
        for o in sc.objects:
            if o.type == "MESH" and o.name not in keep and not o.hide_render:
                ev = o.evaluated_get(dg)
                mw = ev.matrix_world
                me = ev.data
                if verts and 0 < len(me.vertices) <= 20000:
                    pts += [mw @ v.co for v in me.vertices]
                else:
                    pts += [mw @ Vector(c) for c in ev.bound_box]
        return pts

    def bounds(pts):
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return lo, hi

    def run_job():
        job = json.load(open(sys.argv[sys.argv.index("--") + 1]))
        sc, cam, keep = setup_scene(400)
        for spec in job["specs"]:
            clear_items(sc, keep)
            err = build_item(spec)
            if err:
                print("FAIL", spec, err)
                continue
            pts = item_points(sc, keep)
            if not pts:
                print("FAIL", spec, "no geometry")
                continue
            lo, hi = bounds(pts)
            c, dims = (lo + hi) / 2, hi - lo
            r = max(dims.length / 2, 0.05)
            d = Vector((0.55, 1.0, 0.45)).normalized()
            cam.location = c + d * (r / math.sin(HALF_FOV) * 1.02)
            cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(job["outdir"], file_name(spec))
            bpy.ops.render.render(write_still=True)
            print("\nSIZE", spec, json.dumps([round(v, 2) for v in dims]), flush=True)   # own line (see render())

    if __name__ == "__main__":
        run_job()
