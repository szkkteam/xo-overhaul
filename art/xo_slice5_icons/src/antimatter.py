"""AntiMatter (MK1-4), the aliens' Dark guns and Plasma MK3, drawn with the kit of art/xo_weapons_division/src. Sources only.

  python art/xo_slice5_icons/src/antimatter.py [--only rifle,heavy] [--family antimatter|dark|plasma] [--light ghost|rose|sulphur]

AntiMatter = a black sphere that gives no light, held by bone-coloured ceramic jaws in a lead cage, far in front of the grip; a thick lead shield stands
between it and the shooter. The only light is a thin cold line on the edge of the sphere: one arc per mark, MK4 = closed ring.
MK1 improvised: bare tube, loose cables, wire stock, steel jaws, iron sights · MK2 closed shroud, optic, first ceramic · MK3 ceramic plates on barrel, muzzle and stock, six jaws · MK4 "Ancient": sealed ceramic shell, no cell, no cables.
Dark = vanilla alien fusion shapes: black shell, bone frame, the same sphere and light.  Plasma MK3 = vanilla plasma with green enamel, a second cell, three lit windows.
"""
import argparse, sys, zlib
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path(__file__).resolve().parents[1]; ROOT = OUT.parents[1]; sys.path.insert(0, str(ROOT / 'art/xo_weapons_division/src'))
import finish_icons as FI
import gunkit
from gunkit import *
import mag_pulse as MP
from mag_pulse import CL, disc, hull, grooves, handle, tint, GRIP, BIPOD, bipod
from mag_pulse_extra import vanilla_gun
from rail_sonic import PEER
KIT = FI.H; FI.H = OUT                                   # from here on finish() writes to this folder's icons/ (the kit modules load their raw parts first)

CHAR, LEAD, BONE, SOOTY = (41, 40, 43), (88, 87, 90), (160, 151, 131), (27, 26, 29)
LITES = {'rose': (206, 92, 142), 'sulphur': (196, 204, 112), 'ghost': (178, 171, 216)}; LITE = LITES['ghost']; STEEL = (112, 110, 110)
GRIP_A = tint(GRIP, .60, (1.02, 1, 1)); MP.BIPODS['anti'] = tint(BIPOD, .70, (1.02, 1, 1))

def polar(x, y, r, a): return (x + r * np.cos(a), y + r * np.sin(a))
def ring_pts(x, y, r0, r1, a0, a1, n=28): t = np.linspace(a0, a1, n); return [polar(x, y, r1, a) for a in t] + [polar(x, y, r0, a) for a in t[::-1]]

def sphere(g, x, y, r, arcs, power=1.0):
    """Black sphere: no highlight of its own, only a thin lit edge on the given arcs [(a0, a1)] and a faint spill on what surrounds it."""
    R = r * 2.3; X, Y = g.xy(x - R, y - R); n = round(2 * R * K); yy, xx = np.mgrid[:n, :n]; dx, dy = (xx + .5) / K - R, (yy + .5) / K - R; d = np.hypot(dx, dy); a = np.arctan2(dy, dx)
    on = np.zeros(d.shape)
    for a0, a1 in arcs: w = (a1 - a0) / 2; c = (a0 + a1) / 2; q = np.abs((a - c + np.pi) % (2 * np.pi) - np.pi); on = np.maximum(on, np.clip((w - q) / .10, 0, 1) if a1 - a0 < 6.2 else 1)
    im = np.asarray(g.im.crop((X, Y, X + n, Y + n))).astype(float).copy(); c = im[..., :3]; col = np.array(LITE, float); s = im[..., 3:] / 255
    ins = np.clip((r - d) * K + .5, 0, 1)[..., None]; c[:] = c * (1 - ins) + ins * np.array([5, 5, 7]); t = gf(on, r * .10 * K)
    sp = np.exp(-np.clip(d - r, 0, 99) / (r * .30)) * (d >= r) * t * .55 * power; c += sp[..., None] * col * s                        # spill
    lim = np.exp(-((d - (r - .9)) / .85) ** 2) * on; inner = np.exp(-np.clip(r - d, 0, 99) / (r * .16)) * (d < r) * t * .42; c += inner[..., None] * col
    c[:] = c * (1 - np.clip(lim * power, 0, 1)[..., None]) + np.clip(lim * power, 0, 1)[..., None] * (col * .62 + 255 * .38)
    im[..., :3] = np.clip(c, 0, 255); im[..., 3] = np.maximum(im[..., 3], ins[..., 0] * 255); g.im.paste(Image.fromarray(im.astype(np.uint8), 'RGBA'), (X, Y))

ARCS = {1: [(-2.75, -1.75)], 2: [(-2.75, -1.75), (.39, 1.39)], 3: [(-2.62, -1.66), (-.52, .44), (1.57, 2.53)], 4: [(-3.2, 3.2)]}
def core(g, x, y, r, mk):
    """The containment: lead octagon, sunk ring, sphere, ceramic jaws that touch it."""
    o = lambda q, n=8: [polar(x, y, q, v) for v in np.arange(n) * 2 * np.pi / n + np.pi / n]
    if mk == 4:                                          # sealed: one ceramic shell, the ring shows through a machined gap
        g.shape(o(r * 2.02), LEAD, bevel=3.2, mottle=.05); disc(g, x, y, r * 1.72, CHAR, bevel=3, mottle=.03); disc(g, x, y, r * 1.30, SOOTY, bevel=2, ao=0); sphere(g, x, y, r, ARCS[4], .8)
        c, q = np.cos(.30), np.sin(.30); f = lambda u, v: (x + r * (u * c + v * q), y + r * (v * c - u * q))      # two ceramic lids, a leaning slit between them
        t = np.linspace(-1, 1, 15); lens = lambda k: [f(k * .34 * (1 - v * v), v * 1.16) for v in t]
        for s in (-1, 1):
            g.shape([f(s * 1.50 * np.cos(v), 1.50 * np.sin(v)) for v in np.linspace(-1.42, 1.42, 24)] + lens(s)[::-1], BONE, bevel=2.6, mottle=.05, light=.96 if s < 0 else .84)
            g.recess([f(s * q1 * np.cos(v), q1 * np.sin(v)) for q1, V in ((1.26, np.linspace(-.8, .8, 12)), (1.10, np.linspace(.8, -.8, 12))) for v in V], mul=.60); [g.bolt(*f(s * 1.30 * np.cos(v), 1.30 * np.sin(v)), max(1.2, r * .06), (120, 116, 106)) for v in (-1.08, 1.08)]
            L = lens(s); g.light(0, 0, 0, 0, col=LITE, halo=1.6, power=.75, pts=L[2:-2] + [(px - s * .9 * c, py + s * .9 * q) for px, py in L[2:-2][::-1]])
        return
    g.shape(o(r * 2.0), LEAD, bevel=3, mottle=.05); g.shape(o(r * 1.62), CHAR, bevel=2, mottle=.03); disc(g, x, y, r * 1.36, SOOTY, bevel=2, ao=0)
    for v in np.arange(8) * np.pi / 4 + np.pi / 8: g.bolt(*polar(x, y, r * 1.80, v), max(1.5, r * .085), (120, 118, 116))
    sphere(g, x, y, r, ARCS[mk]); n = {1: 4, 2: 4, 3: 6}[mk]; off = {1: 0, 2: 0, 3: np.pi / 6}[mk]
    for i in range(n):                                   # jaws
        v = off + i * 2 * np.pi / n; w0, w1 = .15, .27; f = lambda q, s: (x + q * r * np.cos(v) - s * r * np.sin(v), y + q * r * np.sin(v) + s * r * np.cos(v))
        g.shape([f(.86, -w0), f(1.16, -w1), f(1.76, -w1), f(1.76, w1), f(1.16, w1), f(.86, w0)], BONE if mk > 1 else STEEL, bevel=1.7, mottle=.05); g.recess([f(1.26, -w1 * .45), f(1.62, -w1 * .45), f(1.62, w1 * .45), f(1.26, w1 * .45)], mul=.60)

