"""blender -b --factory-startup --python shots.py -- jobs.json     jobs: {"out", "shots": [{"model", "view": stand|item, "res", "scale", "yaw", "pitch", "target", "light"}]}
Per model: <m>.png (beauty), _id (one flat colour per object), _n (camera normals), _g (colour of glowing parts, else black), _k (red = lamp or fluid behind glass)."""
import bpy, colorsys, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); J = json.load(open(sys.argv[-1]))
import kit, models
from mathutils import Vector, Matrix
sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .66, .74, 1); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.clip_end = 200; cam.data.sensor_fit = 'VERTICAL'; sc.camera = cam
SUN = [(bpy.data.objects.new(n, bpy.data.lights.new(n, 'SUN')), d, e, c) for n, d, e, c in (('key', (-.55, .85, .95), 3.8, (1, .97, .92)), ('fill', (1.0, .1, .8), 1.2, (.82, .88, 1)), ('rim', (.3, .9, -.9), 1.5, (.9, .95, 1)))]
def flatmat(name, normals=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0])
    if not normals: o = t.nodes.new('ShaderNodeObjectInfo'); t.links.new(o.outputs['Color'], e.inputs[0]); return m
    g = t.nodes.new('ShaderNodeNewGeometry'); v = t.nodes.new('ShaderNodeVectorTransform'); v.vector_type = 'NORMAL'; v.convert_from = 'WORLD'; v.convert_to = 'CAMERA'; t.links.new(g.outputs['Normal'], v.inputs[0]); a = t.nodes.new('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = a.inputs[2].default_value = (.5, .5, .5); t.links.new(v.outputs[0], a.inputs[0]); t.links.new(a.outputs[0], e.inputs[0]); return m
flat, nor = flatmat('flat'), flatmat('nor', True); vl = bpy.context.view_layer
for s in J['shots']:
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o is not cam and all(o is not q[0] for q in SUN)]; models.MODELS[s['model']]()
    for o in [cam, *(q[0] for q in SUN)]:
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    t = Vector(s.get('target', (0, 0, 0)))
    if s['view'] == 'stand': Mx = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1)))       # picture right = +Y, up = +X, towards the viewer = -Z
    else: y, p = math.radians(s.get('yaw', 35)), math.radians(s.get('pitch', 24)); Mx = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))).to_track_quat('Z', 'Y').to_matrix()
    cam.rotation_euler = Mx.to_euler(); cam.location = t + Mx @ Vector((0, 0, 60)); cam.data.ortho_scale = s['scale']; L = s.get('light', 1)
    for o, v, e, c in SUN: o.data.energy = e * L; o.data.color = c; o.data.angle = .12; o.rotation_euler = (Mx @ Vector(v)).to_track_quat('Z', 'Y').to_euler()
    bg.inputs[1].default_value = .62 * L; sc.render.resolution_x, sc.render.resolution_y = s['res']; O = [o for o in bpy.data.objects if o.type in ('MESH', 'FONT')]; em = lambda o: o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs
    C = {'_id': lambda i, o: colorsys.hsv_to_rgb(i * .381966 % 1, .45 + .5 * (i * .7548 % 1), .35 + .65 * (i * .5698 % 1)), '_g': lambda i, o: tuple((12.92 * v if v < .0031 else 1.055 * v ** (1 / 2.4) - .055) for v in em(o)['Emission Color'].default_value[:3]) if em(o)['Emission Strength'].default_value > .5 else (0, 0, 0), '_k': lambda i, o: (1, 0, 0) if o.name.startswith('glass') else (0, 0, 0)}
    for tag, m, n, vt in (('', None, 32, 'Standard'), ('_id', flat, 8, 'Raw'), ('_n', nor, 8, 'Raw'), ('_g', flat, 8, 'Raw'), ('_k', flat, 8, 'Raw')):
        if tag in C:
            for i, o in enumerate(O): o.color = (*C[tag](i, o), 1)
        vl.material_override = m; sc.eevee.taa_render_samples = n; sc.view_settings.view_transform = vt; sc.render.filepath = f"{J['out']}/{s.get('name', s['model'])}{tag}.png"; bpy.ops.render.render(write_still=True)
    print('SHOT', s['model'], flush=True)
print('SHOTS DONE')
