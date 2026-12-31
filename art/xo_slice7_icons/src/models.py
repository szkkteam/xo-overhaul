"""The four new aircraft weapons and vanilla's Advanced Laser Lance from above. Own designs; nothing is taken from a vanilla mesh."""
from kit import *
def pal():
    g = dict(steel=mat('steel', (150, 156, 162), .45, .25), grey=mat('grey', (104, 110, 118), .5, .25), dark=mat('dark', (52, 55, 60), .5, .3), black=mat('black', (24, 25, 28), .5, .2), bone=mat('bone', (168, 172, 174), .5, .1), slate=mat('slate', (66, 80, 94), .5, .15),
             olive=mat('olive', (84, 92, 58), .65), yellow=mat('yellow', (206, 160, 40), .55), haz=mat('haz', (212, 166, 38), .55, stripes=((26, 26, 27), .62)), orange=mat('orange', (204, 98, 34), .55), red=mat('red', (150, 42, 34), .5), copper=mat('copper', (178, 104, 62), .35, .6), rust=mat('rust', (88, 84, 80), .55, .2), ink=mat('ink', (232, 232, 224), .8, mottle=0), inkd=mat('inkd', (30, 32, 34), .8, mottle=0),
             blue=mat('blue', (70, 170, 245), glow=1.0), hot=mat('hot', (214, 240, 255), glow=1.0), warn=mat('warn', (226, 44, 30), glow=1.0), lred=mat('lred', (236, 34, 34), glow=1.0)); return type('P', (), g)
M4 = __import__('mathutils').Matrix
def bolts(P, r, m): [ball(*q, r, m, 10) for q in P]

def jacket(x0, x1, radius, start, end, material, y=0, z=0, taper=0):
    """Curved sheet on a housing. Angles run from the near side towards the crown."""
    angles = [math.radians(start + (end - start) * i / 12) for i in range(13)]
    return loft([[(x, y + r * math.cos(a), z + r * math.sin(a))
                  for r, arc in ((outer, angles), (outer - .095, reversed(angles))) for a in arc]
                 for x, outer in ((x0, radius), (x1, radius + taper))], material, 'skin', .016)

def harness(points, r, material):
    for a, b in zip(points, points[1:]):
        rod(a, b, r, r, material, b=.008, seg=12)
    bolts(points[1:-1], r, material)

