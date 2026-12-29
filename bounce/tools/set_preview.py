"""Still pictures of a set (to look at and approve sets without staging a video).

    python bounce/tools/set_preview.py <outdir> <set_name> [<set_name> ...]
    python bounce/tools/set_preview.py <outdir> --look '{"v2": true, "base": "night"}' --suffix _v2night maze_hall

Writes <outdir>/<set>_front.jpg (the default camera side, az 0), <set>_back.jpg (reverse angle) and
<set>_wide.jpg (high 3/4 overview), 540x960 like the videos. A grey 5-stud stand-in at the origin shows the scale.
--look: a look name or a JSON dict of look keys, as a beat's "look" (default: the set's own look); --suffix goes
after the view name (<set>_front<suffix>.jpg); --cams '{"plaza": [[x, y, z], [tx, ty, tz], lens]}' adds more views
(<set>_plaza<suffix>.jpg). Without them nothing changes.
Runs one Blender process per set (so one broken set can't spoil the rest). Built with the same set builder and
look as the real renderer (render/sets.py); bloom and grade are left out, exposure is kept.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
VIEWS = ("front", "back", "wide")

try:
    import bpy  # noqa: F401
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False


def _settings():
    import importlib.util
    spec = importlib.util.spec_from_file_location("settings", os.path.join(ROOT, "settings.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def render_sets(outdir, names, log=print, look=None, suffix="", cams=None):
    """Render every set in names; returns the names that failed. look: a look name or dict (None = the set's own)."""
    sys.path.insert(0, os.path.join(B, "core"))
    import setinfo
    exe = _settings().blender_exe()
    os.makedirs(outdir, exist_ok=True)
    failed = []
    for i, name in enumerate(names, 1):
        info = setinfo.get(name)
        job = dict(set=name, stage=list(info.get("stage", (-10, -10, 10, 10))), outdir=os.path.abspath(outdir))
        if look is not None:
            job["look"] = look
        if suffix:
            job["suffix"] = suffix
        if cams:
            job["cams"] = cams
        log("set %d/%d: %s" % (i, len(names), name))
        r = subprocess.run([exe, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", json.dumps(job)],
                           capture_output=True, text=True, encoding="utf8", errors="replace")
        if r.returncode != 0 or not all(os.path.exists(os.path.join(outdir, "%s_%s%s.jpg" % (name, v, suffix)))
                                        for v in VIEWS):
            failed.append(name)
            err = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()][-6:]
            log("  FAILED: " + " | ".join(err))
    return failed


if not IN_BLENDER:
    if __name__ == "__main__":
        args, look, suffix, cams = sys.argv[1:], None, "", None
        for flag in ("--look", "--suffix", "--cams"):
            if flag in args:
                i = args.index(flag)
                val = args[i + 1]
                del args[i:i + 2]
                if flag == "--suffix":
                    suffix = val
                elif flag == "--cams":
                    cams = json.loads(val)
                else:
                    look = json.loads(val) if val.strip().startswith("{") else val
        if len(args) < 2:
            sys.exit(__doc__)
        bad = render_sets(args[0], args[1:], look=look, suffix=suffix, cams=cams)
        sys.exit(1 if bad else 0)
else:
    import math
    from mathutils import Vector

    sys.path.insert(0, os.path.join(ROOT, "blender"))
    sys.path.insert(0, os.path.join(B, "render"))
    import sets as bsets  # noqa: E402

    job = json.loads(sys.argv[sys.argv.index("--") + 1])
    NAME, OUT = job["set"], job["outdir"]
    x0, y0, x1, y1 = job["stage"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    LOOK = bsets.look_for(NAME, job.get("look"))
    SUFFIX = job.get("suffix", "")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 540, 960
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 16
    for attr, val in (("use_shadows", True), ("use_fast_gi", True), ("shadow_resolution_scale", 0.5)):
        try:
            setattr(scene.eevee, attr, val)
        except Exception:
            pass
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = LOOK.get("exposure", 0.0)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24.0
    cam.data.clip_start = 0.1
    cam.data.clip_end = 5000
    cam.rotation_mode = "QUATERNION"

    bsets.build(NAME, scene, LOOK)
    bsets.finish(LOOK)

    # the floor under the origin, same rule as the renderer's _ground_z: highest hit just below 0.6, else 0
    dg = bpy.context.evaluated_depsgraph_get()
    gz = 0.0
    for dx, dy in ((1.9, 0), (-1.9, 0), (0, 1.9), (0, -1.9)):
        ok, loc, *_ = scene.ray_cast(dg, (dx, dy, 0.6), (0, 0, -1), distance=1.2)
        if ok:
            gz = max(gz, loc[2])

    # grey R6 stand-in, 5 studs tall, facing the default camera (+y)
    grey = bsets.mat("standin", "#c9ced8", 0.6)
    for part, loc_, size in (("leg_l", (-0.5, 0, 1.0), (1, 1, 2)), ("leg_r", (0.5, 0, 1.0), (1, 1, 2)),
                             ("torso", (0, 0, 3.0), (2, 1, 2)), ("arm_l", (-1.5, 0, 3.0), (1, 1, 2)),
                             ("arm_r", (1.5, 0, 3.0), (1, 1, 2)), ("head", (0, 0, 4.6), (1.2, 1.2, 1.2))):
        bsets.box("standin_" + part, (loc_[0], loc_[1], loc_[2] + gz), size, grey)

    w, d = x1 - x0, y1 - y0
    near = max(16.0, min(d / 2 + 12.0, 34.0))
    R = max(30.0, min(max(w, d) * 0.9 + 20.0, 90.0))
    views = dict(
        front=((cx, cy + near, gz + 7.0), (cx, cy, gz + 3.0), 22),
        back=((cx, cy - near, gz + 7.0), (cx, cy, gz + 3.0), 22),
        wide=((cx + 0.5 * R, cy + 0.8 * R, gz + 0.8 * R), (cx, cy, gz), 24),
    )
    for k, (p_, t_, l_) in (job.get("cams") or {}).items():        # --cams: extra views
        views[k] = (tuple(p_), tuple(t_), l_)
    for view, (pos, target, lens) in views.items():
        cam.location = pos
        cam.rotation_quaternion = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")
        cam.data.lens = lens
        bsets.update_cutaways(pos, target)        # indoor sets: hide the wall the camera stands behind
        dv = [target[i] - pos[i] for i in range(3)]
        n = max(1e-6, sum(v * v for v in dv) ** 0.5)
        end = [target[i] - dv[i] / n * 1.2 for i in range(3)]
        for g in bsets.OCCLUDERS:                  # free-standing props between camera and stand-in
            hide = bsets._seg_hits_box(pos, end, g["lo"], g["hi"])
            for o in g["objs"]:
                for oo in bsets._all_children(o):
                    oo.hide_render = hide
        scene.render.filepath = os.path.join(OUT, "%s_%s%s.jpg" % (NAME, view, SUFFIX))
        bpy.ops.render.render(write_still=True)
    print("SET_PREVIEW_OK", NAME, math.floor(gz * 100) / 100)
