"""Hunter, Scimitar and Siege: paperdolls, turret layers per hull, portraits, project pictures, plates and wrecks.
Vanilla's own MARS paintings in the colours of the trial paint (art/xo_slice6_units/textures), because the game lays the turret layer
(which contains the hull's upper half) over the paperdoll: only the same drawing fits.

  python art/xo_slice6_icons/src/tanks.py
"""
import sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; O = HERE / 'icons'; V = R / 'art/_reference/slice6/texture/strategy/ui'; D = V / 'paperdoll/armour'
sys.path.insert(0, str(R / 'art/xo_slice6_units/src')); import lib as UL
HALO_D, HALO_A = [0, 1, 2, 3, 4, 6, 8, 12, 16, 20, 25, 30], [255, 100, 31, 28, 26, 22, 19, 13, 7.5, 4, 1, 0]      # outline of the game's item pictures (finish_icons.py)
W, H = 1313, 1750
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
TANK = {'hunter': dict(col=(196, 162, 110), dark=(126, 98, 64), camo=.57, num='H-07', ink=(34, 30, 26), body='mars_steel'),
        'scimitar': dict(col=(104, 114, 66), dark=(66, 76, 44), camo=.56, num='S-12', ink=(232, 232, 222), body='mars_steel_extra_armour'),
        'siege': dict(col=(98, 101, 106), dark=(104, 68, 46), camo=.66, num='G-01', ink=(214, 170, 38), body='mars_steel_extra_armour')}
LAYERS = ('vehicle_cannon', 'vehicle_cannon_gauss', 'vehicle_cannon_laser', 'vehicle_cannon_plasma', 'vehicle_lmg', 'vehicle_rockets')
load = lambda p: np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)
pic = lambda a: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), 'RGBA')

BARE_ = load(D / 'mars_steel^default^armour.png')
def poly(P, soft=1.2):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array(P, np.int32)], 255); return gf(m.astype(np.float32) / 255, soft)
Q = lambda *P: [(150 + x * 2.077, 500 + (y - 375) * 2.077) for x, y in P]        # points read off a 560x530 view of the crop (150, 500, 1313, 1600)
TURRET = Q((90, 300), (460, 300), (460, 596), (420, 626), (302, 648), (205, 626), (100, 616))
FRONT = Q((88, 655), (128, 645), (222, 668), (222, 700), (196, 800), (92, 760))
SIDE = Q((302, 745), (480, 655), (480, 730), (312, 815)); LETTERS = Q((291, 574), (372, 552), (372, 605), (294, 627))
NOISE = None
def noise():
    global NOISE
    if NOISE is None: r = np.random.default_rng(5); n = gf(r.normal(size=(H, W)), (26, 38)); n2 = gf(r.normal(size=(H, W)), 7); NOISE = [(q - q.min()) / (q.max() - q.min()) for q in (n, n2, gf(r.normal(size=(H, W)), 1.4))]
    return NOISE

def mask(a, layer, plates=True):
    c = a[..., :3]; l = c @ np.array([.30, .59, .11], np.float32); chroma = ((c[..., 0] + c[..., 1]) / 2 - c[..., 2]) / np.maximum(l, 1); yellow = (c[..., 0] + c[..., 1]) / 2 - c[..., 2]
    p = sm(.035, .085, gf(chroma, 1.6)) * sm(7, 24, gf(l, 1.0)) * (1 - sm(.62, .8, chroma)) * (1 - sm(1.12, 1.3, c[..., 0] / np.maximum(c[..., 1], 1)))
    zone = np.ones((H, W), np.float32) if layer else np.maximum.reduce([poly(TURRET)] + [poly(FRONT), poly(SIDE)] * plates); return np.maximum(p * zone, poly(LETTERS, 1.5) * sm(30, 44, gf(l, 3)) * (a[..., 3] > 200)), l

def warp(im, quad):                                      # flat decal -> quad on the picture (tl, tr, br, bl)
    s = im.size; M = cv2.getPerspectiveTransform(np.float32([(0, 0), (s[0], 0), s, (0, s[1])]), np.float32(quad)); b = np.asarray(im.convert('RGBA')).astype(np.float32); b[..., :3] *= b[..., 3:] / 255
    o = cv2.warpPerspective(b, M, (W, H), flags=cv2.INTER_AREA); al = o[..., 3:] / 255; return o[..., :3] / np.maximum(al, 1e-3), al[..., 0]

