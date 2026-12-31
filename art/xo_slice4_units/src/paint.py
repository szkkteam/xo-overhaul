"""Shared paint tools: everything is painted into the vanilla map by body position (posmap.py) and by UV island."""
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, distance_transform_edt as edt, gaussian_filter as gf, label
from geo import *
N = 2048; Y = np.array([.299, .587, .114], np.float32)
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def band(x, lo, hi, s=.0025): return smooth(lo-s, lo+s, x)*(1-smooth(hi-s, hi+s, x))
def mix(a, b, m): return a+(np.asarray(b, np.float32)-a)*np.asarray(m, np.float32)[..., None]
def noise(scale, seed): return np.asarray(Image.fromarray((np.random.default_rng(seed).random((N//scale+1,)*2)*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
def van(mat, prop='_MainTex'):
    im = Image.open(GEO/f'van_{mat}{prop}.png').convert('RGBA').resize((N, N), Image.LANCZOS); a = np.array(im, np.float32); return a[..., :3], a[..., 3].astype(np.uint8)
class Atlas:
    """pos, nrm, part per texel; isl = UV island number, edge = distance to the island border in texels"""
    def __init__(s, name):
        z = np.load(TMP/f'pos_{name}.npz'); s.pos = z['pos'].astype(np.float32); s.nrm = z['nrm'].astype(np.float32); s.part = z['part']; cov = z['cov']
        s.isl = z['isl'].astype(int); ids, s.isl = np.unique(s.isl, return_inverse=True); s.isl = s.isl.reshape(N, N); s.n = len(ids)-1
        b = np.zeros((N, N), bool)                                       # border = uncovered or another island
        for dy, dx in ((0, 1), (1, 0)): d = np.roll(s.isl, (dy, dx), (0, 1)) != s.isl; b |= d
        s.edge = edt(cov & ~b); s.cov = cov; s.x, s.y, s.z = (s.pos[..., k] for k in range(3)); s.ax = np.abs(s.x)
    def median(s, img): f = img.reshape(N*N, -1); return np.array([np.median(f[i], axis=0) if len(i) else f[0]*0 for i in per_island(s.isl, s.n)])
def per_island(isl, n):
    o = np.argsort(isl.ravel(), kind='stable'); c = np.cumsum(np.bincount(isl.ravel(), minlength=n+1)); return [o[a:b] for a, b in zip(np.r_[0, c[:-1]], c)]
def tone(lum, isl, n, lo=.35, hi=1.9, p=1.0):
    """vanilla shading of each island relative to its own middle tone: keeps folds, bevel lines, scratches"""
    m = np.ones(n+1, np.float32)
    for k, i in enumerate(per_island(isl, n)):
        if len(i): m[k] = max(np.median(lum.ravel()[i]), 6)
    return np.clip(lum/m[isl], lo, hi)**p
def save(rgb, alpha, name): TEX.mkdir(exist_ok=True); Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha]), 'RGBA').save(TEX/f'{name}.png', optimize=True); print(name)
