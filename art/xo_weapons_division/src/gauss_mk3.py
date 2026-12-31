"""Gauss MK3 (the five classes vanilla has): the vanilla gauss icon with whiter plates and deeper blue, plus drawn MK3 parts:
armoured rail tips, blue saddle with three lit chevrons (= MK3), bigger optic, extra accumulator.

  python art/xo_weapons_division/src/gauss_mk3.py [--only rifle] [--install mods/<mod>]
"""
import argparse, shutil, zlib
import numpy as np
import gunkit
from gunkit import *
from finish_icons import H, ROOT, finish
from mag_pulse_extra import vanilla_gun
from rail_sonic import PEER

WHITE, COBALT, NIGHT, AMBER = (188, 191, 194), (38, 78, 138), (42, 43, 45), (255, 132, 36)
CLASSES = ('pistol', 'rifle', 'shotgun', 'sniper', 'heavy')


def mk3(c):
    """Silver -> near white, blue -> cobalt; black, orange and red parts stay."""
    l = c.mean(2, keepdims=True); sat = c.max(2, keepdims=True) - c.min(2, keepdims=True); b = np.clip((c[..., 2:] - c[..., :1] - 18) / 26, 0, 1)
    w = np.clip((l - 84) / 50, 0, 1) * np.clip(1 - (sat - 14) / 20, 0, 1); out = c * (1 + .30 * w) + np.array([-1, 0, 2.]) * w
    return out * (1 - b) + np.clip((l + (c - l) * 1.30) * 1.16, 0, 255) * b

def tip(g, x0, x1, y0, y1, low=False):                  # armoured shoe over a rail end, blue band behind the cutting edge
    h = y1 - y0; P = [(x0, y0 + h * .45), (x0 + h * .5, y0), (x1 + 7, y0), (x1, y1), (x0, y1)]
    if low: P = [(x, y0 + y1 - y) for x, y in P]
    g.shape(P, WHITE, bevel=2, mottle=.02); f = lambda a, b: (x0 + (x1 - x0) * a, y0 + h * (1 - b if low else b))
    g.shape([f(.52, -.05), f(.74, -.05), f(.68, 1.05), f(.46, 1.05)], COBALT, bevel=1.2); g.dot(*f(.88, .5), 1.1); g.recess([f(.10, .66), f(.40, .66), f(.40, .84), f(.10, .84)], mul=.55)

def saddle(g, x0, x1, y0, y1, n=3):                      # blue armour over the upper rail; the lit chevrons are the mark
    P = [(x0, y1), (x0 + 10, y0), (x1 - 6, y0), (x1 + 6, y1)]; g.shape(P, COBALT, bevel=2, mottle=.02); h = y1 - y0
    g.recess([(x0 + 12, y0 + 2), (x1 - 8, y0 + 2), (x1 - 6, y0 + h * .34), (x0 + 9, y0 + h * .34)], P, mul=1.4, up=True, line=.6, inset=.6)
    m = (x0 + x1) / 2
    for i in range(n): x = m - n * 6.5 + i * 13; g.slot(x - 1, y0 + h * .42, x + 7, y1 - 1.6, slant=3.5); g.light(x + 1, y0 + h * .48, x + 5, y1 - 2.4, col=AMBER, halo=1.8, slant=2.6)
    g.dot(x0 + 13, y0 + h * .66, 1); g.dot(x1 - 7, y0 + h * .66, 1)

def optic(g, x0, x1, y0, y1):
    h = y1 - y0; g.block(x0 + 14, y1 - 3, x1 - 12, y1 + 7, NIGHT, cut=1)
    g.shape([(x0, y0 + 2), (x0 + 5, y0), (x1 - 12, y0), (x1, y0 + h * .4), (x1, y1), (x0, y1)], WHITE, bevel=2, mottle=.02)
    g.shape([(x0 + 16, y0 + h * .34), (x1 - 18, y0 + h * .34), (x1 - 10, y0 + h * .60), (x1 - 14, y0 + h * .82), (x0 + 16, y0 + h * .82)], NIGHT, bevel=1, ao=0); g.shape([(x0 - 3, y0), (x0 + 5, y0 - 1), (x0 + 5, y1 + 1), (x0 - 3, y1)], COBALT, bevel=1.3)
    g.light(x0 + 22, y0 + h * .50, x0 + 30, y0 + h * .66, col=AMBER, halo=1.4); g.dot(x1 - 6, y1 - 4, 1)

