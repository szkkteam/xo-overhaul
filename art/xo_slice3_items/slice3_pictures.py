"""Slice 3 pictures: serums, trauma kit, gas filter, Buzzard and Direwolf project pictures.

  python art/xo_slice3_items/slice3_pictures.py [--install mods/_xo_next]

Serums: one auto-injector. Liquid, cap and badge colour = species (Secton cyan, Sebillian green, Wraith magenta), badge sign = effect.
Armours: vanilla paper-doll layers, recoloured (same method as the Fox). Trauma kit and gas filter replace the first drafts of draw_icons.py.
"""
import argparse, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, maximum_filter
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R / 'art/xo_weapons_division/src'))
from gunkit import *
import gunkit
from mag_pulse import grooves
from finish_icons import HALO_A, HALO_D, resize
OUT = R / 'art/xo_slice3_items/icons'; A = R / 'reference/assets/texture'; UI = A / 'strategy/ui'; DOLL = UI / 'paperdoll/armour'; OLIVE = (92, 94, 66)
SPECIES = {'secton': (70, 205, 235), 'sebillian': (120, 215, 60), 'wraith': (225, 70, 200)}
SERUMS = {'dense_nerves': 'secton', 'regeneration': 'secton', 'thick_skin': 'sebillian', 'second_heart': 'sebillian', 'night_eyes': 'wraith', 'blurred_outline': 'wraith'}


def save(g, name, halo=True):
    """Canvas -> picture at 1 px per icon px, with the outline and halo measured on vanilla icons."""
    a = np.asarray(g.im.crop((*g.xy(0, 0), *g.xy(g.w, g.h)))).astype(float); a = resize(a, g.w, g.h)
    al = a[..., 3] / 255; h = np.interp(edt(a[..., 3] < 128), HALO_D, HALO_A) / 255 if halo else 0 * al; oa = al + h * (1 - al)
    Image.fromarray(np.dstack([a[..., :3] * (al / np.maximum(oa, 1e-6))[..., None], oa * 255]).round().clip(0, 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}.png')

def ell(x, y, rx, ry, n=60): t = np.linspace(0, 2 * np.pi, n + 1)[:-1]; return [(x + rx * np.cos(v), y + ry * np.sin(v)) for v in t]


# ------------------------------------------------------------------------------------------------------------- serums
def sign(kind, S=512):
    """Effect sign as a soft mask, drawn in a -1..1 square."""
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m); f = lambda P: [((x + 1) * S / 2, (y + 1) * S / 2) for x, y in P]
    def line(P, w, v=255):
        d.line(f(P), fill=v, width=int(w * S / 2), joint='curve')
        for x, y in (f(P)[0], f(P)[-1]): r = w * S / 4; d.ellipse((x - r, y - r, x + r, y + r), fill=v)
    disc = lambda x, y, r, v=255: d.ellipse(sum(([*p] for p in f([(x - r, y - r), (x + r, y + r)])), []), fill=v)
    def heart(x, y, s, v=255):
        t = np.linspace(0, 2 * np.pi, 90); d.polygon(f([(x + s * .92 * np.sin(q) ** 3, y - s * (.8125 * np.cos(q) - .3125 * np.cos(2 * q) - .125 * np.cos(3 * q) - .0625 * np.cos(4 * q))) for q in t]), fill=v)
    if kind == 'dense_nerves':
        for a in np.arange(6) * np.pi / 3 + .3:
            c, s = np.cos(a), np.sin(a); e = lambda r, o: (r * np.cos(a + o), r * np.sin(a + o)); line([(0, 0), e(.34, .12), e(.56, -.05)], .11)
            for o in (-.34, .30): line([e(.54, -.05), e(.88, o)], .075); disc(*e(.88, o), .075)
        disc(0, 0, .24); disc(0, 0, .10, 0)
    elif kind == 'regeneration':
        for a0 in (0, np.pi):
            t = np.linspace(a0 + .30, a0 + 2.45, 40); line([(.70 * np.cos(v), .70 * np.sin(v)) for v in t], .17)
            v = a0 + 2.45; c, s = np.cos(v), np.sin(v); d.polygon(f([(.42 * c, .42 * s), (.98 * c, .98 * s), (.72 * np.cos(v + .55), .72 * np.sin(v + .55))]), fill=255)
        line([(-.26, 0), (.26, 0)], .19); line([(0, -.26), (0, .26)], .19)
    elif kind == 'thick_skin':                          # shield of three layers of hide
        sh = lambda s: [(-.74 * s, -.72 * s), (0, -.92 * s), (.74 * s, -.72 * s), (.70 * s, .10 * s), (.42 * s, .58 * s), (0, .92 * s), (-.42 * s, .58 * s), (-.70 * s, .10 * s)]
        for s, v in ((1, 255), (.80, 0), (.66, 255), (.46, 0), (.32, 255)): d.polygon(f(sh(s)), fill=v)
    elif kind == 'second_heart':
        heart(-.20, .06, .74); heart(.42, -.34, .56, 0); heart(.42, -.34, .43)
    elif kind == 'night_eyes':
        t = np.linspace(-1, 1, 60); lid = lambda k: [(.95 * v, -k * (1 - v * v)) for v in t] + [(.95 * v, k * (1 - v * v)) for v in t[::-1]]
        d.polygon(f(lid(.62)), fill=255); d.polygon(f([(x * .84, y * .76) for x, y in lid(.62)]), fill=0); disc(0, 0, .40); d.polygon(f([(-.11, 0), (0, -.36), (.11, 0), (0, .36)]), fill=0)
        for a in (-.5, 0, .5): line([(a * 1.1, -.72 + abs(a) * .22), (a * 1.35, -.94 + abs(a) * .22)], .08)
    else:                                               # a man with two fading echoes
        def man(x, v):
            disc(x, -.56, .25, v); d.polygon(f([(x - .16, -.28), (x + .16, -.28), (x + .42, -.12), (x + .46, .78), (x - .46, .78), (x - .42, -.12)]), fill=v)
        man(-.42, 70); man(.42, 70); man(-.21, 135); man(.21, 135); man(0, 0); m2 = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m2); man(0, 255); m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(m2)))
    return m

