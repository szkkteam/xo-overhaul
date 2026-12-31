"""Clips that looked alike although they do not interchange (release review 2026-12-23): Division, AntiMatter Core, mech cannons, droid guns.   python art/xo_release_ammo/src/ammo.py -> icons/
Division = steel with the grey-green plates of its guns and pale green stripes (one, two or three = the mark); the shape and the rounds on top tell the gun class."""
import sys, zlib
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; A = H.parent; I = H / 'icons'
sys.path[:0] = [str(A / 'xo_slice6_icons/src'), str(A / 'xo_slice5_icons/src'), str(A / 'xo_weapons_division/src')]
import antimatter as AM, mech_guns as MG, gunkit
from mech_guns import *
import finish_icons as F
from mag_pulse import CL, disc
AM.OUT = H; V_ = F.V.parent / 'ammo'; PL, STR, GREY, INKY = (84, 104, 101), (150, 206, 186), (98, 101, 102), (44, 47, 50); GOLD, TIP, SHELL_, RIM = (186, 146, 70), (176, 112, 70), (66, 96, 84), (176, 142, 76)
def rnd(n): gunkit.RNG = np.random.default_rng(zlib.crc32(n.encode()))
def bullet(g, x0, x1, y, tip, h=16):                     # one round, nose up
    w = x1 - x0; m = (x0 + x1) / 2; g.vcyl(x0, y - h * .35, x1, y + h * .75, GOLD); g.shape([(x0 + w * .08, y - h * .3), (x0 + w * .16, y - h * .75), (m - w * .12, y - h * 1.15), (m + w * .12, y - h * 1.15), (x1 - w * .16, y - h * .75), (x1 - w * .08, y - h * .3)], tip, bevel=w * .16)
def flatround(g, x0, x1, y, r):                          # a round lying in the lips, nose to the left
    g.cyl(x0 + (x1 - x0) * .42, y - r, x1, y + r, GOLD, cut=1.6); g.shape([(x0, y), (x0 + 6, y - r * .6), (x0 + (x1 - x0) * .42, y - r * .9), (x0 + (x1 - x0) * .42, y + r * .9), (x0 + 6, y + r * .6)], TIP, bevel=r * .5)
