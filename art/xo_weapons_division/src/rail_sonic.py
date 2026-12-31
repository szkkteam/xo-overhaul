"""Rail and Sonic families (8 classes x MK1-3), drawn with gunkit like mag_pulse.py. Sources only: nothing is installed without --install.

  python art/xo_weapons_division/src/rail_sonic.py [--only rifle,heavy] [--family rail] [--install mods/<mod>]

Rail  = cold graphite monolith. One unbroken white-hot rail runs from the muzzle through the receiver; steel clamps hold it from above and below
        and never cross it (MAG's coils do cross). Drawn at full icon scale, so it is longer and taller than MAG.
        MK1 bare beams; MK2 longer, radiator comb on top, optic; MK3 longer again, side armour, second hot line, recoil dampers.
        Mark = white bars on the magazine and the breech.
Sonic = acoustic weapon in olive drab: blunt armoured array head with an open, sunk face and dark honeycomb cells, solid grooved resonator behind it.
        MK1 small array; MK2 bigger array, more grooves, optic; MK3 again bigger, second emitter row below. One thin amber strip, no other light.
        Mark = painted bars on magazine and housing.
"""
import argparse, shutil
import numpy as np
from PIL import Image, ImageDraw
from finish_icons import H, V, ROOT, finish
from gunkit import *
import mag_pulse as MP
from mag_pulse import CL, disc, hull, grooves, handle, tint, GRIP, BIPOD, bipod

GRAPH, INK, COLD, HOT = (53, 56, 60), (34, 36, 39), (133, 138, 144), (255, 249, 238)      # Rail
GRIPS = {'rail': tint(GRIP, .62, (.96, 1, 1.07)), 'sonic': tint(GRIP, .66, (1, 1, .90))}
MP.BIPODS.update(rail=tint(BIPOD, .72, (.96, 1, 1.07)), sonic=tint(BIPOD, .8, (1, 1, .90)))
PANEL = {'rail': (1.0, 1.03, 1.08), 'sonic': (1.02, 1, .84)}


def grip(g, fam, x, y, s=1.0):                         # x = front of the trigger guard, y = receiver underside
    g.paste(GRIPS[fam], (x, y, x + 82 * s, y + 63 * s)); f = lambda P: [(x + a * s, y + b * s) for a, b in P]
    g.recess(f([(44, 20), (62, 20), (75, 50), (55, 55)]), mul=1.5, tint=PANEL[fam], up=True)
    for i in range(5): t = 26 + i * 6; g.recess(f([(45.5 + i * 2.1, t), (62 + i * 2.5, t - 1), (62.6 + i * 2.5, t + .7), (46 + i * 2.1, t + 1.7)]), mul=.52, line=0)
    g.dot(x + 58 * s, y + 13 * s, 1.1)


# ------------------------------------------------------------------------------------------------------------ Rail
def hotline(g, x0, x1, y, h, halo=3.4): g.light(x0, y - h / 2, x1, y + h / 2, col=HOT, halo=halo, power=1.15)

def beams(g, x0, x1, y0, y1, t, h, clamps=(), mk=1, lead=20):
    """Two armour beams of thickness t with the hot rail (height h) lying open between them. lead = how far the lower beam stands back."""
    m = (y0 + y1) / 2
    g.block(x0 + lead, y0 + t - 1, x1, y1 - t + 1, (20, 21, 24), cut=.5)
    g.shape([(x0 + 4, m - h * .9), (x1, m - h * .9), (x1, m + h * .9), (x0 + 4, m + h * .9), (x0 - 2, m)], (150, 154, 160), bevel=1)      # the rail itself, bare in front
    up = [(x0 + 26, y0), (x1, y0), (x1, y0 + t), (x0 + 5, y0 + t), (x0, y0 + t - 4), (x0, y0 + t * .62)]
    lo = [(x0 + lead, y1 - t), (x1, y1 - t), (x1, y1), (x0 + lead + 22, y1), (x0 + lead - 2, y1 - t * .5)]
    g.shape(up, GRAPH, bevel=2.4, mottle=.03); g.shape(lo, GRAPH, bevel=2.4, mottle=.03, light=.9)
    g.recess([(x0 + 40, y0 + t * .26), (x1, y0 + t * .26), (x1, y0 + t * .62), (x0 + 34, y0 + t * .62)], mul=.62)                          # long sunk flank
    g.recess([(x0 + 3, y0 + t * .66), (x0 + 26, y0 + 2.5), (x0 + 31, y0 + 2.5), (x0 + 24, y0 + t - 2), (x0 + 6, y0 + t - 2)], mul=2.1, tint=(1, 1.03, 1.08), up=True)   # bare steel cutting tip
    g.recess([(x0 + lead + 26, y1 - t * .60), (x1, y1 - t * .60), (x1, y1 - t * .24), (x0 + lead + 30, y1 - t * .24)], mul=.62)
    g.recess([(x0 + lead + 1, y1 - t + 2), (x0 + lead + 14, y1 - t + 2), (x0 + lead + 24, y1 - 2.5), (x0 + lead + 20, y1 - 2.5), (x0 + lead, y1 - t * .5)], mul=2.0, tint=(1, 1.03, 1.08), up=True)
    for x in clamps: clamp(g, x, y0, y1, t, h)

def clamp(g, x, y0, y1, t, h, w=17):
    """Pair of steel jaws; the hot rail stays uncovered between them."""
    m = (y0 + y1) / 2; e = h * .5 + 1.6
    for P in ([(x + 5, y0 - 4), (x + w + 5, y0 - 4), (x + w, m - e), (x + 3, m - e), (x, m - e - 5)], [(x, m + e + 5), (x + 3, m + e), (x + w, m + e), (x + w + 5, y1 + 4), (x + 5, y1 + 4)]):
        g.shape(P, COLD, bevel=1.8, mottle=.03)
    for y in (y0 + t * .42, y1 - t * .42): g.bolt(x + w * .58 + 1, y, 2.0, INK)
    g.recess(box_pts(x + 6, y0 - 1.5, x + w + 2, y0 + 1.2), mul=.6, line=0); g.recess(box_pts(x + 6, y1 - 1.2, x + w + 2, y1 + 1.5), mul=.6, line=0)

def comb(g, x0, x1, y, h, step=6.5):
    """Radiator: thin steel plates on a dark spine."""
    g.block(x0 - 3, y - 4, x1 + 3, y + 3, INK, cut=1)
    for i, x in enumerate(np.arange(x0, x1 - 3, step)): k = h * min(1, .55 + i * .12); g.shape([(x + 2.5, y - k), (x + 6, y - k), (x + 3.6, y), (x, y)], COLD, bevel=.8, rim=.8, ao=.3)

