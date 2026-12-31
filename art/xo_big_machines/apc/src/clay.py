"""Clay views. blender -b --factory-startup --python src/clay.py -- <out dir> <view,view..|all> [size]   (soldier and M.A.R.S. from tmp/geo, only for size)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apc as A
from kit import *
import numpy as np
argv = sys.argv[sys.argv.index('--')+1:]; OUT = argv[0]; WANT = argv[1]; S = int(argv[2]) if len(argv) > 2 else 900; os.makedirs(OUT, exist_ok=True)
o = A.build(); A.report(o); sc = bpy.context.scene; GEO = os.path.join(A.ROOT, 'tmp/geo'); MARS = os.path.join(A.ROOT, '../../xo_slice6_units/tmp/geo/mars_none.obj')
VAL = {'hull': .34, 'hull2': .26, 'dark': .13, 'gun': .10, 'tyre': .09, 'steel': .22, 'glass': .03, 'lamp': .85, 'inside': .40, 'orange': .40, 'brass': .30, 'tarp': .22, 'red': .25, 'man': .62, 'tile': .03, 'ground': .12}
for n, v in VAL.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (v, v*.985, v*.95, 1); b.inputs['Roughness'].default_value = .55 if n != 'glass' else .15
def loadobj(p, name, skip=('dropshadow', )):      # Unity space OBJ -> Blender, front -Y
    vs, fs, on = [], [], True
    for l in open(p, encoding='utf-8'):
        if l[:2] == 'v ': x, y, z = map(float, l.split()[1:4]); vs.append((-x, -z, y))
        elif l[:2] == 'g ': on = not any(s in l for s in skip)
        elif l[:2] == 'f ' and on: fs.append([int(c.split('/')[0])-1 for c in l.split()[1:4]][::1])
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.materials.append(bpy.data.materials['man']); [setattr(q, 'use_smooth', True) for q in me.polygons]; me.validate(); return me
def put(me, p, yaw=0): x = bpy.data.objects.new(me.name, me); sc.collection.objects.link(x); x.location = p; x.rotation_euler.z = math.radians(yaw); return x
men = {}
def man(pose, p, yaw=0):        # yaw 0 = looks to the front of the vehicle
    f = os.path.join(GEO, f'sol_{pose}.obj')
    if not os.path.exists(f): return None
    men[pose] = men.get(pose) or loadobj(f, pose, ('dropshadow', 'ballistic') if pose == 'sit' else ('dropshadow',)); return put(men[pose], p, yaw)
# ground with tile lines
g = obj('ground', box(-14, 14, -14, 14, -.02, 0)); g.data.materials.append(bpy.data.materials['ground'])
def grid():
    for i in range(-8, 9):
        for a in (box(i-.5-.012, i-.5+.012, -7.5, 7.5, 0, .003), box(-7.5, 7.5, i-.5-.012, i-.5+.012, 0, .003)): x = obj('l', a); x.data.materials.append(bpy.data.materials['tile'])
sc.render.engine = 'BLENDER_EEVEE'; e = sc.eevee; e.taa_render_samples = 48; e.use_raytracing = True; e.use_fast_gi = True; e.fast_gi_distance = 0; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .68, .78, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .34
for n, rot, en, ang in (('key', (48, 0, 38), 4.2, 5), ('rim', (65, 0, 205), 1.1, 20)): l = bpy.data.lights.new(n, 'SUN'); l.energy = en; l.angle = math.radians(ang); q = bpy.data.objects.new(n, l); q.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(q)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
def shot(name, yaw, pitch, scale, at=(0, 0, .8), res=(1.5, 1), ortho=True):       # yaw 0 = from the front, 90 = from its left (+X)
    y, p = math.radians(yaw), math.radians(pitch); d = V((math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p))); at = V(at)*K; scale = scale*K; cam.location = at+d*(12 if ortho else scale); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.ortho_scale = scale; cam.data.lens = 50; sc.render.resolution_x, sc.render.resolution_y = int(S*res[0]), int(S*res[1]); sc.render.filepath = os.path.join(OUT, name+'.png'); bpy.ops.render.render(write_still=True)
def on(n): return WANT == 'all' or n in WANT.split(',')
if on('side'): shot('side', 90, 3, 6.0, (0, 0, 1.0), (1.6, .75))
if on('front'): shot('front', 0, 3, 3.9, (0, 0, 1.0), (1, .9))
if on('back'): shot('back', 180, 3, 3.9, (0, 0, 1.0), (1, .9))
if on('q'): shot('q', 38, 18, 9.5, (0, -.1, .75), (1.6, 1), False)
if on('low'): shot('low', 28, 6, 8.0, (0, -.2, .85), (1.6, 1), False)
if on('qb'): shot('qb', 145, 24, 9.5, (0, .1, .75), (1.6, 1), False)
if on('top'): shot('top', 90, 89, 6.0, (0, 0, .8), (1.6, .85))
def square():      # the 3 x 3 tiles
    for a in (box(-1.5, 1.5, -1.53, -1.47, 0, .005), box(-1.5, 1.5, 1.47, 1.53, 0, .005), box(-1.53, -1.47, -1.5, 1.5, 0, .005), box(1.47, 1.53, -1.5, 1.5, 0, .005)): x = obj('sq', a); x.data.materials.append(bpy.data.materials['man'])
if on('game') or on('open') or on('small') or on('cut'):
    grid(); square()
    if on('game'): extra = [man('idle', (2, -1.0, 0), -30), man('idle', (2, 1.0, 0), 20)]+([put(loadobj(MARS, 'mars'), (-2, -1.0, 0))] if os.path.exists(MARS) else []); shot('game', 35, 48, 9.4, (.0, 0, .5), (1.5, 1)); [bpy.data.objects.remove(x) for x in extra if x]
if on('open'):
    o['ramp'].rotation_euler.x = math.radians(-105); o['rear_hatch'].rotation_euler.x = math.radians(80); o['side_door'].location.y += .74*K; o['side_door'].location.x += .05*K
    bpy.context.view_layer.update(); man('idle', (1.4, 2.5, 0), 200); man('runL2', (-.1, 3.4, 0), 180); man('runR1', (.1, 2.15, .06), 180); shot('open', 148, 30, 12.0, (0, 1.2, .5), (1.6, 1), False)
if on('cut'):
    o['side_door'].location.y = (A.DOOR[1]+.74)*K; bpy.context.view_layer.update()
    for n in ('turret', 'mount', 'main_gun', 'mg'): o[n].hide_render = True
    for n in ('hull', 'inside', 'side_door', 'ramp', 'rear_hatch'):
        x = o[n]; bm = new(); bm.from_mesh(x.data); bm.transform(x.matrix_world); r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, 1.30*K), plane_no=(0, 0, 1), clear_outer=True); me = bpy.data.meshes.new('c'); bm.to_mesh(me); x.hide_render = True; y = bpy.data.objects.new('cut', me); [me.materials.append(m) for m in x.data.materials]; sc.collection.objects.link(y)
    for i in range(6): s = 1 if i % 2 else -1; man('sit', (s*A.SX, (.30+(i//2)*.68)*K, A.SEAT), -90 if s > 0 else 90)
    man('sit', (0, -.86*K, A.SEAT), 0); shot('cut', 62, 56, 6.6, (0, 0, .5), (1.6, 1))
print('DONE')
