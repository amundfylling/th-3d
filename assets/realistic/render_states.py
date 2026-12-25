"""Draws scene states with Cycles (docs/realistic-render.md). Run by scripts/video/realistic.ts.

    blender -b <scene.blend> --disable-autoexec -P assets/realistic/render_states.py -- job.json

job.json: {"width", "height", "samples", "noise_threshold", "shutter_frames", "look", "states": [{"key", "out", "poses": [open, middle, close]}]}
A pose is {"figures": {id: 4x4 row-major world matrix in mm}, "puck": [x, y, z], "camera": {positionMm, targetMm, fovDeg}}, the
output of the pure evaluator (src/model/shutter.ts). Nothing is simulated or interpolated here except the straight blend
between the three moments of the exposure, which is the motion blur.
After each picture one line `[state] {json}` reports the pose and camera Blender actually used, for the caller to compare.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
look = job["look"]
S = bpy.context.scene
D = bpy.data
MM = 0.001
FRAME = 10  # the picture is taken around this frame; the exposure opens and closes at FRAME -/+ shutter / 2

# ---- renderer
S.render.engine = "CYCLES"
cy = S.cycles
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL" if sys.platform == "darwin" else "NONE"
prefs.get_devices()
gpu = [d for d in prefs.devices if d.type == "METAL"]
for d in prefs.devices:
    d.use = d.type == "METAL"
cy.device = "GPU" if gpu else "CPU"
cy.samples = job["samples"]
cy.use_adaptive_sampling = True
cy.adaptive_threshold = job["noise_threshold"]
cy.adaptive_min_samples = min(16, job["samples"])
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
if hasattr(cy, "denoising_use_gpu"):
    cy.denoising_use_gpu = bool(gpu)
cy.seed = 21
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 8, 3, 4, 4, 12
cy.caustics_reflective = cy.caustics_refractive = False
cy.sample_clamp_indirect = 6.0
S.render.use_persistent_data = True
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = job["width"], job["height"], 100
S.render.film_transparent = False
S.render.image_settings.file_format = "PNG"
S.render.image_settings.color_mode = "RGB"
S.render.image_settings.color_depth = "8"
S.render.image_settings.compression = 30
S.display_settings.display_device = "sRGB"
S.view_settings.view_transform = look["film"]["view_transform"]
try:
    S.view_settings.look = look["film"]["look"]
except TypeError as e:
    print("[look]", e)
S.view_settings.exposure = look["film"]["exposure"]
S.render.use_motion_blur = job["shutter_frames"] > 0
S.render.motion_blur_shutter = job["shutter_frames"] or 0.5
S.render.motion_blur_position = "CENTER"

# ---- camera: a real lens. The picture keeps the pure camera's field of view exactly; only focus is added
cam_data = D.cameras.new("Shot")
cam = D.objects.new("Shot", cam_data)
S.collection.objects.link(cam)
S.camera = cam
cam_data.sensor_fit = "VERTICAL"
cam_data.sensor_height = look["camera"]["sensor_height_mm"]
cam_data.clip_start, cam_data.clip_end = 0.004, 50
cam_data.dof.use_dof = look["camera"]["f_number"] > 0
if cam_data.dof.use_dof:
    cam_data.dof.aperture_fstop = look["camera"]["f_number"]
    cam_data.dof.aperture_blades = 0


def lens_for(fov_deg):
    return cam_data.sensor_height / (2 * math.tan(math.radians(fov_deg) / 2))


def camera_matrix(v):
    p, t = Vector(v["positionMm"]) * MM, Vector(v["targetMm"]) * MM
    back = (p - t).normalized()
    right = Vector((0, 0, 1)).cross(back).normalized()
    up = back.cross(right)
    m = Matrix((right, up, back)).transposed().to_4x4()
    m.translation = p
    return m


FIGURES = {o.name.removeprefix("Figure."): o for o in D.objects if o.name.startswith("Figure.")}
PUCK = D.objects["Puck"]
REST = {o.name: o.matrix_world.copy() for o in [*FIGURES.values(), PUCK]}
for o in [*FIGURES.values(), PUCK, cam]:
    o.rotation_mode = "QUATERNION"
    o.animation_data_clear()


def figure_matrix(rows):
    m = Matrix([rows[i * 4:i * 4 + 4] for i in range(4)])
    m.translation = m.translation * MM
    return m


def curves(ob):
    """F-curves of an object's action, in old and layered actions."""
    act = ob.animation_data.action if ob.animation_data else None
    if act is None:
        return []
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [c for la in act.layers for st in la.strips for bag in st.channelbags for c in bag.fcurves]


def set_track(ob, mats, times):
    """Fixed pose, or straight keys at the exposure's open, middle and close."""
    ob.animation_data_clear()
    prev = None
    moving = any((a.translation - mats[1].translation).length > 1e-7 or a.to_quaternion().rotation_difference(mats[1].to_quaternion()).angle > 1e-5 for a in mats)
    for m, t in zip(mats, times) if moving else [(mats[1], FRAME)]:
        q = m.to_quaternion()
        if prev is not None:
            q.make_compatible(prev)
        prev = q
        ob.location, ob.rotation_quaternion = m.translation, q
        if moving:
            ob.keyframe_insert("location", frame=t)
            ob.keyframe_insert("rotation_quaternion", frame=t)
    if moving:
        for c in curves(ob):
            for k in c.keyframe_points:
                k.interpolation = "LINEAR"
    return moving


half = job["shutter_frames"] / 2
TIMES = (FRAME - half, FRAME, FRAME + half)
print("[device] " + json.dumps({"device": cy.device, "names": [d.name for d in gpu], "blender": bpy.app.version_string}), flush=True)
for n, st in enumerate(job["states"]):
    t0 = time.time()
    S.frame_set(FRAME)
    o3 = st["poses"]
    moving = []
    for pid, ob in FIGURES.items():
        mats = [figure_matrix(p["figures"][pid]) if pid in p["figures"] else REST[ob.name] for p in o3]
        if set_track(ob, mats, TIMES):
            moving.append(pid)
    base = REST["Puck"].to_quaternion().to_matrix().to_4x4()
    if set_track(PUCK, [Matrix.Translation(Vector(p["puck"]) * MM) @ base for p in o3], TIMES):
        moving.append("puck")
    set_track(cam, [camera_matrix(p["camera"]) for p in o3], TIMES)
    v = o3[1]["camera"]
    cam_data.lens = lens_for(v["fovDeg"])
    cam_data.dof.focus_distance = (Vector(v["positionMm"]) - Vector(st.get("focus_mm") or v["targetMm"])).length * MM
    S.frame_set(FRAME)
    bpy.context.view_layer.update()
    worst = 0.0
    for pid, rows in o3[1]["figures"].items():
        a, b = FIGURES[pid].matrix_world, figure_matrix(rows)
        worst = max(worst, (a.translation - b.translation).length / MM, math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle))
    worst = max(worst, (PUCK.matrix_world.translation / MM - Vector(o3[1]["puck"])).length)
    cworst = max((cam.matrix_world.translation / MM - Vector(v["positionMm"])).length, abs(math.degrees(2 * math.atan(cam_data.sensor_height / (2 * cam_data.lens))) - v["fovDeg"]))
    out = Path(st["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    S.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print("[state] " + json.dumps({"n": n, "key": st["key"], "readback_max_diff": worst, "camera_max_diff_mm": cworst, "moving": moving, "seconds": round(time.time() - t0, 2)}), flush=True)
