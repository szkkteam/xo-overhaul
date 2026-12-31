"""Slice 4 pictures: HEVY rounds, incendiary and EMP grenade, armour insert, Fuel Pod, five serums, Alphawolf and Ripper, two awards.

  python art/xo_slice4_items/slice4_pictures.py [--only rounds,grenades,insert,fuel,serums,armour,awards] [--install mods/<mod>]

Vanilla pictures come from art/_reference/slice4 (git-ignored): python tools/art/unity_extract.py textures "<regex>" --out art/_reference/slice4
"""
import argparse, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / 'art/xo_weapons_division/src'), str(R / 'art/xo_slice3_items')]
import gunkit
from gunkit import *
import slice3_pictures as P3
from slice3_pictures import ell, tone, layer
from mag_pulse import disc
from rail_sonic import COLD
OUT = R / 'art/xo_slice4_items/icons'; P3.OUT = OUT; save = P3.save
REF = {p.stem: p for p in (R / 'art/_reference/slice4').rglob('*.png')}; ref = lambda n: Image.open(REF[n]).convert('RGBA')
ROUND = lambda t: .46 + .82 * np.exp(-((t - .30) / .21) ** 2) + .14 * np.exp(-((t - .95) / .06) ** 2)
FLAME = lambda x, y, s: [(x + s * a, y + s * b) for a, b in ((0, -1), (.16, -.55), (.46, -.30), (.38, -.62), (.70, -.10), (.72, .36), (.44, .80), (0, .96), (-.44, .80), (-.72, .36), (-.62, -.06), (-.34, .10), (-.36, -.40))]

def base(im): g = Gun(im.size); g.comp(im.resize((im.width * K, im.height * K), Image.LANCZOS), g.xy(0, 0)); return g
def save_keep(g, name): g.im.crop((*g.xy(0, 0), *g.xy(g.w, g.h))).resize((g.w, g.h), Image.LANCZOS).save(OUT / f'{name}.png')      # keeps vanilla's own soft halo


# ------------------------------------------------------------------------------------------------------- HEVY rounds
def ogive(x0, x1, y, r, k=1.0, n=24):                    # nose pointing left
    a = [(x0 + (x1 - x0) * (1 - np.cos(v)), y - r * np.sin(v) ** k) for v in np.linspace(0, np.pi / 2, n)]; return a + [(x, 2 * y - b) for x, b in a[::-1]]

def rounds(kind):
    g = Gun((112, 224))
    for y in [49 + i * 37.4 for i in range(4)]:
        if kind == 'fusion':                              # steel penetrator nose, long dark case, two orange rings: the heaviest load
            g.shape(ogive(8, 44, y, 14.5), (128, 132, 136), bevel=1, shade=ROUND); g.shape([(43, y - 14.5), (52, y - 18), (52, y + 18), (43, y + 14.5)], (70, 72, 74), bevel=1, shade=ROUND)
            g.cyl(52, y - 18, 101, y + 18, (52, 56, 62), cut=1); g.cyl(100, y - 18.6, 104, y + 18.6, (94, 96, 98), cut=1)
            for x in (57, 65): g.shape(box_pts(x, y - 18, x + 4.6, y + 18), (206, 128, 36), bevel=.6, shade=ROUND, ao=.2, rim=.6)
            for x in (77, 83, 89): g.recess(box_pts(x, y - 16.5, x + 2, y + 16.5), mul=.5, line=0)
            g.recess(box_pts(27, y - 12, 28.5, y + 12), mul=.5, line=0)
        elif kind == 'incendiary':                       # red nose with a hot cap, black case, flame sign
            g.shape(ogive(14, 50, y, 17.4), (142, 44, 34), bevel=1, shade=ROUND); g.shape(ogive(13.5, 20, y, 9.4), (176, 116, 52), bevel=.8, shade=ROUND, ao=.2)
            g.cyl(50, y - 17.6, 91, y + 17.6, (58, 56, 54), cut=1); g.cyl(90, y - 18.4, 95, y + 18.4, (120, 104, 84), cut=1)
            g.shape(box_pts(52, y - 17.6, 56, y + 17.6), (164, 132, 66), bevel=.6, shade=ROUND, ao=.2, rim=.6)
            g.flat(FLAME(73.5, y + .4, 9), (190, 92, 48), blur=.15)
        else:                                            # stun: vanilla's violet nose at the size of the other rounds, vents for the gas
            g.shape(ogive(15, 51, y, 17.4), (122, 62, 132), bevel=1, shade=ROUND); g.cyl(51, y - 17.6, 91, y + 17.6, (108, 84, 70), cut=1); g.cyl(90, y - 18.4, 95, y + 18.4, (128, 104, 88), cut=1)
            g.shape(box_pts(52, y - 17.6, 57, y + 17.6), (70, 72, 74), bevel=.6, shade=ROUND, ao=.2, rim=.6)
            for t in (-.55, -.05, .45): g.flat(ell(41, y + 17 * t, 2.2, 2.6 * (1 - abs(t) * .4), 14), (28, 18, 32))
            for x in (66, 70): g.recess(box_pts(x, y - 15, x + 1.4, y + 15), mul=.55, line=0)
    save(g, f'xo_hevy_{kind}')


