"""Build-project pictures of the combat droid, rendered with the unit artist's body textures (run again after he changes them).

  python art/xo_slice4_items/droid_projects.py [--install mods/<mod>]

MK1 = ballistic LMG, MK2 = Gauss LMG in firing stance. Needs his baked poses (art/xo_slice4_units/tmp/geo) and the vanilla ballistic LMG:
  python tools/art/unity_extract.py mesh "^ballistic_machinegun_(belt|body|mag|top)|^human_gauss_lmg" --out art/xo_slice4_items/tmp
  python tools/art/unity_extract.py textures "ballistic_lmg_diffuse" --out art/xo_slice4_items/tmp
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
R = Path(__file__).resolve().parents[2]; U = R / 'art/xo_slice4_units'; T = R / 'art/xo_slice4_items/tmp'; OUT = R / 'art/xo_slice4_items/icons'; sys.path.insert(0, str(U / 'src'))
import geo
BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'

def rd(f):                                               # UnityPy OBJ (X mirrored) -> Unity space
    v, t, n, F = [], [], [], []
    for l in open(f):
        k = l.split()
        if not k: continue
        if k[0] == 'v': v.append([-float(k[1]), float(k[2]), float(k[3])])
        elif k[0] == 'vt': t.append([float(x) for x in k[1:3]])
        elif k[0] == 'vn': n.append([-float(k[1]), float(k[2]), float(k[3])])
        elif k[0] == 'f': F.append([int(c.split('/')[0]) - 1 for c in k[1:4]][::-1])
    return np.array(v), np.array(t), np.array(n), np.array(F)

def ballistic(pose):
    """Put the vanilla ballistic LMG where the baked pose holds the Gauss LMG: same grip point, same barrel direction."""
    gv, _, _, _ = rd(T / 'mesh/human_gauss_lmg.obj'); v = next(x[0] for k, x in geo.load(str(geo.GEO / f'droid_{pose}.obj')).items() if k[0] == 'human_gauss_lmg'); ca, cb = gv.mean(0), v.mean(0)
    s = np.sqrt(((v - cb) ** 2).sum() / ((gv - ca) ** 2).sum()); A, _, Vt = np.linalg.svd((gv - ca).T @ (v - cb)); M = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ A.T))]) @ A.T; assert np.abs(((gv - ca) @ M.T) * s + cb - v).max() < .004
    q = lambda p: np.stack([p[:, 2], p[:, 1], -p[:, 0]], 1); f = T / f'ballistic_{pose}.obj'; V, X, N, L, k = [], [], [], ['g ballistic_lmg', 'usemtl ballistic_lmg'], 1
    for part in ('body', 'top', 'mag', 'belt'):          # prefab: every part at (-0.014, 0, 0.026), model scale 0.66
        b, t, n, F = rd(T / f'mesh/ballistic_machinegun_{part}.obj'); p = (q(b + [-.014, 0, .026]) * .66 / s - ca) @ M.T * s + cb; V += list(p); X += list(t); N += list(q(n) @ M.T); L += ['f ' + ' '.join(f'{i + k}/{i + k}/{i + k}' for i in x) for x in F]; k += len(b)
    f.write_text('\n'.join(L[:2] + ['v %.5f %.5f %.5f' % tuple(x) for x in V] + ['vt %.5f %.5f' % tuple(x) for x in X] + ['vn %.4f %.4f %.4f' % tuple(x) for x in N] + L[2:])); return f

def main():
    tex = {'andron_warrior_red': {'_MainTex': str(U / 'textures/xo_droid_clr.png'), '_EmissionMap': str(U / 'textures/xo_droid_em.png')}}; lmg = T / 'ballistic_light.png'; im = Image.open(next(T.rglob('ballistic_lmg_diffuse.png'))).convert('RGB'); im.point(lambda v: min(255, int(255 * (v / 255) ** .72 * 1.25))).save(lmg)      # the gun is almost black at 248x165 otherwise
    body = lambda p, **k: {'obj': str(geo.GEO / f'droid_{p}.obj'), 'tex': tex, 'at': (0, 0, 0), 'yaw': 0, **k}; base = {'res': [992, 660], 'scale': 1.02, 'target': [0, .925, 0], 'bg': None, 'samples': 64, 'light': 1.0}
    shots = [{'name': 'mk1', 'yaw': -38, 'pitch': 10, **base, 'figures': [body('idle1', hide=['human_gauss_lmg']), {'obj': str(ballistic('idle1')), 'tex': {'ballistic_lmg': {'_MainTex': str(lmg)}}, 'at': (0, 0, 0), 'yaw': 0}]}, {'name': 'mk2', 'yaw': 34, 'pitch': 8, **base, 'figures': [body('shoot')]}]
    cfg = T / 'droid.json'; cfg.write_text(json.dumps({'out': str(T), 'shots': shots})); r = subprocess.run([BL, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(U / 'src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-2500:] + r.stderr[-1500:])
    for k in ('mk1', 'mk2'):                             # vanilla vehicle look: strong contrast, dark outline, cut at the knees like the armour pictures
        a = np.asarray(Image.open(T / f'{k}.png').convert('RGBA')).astype(float).copy(); al = a[..., 3] / 255; c = a[..., :3] / 255; c = np.clip((c - .13) * 1.12, 0, 1) ** 1.18; l = c.mean(2, keepdims=True); c = np.clip(l + (c - l) * 1.12, 0, 1); c += np.clip(c - np.stack([gf(c[..., i], 5) for i in range(3)], -1), -.2, .2) * .55
        ln = np.clip(gf(al, 2.6) * 2.4, 0, 1) * .85; dark = ln; oa = al + dark * (1 - al)
        o = np.zeros_like(a); o[..., :3] = np.clip(c, 0, 1) * 255 * (al / np.maximum(oa, 1e-3))[..., None] + 10 * (1 - al / np.maximum(oa, 1e-3))[..., None]; o[..., 3] = oa * 255; Image.fromarray(o.clip(0, 255).astype(np.uint8), 'RGBA').resize((248, 165), Image.LANCZOS).save(OUT / f'xo_droid_{k}.png')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ns = ap.parse_args(); main()
    if ns.install: q = R / ns.install / 'texture/strategy/ui/engineering'; [shutil.copy2(OUT / f'xo_droid_{k}.png', q) for k in ('mk1', 'mk2')]; print('installed 2')