def rail_recv(g, x0, x1, y0, y1, mk, m, h, hot0=None):
    """Monolith: chamfered slab, the hot rail ends in the breech window, one white bar per mark."""
    H_ = y1 - y0; w = x1 - x0; Y = lambda k: y0 + H_ * k
    P = [(x0, y0 + 9), (x0 + 12, y0), (x1 - 34, y0), (x1 - 6, y0 + 14), (x1, y0 + 24), (x1, y1 - 9), (x1 - 12, y1), (x0 + 8, y1), (x0, y1 - 8)]
    g.shape(P, GRAPH, bevel=3, mottle=.03)
    g.recess([(x0 + 14, Y(.05)), (x1 - 38, Y(.05)), (x1 - 26, Y(.15)), (x0 + 10, Y(.15))], P, mul=1.7, tint=(1, 1.02, 1.06), up=True)
    a, b = x0 + 8, x1 - 16; ch = min(h * 1.35, h * .5 + 4.5); k = min(h * 1.6 + 3, ch + 4)      # cold steel cheek plate, cut round the rail channel
    C = [(a, m - k), (a, Y(.24)), (a + 6, Y(.19)), (b - 26, Y(.19)), (b, Y(.42)), (b, Y(.60)), (b - 22, Y(.84)), (a + w * .34, Y(.84)), (a + w * .26, Y(.74)), (a, Y(.74)), (a, m + k), (a + w * .46, m + k), (a + w * .50, m), (a + w * .46, m - k)]
    g.shape(C, COLD, bevel=1.8, mottle=.035, light=.86)
    g.slot(x0 - 1, m - ch, x0 + w * .50, m + ch, col=(14, 14, 16)); hotline(g, x0 - 40 if hot0 is None else hot0, x0 + w * .47, m, h)
    q = x0 + w * .60; e = min(1, w / 160)                # breech window: the mark
    g.recess(oct_pts(q - 5, Y(.30), q + mk * 9.5 * e + 5, Y(.70), 3), mul=.5); g.slot(q - 1, Y(.36), q + mk * 9.5 * e + 1, Y(.64))
    for i in range(mk): g.light(q + (1.6 + i * 9.5) * e, Y(.41), q + (7.4 + i * 9.5) * e, Y(.59), col=HOT, halo=1.6)
    for x, y in ((a + 7, .27), (b - 30, .26), (b - 7, .51), (b - 26, .77), (a + 7, .69)): g.dot(x, Y(y), 1.2)
    seam(g, (x0 + 5, Y(.90)), (x1 - 18, Y(.90)), (x1 - 8, Y(.80))); g.mark(a + w * .36, Y(.765), (5, 2, 7, 3), col=(60, 64, 70))
    for i in range(3): g.slot(x0 + 16 + i * 8, Y(.785), x0 + 20.5 + i * 8, Y(.87), slant=3)
    g.recess([(x1 - 10, Y(.42)), (x1 - 3, Y(.44)), (x1 - 3, Y(.78)), (x1 - 10, Y(.78))], mul=1.7, up=True)

def rail_stock(g, x0, x1, y0, y1, mk, drop=30):
    """Solid wedge with a steel recoil damper on top; MK3 two dampers and a hot line."""
    h = y1 + drop
    P = [(x0, y0 + 3), (x0 + 16, y0 + 10), (x1 - 12, y0 + 10), (x1 - 12, h), (x1 - 40, h), (x0 + 26, y1 + 2), (x0, y1)]
    g.shape(P, INK if mk < 3 else GRAPH, bevel=3, mottle=.03)
    g.recess([(x0 + 34, y0 + 18), (x1 - 20, y0 + 18), (x1 - 20, h - 8), (x1 - 38, h - 8), (x0 + 38, y1 - 4)], P, mul=1.5, tint=(1, 1.02, 1.06), up=True)
    for i in range(4): g.slot(x1 - 58 + i * 9, y0 + 25, x1 - 54 + i * 9, y1 + drop * .28, slant=4)
    g.cyl(x0 + 4, y0, x1 - 10, y0 + 10, COLD, cut=1.5); g.cyl(x0 + 12, y0 - 2, x0 + (x1 - x0) * .56, y0 + 12, GRAPH, cut=2); g.recess(box_pts(x0 + 20, y0 - 1, x0 + 22, y0 + 11), mul=.45, line=0)
    if mk == 3: g.slot(x0 + 28, y1 - 9, x1 - 62, y1 - 3); hotline(g, x0 + 30, x1 - 64, y1 - 6, 2.4, 1.8)
    g.shape([(x1 - 13, y0 - 4), (x1 - 3, y0 - 1), (x1, y0 + 6), (x1, h - 2), (x1 - 6, h + 4), (x1 - 13, h + 4)], (30, 31, 34), bevel=2.4); grooves(g, x1 - 10, y0 + 5, x1 - 2, h - 2, 5.5)

def rail_mag(g, x0, y0, x1, y1, mk, lean=0):
    """Slab magazine: steel shell, sunk black window with white bars = mark."""
    f = lambda a, t: (x0 + (x1 - x0) * a - lean * t, y0 + (y1 - y0) * t); W = x1 - x0; h = y1 - y0
    g.shape([f(0, 0), f(1, 0), f(1, .90), f(.86, 1), f(0, 1)], GRAPH, bevel=2.4, mottle=.03)
    g.recess([f(.78, .02), f(.94, .02), f(.94, .88), f(.78, .90)], mul=1.7, tint=(1, 1.02, 1.07), up=True)
    g.recess([f(.10, .12), f(.68, .12), f(.68, .86), f(.10, .86)], mul=.5)
    for i in range(mk):
        t = .20 + i * .21; q = min(.13, 7 / h); g.light(0, 0, 0, 0, col=HOT, halo=1.8, pts=[f(.18, t), f(.60, t), f(.60, t + q), f(.18, t + q)])
    g.shape([f(-.05, .93), f(1.0, .93), f(.94, 1.06), f(-.05, 1.06)], COLD, bevel=1.4)

def rail_optic(g, x0, x1, y):
    g.block(x0 + 14, y - 6, x1 - 14, y + 3, INK, cut=1)
    g.shape([(x0, y - 21), (x0 + 6, y - 25), (x1 - 16, y - 25), (x1, y - 16), (x1, y - 5), (x0, y - 5)], GRAPH, bevel=2.2, mottle=.03)
    g.recess([(x0 + 10, y - 21), (x1 - 18, y - 21), (x1 - 10, y - 15), (x0 + 10, y - 15)], mul=.55); g.shape([(x0 - 3, y - 23), (x0 + 4, y - 25), (x0 + 4, y - 4), (x0 - 3, y - 6)], COLD, bevel=1.2)
    g.dot(x0 + 13, y - 9.5, 1); g.dot(x1 - 9, y - 9.5, 1); g.mark(x0 + 22, y - 10.5, (5, 2, 4))

