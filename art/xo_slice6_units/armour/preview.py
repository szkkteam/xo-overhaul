"""Clay renders of the posed preview OBJs: blender -b --factory-startup --python art/xo_slice6_units/armour/preview.py -- <out.png> [pose ...]
Run `python art/xo_slice6_units/src/rigfit.py <set> --preview` first. Body grey, gun dark, armour parts olive."""
import bpy, sys, math, mathutils
from pathlib import Path
A = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index('--')+1:]; out = Path(args[0]).resolve(); poses = args[1:] or ['bind', 'idle', 'aim', 'walk1', 'death']
tmp = A/'tmp/preview/r'; tmp.mkdir(parents=True, exist_ok=True)
def load(path):
    V, objs, name, F = [], {}, None, None
    for line in open(path):
        s = line.split()
        if s[0] == 'v': V.append(tuple(map(float, s[1:4])))
        elif s[0] == 'o': name = s[1]; objs[name] = []
        elif s[0] == 'f': objs[name].append([int(x)-1 for x in s[1:]])
    return V, objs
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.world = bpy.data.worlds.new("w"); sc.world.color = (.18, .19, .21)
sc.view_settings.view_transform = "Standard"
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'
sc.display.shading.show_cavity = True; sc.display.shading.show_shadows = True
sc.render.resolution_x = sc.render.resolution_y = 520; sc.render.film_transparent = False
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.75
VIEWS = {'front': (0, 4), 'side': (90, 4), 'back': (180, 4), 'game': (35, 45)}
files = []
for pose in poses:
    for o in list(sc.collection.objects):
        if o != cam: bpy.data.objects.remove(o, do_unlink=True)
    V, objs = load(A/f'tmp/preview/{pose}.obj')
    for name, faces in objs.items():
        used = sorted({i for f in faces for i in f}); at = {i: k for k, i in enumerate(used)}
        me = bpy.data.meshes.new(name); me.from_pydata([V[i] for i in used], [], [[at[i] for i in f] for f in faces]); me.update()
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        o.color = (.45, .45, .47, 1) if name == 'body' else (.07, .07, .09, 1) if name.startswith('gun') else (.22, .34, .10, 1)
    for view, (yaw, pitch) in VIEWS.items():
        y, p = math.radians(yaw), math.radians(pitch)
        d = mathutils.Vector((math.sin(y)*math.cos(p), math.cos(y)*math.cos(p), math.sin(p)))      # front = +Y
        target = mathutils.Vector((0, 0, .72 if pose != 'death' else .3))
        cam.location = target+d*5; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(tmp/f'{pose}_{view}.png'); bpy.ops.render.render(write_still=True); files.append(sc.render.filepath)
W, H = 520*len(VIEWS), 520*len(poses)
sheet = bpy.data.images.new('s', W, H, alpha=True); import numpy as np; buf = np.zeros((H, W, 4), np.float32)
for i, path in enumerate(files):
    im = bpy.data.images.load(path); a = np.array(im.pixels[:], np.float32).reshape(520, 520, 4)
    r, c = divmod(i, len(VIEWS)); buf[H-520*(r+1):H-520*r, 520*c:520*(c+1)] = a
sheet.pixels = buf.ravel().tolist(); sheet.filepath_raw = str(out); sheet.file_format = 'PNG'; sheet.save(); print('sheet', out, 'rows', poses)
