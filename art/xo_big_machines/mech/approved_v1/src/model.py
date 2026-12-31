"""Geometry of the XW-7 URSA: joints, bones and every rigid part. Imported by mech.py. Authoring space: x = right,
y = forward, z = up, metres; k = mech.Kit (hull/box/cyl/seg), one object per (part name, bone). Materials: armour, panel
(lighter olive), dark, metal, gun, glass, glow (teal light), mark (orange), hazard (yellow-black), brass."""
import math
from mathutils import Vector
def V(x, y, z): return Vector((x, y, z))

# ---------------------------------------------------------------- joints (authoring space), right side; left is mirrored
HIP = V(.56, -.10, 2.45); KNEE = V(.78, .42, 1.98); HOCK = V(.86, -.66, 1.30); ANKLE = V(.90, -.12, .40)
TOE = V(.90, .26, .17)
def ram_a(m): return V(.66*m, -.40, 2.40)       # hydraulic ram: eye on the thigh ...
def ram_b(m): return V(.82*m, -.14, 1.62)       # ... and on the shin, behind the knee           # joint of the front toes: the point the foot rolls over
WAIST = V(0, -.05, 2.66); SHOULDER = V(1.02, -.05, 3.18); CHIN = V(0, .98, 2.66); BOX = V(.98, -.25, 3.86)

def mirror(v): return V(-v.x, v.y, v.z)
BONES = [('root', V(0, 0, 0), V(0, .4, 0), None), ('hips', V(0, -.1, 2.45), V(0, -.1, 2.66), 'root'),
         ('torso', WAIST, WAIST+V(0, 0, .6), 'hips'), ('chin_gun', CHIN, CHIN+V(0, .35, 0), 'torso')]
for s, m in (('R', lambda v: v), ('L', mirror)):
    BONES += [(f'ram_{s}', ram_a(1 if s == 'R' else -1), ram_b(1 if s == 'R' else -1), f'thigh_{s}'),
              (f'rod_{s}', ram_b(1 if s == 'R' else -1), ram_a(1 if s == 'R' else -1), f'shin_{s}')]
    BONES += [(f'thigh_{s}', m(HIP), m(KNEE), 'hips'), (f'shin_{s}', m(KNEE), m(HOCK), f'thigh_{s}'),
              (f'tarsus_{s}', m(HOCK), m(ANKLE), f'shin_{s}'), (f'foot_{s}', m(ANKLE), m(TOE), f'tarsus_{s}'),
              (f'toe_{s}', m(TOE), m(TOE)+V(0, .4, 0), f'foot_{s}'),
              (f'arm_{s}', m(SHOULDER), m(SHOULDER)+V(0, .5, 0), 'torso'),
              (f'box_{s}', m(BOX), m(BOX)+V(0, 0, .35), 'torso'),
              (f'lid_{s}', m(V(BOX.x, .30, 4.46)), m(V(BOX.x, .30, 4.46))+V(0, .2, 0), f'box_{s}')]
BONES += [('mast', V(.20, -.72, 3.88), V(.20, -.72, 4.36), 'torso'), ('whip', V(-.42, -.75, 3.90), V(-.48, -.98, 4.48), 'torso')]
BONES += [('barrel', V(1.34, .55, 3.02), V(1.34, 1.0, 3.02), 'arm_R'), ('rotary', V(-1.38, .80, 3.0), V(-1.38, 1.3, 3.0), 'arm_L')]
EMPTIES = [('muzzle_cannon', 'barrel', V(1.34, 2.51, 3.02)), ('muzzle_rotary', 'rotary', V(-1.38, 1.70, 3.0)),
           ('muzzle_chin', 'chin_gun', V(0, 1.55, 2.62)), ('muzzle_missile_R', 'box_R', V(.98, .36, 4.14)),
           ('muzzle_missile_L', 'box_L', V(-.98, .36, 4.14))]

def sym(pts):
    """points given for x >= 0, mirrored"""
    return [p for q in pts for p in ((q[0], q[1], q[2]), (-q[0], q[1], q[2]))]

