"""tex.py <out dir> : the four textures of the strike marks (8x supersampled, 128 px). One tile is 72 x 36 px on screen, so nothing thinner than 0.03 of a tile."""
import sys, numpy as np
from PIL import Image
out = sys.argv[1]; N = 1024; g = (np.arange(N) + .5) / N * 2 - 1; X, Y = np.meshgrid(g, g); R = np.hypot(X, Y); M = np.maximum(abs(X), abs(Y)); L = np.minimum(abs(X), abs(Y))
def layers(*ls):  # bottom to top: (mask, rgb, alpha)
    c = np.zeros((N, N, 3)); a = np.zeros((N, N))
    for m, rgb, al in ls:
        m = m * al; na = m + a * (1 - m); s = np.maximum(na, 1e-6); c = (np.array(rgb) * m[..., None] + c * (a * (1 - m))[..., None]) / s[..., None]; a = na
    return c, a
def save(n, c, a):
    k = 8; aa = a.reshape(128, k, 128, k).mean((1, 3)); cc = (c * a[..., None]).reshape(128, k, 128, k, 3).mean((1, 3)) / np.maximum(aa, 1e-6)[..., None]
    base = (c * a[..., None]).sum((0, 1)) / a.sum(); cc = np.where(aa[..., None] > .004, cc, base); Image.fromarray(np.dstack([cc, aa * 255]).clip(0, 255).round().astype('uint8')[::-1], 'RGBA').save(f'{out}/{n}.png')
AMB, DK = (255, 158, 20), (38, 20, 4)
def corners(w, ln, at=.93): return ((M > at - w) & (M < at) & (L > at - ln))
def zone(al, rim): return [(corners(.10, .40, .955), DK, rim), (corners(.05, .36, .93), AMB, al)]
save('xo_strike_zone', *layers(*zone(.62, .30)))
ang = (np.degrees(np.arctan2(Y, X)) + 45) % 90; gap = abs(ang - 45) < 9   # gaps to the four tile corners
ring = (R > .66) & (R < .80) & ~gap; rim = (R > .60) & (R < .86) & ~(abs(ang - 45) < 6)
save('xo_strike_ring', *layers(*zone(.80, .40), (R < .60, AMB, .26), (rim, DK, .85), (ring, AMB, 1), (R < .17, DK, .85), (R < .115, AMB, 1)))
V, VL, VD = (118, 44, 224), (206, 150, 255), (26, 6, 58)
save('xo_strike_frame', *layers((M < .90, V, .30), ((M > .76) & (M < .95), VD, .85), ((M > .81) & (M < .90), VL, 1)))
U = abs(X); y = (1 - Y) / 2; y = y[::-1]   # y = 0 at the ground (row order is flipped on save)
fade = np.clip((1 - y) / .55, 0, 1) ** 1.2 * np.clip(y / .04, 0, 1)
wall = np.exp(-((U - .80) / .055) ** 2); body = np.where(U < .80, 1, np.exp(-((U - .80) / .07) ** 2))
rng = np.random.default_rng(8); st = sum(np.exp(-((X - p) / .035) ** 2) * q for p, q in zip(np.linspace(-.6, .6, 7) + rng.uniform(-.05, .05, 7), rng.uniform(.10, .30, 7)))
a = np.clip(body * .30 + wall * .62 + st, 0, .92) * fade; t = np.clip(wall * .9 + st * 1.6, 0, 1)[..., None]
save('xo_strike_column', np.array(V) * (1 - t) + np.array(VL) * t, a)
