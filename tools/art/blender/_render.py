"""Shared preview renderer (Workbench — fast, CPU-only headless; verified on Blender 5.3.1).

render_preview(path, views=("iso", "side", "top"), res=512, marker=True)
  writes <path> for the first view and <stem>_<view>.png for the others; transparent background;
  a small red sphere marks the object origin (= grip for weapons) — it is added after export, never shipped.
Views assume Blender axes: forward/muzzle = -Y (→ Unity +Z after FBX export), up = +Z.
  side = looking along +X at the gun's right side, muzzle pointing LEFT (same as vanilla inventory icons)
  iso  = 3/4 from above-front-right ; top = straight down (≈ the tactical camera's read of the silhouette)
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

VIEWS = {  # camera direction (from centre towards camera)
    "side": Vector((1, 0, 0)),
    "iso": Vector((0.9, -0.9, 0.9)),
    "top": Vector((0.0001, 0, 1)),
    "front": Vector((0, -1, 0)),
}


def _marker(radius):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=(0, 0, 0), segments=12, ring_count=6)
    m = bpy.context.active_object
    m.name = "_origin_marker"
    m.color = (1, 0, 0, 1)
    mat = bpy.data.materials.new("_marker")
    mat.diffuse_color = (1, 0, 0, 1)
    m.data.materials.append(mat)
    return m


def render_preview(path, views=("iso", "side", "top"), res=512, marker=True):
    scene = bpy.context.scene
    objs = [o for o in scene.objects if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    centre = sum(pts, Vector()) / len(pts)
    radius = max((p - centre).length for p in pts)
    import os  # fixed framing for side-by-side comparisons: X2_RENDER_CENTER="x,y,z" (Blender axes), X2_RENDER_ORTHO=<scale m>
    if os.environ.get("X2_RENDER_CENTER"):
        centre = Vector([float(v) for v in os.environ["X2_RENDER_CENTER"].split(",")])
    fixed_ortho = float(os.environ["X2_RENDER_ORTHO"]) if os.environ.get("X2_RENDER_ORTHO") else None
    if marker:
        _marker(radius * 0.05)
    has_tex = any(n.type == "TEX_IMAGE" for o in objs for s in o.material_slots if s.material and s.material.node_tree
                  for n in s.material.node_tree.nodes)
    has_col = any(o.data.color_attributes for o in objs)
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE" if has_tex else ("VERTEX" if has_col else "MATERIAL")
    sh.show_cavity = True  # edge/cavity accent like the vanilla painted look
    sh.cavity_type = "BOTH"
    sh.show_object_outline = False
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = res
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = fixed_ortho or radius * 2.2
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    p = Path(path).resolve()  # Blender resolves relative render paths elsewhere — always absolute
    out = []
    for i, v in enumerate(views):
        d = VIEWS[v].normalized()
        cam.location = centre + d * radius * 4
        if v == "top":  # straight down, muzzle (-Y) to the left
            cam.rotation_euler = (0, 0, math.radians(90))
        else:  # camera looks down its -Z, screen-up is its +Y
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        f = p if i == 0 else p.with_name(f"{p.stem}_{v}{p.suffix}")
        scene.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
        out.append(str(f))
    print(f"[render] {', '.join(out)}")
    return out
