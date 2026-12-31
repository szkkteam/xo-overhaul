"""Strategy-screen pictures 248x165: two cores (Codex raws on magenta) and the Fox armour (vanilla hazard paper doll).

  python art/xo_weapons_division/src/cores_fox.py [--install mods/_xo_next]
"""
import argparse, shutil
import numpy as np
from PIL import Image, ImageDraw
from finish_icons import H, ROOT, load, place, solid_box
from kitbash_icons import rgba
E = ROOT / 'reference/assets/texture/strategy/ui/engineering'; D = ROOT / 'reference/assets/texture/strategy/ui/paperdoll/armour/hazard^male^armour.png'
OUT = H / 'cores'; W, Hh = 248, 165

def core(n):
    a = np.asarray(Image.open(E / 'resource_alloys.png').convert('RGBA')); print('peer box', solid_box(a), solid_box(np.asarray(Image.open(E / 'resource_alenium.png').convert('RGBA'))))
    rgba(place(load(OUT / f'raw/{n}.png'), (W, Hh), (30, 16, 218, 149))).save(OUT / f'{n}.png')

def fox():
    im = Image.open(D).convert('RGBA'); w = 430; h = round(w * Hh / W); x = 314 - w // 2; y = 58
    a = np.asarray(im.crop((x, y, x + w, y + h))).astype(float).copy()
    l = a[..., :3].mean(2, keepdims=True); a[..., :3] = np.clip((l + (a[..., :3] - l) * .72) * 1.04 * np.array([1.05, 1.0, .93]), 0, 255)   # heat-shedding khaki, not the plain hazmat green
    im = rgba(a); p = Image.merge('RGBA', [*[c for c in im.split()]]).resize((W, Hh), Image.LANCZOS); p.save(OUT / 'soldier_armour_xo_fox.png')

ap = argparse.ArgumentParser(); ap.add_argument('--install'); ns = ap.parse_args()
names = ['xo_core_ballistic', 'xo_core_energy', 'soldier_armour_xo_fox']
core(names[0]); core(names[1]); fox()
rows = [[E / 'resource_alloys.png', E / 'resource_alenium.png', E / 'aircraft_lance_tier3.png'], [OUT / f'{n}.png' for n in names[:2]],
        [E / 'soldier_armour_combat.png', E / 'soldier_armour_exosuit.png', OUT / f'{names[2]}.png']]
S = Image.new('RGBA', (3 * 510, 3 * 355), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
for r, row in enumerate(rows):
    for c, p in enumerate(row):
        S.alpha_composite(Image.open(p).convert('RGBA').resize((W * 2, Hh * 2), Image.LANCZOS), (c * 510 + 7, r * 355 + 2)); d.text((c * 510 + 9, r * 355 + 336), p.stem, fill='white')
S.convert('RGB').save(H / 'renders/cores.png')
if ns.install:
    t = ROOT / ns.install / 'texture/strategy/ui/engineering'; t.mkdir(parents=True, exist_ok=True)
    for n in names: shutil.copy2(OUT / f'{n}.png', t / f'{n}.png')
    print('installed ->', t)
