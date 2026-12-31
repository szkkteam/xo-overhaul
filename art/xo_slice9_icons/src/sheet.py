"""renders/sheet.png: ours (yellow names) beside vanilla's and our accepted neighbours (grey), x1, x2 and quarter size; then sizes and alpha."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; I = H / 'icons'; G = R / 'mods/_xo_next/texture/groundcombat/ui/item'; X = R / 'mods/_xo_next/texture/strategy/ui'; V = R / 'art/_reference/slice7/texture/strategy/ui'; S = Image.new('RGBA', (1960, 1900), (44, 47, 53, 255)); d = ImageDraw.Draw(S)
def put(p, x, y, z=1.0, grey=False, name=True):
    im = Image.open(p).convert('RGBA'); im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS) if z != 1 else im
    if grey: a = im.getchannel('A'); im = im.convert('L').convert('RGBA'); im.putalpha(a)
    name and d.text((x + 2, y), p.stem, fill=(255, 214, 130) if I in p.parents else (150, 150, 150)); S.alpha_composite(im, (x, y + 12)); return im.width
def row(P, y, z=1.0, gap=12, **k):
    x = 10
    for p in P: x += put(p, x, y, z, **k) + gap
i = lambda n: I / f'{n}.png'; W = [i('xo_mech_gun_singularity'), G / 'weapon/xo_mech_gun_ion.png', G / 'weapon/xo_antimatter_cannon_mk4.png', G / 'weapon/xo_mech_gun_pulse.png', G / 'weapon/alien_dark_lmg.png']; C = [i('xo_mech_cell_singularity')] + [G / f'ammo/{n}.png' for n in ('xo_mech_cell_ion', 'xo_mech_cell_pulse', 'xo_mech_cell_rail', 'xo_antimatter_cell_heavy', 'alien_dark_clip')]
P = [i('xo_ursa_plate_full'), G / 'armor/xo_ursa_composite.png', i('xo_ursa_plate_full_project'), X / 'engineering/xo_ursa_composite_project.png']; A = [i('xo_air_singularity'), V / 'aircraft_weapons/torpedo_tier3.png', V / 'aircraft_weapons/torpedo_tier4.png']; B = [i('xo_air_singularity_project'), X / 'engineering/xo_air_torpedo_tier4.png']; D = [i('xo_air_singularity_card'), X / 'aircombat/weapons/xo_torpedo_tier4.png', V / 'aircombat/weapons/torpedo_tier3.png']
KIND = {'xo_mech_gun_singularity': (G / 'weapon/xo_mech_gun_ion.png', 'groundcombat/ui/item/weapon/xo_mech_gun_singularity'), 'xo_mech_gun_singularity_mask': (G / 'weapon/xo_mech_gun_ion_mask.png', 'groundcombat/ui/item/weapon/xo_mech_gun_singularity_mask'), 'xo_mech_cell_singularity': (G / 'ammo/xo_mech_cell_ion.png', 'groundcombat/ui/item/ammo/xo_mech_cell_singularity'), 'xo_ursa_plate_full': (G / 'armor/xo_ursa_composite.png', 'groundcombat/ui/item/armor/xo_ursa_plate_full'), 'xo_ursa_plate_full_project': (X / 'engineering/xo_ursa_composite_project.png', 'strategy/ui/engineering/xo_ursa_plate_full_project'),
        'xo_air_singularity': (V / 'aircraft_weapons/torpedo_tier3.png', 'strategy/ui/aircraft_weapons/xo_air_singularity'), 'xo_air_singularity_card': (V / 'aircombat/weapons/torpedo_tier3.png', 'strategy/ui/aircombat/weapons/xo_air_singularity'), 'xo_air_singularity_project': (X / 'engineering/xo_air_torpedo_tier4.png', 'strategy/ui/engineering/xo_air_singularity')}
if __name__ == '__main__':
    row(W[:3], 6); row(C, 250); put(W[3], 760, 250); put(W[4], 1330, 250, .9); row(A + P, 600); row(B, 900); row(D, 910 + 180, 3); row(D, 1220, name=False); put(i('xo_mech_gun_singularity_mask'), 560, 910, 2); put(G / 'weapon/xo_mech_gun_ion_mask.png', 780, 910, 2)
    for g in (0, 1): row(W[:3] + C + A[:2] + P[:2], 1280 + g * 70, .25, name=False, grey=bool(g))
    row([W[0]], 1430, 2, name=False); put(C[0], 1150, 1430, 2, name=False); put(A[0], 1390, 1400, 1.85, name=False)
    S.convert('RGB').save(H / 'renders/sheet.png'); bad = len(KIND) - len(list(I.glob('*.png')))
    for n, (q, _) in KIND.items(): m = Image.open(i(n)); al = np.asarray(m.convert('RGBA'))[..., 3]; e = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()); ok = m.size == Image.open(q).size and al.max() == 255 and al.min() < 5 and (e < 130 or 'mask' in n); bad += not ok; print('ok ' if ok else 'BAD', n, m.size, 'edge', e)
    print('bad', bad)
