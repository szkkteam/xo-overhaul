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
# Game scale: a soldier is 1.25 units, a tile 1 x 1 unit, units = real metres x 0.69. Authored 4.5 high in metres,
# shown and exported at 3.1 units (2.5 x a soldier) on 3 x 3 tiles.
SOLDIER, AUTHORED = 1.25, 4.5
SCALE = .69
COL = {'armour': (.30, .34, .22), 'panel': (.46, .49, .36), 'dark': (.075, .08, .09), 'metal': (.22, .23, .25),
       'gun': (.11, .12, .14), 'glass': (.06, .45, .62), 'glow': (.1, .9, 1.0), 'mark': (.85, .33, .05)}

# ---------------------------------------------------------------- joints (authoring space), right side; left is mirrored
HIP = V(.56, -.10, 2.45); KNEE = V(.78, .42, 1.98); HOCK = V(.86, -.66, 1.30); ANKLE = V(.90, -.12, .40)
TOE = V(.90, .26, .17)           # joint of the front toes: the point the foot rolls over
WAIST = V(0, -.05, 2.66); SHOULDER = V(1.02, -.05, 3.18); CHIN = V(0, .98, 2.66); BOX = V(.98, -.25, 3.86)

def mirror(v): return V(-v.x, v.y, v.z)
BONES = [('root', V(0, 0, 0), V(0, .4, 0), None), ('hips', V(0, -.1, 2.45), V(0, -.1, 2.66), 'root'),
         ('torso', WAIST, WAIST+V(0, 0, .6), 'hips'), ('chin_gun', CHIN, CHIN+V(0, .35, 0), 'torso')]
for s, m in (('R', lambda v: v), ('L', mirror)):
    BONES += [(f'thigh_{s}', m(HIP), m(KNEE), 'hips'), (f'shin_{s}', m(KNEE), m(HOCK), f'thigh_{s}'),
              (f'tarsus_{s}', m(HOCK), m(ANKLE), f'shin_{s}'), (f'foot_{s}', m(ANKLE), m(TOE), f'tarsus_{s}'),
              (f'toe_{s}', m(TOE), m(TOE)+V(0, .4, 0), f'foot_{s}'),
              (f'arm_{s}', m(SHOULDER), m(SHOULDER)+V(0, .5, 0), 'torso'),
              (f'box_{s}', m(BOX), m(BOX)+V(0, 0, .35), 'torso'),
              (f'lid_{s}', m(V(BOX.x, .30, 4.46)), m(V(BOX.x, .30, 4.46))+V(0, .2, 0), f'box_{s}')]
BONES += [('barrel', V(1.34, .55, 3.02), V(1.34, 1.0, 3.02), 'arm_R'), ('rotary', V(-1.36, .80, 3.0), V(-1.36, 1.3, 3.0), 'arm_L')]
EMPTIES = [('muzzle_cannon', 'barrel', V(1.34, 2.53, 3.02)), ('muzzle_rotary', 'rotary', V(-1.36, 2.07, 3.0)),
           ('muzzle_chin', 'chin_gun', V(0, 1.55, 2.62)), ('muzzle_missile_R', 'box_R', V(.98, .36, 4.14)),
           ('muzzle_missile_L', 'box_L', V(-.98, .36, 4.14))]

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

def sym(pts):
    """points given for x >= 0, mirrored"""
    return [p for q in pts for p in ((q[0], q[1], q[2]), (-q[0], q[1], q[2]))]

