"""XF-28 MERLIN: the Lancer's body between two wing pairs, six torpedoes hung across both."""
import os, importlib.util
from parts import *
_s = importlib.util.spec_from_file_location('lancer', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lancer/src/build.py')); L = importlib.util.module_from_spec(_s); _s.loader.exec_module(L)
X = (1.50, 2.62, 3.74)
FRONT = [(.50, -3.55, 2.15, .32, .10), (5.35, -3.05, 1.35, .17, .02)]
REAR = [(.50, 2.75, 3.0, .36, .16), (6.55, 4.15, 1.75, .17, -.02)]


def store(x, nose):
    length, r, z = 9.2, .38, -.52
    torpedo(x, nose, z, length, r)
    # Join the warhead step and turn both loose straps back into the casing.
    def rim(profile):
        add('loads', lathe(profile, (x, nose, z), (0, 1, 0), 20), 'steel', 0, both=True)
    rim([(r, 1.50), (r*1.07, 1.50)])
    for k in (.42, .60):
        a = length*k
        rim([(.35, a-.02), (r*1.05, a)])
        rim([(r*1.05, a+.10), (.35, a+.12), (.35, a-.02)])

    # The inspection spine starts at the aft strap and ends before the taper.
    m = M.Translation((x, nose+length*.60+.10, z+r*.97))
    pts = [(-.115,.01), (.115,.01), (.115,.70), (.063,1.32), (-.063,1.32), (-.115,.70)]
    add('loads', poly(pts, -.052, .043, m, .94), 'steel', .012, both=True)
    add('loads', move(box(-.067,.067,.14,.53,.033,.059), m), 'dark', .008, both=True)
    bolts('loads', [m @ V((0,.295,.059))], (0,0,1), .047, .019, 'steel', True)

    # At the back the six tapered tails sit at staggered stations. Narrow shoes
    # reach between the upper vanes, ahead of the ring on each individual tail.
    for y, half, bottom, top in ((-2.60,.205,-.23,-.055), (.97,.205,-.23,.055),
                                 (nose+length*.885,.135,-.317,.060)):
        add('body', cross([(x-half,bottom), (x+half,bottom), (x+.18,top), (x-.18,top)],
                          y-.15, y+.15), 'steel', .014, both=True)


def releases():
    # Three individual cover plates follow the changing depth of the crossbeam.
    slope = -.18 / (4.1-.45)
    for i, x in enumerate(X):
        # The flank armour ends at x=1.28. Crop only the inboard edge of
        # the first plate, keeping its pin on the torpedo centreline.
        left, right = ((.183,.49), (.53,.53), (.325,.325))[i]
        depth = (.322, .286, .215)[i]
        y = .925+.075*(x-.45)/3.65
        m = frame((x, y, .34+slope*(x-.45)), (1,0,slope), (0,1,0))
        pts = [(u+(right-left)*.5,v) for u,v in L.clipped((left+right)*.5, depth, .083)]
        add('body', poly(pts, -.018,.049,m,.94), 'hull2', .013, both=True)
        add('body', poly(L.clipped(.134,depth-.034,.049), .036,.066,m), 'gun', .005, both=True)
        add('body', move(box(-.059,.059,-depth+.075,.099,.056,.112),m), 'steel', .01, both=True)
        add('body', cyl(m @ V((-.168,.087,.104)), m @ V((.168,.087,.104)), .047,n=10),
            'dark', .005, both=True)
        studs = [(right-.094,0), (-left+.094,0)] if i else [(.36,-.17), (.36,.17)]
        bolts('body', [m @ V((u,v,.049)) for u,v in studs],
              (-slope,0,1), .043, .021, 'gun', True)


def wing_skin(stations, rear):
    # Lay the service covers on the planar 18–62% chord facet. Keep the outer
    # panels clear for the number, roundel and warning strips.
    a, b = stations
    span = b[0]-a[0]
    def section(x):
        return [v+(w-v)*(x-a[0])/span for v,w in zip(a,b)]
    slope = (b[4]-a[4]+.55*(b[3]-a[3]))/span
    def skin(x, u):
        _, y, c, t, z = section(x)
        return (x, y+c*u, z+t*ip(UP,u))
    def cover(x0, x1, u, v, vent=False):
        p = skin(x0,u)
        m = frame(p, (1,0,slope), (0,1,0))
        w = (x1-x0)*math.hypot(1,slope)
        h = skin(x0,v)[1]-p[1]
        y0, y1 = [skin(x1,k)[1]-p[1] for k in (u,v)]
        pts = [(0,.12), (.13,.02), (w-.18,y0), (w,y0+.15),
               (w,y1-.12), (w-.13,y1), (.12,h), (0,h-.10)]
        add('body', poly(pts, -.018,.014,m), 'dark', .006, both=True)
        add('body', poly(pts, .005,.049,m,.915), 'hull2', .011, both=True)
        if vent:
            for i in range(4):
                dx = .27+i*.147
                y = .24+dx*y0/w
                add('body', move(box(dx,dx+.083,y,h-.19+dx*(y1-h)/w,.039,.084),m),
                    'gun', .01, both=True)
        else:
            add('body', move(box(w*.5-.108,w*.5+.108,h*.5-.042,h*.5+.042,.04,.067),m),
                'dark', .008, both=True)
        bolts('body', [m @ V((w-.21,y0+.17,.049)), m @ V((w-.21,y1-.15,.049)),
                       m @ V((.176,h-.16,.049))], (-slope,0,1), .036,.018,'steel',True)
    if rear:
        cover(.87,2.63,.213,.591,True)
        cover(2.73,3.98,.27,.564)
    else:
        cover(.93,2.27,.232,.564)

    # Spanwise pins bridge the flap breaks. Align each with the actual hinge.
    along = V(skin(b[0],.726))-V(skin(a[0],.726))
    for x in ((1.48,3.74,5.91) if rear else (1.48,3.74,4.87)):
        _, _, c, t, _ = section(x)
        m = frame(skin(x,.726), along, (0,1,-1.29*t/c))
        add('body', poly(L.clipped(.088,.171,.05), -.04,.034,m), 'steel', .008, both=True)
        add('body', cyl(m @ V((-.13,0,.03)), m @ V((.13,0,.03)), .044,n=10),
            'dark', .005, both=True)


def flanks():
    pod_shape = [(-1.3,.16,.06,.42), (-.7,.30,-.02,.56), (2.6,.30,-.02,.56), (3.4,.14,.08,.44)]
    add('body', loft([oct8(.98,*s) for s in pod_shape]), 'hull2', .03, 2, both=True)
    # Armoured cap around the filler and a long raised rub strip aft of the beam.
    m = M.Translation((.98,-.10,.56))
    add('body', poly(L.clipped(.137,.47,.074), -.026,.032,m), 'dark', .009, both=True)
    add('body', poly(L.clipped(.109,.43,.060), .020,.052,m), 'hull', .008, both=True)
    add('body', cyl((.98,-.29,.605),(.98,-.29,.641),.09,n=8), 'gun', .005, both=True)
    add('body', poly(L.clipped(.124,.55,.084), -.02,.047,M.Translation((.98,1.96,.56))),
        'hull', .013, both=True)
    bolts('body', [(.98,y,.607) for y in (1.55,2.37)], (0,0,1), .044,.02,'steel',True)


def build():
    L.spine()
    for stations in (FRONT, REAR):
        surf(stations, lead='alien')
        x,y,c,_,z = stations[-1]
        L.tip(x,y,c,z)
        wing_skin(stations, stations is REAR)
    fin((.34, .72), 40, [(0, 5.0, 1.75, .15), (1.75, 6.15, .95, .09)])
    L.cradle(.2, 1.4, 4.1)
    # Keep the front beam above the crowns of all three warheads.
    add('body', box(.6,4.1,-2.9,-2.2,-.102,.008), 'dark', .014, both=True)
    for i, x in enumerate(X):
        store(x, -4.35+.45*i)
    loads = PARTS['loads']
    bmesh.ops.remove_doubles(loads, verts=loads.verts[:], dist=.00001)
    releases()
    flanks()
    L.trim()
    L.defence()
    def marks(k):
        k.roundel(.42, k.top(-5.2, 4.68)); k.text('28', .72, k.top(5.2, 4.68)); k.roundel(.36, k.low(5.3, 4.68)); k.text('28', .55, k.low(-5.3, 4.68))
        for s in (1, -1): k.hazard(.15, .7, 5, k.top(s*6.4, 4.9, 90)); k.hazard(.15, .55, 4, k.top(s*5.2, -2.45, 90)); k.text('XF-28', .30, k.side(s*.72, -4.2, -.02))
        k.hazard(.16, .8, 5, k.topz(0, -1.62, 1.5))
    return done(marks)
