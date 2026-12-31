"""XF-27 LANCER, torpedo carrier: a long spine with four torpedoes in two cradles. merlin/src/build.py uses the same body."""
from parts import *


def clipped(w, l, c):
    return [(-w+c, -l), (w-c, -l), (w, -l+c), (w, l-c),
            (w-c, l), (-w+c, l), (-w, l-c), (-w, -l+c)]


def spine():
    P = [(-7.55, .20, -.18, .10), (-6.7, .36, -.32, .24), (-5.2, .58, -.50, .44), (-3.2, .70, -.58, .62), (0, .72, -.52, .74), (3.5, .66, -.40, .70), (6.0, .50, -.24, .66), (6.75, .46, -.18, .62)]
    pod('body', P); pod('body', [(-7.95, .10, -.12, .02), (-7.75, .15, -.165, .06), (-7.5, .215, -.195, .115)], 'dark', w=.01)
    add('body', box(-.16, .16, -6.3, -5.7, -.70, -.36), 'dark', .04, 2); add('body', box(-.11, .11, -6.33, -6.2, -.64, -.48), 'glow', .01); pitot(.22, -6.9, .16)
    canopy([(-5.75, .14, .05, .38), (-5.45, .30, .24, .42), (-4.95, .42, .46, .47), (-4.35, .47, .60, .53), (-3.75, .46, .60, .58), (-3.25, .42, .52, .61)], (2, 4, 5))
    for s in (1, -1): add('body', loft([[(s*.30, -5.5, .34), (s*.55, -5.4, .30), (s*.70, -4.9, .22), (s*.78, -3.0, .34), (s*.52, -2.8, .72), (s*.40, -3.0, .74), (s*.46, -4.6, .60)], [(s*.24, -5.5, .24), (s*.49, -5.4, .18), (s*.64, -4.9, .08), (s*.72, -3.0, .18), (s*.46, -2.8, .56), (s*.34, -3.0, .58), (s*.40, -4.6, .46)]]), 'hull2', .02)
    pod('body', [(-3.22, .40, .56, 1.13), (-2.9, .30, .58, 1.12), (-2.5, .12, .60, .85)], 'hull', w=.02, seg=1)
    # the ridge: one big engine on the back
    duct(0, [(-2.05, .56, .60, 1.58), (-1.4, .64, .50, 1.66), (1.5, .66, .30, 1.56), (4.8, .60, .10, 1.24), (6.6, .54, -.08, .98), (6.95, .50, -.04, .94)], 1.5, .10, rake=.35); nozzle(0, 7.1, .45, .44)
    # Carry the fan to the duct bulkhead and seat the covers on the two roof slopes.
    add('body', cyl((0, -.72, 1.09), (0, -.50, 1.09), .31, n=16), 'dark')
    for y, z, slope in ((.4, 1.598, -.10/2.9), (1.5, 1.56, -.066)):
        m = frame((0, y, z), (1, 0, 0), (0, 1, slope))
        add('body', poly(clipped(.292, .444, .080), -.036, .017, m), 'dark', .006)
        add('body', poly(clipped(.264, .416, .068), .008, .041, m), 'hull2', .009)
        add('body', move(box(-.102, .102, -.287, -.224, .035, .055), m), 'dark', .005)
        bolts('body', [m @ V((.195, b, .041)) for b in (-.32, .32)], (0, -slope, 1), .032, both=True)
    louvres(0, 3.35, 1.42, .22, 5, slope=-.018)
    for s in (1, -1): panel(s*.24, -.2, -.545, .21, 1.6, part='mv_bay', n=-1)
    panel(0, -4.1, -.57, .22, .7, part='mv_gear', n=-1)
def cradle(y0, y1, x, z=.10): add('body', loft([[(.45, y0+.25, z-.13), (.45, y1, z-.13), (.45, y1, z+.24), (.45, y0+.25, z+.24)], [(x, y0+.55, z-.13), (x, y1-.15, z-.13), (x, y1-.15, z+.06), (x, y0+.55, z+.06)]]), 'dark', .02, 1, True)
def saddle(x, y, z, r): add('body', cross([(x-r*.9, z+.02), (x+r*.9, z+.02), (x+r*.55, z+r*1.35), (x-r*.55, z+r*1.35)], y-.16, y+.16), 'steel', .015, 1, True)
def tip(x, y, c, z): add('body', loft([[(k, y-.05, z-.06), (k, y+.20, z+.12), (k, y+c-.15, z+.10), (k, y+c+.10, z), (k, y+c-.15, z-.14), (k, y+.20, z-.14)] for k in (x-.01, x+.09)]), 'dark', .02, 1, True)
def rack(X, Y, z=-.40, r=.38, h=.10):          # steel saddles between a beam (or wing) at height h and the torpedoes
    for x in X:
        for y in Y: add('body', cross([(x-r*.9, z+.02), (x+r*.9, z+.02), (x+r*.55, h), (x-r*.55, h)], y-.17, y+.17), 'steel', .015, 1, True)
