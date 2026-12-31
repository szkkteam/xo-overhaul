"""Export the rigged Harridan as a skinned FBX for Unity (no animation, armature in REST = vanilla Psyon bind pose x1.30).

  blender --background art/xo_enemies/harridan/harridan_rigged.blend --python art/xo_enemies/harridan/rig/export_skin_fbx.py -- <out.fbx>

Only the 6 Harridan_* meshes + Harridan_Rig (deform bones and their parents) are written; the preview rifle is skipped.
Bone names are the vanilla Psyon names ("Bip001 L Thigh" ...). Unity side: X2SkinFactory rebinds the weights by bone
name onto a copy of the vanilla prefab skeleton and recomputes the bind poses, so the Blender bone orientations
do not matter, only vertex positions + weights + names. Prints per-mesh bone-only max influences (Unity keeps 4).
"""
import sys
from pathlib import Path

import bpy

out = Path(sys.argv[sys.argv.index("--") + 1])
arm = bpy.data.objects["Harridan_Rig"]
arm.data.pose_position = "REST"
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Harridan_") and o.parent == arm]
bones = {b.name for b in arm.data.bones if b.use_deform}
for o in meshes:
    names = [g.name for g in o.vertex_groups]
    mx = max(len([g for g in v.groups if g.weight > 1e-4 and names[g.group] in bones]) for v in o.data.vertices)
    unweighted = sum(1 for v in o.data.vertices if not any(g.weight > 1e-4 and names[g.group] in bones for g in v.groups))
    print(f"[export_skin] {o.name}: {len(o.data.vertices)} verts, max bone influences {mx}, unweighted {unweighted}")

bpy.ops.object.select_all(action="DESELECT")
for o in [arm] + meshes:
    o.hide_set(False)
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.fbx(
    filepath=str(out), use_selection=True, object_types={"ARMATURE", "MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", global_scale=1.0,
    axis_forward="-Z", axis_up="Y", bake_space_transform=False,
    use_mesh_modifiers=False, mesh_smooth_type="FACE", use_tspace=True, use_triangles=True,
    use_armature_deform_only=True, add_leaf_bones=False, bake_anim=False,
    path_mode="STRIP", embed_textures=False)
print(f"[export_skin] wrote {out} ({len(meshes)} meshes)")
