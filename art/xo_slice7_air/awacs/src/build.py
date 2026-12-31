"""XE-19 AWACS: a fat body with two propellers and a flat radar disc on a pylon, wide butterfly tail."""
from parts import *
D = (0, 2.05, 3.05)

def cover(center, u, v, w, l, both=True, mat='hull2'):
    """Clipped inspection lid, with a narrow gasket and four captive fasteners."""
    m = frame(center, u, v)
    def outline(a, b):
        c = min(a, b)*.33
        return [(-a+c,-b), (a-c,-b), (a,-b+c), (a,b-c),
                (a-c,b), (-a+c,b), (-a,b-c), (-a,-b+c)]
    add('body', poly(outline(w, l), -.035, .012, m), 'dark', .005, both=both)
    add('body', poly(outline(w-.032, l-.032), .005, .044, m), mat, .012, both=both)
    bolts('body', [m @ V((sx*(w-.094), sy*(l-.094), .044))
                   for sx in (-1, 1) for sy in (-1, 1)], m.col[2].xyz, .032, .014, both=both)

def wing_detail(W):
    # Follow the upper foil through the change of slope at 62% chord.
    def skin(x, u, lift=0):
        a, b = W[:2] if x < W[1][0] else W[1:]
        f = (x-a[0])/(b[0]-a[0])
        _, y, c, t, z = [p+(q-p)*f for p, q in zip(a, b)]
        return (x, y+c*u, z+t*ip(UP, u)+lift)
    def strip(x, width, fractions, h, mat):
        sections = [[skin(x+dx, u, dz) for dx, dz in
                     ((-width,-.06), (width,-.06), (width,h), (-width,h))]
                    for u in fractions]
        add('body', loft(sections), mat, min(.008, width*.3), both=True)
    for x in (2.12, 4.55, 6.65, 8.82):
        strip(x, .014, (.115, .18, .62, .715), .006, 'steel')
    for x in (1.55, 2.64, 4.56, 6.28, 7.03, 8.84):
        strip(x, .067, (.615, .72, .81), .039, 'hull2')
        add('body', cyl(skin(x-.092,.728,.024), skin(x+.092,.728,.024),
                        .043, n=8), 'steel', .004, both=True)
    # Leave the outboard panels clear for the number, roundel and hazard bands.
    cover(skin(5.47, .395), (1, 0, .017), (0, 1, 0), .54, .34)
    x, y, z = skin(5.47, .45, .044)
    add('body', box(x-.147,x+.147,y-.047,y+.047,z-.013,z+.014), 'dark', .009, both=True)
    add('body', box(x-.095,x+.095,y-.019,y+.019,z,z+.025), 'steel', .007, both=True)

def tail_hinges():
    # The upper surface of the butterfly tail is the negative side of finmap.
    m = finmap((.30,.95), 50)
    def point(h, u, lift):
        f = h/3.9
        return m(h, 5+1.45*f+u*(2.45-1.15*f), (.30-.15*f)*ip(LO,u)-lift)
    for h in (1.25, 3.28):
        sections = [[point(h+dx, u, dz) for dx,dz in
                     ((-.078,-.05),(.078,-.05),(.078,.034),(-.078,.034))]
                    for u in (.535,.62,.75)]
        add('body', loft(sections), 'hull2', .009, both=True)
        add('body', cyl(point(h-.106,.67,.023),point(h+.106,.67,.023),
                        .041,n=8), 'steel', .005, both=True)

def cowling():
    # Spinner backplate seats inside the engine nose. The strap follows its octagonal section.
    add('body', cyl((3.55,-4.055,1.12), (3.55,-3.91,1.12), .365, n=18), 'steel', .01, both=True)
    add('body', loft([oct8(3.55,y,.535,.581,1.704,wt=.59)
                      for y in (-3.35,-3.24)]), 'steel', .012, both=True)
    cover((3.55,-2.48,1.719), (1,0,0), (0,1,.047), .28, .58, mat='hull')
    for i in range(3):
        y = -2.72+i*.165
        z = 1.77+(y+2.48)*.047
        add('body', side([(y,z-.028),(y+.092,z-.028),(y+.092,z+.041),(y,z+.01)],
                         3.38,3.72), 'dark', .008, both=True)
    cover((3.55,-.305,1.728), (1,0,0), (0,1,-.025), .245, .51)
    louvres(3.55, -.60, 1.79, .17, 4, True, -.00425)