def division(c, mk):
    g = Gun((112, 224)); D = {'pistol': (28, 70), 'smg': (26, 84), 'rifle': (46, 76), 'shotgun': (64, 56), 'sniper': (72, 46), 'heavy': (84, 124), 'cannon': (80, 60)}
    def stripes(x0, x1, y, b, gap):
        for i in range(mk): g.shape(box_pts(x0, y + i * gap, x1, y + i * gap + b), STR, bevel=1.3)
    if c == 'minigun':                                    # belt drum
        x, y = 56, 84; [bullet(g, x + 9 + i * 10, x + 17 + i * 10, y - 38 + i * 4, TIP, 13) for i in range(3)]; disc(g, x, y, 45, GREY, mottle=.03); disc(g, x, y, 36, PL, bevel=2.4); disc(g, x, y, 13, GREY, bevel=2.4); disc(g, x, y, 5, INKY, bevel=1)
        for i in range(12): v = i * np.pi / 6 + .26; g.dot(x + 40.5 * np.cos(v), y + 40.5 * np.sin(v), 1.5)
        for i in range(mk): v = 2 * np.pi * i / mk - np.pi / 2; f = lambda r, t: (x + r * np.cos(v) - t * np.sin(v), y + r * np.sin(v) + t * np.cos(v)); g.shape([f(16, -5), f(33, -5), f(33, 5), f(16, 5)], STR, bevel=1.3)
        return g
    w, h = D[c]; x0, x1, y0 = 56 - w / 2, 56 + w / 2, 30; y1 = y0 + h
    if c == 'smg':                                        # curved box: slices along an arc
        q = lambda t: -20 * t * t + 9; L = np.linspace(0, 1, 12); P = [(x0 + q(t), y0 + h * t) for t in L] + [(x1 + q(t), y0 + h * t) for t in L[::-1]]; flatround(g, x0 + 9, x1 + 7, y0 - 3, 5); g.shape(P, GREY, bevel=2.2, mottle=.03)
        g.recess([(x0 + 6 + q(t), y0 + h * t) for t in L[1:-1]] + [(x0 + 10 + q(t), y0 + h * t) for t in L[1:-1][::-1]], P, mul=.62)
        for i in range(mk): t = .42 + i * .15; u = t + .085; g.shape([(x0 - 1.5 + q(t), y0 + h * t), (x1 + 1.5 + q(t), y0 + h * t), (x1 + 1.5 + q(u), y0 + h * u), (x0 - 1.5 + q(u), y0 + h * u)], STR, bevel=1.2)
        g.shape([(x0 - 3 + q(1), y1 - 6), (x1 + 3 + q(1), y1 - 6), (x1 + 2 + q(1), y1 + 4), (x0 - 4 + q(1), y1 + 4)], INKY, bevel=2); return g
    if c == 'shotgun': [(g.vcyl(x0 + 3 + i * 14.8, y0 - 20, x0 + 16 + i * 14.8, y0 + 8, SHELL_), g.vcyl(x0 + 2.4 + i * 14.8, y0 - 23, x0 + 16.6 + i * 14.8, y0 - 13, RIM)) for i in range(4)]      # brass heads up
    elif c == 'cannon': [bullet(g, x0 + 5 + i * 37, x0 + 38 + i * 37, y0, (120, 60, 48), 30) for i in range(2)]
    elif c == 'sniper': flatround(g, x0 + 2, x1 - 3, y0 - 6, 6.5)
    elif c == 'heavy':                                    # can with the belt over the edge
        g.block(x0 + 20, y0 - 16, x1 - 20, y0 - 9, INKY, cut=2); [g.block(q, y0 - 14, q + 6, y0 + 2, INKY, cut=1.5) for q in (x0 + 18, x1 - 24)]
    else: flatround(g, x0 + 2, x1 - 3, y0 - 3, 5.5 if c == 'rifle' else 5)
    P = [(x0 + (7 if c == 'pistol' else 0), y0), (x1 + (7 if c == 'pistol' else 0), y0), (x1, y1), (x0, y1)] if c == 'pistol' else box_pts(x0, y0, x1, y1); g.shape(P, GREY, bevel=2.6, mottle=.03)
    if c == 'heavy':
        g.shape(box_pts(x0 - 3, y0, x1 + 3, y0 + 13), INKY, bevel=2); g.shape(oct_pts(x0 + 7, y0 + 20, x1 - 7, y0 + 82, 4), PL, bevel=2.2, mottle=.04); stripes(x0 + 7, x1 - 7, y0 + 28, 9, 16)
        g.recess(box_pts(x0 + 8, y0 + 90, x1 - 8, y1 - 10), mul=.45); [bullet(g, x0 + 11 + i * 10.6, x0 + 20 + i * 10.6, y0 + 102, TIP, 13) for i in range(6)]; g.shape(box_pts(x0 - 2, y1 - 5, x1 + 2, y1 + 5), INKY, bevel=2); return g
    if c in ('rifle', 'sniper', 'shotgun', 'cannon'): g.shape(oct_pts(x0 + 5, y0 + 7, x1 - 5, y1 - 11, 4), PL, bevel=2, mottle=.04)
    else: g.recess([(x0 + 11, y0 + 5), (x0 + 15, y0 + 5), (x0 + 11, y1 - 12), (x0 + 7, y1 - 12)], P, mul=.6)
    b, gap, top = {'pistol': (7, 11.5, 26), 'rifle': (8, 13, 22), 'shotgun': (6.5, 10.5, 12), 'sniper': (5, 7.6, 11), 'cannon': (7, 11, 13)}[c]; s = lambda y: 7 * (1 - (y - y0) / h) if c == 'pistol' else 0
    for i in range(mk): y = y0 + top + i * gap; g.shape([(x0 - 1.5 + s(y), y), (x1 + 1.5 + s(y), y), (x1 + 1.5 + s(y + b), y + b), (x0 - 1.5 + s(y + b), y + b)], STR, bevel=1.3)
    g.shape([(x0 - 3, y1 - 7), (x1 + 3, y1 - 7), (x1 + 3, y1 + 4), (x0 - 3, y1 + 4)], INKY, bevel=2); return g
def core(c):                                             # MK4: the same cell in the pale ceramic of the Ancient guns
    a, b = AM.LEAD, AM.BONE; AM.LEAD, AM.BONE = (206, 198, 176), (72, 70, 82); g = AM.cell_clip(c); AM.LEAD, AM.BONE = a, b; return g
def mech_cannon(fam):
    """Broad case with two big charges on top; the gun's cell is tall and narrow with a handle."""
    g = Gun((112, 224)); a, b = MG.SKIN[fam]; Y = 100; b2 = 192
    for x in (13, 59):
        if fam == 'mag': g.vcyl(x, 52, x + 40, Y + 10, COPPER); g.shape([(x + 2, 54), (x + 7, 36), (x + 15, 22), (x + 25, 22), (x + 33, 36), (x + 38, 54)], BARE, bevel=5)
        elif fam == 'gauss': g.vcyl(x, 46, x + 40, Y + 10, WHITE); g.shape([(x + 2, 48), (x + 10, 24), (x + 30, 24), (x + 38, 48)], GBLUE, bevel=4); g.light(x + 5, 62, x + 35, 72, col=ORG, halo=2.4, core=.35)
        elif fam == 'rail': g.shape([(x + 4, Y + 10), (x + 4, 58), (x + 20, 16), (x + 36, 58), (x + 36, Y + 10)], COLD, bevel=5); g.light(x + 10, 70, x + 30, 80, col=HOT, halo=2.2)
        elif fam == 'pulse': MG.vcapsule(g, x, 22, x + 40, Y + 10, cap=17)
        else: g.shape(smooth([(x, Y + 10), (x, 46), (x + 12, 24), (x + 28, 24), (x + 40, 46), (x + 40, Y + 10)], 2), SHELL, bevel=5, mottle=.03); g.light(x + 11, 48, x + 29, 86, col=AMBER, halo=3, power=.8, core=.30)
    g.shape(oct_pts(6, Y, 106, b2, 10), a, bevel=3.6, mottle=.03); g.shape(oct_pts(15, Y + 12, 97, b2 - 12, 7), b, bevel=2.2, mottle=.04, light=.92); g.shape(oct_pts(2, Y - 4, 110, Y + 12, 4), IRON, bevel=2.4, mottle=.03); g.shape(oct_pts(2, b2 - 10, 110, b2 + 6, 4), IRON, bevel=2.4, mottle=.03)
    [g.bolt(x, y, 2.6, (150, 152, 152)) for x in (10, 102) for y in (Y + 4, b2 - 2)]; col = {'mag': COPPER, 'gauss': ORG, 'rail': HOT, 'pulse': (170, 110, 255), 'ion': AMBER}[fam]
    for i in range(2):
        x = 26 + i * 34; g.slot(x, Y + 24, x + 26, b2 - 22); (g.block(x + 3, Y + 28, x + 23, b2 - 26, COPPER, cut=3) if fam == 'mag' else g.light(x + 4, Y + 29, x + 22, b2 - 27, col=col, halo=2.4, core=.35))
    return g
