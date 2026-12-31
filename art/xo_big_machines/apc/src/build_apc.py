"""Troop carrier "Mastiff": parametric model.   blender -b --factory-startup --python src/build_apc.py [-- --save]
Front -Y, up Z, left = +X. Numbers here are model units (about real metres); kit.K = .72 turns them into game units (1 = 1 tile, soldier 1.25)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R, WY, WX, WW = .56, (-1.43, 1.50), 1.155, .44          # wheel radius, axles, middle of the tyre, width
ROOF, SIDE, FL = 1.48, 1.40, .15          # roof, half width, floor
TUR = (0, .98, ROOF+.05); PIT = (0, .52, ROOF+.315)        # turret ring, elevation axis
MG = (0, -.93, ROOF+.470); GUNZ = ROOF+.28                       # rotary cluster, main bore height
RAMP = (0, 2.43, FL); HATCH = (0, 2.02, ROOF+.02); DOOR = (1.40, -.39, .3)
CH0, CH1 = V((SIDE, 0, 1.0)), V((1.13, 0, ROOF)); CHN = V((ROOF-1.0, 0, SIDE-1.13)).normalized()      # upper chamfer of the slab sides
GL0, GL1 = V((0, -2.42, .42)), V((0, -1.22, 1.00)); GLU = (GL1-GL0).normalized(); GLN = V((0, -GLU.z, GLU.y))
NOSE = [(-2.46, .13), (-2.56, .30), (-2.42, .42), (-1.22, 1.00), (-.95, 1.33), (-.64, ROOF), (2.08, ROOF), (2.36, 1.22), (2.43, .16), (2.34, .10), (-2.2, .10)]
SPON = [(-2.24, .30), (-2.42, .52), (-2.36, .74), (-1.94, 1.16), (-1.10, 1.24), (-.74, ROOF), (2.08, ROOF), (2.36, 1.22), (2.42, .50), (2.30, .15), (-2.0, .15)]
def arch(y, g=0.): return [(y-.69-g, -.2), (y-.69-g, .64), (y-.40-g*.6, 1.13+g), (y+.40+g*.6, 1.13+g), (y+.69+g, .64), (y+.69+g, -.2)]
def spon(g=0., x0=.60):          # one side box, g = grown outwards
    bm = side(SPON, x0, SIDE+g); cut(bm, CH0+CHN*g, CHN); cut(bm, (SIDE+g, -2.20, 0), (.55, -.62, 0)); cut(bm, (SIDE+g, 2.14, 0), (.50, .72, 0)); return bm

def hull():
    cav = side([(-1.90, FL), (-1.90, .46), (-1.10, .88), (-.88, 1.18), (-.70, 1.43), (1.98, 1.43), (2.20, 1.19), (2.20, FL)], -.775, .775); cut(cav, (.72, -.80, 0), (.8, -.6, 0)); cut(cav, (-.72, -.80, 0), (-.8, -.6, 0))
    bay = side([(-.71, FL+.005), (-.71, 1.424), (.78, 1.424), (.78, FL+.005)], -1.31, 1.31); cut(bay, CH0-CHN*.09, CHN); cut(bay, V((-CH0.x, 0, CH0.z))-V((-CHN.x, 0, CHN.z))*.09, (-CHN.x, 0, CHN.z))
    ops = [('+', side(NOSE, -.80, .80)), ('+', spon()), ('+', mirror(spon())), ('-', cav), ('-', bay)]
    for y in WY:
        for s in (0, 1): w = side(arch(y), .745 if y < 0 else .80, 1.7); ops.append(('-', mirror(w) if s else w))
    ops.append(('-', box(-.62, .62, 1.90, 2.8, FL-.004, 1.7))); d = side([(-.71, FL), (-.71, 1.33), (-.05, 1.33), (-.05, FL)], 1.0, 1.8); ops.append(('-', d))      # rear opening through the roof edge, side door
    for a, b in ((-.57, -.33), (-.27, -.03), (.03, .27), (.33, .57)): ops.append(('-', side([(-1.30, 1.095), (-1.07, 1.095), (-.965, 1.215), (-1.25, 1.215)], a, b)))      # four vision slits
    bm = solid(ops); bev(bm, .016, 2, 20)
    for f in bm.faces:           # what looks inwards is interior colour
        c, n = f.calc_center_median(), f.normal; ins = abs(c.x) < 1.33 and .15 < c.z < 1.45 and -1.99 < c.y < 2.2 and c.dot(n)-V((0, .3, .8)).dot(n) < 0 and not (c.y < -.95 and c.z > .37+(c.y+2.42)*.483)
        f.material_index = ID['inside'] if ins and not any(abs(c.y-y) < .72 and abs(c.x) > (.735 if y < 0 else .79) for y in WY) else ID['dark'] if any(abs(c.y-y) < .72 and .735 < abs(c.x) < 1.38 and c.z < 1.15 and V((0, c.y-y, c.z-.45)).dot(n)+(c.x*n.x if abs(c.x) < .76 else 0)*-9 < .0 for y in WY) or n.z < -.9 and c.z < .3 else 0
    add('hull', bm, keep=True); P = 'hull'
    # glass, hood and shutters of the slit
    add(P, side([(-1.10, 1.07), (-1.06, 1.07), (-.945, 1.235), (-.985, 1.235)], -.60, .60), 'glass', 0)
    add(P, side([(-1.185, 1.225), (-1.16, 1.305), (-.93, 1.435), (-.56, ROOF+.06), (-.50, ROOF-.02), (-1.0, 1.215)], -.72, .72), 'hull2', .018)      # brow
    add(P, side([(-1.215, 1.0), (-1.235, 1.055), (-1.135, 1.095), (-1.09, 1.07)], -.66, .66), 'hull2', .010)
    for x in (-.62, -.30, 0, .30, .62): add(P, side([(-1.16, 1.08), (-1.20, 1.23), (-1.02, 1.23), (-1.06, 1.08)], x-.024, x+.024), 'hull', .008)
    for x in (-.45, .45): add(P, side([(-1.09, 1.35), (-.62, ROOF+.09), (-.62, ROOF), (-1.04, 1.33)], x-.022, x+.022), 'hull', .006)
    # glacis: big centre plate, side strips, lower nose
    g = lambda x, t: (x, t); L = (GL1-GL0).length
    plate(P, GL0, (1, 0, 0), GLU, [(-.50, .10), (.50, .10), (.60, L-.16), (.54, L-.06), (-.54, L-.06), (-.60, L-.16)], .030)
    plate(P, GL0+GLU*.42+GLN*.03, (1, 0, 0), GLU, [(-.27, 0), (.27, 0), (.30, .44), (-.30, .44)], .022)        # driver / engine access
    for x in (-.18, .18): add(P, box(-.03, .03, -.045, .045, 0, .03).copy(), 'steel', .006) if False else plate(P, GL0+GLU*.86+GLN*.045+V((x, 0, 0)), (1, 0, 0), GLU, [(-.05, -.02), (.05, -.02), (.05, .02), (-.05, .02)], .03, 'steel', .006)
    bolts(P, [GL0+GLU*t+GLN*.030+V((s*(.44+.09*t/L), 0, 0)) for t in (.17, .38, .60, .82, 1.02) for s in (-1, 1)], GLN)
    # nose: lamp boxes low, tow shackles, plough lip
    add(P, side([(-2.60, .18), (-2.62, .29), (-2.50, .34), (-2.40, .12)], -.40, .40), 'hull', .014)
    for s in (-1, 1):
        x = s*.60; bm = solid([('+', side([(-2.58, .17), (-2.60, .37), (-2.44, .45), (-2.30, .12)], *sorted((s*.42, s*.79)))), ('-', box(x-.135, x+.135, -2.9, -2.535, .205, .335))]); add(P, bm, 'hull2', .010)
        add(P, box(x-.14, x+.14, -2.545, -2.525, .20, .34), 'dark', 0)
        for dx in (-.066, .066): add(P, lathe([(.050, 0), (.052, .018), (.043, .020), (.040, .008), (0, .012)], (x+dx, -2.545, .27), (0, -1, 0), 12), 'steel', 0); add(P, lathe([(.041, 0), (.030, .010), (0, .014)], (x+dx, -2.551, .27), (0, -1, 0), 12), 'lamp', 0)
        for z in (.235, .270, .305): add(P, box(x-.14, x+.14, -2.603, -2.588, z-.007, z+.007), 'dark', 0)
        tube(P, [(s*.30, -2.60, .245), (s*.30, -2.665, .245), (s*.24, -2.685, .245), (s*.18, -2.665, .245), (s*.18, -2.60, .245)], .018, 'orange', 6)
    add(P, side([(-2.655, .055), (-2.70, .10), (-2.68, .165), (-2.52, .205), (-2.36, .09)], -.90, .90), 'dark', .016)       # blunt ram edge
    for s in (-1, 1): add(P, side([(-2.62, .06), (-2.66, .10), (-2.64, .20), (-2.40, .30), (-2.30, .10)], *sorted((s*.80, s*.93))), 'steel', .014)
    bolts(P, [(x, -2.692, .13) for x in (-.70, -.42, -.14, .14, .42, .70)], (0, -1, .3), .020, .012)
    add(P, box(-.80, .80, -2.50, -2.42, .385, .43), 'dark', .008)
    # fender shoulders over the front wheels
    plate(P, (0, -1.94, 1.16), (1, 0, 0), V((0, .84, .08)), [(.86, .05), (1.24, .05), (1.33, .16), (1.33, .74), (.86, .76)], .024, both=True)
    plate(P, (0, -2.36, .74), (1, 0, 0), V((0, .42, .42)), [(.86, .07), (1.10, .07), (1.28, .28), (1.28, .52), (.86, .52)], .018, 'hull2', both=True)
    # arch lips: angular eyebrow over every wheel, hides the top of the tyre
    for y in WY:
        o, i = [(y-.80, .46), (y-.80, .68), (y-.47, 1.20), (y+.47, 1.20), (y+.80, .68), (y+.80, .46)], [(y+.685, .46), (y+.685, .64), (y+.375, 1.035), (y-.375, 1.035), (y-.685, .64), (y-.685, .46)]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5)): add(P, side([o[a], o[b], i[5-b], i[5-a]], SIDE-.12, SIDE+.04), 'hull', .012, 1, True)
        bolts(P, [(SIDE+.04, y+t, 1.115) for t in (-.30, -.10, .10, .30)], (1, 0, 0), .014, .010, 'steel', True)
    # slab side: skirt, armour panels, side slit
    add(P, side([(-.72, .10), (-.72, .165), (.79, .165), (.79, .10)], SIDE-.16, SIDE+.02), 'dark', .012, 1, True)
    X = lambda pts, h, mat='hull', b=False, w=.012: add(P, side(pts, SIDE-.03, SIDE+h), mat, w, 1, b)
    X([(.03, .27), (.67, .27), (.67, .66), (.52, .96), (.03, .96)], .035)      # right side has no door: two panels
    bm = side([(-.60, .27), (-.02, .27), (-.02, .96), (-.45, .96), (-.60, .66)], SIDE-.03, SIDE+.035); add(P, mirror(bm), 'hull', .012); bm = side([(.03, .27), (.67, .27), (.67, .66), (.52, .96), (.03, .96)], SIDE-.03, SIDE+.035); add(P, mirror(bm), 'hull', .012)
    for s in (1, -1):
        N = (s, 0, 0); bolts(P, [(s*(SIDE+.035), y, z) for y in (.09, .30, .47) for z in (.33, .90)], N); 
        if s < 0: bolts(P, [(s*(SIDE+.035), y, z) for y in (-.42, -.08) for z in (.33, .90)], N)
    c = [(-(SIDE+.055), -.50+t*1.06, .80-.17*math.sin(math.pi*t)) for t in (0, .12, .25, .4, .5, .6, .75, .88, 1)]; tube(P, c, .020, 'steel', 6)
    for q in (c[0], c[-1]): add(P, box(-SIDE-.09, -SIDE-.03, q[1]-.035, q[1]+.035, q[2]-.045, q[2]+.045), 'dark', .008)
    # chamfer: stowage bins and louvres behind the turret line, rail for the door
    cu = V((0, 1, 0)); cv = (CH1-CH0).normalized(); cl = (CH1-CH0).length
    for s in (1, -1):
        o = V((s*CH0.x, 0, CH0.z)); v = V((s*cv.x, 0, cv.z)); u = cu if s > 0 else -cu; sy = 1 if s > 0 else -1
        def C(y0, y1, v0, v1, h, mat='hull', w=.01, top=1.): plate(P, o, u, v, [(min(sy*y0, sy*y1), v0), (max(sy*y0, sy*y1), v0), (max(sy*y0, sy*y1), v1), (min(sy*y0, sy*y1), v1)], h, mat, w, False, -.02, top)
        C(1.06, 1.92, .07, cl-.07, .045)
        for i in range(7): C(1.13+i*.105, 1.19+i*.105, .12, cl-.12, .066, 'dark', .006)
        if s < 0: C(-.60, .92, .08, cl-.08, .10, 'hull2', .016, .97); [C(y, y+.05, .05, cl-.04, .115, 'dark', .006) for y in (-.40, .13, .66)]
        else: C(.02, .94, .05, cl-.05, .022, 'hull', .008); C(.10, .86, .14, .20, .036, 'dark', .006); C(.10, .86, cl-.20, cl-.14, .036, 'dark', .006)      # low: the open door passes here
        add(P, cyl((s*1.31, 1.98, 1.20), (s*1.31, 2.34, 1.27), .055, .055, 10), 'steel', .0); add(P, cyl((s*1.31, 2.30, 1.262), (s*1.31, 2.36, 1.274), .064, .064, 10), 'dark', 0)      # exhaust
    add(P, box(SIDE-.02, SIDE+.05, -.72, .74, 1.018, 1.045), 'steel', .006); add(P, box(SIDE-.02, SIDE+.05, -.72, .74, .165, .19), 'steel', .006)
    # roof: raised spine with the two turret rails, hatch, vents
    add(P, flat([(-.70, 0), (-.52, -.20), (.52, -.20), (.70, 0), (.70, 1.90), (.56, 2.0), (-.56, 2.0), (-.70, 1.90)], ROOF-.02, ROOF+.030, .985), 'hull', .012)
    for s in (-1, 1): add(P, box(*sorted((s*.585, s*.655)), -.06, 1.92, ROOF, ROOF+.066), 'dark', .010); bolts(P, [(s*.62, y, ROOF+.066) for y in (.05, .30, 1.70, 1.85)], (0, 0, 1), .018, .010)
    add(P, lathe([(.20, 0), (.20, .035), (.17, .06), (0, .068)], (-.30, -.42, ROOF-.005), (0, 0, 1), 8), 'hull', .008); add(P, box(-.36, -.24, -.23, -.17, ROOF, ROOF+.05), 'steel', .008)
    add(P, lathe([(.26, 0), (.26, .022), (.225, .030), (.20, .012)], (-.30, -.42, ROOF-.005), (0, 0, 1), 16), 'dark', 0)
    for s in (-1, 1):        # add-on armour on both roof edges, gaps between the plates
        for a, b in ((-.52, .22), (.30, 1.06)): add(P, flat([(s*.75, a+.05), (s*.80, a), (s*1.05, a), (s*1.09, a+.05), (s*1.09, b-.05), (s*1.05, b), (s*.80, b), (s*.75, b-.05)][::s], ROOF-.02, ROOF+.040, .97), 'hull2', .010); bolts(P, [(s*x, y, ROOF+.040) for x in (.81, 1.03) for y in (a+.07, b-.07)], (0, 0, 1), .018, .010)
    for i in range(2):       # two jerry cans, lying
        y = 1.32+i*.30; add(P, box(.78, 1.10, y-.12, y+.12, ROOF-.01, ROOF+.098), 'hull', .020); add(P, box(.84, 1.04, y-.075, y+.075, ROOF+.08, ROOF+.107), 'hull2', .008); add(P, cyl((.76, y+.06, ROOF+.06), (.73, y+.06, ROOF+.06), .026, .026, 8), 'steel', 0)
    for x in (.86, 1.02): add(P, box(x-.018, x+.018, 1.17, 1.77, ROOF-.01, ROOF+.113), 'dark', .005)
    add(P, cyl((-.94, 1.18, ROOF+.058), (-.94, 1.78, ROOF+.058), .068, .068, 12), 'tarp', .0); [add(P, cyl((-.94, y-.018, ROOF+.058), (-.94, y+.018, ROOF+.058), .073, .073, 12), 'dark', 0) for y in (1.32, 1.64)]     # rolled tarpaulin
    for i in range(3): add(P, side([(-.50, ROOF-.01), (-.50, ROOF+.075), (-.45, ROOF+.095), (-.36, ROOF+.05), (-.36, ROOF-.01)], .14+i*.15, .26+i*.15), 'hull2', .008); add(P, box(.155+i*.15, .245+i*.15, -.508, -.495, ROOF+.018, ROOF+.066), 'glass', 0)      # periscopes
    # rear: frame of the opening, lights, steps, jerrycans
    for s in (-1, 1):
        add(P, side([(2.30, .18), (2.30, 1.18), (2.42, 1.18), (2.50, .18)], *sorted((s*.63, s*.72))), 'hull2', .012)
        add(P, box(*sorted((s*.80, s*1.10)), 2.34, 2.45, .46, .80), 'hull2', .014); add(P, box(*sorted((s*.84, s*.93)), 2.44, 2.462, .70, .76), 'red', .004); add(P, box(*sorted((s*.97, s*1.06)), 2.44, 2.462, .70, .76), 'orange', .004)
        add(P, box(*sorted((s*.86, s*1.06)), 2.42, 2.53, .84, 1.10), 'dark', .02)
        tube(P, [(s*.92, 2.44, .24), (s*.92, 2.52, .24), (s*.76, 2.52, .24), (s*.76, 2.44, .24)], .017, 'orange', 6)

BZ = .40          # top of the bench
def interior():
    P = 'inside'; add(P, box(-.77, .77, -.71, 2.38, FL-.005, FL+.022), 'steel', .004); add(P, box(-1.28, 1.28, -.70, .77, FL-.01, FL+.016), 'dark', .004)
    for i in range(9): add(P, box(-.30, .30, -.40+i*.30, -.36+i*.30, FL+.022, FL+.032), 'dark', 0)
    for s in (-1, 1):
        a, b = sorted((s*.44, s*.785)); add(P, box(a, b, -.02, 2.10, BZ-.075, BZ-.035), 'hull2', .010); add(P, box(*sorted((s*.75, s*.785)), -.02, 2.10, BZ-.04, BZ+.50), 'hull2', .010)
        for i in range(3): y = .30+i*.68; add(P, box(*sorted((s*.47, s*.75)), y-.27, y+.27, BZ-.035, BZ), 'orange' if False else 'gun', .012); add(P, box(*sorted((s*.735, s*.755)), y-.24, y+.24, BZ+.04, BZ+.48), 'gun', .012); add(P, box(*sorted((s*.44, s*.50)), y-.30, y-.26, FL, BZ-.07), 'steel', .004)
        add(P, box(*sorted((s*.30, s*.36)), -.70, 1.95, 1.405, 1.435), 'lamp', .004); tube(P, [(s*.20, -.6, 1.385), (s*.20, 1.95, 1.385)], .012, 'steel', 6)
    add(P, box(-.19, .19, -1.10, -.72, FL, .40), 'gun', .02); add(P, box(-.19, .19, -.78, -.70, .38, .92), 'gun', .02); add(P, side([(-1.54, .50), (-1.47, .70), (-1.28, .79), (-1.22, .58)], -.62, .62), 'dark', .012); add(P, lathe([(.10, 0), (.13, .012), (.10, .024)], (0, -1.21, .72), (0, 1, .5), 12), 'gun', 0)

def door():
    P = 'side_door'; bm = solid([('+', spon(.050, 1.05)), ('-', spon(-.03, .5))]); cut(bm, (0, -.725, 0), (0, -1, 0)); cut(bm, (0, -.035, 0), (0, 1, 0)); cut(bm, (0, 0, 1.345), (0, 0, 1)); cut(bm, (0, 0, .185), (0, 0, -1)); add(P, bm, 'hull', .014)
    add(P, side([(-.60, .36), (-.60, .68), (-.48, .92), (-.11, .92), (-.11, .36)], SIDE+.03, SIDE+.075), 'hull', .014); add(P, box(SIDE+.07, SIDE+.105, -.21, -.17, .52, .76), 'steel', .008)
    plate(P, CH0+CHN*.05, (0, 1, 0), CH1-CH0, [(-.60, .08), (-.18, .08), (-.18, .20), (-.60, .20)], .016, 'glass', .004)
    bolts(P, [(SIDE+.075, y, z) for y in (-.54, -.34) for z in (.42, .62)], (1, 0, 0))

def ramp():
    P = 'ramp'; s = lambda p: p
    add(P, side([(2.379, .175), (2.325, 1.15), (2.385, 1.15), (2.460, .175)], -.605, .605), 'hull', .012)
    add(P, side([(2.44, .32), (2.395, 1.08), (2.425, 1.08), (2.482, .32)], -.50, .50), 'hull', .014)
    for i in range(6): add(P, side([(2.372-.0585*(.10+i*.14)/1.05*1.0, .33+i*.14), (2.369-.0585*(.10+i*.14)/1.05, .37+i*.14), (2.350-.0585*(.10+i*.14)/1.05, .37+i*.14), (2.353-.0585*(.10+i*.14)/1.05, .33+i*.14)], -.52, .52), 'steel', 0)
    for x in (-.36, .36): add(P, cyl((x-.07, 2.43, .175), (x+.07, 2.43, .175), .036, .036, 8), 'steel', 0)
    add(P, box(-.10, .10, 2.44, 2.475, .92, 1.0), 'dark', .008); tube(P, [(-.40, 2.43, .94), (-.40, 2.475, .94), (-.40, 2.48, .74), (-.40, 2.45, .74)], .012, 'steel', 6)

def hatch():
    P = 'rear_hatch'; add(P, side([(2.03, 1.42), (2.03, ROOF+.03), (2.10, ROOF+.03), (2.395, 1.245), (2.40, 1.16), (2.33, 1.16), (2.30, 1.215), (2.06, 1.42)], -.612, .612), 'hull', .008)
    for x in (-.38, .38): add(P, cyl((x-.08, 2.025, ROOF+.03), (x+.08, 2.025, ROOF+.03), .030, .030, 8), 'steel', 0)
    add(P, side([(2.14, ROOF-.02), (2.15, ROOF+.03), (2.36, 1.315), (2.33, 1.26)], -.42, .42), 'hull2', .010)

def wheel(name):       # modelled round the origin, axle along X, outside = +X
    P = name; h = WW/2; n = 28
    add(P, lathe([(.27, -h+.03), (.46, -h), (.500, -h+.035), (.515, -h*.45), (.515, h*.45), (.500, h-.035), (.46, h), (.335, h-.004), (.320, h-.03)], (0, 0, 0), (1, 0, 0), n), 'tyre', 0)
    for i in range(14):
        for s in (-1, 1):
            a = 2*math.pi*(i+(.5 if s > 0 else 0))/14; q = [(-.066, .014), (.050, .014), (.100, h+.008), (-.016, h+.008)]; q = q if s > 0 else [(x, -y) for x, y in q[::-1]]
            add(P, move(poly(q, .500, R, None, .88), M.Rotation(a, 4, 'X')@M(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))), 'tyre', 0)
    add(P, lathe([(.335, h-.03), (.335, h+.004), (.312, h+.010), (.296, h-.012), (.150, h+.012), (.140, h+.030), (.080, h+.036), (.072, h+.050), (0, h+.050)], (0, 0, 0), (1, 0, 0), 20), 'hull2', 0)      # closed hub disc
    add(P, lathe([(0, -h+.02), (.28, -h+.02), (.28, -h+.05)], (0, 0, 0), (1, 0, 0), 14), 'dark', 0)
    for i in range(10): a = 2*math.pi*i/10; add(P, cyl((h-.02, .235*math.cos(a), .235*math.sin(a)), (h+.020, .235*math.cos(a), .235*math.sin(a)), .024, .020, 6), 'steel', 0)

def chute(part, pts, w, h):       # flexible belt chute: links with a small gap in width
    pts = [V(p) for p in pts]; q = [pts[0]+(pts[1]-pts[0])*0] ; n = 0
    for a, b in zip(pts, pts[1:]):
        for t in (0, .5):
            p0, p1 = a.lerp(b, t), a.lerp(b, t+.5); d = (p1-p0).normalized(); sd = d.cross(V((0, 0, 1))).normalized(); up = sd.cross(d); k = 1 if n % 2 else .84; n += 1
            m = M(((sd.x, up.x, d.x, p0.x), (sd.y, up.y, d.y, p0.y), (sd.z, up.z, d.z, p0.z), (0, 0, 0, 1))); add(part, poly([(-w/2*k, -h/2*k), (w/2*k, -h/2*k), (w/2*k, h/2*k), (-w/2*k, h/2*k)], -.004, (p1-p0).length+.004, m), 'brass' if n % 2 else 'dark', 0)

def turret():
    P = 'turret'; x, y, z = TUR
    add(P, lathe([(.52, -.03), (.52, .025), (.49, .055), (0, .055)], TUR, (0, 0, 1), 24), 'dark', 0)
    base = [(-.42, -.60), (-.18, -.66), (.18, -.66), (.42, -.60), (.60, -.18), (.60, .34), (.46, .70), (-.46, .70), (-.60, .34), (-.60, -.18)]
    bm = flat([(a, y+b) for a, b in base], z+.045, z+.40); cut(bm, (0, y-.66, z+.16), (0, -.60, .80)); cut(bm, (0, y+.20, z+.40), (0, .30, .95))
    for s in (-1, 1): cut(bm, (s*.60, y, z+.15), (s*.72, 0, .69))
    slot = box(-.205, .205, y-.90, y-.12, z+.03, z+.60); add(P, solid([('+', bm), ('-', slot)]), 'hull', .014, 2)
    for s in (-1, 1):
        add(P, side([(y-.58, z+.06), (y-.60, z+.20), (y-.34, z+.37), (y-.10, z+.37), (y-.10, z+.06)], *sorted((s*.212, s*.275))), 'hull', .012); add(P, cyl((s*.27, PIT[1], PIT[2]), (s*.315, PIT[1], PIT[2]), .085, .075, 12), 'steel', 0)
        for i in range(3):       # smoke launchers, fanned
            d = V((s*(.50+.22*i), -.85+.12*i, .42)).normalized(); p = V((s*(.52+.02*i), y-.24+i*.115, z+.20)); add(P, cyl(p, p+d*.15, .036, .036, 10), 'dark', 0)
        if s < 0: add(P, box(-.63, -.53, y+.10, y+.46, z+.07, z+.23), 'hull2', .014)
    add(P, box(.52, .82, y-.02, y+.46, z+.10, z+.37), 'hull2', .020); add(P, box(.50, .84, y+.08, y+.12, z+.09, z+.38), 'dark', .005); add(P, box(.50, .84, y+.32, y+.36, z+.09, z+.38), 'dark', .005); add(P, box(.815, .832, y+.16, y+.28, z+.17, z+.29), 'orange', .004)
    chute(P, [(.67, y-.0, z+.30), (.67, y-.10, z+.335), (.65, y-.20, z+.385), (.59, y-.29, z+.43), (.49, y-.37, z+.46), (.38, y-.43, z+.465), (.27, y-.47, z+.445), (.17, y-.49, z+.42)], .13, .062)
    add(P, box(-.38, .38, y+.66, y+.84, z+.09, z+.27), 'hull2', .016); [add(P, box(a-.018, a+.018, y+.65, y+.852, z+.08, z+.282), 'dark', .005) for a in (-.24, .24)]
    add(P, cyl((-.28, y+.12, z+.35), (-.28, y+.12, z+.44), .06, .05, 10), 'dark', 0); add(P, side([(y-.0, z+.43), (y-.02, z+.57), (y+.22, z+.59), (y+.25, z+.43)], -.37, -.19), 'hull', .014); add(P, box(-.355, -.205, y-.022, y-.005, z+.465, z+.55), 'glass', 0)     # sight head
    for s, h in ((-1, .85), (1, .62)): add(P, cyl((s*.50, y+.56, z+.25), (s*.50, y+.56, z+.33), .024, .018, 8), 'dark', 0); add(P, cyl((s*.50, y+.56, z+.33), (s*.50, y+.60, z+.33+h), .007, .004, 5), 'dark', 0)

def mount():           # one shroud, two muzzles
    P = 'mount'; y0, y1 = PIT[1], -.80; zc = PIT[2]
    add(P, cyl((-.20, y0, zc), (.20, y0, zc), .155, .155, 16), 'dark', .008)
    sec = [(-.17, zc-.105), (-.105, zc-.165), (.105, zc-.165), (.17, zc-.105), (.17, zc+.10), (.115, zc+.235), (-.115, zc+.235), (-.17, zc+.10)]
    bm = cross(sec, y1, y0-.02); cut(bm, (0, y1+.10, zc+.235), (0, -.55, .84)); cut(bm, (0, y1, zc-.05), (0, -.90, -.42)); cut(bm, (0, y0-.10, zc+.235), (0, .5, .86))
    st = -.46; bm = solid([('+', bm), ('-', box(-.4, .4, -1.6, st, zc+.035, zc+.6))])
    hole = cyl((0, y1-.3, GUNZ), (0, y1+.32, GUNZ), .098, .098, 16); h2 = cyl((0, st-.3, MG[2]), (0, st+.34, MG[2]), .094, .094, 14); add(P, solid([('+', bm), ('-', hole), ('-', h2)]), 'hull', .012, 2)
    add(P, lathe([(.094, 0), (.112, 0), (.112, .05), (.094, .05)], (0, st+.012, MG[2]), (0, -1, 0), 14), 'dark', 0); add(P, lathe([(.098, 0), (.128, 0), (.120, .05), (.098, .05)], (0, y1+.02, GUNZ), (0, -1, 0), 16), 'dark', 0)      # collars
    for s in (-1, 1):
        add(P, side([(y1+.05, zc-.115), (y1+.10, zc+.015), (st-.02, zc+.015), (st-.02, zc-.115)], *sorted((s*.165, s*.198))), 'hull2', .010); add(P, side([(st+.04, zc-.115), (st+.04, zc+.115), (y0-.20, zc+.115), (y0-.14, zc-.115)], *sorted((s*.165, s*.198))), 'hull2', .010)
        bolts(P, [(s*.198, y, zc+z) for y, z in ((y1+.12, -.08), (st-.07, -.08), (st+.09, -.08), (st+.09, .08), (y0-.26, -.08), (y0-.26, .08))], (s, 0, 0), .012, .008)
    for i in range(5): add(P, box(-.075, .075, st+.10+i*.085, st+.145+i*.085, zc+.225, zc+.246), 'dark', .004)         # cooling slots
    for i in range(3): add(P, box(-.10, .10, y1+.09+i*.075, y1+.125+i*.075, zc+.03, zc+.046), 'dark', .004)
    P = 'main_gun'; yb = -1.44
    add(P, lathe([(0, 0), (.080, 0), (.080, .62), (.066, .64), (.066, .84), (.100, .86), (.108, .88), (.108, 1.10), (.098, 1.125), (.056, 1.125), (.056, .95), (0, .95)], (0, yb+1.125, GUNZ), (0, -1, 0), 18), 'gun', 0)
    for s in (-1, 1):
        for k in range(2): add(P, box(*sorted((s*.098, s*.116)), yb+.055+k*.085, yb+.105+k*.085, GUNZ-.034, GUNZ+.034), 'dark', .004)
    P = 'mg'
    c = V((0, 0, MG[2])); add(P, lathe([(0, 0), (.030, 0), (.030, .60), (0, .60)], (0, MG[1], MG[2]), (0, 1, 0), 8), 'dark', 0)
    for i in range(6): a = 2*math.pi*i/6; q = V((.053*math.cos(a), 0, .053*math.sin(a)))+c; add(P, lathe([(.009, .05), (.012, 0), (.0215, 0), (.0215, .62)], q+V((0, MG[1], 0)), (0, 1, 0), 8), 'gun', 0)
    for y in (.05, .22, .38): add(P, lathe([(.040, y), (.084, y), (.084, y+.034), (.040, y+.034)], (0, MG[1], MG[2]), (0, 1, 0), 14), 'steel', 0)

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; hull(); interior(); door(); ramp(); hatch(); turret(); mount(); W = {}
    for k, y in zip('FR', WY):
        for s, x in (('L', WX), ('R', -WX)): W[f'wheel_{k}{s}'] = (x, y, R)
    for n in W: wheel(n)
    c = sc.collection; o = {n: finish(n, p, c) for n, p in (('hull', (0, 0, 0)), ('inside', (0, 0, 0)), ('side_door', DOOR), ('ramp', RAMP), ('rear_hatch', HATCH), ('turret', TUR), ('mount', PIT), ('main_gun', (0, PIT[1], GUNZ)), ('mg', MG))}
    for n, p in W.items():
        o[n] = finish(n, (0, 0, 0), c); o[n].location = V(p)*K
        if n.endswith('R'): o[n].rotation_euler.z = math.pi
    def par(a, b): bpy.context.view_layer.update(); a.parent = b; a.matrix_parent_inverse = b.matrix_world.inverted()
    par(o['mg'], o['mount']); par(o['main_gun'], o['mount']); par(o['mount'], o['turret'])
    for n in o:
        if n not in ('hull', 'mount', 'main_gun', 'mg'): par(o[n], o['hull'])
    def empty(n, p, b): e = bpy.data.objects.new(n, None); e.empty_display_size = .1; c.objects.link(e); e.location = V(p)*K; par(e, b)
    empty('muzzle_main', (0, -1.45, GUNZ), o['mount']); empty('muzzle_mg', (0, MG[1]-.02, MG[2]), o['mount']); empty('seat_driver', (0, -.90, .40), o['hull']); empty('exit_side', (1.95, -.39, 0), o['hull'])
    for i in range(6): empty(f'seat_{i+1}', ((1 if i % 2 else -1)*.515,   .30+(i//2)*.68, BZ), o['hull'])
    for i, x in enumerate((-.5, .5)): empty(f'exit_rear_{i+1}', (x, 3.6, 0), o['hull'])
    bpy.context.view_layer.update(); return o
SEAT, SX = -.207, .37          # seated figure: height offset and distance from the middle, game units
def report(o):
    dg = bpy.context.evaluated_depsgraph_get(); t = {n: len(x.evaluated_get(dg).data.polygons) for n, x in o.items()}; print('TRIS', sum(t.values()), t); pts = [x.matrix_world@v.co for x in o.values() for v in x.data.vertices]; print('SIZE', [(round(min(p[i] for p in pts), 3), round(max(p[i] for p in pts), 3)) for i in range(3)])
if __name__ == '__main__':
    o = build(); report(o)
    if '--save' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'apc.blend'), compress=True)