# --------------------------------------------------------------------------------------------------------- grenades
def incendiary():
    """Vanilla smoke canister in burnt red-brown with its own label."""
    a = np.asarray(ref('grenade_smoke')).astype(float).copy(); yy, xx = np.mgrid[:112, :112]; body = ((yy > 21) & (xx < 68))[..., None]
    a[..., :3] = np.where(body, np.clip(a[..., :3].mean(2, keepdims=True) * 1.15 * np.array([1.40, .84, .66]), 0, 255), a[..., :3]); st = a[52:74, 62:72]; hi = st[..., :3].mean(2) > 95; st[hi, :3] = (58, 36, 30); g = base(Image.fromarray(a.astype(np.uint8), 'RGBA'))
    al = a[62, :64, 3] > 200; x0, x1 = np.where(al)[0].min() + .5, np.where(al)[0].max() + 3.5; m = (x0 + x1) / 2; n = int((x1 - x0) * 2)
    g.shape(box_pts(x0, 46, x1, 76), (176, 160, 128), bevel=.8, shade=lambda t: 1.06 - .2 * t, ao=.3, rim=.6)
    for y in (46.4, 72): g.flat(box_pts(x0 + .3, y, x1 - .3, y + 3.4), (52, 38, 32))
    g.flat(FLAME(m, 60.2, 10), (134, 42, 28), blur=.12)
    for i in range(n): u = (i + .5) / n; g.recess(box_pts(x0 + i / 2, 45.6, x0 + i / 2 + .5, 76.4), mul=min(1, .46 + .75 * np.exp(-((u - .45) / .36) ** 2)), line=0)      # round towards both sides
    save_keep(g, 'xo_grenade_incendiary')

def emp():
    """Copper choke coil between two dark steel caps, four prongs, one pale charge window."""
    g = Gun((112, 112)); c = 50
    def up(x0, y0, x1, y1, col, cut=1.5):                # upright cylinder through the kit's horizontal one
        w, h = x1 - x0, y1 - y0; q = Gun((int(h) + 2, int(w) + 2)); q.shape(oct_pts(0, 0, h, w, cut), col, bevel=1, shade=lambda t: ROUND(1 - t)); X, Y = q.xy(0, 0)
        r = q.im.crop((X - 6, Y - 6, X + round(h * K) + 6, Y + round(w * K) + 6)).transpose(Image.ROTATE_270); a, b = g.xy(x0, y0); g.shadow(np.asarray(r)[..., 3] / 255., (a - 6, b - 6), .4); g.comp(r, (a - 6, b - 6))
    up(c - 7, 8, c + 7, 22, (92, 94, 96)); g.shape([(c - 11, 6), (c + 15, 6), (c + 27, 14), (c + 33, 34), (c + 32, 72), (c + 27, 72), (c + 28, 36), (c + 21, 18), (c - 11, 14)], (112, 115, 118), bevel=1.4)      # striker and lever
    ring = lambda r: ell(c - 20, 14, r, r, 40); g.shape(ring(8.5), (138, 140, 142), bevel=.8, holes=[ring(6)])
    up(c - 24, 20, c + 24, 39, (62, 68, 76), 6); up(c - 24, 82, c + 24, 104, (62, 68, 76), 6); up(c - 19, 38, c + 19, 83, (172, 98, 60))
    for i in range(11): y = 41 + i * 3.8; g.flat(box_pts(c - 19, y, c + 19, y + 1), (60, 28, 16)); g.flat(box_pts(c - 11, y + 1.6, c - 3, y + 2.5), (236, 168, 122), blur=.12)
    for x in (c - 25, c - 9, c + 5, c + 20): g.shape(box_pts(x, 33, x + 5, 88), (120, 124, 130), bevel=1.2, light=.8 if x in (c - 25, c + 20) else 1); g.dot(x + 2.5, 36.5, .9); g.dot(x + 2.5, 85, .9)
    g.slot(c - 16, 91, c + 16, 97); g.light(c - 14, 92.6, c + 14, 95.4, col=(150, 206, 246), halo=1.8, power=.7, core=.35)
    g.recess(box_pts(c - 22, 26, c + 22, 29), mul=.55, line=0); save(g, 'xo_grenade_emp')