def stamp(g, m, x, y, r, col):
    w = round(2 * r * K); a = np.asarray(m.resize((w, w), Image.LANCZOS)).astype(float) / 255; X, Y = g.xy(x - r, y - r); p = 5 * K
    a = np.pad(a, p); gl = gf(a, 1.6 * K) * .8; box = (X - p, Y - p, X - p + a.shape[1], Y - p + a.shape[0]); b = np.asarray(g.im.crop(box)).astype(float).copy(); col = np.array(col, float)
    b[..., :3] += gl[..., None] * col * .55; hi = col * .55 + 255 * .45; b[..., :3] = b[..., :3] * (1 - a[..., None]) + a[..., None] * hi; g.im.paste(Image.fromarray(b.clip(0, 255).astype(np.uint8), 'RGBA'), box[:2])

def glass(g, x0, y0, x1, y1, col):
    """Liquid chamber: dark glass, glowing liquid, bright reflection, graduation."""
    h = y1 - y0; c = np.array(col, float); g.cyl(x0, y0, x1, y1, tuple(int(v * .30 + 14) for v in col), cut=2)
    lq = tuple(int(v) for v in c * .82); g.recess(box_pts(x0 + 3, y0 + h * .16, x1 - 3, y1 - h * .12), mul=.3, line=0)
    g.flat(box_pts(x0 + 3, y0 + h * .17, x1 - 3, y1 - h * .13), lq, blur=.5); g.recess(box_pts(x0 + 3, y0 + h * .62, x1 - 3, y1 - h * .12), mul=.62, line=0); g.flat(box_pts(x0 + 3, y0 + h * .44, x1 - 3, y0 + h * .58), tuple(int(v) for v in c * .5 + 127), blur=1.4)
    for bx, by, r in ((.18, .70, 1.8), (.27, .55, 1.1), (.62, .66, 1.5), (.74, .50, 1), (.86, .72, 1.3)): g.flat(ell(x0 + (x1 - x0) * bx, y0 + h * by, r, r, 14), tuple(int(v) for v in c * .3 + 178), blur=.2)
    g.flat(box_pts(x0 + 4, y0 + h * .10, x1 - 4, y0 + h * .19), (246, 250, 252), blur=.35)
    for i, x in enumerate(np.arange(x0 + 9, x1 - 5, 7)): g.flat(box_pts(x, y1 - h * (.36 if i % 3 == 0 else .27), x + 1, y1 - h * .13), (238, 240, 240))

