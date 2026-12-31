"""Clay views of one plane. sh common/bl.sh <plane> <view,view|all> [size] -> <plane>/tmp/clay/*.png + info.json"""
import sys, os, math, json, importlib.util
C = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, C)
from kit import *
argv = sys.argv[sys.argv.index('--')+1:]; NAME, WANT = argv[:2]; S = int(argv[2]) if len(argv) > 2 else 700; ROOT = os.path.join(os.path.dirname(C), NAME); OUT = os.path.join(ROOT, 'tmp/clay'); os.makedirs(OUT, exist_ok=True)
[bpy.data.objects.remove(x) for x in list(bpy.data.objects)]
sp = importlib.util.spec_from_file_location('plane', os.path.join(ROOT, 'src/build.py')); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A); o = A.build(); bpy.context.view_layer.update(); sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get(); T = 0; pts = []
for x in o.values(): m = x.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); T += len(m.loop_triangles); pts += [v.co.copy() for v in m.vertices]
lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)]); mid = (lo+hi)/2; big = max(hi.x-lo.x, hi.y-lo.y); json.dump({'tris': T, 'size': [round(v, 2) for v in hi-lo], 'min': [round(v, 2) for v in lo], 'parts': sorted(o)}, open(os.path.join(OUT, 'info.json'), 'w')); print('TRIS', T, 'SIZE', [round(v, 2) for v in hi-lo], 'MIN', [round(v, 2) for v in lo], sorted(o))
VAL = {'hull': .36, 'hull2': .27, 'dark': .10, 'gun': .075, 'steel': .22, 'glass': .02, 'orange': .13, 'brass': .30, 'alien': .17, 'glow': .95, 'mark': .72, 'mark2': .06}
for n, v in VAL.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (v, v*.985, v*.95, 1); b.inputs['Roughness'].default_value = {'glass': .08, 'alien': .32}.get(n, .55)
    if n == 'alien': b.inputs['Metallic'].default_value = .5; b.inputs['Base Color'].default_value = (.20, .21, .24, 1)
sc.render.engine = 'BLENDER_EEVEE'; e = sc.eevee; e.taa_render_samples = 48; e.use_raytracing = True; e.use_fast_gi = True; e.fast_gi_distance = 0; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .68, .78, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .34
for n, rot, en, ang in (('key', (42, 0, 38), 2.9, 5), ('rim', (65, 0, 205), .8, 20), ('under', (165, 0, 30), .5, 30)): l = bpy.data.lights.new(n, 'SUN'); l.energy = en; l.angle = math.radians(ang); q = bpy.data.objects.new(n, l); q.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(q)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, yaw, pitch, res=(1.5, 1), ortho=True, roll=0):       # yaw 0 = from the front, 90 = from its left (+X)
    y, p = math.radians(yaw), math.radians(pitch); d = V((math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p))); cam.location = mid+d*(60 if ortho else big*2.25); q = (-d).to_track_quat('-Z', 'Y'); cam.rotation_euler = (q.to_matrix()@M.Rotation(math.radians(roll), 3, 'Z')).to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.ortho_scale = big*1.06; cam.data.lens = 60; sc.render.resolution_x, sc.render.resolution_y = int(S*res[0]), int(S*res[1]); sc.render.filepath = os.path.join(OUT, name+'.png'); bpy.ops.render.render(write_still=True)
def on(n): return WANT == 'all' or n in WANT.split(',')
under = bpy.data.lights['under']
if on('q'): shot('q', 36, 27, (1.6, 1), False)
if on('qb'): shot('qb', 148, 30, (1.6, 1), False)
if on('top'): shot('top', 0, 89.99, (1, 1))
if on('side'): shot('side', 90, 0, (1.6, .8))
if on('front'): shot('front', 0, 0, (1.6, .8))
if on('under'): under.energy = 2.6; shot('under', 28, -42, (1.6, 1), False); under.energy = .5
if on('body'): [setattr(x, 'hide_render', True) for n, x in o.items() if n.startswith('loads')]; shot('body', 0, 89.99, (1, 1)); [setattr(x, 'hide_render', False) for x in o.values()]
if on('parts'):
    m = bpy.data.materials.new('move'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.75, .30, .05, 1)
    for n, x in o.items():
        if n.startswith('mv_'):
            for sl in x.material_slots: sl.link = 'OBJECT'; sl.material = m
    shot('parts_top', 0, 89.99, (1, 1)); under.energy = 2.6; shot('parts_low', 0, -89.99, (1, 1), roll=180)
print('DONE')
