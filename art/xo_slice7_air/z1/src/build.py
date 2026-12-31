"""XZ-1 prototype: a thin half disc, a saucer's rim along the round front edge, no tail."""
from parts import *
from mathutils.bvhtree import BVHTree

R, CY = 6.6, 3.55
def le(x): return CY-math.sqrt(max(R*R-x*x, 0))*.96+.02
TE = [(0, 1.95), (1.15, 2.75), (2.05, 2.75), (3.5, 1.55), (5.6, 2.75), (6.3, 3.35)]
def te(x):
    for (a, p), (b, q) in zip(TE, TE[1:]):
        if x <= b: return p+(q-p)*(x-a)/(b-a)
    return TE[-1][1]
def th(x): k = x/6.3; return .95*(1-k)**1.6+.20
def st(x): y = le(x); return (x, y, te(x)-y, th(x), .06)


def clipped(x, y, w, l, c):
    return [(x+u, y+v) for u, v in ((c-w, -l), (w-c, -l), (w, c-l), (w, l-c),
                                    (w-c, l), (c-w, l), (-w, l-c), (-w, c-l))]


class Skin:
    """Freeze the structure before adding trim so overlapping layers share a datum."""
    def __init__(self):
        self.tree = BVHTree.FromBMesh(PARTS['body'])

    def z(self, x, y, sign=1):
        hit = self.tree.ray_cast((x, y, 2*sign), (0, 0, -sign))[0]
        return hit.z

    def cover(self, pts, mat, h, base=-.018, part='body', both=True, sign=1, cuts=0):
        bm = flat(pts, base, h)
        bev(bm, min(.009, (h-base)*.35))
        if cuts:
            bmesh.ops.triangulate(bm, faces=bm.faces)
            for _ in range(cuts):
                edges = [e for e in bm.edges if e.calc_length() > .15]
                bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
                bmesh.ops.triangulate(bm, faces=bm.faces)
        for v in bm.verts:
            x, y, d = v.co
            v.co.z = self.z(x, y, sign) + sign*d
        add(part, fix(bm), mat, 0, both=both)

    def studs(self, points, h, r=.032):
        bolts('body', [(x, y, self.z(x, y)+h) for x, y in points],
              (0, 0, 1), r, .014, 'gun', True)


def hinges(X, a, b):
    # Set the seal inside the hinge gap. Its axis follows the actual straight
    # edges between loft stations, including where the trailing edge sweeps back.
    stations = [a]+[x for x in X if a < x < b]+[b]
    ys = [(x, le(x)+.807*(te(x)-le(x))) for x in stations]
    zs = [(x, .06+th(x)*ip(UP, .807)) for x in stations]
    # Inset the end beside each nozzle so the seal stays inside the flap outline.
    seal = stations[:-1]+[b-.035] if a < 1 else stations
    add('body', loft([[(x, ip(ys, x)+d, z) for d, z in
                       ((-.08, .04), (.08, .04), (.08, ip(zs, x)-.052), (-.08, ip(zs, x)-.052))]
                      for x in seal]), 'dark', 0, both=True)
    for x in (a+.21, b-.21):
        def point(u):
            return (u, ip(ys, u), ip(zs, u)-.004)
        for length, radius, mat in ((.24, .038, 'gun'), (.123, .049, 'steel')):
            add('body', cyl(point(x-length/2), point(x+length/2),
                            radius, n=8), mat, .005, both=True)


