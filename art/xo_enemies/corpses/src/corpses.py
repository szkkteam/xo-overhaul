"""Corpse and captive pictures of the slice 3 enemies, painted over the vanilla picture of the same body, and the Jackal project picture.

  python art/xo_enemies/corpses/src/corpses.py [--install mods/_xo_next]

File name = species^group^ArmorID^dead|stunned^ethnicity^gender: the game looks the picture up by that name when a unit falls.
Caller and Andron warrior are found that way. Stalker and Shield-bearer share their ArmorID with vanilla units, so they use names of
their own (xo_wraith_stalker, xo_shieldbearer); overwriting the vanilla name would repaint every Wraith warrior and Brute soldier.
"""
import argparse, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
R = Path(__file__).resolve().parents[4]; H = R / 'art/xo_enemies/corpses'; A = R / 'reference/assets/texture'; C = A / 'groundcombat/ui/item/corpse'; E = A / 'strategy/ui/engineering'
rng = np.random.default_rng(5)
def load(p): return np.asarray(Image.open(p).convert('RGBA')).astype(float).copy()
def van(n): return load(C / f'{n}^default^default.png')
def out(a, n): Image.fromarray(a.clip(0, 255).round().astype(np.uint8), 'RGBA').save(H / f'icons/{n}.png')
def poly(shape, pts, soft=.6):
    m = Image.new('L', (shape[1] * 4, shape[0] * 4)); ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in pts], fill=255); return gf(np.asarray(m.resize((shape[1], shape[0]), Image.LANCZOS)) / 255., soft)
def mix(a, col, m): a[..., :3] = a[..., :3] * (1 - m[..., None]) + col * m[..., None]
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def andron():
    """Copper Matergy plates and a hot line in the open joints."""
    a = van('andron^default^andron_tier2^dead'); r, g, b = a[..., 0], a[..., 1], a[..., 2]; l = a[..., :3].mean(2); blue = smooth(b - r, 6, 26); m = np.zeros(l.shape); s = l.shape
    for P in ([(99, 28), (120, 27), (139, 50), (148, 84), (140, 97), (110, 93), (103, 82), (112, 80), (134, 84), (131, 62), (121, 48), (101, 46)],       # shoulder guard
              [(27, 34), (50, 30), (49, 38), (27, 43)], [(27, 48), (46, 44), (45, 49), (28, 53)],                                                        # helmet bands
              [(68, 165), (96, 165), (103, 187), (78, 193)], [(97, 244), (132, 250), (126, 262), (93, 257)], [(143, 242), (170, 246), (168, 256), (143, 253)],      # knee, shins
              [(118, 124), (160, 122), (160, 134), (122, 135)], [(144, 158), (160, 156), (158, 178), (142, 179)]): m = np.maximum(m, poly(s, P, .5))
    m *= blue; edge = np.clip(gf(m, 1.0) * (1 - m) * 2.2, 0, 1) * blue; cu = np.clip(255 * (l[..., None] * 1.55 / 255) ** .95 * np.array([1.24, .74, .47]), 0, 255); mix(a, cu, m); a[..., :3] *= (1 - .45 * edge)[..., None]
    im = Image.new('L', (s[1] * 4, s[0] * 4)); d = ImageDraw.Draw(im)
    for P in ([(108, 98), (111, 106), (118, 113), (121, 121)], [(66, 150), (90, 153), (118, 156)]): d.line([(x * 4, y * 4) for x, y in P], fill=255, width=6, joint='curve')
    h = np.asarray(im.resize((s[1], s[0]), Image.LANCZOS)) / 255.; al = a[..., 3] / 255; a[..., :3] += (gf(h, 2.2) * 1.2 * al)[..., None] * np.array([255, 110, 25]); mix(a, np.array([255, 160, 80.]), h * al * .8); out(a, 'andron^default^andron_tier2^dead^default^default')

def caller():
    """Purple jumpsuit: suit mask from the bloodless red picture, so wounds keep their colour."""
    st = van('psyon^default^psyon_jumpsuit_red^stunned'); m = smooth(st[..., 0] - np.maximum(st[..., 1], st[..., 2]), 45, 85)
    for k in ('stunned', 'dead'):
        a = van(f'psyon^default^psyon_jumpsuit_red^{k}'); keep = 1 - smooth(st[..., 0] - a[..., 0], 45, 110) if k == 'dead' else 1; v = a[..., :3].max(2); q = m * keep
        if k == 'dead': q = np.maximum(q, smooth(a[..., 0] - np.maximum(a[..., 1], a[..., 2]), 105, 140))
        t = (v / 255.)[..., None]; mix(a, np.clip(np.array([176, 84, 214]) * t ** .95 + 40 * t ** 5, 0, 255), q); out(a, f'psyon^default^psyon_jumpsuit_purple^{k}^default^default')

