"""renders/sheet_timberwolf.png: every Timberwolf picture beside the Spiritwolf, quarter size in colour and grey, corrected enemy corpses."""
from pathlib import Path
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; I = H / 'icons'; S = Image.new('RGBA', (1660, 1150), (40, 44, 52, 255)); d = ImageDraw.Draw(S); E = '^dead^default^default.png'
def put(n, x, y, z=1.0, grey=False):
    im = Image.open(I / n).convert('RGBA'); im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS)
    if grey: a = im.getchannel('A'); im = im.convert('L').convert('RGBA'); im.putalpha(a)
    S.alpha_composite(im, (x, y))
for i, u in enumerate(('spiritwolf', 'timberwolf')):
    d.text((8 + i * 330, 4), u.upper(), fill=(255, 214, 130)); doll, head, dead = f'xo_{u}^default^armour.png', f'xo_{u}^head.png', f'mechanical^xenonaut^xo_{u}{E}'
    put(doll, i * 330, 18, .25); put(head, 10 + i * 330, 470, .6); put(dead, 680 + i * 230, 18)
    pics = [f'xo_mech_{u}.png', f'xo_mech_{u}_wreckage.png', f'xo_mech_{u}_workshop.png', f'xo_{u}_composite_project.png']
    for k, p in enumerate(pics): put(p, 680 + (k % 2) * 256 * 1, 340 + i * 400 + (k // 2) * 172) if k < 2 else put(p, 680 + (k % 2) * 256, 512 + i * 400)
    put(f'xo_{u}_composite.png', 1200, 340 + i * 400)
    for g in (0, 1):
        y = 800 + i * 160 + g * 78; put(doll, 20, y - 12, .044, g); put(head, 90, y - 10, .15, g); put(dead, 190, y - 5, .25, g); [put(p, 260 + k * 68, y + 10, .25, g) for k, p in enumerate(pics)]; put(f'xo_{u}_composite.png', 540, y + 5, .25, g)
d.text((8, 760), 'Quarter size, colour and grey', fill=(255, 214, 130)); d.text((1150, 4), 'GOLIATH, WALKER: corrected', fill=(255, 214, 130))
put(f'drone^default^xo_goliath{E}', 1150, 18); put(f'andron^default^xo_walker{E}', 1470, 18)
S.convert('RGB').save(H / 'renders/sheet_timberwolf.png')
