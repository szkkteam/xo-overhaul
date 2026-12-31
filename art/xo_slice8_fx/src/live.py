"""live.py — lays strike marks over real battle pictures (1600x900) on the game's tile grid. comp(img, tex, tiles, origin, zoom, k)
zoom = camera size (7.5 normal, 11 widest); origin = screen px of tile (0,0); k = brightness of the ground there."""
import numpy as np
from PIL import Image
def comp(img, tex, tiles, origin, zoom, k=1., pulse=1.):
    im = np.asarray(img.convert('RGB')).astype(float); h = 900 / (2 * zoom) * 2 ** -.5; t = np.asarray(Image.open(tex)).astype(float) / 255; pm = np.dstack([t[..., :3] * t[..., 3:], t[..., 3:]])
    SS = 6
    for (i, j) in tiles:
        cx, cy = origin[0] + (i - j) * h, origin[1] + (i + j) * h / 2; x0, y0 = int(cx - h) - 1, int(cy - h / 2) - 1; w, d = int(2 * h) + 4, int(h) + 4
        if x0 < 0 or y0 < 0 or x0 + w > 1600 or y0 + d > 900: continue
        px, py = np.meshgrid(x0 + (np.arange(w * SS) + .5) / SS, y0 + (np.arange(d * SS) + .5) / SS); u = (px - cx) / h; v = (py - cy) / (h / 2); a, b = (u + v) / 2 + .5, (v - u) / 2 + .5
        ok = (a >= 0) & (a < 1) & (b >= 0) & (b < 1); s = np.zeros((d * SS, w * SS, 4)); s[ok] = pm[(b[ok] * 128).astype(int), (a[ok] * 128).astype(int)]
        s = s.reshape(d, SS, w, SS, 4).mean((1, 3)); r = im[y0:y0 + d, x0:x0 + w]; im[y0:y0 + d, x0:x0 + w] = r * (1 - s[..., 3:]) + s[..., :3] * 255 * k * pulse
    return Image.fromarray(im.clip(0, 255).round().astype('uint8'))
def disc(r): return [(i, j) for i in range(-9, 10) for j in range(-9, 10) if i * i + j * j <= r * r + .5]
