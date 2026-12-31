"""XW-7 URSA, our own giant walker: rigid parts on an own armature, with procedural animation.
blender -b --factory-startup --python art/xo_big_machines/mech/src/mech.py        -> export/ursa.blend
Authoring space: x = the mech's right, y = forward, z = up, metres (1 = 1 tile). P() turns it half round so that in the file
the mech faces -Y like every game model. Other scripts import this file for build() and pose()."""
import bpy, bmesh, math, sys
from pathlib import Path
from mathutils import Vector, Matrix

A = Path(__file__).resolve().parents[1]
def P(x, y, z): return Vector((-x, -y, z))
def V(x, y, z): return Vector((x, y, z))
# Game scale: a soldier is 1.25 units, a tile 1 x 1 unit. The walker is authored 4.5 high in metres and shown and exported at
# 3 x a soldier = 3.75 units. OFF moves the whole machine back so that it stands centred on its 3 x 3 square.
SCALE, OFF = 3*1.25/4.5, .35
def P(x, y, z): return Vector((-x, -(y-OFF), z))*SCALE      # a point, authoring -> file
def Pv(x, y, z): return Vector((-x, -y, z))*SCALE           # a movement
def invP(q): return Vector((-q.x/SCALE, -q.y/SCALE+OFF, q.z/SCALE))
COL = {'armour': (.30, .34, .22), 'panel': (.46, .49, .36), 'dark': (.075, .08, .09), 'metal': (.22, .23, .25),
       'gun': (.11, .12, .14), 'glass': (.05, .16, .20), 'glow': (.1, .9, 1.0), 'mark': (.85, .33, .05),
       'hazard': (.85, .62, .06), 'brass': (.55, .40, .14)}
sys.path.insert(0, str(Path(__file__).parent))
from model import *      # joints, BONES, EMPTIES, model(k)

# ---------------------------------------------------------------- primitives (authoring space in, one mesh per part)
class Kit:
    def __init__(self): self.parts = {}
    def bm(self, name, bone):
        k = (name, bone)
        if k not in self.parts: self.parts[k] = bmesh.new()
        return self.parts[k]
    def add(self, name, bone, pts, faces, mat):
        bm = self.bm(name, bone); vs = [bm.verts.new(P(*p)) for p in pts]; idx = list(COL).index(mat)
        for f in faces:
            face = bm.faces.new([vs[i] for i in f]); face.material_index = idx
    def hull(self, name, bone, pts, mat='armour', bev=.035):
        t = bmesh.new(); vs = [t.verts.new(Vector(p)) for p in pts]
        r = bmesh.ops.convex_hull(t, input=vs)
        dead = [v for v in r.get('geom_interior', []) if isinstance(v, bmesh.types.BMVert)]
        if dead: bmesh.ops.delete(t, geom=dead, context='VERTS')
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        bmesh.ops.dissolve_limit(t, angle_limit=.02, verts=t.verts, edges=t.edges)
        if bev: bmesh.ops.bevel(t, geom=list(t.edges), offset=bev, segments=1, affect='EDGES', clamp_overlap=True)
        t.verts.ensure_lookup_table(); t.verts.index_update()
        self.add(name, bone, [v.co.copy() for v in t.verts], [[v.index for v in f.verts] for f in t.faces], mat); t.free()
    def box(self, name, bone, c, s, mat='armour', rx=0, ry=0, rz=0, bev=.035):
        R = (Matrix.Rotation(math.radians(rz), 3, 'Z') @ Matrix.Rotation(math.radians(ry), 3, 'Y') @ Matrix.Rotation(math.radians(rx), 3, 'X'))
        self.hull(name, bone, [Vector(c)+R @ Vector((sx*s[0]/2, sy*s[1]/2, sz*s[2]/2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], mat, bev)
    def cyl(self, name, bone, a, b, r, mat='metal', n=10, r2=None, bev=.012):
        a, b = Vector(a), Vector(b); d = (b-a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); r2 = r if r2 is None else r2
        ring = lambda p, q: [p+(u*math.cos(2*math.pi*i/n)+w*math.sin(2*math.pi*i/n))*q for i in range(n)]
        self.hull(name, bone, ring(a, r)+ring(b, r2), mat, bev)
    def seg(self, name, bone, a, b, sa, sb, mat='armour', t0=0, t1=1, shift=0, bev=.035):
        """a tapered beam from a to b: sa/sb = (width, depth) at the ends; shift moves it forward of the bone line"""
        a, b = Vector(a), Vector(b); d = (b-a).normalized(); side = Vector((1, 0, 0)); nrm = side.cross(d).normalized(); side = d.cross(nrm)
        if nrm.y < 0: nrm = -nrm
        pts = []
        for t, (w, h) in ((t0, sa), (t1, sb)):
            c = a.lerp(b, t)+nrm*shift
            pts += [c+side*sx*w/2+nrm*sy*h/2 for sx in (-1, 1) for sy in (-1, 1)]
        self.hull(name, bone, pts, mat, bev)

# ---------------------------------------------------------------- build
def materials():
    out = []
    for n, c in COL.items():
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.diffuse_color = (*c, 1); out.append(m)
    return out

def build(tag='ursa'):
    mats = materials()
    arm = bpy.data.objects.new(tag, bpy.data.armatures.new(tag)); bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for name, head, tail, parent in BONES:
        b = arm.data.edit_bones.new(name); b.head = P(*head); b.tail = P(*tail)
    for name, head, tail, parent in BONES:
        if parent: arm.data.edit_bones[name].parent = arm.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    def hang(o, bone):
        bpy.context.scene.collection.objects.link(o); b = arm.data.bones[bone]
        o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = bone
        o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    k = Kit(); model(k)
    for (name, bone), bm in k.parts.items():
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f'{tag}_{name}_{bone}'); bm.to_mesh(me); bm.free()
        for m in mats: me.materials.append(m)
        hang(bpy.data.objects.new(f'{name}__{bone}', me), bone)
    for name, bone, at in EMPTIES:
        o = bpy.data.objects.new(name, None); o.empty_display_size = .1; hang(o, bone); o.matrix_basis = Matrix.Translation(P(*at))
    return arm

# ---------------------------------------------------------------- posing: every bone gets a world change D from the rest pose
def rot(pivot, axis, deg): return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-pivot)
def frame(a, b):
    d = (b-a).normalized(); n = Vector((1, 0, 0)).cross(d).normalized(); s = d.cross(n)
    return Matrix((s, d, n)).transposed().to_4x4()