def shield(g, x, y0, y1, w=13, lean=7):
    """Lead plate between the core and the shooter's face."""
    P = [(x + lean, y0), (x + lean + w, y0 + 3), (x + w, y1 - 3), (x, y1)]; g.shape(P, LEAD, bevel=2.8, mottle=.06); f = lambda a, t: (x + lean * (1 - t) + w * a, y0 + (y1 - y0) * t)
    g.recess([f(.12, .03), f(.34, .03), f(.34, .97), f(.12, .97)], mul=1.32, up=True)
    for t in (.08, .30, .70, .92): g.bolt(*f(.68, t), 1.9, (124, 122, 120))

def yoke(g, x0, x1, y, h):
    """Solid bridge from the cage through the shield into the receiver."""
    g.block(x0, y - h, x1, y + h, CHAR, cut=2); g.recess(box_pts(x0, y - h * .62, x1, y - h * .20), mul=1.5, up=True); g.recess(box_pts(x0, y + h * .25, x1, y + h * .62), mul=.55)

def casing(g, x0, x1, y0, y1, collars, mk, w=11):
    """Closed barrel casing: nothing glows, ceramic collars, deep black bore."""
    h = y1 - y0; m = (y0 + y1) / 2
    g.shape([(x0 + 26, y0), (x1, y0), (x1, y1), (x0 + 26, y1), (x0 + 16, y1 - 4), (x0 + 16, y0 + 4)], CHAR, bevel=3.2, mottle=.03)
    g.recess([(x0 + 36, y0 + h * .16), (x1, y0 + h * .16), (x1, y0 + h * .36), (x0 + 36, y0 + h * .36)], mul=1.55, up=True); g.recess([(x0 + 36, y0 + h * .56), (x1, y0 + h * .56), (x1, y0 + h * .80), (x0 + 36, y0 + h * .80)], mul=.55)
    if mk < 4:                                           # muzzle block, bitten open in front
        P = [(x0, y0 - 1), (x0 + 24, y0 - 5), (x0 + 30, y0), (x0 + 30, y1), (x0 + 24, y1 + 5), (x0, y1 + 1), (x0, m + h * .20), (x0 + 13, m + h * .11), (x0 + 13, m - h * .11), (x0, m - h * .20)]
        g.shape(P, LEAD, bevel=2.6, mottle=.05); g.flat([(x0 + 1, m - h * .18), (x0 + 14, m - h * .10), (x0 + 14, m + h * .10), (x0 + 1, m + h * .18)], (4, 4, 6), grow=True); g.recess(box_pts(x0 + 18, y0 - 2, x0 + 21, y1 + 2), mul=.5, line=0); g.dot(x0 + 25.5, y0 + 5, 1.2); g.dot(x0 + 25.5, y1 - 5, 1.2)
    else:                                                # two long ceramic fangs around the bore
        g.flat([(x0 + 4, m - h * .16), (x0 + 48, m - h * .16), (x0 + 48, m + h * .16), (x0 + 4, m + h * .16)], (4, 4, 6), grow=True)
        for s in (-1, 1): g.shape([(x0 - 6, m + s * h * .14), (x0 + 6, m + s * h * .40), (x0 + 30, m + s * (h * .5 + 5)), (x0 + 58, m + s * (h * .5 + 5)), (x0 + 66, m + s * h * .5), (x0 + 48, m + s * h * .16)], BONE, bevel=2.8, mottle=.04, light=1 if s < 0 else .86); g.recess([(x0 + 18, m + s * h * .32), (x0 + 50, m + s * h * .40), (x0 + 48, m + s * h * .26), (x0 + 14, m + s * h * .22)], mul=.62)
    for x in collars:
        g.shape(oct_pts(x, y0 - 5, x + w, y1 + 5, 2.5), BONE, bevel=2.2, mottle=.05); g.recess(box_pts(x + w * .36, y0 - 4, x + w * .64, y1 + 4), mul=.62, line=.6); g.dot(x + w / 2, y0 + h * .10, 1); g.dot(x + w / 2, y1 - h * .10, 1)

def ribs(g, x0, x1, y0, y1, n):                          # MK4 spine: overlapping ceramic plates instead of collars
    p = (x1 - x0) / n
    for i in range(n): a = x0 + i * p; g.shape([(a + 3, y0), (a + p + 5, y0), (a + p + 1, y1), (a - 1, y1)], BONE, bevel=2.2, mottle=.04, light=.92 + .03 * (i % 2)); g.dot(a + p * .5 + 2, (y0 + y1) / 2, 1)

def recv(g, x0, x1, y0, y1, mk):
    h = y1 - y0; Y = lambda k: y0 + h * k; P = [(x0, y0 + 2), (x0 + 8, y0), (x1 - 26, y0), (x1, Y(.34)), (x1, Y(.80)), (x1 - 10, y1), (x0, y1)]
    g.shape(P, CHAR, bevel=3, mottle=.03); g.recess([(x0 + 6, Y(.06)), (x1 - 28, Y(.06)), (x1 - 16, Y(.20)), (x0 + 6, Y(.20))], P, mul=1.55, up=True)
    C = [(x0 + 10, Y(.30)), (x1 - 24, Y(.30)), (x1 - 12, Y(.46)), (x1 - 12, Y(.66)), (x0 + 10, Y(.66))]; g.shape(C, BONE if mk == 4 else LEAD, bevel=2, mottle=.05, light={4: .94, 1: .66}.get(mk, .86))
    g.recess([(x0 + 18, Y(.38)), (x0 + 18 + (x1 - x0) * .36, Y(.38)), (x0 + 18 + (x1 - x0) * .36, Y(.58)), (x0 + 18, Y(.58))], C, mul=.50); [g.dot(x, Y(k), 1.2) for x, k in ((x1 - 28, .37), (x1 - 18, .60))]
    for i in range(4): g.slot(x0 + 14 + i * 8, Y(.78), x0 + 18.5 + i * 8, Y(.92), slant=2)
    g.mark(x1 - 44, Y(.80), (4, 2, 6), col=(120, 116, 106))

def stock(g, x0, x1, y0, y1, mk, drop=32):
    """Braced frame, thick pad. MK4 closed ceramic."""
    b = y1 + drop
    if mk < 4:
        P = [(x0, y0 + 3), (x0 + 14, y0), (x1 - 10, y0), (x1 - 10, b), (x1 - 34, b), (x0 + 28, y1), (x0, y1)]; g.shape(P, CHAR, bevel=3, mottle=.03, holes=[[(x0 + 40, y0 + 17), (x1 - 34, y0 + 17), (x1 - 34, b - 12), (x0 + 46, y1 - 5)]])
        g.recess([(x0 + 10, y0 + 4), (x1 - 16, y0 + 4), (x1 - 16, y0 + 9), (x0 + 10, y0 + 9)], P, mul=1.5, up=True); g.cyl(x0 + 34, y0 + 20, x1 - 24, y0 + 27, LEAD)
    else:
        P = [(x0, y0 + 3), (x0 + 14, y0 - 2), (x1 - 10, y0 - 2), (x1 - 10, b), (x1 - 36, b), (x0 + 26, y1 + 2), (x0, y1)]; g.shape(P, CHAR, bevel=3, mottle=.03); Q = [(x0 + 22, y0 + 6), (x1 - 18, y0 + 6), (x1 - 18, b - 8), (x1 - 36, b - 8), (x0 + 34, y1 - 6)]; g.shape(Q, BONE, bevel=2.4, mottle=.04, light=.92); [g.recess([(x1 - 62 + i * 12, y0 + 14), (x1 - 56 + i * 12, y0 + 14), (x1 - 56 + i * 12, y1 + 2 + i * 6), (x1 - 62 + i * 12, y1 - 4 + i * 6)], Q, mul=.5) for i in range(3)]
    g.shape([(x1 - 12, y0 - 5), (x1 - 3, y0 - 2), (x1, y0 + 5), (x1, b - 2), (x1 - 6, b + 4), (x1 - 12, b + 4)], SOOTY, bevel=2.4); grooves(g, x1 - 9, y0 + 4, x1 - 2, b - 3, 5.5)

