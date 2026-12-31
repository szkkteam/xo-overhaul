"""Copy of art/xo_slice4_units/src/render.py that finds the vanilla maps of every slice (made for the Xenopedia pages; figures also take "scale", fbx also "matrix" and "part").
blender -b --factory-startup --python render.py -- <jobs.json>   (do not edit in a review pass; it keeps the sheets comparable)
jobs: {"out": dir, "shots": [{"name", "res": [w,h], "yaw", "pitch", "scale" (ortho height in m), "target": [x,y,z] Unity, "bg": [r,g,b]|null (transparent),
  "samples", "figures": [{"obj": path, "at": [x,y,z], "yaw": deg, "tex": {material: {"_MainTex": png, "_EmissionMap": png, "_BumpMap": ...}}, "hide": [groups], "only": [groups]}],
  "fbx": [{"path", "at": [x,y,z] Unity, "tilt": deg, "stem": texture stem}]}]}
Maps that are not in "tex" are the vanilla ones (tmp/geo/van_<material>_<property>.png). Unity (x, y up, z front) -> Blender (x, -z, y), mirrored so that it looks as in the game."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector, Matrix
from pathlib import Path
A_ = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(A_/'xo_slice4_units/src'))
from geo import load
GEOS = [A_/f'xo_slice{n}/tmp/geo' for n in ('6_units', '5_units', '4_units', '8_officers')]; NRM = A_/'xo_xenopedia/tmp/nrm'
J = json.loads(Path(sys.argv[-1]).read_text()); sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; WN = w.node_tree; amb = WN.nodes.new('ShaderNodeBackground'); mixs = WN.nodes.new('ShaderNodeMixShader'); lp = WN.nodes.new('ShaderNodeLightPath')
WN.links.new(lp.outputs['Is Camera Ray'], mixs.inputs[0]); WN.links.new(amb.outputs[0], mixs.inputs[1]); WN.links.new(bg.outputs[0], mixs.inputs[2]); WN.links.new(mixs.outputs[0], WN.nodes['World Output'].inputs['Surface']); amb.inputs[0].default_value = (.62, .68, .78, 1)
SUN = (('key', (48, 0, 30), 9.0, (1, .97, .92)), ('fill', (60, 0, -70), 3.0, (.82, .88, 1)), ('rim', (55, 0, 170), 2.6, (1, 1, 1)))
lights = []
for name, rot, e, col in SUN:
    l = bpy.data.lights.new(name, 'SUN'); l.energy = e; l.color = col; l.angle = .15; o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); lights.append(o)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.type = 'ORTHO'; cam.clip_end = 100
EM = {'cyberdrone_upper_heavy': (.54, .86, .29), 'cyberdrone_lower_emis': (.54, .86, .29)}      # _EmissionColor of the vanilla material; looks.json cannot change it
TINT = {'cyberdrone_upper_heavy': .87, 'cyberdrone_lower_heavy': .87, 'cyberdrone_organic': .76, 'cyberdrone_lower_emis': .67}
SMOOTH = {'andron_warrior_red': .45, 'brute_armoured': .30}
def lin(c): return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
def nrm(path):          # DXT5nm: x in alpha, y in green
    return NRM/(Path(path).stem+'.png')     # made by units.py
mats = {}
def material(name, over, stem=None):
    key = (name, json.dumps(over, sort_keys=True), stem)
    if key in mats: return mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .35
    sm = SMOOTH.get(name, .4); b.inputs['Roughness'].default_value = 1-sm
    def P(prop):
        if stem: q = Path(stem+{'_MainTex': '_basecolor', '_EmissionMap': '_emission', '_OcclusionMap': '_ao', '_BumpMap': '_normal'}[prop]+'.png')
        else: q = Path(over.get(prop) or next((g/f'van_{name}{prop}.png' for g in GEOS if (g/f'van_{name}{prop}.png').exists()), 'none'))
        return q if q.exists() else None
    def tex(path, data=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(path), check_existing=True); n.image.alpha_mode = 'CHANNEL_PACKED'
        if data: n.image.colorspace_settings.name = 'Non-Color'
        return n.outputs[0]
    def mul(a, c, fac=1):
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = fac; nt.links.new(a, x.inputs[6])
        if isinstance(c, tuple): x.inputs[7].default_value = (*c, 1)
        else: nt.links.new(c, x.inputs[7])
        return x.outputs[2]
    if P('_MainTex'):
        c = tex(P('_MainTex'))
        if name in TINT: c = mul(c, (lin(TINT[name]),)*3)
        if P('_OcclusionMap'): c = mul(c, tex(P('_OcclusionMap'), True), .7)
        nt.links.new(c, b.inputs['Base Color'])
    if P('_BumpMap'):
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(P('_BumpMap') if stem else nrm(P('_BumpMap')), True), nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    e = P('_EmissionMap')
    if e: c = tex(e); c = mul(c, tuple(lin(x) for x in EM[name])) if name in EM else c; nt.links.new(c, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    elif name in EM: b.inputs['Emission Color'].default_value = (*[lin(x) for x in EM[name]], 1); b.inputs['Emission Strength'].default_value = 1.0
    mats[key] = m; return m
cache = {}
def figure(f):
    p = str(f['obj']); objs = []
    if p not in cache: cache[p] = load(p)
    for (g, mat), (v, t, n, tri) in cache[p].items():
        if 'dropshadow' in g or 'engine_fx' in g or g in f.get('hide', []) or f.get('only') and g not in f['only']: continue
        if mat is None: mat = f.get('mat')
        me = bpy.data.meshes.new(g); me.from_pydata(np.stack([-v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], tri[:, ::-1].tolist()); uv = me.uv_layers.new(); uv.data.foreach_set('uv', t[tri[:, ::-1]].reshape(-1, 2).ravel())
        for q in me.polygons: q.use_smooth = True
        if np.abs(n).sum() > 0: me.normals_split_custom_set_from_vertices(np.stack([-n[:, 0], -n[:, 2], n[:, 1]], 1).tolist())
        o = bpy.data.objects.new(g, me); sc.collection.objects.link(o); me.materials.append(material(mat, f.get('tex', {}).get(mat, {})))
        x, y, z = f.get('at', (0, 0, 0)); o.matrix_world = Matrix.Translation((-x, -z, y)) @ Matrix.Rotation(math.radians(f.get('yaw', 0)), 4, 'Z') @ Matrix.Rotation(math.radians(f.get('tilt', 0)), 4, 'X') @ Matrix.Diagonal((*[f.get('scale', 1)]*3, 1)); objs.append(o)
    return objs
def fbx(f):
    old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(f['path'])); new = [o for o in bpy.data.objects if o not in old]; x, y, z = f.get('at', (0, 0, 0))
    M = Matrix(f['matrix']) if 'matrix' in f else Matrix.Translation((-x, -z, y)) @ Matrix.Rotation(math.radians(f.get('tilt', 0)), 4, 'X') @ Matrix.Diagonal((*[f.get('scale', 1)]*3, 1))
    for o in [o for o in new if f.get('part') and o.type == 'MESH' and not o.name.startswith(tuple(f['part']))]: new.remove(o); bpy.data.objects.remove(o)
    for o in new:
        if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(material('gun', {}, f['stem']))
        if o.parent is None: o.matrix_world = M @ o.matrix_world
    return new
for s in J['shots']:
    objs = [o for f in s.get('figures', []) for o in figure(f)]+[o for f in s.get('fbx', []) for o in fbx(f)]
    yaw, pitch = math.radians(s['yaw']), math.radians(s['pitch']); d = Vector((math.sin(yaw)*math.cos(pitch), -math.cos(yaw)*math.cos(pitch), math.sin(pitch))); x, y, z = s.get('target', (0, .68, 0)); co.location = Vector((-x, -z, y))+d*20
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); L = s.get('light', 1.0)
    for l, (_, r, e, _) in zip(lights, SUN): l.rotation_euler = (math.radians(r[0]), 0, math.radians(r[2])+yaw); l.data.energy = e*L
    c = s.get('bg', [.10, .115, .14]); sc.render.film_transparent = c is None; bg.inputs[0].default_value = (*(c or (.25, .28, .33)), 1); bg.inputs[1].default_value = 1.0
    amb.inputs[1].default_value = .75*L
    W, H = s['res']; cam.sensor_fit = 'VERTICAL'; cam.ortho_scale = s['scale']; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.eevee.taa_render_samples = s.get('samples', 32)
    sc.render.image_settings.color_mode = 'RGBA' if c is None else 'RGB'; sc.render.filepath = str(Path(J['out'])/(s['name']+'.png')); bpy.ops.render.render(write_still=True)
    for o in objs: bpy.data.objects.remove(o)
