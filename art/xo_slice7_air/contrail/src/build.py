"""XF-44 CONTRAIL: wings swept forward from the tail, captured panels along every edge, one glowing spine."""
from parts import *


def skin(surface, outline, height, mat, bevel=.008, base=-.025, part='body'):
    """Seat a thin, mirrored plate on an inclined facet. Heights are vertical."""
    rim = [V(surface(*point)) for point in outline]
    add(part, loft([[p+V((0, 0, h)) for p in rim] for h in (base, height)]),
        mat, bevel, 1, True)


def clipped(x0, x1, y0, y1, dx, dy):
    return [(x0+dx, y0), (x1-dx, y0), (x1, y0+dy), (x1, y1-dy),
            (x1-dx, y1), (x0+dx, y1), (x0, y1-dy), (x0, y0+dy)]


def shoulder_panels(stations):
    # Work in fractions of the sloping facet between the roof and the chine.
    def shoulder(u, y):
        w, bottom, top = [ip([(s[0], s[i]) for s in stations], y) for i in (1, 2, 3)]
        return (w*(.40+.60*u), y, top-.42*(top-bottom)*u)

    def cover(u0, u1, y0, y1, mat):
        skin(shoulder, clipped(u0, u1, y0, y1, .10, .15), .024, 'dark')
        skin(shoulder, clipped(u0+.032, u1-.032, y0+.038, y1-.038, .09, .14),
             .060, mat, .014, .005)
        for u in (u0+.112, u1-.112):
            points = [V(shoulder(u, y))+V((0, 0, .057)) for y in (y0+.20, y1-.20)]
            bolts('body', points, (.6, 0, .8), .033, .018, 'gun', True)

    # Avionics doors, then a bank of aft-facing heat extractors over each intake.
    cover(.095, .79, -1.43, .14, 'hull')
    skin(shoulder, clipped(.25, .53, -.27, -.14, .035, .03), .074, 'dark', .006, .038)
    skin(shoulder, clipped(.065, .775, .57, 2.46, .10, .16), .045, 'hull2', .015)
    skin(shoulder, clipped(.132, .708, .68, 2.33, .07, .12), .060, 'gun', .009, .018)
    for i in range(6):
        y = .77+i*.252
        # The exposed trailing edge lifts off the dark bed.
        def blade(u, v):
            x, _, z = shoulder(u, v)
            return x, v, z+.48*(v-y)
        skin(blade, [(.144, y), (.696, y+.045), (.696, y+.15), (.144, y+.105)],
             .075, 'steel', .009, -.025)

    # Inboard service covers between the fins and the spine.
    skin(shoulder, clipped(.016, .332, 2.99, 4.49, .067, .14), .021, 'dark')
    skin(shoulder, clipped(.046, .302, 3.03, 4.45, .05, .13), .047, 'hull2', .010)
    for y in (3.28, 4.10):
        skin(shoulder, clipped(.085, .263, y, y+.107, .026, .022), .063, 'steel', .006)

    # Radome joint wraps around the upper facets, clear of the nose tip.
    def seam(y):
        w, bottom, top = [ip([(s[0], s[i]) for s in stations], y) for i in (1, 2, 3)]
        return [(x*w, y, top-(top-bottom)*f) for x, f in
                ((-.96, .392), (-.4, 0), (.4, 0), (.96, .392))]
    tube('body', seam(-5.27), .014, 'steel')


def canard_details(S):
    a, b = S
    def deck(x, y):
        k = (x-a[0])/(b[0]-a[0])
        _, front, chord, t, z = [v+(w-v)*k for v, w in zip(a, b)]
        return x, y, z+t*ip(UP, (y-front)/chord)

    add('body', wing([(x, y, c, t*.68, z) for x, y, c, t, z in S], .075, .14),
        'dark', 0, 1, True)
    # Scribe a swept break and seat a capped pivot on the flat of the foil.
    tube('body', [deck(.82, -2.40), deck(1.13, -2.40), deck(2.28, -2.27)],
         .013, 'steel', both=True)
    center = V(deck(1.04, -2.77))
    for r, h, mat in ((.147, .021, 'dark'), (.116, .044, 'hull2'), (.048, .057, 'steel')):
        skin(deck, [(center.x+x, center.y+y) for x, y in ring(10, r)], h, mat, .006)


def wing_details(W):
    def point(x, u):
        a, b = W[:2] if x < W[1][0] else W[1:]
        k = (x-a[0])/(b[0]-a[0])
        _, y, c, t, z = [v+(w-v)*k for v, w in zip(a, b)]
        return (x, y+u*c, z+ip(UP, u)*t)

    # A recessed spar backs the narrow leading-edge joint.
    add('body', wing([(x, y, c, t*.70, z) for x, y, c, t, z in W], .075, .14),
        'dark', 0, 1, True)
    # Hinge saddles bridge the clearance left around each independent flap.
    for x in (1.81, 3.00, 3.64, 4.82, 5.79):
        skin(point, clipped(x-.093, x+.093, .669, .808, .038, .026), .033, 'hull2')
        skin(point, [(x-.102, .711), (x+.102, .711), (x+.102, .744), (x-.102, .744)],
             .051, 'steel', .008, -.012)

    # Flush capture panel in a narrow rebate, retained at the two ends.
    skin(point, clipped(3.55, 5.25, .221, .579, .06, .048), .013, 'dark', .005)
    skin(point, clipped(3.60, 5.20, .24, .56, .055, .045), .036, 'alien')
    for x in (3.61, 5.19):
        skin(point, clipped(x-.062, x+.062, .335, .465, .022, .021), .057, 'steel')
        bolts('body', [V(point(x, .40))+V((0, 0, .056))], (0, 0, 1), .035, .012, 'gun', True)


