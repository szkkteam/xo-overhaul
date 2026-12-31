"""Shared paint tools: everything is painted into the vanilla map by body position (posmap.py) and by UV island."""
import numpy as np
from PIL import Image, ImageDraw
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
C = lambda *c: np.array(c, np.float32)
rel = lambda v, m, s=30, lo=.25, hi=1.7: np.clip(gf(v, .6)/np.maximum(gf(v*m, 60)/np.maximum(gf(m.astype(np.float32), 60), .02), 8), lo, hi)      # shading against the local middle tone
def roundel(ring=(238, 112, 22), S=512):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S/2; d.ellipse([8, 8, S-8, S-8], fill=(38, 44, 54, 255)); d.ellipse([34, 34, S-34, S-34], fill=ring+(255,)); d.ellipse([74, 74, S-74, S-74], fill=(38, 44, 54, 255))
    for k in range(4):
        a = np.pi/4+k*np.pi/2; p = lambda t, w: (c+np.cos(a)*t-np.sin(a)*w, c+np.sin(a)*t+np.cos(a)*w); d.polygon([p(20, -30), p(165, -44), p(188, 0), p(165, 44), p(20, 30)], fill=(222, 224, 224, 255))
    return np.asarray(im, np.float32)
def decal(out, img, u, v, size, m):
    S = img.shape[0]; px, py = (u/size+.5)*S, (.5-v/size)*S; ok = (px > 0) & (px < S-1) & (py > 0) & (py < S-1); q = np.zeros((N, N, 4), np.float32); q[ok] = img[py[ok].astype(int), px[ok].astype(int)]
    return mix(out, q[..., :3], gf(q[..., 3]/255, .7)*m)
def pad_out(img, cov): i = edt(~cov, return_distances=False, return_indices=True); return img[i[0], i[1]]      # run the paint into the gutters for the small mip levels
