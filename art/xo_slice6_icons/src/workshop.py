"""Composite plates (armour item 290x206, project 248x165) and field workshop pictures.   python art/xo_slice6_icons/src/workshop.py
Run after tanks.py and corpses.py (uses the wreck pictures)."""
import sys, zlib; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from mech_guns import *
from PIL import ImageFilter; sys.path.insert(0, str(R / 'art/xo_slice6_units/src')); import lib as UL
O = HERE / 'icons'; CER, COPP, STL = (196, 194, 184), (142, 88, 52), (74, 78, 84)
HULLS = {'hunter': ((172, 142, 96), (122, 96, 64), 'H-07', (34, 30, 26)), 'scimitar': ((92, 100, 60), (64, 72, 44), 'S-12', (226, 226, 216)), 'siege': ((90, 93, 98), (96, 66, 48), 'G-01', (206, 162, 38)), 'spiritwolf': ((172, 140, 96), (112, 86, 58), 'SW-01', (34, 30, 26)), 'timberwolf': ((84, 100, 56), (104, 72, 46), 'TW-02', (228, 228, 220)), 'mastiff': ((92, 101, 61), (122, 126, 82), 'XC-12', (232, 228, 214)), 'ursa': ((92, 101, 61), (122, 126, 82), 'XW-7', (232, 228, 214)), None: ((112, 114, 112), (90, 92, 92), '', (200, 200, 196))}
def crop_out(g, name, frame=None):
    im = g.im.crop((*g.xy(0, 0), *g.xy(g.w, g.h))); a = np.asarray(im).astype(float); al = a[..., 3] / 255; h = np.interp(edt(al < .5) / K, FI.HALO_D, FI.HALO_A) / 255; oa = al + h * (1 - al); a[..., :3] *= (al / np.maximum(oa, 1e-6))[..., None]; a[..., 3] = oa * 255
    q = Image.fromarray(a.round().astype(np.uint8), 'RGBA'); q.resize((g.w, g.h), Image.LANCZOS).save(O / f'{name}.png'); return q

def slab(g, P, d, col, cam, num, ink, seed, open_=False):
    """One plate seen from the front left: painted face P, cut edge below and left in three layers (steel, copper mesh, ceramic)."""
    n = len(P); lay_ = [(STL, 1.0), (COPP, .62), (CER, .34)]
    for c, k in lay_:
        q = [(x - d * k, y + d * k * .8) for x, y in P]
        from scipy.spatial import ConvexHull
        pts = np.array(P + q); H_ = ConvexHull(pts); g.shape([tuple(pts[i]) for i in H_.vertices], c, bevel=1.2, mottle=.05, light=.92, ao=.3)
    g.shape(P, col, bevel=3.2, mottle=.045, wear=.9); r = np.random.default_rng(seed); xs, ys = [p[0] for p in P], [p[1] for p in P]
    for _ in range(4 if cam else 0):
        x, y, w = r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys)), r.uniform(16, 30); B = smooth([(x + w * r.uniform(.6, 1.2) * np.cos(v), y + w * .55 * r.uniform(.6, 1.2) * np.sin(v)) for v in np.linspace(0, 6.28, 9)[:-1]], 2); g.recess(B, P, mul=1, tint=tuple(a / b for a, b in zip(cam, col)), line=0, inset=2.4)
