"""Shared game-mesh helpers for headless Blender scripts (verified on Blender 5.3.1).

Axis convention (matches vanilla X2 weapon meshes, see docs/art-pipeline.md):
  Blender: muzzle/forward = -Y, up = +Z, origin = grip, 1 BU = 1 m (author real-world size; the prefab's `model`
  child applies the game's 0.66 scale)  →  FBX(-Z fwd, Y up, bake_space_transform)  →  Unity: forward +Z, up +Y.
"""
import math

import bmesh
import bpy


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def apply_mod(obj, kind, **props):
    bpy.context.view_layer.objects.active = obj
    m = obj.modifiers.new(kind.lower(), kind)
    for k, v in props.items():
        setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier=m.name)


def merge_by_distance(obj, dist=0.0001):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(obj.data)
    bm.free()


def game_ready(obj, sharp_angle=30.0, triangulate=True):
    """merge by distance → smooth + sharp-by-angle → Weighted Normal (keep sharp) → triangulate (keeps custom normals)."""
    merge_by_distance(obj)
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(sharp_angle))  # 4.1+ replacement for auto-smooth
    apply_mod(obj, "WEIGHTED_NORMAL", keep_sharp=True, mode="FACE_AREA", weight=50)
    if triangulate:
        apply_mod(obj, "TRIANGULATE", quad_method="BEAUTY", ngon_method="BEAUTY")


def smart_uv(obj, angle=66.0, margin=0.02):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def export_fbx(path, objects):
    """Unity-ready FBX: 1 unit = 1 m, transforms baked (root rotation 0, scale 1 in Unity), no leaf bones."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", global_scale=1.0,
        axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True, use_triangles=True,
        add_leaf_bones=False, path_mode="STRIP", embed_textures=False)  # textures are copied to Unity separately


def bake_maps(obj, out_stem, size=512, ao_samples=16):
    """Cycles CPU bake of the colour attribute 'Col' → <stem>_basecolor.png and ambient occlusion → <stem>_ao.png;
    then rewires the object's single material to use the baked base colour. Needs UVs (smart_uv)."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = ao_samples
    mat = obj.data.materials[0]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    paths = {}
    for kind, btype in (("basecolor", "DIFFUSE"), ("ao", "AO")):
        img = bpy.data.images.new(f"{obj.name}_{kind}", size, size, alpha=False)
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        nt.nodes.active = node
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        kw = {"pass_filter": {"COLOR"}} if btype == "DIFFUSE" else {}
        bpy.ops.object.bake(type=btype, margin=8, use_clear=True, **kw)
        p = f"{out_stem}_{kind}.png"
        img.filepath_raw = p
        img.file_format = "PNG"
        img.save()
        paths[kind] = (p, node)
    # final material: baked base colour texture (Unity Standard _MainTex); AO stays a separate map (_OcclusionMap)
    nt.links.new(paths["basecolor"][1].outputs["Color"], bsdf.inputs["Base Color"])
    nt.nodes.remove(paths["ao"][1])
    scene.render.engine = "BLENDER_WORKBENCH"
    return {k: v[0] for k, v in paths.items()}