def accumulator(g, x0, y0, x1, y1, n):                   # white cell block with blue caps
    g.block(x0, y0, x1, y1, (150, 153, 156), cut=4, mottle=.02); g.shape(oct_pts(x0 - 2, y0 - 1, x0 + 7, y1 + 1, 2), COBALT, bevel=1.4); g.shape(oct_pts(x1 - 7, y0 - 1, x1 + 2, y1 + 1, 2), COBALT, bevel=1.4)
    p = (x1 - x0 - 22) / n
    for i in range(n): g.slot(x0 + 12 + i * p, y0 + 4, x0 + 9 + (i + 1) * p, y1 - 4)

def base(n): return vanilla_gun(n, mk3)

def g_rifle():
    g = base('gauss_rifle'); g.shape([(52, 78), (92, 78), (100, 88), (52, 88)], NIGHT, bevel=1.4); g.shape([(52, 101), (100, 101), (92, 110), (52, 110)], NIGHT, bevel=1.4)
    tip(g, 28, 104, 50, 77); tip(g, 34, 104, 106, 136, True); saddle(g, 128, 268, 43, 57); optic(g, 300, 380, 22, 41); accumulator(g, 436, 119, 498, 144, 4); return g

def g_heavy():
    g = base('gauss_lmg'); tip(g, 6, 74, 57, 86); tip(g, 6, 74, 108, 147, True); saddle(g, 40, 226, 33, 49); optic(g, 352, 430, 22, 41); accumulator(g, 12, 146, 94, 166, 6)
    for i in range(3): x = 262 + i * 15; g.slot(x, 80, x + 9, 104); g.light(x + 2, 83, x + 7, 101, col=AMBER, halo=2)
    accumulator(g, 456, 120, 522, 143, 4); return g

def g_pistol():
    g = base('gauss_pistol'); tip(g, 54, 108, 48, 80); tip(g, 58, 108, 98, 131, True); saddle(g, 112, 172, 49, 60); optic(g, 182, 236, 45, 60); return g

def g_shotgun():
    g = base('gauss_shotgun'); tip(g, 40, 122, 34, 79); tip(g, 46, 104, 97, 131, True); saddle(g, 130, 224, 41, 54); optic(g, 300, 372, 33, 51)
    accumulator(g, 438, 112, 486, 134, 3); return g

def g_sniper():
    g = base('gauss_sniper'); tip(g, 4, 86, 58, 87); tip(g, 4, 86, 100, 131, True); saddle(g, 96, 222, 49, 62); accumulator(g, 146, 134, 246, 150, 7)
    g.shape([(232, 40), (246, 33), (372, 33), (384, 42), (384, 52), (232, 52)], WHITE, bevel=2.2, mottle=.02); g.shape([(228, 36), (243, 30), (243, 66), (228, 62)], COBALT, bevel=1.6); g.recess([(252, 42), (368, 42), (368, 48), (252, 48)], mul=.5)
    for i in range(3): g.light(334 + i * 11, 43.2, 341 + i * 11, 46.6, col=AMBER, halo=1.3)
    return g

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ns = ap.parse_args()
    for c in CLASSES:
        i = f'xo_gauss_{c}_mk3'
        if not ns.only or c in ns.only.split(','): gunkit.RNG = np.random.default_rng(zlib.crc32(i.encode())); finish(i, globals()[f'g_{c}']().array(), PEER[c], PEER[c] + '_mask', target=None, frame=K)
        if ns.install:
            for s in ('', '_mask'): shutil.copy2(H / f'icons/{i}{s}.png', ROOT / ns.install / f'texture/groundcombat/ui/item/weapon/{i}{s}.png')
