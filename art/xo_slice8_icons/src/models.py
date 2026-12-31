"""Seventeen small models for the slice 8 item pictures. Own designs, no vanilla mesh.
Hand items stand upright: X = up in the picture, Y = right, -Z = towards the viewer (view "stand"). 1 unit = 10 pixels of the 112 px cell.
Turrets, HEVY rounds and the beacon: nose = +X, up = +Z (view "item")."""
from kit import *
from mathutils import Matrix as M4
S = {}                                                   # name -> (material kind for the finish: 'glow' or 'glass')
def pal():
    d = dict(steel=mat('steel', (150, 156, 162), .45, .25), grey=mat('grey', (104, 110, 118), .5, .25), dark=mat('dark', (54, 57, 62), .5, .3), black=mat('black', (25, 26, 29), .5, .2), coal=mat('coal', (48, 49, 52), .6, .1),
             olive=mat('olive', (92, 101, 62), .62), green=mat('green', (114, 122, 96), .6), slate=mat('slate', (70, 82, 96), .5, .15), navy=mat('navy', (44, 54, 70), .5, .2), white=mat('white', (214, 214, 206), .6), paper=mat('paper', (222, 216, 196), .75, mottle=.04),
             amber=mat('amber', (222, 146, 34), .5), yellow=mat('yellow', (200, 178, 52), .55), haz=mat('haz', (214, 160, 40), .55, stripes=((26, 26, 27), .9)), copper=mat('copper', (186, 108, 62), .35, .5), brass=mat('brass', (190, 152, 84), .35, .45), red=mat('red', (166, 44, 38), .5), wine=mat('wine', (92, 28, 34), .5), bone=mat('bone', (184, 180, 170), .5, .1), cord=mat('cord', (98, 104, 66), .85), ink=mat('ink', (28, 28, 30), .8, mottle=0),
             t1=mat('t1', (72, 44, 132), .55), t2=mat('t2', (158, 44, 124), .55), t3=mat('t3', (212, 62, 48), .55), t4=mat('t4', (232, 134, 36), .55), t5=mat('t5', (240, 208, 80), .55),
             lamp=mat('lamp', (255, 164, 32), glow=1.0), blue=mat('blue', (84, 176, 250), glow=1.0), violet=mat('violet', (196, 142, 255), glow=1.0), pale=mat('pale', (206, 226, 236), glow=1.0), acid=mat('acid', (226, 176, 28), glow=1.0), blood=mat('blood', (176, 18, 26), glow=1.0), chem=mat('chem', (186, 196, 44), glow=1.0))
    return type('P', (), d)
def sweep(pts, r, m, closed=False, seg=12, flat=1.0, name='sweep'):      # one tube through all points: no seams inside
    P = [Vector(p) for p in pts]; n = len(P); R = []; u = None
    for i in range(n):
        t = (P[(i + 1) % n] - P[i - 1] if closed else P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); u = (Vector((0, 0, 1)) - t * t.z).normalized() if abs(t.z) < .9 else (Vector((0, 1, 0)) - t * t.y).normalized(); v = t.cross(u)
        R.append([tuple(P[i] + u * (r * math.cos(a)) + v * (r * flat * math.sin(a))) for a in [2 * math.pi * k / seg for k in range(seg)]])
    if closed: R.append(R[0])
    return loft(R, m, name, 0, 60)
def curve(C, n=8):                                       # smooth line through the points
    P = [Vector(q) for q in C]; P = [P[0] * 2 - P[1], *P, P[-1] * 2 - P[-2]]; O = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]): O += [tuple(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)) for t in (i / n for i in range(n))]
    return O + [tuple(P[-2])]
def arc(c, r, a0, a1, n=24, z=0): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), z) for i in range(n + 1)]
def loop(c, r, w, m, z=0): return sweep(arc(c, r, 0, 360 * 31 / 32, 31, z), w, m, True)
def disc(c, r, z0, z1, m, seg=36): return ez([(c[0] + r * math.cos(2 * math.pi * k / seg), c[1] + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)], z0, z1, m, .04)
def turn(deg, c=(0, 0)):                                 # turn everything in the picture plane
    m = M4.Translation((c[0], c[1], 0)) @ M4.Rotation(math.radians(deg), 4, 'Z') @ M4.Translation((-c[0], -c[1], 0))
    for o in bpy.data.objects:
        if o.type == 'MESH': o.matrix_world = m @ o.matrix_world
def along(o, p, d): o.matrix_world = M4.Translation(p) @ Vector(d).to_track_quat('X', 'Z').to_matrix().to_4x4(); return o
def shell(c, h, w, m, z):                                # pictogram: a shell, nose down
    x, y = c; return ez([(x + h / 2, y - w / 2), (x + h / 2, y + w / 2), (x + h * .28, y + w / 2), (x + h * .28, y + w * .38), (x + h * .16, y + w * .38), (x + h * .16, y + w / 2), (x - h * .15, y + w / 2), (x - h * .36, y + w * .28), (x - h / 2, y), (x - h * .36, y - w * .28), (x - h * .15, y - w / 2), (x + h * .16, y - w / 2), (x + h * .16, y - w * .38), (x + h * .28, y - w * .38), (x + h * .28, y - w / 2)], z, z + .05, m, 0)

# ---------- our hand grenades ----------
def fuze(p, x, reach=2.55, down=4.6, side=1):
    """Head with lever and ring, as on vanilla's gas grenades."""
    s = side; lathe([(x - .1, 1.12), (x + .12, 1.18), (x + .42, 1.18), (x + .5, .95), (x + .85, .95)], p.grey)
    ez([(x + .75, -.98 * s), (x + .75, .92 * s), (x + 1.35, .92 * s), (x + 1.62, 1.2 * s), (x + 1.95, 1.2 * s), (x + 1.95, -1.3 * s), (x + 1.45, -1.3 * s), (x + 1.25, -.98 * s)], -.62, .62, p.grey, .08); disc((x + 1.12, -.30 * s), .26, -.74, -.5, p.dark)
    t = .19; a = [(x + 2.02, -1.05), (x + 2.06, .9), (x + 1.86, 1.6), (x + 1.25, 2.05), (x + .2, reach), (x - down + .9, reach + .22), (x - down, reach - .15)]
    n = []; m = []
    for i, q in enumerate(a):
        u = Vector(a[min(i + 1, len(a) - 1)]) - Vector(a[max(i - 1, 0)]); u.normalize(); n.append((q[0] + u.y * t, (q[1] - u.x * t) * s)); m.append((q[0] - u.y * t, (q[1] + u.x * t) * s))
    loft([[(b[0], b[1], -.42), (c[0], c[1], -.42), (c[0], c[1], .42), (b[0], b[1], .42)] for b, c in zip(n, m)], p.grey, 'lever', .03)
    loop((x + 1.0, 1.85 * s), .82, .11, p.steel, -.75); sweep([(x + 1.2, -.75 * s, -.75), (x + 1.12, 1.05 * s, -.75)], .09, p.steel)