def rail_irons(g, a, b, y):
    g.shape([(a, y), (a + 6, y - 13), (a + 13, y - 13), (a + 13, y)], COLD, bevel=1); g.shape([(b, y), (b, y - 12), (b + 11, y - 12), (b + 17, y)], COLD, bevel=1)

def rail_fore(g, x0, x1, y0, y1):
    P = [(x0, y0), (x1, y0), (x1, y1), (x0 + 18, y1), (x0 + 4, y0 + (y1 - y0) * .6)]; g.shape(P, INK, bevel=2.2, mottle=.03)
    g.recess([(x0 + 14, y0 + 3), (x1, y0 + 3), (x1, y0 + (y1 - y0) * .45), (x0 + 16, y0 + (y1 - y0) * .45)], P, mul=1.6, up=True, line=.7)
    for x in np.arange(x0 + 26, x1 - 10, 11): g.slot(x, y0 + (y1 - y0) * .56, x + 6, y1 - 3, slant=2)

def side_armour(g, x0, x1, y0, y1):                     # MK3 slab bolted on the upper beam, second hot line in it
    P = [(x0 + 8, y0), (x1, y0), (x1, y1), (x0, y1)]; g.shape(P, COLD, bevel=1.8, mottle=.035, light=.9); m = (y0 + y1) / 2
    g.slot(x0 + 14, m - 2.6, x1 - 10, m + 2.6); hotline(g, x0 + 16, x1 - 12, m, 2.6, 2); g.dot(x0 + 9, m, 1.1); g.dot(x1 - 5, m, 1.1)

def rail_rifle(g, mk):
    mz = {1: 44, 2: 14, 3: -8}[mk]; m = 91
    rail_stock(g, 422, 542, 72, 106, mk); beams(g, mz, 286, 62, 120, 21, 6, mk=mk)
    if mk > 1: comb(g, mz + 74, 270, 62, 11 if mk == 2 else 14)
    if mk == 3: side_armour(g, mz + 60, 262, 66, 79)
    for x in {1: (128, 226), 2: (78, 152, 226), 3: (40, 102, 164, 226)}[mk]: clamp(g, x, 62, 120, 21, 6)
    rail_fore(g, 150, 284, 119, 135); rail_mag(g, 300, 118, 344, 172, mk, 8); grip(g, 'rail', 350, 118)
    rail_recv(g, 272, 434, 56, 124, mk, m, 6, mz + 1)
    rail_irons(g, 292, 376, 57) if mk == 1 else rail_optic(g, 300, 392, 57)

def rail_heavy(g, mk):
    mz = {1: 30, 2: 8, 3: -6}[mk]; m = 88
    rail_stock(g, 438, 546, 66, 108, mk, 34); beams(g, mz, 292, 50, 126, 27, 9, mk=mk, lead=26)
    if mk > 1: comb(g, mz + 84, 276, 50, 12 if mk == 2 else 17, 7.5)
    if mk == 3: side_armour(g, mz + 66, 266, 55, 71)
    for x in {1: (118, 222), 2: (76, 149, 222), 3: (46, 105, 164, 223)}[mk]: clamp(g, x, 50, 126, 27, 9, 22)
    bipod(g, 'rail', 92, 128, 1.08); rail_fore(g, 176, 290, 125, 145); rail_mag(g, 288, 122, 360, 202, mk, 0); grip(g, 'rail', 368, 122)
    rail_recv(g, 276, 450, 44, 130, mk, m, 9, mz + 1)
    for x in (308, 392): g.block(x, 24, x + 10, 47, INK, cut=1)
    g.shape([(296, 16), (414, 16), (420, 28), (296, 28)], INK, bevel=2.5); handle(g, 296, 416, 16, 28)

def rail_pistol(g, mk):
    mz = {1: 92, 2: 66, 3: 42}[mk]; m = 78
    beams(g, mz, 204, 54, 102, 17, 5.4, mk=mk, lead=14)
    if mk > 1: comb(g, mz + 46, 190, 54, 8 if mk == 2 else 11, 5.5)
    if mk == 3: side_armour(g, mz + 40, 186, 57, 68)
    for x in {1: (150,), 2: (110, 156), 3: (78, 118, 158)}[mk]: clamp(g, x, 54, 102, 17, 5.4, 13)
    grip(g, 'rail', 190, 104, 1.35)
    for i in range(mk): g.light(0, 0, 0, 0, col=HOT, halo=1.6, pts=[(259 - i * 4.4, 168 - i * 9), (288 - i * 4.4, 159 - i * 9), (289.4 - i * 4.4, 163 - i * 9), (260.4 - i * 4.4, 172 - i * 9)])
    g.shape([(258, 180), (304, 165), (309, 176), (263, 192)], COLD, bevel=1.6)
    rail_recv(g, 190, 314, 49, 107, mk, m, 5.4, mz + 1); rail_irons(g, 204, 262, 50)


def rail_smg(g, mk):
    mz = {1: 74, 2: 50, 3: 28}[mk]; m = 82
    for y in (66, 94): g.cyl(300, y, 392, y + 8, COLD, cut=1.5)
    g.shape([(382, 58), (394, 58), (397, 64), (397, 128), (386, 132), (382, 126)], (30, 31, 34), bevel=2.2); grooves(g, 385, 66, 395, 124, 5.5)
    if mk == 3: g.block(322, 62, 370, 106, GRAPH, cut=4); g.slot(330, 78, 362, 86); hotline(g, 332, 360, 82, 3.4, 2)
    beams(g, mz, 192, 58, 106, 17, 5.4, mk=mk, lead=14)
    if mk > 1: comb(g, mz + 48, 178, 58, 9 if mk == 2 else 12, 5.5)
    if mk == 3: side_armour(g, mz + 42, 174, 61, 72)
    for x in {1: (138,), 2: (94, 144), 3: (64, 106, 148)}[mk]: clamp(g, x, 58, 106, 17, 5.4, 13)
    rail_fore(g, 124, 190, 105, 118); rail_mag(g, 198, 104, 230, 172, mk, 8); grip(g, 'rail', 236, 106, .95); rail_recv(g, 180, 314, 52, 111, mk, m, 5.4, mz + 1); rail_irons(g, 194, 258, 53)

