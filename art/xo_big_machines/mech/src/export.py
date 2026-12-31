"""Unity FBX: armature, rigid parts hung on bones, muzzle empties, one take per clip.
blender -b art/xo_big_machines/mech/export/ursa.blend --python art/xo_big_machines/mech/src/export.py  -> export/ursa.fbx"""
import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mech, anim
A = mech.A; arm = bpy.data.objects['ursa']; sc = bpy.context.scene; sc.render.fps = anim.FPS
m = bpy.data.materials.get('ursa') or bpy.data.materials.new('ursa')
for o in arm.children:
    if o.type == 'MESH':
        o.data.materials.clear(); o.data.materials.append(m)
        for p in o.data.polygons: p.material_index = 0
arm.animation_data.action = None
arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
# one mesh per bone: a handful of renderers in the game instead of two hundred
groups = {}
for o in arm.children:
    if o.type == 'MESH': groups.setdefault(o.parent_bone, []).append(o)
for bone, objs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = f'ursa_{bone}'
print('MESHES', len(groups))
arm.data.pose_position = 'POSE'
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for o in arm.children: o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(filepath=str(A/'export/ursa.fbx'), use_selection=True, object_types={'ARMATURE', 'MESH', 'EMPTY'},
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', use_mesh_modifiers=False,
    mesh_smooth_type='FACE', use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False,
    bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
print('FBX', (A/'export/ursa.fbx').stat().st_size, 'actions', [a.name for a in bpy.data.actions])
