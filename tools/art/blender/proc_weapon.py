"""Parametric low-poly weapon from a JSON spec — no AI service needed, fully reproducible (verified Blender 5.3.1).

"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup \
    --python tools/art/blender/proc_weapon.py -- --spec art/<mod>/<name>.weapon.json --out art/<mod>/export/<name>.fbx \
    [--bake 512] [--render art/<mod>/renders/<name>.png]

Spec coordinates (metres, real-world size; vanilla rifle ≈ 0.99 m long):  +X = muzzle, +Z = up, Y = width,
origin (0,0,0) = pistol grip / trigger hand (vanilla: ~29 % of the length from the butt).
The script rotates the result so the FBX matches vanilla: Unity +Z = muzzle, +Y = up, origin unchanged.
{
  "name": "wpn_rifle_sample",
  "parts": [
    {"name": "receiver", "shape": "box",      "size": [0.45, 0.07, 0.12], "at": [0.05, 0, 0.02],  "color": "#3a3f44", "bevel": 0.006},
    {"name": "barrel",   "shape": "cylinder", "radius": 0.015, "length": 0.45, "at": [0.5, 0, 0.05], "axis": "x", "color": "#202326"},
    {"name": "stock",    "shape": "wedge",    "size": [0.25, 0.05, 0.1],  "at": [-0.3, 0, 0.0],   "color": "#5b4a36", "taper": 0.5},
    {"name": "mag",      "shape": "box",      "size": [0.06, 0.04, 0.16], "at": [0.08, 0, -0.1],  "rot": [0, 15, 0], "color": "#2b2b2b"}
  ],
  "sockets": {"muzzle": [0.70, 0, 0.10], "left_handler": [0.32, 0, 0.07]}
}
shapes: box (size) · cylinder (radius, length, axis x|y|z, verts default 12) · wedge (size; +X end height × taper, default 0.4)
per part: at, rot [deg x,y,z], bevel (m, angle-limited) + bevel_seg (default 1), color (hex → colour attribute `Col`)
--- v2 shapes (all optional; old specs unchanged) ---
extrude: "profile": [[x,z],...] side-view polygon in spec coords (concave ok), "width": Y thickness (centred on y=0; `at` offsets)
lathe:   "profile": [[t,r],...] revolve around "axis" x|y|z (t = position along the axis), "verts" (default 16), "ry": squash
         factor for the 2nd radius (default 1; elliptical). Two entries with the same t make a hard step.
loft:    "axis" x|y|z, "sections": [{"c":[x,y,z] centre, "size":[a,b]} ...], size = full extents on the two other axes in
         (x,y,z) order (axis z -> [x,y]; axis x -> [y,z]; axis y -> [x,z]); "round": superellipse exponent (2 ellipse, 4 rounded
         rectangle, default 2.5), "verts": ring size (default 12). Curved mags/grips/stocks = move "c" along the sections.
per part (any shape): "array": {"count": n, "step": [dx,dy,dz]} repeats it (vents, rail slots); "mirror": true adds a copy
         mirrored across y=0 (apply bevel first, then replicate -> cheap). Top-level "sharp_angle" (default 30) for smoothing.
Output: ONE mesh object, ONE material `m_<name>`, sockets as FBX empties (become child transforms in Unity — vanilla
names `muzzle`, `left_handler`). --bake N: Cycles CPU bake → <out>_basecolor.png + <out>_ao.png (N×N) next to the FBX.
Prints: tris, size (x=width, y=length, z=height in m), materials.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402
from _game import bake_maps, export_fbx, game_ready, smart_uv, tri_count  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--spec", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--bake", type=int, default=0, help="bake basecolor+AO textures at this size (e.g. 512)")
ap.add_argument("--render")
a = ap.parse_args(argv)
spec = json.load(open(a.spec, encoding="utf-8"))
name = spec.get("name", Path(a.out).stem)

bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_rgba(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0]



def _bm_to_obj(bm, name):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    return o


def _ring(n, a, b, e):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n + math.pi / n  # offset so flats are axis-aligned
        c, s_ = math.cos(t), math.sin(t)
        pts.append((a / 2 * math.copysign(abs(c) ** (2 / e), c), b / 2 * math.copysign(abs(s_) ** (2 / e), s_)))
    return pts


def _frame(axis, t, u, v):
    """axis position t plus the two other coords (u, v) -> xyz."""
    return {"x": (t, u, v), "y": (u, t, v), "z": (u, v, t)}[axis]


def _skin(bm, rings, caps=True):
    """connect equally sized vert rings with quads, cap the ends with n-gons."""
    n = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if caps:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])


def build_part(p):
    sh = p["shape"]
    at = p.get("at", [0, 0, 0])
    if sh in ("box", "wedge"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        o = bpy.context.active_object
        o.scale = p["size"]
        if sh == "wedge":
            t = p.get("taper", 0.4)
            for v in o.data.vertices:
                if v.co.x > 0:
                    v.co.z *= t
    elif sh == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=p.get("verts", 12), radius=p["radius"], depth=p["length"], location=at)
        o = bpy.context.active_object
        o.rotation_euler = {"x": (0, math.radians(90), 0), "y": (math.radians(90), 0, 0), "z": (0, 0, 0)}[p.get("axis", "x")]
    elif sh == "extrude":
        bm = bmesh.new()
        w = p["width"] / 2
        vs = [bm.verts.new((x, -w, z)) for x, z in p["profile"]]
        f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 2 * w, 0), verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)])
        o = _bm_to_obj(bm, p["name"])
        o.location = at
    elif sh == "lathe":
        bm = bmesh.new()
        axis, n, ry = p.get("axis", "x"), p.get("verts", 16), p.get("ry", 1.0)
        rings = []
        for t, r in p["profile"]:
            rings.append([bm.verts.new(_frame(axis, t, r * math.cos(2 * math.pi * i / n), r * ry * math.sin(2 * math.pi * i / n)))
                          for i in range(n)])
        _skin(bm, rings)
        o = _bm_to_obj(bm, p["name"])
        o.location = at
    elif sh == "loft":
        bm = bmesh.new()
        axis, n, e = p.get("axis", "x"), p.get("verts", 12), p.get("round", 2.5)
        rings = []
        for sec in p["sections"]:
            cx, cy, cz = sec["c"]
            a, b = sec["size"]
            ring = []
            for u, v in _ring(n, a, b, e):
                # centre c is a full xyz point; u,v offset the two non-axis coords
                d = {"x": (0, u, v), "y": (u, 0, v), "z": (u, v, 0)}[axis]
                ring.append(bm.verts.new((cx + d[0], cy + d[1], cz + d[2])))
            rings.append(ring)
        _skin(bm, rings)
        o = _bm_to_obj(bm, p["name"])
        o.location = at
    else:
        raise SystemExit(f"unknown shape {sh}")
    if "rot" in p:
        o.rotation_euler = [r + math.radians(d) for r, d in zip(o.rotation_euler, p["rot"])]
    o.name = p["name"]
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if p.get("bevel"):
        m = o.modifiers.new("bevel", "BEVEL")
        m.width = p["bevel"]
        m.segments = p.get("bevel_seg", 1)
        m.limit_method = "ANGLE"
        m.harden_normals = True
        bpy.ops.object.modifier_apply(modifier="bevel")
    # replicate: array + mirror (after bevel)
    arr = p.get("array")
    if arr or p.get("mirror"):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        base = list(bm.verts) + list(bm.edges) + list(bm.faces)
        steps = arr["count"] if arr else 1
        step = arr["step"] if arr else (0, 0, 0)
        for k in range(steps):
            for mir in ((False, True) if p.get("mirror") else (False,)):
                if k == 0 and not mir:
                    continue
                res = bmesh.ops.duplicate(bm, geom=base)
                mat = Matrix.Translation([c * k for c in step])
                if mir:
                    mat = mat @ Matrix.Diagonal((1, -1, 1, 1))
                new_v = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
                bmesh.ops.transform(bm, matrix=mat, verts=new_v)
                if mir:
                    bmesh.ops.reverse_faces(bm, faces=[g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)])
        bm.to_mesh(o.data)
        bm.free()
    # per-part colour as a byte colour attribute (sRGB) → survives the join, drives the bake / preview
    rgba = hex_rgba(p.get("color", "#808080"))
    ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    for d in ca.data:
        d.color_srgb = rgba
    return o


parts = [build_part(p) for p in spec["parts"]]

# join → rotate to the vanilla axis convention (+X muzzle → Blender -Y → Unity +Z) → game-ready normals/tris
bpy.ops.object.select_all(action="DESELECT")
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
obj = bpy.context.active_object
obj.name = name
obj.data.name = name
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)  # pivot → world origin (= grip) first
obj.rotation_euler = (0, 0, math.radians(-90))  # then rotate about the grip
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
game_ready(obj, sharp_angle=spec.get("sharp_angle", 30.0))
smart_uv(obj)

mat = bpy.data.materials.new(f"m_{name}")
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Roughness"].default_value = 0.7
attr = nt.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "Col"
nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
obj.data.materials.append(mat)

# sockets → empties (spec +X fwd → Blender (y, -x, z))
empties = []
for sname, (x, y, z) in spec.get("sockets", {}).items():
    e = bpy.data.objects.new(sname, None)
    e.empty_display_size = 0.03
    e.location = (y, -x, z)
    bpy.context.scene.collection.objects.link(e)
    e.parent = obj
    empties.append(e)

out = Path(a.out).resolve()  # Blender resolves relative image paths elsewhere
out.parent.mkdir(parents=True, exist_ok=True)
baked = bake_maps(obj, str(out.with_suffix("")), a.bake) if a.bake else {}
export_fbx(out, [obj] + empties)
dims = obj.dimensions
print(f"[proc_weapon] {out}: parts={len(spec['parts'])} tris={tri_count(obj)} "
      f"size(w,len,h)=({dims.x:.3f},{dims.y:.3f},{dims.z:.3f}) material=m_{name} sockets={[e.name for e in empties]} "
      f"baked={list(baked.values())}")
if a.render:
    Path(a.render).parent.mkdir(parents=True, exist_ok=True)
    from _render import render_preview  # noqa: E402
    render_preview(a.render)
