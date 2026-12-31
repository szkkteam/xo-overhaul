"""Slice 4 project pictures: four-hardpoint airframes, fusion rocket pod, core strip projects, droid guns, Andron Elite wreck.  (Droid: droid_projects.py)

  python art/xo_slice4_items/slice4_projects.py [--only air,rockets,strips,droidguns,elite] [--install mods/<mod>]
"""
import argparse, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / 'art/xo_slice4_items'), str(R / 'art/xo_enemies/corpses/src')]
from slice4_pictures import *
V = R / 'reference/assets/texture'; OUTP = R / 'art/xo_slice4_items/icons'; VREF = R / 'art/_reference/slice4/texture'
def vref(rel): p = VREF / rel; return Image.open(p if p.exists() else V / rel).convert('RGBA')
def arr(im): return np.asarray(im).astype(float).copy()
def pic(a): return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), 'RGBA')

# ------------------------------------------------------------------------------------------------------- airframes
def missile(L, r, nose, s=4):
    """Top view of a missile, nose to the right, drawn s times larger."""
    W, H = int(L * s), int(r * 5 * s); yy, xx = np.mgrid[:H, :W].astype(float); c = H / 2; t = xx / W; rr = r * s * np.clip(np.sqrt(np.clip((1 - t) / .12, 0, 1)), 0, 1); d = (yy - c) / np.maximum(rr, 1e-3); body = np.abs(d) < 1
    sh = .52 + .72 * np.exp(-((d + .35) / .42) ** 2); a = np.zeros((H, W, 4)); col = np.where((t > .86)[..., None], np.array(nose), np.where(((t > .66) & (t < .70))[..., None], np.array([196, 150, 56]), np.array([190, 192, 190]))); a[..., :3] = col * sh[..., None]; a[..., 3] = 255 * body
    m = Image.new('L', (W, H)); q = ImageDraw.Draw(m)
    for k in (-1, 1):
        for x0, x1, f in ((.02, .14, 2.2), (.44, .56, 1.7)): q.polygon([(x0 * W, c + k * r * s * .6), (x0 * W, c + k * r * s * f), (x1 * W - W * .05, c + k * r * s * f), (x1 * W, c + k * r * s * .6)], fill=255)
    fin = (np.asarray(m) > 0) & ~body; a[fin] = (112, 116, 118, 255); full = a[..., 3] > 0; e = edt(np.pad(full, 1))[1:-1, 1:-1]; a[..., :3] *= np.clip(.25 + e / (s * 1.3), 0, 1)[..., None]; return pic(a)