CAB = (66, 63, 64)
def bare(g, mz, cx, r, y0, y1, y):
    """MK1 barrel: an open tube, a feed pipe and loose cables held by three pipe clamps."""
    h = y1 - y0; t = h * .24; xe = cx - r; n = 3; X = [mz + 34 + i * (xe - mz - 62) / (n - 1) for i in range(n)]
    g.cyl(mz + 8, y - t, xe, y + t, STEEL, cut=1.5); g.cyl(X[0], y + t + h * .12, xe, y + t + h * .28, LEAD, cut=1.5)
    g.shape([(mz, y - h * .40), (mz + 12, y - h * .40), (mz + 17, y - t), (mz + 17, y + t), (mz + 12, y + h * .40), (mz, y + h * .40), (mz, y + h * .16), (mz + 8, y + h * .10), (mz + 8, y - h * .10), (mz, y - h * .16)], LEAD, bevel=2.2, mottle=.05); g.flat([(mz + 1, y - h * .14), (mz + 9, y - h * .09), (mz + 9, y + h * .09), (mz + 1, y + h * .14)], (4, 4, 6), grow=True)
    top, up, w = y - t - h * .16, h * .34, max(1.9, h * .055)
    for a, b, q in ((X[0], X[1], 1), (X[1], X[2], .62), (X[2], cx - r * .5, 1.15)): cable(g, [(a + 6, top + 2), (a + (b - a) * .30, top - up * q), (a + (b - a) * .72, top - up * q * .8), (b + 5, top + 2 if b < xe else y - r * 1.5)], w, CAB)
    for a, b, q in ((X[0], X[1], .5), (X[1], X[2], .9)): cable(g, [(a + 6, y + t + h * .22), (a + (b - a) * .4, y + t + h * .30 + up * q), (b + 5, y + t + h * .22)], w * .8, (84, 72, 62))
    for x in X: g.shape(oct_pts(x, top - 2, x + 11, y + t + h * .34, 2), CHAR, bevel=2, mottle=.04, light=1.35); g.bolt(x + 5.5, top + 3, 1.7, (150, 147, 144)); g.bolt(x + 5.5, y + t + h * .20, 1.7, (150, 147, 144))

def plated(g, mz, xe, y0, y1, n):
    """MK3: ceramic over the closed shroud: back plates, a side strake and jaws on the muzzle; no fangs yet."""
    h = y1 - y0; m = (y0 + y1) / 2; ribs(g, mz + 58, xe, y0 - h * .20, y0 + h * .20, n)
    g.shape([(mz + 62, y1 - h * .20), (xe - 4, y1 - h * .20), (xe - 4, y1 + h * .12), (mz + 84, y1 + h * .12)], BONE, bevel=2.4, mottle=.05, light=.86); [g.slot(mz + 92 + i * 14, y1 - h * .10, mz + 101 + i * 14, y1 + h * .02, slant=2) for i in range(4)]
    for k in (-1, 1): g.shape([(mz - 3, m + k * h * .20), (mz + 5, m + k * (h * .5 + 2)), (mz + 24, m + k * (h * .5 + 7)), (mz + 46, m + k * (h * .5 + 5)), (mz + 50, m + k * h * .30), (mz + 14, m + k * h * .18)], BONE, bevel=2.6, mottle=.04, light=1 if k < 0 else .86); g.bolt(mz + 30, m + k * h * .42, 1.8, (112, 108, 100))

def front(g, mk, mz, cx, r, y0, y1, w=11, n=5):
    """Barrel of MK1-3: the three silhouettes."""
    y = (y0 + y1) / 2; xe = cx - r - 6
    if mk == 1: bare(g, mz, cx, r, y0, y1, y); return
    casing(g, mz, xe, y0, y1, (mz + 74, xe - 34) if mk == 2 else (), mk, w)
    if mk == 2: h = y1 - y0; g.cyl(mz + 40, y1 + 3, cx - r - 4, y1 + 3 + h * .20, LEAD, cut=1.5); [g.block(x, y1 - 3, x + 9, y1 + 6 + h * .20, CHAR, cut=1.5) for x in (mz + 56, xe - 58)]
    else: plated(g, mz, xe, y0, y1, n)

def feed(g, mk, cx, r, y, x1):                           # cables from the cage over the shield
    a = y - r * 1.4
    cable(g, [(cx + r, a), (cx + r + 12, a - r * .9), (x1 - 14, a - r * .9), (x1, a + 2)], max(2, r * .125), CAB if mk == 1 else (50, 48, 50))
    if mk == 1: cable(g, [(cx + r * 1.2, a + 5), (cx + r + 18, a - r * .45), (x1 - 24, a - r * .5), (x1 - 8, a + 4)], max(1.8, r * .10), (84, 72, 62))

def stock_wire(g, x0, x1, y0, y1, drop):                 # MK1: two rods and a plate, tape on the upper rod
    b = y1 + drop; h = y1 - y0
    g.cyl(x0 - 6, y0 + 4, x1 - 6, y0 + 11, STEEL); P = [(x0, y1 - 8), (x1 - 8, b - 14), (x1 - 8, b - 7), (x0, y1 - 1)]; g.shape(P, STEEL, bevel=2, mottle=.03); g.shape([(x0 + (x1 - x0) * .62, y0 + 9), (x0 + (x1 - x0) * .62 + 6, y0 + 9), (x0 + (x1 - x0) * .62 + 6, y1 + drop * .56), (x0 + (x1 - x0) * .62, y1 + drop * .52)], LEAD, bevel=1.4)
    for i in range(4): x = x0 + (x1 - x0) * .22 + i * 9; g.shape([(x + 1, y0 + 2.5), (x + 9, y0 + 2.5), (x + 8, y0 + 12.5), (x, y0 + 12.5)], (52, 49, 47), bevel=1.2, mottle=.05)
    g.shape([(x1 - 11, y0 - 3), (x1 - 2, y0 - 1), (x1, y0 + 5), (x1, b - 3), (x1 - 5, b + 2), (x1 - 11, b + 2)], SOOTY, bevel=2.2); grooves(g, x1 - 8, y0 + 5, x1 - 2, b - 5, 6)

def stock3(g, mk, x0, x1, y0, y1, drop):
    if mk == 1: stock_wire(g, x0, x1, y0, y1, drop); return
    stock(g, x0, x1, y0, y1, mk, drop)
    if mk == 3: b = y1 + drop; g.shape([(x0 + 16, y0 - 3), (x1 - 14, y0 - 3), (x1 - 14, b - 4), (x1 - 31, b - 8), (x1 - 31, y0 + 14), (x0 + 24, y0 + 14)], BONE, bevel=2.4, mottle=.04, light=.92); g.dot(x0 + 28, y0 + 5.5, 1.2); g.dot(x1 - 22, b - 14, 1.2); [g.recess(box_pts(x1 - 27, y0 + 20 + i * 8, x1 - 18, y0 + 24 + i * 8), mul=.55) for i in range(3)]

