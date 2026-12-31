"""Broken shield for the Shield-bearer corpse picture, transparent, 3/4 view.
  blender --background --factory-startup --python art/xo_enemies/corpses/src/shield_render.py -- <fbx> <damaged texture stem> <raw.png> <yaw> <pitch>
Lights and material as art/xo_enemies/brute/shield/src/icon.py."""
import bpy,sys,math,os
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; fbx,stem,out=[os.path.abspath(x) for x in A[:3]]; yaw,pit=[math.radians(float(x)) for x in A[3:5]]; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); bpy.ops.import_scene.fbx(filepath=fbx); S=bpy.context.scene
for o in list(S.objects):
    if not o.name.startswith('shield_damaged'): bpy.data.objects.remove(o)
m=bpy.data.materials.new('i'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.55
for suf,s in(('_basecolor','Base Color'),('_emission','Emission Color')): t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(stem+suf+'.png'); m.node_tree.links.new(t.outputs[0],b.inputs[s])
b.inputs['Emission Strength'].default_value=.6; o=S.objects[0]; o.data.materials.clear(); o.data.materials.append(m)
S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=64; S.cycles.use_denoising=True; S.render.film_transparent=True; S.render.resolution_x,S.render.resolution_y=672,840; S.view_settings.view_transform='Standard'; S.render.image_settings.color_mode='RGBA'
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.45,.5,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6
P=[o.matrix_world@v.co for v in o.data.vertices]; c=Vector([(min(p[i] for p in P)+max(p[i] for p in P))/2 for i in range(3)])
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=1.25; cam.location=c+3*Vector((math.sin(yaw)*math.cos(pit),-math.cos(yaw)*math.cos(pit),math.sin(pit))); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
l=bpy.data.objects.new('t',bpy.data.lights.new('t','SUN')); l.data.energy=2.2; l.data.angle=.5; l.rotation_euler=(Vector((.2,.7,-.75))).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(l)
S.render.filepath=out; bpy.ops.render.render(write_still=True)