def model(k):
    def handle(name, bone, x, y, z, width, rise):
        # Bent steel grab with two feet sunk into the plate.
        for side in (-1, 1):
            k.box(name, bone, (x+side*width/2, y, z+rise/2), (.033, .048, rise+.025), 'metal', bev=0)
        k.box(name, bone, (x, y, z+rise), (width+.034, .048, .035), 'dark', bev=.007)

    def muzzle(name, bone, x, z, rings, sides):
        # A continuous wall, crown and recessed bore. Circular sections take a radius,
        # brake baffles take the half-width and height of a chamfered rectangle.
        def section(r):
            if isinstance(r, tuple):
                w, h = r
                cut = .042
                return [(w, 0), (w, h-cut), (w-cut, h), (0, h), (cut-w, h), (-w, h-cut),
                        (-w, 0), (-w, cut-h), (cut-w, -h), (0, -h), (w-cut, -h), (w, cut-h)]
            return [(r*math.cos(i*math.tau/sides), r*math.sin(i*math.tau/sides)) for i in range(sides)]
        pts = [(x+dx, y, z+dz) for y, r, _ in rings for dx, dz in section(r)]
        from mech import COL, P
        bm = k.bm(name, bone)
        vs = [bm.verts.new(P(*p)) for p in pts]
        def face(indices, mat):
            bm.faces.new([vs[i] for i in indices]).material_index = list(COL).index(mat)
        face(range(sides), rings[0][2])
        for j, (_, _, mat) in enumerate(rings[1:]):
            for i in range(sides):
                a, b = j*sides+i, j*sides+(i+1)%sides
                face((a, b, b+sides, a+sides), mat)
        face(range(len(vs)-sides, len(vs)), rings[-1][2])

    # ---- pelvis and waist ring
    k.hull('pelvis', 'hips', sym([(.34, .38, 2.62), (.42, -.45, 2.62), (.28, .30, 2.22), (.34, -.38, 2.20), (.16, .46, 2.40)]), 'armour', .05)
    for s in (-1, 1):
        k.hull('hip_plate', 'hips', [(s*x, y, z) for x, y, z in ((.36, .42, 2.66), (.47, .40, 2.56), (.44, .44, 2.30), (.33, .48, 2.26), (.252, .275, 2.55), (.268, .241, 2.31))], 'hazard', .015)
    k.cyl('hip_axle', 'hips', (-.60, -.10, 2.45), (.60, -.10, 2.45), .17, 'dark', 12)
    k.cyl('waist_ring', 'hips', (0, -.05, 2.58), (0, -.05, 2.72), .46, 'metal', 16)
    k.hull('codpiece', 'hips', sym([(.20, .46, 2.55), (.14, .58, 2.28), (.10, .40, 2.12), (.22, .34, 2.56)]), 'panel', .03)
    # ---- torso: a forward leaning wedge
    k.hull('torso_core', 'torso', sym([(.295, 1.12, 3.015), (.23, 1.10, 2.97), (.54, .45, 3.06), (.74, .55, 3.42), (.50, .30, 3.74),
                                       (.60, -.80, 3.86), (.63, -.60, 2.97), (.72, -.92, 3.02), (.70, -.95, 3.62), (.292, 1.15, 3.12)]), 'armour', .06)
    k.hull('torso_keel', 'torso', sym([(.135, .92, 3.05), (.207, -.55, 2.94), (.135, .067, 2.68), (.135, .27, 3.14)]), 'dark', .03)
    k.cyl('turret_race', 'torso', (0, -.05, 2.68), (0, -.05, 3.06), .209, 'dark', 16)
    k.hull('brow', 'torso', sym([(.46, .36, 3.76), (.30, .82, 3.54), (.30, .62, 3.74), (.44, -.30, 3.98), (.34, .30, 3.90), (.48, -.70, 3.94)]), 'panel', .04)
    for s in (-1, 1):   # cheek armour and the shoulder sockets
        k.hull('cheek', 'torso', [(s*x, y, z) for x, y, z in ((.54, .92, 3.09), (.82, .40, 3.09), (.86, .45, 3.40), (.56, .92, 3.22), (.84, -.35, 3.02), (.90, -.35, 3.45), (.61, .80, 3.34), (.68, -.35, 3.50))], 'panel', .045)
        k.cyl('shoulder_socket', 'torso', (s*.62, -.05, 3.18), (s*.98, -.05, 3.18), .25, 'dark', 12)
        k.box('intake', 'torso', (s*.73, -.62, 3.42), (.26, .42, .50), 'dark')
        for i in range(4): k.box('intake_slat', 'torso', (s*.88, -.62, 3.24+i*.11), (.07, .40, .05), 'metal', bev=.012)
    # ---- cockpit: a face. Recessed dark mask, two narrow slanted eyes, a heavy brow over them, small side panes
    k.hull('mask', 'torso', sym([(.34, 1.17, 3.00), (.40, 1.00, 3.46), (.26, 1.21, 3.04), (.30, 1.04, 3.48), (.44, .60, 3.00), (.44, .60, 3.50)]), 'dark', .02)
    plane = lambda z: 1.21-(z-3.04)*.386                       # the front of the mask
    def pane(x0, z0, z1, x1, z2, z3, s):
        k.hull('eye', 'torso', [(s*x, plane(z)+d, z) for x, z in ((x0, z0), (x0, z1), (x1, z2), (x1, z3)) for d in (-.025, .042)], 'glass', .006)
    for s in (-1, 1):
        pane(.047, 3.145, 3.273, .325, 3.402, 3.26, s)
        k.hull('eye_sill', 'torso', [(s*x, plane(z)+d, z) for x, z in ((.04, 3.09), (.04, 3.135), (.31, 3.20), (.31, 3.255)) for d in (-.02, .06)], 'panel', .012)
        k.hull('brow', 'torso', [(s*x, y, z) for x, y, z in ((.012, 1.30, 3.27), (.012, 1.24, 3.43), (.45, 1.18, 3.43), (.45, 1.13, 3.60), (.012, .80, 3.62), (.45, .62, 3.66), (.012, 1.22, 3.27), (.45, 1.04, 3.43))], 'armour', .03)
        k.hull('jaw', 'torso', [(s*x, y, z) for x, y, z in ((.283, 1.243, 3.015), (.456, 1.128, 3.067), (.47, .85, 3.42), (.40, 1.00, 3.44), (.47, .70, 2.92), (.30, 1.10, 2.90), (.56, .72, 3.30))], 'panel', .03)
        # Glazing wraps the cheek. Keep the rear edge above the gun fairing.
        def quarter_light(name, outline, front, depth, mat):
            k.hull(name, 'torso', [(s*(.46+(.99-y)*.72+d), y, z)
                                    for y, z in outline for d in (front-depth, front)], mat, .009)
        quarter_light('window_seal', [(1.055, 3.175), (.99, 3.40), (.633, 3.455), (.69, 3.245)], .085, .15, 'dark')
        quarter_light('side_pane', [(1.02, 3.213), (.969, 3.371), (.665, 3.42), (.724, 3.268)], .103, .052, 'glass')
        quarter_light('side_pane_hood', [(1.022, 3.37), (.984, 3.445), (.616, 3.503), (.652, 3.42)], .127, .19, 'armour')
    k.hull('nose_ridge', 'torso', sym([(.03, 1.33, 3.02), (.045, 1.25, 3.02), (.022, 1.14, 3.36), (.03, 1.02, 3.30)]), 'panel', .008)
    k.hull('chin_plate', 'torso', sym([(.30, 1.27, 2.98), (.22, 1.25, 2.83), (.36, .80, 2.76), (.40, .90, 3.02)]), 'armour', .03)
    k.hull('forehead', 'torso', sym([(.20, 1.05, 3.62), (.30, .45, 3.84), (.16, .50, 3.90), (.12, 1.00, 3.69), (.34, .55, 3.70)]), 'panel', .03)
    for s in (-1, 1): k.box('nose_sensor', 'torso', (s*.15, 1.262, 2.915), (.075, .03, .04), 'glow', bev=.006)
    # Roof access hatch, coaming, hinge dogs and pull bar.
    for name, z, radius, height, mat in (('hatch_seal', 3.91, .363, .079, 'dark'),
                                          ('hatch', 3.969, .321, .064, 'armour')):
        k.cyl(name, 'torso', (0, -.105, z), (0, -.105, z+height), radius, mat, 8, bev=.012)
    handle('hatch_pull', 'torso', 0, .05, 4.026, .235, .066)
    for s in (-1, 1):
        k.box('hatch_hinge', 'torso', (s*.137, -.39, 3.998), (.108, .165, .077), 'metal', bev=.012)
    # ---- chin gun
    k.cyl('chin_mount', 'chin_gun', (0, .98, 2.78), (0, .98, 2.60), .14, 'metal', 10)
    k.box('chin_housing', 'chin_gun', (0, 1.06, 2.62), (.24, .34, .18), 'gun')
    for s in (-1, 1): k.cyl('chin_barrel', 'chin_gun', (s*.06, 1.18, 2.62), (s*.06, 1.55, 2.62), .032, 'dark', 8, bev=.004)
    # ---- back: reactor, glowing vents, exhaust stacks, sensor mast (right side only)
    k.hull('reactor', 'torso', sym([(.52, -.88, 3.00), (.44, -1.30, 3.12), (.48, -1.30, 3.62), (.55, -.90, 3.80), (.36, -1.38, 3.36)]), 'metal', .045)
    k.box('radiator_frame', 'torso', (0, -1.326, 3.38), (.805, .135, .60), 'gun', bev=.032)
    for i in range(4): k.box('vent_glow', 'torso', (0, -1.396, 3.19+i*.125), (.62, .05, .055), 'glow', bev=.008)
    for i in range(5): k.box('vent_slat', 'torso', (0, -1.40, 3.13+i*.125), (.72, .102, .035), 'dark', bev=.006)
    for s in (-1, 1):
        k.cyl('stack', 'torso', (s*.36, -1.08, 3.62), (s*.40, -1.22, 4.14), .13, 'dark', 10)
        k.cyl('stack_lip', 'torso', (s*.395, -1.205, 4.08), (s*.41, -1.24, 4.20), .155, 'metal', 10)
        k.cyl('stack_glow', 'torso', (s*.409, -1.238, 4.195), (s*.411, -1.243, 4.215), .095, 'glow', 10, bev=0)
    k.cyl('mast', 'mast', (.20, -.72, 3.88), (.20, -.72, 4.36), .035, 'metal', 8, bev=.004)
    k.box('sensor', 'mast', (.20, -.70, 4.40), (.22, .14, .14), 'dark'); k.box('sensor_eye', 'mast', (.20, -.625, 4.40), (.10, .02, .06), 'glow', bev=0)
    for x in (.20, -.42):
        k.cyl('aerial_base', 'torso', (x, -.735, 3.77), (x, -.735, 3.97), .084, 'dark', 8, r2=.062, bev=0)
    k.cyl('whip', 'whip', (-.42, -.75, 3.90), (-.48, -.98, 4.48), .012, 'dark', 6, bev=0)
    # ---- missile boxes, standing like ears
    for s, b in ((1, 'box_R'), (-1, 'box_L')):
        x = s*BOX.x; lid = 'lid_'+('R' if s > 0 else 'L')
        k.hull('bracket_foot', 'torso', [(s*xx, y, z) for xx, y, z in ((.34, -.62, 3.66), (.62, -.60, 3.62), (.34, .02, 3.66), (.62, .02, 3.62), (.40, -.55, 3.92), (.58, -.55, 3.90), (.40, -.06, 3.92), (.58, -.06, 3.90))], 'metal', .03)
        k.hull('bracket_arm', b, [(s*xx, y, z) for xx, y, z in ((.44, -.50, 3.72), (.44, -.08, 3.72), (.44, -.46, 3.96), (.44, -.12, 3.96), (.80, -.50, 3.82), (.80, -.08, 3.82), (.80, -.46, 4.02), (.80, -.12, 4.02))], 'dark', .03)
        k.cyl('bracket_pin', b, (s*.46, -.29, 3.86), (s*.66, -.29, 3.90), .14, 'metal', 10)
        k.hull('bracket_tray', b, [(x+sx*w, y, z) for sx in (-1, 1) for w, y, z in ((.27, .12, 3.74), (.27, -.56, 3.74), (.33, .18, 3.86), (.33, -.62, 3.86))], 'metal', .025)
        # Load runs through a pair of flared gussets, with captive transverse pins.
        for y in (-.545, -.005):
            k.hull('bracket_web', b, [(s*xx, y+d, z) for d in (-.058, .058) for xx, z in
                    ((.48, 3.54), (.48, 3.87), (1.18, 3.84), (1.13, 3.76), (.68, 3.555))], 'metal', .018)
            k.cyl('bracket_bolt', b, (s*.716, y-.075, 3.703), (s*.716, y+.075, 3.703), .077, 'dark', 6, bev=0)
        k.hull('missile_box', b, [(x+sx*.34, y, z) for sx in (-1, 1) for y, z in ((.26, 3.84), (.26, 4.48), (-.62, 4.48), (-.74, 4.32), (-.74, 3.96), (-.56, 3.82))], 'armour', .05)
        k.box('box_face', b, (x, .262, 4.16), (.62, .04, .58), 'dark', bev=.006)
        for i in range(3):
            for j in range(3):
                c = V(x+(i-1)*.19, .27, 3.975+j*.185)
                k.cyl('tube', b, c, c+V(0, .045, 0), .088, 'metal', 10, bev=0)
                k.cyl('tube_hole', b, c+V(0, .041, 0), c+V(0, .049, 0), .067, 'gun', 10, bev=0)
                k.cyl('missile', b, c+V(0, .045, 0), c+V(0, .075, 0), .046, 'mark', 8, r2=.008, bev=0)
        k.box('box_stripe', b, (x, -.28, 4.478), (.46, .40, .028), 'panel', bev=.008)
        for y in (-.023, .079):
            k.box('pod_slot', b, (x, y, 4.479), (.365, .056, .025), 'dark', bev=.006)
        handle('box_grab', b, x, -.365, 4.485, .255, .0375)
        k.box('box_rear', b, (x, -.742, 4.14), (.50, .055, .285), 'dark', bev=.01)
        for z in (4.055, 4.14, 4.225):
            k.box('box_louvre', b, (x, -.776, z), (.43, .066, .035), 'metal', rx=-20, bev=0)
        # Recessed service cover on the outside flank.
        for dx, w, h, mat in ((.335, .565, .364, 'dark'), (.353, .505, .302, 'panel')):
            k.box('pod_access', b, (x+s*dx, -.206, 4.15), (.035, w, h), mat, bev=.012)
        for y in (-.37, -.045):
            k.cyl('pod_lock', b, (x+s*.36, y, 4.15), (x+s*.392, y, 4.15), .044, 'metal', 6, bev=0)
        k.hull('lid', lid, [(x+sx*.34, y, z) for sx in (-1, 1) for y, z in ((.36, 4.48), (.43, 4.45), (.43, 3.87), (.36, 3.84))], 'panel', .015)
        for dx in (-.20, .20):
            k.box('lid_clevis', b, (x+dx, .276, 4.463), (.104, .202, .088), 'gun', bev=.014)
        k.box('lid_recess', lid, (x, .433, 4.16), (.514, .026, .462), 'dark', bev=.008)
        k.hull('lid_plate', lid, [(x+sx*w, y, z) for sx in (-1, 1) for y in (.439, .476)
                                 for w, z in ((.221, 4.355), (.221, 4.065), (.128, 3.975))], 'armour', .014)
        k.box('lid_latch', lid, (x, .483, 4.024), (.135, .046, .12), 'metal', bev=.013)
        for dz in (3.885, 4.435): k.box('lid_hazard', lid, (x, .437, dz), (.66, .03, .085), 'hazard', bev=0)
        for dx in (-.30, .30): k.box('lid_hazard', lid, (x+dx, .437, 4.16), (.07, .03, .466), 'hazard', bev=0)
        for dx in (-.20, .20): k.cyl('lid_hinge', lid, (x+dx-.07, .35, 4.49), (x+dx+.07, .35, 4.49), .04, 'metal', 8, bev=.004)
    # ---- right arm: the long cannon
    k.cyl('r_shoulder', 'arm_R', (.96, -.05, 3.18), (1.20, -.05, 3.18), .30, 'metal', 14)
    k.hull('r_guard', 'arm_R', [(1.10+x, y, z) for x, y, z in ((0, -.40, 3.50), (.42, -.34, 3.40), (0, .30, 3.52), (.42, .24, 3.40), (.50, -.34, 3.02), (.50, .24, 3.02), (.05, -.40, 3.25))], 'panel', .05)
    k.hull('r_receiver', 'arm_R', [(1.34+sx*.22, y, z) for sx in (-1, 1) for y, z in ((-.62, 2.90), (-.62, 3.24), (-.35, 3.36), (.55, 3.28), (.72, 3.16), (.72, 2.82), (.30, 2.72), (-.45, 2.74))], 'armour', .05)
    # A ribbed breech and a removable access plate break up the large outboard castings.
    for y in (-.41, -.298, -.186):
        k.box('breech_slot', 'arm_R', (1.56, y, 3.002), (.031, .055, .185), 'dark', rx=-18, bev=.006)
    k.box('r_ammo', 'arm_R', (1.34, -.30, 2.62), (.34, .52, .30), 'metal')
    k.box('r_rail', 'arm_R', (1.34, .10, 3.37), (.14, .80, .08), 'dark')
    k.box('r_sight', 'arm_R', (1.34, .30, 3.45), (.12, .22, .12), 'metal'); k.box('r_sight_eye', 'arm_R', (1.34, .415, 3.45), (.07, .01, .06), 'glow', bev=0)
    k.box('cannon_sleeve', 'barrel', (1.34, .96, 3.02), (.36, .56, .36), 'metal')
    k.cyl('cannon_tube', 'barrel', (1.34, .70, 3.02), (1.34, 2.20, 3.02), .12, 'gun', 12)
    for y in (1.32, 1.50): k.cyl('cannon_ring', 'barrel', (1.34, y, 3.02), (1.34, y+.09, 3.02), .17, 'dark', 12)
    # A two-baffle brake. Open lateral ports, top bridges and a recessed, flared bore.
    brake = [(2.033, .136, 'metal')]
    for y, w in ((2.085, .225), (2.265, .272), (2.427, .282)):
        brake.extend([(y-.041, .135, 'dark'), (y-.041, (w-.014, .167), 'gun'),
                      (y-.026, (w, .182), 'metal'), (y+.023, (w, .182), 'gun'),
                      (y+.04, (w-.016, .166), 'metal'), (y+.04, .135, 'gun')])
    brake.extend([(2.491, .135, 'metal'), (2.505, .12, 'metal'), (2.505, .10, 'metal'),
                  (2.481, .087, 'gun'), (2.08, .087, 'dark')])
    muzzle('muzzle_brake', 'barrel', 1.34, 3.02, brake, 12)
    for sign in (-1, 1):
        k.box('brake_bridge', 'barrel', (1.34, 2.265, 3.02+sign*.148), (.324, .372, .059), 'dark', bev=.012)
    for y in (.806, .949, 1.092):
        k.box('sleeve_vent', 'barrel', (1.34, y, 3.201), (.244, .067, .022), 'dark', bev=0)
    # ---- left arm: a short fat rotary gun, its drum and the belt
    k.cyl('l_shoulder', 'arm_L', (-.96, -.05, 3.18), (-1.20, -.05, 3.18), .30, 'metal', 14)
    k.hull('l_guard', 'arm_L', [(-1.10-x, y, z) for x, y, z in ((0, -.40, 3.50), (.42, -.34, 3.40), (0, .30, 3.52), (.42, .24, 3.40), (.52, -.34, 3.02), (.52, .24, 3.02), (.05, -.40, 3.25))], 'panel', .05)
    k.hull('l_receiver', 'arm_L', [(-1.38+sx*.27, y, z) for sx in (-1, 1) for y, z in ((-.46, 2.80), (-.42, 3.30), (.62, 3.34), (.84, 3.18), (.84, 2.82), (.55, 2.68), (-.28, 2.68))], 'armour', .06)
    k.box('feed_cover_seal', 'arm_L', (-1.647, .225, 3.016), (.038, .606, .23), 'dark', bev=.014)
    k.box('feed_cover', 'arm_L', (-1.665, .225, 3.016), (.052, .552, .181), 'panel', bev=.021)
    for y in (.046, .404):
        k.cyl('feed_lock', 'arm_L', (-1.68, y, 3.016), (-1.708, y, 3.016), .043, 'metal', 6, bev=0)
    k.cyl('drum', 'arm_L', (-1.74, -.14, 2.52), (-1.20, -.14, 2.52), .40, 'metal', 16)
    for x in (-1.76, -1.24): k.cyl('drum_rim', 'arm_L', (x, -.14, 2.52), (x+.05, -.14, 2.52), .43, 'dark', 16)
    k.cyl('drum_cap', 'arm_L', (-1.79, -.14, 2.52), (-1.76, -.14, 2.52), .22, 'mark', 14)
    k.cyl('drum_hub', 'arm_L', (-1.798, -.14, 2.52), (-1.78, -.14, 2.52), .135, 'gun', 8, bev=0)
    for i in range(6):
        a = i*math.pi/3
        k.box('drum_dog', 'arm_L', (-1.762, -.14+.313*math.cos(a), 2.52+.313*math.sin(a)), (.041, .135, .062), 'metal', rx=i*60, bev=0)
    path = [V(-1.42, .22, 2.34), V(-1.42, .46, 2.34), V(-1.42, .66, 2.46), V(-1.42, .74, 2.66), V(-1.42, .70, 2.80)]
    for a, b in zip(path, path[1:]):
        for t in (.25, .75):
            c = a.lerp(b, t); k.cyl('belt_round', 'arm_L', c+V(-.17, 0, 0), c+V(.15, 0, 0), .055, 'brass', 8, bev=.004)
            k.cyl('belt_tip', 'arm_L', c+V(-.24, 0, 0), c+V(-.17, 0, 0), .014, 'gun', 8, r2=.05, bev=0)
        k.seg('belt_link', 'arm_L', a, b, (.14, .03), (.14, .03), 'dark', bev=.006)
    k.cyl('rot_hub', 'rotary', (-1.38, .80, 3.0), (-1.38, 1.14, 3.0), .33, 'gun', 16)
    for i in range(6):
        a = i*math.pi/3; dx, dz = .185*math.cos(a), .185*math.sin(a)
        muzzle('rot_barrel', 'rotary', -1.38+dx, 3.0+dz, [
            (1.10, .078, 'metal'), (1.585, .078, 'metal'), (1.607, .087, 'gun'),
            (1.692, .087, 'gun'), (1.692, .053, 'metal'), (1.522, .053, 'dark')], 8)
    for y in (1.226, 1.48):
        k.cyl('rot_clamp', 'rotary', (-1.38, y, 3.0), (-1.38, y+.093, 3.0), .305, 'dark', 16)
    k.cyl('rot_spindle', 'rotary', (-1.38, 1.545, 3.0), (-1.38, 1.636, 3.0), .086, 'metal', 8, bev=.009)
    # ---- legs
    for s, m in (('R', 1), ('L', -1)):
        f = lambda v: V(v.x*m, v.y, v.z)
        hip, knee, hock, ankle, toe = f(HIP), f(KNEE), f(HOCK), f(ANKLE), f(TOE)
        t, sh, ta, ft, to = f'thigh_{s}', f'shin_{s}', f'tarsus_{s}', f'foot_{s}', f'toe_{s}'
        k.cyl('hip_drum', t, hip+V(-.16*m, 0, 0), hip+V(.26*m, 0, 0), .27, 'metal', 14)
        k.cyl('hip_cap', t, hip+V(.26*m, 0, 0), hip+V(.31*m, 0, 0), .14, 'mark', 12)
        k.seg('thigh', t, hip, knee, (.40, .42), (.36, .35), 'dark', 0, 1)
        k.seg('thigh_armour', t, hip, knee, (.67, .48), (.61, .46), 'armour', .06, .98, .105, .07)
        k.seg('thigh_plate', t, hip, knee, (.47, .10), (.41, .105), 'panel', .22, .84, .359, .028)
        k.seg('thigh_side', t, hip+V(.30*m, 0, 0), knee+V(.30*m, 0, 0), (.14, .52), (.12, .40), 'panel', .10, .90, .06, .04)
        k.cyl('knee_pin', sh, knee+V(-.26, 0, 0), knee+V(.26, 0, 0), .182, 'metal', 12)
        k.cyl('knee_lock', sh, knee+V(.25*m, 0, 0), knee+V(.295*m, 0, 0), .113, 'dark', 8, bev=.008)
        k.cyl('knee_nut', sh, knee+V(.285*m, 0, 0), knee+V(.313*m, 0, 0), .061, 'metal', 6, bev=0)
        k.hull('knee_shield', sh, [knee+V(sx*w, y, z) for sx in (-1, 1) for w, y, z in ((.21, .235, .19), (.325, .345, .055), (.325, .34, -.20), (.22, .26, -.38), (.22, .11, .13), (.30, .115, -.18))], 'panel', .04)
        k.hull('knee_boss', sh, [knee+V(sx*w, y, z) for sx in (-1, 1) for w, y, z in ((.105, .405, .015), (.105, .40, -.16), (.16, .30, .075), (.14, .31, -.215))], 'armour', .02)
        k.seg('shin', sh, knee, hock, (.28, .34), (.26, .30), 'dark', 0, 1)
        k.seg('shin_armour', sh, knee, hock, (.54, .38), (.44, .30), 'armour', .22, .88, .20, .07)
        k.cyl('shin_piston', sh, knee.lerp(hock, .08)+V(.18*m, 0, -.12), knee.lerp(hock, .80)+V(.18*m, .02, -.12), .045, 'metal', 8, bev=.004)
        for bn, a, b, rad, mt in ((f'ram_{s}', ram_a(m), ram_b(m), .085, 'dark'), (f'rod_{s}', ram_b(m), ram_a(m), .048, 'metal')):
            d = (b-a).normalized()
            for dx in (-.17, .17):
                off = V(dx*m, 0, 0)
                k.cyl('ram', bn, a+off, a+off+d*(.46 if bn.startswith('ram') else .50), rad, mt, 8, bev=.006)
                k.cyl('ram_eye', bn, a+off+V(-.07, 0, 0), a+off+V(.07, 0, 0), .075, 'metal', 8, bev=.006)
        # The paired cylinders end in gland collars at the moving rods.
        a = ram_a(m)
        d = (ram_b(m)-a).normalized()
        for dx in (-.17, .17):
            eye = a+V(dx*m, 0, 0)
            k.cyl('gland', f'ram_{s}', eye+d*.389, eye+d*.457, .099, 'metal', 8, bev=.008)
        k.cyl('hock_pin', ta, hock+V(-.24, 0, 0), hock+V(.24, 0, 0), .16, 'metal', 12)
        k.cyl('hock_cap', ta, hock+V(.24*m, 0, 0), hock+V(.28*m, 0, 0), .09, 'mark', 10)
        k.seg('tarsus', ta, hock, ankle, (.34, .36), (.30, .30), 'dark', 0, 1)
        k.seg('tarsus_armour', ta, hock, ankle, (.60, .48), (.46, .36), 'armour', .08, .82, .11, .08)
        k.seg('tarsus_plate', ta, hock, ankle, (.38, .09), (.30, .09), 'panel', .20, .70, .36, .025)
        # Three welded ladder rungs on the front of each shin plate.
        for u in (.28, .45, .62):
            k.seg('step', ta, hock, ankle, (.254, .068), (.254, .068), 'dark', u-.022, u+.022, .45, .008)
            for dx in (-.105, .105):
                k.seg('step_foot', ta, hock+V(dx, 0, 0), ankle+V(dx, 0, 0),
                      (.043, .115), (.043, .115), 'metal', u-.021, u+.021, .396, 0)
        for dx in (-.19, .19):
            k.cyl('tarsus_ram', ta, hock+V(dx, -.20, .02), ankle+V(dx, -.14, .10), .04, 'metal', 8, bev=.004)
        k.cyl('ankle_pin', ft, ankle+V(-.22, 0, 0), ankle+V(.22, 0, 0), .13, 'metal', 12)
        k.cyl('ankle_hub', ft, ankle+V(.213*m, 0, 0), ankle+V(.322*m, 0, 0), .116, 'gun', 10)
        k.cyl('ankle_bolt', ft, ankle+V(.316*m, 0, 0), ankle+V(.34*m, 0, 0), .074, 'metal', 6, bev=0)
        k.hull('foot_pad', ft, [ankle+V(sx*w, y, z-.40) for sx in (-1, 1) for w, y, z in ((.42, .34, .066), (.36, -.30, .066), (.42, .38, .20), (.32, -.28, .34), (.28, .20, .48), (.22, -.14, .52))], 'armour', .04)
        k.hull('heel_sole', ft, [ankle+V(sx*w, y, z) for sx in (-1, 1) for z in (-.40, -.295)
                                 for w, y in ((.405, .332), (.394, -.307))], 'dark', .022)
        for dx in (-.21, .21):   # two broad front toes, splayed
            base = toe+V(dx*.9, -.02, 0); tip = toe+V(dx*1.45, .52, 0)
            k.hull('toe', to, [base+V(sx*.19, 0, z) for sx in (-1, 1) for z in (-.115, .18)] + [tip+V(sx*.14, 0, z) for sx in (-1, 1) for z in (-.115, .02)], 'panel', .03)
            k.hull('toe_sole', to, [p+V(sx*w, 0, z) for sx in (-1, 1) for z in (-.17, -.091)
                                    for p, w in ((base, .188), (tip+V(0, .018, 0), .158))], 'dark', .014)
            k.hull('claw', to, [tip+V(sx*.07, -.01, z) for sx in (-1, 1) for z in (-.17, -.07)] + [tip+V(0, .17, -.17)], 'dark', .008)
        k.hull('spur', ft, [ankle+V(sx*.11, -.18, z) for sx in (-1, 1) for z in (-.34, -.14)] + [ankle+V(sx*.07, -.56, z) for sx in (-1, 1) for z in (-.40, -.30)], 'dark', .025)

