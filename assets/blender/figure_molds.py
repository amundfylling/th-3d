"""The two rigid STIGA Play Off figures (skater, goalie) as Blender parts, shared by build_figures.py and preview_molds.py.

Figure-local frame: origin = the mounting (fixture) axis on the ice; +z up along the axis; +x = the direction the figure
faces; +y = the figure's LEFT. Parts are in mold units (x scale.k_mm_per_mold_unit = mm; build_figures.py scales them).

Skater: the Thingiverse STL body with a wire stick and a skate runner (data/figures/skater-stl.json, docs/skater-stl.md).
Goalie: the user's sculpt from the photos (data/figures/goalie-resculpt.json, docs/goalie-resculpt.md).
Colours, prints and measurements: data/figure-molds.json.
"""
from __future__ import annotations

import importlib.util
import json
import math

import bpy

import stiga_blender as sb

# Material keys; team colours are resolved in build_figures.py (Sweden yellow <-> Finland white).
KIT, BLUE, SKIN, METAL, TAN, DARK = "kit", "blue", "skin", "stick_metal", "stick_tan", "socket_bore"

MOLDS_JSON = sb.REPO / "data" / "figure-molds.json"


def load_molds() -> dict:
    """data/figure-molds.json with each figure's stick, socket and scale filled in from its mesh_source."""
    d = json.loads(MOLDS_JSON.read_text())
    for kind in ("skater", "goalie"):
        spec = json.loads((sb.REPO / d[kind]["mesh_source"]).read_text())
        d[kind].update({k: spec[k] for k in ("stick", "runner", "socket", "scale", "pad_footprint") if k in spec}, spec=spec)
    return d


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), sb.REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FACE_KEYS = "mat_key"  # face attribute on a multi-material part: index into STL_REGIONS
STL_REGIONS = ["kit", "blue", "skin"]


def stl_body(name: str, spec: dict, finished: bool = True):
    """The STL skater body, each face tagged with its colour region (face attribute FACE_KEYS; joiners give such a part one
    material slot per region). finished: smoothed sculpt marks and clean colour borders, for the assets. Otherwise the raw
    sculpt, for the photo fits and the contact footprints; below 13 mm (the puck is 12 mm high) the two have one shape."""
    V, T, lab = _script("stl-skater").surface(spec, finished)
    ob = mesh_object(name, V, [tuple(int(i) for i in f) for f in T])
    assert len(ob.data.polygons) == len(T), "degenerate faces in the skater body"
    at = ob.data.attributes.new(FACE_KEYS, "INT", "FACE")
    at.data.foreach_set("value", lab.astype(int))
    ob["material_key"] = "multi"
    return ob


def assign_part_materials(p, slot_of) -> None:
    """Material slots for a part before joining: one slot by `material_key`, or one slot per STL region (stl_body)."""
    p.data.materials.clear()
    if p.get("material_key") == "multi":
        for k in STL_REGIONS:
            p.data.materials.append(slot_of(k))
        vals = [0] * len(p.data.polygons)
        p.data.attributes[FACE_KEYS].data.foreach_get("value", vals)
        p.data.polygons.foreach_set("material_index", vals)
    else:
        p.data.materials.append(slot_of(p["material_key"]))


def mesh_object(name: str, verts_mm, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(sb.m(c) for c in v) for v in verts_mm], [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def blade(name: str, a_xy, b_xy, height: float, thick: float, z0: float = 0.0, round_toe: bool = True):
    """Upright plate on the ice from a to b (plan mm), height along z, `thick` across; slight toe round."""
    ax, ay = a_xy
    bx, by = b_xy
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy * thick / 2, ux * thick / 2
    prof = [(0.0, z0), (L - (0.8 if round_toe else 0), z0), (L, z0 + 0.8 if round_toe else z0), (L, z0 + height), (0.0, z0 + height)]
    verts = []
    for s in (+1, -1):
        verts += [(ax + ux * t + s * nx, ay + uy * t + s * ny, z) for t, z in prof]
    m = len(prof)
    faces = [tuple(range(m))[::-1], tuple(range(m, 2 * m))]
    for i in range(m):
        j = (i + 1) % m
        faces.append((i, j, m + j, m + i))
    return mesh_object(name, verts, faces)


def tube(name: str, pts_mm, r_mm: float, n: int = 12):
    """Round wire along a polyline (mm): Blender curve with a circular bevel, converted to a closed mesh."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = sb.m(r_mm)
    cu.bevel_resolution = n // 4
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts_mm) - 1)
    for p, q in zip(sp.points, pts_mm):
        p.co = (*[sb.m(c) for c in q], 1.0)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return bpy.context.view_layer.objects.active


def tag(ob, key: str):
    ob["material_key"] = key
    return ob


def build_skater(mold: dict | None = None, finished: bool = True):
    """Skater parts: STL body, wire stick with the traced blade, metal runner."""
    m = (mold or load_molds())["skater"]
    s, r = m["stick"], m["runner"]
    return [stl_body("stl_body", m["spec"], finished), tag(tube("sk_shaft", s["shaft"], s["shaft_r"]), METAL),
            tag(blade("sk_blade", s["blade"][0], s["blade"][1], s["blade_h"], s["blade_t"], z0=0.0), METAL),
            tag(blade("sk_runner", r["a"], r["b"], r["height"], r["thickness"]), METAL)]


JERSEY = {"voxel_mm": 0.16, "smooth_passes": 80, "band_mm": 1.0, "triangles": 50000}


def goalie_jersey(shell, lettering):
    """One plain jersey for both teams: the sculpt's moulded 'SVERIGE 30' fills its own pockets (voxel union), the seams
    are smoothed away around the letters only, and the back print is a decal per player (build_figures.decal)."""
    from mathutils.kdtree import KDTree
    pts = [v.co.copy() for v in lettering.data.vertices]
    tree = KDTree(len(pts))
    for i, p in enumerate(pts):
        tree.insert(p, i)
    tree.balance()
    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True)
    lettering.select_set(True)
    bpy.context.view_layer.objects.active = shell
    bpy.ops.object.join()
    rm = shell.modifiers.new("union", "REMESH")
    rm.mode, rm.voxel_size = "VOXEL", sb.m(JERSEY["voxel_mm"])
    bpy.ops.object.modifier_apply(modifier="union")
    near = [v.index for v in shell.data.vertices if tree.find(v.co)[2] < sb.m(JERSEY["band_mm"])]
    vg = shell.vertex_groups.new(name="letters")
    vg.add(near, 1.0, "REPLACE")
    sm = shell.modifiers.new("seams", "SMOOTH")
    sm.vertex_group, sm.iterations, sm.factor = "letters", JERSEY["smooth_passes"], 0.5
    bpy.ops.object.modifier_apply(modifier="seams")
    shell.data.calc_loop_triangles()
    dec = shell.modifiers.new("dec", "DECIMATE")
    dec.ratio = min(1.0, JERSEY["triangles"] / len(shell.data.loop_triangles))
    bpy.ops.object.modifier_apply(modifier="dec")
    shell.vertex_groups.clear()
    return shell


def build_goalie(mold: dict | None = None):
    """Goalie parts from the user's sculpt."""
    obs = {n: tag(mesh_object(f"go_{n}", v, [tuple(int(i) for i in f) for f in t]), k) for n, (v, t, k) in _script("stl-goalie").parts().items()}
    goalie_jersey(obs["jersey"], obs.pop("lettering"))
    return list(obs.values())
