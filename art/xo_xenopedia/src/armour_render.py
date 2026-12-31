"""Copy of art/xo_armour_fox/src/render.py: transparent, several mesh folders, arms lowered from the bind pose.
blender -b --factory-startup --python render.py -- <jobs.json>.  Bind pose renders of the vanilla bodies with chosen textures."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'xo_armour_fox/src'))
from common import *

J = json.loads(Path(sys.argv[-1]).read_text())
if J.get('mesh_dir'):
    pass
ARM, THICK = J.get('arm', [[.17, 1.0], [.41, .66]]), J.get('thick', .085); MD = [Path(x) for x in J['mesh_dir']]
def mesh_path(name, tris=None):
    for d in MD:
        for p in sorted(d.glob(name+'*.obj')):
            if p.stem.split('__')[0] == name and (tris is None or len(load_obj(p)[2]) == tris): return p
    raise FileNotFoundError(name)
def lower(v, deg):      # bring the arms of the bind pose down; v in Unity space, arm axis from the shoulder to the hand
    v = np.array(v, float); s = np.sign(v[:, 0]); (px, py), (hx, hy) = ARM; u = np.array([hx-px, hy-py]); u /= np.hypot(*u); dx, dy = np.abs(v[:, 0])-px, v[:, 1]-py
    sm = lambda t, a, b: (lambda q: q*q*(3-2*q))(np.clip((t-a)/(b-a), 0, 1)); along, perp = dx*u[0]+dy*u[1], -dx*u[1]+dy*u[0]; w = sm(along, -.02, .07)*sm(perp, -THICK-.03, -THICK)
    a = -np.radians(deg)*w; v[:, 0] = s*(px+dx*np.cos(a)-dy*np.sin(a)); v[:, 1] = py+dx*np.sin(a)+dy*np.cos(a); return v
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = 'BLENDER_EEVEE'
sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; sc.eevee.taa_render_samples = 64
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.20, 0.22, 0.26, 1); bg.inputs[1].default_value = 1.0
# the floor tone behind the figures
for name, rot, e, col in (('key', (48, 0, 30), 3.2, (1, .96, .9)), ('fill', (60, 0, -70), 1.2, (.8, .87, 1)), ('rim', (55, 0, 170), 2.0, (1, 1, 1))):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = e; l.color = col; l.angle = .2
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
lights = [bpy.data.objects[n] for n in ('key', 'fill', 'rim')]
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.type = 'ORTHO'

mats = {}
def material(spec):
    key = json.dumps(spec)
    if key in mats: return mats[key]
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .25
    def tex(path, data=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True)
        if data: n.image.colorspace_settings.name = 'Non-Color'
        return n
    col = tex(spec['d']).outputs[0]
    if spec.get('tint'):
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1
        nt.links.new(col, mix.inputs[6]); mix.inputs[7].default_value = (*spec['tint'], 1); col = mix.outputs[2]
    if spec.get('ao'):
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = .6
        nt.links.new(col, mix.inputs[6]); nt.links.new(tex(spec['ao'], True).outputs[0], mix.inputs[7]); col = mix.outputs[2]
    nt.links.new(col, b.inputs['Base Color'])
    if spec.get('e'):
        nt.links.new(tex(spec['e']).outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    if spec.get('n'):
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(spec['n'], True).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    mats[key] = m; return m

meshes = {}
def mesh(name, tris):
    if (name, tris) in meshes: return meshes[(name, tris)]
    v, t, f = load_obj(mesh_path(name, tris))
    if J.get('lower') and 'Head' not in name and 'Helmet' not in name and 'jetpack' not in name: v = lower(v, J['lower'])
    me = bpy.data.meshes.new(name)
    # Unity Y up, Z front -> Blender Z up, front -Y
    me.from_pydata([(p[0], -p[2], p[1]) for p in v], [], [[c[0] for c in tri] for tri in f])
    uv = me.uv_layers.new()
    uv.data.foreach_set('uv', np.array([t[c[1]] for tri in f for c in tri], np.float32).ravel())
    for p in me.polygons: p.use_smooth = True
    meshes[(name, tris)] = me; return me

for job in J['jobs']:
    objs = []
    for part in job['parts']:
        o = bpy.data.objects.new('o', mesh(part['mesh'], part.get('tris')).copy()); sc.collection.objects.link(o)
        o.data.materials.clear(); o.data.materials.append(material(part['mat'])); objs.append(o)
        px, py, pz = part.get('pos', (0, 0, 0)); o.location = (px, -pz, py); o.scale = (part.get('scale', 1),)*3
    for view, spec in J['views'].items():
        yaw, pitch = math.radians(spec['yaw']), math.radians(spec['pitch'])
        d = Vector((math.sin(yaw)*math.cos(pitch), -math.cos(yaw)*math.cos(pitch), math.sin(pitch)))
        tgt = Vector((0, 0, J.get('height', .63)))
        co.location = tgt + d*5; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        for l, base in zip(lights, ((48, 0, 30), (60, 0, -70), (55, 0, 170))):
            l.rotation_euler = (math.radians(base[0]), 0, math.radians(base[2]) + yaw*(0 if spec.get('world') else 1))
        cam.ortho_scale = spec['scale']
        sc.render.resolution_x, sc.render.resolution_y = spec['res']
        sc.render.filepath = str(Path(J['out'])/f"{job['name']}_{view}.png")
        bpy.ops.render.render(write_still=True)
    for o in objs: bpy.data.objects.remove(o)