HARD = {1: ((200, 285), (150, 44, 36)), 2: ((165, 245), (196, 120, 40)), 3: ((142, 218), (60, 62, 66))}      # rows of the upper wing in the portrait, colour of the nose
def aircraft(tier):
    """Missiles hang under the wing (drawn first), so only their front stands out ahead of the leading edge; bolted plates over the four hardpoints."""
    big = vref(f'strategy/ui/aircraft/portrait/normal/interceptor_tier{tier}.png'); small = vref(f'strategy/ui/engineering/interceptor_tier{tier}.png'); rows, nose = HARD[tier]
    ext = lambda im: (lambda ys: (ys.min(), ys.max()))(np.where((np.asarray(im)[..., 3] > 200).sum(1) > 3)[0]); b0, b1 = ext(big); s0, s1 = ext(small); kk = (s1 - s0) / (b1 - b0)
    for im, k, top, bot, grow, z, name in ((big, 1, b0, b1, 1, 1, f'hangar_portraits/xo_interceptor_tier{tier}_hp4'), (small, kk, s0, s1, 1.35, 4, f'xo_interceptor_tier{tier}_hp4')):
        solid = np.asarray(im)[..., 3] > 200; under = Image.new('RGBA', (im.width * z, im.height * z)); over = under.copy(); od = ImageDraw.Draw(over); u = k * z * grow; ms = missile(210 * u / 4, 11 * u / 4, nose, 4); w = lambda v: max(1, round(v * u))
        for r in rows:
            for s in (1, -1):
                y = top + (r - b0) * k if s > 0 else bot - (r - b0) * k; edge = np.where(solid[int(round(y))])[0].max(); x, y = (edge + 78 * k * grow) * z, y * z; 
                if im is small: under.alpha_composite(ms, (int(x - ms.width), int(y - ms.height / 2)))      # hangar portrait: plates only, the player picks the weapons
                pw, ph, px = 78 * u, 20 * u, x - 150 * u; P = [(px + pw * a, y + ph * b) for a, b in ((-.5, -.35), (-.38, -.5), (.38, -.5), (.5, -.35), (.5, .35), (.38, .5), (-.38, .5), (-.5, .35))]
                od.polygon(P, fill=(78, 82, 86, 255), outline=(22, 23, 25, 255), width=w(2.4)); od.line([P[1], P[2]], fill=(146, 152, 156, 255), width=w(2)); od.rectangle((px - pw * .16, y - ph * .10, px + pw * .16, y + ph * .10), fill=(196, 124, 40, 255))
                for q in (-.34, .34): b = 2.6 * u; od.ellipse((px + pw * q - b, y - b, px + pw * q + b, y + b), fill=(168, 172, 176, 255))
        if z > 1: under, over = under.resize(im.size, Image.LANCZOS), over.resize(im.size, Image.LANCZOS)
        a = arr(im); o = arr(over); o[..., 3] *= np.clip((a[..., 3] - 180) / 60, 0, 1); m = arr(under); sh = np.roll(np.roll(gf(m[..., 3] / 255, 7 * k + .6), int(-9 * k), 0), int(-9 * k), 1); S = np.zeros(a.shape); S[..., 3] = sh * 120      # same shadow side as vanilla
        near = gf((a[..., 3] > 200).astype(float), 6 * k + .5); m[..., :3] *= (1 - .6 * near)[..., None]; soft = a.copy(); soft[..., 3] = np.where(a[..., 3] > 200, 0, a[..., 3]); hull = a.copy(); hull[..., 3] = np.where((a[..., 3] > 200) | (m[..., 3] < 40), a[..., 3], np.where(a[..., 3] > 150, a[..., 3], 0))
        q = Image.new('RGBA', im.size)
        for L in (S, soft, m, hull, o): q.alpha_composite(pic(L))
        q.save(OUTP / f'{name}.png')

# ------------------------------------------------------------------------------------------------------ rocket pod
def rockets():
    """Vanilla uses one file for the plasma and the fusion pod. Ours: graphite pod, white double band, white-hot tips in black collars."""
    im = vref('groundcombat/ui/item/weapon/vehicle/vehicle_rocket_fusion.png'); a = arr(im); c = a[..., :3]; r, g, b = c[..., 0], c[..., 1], c[..., 2]; l = c.mean(2); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    tip = np.clip((g - np.maximum(r, b) - 45) / 50, 0, 1); grn = np.clip((g - b - 4) / 12, 0, 1) * np.clip((g - r + 8) / 8, 0, 1) * (1 - tip); front = xx < 232; col = front & (l > 80) & (grn < .5) & (tip < .1) & (np.abs(r - b) < 14)
    hull = l[..., None] * np.array([.70, .74, .80]); c = c * (1 - grn[..., None]) + hull * grn[..., None]; c = np.where(col[..., None], c * .42, c)
    v = np.clip((l - 40) / 120, 0, 1.2)[..., None]; hot = np.array([150, 214, 160]) * (.35 + .75 * v) + np.array([110, 60, 100]) * np.clip(v - .35, 0, 1) * 1.6; c = c * (1 - tip[..., None]) + hot * tip[..., None]; a[..., :3] = c
    q = pic(a); L = Image.new('L', (im.width * 4, im.height * 4)); d = ImageDraw.Draw(L); d.polygon([(4 * x, 4 * y) for x, y in ((371, 45), (381, 47), (418, 124), (409, 127))], fill=255); m = np.asarray(L.resize(im.size, Image.LANCZOS)) / 255.; e = arr(q); e[..., :3] = e[..., :3] * (1 - m[..., None]) + (l[..., None] * 1.55 + 40) * m[..., None]; pic(e).save(OUTP / 'xo_vehicle_rocket_fusion.png')