def inset(P, k): c = np.mean(P, 0); return [tuple(c + (np.array(p) - c) * k) for p in P]
def plates(u):
    col, cam, num, ink = HULLS[u]; g = Gun((290, 206)); dk = tuple(int(v * .86) for v in col)
    wolf_ = u in ('spiritwolf', 'timberwolf', 'ursa'); heavy = u in ('timberwolf', 'mastiff', 'ursa'); up = 9 if heavy else 0; lift = lambda P: [(x, y - up) for x, y in P]      # its thicker front plate needs room below
    if heavy: slab(g, [(160, 6), (262, 6), (284, 28), (284, 96), (264, 116), (160, 116), (140, 96), (140, 26)], 13, tuple(int(v * .7) for v in col), cam, num, ink, 14)      # the heavier machines take a third plate
    back = [(128, 12), (246, 12), (272, 38), (272, 120), (250, 142), (128, 142), (106, 118), (106, 34)]; slab(g, back, 13, dk, cam if u else None, num, ink, 4); g.recess(inset(back, .84), mul=.82); [g.bolt(*q, 3.6, STL) for q in inset(back, .91)[1:4]]
    P = [(52, 52), (180, 52), (208, 80), (208, 164), (184, 188), (52, 188), (28, 164), (28, 76)] if not wolf_ else [(44, 50), (92, 50), (104, 62), (134, 62), (146, 50), (194, 50), (212, 84), (196, 148), (150, 190), (88, 190), (42, 148), (26, 84)]; P = lift(P); slab(g, P, 22 if heavy else 16, col, cam if u else None, num, ink, 9); g.recess(inset(P, .84), P, mul=.86)
    C_ = [(180, 54), (206, 80), (206, 122), (170, 118), (160, 98), (146, 92), (140, 54)] if not wolf_ else [(148, 53), (192, 53), (209, 85), (203, 112), (170, 112), (160, 96), (146, 90), (140, 62)]; C_ = lift(C_); g.shape(C_, (46, 46, 47), bevel=1.6, ao=0)                    # torn paint: ceramic tiles under it
    from matplotlib.path import Path as MP_
    for j in range(6):
        for i in range(8):
            x, y = 142 + i * 13 + (j % 2) * 6.5, 58 - up + j * 11.4; h = RS.hexa(x, y, 6.5)
            if MP_(inset(C_, .94)).contains_points(h).all(): g.shape(h, CER, bevel=1.4, mottle=.05, light=.72 + .2 * gunkit.RNG.random(), ao=.2)
    [g.bolt(*q, 4.2, STL) for i, q in enumerate(inset(P, .91)) if (i not in (1, 2) if not wolf_ else i in (0, 7, 8, 9, 10, 11))]
    if num:
        t = UL.number(num, ink); w = 92 if len(num) == 4 else 104; t = t.resize((round(w * K), round(w * t.height / t.width * K)), Image.LANCZOS); a = np.asarray(t).astype(float); n = gf(gunkit.RNG.normal(size=a.shape[:2]), 1.6); n = n / n.std(); a[..., 3] *= .88 * np.clip(1.6 - n, 0, 1); g.comp(Image.fromarray(a.astype(np.uint8), 'RGBA'), g.xy(50, 122 - up) if not wolf_ else g.xy(62, 116 - up))
    if u == 'siege': hazard(g, 56, 172, 176, 182, 9, 9)
    if u in ('timberwolf', 'ursa'): hazard(g, 84, 160 - up, 156, 172 - up, 9, 10)
    if u == 'mastiff': hazard(g, 56, 164 - up, 176, 176 - up, 9, 10)
    n = f'xo_{u}_composite' if u else 'xo_vehicle_plates'; big = crop_out(g, n) if u else crop_out(g, n + '_item'); q = big.resize((222, 158), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 60, 2)); B = Image.new('RGBA', (248, 165)); B.alpha_composite(q, (13, 4)); B.save(O / f'{n}_project.png' if u else O / f'{n}.png')

def arm_(g, x, y, tip):
    """Workshop arm on a tracked foot, torch at the tip."""
    b, e = (x + 8, y - 44), (x + 34, y - 116); g.shape([(x - 22, y), (x + 40, y), (x + 34, y - 16), (x - 16, y - 16)], STL, bevel=2.6, mottle=.03); hazard(g, x - 10, y - 11, x + 28, y - 5, 5, 4); g.block(x - 6, y - 40, x + 22, y - 14, (52, 54, 58), cut=4)
    def limb(p, q, w0, w1, col): p, q = np.array(p, float), np.array(q, float); v = (q - p) / np.hypot(*(q - p)); n = np.array([-v[1], v[0]]); g.shape([tuple(p + n * w0), tuple(q + n * w1), tuple(q - n * w1), tuple(p - n * w0)], col, bevel=2.4, mottle=.03, wear=.8); g.recess([tuple(p + (q - p) * .2 + n * w0 * .4), tuple(p + (q - p) * .8 + n * w1 * .4), tuple(p + (q - p) * .8 - n * w1 * .4), tuple(p + (q - p) * .2 - n * w0 * .4)], mul=.62)
    limb(b, e, 9, 7, (156, 118, 40)); cable(g, [(b[0] - 10, b[1] - 4), (b[0] - 14, b[1] - 44), (e[0] - 14, e[1] + 4), (e[0] + 6, e[1] - 10), (e[0] + 40, e[1] + 2)], 1.6); limb(e, tip, 7, 4.5, (156, 118, 40)); [disc(g, *q, 9.5, STL) or g.bolt(*q, 4, (120, 122, 124)) for q in (b, e)]
    X, Y = tip; g.shape([(X - 6, Y - 6), (X + 7, Y - 5), (X + 5, Y + 16), (X - 1, Y + 16)], (46, 48, 52), bevel=1.8); return X + 2, Y + 18
