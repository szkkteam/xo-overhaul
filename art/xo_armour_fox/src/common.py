from pathlib import Path
import json
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
ART = ROOT/'art/xo_armour_fox'; TMP = ART/'tmp'; MESH = TMP/'mesh'

def load_obj(path):
    v, t, vt, f = [], [], [], []
    for l in open(path, encoding='utf-8'):
        s = l.split()
        if not s: continue
        if s[0] == 'v': v.append([float(x) for x in s[1:4]])
        elif s[0] == 'vt': t.append([float(x) for x in s[1:3]])
        elif s[0] == 'f':
            f.append([[int(i or 0)-1 for i in (c.split('/')+['', ''])[:2]] for c in s[1:4]])
    return np.array(v), np.array(t), np.array(f)

def mesh_path(name, tris=None):
    for p in sorted(MESH.glob(name+'*.obj')):
        if p.stem.split('__')[0] != name: continue
        if tris is None or len(load_obj(p)[2]) == tris: return p
    raise FileNotFoundError(name)
