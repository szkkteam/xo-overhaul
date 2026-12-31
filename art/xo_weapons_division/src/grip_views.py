"""Fixed grip check: a weapon FBX between the posed hands of a vanilla soldier (guide meshes: art/_reference/hands/, model metres, -Y muzzle, +Z up).
blender --background --factory-startup --python art/xo_weapons_division/src/grip_views.py -- --fbx <model.fbx> --tex <diffuse.png> --out <sheet.png>
Rows: idle (left hand where the clip leaves it), aim (left hand on left_handler = (0, -0.285, 0.05)). Columns: left, right, top, front three-quarter.
Prints how many weapon vertices sit inside each hand's reserved box. Do not edit: both the author and the reviewer use the same cameras."""
import bpy, sys, os, math, tempfile, subprocess, shutil
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
S = bpy.context.scene
S.render.engine = 'BLENDER_EEVEE'; S.view_settings.view_transform = 'Standard'
S.render.resolution_x, S.render.resolution_y = 620, 420
S.world = S.world or bpy.data.worlds.new('w'); S.world.use_nodes = True
S.world.node_tree.nodes['Background'].inputs[0].default_value = (.32, .34, .38, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .9
def mat(name, col=None, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .6
    if col: b.inputs['Base Color'].default_value = (*col, 1)
    if tex:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.abspath(tex)); m.node_tree.links.new(n.outputs[0], b.inputs['Base Color'])
    return m
bpy.ops.import_scene.fbx(filepath=os.path.abspath(arg('--fbx')))
gun = [o for o in bpy.context.selected_objects if o.type == 'MESH']; gm = mat('gun', tex=arg('--tex'))
for o in gun: o.data.materials.clear(); o.data.materials.append(gm)
for o in bpy.context.selected_objects:
    if o.type == 'EMPTY': print('socket', o.name, tuple(round(v, 4) for v in o.matrix_world.translation))
hands = {}
for p in ('idle', 'aim'):
    bpy.ops.wm.obj_import(filepath=f'{REPO}/art/_reference/hands/hands_{p}.obj', forward_axis='Y', up_axis='Z', use_split_groups=True)
    hands[p] = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    skin, cloth = mat('hand' + p, (.62, .36, .22)), mat('body' + p, (.10, .15, .20))
    for o in hands[p]: o.data.materials.clear(); o.data.materials.append(skin if 'hands' in o.name else cloth)
P = [o.matrix_world @ v.co for o in gun for v in o.data.vertices]
lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
print('bounds', [round(v, 3) for v in lo], [round(v, 3) for v in hi], 'tris', sum(len(p.vertices) - 2 for o in gun for p in o.data.polygons))
box = lambda x, y0, y1, z0, z1: sum(1 for p in P if abs(p.x) < x and y0 < p.y < y1 and z0 < p.z < z1)
print('left-hand box (|x|<.06, y -.38..-.19, z -.05..+.047): vertices inside =', box(.06, -.38, -.19, -.05, .047), '(want 0)')
sun = lambda e, r: (lambda o: (setattr(o, 'rotation_euler', r), setattr(o.data, 'energy', e)))(bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')))
for e, r in ((2.6, (math.radians(35), 0, math.radians(25))), (1.2, (math.radians(50), 0, math.radians(200)))):
    o = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); o.data.energy = e; o.rotation_euler = r; S.collection.objects.link(o)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.25
c = Vector((0, -.14, .03)); tmp = arg('--out') + '_tiles'; os.makedirs(tmp, exist_ok=True); tiles = []
for p in ('idle', 'aim'):
    for q in hands:
        for o in hands[q]: o.hide_render = q != p
    # directions the camera looks along; soldier's left is +X in Blender axes
    for n, d in (('left', (-1, 0, -.12)), ('right', (1, 0, -.12)), ('top', (0, .001, -1)), ('front', (-.75, .75, -.35))):
        d = Vector(d).normalized(); cam.location = c - d * 3; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if n == 'top': cam.rotation_euler = (0, 0, math.radians(90))
        for o in hands[p]:
            if n == 'top' and 'hands' not in o.name: o.hide_render = True
        S.render.filepath = os.path.join(tmp, f'{p}_{n}.png'); bpy.ops.render.render(write_still=True); tiles.append(S.render.filepath)
code = "import sys;from PIL import Image,ImageDraw;t=sys.argv[2:];W=Image.new('RGB',(2480,840));D=ImageDraw.Draw(W)\nfor i,f in enumerate(t):\n W.paste(Image.open(f).convert('RGB'),(i%4*620,i//4*420));D.text((i%4*620+8,i//4*420+8),f.replace(chr(92),'/').split('/')[-1][:-4],fill=(255,230,60))\nW.save(sys.argv[1])"
subprocess.run(['python', '-c', code, arg('--out')] + tiles, check=True); print('wrote', arg('--out'))
