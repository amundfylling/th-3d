"""Builds the realistic scene from the committed one (docs/realistic-render.md). Run by scripts/video.ts --look realistic.

    blender -b --disable-autoexec --factory-startup -P assets/realistic/build_scene.py -- out/realistic/scene.blend

Taken unchanged from assets/scene/full_static_appearance.blend: the goals, the end screens, the twelve figures with their back
prints, and the puck, all at their places. The ice keeps its outline and slots, redrawn smooth (the largest move is printed).
Replaced or added, for the eye only:
  - materials: glossy printed ice with fine scratches, moulded plastic that lets a little light in, clear acrylic, steel;
  - the frame: one smooth black moulding with a rounded rail around the white board strip (the old one was grey boxes);
  - score counters, rods with red handles, legs, the table it stands on, and the light of a room.
Sizes of the added parts are read off the official photos (stiga_se_fi_overhead, side_a, oblique_a) and ASSUMED. No sponsor or
product print is added (user decision D6).
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[2]
TEX = REPO / "assets" / "realistic" / "textures"
LOOK = json.loads((REPO / "assets" / "realistic" / "look.json").read_text())
OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
G = json.loads((REPO / "data" / "geometry.json").read_text())
MM = 0.001


def srgb(*c):
    c = np.asarray(c, float) / 255
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


# ------------------------------------------------------------------ materials
class Mat:
    """A principled material with a few node helpers."""

    def __init__(self, name, base=(0.8, 0.8, 0.8), rough=0.4, **inputs):
        old = bpy.data.materials.get(name)
        if old:
            bpy.data.materials.remove(old)
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.b = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.out = next(n for n in self.nt.nodes if n.type == "OUTPUT_MATERIAL")
        self.b.inputs["Base Color"].default_value = (*base, 1)
        self.b.inputs["Roughness"].default_value = rough
        for k, v in inputs.items():
            self.b.inputs[k.replace("_", " ")].default_value = v

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def image(self, path, colour=True, uv=None):
        t = self.node("ShaderNodeTexImage", interpolation="Cubic" if colour else "Linear")
        t.image = bpy.data.images.load(str(path), check_existing=True)
        if not colour:
            t.image.colorspace_settings.name = "Non-Color"
        if uv is not None:
            self.link(uv, t.inputs["Vector"])
        return t

    def noise(self, scale, detail=2.0, coord="Object", rough=0.5):
        tc = self.node("ShaderNodeTexCoord")
        n = self.node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        self.link(tc.outputs[coord], n.inputs["Vector"])
        return n

    def remap(self, socket, lo, hi, from_lo=0.0, from_hi=1.0):
        r = self.node("ShaderNodeMapRange")
        r.inputs["From Min"].default_value = from_lo
        r.inputs["From Max"].default_value = from_hi
        r.inputs["To Min"].default_value = lo
        r.inputs["To Max"].default_value = hi
        self.link(socket, r.inputs["Value"])
        return r.outputs["Result"]

    def bump(self, height, distance_mm, strength=1.0, chain=None):
        """Bump from a 0-1 height; `distance_mm` is the relief at full height."""
        n = self.node("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = distance_mm * MM
        self.link(height, n.inputs["Height"])
        if chain is not None:
            self.link(chain, n.inputs["Normal"])
        return n.outputs["Normal"]

    def normal(self, socket):
        self.link(socket, self.b.inputs["Normal"])
        if "Coat Normal" in self.b.inputs:
            self.link(socket, self.b.inputs["Coat Normal"])


def moulded(name, colour, rough, sss=0.0, sss_mm=1.5, coat=0.0, relief_mm=0.012, vary=0.07):
    """Moulded, painted plastic: slightly uneven gloss and surface, a little light carried under the surface."""
    m = Mat(name, colour, rough)
    if sss:
        m.b.inputs["Subsurface Weight"].default_value = sss
        m.b.inputs["Subsurface Radius"].default_value = tuple(max(0.25, c / max(colour)) for c in colour)
        m.b.inputs["Subsurface Scale"].default_value = sss_mm * MM
    if coat:
        m.b.inputs["Coat Weight"].default_value = coat
        m.b.inputs["Coat Roughness"].default_value = max(0.05, rough * 0.5)
    n = m.noise(260.0, 3.0)
    m.link(m.remap(n.outputs[0], rough - vary, rough + vary, 0.3, 0.7), m.b.inputs["Roughness"])
    fine = m.noise(900.0, 2.0)
    m.normal(m.bump(fine.outputs[0], relief_mm))
    return m.m


C = {k: srgb(*v) for k, v in LOOK["colours_srgb"].items()}


def ice_material():
    L = LOOK["ice"]
    m = Mat("real_ice", rough=L["roughness"], IOR=1.49)
    uv = m.node("ShaderNodeUVMap", uv_map="UVMap").outputs["UV"]
    tint = m.node("ShaderNodeVectorMath", operation="SCALE")
    tint.inputs["Scale"].default_value = L["tint"]
    m.link(m.image(TEX / "ice_print.png", uv=uv).outputs["Color"], tint.inputs[0])
    m.link(tint.outputs[0], m.b.inputs["Base Color"])
    m.b.inputs["Coat Weight"].default_value = L["coat"]  # the laminate over the print
    m.b.inputs["Coat Roughness"].default_value = L["roughness"] * 0.6
    wear = m.image(TEX / "ice_wear.png", colour=False, uv=uv).outputs["Color"]
    cloud = m.noise(9.0, 4.0)
    base = m.remap(cloud.outputs[0], L["roughness"] * 0.7, L["roughness"] * 1.5, 0.3, 0.7)
    add = m.node("ShaderNodeMath", operation="MULTIPLY_ADD")
    m.link(wear, add.inputs[0])
    add.inputs[1].default_value = L["scratch_roughness"]
    m.link(base, add.inputs[2])
    m.link(add.outputs[0], m.b.inputs["Roughness"])
    # the sheet is thin plastic on a frame: never perfectly flat, so reflections bend a little
    wave = m.noise(5.5, 1.0)
    n = m.bump(wave.outputs[0], L["wave_mm"])
    inv = m.node("ShaderNodeMath", operation="SUBTRACT")
    inv.inputs[0].default_value = 1.0
    m.link(wear, inv.inputs[1])
    m.normal(m.bump(inv.outputs[0], L["scratch_mm"], chain=n))
    return m.m


def acrylic():
    """Clear sheet: see-through, mirror-like at a flat angle, brighter along its cut edges. Light passes without noise."""
    m = Mat("real_acrylic")
    tr = m.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.955, 0.965, 0.97, 1)
    gl = m.node("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.035
    fr = m.node("ShaderNodeFresnel")
    # the see-through shader does not bend light, so the way out of the sheet must reflect as little as the way in: undo the
    # node's own flip on back faces, or the curved ends turn into black mirrors
    geo = m.node("ShaderNodeNewGeometry")
    m.link(m.remap(geo.outputs["Backfacing"], 1.45, 1 / 1.45), fr.inputs["IOR"])
    wave = m.noise(14.0, 1.0)
    nrm = m.bump(wave.outputs[0], 0.5)
    m.link(nrm, gl.inputs["Normal"])
    m.link(nrm, fr.inputs["Normal"])
    mix = m.node("ShaderNodeMixShader")
    m.link(fr.outputs[0], mix.inputs[0])
    m.link(tr.outputs[0], mix.inputs[1])
    m.link(gl.outputs[0], mix.inputs[2])
    m.link(mix.outputs[0], m.out.inputs["Surface"])
    return m.m


def acrylic_edge():
    return Mat("real_acrylic_edge", srgb(214, 224, 230), 0.25, Emission_Color=(0.8, 0.9, 1, 1), Emission_Strength=0.05).m


def table_wood():
    L = LOOK["table"]
    m = Mat("real_table", rough=0.42)
    tc = m.node("ShaderNodeTexCoord")
    mp = m.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 14.0, 1.0)
    m.link(tc.outputs["Object"], mp.inputs["Vector"])
    big = m.node("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = 3.0
    big.inputs["Detail"].default_value = 8.0
    big.inputs["Roughness"].default_value = 0.62
    big.inputs["Distortion"].default_value = 0.6
    m.link(mp.outputs["Vector"], big.inputs["Vector"])
    ramp = m.node("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.72
    ramp.color_ramp.elements[0].color = (*srgb(*L["dark_srgb"]), 1)
    ramp.color_ramp.elements[1].color = (*srgb(*L["light_srgb"]), 1)
    m.link(big.outputs[0], ramp.inputs["Fac"])
    m.link(ramp.outputs["Color"], m.b.inputs["Base Color"])
    m.link(m.remap(big.outputs[0], 0.5, 0.3, 0.3, 0.7), m.b.inputs["Roughness"])
    m.normal(m.bump(big.outputs[0], 0.35))
    return m.m


# ------------------------------------------------------------------ geometry helpers
def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh(name, verts, faces, mats, smooth=True, face_mats=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c * MM for c in v) for v in verts], [], faces)
    me.validate()
    for m in mats:
        me.materials.append(m)
    if face_mats is not None:
        me.polygons.foreach_set("material_index", face_mats)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    me.update()
    return link(bpy.data.objects.new(name, me))


def boundary():
    """The inner board boundary (mm), counter-clockwise, evenly spaced and lightly smoothed, with outward normals."""
    p = np.array(G["board"]["inner_boundary"]["world"]["points_mm"], float)
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        p = p[::-1]
    d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    q = np.vstack([p, p[:1]])
    u = np.linspace(0, s[-1], 900, endpoint=False)
    p = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
    k = np.exp(-0.5 * (np.arange(-40, 41) / 12.0) ** 2)
    k /= k.sum()
    n = len(p)
    low = lambda q: np.stack([np.convolve(np.concatenate([q[-40:, i], q[:, i], q[:40, i]]), k, "valid") for i in (0, 1)], 1)
    # low-pass the traced outline without shrinking its corners (the residual is smoothed and added back)
    sm = low(p)
    for _ in range(4):
        sm = sm + low(p - sm)
    print("outline smoothing, largest move (mm):", round(float(np.linalg.norm(sm - p, axis=1).max()), 3))
    t = np.roll(sm, -1, 0) - np.roll(sm, 1, 0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    return sm, np.stack([t[:, 1], -t[:, 0]], 1), n


def arc(cx, cz, r, a0, a1, n=5):
    return [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]


def sweep(name, profile, mats, face_mat, closed_profile=False):
    """Sweeps a profile of (offset outward, z) mm around the inner board boundary."""
    p, nr, n = boundary()
    k = len(profile)
    verts = [(*(p[i] + nr[i] * o), z) for i in range(n) for o, z in profile]
    segs = k if closed_profile else k - 1
    faces, fm = [], []
    for i in range(n):
        j = (i + 1) % n
        for a in range(segs):
            b = (a + 1) % k
            faces.append((i * k + a, j * k + a, j * k + b, i * k + b))
            fm.append(face_mat(a))
    return mesh(name, verts, faces, mats, True, fm)


def lathe(name, profile, mat, axis_len_dir=(0, 0, 1), seg=40, ribs=0, rib_depth=0.0):
    """Turned part: profile of (radius, along) mm around local z."""
    verts, faces = [], []
    k = len(profile)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        f = 1 - (rib_depth * (0.5 + 0.5 * math.cos(ribs * a)) if ribs else 0)
        for r, z in profile:
            rr = r * f if r > 0.5 else r
            verts.append((rr * math.cos(a), rr * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        for a in range(k - 1):
            faces.append((i * k + a, j * k + a, j * k + a + 1, i * k + a + 1))
    return mesh(name, verts, faces, [mat])


def box(name, size, at, mat, bevel=0.8):
    x, y, z = (s / 2 for s in size)
    v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh(name, v, f, [mat])
    ob.location = [c * MM for c in at]
    if bevel:
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = bevel * MM, 3
    return ob


# ------------------------------------------------------------------ the scene
bpy.ops.wm.open_mainfile(filepath=str(REPO / "assets" / "scene" / "full_static_appearance.blend"), load_ui=False, use_scripts=False)
D = bpy.data
for im in D.images:  # the committed scene names its pictures by the path of the machine it was built on
    if im.source == "FILE" and "/assets/" in im.filepath:
        im.filepath = str(REPO / "assets" / im.filepath.split("/assets/")[-1])
for o in [o for o in D.objects if o.type in ("LIGHT", "CAMERA") or o.name in ("InnerBoards", "HousingBase", "HousingRim")]:
    D.objects.remove(o)

black = moulded("real_black_plastic", C["frame_black"], 0.34, relief_mm=0.012, vary=0.045)
red_plastic = moulded("real_red_plastic", C["red_plastic"], 0.28, sss=0.12, sss_mm=1.2, coat=0.2)
white_strip = moulded("real_board_strip", C["board_white"], 0.22, coat=0.4, relief_mm=0.004, vary=0.04)
steel = Mat("real_steel", (0.62, 0.62, 0.63), 0.22, Metallic=1.0).m
dark = Mat("real_under_the_ice", (0.006, 0.006, 0.007), 0.7).m

# ice: the same outline and slots as the committed sheet, redrawn without the steps of the tracing, with a softened cut edge
def resample(p, step):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    keep = np.concatenate([[True], np.diff(s) > 1e-6])
    u = np.linspace(0, s[-1], max(8, int(s[-1] / step)))
    return np.stack([np.interp(u, s[keep], p[keep, i]) for i in (0, 1)], 1)


def slot_outline(points, width, sigma_mm=7.0, step=1.0):
    """The traced centre line, smoothed (ends pinned), widened to the traced width with round ends."""
    p = resample(np.array(points, float), step)
    r = int(4 * sigma_mm / step)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) * step / sigma_mm) ** 2)
    k /= k.sum()
    ext = np.vstack([2 * p[0] - p[1:][: r][::-1], p, 2 * p[-1] - p[:-1][::-1][: r]])
    if len(ext) != len(p) + 2 * r:  # a line shorter than the filter: leave it as traced
        q = p
    else:
        q = np.stack([np.convolve(ext[:, i], k, "valid") for i in (0, 1)], 1)
    t = np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nr = np.stack([-t[:, 1], t[:, 0]], 1)
    h = width / 2
    cap = lambda c, d, n: [c + h * (n * math.cos(x) + d * math.sin(x)) for x in np.linspace(0, math.pi, 14)[1:-1]]
    out = list(q + nr * h) + cap(q[-1], t[-1], nr[-1]) + list((q - nr * h)[::-1]) + cap(q[0], -t[0], -nr[0])
    return np.array(out), float(np.linalg.norm(q - p, axis=1).max())


def rounded(corners, radii, n=8):
    """A polygon with rounded corners."""
    out, c = [], np.array(corners, float)
    for i, r in enumerate(radii):
        a, v, b = c[i - 1], c[i], c[(i + 1) % len(c)]
        da, db = (a - v) / np.linalg.norm(a - v), (b - v) / np.linalg.norm(b - v)
        half = math.acos(np.clip(da @ db, -1, 1)) / 2
        d = r / math.tan(half)
        p0, p2 = v + da * d, v + db * d
        for u in np.linspace(0, 1, n):  # close to an arc for these small radii
            out.append((1 - u) ** 2 * p0 + 2 * u * (1 - u) * v + u * u * p2)
    return np.array(out)


def sheet(name, outer, holes, top, thick, edge):
    cu = D.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = (thick / 2 - edge) * MM, edge * MM, 2, -edge * MM
    for ring in [outer] + holes:
        sp = cu.splines.new("POLY")
        sp.points.add(len(ring) - 1)
        for k, q in enumerate(ring):
            sp.points[k].co = (q[0] * MM, q[1] * MM, 0, 1)
        sp.use_cyclic_u = True
    tmp = link(D.objects.new(name + ".curve", cu))
    me = D.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    D.objects.remove(tmp)
    ob = link(D.objects.new(name, me))
    ob.location.z = (top - thick / 2) * MM
    return ob


old_ice = D.objects["Ice"]
co = np.array([old_ice.matrix_world @ v.co for v in old_ice.data.vertices])
li = np.array([l.vertex_index for l in old_ice.data.loops])
uv0 = np.array([u.uv for u in old_ice.data.uv_layers["UVMap"].data])
up = np.array([p.normal.z > 0.5 for p in old_ice.data.polygons for _ in p.loop_indices])
A = np.c_[co[li[up], :2], np.ones(up.sum())]
uvmap, *_ = np.linalg.lstsq(A, uv0[up], rcond=None)
print("print mapping, largest error (uv):", float(np.abs(A @ uvmap - uv0[up]).max()))
mmpp = abs(next(x for x in G["image_to_world"] if x["id"] == "map.overhead.preview")["matrix"][0])
slots, moved = [], []
for f in G["fixture_paths"]:
    w = next(t for t in G["image_traces"] if t["id"] == f"trace.slot.{f['player_id']}.overhead")["stats"]["width_median_px"] * mmpp
    o, m = slot_outline(f["centreline"]["points_mm"], w)
    slots.append(o)
    moved.append(round(m, 2))
print("slot smoothing, largest move (mm):", moved)
# goal openings: the traced extent, with the straight front, round front corners and slanted sides seen in the overhead photo
goal_holes = [rounded([(s * 289.3, -45.5), (s * 289.3, 45.5), (s * 312, 47.5), (s * 331.5, 22), (s * 331.5, -22), (s * 312, -47.5)][::s], [6, 6, 4, 9, 9, 4][::s]) for s in (1, -1)]
rim = boundary()[0]
ice = sheet("IceSheet", rim, slots + goal_holes, 0.0, 1.5, 0.16)
D.objects.remove(old_ice)
ice.name = "Ice"
me = ice.data
uv = me.uv_layers.new(name="UVMap") if "UVMap" not in me.uv_layers else me.uv_layers["UVMap"]
co = np.array([v.co for v in me.vertices])
li = np.array([l.vertex_index for l in me.loops])
uv.data.foreach_set("uv", (np.c_[co[li, :2], np.ones(len(li))] @ uvmap).astype(np.float32).ravel())
me.materials.clear()
me.materials.append(ice_material())
me.materials.append(Mat("real_ice_edge", srgb(150, 152, 155), 0.35).m)
for p in me.polygons:
    p.material_index = 0 if p.normal.z > 0.9 else 1
    p.use_smooth = p.normal.z < 0.999 and p.normal.z > -0.999
# the black runner plate just under the slots, and the moulded tray under each goal
runner = moulded("real_runner", C["runner"], 0.34, relief_mm=0.003, vary=0.03)
sheet("Real.Runner", rim, goal_holes, -2.6, 1.5, 0.1).data.materials.append(runner)
for s in (1, -1):
    x = lambda v: s * v
    ramp = [(x(287), -48, -3.6), (x(287), 48, -3.6), (x(297), 48, -5.5), (x(297), -48, -5.5), (x(334), 50, -17), (x(334), -50, -17)]
    mesh(f"Real.GoalTray.{s}", ramp, [(0, 1, 2, 3), (3, 2, 4, 5)], [runner], smooth=False)
    for y in (-49.2, 49.2):  # the pegs that hold the goal
        o = lathe(f"Real.GoalPeg.{s}.{y}", [(0, -1), (3.3, -1), (3.3, 1.1), (2.9, 1.5), (1.7, 1.5), (1.5, 1.1), (0, 1.1)], black)
        o.location = (s * 317.3 * MM, y * MM, 0)
sheet("UnderIce", rim, [], -20, 2, 0.1).data.materials.append(dark)

# the frame, one moulding: white strip, black lip, rounded rail, outer wall, foot
H, M = 30.0, 16.0  # rail height above the ice and housing margin: data/geometry.json preview_parameters
strip = [(0.6, -1.5), (0.6, 25.2)]
sweep("Real.BoardStrip", strip, [white_strip], lambda a: 0)
prof = [(-0.4, -1.5), (-0.4, 0.5), (0.1, 1.0), (0.6, 1.3), (0.6, 25.0), (0.15, 25.4)] + arc(1.4, H - 1.4, 1.4, 180, 90) + arc(9.2, H - 2.2, 2.2, 90, 0) + [(11.6, 4.0), (12.0, -30.0), (12.2, -33.0)]
prof += arc(M - 1.6, -36.0, 1.6, 90, 0) + [(M, -51.0)] + arc(M - 2, -51.0, 2.0, 0, -90) + [(4.0, -53.0)]
# (0.6, 1.3) to (0.6, 25.0) is where the white strip sits: leave that face out
k_skip = prof.index((0.6, 1.3))
ob = sweep("Real.Frame", prof, [black], lambda a: 1 if a == k_skip else 0)
ob.data.materials.append(white_strip)
sweep_strip = D.objects["Real.BoardStrip"]
D.objects.remove(sweep_strip)

# goals and end screens keep their meshes
for n in ("Goal.W", "Goal.E"):
    o = D.objects[n]
    o.data.materials.clear()
    o.data.materials.append(red_plastic)
clear, edge = acrylic(), acrylic_edge()
for n in ("EndScreen.W", "EndScreen.E"):
    o = D.objects[n]
    o.data.materials.clear()
    o.data.materials.append(clear)
    o.data.materials.append(edge)
    for p in o.data.polygons:
        p.material_index = 1 if abs(p.normal.z) > 0.7 else 0
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(35))

# figures: same meshes, colours of the committed materials, moulded plastic finish
F = LOOK["figures"]
done = {}
for o in D.objects:
    if o.type != "MESH" or not (o.name.startswith("Figure.") or o.name.startswith("Print.")):
        continue
    for i, old in enumerate(o.data.materials):
        base = old.name.split(".")[0]
        if base.startswith("fig_") and base not in done:
            col = next(n for n in old.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3]
            print("figure colour", base, [round(c, 4) for c in col])
            if base == "fig_stick_metal":
                m = Mat("real_stick", col, 0.26, Metallic=1.0)
                m.normal(m.bump(m.noise(1400.0, 2.0).outputs[0], 0.01))
                done[base] = m.m
            elif base == "fig_recess":
                done[base] = old
            else:
                key = "skin" if "skin" in base else "tan" if "tan" in base else "blue" if "blue" in base else "kit"
                col = tuple(C[base]) if base in C else col
                done[base] = moulded("real_" + base, col, F["roughness"][key], sss=F["subsurface"][key], sss_mm=F["subsurface_mm"], coat=F["coat"], relief_mm=F["relief_mm"])
        if base.startswith("fig_"):
            o.data.materials[i] = done[base]
def soften(me, sigma_mm):
    """Shading only: averages the surface directions over about `sigma_mm`, as paint and moulding do. The shape stays, and
    the metal parts keep their crisp shading."""
    n = len(me.vertices)
    nr = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("normal", nr)
    nr = nr.reshape(-1, 3).astype(float)
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    metal = [i for i, m in enumerate(me.materials) if m.name == "real_stick"]
    keep = np.unique([v for p in me.polygons if p.material_index in metal for v in p.vertices]).astype(int)
    old = nr.copy()
    w = np.maximum(np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1) / MM, 1e-4)
    mean2 = float(np.mean(w ** 2))
    steps = max(1, int(round(2 * sigma_mm ** 2 / mean2)))
    deg = np.bincount(e.ravel(), minlength=n).astype(float)[:, None] + 1
    for _ in range(steps):
        acc = nr.copy()
        for i in range(3):
            acc[:, i] += np.bincount(e[:, 0], nr[e[:, 1], i], n) + np.bincount(e[:, 1], nr[e[:, 0], i], n)
        nr = acc / deg
    nr[keep] = old[keep]
    nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-9)[:, None]
    me.normals_split_custom_set_from_vertices(nr.tolist())
    return steps


soft = {}
for o in D.objects:
    if o.type == "MESH" and o.name.startswith("Figure."):
        s = F["soften_mm"]["goalie" if o.name.endswith("-G") else "skater"]
        if s and o.data.name not in soft:
            soft[o.data.name] = soften(o.data, s)
print("softened shading (mesh: steps):", soft)
for m in D.materials:  # back prints: the ink is as glossy as the paint around it
    if m.name.startswith("print_") and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = F["roughness"]["kit"]

# puck: rubber-like black plastic with the shallow dish of the real one (shading only: outline and height unchanged)
puck = D.objects["Puck"]
pm = Mat("real_puck", C["puck"], 0.38)
pm.link(pm.remap(pm.noise(700.0, 3.0).outputs[0], 0.32, 0.5, 0.3, 0.7), pm.b.inputs["Roughness"])
tc = pm.node("ShaderNodeTexCoord")
sep = pm.node("ShaderNodeSeparateXYZ")
pm.link(tc.outputs["Object"], sep.inputs[0])
flat = pm.node("ShaderNodeCombineXYZ")
pm.link(sep.outputs[0], flat.inputs[0])
pm.link(sep.outputs[1], flat.inputs[1])
ln = pm.node("ShaderNodeVectorMath", operation="LENGTH")
pm.link(flat.outputs[0], ln.inputs[0])
dish = pm.node("ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP")
for k, v in (("From Min", 6.3 * MM), ("From Max", 9.8 * MM), ("To Min", 0.0), ("To Max", 1.0)):
    dish.inputs[k].default_value = v
pm.link(ln.outputs["Value"], dish.inputs["Value"])
b1 = pm.bump(dish.outputs[0], 0.9)
pm.normal(pm.bump(pm.noise(1600.0, 2.0).outputs[0], 0.02, chain=b1))
puck.data.materials.clear()
puck.data.materials.append(pm.m)

# score counters on the long rails (overhead photo: x 74..190 mm on the +y side, the other one turned by 180 degrees)
px = next(x for x in G["image_to_world"] if x["id"] == "map.overhead.preview")["matrix"]
u2x = lambda u, v: px[0] * u + px[1] * v + px[2]
x0, x1 = u2x(3308, 1415), u2x(4475, 1415)
rail_y = max(q[1] for q in G["board"]["inner_boundary"]["world"]["points_mm"]) + 5.5
for s in (1, -1):
    c = ((x0 + x1) / 2 * s, rail_y * s, H + 2.0)
    box(f"Real.Counter.{s}", (x1 - x0, 9.0, 5.0), c, red_plastic, 1.6)
    xs = u2x(4230 if s > 0 else 4230, 1415) * s
    for dx in (-10.5, 10.5):
        box(f"Real.CounterClip.{s}.{dx}", (5.5, 13.5, 7.5), (xs + dx, rail_y * s, H + 2.2), black, 1.0)
    for dy in (-5.6, 5.6):
        box(f"Real.CounterBar.{s}.{dy}", (24.0, 2.6, 7.5), (xs, rail_y * s + dy, H + 2.2), black, 1.0)

# rods: steel, red ribbed handle, black bushing; heights and y read off the W end of the photos, E end by symmetry
ends = [144.0, 89.0, 45.0, -65.0, -106.0, -205.0]
bx, bn, _ = boundary()
for side in (-1, 1):
    for r, y in enumerate(ends):
        yy = y * (1 if side < 0 else -1)
        cand = np.where(np.sign(bx[:, 0]) == side)[0]
        i = cand[np.argmin(np.abs(bx[cand, 1] + bn[cand, 1] * 12 - yy))]
        wall = abs(bx[i, 0] + bn[i, 0] * 12)
        rot = Matrix.Rotation(math.radians(90 * side), 4, "Y")
        base = Matrix.Translation(Vector((side * wall, yy, -18)) * MM)
        rod = lathe(f"Real.Rod.{side}.{r}", [(0, -30), (1.9, -30), (1.9, 44), (1.4, 45), (0, 45)], steel, seg=20)
        rod.matrix_world = base @ rot
        g = lathe(f"Real.Handle.{side}.{r}", [(2.0, 13), (5.6, 13), (6.2, 13.8), (6.2, 42.4), (5.4, 43.4), (2.2, 43.4), (2.0, 42.0)], red_plastic, seg=112, ribs=14, rib_depth=0.09)
        g.matrix_world = base @ rot
        b = lathe(f"Real.Bushing.{side}.{r}", [(2.0, -2), (7.0, -2), (7.0, 3.4), (6.0, 4.6), (2.0, 4.6)], black, seg=32)
        b.matrix_world = base @ rot

# legs with red feet, and the table
for sx in (-1, 1):
    for sy in (-1, 1):
        at = (sx * 262, sy * 243, 0)
        box(f"Real.LegPlate.{sx}.{sy}", (52, 22, 9), (at[0], at[1], -52), black, 2)
        leg = lathe(f"Real.Leg.{sx}.{sy}", [(0, 0), (15, 0), (9, -9), (6.4, -20), (6, -29), (0, -29)], black, seg=32)
        leg.location = Vector((at[0], at[1], -55)) * MM
        foot = lathe(f"Real.Foot.{sx}.{sy}", [(0, 0), (4.5, 0), (4.5, -3), (7.5, -8), (7.5, -10), (0, -10)], red_plastic, seg=32)
        foot.location = Vector((at[0], at[1], -84)) * MM
T = LOOK["table"]
box("Real.Table", T["size_mm"], (T["at_mm"][0], T["at_mm"][1], -94 - T["size_mm"][2] / 2), table_wood(), 2.5)

# ------------------------------------------------------------------ light: a room, a big soft lamp above, a cool window side
W = LOOK["light"]
world = D.worlds.new("RealWorld")
world.use_nodes = True
nt = world.node_tree
bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
hdr = REPO / W["hdri"] if W.get("hdri") else None
if hdr and not hdr.exists():
    raise SystemExit(f"room light {hdr} is missing (docs/realistic-render.md, Set-up)")
if hdr is None:
    hdr = Path(bpy.utils.system_resource("DATAFILES", path="studiolights/world")) / W["bundled_hdri"]
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = D.images.load(str(hdr))
mp = nt.nodes.new("ShaderNodeMapping")
tc = nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value[2] = math.radians(W["hdri_turn_deg"])
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
nt.links.new(env.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = W["hdri_strength"]
bpy.context.scene.world = world
for a in W["areas"]:
    li = D.lights.new(a["name"], "AREA")
    li.shape, li.size, li.size_y = "RECTANGLE", a["size_m"][0], a["size_m"][1]
    li.energy = a["watt"]
    li.color = a["colour"]
    ob = link(D.objects.new(a["name"], li))
    ob.location = a["at_m"]
    ob.rotation_euler = (Vector(a["aim_m"]) - Vector(a["at_m"])).to_track_quat("-Z", "Y").to_euler()

OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=False)
print(json.dumps({"scene": str(OUT), "objects": len(D.objects), "blender": bpy.app.version_string}))