def rail_shotgun(g, mk):
    mz = {1: 52, 2: 24, 3: 2}[mk]; m = 88
    rail_stock(g, 422, 542, 70, 106, mk, 34); beams(g, mz, 298, 52, 124, 24, 13, mk=mk, lead=6)
    for y0, y1, k in ((44, 74, 1), (102, 132, -1)):       # wide jaws: the mouth of a scatter gun
        P = [(mz - 4, y0 + 6), (mz + 6, y0), (mz + 44, y0 + 5), (mz + 38, y1), (mz - 4, y1 - 4)]; P = P if k > 0 else [(x, y0 + y1 - y) for x, y in P]
        g.shape(P, COLD, bevel=2.2, mottle=.03); q = y0 if k > 0 else y0 + 4; [g.slot(mz + 10 + i * 9, q + 9, mz + 14.5 + i * 9, q + 19, slant=3 * k) for i in range(3)]
    if mk > 1: comb(g, mz + 60, 280, 52, 10 if mk == 2 else 14)
    if mk == 3: side_armour(g, mz + 56, 270, 56, 70)
    for x in {1: (226,), 2: (118, 226), 3: (84, 156, 228)}[mk]: clamp(g, x, 52, 124, 24, 13, 19)
    g.shape([(112, 122), (214, 122), (222, 130), (214, 146), (124, 146), (112, 138)], INK, bevel=2.6, mottle=.03); [g.shape(slant_pts(126 + i * 12, 126, 133 + i * 12, 143, 3), GRAPH, bevel=1) for i in range(7)]
    grip(g, 'rail', 356, 116); rail_recv(g, 282, 432, 50, 122, mk, m, 13, mz + 1)
    n = 2 + mk; g.block(290, 118, 298 + n * 13, 144, INK, cut=3)                                   # slug rack
    for i in range(n): g.light(296 + i * 13, 123, 303 + i * 13, 139, col=HOT, halo=1.4)
    rail_irons(g, 302, 380, 51)

def rail_sniper(g, mk):
    mz = {1: 18, 2: 2, 3: -10}[mk]; m = 92
    rail_stock(g, 424, 542, 74, 106, mk, 32); hull(g, [(452, 62), (516, 62), (520, 73), (448, 73)], INK, bevel=2.4)
    beams(g, mz, 300, 71, 113, 14, 5, mk=mk, lead=34)
    if mk > 1: comb(g, mz + 66, 246, 71, 8 if mk == 2 else 12, 6)
    if mk == 3: side_armour(g, mz + 54, 286, 73, 82)
    for x in {1: (94, 176, 258), 2: (70, 133, 196, 259), 3: (50, 102, 154, 206, 258)}[mk]: clamp(g, x, 71, 113, 14, 5, 12)
    bipod(g, 'rail', 92, 114); rail_fore(g, 210, 300, 112, 126); rail_mag(g, 306, 114, 346, 148 + mk * 4, mk, 4); grip(g, 'rail', 352, 114); rail_recv(g, 286, 434, 62, 119, mk, m, 5, mz + 1)
    for a in (312, 384): g.block(a, 48, a + 14, 65, INK, cut=1)
    g.shape([(262, 24), (316, 24), (326, 31), (410, 31), (418, 26), (438, 26), (438, 53), (418, 53), (410, 49), (326, 49), (316, 56), (262, 56)], GRAPH, bevel=2.6, mottle=.03); g.shape([(255, 22), (265, 22), (265, 58), (255, 58)], COLD, bevel=1.6)
    g.recess(box_pts(330, 40, 406, 46), mul=.55); g.recess([(270, 27), (314, 27), (320, 33), (270, 33)], mul=1.6, up=True); g.recess(box_pts(421, 29, 435, 50), mul=.65); g.block(352, 20, 374, 33, INK, cut=2); g.slot(272, 38, 272 + mk * 9 + 2, 50)
    for i in range(mk): g.light(274 + i * 9, 40.5, 279 + i * 9, 47.5, col=HOT, halo=1.4)

def rail_minigun(g, mk):
    mz = {1: 26, 2: 6, 3: -8}[mk]; ys = (58, 88, 118)       # three rails turning behind one hub
    for y in ys:
        g.shape([(mz + 24, y - 13), (232, y - 13), (232, y + 13), (mz + 24, y + 13), (mz + 10, y + 5), (mz + 10, y - 5)], GRAPH, bevel=2.4, mottle=.03, light=1.05 - (y - 58) * .002)
        g.recess(box_pts(mz + 30, y - 10, 232, y - 6), mul=1.6, up=True); g.slot(mz + 14, y - 4.4, 230, y + 4.4, col=(16, 17, 19)); g.shape([(mz + 2, y - 4), (mz + 40, y - 4), (mz + 40, y + 4), (mz + 2, y + 4), (mz - 3, y)], (150, 154, 160), bevel=1); hotline(g, mz, 226, y, 5)
    for x in {1: (94, 178), 2: (60, 119, 178), 3: (38, 85, 132, 179)}[mk]:
        for a, b in ((40, 53), (63, 83), (93, 113), (123, 136)): g.shape([(x + 3, a), (x + 19, a), (x + 16, b), (x, b)], COLD, bevel=1.6, mottle=.03)
        g.bolt(x + 9.5, 73, 2, INK); g.bolt(x + 9.5, 103, 2, INK)
    if mk > 1: comb(g, mz + 60, 208, 41, 10 if mk == 2 else 15, 7)
    rail_stock(g, 440, 542, 72, 102, mk, 26)
    P = [(214, 48), (226, 36), (326, 36), (342, 54), (342, 128), (326, 146), (232, 146), (214, 130)]; g.shape(P, GRAPH, bevel=3.4, mottle=.03)
    g.recess([(224, 40), (320, 40), (328, 50), (222, 50)], P, mul=1.6, tint=(1, 1.02, 1.05), up=True); C = [(232, 60), (318, 60), (330, 74), (330, 100), (318, 114), (232, 114)]; g.shape(C, COLD, bevel=2, mottle=.035, light=.86); g.recess([(240, 67), (314, 67), (322, 77), (322, 97), (314, 107), (240, 107)], C, mul=.45)
    for i in range(3): g.slot(246, 71 + i * 12, 310, 79 + i * 12); hotline(g, 248, 248 + 60 * (i < mk) + 1, 75 + i * 12, 3.6 if i < mk else .1, 1.8 if i < mk else .1)
    for i in range(6): g.slot(238 + i * 13, 122, 246 + i * 13, 138, slant=3)
    for x in (238, 312): g.block(x, 16, x + 10, 40, INK, cut=1)
    g.shape([(226, 8), (332, 8), (338, 20), (226, 20)], INK, bevel=2.5); handle(g, 226, 334, 8, 20)
    hexdrum(g, 340, 160, 44, mk); grip(g, 'rail', 384, 108); rail_recv(g, 330, 452, 58, 112, mk, 85, 5, 344)

