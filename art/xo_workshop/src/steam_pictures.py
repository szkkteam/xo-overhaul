"""Pictures for the Steam page -> art/xo_workshop/steam/*.jpg (under 1 MB each).  python art/xo_workshop/src/steam_pictures.py   (scene: sh src/stage.sh src/scene.txt first)"""
import io
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
W = Path(__file__).resolve().parents[1]; A = W.parent; X = A / 'xo_xenopedia'; O = W / 'steam'; O.mkdir(exist_ok=True)
def ground(h): g = np.linspace(0, 1, h)[:, None, None]; return np.array([62, 62, 68.]) * (1 - g) + np.array([96, 97, 116.]) * g      # the page ground of pages.py
def save(im, n):
    for q in range(95, 60, -3):
        b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=q, subsampling=0)
        if b.tell() < 1_000_000: break
    (O / f'{n}.jpg').write_bytes(b.getvalue()); print(n, im.size, b.tell(), 'quality', q)
def board(names, cols, n, w=1920, h=1080, zoom=1.0):      # several page pictures on one ground; shadows stay
    rows = -(-len(names) // cols); cw, ch = w // cols, h // rows; new = np.repeat(ground(h), w, 1); out = new.copy()
    for i, p in enumerate(names):
        a = np.asarray(Image.open(X / 'pages' / f'xo_{p}.png').convert('RGB')).astype(float); g = ground(a.shape[0]); m = np.clip((gf(np.abs(a - g).max(2), 1) - 5) / 10, 0, 1); dark = (a.mean(2) < g.mean(2) - 2) & (np.ptp(a - g, 2) < 9); k = min(cw / a.shape[1], ch / a.shape[0]) * zoom
        s = (round(a.shape[1] * k), round(a.shape[0] * k)); rs = lambda v, c: np.asarray(Image.fromarray(v.clip(0, 255).astype(np.uint8)).resize(s, Image.LANCZOS)).astype(float)
        rel = rs(np.clip(a / g, 0, 1) * 255, 3) / 255; col = rs(a, 3); al = rs(m * 255, 1)[..., None] / 255; x, y = i % cols * cw + (cw - s[0]) // 2, i // cols * ch + (ch - s[1]) // 2
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + s[0], w), min(y + s[1], h); c = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]; t = out[y0:y1, x0:x1]; out[y0:y1, x0:x1] = t * rel[c] * (1 - al[c]) + col[c] * al[c]
    save(Image.fromarray(out.clip(0, 255).astype(np.uint8)), n)
for f in ('front', 'back'): save(Image.open(W / f'tmp/shots/multi_tile_{f}.png').resize((1920, 1080), Image.LANCZOS), f'multi_tile_{f}')
save(Image.open(X / 'hangar/xo_mech_ursa_full.png'), 'mech_ursa'); save(Image.open(X / 'hangar/xo_apc_mastiff.png'), 'apc_mastiff')
save(Image.open(A / 'xo_manual/machines.png').crop((0, 44, 750, 640)), 'ingame_machines'); save(Image.open(A / 'xo_manual/squad.png'), 'ingame_squad')
board([f'{f}_tech_ultimate' for f in ('division', 'mag', 'pulse', 'rail', 'sonic', 'gauss', 'laser', 'plasma')], 4, 'weapons', zoom=1.06)
board(['shieldbearer_study', 'dis_gundrone', 'stalker_study', 'dis_scuttler', 'brood_study'], 5, 'enemies', zoom=1.3)
