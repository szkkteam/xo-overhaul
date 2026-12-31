"""Fallen Goliath, Walker and Spiritwolf over the vanilla picture of the same body. Goliath and Walker: black iron, old brass, cobalt light, the
family look of the Lance (proposal until the unit artist has their paint).   python art/xo_slice6_icons/src/corpses.py"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; sys.path[:0] = [str(R / 'art/xo_slice5_units/src')]
import corpses as U
from corpses import smooth, mix, poly, ch, rgb, C, edt, gf, HEAD, PAD, STRIPE, ARC, HIP, KNEE, quiet
U.V = R / 'art/_reference/slice6/texture/groundcombat/ui/item/corpse'; U.O = HERE / 'icons'; van = U.van; out = U.out
IRON, BRASS, COB = C(58, 60, 66), C(198, 152, 70), C(96, 146, 255)
both = lambda n: (f'{n}^dead', f'{n}^stunned')

def goliath():
    a = van('drone^default^cyberdrone_heavy^dead'); r, g, b = ch(a); mx, mn = a[..., :3].max(2), a[..., :3].min(2); s = mx.shape; t = a[..., :3].mean(2) / 255.
    grey = 1 - smooth(mx - mn, 14, 34); green = smooth(g - np.maximum(r, b * .9), 2, 40); al = a[..., 3] > 200; n = gf(np.random.default_rng(8).normal(size=s), 7); n = (n - n.min()) / np.ptp(n)
    mix(a, np.clip(IRON * 1.75 * (t ** 1.35)[..., None] + 74 * (t ** 6)[..., None], 0, 255), grey)
    bands = [[(44, 26), (62, 14), (49, 97), (31, 102)], [(98, 64), (114, 58), (104, 152), (84, 142)], [(146, 98), (158, 96), (154, 118), (140, 112)], [(182, 160), (205, 146), (212, 158), (190, 172)]]; band = np.max([poly(s, P) for P in bands], 0)
    mix(a, np.clip(BRASS * 1.12 * (t ** .95)[..., None] + 46 * (t ** 5)[..., None], 0, 255), band * grey); e = np.clip(gf(band, 1) * (1 - band) * 2.4, 0, 1) * grey; a[..., :3] *= (1 - .5 * e)[..., None]
    rust = smooth(n, .60, .74) * grey * (1 - band); mix(a, rgb(C(136, 92, 46), np.clip(t * 1.5, 0, 1.3), 1.0), rust * .5)
    mix(a, np.clip(g[..., None] * C(44, 78, 236) / 255 * 1.12 + (smooth(g, 222, 255) * 40)[..., None], 0, 255), green); gl = poly(s, [(53, 24), (58, 22), (46, 92), (41, 93)], [(106, 66), (111, 64), (100, 136), (95, 138)]) * grey; mix(a, np.clip(C(120, 178, 255) * (.35 + t * 1.0)[..., None], 0, 255), gl * .95); out(a, *both('drone^default^xo_goliath'))

def rims(P, s, w=1.5): m = poly(s, P, soft=.3); d = edt(m > .5); return np.exp(-((d - w) / .9) ** 2) * (d > 0)
def walker():
    """black, thin brass edges, brass hands and feet, ice blue bands on collar, head, thigh and shin"""
    a, s, lum, pl, t, glow = U.android('andron^default^andron_tier2_large^dead', True); yy, xx = np.mgrid[:s[0], :s[1]]; inn = edt(pl > .5); mix(a, rgb(C(66, 68, 78), t, 1.05), pl)
    hp = np.clip(lum / np.maximum(gf(lum, 3), 8) - 1, 0, 1); edge = np.clip(np.exp(-((inn - 1.5) / .8) ** 2) * (inn > 0) * .34 + smooth(hp, .22, .46) * .85, 0, 1) * pl; mix(a, rgb(C(214, 158, 66), np.clip(t * 1.25, .3, 1.25)), np.maximum(edge * .75, rims(PAD, s) * pl * .9))
    b = np.max([poly(s, P, soft=1.2) for P in ([(0, 118), (52, 118), (52, 160), (0, 160)], [(82, 238), (130, 226), (136, 300), (82, 300)], [(132, 208), (180, 198), (180, 282), (134, 282)], [(74, 172), (100, 184), (98, 206), (78, 200)])], 0) * pl; mix(a, rgb(C(196, 140, 58), t, .95), b * .88)
    l = poly(s, [(41, 28), (47, 27), (43, 62), (36, 62)], [(62, 92), (84, 84), (87, 91), (66, 99)], [(100, 40), (118, 34), (120, 40), (103, 46)], [(120, 160), (158, 162), (158, 167), (120, 165)], [(96, 206), (108, 200), (112, 206), (100, 212)]) * pl; mix(a, rgb(C(126, 220, 255), np.clip(t * 1.4, .55, 1.15)), l * .92); quiet(a, glow); out(a, *both('andron^default^xo_walker'))

def spiritwolf():
    a, s, lum, pl, t, glow = U.android('andron^default^andron_tier3^dead', False); n = gf(np.random.default_rng(5).normal(size=s), 8); n = (n - n.min()) / np.ptp(n); cam = smooth(n, .55, .60)[..., None]
    mix(a, rgb(C(204, 168, 116), t, .85) * (1 - cam) + rgb(C(142, 110, 74), t, .9) * cam, pl); haz = poly(s, [(74, 170), (102, 184), (95, 194), (68, 184)]) * pl; yy, xx = np.mgrid[:s[0], :s[1]]; st = smooth(np.abs(((xx - yy * .6) / 6.5) % 2 - 1), .42, .58); mix(a, rgb(C(214, 168, 36), t, .8) * (1 - st[..., None]) + 24 * st[..., None], haz)
    import cv2; sys.path.insert(0, str(R / 'art/xo_slice6_units/src')); import lib as UL; im = UL.roundel(); q = [(105, 48), (131, 42), (141, 76), (115, 84)]; M = cv2.getPerspectiveTransform(np.float32([(0, 0), (512, 0), (512, 512), (0, 512)]), np.float32([(4 * x, 4 * y) for x, y in q])); w = np.asarray(Image.fromarray(cv2.warpPerspective(np.asarray(im), M, (s[1] * 4, s[0] * 4), flags=cv2.INTER_AREA)).resize((s[1], s[0]), Image.LANCZOS)).astype(float)
    mix(a, w[..., :3] * np.clip(gf(lum, 2) / 88, .3, 1.0)[..., None], w[..., 3] / 255 * (a[..., 3] > 200) * .94); quiet(a, glow); out(a, *both('mechanical^xenonaut^xo_spiritwolf'))
def decal(im, q, s):
    import cv2; M = cv2.getPerspectiveTransform(np.float32([(0, 0), (im.width, 0), im.size, (0, im.height)]), np.float32([(4 * x, 4 * y) for x, y in q])); return np.asarray(Image.fromarray(cv2.warpPerspective(np.asarray(im), M, (s[1] * 4, s[0] * 4), flags=cv2.INTER_AREA)).resize((s[1], s[0]), Image.LANCZOS)).astype(float)
def breastplate(P, at, w, num, seed):
    """Torn-off armour in the Timberwolf's paint, drawn like the workshop plates."""
    import workshop as K; g = K.Gun((225, 300)); col, cam, _, ink = K.HULLS['timberwolf']; K.gunkit.RNG = np.random.default_rng(seed); dk = tuple(int(v * .8) for v in col); K.slab(g, P, 6, dk, None, num, ink, seed); g.recess(K.inset(P, .82), P, mul=.84)
    if num: n = UL_().number(num, ink); n = n.resize((round(w * K.K), round(w * n.height / n.width * K.K)), Image.LANCZOS).rotate(-9, expand=True, resample=Image.BICUBIC); g.comp(n, g.xy(*at))
    K.crop_out(g, 'tmp_plate'); f = K.O / 'tmp_plate.png'; im = Image.open(f).convert('RGBA'); f.unlink(); q = np.asarray(im).astype(float).copy(); r = np.random.default_rng(seed + 40); n = lambda s: (lambda v: v / v.std())(gf(r.normal(size=q.shape[:2]), s)); soot = np.clip(.80 - .16 * n(9) - .06 * n(1.2), .34, 1.0)[..., None]
    for _ in range(5):                                      # bullet holes and scratches
        x, y = r.uniform(min(v[0] for v in P), max(v[0] for v in P)), r.uniform(min(v[1] for v in P), max(v[1] for v in P)); yy, xx = np.mgrid[:q.shape[0], :q.shape[1]]; e = np.hypot(xx - x, yy - y); soot[..., 0] *= 1 - .85 * np.exp(-(e / 1.9) ** 4) - .22 * np.exp(-e / 5)
    q[..., :3] = q[..., :3] * soot; return Image.fromarray(q.clip(0, 255).astype(np.uint8), 'RGBA')
