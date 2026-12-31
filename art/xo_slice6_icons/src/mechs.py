"""Spiritwolf and Timberwolf in the unit artist's paint: project picture, paperdoll, portrait (camera and finish of the droids).
  python art/xo_slice6_icons/src/mechs.py [spiritwolf|timberwolf]
Needs his bakes art/xo_slice6_units/tmp/geo/{a3,al}_idle.obj (idle pose with the Gauss LMG) and mk4_shoot.obj of slice 5 (bake.sh, same body as `al`).
The Timberwolf must read as the heavier machine: firing stance, low camera, closer frame, and STOUT times as broad as the game body."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; T = HERE / 'tmp'; T.mkdir(exist_ok=True); U = R / 'art/xo_slice6_units'; G = U / 'tmp/geo'; S5 = R / 'art/xo_slice5_icons'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; STOUT = 1.15
def edit(src, dst, only=None, M=None, wide=1.0):         # copy an OBJ: move one group by M, then broaden
    out, on = [], False
    for l in open(src):
        if l.startswith('g '): on = only and only in l
        if l.startswith(('v ', 'vn ')):
            k = l.split()[0]; v = np.array([float(x) for x in l.split()[1:4]])
            if on and M is not None: v = M[:3, :3] @ v + (M[:3, 3] if k == 'v' else 0)
            q = np.array([wide, 1, wide]); v = v * q if k == 'v' else v / q; v = v if k == 'v' else v / max(np.linalg.norm(v), 1e-6); l = k + ' %.5f %.5f %.5f\n' % tuple(v)
        out.append(l)
    dst.write_text(''.join(out)); return str(dst)
def shoot_matrix():                                      # palm of the shooting pose against the idle pose, from the gun matrices in slice 5's bake log
    names = [l.split('bake=')[1].split()[0] for l in open(S5 / 'src/droid_jobs.txt') if 'bake=' in l]; ms = re.findall(r'BAKE skip unreadable human_fusion_lmg mat=([-\d., ]+)', (S5 / 'tmp/bake.log').read_text(errors='ignore')); M = {n: np.array([[float(x) for x in r.split(',')] for r in m.split()]) for n, m in zip(names, ms)}; return M['mk4_shoot'] @ np.linalg.inv(M['mk4_idle1'])
def figs(u):
    mat = {'spiritwolf': 'andron_warrior_red', 'timberwolf': 'andron_guard_blue_dark'}[u]; X = U / 'textures' / u; tex = {mat: {'_MainTex': str(X / f'{mat}.png'), '_EmissionMap': str(X / f'{mat}_em.png')}, 'human_gauss_lmg': {'_MainTex': str(G / 'van_human_gauss_lmg_MainTex.png')}}
    f = lambda o, **k: {'obj': o, 'tex': tex, 'at': (0, 0, 0), 'yaw': 0, 'hide': ['dropshadow'], **k}
    if u == 'spiritwolf': o = str(G / 'a3_idle.obj'); return [f(o)], [f(o, hide=['dropshadow', 'human_gauss_lmg'])]
    i = edit(G / 'al_idle.obj', T / 'tw_idle.obj', wide=STOUT); g = edit(G / 'al_idle.obj', T / 'tw_gun.obj', 'gauss', shoot_matrix(), STOUT); s = edit(S5 / 'tmp/geo/mk4_shoot.obj', T / 'tw_shoot.obj', wide=STOUT); return [f(s), f(g, only=['human_gauss_lmg'])], [f(i, hide=['dropshadow', 'human_gauss_lmg'])]
VIEW = {'spiritwolf': (dict(yaw=-38, pitch=10, scale=1.02, target=[0, .925, 0]), dict(yaw=28, pitch=12, scale=1.70, target=[0, .76, 0]), dict(yaw=24, pitch=6, scale=.55, target=[0, 1.215, .02])),
        'timberwolf': (dict(yaw=-20, pitch=-6, scale=.74, target=[-.02, 1.045, 0]), dict(yaw=9, pitch=-2, scale=1.555, target=[0, .73, 0]), dict(yaw=-22, pitch=-7, scale=.50, target=[-.02, 1.19, .02]))}
def curve(im):                                           # finish of art/xo_slice4_units/src/pictures.py
    f = np.asarray(im.convert('RGBA'), np.float32).copy(); l = f[..., :3] / 255; yy = np.linspace(0, 1, f.shape[0])[:, None, None]; l = np.clip((l - .10) / .80, 0, 1); l = l * l * (3 - 2 * l) * .55 + l * .45; m = l.mean(-1, keepdims=True); f[..., :3] = np.clip(np.clip(m + (l - m) * 1.10, 0, 1) * (1.04 - .16 * yy), 0, 1) * 255; return Image.fromarray(f.astype(np.uint8), 'RGBA')
def edged(im, n=3): e = Image.new('RGBA', im.size, (12, 14, 18, 255)); e.putalpha(im.getchannel('A').filter(ImageFilter.MaxFilter(n))); return Image.alpha_composite(e, im)
def calm(p, k):                                          # the render lights lift the camouflage green
    im = Image.open(p).convert('RGBA'); a = np.asarray(im).astype(float).copy(); c = a[..., :3]; l = c.mean(2, keepdims=True); g = np.clip((c[..., 1] - np.maximum(c[..., 0], c[..., 2])) / 12, 0, 1)[..., None]; a[..., :3] = c + (l * np.array([1.0, 1.05, .82]) - c) * k * g; return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
def run(u):
    held, bare = figs(u); a_, b_, c_ = VIEW[u]; base = {'bg': None, 'samples': 64}; k, z = (1.0, 0) if u == 'spiritwolf' else (1.22, .5)
    shots = [{'name': f'{u}_pic', 'res': [992, 660], 'light': k, 'figures': held, **a_, **base}, {'name': f'{u}_doll', 'res': [2626, 3500], 'light': .8 * k, 'figures': bare, **b_, **base}, {'name': f'{u}_head', 'res': [1000, 1000], 'light': .85 * k, 'figures': bare, **c_, **base}]
    cfg = T / f'{u}.json'; cfg.write_text(json.dumps({'out': str(T), 'shots': shots})); r = subprocess.run([BL, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(R / 'art/xo_slice4_units/src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-2500:] + r.stderr[-1500:])
    a = np.asarray(calm(T / f'{u}_pic.png', z)).astype(float).copy(); al = a[..., 3] / 255; c = a[..., :3] / 255; c = np.clip((c - .13) * 1.12, 0, 1) ** 1.18; l = c.mean(2, keepdims=True); c = np.clip(l + (c - l) * 1.12, 0, 1); c += np.clip(c - np.stack([gf(c[..., i], 5) for i in range(3)], -1), -.2, .2) * .55
    ln = np.clip(gf(al, 2.6) * 2.4, 0, 1) * .85; oa = al + ln * (1 - al); q = al / np.maximum(oa, 1e-3); o = np.zeros_like(a); o[..., :3] = np.clip(c, 0, 1) * 255 * q[..., None] + 10 * (1 - q)[..., None]; o[..., 3] = oa * 255
    Image.fromarray(o.clip(0, 255).astype(np.uint8), 'RGBA').resize((248, 165), Image.LANCZOS).save(HERE / f'icons/xo_mech_{u}.png')
    d = edged(curve(calm(T / f'{u}_doll.png', z)).resize((1313, 1750), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2))); b = d.getbbox(); yy, xx = np.mgrid[:1750, :1313]; g = np.zeros((1750, 1313, 4), np.uint8); g[..., 3] = np.exp(-(((xx - (b[0] + b[2]) / 2) / 300) ** 2 + ((yy - b[3] + 60) / 75) ** 2) ** 1.3) * 150; Image.alpha_composite(Image.fromarray(g, 'RGBA'), d).save(HERE / f'icons/xo_{u}^default^armour.png'); print(u, 'doll', b)
    edged(curve(calm(T / f'{u}_head.png', z)).resize((500, 500), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2))).save(HERE / f'icons/xo_{u}^head.png')
if __name__ == '__main__': [run(u) for u in (sys.argv[1:] or VIEW)]
