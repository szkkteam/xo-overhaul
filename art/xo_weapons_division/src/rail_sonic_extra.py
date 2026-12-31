"""Clips of Rail, Sonic and Gauss MK3, captured Mass and Ion guns with their clips.

  python art/xo_weapons_division/src/rail_sonic_extra.py [--only clip|alien] [--install mods/<mod>]

Rail clip  = graphite slab with steel dart tips; white bars = mark (drum: eight-sided).
Sonic clip = pressed steel magazine with contacts, drum for the minigun; painted bars = mark.
Mass = alien fusion gun in graphite with a white-hot line; Ion = alien plasma gun in dull drab with amber light and an array head.
"""
import argparse, shutil, zlib
import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes
import gunkit
from gunkit import *
from finish_icons import H, V, ROOT, finish
from mag_pulse import CL, disc, hull
from mag_pulse_extra import AMMO, DIM, RED2, CYAN, chain, hue, vanilla_gun
from rail_sonic import *
import gauss_mk3 as G3

RAIL_DIM = {**DIM, 'pistol': (28, 62), 'smg': (28, 80), 'rifle': (46, 78), 'shotgun': (64, 66), 'sniper': (60, 56), 'heavy': (82, 158), 'cannon': (80, 82)}

def rail_clip(c, mk):
    g = Gun((112, 224)); w, h = RAIL_DIM[c]; x0, x1, y0, y1 = 56 - w / 2, 56 + w / 2, 24, 24 + h
    if c == 'minigun': hexdrum(g, 56, 70, 50, mk); return g
    n = {'pistol': 1, 'smg': 1, 'rifle': 2, 'shotgun': 0, 'sniper': 2, 'heavy': 3, 'cannon': 1}[c]; p = (w - 16) / max(n, 1)
    for i in range(n): a = x0 + 6 + i * p; g.shape([(a + 1, y0 + 4), (a + 1, y0 - 6), (a + p / 2, y0 - (16 if c == 'cannon' else 13)), (a + p - 1, y0 - 6), (a + p - 1, y0 + 4)], COLD, bevel=2)      # dart tips
    P = [(x0, y0), (x1, y0), (x1, y1 - 8), (x1 - 6, y1), (x0, y1)]; g.shape(P, GRAPH, bevel=2.6, mottle=.03)
    g.recess([(x1 - 9, y0 + 3), (x1 - 3, y0 + 3), (x1 - 3, y1 - 10), (x1 - 9, y1 - 10)], P, mul=1.75, tint=(1, 1.02, 1.05), up=True, inset=1)
    g.shape(box_pts(x0 - 2, y0 + 5, x1 + 2, y0 + 12), COLD, bevel=1.5, mottle=.03); g.dot(x0 + 4, y0 + 8.5, 1); g.dot(x1 - 4, y0 + 8.5, 1)
    a, b, t, u = x0 + 5, x1 - (12 if w > 30 else 10), y0 + 17, y1 - 13
    if c == 'shotgun':                                   # sabots stand side by side, the mark is a bar below
        g.recess(box_pts(a, t, b, t + 17), mul=.45); k = 4; q = (b - a) / k; [g.light(a + 2.2 + i * q, t + 3, a + q - 1.6 + i * q, t + 14, col=HOT, halo=1.6) for i in range(k)]; t += 19
    g.recess(box_pts(a, t, b, u), mul=.45); H_ = u - t; s = min(H_ / 3, 30); e = min(8, s * .55)
    for i in range(mk): Y = t + s * (i + .5); q = min(3, (b - a) * .12); g.light(a + q, Y - e / 2, b - q, Y + e / 2, col=HOT, halo=1.8)
    if c == 'heavy':
        g.block(a + 1, u - 37, b - 1, u - 1, GRAPH, cut=3)
        for i in range(4): g.slot(a + 5 + i * 14, u - 34, a + 13 + i * 14, u - 6, slant=3)
    g.shape([(x0 - 3, y1 - 9), (x1 - 2, y1 - 9), (x1 - 7, y1 + 4), (x0 - 3, y1 + 4)], COLD, bevel=1.8, mottle=.03); return g