def drum(g, x, y, r, mk):
    """Minigun cell: lead drum with a ceramic cross-bar, lit notches = mark."""
    B = BONE if mk != 1 else STEEL; o = lambda q: [polar(x, y, q, v) for v in np.arange(12) * np.pi / 6 + np.pi / 12]; g.shape(o(r), LEAD, bevel=3, mottle=.05); disc(g, x, y, r * .76, CHAR, bevel=2)
    for v in np.arange(6) * np.pi / 3: g.bolt(*polar(x, y, r * .87, v), max(1.4, r * .05), (124, 122, 120))
    g.shape(oct_pts(x - r * .98, y - r * .20, x - r * .52, y + r * .20, 2), B, bevel=2, mottle=.05); g.shape(oct_pts(x + r * .52, y - r * .20, x + r * .98, y + r * .20, 2), B, bevel=2, mottle=.05); g.slot(x - r * .42, y - r * .42, x + r * .42, y + r * .42)
    for i in range(mk): Y = y + (i - (mk - 1) / 2) * r * .26; g.light(x - r * .28, Y - r * .045, x + r * .28, Y + r * .045, col=LITE, halo=1.5, power=.7)

def seal(g, cx, r, y, w): g.shape([(cx - w * .9, y + r * 1.58), (cx + w, y + r * 1.58), (cx + w * .76, y + r * 2.14), (cx - w * .56, y + r * 2.14)], BONE, bevel=2.4, mottle=.04, light=.88)      # MK4: the plate where the cell was

def cell(g, x0, y0, x1, y1, mk):
    """Plug-in cell under the core: lead canister, ceramic neck and foot, one lit notch per mark."""
    w, h = x1 - x0, y1 - y0; B = BONE if mk > 1 else STEEL; g.shape(oct_pts(x0 + w * .12, y0, x1 - w * .12, y0 + h * .22, 2), B, bevel=1.8, mottle=.05); P = oct_pts(x0, y0 + h * .16, x1, y1, 4); g.shape(P, LEAD, bevel=2.8, mottle=.06)
    g.recess(box_pts(x0 + w * .16, y0 + h * .28, x0 + w * .60, y0 + h * .80), P, mul=.42); e = min(4.0, h * .055)
    for i in range(mk): Y = y0 + h * (.36 + i * .145); g.light(x0 + w * .24, Y, x0 + w * .52, Y + e, col=LITE, halo=1.5, power=.7)
    g.recess(box_pts(x1 - w * .26, y0 + h * .24, x1 - w * .12, y1 - 6), P, mul=1.3, up=True); g.shape(oct_pts(x0 - 3, y1 - 7, x1 + 3, y1 + 3, 2), B, bevel=1.8, mottle=.05, light=.9)

def grip(g, x, y, s=1.0):
    g.paste(GRIP_A, (x, y, x + 82 * s, y + 63 * s)); f = lambda P: [(x + a * s, y + b * s) for a, b in P]; g.recess(f([(44, 20), (62, 20), (75, 50), (55, 55)]), mul=1.4, tint=(1.03, 1, .98), up=True)
    for i in range(5): t = 26 + i * 6; g.recess(f([(45.5 + i * 2.1, t), (62 + i * 2.5, t - 1), (62.6 + i * 2.5, t + .7), (46 + i * 2.1, t + 1.7)]), mul=.5, line=0)

def optic(g, x0, x1, y, mk):
    g.block(x0 + 14, y - 6, x1 - 14, y + 3, SOOTY, cut=1); P = [(x0, y - 22), (x1 - 14, y - 22), (x1, y - 14), (x1, y - 5), (x0, y - 5)]; g.shape(P, CHAR if mk < 4 else BONE, bevel=2.2, mottle=.03)
    g.recess([(x0 + 10, y - 18), (x1 - 18, y - 18), (x1 - 10, y - 13), (x0 + 10, y - 13)], P, mul=.55); g.shape([(x0 - 4, y - 24), (x0 + 4, y - 24), (x0 + 4, y - 3), (x0 - 4, y - 3)], LEAD, bevel=1.4); g.dot(x1 - 9, y - 9, 1)

def irons(g, a, b, y): g.shape([(a, y), (a + 4, y - 13), (a + 11, y - 13), (a + 11, y)], LEAD, bevel=1); g.shape([(b, y), (b, y - 12), (b + 11, y - 12), (b + 16, y)], LEAD, bevel=1)

def antimatter_rifle(g, mk):
    mz = {1: 62, 2: 26, 3: 10, 4: 8}[mk]; y = 90; cx = 296; r = {1: 20, 2: 22, 3: 23.5, 4: 25}[mk]
    if mk == 4: stock(g, 430, 546, 72, 104, mk); casing(g, mz, cx - r - 6, 70, 110, (), mk); ribs(g, 88, 250, 62, 77, 6); g.shape([(96, 108), (252, 108), (252, 122), (116, 122)], CHAR, bevel=2.4, mottle=.03)
    else:
        stock3(g, mk, 430, 546, 72, 104, 32); front(g, mk, mz, cx, r, 70, 110); feed(g, mk, cx, r, y, 380)
        cell(g, cx - 21, y + r * 1.72, cx + 21, y + r * 1.72 + {1: 44, 2: 52, 3: 54}[mk], mk)
    yoke(g, cx + r, 356, y, 21); recv(g, 344, 442, 60, 118, mk); grip(g, 360, 114); core(g, cx, y, r, mk); shield(g, 342, 34, 132)
    if mk == 4: g.shape([(cx - 40, y + r * 1.58), (cx + 44, y + r * 1.58), (cx + 34, y + r * 2.16), (cx - 24, y + r * 2.16)], BONE, bevel=2.4, mottle=.04, light=.88)
    irons(g, 372, 414, 60) if mk == 1 else optic(g, 362, 440, 60, mk)

def antimatter_heavy(g, mk):
    mz = {1: 48, 2: 14, 3: 4, 4: 4}[mk]; y = 92; cx = 286; r = {1: 26, 2: 28.5, 3: 30, 4: 31.5}[mk]
    if mk == 4: stock(g, 440, 548, 70, 108, mk, 34); casing(g, mz, cx - r - 8, 64, 120, (), mk, 14); bipod(g, 'anti', 70, 124, 1.06); ribs(g, 82, 232, 54, 73, 5); g.shape([(96, 118), (236, 118), (236, 134), (118, 134)], CHAR, bevel=2.6, mottle=.03)
    else:
        stock3(g, mk, 440, 548, 70, 108, 34); front(g, mk, mz, cx, r, 64, 120, 14); bipod(g, 'anti', 78, {1: 116, 2: 128, 3: 126}[mk], 1.06); feed(g, mk, cx, r, y, 388)
        cell(g, cx - 30, y + r * 1.66, cx + 30, min(214, y + r * 1.66 + {1: 60, 2: 68, 3: 70}[mk]), mk)
    yoke(g, cx + r, 360, y, 27); recv(g, 344, 454, 54, 124, mk); grip(g, 364, 120); core(g, cx, y, r, mk); shield(g, 344, 26, 146, 15, 8)
    if mk == 4: g.shape([(cx - 50, y + r * 1.56), (cx + 54, y + r * 1.56), (cx + 40, y + r * 2.12), (cx - 30, y + r * 2.12)], BONE, bevel=2.4, mottle=.04, light=.88)
    for a in (cx - 116, cx - 58): g.block(a, 34, a + 9, 66, SOOTY, cut=1)
    g.shape([(cx - 126, 24), (cx - 40, 24), (cx - 36, 35), (cx - 126, 35)], SOOTY, bevel=2.4); handle(g, cx - 126, cx - 38, 24, 35); mk > 1 and optic(g, 372, 446, 54, mk)

