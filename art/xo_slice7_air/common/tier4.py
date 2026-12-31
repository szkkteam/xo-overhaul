"""Tier 4 air weapons: hangar layers (400x120, nose right) and store icons (300x280, nose left), painted over vanilla's tier 3;
MAG and Rail turret on the vehicle paperdoll, painted over the Gauss and Plasma turret (same frame, so one overlay fits every hull).
python tier4.py [layers|icons|turrets|install]   -> ../tier4/out ; vanilla pictures from tmp/vanilla (scratch, never shipped)."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as gf
H = Path(__file__).resolve().parent; V = H / 'tmp/vanilla'; O = H.parent / 'tier4/out'; R = H.parents[2]
DOLL = R / 'mods/_xo_next/texture/strategy/ui/paperdoll/armour'
NAVY, HOT, WHITE = np.array([.42, .66, .98]), np.array([255, 158, 38.]), np.array([255, 244, 224.])
load = lambda p: np.asarray(Image.open(p).convert('RGBA')).astype(float).copy()
pic = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lum = lambda c: c @ np.array([.30, .59, .11])

def glow(c, w, l, core, hot=HOT):
    """light: the darker rim in the fusion colour, the core almost white"""
    k = np.clip(l / 255, 0, 1)[..., None]; g = hot * np.clip(k * 1.25, 0, 1); g = g + (WHITE - g) * sm(.35, 1.0, core)[..., None] * .92
    return c * (1 - w[..., None]) + g * w[..., None]

def fusion(a, nose=True):
    """white hull -> navy steel, green light -> fusion orange, red nose -> gunmetal"""
    c = a[..., :3]; r, g, b = c[..., 0], c[..., 1], c[..., 2]; l = lum(c)
    green = sm(8, 46, g - np.maximum(r, b) * 1.0); red = sm(18, 50, r - np.maximum(g, b))
    green = np.maximum(green, sm(.22, .5, gf(green, 1.5)) * sm(150, 215, g) * (a[..., 3] > 60))                      # the white core of a lamp belongs to the lamp
    hull = sm(34, 92, l) * (1 - green) * (1 - red)
    steel = (l[..., None] / 255) ** 1.10 * 255 * NAVY * .70 + 14 * np.array([.8, .9, 1.0]); hi = sm(214, 250, l)[..., None] * .35
    out = c * (1 - hull[..., None]) + (steel * (1 - hi) + c * hi) * hull[..., None]
    gun = (l / 90).clip(0, 2.4)[..., None] * np.array([62, 66, 74.]); out = out * (1 - red[..., None]) + gun * red[..., None]
    a[..., :3] = glow(out, green, g, np.minimum(r, b) / 215); return a

def paint(a, pts, col, w=1., soft=.4, s=4):
    """polygon (or list of them) with anti-aliased edge; keeps the alpha of the picture"""
    h, W = a.shape[:2]; ps = pts if isinstance(pts[0][0], (tuple, list)) else [pts]; q = 4 + int(soft * 4); xs, ys = zip(*[p for z in ps for p in z])
    x0, y0, x1, y1 = max(0, int(min(xs)) - q), max(0, int(min(ys)) - q), min(W, int(max(xs)) + q + 1), min(h, int(max(ys)) + q + 1)          # only the box of the polygon
    m = Image.new('L', ((x1 - x0) * s, (y1 - y0) * s), 0); d = ImageDraw.Draw(m)
    for p in ps: d.polygon([((x - x0) * s, (y - y0) * s) for x, y in p], fill=255)
    m = np.asarray(m.resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(float) / 255; m = (gf(m, soft) if soft else m) * w
    t = a[y0:y1, x0:x1, :3]; t[:] = t * (1 - m[..., None]) + np.asarray(col, float) * m[..., None]; f = np.zeros((h, W)); f[y0:y1, x0:x1] = m; return f

box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def halo(a, m, s, k=.55, col=HOT):
    """light on the parts around a lamp"""
    a[..., :3] += gf(m, s)[..., None] * col * k * (1 - m[..., None])

def cannon():
    """three white tubes with lit muzzles and a white canister on the blue block, as on vanilla's tier 4 icon"""
    a = load(V / 'equipment__cannon_tier3~default~default.png'); c = a[..., :3]; X = np.arange(400)[None, :]; Y = np.arange(120)[:, None]
    l = lum(c); grey = (1 - sm(14, 34, c.max(2) - c.min(2))) * (X > 186) * sm(70, 110, l) * (a[..., 3] > 200)
    c[:] = c * (1 - grey[..., None]) + (l[..., None] * 1.30 + 6) * grey[..., None]
    for y, h in ((44.2, 5), (64.2, 5.2), (84.4, 5)):                                       # tube: round shading, bands, muzzle
        t = (Y - y) / h; tube = np.clip(1.05 - .52 * np.abs(t + .25) ** 1.6, .3, 1.1) * 236; w = (np.abs(t) < 1) * (X > (196 if y == 64.2 else 208)) * (X < 366) * (.86 if y == 64.2 else .0)
        c[:] = c * (1 - w[..., None]) + np.broadcast_to(tube[..., None], c.shape) * w[..., None]
    for x in (214, 300, 306): paint(a, box(x, 59.4, x + 3.2, 69), (74, 78, 84))
    for x in (238, 262, 285): paint(a, [(x, 59), (x + 13, 59), (x + 9, 64), (x + 2, 64)], (46, 84, 134)); paint(a, [(x, 69.4), (x + 13, 69.4), (x + 9, 64.8), (x + 2, 64.8)], (36, 68, 112)); halo(a, paint(a, box(x + 11.5, 60, x + 13.2, 68.4), HOT), 1.6, .8)
    for y0, y1 in ((39.6, 48.6), (59, 69.4), (80.2, 89)):
        paint(a, box(357, y0, 366, y1), (66, 69, 75)); paint(a, box(357, y0, 358, y1), (150, 154, 160)); ym = (y0 + y1) / 2
        m = paint(a, box(361, ym - 2.6, 367, ym + 2.6), HOT); paint(a, box(362.4, ym - 1.4, 367, ym + 1.4), WHITE); halo(a, m, 2.6, 1.)
    y = np.clip(1.05 - .6 * np.abs((Y - 63.6) / 9.5 + .25) ** 1.7, .3, 1.1) * 232; m = np.zeros(a.shape[:2])         # canister over the cooling block
    keep = a.copy(); q = paint(a, box(51.5, 54.5, 77.5, 73.6), (0, 0, 0)); c[:] = c * (1 - q[..., None]) + np.broadcast_to(y[..., None], c.shape) * q[..., None]
    paint(a, box(51.5, 54.5, 77.5, 55.4), (70, 74, 80), .8); paint(a, box(51.5, 72.8, 77.5, 73.8), (52, 55, 60), .9); paint(a, box(56, 59.4, 73, 68.6), (34, 36, 40))
    for x in (60, 66): halo(a, paint(a, box(x, 60.6, x + 3.4, 67.4), HOT), 2, .7); paint(a, box(x + 1, 61.6, x + 2.4, 66.4), WHITE, .8)
    a[..., 3] = keep[..., 3]; return a