# ------------------------------------------------------------------------------------------- insert, Fuel Pod, serums
def insert():
    """Vanilla's plate shape, but hardened alloy: tempered dark face, hard bright edge, no glowing panel."""
    im = ref('module_insert_tier1'); a = np.asarray(im).astype(float).copy(); l = a[..., :3].mean(2); yy, xx = np.mgrid[:224, :224]; lab = (xx > 82) & (xx < 144) & (yy > 148) & (yy < 188)
    q = Image.new('L', (896, 896), 0); ImageDraw.Draw(q).polygon([(4 * x, 4 * y) for x, y in ((62, 22), (163, 22), (192, 62), (192, 186), (180, 200), (45, 200), (33, 186), (33, 62))], fill=255); inner = np.asarray(q.resize((224, 224), Image.LANCZOS)) / 255.; pl = inner > .5; di = edt(np.pad(np.asarray(q) > 0, 8))[8:-8, 8:-8][::4, ::4] / 4
    e = np.exp(-(di / 3.6) ** 2.2)[..., None]; band = np.exp(-((di - 8) / 5.) ** 2)[..., None]; c = np.array([66, 71, 84.]) * (1 - e) + np.array([138, 144, 154.]) * e; c = c * (1 - band * .5) + np.array([122, 94, 82.]) * band * .5      # tempering colours run from the edge inwards
    l = gf(np.where(lab | (l < 95), np.median(l[pl]), l), 1.2); lum = (l / 128.)[..., None]; a[..., :3] = a[..., :3] * (1 - inner[..., None]) + np.clip(c * np.clip(lum, .3, 2) ** .8, 0, 255) * inner[..., None]; g = base(Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA'))
    ys, xs = np.where(pl); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); m = (x0 + x1) / 2; F = lambda P: [(m + (x1 - x0) / 2 * u, y0 + (y1 - y0) * v) for u, v in P]
    g.recess(F([(-.52, .15), (.52, .15), (.74, .30), (.74, .44), (-.74, .44), (-.74, .30)]), mul=1.18, up=True); g.recess(F([(-.74, .49), (.74, .49), (.74, .66), (.44, .66), (.38, .70), (-.38, .70), (-.44, .66), (-.74, .66)]), mul=1.18, up=True)
    for u, v in ((-.58, .08), (.58, .08), (-.88, .47), (.88, .47), (-.82, .93), (.82, .93)): g.bolt(*F([(u, v)])[0], 3.6, (150, 156, 164))
    for s in (-1, 1): [g.recess(slant_pts(*F([(s * .42 - .16 + i * .11, .21)])[0], *F([(s * .42 - .11 + i * .11, .26)])[0], 4), mul=.55) for i in range(3)]
    g.block(m - 25, 156, m + 25, 184, (34, 35, 38), cut=2); g.mark(m - 19, 161, (12, 5, 18), 2, (196, 198, 200)); g.mark(m - 19, 166, (7, 14, 9), 1.1, (120, 122, 126)); [g.flat(box_pts(m - 13 + i * 9, 171.5, m - 7 + i * 9, 179), (196, 198, 200)) for i in range(4)]; save_keep(g, 'xo_module_insert_tier4')