def antimatter_pistol(g, mk):
    mz = {1: 96, 2: 72, 3: 56, 4: 50}[mk]; y = 80; cx = 206; r = {1: 14.5, 2: 16, 3: 17, 4: 18}[mk]
    if mk == 4: casing(g, mz, cx - r - 4, 64, 95, (), mk, 9); ribs(g, 118, 176, 58, 69, 3); g.shape([(124, 93), (180, 93), (180, 103), (136, 103)], CHAR, bevel=2)
    elif mk == 1:
        g.cyl(mz + 8, 73, cx - r, 87, STEEL, cut=1.5); g.shape([(mz, 67), (mz + 9, 67), (mz + 13, 73), (mz + 13, 87), (mz + 9, 93), (mz, 93), (mz, 85), (mz + 6, 82), (mz + 6, 78), (mz, 75)], LEAD, bevel=1.8, mottle=.05)
        cable(g, [(mz + 26, 68), (mz + 40, 54), (cx - 34, 54), (cx - 12, 62)], 2.2, CAB); cable(g, [(mz + 26, 92), (mz + 48, 103), (cx - 16, 100)], 1.9, (84, 72, 62)); [g.shape(oct_pts(x, 66, x + 9, 94, 1.6), CHAR, bevel=1.8, light=1.35) or g.bolt(x + 4.5, 70, 1.4, (150, 147, 144)) for x in (mz + 22, cx - 42)]; feed(g, mk, cx, r, y, 262)
    elif mk == 2: casing(g, mz, cx - r - 4, 64, 95, (mz + 56,), mk, 9); g.cyl(mz + 34, 97, cx - 18, 104, LEAD, cut=1.5); g.block(cx - 46, 92, cx - 38, 107, CHAR, cut=1.5); feed(g, mk, cx, r, y, 262)
    else: casing(g, mz, cx - r - 4, 64, 95, (), mk, 9); plated(g, mz, cx - r - 4, 64, 95, 3); feed(g, mk, cx, r, y, 262)
    grip(g, 234, 96, 1.30); yoke(g, cx + r, 250, y, 14); recv(g, 242, 322, 57, 103, mk); core(g, cx, y, r, mk); shield(g, 240, 40, 112, 10, 5)
    if mk < 4: g.shape([(300, 170), (342, 157), (347, 168), (304, 182)], LEAD, bevel=1.7, mottle=.05); [g.light(0, 0, 0, 0, col=LITE, halo=1.4, power=.7, pts=[(300 - i * 4, 158 - i * 9), (318 - i * 4, 152.4 - i * 9), (319 - i * 4, 155.6 - i * 9), (301 - i * 4, 161.2 - i * 9)]) for i in range(mk)]
    irons(g, 262, 298, 57) if mk < 2 else optic(g, 256, 316, 57, mk)


def antimatter_smg(g, mk):
    mz = {1: 74, 2: 44, 3: 32, 4: 26}[mk]; y = 82; cx = 196; r = {1: 17, 2: 18.5, 3: 20, 4: 21.5}[mk]
    if mk == 1: g.cyl(318, 66, 396, 72, STEEL); g.cyl(318, 100, 396, 106, STEEL)
    else: g.block(316, 62, 392, 80, CHAR, cut=2); g.cyl(316, 98, 392, 106, LEAD)
    if mk > 2: g.shape([(326, 58), (388, 58), (388, 76), (334, 76)], BONE, bevel=2.2, mottle=.04, light=.94)
    g.shape([(386, 56), (397, 56), (400, 62), (400, 126), (390, 130), (386, 124)], SOOTY, bevel=2.2); grooves(g, 389, 64, 398, 122, 5.5)
    if mk == 4: casing(g, mz, cx - r - 4, 64, 100, (), mk, 9); ribs(g, 98, 166, 57, 70, 4); g.shape([(106, 98), (170, 98), (170, 109), (120, 109)], CHAR, bevel=2); seal(g, cx, r, y, 32)
    else: front(g, mk, mz, cx, r, 64, 100, 9, 4); feed(g, mk, cx, r, y, 256); cell(g, cx - 17, y + r * 1.72, cx + 17, y + r * 1.72 + 42 + mk * 4, mk)
    grip(g, 246, 104, 1.05); recv(g, 234, 330, 56, 108, mk); yoke(g, cx + r, 244, y, 15); core(g, cx, y, r, mk); shield(g, 234, 36, 118, 11, 6); irons(g, 258, 304, 56) if mk == 1 else optic(g, 250, 318, 56, mk)

def antimatter_shotgun(g, mk):
    """Two short bores side by side: a wide mouth and a pump."""
    mz = {1: 74, 2: 40, 3: 24, 4: 20}[mk]; y = 90; cx = 292; r = {1: 22, 2: 24, 3: 25.5, 4: 27}[mk]
    if mk == 4: stock(g, 432, 546, 72, 106, mk, 34)
    else: stock3(g, mk, 432, 546, 72, 106, 34)
    for a, b in ((60, 88), (92, 120)):
        if mk == 4: casing(g, mz, cx - r - 6, a, b, (), mk)
        elif mk == 1: g.cyl(mz + 6, a + 5, cx - r, b - 4, STEEL, cut=1.5); g.shape([(mz, a + 1), (mz + 13, a + 1), (mz + 13, b - 1), (mz, b - 1), (mz, b - 8), (mz + 7, b - 10), (mz + 7, a + 10), (mz, a + 8)], LEAD, bevel=2, mottle=.05); g.flat([(mz + 1, a + 9), (mz + 8, a + 11), (mz + 8, b - 11), (mz + 1, b - 9)], (4, 4, 6), grow=True)
        else: casing(g, mz, cx - r - 6, a, b, (), mk)
    if mk == 1:
        for x in (112, 176, 236): g.shape(oct_pts(x, 56, x + 12, 124, 2.5), CHAR, bevel=2, mottle=.04, light=1.35); g.bolt(x + 6, 61, 1.8, (150, 147, 144)); g.bolt(x + 6, 90, 1.8, (150, 147, 144))
        cable(g, [(118, 58), (138, 42), (166, 44), (182, 58)], 2.6, CAB); cable(g, [(182, 58), (204, 38), (244, 40), (278, 56)], 2.6, CAB)
    if mk == 2: [g.shape(oct_pts(x, 55, x + 13, 125, 2.5), BONE, bevel=2.2, mottle=.05) or g.dot(x + 6.5, 90, 1.2) for x in (mz + 78, cx - r - 44)]
    if mk > 2:
        ribs(g, mz + 66, cx - r - 6, 50, 68, 5)
        if mk == 3: [g.shape([(mz - 3, 90 + k * 12), (mz + 4, 90 + k * 33), (mz + 26, 90 + k * 38), (mz + 52, 90 + k * 34), (mz + 52, 90 + k * 24), (mz + 16, 90 + k * 20)], BONE, bevel=2.6, mottle=.04, light=1 if k < 0 else .86) for k in (-1, 1)]
    g.shape([(128, 118), (228, 118), (236, 126), (228, 144), (140, 144), (128, 136)], SOOTY, bevel=2.8, mottle=.03); [g.shape(slant_pts(142 + i * 12, 123, 149 + i * 12, 141, 3), CHAR, bevel=1, light=1.2) for i in range(7)]
    if mk < 4: feed(g, mk, cx, r, y, 384); cell(g, cx - 34, y + r * 1.70, cx + 30, y + r * 1.70 + 40 + mk * 3, mk)
    else: seal(g, cx, r, y, 44)
    yoke(g, cx + r, 360, y, 23); recv(g, 348, 446, 58, 120, mk); grip(g, 364, 116); core(g, cx, y, r, mk); shield(g, 346, 32, 136); irons(g, 376, 418, 58) if mk == 1 else optic(g, 366, 444, 58, mk)