def smoke_dense():
    """Wide drum, nearly black, two broad white bands, a row of vents in the shoulder: twice the smoke of the slim vanilla can."""
    p = pal(); lathe([(-5.1, 2.6), (-4.95, 2.95), (-4.1, 2.95), (-3.95, 2.72)], p.coal); lathe([(-3.98, 2.70), (.42, 2.70)], p.coal); lathe([(.38, 2.72), (.5, 2.95), (1.0, 2.95), (1.15, 2.8)], p.coal); lathe([(1.1, 2.78), (2.0, 2.1), (2.35, 1.35)], p.dark)
    for x in (-3.35, -.95): lathe([(x, 2.74), (x + .06, 2.79), (x + 1.0, 2.79), (x + 1.06, 2.74)], p.white)
    for y in (-1.75, -.62, .62, 1.75): z = -math.sqrt(2.95 ** 2 - y * y); o = disc((0, 0), .30, -.1, .12, p.black, 20); o.matrix_world = M4.Translation((.76, y, z)); o = loop((0, 0), .36, .07, p.steel); o.matrix_world = M4.Translation((.76, y, z - .06))
    for y in (-1.9, 0, 1.9): z = -math.sqrt(2.75 ** 2 - y * y); box(-2.18, -1.08, y - .12, y + .12, z - .12, z + .3, p.dark, .04)
    fuze(p, 2.3, 3.5, 4.2)
def smoke_thermal():
    """Slim can between two stacks of cooling discs; the middle band runs through the colours of a thermal picture."""
    p = pal(); lathe([(-5.1, 1.7), (-4.95, 1.95), (2.0, 1.95), (2.4, 1.3)], p.slate)
    for x in (-4.65, -4.05, -3.45, -2.85, .55, 1.15): lathe([(x, 2.3), (x + .06, 2.52), (x + .27, 2.52), (x + .33, 2.3)], p.grey)
    for k, m in enumerate((p.t1, p.t2, p.t3, p.t4, p.t5)): lathe([(-2.32 + k * .52, 2.02), (-2.30 + k * .52, 2.06), (-1.82 + k * .52, 2.06), (-1.80 + k * .52, 2.02)], m)
    for s in (-1, 1): box(-4.75, 1.55, s * 2.05 - .13, s * 2.05 + .13, -1.75, -1.2, p.dark, .05)
    fuze(p, 2.35, 2.85, 5.0)
def grenade_chem():
    """Flask: olive caps, a fat glass belly of yellow fluid held by three staves, warning plate."""
    p = pal(); lathe([(-5.1, 2.0), (-4.95, 2.3), (-4.0, 2.3), (-3.85, 2.05), (-3.5, 2.05), (-3.35, 2.35), (-3.0, 2.35)], p.olive); lathe([(.62, 2.1), (.75, 2.25), (1.3, 2.25), (1.9, 1.7), (2.35, 1.3)], p.olive); lathe([(-4.2, 2.36), (-4.15, 2.40), (-3.88, 2.40), (-3.84, 2.36)], p.yellow)
    lathe([(x, q) for x, q, _ in curve([(-3.05, 2.1, 0), (-2.6, 2.62, 0), (-1.9, 2.98, 0), (-1.15, 3.05, 0), (-.4, 2.9, 0), (.2, 2.55, 0), (.66, 2.05, 0)], 5)], p.chem, name='glass')
    for a in (-62, 0, 62):
        q = [(x, (r + .12) * math.sin(math.radians(a)), -(r + .12) * math.cos(math.radians(a))) for x, r in ((-3.3, 2.3), (-2.6, 2.62), (-1.9, 2.98), (-1.15, 3.05), (-.4, 2.9), (.2, 2.55), (.9, 2.25))]
        if a: sweep(q, .15, p.dark)
    disc((-1.15, 0), 1.28, -3.42, -2.9, p.dark, 40); disc((-1.15, 0), 1.10, -3.50, -3.3, p.yellow, 40)
    for k in range(3): a = math.radians(k * 120); disc((-1.15 + .55 * math.cos(a), .55 * math.sin(a)), .40, -3.60, -3.45, p.ink, 24)
    disc((-1.15, 0), .17, -3.66, -3.5, p.yellow, 20); fuze(p, 2.3, 2.95, 4.9)

# ---------- the four markers: olive body, amber lens in a cage, black and amber band, white plate ----------
def lens(p, x, y=0, z=0, r=1.0, h=1.5):
    lathe([(x - .45, r + .10), (x - .35, r + .30), (x - .02, r + .30), (x + .05, r + .1)], p.dark, y, z); lathe([(x, r), (x + h * .45, r), (x + h * .78, r * .80), (x + h * .96, r * .42), (x + h, .05)], p.lamp, y, z, name='glass')
    for a in (-50, 50): q = math.radians(a); sweep([(x - .1, y + (r + .14) * math.sin(q), z - (r + .14) * math.cos(q)), (x + h * .5, y + (r + .14) * math.sin(q), z - (r + .14) * math.cos(q)), (x + h * .95, y + (r * .6 + .14) * math.sin(q), z - (r * .6 + .14) * math.cos(q)), (x + h + .16, y, z)], .10, p.black)
def pull(p, x, y, s=1): sweep([(x, y - .5 * s, 0), (x, y + .5 * s, 0)], .12, p.steel); loop((x - .15, y + 1.15 * s), .72, .12, p.steel)
def marker_artillery():
    """One slim stick."""
    p = pal(); lathe([(-5.1, 1.25), (-4.95, 1.5), (-4.2, 1.5), (-4.1, 1.35)], p.dark); lathe([(-4.15, 1.42), (3.1, 1.42)], p.olive); lathe([(-3.9, 1.48), (-3.85, 1.52), (-2.95, 1.52), (-2.9, 1.48)], p.haz); lathe([(-2.35, 1.47), (-2.3, 1.50), (1.35, 1.50), (1.4, 1.47)], p.paper)
    shell((-.45, 0), 3.0, 1.35, p.ink, -1.62); lathe([(1.85, 1.48), (1.9, 1.54), (2.2, 1.54), (2.25, 1.48)], p.amber); lens(p, 3.45, 0, 0, 1.12, 1.6); pull(p, 2.62, 1.55)