def segment(a0, b0, a1, b1): return Matrix.Translation(a1) @ frame(a1, b1) @ frame(a0, b0).inverted() @ Matrix.Translation(-a0)

def leg(D, s, m, toe, pitch, toe_pitch, yaw):
    """toe = where the toe joint goes (authoring), pitch = heel-up, toe_pitch = toes down, yaw = foot turned left, degrees"""
    f = lambda v: V(v.x*m, v.y, v.z)
    hip0, knee0, hock0, ankle0, toe0 = f(HIP), f(KNEE), f(HOCK), f(ANKLE), f(TOE)
    Ry = Matrix.Rotation(math.radians(yaw), 3, 'Z')
    R = Ry @ Matrix.Rotation(math.radians(-pitch), 3, 'X')       # heel up = rotation about -x in authoring space
    ankle = toe+R @ (ankle0-toe0)
    Rt = Ry @ Matrix.Rotation(math.radians(-pitch*.45), 3, 'X')
    hock = ankle+Rt @ (hock0-ankle0)
    hip = invP(D['hips'] @ P(*hip0))
    a, b = (knee0-hip0).length, (hock0-knee0).length
    line = hock-hip; d = max(min(line.length, a+b-.005), abs(b-a)+.005); u = line.normalized()
    fwd = V(0, 1, 0)-u*u.y; fwd.normalize()
    ca = (a*a+d*d-b*b)/(2*a*d); knee = hip+u*(a*ca)+fwd*(a*math.sqrt(max(0, 1-ca*ca)))
    hock = hip+u*d; ankle = hock-Rt @ (hock0-ankle0); toe = ankle-R @ (ankle0-toe0)
    W = lambda v: P(*v)
    D[f'thigh_{s}'] = segment(W(hip0), W(knee0), W(hip), W(knee))
    D[f'shin_{s}'] = segment(W(knee0), W(hock0), W(knee), W(hock))
    D[f'tarsus_{s}'] = segment(W(hock0), W(ankle0), W(hock), W(ankle))
    # in the file the mech faces -Y, so "heel up" is a positive turn about world x
    Z = Matrix.Rotation(math.radians(yaw), 4, 'Z')
    D[f'foot_{s}'] = Matrix.Translation(W(ankle)) @ Z @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Translation(-W(ankle0))
    D[f'toe_{s}'] = Matrix.Translation(W(toe)) @ Z @ Matrix.Rotation(math.radians(toe_pitch), 4, 'X') @ Matrix.Translation(-W(toe0))
    # the hydraulic ram behind the knee: the barrel follows the thigh and aims at the shin eye, the rod the other way round
    a0, b0 = W(ram_a(m)), W(ram_b(m)); a1, b1 = D[f'thigh_{s}'] @ a0, D[f'shin_{s}'] @ b0
    D[f'ram_{s}'] = segment(a0, b0, a1, b1)
    D[f'rod_{s}'] = Matrix.Translation(b1) @ frame(a1, b1) @ frame(a0, b0).inverted() @ Matrix.Translation(-b0)

