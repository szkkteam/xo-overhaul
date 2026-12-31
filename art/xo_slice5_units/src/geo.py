"""Shared: posed meshes baked from the game by Check5.cs (Unity body space: Y up, Z front, X right) and the vanilla maps."""
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; ART = ROOT/'art/xo_slice5_units'; TMP = ART/'tmp'; GEO = TMP/'geo'; TEX = ART/'textures'
def load(path):
    """-> {(group, material): (v[n,3], uv[n,2], nrm[n,3], tri[m,3])}, vertices shared per group"""
    G = {}; v, t, n = [], [], []; g = mat = None; faces = {}
    for l in open(path, encoding='utf-8'):
        k = l[:2]
        if k == 'v ': v.append([float(x) for x in l.split()[1:4]])
        elif k == 'vt': t.append([float(x) for x in l.split()[1:3]])
        elif k == 'vn': n.append([float(x) for x in l.split()[1:4]])
        elif k == 'g ': g = l[2:].strip()
        elif k == 'us': mat = l.split(None, 1)[1].strip()
        elif k == 'f ': faces.setdefault((g, mat), []).append([[int(i or 0)-1 for i in (c.split('/')+['', ''])[:3]] for c in l.split()[1:4]])
    v, t, n = np.array(v, np.float32), np.array(t, np.float32), np.array(n, np.float32) if n else None
    for key, f in faces.items():
        f = np.array(f).reshape(-1, 3); u, inv = np.unique(f, axis=0, return_inverse=True)
        G[key] = (v[u[:, 0]], t[u[:, 1]], n[u[:, 2]] if n is not None and len(n) else np.zeros((len(u), 3), np.float32), inv.reshape(-1, 3))
    return G