def stalker():
    """Near-black armour, body half lost in a failing cloak field: transparent bands, shifted slices, cold rim light."""
    for k in ('dead', 'stunned'):
        a = van(f'wraith^default^wraith_warrior^{k}'); Hh, W = a.shape[:2]; r, g, b = a[..., 0], a[..., 1], a[..., 2]; l = a[..., :3].mean(2); al = a[..., 3] / 255
        green = smooth(g - np.maximum(r, b), 2, 16); mix(a, l[..., None] * .74 * np.array([.90, .96, 1.12]), green); lamp = smooth(b, 140, 205) * smooth(b - r, 40, 90); a[..., :3] *= (.70 + .30 * lamp)[..., None]
        yy, xx = np.mgrid[:Hh, :W].astype(float); body = al > .85; f = gf(np.random.default_rng(9).normal(size=(Hh, W)), 26); f /= f.std()
        c = smooth(f * .35 + (yy - 150) / 62 + (60 - xx) / 90, -.35, 1.35)                                                          # the field holds on legs, tail and back
        o = a.copy()
        for y in range(Hh):                                                                                                        # refraction: slices slide sideways
            dx = int(round(4.2 * np.sin(y / 5.3) * np.sin(y / 17.) * c[y].mean() * 1.6))
            if dx: s = np.roll(a[y], dx, 0); q = c[y][:, None]; o[y] = a[y] * (1 - q) + s * q
        a = o; al = a[..., 3] / 255; inn = edt(al > .55); rim = np.exp(-((inn - 1.4) / 1.1) ** 2) * (inn > 0); scan = .5 + .5 * np.sin(yy * 2 * np.pi / 4 + np.sin(xx / 11.))
        hexa = np.maximum.reduce([np.abs(np.sin((xx * np.cos(t) + yy * np.sin(t)) * np.pi / 11.)) for t in (0, np.pi / 3, 2 * np.pi / 3)]); hexa = smooth(hexa, .985, 1.0)
        solid = np.clip(al * 1.3 - .3, 0, 1); a[..., :3] += ((rim * .42 + hexa * .16 + scan * .13 + .05) * c * solid)[..., None] * np.array([80, 170, 215]); a[..., :3] += (rim * (1 - c) * .16 * solid)[..., None] * np.array([90, 170, 230])
        a[..., 3] *= 1 - c * (.34 + .26 * scan) * (1 - rim * .6); out(a, f'wraith^default^xo_wraith_stalker^{k}^default^default')