def pointdefence():
    """Pod with a ball turret: twin barrels, flat tracking radar on top, ammunition drum on the side. Reads: ball + two thin barrels + radar plate."""
    p = pal(); lathe([(-3.05, 1.40), (-2.0, 1.52), (-.70, 1.56)], p.bone); lathe([(-4.55, .84), (-4.2, 1.0), (-3.4, 1.32), (-3.2, 1.38)], p.bone); lathe([(-5.35, .40), (-5.3, .56), (-4.9, .74), (-4.6, .80)], p.black); [ring(x, .80 - .1 * k, .10, .1, p.grey) for k, x in enumerate((-4.72, -5.0))]
    ring(-3.12, 1.50, .24, .3, p.dark); ring(-.42, 1.68, .56, .3, p.haz); ring(.02, 1.62, .30, .4, p.dark); bolts([(-3.12, 1.50 * math.cos(a), 1.50 * math.sin(a)) for a in [k * math.pi / 6 for k in range(12)]], .055, p.steel)
    for s in (-1, 1):
        ex([(-.2, -1.20), (1.3, -1.02), (2.35, -.50), (2.55, -.1), (2.55, .30), (1.7, .95), (-.2, 1.20)], s * 1.40, s * 1.80, p.slate, .10); ex([(.0, -.88), (.75, -.80), (.75, .80), (.0, .88)], s * 1.80, s * 1.88, p.bone, .04); o = lathe([(0, .0), (0, .58), (.14, .60), (.20, .5), (.20, .24), (.12, .22), (.12, 0)], p.black); o.matrix_world = M4.Translation((1.55, s * 1.74, 0)) @ M4.Rotation(s * math.pi / 2, 4, 'Z'); bolts([(1.55 + .74 * math.cos(a), s * 1.82, .74 * math.sin(a)) for a in (.5, 1.3, 2.4, 3.9, 5.0, 5.8)], .05, p.steel)
    ball(1.55, 0, 0, 1.36, p.grey); ring(1.0, 1.31, .10, .1, p.black); box(1.75, 3.05, -.98, .98, -.46, .46, p.dark, .12); box(1.5, 2.35, -.34, .34, .95, 1.42, p.dark, .07); box(2.33, 2.42, -.20, .20, 1.05, 1.30, p.blue, .03)
    for s in (-1, 1): cyl(2.9, 3.75, .36, p.grey, s * .52); [ring(x, .30, .10, .1, p.black, s * .52) for x in (3.95, 4.2, 4.45)]; cyl(3.6, 5.8, .215, p.dark, s * .52, b=.03); tube(5.35, 6.35, .31, .10, p.black, s * .52, 0); [box(5.55 + k * .25, 5.67 + k * .25, s * .52 - .33, s * .52 + .33, -.09, .09, p.grey, .02) for k in range(3)]
    box(-2.35, -.95, -.40, .40, 1.40, 1.86, p.dark, .08); q = [ez([(-2.0, -1.15), (-1.3, -1.15), (-1.3, 1.15), (-2.0, 1.15)], -.11, .11, p.slate, .05), ez([(-1.94, -1.05), (-1.36, -1.05), (-1.36, 1.05), (-1.94, 1.05)], -.16, -.10, p.black, .02)] + [ez([(-1.92, y - .13), (-1.38, y - .13), (-1.38, y + .13), (-1.92, y + .13)], -.20, -.15, p.grey, .02) for y in (-.84, -.5, -.17, .17, .5, .84)]
    for o in q: o.matrix_world = M4.Translation((-1.25, 0, 2.28)) @ M4.Rotation(math.radians(-68), 4, 'Y') @ M4.Translation((1.65, 0, 0))
    for s in (-1, 1): lathe([(-2.95, .50), (-2.85, .62), (-1.25, .62), (-1.15, .50)], p.grey, s * 1.58, -.60); [ring(x, .66, .14, .1, p.black, s * 1.58, -.60) for x in (-2.55, -2.05, -1.55)]; ex([(-4.9, -.1), (-3.7, -.1), (-4.2, .1), (-5.5, .1)], s * .8, s * 2.2, p.slate, .04); ex([(-4.75, .1), (-4.0, .1), (-4.35, .16), (-5.1, .16)], s * 1.1, s * 1.9, p.dark, .02)
    ex([(-3.9, .8), (-3.2, 1.2), (-3.35, 1.9), (-4.4, 2.1)], -.08, .08, p.slate, .03)
    # Split the tail fairing at the radar bay. Follow the taper with curved doors.
    jacket(-4.46, -3.48, .95, 29, 151, p.grey, taper=.40)
    jacket(-2.95, -.79, 1.49, 26, 154, p.grey, taper=.15)
    for s in (-1, 1):
        angle = 0 if s > 0 else 180
        jacket(-2.87, -.9, 1.52, angle - s*3, angle + s*23, p.steel, taper=.14)
        jacket(-2.77, -1.02, 1.56, angle + s*30, angle + s*54, p.slate, taper=.13)
        for x in (-2.47, -2.20, -1.93, -1.66, -1.39):
            jacket(x, x+.125, 1.635 + .07*(x+2.47), angle+s*33, angle+s*51, p.dark)
        harness([(-3.01, s*1.22, .62), (-2.78, s*1.40, .72),
                 (-1.1, s*1.51, .77), (-.68, s*1.44, .54)], .045, p.black)
        for x in (-2.59, -1.30):
            rod((x, s*(1.41+.065*(x+2.59)), .73), (x+.12, s*(1.42+.065*(x+2.59)), .73),
                .079, .079, p.steel)
        # Trunnion bearing, two flats on the lock cover and a cheek inspection slot.
        rod((1.55, s*1.90, 0), (1.55, s*1.99, 0), .395, .345, p.grey, seg=12)
        rod((1.55, s*1.98, 0), (1.55, s*2.045, 0), .21, .21, p.dark, seg=6)
        for z in (.27, .45, .63):
            box(.13, .61, s*1.86, s*1.90, z-.04, z+.04, p.dark, .012)
        bolts([(.17, s*1.89, -.68), (.57, s*1.89, -.63)], .043, p.grey)
        cyl(-1.2, -1.10, .41, p.dark, s*1.58, -.60)
        cyl(-1.12, -1.055, .245, p.slate, s*1.58, -.60, b=.02, seg=8)
        ring(3.60, .385, .115, .15, p.black, s*.52)
        ring(5.30, .275, .13, .10, p.grey, s*.52)
    text('PD-12', (-1.94, 1.63, .28), .34, p.dark)