def release_covers(y0):
    # Split the tapered beam skin at the gap between the two ejectors.
    slope = -.18 / (2.98-.45)
    m = frame((.45, y0, .34), (1, 0, slope), (0, 1, 0))
    for outline in (
        [(.33,.40), (1.41,.532), (1.55,.65), (1.55,1.05), (1.42,1.135), (.33,1.20)],
        [(1.62,.56), (2.32,.64), (2.43,.73), (2.43,1.01), (2.34,1.08), (1.62,1.12)]):
        add('body', poly(outline, -.016, .054, m, .97), 'hull2', .014, both=True)
    for x, y, length in ((1.05,.81,.252), (2.17,.86,.169)):
        base = m @ M.Translation((x, y, .054))
        add('body', poly(clipped(.138, length, .055), -.014, .016, base), 'gun', .006, both=True)
        # A tapered lever on a transverse pin above the release slot.
        lever = [(-.054,-length+.03), (.054,-length+.03), (.084,length-.06), (-.084,length-.06)]
        add('body', poly(lever, .008, .053, base), 'steel', .009, both=True)
        pin = base @ M.Translation((0, length-.078, .046))
        add('body', cyl(pin @ V((-.17,0,0)), pin @ V((.17,0,0)), .045, n=10), 'dark', .006, both=True)
    bolts('body', [m @ V((x, y, .054)) for x,y in ((.46,.53),(.46,1.08),(1.77,.69),(1.77,1.0))],
          (-slope, 0, 1), .046, .021, 'gun', True)


def store(x, nose):
    length, r, z = 10.6, .38, -.40
    torpedo(x, nose, z, length, r)
    # Return the open rims of the shared torpedo to the hull, including the
    # annular step behind its warhead. Match the original 20-sided sections.
    def rim(profile):
        add('loads', lathe(profile, (x,nose,z), (0,1,0), 20), 'steel', 0, both=True)
    rim([(r,1.50), (r*1.07,1.50)])
    for a in (.42*length, .60*length):
        rim([(.36,a-.016), (r*1.05,a)])
        rim([(r*1.05,a+.10), (.36,a+.116)])
    # Flush arming hatch and a short spine running into the collar.
    m = M.Translation((x, nose+.96, z+r))
    add('loads', poly(clipped(.128,.32,.073), -.052,.017,m), 'dark', .009, both=True)
    add('loads', poly(clipped(.086,.202,.042), .010,.032,m), 'steel', .006, both=True)
    add('loads', cyl((x,nose+.84,z+r+.023), (x,nose+.84,z+r+.045), .055, n=8), 'gun', .004, both=True)
    add('loads', move(box(-.056,.056,.29,.57,-.03,.024), m), 'steel', .008, both=True)


def trim():
    # Forward avionics lid follows the narrow flat on top of the nose.
    m = frame((0,-6.20,.307), (1,0,0), (0,1,.20/1.5))
    outline = [(-.092,-.355), (.092,-.355), (.188,.234), (.126,.303), (-.126,.303), (-.188,.234)]
    add('body', poly(outline,-.018,.012,m), 'steel', .004)
    add('body', poly(outline,.006,.026,m,.82), 'hull2', .005)
    add('body', move(box(-.073,.073,.135,.194,.019,.036),m), 'gun', .004)
    # Reinforce the canopy sill from the forward bow to the rear hinge.
    tube('mv_canopy', [(.416,-5.00,.47),(.482,-4.35,.55),(.476,-3.75,.60),(.44,-3.24,.63)],
         .055, 'steel', 8, True)
    add('mv_canopy', cyl((.47,-3.61,.62),(.443,-3.29,.644),.073,n=10), 'dark', .009, both=True)
    # Exhaust shroud. Keep clear of the fin roots and leave the centre quiet.
    m = frame((0,5.63,1.24-.83*.26/1.8), (1,0,0), (0,1,-.26/1.8))
    pts = [(-.246,-.72),(.246,-.72),(.286,-.58),(.218,.70),(.15,.80),(-.15,.80),(-.218,.70),(-.286,-.58)]
    add('body', poly(pts,-.025,.016,m), 'dark', .006)
    add('body', poly(pts,.004,.046,m,.91), 'hull2', .009)
    for i in range(3):
        y = .22+i*.133
        add('body', move(box(-.147,.147,y,y+.070,.037,.067),m), 'gun', .007)
    bolts('body', [m @ V((.166,-.49,.046))], (0,.145,1), .038, .017, 'steel', True)