def scope(g, x0, x1, y, mk):
    B = BONE if mk > 2 else LEAD
    for a in (x0 + 52, x1 - 44): g.block(a, y - 12, a + 13, y + 5, SOOTY, cut=1)
    g.shape([(x0, y - 39), (x0 + 48, y - 39), (x0 + 58, y - 33), (x1 - 34, y - 33), (x1 - 26, y - 38), (x1, y - 38), (x1, y - 9), (x1 - 26, y - 9), (x1 - 34, y - 14), (x0 + 58, y - 14), (x0 + 48, y - 7), (x0, y - 7)], CHAR, bevel=2.8, mottle=.03)
    g.recess([(x0 + 8, y - 36), (x0 + 46, y - 36), (x0 + 52, y - 30), (x0 + 8, y - 30)], mul=1.6, up=True); g.recess(box_pts(x0 + 64, y - 21, x1 - 38, y - 16), mul=.55); g.shape(box_pts(x0 - 6, y - 41, x0 + 5, y - 5), B, bevel=1.8, mottle=.04); g.block((x0 + x1) / 2 - 8, y - 43, (x0 + x1) / 2 + 12, y - 31, SOOTY, cut=2)
    if mk > 2: g.shape(box_pts(x1 - 22, y - 40, x1 - 12, y - 7), B, bevel=1.8, mottle=.04)

def antimatter_sniper(g, mk):
    mz = {1: 26, 2: 6, 3: -6, 4: -5}[mk]; y = 96; cx = 304; r = {1: 18, 2: 19.5, 3: 21, 4: 22.5}[mk]
    if mk == 4: stock(g, 430, 544, 78, 108, mk, 32); casing(g, mz, cx - r - 6, 81, 111, (), mk); ribs(g, 76, 270, 74, 87, 8); g.shape([(110, 109), (264, 109), (264, 120), (128, 120)], CHAR, bevel=2.2)
    else: stock3(g, mk, 430, 544, 78, 108, 32); front(g, mk, mz, cx, r, 81, 111, 10, 8); feed(g, mk, cx, r, y, 372)
    hull(g, [(456, 66), (516, 66), (520, 78), (452, 78)], SOOTY, bevel=2.4); bipod(g, 'anti', 92, {1: 108, 2: 120, 3: 116, 4: 120}[mk])
    if mk < 4: cell(g, cx - 19, y + r * 1.72, cx + 19, y + r * 1.72 + 38 + mk * 4, mk)
    else: seal(g, cx, r, y, 36)
    yoke(g, cx + r, 356, y, 17); recv(g, 344, 440, 68, 122, mk); grip(g, 360, 118); core(g, cx, y, r, mk); shield(g, 342, 42, 132, 12, 6); scope(g, 268, 436, 70, mk)

def antimatter_minigun(g, mk):
    """Three bores turning in front of one core."""
    mz = {1: 44, 2: 14, 3: 0, 4: -2}[mk]; ys = (62, 92, 122); y = 92; cx = 264; r = {1: 29, 2: 31, 3: 33, 4: 34}[mk]; xe = cx - r - 10
    if mk == 4: stock(g, 442, 546, 74, 104, mk, 28)
    else: stock3(g, mk, 442, 546, 74, 104, 28)
    for q in ys:
        if mk == 1: g.cyl(mz + 6, q - 8, xe + 14, q + 8, STEEL, cut=1.5); g.shape(oct_pts(mz, q - 11, mz + 14, q + 11, 2), LEAD, bevel=2, mottle=.05); g.flat([(mz, q - 4), (mz + 6, q - 3), (mz + 6, q + 3), (mz, q + 4)], (4, 4, 6), grow=True)
        else: casing(g, mz, xe + 8, q - 12, q + 12, (), mk)
        if mk == 3: [g.shape([(mz - 3, q + k * 4), (mz + 4, q + k * 13), (mz + 40, q + k * 14.5), (mz + 44, q + k * 8), (mz + 12, q + k * 5)], BONE, bevel=2, mottle=.04, light=1 if k < 0 else .86) for k in (-1, 1)]
    X = {1: (92, 188), 2: (92, 188), 3: (), 4: ()}[mk]
    for x in X: g.shape(oct_pts(x, 42, x + 15, 142, 3), CHAR if mk == 1 else BONE, bevel=2.4, mottle=.05, light=1.35 if mk == 1 else 1); [g.bolt(x + 7.5, q, 2, (150, 147, 144) if mk == 1 else (112, 108, 100)) for q in (50, 77, 107, 134)]
    if mk > 2:
        ribs(g, 72, xe + 4, 38, 54, 6)
        for x in (78, 128, 178): g.shape([(x + 6, 52), (x + 20, 52), (x + 14, 134), (x, 134)], BONE, bevel=2.2, mottle=.05, light=.90); g.dot(x + 11, 77, 1.3); g.dot(x + 9, 107, 1.3)
    if mk == 1: cable(g, [(100, 44), (124, 26), (164, 28), (194, 44)], 2.8, CAB); cable(g, [(100, 140), (130, 156), (170, 154), (196, 140)], 2.4, (84, 72, 62))
    if mk < 4: feed(g, mk, cx, r, y, 384); drum(g, 330, 168, 40, mk)
    else: seal(g, cx, r, y, 52)
    yoke(g, cx + r, 356, y, 28); recv(g, 342, 456, 58, 124, mk); grip(g, 372, 120); core(g, cx, y, r, mk); shield(g, 340, 28, 142, 14, 7)
    for a in (cx - 110, cx - 48): g.block(a, 22, a + 10, 44 if a < 200 else 50, SOOTY, cut=1)
    g.shape([(cx - 120, 11), (cx - 26, 11), (cx - 22, 23), (cx - 120, 23)], SOOTY, bevel=2.4); handle(g, cx - 120, cx - 24, 11, 23); mk > 1 and optic(g, 370, 446, 58, mk)

def antimatter_cannon(g, mk):
    """The widest mouth of the family and the biggest core."""
    mz = {1: 40, 2: 14, 3: 2, 4: 0}[mk]; y = 90; cx = 282; r = {1: 31, 2: 33.5, 3: 35, 4: 36}[mk]
    if mk == 4: stock(g, 444, 548, 68, 110, mk, 36); casing(g, mz, cx - r - 8, 50, 130, (), mk); ribs(g, 84, 226, 36, 62, 5); g.shape([(98, 128), (232, 128), (232, 146), (122, 146)], CHAR, bevel=2.8, mottle=.03); seal(g, cx, r, y, 56)
    else: stock3(g, mk, 444, 548, 68, 110, 36); front(g, mk, mz, cx, r, 50, 130, 16, 5); feed(g, mk, cx, r, y, 392); cell(g, cx - 38, y + r * 1.62, cx + 38, min(216, y + r * 1.62 + 58 + mk * 4), mk)
    yoke(g, cx + r, 366, y, 33); recv(g, 350, 460, 48, 130, mk); grip(g, 374, 126, 1.05); core(g, cx, y, r, mk); shield(g, 350, 16, 156, 16, 8); irons(g, 384, 430, 48) if mk == 1 else optic(g, 378, 454, 48, mk)

# ------------------------------------------------------------------------------------------------------- Dark guns
def dark(c):
    """White shell -> black with a dull edge, grey frame -> bone, green light -> cold light on black."""
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; l = c.mean(2, keepdims=True) / 255; hi = c.max(2, keepdims=True) / 255; grn = np.clip((g - np.maximum(r, b) - 14) / 40, 0, 1)
    from scipy.ndimage import binary_fill_holes, maximum_filter; hole = binary_fill_holes(grn > .35) & (g > 150); hot = np.maximum(grn, gf(hole.astype(float), .5))[..., None]
    shell = gf(np.clip((l - .56) / .14, 0, 1)[..., 0], .8)[..., None]; near = gf(maximum_filter(shell[..., 0], 5), .8)[..., None]; frame = np.clip((l - .15) / .10, 0, 1) * (1 - np.maximum(shell, near));   # `near`: the soft edge of a plate is no frame
    body = 255 * (shell * (.085 + .22 * np.clip((l - .62) / .38, 0, 1) ** 2.4) * np.array([1.02, .99, 1.04]) + frame * np.clip(l * 1.25 + .06, 0, .60) * np.array([1.06, 1.0, .87]) + (1 - shell - frame) * l * .8)
    line = np.clip((hi - .70) / .3, 0, 1) * hot; lit = np.array(LITE) * hi * .34 * (1 - line) + 6 * line             # the wide bright light becomes a black slit with a lit rim
    return body * (1 - hot) + lit * hot

