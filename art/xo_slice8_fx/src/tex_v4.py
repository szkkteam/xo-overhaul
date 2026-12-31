"""tex_v4.py <out dir> — four straight-alpha strike textures, 128 px, sampled at 8x."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
N = 1024
g = (np.arange(N) + .5) / N * 2 - 1
X, Y = np.meshgrid(g, g)
R = np.hypot(X, Y)
M, L = np.maximum(abs(X), abs(Y)), np.minimum(abs(X), abs(Y))


def layers(*ls):
    """Bottom to top: (mask, rgb, alpha)."""
    c, a = np.zeros((N, N, 3)), np.zeros((N, N))
    for mask, rgb, opacity in ls:
        m = mask * opacity
        under = a * (1 - m)
        a = m + under
        c = (np.array(rgb) * m[..., None] + c * under[..., None]) / np.maximum(a, 1e-6)[..., None]
    return c, a


def save(n, c, a):
    # Average premultiplied samples, then restore straight RGB for SrcAlpha.
    k = N // 128
    aa = a.reshape(128, k, 128, k).mean((1, 3))
    cc = (c * a[..., None]).reshape(128, k, 128, k, 3).mean((1, 3))
    cc /= np.maximum(aa, 1e-6)[..., None]
    base = (c * a[..., None]).sum((0, 1)) / a.sum()
    cc = np.where(aa[..., None] > .004, cc, base)
    pixels = np.dstack([cc, aa * 255]).clip(0, 255).round().astype('uint8')
    Image.fromarray(pixels[::-1]).save(out / (n + '.png'))


def mix(lo, hi, t):
    return np.array(lo) + (np.array(hi) - lo) * t[..., None]


def corners(w, length, at):
    return (M > at - w) & (M < at) & (L > at - length)


AMB, DK = (255, 164, 24), (35, 16, 3)


def zone(al, rim):
    # v4, after the first live pictures: thicker, longer elbows with a real dark edge, so that they survive the widest zoom (41 px per tile metre).
    return [(corners(.222, .440, .960), DK, rim),
            (corners(.130, .345, .914), (255, 196, 62), al)]


save('xo_strike_zone', *layers(*zone(.90, .68)))

# Keep the four breaks, with dark end caps. A hot inner lip reinforces the
# foreshortened top and bottom arcs even when the centre is under a soldier.
angle = abs((np.degrees(np.arctan2(Y, X)) + 45) % 90 - 45)
rim = (R > .495) & (R < .89) & (angle > 4)
arc = (R > .585) & (R < .805) & (angle > 9)
gold = mix(AMB, (255, 235, 132), np.clip((.760 - R) / .130, 0, 1))
save('xo_strike_ring', *layers(
    *zone(.90, .68), (R < .56, AMB, .16), (rim, DK, .97), (arc, gold, 1),
    (R < .245, DK, .96), (R < .161, (255, 204, 65), 1),
))

# Continuous diamond, keyed on both sides for snow. Concentrate light at
# the points and along the inside edge, keeping the floor visible inside.
V, VL, VD = (125, 49, 239), (239, 211, 255), (29, 6, 60)
tips = np.clip((L - .55) / .24, 0, 1)
edge = np.clip((.885 - M) / .12 + .60 * tips, 0, 1)
save('xo_strike_frame', *layers(
    (M < .84, V, .22 + .19 * (M / .84) ** 4),
    ((M > .630) & (M < .975), VD, .95),
    ((M > .695) & (M < .918), (154, 68, 248), 1),
    ((M > .715) & (M < .892), mix((191, 119, 255), VL, edge), 1),
))

# UV y=0 is the foot (last PNG row). v3: the shape of the review, but a column that stands: even body, soft sides, fading only in the upper 45 %.
y = (Y + 1) / 2
fade = np.clip((1 - y) / .45, 0, 1); fade = fade * fade * (3 - 2 * fade) * np.clip(y / .045, 0, 1)
body = np.exp(-(abs(X) / .66) ** 6)
core = np.exp(-(X / (.15 - .06 * y)) ** 2)
side = np.exp(-((abs(X) - .60) / .085) ** 2)
foot = np.exp(-(X / .62) ** 2 - ((y - .07) / .095) ** 2)
a = np.minimum(.56, (.30 * body + .20 * core + .22 * side + .12 * foot) * fade)
t = np.clip(.05 * body + .62 * core + .38 * side + .25 * foot, 0, 1)
save('xo_strike_column', mix((104, 28, 232), (226, 176, 255), t), a)

# The lance's own shell (centre tile): the ring in violet, without corner marks, so that it sits inside the tile frame.
import os, sys
from PIL import Image
r = np.asarray(Image.open(os.path.join(sys.argv[1], 'xo_strike_ring.png'))).astype(float) / 255; g = np.abs((np.arange(128) + .5) / 64 - 1); R = np.hypot(*np.meshgrid(g, g))
l = (r[..., :3].max(-1) ** 1.5)[..., None]; c = np.array([26, 6, 58]) * (1 - l) + np.array([214, 160, 255]) * l; al = r[..., 3] * np.where(R < .9, 1, 0) * np.where(np.abs(r[..., 3]) < .4, .5, 1)
k = 64 + (np.arange(128) - 63.5) * 1.25; k = np.clip(k.round().astype(int), 0, 127); al = al[np.ix_(k, k)] * (np.abs(np.arange(128) - 63.5) < 51)[:, None] * (np.abs(np.arange(128) - 63.5) < 51)[None]; c = c[np.ix_(k, k)]
Image.fromarray(np.dstack([c, al * 255]).round().astype('uint8'), 'RGBA').save(os.path.join(sys.argv[1], 'xo_strike_lance.png'))
