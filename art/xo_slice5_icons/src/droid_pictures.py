"""Droid MK3 and MK4 with the unit artist's body textures: project pictures, paperdolls, wrecks. Run again after he changes the paint.

  python art/xo_slice5_icons/src/droid_pictures.py && python art/xo_slice5_icons/src/install.py mods/_xo_next
Needs the poses of bake.sh in tmp/geo and the gun mesh:
  python tools/art/unity_extract.py mesh "^fusion_lmg$" --out art/xo_slice5_icons/tmp
"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; T = HERE / 'tmp'; G = T / 'geo'; TEX = R / 'art/xo_slice5_units/textures'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
BODY = {'mk3': 'andron_warrior_red', 'mk4': 'andron_guard_blue_dark'}      # vanilla material of the body

def light(p):                                            # the gun is too dark at 248x165 otherwise
    q = T / f'light_{p.name}'; Image.open(p).convert('RGB').point(lambda v: min(255, int(255 * (v / 255) ** .75 * 1.15))).save(q); return str(q)

def gun(name):
    """The gun's mesh cannot be read in Unity, but bake.log has its matrix (mesh -> body space) for each pose, in the order of droid_jobs.txt."""
    sys.path[:0] = [str(R / 'art/xo_slice4_items'), str(R / 'art/xo_slice4_units/src')]; from droid_projects import rd
    names = [l.split('bake=')[1].split()[0] for l in open(HERE / 'src/droid_jobs.txt') if 'bake=' in l]; mats = re.findall(r'BAKE skip unreadable human_fusion_lmg mat=([-\d., ]+)', (T / 'bake.log').read_text(errors='ignore')); assert len(mats) == len(names)
    M = np.array([[float(x) for x in row.split(',')] for row in mats[names.index(name)].split()]); v, t, n, F = rd(next((T / 'mesh').glob('fusion_lmg*.obj'))); v = v @ M[:3, :3].T + M[:3, 3]; n = n @ M[:3, :3].T; n /= np.linalg.norm(n, axis=1, keepdims=True); f = T / f'gun_{name}.obj'
    f.write_text('\n'.join(['g gun', 'usemtl human_fusion_lmg'] + ['v %.5f %.5f %.5f' % tuple(x) for x in v] + ['vt %.5f %.5f' % tuple(x) for x in t] + ['vn %.4f %.4f %.4f' % tuple(x) for x in n] + ['f ' + ' '.join(f'{i + 1}/{i + 1}/{i + 1}' for i in x) for x in F])); return {'obj': str(f), 'tex': None, 'at': (0, 0, 0), 'yaw': 0}

def main():
    guns = {p.name[4:-12]: {'_MainTex': light(p)} for p in G.glob('van_*_MainTex.png') if 'andron' not in p.name}
    for m in guns:
        if (G / f'van_{m}_EmissionMap.png').exists(): guns[m]['_EmissionMap'] = str(G / f'van_{m}_EmissionMap.png')
    fig = lambda k, pose: {'obj': str(G / f'{k}_{pose}.obj'), 'tex': {BODY[k]: {'_MainTex': str(TEX / f'xo_droid_{k}_clr.png'), '_EmissionMap': str(TEX / f'xo_droid_{k}_em.png')}, **guns}, 'at': (0, 0, 0), 'yaw': 0}
    held = lambda k, pose: [fig(k, pose), {**gun(f'{k}_{pose}'), 'tex': guns}]
    base = {'res': [992, 660], 'scale': 1.02, 'target': [0, .925, 0], 'bg': None, 'samples': 64, 'light': 1.0}
    shots = [{'name': 'mk3', 'yaw': -38, 'pitch': 10, **base, 'figures': held('mk3', 'idle1')}, {'name': 'mk4', 'yaw': 34, 'pitch': 8, **base, 'scale': .90, 'target': [0, 1.02, 0], 'figures': held('mk4', 'shoot')}]
    shots += [dict(name=f'doll_{k}', res=[2626, 3500], yaw=28, pitch=12, scale=1.86, target=[0, .74, 0], bg=None, samples=64, light=.8, figures=[fig(k, 'idle1')]) for k in BODY]      # camera of slice 4's paperdoll
    cfg = T / 'droid.json'; cfg.write_text(json.dumps({'out': str(T), 'shots': shots})); r = subprocess.run([BL, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(R / 'art/xo_slice4_units/src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-2500:] + r.stderr[-1500:])
    for k in BODY:                                       # same finish as droid_projects.py of slice 4
        a = np.asarray(Image.open(T / f'{k}.png').convert('RGBA')).astype(float).copy(); al = a[..., 3] / 255; c = a[..., :3] / 255; c = np.clip((c - .13) * 1.12, 0, 1) ** 1.18; l = c.mean(2, keepdims=True); c = np.clip(l + (c - l) * 1.12, 0, 1); c += np.clip(c - np.stack([gf(c[..., i], 5) for i in range(3)], -1), -.2, .2) * .55
        ln = np.clip(gf(al, 2.6) * 2.4, 0, 1) * .85; oa = al + ln * (1 - al); q = al / np.maximum(oa, 1e-3); o = np.zeros_like(a); o[..., :3] = np.clip(c, 0, 1) * 255 * q[..., None] + 10 * (1 - q)[..., None]; o[..., 3] = oa * 255
        Image.fromarray(o.clip(0, 255).astype(np.uint8), 'RGBA').resize((248, 165), Image.LANCZOS).save(HERE / f'icons/xo_droid_{k}.png'); print('done', k)
    dolls(); wrecks()

def dolls():                                             # finish of art/xo_slice4_units/src/pictures.py
    for k in BODY:
        a = Image.open(T / f'doll_{k}.png').convert('RGBA'); f = np.asarray(a, np.float32).copy(); l = f[..., :3] / 255; yy = np.linspace(0, 1, f.shape[0])[:, None, None]; l = np.clip((l - .10) / .80, 0, 1); l = l * l * (3 - 2 * l) * .55 + l * .45; m = l.mean(-1, keepdims=True); f[..., :3] = np.clip(np.clip(m + (l - m) * 1.10, 0, 1) * (1.04 - .16 * yy), 0, 1) * 255
        S = (1313, 1750); a = Image.fromarray(f.astype(np.uint8), 'RGBA').resize(S, Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2)); e = Image.new('RGBA', S, (12, 14, 18, 255)); e.putalpha(a.getchannel('A').filter(ImageFilter.MaxFilter(3))); d = Image.alpha_composite(e, a)
        b = d.getbbox(); yy, xx = np.mgrid[:1750, :1313]; g = np.zeros((1750, 1313, 4), np.uint8); g[..., 3] = np.exp(-(((xx - (b[0] + b[2]) / 2) / 300) ** 2 + ((yy - b[3] + 60) / 75) ** 2) ** 1.3) * 150; Image.alpha_composite(Image.fromarray(g, 'RGBA'), d).save(HERE / f'icons/xo_droid_{k}^default^armour.png'); print('doll', k, b)

def wrecks():
    """The unit artist's own wreck painting (art/xo_slice5_units/src/corpses.py), so there is only one version of it."""
    sys.path.insert(0, str(R / 'art/xo_slice5_units/src')); import corpses as C; C.O = HERE / 'icons'; C.mk3(); C.mk4(); print('wrecks')

if __name__ == '__main__': main()