def claws(g, x, y, r, angs):                             # alien containment: grown hooks, no bolts
    disc(g, x, y, r * 1.62, (30, 29, 32), bevel=3, mottle=.02); disc(g, x, y, r * 1.26, (14, 14, 16), bevel=2, ao=0); sphere(g, x, y, r, ARCS[4], .9)
    for v in angs: f = lambda q, s: (x + q * r * np.cos(v) - s * r * np.sin(v), y + q * r * np.sin(v) + s * r * np.cos(v)); g.shape(smooth([f(.74, .10), f(1.10, -.22), f(1.72, -.30), f(1.90, .06), f(1.66, .34), f(1.16, .26)], 2), BONE, bevel=2, mottle=.03)

def thread(g, pts, h=1.5): g.light(0, 0, 0, 0, col=LITE, halo=1.8, power=.8, pts=[(x, y - h / 2) for x, y in pts] + [(x, y + h / 2) for x, y in pts[::-1]])
def dark_rifle(g=None): g = vanilla_gun('alien_fusion_rifle', dark); thread(g, [(84, 85.5), (250, 85.5), (272, 76)]); claws(g, 150, 84, 21, (-2.3, -.5, 1.2, 2.6)); return g
def dark_heavy(g=None): g = vanilla_gun('alien_fusion_lmg', dark); thread(g, [(56, 136), (276, 136)], 2); claws(g, 176, 137, 31, (-2.4, -.7, .8, 2.3)); return g
def dark_pistol(g=None): g = vanilla_gun('alien_fusion_pistol', dark); thread(g, [(92, 98), (142, 98), (160, 90)], 1.3); claws(g, 116, 98, 14, (-2.3, -.5, 1.2, 2.6)); return g

# ----------------------------------------------------------------------------------------------------- Plasma MK3
ENAM, PALE, NIGHT, GLOW = (35, 62, 50), (146, 149, 148), (44, 46, 46), (150, 255, 186)
def pl3(c):
    """Silver plates lighter and cleaner, lights and red trigger stay."""
    l = c.mean(2, keepdims=True); sat = c.max(2, keepdims=True) - c.min(2, keepdims=True); w = np.clip((l - 78) / 60, 0, 1) * np.clip(1 - (sat - 14) / 20, 0, 1); return c * (1 - .10 * w) + np.array([-1.5, 1, 0]) * w
def windows(g, x0, x1, y0, y1, n=3):                     # green enamel saddle, three lit cell windows = mark
    P = [(x0, y1), (x0 + 8, y0), (x1 - 12, y0), (x1, y1)]; g.shape(P, ENAM, bevel=2.2, mottle=.03); h = y1 - y0; g.recess([(x0 + 10, y0 + 1.6), (x1 - 14, y0 + 1.6), (x1 - 12, y0 + h * .28), (x0 + 9, y0 + h * .28)], P, mul=1.4, up=True, line=.6, inset=.6); m = (x0 + x1) / 2 - 2; p = min(19, (x1 - x0 - 34) / n)
    for i in range(n): x = m + (i - (n - 1) / 2) * p; g.slot(x - p * .36, y0 + h * .38, x + p * .36, y1 - h * .14); g.light(x - p * .28, y0 + h * .47, x + p * .28, y1 - h * .24, col=GLOW, halo=1.8, power=.8)
    g.dot(x0 + 11, y0 + h * .64, 1); g.dot(x1 - 13, y0 + h * .64, 1)
def shoe(g, x0, x1, y0, y1):                             # heavier muzzle with enamel band and bore plate
    h = y1 - y0; g.shape([(x0, y0 + h * .16), (x0 + 7, y0), (x1, y0), (x1 + 6, y0 + h * .5), (x1, y1), (x0 + 7, y1), (x0, y1 - h * .16)], PALE, bevel=2.6, mottle=.03); g.shape([(x1 - 15, y0 - 1.5), (x1 - 5, y0 - 1.5), (x1 + 1, y0 + h * .5), (x1 - 5, y1 + 1.5), (x1 - 15, y1 + 1.5), (x1 - 9, y0 + h * .5)], ENAM, bevel=1.5)
    for t in (.26, .46, .66): g.slot(x0 + 6, y0 + h * t, x0 + 15, y0 + h * (t + .10))
def cells(g, x0, x1, y0, y1, n):                         # second cell
    P = oct_pts(x0, y0, x1, y1, 4); g.shape(P, PALE, bevel=2.4, mottle=.03, light=.84); w = (x1 - x0 - 20) / n
    for a, b in ((x0 - 2, x0 + 7), (x1 - 7, x1 + 2)): g.shape(oct_pts(a, y0 - 1.5, b, y1 + 1.5, 2), ENAM, bevel=1.4)
    for i in range(n): g.slot(x0 + 10 + i * w + 1.2, y0 + 4, x0 + 10 + (i + 1) * w - 1.2, y1 - 4); g.light(x0 + 10 + i * w + 2.8, y0 + 6, x0 + 10 + (i + 1) * w - 2.8, y1 - 6, col=GLOW, halo=1.7, power=.8)
def sight(g, x0, x1, y):
    g.block(x0 + 16, y - 7, x1 - 16, y + 3, NIGHT, cut=1); P = [(x0, y - 20), (x0 + 6, y - 24), (x1 - 16, y - 24), (x1, y - 14), (x1, y - 6), (x0, y - 6)]; g.shape(P, PALE, bevel=2.2, mottle=.03); g.recess([(x0 + 14, y - 19), (x1 - 19, y - 19), (x1 - 10, y - 13), (x1 - 12, y - 10), (x0 + 14, y - 10)], P, mul=.36); g.shape(box_pts(x0 - 3, y - 25, x0 + 5, y - 4), ENAM, bevel=1.4)
def plasma_rifle(g=None):
    g = vanilla_gun('plasma_rifle', pl3); g.erase((272, 36, 300, 61)); shoe(g, 40, 84, 58, 112); windows(g, 108, 262, 48, 66); sight(g, 262, 340, 62); cells(g, 122, 200, 116, 138, 4); g.shape([(414, 72), (500, 72), (506, 82), (408, 82)], ENAM, bevel=2, mottle=.03); return g
def plasma_heavy(g=None):
    g = vanilla_gun('plasma_lmg', pl3); g.erase((300, 22, 364, 56)); shoe(g, 8, 50, 62, 112); windows(g, 70, 218, 40, 60); sight(g, 296, 384, 61); cells(g, 88, 190, 128, 154, 5); g.shape([(446, 66), (528, 66), (534, 76), (440, 76)], ENAM, bevel=2, mottle=.03); return g
def plasma_pistol(g=None):
    g = vanilla_gun('plasma_pistol', pl3); shoe(g, 52, 88, 58, 102); windows(g, 104, 212, 49, 65); cells(g, 84, 124, 107, 124, 2); return g

def plasma_shotgun(g=None):
    g = vanilla_gun('plasma_shotgun', pl3); g.erase((300, 32, 358, 60)); shoe(g, 22, 64, 62, 112); windows(g, 104, 250, 51, 70); sight(g, 296, 380, 63); cells(g, 98, 206, 128, 150, 5); g.shape([(424, 71), (508, 71), (514, 82), (416, 82)], ENAM, bevel=2, mottle=.03); return g
def plasma_sniper(g=None):
    g = vanilla_gun('plasma_sniper', pl3); shoe(g, 4, 46, 60, 114); windows(g, 84, 232, 55, 74); cells(g, 118, 226, 114, 134, 5); g.shape([(424, 70), (534, 70), (540, 81), (416, 81)], ENAM, bevel=2, mottle=.03)
    g.shape([(250, 27), (264, 27), (264, 59), (250, 59)], ENAM, bevel=1.8); g.shape(box_pts(338, 27, 349, 57), ENAM, bevel=1.8); return g

