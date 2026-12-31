"""Fixed-camera character renders for headless Blender 5.3 (Workbench, fast, CPU).

Blender axes: character faces -Y (Unity +Z after FBX export), up +Z, feet on Z=0.
render_views(out_dir, stem, views=VIEW_ORDER, res=768, mode="textured"|"matte", center_z=0.85, ortho=2.0)
  -> writes <out_dir>/<stem>_<mode>_<view>.png for each view, same camera for every model so sheets compare 1:1.
turntable(out_dir, stem, n=8, ...) -> <stem>_<mode>_tt<NN>.png (yaw steps around Z).
Compose sheets outside Blender with Pillow (see make_sheets.py).
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

VIEWS = {  # direction from target towards camera
    "front": Vector((0, -1, 0.0)),
    "back": Vector((0, 1, 0.0)),
    "side": Vector((1, 0, 0.0)),        # the character's left side (screen: facing right)
    "34front": Vector((0.72, -0.72, 0.30)),
    "34back": Vector((-0.72, 0.72, 0.30)),
    "tactical": Vector((0.6, -0.6, 0.75)),  # roughly the X2 tactical camera read
}
VIEW_ORDER = ("front", "34front", "side", "back", "34back", "tactical")


def _setup(mode, res, ortho):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    if mode == "matte":
        sh.color_type = "SINGLE"
        sh.single_color = (0.62, 0.62, 0.62)
    else:
        sh.color_type = "TEXTURE"
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_object_outline = False
    sh.show_specular_highlight = True
    scene.render.film_transparent = False
    scene.world = scene.world or bpy.data.worlds.new("w")
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "Standard"
    cam = scene.camera
    if cam is None:
        cd = bpy.data.cameras.new("_cam")
        cam = bpy.data.objects.new("_cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.data.clip_end = 100
    return scene, cam


def _shot(scene, cam, target, d, path):
    d = d.normalized()
    cam.location = target + d * 10
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)


def render_views(out_dir, stem, views=VIEW_ORDER, res=768, mode="textured", center_z=0.85, ortho=2.0):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    scene, cam = _setup(mode, res, ortho)
    target = Vector((0, 0, center_z))
    out = []
    for v in views:
        p = out_dir / f"{stem}_{mode}_{v}.png"
        _shot(scene, cam, target, VIEWS[v], p)
        out.append(str(p))
    print(f"[render] {mode}: {len(out)} views -> {out_dir}")
    return out


def turntable(out_dir, stem, n=8, res=384, mode="textured", center_z=0.85, ortho=2.0, elev=0.15):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    scene, cam = _setup(mode, res, ortho)
    target = Vector((0, 0, center_z))
    out = []
    for i in range(n):
        a = math.radians(-90 + i * 360 / n)  # i=0 -> front (-Y)
        d = Vector((math.cos(a), math.sin(a), elev))
        p = out_dir / f"{stem}_{mode}_tt{i:02d}.png"
        _shot(scene, cam, target, d, p)
        out.append(str(p))
    return out
