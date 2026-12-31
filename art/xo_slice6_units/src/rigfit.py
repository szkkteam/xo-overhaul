"""Bolt-on armour against the real clips (bone matrices measured in Unity, skinning done here):
  python rigfit.py timberwolf            report: what of the body and the gun sits inside each part, per clip
  python rigfit.py timberwolf --preview  posed OBJs (armour space) -> tmp/preview/<pose>.obj for armour/preview.py
  python rigfit.py timberwolf --local    parts in bone-local space -> tmp/<set>_local.obj (what Unity and the game hang on the bones)
armour/<set>.obj is in ARMOUR SPACE (see rig.py); objects are named <bone>__<label>."""
import sys, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
A = Path(__file__).resolve().parents[1]; R = A/'armour/ref'
rig = json.load(open(R/'rig.json')); B = {b['name']: np.array(b['bindpose']) for b in rig['bones']}; NAMES = [b['name'] for b in rig['bones']]
body = np.load(R/'body.npz')
SWAP = [0, 2, 1]                        # armour space <-> Unity (its own inverse)
POSES = ['idle', 'aim', 'shoot', 'walk0', 'walk1', 'walk2', 'walk3', 'hit', 'fall', 'death']
h = lambda v: np.c_[v, np.ones(len(v))]

def load_parts(path):
    V, VT, parts, cur = [], [], {}, None
    for line in open(path):
        s = line.split()
        if not s: continue
        if s[0] == 'v': V.append([float(x) for x in s[1:4]])
        elif s[0] == 'vt': VT.append([float(x) for x in s[1:3]])
        elif s[0] == 'o': cur = s[1]; parts[cur] = {'f': [], 'm': []}; mat = 'armour'
        elif s[0] == 'usemtl': mat = s[1]
        elif s[0] == 'f':
            idx = [c.split('/') for c in s[1:]]
            for k in range(1, len(idx)-1):
                tri = [idx[0], idx[k], idx[k+1]]
                parts[cur]['f'].append([[int(c[0])-1, int(c[1])-1] for c in tri]); parts[cur]['m'].append(mat)
    V, VT = np.array(V), np.array(VT)
    for name, p in parts.items():
        assert name.split('__')[0] in B, f'{name}: no such bone'
        p['f'] = np.array(p['f'])
    return V, VT, parts

def mats(pose): return {k: np.array(v).reshape(4, 4) for k, v in json.load(open(A/f'tmp/geo/{pose}.json'))['bones'].items()}
def skin(M):
    v = h(body['v']); out = 0
    T = np.stack([M[n] @ B[n] if n in M else np.eye(4) for n in NAMES])
    for k in range(body['bi'].shape[1]):
        out = out+body['bw'][:, k, None]*np.einsum('nij,nj->ni', T[body['bi'][:, k]], v)
    return out[:, :3][:, SWAP]
def gun(pose):
    out = []
    for g in json.load(open(A/f'tmp/geo/{pose}.json'))['gun']:
        z = np.load(A/f"tmp/guns/{g['mesh']}.npz") if (A/f"tmp/guns/{g['mesh']}.npz").exists() else None
        if z is None: continue
        v = (h(z['v']) @ np.array(g['m']).reshape(4, 4).T)[:, :3][:, SWAP]
        out.append((v, z['t'].reshape(-1, 3)))
    return out
def pose_part(M, name, v):              # v in armour space at bind
    bone = name.split('__')[0]
    return (h(v[:, SWAP]) @ (M[bone] @ B[bone]).T)[:, :3][:, SWAP]

def inside(points, tri):
    """generalised winding number > 0.5; tri = (T,3,3)"""
    out = np.zeros(len(points), bool)
    for s in range(0, len(points), 400):
        a, b, c = (tri[None, :, i]-points[s:s+400, None] for i in range(3))
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        num = np.einsum('ptk,ptk->pt', a, np.cross(b, c))
        den = la*lb*lc+(a*b).sum(2)*lc+(b*c).sum(2)*la+(c*a).sum(2)*lb
        out[s:s+400] = np.abs(2*np.arctan2(num, den).sum(1)/(4*np.pi)) > .5
    return out
def surface(tri, n=6000):
    rng = np.random.default_rng(1)
    area = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)
    i = rng.choice(len(tri), n, p=area/area.sum()); r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
    return tri[i, 0]*(1-r1)[:, None]+tri[i, 1]*(r1*(1-r2))[:, None]+tri[i, 2]*(r1*r2)[:, None]