def pose(hips=(0, 0, 0), hips_rot=(0, 0, 0), torso=(0, 0), torso_drop=0.0, arms=(0, 0), feet=None, recoil=0.0, spin=0.0,
         lids=(0, 0), chin=0.0, boxes=0.0, mast=0.0, whip=0.0):
    """Authoring metres and degrees. hips: shift of the pelvis. hips_rot: (yaw left+, roll, pitch nose down+). torso: (yaw, pitch).
    arms: pitch (right, left), up+. feet: {R/L: ((x,y,z) of the toe joint from rest, heel up, toes down[, yaw])}. lids: open."""
    D = {'root': Matrix.Identity(4)}
    pv = P(0, -.1, 2.45); yaw, roll, pit = hips_rot
    D['hips'] = Matrix.Translation(Pv(*hips)) @ rot(pv, 'Z', yaw) @ rot(pv, 'Y', -roll) @ rot(pv, 'X', pit)
    ty, tp = torso
    D['torso'] = D['hips'] @ Matrix.Translation(Pv(0, 0, -torso_drop)) @ rot(P(*WAIST), 'Z', ty) @ rot(P(*WAIST), 'X', tp)
    D['chin_gun'] = D['torso'] @ rot(P(*CHIN), 'Z', chin)
    D['mast'] = D['torso'] @ rot(P(.20, -.72, 3.88), 'X', -mast)
    D['whip'] = D['torso'] @ rot(P(-.42, -.75, 3.90), 'X', -whip)
    for s, m, ap, lid in (('R', 1, arms[0], lids[0]), ('L', -1, arms[1], lids[1])):
        sh = P(SHOULDER.x*m, SHOULDER.y, SHOULDER.z)
        D[f'arm_{s}'] = D['torso'] @ rot(sh, 'X', -ap)
        D[f'box_{s}'] = D['torso'] @ rot(P(BOX.x*m, BOX.y, BOX.z), 'X', boxes)
        D[f'lid_{s}'] = D[f'box_{s}'] @ rot(P(BOX.x*m, .36, 4.49), 'X', -lid)
    D['barrel'] = D['arm_R'] @ Matrix.Translation(Pv(0, -recoil, 0))
    D['rotary'] = D['arm_L'] @ rot(P(-1.38, .80, 3.0), 'Y', spin)
    feet = feet or {}
    for s, m in (('R', 1), ('L', -1)):
        off, fp, tp_, *fy = feet.get(s, ((0, 0, 0), 0, 0))
        leg(D, s, m, V(TOE.x*m+off[0], TOE.y+off[1], TOE.z+off[2]), fp, tp_, fy[0] if fy else 0)
    return D

def apply(arm, D, key=None):
    rest = {b.name: b.matrix_local for b in arm.data.bones}
    posed = {n: D[n] @ rest[n] for n in rest}
    for pb in arm.pose.bones:
        n = pb.name; par = pb.parent.name if pb.parent else None
        local = rest[n] if par is None else rest[par].inverted() @ rest[n]
        basis = local.inverted() @ (posed[n] if par is None else posed[par].inverted() @ posed[n])
        pb.rotation_mode = 'QUATERNION'; q = basis.to_quaternion()
        if key is not None:
            if n in apply.last: q.make_compatible(apply.last[n])
            apply.last[n] = q.copy()
        pb.location = basis.to_translation(); pb.rotation_quaternion = q
        if key is not None:
            pb.keyframe_insert('location', frame=key); pb.keyframe_insert('rotation_quaternion', frame=key)
apply.last = {}

import anim
def clips(): return anim.CLIPS

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = build(); arm.animation_data_create(); bpy.context.scene.render.fps = anim.FPS
    for name, (fn, length) in anim.CLIPS.items():
        act = bpy.data.actions.new(name); act.use_fake_user = True; arm.animation_data.action = act; apply.last = {}
        n = int(round(length*anim.FPS))
        for f in range(n+1): apply(arm, pose(**fn(f/anim.FPS)), key=f)
        print('CLIP', name, n+1, 'frames', length, 's')
    arm.animation_data.action = bpy.data.actions['idle']
    tris = sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in arm.children if o.type == 'MESH')
    (A/'export').mkdir(exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(A/'export/ursa.blend'))
    print('TRIS', tris, 'parts', sum(o.type == 'MESH' for o in arm.children), 'bones', len(arm.data.bones))
    print('planted toe drift (units)', round(anim.drift(), 4))
