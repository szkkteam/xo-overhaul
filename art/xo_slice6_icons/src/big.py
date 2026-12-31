"""Mastiff and URSA: every hull picture, rendered from the finished models (art/xo_big_machines, read only) with the lights and finish of the other machines.
  python art/xo_slice6_icons/src/big.py [mastiff|ursa] [--finish]        then: workshop.py mastiff ursa --plates ; sheet_big.py
The wreck is the last frame of the death clip, so it lies as on the map; only soot is added, as on the tanks' wrecks."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
from tanks import soot, HALO_D, HALO_A
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; O = HERE / 'icons'; T = HERE / 'tmp/big'; T.mkdir(parents=True, exist_ok=True); B = R / 'art/xo_big_machines'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; LZ = Image.LANCZOS
s_ = lambda n, clip, frame, yaw, pitch, target, scale, res, light=.54, glow=1.2: dict(name=n, clip=clip, frame=frame, yaw=yaw, pitch=pitch, target=target, scale=scale, res=res, light=light, glow=glow)
M = {'mastiff': dict(id='xo_apc_mastiff', blend=B / 'apc/mastiff_rig.blend', tex=B / 'apc/textures/mastiff', shots=[
        s_('pic', 'idle', 0, 40, 15, [0, 0, .70], 2.60, [2000, 1330]), s_('doll', 'idle', 0, 34, 14, [0, 0, 1.30], 5.05, [2626, 3500]), s_('head', 'idle', 0, 36, 12, [.10, -.12, .98], 2.15, [1500, 1500]), s_('dead', 'destroyed', 60, 32, 30, [0, 0, .60], 3.9, [1500, 1500], .46, 0)], spots=[(610, 860, 34), (905, 800, 42), (1130, 700, 24), (760, 470, 22)]),
     'ursa': dict(id='xo_mech_ursa', blend=B / 'mech/export/ursa.blend', tex=B / 'mech/textures/ursa', shots=[
        s_('pic', 'idle', 0, 28, -6, [.00, -.2, 2.56], 2.62, [2000, 1330]), s_('doll', 'idle', 0, -20, 2, [.06, -.2, 1.84], 4.62, [2626, 3500]), s_('head', 'idle', 0, -24, -3, [-.02, -.45, 2.70], 2.40, [1500, 1500]), s_('dead', 'death', 80, 35, 28, [0, 0, .9], 4.2, [1500, 1500], .56, 0)], soot=.46, spots=[(640, 420, 36), (880, 660, 30), (1130, 640, 40), (700, 700, 24)])}
def solid(im, t=150): return im.getchannel('A').point(lambda v: 255 * (v > t)).getbbox()
def finish(p, sat=.90):                                 # contrast of the painted machines; the render is flatter
    a = np.asarray(Image.open(p).convert('RGBA')).astype(float).copy(); c = a[..., :3] / 255; h = a.shape[0]; c = np.clip((c - .05) / .85, 0, 1); c = c * c * (3 - 2 * c) * .55 + c * .45; l = c.mean(2, keepdims=True); c = np.clip(l + (c - l) * sat, 0, 1); k = h / 260
    c += np.clip(c - np.stack([gf(c[..., i], k) for i in range(3)], -1), -.2, .2) * .35; a[..., :3] = np.clip(c * (1.04 - .16 * np.linspace(0, 1, h)[:, None, None]), 0, 1) * 255; return Image.fromarray(a.astype(np.uint8), 'RGBA')
def halo(im):                                            # outline of the game's item pictures
    a = np.asarray(im).astype(np.float32).copy(); al = a[..., 3] / 255; ha = np.interp(edt(al < .5), HALO_D, HALO_A) / 255; oa = al + ha * (1 - al); a[..., :3] *= (al / np.maximum(oa, 1e-6))[..., None]; a[..., 3] = oa * 255; return Image.fromarray(a.round().astype(np.uint8), 'RGBA')
def edged(im, n=3): e = Image.new('RGBA', im.size, (12, 14, 18, 255)); e.putalpha(im.getchannel('A').filter(ImageFilter.MaxFilter(n))); return Image.alpha_composite(e, im)
sharp = lambda im, r=1.1, k=70: im.filter(ImageFilter.UnsharpMask(r, k, 2))
def fit(im, size, box, up=0): j = im.crop(solid(im, 40)); s = min(box[0] / j.width, box[1] / j.height); j = j.resize((round(j.width * s), round(j.height * s)), LZ); c = Image.new('RGBA', size); c.alpha_composite(j, ((size[0] - j.width) // 2, (size[1] - j.height) // 2 - up)); return c
def ground(d, up, blur, k):                              # soft shadow under wheels or feet
    al = np.asarray(d.getchannel('A')).astype(np.float32); b = solid(d); h = b[3] - b[1]; y0 = b[3] - round(h * up); m = al.copy(); m[:y0] = 0; m = np.roll(m, round(blur * .6), 0); m = gf(m, (blur * .55, blur)); g = np.zeros((*al.shape, 4), np.uint8); g[..., 3] = np.clip(m * k, 0, 200); return Image.alpha_composite(Image.fromarray(g, 'RGBA'), d)
def run(u, render=True):
    m = M[u]
    if render:
        cfg = T / f'{u}.json'; cfg.write_text(json.dumps({'tex': str(m['tex']), 'out': str(T), 'shots': [{**s, 'name': f"{u}_{s['name']}"} for s in m['shots']]}))
        r = subprocess.run([BL, '-b', '--factory-startup', str(m['blend']), '--python-exit-code', '1', '--python', str(HERE / 'src/big_render.py'), '--', str(cfg)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode or 'BIG RENDER DONE' not in r.stdout: sys.exit(r.stdout[-2500:] + r.stderr[-1500:])
    pic, doll, head, dead = (finish(T / f'{u}_{n}.png') for n in ('pic', 'doll', 'head', 'dead')); i = m['id']; a = f'xo_{u}'
    p = fit(pic, (248, 165), (238, 157)) if u == 'mastiff' else pic.resize((248, 165), LZ); sharp(halo(p)).save(O / f'{i}.png')
    d = edged(sharp(doll.resize((1313, 1750), LZ), 1.6)); ground(d, .30 if u == 'mastiff' else .10, 34, .95).save(O / f'{a}^default^armour.png')
    edged(sharp(head.resize((500, 500), LZ), 1.2, 60)).save(O / f'{a}^head.png')
    w = np.asarray(dead).astype(np.float32).copy(); w = soot(w, 7 if u == 'mastiff' else 12, m.get('soot', .54), m['spots']); w[..., :3] *= 1.15; w = Image.fromarray(w.clip(0, 255).astype(np.uint8), 'RGBA'); c = halo(sharp(fit(w, (300, 300), (284, 284))))
    for s in ('dead', 'stunned'): c.save(O / f'mechanical^xenonaut^{a}^{s}^default^default.png')
    sharp(fit(w, (248, 165), (236, 157))).save(O / f'{i}_wreckage.png'); print(u, 'doll', solid(d), 'pic', solid(p), 'head', solid(head.resize((500, 500))), 'dead', solid(c))
    import workshop; workshop.at_wreck(i[3:])
def blank(): Image.new('RGBA', (1313, 1750)).save(O / 'xo_blank^weapon.png')      # turret layer for hulls whose doll already shows the guns
if __name__ == '__main__': blank(); [run(u, '--finish' not in sys.argv) for u in M if u in sys.argv or not set(M) & set(sys.argv)]
