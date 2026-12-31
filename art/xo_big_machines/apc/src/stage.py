"""Scene for looks and clips: the game's gamma-space colours (maps read raw, view 'Raw', lights of the Unity check), vanilla soldiers and M.A.R.S. as actors.
blender -b --factory-startup --python src/stage.py -- <out dir> <views|all> [size]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GEO = os.path.join(ROOT, 'tmp/geo'); G6 = os.path.join(ROOT, '../../xo_slice6_units/tmp/geo'); SEATS = [((1 if i % 2 else -1)*.37, (.30+(i//2)*.68)*K, -.207, -90 if i % 2 else 90) for i in range(6)]
def material(name, clr, em=None, ao=None, nrm=None, tint=None, met=None, emk=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .25; b.inputs['Roughness'].default_value = .62
    def tex(p): n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p, check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; n.image.alpha_mode = 'CHANNEL_PACKED'; return n
    def mul(a, c, f): x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = f; nt.links.new(a, x.inputs[6]); nt.links.new(c, x.inputs[7]); return x.outputs[2]
    if isinstance(clr, tuple): b.inputs['Base Color'].default_value = (*clr, 1)
    else:
        c = tex(clr).outputs[0]; c = mul(c, tex(ao).outputs[0], .7) if ao and os.path.exists(ao) else c; nt.links.new(c, b.inputs['Base Color'])
    if em: nt.links.new(tex(em).outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emk
    if met: t = tex(met); r = nt.nodes.new('ShaderNodeMath'); r.operation = 'SUBTRACT'; r.inputs[0].default_value = 1; nt.links.new(t.outputs[1], r.inputs[1]); nt.links.new(r.outputs[0], b.inputs['Roughness']); q = nt.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = .35; nt.links.new(t.outputs[0], q.inputs[0]); nt.links.new(q.outputs[0], b.inputs['Metallic'])
    return m
def loadobj(p, skip=('dropshadow',)):      # Unity space, with uv and vanilla maps -> one mesh, front -Y
    vs, ts, F, mi, mats, on, cur = [], [], [], [], [], True, None
    for l in open(p, encoding='utf-8'):
        k = l[:2]
        if k == 'v ': x, y, z = map(float, l.split()[1:4]); vs.append((-x, -z, y))
        elif k == 'vt': ts.append([float(x) for x in l.split()[1:3]])
        elif k == 'g ': on = not any(s in l for s in skip)
        elif k == 'us': cur = l.split(None, 1)[1].strip()
        elif k == 'f ' and on:
            if cur not in mats: mats.append(cur)
            F.append([int(c.split('/')[0])-1 for c in l.split()[1:4]]); mi.append(mats.index(cur))
    me = bpy.data.meshes.new(os.path.basename(p)); me.from_pydata(vs, [], F); me.uv_layers.new().data.foreach_set('uv', np.array(ts, np.float32)[np.array(F).ravel()].ravel()); me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', [True]*len(F))
    for n in mats:
        m = bpy.data.materials.get('v_'+n)
        if not m:
            d = next((q for q in (GEO, G6) if os.path.exists(os.path.join(q, f'van_{n}_MainTex.png'))), None); m = material('v_'+n, os.path.join(d, f'van_{n}_MainTex.png'), None, os.path.join(d, f'van_{n}_OcclusionMap.png')) if d else material('v_'+n, (.12, .12, .13))
        me.materials.append(m)
    me.update(); return me
MEN = {}
def pose(p):
    if p not in MEN: MEN[p] = loadobj(os.path.join(GEO, f'sol_{p}.obj'), ('dropshadow', 'ballistic') if p.startswith('sit') else ('dropshadow',))
    return MEN[p]
def man(p, at, yaw=0): x = bpy.data.objects.new('man', pose(p)); bpy.context.scene.collection.objects.link(x); x.location = at; x.rotation_euler.z = math.radians(yaw); return x
def mars(at, yaw=0): x = bpy.data.objects.new('mars', loadobj(os.path.join(G6, 'mars_none.obj'))); bpy.context.scene.collection.objects.link(x); x.location = at; x.rotation_euler.z = math.radians(yaw); return x
SNAP = os.environ.get('SNAP', ROOT)       # another folder with *.blend and textures/
def setup(ground=(.235, .235, .225), night=False, samples=32, tex='mastiff', blend='apc.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SNAP, blend)); sc = bpy.context.scene; T = os.path.join(SNAP, 'textures', tex); m = material('apc', T+'_basecolor.png', T+'_emissive.png', T+'_ao.png', met=T+'_metallic.png'); o = {}
    for x in list(bpy.data.objects):
        o[x.name] = x
        if x.type == 'MESH': [x.data.materials.pop() for _ in range(len(x.data.materials))]; x.data.materials.append(m); x.data.polygons.foreach_set('material_index', [0]*len(x.data.polygons))
    sc.render.engine = 'BLENDER_EEVEE'; e = sc.eevee; e.taa_render_samples = samples; e.use_raytracing = False; e.use_fast_gi = True; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .55, .60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .16 if night else .85
    for n, rot, en, ang in (('key', (50, 0, 35), .95*math.pi, 4), ('second', (70, 0, -60), .36*math.pi, 20)): l = bpy.data.lights.new(n, 'SUN'); l.energy = en*(.14 if night else 1); l.angle = math.radians(ang); q = bpy.data.objects.new(n, l); q.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(q)
    g = obj('ground', box(-60, 60, -60, 60, -.02, 0)); gm = material('ground', ground); g.data.materials.append(gm); nt = gm.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
    c = nt.nodes.new('ShaderNodeTexCoord'); n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.6; n1.inputs['Detail'].default_value = 8; nt.links.new(c.outputs['Object'], n1.inputs['Vector']); r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = .72; r.inputs['To Max'].default_value = 1.25; nt.links.new(n1.outputs[0], r.inputs['Value']); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[0].default_value = ground; nt.links.new(r.outputs[0], v.inputs['Scale']); nt.links.new(v.outputs[0], b.inputs['Base Color'])
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; return sc, o, cam
def grid(n=16, square=True):
    m = material('line', (.13, .13, .125)); w = material('sq', (.82, .82, .80))
    for i in range(-n, n+1):
        for a in (box(i-.5-.010, i-.5+.010, -n-.5, n+.5, 0, .002), box(-n-.5, n+.5, i-.5-.010, i-.5+.010, 0, .002)): obj('l', a).data.materials.append(m)
    if square:
        for a in (box(-1.52, 1.52, -1.52, -1.48, 0, .004), box(-1.52, 1.52, 1.48, 1.52, 0, .004), box(-1.52, -1.48, -1.5, 1.5, 0, .004), box(1.48, 1.52, -1.5, 1.5, 0, .004)): obj('q', a).data.materials.append(w)
def look(cam, yaw, pitch, at, ortho=None, dist=6.5, lens=50):
    y, p = math.radians(yaw), math.radians(pitch); d = V((math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p))); cam.location = V(at)+d*(14 if ortho else dist); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.lens = lens; cam.data.ortho_scale = ortho or 1
def openup(o, t=1.): o['ramp'].rotation_euler.x = math.radians(-RAMPDEG*t); o['rear_hatch'].rotation_euler.x = math.radians(80*t); L = DOOR0; o['side_door'].location = (L[0]+.05*K*min(t*4, 1), L[1]+.74*K*t, L[2])
RAMPDEG, DOOR0 = 100, (1.40*K, -.39*K, .3*K)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; OUT = a[0]; WANT = a[1].split(','); S = int(a[2]) if len(a) > 2 else 900; os.makedirs(OUT, exist_ok=True); night = 'night' in WANT; sc, o, cam = setup(night=night); pre = 'n_' if night else ''
    def shot(n, res=(1.6, 1)): sc.render.resolution_x, sc.render.resolution_y = int(S*res[0]), int(S*res[1]); sc.render.filepath = os.path.join(OUT, pre+n+'.png'); bpy.ops.render.render(write_still=True)
    on = lambda n: n in WANT or 'all' in WANT
    if on('q'): look(cam, 38, 18, (0, -.05, .54), dist=6.8); shot('q')
    if on('ql'): look(cam, -34, 14, (0, -.05, .56), dist=6.8); shot('ql')
    if on('front'): look(cam, 0, 4, (0, 0, .72), 2.8); shot('front', (1, .9))
    if on('side'): look(cam, 90, 4, (0, 0, .72), 4.3); shot('side', (1.6, .75))
    if on('back'): look(cam, 180, 4, (0, 0, .72), 2.8); shot('back', (1, .9))
    if on('qb'): look(cam, 146, 24, (0, .05, .54), dist=6.8); shot('qb')
    if on('gun'): look(cam, 46, 24, (.02, -.05, 1.22), dist=3.2); shot('gun')
    if on('game') or on('open') or on('inside') or on('fit'): grid()
    if on('game'): x = [man('idle', (2, -1, 0), -30), man('idle', (2, 1, 0), 20), mars((-2, -1, 0))]; look(cam, 35, 48, (0, 0, .4), 6.8); shot('game', (1.5, 1)); [bpy.data.objects.remove(i) for i in x]
    if on('open'): openup(o); x = [man('idle', (1.45, 2.5, 0), 200), man('runL2', (-.1, 3.4, 0), 180), man('runR1', (.1, 2.2, .07), 180)]+[man('sit', s[:3], s[3]) for s in SEATS[:4]]; look(cam, 148, 28, (0, .85, .4), dist=8.4); shot('open'); [bpy.data.objects.remove(i) for i in x]; openup(o, 0)
    if on('inside'): openup(o); x = [man('sit', s[:3], s[3]) for s in SEATS]; look(cam, 176, 14, (0, .9, .55), dist=3.6, lens=42); shot('inside'); [bpy.data.objects.remove(i) for i in x]; openup(o, 0)
    print('STAGE DONE')