def rim_mounts(s, nodes):
    # Each light has a short tapered saddle bridging the metal rim and the foil.
    for i, (p, angle) in enumerate(nodes):
        tangent = V((math.cos(angle), math.sin(angle), 0))
        inward = V((-math.sin(angle), math.cos(angle), 0))
        def at(u, v):
            x, y, _ = p+u*tangent+v*inward
            return x, y, s.z(x, y)
        rows = []
        for v, w in ((.10, .19), (.29, .19), (.46, .14), (.56, .14), (.60, .10)):
            # Keep the bridge straight across the step at the inner edge of the rim.
            z = max(.22, at(0, v)[2], at(-w, v)[2], at(w, v)[2])
            rows.append([(*at(u, v)[:2], z+d) for u, d in
                         ((-w, -.14), (w, -.14), (w, .005), (w-.033, .038),
                          (.033-w, .038), (-w, .005))])
        add('body', loft(rows), 'steel', .009, both=True)
        seat = (rows[2][3][2]+rows[3][3][2])*.5
        bolts('body', [(*at(u, .51)[:2], seat) for u in (-.066, .066)],
              (0, 0, 1), .031, .018, 'gun', True)
        if i == 2:
            # A single outer skin break runs down to the elevon split.
            start = at(0, .54)[:2]
            corner = (3.50, .025)
            path = line(start, corner, 8)[:-1]+line(corner, (3.50, .855), 9)
            tube('body', [(x, y, s.z(x, y)-.006) for x, y in path], .017, 'steel', 6, True)


def service_panels(s):
    # Lower doors follow the sloping belly, especially at the nose and gear bays.
    for part, x, y, w, l in (('mv_bay', 0, -.9, .28, .9),
                             ('mv_gear', 1.55, .5, .25, .7),
                             ('mv_gear', 0, -2.3, .18, .45)):
        s.cover(clipped(x, y, w, l, .064), 'hull2', .023, -.04,
                part=part, both=x > 0, sign=-1, cuts=3)

    # Back the shoulders of the canopy with a constant-width sill.
    rails = [(-2.70, .16), (-2.45, .30), (-1.95, .43), (-1.35, .47),
             (-.7, .42), (-.21, .29), (.05, .19), (.35, .085)]
    rows = []
    for y, x in rails:
        z = s.z(x, y) if y < -.21 else .70-.13*y
        rows.append([(x+u, y, z+d) for u, d in
                     ((-.05, -.13), (.105, -.13), (.105, .005), (.044, .055), (-.05, .055))])
    add('body', loft(rows), 'dark', .012, both=True)
    # Close the junction between the curved glazing and the faceted spine.
    pod('mv_canopy', [(-.275, .313, .67, 1.014), (-.145, .293, .67, .989),
                      (-.105, .27, .67, .947)], 'dark', w=.009, seg=1, wt=.47)

    # Service doors over the two hardpoints. The long bevel points towards
    # the rim, the short one follows the inner elevon.
    for d, h, mat in ((0, .014, 'dark'), (.032, .039, 'hull2')):
        s.cover([(2.29+d, -.95+d), (2.68-d, -.95+d), (3.17-d, -.55+d),
                 (3.17-d, .04-d), (3.03-d, .18-d), (2.42+d, .18-d),
                 (2.29+d, .05-d)], mat, h, cuts=2)
    s.studs([(2.39, -.84), (3.06, -.48), (3.015, .062), (2.445, .062)], .039)
    s.cover(clipped(2.73, -.016, .135, .048, .02), 'dark', .046, .022)
    s.cover(clipped(2.73, -.016, .084, .023, .01), 'steel', .058, .038)

    # Duct lips, louvred heat exchangers and stepped exhaust collars.
    s.cover(clipped(1.55, -1.006, .256, .05, .03), 'steel', .022)
    s.cover(clipped(1.55, .23, .216, .49, .063), 'dark', .018)
    for i in range(5):
        y = -.145 + .18*i
        s.cover(clipped(1.55, y, .181, .055, .025), 'steel', .051, .009)
    for y in (-.81, 1.10, 1.87):
        s.cover(clipped(1.55, y, .24, .016, .01), 'steel', .009)
    # Split heat shield continues off the sloped fairing onto the nozzle box.
    for dx in (-.15, 0, .15):
        rows = []
        for y, w, z in ((2.13, .059, .465), (2.52, .069, .395), (2.71, .069, .328)):
            rows.append([(1.55+dx+u, y, z+d) for u, d in
                         ((-w, -.085), (w, -.085), (w, -.012), (w-.012, 0),
                          (.012-w, 0), (-w, -.012))])
        add('body', loft(rows), 'steel', .006, both=True)