def mines():
    """Bomb beam with two horned mines in claws. Reads: two armoured balls under a bar."""
    p = pal(); ex([(-5.1, 1.75), (-4.6, 1.35), (4.0, 1.35), (5.3, 1.75), (4.4, 2.35), (-4.4, 2.35)], -.66, .66, p.olive, .12); [ex([(x - .10, 1.30), (x + .10, 1.30), (x + .10, 2.40), (x - .10, 2.40)], -.70, .70, p.dark, .04) for x in (-3.75, 3.75)]; box(-1.6, 1.6, -.46, .46, 2.3, 2.60, p.dark, .06); [box(x - .16, x + .16, -.16, .16, 2.5, 2.92, p.steel, .05) for x in (-1.1, 1.1)]
    for s in (-1, 1): ex([(-1.25, 1.55), (1.25, 1.55), (1.25, 2.12), (-1.25, 2.12)], s * .64, s * .72, p.haz, .02); [ex([(x - .55, 1.60), (x + .55, 1.60), (x + .55, 2.08), (x - .55, 2.08)], s * .64, s * .72, p.dark, .02) for x in (-2.45, 2.45)]; bolts([(x, s * .72, z) for x in (-4.15, -3.35, 3.35, 4.1) for z in (1.6, 2.1)], .06, p.steel)
    # Reinforced ejection stations. Each station has its own release plunger,
    # roof hatch and short hydraulic feed into the central pylon.
    for sign in (-1, 1):
        x = sign * 2.45
        ez(oct_(.88, .52, .15, x), 2.31, 2.415, p.dark, .025)
        ez(oct_(.78, .43, .14, x), 2.39, 2.46, p.olive, .021)
        box(x-.39, x+.39, -.22, .22, 2.44, 2.49, p.dark, .018)
        box(x-.28, x+.28, -.09, .09, 2.47, 2.53, p.grey, .018)
        bolts([(x+dx, y, 2.465) for dx in (-.58,.58) for y in (-.29,.29)], .046, p.steel)
        for side in (-1, 1):
            ex(oct_(.46, .18, .07, x, 1.84), side*.70, side*.765, p.slate, .014)
            for dx in (-.30, -.10, .10, .30):
                box(x+dx-.042, x+dx+.042, side*.76, side*.78, 1.72, 1.96, p.black, .008)
            ex([(sign*a, b) for a,b in ((3.91,1.52),(4.34,1.52),(4.83,1.81),
                (4.27,2.18),(3.91,2.18))], side*.64, side*.695, p.olive, .02)
            harness([(sign*1.12, side*.37, 2.49), (sign*1.34, side*.54, 2.47),
                     (sign*1.78, side*.54, 2.46), (sign*2, side*.36, 2.41)], .048, p.black)
            box(sign*1.46, sign*1.61, side*.42, side*.66, 2.31, 2.55, p.grey, .025)
            box(sign*1.40, sign*1.64, side*.65, side*.74, 1.50, 2.29, p.dark, .024)
            rod((sign*1.52, side*.72, 1.86), (sign*1.52, side*.81, 1.86), .091, .091, p.grey, seg=6)
            box(sign*.17, sign*1.26, side*.64, side*.745, 1.38, 1.50, p.grey, .023)
    for x in (-2.35, 2.35):
        z = -.45; ball(x, 0, z, 1.58, p.black); T0 = M4.Translation((x, 0, z))
        for u in (-1, 1):                                # armoured shell: two caps of eight plates round the dark core
            for k in range(8):
                a0, a1 = 2 * math.pi * k / 8 + .035, 2 * math.pi * (k + 1) / 8 - .035; E = [math.radians(v) for v in (12, 26, 40, 56)]; A = [a0 + (a1 - a0) * w / 4 for w in range(5)]; V = [(x + r * math.cos(e) * math.cos(a), r * math.cos(e) * math.sin(a), z + u * r * math.sin(e)) for r in (1.50, 1.70) for e in E for a in A]; n = 5; m_ = 4; F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m_ - 1) for j in range(n - 1)]; O = n * m_; F2 = [tuple(O + v for v in f) for f in F]; rim = [j for j in range(n)] + [i * n + n - 1 for i in range(1, m_)] + [(m_ - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(m_ - 2, 0, -1)]; F3 = [(rim[i], rim[(i + 1) % len(rim)], O + rim[(i + 1) % len(rim)], O + rim[i]) for i in range(len(rim))]; add('plate', V, F + F2 + F3, p.rust if (k + (u > 0)) % 4 else p.olive, .03, 40)
            o = lathe([(1.36, .0), (1.36, .80), (1.62, .84), (1.72, .70), (1.76, 0)], p.dark); o.matrix_world = T0 @ M4.Rotation(-u * math.pi / 2, 4, 'Y')
        o = ring(0, 1.76, .34, .3, p.dark); o.matrix_world = T0 @ M4.Rotation(math.pi / 2, 4, 'Y')
        for k in range(8): a = 2 * math.pi * k / 8 + .4; c = Vector((x + 1.74 * math.cos(a), 1.74 * math.sin(a), z)); o = box(-.05, .06, -.26, .26, -.08, .08, p.warn, .02); o.matrix_world = M4.Translation(c) @ M4.Rotation(a, 4, 'Z')
        for el, n, off in ((36, 4, .39), (-36, 4, .39), (-88, 1, 0)):
            for k in range(n): a = 2 * math.pi * k / n + off; e = math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); c = Vector((x, 0, z)); rod(c + d * 1.55, c + d * 1.84, .36, .30, p.dark); rod(c + d * 1.80, c + d * 2.14, .17, .13, p.steel); rod(c + d * 2.10, c + d * 2.24, .20, .20, p.black)
        for s in (-1, 1): ex([(x + s * 1.30, 1.45), (x + s * 1.85, 1.45), (x + s * 2.12, .3), (x + s * 1.86, -.55), (x + s * 1.62, -.45), (x + s * 1.80, .30), (x + s * 1.55, .85)], -.32, .32, p.steel, .07); rod((x + s * 1.72, -.40, 1.0), (x + s * 1.72, .40, 1.0), .16, .16, p.dark)
        rod((x, 0, 1.0), (x, 0, 1.5), .55, .46, p.dark)
        # A bolted keeper on each shell petal, clear of the contact horns.
        for k in range(8):
            a = (k + .5) * math.pi / 4
            for u in (-1, 1):
                d = Vector((.935*math.cos(a), .935*math.sin(a), u*.355))
                c = Vector((x, 0, z))
                rod(c+d*1.645, c+d*1.727, .085, .085, p.dark, b=.012, seg=8)
                rod(c+d*1.72, c+d*1.751, .044, .044, p.grey, b=.007, seg=6)
        for s in (-1, 1):
            h = x + s*1.72
            rod((h, .38, 1), (h, .455, 1), .11, .11, p.grey, b=.01, seg=6)
            ex([(x+s*dx, dz) for dx,dz in ((1.73,.78),(1.84,.85),(2.01,.31),
                (1.87,-.16),(1.81,-.10),(1.91,.32))], .31, .355, p.slate, .01)