def marker_battery():
    """Three sticks in two straps, one plate with three shells."""
    p = pal()
    for y, z, u in ((-2.85, .3, -.35), (2.85, .3, -.35), (0, -.5, .1)):
        lathe([(-5.0 + u, 1.25), (-4.85 + u, 1.5), (-4.3 + u, 1.5), (-4.2 + u, 1.38)], p.dark, y, z); lathe([(-4.25 + u, 1.42), (3.0 + u, 1.42)], p.olive, y, z); lathe([(2.05 + u, 1.48), (2.1 + u, 1.54), (2.42 + u, 1.54), (2.47 + u, 1.48)], p.amber, y, z); lens(p, 3.4 + u, y, z, 1.1, 1.45)
    strap = lambda y, g: [(y0, z0) for y0, z0 in ((-4.4 - g, .3), (-4.1 - g, -.9), (-3.0, -1.35 - g), (-1.2, -2.05 - g), (1.2, -2.05 - g), (3.0, -1.35 - g), (4.1 + g, -.9), (4.4 + g, .3), (4.1 + g, 1.4), (-4.1 - g, 1.4))]
    for x in (-3.95, 1.0): ey(strap(0, .05), x, x + .85, p.haz if x < 0 else p.black, .05)
    ey([(-3.75, -1.3), (-3.45, -1.75), (-1.2, -2.35), (1.2, -2.35), (3.45, -1.75), (3.75, -1.3), (3.0, -.9), (-3.0, -.9)], -2.75, .65, p.paper, .06); [shell((-1.05, y), 2.6, 1.2, p.ink, z) for y, z in ((-2.45, -2.18), (0, -2.42), (2.45, -2.18))]
def marker_strafe():
    """A long flat bar, laid diagonally: five lamps in a row, the line that the fighter will fire along; spike at the lower end."""
    p = pal(); ez([(-4.9, -.95), (-4.55, -1.3), (4.75, -1.3), (5.1, -.95), (5.1, .95), (4.75, 1.3), (-4.55, 1.3), (-4.9, .95)], -.8, .8, p.olive, .12); ez([(-4.35, -.92), (4.5, -.92), (4.5, .92), (-4.35, .92)], -1.0, -.7, p.black, .06)
    for k in range(5):
        x = (k - 2) * 1.72
        disc((x, 0), .79, -1.15, -.88, p.slate)
        loop((x, 0), .65, .09, p.brass, -1.16)
        disc((x, 0), .58, -1.22, -1.10, p.black)
        ball(x, 0, -1.19, .515, p.lamp).name = 'glass'
        for s in (-1, 1):
            box(x - .41, x + .41, s * .87 - .105, s * .87 + .105, -1.25, -.78, p.grey, .045)
            if k != 2: disc((x, s * .87), .085, -1.28, -1.22, p.black, 8)
    for x in (-4.28, 4.26):
        for s in (-1, 1): disc((x, s * 1.07), .13, -.91, -.75, p.steel, 6)
    for x in (-5.0, 4.62): box(x, x + .42, -1.42, 1.42, -.95, .95, p.haz if x > 0 else p.dark, .06)
    lathe([(-6.9, .06), (-5.6, .42), (-5.0, .55)], p.steel); lathe([(5.0, .75), (5.5, .75), (5.6, .6)], p.dark); loop((6.3, 0), .72, .13, p.steel); sweep([(4.9, 1.0, .3), (5.9, 1.65, .3), (7.0, 1.95, .3)], .09, p.black)
    turn(-42)
def marker_bomb():
    """Falls like a bomb: nose down, box tail, lamp between the fins."""
    p = pal(); lathe([(-5.2, .25), (-5.1, .55), (-4.75, 1.0), (-4.55, 1.12)], p.steel); lathe([(-4.6, 1.15), (-4.1, 1.75), (-3.3, 2.28), (-2.3, 2.5), (-1.0, 2.5), (.2, 2.15), (1.4, 1.5), (2.3, 1.12), (4.0, 1.0)], p.olive); lathe([(-3.05, 2.42), (-2.95, 2.52), (-2.3, 2.58), (-2.25, 2.50)], p.haz); lathe([(-2.1, 2.50), (-2.05, 2.60), (-1.0, 2.60), (-.1, 2.36), (-.05, 2.20)], p.paper)
    for y in (-1.1, 0, 1.1): z = -math.sqrt(2.60 ** 2 - y * y) - .10; ez([(-.35, y - .32), (-.35, y + .32), (-1.05, y + .32), (-1.85, y), (-1.05, y - .32)], z, z + .1, p.ink, 0)
    for s in (-1, 1): ez([(1.0, s * 1.55), (2.4, s * 3.1), (4.3, s * 3.1), (4.3, s * .9), (2.2, s * 1.0)], -.10, .10, p.green, .03); box(2.35, 4.35, s * 3.1 - .14, s * 3.1 + .14, -1.4, 1.4, p.olive, .04)
    ez([(1.2, -.12), (4.3, -.12), (4.3, .12), (1.2, .12)], -2.6, -1.0, p.green, .03); box(3.55, 3.95, -3.0, 3.0, -1.5, -1.3, p.amber, .03); lens(p, 4.1, 0, 0, .85, 1.05)
    # Folded fins with a punched web and bolted spar, crimped neck and impact cap.
    for s in (-1, 1):
        ez([(1.85, s*1.52), (2.59, s*2.83), (3.32, s*2.83),
            (3.32, s*1.34), (2.18, s*1.34)], -.20, -.08, p.olive, .055)
        for y in (1.77, 2.37): disc((2.91, s*y), .19, -.26, -.18, p.black)
        for y in (1.18, 2.78): disc((3.75, s*y), .13, -1.59, -1.48, p.steel, 6)
        sweep([(.16, s*1.19, -1.86), (.68, s*.99, -1.69), (1.28, s*.72, -1.39),
               (1.82, s*.61, -1.24)], .077, p.green)
    ring(2.42, 1.26, .30, .26, p.dark)
    ring(2.15, 1.30, .14, .20, p.grey)
    ring(.23, 2.24, .16, .19, p.olive)
    ring(-3.85, 2.04, .20, .26, p.dark)
    ring(-4.51, 1.28, .18, .24, p.grey)
    for y in (-1.84, 1.84): disc((-1.15, y), .12, -1.97, -1.68, p.grey, 8)

