"""One atlas for all parts, ambient occlusion, and the data paint.py needs.
blender -b art/xo_big_machines/mech/export/ursa.blend --python art/xo_big_machines/mech/src/prep.py  (after mech.py)"""
import bpy, bmesh, sys, math
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mech
A = mech.A; N = 2048
arm = bpy.data.objects['ursa']; arm.data.pose_position = 'REST'; bpy.context.view_layer.update()
parts = sorted((o for o in arm.children if o.type == 'MESH'), key=lambda o: o.name)
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    o.select_set(True)
    if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=0.0022, rotate=True, margin_method='FRACTION')
bpy.ops.object.mode_set(mode='OBJECT')
# dump (rest pose, authoring metres)
P, UV, MAT, PART, names = [], [], [], [], []
for i, o in enumerate(parts):
    me = o.data; me.calc_loop_triangles(); names.append(o.name); uv = me.uv_layers.active.data
    for t in me.loop_triangles:
        P.append([tuple(mech.invP(o.matrix_world @ me.vertices[v].co)) for v in t.vertices])
        UV.append([tuple(uv[l].uv) for l in t.loops]); MAT.append(me.materials[t.material_index].name); PART.append(i)
np.savez_compressed(A/'tmp/atlas.npz', P=np.array(P, np.float32), UV=np.array(UV, np.float32), MAT=np.array(MAT), PART=np.array(PART), names=np.array(names))
print('DUMP', len(P), 'tris; uv range', np.array(UV).min(), np.array(UV).max())
# ambient occlusion on a joined copy
copies = []
for o in parts:
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); w = o.matrix_world.copy(); c.parent = None; c.matrix_world = w; copies.append(c)
bpy.ops.object.select_all(action='DESELECT')
for c in copies: c.select_set(True)
bpy.context.view_layer.objects.active = copies[0]; bpy.ops.object.join(); j = copies[0]
floor = bpy.data.meshes.new('floor'); floor.from_pydata([(-6, -6, -.02), (6, -6, -.02), (6, 6, -.02), (-6, 6, -.02)], [], [(0, 1, 2, 3)])
bpy.context.scene.collection.objects.link(bpy.data.objects.new('floor', floor))
for o in parts: o.hide_render = True
img = bpy.data.images.new('ao', N, N); m = bpy.data.materials.new('bake'); m.use_nodes = True
node = m.node_tree.nodes.new('ShaderNodeTexImage'); node.image = img; m.node_tree.nodes.active = node
j.data.materials.clear(); j.data.materials.append(m)
for p in j.data.polygons: p.material_index = 0
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24
sc.world = bpy.data.worlds.new('w'); sc.world.light_settings.distance = .45
bpy.ops.object.bake(type='AO', margin=6, use_clear=True)
img.filepath_raw = str(A/'tmp/ao.png'); img.file_format = 'PNG'; img.save(); print('AO baked')
bpy.data.objects.remove(j, do_unlink=True); bpy.data.objects.remove(bpy.data.objects['floor'], do_unlink=True)
for o in parts: o.hide_render = False
sc.world = None; arm.data.pose_position = 'POSE'
bpy.ops.wm.save_mainfile()