def bearer():
    s = Image.open(H / 'raw/shield_-32.png').convert('RGBA'); s = s.crop(s.getchannel('A').getbbox()); h = 154 * 4; s = s.resize((round(s.width * h / s.height), h), Image.LANCZOS); W = s.width
    crack = [(W * .52, -9), (W * .60, h * .10), (W * .53, h * .19), (W * .70, h * .27), (W * .66, h * .36), (W * .83, h * .40), (W + 9, h * .47)]                      # upper right corner broken off
    big = Image.new('L', s.size); ImageDraw.Draw(big).polygon(crack + [(W + 9, h + 9), (-9, h + 9), (-9, -9)], fill=255); sml = Image.new('L', s.size); ImageDraw.Draw(sml).polygon(crack + [(W + 9, -9)], fill=255); A_ = np.asarray(s).astype(float)
    def piece(mask, ang):
        a = A_.copy(); mk = np.asarray(mask) / 255.; a[..., 3] *= mk; di = edt(mk > .5) / 4; near = np.exp(-(di / 2.2) ** 2) * (di > 0); a[..., :3] = a[..., :3] * (1 - .75 * near[..., None]) + (np.exp(-((di - .8) / .5) ** 2) * (di > 0))[..., None] * np.array([150, 160, 178])      # burnt break, bright lip
        a[..., :3] = a[..., :3] * .86 + 4; return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA').rotate(ang, Image.BICUBIC, expand=True)
    for k in ('dead', 'stunned'):
        a = van(f'brute^default^large_light^{k}'); base = Image.fromarray(a.astype(np.uint8), 'RGBA').resize((900, 1200), Image.LANCZOS)
        for mask, ang, cx, cy in ((big, 13, 66, 216), (sml, -34, 142, 262)):
            p = piece(mask, ang); b = p.getchannel('A').getbbox(); p = p.crop(b); L = Image.new('RGBA', base.size); L.paste(p, (cx * 4 - p.width // 2, cy * 4 - p.height // 2)); q = np.asarray(L).astype(float); qa = q[..., 3] / 255
            sh = np.roll(np.roll(gf(qa, 11), 12, 0), 8, 1); o = np.asarray(base).astype(float).copy(); o[..., :3] *= (1 - .62 * sh)[..., None]                       # shadow on the body
            ln = np.clip(gf(qa, 2.4) * 2.6, 0, 1); al = np.maximum(o[..., 3] / 255, ln); o[..., :3] = o[..., :3] * (o[..., 3] / 255 / np.maximum(al, 1e-3))[..., None] * (1 - ln)[..., None] + 14 * ln[..., None]; o[..., 3] = al * 255      # dark outline like vanilla
            base = Image.alpha_composite(Image.fromarray(o.clip(0, 255).astype(np.uint8), 'RGBA'), L)
        out(np.asarray(base.resize((225, 300), Image.LANCZOS)).astype(float), f'brute^default^xo_shieldbearer^{k}^default^default')

def jackal():
    """Defender body as a light carrier: tan webbing, dark cloth, bare alloy inserts."""
    a = load(E / 'soldier_armour_combat.png'); s = a.shape[:2]; r, g, b = a[..., 0], a[..., 1], a[..., 2]; l = a[..., :3].mean(2); yy, xx = np.mgrid[:s[0], :s[1]]
    cloth = smooth(b - r, 8, 20); mark = smooth(r - b, 28, 55); face = poly(s, [(92, 0), (155, 0), (152, 14), (147, 24), (148, 40), (138, 62), (110, 62), (100, 40), (100, 24), (94, 14)], .8) * (1 - cloth)
    vest = (1 - cloth) * (1 - face) * (1 - mark) * smooth(l, 20, 34); tan = np.clip(255 * (l / 255) ** .80 * 1.32, 0, 255)[..., None] * np.array([1.10, .95, .70]); mix(a, tan, vest); mix(a, l[..., None] * .62 * np.array([.98, 1, 1.10]), cloth)
    ins = poly(s, [(64, 93), (92, 85), (102, 96), (145, 96), (154, 85), (183, 93), (182, 102), (170, 133), (161, 143), (85, 143), (76, 133), (64, 102)], .5) * (1 - poly(s, [(110, 119), (136, 119), (136, 146), (110, 146)], .5))
    for sx in (1, -1): X = lambda P: [(123.5 + sx * p, q) for p, q in P]; ins = np.maximum(ins, poly(s, X([(72, 66), (86, 60), (97, 74), (92, 84), (78, 82)]), .5))                    # shoulder inserts
    ins *= 1 - mark; al_ = np.clip((l - 12) * 2.15 + 22, 0, 235) * (1.10 - .26 * smooth(yy, 90, 145)) * (1 + .13 * np.exp(-((xx - 92 + (yy - 118) * .5) / 9.) ** 2) + .09 * np.exp(-((xx - 158 + (yy - 118) * .5) / 6.) ** 2))      # polished alloy
    mix(a, al_[..., None] * np.array([.95, .99, 1.05]), ins); out(a, 'soldier_armour_xo_jackal')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ns = ap.parse_args(); [f() for f in (andron, caller, stalker, bearer, jackal)]; I = H / 'icons'; q = '^default^default.png'
    rows = [[C / f'andron^default^andron_tier2^dead{q}', I / f'andron^default^andron_tier2^dead{q}'], [C / f'psyon^default^psyon_jumpsuit_red^stunned{q}', *[I / f'psyon^default^psyon_jumpsuit_purple^{k}{q}' for k in ('stunned', 'dead')]],
            [C / f'wraith^default^wraith_warrior^dead{q}', *[I / f'wraith^default^xo_wraith_stalker^{k}{q}' for k in ('dead', 'stunned')]], [C / f'brute^default^large_light^dead{q}', *[I / f'brute^default^xo_shieldbearer^{k}{q}' for k in ('dead', 'stunned')]],
            [E / 'soldier_armour_combat.png', I / 'soldier_armour_xo_jackal.png', H.parents[1] / 'xo_slice3_items/icons/soldier_armour_xo_buzzard.png']]
    lab = ['vanilla | Andron warrior', 'vanilla | Psyon Caller captive, corpse', 'vanilla | Wraith Stalker corpse, stunned', 'vanilla | Shield-bearer corpse, stunned', 'vanilla Defender | Jackal | (Buzzard)']
    S = Image.new('RGBA', (6 * 240, 2 * 330 + 200), (40, 44, 52, 255)); d = ImageDraw.Draw(S); x = y = 0
    for r, t in zip(rows, lab):
        w = 252 if 'Jackal' in t else 236
        if x + w * len(r) > S.width: x = 0; y += 330
        d.text((x + 4, y + 4), t, fill='white')
        for p in r: S.alpha_composite(Image.open(p).convert('RGBA'), (x + 4, y + 22)); x += w
    S.convert('RGB').save(H / 'renders/corpses_vs_vanilla.png')
    if ns.install:
        for p in I.glob('*.png'): t = R / ns.install / 'texture' / ('strategy/ui/engineering' if 'armour_xo' in p.name else 'groundcombat/ui/item/corpse'); t.mkdir(parents=True, exist_ok=True); shutil.copy2(p, t / p.name)
        print('installed', len(list(I.glob('*.png'))))