def sonic_clip(c, mk):
    """Pressed steel magazine in the class's size; the drum for the minigun."""
    g = Gun((112, 224))
    if c == 'minigun': sdrum(g, 56, 70, 48, mk); return g
    w, h = {**DIM, 'pistol': (26, 66), 'smg': (28, 82), 'rifle': (44, 80), 'shotgun': (66, 60), 'sniper': (58, 58), 'heavy': (80, 156), 'cannon': (84, 80)}[c]; x0, x1, y0, y1 = 56 - w / 2, 56 + w / 2, 24, 24 + h
    g.shape([(x0 + 4, y0 + 3), (x0 + 4, y0 - 5), (x0 + 8, y0 - 8), (x1 - 8, y0 - 8), (x1 - 4, y0 - 5), (x1 - 4, y0 + 3)], DRAB, bevel=1.8)                      # feed block with contacts
    n = max(2, int((w - 14) // 9)); [g.shape(box_pts(x0 + 9 + i * (w - 18) / n + 1, y0 - 6.5, x0 + 9 + (i + 1) * (w - 18) / n - 1, y0 - 2), (150, 122, 70), bevel=.7, ao=.2, rim=.7) for i in range(n)]
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; g.shape(P, GUN, bevel=2.4, mottle=.04, light=1.28); W = x1 - x0; u = y0 + h * .56
    k = 1 if w < 30 else 2 if w < 60 else 3; q = W * .62 / k
    for i in range(k): g.recess(oct_pts(x0 + W * .10 + i * q, y0 + 9, x0 + W * .10 + i * q + q * .70, u, 2), P, mul=.60)
    g.recess(box_pts(x1 - W * .20, y0 + 3, x1 - 2, y1 - 9), P, mul=1.35, up=True, inset=1.2); g.dot(x1 - W * .11, y0 + 9, 1.1); g.dot(x1 - W * .11, y1 - 15, 1.1)
    e = min(6.5, (y1 - 11 - u) / 5.2)
    for i in range(mk): Y = u + 5 + i * e * 1.75; g.flat(box_pts(x0 + W * .12, Y, x0 + W * .68, Y + e), PAINT)
    if c == 'heavy': g.block(x0 - 4, y0 + h * .30, x0 + 3, y0 + h * .52, OLIVE, cut=2); g.block(x1 - 3, y0 + h * .30, x1 + 4, y0 + h * .52, OLIVE, cut=2)
    if c == 'cannon': [g.bolt(X, y0 + 7, 2, IRON) for X in (x0 + 6, x1 - 6)]
    g.shape([(x0 - 3, y1 - 6), (x1 + 3, y1 - 6), (x1 + 3, y1 + 3), (x1, y1 + 6), (x0, y1 + 6), (x0 - 3, y1 + 3)], OLIVE, bevel=1.8, mottle=.03); return g

def gauss_clip(c):
    g = vanilla_gun(f'../ammo/ammo_{AMMO["mag"][c]}', G3.mk3); a = np.asarray(Image.open(V.parent / f'ammo/ammo_{AMMO["mag"][c]}.png').convert('RGBA'))[..., 3] > 128
    ys, xs = np.where(a); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; h = min(17, (y1 - y0) * .20)
    g.shape([(x0 - 3, y1 - h), (x1 + 3, y1 - h), (x1 + 3, y1 + 1), (x1 - 1, y1 + 5), (x0 + 1, y1 + 5), (x0 - 3, y1 + 1)], G3.WHITE, bevel=2, mottle=.02)      # white armoured foot with the three chevrons
    w = x1 - x0; p = min(12, (w - 2) / 3); m = (x0 + x1) / 2
    for i in range(3): X = m + (i - 1) * p; g.slot(X - p * .30, y1 - h + 3, X + p * .22, y1 + 1.5, slant=2); g.light(X - p * .24, y1 - h + 4, X + p * .10, y1 + .4, col=G3.AMBER, halo=1.3, slant=1.6)
    for s, X in ((-1, x0), (1, x1)): g.block(X - 3, y0 + (y1 - y0) * .34, X + 3, y0 + (y1 - y0) * .58, G3.COBALT, cut=1.5)
    return g

# ------------------------------------------------------------------------------------------------------- captured
def mass(c):                                             # white shell -> graphite with lit edges, green light -> white-hot
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; l = c.mean(2, keepdims=True); green = np.clip((g - np.maximum(r, b) - 14) / 40, 0, 1); hi = c.max(2, keepdims=True)
    core = binary_fill_holes(green > .35) & (g > 150); hot = np.maximum(green, gf(core.astype(float), .5))[..., None]      # the pure white centre of a light is only known by its green rim
    t = l / 255; body = 255 * (.13 + .34 * np.clip((t - .30) / .7, 0, 1) ** 2.2) * np.where(t < .30, t / .30, 1)
    return body * np.array([.98, 1.0, 1.05]) * (1 - hot) + hi * hot * np.array(HOT) / 255

CYAN2 = lambda r, g, b: (np.minimum(g, b) - r - 3) / 14
ION = chain(hue(RED2, (100, 100, 76), .50), hue(CYAN2, (232, 140, 40), .72))      # dull drab shell, amber light

def a_mass_rifle():
    g = vanilla_gun('alien_fusion_rifle', mass); hotline(g, 60, 262, 85.5, 4.6)
    for x in (92, 156, 220): clamp(g, x, 46, 125, 27, 13, 18)
    return g

def a_mass_lmg():
    g = vanilla_gun('alien_fusion_lmg', mass)
    for x in (32, 64): clamp(g, x, 84, 189, 34, 29, 20)
    hotline(g, 57, 159, 136, 17); g.light(0, 0, 0, 0, col=HOT, halo=3, pts=[(252, 128), (282, 128), (291, 136), (282, 144.5), (252, 144.5)])
    return g

def a_ion_rifle():
    g = vanilla_gun('alien_plasma_rifle', ION); q = Gun((g.w, g.h)); q.block(74, 70, 104, 98, GUN, cut=3); [q.slot(84 + i * 7, 75, 87.5 + i * 7, 94, slant=2) for i in range(3)]
    emitter(q, 22, 84, 50, 118, 4.2); g.im = Image.alpha_composite(g.im, q.im); return g

def a_ion_pistol():
    g = vanilla_gun('alien_plasma_pistol', ION); q = Gun((g.w, g.h)); emitter(q, 40, 92, 70, 118, 3.2, 7); g.im = Image.alpha_composite(g.im, q.im); return g

ALIEN = {'alien_mass_rifle': (a_mass_rifle, 'alien_fusion_rifle', 'laser_rifle_mask'), 'alien_mass_lmg': (a_mass_lmg, 'alien_fusion_lmg', 'laser_lmg_mask'),
         'alien_ion_rifle': (a_ion_rifle, 'alien_plasma_rifle', 'laser_rifle_mask'), 'alien_ion_pistol': (a_ion_pistol, 'alien_plasma_pistol', 'laser_pistol_mask'),
         **{f'alien_{n}_clip{s}': ((lambda n=n, s=s, v=v, f=f: vanilla_gun(f'../ammo/ammo_{v}{s}', f)), f'../ammo/ammo_{v}{s}', None) for n, v, f in (('mass', 'alien_fusion', mass), ('ion', 'alien_plasma', ION)) for s in ('', '_small')}}

def jobs():
    J = [(f'xo_{f}_{c}_mk{k}_clip', 'clip', (lambda f=f, c=c, k=k: (rail_clip if f == 'rail' else sonic_clip)(c, k)), f'../ammo/ammo_{AMMO["mag"][c]}', None) for f in ('rail', 'sonic') for c in CL for k in (1, 2, 3)]
    J += [(f'xo_gauss_{c}_mk3_clip', 'clip', (lambda c=c: gauss_clip(c)), f'../ammo/ammo_{AMMO["mag"][c]}', None) for c in G3.CLASSES]
    return J + [(i, 'alien', fn, p, mp) for i, (fn, p, mp) in ALIEN.items()]

def sheet():
    """Clips beside vanilla and slice 3 clips, captured guns beside their vanilla base."""
    from PIL import ImageDraw
    cols = ['gauss*', 'xo_mag_{}_mk3', 'xo_pulse_{}_mk3', 'xo_gauss_{}_mk3'] + [f'xo_{f}_{{}}_mk{k}' for f in ('rail', 'sonic') for k in (1, 2, 3)]
    S = Image.new('RGBA', (90 + 118 * 10 + 20 + 2 * 570, 30 + 8 * 200), (40, 44, 52, 255)); d = ImageDraw.Draw(S); O = Image.open
    for k, t in enumerate(('vanilla gauss', 'MAG MK3', 'PULSE MK3', 'GAUSS MK3', 'RAIL MK1', 'RAIL MK2', 'RAIL MK3', 'SONIC MK1', 'SONIC MK2', 'SONIC MK3')): d.text((94 + k * 118, 8), t, fill='white')
    for r, c in enumerate(CL):
        d.text((6, 60 + r * 200), c, fill='white')
        for k, q in enumerate(cols):
            p = V.parent / f"ammo/ammo_{AMMO['mag'][c]}.png" if k == 0 else H / f'icons/{q.format(c)}_clip.png'
            if p.exists(): S.alpha_composite(O(p).convert('RGBA').crop((0, 0, 112, 196)), (90 + k * 118, 24 + r * 200))
    X = 90 + 118 * 10 + 10; y = 24
    for i, (fn, p, mp) in ALIEN.items():
        if not mp: continue
        a, b = (O(q).convert('RGBA') for q in (V / f'{p}.png', H / f'icons/{i}.png')); S.alpha_composite(a, (X, y)); S.alpha_composite(b, (X + 570, y)); S.alpha_composite(O(H / f'icons/{i}_mask.png').convert('RGBA'), (X + 1030, y + 4)); d.text((X + 8, y + a.height - 14), p, fill='white'); d.text((X + 578, y + a.height - 14), i, fill='white'); y += a.height + 6
    for k, i in enumerate(j for j in ALIEN if '_clip' in j):
        S.alpha_composite(O(V / f'{ALIEN[i][1]}.png').convert('RGBA'), (X + k * 270, y + 10)); S.alpha_composite(O(H / f'icons/{i}.png').convert('RGBA'), (X + k * 270 + 125, y + 10)); d.text((X + k * 270 + 90, y + 126), i, fill='white')
    S.convert('RGB').save(H / 'renders/rail_sonic_gauss_clips_captured.png')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ap.add_argument('--skip', default='', help='id part, e.g. xo_sonic'); ns = ap.parse_args(); n = 0
    for i, kind, fn, p, mp in jobs():
        if ns.skip and ns.skip in i: continue
        if ns.only in (None, kind): gunkit.RNG = np.random.default_rng(zlib.crc32(i.encode())); finish(i, fn().array(), p, mp, target=None, frame=K)
        if ns.install:
            sub = 'ammo' if '_clip' in i else 'weapon'; t = ROOT / ns.install / 'texture/groundcombat/ui/item' / sub; t.mkdir(parents=True, exist_ok=True)
            for s in ('', '_mask') if mp else ('',): shutil.copy2(H / f'icons/{i}{s}.png', t / f'{i}{s}.png'); n += 1
    if ns.install: print('installed', n)
    sheet()