def serum(kind):
    col = SPECIES[SERUMS[kind]]; g = Gun((248, 165)); m = 82; k3 = tuple(int(v * .78) for v in col)
    g.cyl(8, m - 1.7, 44, m + 1.7, (190, 194, 198), cut=1); g.shape([(36, m - 4), (46, m - 5), (60, m - 13), (60, m + 13), (46, m + 5), (36, m + 4)], TITAN, bevel=2, shade=lambda t: 1.3 - .75 * t)
    glass(g, 70, m - 20, 156, m + 20, col)
    for y in (m - 24, m + 18): g.block(62, y, 164, y + 6, (112, 114, 118), cut=1.5); g.recess(box_pts(74, y + 2, 152, y + 4.4), mul=.6)          # cage rails
    for x in (58, 154): g.cyl(x, m - 26, x + 13, m + 26, BARE, cut=3); g.recess(box_pts(x + 5.5, m - 24, x + 7.5, m + 24), mul=.45, line=0); g.dot(x + 2.8, m - 9, 1.1); g.dot(x + 2.8, m + 9, 1.1)
    g.shape([(166, m - 22), (206, m - 22), (214, m - 15), (214, m + 15), (206, m + 22), (166, m + 22)], (74, 76, 80), bevel=3.5, mottle=.02, shade=lambda t: 1.28 - .72 * t)
    g.cyl(172, m - 23, 180, m + 23, k3, cut=1.5); grooves(g, 186, m - 14, 205, m + 15, 5); g.cyl(213, m - 9, 224, m + 9, (150, 152, 156), cut=1); g.cyl(222, m - 15, 234, m + 15, k3, cut=4)
    g.im = g.im.rotate(17, Image.BICUBIC, center=g.xy(124, m))
    X, Y, r = 192, 112, 45; hx = lambda q: [(X + q * np.cos(v), Y + q * np.sin(v)) for v in np.arange(6) * np.pi / 3]
    g.shape(hx(r), (138, 140, 144), bevel=3); g.shape(hx(r - 5), (30, 32, 37), bevel=1.6, ao=0, wear=0); [g.dot(X + (r - 3.6) * np.cos(v), Y + (r - 3.6) * np.sin(v), 1.1) for v in np.arange(6) * np.pi / 3]
    stamp(g, sign(kind), X, Y, 27, col); save(g, f'xo_serum_{kind}', halo=False)


