"""MAG and Pulse clips (one per class and mark), captured Matergy / Wave guns, vehicle guns.

  python art/xo_weapons_division/src/mag_pulse_extra.py [--install mods/_xo_next] [--only clip|alien|vehicle]

Clips and captured guns follow the family code: copper bars / glowing cells = the mark. Captured guns and vehicle guns are
recoloured vanilla icons with drawn coils, rails, vanes and cells added.
"""
import argparse, shutil
import numpy as np
from PIL import Image, ImageDraw
import finish_icons as F
from finish_icons import H, V, ROOT, finish
from gunkit import *
import kitbash_icons as KB
from mag_pulse import CL, disc, hull, capbank, cellpack

AMMO = {'mag': {'pistol': 'gauss_pistol', 'smg': 'gauss_rifle', 'rifle': 'gauss_rifle', 'shotgun': 'gauss_shotgun', 'sniper': 'gauss_sniper', 'heavy': 'gauss_lmg', 'minigun': 'gauss_lmg', 'cannon': 'gauss_sniper'},
        'pulse': {'pistol': 'laser_small', 'smg': 'laser_rifle', 'rifle': 'laser_rifle', 'shotgun': 'laser_shotgun', 'sniper': 'laser_sniper', 'heavy': 'laser_heavy', 'minigun': 'laser_heavy', 'cannon': 'laser_sniper'}}
# drawn size (w, h) and the box in the 112-px cell the clip is fitted into
DIM = {'pistol': (26, 66), 'smg': (26, 80), 'rifle': (44, 76), 'shotgun': (54, 74), 'sniper': (58, 54), 'heavy': (82, 160), 'minigun': (92, 92), 'cannon': (76, 84)}


def drum(g, fam, x, y, r, mk):
    if fam == 'mag':
        disc(g, x, y, r, (100, 102, 103), mottle=.03); disc(g, x, y, r * .76, SOOT); disc(g, x, y, r * .24, BARE)
        for i in range(mk): a = 2 * np.pi * i / mk - np.pi / 2; disc(g, x + r * .5 * np.cos(a), y + r * .5 * np.sin(a), r * .16, COPPER, bevel=2)
    else:
        disc(g, x, y, r, TITAN, mottle=.03); disc(g, x, y, r * .80, PLUM)
        for i in range(mk): a = 2 * np.pi * i / mk - np.pi / 2; X, Y = x + r * .46 * np.cos(a), y + r * .46 * np.sin(a); disc(g, X, Y, r * .27, TITAN, bevel=2); s = r * .17; g.light(X - s, Y - s, X + s, Y + s, col=VIOLET, halo=2.6, core=.55, pts=[(X + s * 1.15 * np.cos(v), Y + s * 1.15 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 25)[:-1]])
        disc(g, x, y, r * .15, TITAN, bevel=2)