def build():
    X = [0, .5, 1.15, 1.6, 2.05, 2.75, 3.5, 4.2, 4.9, 5.6, 6.0, 6.3]
    add('body', wing([(-x, *st(x)[1:]) for x in X[:0:-1]]+[st(x) for x in X], 0, .80), 'hull', .008)
    for a, b in ((.06, 1.10), (2.12, 3.42), (3.58, 5.55)):
        add('mv_flap', wing([st(x) for x in [a]+[x for x in X if a < x < b]+[b]], .815, 1), 'hull2', .006, 1, True)
        hinges(X, a, b)
    add('body', wing([st(x) for x in (1.2, 1.6, 2.0)], .80, 1.0), 'dark', .008, 1, True)
    # the rim: captured ring segment with nodes of light
    n = 34; A = [math.radians(-73+146*i/n) for i in range(n+1)]; rim = [(R*math.sin(a), CY-R*.96*math.cos(a)+.02, .06) for a in A]
    bm = new(); rows = []
    for i, p in enumerate(rim):
        d = V((math.sin(A[i]), -math.cos(A[i]), 0)); rows.append([bm.verts.new(V(p)+d*a+V((0, 0, b))) for a, b in ((-.34, .15), (.02, .17), (.20, .05), (.20, -.07), (.02, -.17), (-.34, -.15))])
    for a, b in zip(rows, rows[1:]):
        for k in range(6): bm.faces.new((a[k], a[(k+1) % 6], b[(k+1) % 6], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); add('body', fix(bm), 'alien', .012)
    nodes = []
    for i in range(3, n-2, 4):
        if abs(i-n/2) < 2: continue
        p = V(rim[i]); m = frame(p, (math.cos(A[i]), math.sin(A[i]), 0), (0, 0, 1))
        if p.x > 0: nodes.append((p, A[i]))
        for s in (1, -1): add('body', move(box(-.26, .26, .145, .195, -.10, .08) if s > 0 else box(-.26, .26, -.195, -.145, -.10, .08), M(m)), 'glow', .012)
        add('body', move(box(-.36, .36, -.21, .21, -.16, .02), M(m)), 'dark', .02)
    # centre: cockpit out in front, two flush intakes, two slot nozzles
    pod('body', [(-3.45, .22, -.20, .16), (-2.9, .52, -.36, .42), (-1.8, .78, -.46, .60), (0, .84, -.46, .72), (1.6, .50, -.30, .52), (2.1, .22, -.14, .30)], w=.03, wt=.45); pod('body', [(-3.72, .10, -.11, .05), (-3.4, .235, -.205, .165)], 'dark', w=.01)
    canopy([(-2.75, .12, .05, .42), (-2.45, .30, .26, .46), (-1.95, .43, .46, .54), (-1.35, .47, .56, .60), (-.7, .42, .48, .66), (-.15, .26, .26, .70)], (2, 4))
    pod('body', [(-.22, .27, .62, .97), (.05, .24, .62, .93), (.55, .12, .60, .76)], w=.02, seg=1)
    duct(1.55, [(-1.1, .46, .20, .74), (-.4, .50, .16, .78), (1.2, .46, .10, .64), (2.55, .40, .0, .36)], .9, .06, True, rake=1.0); add('body', box(1.22, 1.88, 2.55, 2.86, .02, .30), 'gun', .03, 1, True); add('body', box(1.29, 1.81, 2.84, 2.875, .07, .25), 'glow', .01, 1, True)
    skin = Skin()
    rim_mounts(skin, nodes)
    service_panels(skin)
    louvres(0, .35, .70, .20, 4, slope=-.02)
    cannon(-2.45, -4.6, -.42, False, 3.9); add('body', box(-2.53, -2.37, -1.1, .2, -.30, -.05), 'dark', .015); missile(2.45, -2.9, -.52, False); add('body', box(2.40, 2.50, -2.0, -.8, -.44, -.05), 'dark', .01)
    def marks(k):
        k.roundel(.46, k.top(-4.35, .55)); k.text('01', .72, k.top(4.35, .55)); k.roundel(.42, k.low(4.4, .55)); k.text('01', .66, k.low(-4.4, .55)); k.text('XZ-1', .30, k.top(0, 1.25))
        for s in (1, -1): k.hazard(.16, .8, 5, k.top(s*5.55, 1.6, 52*s))
    return done(marks)