# --------------------------------------------------------------------------------------------- trauma kit, gas filter
def trauma():
    g = Gun((224, 112)); steel = (158, 162, 166)
    g.shape([(8, 14), (216, 14), (219, 20), (219, 100), (212, 107), (12, 107), (5, 100), (5, 20)], OLIVE, bevel=4, mottle=.035)
    g.recess([(11, 22), (213, 22), (213, 99), (11, 99)], mul=.70)
    for y in (18, 103): [g.flat(box_pts(x, y - .6, x + 3.2, y + .6), (152, 152, 118)) for x in np.arange(12, 210, 6)]                               # stitching
    g.shape([(14, 26), (74, 26), (78, 30), (78, 91), (74, 95), (14, 95), (10, 91), (10, 30)], (206, 204, 196), bevel=2, mottle=.025); g.recess(box_pts(15, 31, 73, 90), mul=.93)
    for a, b, c, d in ((37, 38, 51, 83), (21.5, 53.5, 66.5, 67.5)): g.shape(box_pts(a, b, c, d), (176, 34, 30), bevel=1, ao=.2, wear=.7)
    g.flat(box_pts(38, 52, 50, 69), (172, 34, 30)); [g.dot(x, y, 1) for x in (17, 71) for y in (33, 88)]
    # injector with gland extract
    q = Gun((90, 40)); q.cyl(2, 18, 10, 20.6, steel); q.cyl(9, 12, 16, 27, TITAN, cut=2); glass(q, 16, 9, 54, 30, SPECIES['secton']); q.cyl(53, 8, 60, 31, BARE, cut=2); q.cyl(60, 10, 76, 29, (74, 76, 80), cut=3); q.cyl(75, 14, 82, 25, (200, 90, 40), cut=2)
    v = q.im.crop((*q.xy(0, 0), *q.xy(84, 40))).transpose(Image.ROTATE_270); X, Y = g.xy(80, 18); g.shadow(np.asarray(v)[..., 3] / 255., (X, Y), .5); g.comp(v, (X, Y))
    # foam can
    q = Gun((90, 40)); q.cyl(3, 13, 12, 27, (40, 42, 45), cut=2); q.cyl(11, 9, 17, 31, steel, cut=2); q.cyl(16, 5, 80, 35, (188, 190, 186), cut=4); q.cyl(26, 4.6, 36, 35.4, (206, 122, 38), cut=.5); q.mark(42, 18, (5, 2, 8), 1.6, (50, 52, 54)); q.mark(42, 22, (9, 3), 1.6, (50, 52, 54))
    v = q.im.crop((*q.xy(0, 0), *q.xy(84, 40))).transpose(Image.ROTATE_270); X, Y = g.xy(121, 18); g.shadow(np.asarray(v)[..., 3] / 255., (X, Y), .5); g.comp(v, (X, Y))
    # clamp
    for s in (-1, 1):
        x = 187; g.shape([(x + s * 1, 22), (x + s * 4, 24), (x + s * 4.5, 52), (x + s * 11, 76), (x + s * 7.5, 78), (x + s * .4, 54)], steel, bevel=1.2, light=1 if s < 0 else .88)
        t = np.linspace(0, 2 * np.pi, 41)[:-1]; c = lambda r: [(x + s * 11 + r * np.cos(v), 86 + r * .92 * np.sin(v)) for v in t]; g.shape(c(9.4), steel, bevel=1.4, holes=[c(5.6)])
    g.bolt(187, 53, 3, BARE); [g.flat(box_pts(184.2, y, 189.8, y + .8), (60, 62, 64)) for y in range(27, 44, 3)]
    for y in (40, 70):                                  # elastic loops
        for a, b in ((84, 118), (125, 159), (171, 204)):
            if (a, y) == (171, 70): continue
            g.shape(box_pts(a, y, b, y + 8), (58, 60, 44), bevel=1.6); [g.flat(box_pts(x, y + 1.4, x + .7, y + 6.6), (36, 38, 28)) for x in np.arange(a + 3, b - 1, 3)]
    for x in (163, 209): g.shape(box_pts(x, 12, x + 6, 108) if x < 200 else box_pts(x - 1, 12, x + 5, 108), (52, 54, 42), bevel=1.6)
    save(g, 'xo_trauma_kit')

def gasfilter():
    g = Gun((112, 112)); band = (176, 182, 52); m = 56
    g.cyl(86, m - 20, 106, m + 20, (120, 122, 124), cut=2); [g.recess(box_pts(x, m - 19, x + 1.4, m + 19), mul=.45, line=0) for x in np.arange(89, 104, 3.4)]        # thread
    g.shape([(80, m - 36), (90, m - 26), (90, m + 26), (80, m + 36)], (74, 77, 74), bevel=2, shade=lambda t: 1.35 - .8 * t)
    P = [(32, m - 46), (82, m - 46), (86, m - 40), (86, m + 40), (82, m + 46), (32, m + 46)] + [(32 + 22 * np.cos(v), m + 46 * np.sin(v)) for v in np.linspace(np.pi / 2, 3 * np.pi / 2, 30)[1:-1]]
    prof = lambda t: .50 + .78 * np.exp(-((t - .28) / .20) ** 2) + .12 * np.exp(-((t - .95) / .06) ** 2); g.shape(P, (82, 88, 80), bevel=1.4, shade=prof)
    for a, b, c in ((54, 68, band),): Q = [(a + 1.5, m - 46.0), (b, m - 46.0), (b + 1, m), (b, m + 46.0), (a + 1.5, m + 46.0), (a, m)]; g.shape(Q, c, bevel=.8, shade=prof, ao=.3)
    for x in (57.5, 61.5): g.recess(box_pts(x, m - 9, x + 1.6, m + 13), mul=.35, line=0)
    for x in (42, 46, 50, 73, 77, 81): g.recess(box_pts(x, m - 44, x + 1.7, m + 44), mul=.42, line=0)
    g.shape(ell(30, m, 23, 46.5), (104, 110, 102), bevel=3.2); g.shape(ell(29, m, 17.5, 38), (48, 51, 48), bevel=2, ao=0); 
    for rx, ry, n in ((13.4, 29, 14), (8.8, 19, 9), (4.2, 9, 5)):
        for v in np.linspace(0, 2 * np.pi, n + 1)[:-1] + rx: x, y = 29 + rx * np.cos(v), m + ry * np.sin(v); g.flat(ell(x, y + .7, 1.75, 2.9, 16), (120, 126, 116)); g.flat(ell(x, y, 1.7, 2.8, 16), (12, 13, 12))
    g.shape(ell(29, m, 1.8, 3.4), band, bevel=.8); save(g, 'xo_gas_filter')