def band(a, pts, n, edge=(18, 18, 20)):
    """yellow and black warning band; pts = its four corners, n stripes along the first side"""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = pts; paint(a, pts, edge); f = lambda t, u: (ax + (bx - ax) * t + (dx - ax) * u, ay + (by - ay) * t + (dy - ay) * u)
    for i in range(n): t = i / n; paint(a, [f(t, 0), f(min(1, t + .55 / n), 0), f(min(1, t + 1.05 / n), 1), f(min(1, t + .5 / n), 1)], (226, 170, 44), .9)

def layers():
    pic(cannon()).save(O / 'cannon_tier4^default^default.png')
    for n in ('missile', 'torpedo'):
        a = fusion(load(V / f'equipment__{n}_tier3~default~default.png'))
        if n == 'missile':
            for y in (45.2, 79.8): band(a, [(195.5, y - 8), (195.5, y + 8), (200.5, y + 8), (200.5, y - 8)], 4)
        pic(a).save(O / f'{n}_tier4^default^default.png')

def icons():
    for n in ('missile', 'torpedo'):
        pic(fusion(load(V / f'icon__{n}_tier3.png'))).save(O / f'xo_{n}_tier4.png')
        i = Image.open(O / f'xo_{n}_tier4.png'); b = i.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox(); i = i.crop(b); k = 230 / i.width; i = i.resize((230, round(i.height * k)), Image.LANCZOS)
        c = Image.new('RGBA', (248, 165)); c.alpha_composite(i, (9, (165 - i.height) // 2)); c.save(O / f'xo_air_{n}_tier4.png')      # engineering project: the same weapon

def install():
    import shutil
    ui = R / 'mods/_xo_next/texture/strategy/ui'
    for f in sorted(O.glob('*.png')):
        to = 'aircraft/equipment' if '^default^default' in f.name else 'paperdoll/armour' if '^weapon' in f.name else 'engineering' if f.name.startswith('xo_air_') else 'aircraft_weapons'
        shutil.copyfile(f, ui / to / f.name); print(to, f.name)

def turret(kind, src):
    whole = load(src); X0, Y0 = 170, 540; a = whole[Y0:Y0 + 330, X0:X0 + 920].copy(); keep = a[..., 3].copy(); c = a[..., :3]       # the barrel only
    if kind == 'mag':
        P = lambda *q: [(180 - X0 + x / 2, 560 - Y0 + (y - 520) / 2) for x, y in q]; add = np.zeros_like(keep)
        paint(a, P((118, 742), (180, 722), (277, 752), (279, 1020), (240, 1046), (150, 1028), (112, 960)), (24, 22, 22), soft=.8)       # two rail ends and the arc between them
        for y0, y1, k in ((750, 862, 1.), (914, 1022, .8)):
            for i in range(12): t0, t1 = i / 12, (i + 1) / 12; v = 168 * k * (1.12 - .55 * t0); paint(a, P((132, y0 - 6 + (y1 - y0) * t0), (274, y0 + 14 + (y1 - y0) * t0), (274, y0 + 14 + (y1 - y0) * t1 + 2), (132, y0 - 6 + (y1 - y0) * t1 + 2)), (v, v * 1.0, v * 1.02), soft=.2)
            paint(a, P((150, y0 + 34), (256, y0 + 48), (256, y0 + 66), (150, y0 + 52)), (44, 45, 48))
        m = paint(a, P((128, 872), (276, 890), (276, 914), (128, 898)), HOT, soft=.8); paint(a, P((128, 879), (276, 896), (276, 906), (128, 889)), WHITE, .9); halo(a, m, 9, .9)
        s, D = -.13, .39
        for x0, x1 in ((690, 872), (446, 642)):
            top = lambda x: 706 + s * (x - 446); bot = lambda x: 1052 + s * (x - 446); M, fl = 16, 26
            N = lambda x, y: (x + M, y + M * D); F = lambda x, y: (x + M - 150, y - 82)
            d = np.zeros((*keep.shape, 4))
            q = paint(d, P((x0 - 26, top(x0) + 10), (x0 + 6, top(x0) + 6), (x0 + 6, bot(x0) + 8), (x0 - 26, bot(x0) + 6)), (0, 0, 0), .75, 5); c *= (1 - q[..., None])
            def slab(xa, xb, col, g):
                """one ring: upper face, near side in shaded strips, front edge"""
                col = np.array(col, float); T, B = lambda x: top(x) - g, lambda x: bot(x) + g
                U = P(F(xa, T(xa)), N(xa, T(xa)), N(xb, T(xb)), F(xb, T(xb))); add[:] = np.maximum(add, paint(a, U, col * 1.20))
                for i in range(16):
                    t0, t1 = i / 16, (i + 1) / 16; y = lambda x, t: T(x) + (B(x) - T(x)) * t
                    add[:] = np.maximum(add, paint(a, P(N(xa, y(xa, t0)), N(xb, y(xb, t0)), N(xb, y(xb, t1) + 2), N(xa, y(xa, t1) + 2)), col * (1.10 - .62 * t0), soft=.2))
                add[:] = np.maximum(add, paint(a, P((xa, T(xa) - 4), N(xa, T(xa)), N(xa, B(xa)), (xa, B(xa) - 4)), col * .55))
                paint(a, P(N(xa, T(xa)), N(xb, T(xb)), N(xb, T(xb) + 4), N(xa, T(xa) + 4)), np.minimum(col * 1.6, 255), .7)
            slab(x1 - fl, x1, (128, 130, 134), 16); slab(x0 + fl - 2, x1 - fl + 2, (176, 92, 54), 6)
            n = round((x1 - x0 - 2 * fl) / 11); w = (x1 - x0 - 2 * fl) / n
            for i in range(n):
                x = x0 + fl + w * (i + .5); T, B = top(x) - 6, bot(x) + 6
                paint(a, P(N(x - 1.9, T), N(x + 1.9, T), N(x + 1.9, B), N(x - 1.9, B)), (58, 25, 14), .95, .3); paint(a, P(F(x - 1.6, T), N(x - 1.6, T), N(x + 1.6, T), F(x + 1.6, T)), (96, 46, 26), .9, .3)
                paint(a, P(N(x + 3.6, T + 12), N(x + 5.6, T + 12), N(x + 5.6, T + 120), N(x + 3.6, T + 120)), (240, 168, 118), .65, .5)
            slab(x0, x0 + fl, (128, 130, 134), 16)
            for x in (x0 + fl / 2, x1 - fl / 2):
                for t in (.07, .5, .93): px, py = N(x, top(x) + (bot(x) - top(x)) * t); paint(a, P((px - 5, py - 5), (px + 5, py - 5), (px + 5, py + 5), (px - 5, py + 5)), (40, 41, 44), .9, .7)
        a[..., 3] = np.maximum(keep, add * 255)
    else:
        P = lambda *q: [(230 - X0 + x - 1165, 560 - Y0 + y - 520) for x, y in q]
        r, g, b = c[..., 0], c[..., 1], c[..., 2]; yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; w = sm(8, 40, b - r) * (g > r) * (yy < 760 - Y0) * (keep > 0)       # plasma light -> white light
        v = np.clip(b * 1.18 + 14, 0, 255)[..., None]; c[:] = c * (1 - w[..., None]) + v * np.array([1.0, .985, .95]) * w[..., None]
        m = paint(a, P((1207, 672), (1290, 640), (1378, 640), (1378, 682), (1290, 684), (1207, 712)), (222, 226, 232), soft=.8); paint(a, P((1207, 682), (1290, 651), (1378, 651), (1378, 671), (1290, 673), (1207, 702)), (255, 255, 252), soft=.8); halo(a, m, 9, .75, np.array([226, 236, 255.]))
        for x in (1452, 1530, 1600):                                                      # steel straps that hold the rails
            for i in range(10): t = i / 10; u = 588 - (x - 1452) * .06; e = 706 - (x - 1452) * .10; h = (e - u) / 10; paint(a, P((x, u + h * i), (x + 22, u - 1.5 + h * i), (x + 22, u + h * (i + 1) + .5), (x, u + 2 + h * (i + 1))), np.array([172, 176, 182]) * (1.12 - .6 * t), soft=.2)
            paint(a, P((x, 590 - (x - 1452) * .06), (x + 2.5, 590 - (x - 1452) * .06), (x + 2.5, 705 - (x - 1452) * .1), (x, 705 - (x - 1452) * .1)), (226, 230, 234), .7); paint(a, P((x + 22, 590 - (x - 1452) * .06), (x + 26, 592 - (x - 1452) * .06), (x + 26, 708 - (x - 1452) * .1), (x + 22, 705 - (x - 1452) * .1)), (12, 12, 14), .7)
            for y in (602, 690): yb = y - (x - 1452) * .08; paint(a, P((x + 8, yb), (x + 14, yb), (x + 14, yb + 6), (x + 8, yb + 6)), (38, 40, 44), soft=.6)
        a[..., 3] = keep
    whole[Y0:Y0 + 330, X0:X0 + 920] = a; return whole

def turrets():
    for kind, van, mine in (('mag', 'pd__vehicle_cannon_gauss', 'vehicle_cannon_gauss'), ('rail', 'pd__vehicle_cannon_plasma', 'vehicle_cannon_plasma')):
        for hull in ('', '_xo_hunter', '_xo_scimitar', '_xo_siege'):
            pic(turret(kind, DOLL / f'{mine}{hull}^weapon.png' if hull else V / f'{van}^weapon.png')).save(O / f'xo_vehicle_cannon_{kind}{hull}^weapon.png')

if __name__ == '__main__':
    for f in sys.argv[1:] or ('layers', 'icons', 'turrets'): globals()[f]()
