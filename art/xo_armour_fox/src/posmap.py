"""Rasterise meshes into texture space: per texel the 3D point in the bind pose. tmp/pos_<material>.npz"""
import numpy as np
from common import *
N = 2048

def raster(meshes):
    pos = np.zeros((N, N, 3), np.float32); part = np.zeros((N, N), np.uint8)
    for k, (name, tris) in enumerate(meshes, 1):
        v, t, f = load_obj(mesh_path(name, tris))
        for tri in f:
            p = v[tri[:, 0]]; uv = t[tri[:, 1]] % 1.0
            x = uv[:, 0]*N - .5; y = (1-uv[:, 1])*N - .5
            x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), N-1)
            y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), N-1)
            d = (y[1]-y[2])*(x[0]-x[2]) + (x[2]-x[1])*(y[0]-y[2])
            if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
            a = ((y[1]-y[2])*(gx-x[2]) + (x[2]-x[1])*(gy-y[2]))/d
            b = ((y[2]-y[0])*(gx-x[2]) + (x[0]-x[2])*(gy-y[2]))/d
            c = 1-a-b
            m = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
            pos[gy[m], gx[m]] = a[m, None]*p[0] + b[m, None]*p[1] + c[m, None]*p[2]
            part[gy[m], gx[m]] = k
    # pad the islands so that paint runs over their edges
    for _ in range(10):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.roll(part, (dy, dx), (0, 1)); m = (part == 0) & (src > 0)
            pos[m] = np.roll(pos, (dy, dx), (0, 1))[m]; part[m] = src[m]
    return pos, part

import sys
ALL = {'tactical': [('Xeno_Tactical_Body_FlatBP', 10644)],
       'combat': [('Xeno_Combat_Body_L', 11008), ('Xeno_Combat_Helmet', None)],
       'warden': [('Xeno_Warden_Body_L', 10864), ('Xeno_Warden_Helmet', None)],
       'guardian': [('Xeno_Guardian_Body_L', 11570), ('Xeno_Guardian_Helmet', None)],
       'colossus': [('colossus_mesh', 28342)]}
for mat in sys.argv[1:] or ALL:
    pos, part = raster(ALL[mat])
    np.savez_compressed(TMP/f'pos_{mat}.npz', pos=pos, part=part)
    print(mat, (part > 0).mean())
