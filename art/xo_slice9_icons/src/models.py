"""The singularity torpedo. Nose = +X, up = +Z. Built round a short glass drum (object name 'glass'): pictures.py paints the core into it."""
from kit import *
def pal():
    d = dict(forge=mat('forge', (84, 89, 99), .5, .25), iron=mat('iron', (50, 53, 60), .5, .25), edge=mat('edge', (150, 154, 160), .42, .3), ox=mat('ox', (96, 34, 32), .55), black=mat('black', (24, 25, 28), .5, .2), haz=mat('haz', (196, 150, 40), .55, stripes=((26, 26, 27), .5)), ink=mat('ink', (206, 204, 196), .8, mottle=0), glass=mat('glass', (12, 11, 14), .3, mottle=0), hot=mat('hot', (255, 176, 140), glow=1.0))
    return type('P', (), d)
def bolts(P, r, m): [ball(*q, r, m, 10) for q in P]
def spin(o, a): o.matrix_world = __import__('mathutils').Matrix.Rotation(math.radians(a), 4, 'X') @ o.matrix_world; return o
def nose(p):
    # A recessed fuze, its lock ring, and overlapping tapered armour shoes.
    lathe([(6.35, .05), (6.2, .16), (5.2, .62), (4.3, .92), (3.75, 1.04)], p.iron)
    lathe([(5.55, .50), (5.5, .56), (5.2, .68), (5.15, .62)], p.edge)
    ring(5.32, .655, .105, .08, p.iron)
    lathe([(5.12, .68), (5.06, .74), (4.98, .76), (4.95, .69)], p.black)
    lathe([(3.98, 1.02), (3.93, 1.10), (3.78, 1.14), (3.7, 1.02)], p.iron)
    lathe([(3.8, 1.10), (3.75, 1.20), (3.35, 1.28), (3.3, 1.18)], p.ox)
    ring(3.43, 1.285, .11, .13, p.iron)
    for i in range(10):
        a = math.radians(i * 36 + 9)
        def section(x, r, span):
            return [(x, radius * math.cos(a + t), radius * math.sin(a + t))
                    for radius, direction in ((r, 1), (r - .12, -1))
                    for t in (j * span * direction / 4 for j in range(-4, 5))]
        loft([section(3.95, 1.085, .26), section(4.04, 1.075, .302),
              section(4.84, .82, .302), section(4.99, .755, .20)],
             p.forge, 'shoe', .016)
        bolts([(4.12, 1.05 * math.cos(a), 1.05 * math.sin(a))], .055, p.black)
        spin(box(3.51, 3.70, -.09, .09, 1.20, 1.265, p.iron, .018), i * 36 - 81)

def torpedo():
    p = pal()
    nose(p)
    for x, r in ((2.95, 1.46), (-.75, 1.46)): lathe([(x - .36, r - .22), (x - .30, r), (x + .30, r), (x + .36, r - .22)], p.edge); bolts([(x, r * math.cos(a), r * math.sin(a)) for a in [math.radians(v) for v in range(15, 375, 30)]], .07, p.iron)
    lathe([(-.45, 1.12), (2.65, 1.12)], p.glass, seg=56).name = 'glass'; lathe([(2.45, 1.16), (2.5, 1.24), (2.62, 1.24), (2.66, 1.1)], p.black); lathe([(-.46, 1.1), (-.42, 1.24), (-.30, 1.24), (-.25, 1.16)], p.black)
    # Leave the broad faces open in both the pitched item and orthographic card.
    for a in (72, 126, 234, 306):
        spin(box(-.7, 2.9, -.15, .15, 1.23, 1.50, p.iron, .045), a - 90)
        spin(box(.02, 2.18, -.07, .07, 1.45, 1.535, p.forge, .02), a - 90)
        for x, sign in ((-.45, 1), (2.65, -1)):
            profile = [(x + sign * dx, z) for dx, z in
                       ((0, 1.05), (.70, 1.16), (.53, 1.56), (.37, 1.62), (0, 1.62))]
            spin(ex(profile, -.24, .24, p.edge, .045), a - 90)
            spin(box(x + .22 * sign - .09, x + .22 * sign + .09,
                     -.13, .13, 1.59, 1.64, p.iron, .015), a - 90)
    for x in (-.96, 3.16):
        ring(x, 1.475, .10, .09, p.iron)
    lathe([(-1.05, 1.18), (-1.1, 1.34), (-3.55, 1.34), (-3.65, 1.2)], p.forge); ring(-1.42, 1.38, .26, .1, p.haz); ring(-3.25, 1.40, .30, .1, p.ox)
    for a in (30, 90, 150, 210, 330): spin(ex([(-1.75, 1.30), (-2.95, 1.30), (-2.85, 1.46), (-1.85, 1.46)], -.30, .30, p.iron, .04), a - 90); [spin(box(-2.75 + i * .22, -2.65 + i * .22, -.22, .22, 1.44, 1.49, p.black, .01), a - 90) for i in range(4)]
    lathe([(-3.6, 1.22), (-3.75, 1.05), (-4.35, 1.05), (-4.45, .95)], p.iron); [ring(x, 1.10, .12, .1, p.edge) for x in (-3.92, -4.18)]
    for a in (45, 135, 225, 315): c = (.62 * math.cos(math.radians(a)), .62 * math.sin(math.radians(a))); lathe([(-4.4, .40), (-4.6, .46), (-5.2, .50), (-5.35, .46)], p.black, *c); lathe([(-5.28, .36), (-5.3, .36)], p.hot, *c)
    for a in (45, 135, 225, 315):                          # square tail in a box
        spin(ex([(-3.3, 1.2), (-4.05, 2.35), (-5.05, 2.35), (-4.75, 1.0)], -.09, .09, p.forge, .03), a - 90); spin(box(-5.1, -4.0, -.42, .42, 2.28, 2.44, p.ox, .04), a - 90)
    for a in (45, 135, 225, 315):
        spin(ex([(-4.75, 1.28), (-4.65, 2.22), (-4.15, 2.22), (-3.54, 1.28)],
                -.107, .107, p.iron, .02), a - 90)
        spin(box(-4.81, -3.48, -.16, .16, 1.22, 1.37, p.edge, .03), a - 90)
    for x, w in ((-2.85, .32), (-2.43, .14), (-2.19, .40)):
        box(x, x + w, 1.333, 1.351, .045, .12, p.ink, .005)
MODELS = {'torpedo': torpedo}