# ---------- alien ----------
def alien_acid():
    """Yellow fluid in a sphere, three red claws reach up from the foot (vanilla's poison grenade hangs from its cap)."""
    p = pal(); ball(.5, 0, 0, 4.25, p.acid, 48).name = 'glass'; lathe([(-4.95, 1.9), (-4.8, 2.3), (-4.3, 2.5), (-3.9, 2.2)], p.dark); lathe([(-4.2, 2.55), (-3.4, 3.35), (-2.6, 3.75), (-2.45, 3.6)], p.red)
    P = lambda a, e, r=4.42: (.5 + r * math.sin(math.radians(e)), r * math.cos(math.radians(e)) * math.sin(math.radians(a)), -r * math.cos(math.radians(e)) * math.cos(math.radians(a)))
    for a, top in ((-66, 34), (0, 2), (66, 34)):
        E = [-50 + (top + 50) * i / 8 for i in range(9)]; w = [15 - 9 * (i / 8) ** 1.5 for i in range(9)]; loft([[P(a - q, e, 4.25), P(a - q, e, 4.52), P(a, e, 4.66), P(a + q, e, 4.52), P(a + q, e, 4.25)] for e, q in zip(E, w)], p.red, 'claw', .05); o = ball(*P(a, -30, 4.68), .30, p.black)
    lathe([(4.35, 1.5), (4.55, 1.75), (4.9, 1.5), (5.05, 1.0)], p.dark); lathe([(5.0, .8), (5.25, .7), (5.3, .3)], p.red)
    # Separate armour scales follow the changing radius of the red cup.
    for a in (-60, -20, 20, 60):
        def collar(x, r, w):
            def at(t, radius): return (x, radius*math.sin(math.radians(t)), -radius*math.cos(math.radians(t)))
            return [at(a-w, r-.21)] + [at(a+w*i/4, r) for i in range(-4, 5)] + [at(a+w, r-.21)]
        loft([collar(-4.13, 2.74, 16), collar(-3.48, 3.43, 19),
              collar(-2.87, 3.78, 19), collar(-2.71, 3.79, 16)], p.red, 'scale', .04)
    ring(-2.56, 3.79, .15, .16, p.wine)
    ring(-4.27, 2.51, .16, .16, p.grey)
    for a in (-66, 0, 66):
        for e in ((-6, 20) if a else (-12,)):
            sweep([P(a+j, e, 4.68-.012*abs(j)) for j in range(-7, 8)], .064, p.wine)
        end = 15 if a else -16
        sweep([P(a, e, 4.67) for e in range(end-10, end+1)], .20, p.wine)
        sweep([P(a, e, 4.85) for e in range(end-9, end)], .092, p.blue)
def alien_blood():
    """A pointed ampoule of dark red gas in a cage of bone-coloured ribs."""
    p = pal(); G = [(-3.9, 1.3), (-3.2, 2.0), (-2.0, 2.75), (-.4, 3.05), (1.2, 2.8), (2.6, 2.05), (3.6, 1.2)]; lathe([(x, q) for x, q, _ in curve([(*g, 0) for g in G], 5)], p.blood, seg=48, name='glass')
    lathe([(-5.35, .1), (-5.0, .55), (-4.5, 1.25), (-3.9, 1.75), (-3.5, 1.8)], p.dark); lathe([(3.2, 1.75), (3.6, 1.7), (4.3, 1.1), (4.9, .55), (5.35, .1)], p.dark); lathe([(-3.62, 1.95), (-3.5, 2.12), (-3.2, 2.25), (-3.1, 2.12)], p.bone); lathe([(2.65, 2.3), (2.75, 2.35), (3.1, 2.1), (3.2, 1.9)], p.bone)
    for a in (-78, -30, 30, 78):
        t = math.radians(a); sweep(curve([(x, (r + b) * math.sin(t), -(r + b) * math.cos(t)) for (x, r), b in zip(G, (.1, .15, .32, .42, .32, .18, .1))], 5), .26, p.bone, flat=1.0)
        r = 3.42; q = Vector((-.4, r * math.sin(t), -r * math.cos(t))); rod(q, q + Vector((0, .75 * math.sin(t), -.75 * math.cos(t))), .24, .05, p.bone)
        for x, r in ((2.42, 2.39), (-2.92, 2.38)):
            rod((x-.19, (r+.10)*math.sin(t), -(r+.10)*math.cos(t)),
                (x+.19, (r-.10)*math.sin(t), -(r-.10)*math.cos(t)), .36, .33, p.wine)
    for s in (-1, 1):
        ez([(s*3.49, -.83), (s*3.49, .83), (s*4.05, .72), (s*4.86, 0),
            (s*4.05, -.72)], -1.85, -.30, p.red, .09)
        sweep([(s*3.72, -.49, -1.86), (s*4.21, 0, -1.86), (s*3.72, .49, -1.86)], .094, p.black)
        sweep([(s*3.78, -.33, -1.94), (s*4.09, 0, -1.94), (s*3.78, .33, -1.94)], .066, p.blue)
def alien_smoke():
    """Black vented globe with swept armour sections around a cold slit iris."""
    p = pal()
    shell_mat = mat('gunmetal', (60, 63, 70), .38, .32)
    fog = mat('fog', (94, 182, 207), glow=1)
    disc((0, 0), 4.86, -.48, .54, p.black, 80)
    # Radial section from rim to centre. Twist the seams across the dome.
    def sector(start, end, profile, material, bevel=.045):
        def section(a):
            return [(r*math.cos(math.radians(a+twist)), r*math.sin(math.radians(a+twist)), z)
                    for r, z, twist in profile]
        n = max(4, round((end-start)/4))
        loft([section(start+(end-start)*i/n) for i in range(n+1)], material, 'petal', bevel, 46)
    profile = [(4.97, .04, 0), (5.00, -.54, 0), (4.72, -1.32, 3), (4.12, -1.99, 7),
               (3.17, -2.52, 12), (2.31, -2.72, 15), (2.20, -2.47, 15), (2.18, -.35, 15)]
    for a in (-36, 144):
        sector(a, a+78, profile, shell_mat)
        sector(a+81, a+116, profile, p.red)
        sector(a+119, a+177, profile, p.coal)
        # Recessed exhaust banks, with only the inner sill lit.
        for b in (a+8, a+130):
            sector(b, b+37, [(3.88,-1.98,8),(3.86,-2.23,8),(3.07,-2.65,13),(3.02,-2.41,13)], p.black)
            for i in (0, 1, 2):
                t = b+3+i*11
                sector(t, t+8, [(3.74,-2.25,9),(3.70,-2.43,9),(3.29,-2.61,12),(3.23,-2.50,12)], p.grey, .02)
        sector(a+84, a+113, [(4.37,-1.62,5),(4.36,-1.86,5),(4.13,-2.08,7),(4.07,-1.91,7)], p.wine)
        sector(a+87, a+110, [(4.31,-1.90,6),(4.27,-2.00,6),(4.15,-2.10,7),(4.12,-2.01,7)], fog, .016)
        sector(a+4, a+62, [(2.81,-2.56,13),(2.77,-2.69,13),(2.58,-2.74,14),(2.55,-2.62,14)], p.grey)
    disc((0, 0), 2.23, -2.68, -.42, p.black, 64)
    loop((0, 0), 1.87, .21, p.slate, -2.70)
    for a in (24, 204):
        sweep(arc((0, 0), 1.72, a, a+103, z=-2.85), .095, fog)
    ball(0, 0, -2.58, 1.47, fog).name = 'glass'
    ez([(1.32, 0), (.56, .32), (-.56, .32), (-1.32, 0), (-.56, -.32), (.56, -.32)],
       -4.10, -3.08, p.black, .09)
    ball(.43, -.45, -3.94, .16, p.pale)
