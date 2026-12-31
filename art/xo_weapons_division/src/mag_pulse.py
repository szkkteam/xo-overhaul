"""MAG and Pulse families (8 classes x MK1-3), drawn from parts so a modeller can rebuild them.

  python art/xo_weapons_division/src/mag_pulse.py [--install mods/_xo_next] [--only rifle] [--family mag]

MAG   = hard-edged rail gun: two bare-steel rails with an open gap, copper magnet coils clamped round them, soot-black slab body.
        MK1 two coils; MK2 longer rails, one more coil, steel return yoke on top, capacitor block; MK3 more coils, side armour, hot rail gap.
Pulse = rounded beam gun: glowing violet power cells in machined caps, vaned titanium emitter horn, plum shell.
        MK1 one cell, short horn; MK2 second cell, longer horn, vents; MK3 third cell, crowned emitter, light conduit to the stock.
"""
import argparse, shutil
import numpy as np
from PIL import Image, ImageDraw
from finish_icons import H, V, ROOT, finish
from gunkit import *
import kitbash_icons as KB

GRIP = KB.poly(KB.HV, [(1238, 384), (1250, 380), (1445, 380), (1520, 560), (1512, 572), (1415, 596), (1404, 585), (1365, 462), (1268, 470), (1238, 440)])
BIPOD = KB.poly(KB.HV, [(452, 326), (480, 326), (520, 362), (815, 362), (870, 352), (930, 352), (930, 396), (902, 418), (480, 418), (452, 400)])


def tint(p, mul, t=(1, 1, 1)):
    a = np.asarray(p).astype(float).copy(); a[..., :3] = np.clip(a[..., :3].mean(2, keepdims=True) * mul * np.array(t), 0, 255); return KB.rgba(a)


GRIPS = {'mag': tint(GRIP, .72, (1.02, 1, .98)), 'pulse': tint(GRIP, .78, (.98, .92, 1.16))}
BIPODS = {'mag': tint(BIPOD, .8), 'pulse': tint(BIPOD, .85, (.98, .93, 1.12))}


def grip(g, fam, x, y, s=1.0):                         # x = front of the trigger guard, y = receiver underside
    g.paste(GRIPS[fam], (x, y, x + 82 * s, y + 63 * s)); f = lambda P: [(x + a * s, y + b * s) for a, b in P]
    g.recess(f([(44, 20), (62, 20), (75, 50), (55, 55)]), mul=1.42, tint={'mag': (1.04, 1, .95), 'pulse': (1.02, 1, .98)}[fam], up=True)      # rubber insert with finger ridges
    for i in range(5): t = 26 + i * 6; g.recess(f([(45.5 + i * 2.1, t), (62 + i * 2.5, t - 1), (62.6 + i * 2.5, t + .7), (46 + i * 2.1, t + 1.7)]), mul=.52, line=0)
    g.dot(x + 58 * s, y + 13 * s, 1.1)


def grooves(g, x0, y0, x1, y1, step=5):                 # butt pads, collars
    for y in np.arange(y0, y1, step): g.recess(box_pts(x0, y, x1, y + 1.3), mul=.5, line=0); g.recess(box_pts(x0, y + 1.3, x1, y + 2.1), mul=1.2, line=0, add=12)


# ------------------------------------------------------------------------------------------------------------ MAG
def rails(g, x0, x1, y0, y1, mk, t):
    """Upper and lower rail of thickness t, open gap between; square muzzle blocks."""
    m = (y0 + y1) / 2
    g.block(x0 + 6, y0 + t - 1, x1, y1 - t + 1, (30, 30, 32), cut=0.5)
    if mk == 3: g.light(x0 + 8, m - 1.5, x1 - 2, m + 1.5, col=ARC, halo=2.4, power=.9)
    else: g.cyl(x0 + 14, m - 1.6, x1, m + 1.6, (96, 98, 100))
    gap = m - y0 - t; d = min(gap * .50, 6)             # insulator teeth on both inner faces, dark against the rod or the glow
    g.recess(box_pts(x0 + 8, y0 + t, x1, y0 + t + gap * .45), mul=.45, line=0)
    for x in np.arange(x0 + 18, x1 - 8, 13):
        g.shape([(x, y0 + t - 1), (x + 9, y0 + t - 1), (x + 6.5, y0 + t + d), (x + 2.5, y0 + t + d)], (74, 70, 66), bevel=.8, rim=.7); g.shape([(x + 2.5, y1 - t - d), (x + 6.5, y1 - t - d), (x + 9, y1 - t + 1), (x, y1 - t + 1)], (84, 80, 75), bevel=.8, rim=.7)
    g.shape([(x0 + 7, y0), (x1, y0), (x1, y0 + t), (x0, y0 + t), (x0, y0 + t * .55)], BARE, bevel=1.6)
    g.shape([(x0, y1 - t), (x1, y1 - t), (x1, y1), (x0 + 7, y1), (x0, y1 - t * .55)], BARE, bevel=1.6, light=.86)
    for a in (y0, y1 - t):                              # milled step along each rail, muzzle block darker
        g.recess(box_pts(x0 + 16, a + t * .52, x1 - 1, a + t * .82), mul=.62); g.recess([(x0 + 1.5, a + 1.5), (x0 + 11, a + 1.5), (x0 + 11, a + t - 1.5), (x0 + 1.5, a + t - 1.5)], mul=.74, line=.6); g.dot(x0 + 6.5, a + t * .5, 1)