def lay(a, l0, dec, k=1.0, worn=.62, on=1.0):                    # paint follows the plate's own light and is chipped
    c, m = dec; n = noise()[2]; m = m * k * on * (1 - .55 * sm(worn, worn + .06, n)) * (a[..., 3] > 200); sh = np.clip(gf(l0, 2.2) / 108, .35, 1.25)[..., None]; a[..., :3] += (c * sh * .92 - a[..., :3]) * m[..., None]

def repaint(a, unit, layer=False):
    k = TANK[unit]; p, l = mask(a, layer, unit != 'hunter'); hull = gf((np.abs(a - BARE_).max(2) < 14).astype(np.float32), 2) if layer else np.ones((H, W), np.float32); hull = gf(cv2.morphologyEx((hull > .85).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)).astype(np.float32), 1.5); a = a.copy(); lum = l.copy(); let = poly(LETTERS, 3)
    base = cv2.inpaint(np.clip(l, 0, 255).astype(np.uint8), ((poly(LETTERS, 1) > .5) & (l > gf(l, 9) + 3)).astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA).astype(np.float32); base = gf(base, 2.2); lum = lum * (1 - let) + base * let      # the factory lettering goes
    n0, n1, n2 = noise(); col = np.array(k['col'], np.float32); dk = np.array(k['dark'], np.float32); cam = sm(k['camo'], k['camo'] + (.02 if unit != 'siege' else .1), n0 if unit != 'siege' else (n0 + n1) / 2)[..., None]
    if unit == 'siege': cam = cam * .75
    col = col * (1 - cam) + dk * cam; x = lum / 104; paint = np.clip(col * (x ** (1.05 if unit != 'hunter' else .92))[..., None], 0, 255); hi = np.clip((lum - 128) / 90, 0, 1)[..., None]; paint = paint * (1 - hi * .35) + 238 * hi * .35
    a[..., :3] = a[..., :3] * (1 - p[..., None]) + paint * p[..., None]
    if unit == 'siege': a[..., :3] *= 1 - .10 * (1 - p[..., None])
    # decals: number where the lettering was, roundel on the sloping shoulder
    lay(a, lum, warp(UL.number(k['num'], k['ink']), Q((296, 572), (374, 548), (374, 602), (296, 626))), .92)
    lay(a, lum, warp(UL.roundel(), Q((344, 487), (386, 468), (366, 516), (320, 536))), .95, on=hull)
    if unit == 'scimitar':                               # two white bars on the near shoulder and one on the far pad
        w = Image.new('RGBA', (64, 64), (224, 226, 218, 255)); [lay(a, lum, warp(w, Q(*z)), .85, .56) for z in (((236, 543), (243, 541), (243, 640), (236, 641)), ((249, 540), (256, 538), (256, 643), (249, 643)), ((116, 538), (122, 538), (122, 613), (116, 611)))]
    if unit == 'siege' and not layer:                    # yellow and black band along skirt and nose plate
        hz = Image.new('RGBA', (900, 60), (206, 160, 34, 255)); d = UL.ImageDraw.Draw(hz); [d.polygon([(q, 60), (q + 38, 60), (q + 74, 0), (q + 36, 0)], fill=(26, 26, 26, 255)) for q in range(-80, 900, 76)]
        lay(a, lum, warp(hz, Q((309, 750), (476, 668), (476, 680), (309, 763))), .95, .60); lay(a, lum, warp(hz.crop((0, 0, 420, 60)), Q((94, 712), (196, 741), (194, 754), (95, 724))), .95, .60)
    return a

def over(a, b): return np.asarray(Image.alpha_composite(pic(a), pic(b))).astype(np.float32)

def doll(j):
    u, w = j; k = TANK[u]
    if w is None: pic(repaint(load(D / f"{k['body']}^default^armour.png"), u)).save(O / f'xo_{u}^default^armour.png')
    else: pic(repaint(load(D / f'{w}^weapon.png'), u, True)).save(O / f'{w}_xo_{u}^weapon.png')