def beacon():
    """Seen from above at an angle: a diamond frame of dark metal with a violet line on it, four claws round a pit of light. The column is painted by pictures.py."""
    p = pal(); D = lambda r: [(r, 0), (0, r), (-r, 0), (0, -r)]
    def frame(r0, r1, z0, z1, m, b=.08, top=None):          # square ring standing on a corner
        t = top or 0; V = []; F = []
        for r, z in ((r1, z0), (r1 - t, z1), (r0 + t, z1), (r0, z0)): V += [(x, y, z) for x, y in D(r)]
        for i in range(4):
            for j in range(4): F.append((i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % 4) * 4 + (j + 1) % 4, ((i + 1) % 4) * 4 + j))
        return add('frame', V, F, m, b)
    frame(2.7, 5.0, -.75, .0, p.dark, .08, .35); frame(2.9, 4.35, .0, .32, p.coal, .06, .22); frame(3.45, 3.95, .30, .42, p.violet, 0, 0); ez(D(2.9), -.8, -.5, p.black, 0); ez(D(2.1), -.5, -.30, p.violet, 0)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4; R = M4.Rotation(a, 4, 'Z')
        for o in (loft([[(x, -w, z - h), (x, w, z - h), (x, w * .5, z + h), (x, -w * .5, z + h)] for x, z, w, h in ((4.25, -.35, 1.0, .45), (3.85, .35, 1.0, .5), (3.75, 1.2, .74, .42), (3.35, 2.1, .46, .32), (2.55, 2.75, .10, .10))], p.steel, 'claw', .06), box(3.95, 4.22, -.42, .42, .15, .62, p.red, .04)): o.matrix_world = R
        o = ez([(4.05, 0), (4.75, .75), (5.55, 0), (4.75, -.75)], -.6, .34, p.steel, .10); o.matrix_world = M4.Rotation(a - math.pi / 4, 4, 'Z'); o = ez([(4.45, 0), (4.8, .36), (5.2, 0), (4.8, -.36)], .3, .46, p.violet, .02); o.matrix_world = M4.Rotation(a - math.pi / 4, 4, 'Z')

# ---------- HEVY rounds: four in a stack, nose left ----------
def four(f):
    for k in range(4): f(5.625 - 3.75 * k)
def hevy_smoke():
    """Blunt black shells: broad white bands, vents in the flat nose."""
    p = pal()
    def one(z):
        lathe([(-4.75, 1.5), (-4.68, 1.76), (-4.35, 1.76), (-4.28, 1.55)], p.grey, 0, z); lathe([(-4.3, 1.66), (-.5, 1.66), (-.42, 1.58)], p.dark, 0, z); lathe([(-.45, 1.56), (3.35, 1.56), (3.9, 1.32), (4.0, 1.1)], p.coal, 0, z); lathe([(3.95, .95), (4.55, .95), (4.68, .8)], p.grey, 0, z)
        lathe([(-.1, 1.60), (-.05, 1.64), (.85, 1.64), (.9, 1.60)], p.white, 0, z); lathe([(1.35, 1.60), (1.4, 1.64), (2.0, 1.64), (2.05, 1.60)], p.white, 0, z)
        for a in (-48, 0, 48): t = math.radians(a); v = Vector((0, math.cos(t), math.sin(t))); rod(Vector((2.85, 0, z)) + v * 1.4, Vector((2.85, 0, z)) + v * 1.60, .28, .28, p.black, .01)
        for x in (-3.6, -2.9): lathe([(x, 1.70), (x + .03, 1.71), (x + .2, 1.71), (x + .23, 1.70)], p.black, 0, z)
        for x in (-2.1, -1.35): box(x, x + .38, 1.60, 1.70, z - .85, z + .85, p.grey, .02)
    four(one)
def hevy_emp():
    """Copper winding between a dark blue case and a steel crown with a blue point."""
    p = pal()
    def one(z):
        lathe([(-4.75, 1.5), (-4.68, 1.76), (-4.35, 1.76), (-4.28, 1.55)], p.grey, 0, z); lathe([(-4.3, 1.66), (-1.1, 1.66), (-1.0, 1.58)], p.navy, 0, z); lathe([(-1.05, 1.2), (2.6, 1.2)], p.black, 0, z)
        for k in range(7): lathe([(-.85 + k * .47, 1.3), (-.78 + k * .47, 1.52), (-.52 + k * .47, 1.52), (-.45 + k * .47, 1.3)], p.copper, 0, z)
        lathe([(2.42, 1.45), (2.5, 1.62), (3.1, 1.55), (3.7, 1.25), (3.75, .95)], p.steel, 0, z); lathe([(3.7, .85), (4.2, .72), (4.6, .42), (4.75, .05)], p.blue, 0, z, name='glass')
        for a in (-42, 42): t = math.radians(a); sweep([(x, 1.62 * math.cos(t), z + 1.62 * math.sin(t)) for x in (-1.3, 2.7)], .13, p.steel)
        lathe([(-3.75, 1.70), (-3.72, 1.72), (-3.35, 1.72), (-3.32, 1.70)], p.blue, 0, z); box(-2.75, -1.75, 1.60, 1.70, z - .5, z + .5, p.dark, .02)
    four(one)

# ---------- vehicle mounts ----------
def stencil(label, at, size, material):
    # shots.py includes glass-prefixed objects in _k. Non-emissive pixels
    # in that pass let the finish distinguish thin painted type from joints.
    obj = text(label, at, size, material)
    obj.name = 'glass_stencil'
    return obj

def studs(p, y, centres, r=.092):
    """Recessed washers and hex heads on a side plate."""
    for x, z in centres:
        rod((x, y-.018, z), (x, y+.024, z), r*1.35, r*1.28, p.coal, .009)
        rod((x, y+.018, z), (x, y+.06, z), r, r*.90, p.steel, .009, 6)

def grille(p, x, y, z, width, count):
    for j in range(count):
        h = z + j*.205
        ex([(x-width/2, h), (x+width/2-.07, h), (x+width/2, h+.11),
            (x-width/2+.07, h+.11)], y-.02, y+.018, p.black, .012)
        box(x-width/2+.04, x+width/2-.06, y, y+.064, h-.026, h+.019, p.grey, .01)