def model(k):
    # ---- pelvis and waist ring
    k.hull('pelvis', 'hips', sym([(.34, .38, 2.62), (.42, -.45, 2.62), (.28, .30, 2.22), (.34, -.38, 2.20), (.16, .46, 2.40)]), 'armour', .05)
    k.cyl('hip_axle', 'hips', (-.60, -.10, 2.45), (.60, -.10, 2.45), .17, 'dark', 12)
    k.cyl('waist_ring', 'hips', (0, -.05, 2.58), (0, -.05, 2.72), .46, 'metal', 16)
    k.hull('codpiece', 'hips', sym([(.20, .46, 2.55), (.14, .58, 2.28), (.10, .40, 2.12), (.22, .34, 2.56)]), 'panel', .03)
    # ---- torso: a forward leaning wedge
    k.hull('torso_core', 'torso', sym([(.40, 1.16, 3.00), (.30, 1.10, 2.82), (.66, .45, 2.76), (.74, .55, 3.42), (.50, .30, 3.74),
                                       (.60, -.80, 3.86), (.78, -.60, 2.84), (.72, -.92, 3.02), (.70, -.95, 3.62), (.36, 1.18, 3.12)]), 'armour', .06)
    k.hull('torso_keel', 'torso', sym([(.26, 1.02, 2.78), (.38, -.55, 2.70), (.30, .60, 2.66), (.20, 1.12, 2.84)]), 'dark', .03)
    k.hull('brow', 'torso', sym([(.46, .36, 3.76), (.30, .82, 3.54), (.30, .62, 3.74), (.44, -.30, 3.98), (.34, .30, 3.90), (.48, -.70, 3.94)]), 'panel', .04)
    for s in (-1, 1):   # cheek armour and the shoulder sockets
        k.hull('cheek', 'torso', [(s*x, y, z) for x, y, z in ((.60, .95, 2.98), (.82, .40, 2.86), (.86, .45, 3.40), (.62, .92, 3.22), (.84, -.35, 2.92), (.90, -.35, 3.45), (.66, .80, 3.34), (.68, -.35, 3.50))], 'panel', .045)
        k.cyl('shoulder_socket', 'torso', (s*.62, -.05, 3.18), (s*.98, -.05, 3.18), .25, 'dark', 12)
        k.box('intake', 'torso', (s*.73, -.62, 3.42), (.26, .42, .50), 'dark')
        for i in range(4): k.box('intake_slat', 'torso', (s*.88, -.62, 3.24+i*.11), (.07, .40, .05), 'metal', bev=.012)
    # ---- cockpit: the nose
    k.hull('canopy', 'torso', sym([(.30, 1.22, 3.11), (.34, .82, 3.50), (.26, 1.16, 3.04), (.42, .80, 3.34), (.20, .70, 3.58)]), 'glass', .02)
    for s in (-1, 0, 1):
        x = s*.31
        k.seg('canopy_frame', 'torso', (x, 1.25, 3.10), (x*1.1, .80, 3.55), (.06, .06), (.06, .06), 'dark', bev=.012)
    k.box('canopy_sill', 'torso', (0, 1.19, 3.04), (.74, .12, .09), 'panel')
    k.box('canopy_bar', 'torso', (0, 1.04, 3.33), (.70, .06, .05), 'dark', rx=-45, bev=.01)
    k.box('nose_plate', 'torso', (0, 1.15, 2.92), (.56, .14, .16), 'armour', rx=12)
    for s in (-1, 1): k.box('lamp', 'torso', (s*.21, 1.23, 2.93), (.12, .05, .07), 'glow', bev=.01)
    # ---- chin gun
    k.cyl('chin_mount', 'chin_gun', (0, .98, 2.78), (0, .98, 2.60), .14, 'metal', 10)
    k.box('chin_housing', 'chin_gun', (0, 1.06, 2.62), (.24, .34, .18), 'gun')
    for s in (-1, 1): k.cyl('chin_barrel', 'chin_gun', (s*.06, 1.18, 2.62), (s*.06, 1.55, 2.62), .032, 'dark', 8, bev=.004)
    # ---- back: reactor, glowing vents, exhaust stacks, sensor mast (right side only)
    k.hull('reactor', 'torso', sym([(.52, -.88, 3.00), (.44, -1.30, 3.12), (.48, -1.30, 3.62), (.55, -.90, 3.80), (.36, -1.38, 3.36)]), 'metal', .045)
    for i in range(4): k.box('vent_glow', 'torso', (0, -1.385+abs(i-1.5)*.012, 3.19+i*.125), (.62, .05, .055), 'glow', bev=.008)
    for i in range(5): k.box('vent_slat', 'torso', (0, -1.40, 3.13+i*.125), (.72, .06, .03), 'dark', bev=.006)
    for s in (-1, 1):
        k.cyl('stack', 'torso', (s*.36, -1.08, 3.62), (s*.40, -1.22, 4.14), .13, 'dark', 10)
        k.cyl('stack_lip', 'torso', (s*.395, -1.205, 4.08), (s*.41, -1.24, 4.20), .155, 'metal', 10)
        k.cyl('stack_glow', 'torso', (s*.409, -1.238, 4.195), (s*.411, -1.243, 4.215), .095, 'glow', 10, bev=0)
    k.cyl('mast', 'torso', (.20, -.72, 3.88), (.20, -.72, 4.36), .035, 'metal', 8, bev=.004)
    k.box('sensor', 'torso', (.20, -.70, 4.40), (.22, .14, .14), 'dark'); k.box('sensor_eye', 'torso', (.20, -.625, 4.40), (.10, .02, .06), 'glow', bev=0)
    k.cyl('whip', 'torso', (-.42, -.75, 3.90), (-.48, -.98, 4.48), .012, 'dark', 6, bev=0)
    # ---- missile boxes, standing like ears
    for s, b in ((1, 'box_R'), (-1, 'box_L')):
        x = s*BOX.x
        k.seg('pylon', b, (s*.55, -.30, 3.70), (s*.90, -.30, 3.96), (.34, .16), (.34, .16), 'dark')
        k.hull('missile_box', b, [(x+sx*.31, y, z) for sx in (-1, 1) for y, z in ((.26, 3.84), (.26, 4.46), (-.62, 4.46), (-.74, 4.30), (-.74, 3.96), (-.56, 3.82))], 'armour', .05)
        k.box('box_rim', b, (x, .27, 4.15), (.56, .06, .54), 'dark')
        for i in range(3):
            for j in range(3): k.cyl('missile', b, (x+(i-1)*.165, .26, 3.99+j*.16), (x+(i-1)*.165, .33, 3.99+j*.16), .055, 'mark' if j == 2 else 'metal', 8, r2=.02, bev=0)
        k.box('box_stripe', b, (x, -.28, 4.465), (.40, .34, .03), 'panel', bev=.008)
        k.hull('lid', 'lid_'+('R' if s > 0 else 'L'), [(x+sx*.30, y, z) for sx in (-1, 1) for y, z in ((.33, 4.46), (.40, 4.44), (.40, 3.87), (.34, 3.85))], 'panel', .015)
        k.box('lid_mark', 'lid_'+('R' if s > 0 else 'L'), (x, .405, 4.17), (.18, .012, .18), 'mark', ry=45, bev=0)
    # ---- right arm: the long cannon
    k.cyl('r_shoulder', 'arm_R', (.96, -.05, 3.18), (1.20, -.05, 3.18), .30, 'metal', 14)
    k.hull('r_guard', 'arm_R', [(1.10+x, y, z) for x, y, z in ((0, -.40, 3.50), (.42, -.34, 3.40), (0, .30, 3.52), (.42, .24, 3.40), (.50, -.34, 3.02), (.50, .24, 3.02), (.05, -.40, 3.25))], 'panel', .05)
    k.hull('r_receiver', 'arm_R', [(1.34+sx*.22, y, z) for sx in (-1, 1) for y, z in ((-.62, 2.90), (-.62, 3.24), (-.35, 3.36), (.55, 3.28), (.72, 3.16), (.72, 2.82), (.30, 2.72), (-.45, 2.74))], 'armour', .05)
    k.box('r_ammo', 'arm_R', (1.34, -.30, 2.62), (.34, .52, .30), 'metal')
    k.box('r_rail', 'arm_R', (1.34, .10, 3.37), (.14, .80, .08), 'dark')
    k.box('r_sight', 'arm_R', (1.34, .30, 3.45), (.12, .22, .12), 'metal'); k.box('r_sight_eye', 'arm_R', (1.34, .415, 3.45), (.07, .01, .06), 'glow', bev=0)
    k.box('cannon_sleeve', 'barrel', (1.34, 1.02, 3.02), (.38, .66, .38), 'metal')
    k.cyl('cannon_tube', 'barrel', (1.34, .70, 3.02), (1.34, 2.36, 3.02), .14, 'gun', 12)
    for y in (1.45, 1.66, 1.87): k.cyl('cannon_ring', 'barrel', (1.34, y, 3.02), (1.34, y+.09, 3.02), .19, 'dark', 12)
    k.box('muzzle_brake', 'barrel', (1.34, 2.34, 3.02), (.44, .36, .32), 'dark')
    for s in (-1, 1): k.box('brake_port', 'barrel', (1.34+s*.225, 2.34, 3.02), (.02, .20, .13), 'metal', bev=0)
    # ---- left arm: rotary gun with an ammunition drum
    k.cyl('l_shoulder', 'arm_L', (-.96, -.05, 3.18), (-1.20, -.05, 3.18), .30, 'metal', 14)
    k.hull('l_guard', 'arm_L', [(-1.10-x, y, z) for x, y, z in ((0, -.40, 3.50), (.42, -.34, 3.40), (0, .30, 3.52), (.42, .24, 3.40), (.52, -.34, 3.02), (.52, .24, 3.02), (.05, -.40, 3.25))], 'panel', .05)
    k.hull('l_receiver', 'arm_L', [(-1.36+sx*.24, y, z) for sx in (-1, 1) for y, z in ((-.50, 2.84), (-.45, 3.28), (.55, 3.30), (.80, 3.14), (.80, 2.86), (.50, 2.74), (-.30, 2.72))], 'armour', .05)
    k.cyl('drum', 'arm_L', (-1.62, -.12, 2.66), (-1.10, -.12, 2.66), .30, 'metal', 14)
    k.cyl('drum_cap', 'arm_L', (-1.66, -.12, 2.66), (-1.62, -.12, 2.66), .16, 'mark', 14)
    k.seg('belt', 'arm_L', (-1.36, .05, 2.60), (-1.36, .50, 2.80), (.20, .12), (.20, .10), 'dark')
    k.cyl('rot_hub', 'rotary', (-1.36, .78, 3.0), (-1.36, 1.04, 3.0), .25, 'gun', 12)
    for i in range(6):
        a = i*math.pi/3; dx, dz = .15*math.cos(a), .15*math.sin(a)
        k.cyl('rot_barrel', 'rotary', (-1.36+dx, .90, 3.0+dz), (-1.36+dx, 2.06, 3.0+dz), .062, 'dark', 8, bev=.004)
    for y in (1.36, 1.92): k.cyl('rot_clamp', 'rotary', (-1.36, y, 3.0), (-1.36, y+.09, 3.0), .235, 'metal', 12)
    # ---- legs
    for s, m in (('R', 1), ('L', -1)):
        f = lambda v: V(v.x*m, v.y, v.z)
        hip, knee, hock, ankle, toe = f(HIP), f(KNEE), f(HOCK), f(ANKLE), f(TOE)
        t, sh, ta, ft, to = f'thigh_{s}', f'shin_{s}', f'tarsus_{s}', f'foot_{s}', f'toe_{s}'
        k.cyl('hip_drum', t, hip+V(-.16*m, 0, 0), hip+V(.26*m, 0, 0), .27, 'metal', 14)
        k.cyl('hip_cap', t, hip+V(.26*m, 0, 0), hip+V(.31*m, 0, 0), .14, 'mark', 12)
        k.seg('thigh', t, hip, knee, (.40, .46), (.36, .40), 'dark', 0, 1)
        k.seg('thigh_armour', t, hip, knee, (.62, .46), (.50, .38), 'armour', .08, .94, .19, .07)
        k.cyl('knee_pin', sh, knee+V(-.22, 0, 0), knee+V(.22, 0, 0), .17, 'metal', 12)
        k.seg('knee_cap', sh, knee, hock, (.48, .26), (.40, .18), 'panel', -.08, .26, .28)
        k.seg('shin', sh, knee, hock, (.28, .34), (.26, .30), 'dark', 0, 1)
        k.seg('shin_armour', sh, knee, hock, (.54, .38), (.44, .30), 'armour', .22, .88, .20, .07)
        k.cyl('shin_piston', sh, knee.lerp(hock, .08)+V(.18*m, 0, -.12), knee.lerp(hock, .80)+V(.18*m, .02, -.12), .045, 'metal', 8, bev=.004)
        k.cyl('hock_pin', ta, hock+V(-.24, 0, 0), hock+V(.24, 0, 0), .16, 'metal', 12)
        k.cyl('hock_cap', ta, hock+V(.24*m, 0, 0), hock+V(.28*m, 0, 0), .09, 'mark', 10)
        k.seg('tarsus', ta, hock, ankle, (.34, .36), (.30, .30), 'dark', 0, 1)
        k.seg('tarsus_armour', ta, hock, ankle, (.60, .48), (.46, .36), 'armour', .08, .82, .11, .08)
        k.seg('tarsus_plate', ta, hock, ankle, (.38, .09), (.30, .09), 'panel', .20, .70, .36, .025)
        for dx in (-.19, .19):
            k.cyl('tarsus_ram', ta, hock+V(dx, -.20, .02), ankle+V(dx, -.14, .10), .04, 'metal', 8, bev=.004)
        k.cyl('ankle_pin', ft, ankle+V(-.22, 0, 0), ankle+V(.22, 0, 0), .13, 'metal', 12)
        k.hull('foot_pad', ft, [ankle+V(sx*w, y, z-.40) for sx in (-1, 1) for w, y, z in ((.36, .32, .0), (.30, -.26, .0), (.36, .36, .18), (.26, -.24, .30), (.22, .18, .44), (.18, -.12, .48))], 'armour', .04)
        for dx in (-.21, .21):   # two broad front toes, splayed
            base = toe+V(dx*.9, -.02, 0); tip = toe+V(dx*1.45, .52, 0)
            k.hull('toe', to, [base+V(sx*.16, 0, z) for sx in (-1, 1) for z in (-.17, .14)] + [tip+V(sx*.11, 0, z) for sx in (-1, 1) for z in (-.17, -.02)], 'panel', .03)
            k.hull('claw', to, [tip+V(sx*.07, -.01, z) for sx in (-1, 1) for z in (-.17, -.07)] + [tip+V(0, .17, -.17)], 'dark', .008)
        k.hull('spur', ft, [ankle+V(sx*.11, -.18, z) for sx in (-1, 1) for z in (-.34, -.14)] + [ankle+V(sx*.07, -.56, z) for sx in (-1, 1) for z in (-.40, -.30)], 'dark', .025)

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
        if parent: b.parent = arm.data.edit_bones[parent]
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