def spark(im, x, y, k=1.0):
    a = np.asarray(im).astype(float); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; d = np.hypot(xx - x, yy - y); r = np.random.default_rng(2); L = np.exp(-(d / (5 * k)) ** 2) * 1.0 + np.exp(-d / (13 * k)) * .55
    S4 = Image.new('L', (a.shape[1] * 4, a.shape[0] * 4)); D4 = UL.ImageDraw.Draw(S4)
    for v in r.uniform(.1, 3.0, 13): q = r.uniform(9, 24) * k; z = r.uniform(2, 6); D4.line([((x + z * np.cos(v)) * 4, (y + z * np.sin(v)) * 4), ((x + q * np.cos(v)) * 4, (y + q * np.sin(v) + q * q * .012) * 4)], fill=255, width=4)
    L2 = np.asarray(S4.resize(im.size, Image.LANCZOS)) / 255.; al = np.clip(L + L2 * .9, 0, 1); src = np.array([150, 200, 255]) * L[..., None] + np.array([255, 190, 96]) * L2[..., None] + 255 * np.clip(L - .8, 0, 1)[..., None] * 3
    oa = np.maximum(a[..., 3] / 255, al * .95); a[..., :3] = a[..., :3] * (a[..., 3:] / 255 / np.maximum(oa, 1e-3)[..., None]) + src * .9; a[..., 3] = oa * 255; return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
def workshop():
    """Neutral picture: the arm over a crate of parts. And one picture per hull: arm at the wreck."""
    g = Gun((248, 165)); X, Y = arm_(g, 52, 156, (142, 62))
    g.block(92, 118, 226, 158, (74, 80, 62), cut=3, mottle=.04); [g.recess(box_pts(98 + i * 32, 124, 122 + i * 32, 152), mul=.72) for i in range(4)]; g.block(88, 112, 230, 122, (92, 98, 76), cut=2); [g.block(q, 116, q + 8, 130, STL, cut=1.4) for q in (104, 206)]
    disc(g, 188, 92, 22, (58, 60, 64)); [g.shape([(188 + a_ * np.cos(v + s), 92 + a_ * np.sin(v + s)) for a_, s in ((20, -.13), (26, -.10), (26, .10), (20, .13))], STL, bevel=1.4) for v in np.arange(12) * np.pi / 6]; disc(g, 188, 92, 13, STL); disc(g, 188, 92, 5, (30, 31, 33)); [g.dot(188 + 9 * np.cos(v), 92 + 9 * np.sin(v), 1.2) for v in np.arange(6) * np.pi / 3]
    g.shape([(116, 86), (162, 82), (166, 90), (166, 110), (116, 112)], (156, 158, 152), bevel=2.4, mottle=.04); [g.bolt(q, z, 1.9, STL) for q, z in ((122, 92), (159, 89), (122, 106), (160, 105))]; crop_out(g, 'xo_field_workshop'); p = O / 'xo_field_workshop.png'; spark(Image.open(p).convert('RGBA'), X, Y + 3).save(p)
    for u in ARM: at_wreck(u)
ARM = {'tank_hunter': (124, 60), 'tank_scimitar': (118, 62), 'tank_siege': (118, 62), 'mech_spiritwolf': (122, 64), 'mech_timberwolf': (112, 58), 'apc_mastiff': (120, 62), 'mech_ursa': (122, 56)}
def at_wreck(u):
    at = ARM[u]; w = Image.open(O / f'xo_{u}_wreckage.png').convert('RGBA'); b = w.getchannel('A').point(lambda v: 255 * (v > 150)).getbbox(); w = w.crop(b); s = min(168 / w.width, 150 / w.height, 1.02); w = w.resize((round(w.width * s), round(w.height * s)), Image.LANCZOS); B = Image.new('RGBA', (248, 165)); B.alpha_composite(w, (238 - w.width, 160 - w.height)); g = Gun((248, 165)); X, Y = arm_(g, 30, 158, at); crop_out(g, 'tmp_arm'); B.alpha_composite(Image.open(O / 'tmp_arm.png').convert('RGBA')); (O / 'tmp_arm.png').unlink(); spark(B, X, Y).save(O / f'xo_{u}_workshop.png')
def wolf(u):
    im = Image.open(O / f'mechanical^xenonaut^xo_{u}^dead^default^default.png').convert('RGBA').rotate(90, expand=True); im = im.resize((240, round(im.height * 240 / im.width)), Image.LANCZOS); im = im if im.height <= 163 else im.resize((round(im.width * 163 / im.height * 1.06), 163), Image.LANCZOS); B = Image.new('RGBA', (248, 165)); B.alpha_composite(im, ((248 - im.width) // 2, (165 - im.height) // 2)); B.filter(ImageFilter.UnsharpMask(1, 60, 2)).save(O / f'xo_mech_{u}_wreckage.png')
if __name__ == '__main__':
    for u in HULLS:
        if len(sys.argv) < 2 or u in sys.argv[1:]: gunkit.RNG = np.random.default_rng(zlib.crc32(str(u).encode())); plates(u)
    if '--plates' not in sys.argv: wolf('spiritwolf'); wolf('timberwolf'); workshop()