def pod(g, x0, x1, y, r):
    """Slim drop tank under a flat pylon, nose to the left; fuel stencil, filler cap, small tail fins. No coloured ring: that marks warheads."""
    L = x1 - x0; X = np.linspace(0, 1, 70); f = lambda t: r * np.minimum(np.sqrt(np.clip(1 - (1 - np.clip(t / .34, 0, 1)) ** 2, 0, 1)) ** .9, 1 - .86 * np.clip((t - .62) / .38, 0, 1) ** 1.8)
    for s in (-1, 1): g.shape([(x1 - L * .15, y + s * r * .35), (x1 - L * .045, y + s * r * 1.02), (x1 - L * .005, y + s * r * 1.02), (x1 - L * .02, y + s * r * .2)], (92, 96, 94), bevel=1.4, light=1.1 if s < 0 else .8)
    a, b = x0 + L * .30, x0 + L * .70; g.shape([(a, y - r * .7), (a + 16, y - r * 1.5), (b - 4, y - r * 1.5), (b + 6, y - r * .7)], (74, 78, 80), bevel=2, mottle=.03); g.recess([(a + 24, y - r * 1.34), (b - 12, y - r * 1.34), (b - 9, y - r * 1.08), (a + 19, y - r * 1.08)], mul=.66); [g.dot(q, y - r * 1.21, 1.2) for q in (a + 18, b - 3)]
    g.shape([(x0 + L * t, y - f(t)) for t in X] + [(x0 + L * t, y + f(t)) for t in X[::-1]], (124, 130, 126), bevel=1.6, shade=ROUND, mottle=.02)
    for t in (.33, .62): h = f(np.array(t)); g.recess(box_pts(x0 + L * t, y - h + 1, x0 + L * t + 1.6, y + h - 1), mul=.42, line=0); [g.dot(x0 + L * t + o, y + h * k, .9) for k in (-.6, -.1, .4) for o in (-4, 5.6)]
    g.shape(ell(x0 + L * .27, y - r * .28, 5, 5, 24), (150, 154, 152), bevel=1.4); g.recess(box_pts(x0 + L * .27 - 3, y - r * .28 - .7, x0 + L * .27 + 3, y - r * .28 + .7), mul=.4, line=0)
    t = Image.new('L', (400, 120), 0); ImageDraw.Draw(t).text((4, 4), 'FUEL', fill=255, font=ImageFont.truetype('arialbd.ttf', 88)); t = t.crop(t.getbbox()); h = r * .46 * K; t = t.resize((round(t.width * h / t.height), round(h)), Image.LANCZOS); c = Image.new('RGBA', t.size, (46, 48, 48, 0)); c.putalpha(t.point(lambda v: int(v * .82))); g.comp(c, g.xy(x0 + L * .39, y + r * .02))
    g.recess(box_pts(x0 + L * .385, y + r * .62, x0 + L * .56, y + r * .66), mul=.5, line=0)

def fuel():
    g = Gun((280, 112)); pod(g, 14, 266, 64, 22); save(g, 'xo_fuel_pod')
    g = Gun((248, 165)); pod(g, 10, 238, 90, 21); g.im = g.im.rotate(9, Image.BICUBIC, center=g.xy(124, 86)); save(g, 'aircraft_xo_fuel_pod', halo=False)