# ------------------------------------------------------------------------------------------------------------ clips
CELL = {'pistol': (30, 62), 'smg': (32, 74), 'rifle': (46, 76), 'shotgun': (68, 62), 'sniper': (54, 64), 'heavy': (82, 156), 'cannon': (82, 78)}
def cell_clip(c):
    """One cell per class (MK1-3 share it): lead canister, ceramic neck and foot, the black sphere in a round window."""
    g = Gun((112, 224))
    if c == 'minigun': r = 44; x, y = 56, 60; drum(g, x, y, r, 0); disc(g, x, y, r * .60, LEAD, bevel=2.4); disc(g, x, y, r * .50, SOOTY, bevel=1.6, ao=0); sphere(g, x, y, r * .38, ARCS[2], 1.25); return g
    w, h = CELL[c]; x0, x1, y0, y1 = 56 - w / 2, 56 + w / 2, 26, 26 + h
    g.shape([(x0 + w * .24, y0 + 4), (x0 + w * .24, y0 - 13), (x1 - w * .24, y0 - 13), (x1 - w * .24, y0 + 4)], SOOTY, bevel=1.6); n = max(2, int(w // 16)); q = w * .40 / n
    for i in range(n): a = x0 + w * .30 + i * q; g.shape(box_pts(a + .6, y0 - 11, a + q - .8, y0 - 5), (134, 128, 116), bevel=.7, ao=.2)
    g.shape(oct_pts(x0 + w * .08, y0 - 5, x1 - w * .08, y0 + 9, 3), BONE, bevel=2, mottle=.05); P = oct_pts(x0, y0 + 5, x1, y1, 5); g.shape(P, LEAD, bevel=3, mottle=.06); g.recess(box_pts(x1 - w * .15, y0 + 13, x1 - w * .06, y1 - 14), P, mul=1.32, up=True)
    r = min(w * .26, h * .20); cx, cy = 56 - w * .05, y0 + 12 + r * 1.55; disc(g, cx, cy, r * 1.42, CHAR, bevel=2); disc(g, cx, cy, r * 1.20, SOOTY, bevel=1.4, ao=0); sphere(g, cx, cy, r, ARCS[2], 1.25)
    for v in np.arange(4) * np.pi / 2: f = lambda k, t: (cx + k * r * np.cos(v) - t * r * np.sin(v), cy + k * r * np.sin(v) + t * r * np.cos(v)); g.shape([f(.88, -.16), f(1.42, -.26), f(1.42, .26), f(.88, .16)], BONE, bevel=1.2, mottle=.04)
    b = cy + r * 1.62; k = int(max(0, (y1 - 14 - b) // 8))
    for i in range(k): g.slot(x0 + w * .16, b + i * 8, x1 - w * .28, b + 3.4 + i * 8)
    for x in (x0 + 5, x1 - 5): g.dot(x, y1 - 13, 1.1)
    g.shape(oct_pts(x0 - 3, y1 - 8, x1 + 3, y1 + 4, 2.5), BONE, bevel=2, mottle=.05, light=.92); return g

def plasma_clip(c):
    n = f"../ammo/ammo_plasma_{'lmg' if c == 'heavy' else c}"; g = vanilla_gun(n, pl3); a = np.asarray(Image.open(FI.V / f'{n}.png').convert('RGBA'))[..., 3] > 128; ys, xs = np.where(a); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; w = x1 - x0; m = (x0 + x1) / 2; h = max(12, (y1 - y0) * .13); p = min(13, (w - 8) / 3)
    g.shape(oct_pts(x0 - 3, y1 - h - 2, x1 + 3, y1, 3), ENAM, bevel=2, mottle=.03)      # enamel foot with the three lit windows of the gun
    for i in range(3): X = m + (i - 1) * p; g.slot(X - p * .38, y1 - h + 1.5, X + p * .38, y1 - 3.5); g.light(X - p * .27, y1 - h + 3, X + p * .27, y1 - 5, col=GLOW, halo=1.5, power=.8)
    for X in (x0, x1): g.block(X - 3, y0 + (y1 - y0) * .42, X + 3, y0 + (y1 - y0) * .62, ENAM, cut=1.5)
    return g

def dark_clip(small=False):
    g = vanilla_gun('../ammo/ammo_alien_fusion' + ('_small' if small else ''), dark); y = 28 if small else 26; claws(g, 56, y + (4 if small else 4), 11 if small else 12, (-2.3, -.5, .9, 2.25)); return g

def save_clip(g, n, tall):
    """Centred on the vanilla sheet with vanilla's black halo."""
    a = g.array(); W, Hh = 112, 224 if tall else 112; b = FI.solid_box(a); w, h = (b[2] - b[0]) / K, (b[3] - b[1]) / K; assert w <= W - 4 and h <= Hh - 4, (n, w, h); ic = FI.place(a, (W, Hh), ((W - w) / 2, (Hh - h) / 2, (W + w) / 2, (Hh + h) / 2)); al = ic[..., 3] / 255; ha = np.interp(FI.edt(ic[..., 3] < 128), FI.HALO_D, FI.HALO_A) / 255; oa = al + ha * (1 - al)
    Image.fromarray(np.dstack([ic[..., :3] * (al / np.maximum(oa, 1e-6))[..., None], oa * 255]).round().astype(np.uint8), 'RGBA').save(OUT / f'icons/{n}.png')
def clips():
    for c in CL: save_clip(cell_clip(c), f'xo_antimatter_cell_{c}', c == 'heavy')
    for c in ('pistol', 'rifle', 'shotgun', 'sniper', 'heavy'): save_clip(plasma_clip(c), f'xo_plasma_{c}_mk3_clip', c == 'heavy')
    save_clip(dark_clip(), 'alien_dark_clip', False); save_clip(dark_clip(True), 'alien_dark_clip_small', False)

DARKP = {'rifle': ('alien_fusion_rifle', 'laser_rifle_mask'), 'heavy': ('alien_fusion_lmg', 'laser_lmg_mask'), 'pistol': ('alien_fusion_pistol', 'laser_pistol_mask')}
def jobs():
    J = [('antimatter', c, k, f'xo_antimatter_{c}_mk{k}') for c in CL if f'antimatter_{c}' in globals() for k in (1, 2, 3, 4)]
    return J + [('dark', c, 0, f"alien_dark_{'lmg' if c == 'heavy' else c}") for c in DARKP] + [('plasma', c, 3, f'xo_plasma_{c}_mk3') for c in CL if f'plasma_{c}' in globals()]

def build(j):
    global LITE
    f, c, k, i, lite = j; LITE = LITES[lite]; gunkit.RNG = np.random.default_rng(zlib.crc32(i.encode())); p, m = PEER[c], PEER[c] + '_mask'
    if f == 'antimatter': g = Gun((560, 224)); globals()[f'{f}_{c}'](g, k)
    else: g = globals()[f'{f}_{c}'](); p, m = DARKP[c] if f == 'dark' else (p.replace('gauss', 'plasma'), p.replace('gauss', 'plasma') + '_mask')
    FI.finish(i, g.array(), p, m, target=None, frame=K * (1.46 if (f, c) == ('antimatter', 'smg') else 1))

if __name__ == '__main__':
    from multiprocessing import Pool
    ap = argparse.ArgumentParser(); ap.add_argument('--only'); ap.add_argument('--family'); ap.add_argument('--light', default='ghost'); ap.add_argument('--jobs', type=int, default=5); ns = ap.parse_args()
    todo = [(*j, ns.light) for j in jobs() if (not ns.only or j[1] in ns.only.split(',')) and (not ns.family or j[0] in ns.family.split(','))]
    if not ns.only and not ns.family or ns.family == 'clips': clips()
    if todo:
        with Pool(min(ns.jobs, len(todo))) as p: p.map(build, todo, chunksize=1)