def leg(D, s, m, foot_at, pitch, toe_pitch=0.0):
    """foot_at = where the toe joint goes (authoring), pitch = foot heel-up angle in degrees, toe_pitch = toes pointing down"""
    f = lambda v: V(v.x*m, v.y, v.z)
    hip0, knee0, hock0, ankle0, toe0 = f(HIP), f(KNEE), f(HOCK), f(ANKLE), f(TOE)
    toe = foot_at
    R = Matrix.Rotation(math.radians(-pitch), 3, 'X')            # heel up = rotation about -x in authoring space
    ankle = toe+R @ (ankle0-toe0)
    Rt = Matrix.Rotation(math.radians(-pitch*.45), 3, 'X')
    hock = ankle+Rt @ (hock0-ankle0)
    hip = D['hips'] @ P(*hip0); hip = V(-hip.x, -hip.y, hip.z)    # back to authoring space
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
    D[f'foot_{s}'] = Matrix.Translation(W(ankle)) @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Translation(-W(ankle0))
    D[f'toe_{s}'] = Matrix.Translation(W(toe)) @ Matrix.Rotation(math.radians(toe_pitch), 4, 'X') @ Matrix.Translation(-W(toe0))

def pose(root=(0, 0, 0), hips=(0, 0, 0), hips_rot=(0, 0, 0), torso=(0, 0), arms=(0, 0), feet=None, recoil=0.0, spin=0.0, lids=(0, 0), chin=0.0, boxes=0.0):
    """root: authoring translation of the whole mech. hips: shift of the pelvis. hips_rot: (yaw, roll, pitch) degrees, pitch
    positive = nose down. torso: (yaw, pitch). arms: pitch of (right, left), positive = up. feet: {R/L: (x,y,z of the toe joint
    relative to rest, foot pitch, toe pitch)}. recoil: metres. spin: degrees. lids: degrees open (right, left)."""
    D = {'root': Matrix.Translation(P(*root))}
    pv = P(0, -.1, 2.45); yaw, roll, pit = hips_rot
    D['hips'] = D['root'] @ Matrix.Translation(P(*hips)) @ rot(pv, 'Z', yaw) @ rot(pv, 'Y', -roll) @ rot(pv, 'X', pit)
    ty, tp = torso
    D['torso'] = D['hips'] @ rot(P(*WAIST), 'Z', ty) @ rot(P(*WAIST), 'X', tp)
    D['chin_gun'] = D['torso'] @ rot(P(*CHIN), 'Z', chin)
    for s, m, ap, lid in (('R', 1, arms[0], lids[0]), ('L', -1, arms[1], lids[1])):
        sh = P(SHOULDER.x*m, SHOULDER.y, SHOULDER.z)
        D[f'arm_{s}'] = D['torso'] @ rot(sh, 'X', -ap)
        D[f'box_{s}'] = D['torso'] @ rot(P(BOX.x*m, BOX.y, BOX.z), 'X', boxes)
        D[f'lid_{s}'] = D[f'box_{s}'] @ rot(P(BOX.x*m, .30, 4.46), 'X', -lid)
    D['barrel'] = D['arm_R'] @ Matrix.Translation(P(0, -recoil, 0))
    D['rotary'] = D['arm_L'] @ rot(P(-1.36, .80, 3.0), 'Y', spin)
    feet = feet or {}
    for s, m in (('R', 1), ('L', -1)):
        off, fp, tp_ = feet.get(s, ((0, 0, 0), 0, 0))
        leg(D, s, m, V(TOE.x*m+off[0]+root[0], TOE.y+off[1]+root[1], TOE.z+off[2]+root[2]), fp, tp_)
    return D

