"""Clean an imported/generated mesh for the game and export a Unity-ready FBX (verified Blender 5.3.1).

"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup \
    --python tools/art/blender/normalize.py -- --in art/<mod>/raw/model.glb --out art/<mod>/export/<name>.fbx \
    [--muzzle y-] [--length 0.99] [--origin grip|center|bottom|keep] [--grip 0.29] [--max-tris 6000] [--render prev.png]

--muzzle  axis the front/muzzle points to AFTER import (x+,x-,y+,y-,z+,z-); it is rotated to Blender -Y
          (= Unity +Z, the vanilla barrel axis). Vanilla OBJ from unity_extract.py imports with muzzle y-.
--length  target size along that axis in metres (real-world; vanilla rifle mesh 0.99, laser 0.82, plasma 0.80)
--origin  grip: origin at --grip (0..1) of the length from the butt, at mid width, at the bottom of the main body
          height-wise ignored (z of the origin = mid height); keep: leave the imported origin (reference renders)
Steps: join → orient → scale → origin → decimate (if > --max-tris) → merge by distance → weighted normals →
       triangulate → smart UV if none → one material slot kept per original material → FBX (+ optional render).
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _game import export_fbx, game_ready, smart_uv, tri_count  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="src", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--muzzle", default="y-", choices=["x+", "x-", "y+", "y-", "z+", "z-"])
ap.add_argument("--length", type=float, default=0.0)
ap.add_argument("--origin", default="grip", choices=["grip", "center", "bottom", "keep"])
ap.add_argument("--grip", type=float, default=0.29)
ap.add_argument("--max-tris", type=int, default=6000)
ap.add_argument("--render")
a = ap.parse_args(argv)
a.out = str(Path(a.out).resolve())

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = a.src.lower().rsplit(".", 1)[-1]
{"glb": lambda: bpy.ops.import_scene.gltf(filepath=a.src), "gltf": lambda: bpy.ops.import_scene.gltf(filepath=a.src),
 "fbx": lambda: bpy.ops.import_scene.fbx(filepath=a.src),
 "obj": lambda: bpy.ops.wm.obj_import(filepath=a.src)}[ext]()

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in list(bpy.context.scene.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = Path(a.out).stem
keep_origin = a.origin == "keep"
bpy.ops.object.transform_apply(location=not keep_origin, rotation=True, scale=True)

# orient: rotate the muzzle axis onto -Y
rot = {"y-": (0, 0, 0), "y+": (0, 0, 180), "x+": (0, 0, -90), "x-": (0, 0, 90), "z+": (90, 0, 0), "z-": (-90, 0, 0)}[a.muzzle]
obj.rotation_euler = Euler([math.radians(r) for r in rot])
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

co = [v.co for v in obj.data.vertices]
size_y = max(c.y for c in co) - min(c.y for c in co)
if a.length and size_y > 0:
    s = a.length / size_y
    obj.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

if not keep_origin:
    co = [v.co.copy() for v in obj.data.vertices]
    mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    target = (mn + mx) / 2
    if a.origin == "bottom":
        target.z = mn.z
    elif a.origin == "grip":
        target.y = mx.y - (mx.y - mn.y) * a.grip  # butt is at +Y (muzzle at -Y)
    bpy.context.scene.cursor.location = target
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.location = (0, 0, 0)

tris = tri_count(obj)
if tris > a.max_tris:
    m = obj.modifiers.new("dec", "DECIMATE")
    m.ratio = a.max_tris / tris
    bpy.ops.object.modifier_apply(modifier=m.name)
game_ready(obj)
if not obj.data.uv_layers:
    smart_uv(obj)

Path(a.out).parent.mkdir(parents=True, exist_ok=True)
export_fbx(a.out, [obj])
d = obj.dimensions
print(f"[normalize] {a.out}: tris={tri_count(obj)} size(w,len,h)=({d.x:.3f},{d.y:.3f},{d.z:.3f}) "
      f"materials={[m.name for m in obj.data.materials]}")
if a.render:
    Path(a.render).parent.mkdir(parents=True, exist_ok=True)
    from _render import render_preview  # noqa: E402
    render_preview(a.render)
