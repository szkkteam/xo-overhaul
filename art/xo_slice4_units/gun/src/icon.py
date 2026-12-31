"""Icon render: blender -b --factory-startup --python gun/src/icon.py -- <fbx> <texture stem> <raw.png>   (muzzle left, seen a little from above so that both barrels show)"""
import bpy, sys, math, os
from mathutils import Vector
fbx, stem, out = [os.path.abspath(x) for x in sys.argv[sys.argv.index('--')+1:]]; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); bpy.ops.import_scene.fbx(filepath=fbx); S = bpy.context.scene
o = next(x for x in S.objects if x.type == 'MESH'); m = bpy.data.materials.new('i'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .5
for suf, s in (('_basecolor', 'Base Color'), ('_emission', 'Emission Color')): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(stem+suf+'.png'); nt.links.new(t.outputs[0], b.inputs[s])
b.inputs['Emission Strength'].default_value = 1.3; o.data.materials.clear(); o.data.materials.append(m)
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 64; S.cycles.use_denoising = True; S.render.film_transparent = True; S.render.resolution_x, S.render.resolution_y = 1680, 1100; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .45, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
P = [o.matrix_world@v.co for v in o.data.vertices]; c = Vector([(min(p[i] for p in P)+max(p[i] for p in P))/2 for i in range(3)]); p = math.radians(34)
d = Vector((math.cos(p)*math.cos(math.radians(14)), -math.cos(p)*math.sin(math.radians(14)), math.sin(p))); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = .85
cam.location = c+d*3; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
for e, v in ((4.2, (-.55, .35, -.8)), (1.0, (-.9, .1, .1))): l = bpy.data.objects.new('t', bpy.data.lights.new('t', 'SUN')); l.data.energy = e; l.data.angle = .4; l.rotation_euler = Vector(v).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(l)
S.render.filepath = out; bpy.ops.render.render(write_still=True)