# ------------------------------------------------------------------------------------------------------------ armours
def layer(p, w, x, y): return Image.open(DOLL / f'{p}.png').convert('RGBA').resize((248, 165), Image.LANCZOS, box=(x, y, x + w, y + w * 165 / 248))
def tone(im, fn): a = np.asarray(im).astype(float).copy(); a[..., :3] = np.clip(fn(a[..., :3]), 0, 255); return Image.fromarray(a.astype(np.uint8), 'RGBA')

def buzzard():
    w, x, y = 770, 378, 250.5; im = Image.new('RGBA', (248, 165)); L = lambda p: layer(p, w, x, y)
    e = Image.open(UI / 'engineering/soldier_armour_warden.png').convert('RGBA'); s = 630.7 / w; e2 = e.resize((round(248 * s), round(165 * s)), Image.LANCZOS)      # grey mannequin head of the vanilla picture
    at = (round((448.4 - x) * 248 / w), round((250.5 - y) * 248 / w)); hd = Image.new('L', e2.size, 0); c = e2.width / 2; ImageDraw.Draw(hd).polygon([(c - 26, 0), (c + 26, 0), (c + 34, 28), (c + 14, 46), (c - 14, 46), (c - 34, 28)], fill=255)
    pic = Image.new('RGBA', im.size); e3 = e2.copy(); e3.putalpha(Image.fromarray(np.minimum(np.asarray(hd), np.asarray(e2.getchannel('A'))))); pic.alpha_composite(e3, at)
    def fur(c):                                          # cloth: dusty brown; plates: dark, thinner alloy
        r, g_, b = c[..., 0], c[..., 1], c[..., 2]; cl = np.clip((b - r - 6) / 14, 0, 1)[..., None]; l = c.mean(2, keepdims=True); return (l * 1.12 * np.array([1.20, 1.02, .80])) * cl + (l * .84 * np.array([1.03, 1, .95])) * (1 - cl)
    im.alpha_composite(tone(L('modules/warden_jetpack^default^jetpack_back'), lambda c: c * 1.45)); im.alpha_composite(tone(pic, lambda c: np.where((c[..., 2:3] - c[..., :1]) > 14, fur(c), c)))
    for p, f in (('warden^default^armour', fur), ('modules/warden_jetpack^default^jetpack_straps', lambda c: c * 1.25)): im.alpha_composite(tone(L(p), f))
    im.save(OUT / 'soldier_armour_xo_buzzard.png')