def wing_details():
    # The upper wing skin is planar between 18 and 62 percent chord.
    m = frame((.55, 0, .34+.55*.30), (1, 0, (-.18-.55*.14)/3.6), (0,1,0))
    pts = [(.24,2.85), (1.58,3.34), (1.79,3.56), (1.79,3.98),
           (1.63,4.10), (.36,3.93), (.24,3.79)]
    add('body', poly(pts, -.022, .014, m), 'dark', .006, both=True)
    add('body', poly(pts, .004, .052, m, .92), 'hull2', .012, both=True)
    for i in range(4):
        x = .48 + i*.145
        add('body', move(box(x, x+.079, 3.17+i*.055, 3.72+i*.018, .043, .085), m), 'gun', .012, both=True)
    bolts('body', [m @ V((x,y,.052)) for x,y in ((1.53,3.53),(1.53,3.93),(.41,3.79))],
          (.071,0,1), .039, .017, 'steel', True)
    for x in (1.02, 2.44, 3.78):
        f = (x-.55)/3.6
        y = 2.1+1.45*f + .726*(3.1-1.35*f)
        z = .34-.18*f + (.30-.14*f)*ip(UP,.726)
        # A low knuckle spans the daylight at the flap hinge.
        p = frame((x,y,z), (1,.133,-.066), (0,1,-.12))
        add('body', poly(clipped(.09,.185,.049), -.056,.035,p), 'steel', .009, both=True)
        add('body', cyl(p @ V((-.127,0,.026)), p @ V((.127,0,.026)), .047, n=10), 'dark', .005, both=True)


def defence():
    turret((0, 2.55, 1.50), 1, .40)
    # Paired barrel sleeves, sight housing and armoured cheeks.
    add('loads', cyl((.13,2.30,1.765), (.13,1.92,1.80), .088,.077,10), 'steel', .008, both=True)
    # Leave the sight's bright top face visible over the housing.
    add('loads', box(-.104,.104,2.175,2.43,1.795,1.909), 'gun', .018)
    add('loads', flat([(.20,2.29),(.34,2.34),(.416,2.48),(.375,2.73),(.23,2.80),(.17,2.61)],
                      1.607,1.834,.79), 'steel', .019, both=True)
    add('loads', cyl((0,2.58,1.906),(0,2.58,1.978),.184,n=10), 'dark', .009)
    add('loads', cyl((0,2.58,1.964),(0,2.58,1.993),.143,n=10), 'hull', .006)


def lancer():
    spine(); surf([(.55, 2.1, 3.1, .30, .34), (4.15, 3.55, 1.75, .16, .16)], lead='alien'); tip(4.15, 3.55, 1.75, .16)
    fin((.34, .72), 40, [(0, 5.0, 1.75, .15), (1.75, 6.15, .95, .09)])
    cradle(-3.0, -1.7, 2.98); cradle(.6, 1.9, 2.98); rack((1.50, 2.62), (-2.2, 1.35))
    for y in (-3.0, .6): release_covers(y)
    store(1.50, -5.7); store(2.62, -4.6)
    loads = PARTS['loads']
    bmesh.ops.remove_doubles(loads, verts=loads.verts[:], dist=.00001)
    trim(); wing_details(); defence()
def marks(k):
    k.roundel(.42, k.top(-3.2, 4.2)); k.text('27', .68, k.top(3.2, 4.2)); k.roundel(.32, k.low(3.6, 4.3)); k.text('27', .5, k.low(-3.6, 4.3))
    for s in (1, -1): k.text('XF-27', .34, k.side(s*.74, -1.2, .02)); k.hazard(.14, .8, 5, k.top(s*4.02, 4.3, 90))
    k.hazard(.16, .8, 5, k.topz(0, -1.62, 1.5))
def build(): lancer(); return done(marks)