def apply(arm, D, key=None):
    rest = {b.name: b.matrix_local for b in arm.data.bones}
    posed = {n: D[n] @ rest[n] for n in rest}
    for pb in arm.pose.bones:
        n = pb.name; par = pb.parent.name if pb.parent else None
        local = rest[n] if par is None else rest[par].inverted() @ rest[n]
        basis = local.inverted() @ (posed[n] if par is None else posed[par].inverted() @ posed[n])
        pb.rotation_mode = 'QUATERNION'; pb.matrix_basis = basis
        if key is not None:
            pb.keyframe_insert('location', frame=key); pb.keyframe_insert('rotation_quaternion', frame=key)

# ---------------------------------------------------------------- clips (20 fps)
FPS = 20
def smooth(u): u = max(0, min(1, u)); return u*u*(3-2*u)
WALK_T, SPEED, DUTY = 1.6, 1.25, .62
def walk_foot(p):
    """p = phase of this foot, 0 = it lands. -> (forward offset, lift, foot pitch, toe pitch), in place"""
    span = SPEED*WALK_T*DUTY
    if p < DUTY:
        u = p/DUTY; y = span/2-span*u
        roll = smooth((u-.70)/.30)
        return y, 0.0, 30*roll, 0.0                # heel lifts over planted toes
    u = (p-DUTY)/(1-DUTY)
    m = -SPEED*WALK_T*(1-DUTY)                       # leaves and lands at ground speed: no jerk, no slide
    h00, h10, h01, h11 = 2*u**3-3*u**2+1, u**3-2*u**2+u, -2*u**3+3*u**2, u**3-u**2
    y = h00*(-span/2)+h10*m+h01*(span/2)+h11*m
    lift = .46*math.sin(math.pi*min(1, u**.85))**1.3
    pitch = 30*(1-smooth(u/.55))-9*math.sin(math.pi*smooth((u-.45)/.55))
    toe = 28*math.sin(math.pi*smooth(u/.8))
    return y, lift, pitch, toe