def salvo():
    """Six-tube box launcher with loaded missiles. Reads: a brick with six red noses."""
    p = pal(); B = oct_(2.05, 1.42, .34); ey(B, -3.6, 2.9, p.slate, .10); ey(oct_(2.17, 1.54, .36), 2.45, 3.15, p.dark, .09); ey(oct_(2.13, 1.50, .36), -1.2, -.6, p.orange, .06); ey(oct_(2.10, 1.47, .36), -3.95, -3.35, p.dark, .09); ey(oct_(1.75, 1.15, .3), -4.35, -3.9, p.black, .08)
    for y in (-1.28, 0, 1.28):
        for z in (-.64, .64):
            tube(2.9, 3.42, .57, .09, p.steel, y, z); lathe([(1.5, .42), (3.55, .42), (3.62, .40)], p.bone, y, z); lathe([(3.62, .40), (4.0, .37), (4.45, .26), (4.72, .13), (4.80, .02)], p.red, y, z); tube(-3.9, -4.72, .42, .08, p.dark, y, z) if False else cyl(-4.65, -4.2, .40, p.dark, y, z)
    for s in (-1, 1): ex([(-3.0, -.72), (-1.7, -.72), (-1.5, -.5), (-1.5, .5), (-1.7, .72), (-3.0, .72)], s * 2.02, s * 2.12, p.grey, .04); ex([(-.2, -.78), (2.0, -.78), (2.0, .78), (-.2, .78)], s * 2.02, s * 2.11, p.grey, .04); [box(-2.8 + k * .36, -2.62 + k * .36, s * 2.10, s * 2.16, -.42, .42, p.black, .02) for k in range(4)]
    ex([(-2.3, 1.38), (1.6, 1.38), (1.2, 1.95), (-1.9, 1.95)], -.62, .62, p.dark, .10); [box(x - .18, x + .18, -.18, .18, 1.85, 2.35, p.steel, .05) for x in (-1.2, .5)]
    for s in (-1, 1): ez([(-2.9, s * .9), (-2.0, s * .9), (-2.0, s * 1.6), (-2.9, s * 1.6)], 1.40, 1.47, p.grey, .02); ez([(.0, s * .95), (2.1, s * .95), (2.1, s * 1.6), (.0, s * 1.6)], 1.40, 1.47, p.grey, .02)
    for s in (-1, 1): bolts([(x, s * 2.13, z) for x in (0.0, 1.8) for z in (-.6, .6)] + [(x, s * 2.18, z) for x in (2.8,) for z in (-.9, 0, .9)], .06, p.steel); [box(x, x + .07, s * 2.0, s * 2.09, -1.0, 1.0, p.black, .01) for x in (-1.36, -.42)]
    bolts([(x, s * 1.3, 1.50) for x in (.2, 1.9) for s in (-1.12, -.85, .85, 1.12)], .05, p.steel); [box(-2.75 + k * .24, -2.62 + k * .24, s * 1.0 - (.0 if s > 0 else .5), s * 1.0 + (.5 if s > 0 else .0), 1.45, 1.50, p.black, .01) for k in range(3) for s in (-1, 1)]
    # One witness port per loaded tube. The port grid also reads in elevation
    # where the three fore-and-aft pairs of noses would otherwise coincide.
    for s in (-1, 1):
        ex(oct_(.89, .565, .13, .90, .02), s*2.09, s*2.145, p.dark, .02)
        for x in (.34, .90, 1.46):
            for z in (-.24, .28):
                rod((x,s*2.13,z), (x,s*2.21,z), .194, .194, p.grey, b=.015, seg=12)
                rod((x,s*2.20,z), (x,s*2.225,z), .133, .133, p.black, b=.006, seg=12)
                rod((x,s*2.22,z), (x,s*2.24,z), .078, .078, p.orange, b=.004, seg=10)
        for z in (-.94,.94):
            ex([(-.27,z-.061),(1.98,z-.061),(2.14,z+.061),(-.11,z+.061)],
               s*2.03, s*2.11, p.dark, .015)
        for x in (.32,1.49):
            box(x, x+.29, s*2.06, s*2.17, -.85, -.70, p.slate, .025)
        # A strap with a recessed buckle, edge rails and shielded wiring.
        ex(oct_(.23,.33,.06,-.9,-.08), s*2.10, s*2.195, p.dark, .025)
        box(-1.045,-.755,s*2.18,s*2.23,-.20,.04,p.grey,.02)
        box(-3.74,-3.55,s*2.07,s*2.14,-.82,.82,p.slate,.022)
        for z in (-.62,.62):
            bolts([(-3.65,s*2.14,z)], .052, p.steel)
        box(.33,1.78,s*1.12,s*1.42,1.455,1.49,p.slate,.012)
        box(.48,1.63,s*1.19,s*1.35,1.48,1.51,p.dark,.012)
        harness([(-3.36,s*.79,1.38),(-3.17,s*.76,1.50),(-1.66,s*.76,1.50),
                 (-1.38,s*.92,1.50),(-1.26,s*1.01,1.39)],.049,p.black)
        for x in (-3.05,-1.89):
            box(x,x+.115,s*.65,s*.87,1.41,1.59,p.grey,.019)
        for y in (.63,1.87):
            for z in (-1.075,0,1.075):
                rod((3.13,s*y,z),(3.205,s*y,z),.069,.069,p.grey,b=.012,seg=6)
    for y in (-1.28, 0, 1.28):
        for z in (-.64, .64):
            ring(3.28,.595,.105,.10,p.dark,y,z)
            ring(3.555,.444,.09,.08,p.rust,y,z)
    # The side card looks at -Y. Keep the small service stencil on +Y only.
    text('SR-6', (-2.30, 2.13, -.57), .24, p.ink)
