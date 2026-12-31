"""Bind-pose point, normal and part number of every texel (2048). tmp/pos_<name>.npz"""
import sys
from geo import *
N = 2048
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def islands(t, f):
    _, u = np.unique(np.round(t*8192).astype(int), axis=0, return_inverse=True); g = u.ravel()[f]; r = np.r_[g[:, 0], g[:, 1]]; c = np.r_[g[:, 1], g[:, 2]]
    return connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(g.max()+1,)*2), directed=False)[1][g[:, 0]]
def raster(parts):
    pos = np.zeros((N, N, 3), np.float32); nrm = np.zeros((N, N, 3), np.float32); part = np.zeros((N, N), np.uint8); isl = np.zeros((N, N), np.uint16); base = 1; over = 0
    for k, (v, t, n, f) in enumerate(parts, 1):
        ids = islands(t, f)+base; base = int(ids.max())+1
        for tri, num in zip(f, ids):
            p, uv, q = v[tri], t[tri] % 1.0 if t[tri].max() > 1.001 else t[tri], n[tri]
            x = uv[:, 0]*N-.5; y = (1-uv[:, 1])*N-.5
            x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), N-1); y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), N-1)
            d = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
            a = ((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; b = ((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; c = 1-a-b
            m = (a >= -.02) & (b >= -.02) & (c >= -.02); P = a[m, None]*p[0]+b[m, None]*p[1]+c[m, None]*p[2]; Y, X = gy[m], gx[m]
            old = part[Y, X] > 0; over += int((np.linalg.norm(pos[Y, X]-P, axis=1)[old] > .04).sum())
            pos[Y, X] = P; nrm[Y, X] = a[m, None]*q[0]+b[m, None]*q[1]+c[m, None]*q[2]; part[Y, X] = k; isl[Y, X] = num
    cov = part > 0
    print('covered', round(float((part > 0).mean()), 3), 'texels shared by two places', over)
    for _ in range(10):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.roll(part, (dy, dx), (0, 1)); m = (part == 0) & (src > 0)
            pos[m] = np.roll(pos, (dy, dx), (0, 1))[m]; nrm[m] = np.roll(nrm, (dy, dx), (0, 1))[m]; part[m] = src[m]; isl[m] = np.roll(isl, (dy, dx), (0, 1))[m]
    return pos, nrm, part, isl, cov
def go(name, parts): p, n, k, i, c = raster(parts); np.savez_compressed(TMP/f'pos_{name}.npz', pos=p.astype(np.float16), nrm=n.astype(np.float16), part=k, isl=i, cov=c); print(name, [len(x[0]) for x in parts])
def flip(path): (v, t, n, f), = load(path).values(); return v*[-1, 1, 1], t, n*[-1, 1, 1], f[:, ::-1]
# bind pose from `unity_extract.py mesh` (a baked rest pose is twisted: the prefab stands with a gun in its hands)
go('psyp', [flip(TMP/'mesh/mesh/psyon_officer_suit.obj')]); go('psyb', [flip(TMP/'mesh/mesh/psyon_officer_body.obj')]); go('androl', [flip(TMP/'mesh/mesh/andronGuard_mesh.obj')])
for k, g, m in (('serv', 'servitor', 'servitor'), ('alpha', 'reaper_alpha', 'reaper_alpha'), ('biter', 'bitermesh', 'biter_clr')): go(k, [load(GEO/f'{k}_none.obj')[(g, m)]])
import shutil; shutil.copyfile(ART.parent/'xo_slice4_units/tmp/pos_droid.npz', TMP/'pos_andron3.npz')