COL = {'praetor': (226, 196, 120), 'psyon': (112, 116, 250), 'mantid': (240, 104, 44)}
SER = {'iron_will': 'praetor', 'calm_mind': 'psyon', 'closed_mind': 'psyon', 'spring_legs': 'mantid', 'compound_eyes': 'mantid'}
_sign = P3.sign
def sign(kind, S=512):
    if kind not in SER and kind != 'head': return _sign(kind, S)
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m); f = lambda P: [((x + 1) * S / 2, (y + 1) * S / 2) for x, y in P]
    span = lambda x0, y0, x1, y1: [*f([(x0, y0)])[0], *f([(x1, y1)])[0]]; box = lambda x0, y0, x1, y1, r, v=255: d.rounded_rectangle(span(x0, y0, x1, y1), radius=r * S / 2, fill=v)
    def line(P, w, v=255):
        d.line(f(P), fill=v, width=int(w * S / 2), joint='curve')
        for x, y in (f(P)[0], f(P)[-1]): r = w * S / 4; d.ellipse((x - r, y - r, x + r, y + r), fill=v)
    def head():                                          # profile, facing left
        P = [(-.30, -.86), (.10, -.94), (.48, -.82), (.72, -.50), (.74, -.10), (.58, .24), (.50, .50), (.58, .92), (-.22, .92), (-.24, .62), (-.50, .60), (-.60, .48), (-.56, .30), (-.62, .22), (-.58, .12), (-.76, .02), (-.60, -.28), (-.60, -.56)]
        for _ in range(2): P = [q for (a, b), (c, e) in zip(P, P[1:] + P[:1]) for q in ((a * .75 + c * .25, b * .75 + e * .25), (a * .25 + c * .75, b * .25 + e * .75))]
        d.polygon(f(P), fill=255)
    if kind == 'head': head()
    elif kind == 'iron_will':                            # clenched fist
        for i in range(4): x = -.72 + i * .345; box(x, -.78 + (.07 if i in (0, 3) else 0), x + .30, -.06, .12)
        box(-.72, -.10, .62, .44, .16); box(-.80, -.16, .20, .13, .13, 0); box(-.76, -.12, .16, .09, .10); d.polygon(f([(-.46, .40), (.48, .40), (.42, .94), (-.40, .94)]), fill=255); line([(-.50, .56), (.52, .56)], .07, 0)
    elif kind == 'calm_mind':
        head(); t = np.linspace(-.40, .54, 40)
        for y, a in ((-.52, .10), (-.26, .055), (0, .0)): line([(x, y + a * np.sin((x + .44) * 12.6)) for x in t], .085, 0)
    elif kind == 'closed_mind':                          # padlock in the head
        head(); d.arc(span(-.14, -.72, .30, -.14), 180, 360, fill=0, width=int(.11 * S / 2)); d.rectangle(span(-.14, -.44, -.03, -.24), fill=0); d.rectangle(span(.19, -.44, .30, -.24), fill=0); box(-.26, -.30, .42, .18, .06, 0); d.ellipse(span(.0, -.17, .16, -.01), fill=255); d.polygon(f([(.05, -.08), (.11, -.08), (.14, .10), (.02, .10)]), fill=255)
    elif kind == 'spring_legs':                          # loaded coil and arrow
        for i in range(4):
            y = .70 - i * .24; line([(-.44, y), (.44, y - .12)], .115)
            if i < 3: line([(.44, y - .12), (-.44, y - .24)], .045)
        box(-.60, .80, .60, .95, .05); d.polygon(f([(0, -.96), (.46, -.52), (.17, -.52), (.17, -.28), (-.17, -.28), (-.17, -.52), (-.46, -.52)]), fill=255)
    else:                                                # two faceted insect eyes
        r = .15
        for s in (-1, 1):
            for j in range(-6, 7):
                for i in range(-6, 7):
                    x, y = (i + (j % 2) / 2) * r * 1.80, j * r * 1.56; u, v = x * np.cos(.42) + y * np.sin(.42), -x * np.sin(.42) + y * np.cos(.42)
                    if (u / .47) ** 2 + (v / .80) ** 2 < .92: d.polygon(f([(s * (.50 + x + r * .86 * np.cos(q)), y + .08 + r * .86 * np.sin(q)) for q in np.arange(6) * np.pi / 3 + np.pi / 6]), fill=255)
            line([(s * .10, -.62), (s * .26, -.94)], .06)
    return m

def serums(): P3.sign = sign; P3.SPECIES.update(COL); P3.SERUMS.update(SER); [P3.serum(k) for k in SER]


# --------------------------------------------------------------------------------------------------------- armours
def save_arm(g, al, name): g.im.putalpha(Image.fromarray(np.minimum(np.asarray(al), np.asarray(g.im.getchannel('A'))))); save(g, name, halo=False)

def alphawolf():
    """Guardian with every extra plate, tempered blue-black; closed helmet, chest shells and laminated pauldrons, bone-white claw marks."""
    L = lambda p: layer(p, 770, 378, 250.5); hc = 124
    def plate(c): l = c.mean(2, keepdims=True); t = np.clip((l - 10) / 95, 0, 1.3); return (12 + 88 * t ** .95) * np.array([.94, .98, 1.06])
    a = tone(ref('soldier_armour_guardian'), plate)
    for p in ('armour', 'helmet'): a.alpha_composite(tone(L(f'guardian_extra_armour^default^{p}'), plate))
    g = base(a); al = g.im.getchannel('A').copy(); T = (78, 84, 94); E = (140, 147, 158)
    for s in (-1, 1):
        X = lambda P: [(hc + s * p, v) for p, v in P]; q = 1.06 if s < 0 else .86
        g.shape(X([(20, 78), (50, 71), (56, 86), (52, 110), (30, 118), (18, 110)]), T, bevel=2.8, light=q, mottle=.03); g.recess(X([(26, 85), (47, 79), (51, 90), (47, 105), (31, 111), (25, 105)]), mul=.74); g.bolt(hc + s * 49, 77, 2.2, E); g.bolt(hc + s * 24, 113, 2.2, E)
        g.shape(X([(16, 121), (48, 114), (44, 142), (15, 148)]), T, bevel=2.4, light=q * .84, mottle=.03)
        for dy, k in ((34, .74), (17, .88), (0, 1)): g.shape(X([(60, 60 + dy), (80, 53 + dy), (103, 65 + dy), (113, 85 + dy), (108, 96 + dy), (88, 86 + dy), (64, 80 + dy)]), T, bevel=2.6, light=q * k, mottle=.03)
        g.recess(X([(68, 64), (80, 59.5), (97, 69), (103, 82), (87, 76), (70, 73)]), mul=.70)
        for i in range(3): g.shape(X([(73 + i * 8, 63.5 + i * 3.4), (76.5 + i * 8, 64.6 + i * 3.4), (74.5 + i * 8, 72.5 + i * 3), (71 + i * 8, 71.5 + i * 3)]), (196, 192, 176), bevel=.6, ao=.2, rim=.6)
        g.dot(hc + s * 64, 68, 1.3); g.dot(hc + s * 106, 88, 1.3)
    g.shape([(hc - 13, 74), (hc + 13, 74), (hc + 16, 112), (hc, 126), (hc - 16, 112)], (60, 65, 74), bevel=2.8, mottle=.03); g.recess([(hc - 7, 82), (hc + 7, 82), (hc + 9, 108), (hc, 116), (hc - 9, 108)], mul=.66); save_arm(g, al, 'soldier_armour_xo_alphawolf')

