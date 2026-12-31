"""Armature, clips and FBX.  blender -b --factory-startup --python src/rig.py   (apc.blend -> mastiff_rig.blend, export/mastiff.fbx)
One skinned mesh, every vertex on exactly one bone (rigid). All bones: local X = right, Y = up, Z = front, as in Unity. 30 frames per second, clips in place."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import random
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FPS = 30; R = .56*K; TURN = 2*math.pi*R
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'apc.blend')); sc = bpy.context.scene; sc.render.fps = FPS; O = {o.name: o for o in bpy.data.objects}; pos = {n: o.matrix_world.translation.copy() for n, o in O.items()}
GR = (0, .52*K, 1.76*K)
BONES = [('root', None, (0, 0, 0)), ('hull', 'root', (0, 0, .45)), ('turret', 'hull', pos['turret']), ('mount', 'turret', pos['mount']), ('gun', 'mount', pos['main_gun']), ('mg', 'mount', pos['mg']), ('ramp', 'hull', pos['ramp']), ('rear_hatch', 'hull', pos['rear_hatch']), ('side_door', 'hull', pos['side_door']),
         ('steer_FL', 'root', pos['wheel_FL']), ('steer_FR', 'root', pos['wheel_FR']), ('wheel_FL', 'steer_FL', pos['wheel_FL']), ('wheel_FR', 'steer_FR', pos['wheel_FR']), ('wheel_RL', 'root', pos['wheel_RL']), ('wheel_RR', 'root', pos['wheel_RR'])]
OF = {'hull': 'hull', 'inside': 'hull', 'main_gun': 'gun'}      # mesh part -> bone, otherwise the same name
SOCK = {'muzzle_main': 'gun', 'muzzle_mg': 'mount'}
arm = bpy.data.armatures.new('mastiff_rig'); rig = bpy.data.objects.new('mastiff_rig', arm); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, p, h in BONES: b = arm.edit_bones.new(n); b.head = V(h); b.tail = V(h)+V((0, 0, .18)); b.roll = 0; b.parent = arm.edit_bones[p] if p else None
bpy.ops.object.mode_set(mode='OBJECT')
# one mesh
parts = [o for o in O.values() if o.type == 'MESH']; bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    m = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.matrix_world = m; g = o.vertex_groups.new(name=OF.get(o.name, o.name)); g.add(range(len(o.data.vertices)), 1, 'REPLACE'); o.select_set(True)
bpy.context.view_layer.objects.active = O['hull']; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join(); mesh = O['hull']; mesh.name = 'mastiff'; mesh.data.name = 'mastiff'
mesh.data.materials.clear(); mesh.data.materials.append(bpy.data.materials.new('m_mastiff')); mesh.parent = rig; mesh.modifiers.new('rig', 'ARMATURE').object = rig
FACE = lambda n, p: (0 if n == 'seat_driver' else -90 if p.x > 0 else 90) if n.startswith('seat') else 180 if n.startswith('exit_rear') else 90 if n == 'exit_side' else 0       # Z of the point = where the soldier looks
for e in [o for o in bpy.data.objects if o.type == 'EMPTY']:
    b = SOCK.get(e.name, 'hull'); p = pos[e.name]; e.parent = rig; e.parent_type = 'BONE'; e.parent_bone = b; bpy.context.view_layer.update(); e.matrix_world = M.Translation(p)@rig.data.bones[b].matrix_local.to_3x3().to_4x4()@M.Rotation(math.radians(FACE(e.name, p)), 4, 'Y')
P = rig.pose.bones
for b in P: b.rotation_mode = 'XYZ'
rnd = random.Random(4); INFO = {}
def ease(t): t = min(max(t, 0), 1); return t*t*(3-2*t)
def clip(name, n, f, loop=False):       # f(frame) -> {bone: ((rx, ry, rz) in degrees, (x, y, z))}; every bone is keyed
    a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data_create(); rig.animation_data.action = a
    for i in range(n+1):
        q = f(i)
        for b in P:
            r, l = q.get(b.name, ((0, 0, 0), (0, 0, 0))); b.rotation_euler = [math.radians(x) for x in r]; b.location = l; b.keyframe_insert('rotation_euler', frame=i); b.keyframe_insert('location', frame=i)
    for c in curves(a):
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
    a.frame_range = (0, n); INFO[name] = dict(frames=n, seconds=round(n/FPS, 2), loop=loop)
def curves(a): return a.fcurves if hasattr(a, 'fcurves') else [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
WH = ('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'); S = lambda i, n, k=1, p=0: math.sin(2*math.pi*(k*i/n+p))
def hum(i, n): return ((.06*S(i, n, 6), 0, .08*S(i, n, 4, .2)), (0, .0022*S(i, n, 6), 0))       # engine
clip('idle', 60, lambda i: {'hull': hum(i, 60), 'turret': ((0, 1.2*S(i, 60), 0), (0, 0, 0))}, True)
def drive(i, n=30): return {'hull': ((.55*S(i, n, 2)+.25*S(i, n, 3, .3), 0, .5*S(i, n, 1, .1)), (0, .009*S(i, n, 2, .25), 0)), **{w: ((360*i/n, 0, 0), (0, .006*S(i, n, 2, .13*k), 0)) for k, w in enumerate(WH)}}
clip('drive', 30, drive, True)          # one turn of the wheels
def stop(i, n=42):         # rolls out over half a turn in one second (starts at the speed of 'drive'), nose dips while braking, then rocks back
    t = i/30; roll = 180*(1-(1-min(t, 1))**2); d = 1.9*ease(t/.45) if t < 1 else 1.9*math.exp(-9*(t-1))*math.cos(2*math.pi*(t-1)*3.0); return {'hull': ((d*ease((1.4-t)/.12), 0, 0), (0, -.010*d/1.9*ease((1.4-t)/.12), 0)), **{w: ((roll, 0, 0), (0, 0, 0)) for w in WH}}
clip('drive_stop', 42, stop)
clip('turn_left', 30, lambda i: {**drive(i), 'steer_FL': ((0, 22, 0), (0, 0, 0)), 'steer_FR': ((0, 18, 0), (0, 0, 0))}, True); clip('turn_right', 30, lambda i: {**drive(i), 'steer_FL': ((0, -18, 0), (0, 0, 0)), 'steer_FR': ((0, -22, 0), (0, 0, 0))}, True)
def sweep(i, n=120):       # left, right, back to the middle; the gun looks up and down
    t = i/n; y = 70*ease(t/.25) if t < .30 else 70-140*ease((t-.30)/.35) if t < .70 else -70*(1-ease((t-.70)/.28)); return {'hull': hum(i, 60), 'turret': ((0, y, 0), (0, 0, 0)), 'mount': ((-12*ease((t-.18)/.1)*(1-ease((t-.40)/.12)), 0, 0), (0, 0, 0))}
clip('turret_sweep', 120, sweep)
def burst(i, n=54):        # spins up 10 frames, fires 10..40, runs down
    v = ease(i/10)*(1-ease((i-40)/14)); fire = 10 <= i <= 40; a = 0
    for k in range(i): a += 41*ease(k/10)*(1-ease((k-40)/14))
    return {'mg': ((0, 0, a), (0, 0, 0)), 'mount': ((-.35*(i % 2)*fire, 0, 0), (0, 0, -.006*(i % 2)*fire)), 'turret': ((0, .25*S(i, 7)*fire, 0), (0, 0, 0)), 'hull': ((-.12*(i % 2)*fire, 0, 0), (0, 0, 0))}
clip('mg_burst', 54, burst)
def shot(i, n=48):         # fires on frame 4: barrel back 0.16, hull rocks on the springs
    t = i-4; g = 0 if t < 0 else -.16*(t+1)/2 if t < 1 else -.16*(1-ease((t-2)/14)); h = 0 if t < 0 else math.exp(-t/9)*math.sin(2*math.pi*t/17+.4); return {'gun': ((0, 0, 0), (0, 0, g)), 'mount': ((-1.6*max(h, 0), 0, 0), (0, 0, .15*g)), 'hull': ((-2.4*h, 0, 0), (0, .010*h, -.018*h)), **{w: ((-3*h, 0, 0), (0, 0, 0)) for w in WH}}
clip('main_gun', 48, shot)
def ramp(i, n=40, k=1):       # hatch first, then the ramp falls and bounces
    t = i/n if k > 0 else 1-i/n; h = 80*ease(t/.45); r = 100*ease((t-.20)/.62)**1.35; b = 0 if t < .82 or k < 0 else 2.6*math.exp(-22*(t-.82))*abs(math.sin(2*math.pi*(t-.82)*6)); return {'rear_hatch': ((h, 0, 0), (0, 0, 0)), 'ramp': ((b-r, 0, 0), (0, 0, 0)), 'hull': ((-.35*ease((t-.8)/.05)*(1-ease((t-.85)/.12)), 0, 0), (0, 0, 0))}
clip('ramp_open', 40, ramp); clip('ramp_close', 40, lambda i: ramp(i, k=-1))
def door(i, n=24, k=1): t = i/n if k > 0 else 1-i/n; return {'side_door': ((0, 0, 0), (.05*K*ease(t/.22), 0, -.74*K*ease((t-.18)/.8)))}
clip('door_open', 24, door); clip('door_close', 24, lambda i: door(i, k=-1))
def wreck(i, n=60):        # hit: jumps, sinks onto the left front wheel, gun drops
    t = i/n; j = .05*math.sin(math.pi*min(t/.18, 1)); s = ease((t-.14)/.22); b = math.exp(-7*max(t-.36, 0))*math.sin(2*math.pi*max(t-.36, 0)*3.2) if t > .36 else 0; return {'hull': ((1.5*s+.5*b, 0, -2.1*s-.5*b), (0, j-.010*s, 0)), 'turret': ((0, 24*ease((t-.05)/.5), 0), (0, 0, 0)), 'mount': ((2.4*ease((t-.25)/.35)+.4*b, 0, 0), (0, 0, 0)), 'rear_hatch': ((26*ease((t-.08)/.2), 0, 0), (0, 0, 0)), 'steer_FL': ((0, -16*s, -7*s), (0, 0, 0)), 'steer_FR': ((0, -11*s, 0), (0, 0, 0)), 'mg': ((0, 0, 140*(1-(1-t)**2)), (0, 0, 0))}
clip('destroyed', 60, wreck)
# rest pose, checks, files
rig.animation_data.action = None
for b in P: b.rotation_euler = (0, 0, 0); b.location = (0, 0, 0)
bpy.context.view_layer.update(); mesh.data.update(); print('MESH', len(mesh.data.vertices), 'vertices', sum(len(p.vertices)-2 for p in mesh.data.polygons), 'triangles', len(rig.data.bones), 'bones', 'BOX', [tuple(round(f(v.co[i] for v in mesh.data.vertices), 3) for f in (min, max)) for i in range(3)])
json.dump(dict(fps=FPS, wheel_turn_units=round(TURN, 3), clips=INFO, sockets={n: dict(bone=SOCK.get(n, 'hull'), unity=[round(-p.x, 3), round(p.z, 3), round(-p.y, 3)], yaw=-FACE(n, p) % 360) for n, p in pos.items() if n.startswith(('muzzle', 'seat', 'exit'))}, pivots={n: [round(-V(h).x, 3), round(V(h).z, 3), round(-V(h).y, 3)] for n, _, h in BONES}), open(os.path.join(ROOT, 'export/mastiff.json'), 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'mastiff_rig.blend'), compress=True)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in bpy.data.objects]
bpy.ops.export_scene.fbx(filepath=os.path.join(ROOT, 'export/mastiff.fbx'), use_selection=True, object_types={'MESH', 'ARMATURE', 'EMPTY'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', global_scale=1., axis_forward='-Z', axis_up='Y', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0, path_mode='STRIP', embed_textures=False)
print('RIG DONE', INFO)
