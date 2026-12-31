"""Texture variants of vanilla alien guns so they match our icons: Mass rifle/LMG (Fusion meshes), Ion rifle/pistol (Plasma meshes).
python alien_gun_tex.py -> textures/alien/<gun>_{clr,em,met,spec}.png, applied by material name + property (looks.json, list gun).
python alien_gun_tex.py --install also copies them to mods/_xo_next as xo_<gun>_*.png"""
import shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
A = Path(__file__).resolve().parents[1]; V = A.parent / '_reference/extracted/texture/groundcombat/item/weapon'; O = A / 'textures/alien'
def load(p):
    i = Image.open(V / f'{p}.png').convert('RGBA'); return np.array(i if i.width >= 1024 else i.resize((1024, 1024), Image.LANCZOS)).astype(float)
def noise(n, s, seed):
    r = np.random.default_rng(seed).random((s, s)) * 255; return np.array(Image.fromarray(r.astype('uint8')).resize((n, n), Image.BICUBIC)).astype(float) / 255 - .5
def save(a, n):
    i = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); i.save(O / f'{n}.png'); print(n, i.size, i.mode)
def ramp(l, xs, cs): return np.stack([np.interp(l, xs, [c[k] for c in cs]) for k in range(3)], -1)
def mass(src, dst, mult, dark):
    a = load(f'alien/fusion/{src}_clr'); n = a.shape[0]; l = a[..., :3].mean(-1)
    # white shells -> worn mid grey steel, grey frame -> near black
    rgb = ramp(l, [0, 35, 90, 130, 185, 230, 255], [(6, 6, 7), (15, 15, 17), (27, 28, 30), (36, 37, 40), (72, 74, 79), (88, 90, 95), (124, 126, 130)])
    rgb *= (1 + .16 * noise(n, 24, 1) + .10 * noise(n, 256, 2))[..., None]; a[..., :3] = rgb * dark; save(a, f'{dst}_clr')
    e = load(f'alien/fusion/{src}_em')[..., :3].max(-1) / 255
    save(e[..., None] * np.array((255, 244, 222)) / mult * 1.0, f'{dst}_em')
def ion(src, dif, dst, mult, shell):
    a = load(dif); n = a.shape[0]; r, g, b = a[..., 0], a[..., 1], a[..., 2]; m = np.clip((r - b - 14) / 16, 0, 1)
    khaki = np.array((74, 73, 56)) * (1 + .14 * noise(n, 20, 3) + .10 * noise(n, 200, 4))[..., None]
    a[..., :3] = a[..., :3] * (1 - m[..., None]) + khaki * m[..., None]; save(a, f'{dst}_clr')
    s = load(f'{src}_specular'); M = np.array(Image.fromarray((m * 255).astype('uint8')).resize((s.shape[1], s.shape[0]), Image.LANCZOS)).astype(float)[..., None] / 255
    l = s[..., :3].mean(-1, keepdims=True); s[..., :3] = s[..., :3] * (1 - M) + np.minimum(l * .5, 40) * np.array((1, .98, .82)) * M; save(s, f'{dst}_spec')
    e = load(f'{src}_emit')[..., :3]; t = e[..., 1] / 255; w = np.clip(e[..., 0] / 255, 0, 1); hot = np.array((255, 236, 205)); amb = np.array((255, 128, 34))
    w = np.clip(w + np.clip((np.array(Image.fromarray((t * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(t.shape[0] / 60))) / 255 - .55) / .4, 0, 1), 0, 1)   # hot core inside each window
    save((t[..., None] * amb * (1 - w[..., None]) + hot * w[..., None]) / mult, f'{dst}_em')
mass('alien_fusion_rifle', 'alien_mass_rifle', 4.0, .86); mass('alien_fusion_lmg', 'alien_mass_lmg', 2.53, .58)
ion('alien_plasma_rifle/alien_plasma_rifle', 'alien_plasma_rifle/alien_plasma_rifle_diffuse_fusion', 'alien_ion_rifle', 1.15, 0)
ion('alien_pistol/alien_pistol', 'alien_pistol/alien_pistol_diffuse', 'alien_ion_pistol', 2.4, 0)
if '--install' in sys.argv:
    D = A.parents[1] / 'mods/_xo_next/texture/groundcombat/item/weapon/alien'
    for f in sorted(O.glob('*.png')):
        d = D / ('mass' if 'mass' in f.name else 'ion'); d.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, d / f'xo_{f.name}'); print('->', d / f'xo_{f.name}')
