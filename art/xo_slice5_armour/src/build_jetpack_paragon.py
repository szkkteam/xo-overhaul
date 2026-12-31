"""Paragon's own jetpack (material `jetpack`): near-black body, brushed silver wings, a cyan strip down the back.
python build_jetpack_paragon.py (after posmap5.py)"""
import numpy as np
from PIL import Image
from s5 import *

a = np.array(Image.open(TMP/'jetpack_MainTex.png').convert('RGBA'), np.float32)
rgb, alpha = a[..., :3], a[..., 3]
N = rgb.shape[0]
P = np.load(TMP/'pos_pack.npz'); pos, part = P['pos'], P['part']
x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
ax = np.abs(x)
lum = rgb@np.array([.299, .587, .114], np.float32)
def smooth(a, b, v): t = np.clip((v-a)/(b-a), 0, 1); return t*t*(3-2*t)
def paint(col, m):
    m = np.clip(m, 0, 1)[..., None]; rgb[...] = rgb*(1-m)+col*m

base = np.array([33, 41, 55], np.float32)*np.clip(lum/75, .45, 1.8)[..., None]
rgb[...] = base
grain = np.random.default_rng(92).random((N, N//32))
grain = np.array(Image.fromarray((grain*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
silver = np.array([190, 197, 206], np.float32)*(np.clip(lum/90, .62, 1.2)*(.9+.2*grain))[..., None]
wings = smooth(.098, .108, ax)*smooth(-.03, -.02, y)*(part > 0)
paint(silver, wings)
# the strip: down the spine on the rear face, dark seat around it
spine = smooth(-.235, -.225, y)*(1-smooth(.125, .135, y))*(z < -.012)*(part > 0)
paint(np.array([9, 12, 18], np.float32), spine*(1-smooth(.031, .035, ax)))
paint(np.array([120, 220, 238], np.float32), spine*(1-smooth(.02, .024, ax)))
(OUT/'xo_jetpack_paragon').mkdir(parents=True, exist_ok=True)
Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), 'RGBA').save(OUT/'xo_jetpack_paragon/xo_jetpack_paragon_clr.png', optimize=True)
print('jetpack paragon')
