"""A set as a 3D model for the dashboard's 3D viewer (spin around a set in the browser, three.js).

    python bounce/tools/set_glb.py <outdir> <set_name> [<set_name> ...]
    python bounce/tools/set_glb.py <outdir> --look '{"v2": true}' maze_hall      (one of the set's looks, #95)

Writes <outdir>/<set>.glb (the set's meshes and colours) and <outdir>/<set>_3d.json (what the viewer needs to light and
frame it: sky colours, sun, ambient, lamps, the stage area, the floor height, camera presets and the cutaway walls),
both in three.js axes (y up: Blender (x, y, z) -> (x, z, -y)). Built with the same set builder as the renderer and
set_preview.py; haze, bloom and grade are left out, and only simple (Principled / Emission) materials carry over, so
it shows the shapes, sizes and base colours, not the final look. Runs one Blender process per set.

The dashboard builds these on demand (Assets > Sets > 3D) into bounce/out/previews/sets/ and rebuilds one when it's
older than its sources (stale()). A look other than the set's own (--look, a look name, names joined by "+" or JSON as
a beat's "look" takes it) goes to <set>__<slug>.glb + <set>__<slug>_3d.json (slug: core/setlooks.py, e.g. overgrown-v2),
so the viewer can show the v2 / overgrown dressing and the look's light.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
RENDER = os.path.join(B, "render")

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def paths(outdir, name, slug=""):
    """(<set>.glb, <set>_3d.json); in another look (slug from core/setlooks.py) <set>__<slug>.glb / _3d.json."""
    stem = name + ("__" + slug if slug else "")
    return os.path.join(outdir, stem + ".glb"), os.path.join(outdir, stem + "_3d.json")


def sources(name):
    """Files whose change makes a set's model out of date: this tool, the set builders and the saved set's files
    (+ render/maze_kit.py for the maze sets)."""
    base = name[:-6] if name.endswith("_night") and name != "baseplate_night" else name
    out = [os.path.abspath(__file__), os.path.join(RENDER, "sets.py"), os.path.join(RENDER, "sets_school.py")]
    if base.startswith("maze_"):
        out.append(os.path.join(RENDER, "maze_kit.py"))
    for n in {name, base}:
        out += [os.path.join(RENDER, "setlib", n + ext) for ext in (".py", ".json")]
    return [p for p in out if os.path.exists(p)]


def stale(outdir, name, slug=""):
    glb, meta = paths(outdir, name, slug)
    if not (os.path.exists(glb) and os.path.exists(meta)):
        return True
    made = min(os.path.getmtime(glb), os.path.getmtime(meta))
    return any(os.path.getmtime(p) > made for p in sources(name))


def _settings():
    import importlib.util
    spec = importlib.util.spec_from_file_location("settings", os.path.join(ROOT, "settings.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def export_sets(outdir, names, log=print, look=None):
    """Export every set in names (in look: a beat's "look"; None = each set's own); returns the names that failed."""
    sys.path.insert(0, os.path.join(B, "core"))
    import setinfo
    import setlooks
    exe = _settings().blender_exe()
    os.makedirs(outdir, exist_ok=True)
    failed = []
    for i, name in enumerate(names, 1):
        info = setinfo.get(name)
        slug = setlooks.slug(name, look) if look is not None else ""
        job = dict(set=name, stage=list(info.get("stage", (-10, -10, 10, 10))), outdir=os.path.abspath(outdir),
                   look=setlooks.norm(name, look) if slug else None, slug=slug)
        log("3D set %d/%d: %s%s" % (i, len(names), name, " in look " + slug if slug else ""))
        for p in paths(outdir, name, slug):    # never leave yesterday's model behind a failed export
            if os.path.exists(p):
                os.remove(p)
        r = subprocess.run([exe, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", json.dumps(job)],
                           capture_output=True, text=True, encoding="utf8", errors="replace")
        if r.returncode != 0 or not all(os.path.exists(p) for p in paths(outdir, name, slug)):
            failed.append(name)
            err = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()][-6:]
            log("  FAILED: " + " | ".join(err))
    return failed


if not IN_BLENDER:
    if __name__ == "__main__":
        argv, look = sys.argv[1:], None
        if "--look" in argv:
            i = argv.index("--look")
            sys.path.insert(0, os.path.join(B, "core"))
            import setlooks
            look = setlooks.parse(argv[i + 1])
            del argv[i:i + 2]
        if len(argv) < 2:
            sys.exit(__doc__)
        bad = export_sets(argv[0], argv[1:], look=look)
        sys.exit(1 if bad else 0)
else:
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    sys.path.insert(0, RENDER)
    import sets as bsets  # noqa: E402

    def y_up(v):
        """Blender z-up -> three.js / glTF y-up."""
        return [round(float(v[0]), 4), round(float(v[2]), 4), round(-float(v[1]), 4)]

    def lin(c):
        return [round(float(x), 5) for x in c[:3]]

    # ---- procedural colour -> something the viewer can draw
    # glTF carries one colour or a UV-mapped image per material; the set builders paint floors and grounds with
    # node patterns in object space instead (sets.py tex_mat / baseplate / _noise_mat / _brick_mat,
    # sets_school.checker_mat). Each such material gets a plain representative colour (what glTF exports) and,
    # for checkers and object-space images, a description the viewer redraws in a shader (meta "patterns").

    def _src(sock):
        return sock.links[0].from_socket if sock.is_linked else None

    def _image_file(img, texdir):
        """The image as a file under texdir (copied, or written for generated ones); its name there, or None."""
        import shutil
        import numpy as np
        os.makedirs(texdir, exist_ok=True)
        path = bpy.path.abspath(img.filepath) if img.filepath else ""
        if path and os.path.exists(path) and not img.packed_file:
            dst = os.path.join(texdir, os.path.basename(path))
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(path):
                shutil.copyfile(path, dst)
            return os.path.basename(dst)
        w, h = img.size
        if not w or not h:
            return None
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        if img.is_float:                       # float buffers hold linear values: encode to sRGB bytes
            c = np.clip(px[:, :3], 0, 1)
            px[:, :3] = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)
        out = bpy.data.images.new(img.name + "_out", w, h, alpha=False)
        out.pixels.foreach_set(np.clip(px, 0, 1).ravel())
        name = bpy.path.clean_name(img.name) + ".png"
        out.filepath_raw = os.path.join(texdir, name)
        out.file_format = "PNG"
        out.save()
        bpy.data.images.remove(out)
        return name

    def _mean_linear(img):
        import numpy as np
        px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
        img.pixels.foreach_get(px)
        c = px.reshape(-1, 4)[:, :3].mean(0)
        if not img.is_float and img.colorspace_settings.name.lower().startswith("srgb"):
            c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return [float(x) for x in c]

    def _object_mapping(vec_sock):
        """(scale xyz, location xyz) when a texture reads Object coordinates (straight or through a Mapping)."""
        s = _src(vec_sock)
        if s is None:
            return None
        n = s.node
        if n.type == "TEX_COORD" and s.name == "Object":
            return [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]
        if n.type == "MAPPING" and n.vector_type == "POINT":
            inner = _src(n.inputs["Vector"])
            if inner is not None and inner.node.type == "TEX_COORD" and inner.name == "Object" \
                    and not any(abs(r) > 1e-6 for r in n.inputs["Rotation"].default_value):
                return list(n.inputs["Scale"].default_value), list(n.inputs["Location"].default_value)
        return None

    def patterns_for_viewer(texdir):
        found = {}
        for m in bpy.data.materials:
            if not m.use_nodes:
                continue
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
                continue
            sock = bsdf.inputs["Base Color"]
            s, steps, flat, pat = _src(sock), [], None, None
            while s is not None:                    # peel tint / brightness steps off an image
                n = s.node
                if n.type == "BRIGHTCONTRAST" and not n.inputs["Contrast"].is_linked:
                    steps.append(dict(op="bright", v=float(n.inputs["Bright"].default_value)))
                    s = _src(n.inputs["Color"])
                elif n.type == "MIX" and n.data_type == "RGBA" and not n.inputs[0].is_linked \
                        and n.inputs[6].is_linked and not n.inputs[7].is_linked:
                    steps.append(dict(op="tint", blend=n.blend_type.lower(), f=float(n.inputs[0].default_value),
                                      c=lin(n.inputs[7].default_value)))
                    s = _src(n.inputs[6])
                else:
                    break
            n = s.node if s is not None else None
            if n is None:
                continue
            if n.type == "TEX_CHECKER" and not n.inputs["Color1"].is_linked and not n.inputs["Color2"].is_linked:
                c1, c2 = lin(n.inputs["Color1"].default_value), lin(n.inputs["Color2"].default_value)
                flat = [(a + b) / 2 for a, b in zip(c1, c2)]
                mp = _object_mapping(n.inputs["Vector"])
                if mp and not n.inputs["Scale"].is_linked:
                    k = float(n.inputs["Scale"].default_value)
                    pat = dict(kind="checker", c1=c1, c2=c2, scale=[v * k for v in mp[0]], loc=[v * k for v in mp[1]])
            elif n.type == "TEX_IMAGE" and n.image is not None:
                flat = _mean_linear(n.image)
                mp = _object_mapping(n.inputs["Vector"])
                f = _image_file(n.image, texdir) if mp else None
                if f:
                    pat = dict(kind="image", file="tex/" + f, scale=mp[0], loc=mp[1], steps=steps[::-1])
            elif n.type == "VALTORGB":                 # two-colour noise grounds: the ramp's middle
                els = n.color_ramp.elements
                flat = [sum(e.color[i] for e in els) / len(els) for i in range(3)]
            elif n.type == "TEX_BRICK":
                flat = [(a + b) / 2 for a, b in zip(n.inputs["Color1"].default_value[:3],
                                                     n.inputs["Color2"].default_value[:3])]
            if flat is None:
                continue
            m.node_tree.links.remove(sock.links[0])   # export the plain colour, not a half-understood node tree
            sock.default_value = (flat[0], flat[1], flat[2], 1.0)
            # its bump / normal map reads the same object-space mapping; glTF would stretch it over the mesh's UVs
            # instead (one normal-map tile across a whole 1800-stud lawn shows as streaks), so leave it out
            for ln in list(bsdf.inputs["Normal"].links):
                m.node_tree.links.remove(ln)
            if pat:
                found[m.name] = pat
        return found

    job = json.loads(sys.argv[sys.argv.index("--") + 1])
    NAME, OUT = job["set"], job["outdir"]
    x0, y0, x1, y1 = job["stage"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    LOOK = bsets.look_for(NAME, job.get("look"))
    SLUG = job.get("slug", "")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    built = bsets.build(NAME, scene, LOOK)       # no bsets.finish(): the haze is a node trick glTF can't carry
    bpy.context.view_layer.update()

    # the floor under the origin, same rule as set_preview.py / the renderer's _ground_z
    dg = bpy.context.evaluated_depsgraph_get()
    gz = 0.0
    for dx, dy in ((1.9, 0), (-1.9, 0), (0, 1.9), (0, -1.9)):
        ok, loc, *_ = scene.ray_cast(dg, (dx, dy, 0.6), (0, 0, -1), distance=1.2)
        if ok:
            gz = max(gz, loc[2])

    # cutaway walls: tag each object (and its children) with its group, which glTF carries as node "extras"
    cuts = []
    for gi, g in enumerate(bsets.CUTAWAYS):
        planes = [(g["p"], g["n"])] + list(g.get("also", []))
        cuts.append(dict(m=g["m"], planes=[dict(p=y_up(p), n=y_up(n)) for p, n in planes]))
        for o in g["objs"]:
            for oo in bsets._all_children(o):
                oo["cut"] = gi

    # lights: the viewer draws its own (the exporter's light units don't match three.js's); suns by direction
    suns, lamps = [], []
    for o in scene.objects:
        if o.type != "LIGHT" or o.hide_render or o.data.energy <= 0:
            continue
        d = o.data
        if d.type == "SUN":
            z = o.matrix_world.col[2]                  # a sun shines down its -Z: the light comes from +Z
            suns.append(dict(dir=y_up(z), energy=round(d.energy, 3), color=lin(d.color),
                             shadow=bool(getattr(d, "use_shadow", True))))
        else:
            lamp = dict(kind=d.type.lower(), pos=y_up(o.matrix_world.translation), energy=round(d.energy, 2),
                        color=lin(d.color))
            if d.type == "SPOT":
                aim = -o.matrix_world.col[2]
                lamp.update(dir=y_up(aim), angle=round(float(d.spot_size), 4), blend=round(float(d.spot_blend), 3))
            lamps.append(lamp)

    # hidden pieces (night-only props, cut-outs the set builder switched off) stay out of the model
    for o in [o for o in scene.objects if o.hide_render and o.type != "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)

    glb, meta_path = paths(OUT, NAME, SLUG)
    patterns = patterns_for_viewer(os.path.join(OUT, "tex"))
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=False, export_apply=True,
                              export_extras=True, export_yup=True, export_lights=False, export_cameras=False,
                              export_animations=False, export_materials="EXPORT")

    night = bool(built.get("night"))
    day_sky = [(0.0, "#cfe9f6"), (0.06, "#a9d6f6"), (0.25, "#5aa6f2"), (0.7, "#2a78e6")]
    night_sky = [(0.0, "#0f2029"), (0.06, "#08141f"), (0.3, "#040c16"), (1.0, "#02060c")]
    sky = night_sky if night else (LOOK.get("sky") or day_sky)

    # camera presets, from set_preview.py's three views (+ straight down)
    w, d = x1 - x0, y1 - y0
    near = max(16.0, min(d / 2 + 12.0, 34.0))
    R = max(30.0, min(max(w, d) * 0.9 + 20.0, 90.0))
    target = (cx, cy, gz + 3.0)
    views = dict(front=((cx, cy + near, gz + 7.0), target), back=((cx, cy - near, gz + 7.0), target),
                 wide=((cx + 0.5 * R, cy + 0.8 * R, gz + 0.8 * R), (cx, cy, gz)),
                 top=((cx, cy + 0.01, gz + max(w, d) * 1.3 + 12.0), (cx, cy, gz)))
    amb = LOOK.get("ambient") or dict(color="#ffffff", strength=0.5)
    meta = dict(
        set=NAME, look=LOOK.get("name", ""), slug=SLUG, night=night, exposure=float(LOOK.get("exposure", 0.0)),
        sky=[[float(p), c] for p, c in sky], ambient=dict(color=amb["color"], strength=float(amb["strength"])),
        suns=suns, lamps=lamps, ground=round(gz, 3),
        stage=dict(x0=x0, x1=x1, z0=-y1, z1=-y0),
        views={k: dict(pos=y_up(p), target=y_up(t)) for k, (p, t) in views.items()},
        cutaways=cuts, patterns=patterns,
    )
    with open(meta_path, "w", encoding="utf8") as f:
        json.dump(meta, f, indent=1)
    print("SET_GLB_OK", NAME, "%d cutaway group(s), %d lamp(s)" % (len(cuts), len(lamps)))