def ripper():
    """Colossus carried by Andron motors: scorched bare metal, copper-brown plates, motor hubs and pistons on both shoulders, visor cut to a slit."""
    a = np.asarray(ref('soldier_armour_colossus')).astype(float).copy(); c = a[..., :3]; l = c.mean(2, keepdims=True); hot = np.clip((c[..., 0] - np.maximum(c[..., 1], c[..., 2]) - 60) / 50, 0, 1)[..., None]
    yy, xx = np.mgrid[:165, :248]; u = np.abs(xx - 124); q = Image.new('L', (248, 165), 0); ImageDraw.Draw(q).polygon([(84, 126), (103, 108), (138, 108), (156, 126), (148, 143), (134, 146), (106, 146), (92, 143)], fill=255); pl = gf((((yy > 88) & (u > 72)) | (np.asarray(q) > 0)).astype(float), .7)[..., None]
    o = l * 1.10 * np.array([1.06, 1.0, .92]) * (1 - pl) + l * 1.12 * np.array([1.42, .92, .64]) * pl; a[..., :3] = o * (1 - hot) + c.max(2, keepdims=True) * hot * np.array([1.0, .62, .18])
    g = base(Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')); al = g.im.getchannel('A').copy(); M, D_ = (118, 116, 112), (58, 57, 56)
    g.shape([(82, 37), (166, 37), (160, 45), (88, 45)], D_, bevel=1.4); g.shape([(88, 53), (160, 53), (152, 63), (96, 63)], D_, bevel=1.4)
    for s in (-1, 1):
        X = lambda P: [(124 + s * p, v) for p, v in P]; q = 1.05 if s < 0 else .86; hx = 124 + s * 86
        g.shape(X([(40, 84), (47, 80), (62, 112), (55, 117)]), D_, bevel=2, light=q); g.shape(X([(44, 88), (48, 86), (56, 104), (52, 106)]), (176, 178, 178), bevel=1.2, light=q); g.cyl(min(124 + s * 50, 124 + s * 64), 112, max(124 + s * 50, 124 + s * 64), 122, M)       # piston
        cable(g, [(124 + s * 56, 80), (124 + s * 70, 70), (hx, 82)], 2.6, (50, 48, 47))
        g.shape(ell(hx, 100, 23, 23), M, bevel=3.4, light=q, mottle=.03); g.shape(ell(hx, 100, 16.5, 16.5), D_, bevel=2, ao=0); g.shape(ell(hx, 100, 9, 9), (150, 92, 58), bevel=2.4, light=q)
        for v in np.arange(8) * np.pi / 4: g.bolt(hx + 19.6 * np.cos(v), 100 + 19.6 * np.sin(v), 1.7, D_)
        for v in np.arange(6) * np.pi / 3 + .3: X_, Y_ = hx + 12.6 * np.cos(v), 100 + 12.6 * np.sin(v); g.slot(X_ - 1.3, Y_ - 1.3, X_ + 1.3, Y_ + 1.3)
        for i in range(3): g.flat(X([(98 + i * 7, 134 + i * 2), (101.5 + i * 7, 135 + i * 2), (97 + i * 7, 147 + i * 2), (93.5 + i * 7, 146 + i * 2)]), (198, 156, 48))
    save(g, 'soldier_armour_xo_ripper', halo=False)


# ---------------------------------------------------------------------------------------------------------- awards
GOLD, SILV = (212, 160, 74), (164, 172, 188)

def card(f, e, m):
    """Vanilla's black card with a ribbon: field, edge, centre stripe."""
    v = np.asarray(ref('medal_citation_bravery')).copy(); v[..., :3] = 0; g = base(Image.fromarray(v, 'RGBA')); c = 60
    P = [(23, 7), (97, 7), (97, 29), (c + 7, 47), (c - 7, 47), (23, 29)]; g.shape(P, f, bevel=1, wear=0, shade=lambda t: 1.16 - .36 * t, ao=0)
    for s in (-1, 1): g.flat([(c + s * 36.4, 7.8), (c + s * 30, 7.8), (c + s * 30, 32.4), (c + s * 36.4, 28.8)], e)
    g.flat([(c - 6, 7.8), (c + 6, 7.8), (c + 6, 46), (c - 6, 46)], m); g.recess(box_pts(23, 7, 97, 11), P, mul=.72, line=0); return g

def ringlet(g, col, y=53): g.shape(ell(60, y, 8.7, 6, 40), col, bevel=.9, holes=[ell(60, y, 5.5, 3.8, 40)], ao=0); g.shape(ell(60, y + 6, 4.4, 4.4, 20), col, bevel=1.4, ao=0)

def emboss(g, m, x, y, r, col):                          # raised relief from a soft mask
    w = round(2 * r * K); a = np.asarray(m.resize((w, w), Image.LANCZOS)).astype(float) / 255; X, Y = g.xy(x - r, y - r); gy, gx = np.gradient(gf(a, 1.6)); e = np.clip((gy + .5 * gx) * 9, -1, 1); g.shadow(a, (X, Y), .5)
    b = np.asarray(g.im.crop((X, Y, X + w, Y + w))).astype(float).copy(); c = np.array(col, float) * (1.0 + .55 * e)[..., None]; b[..., :3] = b[..., :3] * (1 - a[..., None]) + np.clip(c, 0, 255) * a[..., None]; g.im.paste(Image.fromarray(b.clip(0, 255).astype(np.uint8), 'RGBA'), (X, Y))

def save_card(g, n):
    a = np.asarray(g.im.crop((*g.xy(0, 0), *g.xy(120, 180))).resize((120, 180), Image.LANCZOS)).copy(); a[..., 3] = np.asarray(ref('medal_citation_bravery'))[..., 3]; Image.fromarray(a, 'RGBA').save(OUT / f'{n}_large.png'); Image.fromarray(a, 'RGBA').resize((60, 90), Image.LANCZOS).save(OUT / f'{n}.png')      # 60x90 is vanilla's usual size

def clear_mind():
    """Silver rayed star, a head in profile on dark violet enamel with a gold star of clarity in it."""
    g = card((226, 226, 230), (70, 60, 128), (70, 60, 128)); ringlet(g, SILV); x, y = 60, 117
    for i in range(24): v = i * np.pi / 12; k = 52 if i % 2 == 0 else 47; g.shape([(x + 30 * np.cos(v - .15), y + 30 * np.sin(v - .15)), (x + k * np.cos(v), y + k * np.sin(v)), (x + 30 * np.cos(v + .15), y + 30 * np.sin(v + .15))], SILV, bevel=1.4, wear=0, ao=.2, light=1.1 - .25 * np.sin(v))
    disc(g, x, y, 38, SILV, bevel=3, wear=0); disc(g, x, y, 31.5, (58, 52, 106), bevel=1.6, ao=0, wear=0, shade=lambda t: 1.35 - .6 * t); emboss(g, sign('head'), x + 1, y + 1, 24, (206, 212, 224))
    g.shape([(x + 4 + q * np.cos(v), y - 7 + q * np.sin(v)) for i in range(16) for v, q in ((i * np.pi / 8, 9.5 if i % 2 == 0 else 4),)], GOLD, bevel=1, wear=0); save_card(g, 'medal_xo_clear_mind')

def guardian_angel():
    """Gold wings behind a white enamel shield with a plain green cross."""
    g = card((34, 104, 84), (226, 226, 220), (226, 226, 220)); ringlet(g, GOLD); x, y = 60, 96
    for s in (-1, 1):
        for i, (ln, an) in enumerate(((45, 50), (48, 36), (48, 22), (46, 8), (43, -7), (37, -24))):      # feathers
            v = np.radians(an); px, py = x + s * 8, y + 10 + i * 4; u = (s * np.cos(v), -np.sin(v)); n = (-u[1], u[0]); w = 7; f = lambda a, b: (px + u[0] * ln * a + n[0] * w * b, py + u[1] * ln * a + n[1] * w * b)
            g.shape([f(0, -.8), f(.6, -1), f(.9, -.6), f(1, 0), f(.9, .6), f(.6, 1), f(0, .8)], GOLD, bevel=1.6, wear=0, light=1.12 - .05 * i, ao=.55)
    sh = lambda k: [(x + a * k, y + 6 + b * k) for a, b in ((-1, -1), (0, -1.16), (1, -1), (.98, .15), (.62, .78), (0, 1.22), (-.62, .78), (-.98, .15))]; h = y + 5
    g.shape(sh(31), GOLD, bevel=3, wear=0); g.shape(sh(25), (222, 222, 216), bevel=1.8, ao=0, wear=0); p, q = 5.2, 14.5; g.shape([(x - p, h - q), (x + p, h - q), (x + p, h - p), (x + q, h - p), (x + q, h + p), (x + p, h + p), (x + p, h + q), (x - p, h + q), (x - p, h + p), (x - q, h + p), (x - q, h - p), (x - p, h - p)], (30, 112, 86), bevel=1.6, wear=0, ao=.3)
    save_card(g, 'medal_xo_guardian_angel')


E_, W_, A_, M_ = 'strategy/ui/engineering/', 'groundcombat/ui/item/weapon/', 'groundcombat/ui/item/ammo/', 'strategy/ui/medals/'; HEVY = ('fusion', 'incendiary', 'stun')
GROUPS = {'rounds': (lambda: [rounds(k) for k in HEVY], {f'xo_hevy_{k}': A_ for k in HEVY}), 'grenades': (lambda: (incendiary(), emp()), {'xo_grenade_incendiary': W_, 'xo_grenade_emp': W_}),
          'insert': (insert, {'xo_module_insert_tier4': W_}), 'fuel': (fuel, {'xo_fuel_pod': 'strategy/ui/aircraft_weapons/', 'aircraft_xo_fuel_pod': E_}), 'serums': (serums, {f'xo_serum_{k}': E_ for k in SER}),
          'armour': (lambda: (alphawolf(), ripper()), {'soldier_armour_xo_alphawolf': E_, 'soldier_armour_xo_ripper': E_}), 'awards': (lambda: (clear_mind(), guardian_angel()), {f'medal_xo_{k}': M_ for k in ('clear_mind', 'clear_mind_large', 'guardian_angel', 'guardian_angel_large')})}
PEERS = {'xo_hevy_fusion': 'ammo_grenade_alenium', 'xo_hevy_incendiary': 'ammo_grenade_frag', 'xo_hevy_stun': 'ammo_grenade_stun', 'xo_grenade_incendiary': 'grenade_smoke', 'xo_grenade_emp': 'grenade_electroshock', 'xo_module_insert_tier4': 'module_insert_tier4', 'xo_fuel_pod': 'fueltank',
         'aircraft_xo_fuel_pod': 'aircraft_missile_tier2', 'soldier_armour_xo_alphawolf': 'soldier_armour_guardian', 'soldier_armour_xo_ripper': 'soldier_armour_colossus', 'medal_xo_clear_mind_large': 'medal_citation_bravery', 'medal_xo_clear_mind': 'medal_gallantry_citation', 'medal_xo_guardian_angel_large': 'medal_citation_bravery', 'medal_xo_guardian_angel': 'medal_cruxsolaris'}

def sheet():
    names = [n for _, f in GROUPS.values() for n in f]; S = Image.new('RGBA', (4 * 580, 5 * 256), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        x, y = i % 4 * 580, i // 4 * 256; p = REF.get(PEERS.get(n)) or R / 'art/xo_slice3_items/icons/xo_serum_dense_nerves.png'
        for q, o, c in ((p, 4, (170, 170, 170)), (OUT / f'{n}.png', 290, 'white')): S.alpha_composite(Image.open(q).convert('RGBA'), (x + o, y + 2)); d.text((x + o + 2, y + 238), q.stem, fill=c)
    S.convert('RGB').save(R / 'art/xo_slice4_items/renders/slice4_pictures_vs_vanilla.png')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ns = ap.parse_args(); n = 0
    for k, (fn, files) in GROUPS.items():
        gunkit.RNG = np.random.default_rng(17)
        if not ns.only or k in ns.only.split(','): fn()
        for f, t in files.items():
            if ns.install: q = R / ns.install / 'texture' / t; q.mkdir(parents=True, exist_ok=True); shutil.copy2(OUT / f'{f}.png', q / f'{f}.png'); n += 1
    sheet()
    if ns.install: print('installed', n)