def UL_(): import lib; return lib
def timberwolf():
    """Same picture frame height as the Spiritwolf but broader (vanilla's 225x300 frame of the big bodies): green, brown and black patches, yellow bands."""
    sys.path.insert(0, str(R / 'art/xo_slice6_units/src')); import lib as UL
    a, s, lum, pl, t, glow = U.android('andron^default^andron_tier2_large^dead', True); yy, xx = np.mgrid[:s[0], :s[1]]; f = lambda k: (lambda n: (n - n.min()) / np.ptp(n))(gf(np.random.default_rng(k).normal(size=s), 9)); br, bk = smooth(f(21), .57, .61)[..., None], smooth(f(33), .62, .66)[..., None]
    col = rgb(C(104, 122, 64), t, .85); col = col * (1 - br) + rgb(C(132, 92, 58), t, .88) * br; col = col * (1 - bk) + rgb(C(46, 50, 42), t, .9) * bk; mix(a, col, pl)
    z = poly(s, [(74, 170), (102, 184), (95, 197), (66, 186)], [(120, 150), (160, 152), (160, 163), (120, 161)]) * pl; st = smooth(np.abs(((xx - yy * .6) / 6.5) % 2 - 1), .42, .58); mix(a, rgb(C(220, 172, 34), t, .8) * (1 - st[..., None]) + 22 * st[..., None], z)
    sh = np.clip(gf(lum, 2) / 88, .3, 1.0)[..., None]; w = decal(UL.roundel(), [(103, 45), (132, 38), (144, 78), (113, 88)], s); mix(a, w[..., :3] * sh, w[..., 3] / 255 * (a[..., 3] > 200) * .94); quiet(a, glow)
    im = Image.fromarray(a.clip(0, 255).round().astype(np.uint8), 'RGBA'); W = 212; im = im.resize((W, 300), Image.LANCZOS); B = Image.new('RGBA', (225, 300))
    B.alpha_composite(breastplate([(10, 222), (30, 214), (40, 222), (58, 226), (74, 222), (82, 244), (70, 262), (74, 276), (52, 290), (38, 282), (22, 284), (8, 256)], (20, 238), 50, 'TW-02', 5)); B.alpha_composite(breastplate([(192, 14), (216, 22), (219, 46), (204, 56), (198, 40), (186, 34)], None, 0, '', 6)); B.alpha_composite(im, ((225 - W) // 2, 0)); a = np.asarray(B).astype(float); out(a, *both('mechanical^xenonaut^xo_timberwolf'))
if __name__ == '__main__': goliath(); walker(); spiritwolf(); timberwolf()
