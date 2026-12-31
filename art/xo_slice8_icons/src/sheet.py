"""renders/sheet.png: ours (yellow names) beside vanilla's (grey) on the colour of the inventory: x1, x3, quarter size; then sizes, alpha and masks."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; I = H / 'icons'; V = R / 'art/_reference/slice8/texture/groundcombat/ui/item'; X = R / 'mods/_xo_next/texture/groundcombat/ui/item'; S = Image.new('RGBA', (1960, 2330), (44, 47, 53, 255)); d = ImageDraw.Draw(S)
o = lambda *n: [I / f'{x}.png' for x in n]; v = lambda *n: [V / f'{x}.png' for x in n]; x_ = lambda *n: [X / f'{x}.png' for x in n]
def put(p, x, y, z=1.0, grey=False, name=True):
    im = Image.open(p).convert('RGBA'); im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS if z < 1 else Image.BICUBIC) if z != 1 else im
    if grey: a = im.getchannel('A'); im = im.convert('L').convert('RGBA'); im.putalpha(a)
    name and d.text((x + 2, y), p.stem.replace('xo_', '').replace('grenade_', 'g_'), fill=(255, 214, 130) if I in p.parents else (150, 150, 150)); S.alpha_composite(im, (x, y + 12)); return im.width
def row(P, y, z=1.0, gap=10, **k):
    x = 10
    for p in P: x += put(p, x, y, z, **k) + gap
M = o('xo_marker_artillery', 'xo_marker_battery', 'xo_marker_strafe', 'xo_marker_bomb', 'alien_beacon', 'xo_rally'); G = o('xo_grenade_smoke_dense', 'xo_grenade_smoke_thermal', 'xo_grenade_chem', 'alien_grenade_acid', 'alien_grenade_blood', 'alien_grenade_smoke')
VM = v('weapon/flare', 'weapon/grenade_smoke', 'weapon/grenade_nervegas', 'weapon/grenade_frag', 'weapon/grenade_electroshock'); VA = v('weapon/alien_grenade', 'weapon/alien_grenade_advanced', 'weapon/alien_grenade_poisongas') + x_('weapon/xo_grenade_emp', 'weapon/xo_grenade_incendiary')
A = o('xo_hevy_smoke_dense', 'xo_hevy_emp') + v('ammo/ammo_grenade_smoke', 'ammo/ammo_grenade_fusion', 'ammo/ammo_grenade_alenium') + x_('ammo/xo_hevy_stun', 'ammo/xo_hevy_fusion'); T = o('xo_vehicle_mortar', 'xo_vehicle_rocket_emp', 'xo_vehicle_rocket_chem') + v('weapon/vehicle/vehicle_smokelauncher', 'weapon/vehicle/vehicle_rocket_standard', 'weapon/vehicle/vehicle_rocket_alenium')
if __name__ == '__main__':
    row(M + VM, 6); row(G + VA, 136); row(A, 266); [put(p, 870 + i % 6 * 110, 290 + i // 6 * 40, name=False) for i, p in enumerate(o('xo_vehicle_mortar_mask', 'xo_vehicle_rocket_emp_mask', 'xo_vehicle_rocket_chem_mask') + v('weapon/vehicle/vehicle_rocket_mask', 'weapon/grenade_launcher_mask'))]
    x = 870; [put(p, x + i * 40, 380, .25, name=False) for i, p in enumerate(M + G + VM + VA)]; [put(p, x + i * 40, 420, .25, True, name=False) for i, p in enumerate(M + G + VM + VA)]
    row(T[:3], 506, 1.1, 10); row(T[3:], 770, 1.1, 10); row(M, 1040, 2.8, 8); row(G, 1370, 2.8, 8); row(VM[:2] + VA[:3] + VM[4:], 1700, 2.8, 8); row(A[:5], 2030, 1.2, 40)
    S.convert('RGB').save(H / 'renders/sheet.png'); bad = 0
    for p in sorted(I.glob('*.png')):
        n = p.stem; q = V / ('weapon/vehicle/vehicle_rocket_mask.png' if n.endswith('_mask') else 'weapon/vehicle/vehicle_smokelauncher.png' if 'vehicle' in n else 'ammo/ammo_grenade_smoke.png' if 'hevy' in n else 'weapon/flare.png'); a = np.asarray(Image.open(p)).astype(float); al = a[..., 3]; e = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()); ok = Image.open(p).size == Image.open(q).size and al.max() == 255 and al.min() < 5 and (e < 130); bad += not ok; print('ok ' if ok else 'BAD', n, a.shape[1::-1], 'mean %.0f' % a[al > 250][:, :3].mean(), 'edge alpha %.0f' % e)
    print('bad', bad)