def walk(t, root_y=True):
    p = (t/WALK_T) % 1.0; feet = {}
    for s, ph in (('R', p), ('L', (p+.5) % 1.0)):
        y, z, fp, tp = walk_foot(ph); feet[s] = ((0, y, z), fp, tp)
    tau = 2*math.pi
    bob = -.055-.065*math.cos(2*tau*(p-.075))        # lowest just after each footfall
    sway = .13*math.cos(tau*(p-.31))                  # over the leg that carries
    hit = math.exp(-((((p % .5)-.06)/.05)**2))       # the thud
    return pose(root=(0, SPEED*t if root_y else 0, 0), hips=(sway, 0, bob-.03*hit),
                hips_rot=(5*math.cos(tau*(p-.02)), 3.2*math.cos(tau*(p-.31)), 1.2+1.8*hit),
                torso=(-7*math.cos(tau*(p-.08)), 1.5*math.sin(2*tau*(p-.1))), arms=(1.8*math.sin(2*tau*(p-.18)), 1.8*math.sin(2*tau*(p-.18))),
                feet=feet, boxes=1.6*math.sin(2*tau*(p-.15)), chin=8*math.sin(tau*p))

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = build()
    act_frames = int(round(WALK_T*FPS))
    for f in range(act_frames+1): apply(arm, walk(f/FPS, root_y=False), key=f)
    arm.animation_data.action.name = 'walk'; arm.animation_data.action.use_fake_user = True
    tris = sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in arm.children if o.type == 'MESH')
    (A/'export').mkdir(exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(A/'export/ursa.blend'))
    print('TRIS', tris, 'parts', sum(o.type == 'MESH' for o in arm.children), 'bones', len(arm.data.bones))
    # planted feet must not move: toe joint in the world during stance, with the body travelling
    worst = 0
    for s, off in (('R', 0), ('L', .5)):
        seen = []
        for i in range(400):
            t = i/400*WALK_T*DUTY + (-off % 1)*WALK_T
            D = walk(t); at = D[f'toe_{s}'] @ P(TOE.x*(1 if s == 'R' else -1), TOE.y, TOE.z); seen.append(at)
        worst = max(worst, max((q-seen[0]).length for q in seen))
    print('planted toe drift (m)', round(worst, 4))