def mag_stock(g, x0, x1, y0, y1, mk, drop=30):
    """Slab stock with a slot, bare-steel butt plate."""
    g.shape([(x0, y0 + 2), (x1 - 8, y0), (x1 - 8, y1 + drop), (x1 - 34, y1 + drop), (x0 + 22, y1 - 2), (x0, y1 - 2)], SOOT,
            holes=[[(x0 + 34, y0 + 14), (x1 - 22, y0 + 13), (x1 - 22, y1 + drop - 16), (x1 - 34, y1 + drop - 18)]] if mk < 3 else ())
    if mk == 3:
        g.block(x0 + 24, y0 + 8, x1 - 16, y1 + 2, BARE, cut=3); [g.slot(x0 + 31 + i * 9, y0 + 13, x0 + 36 + i * 9, y1 - 3) for i in range(max(2, int((x1 - x0 - 60) // 9)))]
    else: g.recess([(x0 + 28, y0 + 3.6), (x1 - 15, y0 + 3), (x1 - 15, y0 + 9.5), (x0 + 34, y0 + 10)], mul=1.55, up=True); g.recess([(x1 - 21, y0 + 12), (x1 - 12, y0 + 12), (x1 - 12, y1 + drop - 5), (x1 - 21, y1 + drop - 5)], mul=.62)
    g.recess([(x0 + 2, y0 + 4), (x0 + 18, y0 + 4), (x0 + 13, y1 - 4), (x0 + 2, y1 - 4)], mul=1.45, up=True); g.dot(x0 + 8, (y0 + y1) / 2 - 5); g.dot(x0 + 7.5, (y0 + y1) / 2 + 5)
    if mk == 3: g.recess([(x0 + 44, y1 + 6), (x1 - 12, y1 + 6), (x1 - 12, y1 + drop - 4), (x1 - 30, y1 + drop - 4)], mul=.62); [g.dot(x, y, 1) for x in (x0 + 27, x1 - 19) for y in (y0 + 11.5, y1 - .8)]
    g.shape([(x1 - 9, y0 - 2), (x1, y0), (x1, y1 + drop), (x1 - 9, y1 + drop + 2)], BARE); grooves(g, x1 - 7, y0 + 5, x1 - 1.5, y1 + drop - 3)

def mag_recv(g, x0, x1, y0, y1, mk):
    """Slab receiver: soot block in two halves, steel side plate, port with one copper bar per mark, charging handle."""
    h = y1 - y0; w = x1 - x0
    g.shape([(x0, y0 + 4), (x0 + 6, y0), (x1 - 10, y0), (x1, y0 + 8), (x1, y1 - 4), (x1 - 6, y1), (x0, y1)], SOOT, bevel=2.4, mottle=.03)
    g.shape([(x0 + 10, y0 + h * .20), (x1 - 20, y0 + h * .20), (x1 - 12, y0 + h * .36), (x1 - 12, y0 + h * .62), (x1 - 40, y0 + h * .62), (x1 - 48, y0 + h * .80), (x0 + 22, y0 + h * .80), (x0 + 10, y0 + h * .62)],
            (112, 114, 114), bevel=1.6, mottle=.035)
    X = lambda P: [(x1 + a if a < 0 else x0 + a, y0 + h * b) for a, b in P]
    g.recess(X([(12, .045), (-52, .045), (-56, .15), (12, .15)]), mul=1.5, up=True, line=.7); [g.slot(x, y0 + h * .055, x + 3, y0 + h * .135) for x in np.arange(x0 + 18, x1 - 64, 8)]          # top rail
    g.recess(X([(-11, .24), (-3, .26), (-3, .66), (-11, .66)]), mul=1.5, up=True)                                                                                         # rear trunnion
    g.recess(X([(-38, .76), (-6, .76), (-6, .90), (-38, .94)]), mul=1.4, up=True); g.dot(x1 - 30, y0 + h * .845); g.dot(x1 - 12, y0 + h * .83)
    g.recess(X([(-68, .235), (-26, .235), (-17, .37), (-17, .585), (-46, .585), (-54, .70), (-82, .70)]), mul=.47, tint=(1, .98, .95))                                     # dark rear insert like vanilla
    for i in range(4): a = x1 - 60 + i * 8.5; g.slot(a, y0 + h * .33, a + 3.4, y0 + h * .55, slant=4)
    q = x0 + w * .28; g.recess(oct_pts(q - 5, y0 + h * .27, q + mk * 9 + 9, y0 + h * .69, 3), mul=.62)                                                                      # port frame
    g.recess(X([(24, .735), (-88, .735), (-88, .785), (24, .785)]), mul=.6, line=0); g.dot(q + mk * 9 + 14, y0 + h * .30, 1); g.dot(q + mk * 9 + 14, y0 + h * .64, 1); g.mark(x0 + 15, y0 + h * .52, (4, 2, 5))
    seam(g, (x0 + 4, y0 + h * .90), (x1 - 44, y0 + h * .90), (x1 - 34, y0 + h * .72), (x1 - 3, y0 + h * .72)); seam(g, (x0 + w * .72, y0 + 2), (x0 + w * .72, y0 + h * .18))
    for x, y in ((x0 + 17, y0 + h * .33), (x1 - 20, y0 + h * .48), (x0 + 27, y0 + h * .68)): g.bolt(x, y, 2.1, BARE)
    p = x0 + w * .28; g.slot(p, y0 + h * .34, p + mk * 9 + 4, y0 + h * .62)
    for i in range(mk): g.shape(box_pts(p + 2.4 + i * 9, y0 + h * .39, p + 9.2 + i * 9, y0 + h * .57), COPPER, bevel=.9)
    g.cyl(x1 - 46, y0 + h * .02, x1 - 28, y0 + h * .17, BARE)
    g.shape([(x0 - 2, y0 + 2), (x0 + 6, y0 + 2), (x0 + 6, y1 - 2), (x0 - 2, y1 - 2)], BARE, bevel=1.5); grooves(g, x0 - .5, y0 + 9, x0 + 4.5, y1 - 8, 6)

def mag_scope(g, x0, x1, y, mk):
    g.block(x0 + 12, y - 4, x1 - 12, y + 3, SOOT, cut=1)
    g.shape([(x0, y - 22), (x1 - 8, y - 22), (x1, y - 17), (x1, y - 5), (x0 + 4, y - 5), (x0, y - 9)], (92, 93, 95)); g.slot(x0 + 14, y - 17, x1 - 18, y - 13)
    g.recess([(x0 + 10, y - 11), (x1 - 6, y - 11), (x1 - 6, y - 6.5), (x0 + 10, y - 6.5)], mul=.66); g.recess([(x1 - 14, y - 20), (x1 - 4, y - 16.5), (x1 - 4, y - 12), (x1 - 14, y - 12)], mul=1.3, up=True); [g.dot(x, y - 8.8, .9) for x in (x0 + 16, x1 - 14)]
    g.block(x0 - 4, y - 24, x0 + 4, y - 4, BARE, cut=1.5)

def yoke(g, x0, x1, y, h=7):                            # steel return bar over the coils
    g.shape([(x0 + 5, y - h), (x1 - 5, y - h), (x1, y), (x0, y)], BARE, bevel=1.6)
    for x in np.arange(x0 + 18, x1 - 24, 24): g.recess([(x + 3, y - h + 2), (x + 15, y - h + 2), (x + 15, y - 1.6), (x + 3, y - 1.6)], mul=.66)
    for x in np.arange(x0 + 14, x1 - 10, 24): g.bolt(x, y - h / 2, 1.7, SOOT)

def boxmag(g, x0, y0, x1, y1, mk, lean=0):
    g.shape([(x0, y0), (x1, y0), (x1 - lean, y1), (x0 - lean, y1)], (104, 106, 107))
    f = lambda t, x: x - lean * t; W, HH = x1 - x0, y1 - y0; L = lambda a, t: (f(t, x0 + W * a), y0 + HH * t)
    g.recess([L(.80, .02), L(.97, .02), L(.97, .94), L(.80, .94)], mul=.70); g.recess([L(.12, .04), L(.70, .04), L(.70, .24), L(.12, .24)], mul=.72)                 # pressed panel, darker back edge
    b = .30 + mk * .20 + .03
    if b < .86: g.recess([L(.12, b), L(.70, b), L(.70, .92), L(.12, .92)], mul=.72); [g.dot(*L(.22 + i * .19, (b + .92) / 2), 1.1) for i in range(3)]
    for i in range(mk):                                 # copper bands = mark
        t = .30 + i * .20; y = y0 + (y1 - y0) * t; g.shape([(f(t, x0) - 1, y), (f(t, x1) + 1, y), (f(t, x1) + 1, y + 4.5), (f(t, x0) - 1, y + 4.5)], COPPER, bevel=1)
    g.shape([(x0 - lean - 2, y1 - 3), (x1 - lean + 2, y1 - 3), (x1 - lean + 2, y1 + 4), (x0 - lean - 2, y1 + 4)], SOOT); g.recess(box_pts(x0 - lean + 4, y1 - .6, x1 - lean - 4, y1 + 1.6), mul=1.7, line=0)

def coilset(g, xs, w, y0, y1, mk): [coil(g, x, y0, x + w, y1, hot=mk == 3) for x in xs]

def fore(g, x0, x1, y0, y1):                            # soot fore-end under the rails
    g.shape([(x0, y0), (x1, y0), (x1, y1), (x0 + 14, y1), (x0, y0 + (y1 - y0) * .5)], SOOT, bevel=2, mottle=.03)
    g.recess([(x0 + 6, y0 + 2), (x1 - 3, y0 + 2), (x1 - 3, y0 + (y1 - y0) * .34), (x0 + 9, y0 + (y1 - y0) * .34)], mul=1.55, up=True, line=.7)
    n = int((x1 - x0 - 30) // 11); [g.slot(x0 + 20 + i * 11, y0 + (y1 - y0) * .42, x0 + 26 + i * 11, y1 - 3, slant=2) for i in range(n)]

def capbank(g, x0, y0, x1, y1, n):                      # capacitor block: copper cans in a steel frame
    g.block(x0, y0, x1, y1, (92, 94, 95), cut=4); p = (x1 - x0 - 12) / n
    for i in range(n): g.cyl(x0 + 7 + i * p, y0 + 5, x0 + 5 + (i + 1) * p, y1 - 5, COPPER, cut=1.4); g.recess(box_pts(x0 + 8.5 + i * p, y0 + 6, x0 + 9.8 + i * p, y1 - 6), mul=.45, line=0)
    [g.dot(x, y, .9) for x in (x0 + 4, x1 - 4) for y in (y0 + 4.5, y1 - 4.5)]

def mag_rifle(g, mk):
    mz = {1: 62, 2: 30, 3: -4}[mk]
    mag_stock(g, 424, 540, 76, 104, mk); rails(g, mz, 292, 72, 110, mk, 11); fore(g, 190, 292, 109, 125)
    coilset(g, {1: (106, 222), 2: (70, 142, 222), 3: (30, 88, 146, 222)}[mk], {1: 42, 2: 46, 3: 44}[mk], 63, 119, mk)
    if mk > 1: yoke(g, {2: 66, 3: 26}[mk], 272, 65)
    boxmag(g, 300, 112, 346, 164, mk, 7); grip(g, 'mag', 350, 112); mag_recv(g, 278, 432, 64, 114, mk)
    if mk == 1: g.block(300, 56, 420, 65, SOOT, cut=2); g.shape([(306, 57), (311, 42), (317, 42), (320, 57)], BARE); g.shape([(396, 57), (400, 44), (410, 44), (414, 57)], BARE)
    else: mag_scope(g, 312, 408, 62, mk)
    if mk == 3: capbank(g, 438, 98, 512, 124, 4)
    cable(g, {1: [(264, 112), (276, 124), (292, 118)], 2: [(268, 112), (278, 126), (296, 118)], 3: [(268, 112), (278, 126), (296, 118)]}[mk])

# ---------------------------------------------------------------------------------------------------------- Pulse
def shell(g, pts, col=PLUM, bevel=5, **k): g.shape(smooth(pts), col, bevel=bevel, **k)

def horn(g, x0, x1, y, r, n, mk, bell=1.0):
    """Emitter: vanes growing to the muzzle, then a flared bell with the lens."""
    b = 12 + 2 * mk
    vanes(g, x0 + b, y - r * .82, x1, y + r * .82, n, taper=.28 * bell)
    g.light(x0 - 1, y - r * .5, x0 + 5, y + r * .5, col=VIOLET, halo=2)
    g.shape([(x0, y - r * 1.18 * bell), (x0 + b + 2, y - r * .92), (x0 + b + 2, y + r * .92), (x0, y + r * 1.18 * bell), (x0 + 4, y + r * .55), (x0 + 4, y - r * .55)], TITAN, bevel=2.2)
    g.recess([(x0 + b * .55, y - r * .84), (x0 + b * .55 + 3, y - r * .84), (x0 + b * .55 + 3, y + r * .84), (x0 + b * .55, y + r * .84)], mul=.5); [g.dot(x0 + b - 1.5, y + r * t, 1) for t in (-.6, 0, .6)]
    for t in (-.34, 0, .34): g.flat(box_pts(x0 + .5, y + r * t - .7, x0 + 4.5, y + r * t + .7), (40, 26, 58))                 # lens grid
    if mk == 3:                                         # crown: ring held in front of the bell
        for s in (-1, 1): g.shape([(x0 - 15, y + s * r * 1.02), (x0 + 6, y + s * r * 1.12), (x0 + 6, y + s * r * .80), (x0 - 15, y + s * r * .66)], TITAN, bevel=1.4)
        g.cyl(x0 - 19, y - r * 1.2, x0 - 11, y + r * 1.2, TITAN)
        g.light(x0 - 10, y - 1.6, x0 + 4, y + 1.6, col=VIOLET, halo=2.2)

def conduit(g, x0, x1, y, h=3): g.slot(x0 - 2, y - 1.8, x1 + 2, y + h + 1.8, grow=True); g.light(x0, y, x1, y + h, col=VIOLET, halo=1.8)

def pulse_stock(g, x0, x1, y0, y1, mk, drop=30):
    """Closed rounded loop with a soft pad."""
    h = y1 + drop
    g.shape(smooth([(x0 - 8, y0), (x0 + 30, y0 - 1), (x1 - 10, y0 - 3), (x1, y0 + 6), (x1, h - 6), (x1 - 12, h + 3), (x1 - 34, h - 2), (x0 + 18, y1), (x0 - 8, y1)]), PLUM, bevel=4.5,
            holes=[smooth([(x0 + 36, y0 + 13), (x1 - 18, y0 + 11), (x1 - 18, h - 13), (x1 - 34, h - 16)])] if mk < 3 else ())
    shell(g, [(x1 - 9, y0 - 5), (x1 + 3, y0 - 2), (x1 + 3, h + 2), (x1 - 9, h + 5)], (52, 48, 60), bevel=3)
    grooves(g, x1 - 6.5, y0 + 4, x1 + 1.6, h - 2, 5.5)
    g.recess([(x0 - 6, y0 + 3), (x0 + 16, y0 + 3), (x0 + 11, y1 - 3), (x0 - 6, y1 - 3)], mul=1.32, up=True); g.dot(x0 + 6, y0 + 8); g.dot(x0 + 6, y1 - 8)
    if mk < 3: g.recess([(x0 + 26, y0 + 3), (x1 - 13, y0 + 1), (x1 - 13, y0 + 6.5), (x0 + 32, y0 + 8)], mul=1.5, up=True)
    else: g.recess([(x0 + 34, y1 - 6), (x1 - 13, y1 - 6), (x1 - 13, h - 5), (x1 - 32, h - 7)], mul=.68); [g.slot(x1 - 40 + i * 7, y1 - 1, x1 - 37 + i * 7, y1 + drop * .45, slant=2) for i in range(3)]
    if mk == 3: conduit(g, x0 + 24, x1 - 20, y0 + 10)

def pulse_scope(g, x0, x1, y, mk):
    g.block(x0 + 20, y - 7, x0 + 30, y + 3, (60, 54, 74), cut=1); g.block(x1 - 30, y - 7, x1 - 20, y + 3, (60, 54, 74), cut=1)
    g.cyl(x0 + 10, y - 19, x1, y - 6, PLUM, cut=2); g.cyl(x0, y - 22, x0 + 16, y - 3, TITAN, cut=3); g.light(x0 + .6, y - 18, x0 + 3.6, y - 7, col=VIOLET, halo=1.4)
    m = (x0 + x1) / 2; g.recess(box_pts(x0 + 20, y - 11, x1 - 8, y - 7.4), mul=.62); [g.recess(box_pts(x, y - 18, x + 1.6, y - 7), mul=.45, line=0) for x in (x0 + 11, x1 - 7)]; g.block(m - 5, y - 17, m + 6, y - 10, TITAN, cut=1.5)

def cells(g, x0, x1, y0, h, n, gap=2):                  # n cells stacked downwards, each a little shorter
    for i in range(n): capsule(g, x0 + i * 7, y0 + i * (h + gap), x1 - i * 5, y0 + i * (h + gap) + h)

def cellpack(g, x0, y0, w, h, n, gap=3):
    """Magazine: n upright cells side by side between the receiver and a machined tray (x0 = front)."""
    W = n * (w + gap) - gap
    g.block(x0 + 2, y0, x0 + W - 2, y0 + h - 2, (40, 36, 50), cut=1)
    for i in range(n): vcapsule(g, x0 + i * (w + gap), y0, x0 + i * (w + gap) + w, y0 + h, cap=6)
    g.shape(smooth([(x0 - 5, y0 + h - 6), (x0 + W + 5, y0 + h - 6), (x0 + W + 5, y0 + h + 5), (x0 + W - 2, y0 + h + 8), (x0 + 2, y0 + h + 8), (x0 - 5, y0 + h + 5)], 1), TITAN, bevel=2, mottle=.03)
    g.recess(box_pts(x0 + 1, y0 + h + 1, x0 + W - 1, y0 + h + 4), mul=.62); g.dot(x0 - 1.5, y0 + h, .9); g.dot(x0 + W + 1.5, y0 + h, .9)

def hull(g, pts, col=PLUM, n=1, bevel=3.2): g.shape(smooth(pts, n), col, bevel=bevel, mottle=.03)

def housing(g, pts, split=.70):
    """Main shell: dark belly behind a parting line, lit shoulder strip, front and rear panels, screws."""
    hull(g, pts); S = smooth(pts, 1); xs = [p[0] for p in S]; ys = [p[1] for p in S]; a, b, t, u = min(xs), max(xs), min(ys), max(ys); h = u - t; Y = lambda k: t + h * k
    g.recess([(a, Y(split)), (b - 46, Y(split)), (b - 36, Y(split - .14)), (b, Y(split - .14)), (b, u + 2), (a, u + 2)], S, mul=.66, inset=1.2)
    g.recess([(a + 6, Y(-.1)), (b - 30, Y(-.1)), (b - 40, Y(.13)), (a + 6, Y(.13))], S, mul=1.36, up=True, inset=1.4)
    g.recess([(b - 25, Y(.10)), (b + 2, Y(.16)), (b + 2, Y(split - .19)), (b - 32, Y(split - .19))], S, mul=1.30, up=True, inset=3.2)
    g.recess([(a - 2, Y(.18)), (a + 17, Y(.18)), (a + 12, Y(split - .05)), (a - 2, Y(split - .05))], S, mul=1.30, up=True, inset=3.2)
    for x, y in ((a + 8, .26), (a + 8, split - .12), (b - 13, .30), (b - 14, split - .28), (b - 28, split + .02), (a + 24, split + .10), (a + (b - a) * .42, split + .10)): g.dot(x, Y(y), 1.15)
    c = a + (b - a) * .50; g.recess([(c, Y(.16)), (c + 1.5, Y(.16)), (c - 5.5, Y(split)), (c - 7, Y(split))], S, mul=.42, line=0); g.recess([(c + 1.6, Y(.16)), (c + 2.5, Y(.16)), (c - 4.5, Y(split)), (c - 5.4, Y(split))], S, mul=1.25, line=0, add=14)
    for i in range(4): g.slot(b - 66 + i * 7, Y(split + .06), b - 62.6 + i * 7, Y(split + .17), slant=2)

def collar_fx(g, x0, x1, y0, y1):                       # turned groove and flange screws
    m = (x0 + x1) / 2; g.recess(box_pts(m - 1.4, y0 + 1.5, m + 1.4, y1 - 1.5), mul=.48); [g.dot(x0 + 3.2, y0 + (y1 - y0) * t, .95) for t in (.2, .5, .8)]

def plate_fx(g, x0, y0, x1, y1):                        # side plate: sunk centre, darker rear insert, stencil
    h = y1 - y0; w = x1 - x0
    g.recess([(x0 + 14, y0 + 4.5), (x1 - 16, y0 + 3.5), (x1 - 8, y0 + h * .42), (x1 - 13, y1 - 5), (x0 + 18, y1 - 4), (x0 + 11, y1 - 10)], mul=.76)
    g.recess([(x1 - 13 - w * .20, y0 + 5.5), (x1 - 19, y0 + 5.5), (x1 - 13, y0 + h * .42), (x1 - 17, y1 - 7), (x1 - 21 - w * .20, y1 - 6)], mul=.56, tint=(.97, .93, 1.06))
    if h > 30: g.mark(x0 + 20, y1 - 9, (6, 2, 4))

def pulse_rifle(g, mk):
    x = {1: 70, 2: 38, 3: 16}[mk]
    pulse_stock(g, 424, 536, 76, 104, mk)
    cellpack(g, {1: 296, 2: 276, 3: 256}[mk], 108, 24, 54, mk)
    horn(g, x, 172, 91, 19, {1: 7, 2: 10, 3: 11}[mk], mk)
    grip(g, 'pulse', 350, 112)
    housing(g, [(172, 74), (200, 66), (396, 60), (442, 72), (442, 104), (404, 118), (300, 114), (180, 110)], .74)                 # housing
    hull(g, [(206, 58), (330, 54), (338, 64), (330, 70), (206, 74), (198, 66)], TITAN, bevel=2.2); [g.slot(216 + i * 13, 61, 224 + i * 13, 65, slant=1.5) for i in range(8)]   # spine
    hull(g, [(164, 70), (178, 70), (178, 113), (164, 113)], TITAN, bevel=2.2); collar_fx(g, 164, 178, 70, 113)                                             # collar
    hull(g, [(188, 80), (296, 77), (304, 90), (292, 104), (188, 104)], (50, 46, 62), bevel=2)
    for i in range({1: 5, 2: 7, 3: 7}[mk]): g.slot(194 + i * 13.5, 85, 202 + i * 13.5, 99, slant=3)
    hull(g, [(316, 78), (398, 75), (416, 84), (410, 100), (330, 102), (314, 92)], TITAN, bevel=2.2); plate_fx(g, 314, 76, 416, 102); g.bolt(325, 90, 2.1); g.bolt(405, 88, 2.1)
    seam(g, (308, 66), (306, 112)); seam(g, (420, 66), (424, 110))
    g.slot(342, 84, 342 + 12 * mk + 2, 93); [g.light(344.5 + i * 12, 86.5, 352 + i * 12, 90.5, col=VIOLET, halo=1.4) for i in range(mk)]
    if mk == 1: g.shape([(212, 57), (218, 44), (224, 44), (226, 57)], TITAN); g.shape([(392, 63), (398, 47), (408, 47), (410, 64)], TITAN)
    else: pulse_scope(g, 296, 400, 58, mk)
    if mk == 3: conduit(g, 192, 290, 107, 2.2)


# ------------------------------------------------------------------------------------------------- MAG, other classes
def disc(g, x, y, r, col, bevel=2.5, hole=0, **k):
    t = np.linspace(0, 2 * np.pi, 61)[:-1]; c = lambda q: [(x + q * np.cos(v), y + q * np.sin(v)) for v in t]
    g.shape(c(r), col, bevel=bevel, holes=[c(hole)] if hole else (), **k)

def irons(g, a, b, y, col): g.shape([(a, y), (a + 5, y - 15), (a + 11, y - 15), (a + 14, y)], col); g.shape([(b, y), (b + 4, y - 13), (b + 14, y - 13), (b + 18, y)], col)

def handle(g, x0, x1, y0, y1):                          # carry handle: lit rubber strip, end screws, finger ridges
    g.recess(box_pts(x0 + 9, y0 + (y1 - y0) * .42, x1 - 9, y1 - 1.8), mul=.62); g.dot(x0 + 5.5, (y0 + y1) / 2, 1); g.dot(x1 - 5.5, (y0 + y1) / 2, 1)
    for x in np.arange(x0 + 14, x1 - 14, 6): g.recess(box_pts(x, y0 + 1.8, x + 1.3, y0 + (y1 - y0) * .42), mul=.5, line=0)

def choke(g, x0, x1, y0, y1):                           # muzzle block: sunk faces above and below the mouth, side slots
    h = y1 - y0
    for a in (.10, .74): g.recess(box_pts(x0 + 10, y0 + h * a, x1 - 3, y0 + h * (a + .15)), mul=.62)
    for t in (.38, .50, .62): g.slot(x1 - 12, y0 + h * t - 1.6, x1 - 4, y0 + h * t + 1.6)
    g.dot(x0 + 6, y0 + h * .13, 1); g.dot(x0 + 6, y0 + h * .87, 1)

def bipod(g, fam, x, y, s=1.0): g.paste(BIPODS[fam], (x, y, x + 138 * s, y + 27 * s))

def mag_pistol(g, mk):
    mz = {1: 96, 2: 70, 3: 40}[mk]
    rails(g, mz, 200, 62, 92, mk, 9); fore(g, {1: 132, 2: 120, 3: 104}[mk], 200, 91, 104)
    coilset(g, {1: (136,), 2: (100, 142), 3: (64, 103, 142)}[mk], {1: 38, 2: 36, 3: 34}[mk], 55, 99, mk)
    if mk > 1: yoke(g, {2: 98, 3: 62}[mk], 182, 57, 6)
    grip(g, 'mag', 182, 99, 1.35); g.shape([(252, 176), (296, 162), (300, 172), (256, 187)], (104, 106, 107))
    for i in range(mk): g.shape([(250 - i * 5, 171 - i * 11), (291 - i * 5, 158 - i * 11), (293 - i * 5, 163 - i * 11), (252 - i * 5, 176 - i * 11)], COPPER, bevel=1)
    mag_recv(g, 178, 300, 56, 102, mk); irons(g, 190, 270, 57, BARE)

def mag_smg(g, mk):
    mz = {1: 82, 2: 56, 3: 28}[mk]
    g.block(296, 68, 392, 76, BARE, cut=2); g.block(296, 92, 392, 99, BARE, cut=2); g.shape([(384, 62), (396, 62), (396, 128), (384, 128)], SOOT)
    if mk == 3: capbank(g, 318, 66, 372, 102, 3)
    rails(g, mz, 190, 66, 98, mk, 9); fore(g, 122, 190, 97, 113)
    coilset(g, {1: (132,), 2: (90, 136), 3: (52, 96, 140)}[mk], {1: 44, 2: 40, 3: 38}[mk], 58, 106, mk)
    if mk > 1: yoke(g, {2: 86, 3: 48}[mk], 182, 60, 6)
    boxmag(g, 196, 100, 224, 176, mk, 10); grip(g, 'mag', 230, 102, .95); mag_recv(g, 180, 310, 58, 106, mk); irons(g, 190, 280, 59, BARE)

def mag_shotgun(g, mk):
    mz = {1: 58, 2: 36, 3: 10}[mk]
    mag_stock(g, 416, 540, 80, 106, mk, 36); rails(g, mz, 300, 62, 106, mk, 13)
    g.cyl(mz + 24, 107, 300, 121, (104, 106, 107))
    g.shape([(mz - 6, 56), (mz + 20, 60), (mz + 20, 108), (mz - 6, 112), (mz - 6, 100), (mz + 4, 96), (mz + 4, 72), (mz - 6, 68)], BARE, bevel=2); choke(g, mz - 6, mz + 20, 58, 110)       # choke block
    coilset(g, {1: (218,), 2: (92, 214), 3: (58, 136, 214)}[mk], 66, 54, 114, mk)
    if mk > 1: yoke(g, {2: 88, 3: 54}[mk], 284, 56)
    g.block(120, 104, 210, 130, SOOT, cut=5, mottle=.03); [g.shape(box_pts(128 + i * 11, 107, 134 + i * 11, 127), (96, 98, 98), bevel=1) for i in range(7)]
    grip(g, 'mag', 352, 112); mag_recv(g, 286, 424, 58, 116, mk)
    for i in range(3 + mk): g.vcyl(296 + i * 11, 118, 304.5 + i * 11, 140, COPPER)                                             # slug rack
    g.block(293, 124, 296 + (3 + mk) * 11, 131, SOOT, cut=1); irons(g, 300, 396, 60, BARE)

def mag_sniper(g, mk):
    mz = {1: 14, 2: -16, 3: -46}[mk]
    mag_stock(g, 424, 552, 80, 106, mk, 30); g.block(446, 70, 520, 80, SOOT, cut=3); rails(g, mz, 300, 78, 106, mk, 8); bipod(g, 'mag', 120, 104); fore(g, 214, 300, 105, 119)
    xs = {1: (60, 146, 236), 2: (26, 96, 166, 236), 3: (-14, 36, 86, 136, 186, 236)}[mk]
    coilset(g, xs, 34, 71, 113, mk)
    if mk > 1: yoke(g, xs[0] - 4, 274, 73, 6)
    boxmag(g, 306, 110, 344, 142, mk, 2); grip(g, 'mag', 350, 110); mag_recv(g, 284, 432, 68, 112, mk)
    g.block(300, 58, 420, 69, SOOT, cut=2); g.shape([(262, 30), (318, 30), (326, 36), (410, 36), (418, 32), (440, 32), (440, 58), (418, 58), (410, 54), (326, 54), (318, 60), (262, 60)], (92, 93, 95), mottle=.03)
    g.recess(box_pts(330, 46, 408, 52), mul=.58); g.recess([(268, 33), (314, 33), (320, 38), (268, 38)], mul=1.35, up=True); g.recess(box_pts(268, 53, 316, 57.5), mul=.6); g.recess(box_pts(420, 35, 437, 55), mul=.7)
    [g.dot(x, y, 1) for x, y in ((311, 45), (334, 40.5), (404, 40.5), (423.5, 45))]; g.mark(380, 40, (4, 2, 6)); [g.recess(box_pts(x, 33, x + 1.5, 57), mul=.45, line=0) for x in (321, 414)]
    g.block(256, 28, 266, 62, BARE, cut=2); g.block(350, 26, 372, 38, SOOT, cut=2); [g.shape(box_pts(276 + i * 10, 40, 282 + i * 10, 50), COPPER, bevel=1) for i in range(mk)]

def mag_heavy(g, mk):
    mz = {1: 44, 2: 14, 3: -20}[mk]
    mag_stock(g, 432, 546, 74, 108, mk, 32); rails(g, mz, 296, 62, 114, mk, 14); bipod(g, 'mag', 110, 116, 1.05); fore(g, 180, 296, 113, 132)
    xs, w = {1: ((98, 214), 54), 2: ((48, 131, 214), 56), 3: ((4, 74, 144, 214), 56)}[mk]
    coilset(g, xs, w, 50, 126, mk)
    if mk > 1: yoke(g, xs[0] - 5, 276, 52, 9)
    boxmag(g, 286, 118, 358, 196, mk, 0); g.block(298, 124, 346, 138, (84, 86, 87), cut=2); grip(g, 'mag', 364, 118); mag_recv(g, 280, 442, 54, 120, mk)
    for x in (318, 400): g.block(x, 34, x + 9, 56, SOOT, cut=1)
    g.block(308, 28, 420, 38, SOOT, cut=4); handle(g, 308, 420, 28, 38)

def mag_minigun(g, mk):
    mz = {1: 40, 2: 14, 3: -16}[mk]
    for y in (56, 76, 96, 116): g.block(mz, y, 230, y + 13, BARE, cut=3, light=1.05 - (y - 56) * .004)
    for y in (56, 76, 96, 116): g.recess(box_pts(mz + 12, y + 7, 230, y + 10.5), mul=.6); g.recess(box_pts(mz + 1.5, y + 2, mz + 8, y + 11), mul=.68, line=.6)
    if mk == 3: [g.light(mz + 14, y, 226, y + 2.4, col=ARC, halo=2) for y in (71.5, 91.5, 111.5)]
    xs = {1: (66, 170), 2: (38, 104, 170), 3: (2, 58, 114, 170)}[mk]; coilset(g, xs, 38, 46, 139, mk)
    if mk > 1: yoke(g, xs[0] - 4, 212, 48, 8)
    mag_stock(g, 440, 540, 72, 100, mk, 24)
    g.shape([(216, 44), (326, 44), (338, 56), (338, 132), (326, 144), (228, 144), (216, 132)], SOOT, bevel=3, mottle=.03)     # motor housing
    g.recess([(222, 48), (322, 48), (328, 54), (222, 54)], mul=1.5, up=True); g.recess([(224, 105), (332, 105), (332, 130), (322, 140), (232, 140), (224, 131)], mul=.70); g.mark(300, 135, (6, 2, 4)); [g.dot(x, y, 1.2) for x, y in ((226, 58), (226, 100), (331, 62), (331, 100))]
    capbank(g, 236, 58, 322, 100, 3 + mk); [g.slot(238 + i * 13, 112, 246 + i * 13, 130, slant=3) for i in range(6)]
    for x in (232, 316): g.block(x, 24, x + 9, 48, SOOT, cut=1)
    g.block(224, 18, 334, 28, SOOT, cut=4); handle(g, 224, 334, 18, 28)
    disc(g, 352, 158, 46, (100, 102, 103), mottle=.03); disc(g, 352, 158, 34, SOOT); disc(g, 352, 158, 12, BARE)
    for v in np.linspace(0, 2 * np.pi, 11)[:-1]: g.dot(352 + 40 * np.cos(v), 158 + 40 * np.sin(v), 1.5)
    for v in np.linspace(.35, 2 * np.pi + .35, 7)[:-1]: c, s = np.cos(v), np.sin(v); g.recess([(352 + 14 * c - 2 * s, 158 + 14 * s + 2 * c), (352 + 31 * c - 3 * s, 158 + 31 * s + 3 * c), (352 + 31 * c + 3 * s, 158 + 31 * s - 3 * c), (352 + 14 * c + 2 * s, 158 + 14 * s - 2 * c)], mul=1.45, up=True)
    for i in range(mk): disc(g, 352 + 23 * np.cos(2.1 * i - 1.57), 158 + 23 * np.sin(2.1 * i - 1.57), 6.5, COPPER, bevel=2)
    grip(g, 'mag', 372, 106); mag_recv(g, 328, 450, 60, 110, mk)

def mag_cannon(g, mk):
    mz = {1: 34, 2: 0, 3: -40}[mk]
    mag_stock(g, 440, 548, 70, 112, mk, 34); rails(g, mz, 296, 50, 122, mk, 19)
    g.shape([(mz - 12, 40), (mz + 24, 46), (mz + 24, 126), (mz - 12, 132), (mz - 12, 112), (mz + 6, 104), (mz + 6, 68), (mz - 12, 60)], BARE, bevel=3); choke(g, mz - 12, mz + 24, 43, 129)
    xs, w = {1: ((184,), 84), 2: ((80, 184), 84), 3: ((14, 100, 186), 78)}[mk]
    coilset(g, xs, w, 36, 136, mk)
    if mk > 1: yoke(g, xs[0] - 6, 276, 39, 10)
    fore(g, 176, 296, 134, 152); boxmag(g, 290, 122, 356, 172, mk, 0); grip(g, 'mag', 366, 122, 1.05); mag_recv(g, 278, 450, 48, 126, mk)
    if mk > 1: mag_scope(g, 330, 420, 46, mk)
    else: irons(g, 300, 410, 50, BARE)


# ----------------------------------------------------------------------------------------------- Pulse, other classes
def port(g, x, y, mk): g.slot(x, y, x + 12 * mk + 2, y + 9); [g.light(x + 2.5 + i * 12, y + 2.5, x + 10 + i * 12, y + 6.5, col=VIOLET, halo=1.4) for i in range(mk)]

def collar(g, x, y, r, w=14): hull(g, [(x, y - r), (x + w, y - r), (x + w, y + r), (x, y + r)], TITAN, bevel=2.2); collar_fx(g, x, x + w, y - r, y + r)

def plate(g, x0, y0, x1, y1): hull(g, [(x0, y0 + 2), (x1 - 12, y0), (x1, y0 + 8), (x1 - 5, y1 - 2), (x0 + 12, y1), (x0 - 2, y1 - 9)], TITAN, bevel=2.2); plate_fx(g, x0, y0, x1, y1); g.bolt(x0 + 8, (y0 + y1) / 2 + 2, 2.1); g.bolt(x1 - 10, (y0 + y1) / 2 - 1, 2.1)

def grille(g, x0, y0, x1, y1): hull(g, [(x0, y0), (x1 - 6, y0), (x1, (y0 + y1) / 2), (x1 - 6, y1), (x0, y1)], (50, 46, 62), bevel=2); n = int((x1 - x0 - 14) // 13); [g.slot(x0 + 6 + i * 13, y0 + 5, x0 + 14 + i * 13, y1 - 5, slant=3) for i in range(n)]

def pulse_pistol(g, mk):
    x = {1: 98, 2: 76, 3: 60}[mk]
    horn(g, x, 170, 78, 16, {1: 5, 2: 7, 3: 7}[mk], mk); cellpack(g, 190 - mk * 14, 92, 13, 38, mk, 2)
    grip(g, 'pulse', 196, 98, 1.3); g.shape([(262, 172), (304, 159), (308, 168), (266, 181)], TITAN)
    housing(g, [(166, 62), (190, 55), (290, 54), (312, 66), (312, 92), (296, 102), (172, 100)]); collar(g, 160, 78, 21, 13)
    hull(g, [(186, 49), (256, 48), (262, 56), (254, 61), (186, 62), (180, 56)], TITAN, bevel=2); [g.slot(194 + i * 11, 52, 201 + i * 11, 57, slant=1.5) for i in range(5)]
    plate(g, 206, 66, 296, 92); port(g, 226, 74, mk); g.shape([(286, 56), (289, 44), (298, 44), (302, 60)], TITAN)
    if mk == 3: conduit(g, 180, 290, 95, 2)

def pulse_smg(g, mk):
    x = {1: 88, 2: 62, 3: 46}[mk]
    pulse_stock(g, 310, 392, 70, 94, mk, 20); horn(g, x, 160, 82, 17, {1: 6, 2: 8, 3: 9}[mk], mk)
    cellpack(g, 226 - mk * 19, 98, 17, 54, mk, 2); grip(g, 'pulse', 230, 102, .95)
    housing(g, [(158, 66), (182, 58), (300, 56), (328, 68), (326, 94), (300, 106), (164, 102)]); collar(g, 151, 82, 22, 13)
    grille(g, 172, 70, 212, 94); plate(g, 224, 68, 312, 94); port(g, 240, 77, mk); irons(g, 186, 290, 59, TITAN)
    if mk == 3: conduit(g, 176, 220, 97, 2)

def pulse_shotgun(g, mk):
    x = {1: 72, 2: 44, 3: 28}[mk]
    pulse_stock(g, 418, 536, 80, 108, mk, 34); horn(g, x, 176, 86, 25, {1: 4, 2: 6, 3: 7}[mk], mk, bell=1.35)
    cellpack(g, 344 - mk * 28, 110, 25, 40, mk, 3); grip(g, 'pulse', 352, 114)
    housing(g, [(172, 62), (200, 56), (392, 56), (436, 72), (434, 106), (400, 118), (180, 116)]); collar(g, 163, 86, 31, 16)
    hull(g, [(166, 108), (252, 108), (258, 118), (250, 134), (178, 134), (166, 124)], (50, 46, 62), bevel=3); [g.shape(box_pts(178 + i * 12, 111, 184 + i * 12, 131), TITAN, bevel=1) for i in range(6)]
    grille(g, 190, 70, 296, 100); plate(g, 312, 72, 412, 100); port(g, 336, 81, mk); irons(g, 200, 388, 58, TITAN)
    if mk == 3: conduit(g, 196, 290, 61, 2.4)

def pulse_sniper(g, mk):
    x = {1: -14, 2: -46, 3: -66}[mk]
    pulse_stock(g, 424, 552, 78, 106, mk, 30); hull(g, [(448, 66), (520, 66), (524, 76), (446, 76)], (52, 48, 60), bevel=2.5)
    g.cyl(120, 80, 220, 104, (92, 90, 102)); horn(g, x, 150, 92, 15, {1: 12, 2: 15, 3: 16}[mk], mk); bipod(g, 'pulse', 100, 106)
    collar(g, 146, 92, 17, 12); collar(g, 172, 92, 17, 8)
    cellpack(g, 344 - mk * 22, 108, 19, 38, mk, 3); grip(g, 'pulse', 350, 112)
    housing(g, [(206, 76), (232, 68), (396, 62), (442, 74), (442, 104), (404, 116), (300, 112), (212, 108)]); collar(g, 198, 92, 21, 13)
    grille(g, 222, 80, 304, 102); plate(g, 318, 76, 416, 101); port(g, 342, 85, mk)
    for a in (318, 380): g.block(a, 50, a + 12, 68, TITAN, cut=1)
    g.cyl(292, 40, 420, 58, PLUM, cut=2); g.cyl(258, 35, 304, 63, PLUM, cut=4); g.cyl(252, 35, 262, 63, TITAN, cut=2); g.cyl(404, 37, 440, 61, TITAN, cut=3); g.recess(box_pts(310, 50, 398, 55), mul=.6); [g.recess(box_pts(x, 38, x + 1.6, 60), mul=.45, line=0) for x in (270, 298, 410, 432)]; g.block(346, 42, 360, 49, TITAN, cut=2); g.light(252.5, 40, 256, 58, col=VIOLET, halo=1.4)
    if mk == 3: conduit(g, 224, 300, 72, 2)

def pulse_heavy(g, mk):
    x = {1: 54, 2: 22, 3: 6}[mk]
    pulse_stock(g, 432, 546, 74, 108, mk, 32); horn(g, x, 178, 86, 28, {1: 6, 2: 8, 3: 9}[mk], mk); bipod(g, 'pulse', 112, 118, 1.05)
    cellpack(g, 356 - mk * 33, 112, 30, 72, mk, 3); grip(g, 'pulse', 364, 116)
    housing(g, [(172, 58), (200, 48), (404, 46), (450, 62), (450, 108), (412, 122), (180, 120)]); collar(g, 162, 86, 36, 18)
    grille(g, 192, 66, 296, 104); plate(g, 314, 64, 428, 104); port(g, 342, 78, mk)
    hull(g, [(206, 40), (300, 38), (308, 48), (300, 54), (206, 56), (198, 48)], TITAN, bevel=2.2); [g.slot(216 + i * 13, 43, 224 + i * 13, 49, slant=1.5) for i in range(6)]
    for a in (322, 402): g.block(a, 28, a + 9, 50, (52, 48, 60), cut=1)
    hull(g, [(310, 20), (424, 20), (424, 31), (310, 31)], (52, 48, 60), bevel=2.5); handle(g, 310, 424, 20, 31)
    if mk == 3: conduit(g, 192, 300, 111, 2.6)

def pulse_minigun(g, mk):
    x = {1: 44, 2: 18, 3: -6}[mk]
    for y in (50, 73, 96, 119): g.cyl(x, y, 236, y + 18, (110, 108, 120)); g.light(x - .5, y + 4, x + 4, y + 14, col=VIOLET, halo=1.8)
    n = {1: 5, 2: 7, 3: 9}[mk]; p = (222 - x - 26) / n
    for i in range(n):
        a = x + 20 + i * p
        for y in (50, 73, 96, 119): g.light(a + 12, y + 5, a + p - 2, y + 13, col=VIOLET, halo=1.4, core=.4)
        g.cyl(a, 44, a + 11, 143, TITAN, cut=2)
    if mk == 3: g.cyl(x - 14, 42, x - 4, 145, TITAN, cut=2); [g.block(x - 6, y, x + 22, y + 6, TITAN, cut=1) for y in (43, 138)]
    pulse_stock(g, 442, 540, 70, 98, mk, 24)
    for i in range(mk): capsule(g, 222 + i * 8, 142 + i * 18, 340 - i * 4, 159 + i * 18, 9)
    if mk > 1: g.block(270, 140, 280, 142 + mk * 18, (52, 48, 60), cut=1); g.block(312, 140, 320, 142 + mk * 18, (52, 48, 60), cut=1)
    housing(g, [(222, 46), (250, 38), (330, 40), (346, 56), (346, 132), (330, 148), (232, 146)]); collar(g, 214, 94, 53, 18)
    grille(g, 244, 60, 332, 92); hull(g, [(248, 102), (328, 102), (334, 116), (326, 132), (248, 132)], TITAN, bevel=2.4); plate_fx(g, 248, 102, 334, 132); g.bolt(258, 117); g.bolt(324, 117)
    for a in (246, 318): g.block(a, 20, a + 9, 44, (52, 48, 60), cut=1)
    hull(g, [(236, 12), (338, 12), (338, 24), (236, 24)], (52, 48, 60), bevel=2.5); handle(g, 236, 338, 12, 24)
    grip(g, 'pulse', 372, 104); housing(g, [(334, 62), (420, 58), (452, 70), (450, 98), (420, 110), (334, 112)]); plate(g, 350, 68, 440, 96); port(g, 368, 77, mk)

def pulse_cannon(g, mk):
    x = {1: 60, 2: 24, 3: 10}[mk]
    pulse_stock(g, 440, 548, 70, 110, mk, 34); horn(g, x, 170, 86, 36, {1: 4, 2: 5, 3: 6}[mk], mk, bell=1.4)
    for i in range(mk): capsule(g, 182 + i * 10, 124 + i * 20, 356 - i * 12, 143 + i * 20, 13)
    if mk > 1: [g.block(a, 122, a + 14, 124 + mk * 20, (52, 48, 60), cut=1) for a in (222, 306)]
    grip(g, 'pulse', 366, 120, 1.05)
    housing(g, [(172, 50), (204, 38), (404, 40), (452, 60), (452, 110), (412, 128), (182, 128)]); collar(g, 158, 86, 46, 22)
    capsule(g, 196, 58, 312, 104, 14); hull(g, [(194, 50), (316, 50), (316, 60), (194, 60)], (50, 46, 62), bevel=2); hull(g, [(194, 102), (316, 102), (316, 112), (194, 112)], (50, 46, 62), bevel=2)
    plate(g, 330, 60, 432, 106); port(g, 352, 77, mk)
    if mk > 1: pulse_scope(g, 318, 422, 38, mk)
    else: irons(g, 220, 400, 41, TITAN)


PEERS = {'mag': {'pistol': 'gauss_pistol', 'smg': 'gauss_smg', 'rifle': 'gauss_rifle', 'shotgun': 'gauss_shotgun', 'sniper': 'gauss_sniper', 'heavy': 'gauss_lmg', 'minigun': 'gauss_lmg', 'cannon': 'gauss_lmg'},
         'pulse': {'pistol': 'laser_pistol', 'smg': 'laser_smg', 'rifle': 'laser_rifle', 'shotgun': 'laser_shotgun', 'sniper': 'laser_sniper', 'heavy': 'laser_lmg', 'minigun': 'laser_lmg', 'cannon': 'laser_lmg'}}
CL = ('pistol', 'smg', 'rifle', 'shotgun', 'sniper', 'heavy', 'minigun', 'cannon')

def peer(fam, c): return ('ballistic_smg', 'ballistic_smg_mask') if c == 'smg' else (PEERS[fam][c], PEERS[fam][c] + '_mask')

def sheet(path, classes):
    cw, ch = 570, 236; cols = 9; S = Image.new('RGBA', (cw * cols, 24 + ch * len(classes)), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
    for c, t in enumerate(('VANILLA GAUSS', 'VANILLA LASER', 'DIVISION MK3', 'MAG MK1', 'MAG MK2', 'MAG MK3', 'PULSE MK1', 'PULSE MK2', 'PULSE MK3')): d.text((c * cw + 8, 6), t, fill='white')
    for r, k in enumerate(classes):
        ps = [V / f'{peer(f, k)[0]}.png' for f in ('mag', 'pulse')] + [H / f'icons/xo_division_{k}_mk3.png'] + [H / f'icons/xo_{f}_{k}_mk{m}.png' for f in ('mag', 'pulse') for m in (1, 2, 3)]
        for c, p in enumerate(ps):
            if not p.exists(): continue
            S.alpha_composite(Image.open(p).convert('RGBA'), (c * cw + 5, 24 + r * ch)); mk = p.with_name(p.stem + '_mask.png')
            if mk.exists(): S.alpha_composite(Image.open(mk).convert('RGBA'), (c * cw + cw - 105, 24 + r * ch + 206))
            d.text((c * cw + 8, 24 + r * ch + 218), p.stem, fill=(205, 205, 205))
    S.convert('RGB').save(path)

def build(job):
    import gunkit, zlib
    f, c, k = job; i = f'xo_{f}_{c}_mk{k}'; gunkit.RNG = np.random.default_rng(zlib.crc32(i.encode()))      # same gun, same scratches on every run
    g = Gun((560, 224)); globals()[f'{f}_{c}'](g, k)
    if c == 'rifle': g.im.crop(g.im.getchannel('A').getbbox()).save(H / f'refs/{i}_x3.png')                  # design reference for the modeller
    finish(i, g.array(), *peer(f, c), target=None)

if __name__ == '__main__':
    from multiprocessing import Pool
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ap.add_argument('--family'); ap.add_argument('--jobs', type=int, default=6); ns = ap.parse_args()
    every = [(f, c, k) for f in ('mag', 'pulse') for c in CL for k in (1, 2, 3)]; done = [f'xo_{f}_{c}_mk{k}' for f, c, k in every]
    todo = [j for j in every if (not ns.only or j[1] in ns.only.split(',')) and (not ns.family or j[0] == ns.family)]
    if todo:
        with Pool(min(ns.jobs, len(todo))) as p: p.map(build, todo, chunksize=1)
    sheet(H / 'renders/mag_pulse_vs_vanilla.png', CL)
    if ns.install:
        t = ROOT / ns.install / 'texture/groundcombat/ui/item/weapon'
        for i in done:
            for s in ('', '_mask'): shutil.copy2(H / f'icons/{i}{s}.png', t / f'{i}{s}.png')
        print('installed', len(done), '->', t)