def rail(p, x0, x1, y, z, h=.75):                       # tube guard on the roof, as on vanilla's rocket pods
    for s in (-1, 1): sweep([(x0, s * y, z - .3), (x0 + .15, s * y, z + h * .7), (x0 + .5, s * y, z + h), (x1 - .5, s * y, z + h), (x1 - .15, s * y, z + h * .7), (x1, s * y, z - .3)], .13, p.black)
    for x in (x0 + .55, x1 - .55): sweep([(x, -y, z + h), (x, y, z + h)], .12, p.black)
def rocket_emp():
    """Three big tubes in a box that is wound with three copper coils."""
    p = pal(); H = [(-2.1, -1.55), (-1.6, -2.0), (1.6, -2.0), (2.1, -1.55), (2.1, .35), (1.1, 2.0), (-1.1, 2.0), (-2.1, .35)]; sc_ = lambda k, dz=0: [(y * k, z * k + dz) for y, z in H]
    ey(H, -3.9, 2.4, p.green, .10); ey(sc_(1.05), 2.3, 3.5, p.green, .12); ey(sc_(.90), 3.4, 3.56, p.black, .04); ey(sc_(.86), -4.6, -3.85, p.dark, .15, 1.0)
    for x in (-2.75, -1.35, .05):
        ey(sc_(1.10), x - .52, x + .52, p.dark, .08)
        for k in range(3): ey(sc_(1.17), x - .40 + k * .29, x - .18 + k * .29, p.copper, .06)
    for y, z in ((-1.0, -.92), (1.0, -.92), (0, .82)):
        tube(3.3, 3.85, .92, .12, p.dark, y, z); lathe([(3.0, .76), (3.6, .76), (4.05, .62), (4.15, .5)], p.steel, y, z); lathe([(4.1, .5), (4.45, .42), (4.72, .22), (4.78, .02)], p.blue, y, z, name='glass')
        for k in range(3): ring(3.66 + k * .13, .79 - .05 * k, .07, .1, p.copper, y, z)
    ex([(.85, -1.35), (2.15, -1.35), (2.15, .15), (.85, .15)], 2.08, 2.22, p.dark, .05); [box(1.05, 1.95, 2.2, 2.27, z, z + .14, p.blue if z > -.5 else p.grey, .01) for z in (-1.1, -.75, -.4)]; ex([(2.42, -1.5), (2.85, -1.5), (2.85, .2), (2.42, .2)], 2.2, 2.27, p.haz, .01)
    sweep([(-3.5, 1.5, 1.55), (-3.0, 1.55, 2.25), (.3, 1.45, 2.3), (1.2, 1.35, 1.75)], .13, p.black); box(-1.5, 1.3, -.7, .7, 2.25, 2.55, p.dark, .08); box(-1.1, .9, -.4, .4, 2.5, 2.78, p.slate, .06); [rod((x, 2.05, -1.55), (x, 2.22, -1.55), .15, .15, p.steel, seg=6) for x in (1.05, 1.9)]
    # Hinged access door on the sloping cheek. Model in the local face plane.
    slope = M4.Translation((0, 2.118, .35)) @ M4.Rotation(math.atan(1/1.65), 4, 'X')
    cover = [(.78,.21), (2.12,.21), (2.12,1.56), (1.90,1.78), (.95,1.78), (.78,1.61)]
    for obj in (ex(cover, -.045, .05, p.olive, .04),
                box(.94, 1.94, .036, .081, .57, 1.49, p.green, .027),
                stencil('EMP', (1.44,.09,1.19), .45, p.paper),
                stencil('03-B', (1.44,.09,.83), .29, p.paper)):
        obj.matrix_world = slope @ (M4.Translation(obj.location) @ obj.rotation_euler.to_matrix().to_4x4())
    for x in (.95, 1.73):
        cyl(x, x+.21, .078, p.grey, .077, .38, .014).matrix_world = slope
    front_slope = M4.Translation((0, 2.22, .37)) @ M4.Rotation(math.atan(1/1.65), 4, 'X')
    for i in range(4):
        z = .36 + .31*i
        box(2.57, 3.26, -.04, .025, z, z+.145, p.dark, .022).matrix_world = front_slope
        box(2.57, 3.26, .01, .069, z-.026, z+.012, p.green, .012).matrix_world = front_slope
    studs(p, 2.21, [(3.19, z) for z in (-1.30, .08)])
    for x in (-2.75, -1.35, .05):
        # Insulating clamps bridge the three copper turns of each winding.
        ex(oct_(.46, .22, .08, x, -.85), 2.42, 2.51, p.navy, .035)
        studs(p, 2.51, [(x-.27, -.85), (x+.27, -.85)], .062)
    for x in (-.79, -.48, -.17, .14, .45):
        box(x, x+.12, -.32, .32, 2.75, 2.80, p.dark, .014)
    for y, z in ((-1.54,.12), (1.54,.12), (0,-1.47), (-.57,1.54), (.57,1.54)):
        cyl(3.54, 3.62, .088, p.steel, y, z, .01, 6)

