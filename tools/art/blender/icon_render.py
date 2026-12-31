"""Inventory-icon render of a weapon FBX (headless Blender 5.3, Cycles CPU) — raw RGBA, finish with `icon.py finish`.

  blender --background --factory-startup --python tools/art/blender/icon_render.py -- \
      --in <model.fbx> --tex <basecolor.png> --out <raw.png> [--cells 5x2] [--scale 3] [--samples 48]

Strict orthographic side view of the gun's right side, muzzle (Blender -Y, as exported by our FBX pipeline) pointing
LEFT, flat soft light from above + weak front fill, transparent film (art/STYLE.txt "ICON VIEW/RENDER").
Canvas = cells × 112 px × --scale (rifle 5x2 → 1680×672 at scale 3); the model fills ~95 % of the width.
Empties (sockets) are deleted. The texture is re-bound explicitly (FBX texture paths are relative and often wrong).
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="src", required=True)
ap.add_argument("--tex")
ap.add_argument("--out", required=True)
ap.add_argument("--cells", default="5x2")
ap.add_argument("--scale", type=int, default=3)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--fill", type=float, default=0.95, help="fraction of the canvas width the model spans")
a = ap.parse_args(argv)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(Path(a.src).resolve()))
S = bpy.context.scene
for o in [o for o in S.objects if o.type != "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in S.objects if o.type == "MESH"]

if a.tex:
    img = bpy.data.images.load(str(Path(a.tex).resolve()))
    mat = bpy.data.materials.new("icon_mat")
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Metallic"].default_value = 0.0
    for o in meshes:
        o.data.materials.clear()
        o.data.materials.append(mat)

pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
centre = (lo + hi) / 2
length = hi.y - lo.y
cw, ch = (int(v) for v in a.cells.split("x"))
W, H = cw * 112 * a.scale, ch * 112 * a.scale

S.render.engine = "CYCLES"
S.cycles.device = "CPU"
S.cycles.samples = a.samples
S.cycles.use_denoising = True
S.cycles.max_bounces = 3
S.render.film_transparent = True
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = W, H, 100
S.render.image_settings.file_format = "PNG"
S.render.image_settings.color_mode = "RGBA"
S.view_settings.view_transform = "Standard"
if S.world is None:
    S.world = bpy.data.worlds.new("w")
if S.world.node_tree is None:
    S.world.use_nodes = True
S.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.42, 0.45, 0.5, 1)
S.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.55

cam_d = bpy.data.cameras.new("cam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = length / a.fill  # ortho_scale spans the larger render dimension (width here)
cam = bpy.data.objects.new("cam", cam_d)
S.collection.objects.link(cam)
S.camera = cam
cam.location = centre + Vector((3, 0, 0))  # right side of the gun; screen-right = +Y → muzzle (-Y) left
cam.rotation_euler = Vector((-1, 0, 0)).to_track_quat("-Z", "Y").to_euler()


def light(name, kind, loc, energy, size, rot):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    if kind == "AREA":
        ld.size = size
    lo_ = bpy.data.objects.new(name, ld)
    S.collection.objects.link(lo_)
    lo_.location = loc
    lo_.rotation_euler = rot
    return lo_


light("top", "AREA", centre + Vector((0.3, 0, 2.0)), 260, 3.0, (math.radians(8), 0, 0))      # flat light from above
light("fill", "AREA", centre + Vector((2.0, 0, 0.4)), 45, 3.0, (0, math.radians(80), 0))       # weak front fill
out = Path(a.out).resolve()
out.parent.mkdir(parents=True, exist_ok=True)
S.render.filepath = str(out)
bpy.ops.render.render(write_still=True)
print(f"[icon_render] {out} {W}x{H} length={length:.3f} m tris={sum(len(o.data.polygons) for o in meshes)}")