def clip(fam, c, mk):
    w, h = DIM[c]; g = Gun((112, 224)); x0, y0, x1, y1 = 56 - w / 2, 20, 56 + w / 2, 20 + h
    if c == 'minigun': drum(g, fam, 56, 80, 46, mk); return g
    if fam == 'mag':
        n = max(1, round((w - 10) / 11)); p = (w - 10) / n                                       # copper-jacketed slugs in the lips
        if c in ('shotgun', 'cannon'):
            for i in range(n // (2 if c == 'cannon' else 1)): q = p * (2 if c == 'cannon' else 1); g.vcyl(x0 + 6 + i * q, y0 - 15, x0 + 4 + (i + 1) * q, y0 + 12, COPPER, tip=BARE)
        else: g.cyl(x0 + 4, y0 - 7, x1 - 6, y0 + 2, COPPER, cut=3)
        g.shape([(x0, y0), (x1, y0), (x1, y1 - 4), (x0, y1 - 4)], (104, 106, 107), bevel=2.2, mottle=.03)
        for x in (x0 + w * .33, x0 + w * .67): seam(g, (x, y0 + 5), (x, y0 + h * .28))
        b = min(9, h * .11)
        for i in range(mk): y = y0 + h * .36 + i * b * 1.5; g.shape(box_pts(x0 - 1.5, y, x1 + 1.5, y + b), COPPER, bevel=1.3)
        g.shape([(x0 - 3, y1 - 8), (x1 + 3, y1 - 8), (x1 + 3, y1 + 3), (x0 - 3, y1 + 3)], SOOT)
        if c == 'heavy': g.block(x0 + 12, y0 - 14, x1 - 12, y0 - 7, SOOT, cut=2); g.block(x0 + 12, y0 + 104, x1 - 12, y1 - 16, SOOT, cut=4); [g.shape(box_pts(x0 + 18 + i * 12, y0 + 110, x0 + 26 + i * 12, y1 - 22), COPPER, bevel=1) for i in range(4)]
        return g
    gap = 2; cw = (w - gap * (mk - 1)) / mk                                                       # pulse: the mark is the number of cells
    cw = max(min(cw, 30), 12); W = mk * (cw + gap) - gap; a = 56 - W / 2
    g.block(a + 2, y0 + 4, a + W - 2, y1 - 4, (40, 36, 50), cut=1)
    for i in range(mk): vcapsule(g, a + i * (cw + gap), y0, a + i * (cw + gap) + cw, y1, cap=max(6, h * .09))
    B = max(W, w * .7) / 2
    if c in ('heavy', 'cannon', 'shotgun', 'rifle'): g.block(56 - B - 4, y0 + h * .46, 56 + B + 4, y0 + h * .56, PLUM, cut=2)
    hull(g, [(56 - B - 5, y1 - 7), (56 + B + 5, y1 - 7), (56 + B + 5, y1 + 5), (56 + B - 2, y1 + 9), (56 - B + 2, y1 + 9), (56 - B - 5, y1 + 5)], TITAN, bevel=2)
    hull(g, [(56 - B - 2, y0 - 6), (56 + B + 2, y0 - 6), (56 + B + 2, y0 + 5), (56 - B - 2, y0 + 5)], PLUM, bevel=2); g.slot(56 - B * .5, y0 - 3.5, 56 + B * .5, y0 + .5)
    return g


# ------------------------------------------------------------------------------------------------- captured and vehicle
def vanilla_gun(name, fn):
    a = np.asarray(Image.open(V / f'{name}.png').convert('RGBA')).astype(float).copy(); a[..., 3] = np.where(a[..., 3] < 110, 0, a[..., 3])
    a[..., :3] = np.clip(fn(a[..., :3]), 0, 255); im = KB.rgba(a); g = Gun(im.size)
    g.comp(im.resize((im.width * K, im.height * K), Image.LANCZOS), g.xy(0, 0)); return g

def shear(g, draw, s, xc):
    """draw(q) on an empty canvas, then slide columns so the horizontal axis rises to the right by slope s."""
    q = Gun((g.w, g.h)); draw(q)
    g.im = Image.alpha_composite(g.im, q.im.transform(q.im.size, Image.AFFINE, (1, 0, 0, s, 1, -s * (xc + PX) * K), Image.BICUBIC))

def hue(sel, to, gain=1.0):                             # where sel(r,g,b) weight -> shade by the brightest channel in colour `to`
    def f(c):
        r, gg, b = c[..., 0], c[..., 1], c[..., 2]; w = np.clip(sel(r, gg, b), 0, 1)[..., None]; hi = c.max(2, keepdims=True); lo = c.min(2, keepdims=True)
        t = np.array(to, float) / max(to); return c * (1 - w) + (lo + (hi - lo) * t) * gain * w
    return f

RED2 = lambda r, g, b: (r - np.maximum(g, b) - 22) / 34
CYAN = lambda r, g, b: (np.minimum(g, b) - r - 14) / 30
def chain(*fs):
    def f(c):
        for q in fs: c = q(c)
        return c
    return f

def slate(c):                                          # grey-blue alien shell -> dark burnt copper; keep the lights
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; lamp = np.clip((r - b - 40) / 40, 0, 1)[..., None]; l = c.mean(2, keepdims=True)
    return (l * .92 * np.array([1.16, .84, .68])) * (1 - lamp) + np.clip(c * np.array([1.15, 1.05, .8]), 0, 255) * lamp

WAVE = chain(hue(RED2, (136, 72, 184), .80), hue(CYAN, (214, 128, 255), 1.0))

def a_matergy_rifle():
    g = vanilla_gun('alien_magnetic_rifle', slate)
    for x in (96, 140, 184): coil(g, x, 47, x + 26, 112, flange=3.4, hot=True)
    g.light(40, 82, 92, 84.5, col=ARC, halo=2.6); return g

def a_matergy_lmg():
    g = vanilla_gun('alien_magnetic_lmg', slate)
    for x in (66, 114, 162, 210): coil(g, x, 34, x + 30, 112, flange=3.6, hot=True)
    g.light(28, 77, 62, 80, col=ARC, halo=2.6); return g

def a_wave_rifle():
    g = vanilla_gun('alien_plasma_rifle', WAVE); vanes(g, 40, 62, 84, 104, 5, taper=.35, col=(150, 146, 162)); g.cyl(30, 54, 40, 112, (150, 146, 162)); g.light(28.5, 74, 33, 92, col=VIOLET, halo=2); return g

def a_wave_pistol():
    g = vanilla_gun('alien_plasma_pistol', WAVE); vanes(g, 52, 77, 86, 111, 4, taper=.35, col=(150, 146, 162)); g.cyl(43, 71, 52, 117, (150, 146, 162)); g.light(41.5, 86, 45.5, 102, col=VIOLET, halo=2); return g

def box_coil(g, base, x, w, yt, yb, s, depth, m, dy=.12, flange=9, pitch=4.4):
    """Square magnet coil round a barrel drawn in 3/4 view (muzzle lower left, front face to the left, top face visible).
    x, w = near edge of the front plane and length along the barrel; yt, yb = barrel's near side at x; s = rise of the axis per px;
    depth = width of the barrel's front face in px, dy = its rise per px; m = how far the coil stands off. The barrel in front of the coil is put back on top."""
    N = lambda t, y: (x + m * .7 + t, y - s * t)                       # near side plane: t along the barrel
    F = lambda t, y: (x + m * .7 + t - depth - 2 * m * .9, y - s * t - dy * (depth + 2 * m * .9))   # far side plane
    T, B = yt - m, yb + m
    def ring(t0, t1, col, grow=0, front=True):
        T_, B_ = T - grow, B + grow
        g.shape([F(t0, T_), N(t0, T_), N(t1, T_), F(t1, T_)], tuple(min(255, int(v * 1.22)) for v in col), bevel=1.0, ao=.35)                  # top face
        g.shape([N(t0, T_), N(t1, T_), N(t1, B_), N(t0, B_)], col, bevel=1.2, shade=lambda v: 1.16 - .52 * v, ao=.45)                           # near side
        if front: g.shape([F(t0, T_), N(t0, T_), N(t0, B_), F(t0, B_)], tuple(int(v * .62) for v in col), bevel=1.4, ao=0)                      # front face
    ring(w - flange, w, BARE, 1.5)
    ring(flange - 1, w - flange + 1, COPPER, -2.5, front=False)
    n = round((w - 2 * flange) / pitch); p = (w - 2 * flange) / n; T2, B2 = T + 2.5, B - 2.5
    for i in range(n + 1):                                             # windings run round the edge: up the side, back over the top
        t = flange + i * p
        g.flat([N(t - .6, T2), N(t + .6, T2), N(t + .6, B2), N(t - .6, B2)], (62, 27, 15)); g.flat([F(t - .5, T2), N(t - .5, T2), N(t + .5, T2), F(t + .5, T2)], (92, 44, 24))
        if i < n: g.flat([N(t + p * .4, T2 + 3), N(t + p * .4 + 1.1, T2 + 3), N(t + p * .4 + .8, T2 + (B2 - T2) * .30), N(t + p * .4 + .3, T2 + (B2 - T2) * .30)], (244, 176, 128), blur=.45)
    ring(0, flange, BARE, 1.5)
    q = lambda t, y: N(t, y)
    for y in (T + 7, (T + B) / 2, B - 7): g.dot(*q(flange / 2, y), 1.4); g.dot(*q(w - flange / 2, y), 1.4)
    g.light(0, 0, 0, 0, col=ARC, halo=2, pts=[N(flange + 2, B2 - 6), N(w - flange - 2, B2 - 6), N(w - flange - 2, B2 - 3), N(flange + 2, B2 - 3)])
    cut = [(-200, -200), (x - depth, -200), (x - depth, yt - dy * depth), (x, yt), (x, yb + 60), (-200, yb + 60)]                                 # barrel in front of the coil plane
    mk = Image.new('L', g.im.size, 0); ImageDraw.Draw(mk).polygon([g.xy(*p_) for p_ in cut], fill=255)
    sh = base.copy(); sh.putalpha(Image.fromarray(np.minimum(np.asarray(mk), np.asarray(base.getchannel('A')))))
    al = np.asarray(sh.getchannel('A')) / 255.; g.shadow(al, (0, 0), .55); g.im = Image.alpha_composite(g.im, sh)

def v_cannon_mag():
    g = vanilla_gun('vehicle/vehicle_cannon_gauss', lambda c: c)
    a = np.asarray(g.im).astype(float).copy(); X, Y = g.xy(46, 0); c = a[:, :X]; hot = np.clip((c[..., 0] - c[..., 2] - 60) / 50, 0, 1)[..., None]                       # no lens, no lens glow on the rim
    c[..., :3] = c[..., :3] * (1 - hot) + hot * c[..., :3].mean(2, keepdims=True) * np.array([.62, .60, .56]); g.im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    # muzzle: the glowing lens becomes two rail ends with a hot gap
    g.shape([(35, 90), (79, 99), (79, 184), (38, 183)], (26, 26, 28), bevel=2, ao=0)
    g.light(0, 0, 0, 0, col=ARC, halo=5, pts=[(42, 130), (77, 136), (77, 148), (42, 143)])
    g.shape([(38, 94), (77, 102), (77, 129), (38, 123)], BARE, bevel=2.4); g.shape([(40, 151), (77, 155), (77, 181), (41, 180)], BARE, bevel=2.4, light=.85)
    for P in ([(43, 101), (72, 107), (72, 113), (43, 107)], [(45, 163), (72, 166), (72, 172), (45, 169)]): g.recess(P, mul=.55)
    base = g.im.copy()
    for x in (196, 116): box_coil(g, base, x, 62, 99 - .165 * (x - 80), 186 - .165 * (x - 80), .165, 48, 9)
    return g

def v_smg_mag():
    g = vanilla_gun('vehicle/vehicle_smg_gauss', lambda c: c); base = g.im.copy()
    for x in (246, 200, 154): box_coil(g, base, x, 36, 101 - .19 * (x - 145), 196 - .24 * (x - 145), .19, 27, 6, flange=6, pitch=3.8)
    return g

def v_smg_pulse():
    yel = lambda r, gg, b: np.where((r > 95) & (gg - b > 55), 1, 0)
    g = vanilla_gun('vehicle/vehicle_smg_laser', chain(hue(RED2, VIOLET, 1.1), hue(yel, (150, 146, 162), .9)))
    def d(q):
        for y in (110, 158):
            vanes(q, 56, y - 21, 116, y + 21, 6, taper=.12); q.cyl(44, y - 26, 58, y + 26, TITAN, cut=2.5); q.light(42.5, y - 13, 48, y + 13, col=VIOLET, halo=2.6)
        capsule(q, 136, 144, 252, 174, 10)
    shear(g, d, .19, 120); return g


EXTRA = {'alien_matergy_rifle': (a_matergy_rifle, 'alien_magnetic_rifle', 'laser_rifle_mask', ''), 'alien_matergy_lmg': (a_matergy_lmg, 'alien_magnetic_lmg', 'laser_lmg_mask', ''),
         'alien_wave_rifle': (a_wave_rifle, 'alien_plasma_rifle', 'laser_rifle_mask', ''), 'alien_wave_pistol': (a_wave_pistol, 'alien_plasma_pistol', 'laser_pistol_mask', ''),
         'xo_vehicle_cannon_mag': (v_cannon_mag, 'vehicle/vehicle_cannon_gauss', 'vehicle/vehicle_cannon_gauss_mask', 'vehicle/'), 'xo_vehicle_smg_mag': (v_smg_mag, 'vehicle/vehicle_smg_gauss', 'vehicle/vehicle_cannon_gauss_mask', 'vehicle/'),
         'xo_vehicle_smg_pulse': (v_smg_pulse, 'vehicle/vehicle_smg_laser', 'vehicle/vehicle_cannon_gauss_mask', 'vehicle/')}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ns = ap.parse_args(); files = []
    for fam in ('mag', 'pulse'):
        for c in CL:
            for m in (1, 2, 3):
                i = f'xo_{fam}_{c}_mk{m}_clip'; files.append((f'{i}.png', f'ammo/{i}.png'))
                if ns.only in (None, 'clip'): finish(i, clip(fam, c, m).array(), f'../ammo/ammo_{AMMO[fam][c]}', None, target=None, frame=K)
    for i, (fn, p, mp, sub) in EXTRA.items():
        files += [(f'{i}{s}.png', f'weapon/{sub}{i}{s}.png') for s in ('', '_mask')]
        if ns.only in (None, 'alien' if i.startswith('alien') else 'vehicle'): finish(i, fn().array(), p, mp, target=None)
    S = Image.new('RGBA', (9 * 230, 24 + 8 * 236 + 7 * 236), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
    for r, c in enumerate(CL):
        ps = [V.parent / f"ammo/ammo_{AMMO[f][c]}.png" for f in ('mag', 'pulse')] + [H / f'icons/xo_{f}_{c}_mk{m}_clip.png' for f in ('mag', 'pulse') for m in (1, 2, 3)]
        for k, p in enumerate(ps): S.alpha_composite(Image.open(p).convert('RGBA'), (k * 230 + 50, 24 + r * 236)); d.text((k * 230 + 6, 24 + r * 236 + 222), p.stem[:36], fill=(205, 205, 205))
    for r, (i, (fn, p, mp, sub)) in enumerate(EXTRA.items()):
        y = 24 + (8 + r) * 236
        for x, q in ((0, V / f'{p}.png'), (600, H / f'icons/{i}.png'), (1200, H / f'icons/{i}_mask.png')): S.alpha_composite(Image.open(q).convert('RGBA'), (x + 5, y))
        d.text((8, y + 222), p, fill='white'); d.text((608, y + 222), i, fill='white')
    S.convert('RGB').save(H / 'renders/mag_pulse_clips_captured_vehicle.png')
    if ns.install:
        for a, b in files: t = ROOT / ns.install / 'texture/groundcombat/ui/item' / b; t.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(H / f'icons/{a}', t)
        print('installed', len(files))