def rocket_chem():
    """Two fat tubes like gas bottles in an open frame, yellow noses."""
    p = pal()
    for y in (-1.45, 1.45):
        lathe([(-4.4, .8), (-4.2, 1.15), (-3.7, 1.45), (2.9, 1.45), (3.0, 1.38)], p.green, y); tube(2.8, 3.55, 1.56, .16, p.dark, y); ring(1.55, 1.52, .75, .1, p.yellow, y); ring(-2.55, 1.51, .22, .1, p.white, y); lathe([(2.9, 1.18), (3.5, 1.18), (4.1, .98), (4.5, .72)], p.olive, y); lathe([(4.4, .72), (4.75, .55), (4.98, .28), (5.05, .03)], p.chem, y, name='glass'); ring(3.85, 1.12, .16, .1, p.yellow, y)
        lathe([(-4.75, .42), (-4.3, .42)], p.steel, y)
    for x in (-3.1, .35): ey([(-3.15, -1.75), (3.15, -1.75), (3.15, 1.25), (2.6, 1.75), (-2.6, 1.75), (-3.15, 1.25)], x - .32, x + .32, p.dark, .10)
    ex([(-3.6, -2.15), (2.2, -2.15), (2.6, -1.6), (-3.9, -1.6)], -2.6, 2.6, p.dark, .1); box(-3.0, .4, 1.1, 1.9, 1.5, 1.95, p.green, .08); box(-3.0, .4, -1.9, -1.1, 1.5, 1.95, p.green, .08)
    for x in (-2.9, .1): box(x, x + .55, 3.12, 3.28, -1.2, .9, p.grey, .04); [rod((x + .27, 3.2, z), (x + .27, 3.36, z), .15, .15, p.steel, seg=6) for z in (-.9, .6)]
    o = ex([(-2.35, -1.05), (-.30, -1.05), (-.30, 1.05), (-2.35, 1.05)], 2.86, 3.06, p.yellow, .05); ex([(-2.24, -.94), (-.41, -.94), (-.41, .94), (-2.24, .94)], 3.03, 3.09, p.ink, .02); ex([(-2.16, -.86), (-.49, -.86), (-.49, .86), (-2.16, .86)], 3.07, 3.11, p.yellow, .02)
    for k in range(3): a = math.radians(90 + k * 120); c = (-1.325 + .40 * math.cos(a), .40 * math.sin(a)); ex([(c[0] + .30 * math.cos(q), c[1] + .30 * math.sin(q)) for q in [2 * math.pi * i / 20 for i in range(20)]], 3.09, 3.15, p.ink, 0)
    ex([(-1.325 + .13 * math.cos(q), .13 * math.sin(q)) for q in [2 * math.pi * i / 16 for i in range(16)]], 3.13, 3.18, p.yellow, 0); rail(p, -2.9, .9, 1.5, 1.95, .7); sweep([(-4.6, 1.45, 0), (-5.0, 1.45, .2), (-5.1, .8, .5), (-5.1, -.8, .5), (-5.0, -1.45, .2), (-4.6, -1.45, 0)], .14, p.copper)
    # Bottle retaining bands, keyed collars, two valve covers and a bolted skid.
    for y in (-1.45, 1.45):
        for x in (1.09, 2.01, 2.71): ring(x, 1.48, .11, .09, p.olive, y)
        ring(3.37, 1.586, .13, .065, p.grey, y)
        ring(4.36, .86, .13, .12, p.dark, y)
        for a in range(0, 360, 60):
            t = math.radians(a)
            cyl(3.51, 3.59, .063, p.steel, y+1.46*math.cos(t), 1.46*math.sin(t), .01, 6)
        box(-2.51, -.18, y-.32, y+.32, 1.92, 2.01, p.olive, .036)
        for x in (-2.25, -.44):
            rod((x,y,1.99), (x,y,2.06), .105, .093, p.steel, .01, 6)
        for x in (-1.9, -1.62, -1.34, -1.06, -.78):
            box(x, x+.115, y-.23, y+.23, 2.0, 2.034, p.coal, .01)
    for x in (-3.15, .38):
        box(x-.21, x+.21, 3.13, 3.21, -.82, .42, p.coal, .045)
        grille(p, x, 3.21, -.64, .30, 5)
    ex([(-2.2,-1.92), (.12,-1.92), (.49,-1.56), (.34,-1.26), (-2.2,-1.26)],
       2.57, 2.71, p.olive, .04)
    stencil('CHEM 02', (-.92, 2.73, -1.57), .406, p.yellow)
    studs(p, 2.71, [(-2.02,-1.59), (.093,-1.59)], .065)
    studs(p, 3.12, [(x,z) for x in (-2.07,-.58) for z in (-.77,.77)], .047)
    for y in (-1.5, 1.5):
        for x in (-2.9, .90): box(x-.16, x+.16, y-.21, y+.21, 1.85, 2.05, p.grey, .035)

def mortar():
    """A short fat tube pointing up out of a cradle, breech house behind it, four finned rounds in a rack on the side."""
    p = pal(); e = math.radians(38); d = Vector((math.cos(e), 0, math.sin(e))); q = Vector((-.9, 0, .15)); A = lambda o: along(o, q, d)
    A(lathe([(-1.9, .8), (-1.7, 1.15), (.2, 1.22), (.4, 1.12)], p.dark)); A(lathe([(.3, 1.08), (5.2, 1.0)], p.grey)); A(lathe([(1.2, 1.18), (1.3, 1.26), (3.0, 1.24), (3.1, 1.12)], p.green)); A(lathe([(3.55, 1.08), (3.6, 1.12), (4.1, 1.12), (4.15, 1.08)], p.haz))
    A(tube(4.75, 6.05, 1.24, .30, p.dark)); [A(ring(x, 1.30, .16, .1, p.grey)) for x in (4.95, 5.35)]; A(lathe([(5.98, .92), (6.02, .92)], p.black))
    for s in (-1, 1): A(cyl(-.3, 3.4, .30, p.dark, s * .85, -1.15)); A(cyl(3.3, 4.55, .19, p.steel, s * .85, -1.15)); A(box(4.4, 4.72, s * .85 - .35, s * .85 + .35, -1.45, -.6, p.green, .06))
    for s in (-1, 1): ex([(-2.6, -2.0), (1.7, -2.0), (1.3, -.9), (.35, .75), (-.35, 1.15), (-1.2, .95), (-2.6, -.3)], s * 1.35, s * 1.85, p.green, .10); rod((-.45, s * 1.85, .25), (-.45, s * 2.12, .25), .62, .56, p.dark); rod((-.45, s * 2.1, .25), (-.45, s * 2.22, .25), .32, .32, p.steel, seg=6)
    ex([(-5.4, -1.95), (-2.3, -1.95), (-2.3, .55), (-3.0, 1.35), (-4.6, 1.35), (-5.4, .6)], -1.75, 1.75, p.green, .16); ex([(-5.1, -1.6), (-2.75, -1.6), (-2.75, .35), (-3.2, .85), (-4.5, .85), (-5.1, .3)], 1.72, 1.88, p.dark, .06); box(-4.65, -3.3, 1.86, 1.98, -1.0, .25, p.green, .08); rod((-3.55, 1.95, -.35), (-3.55, 2.08, -.35), .16, .16, p.steel); box(-4.6, -3.1, -1.0, 1.0, 1.32, 1.6, p.dark, .07)
    lathe([(-2.75, 2.35), (-2.65, 2.6), (-2.1, 2.6), (-2.0, 2.4)], p.dark).matrix_world = M4.Translation((-.9, 0, 0)) @ M4.Rotation(-math.pi / 2, 4, 'Y')
    for k in range(4):                                       # the rounds
        x = .55 + k * .98; z = -1.95; o = lathe([(0, .12), (.1, .30), (.5, .30), (.55, .14), (.75, .14), (1.0, .36), (1.5, .43), (1.95, .36), (2.35, .16), (2.45, .05)], p.olive, seg=24); T = M4.Translation((x, 2.35, z)) @ M4.Rotation(-math.pi / 2, 4, 'Y'); o.matrix_world = T; o = lathe([(1.40, .44), (1.42, .46), (1.62, .46), (1.64, .42)], p.amber, seg=24); o.matrix_world = T
    box(.0, 4.0, 1.75, 2.9, -2.25, -1.85, p.dark, .05); box(.0, 4.0, 2.62, 2.80, -1.35, -1.12, p.dark, .04); [box(x - .07, x + .07, 2.62, 2.84, -2.2, -1.12, p.dark, .02) for x in (.06, 1.04, 2.02, 3.0, 3.94)]; ex([(1.4, -2.2), (4.0, -2.2), (3.9, -1.8), (1.4, -1.8)], -1.75, 1.8, p.dark, .06)

    # Elevation quadrant and stops on the trunnion. Keep the four shells clear.
    for i in range(11):
        t = math.radians(47+i*12)
        r = 1.00 if i%5 == 0 else .90
        sweep([(-.45+v*math.cos(t), 1.86, .25-v*math.sin(t)) for v in (.76,r)], .024, p.paper)
    studs(p, 1.85, [(-2.19,-1.68), (-2.19,-.45), (-1.14,.68)], .078)
    ex([(-2.04,-1.69), (-.45,-1.69), (-.45,-1.16), (-1.84,-1.16), (-2.04,-1.36)],
       1.84, 1.91, p.olive, .027)
    stencil('MTR-4', (-1.20,1.925,-1.42), .38, p.paper)
    grille(p, -4.18, 1.98, -.78, .68, 4)
    for z in (-.92,.17): cyl(-4.83, -4.55, .082, p.grey, 2, z, .01)
    studs(p, 1.88, [(x,z) for x in (-4.86,-2.99) for z in (-1.38,.13)], .078)
    box(-4.49,-3.39,1.87,1.92,-1.43,-1.22,p.haz,.02)
    for x in (-4.26,-3.94,-3.62):
        box(x,x+.16,-.81,.81,1.59,1.66,p.grey,.022)
    for x in (1.52, 2.86): A(ring(x, 1.284, .10, .09, p.olive))
    for i in range(4):
        t = math.radians(24+i*17)
        A(cyl(1.76, 2.64, .076, p.coal, 1.235*math.cos(t), 1.235*math.sin(t), .022))
    A(box(1.72,2.67,1.20,1.29,-.29,.29,p.olive,.038))
    decal = stencil('04', (0,0,0), .48, p.paper)
    decal.matrix_world = (M4.Translation(q) @ d.to_track_quat('X','Z').to_matrix().to_4x4()
                          @ M4.Translation((2.195,1.305,0)) @ decal.rotation_euler.to_matrix().to_4x4())
    A(ring(5.92, 1.262, .105, .09, p.grey))
    A(cyl(6.01, 6.036, .808, p.ink, b=.008))
    for x in (.12, 1.04, 2.02, 3.0, 3.88):
        studs(p, 2.835, [(x,-1.24)], .060)
    for x in (.55, 1.53, 2.51, 3.49):
        rod((x,2.35,.27), (x,2.35,.47), .23, .11, p.grey, .02)
        box(x-.046,x+.046,2.48,2.69,-1.87,-1.48,p.grey,.015)