SIGN = {'hunter': 'vehicle_rockets', 'scimitar': 'vehicle_lmg', 'siege': 'vehicle_cannon_gauss'}      # the gun each hull is shown with
def whole(u): return Image.alpha_composite(Image.open(O / f'xo_{u}^default^armour.png').convert('RGBA'), Image.open(O / f'{SIGN[u]}_xo_{u}^weapon.png').convert('RGBA'))
def solid(im, t=150): return im.getchannel('A').point(lambda v: 255 * (v > t)).getbbox()
def sharp(im, k=70): return im.filter(ImageFilter.UnsharpMask(1.1, k, 2))

def small():
    """Portrait 500x500 in vanilla's framing (turret fills it, tracks run out below) and project picture 248x165 in the pose and size of vehicle_mars.png."""
    v = Image.open(V / 'engineering/vehicle_mars.png').convert('RGBA'); vb = solid(v); print('vehicle_mars solid', vb)
    for u in TANK:
        im = whole(u); x, y, n = {'hunter': (270, 380, 860), 'scimitar': (150, 575, 850), 'siege': (90, 560, 900)}[u]; sharp(im.crop((x, y, x + n, y + n)).resize((500, 500), Image.LANCZOS), 50).save(O / f'xo_{u}^head.png')
        b = solid(im); g = im.crop((max(0, b[0] - 40), max(0, b[1] - 20), min(W, b[2] + 60), min(H, b[3] + 60))); s = {'hunter': .90, 'scimitar': .98, 'siege': 1.06}[u] * (vb[3] - vb[1]) / {'hunter': b[3] - b[1], 'scimitar': 905, 'siege': 905}[u]
        q = g.resize((round(g.width * s), round(g.height * s)), Image.LANCZOS); c = Image.new('RGBA', (248, 165)); bx = solid(q); c.alpha_composite(q, (max(0, 124 - (bx[0] + bx[2]) // 2), max(0, 84 - (bx[1] + bx[3]) // 2))); sharp(c).save(O / f'xo_tank_{u}.png'); print(u, solid(c))

def soot(a, seed, amount, spots):
    """burnt metal: black clouds, rust along them, shot holes with bright torn rims"""
    r = np.random.default_rng(seed); h, w = a.shape[:2]; f = lambda s: (lambda q: (q - q.min()) / (q.max() - q.min()))(gf(r.normal(size=(h, w)), s)); n = f(w * .045) * .6 + f(w * .012) * .4; al = a[..., 3] > 120; c = a[..., :3]
    b = sm(1 - amount, 1.12 - amount, n * 1.25)[..., None]; g = c.mean(2, keepdims=True); c[:] = c * (1 - b * .82) + (g * .12 + np.array([11, 10, 10])) * b * .82; e = np.clip(b * (1 - b) * 4, 0, 1); c[:] = c * (1 - e * .45) + g * np.array([1.05, .62, .40]) * e * .45
    yy, xx = np.mgrid[:h, :w]
    for x, y, q in spots:
        d = np.hypot((xx - x) * 1.12, yy - y) / q * (1 + .5 * (f(q * .30) - .5) * 2); halo = np.clip(1 - d / 2.6, 0, 1)[..., None] ** 1.5; c[:] = c * (1 - halo * .85); rim = np.exp(-((d - 1.0) / .10) ** 2) * sm(-.2, .9, (yy - y) / q) * sm(.45, .62, f(q * .5)); c[:] = c + (rim * 62)[..., None] * np.array([1, .93, .86]) * al[..., None]; m = np.clip((1 - d) / .1, 0, 1)[..., None]; c[:] = c * (1 - m) + np.array([9, 8, 9]) * m
    return a

def wrecks():
    """Turret torn off and lying against the burnt hull; one track thrown. Same frame (300x300) as the vanilla drone wrecks."""
    for u, k in TANK.items():
        S = 2; low = load(O / f'xo_{u}^default^armour.png'); up = load(O / f'{SIGN[u]}_xo_{u}^weapon.png'); ring = poly(TURRET, 1); low[..., 3] *= 1 - ring * (1 - poly(Q((160, 628), (225, 640), (300, 655), (400, 640), (400, 660), (160, 660)), 1))
        low[..., 3] = np.where(low[..., 3] < 170, 0, low[..., 3]); up[..., 3] = np.where(up[..., 3] < 170, 0, up[..., 3])
        cx, cy = 150 + 262 * 2.077, 500 + (634 - 375) * 2.077; yy, xx = np.mgrid[:H, :W]; d = np.hypot((xx - cx) / 1.7, (yy - cy) / .52)          # open turret ring
        in_ = np.clip((112 - d) / 3, 0, 1)[..., None]; edge = np.exp(-((d - 116) / 6) ** 2)[..., None]; low[..., :3] = low[..., :3] * (1 - in_) + np.array([12, 11, 11]) * in_; low[..., :3] += edge * 60 * (yy > cy)[..., None]; low[..., 3] = np.maximum(low[..., 3], 255 * np.clip(in_[..., 0] + (edge[..., 0] > .4), 0, 1))
        glow = np.exp(-((xx - cx) / 90) ** 2 - ((yy - cy - 10) / 26) ** 2)[..., None] * in_; low[..., :3] += glow * np.array([190, 78, 18])
        low = soot(low, 3 + len(u), .40, [(880, 1290, 40), (520, 1160, 20)]); up = soot(up, 9 + len(u), .42, [(690, 890, 34), (950, 830, 15), (470, 930, 18)]); low[..., :3] *= 1.18; up[..., :3] *= 1.18
        B = Image.new('RGBA', (1500, 1500)); lo = pic(low).crop((100, 800, W, 1600)); lo = lo.rotate(5, Image.BICUBIC, expand=True); upi = pic(up); upi = upi.crop(solid(upi)); upi = upi.rotate({'hunter': -31, 'scimitar': -24, 'siege': -22}[u], Image.BICUBIC, expand=True)
        def drop(im, at, sh=.6):
            z = Image.new('L', B.size); z.paste(im.getchannel('A'), (at[0] + 10, at[1] + 26)); z = np.asarray(z).astype(np.float32); z = gf(z, 16) * sh; b = np.asarray(B).astype(np.float32).copy(); b[..., :3] *= (1 - z / 255 * .9)[..., None]; o = pic(b); o.alpha_composite(im, at); return o
        B = drop(lo, (170, 650)); B = drop(upi, {'hunter': (470, 190), 'scimitar': (330, 330), 'siege': (330, 330)}[u], .85)
        smoke = np.random.default_rng(4); n = gf(smoke.normal(size=(1500, 1500)), 34); n = (n - n.min()) / (n.max() - n.min()); bb = solid(B); b = B.crop(bb); s = 284 / max(b.size); b = b.resize((round(b.width * s), round(b.height * s)), Image.LANCZOS); C = Image.new('RGBA', (300, 300)); C.alpha_composite(b, ((300 - b.width) // 2, (300 - b.height) // 2))
        a = np.asarray(sharp(C)).astype(np.float32); al = a[..., 3] / 255; ha = np.interp(edt(al < .5), HALO_D, HALO_A) / 255; oa = al + ha * (1 - al); a[..., :3] *= (al / np.maximum(oa, 1e-6))[..., None]; a[..., 3] = oa * 255
        for st in ('dead', 'stunned'): pic(a).save(O / f'mechanical^xenonaut^xo_{u}^{st}^default^default.png')
        j = b.copy(); j.thumbnail((236, 157), Image.LANCZOS); C = Image.new('RGBA', (248, 165)); C.alpha_composite(j, ((248 - j.width) // 2, (165 - j.height) // 2)); sharp(C).save(O / f'xo_tank_{u}_wreckage.png'); print('wreck', u)

if __name__ == '__main__':
    from multiprocessing import Pool
    O.mkdir(exist_ok=True)
    if '--small' not in sys.argv:
        with Pool(6) as p: p.map(doll, [(u, w) for u in TANK for w in (None, *LAYERS)], chunksize=1)
    small(); wrecks()