def radar_detail():
    # The upper cone changes pitch twice. Seat each rib on both facets, clear of the light band.
    def height(r):
        return ip([(.0,.32),(.75,.32),(2.55,.26),(3.25,.16)], r)
    for i in range(6):
        m = M.Translation(D) @ M.Rotation(math.radians(60*i+30), 4, 'Z')
        for radii in ((.53,.75,2.26), (2.48,2.55,3.23)):
            rows = [[(x,r,height(r)+dz) for x,dz in
                     ((-.038,-.038),(.038,-.038),(.038,.021),(-.038,.021))] for r in radii]
            add('mv_radar', move(loft(rows),m), 'alien', .007)
        for r in (1.99, 3.06):
            z = height(r)
            add('mv_radar', move(box(-.092,.092,r-.09,r+.09,z-.035,z+.044),m), 'steel', .012)
            bolts('mv_radar', [m @ V((0,r,z+.044))], (0,0,1), .038, .016, 'hull')
    add('mv_radar', cyl((0,D[1],3.35), (0,D[1],3.405), .68, .64, 24), 'steel', .009)
    bolts('mv_radar', [(x,D[1]+y,3.404) for x,y in ring(6,.564)], (0,0,1), .044, .02, 'hull')
    add('mv_radar', cyl((0,D[1],3.44), (0,D[1],3.49), .30, .26, 12), 'hull2', .009)