def whistle():
    """Brass pea whistle on a cord."""
    p = pal(); sweep(curve([(-.4, 4.4, .5), (1.2, 5.0, .5), (3.0, 4.4, .5), (4.3, 2.4, .5), (4.6, -.4, .5), (3.9, -3.0, .5), (2.5, -4.6, .5)]), .32, p.cord); sweep(curve([(-.4, 4.4, .9), (1.0, 4.0, .9), (2.3, 2.6, .9), (3.0, .4, .9), (3.0, -2.0, .9), (2.5, -4.6, .9)]), .32, p.cord)
    rod((2.42, -3.75, .7), (2.55, -5.0, .7), .62, .62, p.dark)
    c = (-1.5, 1.15); r = 2.85
    P = [(1.38, 1.4)] + [(c[0] + r * math.cos(math.radians(t)), c[1] + r * math.sin(math.radians(t))) for t in range(10, 236, 8)] + [(-.75, -1.7), (-.55, -4.7), (1.05, -4.95), (1.38, -1.2)]
    ez(P, -1.7, 1.7, p.brass, .20); ez([(-.72, -4.55), (-.62, -5.2), (1.18, -5.4), (1.25, -4.75)], -1.8, 1.8, p.brass, .10); loop(c, 2.05, .16, p.brass, -1.72); disc(c, 1.75, -1.80, -1.6, p.brass, 48)
    ez([(.72, -1.35), (1.46, -1.25), (1.46, .15), (.95, -.1)], -1.76, 1.76, p.black, .03); ez([(-.05, -4.3), (.75, -4.4), (.85, -2.2), (.05, -2.0)], -1.77, -1.6, p.brass, .05)
    ez([(c[0] + 1.0, c[1] - .14), (c[0] + 1.0, c[1] + .14), (c[0] - .35, c[1] + .14), (c[0] - .35, c[1] + .62), (c[0] - 1.05, c[1]), (c[0] - .35, c[1] - .62), (c[0] - .35, c[1] - .14)], -1.86, -1.7, mat('stamp', (84, 62, 32), .6), 0)
    box(-1.9, -.7, 3.85, 4.35, -.35, .35, p.brass, .08); loop((-.75, 4.55), .62, .14, p.steel, 0)
    bronze = mat('bronze', (131, 95, 50), .44, .54)
    # Rolled edge, three peened fasteners and a raised lip around the sound port.
    sweep(arc(c, 2.60, -35, 241, 54, -1.72), .075, bronze)
    for angle in (18, 138, 258):
        x, y, _ = arc(c, 2.33, angle, angle, 1)[0]
        disc((x, y), .147, -1.82, -1.66, bronze, 12)
        ball(x, y, -1.82, .092, p.bone)
    for a in (55, 235):
        sweep(arc(c, 1.44, a, a+66, 16, -1.8), .058, bronze)
    ez([(.62,-1.47), (1.39,-1.38), (1.41,-1.16), (.68,-1.25)], -1.88, -1.65, p.bone, .03)
    for i in range(4):
        y = -4.04 + .45*i
        sweep([(.13, y, -1.78), (.66, y+.14, -1.78)], .065, bronze)
    for y in (-4.78, -4.46, -3.94):
        rod((2.46, y-.075, .7), (2.46, y+.075, .7), .65, .65, bronze)
    for i in range(5):
        rod((3.11+.10*i, -3.90+.18*i, .5), (3.19+.10*i, -3.76+.18*i, .5), .36, .36, p.dark)
    rod((-.30, 4.49, .5), (.31, 4.86, .5), .38, .36, bronze)
    turn(8)

MODELS = {k: globals()[k] for k in 'marker_artillery marker_battery marker_strafe marker_bomb beacon mortar rocket_emp rocket_chem smoke_thermal smoke_dense grenade_chem hevy_smoke hevy_emp alien_acid alien_blood alien_smoke whistle'.split()}
