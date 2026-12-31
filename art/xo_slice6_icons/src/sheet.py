"""renders/sheet_guns.png (100 %, quarter size in colour and grey, masks) and renders/sheet_machines.png; grey names = vanilla or shipped peers."""
from pathlib import Path
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; I = H / 'icons'; W = R / 'art/xo_weapons_division/icons'; V = R / 'art/_reference/slice6/texture'; VW = R / 'reference/assets/texture/groundcombat/ui/item/weapon'; BG = (40, 44, 52, 255); L = Image.LANCZOS
class Sheet:
    def __init__(s, w, h): s.S = Image.new('RGBA', (w, h), BG); s.d = ImageDraw.Draw(s.S)
    def put(s, p, x, y, z=1.0, peer=None, name=True, grey=False, crop=None, f=L):
        im = Image.open(p).convert('RGBA'); peer = I not in p.parents if peer is None else peer; im = im.crop(crop) if crop else im; im = im.resize((round(im.width * z), round(im.height * z)), f)
        if grey: a = im.getchannel('A'); im = im.convert('L').convert('RGBA'); im.putalpha(a)
        s.S.alpha_composite(im, (x, y)); name and s.d.text((x + 4, y + im.height + 1), p.stem + ('  (peer)' if peer else ''), fill=(140, 140, 140) if peer else 'white')
    def text(s, x, y, t): s.d.text((x, y), t, fill=(255, 214, 130))
    def save(s, n): s.S.convert('RGB').save(H / 'renders' / n)
BR = ('mag', 'gauss', 'rail', 'pulse', 'ion')
s = Sheet(1890, 1800); s.text(8, 4, 'MECH GUNS at 100 %. Step 1 MAG: cell hangs below. Step 2 Gauss, Rail: cell on the back, long rails. Step 3 Pulse, Ion: two cells, wide emitter.')
for r, b in enumerate(BR): y = 22 + r * 242; s.put(I / f'xo_mech_gun_{b}.png', 4, y); s.put(I / f'xo_mech_cannon_{b}.png', 572, y); s.put(I / f'xo_mech_cell_{b}.png', 1146, y); s.put((W / f"{dict(gauss='xo_gauss_heavy_mk3', ion='alien_ion_rifle').get(b, f'xo_{b}_minigun_mk3')}.png"), 1300, y)
y = 1240; s.text(8, y, 'LANCE'); s.put(I / 'alien_lance.png', 4, y + 14); s.put(I / 'alien_lance_clip.png', 580, y + 60); s.put(V / 'groundcombat/ui/item/weapon/alien_plasma_sniper.png', 720, y + 14); s.put(V / 'groundcombat/ui/item/ammo/ammo_alien_plasma.png', 1300, y + 60)
y = 1500; s.text(8, y, 'Quarter size, colour and grey'); q = [I / f'xo_mech_{c}_{b}.png' for b in BR for c in ('gun', 'cannon')] + [I / 'alien_lance.png']
for g in (0, 1): [s.put(p, 8 + i * 156, y + 16 + g * 62, .25, name=False, grey=g) for i, p in enumerate(q)]
y = 1650; s.text(8, y, 'Masks x1.5 (last: vanilla gauss_lmg)'); [s.put(p, 8 + i * 156, y + 18, 1.5, name=False, f=Image.NEAREST) for i, p in enumerate([I / f'{p.stem}_mask.png' for p in q] + [VW / 'gauss_lmg_mask.png'])]
s.S = s.S.crop((0, 0, 1890, 1715)); s.save('sheet_guns.png')
s = Sheet(2000, 2330); s.text(8, 4, 'PAPERDOLLS: ours, then with our turret layer; right: vanilla')
D = V / 'strategy/ui/paperdoll/armour'; box = (60, 380, 1110, 1580)
for i, (u, w) in enumerate((('hunter', 'vehicle_rockets'), ('scimitar', 'vehicle_lmg'), ('siege', 'vehicle_cannon_gauss'))): x = 4 + i * 400; s.put(I / f'xo_{u}^default^armour.png', x, 18, .37, crop=box); s.put(I / f'xo_{u}^default^armour.png', x, 480, .37, crop=box, name=False); s.put(I / f'{w}_xo_{u}^weapon.png', x, 480, .37, crop=box)
s.put(D / 'mars_steel_extra_armour^default^armour.png', 1210, 18, .37, crop=box); s.put(D / 'mars_steel_extra_armour^default^armour.png', 1210, 480, .37, crop=box, name=False); s.put(D / 'vehicle_cannon_gauss^weapon.png', 1210, 480, .37, crop=box); s.put(I / 'xo_spiritwolf^default^armour.png', 1610, 18, .5, crop=(250, 180, 960, 1750))
y = 950; s.text(8, y, 'PORTRAITS'); [s.put(p, 4 + i * 330, y + 14, .64) for i, p in enumerate([I / f'xo_{u}^head.png' for u in ('hunter', 'scimitar', 'siege', 'spiritwolf')] + [V / 'strategy/ui/portraits/character/mars^head.png'])]
y = 1310; s.text(8, y, 'WRECKS AND CORPSES at 100 %'); E = '^dead^default^default.png'; x = 4
for n in ('mechanical^xenonaut^xo_hunter', 'mechanical^xenonaut^xo_scimitar', 'mechanical^xenonaut^xo_siege', 'mechanical^xenonaut^xo_spiritwolf', 'drone^default^xo_goliath', 'andron^default^xo_walker'): s.put(I / f'{n}{E}', x, y + 14); x += 205 if n.endswith(('wolf', 'walker')) else 305
s.put(V / f'groundcombat/ui/item/corpse/andron^default^andron_tier2_large{E}', x, y + 14); s.put(V / f'groundcombat/ui/item/corpse/drone^default^cyberdrone_heavy{E}', x + 190, y + 14, .8)
y = 1650; s.text(8, y, 'PROJECT PICTURES at 100 %'); P = [I / f'{n}.png' for n in ('xo_tank_hunter', 'xo_tank_scimitar', 'xo_tank_siege', 'xo_mech_spiritwolf')] + [V / 'strategy/ui/engineering/vehicle_mars.png', I / 'xo_field_workshop.png', I / 'xo_vehicle_plates.png'] + [I / f'xo_{n}.png' for n in ('hunter_composite_project', 'scimitar_composite_project', 'siege_composite_project', 'spiritwolf_composite_project')]
P[7:7] = []; P += [I / f'xo_{u}_{k}.png' for k in ('wreckage', 'workshop') for u in ('tank_hunter', 'tank_scimitar', 'tank_siege', 'mech_spiritwolf')]
for i, p in enumerate(P): s.put(p, 4 + (i % 7) * 284, y + 14 + (i // 7) * 186)
s.S = s.S.crop((0, 0, 2000, 2250)); s.save('sheet_machines.png')
