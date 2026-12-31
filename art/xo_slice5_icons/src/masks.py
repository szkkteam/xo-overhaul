"""Every generated mask x3 (rows = guns, first row = vanilla of the same class) -> renders/masks.png; prints size, fill and centre against vanilla."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
OUT = Path(__file__).resolve().parents[1]; V = OUT.parents[1] / 'reference/assets/texture/groundcombat/ui/item/weapon'; CL = ('pistol', 'smg', 'rifle', 'shotgun', 'sniper', 'heavy', 'minigun', 'cannon')
van = lambda c: {'pistol': 'gauss_pistol', 'smg': 'ballistic_smg', 'rifle': 'gauss_rifle', 'shotgun': 'gauss_shotgun', 'sniper': 'gauss_sniper'}.get(c, 'gauss_lmg')
rows = [('vanilla', lambda c: V / f'{van(c)}_mask.png')] + [(f'AM{k}', lambda c, k=k: OUT / f'icons/xo_antimatter_{c}_mk{k}_mask.png') for k in (1, 2, 3, 4)] + [('PL3', lambda c: OUT / f'icons/xo_plasma_{c}_mk3_mask.png'), ('Dark', lambda c: OUT / f"icons/alien_dark_{'lmg' if c == 'heavy' else c}_mask.png")]
S = Image.new('RGBA', (60 + 8 * 200, len(rows) * 62), (40, 44, 52, 255)); d = ImageDraw.Draw(S); bad = 0
for r, (t, f) in enumerate(rows):
    d.text((6, r * 62 + 20), t, fill='white')
    for k, c in enumerate(CL):
        p = f(c)
        if not p.exists(): continue
        m = Image.open(p).convert('RGBA'); a = np.asarray(m)[..., 3] > 100; v = Image.open(rows[0][1](c)).convert('RGBA'); va = np.asarray(v)[..., 3] > 100; q = a.sum() / va.sum(); wrong = m.size != v.size or not .45 < q < 1.8 or np.asarray(m)[..., :3][a].min() < 250; bad += wrong
        if wrong: print('CHECK', p.name, m.size, v.size, round(q, 2))
        S.alpha_composite(m.resize((m.width * 2, m.height * 2), Image.NEAREST), (60 + k * 200, r * 62 + 6))
S.convert('RGB').save(OUT / 'renders/masks.png'); print('checked, to look at:', bad)