def group(n):
    if 'hand' in n or any(k in n for k in ('thumb', 'index', 'middle', 'ring', 'pinky')): return 'hand'
    if 'arm' in n: return 'arm'
    if 'head' in n or 'neck' in n: return 'head'
    if 'leg' in n or 'foot' in n or 'toe' in n: return 'leg'
    return 'trunk'
BG = np.array([group(NAMES[i]) for i in body['dom']]); SIDE = np.array([NAMES[i][:2] if NAMES[i][:2] in ('L_', 'R_') else '' for i in body['dom']])

def report(setname):
    V, VT, parts = load_parts(A/f'armour/{setname}.obj')
    ntris = sum(len(p['f']) for p in parts.values())
    print(f'{setname}: {len(parts)} parts, {ntris} triangles (budget about 6000)')
    worst = {}
    for pose in POSES:
        M = mats(pose); body_v = skin(M); guns = gun(pose); low = 9; lines = []
        for name, p in parts.items():
            bone = name.split('__')[0]; tri = pose_part(M, name, V[p['f'][..., 0].ravel()]).reshape(-1, 3, 3); low = min(low, tri[..., 1:].reshape(-1, 2)[:, 1].min())
            tri_h = tri; lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0); tree = cKDTree(surface(tri))
            own = group(bone); side = bone[:2] if bone[:2] in ('L_', 'R_') else ''
            found = {}
            def hit(kind, pts):
                pts = pts[np.all((pts > lo) & (pts < hi), axis=1)]
                if len(pts) == 0: return
                pts = pts[inside(pts, tri)]
                if len(pts) == 0: return
                d = tree.query(pts)[0]; n = int((d > .008).sum())
                if n > 3: found[kind] = (n, round(float(d.max())*100, 1))
            for kind in ('hand', 'arm', 'head', 'leg'):
                m = BG == kind
                if own == kind or (own == 'arm' and kind == 'hand'): m = m & (SIDE != side) if side else m & False      # the limb it is bolted to
                if own == 'head' and kind == 'head': m = m & False
                hit(kind, body_v[m])
            for gv, gt in guns:
                hit('gun', np.vstack([gv, surface(gv[gt], 2500)]))
            if found:
                lines.append(f"    {name}: "+', '.join(f'{k} {n} pts, {d} cm' for k, (n, d) in found.items()))
                for k, (n, d) in found.items(): worst[k] = max(worst.get(k, 0), d)
        print(f'  {pose}: lowest armour point {low*100:.0f} cm' + ('' if lines else '; nothing cuts'))
        for l in lines: print(l)
    print('worst depth per kind (cm, body at size 1):', worst or 'none')

def preview(setname):
    V, VT, parts = load_parts(A/f'armour/{setname}.obj'); out = A/'tmp/preview'; out.mkdir(parents=True, exist_ok=True)
    for pose in POSES+['bind']:
        with open(out/f'{pose}.obj', 'w') as f:
            base = 0
            def add(name, v, t):
                nonlocal base
                f.write(f'o {name}\n')
                for p in v: f.write('v %.4f %.4f %.4f\n' % tuple(p))
                for a in t: f.write('f %d %d %d\n' % tuple(a+1+base))
                base += len(v)
            if pose == 'bind': add('body', body['v'][:, SWAP], body['t'][:, [0, 2, 1]])
            else:
                M = mats(pose); add('body', skin(M), body['t'][:, [0, 2, 1]])
                for i, (gv, gt) in enumerate(gun(pose)): add(f'gun{i}', gv, gt[:, [0, 2, 1]])
            for name, p in parts.items():
                v = V[p['f'][..., 0].ravel()]
                if pose != 'bind': v = pose_part(M, name, v)
                add(name, v, np.arange(len(v)).reshape(-1, 3))
    print('preview OBJs in', out)

def local(setname):
    V, VT, parts = load_parts(A/f'armour/{setname}.obj')
    with open(A/f'tmp/{setname}_local.obj', 'w') as f:
        for t in VT: f.write('vt %.5f %.5f\n' % tuple(t))
        base = 0
        for name, p in parts.items():
            bone = name.split('__')[0]; v = V[p['f'][..., 0].ravel()]
            q = (h(v[:, SWAP]) @ B[bone].T)[:, :3]
            f.write(f'o {name}\n')
            for x in q: f.write('v %.5f %.5f %.5f\n' % tuple(x))
            for k, tri in enumerate(p['f']):      # reversed: the axis swap mirrors the winding
                f.write('f '+' '.join(f'{base+3*k+j+1}/{tri[j, 1]+1}' for j in (0, 2, 1))+'\n')
            base += len(v)

if __name__ == '__main__':
    n = sys.argv[1]
    {'--preview': preview, '--local': local}.get(sys.argv[2] if len(sys.argv) > 2 else '', report)(n)
