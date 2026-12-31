"""renders/second_batch.png: what was drawn or changed after the first 112 pictures; vanilla or slice 4 peers have a grey name."""
from pathlib import Path
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; I = H / 'icons'; X = R / 'art/_reference/slice5/texture/strategy/ui'; M = R / 'mods/_xo_slice4/texture'; BG = (40, 44, 52, 255)
S = Image.new('RGBA', (2280, 1700), BG); d = ImageDraw.Draw(S)
def put(p, x, y, z=1.0, peer=False): im = Image.open(p).convert('RGBA'); im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS); S.alpha_composite(im, (x, y)); d.text((x + 4, y + im.height + 2), p.stem + ('  (peer)' if peer else ''), fill=(140, 140, 140) if peer else 'white')
for i, n in enumerate(('devastator', 'sentinel', 'warder', 'paragon')): put(I / f'soldier_armour_xo_{n}.png', 10 + i * 565, 10, 2.2)
put(I / 'xo_reactor_plasma.png', 10, 400); put(I / 'xo_air_reactor_plasma.png', 590, 400); put(X / 'aircraft_weapons/engine_tier3.png', 850, 400, .6, True)
for i, n in enumerate(('missile', 'torpedo')): put(I / f'xo_{n}_tier4.png', 1220 + i * 270, 400, 2.4); put(X / f'aircombat/weapons/{n}_tier3.png', 1220 + i * 270, 510, 2.4, True)
put(I / 'xo_droid_mk3.png', 1780, 400); put(I / 'xo_droid_mk4.png', 2030, 400)
E = '^default^default.png'; C = 'mechanical^xenonaut^xo_droid'
put(M / f'groundcombat/ui/item/corpse/{C}^dead{E}', 10, 690, 1.5, True); put(I / f'{C}_mk3^dead{E}', 300, 690, 1.5); put(I / f'{C}_mk4^dead{E}', 590, 690, 1.5)
put(M / 'strategy/ui/paperdoll/armour/xo_droid^default^armour.png', 880, 660, .45 * .75, True);
[put(I / f'xo_droid_{k}^default^armour.png', 1330 + i * 460, 660, .45 * .75) for i, k in enumerate(('mk3', 'mk4'))]
S.crop((0, 0, 2280, 1290)).convert('RGB').save(H / 'renders/second_batch.png')
