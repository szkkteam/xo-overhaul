"""Overview sheets: renders/guns_all.png (every new gun and clip at 100 %) and renders/pictures_all.png (everything else, x2)."""
from pathlib import Path
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; I = H / 'icons'; CL = ('pistol', 'smg', 'rifle', 'shotgun', 'sniper', 'heavy', 'minigun', 'cannon'); BG = (40, 44, 52, 255)
def put(S, d, p, x, y, z=1):
    if p.exists(): im = Image.open(p).convert('RGBA'); S.alpha_composite(im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS), (x, y)); d.text((x + 4, y + round(im.height * z) - 6), p.stem, fill=(210, 210, 210))
S = Image.new('RGBA', (6 * 570 + 240, 8 * 240 + 350), BG); d = ImageDraw.Draw(S)
for r, c in enumerate(CL):
    for k in range(1, 5): put(S, d, I / f'xo_antimatter_{c}_mk{k}.png', (k - 1) * 570, r * 240)
    put(S, d, I / f'xo_antimatter_cell_{c}.png', 4 * 570, r * 240); put(S, d, I / f'xo_plasma_{c}_mk3.png', 4 * 570 + 120, r * 240); put(S, d, I / f'xo_plasma_{c}_mk3_clip.png', 5 * 570 + 130, r * 240)
for k, n in enumerate(('alien_dark_rifle', 'alien_dark_lmg', 'alien_dark_pistol', 'alien_dark_clip', 'alien_dark_clip_small')): put(S, d, I / f'{n}.png', (0, 570, 1140, 1500, 1640)[k], 8 * 240)
S.convert('RGB').save(H / 'renders/guns_all.png')
N = ['xo_core_anti', 'xo_strip_dark', 'xo_air_missile_tier4', 'xo_air_torpedo_tier4', 'soldier_armour_xo_devastator', 'soldier_armour_xo_sentinel', 'soldier_armour_xo_warder', 'soldier_armour_xo_paragon', 'xo_droid_mk3', 'xo_droid_mk4', 'xo_serum_eternal_flesh', 'xo_mind_shield_mk2']; W = ['xo_droid_lmg_plasma', 'xo_droid_lmg_rail', 'xo_vehicle_cannon_rail', 'xo_vehicle_lmg_sonic']
S = Image.new('RGBA', (4 * 570, 3 * 350 + 60 + 260), BG); d = ImageDraw.Draw(S)
for i, n in enumerate(N): put(S, d, I / f'{n}.png', i % 4 * 570 + 10, i // 4 * 350 + 8, 2 if 'shield' not in n else 1.5)
for i, n in enumerate(W): put(S, d, I / f'{n}.png', i * 570, 3 * 350 + 50)
S.convert('RGB').save(H / 'renders/pictures_all.png')
