"""Torpedo pictures: item 300x280, project 248x165, battle card 100x34.   python art/xo_slice9_icons/src/pictures.py [--render]
Paint from art/xo_slice8_icons/src/pictures.py, card from art/xo_slice7_icons/src/pictures.py."""
import importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; T = H / 'tmp/r'; T.mkdir(parents=True, exist_ok=True); O = H / 'icons'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
def load(name, path): sys.path.insert(0, str(path.parent)); s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); sys.path.pop(0); return m
S8 = load('p8', R / 'art/xo_slice8_icons/src/pictures.py'); sys.modules.pop('render', None); S7 = load('p7', R / 'art/xo_slice7_icons/src/pictures.py'); S8.T = S7.T = T; sys.path.insert(0, str(H / 'src')); import hole as HO
S8.W['torpedo'] = ('', S8.CV, None, None, 0)       # painted like a vehicle mount
YAW, PITCH, ROLL = 40, 14, 13                             # nose to the lower left like vanilla's torpedoes
def render():
    J = [dict(model='torpedo', view='item', yaw=YAW, pitch=PITCH, res=[2700, 1700], scale=6.6, target=[.6, 0, 0]), dict(model='torpedo', name='torpedo_side', view='item', yaw=180, pitch=0, res=[2200, 1100], scale=6.6, target=[.5, 0, 0])]
    f = T / 'jobs.json'; f.write_text(json.dumps({'out': str(T), 'shots': J})); r = subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(H / 'src/shots.py'), '--', str(f)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode or 'SHOTS DONE' not in r.stdout: sys.exit(r.stdout[-1500:] + r.stderr[-2500:])
def core(a, n, turn, k):                                  # the black hole in the drum, behind the longerons
    m = S8.arr(n + '_k')[..., 0] / 255
    y, x = np.where(m > .5)
    x0, x1, y0, y1 = x.min(), x.max() + 1, y.min(), y.max() + 1
    w, h = x1 - x0, y1 - y0
    # Fit the light inside the actual aperture, including collar foreshortening.
    opening = edt(m[y0:y1, x0:x1] > .5)
    yy, xx = np.ogrid[:h, :w]
    cy, cx = np.unravel_index((opening - .17 * np.hypot(xx-w/2, yy-h/2)).argmax(), opening.shape)
    q = 3
    r = opening[cy, cx] * .64 / q
    c, I = HO.hole(w // q, h // q, r, at=(cx/q, cy/q), turn=turn, reach=1.6, S=2)
    c = HO.glow(c, I, r * .25, .13)
    up = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((w, h), Image.BICUBIC))
    c = np.stack([up(c[..., i]) for i in range(3)], -1); I = up(I); mm = m[y0:y1, x0:x1]; rim = 1 - .7 * np.exp(-opening / (1.2 * k)); a[y0:y1, x0:x1, :3] = a[y0:y1, x0:x1, :3] * (1 - mm[..., None]) + c * rim[..., None] * mm[..., None]; g = np.zeros(m.shape, np.float32); g[y0:y1, x0:x1] = np.clip(I * mm, 0, 1); return a, g
def card():
    p = S7.card('torpedo_side', (100, 34)); m = S8.arr('torpedo_side_k')[..., 0] / 255; b = S8.bbox(S8.arr('torpedo_side')); s = min(90 / (b[2] - b[0]), 31 / (b[3] - b[1])); y, x = np.where(m > .5); al = p[..., 3] > 100; Y, X = np.where(al); cx = X.min() + ((x.min() + x.max()) / 2 - b[0]) * s; cy = Y.min() + ((y.min() + y.max()) / 2 - b[1]) * s
    q = 8
    yy, xx = np.mgrid[0:34*q, 0:100*q]
    u, v = (xx + .5) / q - cx, (yy + .5) / q - cy
    r = np.hypot(u, v)
    w = (x.max() - x.min()) * s / 2 - .8
    hh = (y.max() - y.min()) * s / 2 - .85
    box = (np.abs(u) < w) & (np.abs(v) < hh)
    # Keep one bent stroke and the brighter leading arc legible at 100 x 34.
    V = np.where(r < 5, 28., 72.)
    V = np.where(abs(r - 5) < .64, np.clip(209 - u*7 - v*8, 118, 245), V)
    V = np.where(abs(v - .65 + .16*u - .014*u*u) < .68, 242., V)
    def reduce(z):
        return z.reshape(34, q, 100, q).mean((1, 3))
    M = reduce(box * 1.)
    p[..., :3] = p[..., :3] * (1 - M[..., None]) + reduce(V * box)[..., None]
    return p
def finish():
    b = S8.bbox(S8.arr('torpedo')); k = (b[2] - b[0]) / 286; a, _ = S8.shade('torpedo', k, 16, .68)
    # Deepen the forged body without dulling the bare metal or the glass.
    metal = a[..., :3]
    metal[:] = np.clip((metal - 68) * 1.18 + 64, 5, 255)
    a, g = core(a, 'torpedo', 10, k)
    im = lambda z: Image.fromarray(z.clip(0, 255).astype(np.uint8)).rotate(ROLL, Image.BICUBIC, expand=True) if ROLL else z
    A = np.asarray(im(a)).astype(np.float32); G = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).rotate(ROLL, Image.BICUBIC, expand=True)).astype(np.float32) / 255
    for n, size, box, at in (('xo_air_singularity', (300, 280), (286, 190), (150, 140)), ('xo_air_singularity_project', (248, 165), (232, 146), (124, 82))): S8.pic(S8.put(A.copy(), G, size, box, at, 65, .21, sharp=50)[0]).save(O / f'{n}.png')
    S8.pic(card()).save(O / 'xo_air_singularity_card.png')
if __name__ == '__main__':
    if '--render' in sys.argv: render()
    finish()
