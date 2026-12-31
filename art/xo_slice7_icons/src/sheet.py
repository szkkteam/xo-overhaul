"""renders/sheet.png: our pictures (yellow names) beside the vanilla peers (grey), at 100 %, cards also x4; then the size and alpha check."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; I = H / 'icons'; V = H.parents[1] / 'art/_reference/slice7/texture/strategy/ui'; S = Image.new('RGBA', (1960, 2130), (40, 44, 52, 255)); d = ImageDraw.Draw(S); N = ('pointdefence', 'mines', 'salvo'); L = Image.LANCZOS
def put(p, x, y, z=1.0, grey=False, f=L, name=True):
    im = Image.open(p).convert('RGBA'); ours = I in p.parents; im = im.resize((round(im.width * z), round(im.height * z)), f) if z != 1 else im
    if grey: a = im.getchannel('A'); im = im.convert('L').convert('RGBA'); im.putalpha(a)
    S.alpha_composite(im, (x, y)); name and d.text((x + 3, y), p.stem.replace('^default^default', ' layer'), fill=(255, 214, 130) if ours else (150, 150, 150))
A = V / 'aircraft_weapons'; E = V / 'engineering'; Q = V / 'aircraft/equipment'; C = V / 'aircombat/weapons'; o = lambda n, k: I / f'xo_air_{n}_{k}.png'; y0 = '^default^default.png'
for i, p in enumerate((o('pointdefence', 'item'), o('mines', 'item'), o('salvo', 'item'), A / 'missile_tier2.png', A / 'torpedo_tier2.png', A / 'missile_tier1.png')): put(p, 10 + i * 320, 10)
for i, p in enumerate((o('focus', 'item'), A / 'weapon_lance_tier1.png', A / 'cannon_tier3.png')): put(p, 10 + i * 650, 300)
for i, p in enumerate((I / f'xo_air_pointdefence{y0}', I / f'xo_air_mines{y0}', I / f'xo_air_salvo{y0}', Q / f'missile_tier2{y0}', I / f'xo_air_focus{y0}', I / f'lance_tier2{y0}', Q / f'lance_tier1{y0}', Q / f'torpedo_tier1{y0}')): put(p, 10 + (i % 4) * 480, 600 + (i // 4) * 130)
B = [o('pointdefence', 'card'), o('mines', 'card'), o('salvo', 'card'), C / 'missile_tier2.png', C / 'torpedo_tier2.png', o('focus', 'card'), C / 'lance_tier1.png']
x = 10
for p in B: put(p, x, 880, name=False); x += Image.open(p).width + 24
for i, p in enumerate(B): put(p, 10 + (i % 4) * 430 if i < 5 else 10 + (i - 5) * 1000, 940 if i < 4 else 1095 if i == 4 else 1240, 4, f=Image.NEAREST)
for i, p in enumerate((o('pointdefence', 'project'), o('mines', 'project'), o('salvo', 'project'), o('focus', 'project'), E / 'aircraft_missile_tier2.png', E / 'aircraft_lance_tier1.png', E / 'aircraft_lance_tier2.png')): put(p, 10 + i * 275, 1430)
for g in (0, 1): [put(p, 10 + i * 170, 1610 + g * 75, .25, g, name=False) for i, p in enumerate((o('pointdefence', 'item'), o('mines', 'item'), o('salvo', 'item'), o('focus', 'item'), A / 'missile_tier2.png', A / 'torpedo_tier2.png', A / 'weapon_lance_tier1.png'))]
for i, p in enumerate((I / 'xo_air_antimissile_paper.png', o('salvo', 'paper'), o('focus', 'paper'), V / 'research/research_missiles_alenium.png', V / 'research/research_weapon_lasers_heavy.png')): put(p, 10 + i * 310, 1770, .2)
S.convert('RGB').save(H / 'renders/sheet.png'); bad = 0
P = {'item': 'aircraft_weapons/missile_tier2.png', 'card': 'aircombat/weapons/missile_tier2.png', 'project': 'engineering/aircraft_missile_tier2.png', 'default': 'aircraft/equipment/missile_tier2^default^default.png', 'paper': 'research/research_missiles_alenium.png'}; F = {'item': 'aircraft_weapons/weapon_lance_tier1.png', 'card': 'aircombat/weapons/lance_tier1.png'}
for p in sorted(I.glob('*.png')):
    k = p.stem.split('^')[-1].split('_')[-1]; v = Image.open(V / (F if 'focus' in p.stem and k in F else P)[k]); m = Image.open(p); al = np.asarray(m.convert('RGBA'))[..., 3]; e = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()); ok = m.size == v.size and (k == 'paper' or al.min() == 0 and al.max() == 255 and (e < 40)); bad += not ok; print('ok ' if ok else 'BAD', p.name, m.size, m.mode, 'covered %.0f%%, peer %.0f%%' % (100 * (al > 100).mean(), 100 * (np.asarray(v.convert('RGBA'))[..., 3] > 100).mean()), 'edge', e)
print('bad', bad)
