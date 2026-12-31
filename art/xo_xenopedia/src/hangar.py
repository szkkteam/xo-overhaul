"""The empty hangar behind the game's vehicle pages, recovered from vanilla's M.A.R.S., A.R.E.S. and sentry pages (-> tmp/hangar.png)."""
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
H = Path(__file__).resolve().parents[1]; V = H.parent / '_reference/xenopedia/texture/strategy/ui/research'
A = [np.asarray(Image.open(V / f'research_vehicle_{n}.png').convert('RGB')).astype(float) for n in ('mars', 'ares', 'sentry')]; h, w = A[0].shape[:2]; yy, xx = np.mgrid[:h, :w].astype(float)
best = np.full((h, w), 1e9); out = A[0].copy()
for i, j in ((0, 1), (0, 2), (1, 2)):                     # a pixel that two pictures share is floor or wall
    e = gf(np.abs(A[i] - A[j]).max(2), 2); t = e < best; best[t] = e[t]; out[t] = (A[i][t] + A[j][t]) / 2
hole = cv2.dilate((best > 5).astype(np.uint8), np.ones((25, 25))) > 0; top = yy < 684; out[top] = A[0][top]; hole &= ~top; hole[1310:1450, 490:800] = True; hole[684:730, 560:1080] = True
yel = lambda a: (a[..., 0] - a[..., 2] > 45) & (a[..., 0] > a[..., 1] - 4); stripe = yel(out) & (yy > 760) & ~hole
fl = (yy > 700) & ~hole & ~(cv2.dilate(stripe.astype(np.uint8), np.ones((21, 21))) > 0) & (xx > 60) & (xx < w - 60); X = lambda x, y: np.stack([np.ones_like(x), x, y, x * y, x * x, y * y, y * y * x, x * x * y], -1); u, v = xx / w * 2 - 1, yy / h * 2 - 1
C = np.linalg.lstsq(X(u[fl][::37], v[fl][::37]), out[fl][::37], rcond=None)[0]; smooth = X(u, v) @ C
grain = np.zeros_like(out); q = out[1290:1700, 700:1430] - np.stack([gf(out[1290:1700, 700:1430, i], 45) for i in range(3)], -1); q = np.vstack([q, q[::-1]]); q = np.hstack([q, q[:, ::-1]]); grain = np.tile(q, (3, 2, 1))[:h, :w]
fill = smooth + grain
a, b = np.polyfit((330, 1060), (1325, 1005), 1), np.polyfit((400, 1050), (1388, 1060), 1); far = np.polyfit((575, 900), (727, 684), 1)      # edges of the yellow lines, read off the picture
y0, y1 = np.polyval(a, xx), np.polyval(b, xx); m = np.clip(np.minimum(yy - y0, y1 - yy) / 4 + .5, 0, 1); col = np.median(out[stripe], 0); n = gf(np.random.default_rng(3).normal(size=(h, w)), 3); n /= n.std(); m = m * np.clip(1.05 - .12 * n, .55, 1)
fill = fill * (1 - m[..., None]) + (col + grain * 1.3 + (smooth - smooth[1000, 750]) * .5) * m[..., None]; f2 = np.clip(4.5 - np.abs(yy - np.polyval(far, xx)), 0, 1)[..., None] * .8; fill = fill * (1 - f2) + col * f2; s = gf(hole.astype(float), 7)[..., None]; s = np.where(hole[..., None], np.maximum(s, 0) * 0 + np.clip(gf(hole.astype(float), 9)[..., None] * 2 - .6, 0, 1), 0); s = np.where(cv2.erode(hole.astype(np.uint8), np.ones((15, 15)))[..., None] > 0, 1, s)
Image.fromarray((out * (1 - s) + fill * s).clip(0, 255).astype(np.uint8)).save(H / 'tmp/hangar.png'); print('hole', hole.mean().round(3), 'line', a.round(3), b.round(3))