def direwolf():
    """Guardian body as poured alloy: steel plates, charcoal sleeves, load frame along the flanks, amber wolf marks."""
    e = Image.open(UI / 'engineering/soldier_armour_guardian.png').convert('RGBA'); a = np.asarray(e).astype(float); yy, xx = np.mgrid[:165, :248]; u = np.abs(xx - 123.5)
    l = a[..., :3].mean(2); r, g_, b = a[..., 0], a[..., 1], a[..., 2]
    hm = Image.new('L', (248, 165), 0); ImageDraw.Draw(hm).polygon([(94, 0), (153, 0), (152, 22), (157, 25), (147, 44), (133, 71), (116, 71), (106, 44), (91, 26), (96, 22)], fill=255)      # mannequin and white liner
    head = gf(np.asarray(hm) / 255., .7); mark = np.clip((r - b - 28) / 25, 0, 1)                         # orange patches stay
    sleeve = gf((maximum_filter((gf(l, 1.2) > 78) & (u > 62) & (yy > 100), 7) & (yy > 99) & (u > 64 + (yy - 100) * .03)).astype(float), .8) * (1 - head)
    t = np.clip((l - 14) / 78, 0, 1.25); plate = (26 + 158 * t ** .92)[..., None] * np.array([.93, .98, 1.05]); cloth = (l * .36 + 6)[..., None] * np.array([1.02, 1, 1.02])
    o = plate * (1 - sleeve[..., None]) + cloth * sleeve[..., None]; k = np.maximum(head, mark)[..., None]; o = o * (1 - k) + a[..., :3] * k
    g = Gun((248, 165)); g.im.paste(Image.fromarray(np.dstack([o, a[..., 3]]).clip(0, 255).astype(np.uint8), 'RGBA').resize((248 * K, 165 * K), Image.LANCZOS), g.xy(0, 0)); al = g.im.getchannel('A').copy()
    ST = (112, 118, 126)
    for s in (-1, 1):
        X = lambda P: [(123.5 + s * p, v) for p, v in P]; q = 1 if s < 0 else .86
        g.shape(X([(62, 92), (74, 88), (79, 96), (74, 165), (60, 165), (65, 110)]), ST, bevel=2.2, light=q); g.recess(X([(67, 108), (73, 104), (70, 160), (64.5, 160)]), mul=.5)      # flank strut
        g.shape(X([(66.5, 118), (71, 118), (69.5, 146), (65.5, 146)]), (150, 154, 160), bevel=1.2, light=q)                                                                            # piston rod
        g.shape(X([(58, 62), (72, 55), (92, 66), (99, 82), (88, 88), (72, 84), (60, 76)]), (128, 135, 144), bevel=3, light=q, mottle=.02)                                                # shoulder cap
        g.recess(X([(66, 66), (73, 62), (87, 70), (91, 79), (76, 78), (67, 73)]), mul=.70); g.shape(X([(72, 67), (84, 71.5), (86, 75), (73, 71)]), (206, 134, 42), bevel=.8, ao=.2)
        for p, v in ((62.5, 69), (93, 80)): g.dot(123.5 + s * p, v, 1.3)
        g.bolt(123.5 + s * 71, 94, 5.5, (134, 140, 148)); g.dot(123.5 + s * 71, 94, 1.7)
    g.im.putalpha(Image.fromarray(np.minimum(np.asarray(al), np.asarray(g.im.getchannel('A'))))); save(g, 'soldier_armour_xo_direwolf', halo=False)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only', help='serum,trauma,gasfilter,buzzard,direwolf'); ns = ap.parse_args(); on = lambda n: not ns.only or n in ns.only.split(',')
    for n, f in (('serum', lambda: [serum(k) for k in SERUMS]), ('trauma', trauma), ('gasfilter', gasfilter), ('buzzard', buzzard), ('direwolf', direwolf)):
        gunkit.RNG = np.random.default_rng(11)
        if on(n): f()
    E = 'strategy/ui/engineering/'; W = 'groundcombat/ui/item/weapon/'; files = {**{f'xo_serum_{k}': E for k in SERUMS}, 'soldier_armour_xo_buzzard': E, 'soldier_armour_xo_direwolf': E, 'xo_trauma_kit': W, 'xo_gas_filter': W}
    peers = [A / W / 'module_medical_tier1.png', A / W / 'module_rebreather.png', UI / 'engineering/soldier_armour_warden.png', UI / 'engineering/soldier_armour_guardian.png', UI / 'engineering/resource_alenium.png']
    S = Image.new('RGBA', (5 * 262, 3 * 250), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
    for k, p in enumerate(peers + [OUT / f'{n}.png' for n in files]): S.alpha_composite(Image.open(p).convert('RGBA'), (k % 5 * 262 + 6, k // 5 * 250 + 4)); d.text((k % 5 * 262 + 8, k // 5 * 250 + 232), p.stem, fill='white')
    S.convert('RGB').save(R / 'art/xo_slice3_items/renders/slice3_pictures_vs_vanilla.png')
    if ns.install:
        for n, t in files.items(): q = R / ns.install / 'texture' / t; q.mkdir(parents=True, exist_ok=True); shutil.copy2(OUT / f'{n}.png', q / f'{n}.png')
        print('installed', len(files))
