"""blender -b --factory-startup --python shots.py -- jobs.json   jobs: {"out", "shots": [{"name", "model", "view": item|top|side, "res", "scale", "target", "yaw", "pitch", "light"}]}
Writes <name>.png (beauty), _id.png (one flat colour per object), _n.png (camera normals): pictures.py draws the lines from the last two."""
import bpy, colorsys, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); J = json.load(open(sys.argv[-1]))
import kit, models
from mathutils import Vector
sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.60, .66, .76, 1); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.clip_end = 200; cam.data.sensor_fit = 'VERTICAL'; sc.camera = cam
SUN = [(bpy.data.objects.new(n, bpy.data.lights.new(n, 'SUN')), d, e, c) for n, d, e, c in (('key', (-.55, 1.0, .75), 4.2, (1, .97, .92)), ('fill', (1.0, .1, .8), 1.3, (.82, .88, 1)), ('rim', (.2, .9, -.9), 1.5, (.9, .95, 1)))]      # directions in the camera frame (right, up, back)
flat = bpy.data.materials.new('flat'); flat.use_nodes = True; nt = flat.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0]); oi = nt.nodes.new('ShaderNodeObjectInfo'); nt.links.new(oi.outputs['Color'], em.inputs[0])
nor = bpy.data.materials.new('nor'); nor.use_nodes = True; nt = nor.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); e2 = nt.nodes.new('ShaderNodeEmission'); nt.links.new(e2.outputs[0], nt.nodes['Material Output'].inputs[0]); ge = nt.nodes.new('ShaderNodeNewGeometry'); vt = nt.nodes.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'; vt.convert_from = 'WORLD'; vt.convert_to = 'CAMERA'; nt.links.new(ge.outputs['Normal'], vt.inputs[0]); mr = nt.nodes.new('ShaderNodeVectorMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = (.5, .5, .5); mr.inputs[2].default_value = (.5, .5, .5); nt.links.new(vt.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], e2.inputs[0])
have = None
for s in J['shots']:
    if have != s['model']:
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o is not cam and all(o is not q[0] for q in SUN)]; models.MODELS[s['model']](); have = s['model']
        for i, o in enumerate(o for o in bpy.data.objects if o.type in ('MESH', 'FONT')): o.color = (*colorsys.hsv_to_rgb(i * .381966 % 1, .45 + .5 * (i * .7548 % 1), .35 + .65 * (i * .5698 % 1)), 1)
    for o in [cam, *(q[0] for q in SUN)]:
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    y, p = math.radians(s.get('yaw', 35)), math.radians(s.get('pitch', 24)); d, up = {'item': (Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))), 'Y'), 'top': (Vector((0, 0, 1)), 'Y'), 'side': (Vector((0, -1, 0)), 'Y')}[s['view']]
    q = d.to_track_quat('Z', 'Y'); cam.location = Vector(s.get('target', (0, 0, 0))) + d * 60; cam.rotation_euler = (0, 0, 0) if s['view'] == 'top' else q.to_euler(); cam.data.ortho_scale = s['scale']; Mx = cam.rotation_euler.to_matrix(); L = s.get('light', 1)
    for o, v, e, c in SUN: o.data.energy = e * L; o.data.color = c; o.data.angle = .1; o.rotation_euler = (Mx @ Vector(v)).to_track_quat('Z', 'Y').to_euler()
    bg.inputs[1].default_value = .62 * L; sc.render.resolution_x, sc.render.resolution_y = s['res']; vl = bpy.context.view_layer
    for tag, m, n, vtx in (('', None, 48, 'Standard'), ('_id', flat, 8, 'Raw'), ('_n', nor, 8, 'Raw')): vl.material_override = m; sc.eevee.taa_render_samples = n; sc.view_settings.view_transform = vtx; sc.render.filepath = f"{J['out']}/{s['name']}{tag}.png"; bpy.ops.render.render(write_still=True)
print('SHOTS DONE')