def hexdrum(g, x, y, r, mk):                           # eight-sided magazine: white bars = mark
    o = lambda q: [(x + q * np.cos(v), y + q * np.sin(v)) for v in np.arange(8) * np.pi / 4 + np.pi / 8]
    g.shape(o(r), GRAPH, bevel=3, mottle=.03); g.shape(o(r * .82), COLD, bevel=2, mottle=.03, light=.82); g.shape(o(r * .66), (26, 27, 30), bevel=1.6, ao=0)
    for v in np.arange(8) * np.pi / 4 + np.pi / 8: g.dot(x + r * .90 * np.cos(v), y + r * .90 * np.sin(v), 1.1)
    p = r * .34
    for i in range(mk): Y = y + (i - (mk - 1) / 2) * p; g.light(x - r * .36, Y - p * .28, x + r * .36, Y + p * .28, col=HOT, halo=2)

def rail_cannon(g, mk):
    mz = {1: 20, 2: 4, 3: -8}[mk]; m = 86
    rail_stock(g, 440, 546, 64, 108, mk, 38); beams(g, mz, 300, 38, 134, 32, 17, mk=mk, lead=16)
    if mk > 1: comb(g, mz + 84, 284, 38, 12 if mk == 2 else 17, 8)
    if mk == 3: side_armour(g, mz + 74, 274, 44, 62)
    for x in {1: (96, 214), 2: (76, 146, 216), 3: (52, 106, 160, 214)}[mk]: clamp(g, x, 38, 134, 32, 17, 28)
    rail_fore(g, 168, 300, 133, 154); rail_mag(g, 290, 126, 362, 186, mk, 0); grip(g, 'rail', 370, 126, 1.05); rail_recv(g, 282, 452, 36, 134, mk, m, 17, mz + 1)
    rail_irons(g, 312, 392, 37) if mk == 1 else rail_optic(g, 316, 412, 37)


# ----------------------------------------------------------------------------------------------------------- Sonic
OLIVE, DRAB, GUN, IRON, PAINT, AMB = (86, 86, 68), (58, 58, 48), (64, 66, 65), (108, 110, 107), (168, 165, 145), (168, 98, 26)

def amber(g, x0, x1, y, h=2.2): g.slot(x0 - 2, y - h / 2 - 1.4, x1 + 2, y + h / 2 + 1.4, col=(18, 17, 15)); g.light(x0, y - h / 2, x1, y + h / 2, col=AMB, halo=1.2, power=.35, core=.05)

def hexa(x, y, r): return [(x + r * np.cos(t), y + r * np.sin(t)) for t in np.arange(6) * np.pi / 3 + np.pi / 6]