OR, WH = (224, 98, 34), (206, 210, 212)
def droid(src):
    """The soldier's machinegun clip in the holder of the droid guns: white rails, orange foot with the droid's face."""
    g = Gun((112, 224)); p = np.asarray(Image.open(src).convert('RGBA')).copy(); p[..., 3] = np.where(p[..., 3] > 200, p[..., 3], 0); im = Image.fromarray(p, 'RGBA'); x0, y0, x1, y1 = im.getbbox(); im = im.crop((x0, y0, x1, y1)); s = min(74 / im.width, 132 / im.height, 1.35); w, h = im.width * s, im.height * s
    X0, X1, T = 56 - w / 2, 56 + w / 2, 30; g.block(X0 - 4, T + 10, X1 + 4, T + h + 8, INKY, cut=3); g.paste(im, (X0, T, X1, T + h)); B = T + h
    for q in (X0 - 11, X1 + 1): g.shape(oct_pts(q, T + h * .14, q + 10, B + 8, 3), WH, bevel=2.4, mottle=.03); g.shape(box_pts(q - 1, T + h * .34, q + 11, T + h * .34 + 9), OR, bevel=1.4); g.bolt(q + 5, T + h * .14 + 7, 1.9, IRON)
    a, b = min(X0 - 13, 22), max(X1 + 13, 90); g.shape(oct_pts(a, B + 1, b, B + 38, 7), OR, bevel=3, mottle=.03); c, y = 56, B + 19.5      # face: helmet, brow, two eyes, jaw
    g.shape([(c - 13, y - 5), (c - 8, y - 13), (c + 8, y - 13), (c + 13, y - 5), (c + 11, y + 6), (c + 5, y + 14), (c - 5, y + 14), (c - 11, y + 6)], WH, bevel=2.2); g.shape([(c - 11, y - 3), (c + 11, y - 3), (c + 9, y + 4), (c - 9, y + 4)], (24, 27, 31), bevel=.8, ao=0); [g.light(c + k * 5.2 - 2.6, y - 1.4, c + k * 5.2 + 2.6, y + 2.2, col=(90, 220, 235), halo=1.6, core=.4) for k in (-1, 1)]; [g.slot(c - 4 + k * 3, y + 7, c - 2.4 + k * 3, y + 12) for k in range(3)]
    [g.bolt(q, y, 2.2, IRON) for q in (a + 7, b - 7)]; return g
DROID = {'ballistic': V_ / 'ammo_ballistic_lmg.png', 'gauss': V_ / 'ammo_gauss_lmg.png', 'laser': V_ / 'ammo_laser_heavy.png', 'plasma': V_ / 'ammo_plasma_lmg.png', 'rail': A.parent / 'mods/_xo_next/texture/groundcombat/ui/item/ammo/xo_rail_heavy_mk1_clip.png'}
JOBS = {**{f'xo_division_{c}_mk{m}_clip': (lambda c=c, m=m: division(c, m), c == 'heavy') for c in CL for m in (1, 2, 3)}, **{f'xo_antimatter_core_{c}': (lambda c=c: core(c), c == 'heavy') for c in CL}, **{f'xo_mech_cell_{f}_cannon': (lambda f=f: mech_cannon(f), True) for f in MG.BR}, **{f'xo_droid_lmg_{k}': (lambda p=p: droid(p), True) for k, p in DROID.items()}}
def one(n): rnd(n.replace('mk2', 'mk1').replace('mk3', 'mk1')); fn, tall = JOBS[n]; AM.save_clip(fn(), n, tall)
if __name__ == '__main__':
    from multiprocessing import Pool
    todo = [n for n in JOBS if len(sys.argv) < 2 or any(w in n for w in sys.argv[1:])]
    with Pool(3) as p: p.map(one, todo, chunksize=2)
    print(len(todo), 'icons')
