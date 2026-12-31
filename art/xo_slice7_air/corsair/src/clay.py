"""Clay views of the Corsair. bl.sh clay.py <view,view|all> [size] -> tmp/clay/*.png; view "mask" also writes tmp/clay/mask.png (top, transparent)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_corsair as A
from kit import *
argv = sys.argv[sys.argv.index('--')+1:]; WANT = argv[0]; S = int(argv[1]) if len(argv) > 1 else 700; OUT = os.path.join(A.ROOT, 'tmp/clay'); os.makedirs(OUT, exist_ok=True)
[bpy.data.objects.remove(x) for x in list(bpy.data.objects)]; o = A.build(); bpy.context.view_layer.update(); A.report(o); sc = bpy.context.scene
VAL = {'hull': .36, 'hull2': .27, 'dark': .10, 'gun': .075, 'steel': .22, 'glass': .02, 'orange': .13, 'brass': .30, 'alien': .17, 'glow': .95, 'mark': .72, 'mark2': .06}
for n, v in VAL.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (v, v*.985, v*.95, 1); b.inputs['Roughness'].default_value = {'glass': .08, 'alien': .32}.get(n, .55)
    if n == 'alien': b.inputs['Metallic'].default_value = .5; b.inputs['Base Color'].default_value = (.20, .21, .24, 1)
sc.render.engine = 'BLENDER_EEVEE'; e = sc.eevee; e.taa_render_samples = 48; e.use_raytracing = True; e.use_fast_gi = True; e.fast_gi_distance = 0; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .68, .78, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .34
for n, rot, en, ang in (('key', (42, 0, 38), 4.0, 5), ('rim', (65, 0, 205), 1.1, 20), ('under', (165, 0, 30), .7, 30)): l = bpy.data.lights.new(n, 'SUN'); l.energy = en*.72; l.angle = math.radians(ang); q = bpy.data.objects.new(n, l); q.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(q)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, yaw, pitch, scale, at=(0, 0, 0), res=(1.5, 1), ortho=True, roll=0):       # yaw 0 = from the front, 90 = from its left (+X)
    y, p = math.radians(yaw), math.radians(pitch); d = V((math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p))); cam.location = V(at)+d*(40 if ortho else scale); q = (-d).to_track_quat('-Z', 'Y'); cam.rotation_euler = (q.to_matrix()@M.Rotation(math.radians(roll), 3, 'Z')).to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.ortho_scale = scale; cam.data.lens = 60; sc.render.resolution_x, sc.render.resolution_y = int(S*res[0]), int(S*res[1]); sc.render.filepath = os.path.join(OUT, name+'.png'); bpy.ops.render.render(write_still=True)
def on(n): return WANT == 'all' or n in WANT.split(',')
if on('q'): shot('q', 36, 27, 21, (0, -.2, -.1), (1.6, 1), False)
if on('qb'): shot('qb', 148, 30, 21, (0, .1, 0), (1.6, 1), False)
if on('top'): shot('top', 0, 89.99, 12.2, (0, -.3, 0), (1, 1))
if on('side'): shot('side', 90, 0, 12.2, (0, -.3, .3), (1.6, .56))
if on('front'): shot('front', 0, 0, 12.2, (0, 0, .4), (1.6, .56))
if on('under'): bpy.data.lights['under'].energy = 2.6; shot('under', 28, -42, 21, (0, -.2, -.1), (1.6, 1), False)
if on('parts'):
    m = bpy.data.materials.new('move'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.75, .30, .05, 1)
    for n in ('flap_in', 'flap', 'aileron', 'elevator', 'rudder_L', 'rudder_R', 'canopy', 'bay_doors', 'gear_doors'):
        for sl in o[n].material_slots: sl.link = 'OBJECT'; sl.material = m
    shot('parts_top', 0, 89.99, 12.2, (0, .3, 0), (1, .9)); bpy.data.lights['under'].energy = 2.6; shot('parts_low', 0, -89.99, 12.2, (0, .3, 0), (1, .9), roll=180)
print('DONE')