def cells(g, x0, y0, x1, y1, r):
    """Sunk field of small dark transducer cells, honeycomb."""
    g.recess(box_pts(x0, y0, x1, y1), mul=.50); dx = r * 2.06; dy = r * 1.80; ny = max(1, int((y1 - y0 - 2 * r - 2) // dy) + 1); nx = max(1, int((x1 - x0 - 2 * r - 2 - dx / 2) // dx) + 1)
    ox = (x0 + x1) / 2 - ((nx - 1) * dx + (dx / 2 if ny > 1 else 0)) / 2; oy = (y0 + y1) / 2 - (ny - 1) * dy / 2
    for j in range(ny):
        for i in range(nx):
            x, y = ox + i * dx + (j % 2) * dx / 2, oy + j * dy
            g.flat(hexa(x, y + .55, r * .90), (118, 120, 110)); g.flat(hexa(x, y, r * .88), (17, 18, 17)); g.flat(hexa(x - .1, y + r * .12, r * .42), (54, 56, 51))

def emitter(g, x0, x1, y0, y1, r=4.4, lip=9):
    """Blunt array head: armour brows above and below an open, sunk front face; honeycomb cheek; bolted frame."""
    c = min(12, (y1 - y0) * .16); h = y1 - y0
    P = [(x0 + lip, y0 + 2), (x1 - c, y0 + 2), (x1, y0 + c + 2), (x1, y1 - c - 2), (x1 - c, y1 - 2), (x0 + lip, y1 - 2)]
    g.shape([(x0 + 3, y0 + 5), (x0 + lip + 8, y0 + 5), (x0 + lip + 8, y1 - 5), (x0 + 3, y1 - 5)], (24, 25, 24), bevel=1)                    # the face, set back between the brows
    n = max(2, int((h - 16) // 7.5)); q = (h - 16) / n
    for i in range(n): Y = y0 + 8 + i * q; g.shape([(x0 + 2.5, Y + 1.4), (x0 + 9, Y + .4), (x0 + 9, Y + q - .4), (x0 + 2.5, Y + q - 1.4)], (52, 54, 51), bevel=1, ao=0)
    g.shape(P, GUN, bevel=2.8, mottle=.035)
    e = min(13, h * .21); bh = min(9, h * .19); a, b, t, u = x0 + lip + 9, x1 - 10, y0 + e, y1 - e
    k = min(5, e * .4); g.shape([(a - k, t - k), (b + 1, t - k), (b + k, t - 1), (b + k, u + 1), (b + 1, u + k), (a - k, u + k)], OLIVE, bevel=1.8, mottle=.03, holes=[box_pts(a, t, b, u)])
    cells(g, a, t, b, u, r)
    for s, Y in ((1, y0), (-1, y1)):                     # brows
        f = lambda dx, dy: (x0 + dx, Y + s * dy); L = min(34, (x1 - x0) * .42)
        g.shape([f(-3, -2), f(L, -2), f(L - bh * .66, bh), f(1, bh), f(-3, bh * .55)], IRON, bevel=2, mottle=.03, light=1 if s > 0 else .86); [g.bolt(*f(q, bh * .38), 1.8 * bh / 9, GUN) for q in (L - 13, 8)]
    for X, Y in ((x1 - 5, y0 + h * .36), (x1 - 5, y0 + h * .64)): g.dot(X, Y, 1.2)

def chamber(g, x0, x1, y0, y1, n):
    """Resonator: solid square block with deep slanted grooves, clamped at both ends."""
    h = y1 - y0; g.shape(oct_pts(x0, y0, x1, y1, 4), GUN, bevel=2.6, mottle=.035); g.recess(box_pts(x0 + 8, y0 + 2.4, x1 - 8, y0 + h * .15), mul=1.4, up=True, line=.7)
    a, b = x0 + 11, x1 - 12; p = (b - a) / n
    for i in range(n): X = a + i * p + p * .2; g.slot(X, y0 + h * .22, X + p * .52, y1 - h * .14, slant=3)
    for X in (x0 - 1, x1 - 7): g.shape(oct_pts(X, y0 - 3, X + 8, y1 + 3, 2), OLIVE, bevel=1.6, mottle=.03); g.dot(X + 4, y0 + 4, 1.1); g.dot(X + 4, y1 - 4, 1.1)

def toprail(g, x0, x1, y):                               # accessory rail
    g.block(x0, y - 3, x1, y + 2, DRAB, cut=1)
    for x in np.arange(x0 + 2, x1 - 5, 7): g.shape(box_pts(x, y - 6, x + 4, y - 1.5), GUN, bevel=.8, rim=.8, ao=.2)

def son_recv(g, x0, x1, y0, y1, mk, small=False):
    """Angular drab housing: upper and lower half, steel service plate, vents, one amber strip."""
    h = y1 - y0; w = x1 - x0; Y = lambda k: y0 + h * k; X = lambda k: x0 + w * k
    P = [(x0, y0 + 6), (x0 + 6, y0), (x1 - 26, y0), (x1, Y(.26)), (x1, Y(.80)), (x1 - 10, y1), (X(.30), y1), (X(.24), Y(.86)), (x0, Y(.86))]
    g.shape(P, OLIVE, bevel=2.8, mottle=.03)
    g.recess([(x0, Y(.66)), (X(.58), Y(.66)), (X(.64), Y(.58)), (x1 + 2, Y(.58)), (x1 + 2, y1 + 2), (x0, y1 + 2)], P, mul=.66, inset=1.3)                       # dark lower half
    g.recess([(x0 + 8, Y(.05)), (x1 - 30, Y(.05)), (x1 - 22, Y(.16)), (x0 + 8, Y(.16))], P, mul=1.30, up=True, line=.7)
    C = [(X(.10), Y(.24)), (X(.56), Y(.24)), (X(.61), Y(.34)), (X(.61), Y(.52)), (X(.56), Y(.60)), (X(.10), Y(.60))]; g.shape(C, IRON, bevel=1.7, mottle=.04, light=.86)       # service plate
    g.recess([(X(.13), Y(.44)), (X(.57), Y(.44)), (X(.555), Y(.555)), (X(.13), Y(.555))], C, mul=.72, inset=.8); g.mark(X(.14), Y(.475), (5, 2, 7) if not small else (3, 2, 4), col=(58, 60, 54))
    for k in (.125, .575): g.dot(X(k), Y(.29), 1.05)
    amber(g, X(.18), X(.18) + w * (.17 + .05 * mk), Y(.34), 2.3 if not small else 1.9)                                                                        # charge strip, longer per mark
    n = 4 if w > 130 else 3
    for i in range(n): a = X(.68) + i * w * .065; g.slot(a, Y(.27), a + w * .032, Y(.49), slant=4)
    seam(g, (X(.645), Y(.18)), (X(.645), Y(.56)), (X(.60), Y(.66)), (X(.60), Y(.96)))
    for x, y in ((X(.045), .30), (X(.045), .56), (X(.96), .40), (X(.93), .88), (X(.36), .90), (X(.70), .72), (X(.05), .76)): g.dot(x, Y(y), 1.2)
    for i in range(mk): g.flat(slant_pts(X(.74) + i * 6, Y(.70), X(.74) + i * 6 + 3.2, Y(.84), 2.5), PAINT)                                                    # painted mark
    g.shape([(x1 - 30, Y(.02)), (x1 - 14, Y(.12)), (x1 - 18, Y(.17)), (x1 - 34, Y(.10))], IRON, bevel=1)                                                       # charging handle

def son_stock(g, x0, x1, y0, y1, mk, drop=30):
    """Closed polymer stock with cheek plate and rubber pad."""
    h = y1 + drop; P = [(x0, y0 + 4), (x0 + 22, y0), (x1 - 10, y0 - 2), (x1 - 10, h), (x1 - 34, h), (x0 + 30, y1 + 4), (x0, y1)]
    g.shape(P, DRAB, bevel=3, mottle=.03); g.recess([(x0 + 24, y0 + 3), (x1 - 13, y0 + 1), (x1 - 13, y0 + 12), (x0 + 32, y0 + 13)], P, mul=1.45, tint=(1, 1, .92), up=True)
    g.recess([(x0 + 42, y0 + 19), (x1 - 19, y0 + 18), (x1 - 19, h - 9), (x1 - 34, h - 9), (x0 + 44, y1 - 2)], P, mul=.62); g.slot(x1 - 27, h - 24, x1 - 22, h - 12)
    g.recess([(x0 + 2, y0 + 6), (x0 + 17, y0 + 4), (x0 + 14, y1 - 3), (x0 + 2, y1 - 3)], P, mul=1.35, up=True); g.dot(x0 + 8, y0 + 10); g.dot(x0 + 8, y1 - 8); g.dot(x0 + 32, y0 + 8, 1); g.dot(x1 - 17, y0 + 6, 1)
    g.shape([(x1 - 11, y0 - 5), (x1 - 2, y0 - 3), (x1, y0 + 3), (x1, h - 3), (x1 - 4, h + 3), (x1 - 11, h + 3)], (36, 36, 34), bevel=2.4); grooves(g, x1 - 8.5, y0 + 3, x1 - 1.5, h - 3, 5.5)

def son_mag(g, x0, y0, x1, y1, mk, lean=0):
    """Pressed box magazine, painted bars = mark."""
    W, h = x1 - x0, y1 - y0; f = lambda a, t: (x0 + W * a - lean * t, y0 + h * t)
    g.shape([f(0, 0), f(1, 0), f(1, 1), f(0, 1)], GUN, bevel=2.2, mottle=.04)
    for a in (.16, .40): g.recess([f(a, .10), f(a + .13, .10), f(a + .13, .56), f(a, .56)], mul=.62)
    g.recess([f(.78, .03), f(.93, .03), f(.93, .92), f(.78, .92)], mul=1.35, up=True)
    for i in range(mk): t = .64 + i * .095; g.flat([f(.14, t), f(.66, t), f(.66, t + .045), f(.14, t + .045)], PAINT)
    g.shape([f(-.06, .94), f(1.06, .94), f(1.06, 1.06), f(-.06, 1.06)], DRAB, bevel=1.4)

def son_optic(g, x0, x1, y):
    for a in (x0 + 12, x1 - 20): g.block(a, y - 9, a + 9, y + 1, GUN, cut=1)
    g.shape([(x0, y - 24), (x1 - 14, y - 24), (x1, y - 17), (x1, y - 7), (x0, y - 7)], DRAB, bevel=2.2, mottle=.03); g.recess([(x0 + 14, y - 20), (x1 - 16, y - 20), (x1 - 8, y - 15), (x0 + 14, y - 15)], mul=.55)
    g.shape(box_pts(x0 - 4, y - 26, x0 + 5, y - 5), GUN, bevel=1.4); g.dot(x0 + 18, y - 10.5, 1); g.dot(x1 - 7, y - 10.5, 1)

def son_irons(g, a, b, y): g.shape([(a, y), (a + 3, y - 14), (a + 8, y - 14), (a + 12, y)], GUN, bevel=1); g.shape([(b, y), (b + 1, y - 13), (b + 13, y - 13), (b + 15, y)], GUN, bevel=1)

def foregrip(g, x0, x1, y0, y1):
    P = [(x0, y0), (x1, y0), (x1, y1 - 5), (x1 - 6, y1), (x0 + 16, y1), (x0 + 3, y0 + (y1 - y0) * .55)]; g.shape(P, DRAB, bevel=2.4, mottle=.03)
    for x in np.arange(x0 + 20, x1 - 8, 8): g.recess(slant_pts(x, y0 + 5, x + 3, y1 - 3, 2), P, mul=.52)

def front(g, mk, x0, x1, y, H_, xr, hc, n, r=4.4):       # head + resonator; MK3 hangs a second emitter row under them
    if mk == 3:
        a, b, t = x0 + (x1 - x0) * .16, x1 + (xr - x1) * .22, y + H_ + 3; u = t + max(22, H_ * .66)
        g.block(a + 18, t - 8, b - 6, t + 6, DRAB, cut=1); emitter(g, a, b, t, u, r * .86, 7)
    chamber(g, x1 - 8, xr, y - hc, y + hc, n); emitter(g, x0, x1, y - H_, y + H_, r)

def sonic_rifle(g, mk):
    y = 88; x = {1: 78, 2: 60, 3: 44}[mk]; H_ = {1: 32, 2: 37, 3: 40}[mk]
    son_stock(g, 424, 536, 70, 104, mk); front(g, mk, x, {1: 158, 2: 152, 3: 146}[mk], y, H_, 262, 23, {1: 5, 2: 6, 3: 8}[mk], 4.0)
    foregrip(g, 196 if mk < 3 else 206, 274, 110, 126); son_mag(g, 298, 114, 340, 168, mk, 7); grip(g, 'sonic', 348, 116); son_recv(g, 254, 432, 58, 119, mk)
    toprail(g, 272, 392, 57); son_irons(g, 280, 376, 53) if mk == 1 else son_optic(g, 296, 384, 53)

def sonic_heavy(g, mk):
    y = 86; x = {1: 50, 2: 28, 3: 12}[mk]; H_ = {1: 45, 2: 52, 3: 55}[mk]
    son_stock(g, 438, 546, 64, 106, mk, 34); front(g, mk, x, {1: 152, 2: 146, 3: 138}[mk], y, H_, 268, 33, {1: 5, 2: 6, 3: 8}[mk], 5.0)
    if mk < 3: bipod(g, 'sonic', 142, 120, 1.0)
    son_mag(g, 286, 118, 354, 196, mk, 0); grip(g, 'sonic', 364, 122); son_recv(g, 260, 448, 46, 126, mk); toprail(g, 278, 306, 45)
    for x in (314, 398): g.block(x, 26, x + 10, 50, GUN, cut=1)
    g.shape([(300, 17), (420, 17), (424, 29), (296, 29)], (40, 41, 38), bevel=2.5); handle(g, 298, 422, 17, 29)

def sonic_pistol(g, mk):
    y = 78; x = {1: 104, 2: 90, 3: 78}[mk]; H_ = {1: 21, 2: 24, 3: 26}[mk]
    front(g, mk, x, {1: 160, 2: 154, 3: 148}[mk], y, H_, 200, 16, {1: 2, 2: 3, 3: 4}[mk], 3.2)
    grip(g, 'sonic', 200, 98, 1.32); g.shape([(266, 173), (308, 159), (313, 169), (270, 184)], GUN, bevel=1.6)
    for i in range(mk): g.flat([(256 - i * 3.4, 152 - i * 7), (276 - i * 3.4, 146 - i * 7), (277 - i * 3.4, 149 - i * 7), (257 - i * 3.4, 155 - i * 7)], PAINT)
    son_recv(g, 194, 312, 53, 102, mk, True); toprail(g, 206, 280, 52); son_irons(g, 204, 270, 49)


def sonic_smg(g, mk):
    y = 80; x = {1: 86, 2: 72, 3: 60}[mk]; H_ = {1: 24, 2: 28, 3: 31}[mk]
    son_stock(g, 304, 388, 66, 92, mk, 20); front(g, mk, x, {1: 148, 2: 143, 3: 138}[mk], y, H_, 194, 17, {1: 2, 2: 3, 3: 4}[mk], 3.6)
    son_mag(g, 204, 100, 232, 164, mk, 8); grip(g, 'sonic', 236, 102, .95); son_recv(g, 186, 312, 55, 106, mk, True); toprail(g, 198, 280, 54); son_irons(g, 198, 268, 51)

def sonic_shotgun(g, mk):                                # widest and shortest head, pump under the resonator
    y = 86; x = {1: 74, 2: 58, 3: 46}[mk]; H_ = {1: 43, 2: 49, 3: 52}[mk]
    son_stock(g, 420, 534, 70, 104, mk, 34); front(g, mk, x, {1: 140, 2: 136, 3: 130}[mk], y, H_, 262, 24, {1: 4, 2: 5, 3: 7}[mk], 5.4)
    P = [(168, 110), (250, 110), (256, 118), (250, 134), (180, 134), (168, 126)]; g.shape(P, DRAB, bevel=2.8, mottle=.03); [g.recess(box_pts(182 + i * 11, 114, 186 + i * 11, 131), P, mul=.48) for i in range(6)]
    son_mag(g, 292, 114, 346, 148, mk, 0); grip(g, 'sonic', 350, 116); son_recv(g, 252, 430, 54, 119, mk); toprail(g, 270, 384, 53); son_irons(g, 278, 368, 49)

def sonic_sniper(g, mk):                                 # narrow head, long resonator
    y = 92; x = {1: 30, 2: 16, 3: 4}[mk]; H_ = {1: 23, 2: 27, 3: 30}[mk]
    son_stock(g, 424, 546, 74, 106, mk, 32); g.shape([(446, 60), (520, 58), (524, 71), (442, 73)], DRAB, bevel=2.4, mottle=.03); front(g, mk, x, {1: 112, 2: 108, 3: 104}[mk], y, H_, 268, 17, {1: 9, 2: 11, 3: 13}[mk], 3.6); bipod(g, 'sonic', 138, 110)
    son_mag(g, 304, 116, 342, 152, mk, 4); grip(g, 'sonic', 350, 116); son_recv(g, 262, 432, 62, 119, mk); toprail(g, 280, 408, 61)
    for a in (300, 378): g.block(a, 46, a + 14, 58, GUN, cut=1)
    g.shape([(252, 20), (306, 20), (318, 28), (400, 28), (408, 23), (430, 23), (430, 51), (408, 51), (400, 46), (318, 46), (306, 53), (252, 53)], DRAB, bevel=2.6, mottle=.03); g.shape(box_pts(245, 18, 256, 55), GUN, bevel=1.6)
    g.recess(box_pts(322, 38, 396, 43), mul=.55); g.recess([(260, 23), (304, 23), (310, 29), (260, 29)], mul=1.4, up=True); g.recess(box_pts(411, 26, 427, 48), mul=.65); g.block(344, 17, 366, 30, GUN, cut=2); [g.dot(q, 37, 1) for q in (300, 326, 394)]

def sonic_minigun(g, mk):                                # three heads firing in turn, one frame
    x = {1: 50, 2: 28, 3: 12}[mk]; xe = {1: 142, 2: 134, 3: 128}[mk]
    son_stock(g, 440, 542, 70, 100, mk, 26)
    for i, y in enumerate((52, 91, 130)): chamber(g, xe - 8, 236, y - 14, y + 14, {1: 3, 2: 4, 3: 5}[mk])
    for q in {1: (196,), 2: (168, 206), 3: (156, 182, 208)}[mk]: g.shape([(q, 32), (q + 11, 32), (q + 11, 150), (q, 150)], OLIVE, bevel=2, mottle=.03); [g.bolt(q + 5.5, y, 1.9, IRON) for y in (71.5, 110.5)]
    for y in (52, 91, 130): emitter(g, x, xe, y - 18.5, y + 18.5, 3.7, 8)
    P = [(226, 40), (238, 30), (326, 30), (344, 50), (344, 132), (326, 150), (244, 150), (226, 134)]; g.shape(P, OLIVE, bevel=3.2, mottle=.03); g.recess([(226, 104), (344, 96), (344, 152), (226, 152)], P, mul=.66, inset=1.5); g.recess([(240, 34), (322, 34), (330, 43), (236, 43)], P, mul=1.3, up=True, line=.7)
    C = [(244, 54), (316, 54), (330, 66), (330, 88), (318, 98), (244, 98)]; g.shape(C, IRON, bevel=2, mottle=.04, light=.86); [g.slot(252 + i * 11, 72, 257 + i * 11, 91, slant=4) for i in range(6)]; amber(g, 254, 254 + 16 + 12 * mk, 62.5, 2.6)
    [g.slot(242 + i * 13, 118, 250 + i * 13, 136, slant=3) for i in range(6)]; [g.dot(*q, 1.3) for q in ((234, 50), (234, 94), (336, 58), (336, 94), (320, 142))]
    for a in (246, 316): g.block(a, 12, a + 10, 34, GUN, cut=1)
    g.shape([(234, 4), (336, 4), (341, 16), (230, 16)], (40, 41, 38), bevel=2.5); handle(g, 232, 338, 4, 16)
    sdrum(g, 346, 162, 45, mk); grip(g, 'sonic', 384, 108); son_recv(g, 332, 452, 58, 112, mk, True)

def sdrum(g, x, y, r, mk):                               # pressed steel drum with ribs, painted bars = mark
    disc(g, x, y, r, GUN, bevel=3, mottle=.04); disc(g, x, y, r * .84, (76, 78, 74), bevel=2, mottle=.04)
    for v in np.arange(8) * np.pi / 4 + np.pi / 8: c, s = np.cos(v), np.sin(v); q = lambda a, b: (x + r * a * c - r * b * s, y + r * a * s + r * b * c); g.recess([q(.44, -.045), q(.76, -.075), q(.76, .075), q(.44, .045)], mul=.55)
    disc(g, x, y, r * .36, OLIVE, bevel=2.2); [g.dot(x + r * .92 * np.cos(v), y + r * .92 * np.sin(v), 1.2) for v in np.arange(8) * np.pi / 4]
    for i in range(mk): Y = y + (i - (mk - 1) / 2) * r * .17; g.flat(box_pts(x - r * .19, Y - r * .045, x + r * .19, Y + r * .045), PAINT)

def sonic_cannon(g, mk):
    y = 92; x = {1: 44, 2: 24, 3: 8}[mk]; H_ = {1: 62, 2: 70, 3: 74}[mk]
    son_stock(g, 440, 548, 66, 110, mk, 36); front_c(g, mk, x, {1: 164, 2: 158, 3: 150}[mk], y, H_)
    son_mag(g, 288, 128, 362, 184, mk, 0); grip(g, 'sonic', 370, 128, 1.05); son_recv(g, 266, 452, 40, 132, mk); toprail(g, 286, 410, 39)
    son_irons(g, 296, 392, 35) if mk == 1 else son_optic(g, 308, 402, 35)

def front_c(g, mk, x0, x1, y, H_):                       # the siege head: MK3 carries the second row on top, there is no room below
    if mk == 3: emitter(g, x1 + 4, 262, 24, 50, 3.6, 7); g.block(x1 + 24, 46, 250, 60, DRAB, cut=1)
    chamber(g, x1 - 8, 274, y - 40, y + 40, {1: 4, 2: 5, 3: 7}[mk]); emitter(g, x0, x1, y - H_, y + H_, 6.2, 11)

PEER = {'pistol': 'gauss_pistol', 'smg': 'ballistic_smg', 'rifle': 'gauss_rifle', 'shotgun': 'gauss_shotgun', 'sniper': 'gauss_sniper', 'heavy': 'gauss_lmg', 'minigun': 'gauss_lmg', 'cannon': 'gauss_lmg'}
FIT = {('rail', 'smg'): 1.42, ('sonic', 'smg'): 1.32}         # the vanilla SMG icon is only 270 px wide

def build(job):
    import gunkit, zlib
    f, c, k = job; i = f'xo_{f}_{c}_mk{k}'; gunkit.RNG = np.random.default_rng(zlib.crc32(i.encode()))
    g = Gun((560, 224)); globals()[f'{f}_{c}'](g, k); finish(i, g.array(), PEER[c], PEER[c] + '_mask', target=None, frame=K * FIT.get((f, c), 1))

if __name__ == '__main__':
    from multiprocessing import Pool
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ap.add_argument('--family'); ap.add_argument('--jobs', type=int, default=6); ns = ap.parse_args()
    every = [(f, c, k) for f in ('rail', 'sonic') for c in CL if f'{f}_{c}' in globals() for k in (1, 2, 3)]
    todo = [j for j in every if (not ns.only or j[1] in ns.only.split(',')) and (not ns.family or j[0] == ns.family)]
    if todo:
        with Pool(min(ns.jobs, len(todo))) as p: p.map(build, todo, chunksize=1)
    if ns.install:
        t = ROOT / ns.install / 'texture/groundcombat/ui/item/weapon'
        chosen = [j for j in every if not ns.family or j[0] == ns.family]
        for f, c, k in chosen:
            for s in ('', '_mask'): shutil.copy2(H / f'icons/xo_{f}_{c}_mk{k}{s}.png', t / f'xo_{f}_{c}_mk{k}{s}.png')
        print('installed', len(chosen), '->', t)