def optical_glass(name, lens=False):
    """Depth across a convex lens, or a hot filament inside each coolant slot."""
    m = mat(name, (14, 48, 65), .32, .15, glow=.85)
    nt = m.node_tree
    axis = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'], axis.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(axis.outputs['X'], ramp.inputs[0])
    cr = ramp.color_ramp
    cr.interpolation = 'EASE'
    edge = (.004,.032,.050,1)
    mid = (.012,.24,.34,1)
    core = (.43,1.04,1.25,1)
    cr.elements[0].color = edge
    cr.elements[1].color = core if lens else edge
    for pos, col in ([(.50,edge),(.78,mid),(.94,(.08,.72,1,1))] if lens else
                     [(.28,mid),(.50,core),(.72,mid)]):
        cr.elements.new(pos).color = col
    nt.links.new(ramp.outputs[0], nt.nodes['Principled BSDF'].inputs['Emission Color'])
    return m

def focus():
    """Two capacitor drums (two shots), a short coil neck and three claws round an open lens. Reads: claw at the front, twin drums behind."""
    p = pal(); M = __import__('mathutils').Matrix
    bronze = mat('bronze', (131, 85, 57), .47, .46)
    glass = optical_glass('charge')
    for s in (-1, 1):
        y = s * 1.42
        lathe([(-9.0, .7), (-8.8, 1.10), (-8.2, 1.25), (-3.7, 1.25),
               (-3.2, 1.05), (-2.9, .7)], p.dark, y, .15)
        for x in (-7.9, -4.05):
            ring(x, 1.36, .34, .3, bronze, y, .15)
            ring(x, 1.385, .105, .12, p.grey, y, .15)
        for x in (-7.2, -4.7):
            ring(x, 1.29, .13, .1, p.black, y, .15)
        for i in range(5):
            x = -6.79 + i*.42
            ring(x, 1.37, .17, .3, p.slate, y, .15)
            if i < 4:
                cyl(x+.071, x+.349, 1.276, glass, y, .15, b=.012)
        lathe([(-9.5, .3), (-9.4, .48), (-8.8, .6)], bronze, y, .15)
        # Retaining saddle across the crown, with an exposed bank of lights
        # on either shoulder. The strap ends are riveted to the end bells.
        center = 0 if s > 0 else 180
        for lo, hi in ((-48,-34),(43,64)):
            jacket(-7.59, -4.32, 1.42, center+s*lo, center+s*hi, p.dark, y, .15)
            for x in (-7.39,-4.52):
                a = math.radians(center+s*(lo+hi)*.5)
                bolts([(x,y+1.42*math.cos(a),.15+1.42*math.sin(a))], .068, p.steel)
        for x in (-7.65,-4.63):
            jacket(x, x+.36, 1.345, center-s*25, center+s*35, p.slate, y, .15)
        harness([(-4.05,s*2.50,.88),(-3.52,s*2.38,.94),(-3.18,s*1.95,1.02),
                 (-2.81,s*1.36,1.02),(-2.51,s*1.12,.84)], .078, p.black)
        for x, r in ((-8.52,1.23),(-3.54,1.24)):
            ring(x, r, .11, .13, p.grey, y, .15)
    ex([(-8.4, .3), (-7.9, 1.55), (-3.2, 1.75), (-1.2, 1.35), (-1.0, .2), (-2.0, -1.35), (-7.6, -1.35)], -.62, .62, p.grey, .14); ex([(-7.2, 1.55), (-3.4, 1.72), (-3.8, 2.15), (-6.7, 2.05)], -.42, .42, p.dark, .08); [box(-6.4 + k * .55, -6.1 + k * .55, -.46, .46, 2.0, 2.2, p.black, .03) for k in range(4)]
    ey(oct_(1.55, 1.35, .55, 0, .1), -3.0, -1.1, p.grey, .12, .9); ey(oct_(1.62, 1.42, .55, 0, .1), -2.35, -1.95, p.copper, .06)
    cyl(-1.2, 4.0, .88, p.dark, 0, .1)
    for k, x in enumerate((-.45, .55, 1.55, 2.55)):
        r = 1.02 + .055*k
        ring(x, r, .46, .4, bronze, 0, .1)
        ring(x-.12, r+.022, .105, .09, p.copper, 0, .1)
        ring(x+.23, r+.035, .105, .14, p.dark, 0, .1)
    for x in (.05, 1.05, 2.05):
        ring(x, .98, .14, .2, p.steel, 0, .1)
    lathe([(3.1, 1.1), (3.2, 1.45), (3.9, 1.62), (4.3, 1.55), (4.35, 1.15),
           (4.1, .9), (4.05, .1)], p.grey, 0, .1)
    ring(3.82,1.635,.115,.15,p.dark,0,.1)
    tube(4.02,4.52,1.135,.19,p.dark,0,.1)
    ring(4.48,1.085,.115,.15,bronze,0,.1)
    lathe([(4.10,.86),(4.48,.93),(4.84,.89),(5.15,.76),(5.38,.56),
           (5.53,.32),(5.59,.01)], optical_glass('objective', lens=True), 0, .1, smooth=55)
    for k in range(3):
        o = ex([(3.2, 1.25), (4.3, 1.45), (6.2, 1.62), (8.3, .92), (9.3, .34), (9.15, .20), (8.0, .52), (6.2, 1.05), (4.4, .98)], -.34, .34, p.dark, .09); q = ex([(4.7, 1.50), (6.2, 1.63), (7.9, 1.07), (7.95, 1.17), (6.25, 1.80), (4.7, 1.68)], -.20, .20, p.copper, .04); R = M.Translation((0, 0, .1)) @ M.Rotation(2 * math.pi * k / 3 + math.pi, 4, 'X') if False else M.Translation((0, 0, .1)) @ M.Rotation(2 * math.pi * k / 3, 4, 'X'); o.matrix_world = R; q.matrix_world = R; u = ball(9.12, 0, .28, .13, p.hot, 14); u.matrix_world = R
        # Hinge cheeks sit on the same radial plane as each of the three claws.
        for side in (-1, 1):
            wing = ex([(3.55,1.37),(4.42,1.04),(6.16,1.14),(6.52,1.42),
                       (6.14,1.55),(4.56,1.40)], side*.315, side*.395, p.slate, .024)
            wing.matrix_world = R
            for x,z in ((4.54,1.24),(6.09,1.34)):
                pin = rod((x,side*.37,z),(x,side*.44,z),.083,.083,p.steel,b=.013,seg=8)
                pin.matrix_world = R @ pin.matrix_world
    for s in (-1,1):
        ex(oct_(.69,.49,.16,-2.05,.11),s*1.36,s*1.61,p.dark,.035)
        box(-2.55,-1.55,s*1.6,s*1.64,-.18,.10,p.haz,.015)
        for x in (-2.46,-2.22,-1.98,-1.74):
            box(x,x+.115,s*1.60,s*1.665,.22,.425,p.grey,.012)
        bolts([(x,s*1.61,-.255) for x in (-2.56,-1.54)],.05,p.steel)
