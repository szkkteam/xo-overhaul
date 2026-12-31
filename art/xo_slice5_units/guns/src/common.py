"""Shared: vanilla maps (tmp/texture, exported with tools/art/unity_extract.py), position maps of the two Fusion meshes, paint tools."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
G = Path(__file__).resolve().parents[1]; TMP = G/'tmp'; TEX = G/'textures'; V = TMP/'texture/groundcombat/item/weapon'; Y = np.array([.299, .587, .114], np.float32)
sys.path.insert(1, str(G.parent/'src'))
C = lambda *c: np.array(c, np.float32)
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def band(x, lo, hi, s=.001): return smooth(lo-s, lo+s, x)*(1-smooth(hi-s, hi+s, x))
def mix(a, b, m): return a+(np.asarray(b, np.float32)-a)*np.asarray(m, np.float32)[..., None]
def noise(n, scale, seed): return np.asarray(Image.fromarray((np.random.default_rng(seed).random((n//scale+1,)*2)*255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32)/255
def van(name, n):
    a = np.array(Image.open(V/f'{name}.png').convert('RGBA').resize((n, n), Image.LANCZOS), np.float32); return a[..., :3], a[..., 3]
def save(name, rgb, alpha=255):
    a = np.zeros(rgb.shape[:2]+(4,), np.uint8); a[..., :3] = np.clip(rgb, 0, 255); a[..., 3] = np.clip(alpha, 0, 255); TEX.mkdir(exist_ok=True); Image.fromarray(a, 'RGBA').save(TEX/f'{name}.png', optimize=True); print(name)
def posmap(mesh, n):       # x, y up, z along the barrel (muzzle +) in metres of the mesh, 0 where the atlas is empty
    f = TMP/f'pos_{mesh}.npz'
    if not f.exists():
        s = (G.parent/'src/posmap.py').read_text(); env = {}; exec(s[:s.index('def go(')].replace('N = 2048', f'N = {n}'), env); (v, t, nr, tri), = env['load'](TMP/f'mesh/{mesh}.obj').values(); p, q, k, i, c = env['raster']([(v*[-1, 1, 1], t, nr*[-1, 1, 1], tri[:, ::-1])]); np.savez_compressed(f, pos=p, nrm=q, isl=i, cov=c)
    z = np.load(f); return z['pos'], z['nrm'], z['isl'], z['cov']