# ----------------------------------------------------------------------------------------------- core strip projects
STRIP = {'magnetic': ('alien_magnetic_rifle', 'ballistic'), 'matergy': ('alien_matergy_rifle', 'ballistic'), 'plasma': ('alien_plasma_rifle', 'energy'), 'plasma_ballistic': ('alien_plasma_rifle', 'ballistic'), 'wave': ('alien_wave_rifle', 'energy'), 'mass': ('alien_mass_rifle', 'ballistic'), 'ion': ('alien_ion_rifle', 'energy')}
def strips(items=None, extra=None):
    """The captured gun behind, the core that comes out of it in front. extra = folder searched first for both pictures (slice 5)."""
    for k, (gun, core) in (items or STRIP).items():
        p = next(p for p in (*([extra / f'{gun}.png'] if extra else []), R / f'art/xo_weapons_division/icons/{gun}.png', R / f'mods/_xo_slice3/texture/groundcombat/ui/item/weapon/{gun}.png', V / f'groundcombat/ui/item/weapon/{gun}.png') if p.exists()); a = arr(Image.open(p).convert('RGBA')); a[..., 3] = np.where(a[..., 3] > 200, a[..., 3], np.clip((a[..., 3] - 120) * 2.2, 0, 255)); g = pic(a); g = g.crop(g.getchannel('A').getbbox())
        S = 4; w = 226 * S; g = g.resize((w, round(g.height * w / g.width)), Image.LANCZOS)
        if g.height > 92 * S: g = g.resize((round(g.width * 92 * S / g.height), 92 * S), Image.LANCZOS)
        g = g.rotate(14, Image.BICUBIC, expand=True); q = arr(g); q[..., :3] *= .82; g = pic(q); B = Image.new('RGBA', (248 * S, 165 * S)); B.alpha_composite(g, ((248 * S - g.width) // 2, max(0, 66 * S - g.height // 2)))
        cp = extra / f'xo_core_{core}.png' if extra else R / f'mods/_xo_slice3/texture/strategy/ui/engineering/xo_core_{core}.png'; c = Image.open(cp).convert('RGBA'); x = arr(c); x[..., 3] = np.where(x[..., 3] > 200, x[..., 3], np.clip((x[..., 3] - 120) * 2.2, 0, 255)); c = pic(x); c = c.crop(c.getchannel('A').getbbox()); h = 74 * S; c = c.resize((round(c.width * h / c.height), h), Image.LANCZOS)
        if c.width > 128 * S: c = c.resize((128 * S, round(c.height * 128 * S / c.width)), Image.LANCZOS)
        X, Y = 244 * S - c.width, 161 * S - c.height; al = np.zeros((165 * S, 248 * S)); al[Y:Y + c.height, X:X + c.width] = np.asarray(c)[..., 3] / 255.; glow = np.clip(gf(al, 5 * S) * 1.7, 0, 1); b = arr(B); b[..., :3] *= (1 - .78 * glow)[..., None]; B = pic(b); B.alpha_composite(c, (X, Y)); B.resize((248, 165), Image.LANCZOS).save((extra or OUTP) / f'xo_strip_{k}.png')

# ------------------------------------------------------------------------------------------------- droid machineguns
SHELL = {'ballistic': ([(414, 76), (462, 82), (541, 78), (541, 143), (480, 143), (470, 126), (414, 119)], (398, 104)), 'gauss': ([(404, 75), (531, 75), (537, 82), (537, 122), (440, 124), (424, 112)], (352, 112)), 'laser': ([(410, 80), (538, 80), (546, 88), (546, 132), (538, 140), (410, 136)], (366, 92))}
def droidguns():
    """The vanilla machinegun with the droid's arm lock where a soldier has the stock: white shell, orange mark, link cable (colours of xo_droid)."""
    for k, (P, plug) in SHELL.items():
        g = base(vref(f'groundcombat/ui/item/weapon/{k}_lmg.png')); W = (142, 147, 155); O = (190, 86, 38); D_ = (52, 60, 76); x0, x1 = P[0][0], max(x for x, _ in P); y0 = min(y for _, y in P); my = (P[0][1] + P[-1][1]) / 2
        cable(g, [(x0 + 22, my + 14), (x0 - 4, my + 26), plug], 3.2, (46, 48, 54)); g.block(plug[0] - 7, plug[1] - 6, plug[0] + 5, plug[1] + 6, D_, cut=2); g.shape(P, W, bevel=3, mottle=.03)
        c = (x1 + x0) / 2 + 26; m = (y0 + max(y for _, y in P)) / 2 - (1 if k != 'ballistic' else 4); g.shape([(x0 + 8, my - 13), (x0 + 34, my - 13), (x0 + 40, my - 6), (x0 + 40, my + 7), (x0 + 34, my + 13), (x0 + 8, my + 13)], D_, bevel=2, ao=.3); g.slot(x0 + 13, my - 3.4, x0 + 34, my + 3.4); g.light(x0 + 15, my - 1.4, x0 + 32, my + 1.4, col=(84, 196, 214), halo=1.6, power=.6, core=.3)
        ro = min(19, (max(y for _, y in P) - y0) / 2 - 5); g.shape(ell(c, m, ro, ro), D_, bevel=1.4, ao=.2); g.flat(ell(c, m, ro - 2.4, ro - 2.4), O); g.flat(ell(c, m, ro - 5.4, ro - 5.4), D_)
        for a in (np.pi / 4, -np.pi / 4): u = np.array([np.cos(a), np.sin(a)]); n = np.array([-u[1], u[0]]); r = ro - 7; g.flat([tuple(np.array([c, m]) + u * r * i + n * r * .24 * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (222, 224, 226))
        for x, y in ((x0 + 48, y0 + 11), (x1 - 8, y0 + 9), (x1 - 8, max(y for _, y in P) - 9)): g.bolt(x, y, 2.2, (150, 154, 160))
        save_keep(g, f'xo_droid_lmg_{k}')

# ---------------------------------------------------------------------------------------------------- Andron Elite
def elite():
    """Vanilla shows the blue warrior's wreck for the Elite too. Ours has the dark navy of his own model (andron_guard_clr_blue_dark), worn bright edges and a dying cyan light in the visor and joints."""
    from corpses import van, out, smooth, mix
    n = 'andron^default^andron_tier2_large^dead'; a = van(n); r, g, b = a[..., 0], a[..., 1], a[..., 2]; l = a[..., :3].mean(2); blue = smooth(b - r, 6, 26)
    navy = l[..., None] * np.array(ELITE); mix(a, navy, blue); ed = np.clip(l - gf(l, 2.2) - 5, 0, 30) * blue; a[..., :3] += ed[..., None] * np.array([1.5, 1.8, 2.0])
    al = a[..., 3] / 255; L = Image.new('L', (720, 1200)); d = ImageDraw.Draw(L)
    for P in ([(35, 57), (48, 54)], [(66, 150), (90, 153), (118, 156)], [(106, 185), (113, 205)]): d.line([(4 * x, 4 * y) for x, y in P], fill=255, width=7, joint='curve')
    h = np.asarray(L.resize((180, 300), Image.LANCZOS)) / 255.; a[..., :3] += (gf(h, 2.4) * 1.1 * al)[..., None] * np.array([20, 150, 190]); mix(a, np.array([120, 225, 245.]), h * al * .75); pic(a).save(OUTP / f'{n}^default^default.png')
ELITE = (.48, .74, 1.12)

E_ = 'strategy/ui/engineering/'      # icons/hangar_portraits/ is kept but never installed: the hangar finds engine and tail layers by vanilla's portrait file name
GROUPS = {'air': (lambda: [aircraft(t) for t in (1, 2, 3)], {f'xo_interceptor_tier{t}_hp4': E_ for t in (1, 2, 3)}), 'rockets': (rockets, {'xo_vehicle_rocket_fusion': 'groundcombat/ui/item/weapon/vehicle/'}),
          'strips': (strips, {f'xo_strip_{k}': E_ for k in STRIP}), 'droidguns': (droidguns, {f'xo_droid_lmg_{k}': 'groundcombat/ui/item/weapon/' for k in SHELL}), 'elite': (elite, {'andron^default^andron_tier2_large^dead^default^default': 'groundcombat/ui/item/corpse/'})}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ns = ap.parse_args(); n = 0
    for k, (fn, files) in GROUPS.items():
        if not ns.only or k in ns.only.split(','): fn()
        for f, t in files.items():
            if ns.install: q = R / ns.install / 'texture' / t; q.mkdir(parents=True, exist_ok=True); shutil.copy2(OUTP / f'{f}.png', q / f'{f}.png'); n += 1
    if ns.install: print('installed', n)
