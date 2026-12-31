"""Clay renders of the walker (Workbench): blender -b --factory-startup --python art/xo_big_machines/mech/src/shots.py -- sheet|walk
sheet -> renders/ursa_clay_sheet.png cells in tmp/cells; walk -> frames in tmp/walk (python src/gif.py makes the GIF)."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).parent))
import mech
from mech import V, P
A = mech.A; mode = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.shadow_intensity = .35
sh.show_object_outline = True; sh.object_outline_color = (.02, .02, .02)
sc.display.light_direction = (.35, .35, .85)
sc.world = bpy.data.worlds.new('w'); sc.world.color = (.23, .25, .28); sc.view_settings.view_transform = 'Standard'
sc.display.render_aa = '8'

def mat(name, col):
    m = bpy.data.materials.new(name); m.diffuse_color = (*col, 1); return m
def mesh(name, verts, faces, m, at=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = at; return o
def quad(x0, y0, x1, y1, z, m): return mesh('q', [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m)

def ground(nx=(-8, 8), ny=(-12, 12)):
    ft, ln = mat('floor', (.42, .43, .42)), mat('line', (.22, .23, .24))
    quad(-30, -30, 30, 30, -.012, ft)
    for i in range(nx[0], nx[1]+1): quad(i-.008, ny[0], i+.008, ny[1], -.006, ln)
    for j in range(ny[0], ny[1]+1): quad(nx[0], j-.008, nx[1], j+.008, -.006, ln)

def obj_file(path, name, m, height=None, skip=('shadow',)):
    """a baked vanilla mesh (Unity: y up, faces +z) -> here: faces -y"""
    V_, F, on = [], [], True
    for line in open(path):
        s = line.split()
        if not s: continue
        if s[0] == 'v': x, y, z = map(float, s[1:4]); V_.append(Vector((x, -z, y)))
        elif s[0] == 'g': on = not any(k in s[1].lower() for k in skip)
        elif s[0] == 'f' and on: F.append([int(c.split('/')[0])-1 for c in s[1:]])
    used = sorted({i for f in F for i in f}); at = {i: n for n, i in enumerate(used)}
    pts = [V_[i] for i in used]
    lo = min(p.z for p in pts); hi = max(p.z for p in pts); k = 1 if height is None else height/(hi-lo)
    pts = [Vector((p.x*k, p.y*k, (p.z-lo)*k)) for p in pts]
    print(name, 'size', [round(max(p[i] for p in pts)-min(p[i] for p in pts), 2) for i in range(3)])
    return mesh(name, pts, [[at[i] for i in f] for f in F], m)

def soldier(x, y, yaw=0):
    if not (A/'tmp/geo/soldier.obj').exists(): return mesh('nobody', [(-.3,0,0),(.3,0,0),(.3,0,1.8),(-.3,0,1.8)], [(0,1,2,3)], mat('man', (.62,.5,.38)), (x, y, 0))
    o = obj_file(A/'tmp/geo/soldier.obj', 'soldier', mat('man', (.62, .50, .38))); o.location = (x, y, 0); o.rotation_euler.z = math.radians(yaw); return o
def mars(x, y, yaw=0):
    o = obj_file(A.parents[1]/'xo_slice6_units/tmp/geo/mars_idle.obj', 'mars', mat('mars', (.30, .33, .36))); o.location = (x, y, 0); o.rotation_euler.z = math.radians(yaw); return o

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
def look(yaw, pitch, target, ortho=None, dist=20, lens=85):
    """yaw 0 = from the front (the mech faces -y), positive turns to its right side (-x)"""
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((-math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p)))
    cam.location = Vector(target)+d*dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: cam.data.ortho_scale = ortho
    else: cam.data.lens = lens
def shot(path, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)

import anim
STAND = dict(feet=anim.STAND, hips=(0, 0, -.04))
if mode == 'sheet':
    out = A/'tmp/cells'; out.mkdir(parents=True, exist_ok=True)
    ground(); arm = mech.build(); mech.apply(arm, mech.pose(**STAND)); K = mech.SCALE
    bpy.context.view_layer.update()
    for name, yaw, pitch in (('front', 0, 3), ('side', 90, 3), ('back', 180, 8), ('q_front', 35, 14), ('q_back', 148, 22)):
        look(yaw, pitch, (0, 0, 2.25*K), ortho=5.4*K); shot(out/f'{name}.png', 640, 640)
    for name, yaw in (('battle', 40), ('battle_back', 215)):
        look(yaw, 48, (0, 0, 1.9*K), dist=30, lens=170); shot(out/f'{name}.png', 640, 640)
    # beside a soldier and the M.A.R.S. on the grid
    s = soldier(-2.0, -.5, -15); m = mars(2.3, -.5, 20); bpy.context.view_layer.update()
    look(12, 14, (.1, 0, 2.05), dist=30, lens=130); shot(out/'compare.png', 960, 640)
    look(32, 48, (.1, -.2, 1.6), dist=40, lens=170); shot(out/'compare_battle.png', 960, 640)
    # 2x, 2.5x and 3x a soldier
    for o in [s, m]+list(arm.children)+[arm]: bpy.data.objects.remove(o, do_unlink=True)
    for i, n in enumerate((2, 2.5, 3)):
        k = n/3
        a = mech.build(f'u{i}'); mech.apply(a, mech.pose(**STAND)); a.location = ((i-1)*4.0, 0, 0); a.scale = (k, k, k)
        soldier((i-1)*4.0-1.7, -.9, 0)
    look(8, 9, (-.3, 0, 1.95), ortho=12.6); shot(out/'sizes.png', 1920, 620)