def build():
    P = [(-7.0, .55, -.62, .30), (-6.5, .95, -1.02, .74), (-5.2, 1.26, -1.30, 1.22), (-3.0, 1.38, -1.40, 1.40), (1.8, 1.38, -1.36, 1.42), (4.4, 1.10, -.92, 1.34), (6.6, .60, -.16, 1.12), (7.5, .30, .20, .92)]
    pod('body', P, w=.06, seg=2, wb=.48, wt=.50, z1=.36, z2=.68); pod('body', [(-7.35, .30, -.42, .08), (-7.2, .46, -.55, .22), (-6.95, .58, -.65, .32)], 'dark', w=.03)
    # flight deck: glazed band around the brow, two blisters for the observers, round windows
    add('mv_canopy', loft([[(-.52, -6.62, .49), (.52, -6.62, .49), (.44, -6.35, 1.02), (-.44, -6.35, 1.02)], [(-.80, -5.75, .92), (.80, -5.75, .92), (.62, -5.55, 1.62), (-.62, -5.55, 1.62)], [(-.70, -5.0, 1.10), (.70, -5.0, 1.10), (.58, -4.9, 1.68), (-.58, -4.9, 1.68)]]), 'glass', .03, 2)
    add('body', loft([[(-.72, -4.98, 1.10), (.72, -4.98, 1.10), (.60, -4.90, 1.72), (-.60, -4.90, 1.72)], [(-.66, -2.6, 1.30), (.66, -2.6, 1.30), (.50, -2.6, 1.62), (-.50, -2.6, 1.62)]]), 'hull2', .04, 2)
    for x, x1, x2 in ((.22,.265,.255), (.436,.614,.575)):
        tube('body', [(x,-6.35,1.023), (x1,-5.55,1.628),
                      (x2,-4.89,1.688)], .028, 'steel', 8, True)
    for y, z, w in ((-6.35,1.02,.44), (-5.55,1.625,.62), (-4.915,1.69,.58)):
        tube('body', [(-w,y,z),(w,y,z)], .032, 'steel', 8)
    cover((0,-3.94,1.678), (1,0,0), (0,1,-.0435), .43, .69, False, 'hull')
    add('body', lathe([(.36, 0), (.33, .14), (.20, .27), (0, .31)], (1.34, -4.2, .25), (1, 0, 0), 16), 'glass', 0, 1, True); add('body', cyl((1.28, -4.2, .25), (1.39, -4.2, .25), .42, n=16), 'dark', .01, 1, True)
    for y in (-2.3, -1.4, 1.0, 1.9): add('body', cyl((1.34, y, .25), (1.40, y, .25), .15, n=12), 'glass', .01, 1, True); add('body', cyl((1.32, y, .25), (1.388, y, .25), .20, n=12), 'dark', .01, 1, True)
    # Wrap the door over the shoulder and lower chine of the tapering aft body.
    def jamb(y):
        f = (y-1.8)/2.6
        w, b, t = 1.38-.28*f, -1.36+.44*f, 1.42-.08*f
        lo, hi = b+.36*(t-b), b+.68*(t-b)
        edge = [(w*(1-.52*(lo+.77)/(lo-b)), -.77), (w,lo), (w,hi),
                (w*(1-.5*(.57-hi)/(t-hi)), .57)]
        return [(x+.04,y,z) for x,z in edge] + [(x-.04,y,z) for x,z in reversed(edge)]
    add('mv_door', loft([jamb(2.64), jamb(3.36)]), 'hull2', .012, both=True)
    # wing: high, straight, with square drooped tips
    W = [(0, -1.75, 2.75, .50, 1.42), (3.55, -1.65, 2.60, .46, 1.40), (9.4, -1.10, 1.60, .24, 1.62)]
    add('body', wing(W, .11, .72), 'hull', .012, 1, True); add('body', wing([(1.0, *W[0][1:]), W[1]], 0, .106), 'dark', .01, 1, True); add('body', wing([W[1], W[2]], 0, .106), 'dark', .01, 1, True)
    add('mv_flap', wing([(.95, -1.72, 2.71, .49, 1.415), (2.85, -1.67, 2.63, .47, 1.405)], .735, 1), 'hull2', .01, 1, True); add('mv_flap', wing([(4.25, -1.585, 2.48, .434, 1.426), (6.6, -1.363, 2.08, .345, 1.515)], .735, 1), 'hull2', .01, 1, True); add('mv_flap', wing([(6.7, -1.354, 2.06, .342, 1.518), (9.35, -1.105, 1.61, .242, 1.618)], .735, 1), 'hull2', .01, 1, True)
    add('body', loft([[(9.36, -1.25, 1.62), (9.36, .55, 1.62), (9.36, .55, 1.76), (9.36, -1.1, 1.76)], [(9.95, -.85, 1.05), (9.95, .65, 1.05), (10.03, .65, 1.10), (10.03, -.8, 1.10)]]), 'hull2', .02, 1, True)
    # engines and propellers with broad curved blades
    wing_detail(W)
    pod('body', [(-4.0, .40, .72, 1.52), (-3.3, .56, .56, 1.68), (-1.6, .60, .52, 1.76), (.8, .46, .74, 1.70), (2.1, .16, 1.10, 1.52)], x=3.55, both=True, w=.04); add('body', box(3.30, 3.80, -4.1, -3.4, .42, .68), 'dark', .05, 2, True)
    cowling()
    for s in (1, -1):
        c = V((s*3.55, -4.0, 1.12)); add('mv_prop', lathe([(0, 0), (.40, 0), (.36, .30), (.20, .62), (0, .74)], c, (0, -1, 0), 18), 'dark', 0)
        for i in range(6):
            sec = [[(a*math.cos(t)-q*math.sin(t)+b, -(a*math.sin(t)+q*math.cos(t))*1.0, h) for a, q in ((-w, 0), (0, .035), (w, 0), (0, -.035))] for h, w, t, b in ((.25, .13, .9, 0), (.9, .20, .65, .03), (1.5, .21, .42, .14), (1.95, .10, .3, .34))]
            add('mv_prop', move(loft(sec), M.Translation(c+V((0, -.22, 0)))@M.Rotation(2*math.pi*i/6+.26, 4, 'Y')), 'hull2', .006)
    # radar: flat disc of six captured panels, turning on a pylon
    add('body', loft([[(-.62, .3, 1.35), (.62, .3, 1.35), (.62, 3.7, 1.30), (-.62, 3.7, 1.30)], [(-.24, 1.15, 2.80), (.24, 1.15, 2.80), (.24, 2.95, 2.80), (-.24, 2.95, 2.80)]]), 'hull2', .04, 2); add('body', cyl((0, 2.05, 2.72), (0, 2.05, 2.92), .62, n=20), 'dark', .02)
    tube('body', [(.83,2.05,1.06), (1.75,2.05,2.91)], .06, 'steel', 8, True)
    add('body', cyl((1.75,2.05,2.80), (1.75,2.05,2.93), .125, .17), 'dark', .01, both=True)
    add('mv_radar', lathe([(0, -.20), (2.55, -.17), (3.25, -.05), (3.36, .06), (3.25, .16), (2.55, .26), (.75, .32), (0, .32)], D, (0, 0, 1), 48), 'hull', 0); add('mv_radar', lathe([(2.30, .272), (2.30, .305), (2.44, .300), (2.44, .262)], D, (0, 0, 1), 48), 'glow', 0); add('mv_radar', lathe([(3.24, .02), (3.42, .02), (3.42, .10), (3.24, .10)], D, (0, 0, 1), 48), 'dark', 0)
    radar_detail()
    add('mv_radar', cyl((0, 2.05, 3.34), (0, 2.05, 3.46), .52, .40, 24), 'alien', .02)
    # butterfly tail, belly sponsons with the wheels, aerials
    fin((.30, .95), 50, [(0, 5.0, 2.45, .30), (3.9, 6.45, 1.30, .15)], hinge=.66)
    tail_hinges()
    pod('body', [(-1.9, .16, -1.05, -.62), (-1.2, .46, -1.38, -.42), (1.6, .46, -1.38, -.42), (2.6, .16, -1.05, -.60)], 'hull2', x=1.38, both=True, w=.04)
    panel(1.38, .2, -1.383, .24, .95, True, part='mv_gear', n=-1)
    def belly(part, w, stations):
        add(part, loft([[(x,y,z+dz) for x,dz in ((-w,-.032),(w,-.032),(w,.045),(-w,.045))]
                        for y,z in stations]), 'hull2', .009)
    belly('mv_gear', .30, [(-5.7,-1.192), (-5.2,-1.30), (-4.3,-1.341)])
    belly('mv_bay', .50, [(-.3,-1.378), (1.8,-1.36), (2.3,-1.275)])
    add('body', lathe([(.42, 0), (.40, .14), (.26, .30), (0, .36)], (0, -2.6, -1.38), (0, 0, -1), 18), 'dark', 0)
    add('body', cyl((0,-4.2,1.70), (0,-4.2,1.82), .13, .085, 10), 'steel', .009)
    tube('body', [(0,-4.2,1.76), (0,-4.0,2.5)], .025, 'dark', 6)
    tube('body', [(0,-4.0,2.48), (0,1.1,2.35)], .014, 'dark', 6)
    def marks(k):
        U = lambda x, y, a=0: k.topz(x, y, 1.8, a); B = lambda x, y: k.low(x, y, 1.0)
        k.roundel(.44, U(-7.4, -.48)); k.text('19', .76, U(7.4, -.48)); k.roundel(.42, B(7.4, -.48)); k.text('19', .70, B(-7.4, -.48))
        for s in (1, -1): k.hazard(.18, .80, 5, U(s*9.1, -.42, 90)); k.text('XE-19', .50, k.side(s*1.38, -.15, .25))
    return done(marks)