def build():
    P = [(-6.2, .16, -.16, .06), (-5.4, .36, -.32, .22), (-4.0, .60, -.48, .42), (-2.2, .82, -.56, .60), (.4, 1.16, -.60, .66), (2.8, 1.30, -.54, .62), (4.6, 1.16, -.40, .52), (5.3, 1.04, -.32, .46)]
    pod('body', P, wb=.55, wt=.40, z1=.42, z2=.58); pod('body', [(-6.7, .06, -.09, -.01), (-6.45, .10, -.12, .03), (-6.15, .175, -.175, .075)], 'alien', w=.01)
    C = [(-4.75, .12, .05, .32), (-4.45, .28, .24, .36), (-3.9, .42, .46, .42), (-3.2, .48, .62, .48), (-2.5, .46, .62, .55), (-1.9, .38, .54, .60)]
    canopy(C, (2, 5))
    # Close the sill down to the sloping nose under the side rails.
    add('body', loft([oct8(0, y, w+.04, z-.23, z+.012, .72, .87, .28, .75)
                      for y, w, _, z in C]), 'hull2', .012)
    shoulder_panels(P)
    # spine: raised captured ridge with one line of light from the cockpit to the tail
    ridge = [(-1.98, .42, .50, 1.16), (-.6, .36, .55, 1.06), (2.6, .30, .55, .92), (5.7, .16, .36, .62)]
    add('body', loft([oct8(0, y, w, b, t, .9, .62, .3, .6) for y, w, b, t in ridge]), 'alien', .025, 2)
    add('body', loft([[(-.085+k, y, z), (.085-k, y, z), (.085-k, y, z+.06), (-.085+k, y, z+.06)] for y, z, k in ((-1.7, 1.125, 0), (-.6, 1.035, 0), (2.6, .895, 0), (5.72, .60, .04))]), 'glow', 0)
    for i in range(7):
        y = -1.2+i*.95
        w, z = [ip([(s[0], s[j]) for s in ridge], y) for j in (1, 3)]
        add('body', box(.093, w*.76, y-.053, y+.053, z-.12, z+.021), 'steel', .012, 1, True)
    # flank intakes under the shoulders, twin nozzles side by side
    for S in ([(-1.55, .34, -.58, .10), (-.6, .42, -.62, .16), (1.6, .40, -.52, .20), (3.2, .22, -.34, .14)],): duct(1.12, S, 1.1, .07, True, rake=-.45)
    for x in (.56,): nozzle(x, 5.35, .07, .42, True)
    # wings: root at the tail, tips beside the cockpit
    W = [(1.10, 1.35, 3.55, .30, .16), (3.3, -.65, 2.55, .22, .10), (6.25, -3.35, 1.15, .13, .02)]
    surf(W[:2], lead='alien', w=.008); surf(W[1:], lead='alien', w=.008)
    add('body', loft([[(x, -3.95, -.02), (x, -3.35, .11), (x, -2.25, .10), (x, -1.95, .02), (x, -2.25, -.07), (x, -3.35, -.07)] for x in (6.24, 6.34)]), 'alien', .02, 1, True); add('body', box(6.33, 6.38, -3.2, -2.5, -.015, .055), 'glow', .008, 1, True)
    foreplanes = [(.62, -3.45, 1.35, .13, .16), (2.35, -2.75, .65, .07, .34)]
    surf(foreplanes, flap=None, hinge=1, lead='alien')
    canard_details(foreplanes)
    fin((.95, .42), 28, [(0, 3.15, 2.1, .16), (1.75, 4.55, 1.0, .09)])
    # Carry the canted fin roots down into the engine shoulders.
    pod('body', [(2.74, .055, .21, .39), (3.22, .174, .16, .51),
                 (4.60, .166, .08, .50), (5.23, .097, .05, .451)],
        'hull2', x=.946, both=True, w=.017)
    wing_details(W)
    panel(0, -.6, -.575, .30, 1.5, part='mv_bay', n=-1); panel(0, -3.1, -.525, .22, .65, part='mv_gear', n=-1); panel(.62, 2.6, -.545, .24, .8, True, part='mv_gear', n=-1)
    # loads: one gun under the nose, two at the wing roots, one missile on the belly
    cannon(0, -6.9, -.62, False, 4.2, .95); cannon(1.95, -4.7, -.30, True, 4.4); add('body', box(1.86, 2.04, .2, 1.2, -.22, .12), 'dark', .015, 1, True); missile(0, 1.0, -.80, False); add('body', box(-.05, .05, 1.8, 3.0, -.74, -.52), 'dark', .01)
    # Magazine lids along the flat crown of the outboard gun pods.
    for y in (-1.36, -.24):
        add('loads', box(1.75, 2.15, y-.046, y+.046, -.125, -.003), 'steel', .012, 1, True)
    def lid(x, y): return (x, y, -.027)
    skin(lid, clipped(1.82, 2.08, -1.22, -.39, .05, .08), .023, 'dark', part='loads')
    skin(lid, clipped(1.846, 2.054, -1.18, -.43, .04, .07), .047, 'hull2', part='loads')
    def marks(k):
        k.roundel(.44, k.top(-2.45, 1.18)); k.text('44', .66, k.top(2.45, 1.18)); k.roundel(.40, k.low(3.0, .72)); k.text('44', .58, k.low(-3.0, .72))
        for s in (1, -1): k.text('XF-44', .26, k.T((s*.78, -2.35, .0))@frame((0, 0, 0), (-s*.12*0, s, 0), (0, 0, 1))); k.hazard(.13, .6, 4, k.top(s*5.85, -2.62, 42*s))
    return done(marks)
