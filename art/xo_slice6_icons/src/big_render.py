"""Transparent pictures of a finished big machine (its own rig, clips and textures; the source file is only read).
blender -b --factory-startup <rig.blend> --python big_render.py -- jobs.json
jobs: {"tex": stem, "out": dir, "shots": [{"name", "clip", "frame", "res", "yaw", "pitch", "scale" (ortho height), "target": [x,y,z] Blender, "light", "glow"}]}   Front of both machines = -Y."""
import bpy, json, math, sys
from mathutils import Vector
J = json.load(open(sys.argv[-1])); sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = o not in body
m = bpy.data.materials.new('paint'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .35
def tex(k, data=False):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f"{J['tex']}_{k}.png"); n.image.alpha_mode = 'CHANNEL_PACKED'
    if data: n.image.colorspace_settings.name = 'Non-Color'
    return n
def math_(op, a, v): n = nt.nodes.new('ShaderNodeMath'); n.operation = op; i, j = (0, 1) if op == 'MULTIPLY' else (1, 0); n.inputs[j].default_value = v; nt.links.new(a, n.inputs[i]); return n.outputs[0]
nt.links.new(tex('basecolor').outputs[0], b.inputs['Base Color']); q = tex('metallic', True); nt.links.new(math_('MULTIPLY', q.outputs[0], .5), b.inputs['Metallic']); nt.links.new(math_('SUBTRACT', q.outputs[1], 1), b.inputs['Roughness']); nt.links.new(tex('emissive').outputs[0], b.inputs['Emission Color'])
for o in body:
    o.data.materials.clear(); o.data.materials.append(m)
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1; sc.render.film_transparent = True; sc.render.resolution_percentage = 100; sc.render.use_compositing = False; sc.render.use_sequencer = False; sc.eevee.taa_render_samples = 64; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .68, .78, 1)
SUN = (('key', (48, 0, 30), 9.0, (1, .97, .92)), ('fill', (60, 0, -70), 3.0, (.82, .88, 1)), ('rim', (55, 0, 170), 2.6, (1, 1, 1))); L = []      # the lights of art/xo_slice4_units/src/render.py
for n, r, e, c in SUN: l = bpy.data.lights.new(n, 'SUN'); l.color = c; l.angle = .15; o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); L.append(o)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 100; cam.data.sensor_fit = 'VERTICAL'
if rig.animation_data is None: rig.animation_data_create()
for t in rig.animation_data.nla_tracks: t.mute = True
for s in J['shots']:
    a = bpy.data.actions[s['clip']]; rig.animation_data.action = a
    if getattr(a, 'slots', None): rig.animation_data.action_slot = a.slots[0]
    sc.frame_set(s['frame']); y, p = math.radians(s['yaw']), math.radians(s['pitch']); d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))); cam.location = Vector(s['target']) + d * 30; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = s['scale']; k = s.get('light', 1)
    for o, (_, r, e, _) in zip(L, SUN): o.rotation_euler = (math.radians(r[0]), 0, math.radians(r[2]) + y); o.data.energy = e * k
    bg.inputs[1].default_value = .75 * k; b.inputs['Emission Strength'].default_value = s.get('glow', 1.5); sc.render.resolution_x, sc.render.resolution_y = s['res']; sc.render.filepath = f"{J['out']}/{s['name']}.png"; bpy.ops.render.render(write_still=True)
print('BIG RENDER DONE')