def lance2():
    """Vanilla's Advanced Laser Lance (its item picture) from above: square barrel with a red slit, ribbed middle, broad rear."""
    p = pal(); ey(oct_(.85, .8, .16), 1.2, 9.4, p.dark, .08); ez([(3.6, -.16), (8.6, -.16), (8.6, .16), (3.6, .16)], .78, .86, p.lred, .03); ey(oct_(.98, .92, .2), 8.5, 9.5, p.grey, .08); ey(oct_(.6, .55, .1), 9.4, 9.62, p.lred, .04); [box(4.0 + k * 1.5, 5.1 + k * 1.5, .5, .8, .74, .92, p.grey, .04) for k in range(3)]; [box(4.0 + k * 1.5, 5.1 + k * 1.5, -.8, -.5, .74, .92, p.black, .04) for k in range(3)]
    ez([(-3.6, -1.15), (1.4, -.95), (2.2, -.85), (2.2, .85), (1.4, .95), (-3.6, 1.15)], -.8, .95, p.grey, .12); [box(-2.3 + k * .75, -1.95 + k * .75, -1.22, 1.22, .3, 1.06, p.lred if k % 2 else p.black, .05) for k in range(5)]; ey(oct_(1.05, .98, .2), 1.7, 2.1, p.red, .05)
    ez([(-9.2, -1.55), (-4.2, -1.75), (-3.2, -1.2), (-3.2, 1.2), (-4.2, 1.75), (-9.2, 1.55)], -.9, 1.1, p.dark, .16); ez([(-8.6, -.75), (-4.4, -.8), (-3.9, -.5), (-3.9, .5), (-4.4, .8), (-8.6, .75)], 1.05, 1.35, p.grey, .09); ez([(-7.7, -.38), (-6.2, -.38), (-6.2, .38), (-7.7, .38)], 1.3, 1.42, p.lred, .05); [box(-5.6 + k * .5, -5.35 + k * .5, -.5, .5, 1.3, 1.42, p.black, .03) for k in range(3)]
    ez([(-8.4, 1.2), (-5.0, 1.2), (-5.3, 2.15), (-8.4, 2.15)], -.6, .6, p.grey, .12); ez([(-7.6, 1.55), (-6.4, 1.55), (-6.4, 1.95), (-7.6, 1.95)], .55, .68, p.lred, .04); box(-8.35, -8.0, -1.6, 1.6, .6, 1.16, p.red, .05)
MODELS = dict(pointdefence=pointdefence, mines=mines, salvo=salvo, focus=focus, lance2=lance2)
