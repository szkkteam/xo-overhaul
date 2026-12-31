"""XF-26 CORSAIR, short twin-boom dogfighter. Metres, front -Y, up Z, left = +X. build() -> {part: object}; parts that move later are own objects."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BX = 2.30; GX = 4.05; MX = 5.22; LE = -1.25; SPAN = 5.65          # boom, gun pod, missile, wing leading edge, half span
def st(x):                  # wing station: straight leading edge, little taper, tips hang down 3 degrees
    k = max(0, (x-BX)/(SPAN-BX)); return (x, LE+.10*k, 2.55-.60*k, .34-.10*k, .16-.17*k)
def top(x, u): s = st(x); return (x, s[1]+u*s[2], s[4]+s[3]*ip(UP, u))
def low(x, u): s = st(x); return (x, s[1]+u*s[2], s[4]+s[3]*ip(LO, u))
PIV = {'body': (0, 0, 0), 'canopy': (0, -.62, .60), 'flap_in': (0, .60, .16), 'flap': (0, .60, .1), 'aileron': (0, .55, 0), 'tail': (0, 4.0, .22), 'elevator': (0, 4.5, .24), 'marks': (0, 0, 0), 'bay_doors': (0, 0, 0), 'gear_doors': (0, 0, 0), 'rudder_L': (0, 0, 0), 'rudder_R': (0, 0, 0), 'guns': (0, 0, 0), 'missiles': (0, 0, 0), 'hub': (0, 2.32, .1)}
def hinges(part, station, spans, joint):
    # A short strap each side of the pin, following the local sweep and dihedral.
    def skin(x, u, lift):
        _, y, c, t, z = station(x)
        return (x, y+c*u, z+t*ip(UP, u)+lift)
    for x in spans:
        rows = []
        for u, w, h in ((joint-.085, .045, .008), (joint, .065, .035), (joint+.070, .045, .008)):
            rows.append([skin(x+dx, u, dz) for dx, dz in ((-w,-.046),(w,-.046),(w,h),(-w,h))])
        add(part, loft(rows), 'steel', .006, both=True)
        pin = cyl(skin(x-.092, joint, .024), skin(x+.092, joint, .024), .034, n=8)
        add(part, pin, 'dark', .004, both=True)

def cover(o, u, v, w, l, taper=0):
    # Clipped service door, narrow recessed seal and four captive fasteners.
    m = frame(o, u, v)
    def outline(d):
        a, b, y = w-d, w-d-taper, l-d
        k = .068-d*.45
        return [(-a+k,-y),(a-k,-y),(a,-y+k),(b,y-k),(b-k,y),(-b+k,y),(-b,y-k),(-a,-y+k)]
    add('body', poly(outline(0), -.035, .012, m), 'dark', .006, both=True)
    add('body', poly(outline(.024), .007, .041, m), 'hull2', .009, both=True)
    bolts('body', [m@V((s*(w-.085-d), y, .041)) for s in (-1,1)
                   for y, d in ((-l+.091, 0), (l-.091, taper))], m.col[2].xyz, .026, .012, 'steel', True)
    add('body', move(box(-.096, .096, l-.215, l-.125, .036, .048), m), 'dark', .005, both=True)
    add('body', move(box(-.07, .07, l-.177, l-.13, .045, .073), m), 'steel', .006, both=True)

def grille(x, y, z, slope, count, pitch, both):
    # Keep the slots below the bevelled lips and follow the slope of the deck.
    m = frame((x,y,z), (1,0,0), (0,1,slope))
    end = (count-1)*pitch+.12
    add('body', move(box(-.207,.207,-.038,end,-.032,.018), m), 'gun', .009, both=both)
    for i in range(count):
        y0 = i*pitch
        blade = side([(y0-.025,.01),(y0+.032,.01),(y0+.059,.058),(y0-.025,.043)], -.184,.184)
        add('body', move(blade, m), 'steel', .006, both=both)

def body():
    P = [(-4.86, .20, -.20, .03), (-4.62, .36, -.33, .14), (-3.75, .66, -.60, .36), (-2.6, .84, -.76, .50), (-.9, .92, -.80, .66), (.5, .88, -.74, .72), (1.45, .66, -.50, .58)]
    add('body', loft([oct8(0, y, w, b, t, .5, .52, .40, .66) for y, w, b, t in P]), 'hull', .03, 2)
    # nose cap (sensor), chin sight, armour collar round the cockpit
    add('body', loft([oct8(0, y, w, b, t, .5, .52, .40, .66) for y, w, b, t in [(-5.06, .13, -.16, -.02), (-4.90, .215, -.215, .045), (-4.70, .34, -.325, .135)]]), 'dark', .01)
    add('body', box(-.17, .17, -4.35, -3.75, -.78, -.40), 'dark', .04, 2); add('body', box(-.12, .12, -4.37, -4.2, -.72, -.56), 'glow', .01)
    for y0, y1, w, h in ((-3.55, -.35, .80, .10),):
        add('body', loft([[(.30, y0, .44), (.62, y0+.1, .40), (.80, y0+.6, .30), (.90, y1, .40), (.60, y1+.15, .76), (.46, y1, .80), (.55, y0+1.0, .66)],
                          [(.24, y0, .34), (.56, y0+.1, .28), (.74, y0+.6, .16), (.84, y1, .22), (.54, y1+.15, .58), (.40, y1, .62), (.49, y0+1.0, .50)]]), 'hull2', .02, 1, True)
    # back behind the canopy: ridge with a cooling grille
    add('body', loft([[(-.56, -.70, .56), (.56, -.70, .56), (.33, -.70, 1.22), (-.33, -.70, 1.22)], [(-.44, .3, .62), (.44, .3, .62), (.27, .3, 1.02), (-.27, .3, 1.02)], [(-.36, 1.4, .50), (.36, 1.4, .50), (.16, 1.4, .62), (-.16, 1.4, .62)]]), 'hull', .025, 2)
    grille(0, -.40, 1.16, -.20, 5, .15, False)
    plate('body', (0, .82, .80), (1, 0, 0), (0, 1, -.30), [(-.15, -.28), (.15, -.28), (.12, .28), (-.12, .28)], .015, 'hull2', .008)
    # belly: bay doors (ammunition and service bay), nose gear door, lamp
    for s in (1, -1): plate('bay_doors', (s*.225, -.55, -.79), (1, 0, 0), (0, -1, 0), [(-.205, -1.05), (.205, -1.05), (.205, 1.05), (-.205, 1.05)], .035, 'hull2', .012, h0=-.10)
    for y in (-1.45, -.9, -.2, .35): add('bay_doors', box(-.36, .36, y-.03, y+.03, -.845, -.80), 'steel', .006)
    plate('gear_doors', (0, -2.55, -.755), (1, 0, 0), (0, -1, .10), [(-.26, -.75), (.26, -.75), (.22, .75), (-.22, .75)], .03, 'hull2', .012, h0=-.07)
    # clamp that carries the captured hub
    add('body', loft([oct8(0, y, w, b, t) for y, w, b, t in [(1.35, .62, -.40, .52), (1.62, .50, -.26, .42)]]), 'dark', .02)
    for s in (1, -1): add('body', loft([[(s*.34, 1.25, -.20), (s*.72, 1.25, -.20), (s*.72, 1.25, .42), (s*.34, 1.25, .42)], [(s*.86, 1.9, -.10), (s*1.10, 1.8, -.10), (s*1.10, 1.8, .34), (s*.86, 1.9, .34)], [(s*1.02, 2.65, -.06), (s*1.20, 2.62, -.06), (s*1.20, 2.62, .28), (s*1.02, 2.65, .28)]]), 'hull2', .025, 2)
    # ---- wing box (without the moving trailing edge), alien alloy leading edge
    X = [0, BX, GX, SPAN]
    add('body', mirror_join(wing([st(x) for x in X], .13, .72)), 'hull', .012, 1)
    # Seat the leading-edge sections into the spar and bridge the gap above each gun.
    for a, b, mat in ((.80, BX-.54, 'dark'), (BX+.54, GX-.36, 'alien'),
                      (GX-.36, GX+.36, 'hull2'), (GX+.36, SPAN, 'alien')):
        add('body', wing([st(a), st(b)], 0, .142), mat, .010, both=True)
    hinges('body', st, (1.05, 1.55, 3.12, 4.22, 4.68, 5.29), .7275)
    a, b = st(SPAN-.03), st(SPAN+.17)            # square tip with a skid plate that hangs down
    add('body', loft([[(x, a[1]-.12, a[4]-.02), (x, a[1]+.15, a[4]+.17), (x, a[1]+1.5, a[4]+.17), (x, a[1]+2.02, a[4]+.04), (x, a[1]+1.9, a[4]-.26), (x, a[1]+.35, a[4]-.26)] for x in (SPAN-.01, SPAN+.10)]), 'dark', .02, 1, True)
    add('body', box(SPAN+.05, SPAN+.13, LE+.35, LE+.62, -.06, .06), 'glow', .01, 1, True)
    cover(top(3.34, .40), V(top(3.6,.4))-V(top(3.1,.4)), (0,1,0), .30, .46)
    # Hinged filler lids on the wing roots, with the catches towards the cockpit.
    p = V(top(1.295, .337))
    for r, h, mat in ((.192, .012, 'dark'), (.168, .029, 'hull2')):
        add('body', cyl(p-V((0,0,.008)), p+V((0,0,h)), r, n=8), mat, .005, both=True)
    for x, w, mat in ((-.122, .044, 'steel'), (.166, .031, 'dark')):
        tab = box(x-w, x+w, -.075, .075, .004, .052)
        add('body', move(tab, M.Translation(p)), mat, .008, both=True)
    # ---- booms: engine in each, sharp-lipped intake in front, nozzle at the end
    B = [(-2.55, .50, -.50, .42), (-1.9, .60, -.60, .54), (-.4, .62, -.62, .60), (1.0, .56, -.54, .56), (2.6, .42, -.38, .48), (4.2, .40, -.34, .42), (4.62, .37, -.31, .39)]
    bm = loft([oct8(BX, y, w, b, t, .62, .58, .34, .66) for y, w, b, t in B]); cut(bm, (BX, -2.52, .42), (0, -1, .42)); bev(bm, .03, 2)
    hole = loft([oct8(BX, y, w, b, t, .62, .58, .34, .66) for y, w, b, t in [(-3.2, .43, -.43, .38), (-2.5, .43, -.43, .36), (-1.2, .40, -.38, .36)]])
    bm = solid([('+', bm), ('-', hole)])
    for f in bm.faces: c = f.calc_center_median(); f.material_index = ID['dark' if -2.51 < c.y < -1.15 and math.hypot(c.x-BX, c.z+.02) < .47 else 'hull']
    add('body', bm, 'hull', 0, 1, True, True)
    add('body', cyl((BX, -1.95, -.02), (BX, -1.22, -.02), .37, n=20), 'dark', 0, 1, True); add('body', lathe([(.12, 0), (.09, .16), (0, .26)], (BX, -1.95, -.02), (0, -1, 0), 16), 'steel', 0, 1, True)
    for i in range(14): a = 2*math.pi*i/14; add('body', move(box(-.012, .012, -.05, .05, .10, .38), M.Translation((BX, -1.98, -.02))@M.Rotation(a, 4, 'Y')@M.Rotation(.5, 4, 'Z')), 'steel', 0, 1, True)
    add('body', cyl((BX, 4.55, .04), (BX, 4.84, .04), .33, .30, 16), 'steel', .01, 1, True); add('body', lathe([(.30, 0), (.33, .02), (.27, .36), (.235, .36), (.22, .05), (0, .02)], (BX, 4.80, .04), (0, 1, 0), 16), 'gun', 0, 1, True)
    for i in range(8): a = 2*math.pi*(i+.5)/8; add('body', move(box(-.045, .045, .0, .33, .275, .325), M.Translation((BX, 4.80, .04))@M.Rotation(a, 4, 'Y')@M.Rotation(-.17, 4, 'X')), 'dark', .008, 1, True)
    # intake shoulder: armour cap over the boom's front, vernier jets (captured), panels along the boom
    add('body', loft([[(BX-.40, -2.42, .40), (BX+.40, -2.42, .40), (BX+.34, -2.38, .52), (BX-.34, -2.38, .52)], [(BX-.42, -1.35, .52), (BX+.42, -1.35, .52), (BX+.32, -1.35, .68), (BX-.32, -1.35, .68)], [(BX-.38, .1, .54), (BX+.38, .1, .54), (BX+.26, .1, .64), (BX-.26, .1, .64)]]), 'hull2', .02, 1, True)
    cover((BX, -.645, .661), (1,0,0), (0,1,-.04/1.45), .286, .60, .055)
    for y in (-1.78, 2.95):
        w = .60 if y < 0 else .405
        for s in (1, -1): add('body', box(BX+s*w-.05, BX+s*w+.05, y-.17, y+.17, -.09, .13), 'alien', .02, 1, True); add('body', box(BX+s*(w+.035)-.03, BX+s*(w+.035)+.03, y-.11, y+.11, -.04, .08), 'glow', .008, 1, True)
    for y0, y1, w, z in ((1.40, 2.10, .24, .525), (2.22, 2.80, .19, .485)):
        l = (y1-y0)/2
        m = frame((BX, (y0+y1)/2, z), (1,0,0), (0,1,-.045))
        pts = [(-w,-l), (w,-l), (w*.9,l-.08), (w*.9-.08,l), (-w*.9+.08,l), (-w*.9,l-.08)]
        add('body', poly(pts, -.025, .018, m), 'hull2', .008, both=True)
        bolts('body', [m@V((s*(w-.065), -l+.065, .018)) for s in (-1,1)], m.col[2].xyz, .024, .012, 'dark', True)
        add('body', move(box(-.075,.075,l-.065,l+.026,-.012,.037), m), 'steel', .006, both=True)
    grille(BX, .32, .5794, -.04/1.4, 4, .17, True)
    plate('gear_doors', (BX, -.15, -.625), (1, 0, 0), (0, -1, 0), [(-.30, -.95), (.30, -.95), (.30, .95), (-.30, .95)], .03, 'hull2', .012, True, -.11)     # main gear door
    add('body', loft([[(BX-.025, 3.0, -.36), (BX+.025, 3.0, -.36), (BX+.025, 4.45, -.30), (BX-.025, 4.45, -.30)], [(BX-.02, 3.75, -.80), (BX+.02, 3.75, -.80), (BX+.02, 4.45, -.72), (BX-.02, 4.45, -.72)]]), 'hull2', .008, 1, True)
    # fins: outward 24 degrees, own rudders
    for u0, u1, part, m in ((0, .66, 'body', 'hull'), (.69, 1, 'rudder', 'hull2')):
        bm = wing([(0, 2.95, 1.75, .16, 0), (1.62, 3.75, 1.02, .10, 0)], u0, u1, fin)
        if part == 'body': add('body', bm, m, .010, 1, True)
        else: b2 = mirror(bm.copy()); add('rudder_L', bm, m, .008); add('rudder_R', b2, m, .008)
    add('body', loft([[fin(1.60, y, z) for y, z in ((3.62, -.05), (4.72, -.05), (4.80, 0), (4.72, .05), (3.62, .05), (3.52, 0))], [fin(1.72, y, z) for y, z in ((3.74, -.04), (4.72, -.04), (4.78, 0), (4.72, .04), (3.74, .04), (3.66, 0))]]), 'dark', .01, 1, True)
    # Tapered pitot socket on the sloping port cheek.
    add('body', loft([oct8(.30, y, w, b, t) for y,w,b,t in
                      ((-4.32,.039,.249,.333),(-4.05,.076,.175,.365),(-3.80,.067,.245,.361))]), 'hull2', .008)
    add('body', cyl((.30,-4.40,.294),(.30,-4.24,.289),.032,.041,8), 'dark', .004)
    tube('body', [(.30, -3.95, .28), (.30, -4.6, .30), (.30, -5.75, .28)], .018, 'steel', 6)
    tube('body', [(-.05, .55, .92), (-.05, .72, 1.42)], .016, 'dark', 6)
def fin(h, y, d):                                  # h up the fin, y along, d across -> world, root on the boom's top
    a = math.radians(24); return (BX+.10+h*math.sin(a)+d*math.cos(a), y, .36+h*math.cos(a)-d*math.sin(a))
def mirror_join(bm): b = mirror(bm); return solid([('+', bm), ('+', move(b, M.Translation((.0, 0, 0))))])
def moving():
    X = (.90, BX-.58); add('flap_in', wing([st(x) for x in X], .735, 1), 'hull2', .008, 1, True)
    X = (BX+.60, GX+.38); add('flap', wing([st(x) for x in X], .735, 1), 'hull2', .008, 1, True)
    X = (GX+.42, SPAN-.04); add('aileron', wing([st(x) for x in X], .735, 1), 'hull2', .008, 1, True)
    T = [(0, 3.10, 1.05, .17, .98), (.55, 3.38, 1.05, .17, .84), (BX-.36, 3.92, 1.05, .16, .24)]; add('tail', mirror_join(wing(T, 0, .70)), 'hull', .010); add('elevator', wing([(x+(.05 if i == 0 else 0), y, c, t, z) for i, (x, y, c, t, z) in enumerate(T)], .73, 1), 'hull2', .008, 1, True)
    add('tail', loft([[(-.09, 3.02, .90), (.09, 3.02, .90), (.07, 3.02, 1.06), (-.07, 3.02, 1.06)], [(-.12, 3.7, .92), (.12, 3.7, .92), (.09, 3.7, 1.14), (-.09, 3.7, 1.14)], [(-.05, 4.3, .94), (.05, 4.3, .94), (.04, 4.3, 1.06), (-.04, 4.3, 1.06)]]), 'dark', .012); add('tail', box(-.05, .05, 4.26, 4.34, .96, 1.04), 'glow', .008)
    def tail_station(x):
        return (x, *(ip([(s[0], s[i]) for s in T], x) for i in range(1,5)))
    hinges('tail', tail_station, (.38, 1.54), .715)
    # canopy: bubble on a flat sill with two bows
    def sec(y, w, h, z0, n=11): return [(w*math.cos(math.pi*i/(n-1))*(1.0+.10*math.sin(math.pi*i/(n-1))), y, z0+h*math.sin(math.pi*i/(n-1))**.9) for i in range(n)]
    C = [(-3.62, .16, .05, .37), (-3.36, .36, .30, .40), (-2.95, .52, .60, .45), (-2.40, .61, .80, .51), (-1.80, .63, .86, .56), (-1.20, .585, .78, .60), (-.70, .52, .62, .62)]
    add('canopy', loft([sec(*c) for c in C]), 'glass', 0)
    for c, r in ((C[2], .032), ((-1.45, .608, .82, .585), .036), (C[-1], .045)): tube('canopy', [(x*1.01, y, z+.005) for x, y, z in sec(*c)], r, 'dark', 6)
    tube('canopy', [(c[1]*1.0, c[0], c[3]+.02) for c in C], .035, 'dark', 6, True)
    # Faceted sill rails seal the glass against the shoulder armour.
    rail = []
    for y, w, _, z in C[1:]:
        rail.append([(w+dx, y, z+dz) for dx,dz in ((-.045,-.13),(.088,-.13),(.088,.026),(.03,.095),(-.035,.095))])
    add('body', loft(rail), 'hull2', .012, both=True)
    for y,w,_,z in C[2:6]:
        bolts('body', [(w+.005,y,z+.095)], (0,0,1), .026, .012, 'dark', True)
def hub():                                          # captured impeller: a flat ring that glows, stands in the gap between the booms
    c = (0, 2.32, .10); add('hub', lathe([(0, -.17), (.55, -.20), (.92, -.10), (1.0, .0), (.95, .09), (.72, .17), (.66, .13), (.50, .13), (.44, .20), (.18, .30), (0, .30)], c, (0, 0, 1), 36), 'alien', 0)
    add('hub', lathe([(.665, .10), (.665, .145), (.495, .145), (.495, .10)], c, (0, 0, 1), 36), 'glow', 0); add('hub', lathe([(.40, -.17), (.40, -.225), (.70, -.215), (.70, -.17)], c, (0, 0, 1), 36), 'glow', 0)
    for i in range(6): a = math.radians(30+60*i); add('hub', move(loft([[(-.05, .40, .16), (.05, .40, .16), (.05, .40, .24), (-.05, .40, .24)], [(-.09, .86, .06), (.09, .86, .06), (.09, .86, .18), (-.09, .86, .18)]]), M.Translation(c)@M.Rotation(a, 4, 'Z')), 'dark', .012)
    # Locking cap and radial shoe pins, leaving the luminous band exposed.
    add('hub', lathe([(.225,.274),(.214,.310),(.168,.334),(.139,.314),(0,.314)], c, (0,0,1), 24), 'gun', 0)
    add('hub', cyl((0,2.32,.407),(0,2.32,.449),.121,.097,12), 'alien', .008)
    bolts('hub', [(x,2.32+y,.291) for x,y in ring(6,.774)], (0,0,1), .059, .027, 'steel', sides=8)

def loads():
    # gun pod: long heavy barrel out in front of the wing, magazine behind, one pylon
    z = low(GX, .4)[2]-.42; G = [(-1.75, .17, z-.17, z+.17), (-1.35, .27, z-.27, z+.25), (.55, .29, z-.30, z+.27), (1.55, .15, z-.13, z+.20)]
    add('guns', loft([oct8(GX, *g) for g in G]), 'hull', .02, 2, True); add('guns', loft([oct8(GX, y, w, z-h, z+h) for y, w, h in ((-.55, .315, .31), (.05, .315, .31))]), 'hull2', .015, 1, True)
    add('guns', cyl((GX, -2.55, z), (GX, -1.6, z), .125, n=12), 'gun', .012, 1, True); add('guns', cyl((GX, -3.55, z), (GX, -2.5, z), .07, n=12), 'gun', .004, 1, True)
    brake = lathe([(0,0),(.098,0),(.115,.015),(.115,.405),(.100,.42),(.064,.42),(.055,.407),(.055,.21),(0,.21)],
                  (0,0,0), (0,-1,0), 8)
    add('guns', move(brake, M.Translation((GX,-3.50,z))@M.Rotation(math.pi/8,4,'Y')), 'dark', 0, both=True)
    for i in range(3): add('guns', box(GX-.13, GX+.13, -3.84+i*.12, -3.78+i*.12, z-.05, z+.05), 'gun', .004, 1, True)
    for i in range(4): add('guns', cyl((GX, -2.42+i*.2, z), (GX, -2.36+i*.2, z), .148, n=12), 'dark', .006, 1, True)
    add('guns', side([(-.95, z+.2), (-.70, 0), (.28, 0), (.54, z+.2)], GX-.075, GX+.075), 'dark', .015, 1, True)
    add('guns', box(GX+.27, GX+.34, -.35, .30, z-.12, z+.10), 'brass', .01, 1, True)
    # light missile under the outer wing
    z = low(MX, .4)[2]-.30; add('missiles', lathe([(0, 0), (.05, .06), (.10, .24), (.115, .42), (.115, 2.35), (.085, 2.45), (0, 2.45)], (MX, -2.05, z), (0, 1, 0), 14), 'steel', 0, 1, True)
    add('missiles', lathe([(.118, .0), (.118, .10)], (MX, -1.45, z), (0, 1, 0), 14), 'orange', 0, 1, True)
    for y, h, c in ((-1.38, .20, .24), (.05, .27, .34)):
        for i in range(4): add('missiles', move(loft([[(-.010, y, .09), (.010, y, .09), (.010, y+c, .09), (-.010, y+c, .09)], [(-.008, y+c*.55, .09+h), (.008, y+c*.55, .09+h), (.008, y+c, .09+h), (-.008, y+c, .09+h)]]), M.Translation((MX, 0, z))@M.Rotation(math.pi/4+i*math.pi/2, 4, 'Y')), 'dark', 0, 1, True)
    add('missiles', side([(-1.05, z+.10), (-.80, -.02), (.25, -.02), (.40, z+.10)], MX-.05, MX+.05), 'dark', .01, 1, True)
def marks():
    from mathutils.bvhtree import BVHTree
    t = new()
    for n in ('body', 'flap', 'aileron', 'guns', 'tail', 'rudder_L', 'rudder_R'): me = bpy.data.meshes.new('x'); PARTS[n].to_mesh(me); t.from_mesh(me)
    tree = BVHTree.FromBMesh(t)
    def put(bm, m, mat, d):          # flat drawing in local xy, thrown along -z of m on the surface
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for _ in range(2): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .18], cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.transform(m); n = -(m.to_3x3()@V((0, 0, 1))).normalized()
        for v in bm.verts:
            h = tree.ray_cast(v.co-n*.6, n, 2.0)
            v.co = (h[0] if h[0] else v.co)-n*d
        bm.normal_update()
        if sum((f.normal*f.calc_area() for f in bm.faces), V()).dot(n) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        add('marks', bm, mat, 0)
    def disc(r0, r1, n=40):
        bm = new(); a = [bm.verts.new((*p, 0)) for p in ring(n, r1)]
        if r0 <= 0: bm.faces.new(a); return bm
        b = [bm.verts.new((*p, 0)) for p in ring(n, r0)]; [bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])) for i in range(n)]; return bm
    def quad(*p): bm = new(); bm.faces.new([bm.verts.new((*q, 0)) for q in p]); return bm
    def text(s, h):
        c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = h; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.font = bpy.data.fonts.load('C:/Windows/Fonts/STENCIL.TTF', check_existing=True); q = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(q); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(q); bm = new(); bm.from_mesh(me); return bm
    def roundel(m, r):
        put(disc(0, r), m, 'mark', .006); put(disc(r*.60, r*.86), m, 'orange', .010); put(disc(0, r*.62), m, 'mark2', .010)
        for a in (45, 135): c, e = r*.46, r*.12; put(quad((-c, -e), (c, -e), (c, e), (-c, e)), m@M.Rotation(math.radians(a), 4, 'Z'), 'mark', .014)
    def hazard(m, w, l, n):          # band of n slanted bars, w across, l along
        put(quad((-l/2, -w/2), (l/2, -w/2), (l/2, w/2), (-l/2, w/2)), m, 'mark', .006); s = l/n
        for i in range(n): x = -l/2+i*s; put(quad((x, -w/2), (x+s*.5, -w/2), (x+s, w/2), (x+s*.5, w/2)), m, 'mark2', .010)
    up = M.Rotation(math.pi, 4, 'Z'); dn = M.Rotation(math.pi, 4, 'X')          # up: readable with the nose away from the reader
    T = M.Translation
    roundel(T((-(GX+.62), -.26, 0))@up, .44); put(text('26', .74), T((GX+.62, -.26, 0))@up, 'mark', .008)
    roundel(T((GX+.70, -.12, 0))@dn, .33); put(text('26', .52), T((-(GX+.70), -.12, 0))@dn, 'mark', .008)
    for s in (1, -1):
        put(text('XF-26', .30), T((s*(BX+.45), 2.08, .06))@frame((0, 0, 0), (0, s, 0), (0, 0, 1)), 'mark', .008)
        hazard(T((s*(SPAN-.17), LE+1.02, 0))@M.Rotation(math.pi/2, 4, 'Z'), .18, .78, 5)
        hazard(T((s*1.055, 2.14, 0))@M.Rotation(math.radians(90-s*8), 4, 'Z'), .15, .62, 5)
def build():
    body(); moving(); hub(); loads(); marks(); col = bpy.context.scene.collection
    return {n: finish(n, PIV[n], col) for n in list(PARTS)}
def report(o):
    dg = bpy.context.evaluated_depsgraph_get(); n = 0; lo = [9e9]*3; hi = [-9e9]*3
    for x in o.values():
        e = x.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); n += len(m.loop_triangles)
        for v in m.vertices: p = x.matrix_world@v.co; lo = [min(a, b) for a, b in zip(lo, p)]; hi = [max(a, b) for a, b in zip(hi, p)]
        e.to_mesh_clear()
    print('TRIS', n, 'SIZE', [round(b-a, 2) for a, b in zip(lo, hi)], 'MIN', [round(a, 2) for a in lo], 'parts', sorted(o))
