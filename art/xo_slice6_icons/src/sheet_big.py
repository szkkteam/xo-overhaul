"""renders/sheet_big.png: Mastiff and URSA beside the Hunter and the Timberwolf; quarter size in colour and grey; sizes, alpha and edges are checked against the peer's file."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; I = H / 'icons'; S = Image.new('RGBA', (2060, 1560), (40, 44, 52, 255)); d = ImageDraw.Draw(S); L = Image.LANCZOS
def put(n, x, y, z=1.0, grey=False):
    im = Image.open(I / n).convert('RGBA'); im = im.resize((round(im.width * z), round(im.height * z)), L)
    if grey: a = im.getchannel('A'); im = im.convert('L').convert('RGBA'); im.putalpha(a)
    S.alpha_composite(im, (x, y))
def names(i, a): return [f'{a}^default^armour.png', f'{a}^head.png', f'mechanical^xenonaut^{a}^dead^default^default.png', f'mechanical^xenonaut^{a}^stunned^default^default.png', f'{i}.png', f'{i}_wreckage.png', f'{i}_workshop.png', f'{a}_composite.png', f'{a}_composite_project.png']
C = (('HUNTER (peer)', 'xo_tank_hunter', 'xo_hunter'), ('MASTIFF', 'xo_apc_mastiff', 'xo_mastiff'), ('TIMBERWOLF (peer)', 'xo_mech_timberwolf', 'xo_timberwolf'), ('URSA', 'xo_mech_ursa', 'xo_ursa'))
for k, (t, i, a) in enumerate(C):
    x = 6 + k * 515; n = names(i, a); d.text((x, 4), t, fill=(255, 214, 130)); put(n[0], x + 20, 14, .34); put(n[1], x, 620, .5); put(n[2], x + 256, 616, .85)
    for j, (p, q) in enumerate(((n[4], n[5]), (n[6], n[8]))): put(p, x, 885 + j * 170); put(q, x + 253, 885 + j * 170)
    put(n[7], x, 1230)
    for g in (0, 1): put(n[0], x + 300, 1235 + g * 110, .062, g); put(n[1], x + 385, 1240 + g * 110, .19, g); [put(p, x + j * 72, 1450 + g * 48, .25, g) for j, p in enumerate((n[4], n[5], n[6], n[8], n[7]))]; put(n[2], x + 385 + g * 60, 1455, .25, g)
S.convert('RGB').save(H / 'renders/sheet_big.png')
bad = 0
for (_, i, a), (_, j, b) in ((C[1], C[0]), (C[3], C[2])):
    for p, q in zip(names(i, a), names(j, b)):
        m, o = Image.open(I / p), Image.open(I / q); al = np.asarray(m.convert('RGBA'))[..., 3]; edge = [int((e > 60).sum()) for e in (al[0], al[-1], al[:, 0], al[:, -1])]; ok = m.mode == 'RGBA' and (m.size == o.size or 'xenonaut' in p) and al.min() == 0 and al.max() == 255
        bad += not ok; print('ok ' if ok else 'BAD', p, m.size, 'peer', o.size, 'covered %.0f%%' % (100 * (al > 150).mean()), 'touches top/bottom/left/right', edge)
print('bad', bad)
