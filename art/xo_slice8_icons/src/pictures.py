"""The slice 8 item pictures in vanilla's paint, from the raw passes of render.py.
  python art/xo_slice8_icons/src/pictures.py [name ...] [--render]      -> icons/<file>.png and the masks of the three vehicle mounts"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy.ndimage import gaussian_filter as gf, maximum_filter, distance_transform_edt as edt
import render as R
H = R.H; T = R.T; O = H / 'icons'; LZ = Image.LANCZOS
# model: file, canvas, box of the solid part, its centre, mean brightness of the solid part (vanilla's peers: 60 to 110)
C1 = (112, 112); C2 = (112, 224); CV = (560, 224)
W = {'marker_artillery': ('xo_marker_artillery', C1, (60, 104), (62, 56), 84), 'marker_battery': ('xo_marker_battery', C1, (96, 104), (56, 56), 80), 'marker_strafe': ('xo_marker_strafe', C1, (100, 103), (56, 56), 80), 'marker_bomb': ('xo_marker_bomb', C1, (90, 104), (56, 56), 82),
     'beacon': ('alien_beacon', C1, (100, 72), (56, 72), 92), 'mortar': ('xo_vehicle_mortar', CV, (380, 200), (275, 112), 74), 'rocket_emp': ('xo_vehicle_rocket_emp', CV, (380, 200), (276, 112), 76), 'rocket_chem': ('xo_vehicle_rocket_chem', CV, (384, 200), (276, 112), 76),
     'smoke_thermal': ('xo_grenade_smoke_thermal', C1, (90, 104), (57, 56), 82), 'smoke_dense': ('xo_grenade_smoke_dense', C1, (90, 104), (56, 56), 62), 'grenade_chem': ('xo_grenade_chem', C1, (90, 104), (56, 56), 88), 'hevy_smoke': ('xo_hevy_smoke_dense', C2, (90, 146), (56, 109), 66), 'hevy_emp': ('xo_hevy_emp', C2, (90, 146), (56, 109), 80),
     'alien_acid': ('alien_grenade_acid', C1, (98, 98), (56, 56), 92), 'alien_blood': ('alien_grenade_blood', C1, (98, 104), (56, 56), 76), 'alien_smoke': ('alien_grenade_smoke', C1, (98, 98), (56, 56), 64), 'whistle': ('xo_rally', C1, (102, 100), (56, 56), 88)}
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); arr = lambda n: np.asarray(Image.open(T / f'{n}.png').convert('RGBA')).astype(np.float32)
pic = lambda a: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), 'RGBA')
def bbox(a, t=60): y, x = np.where(a[..., 3] > t); return x.min(), y.min(), x.max() + 1, y.max() + 1
def grad(a, s): a = np.stack([gf(a[..., i], s) for i in range(a.shape[2])], -1); return np.maximum(np.abs(np.roll(a, -1, 0) - np.roll(a, 1, 0)).max(2), np.abs(np.roll(a, -1, 1) - np.roll(a, 1, 1)).max(2))
def noise(shape, sx, sy, seed, tilt=0.):
    h, w = shape; f = max(1, int(min(sx, sy) / 1.5)); P = int(max(h, w) * .25 / f); n = gf(np.random.default_rng(seed).normal(size=(h // f + 2 * P, w // f + 2 * P)).astype(np.float32), (sy / f, sx / f))
    if tilt: n = np.asarray(Image.fromarray(n).rotate(tilt, Image.BICUBIC))
    n = n[P:P + h // f, P:P + w // f]; n = (n - n.mean()) / n.std(); return np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC)) if f > 1 else n
def scratches(shape, k, seed, n, tilt):
    r = np.random.default_rng(seed); h, w = shape; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    for _ in range(n): x, y = r.uniform(0, w), r.uniform(0, h); a = np.radians(r.normal(tilt, 26) if r.random() < .7 else r.uniform(0, 180)); q = r.uniform(2, 11) * k; d.line([(x, y), (x + q * np.cos(a), y - q * np.sin(a))], fill=int(r.uniform(70, 255)), width=max(1, round(r.uniform(.25, .5) * k)))
    return gf(np.asarray(im).astype(np.float32) / 255, .16 * k)
def shade(n, k, tilt, wear=1.0):
    """Soft thin seams, plates darker to the lower edge, brushed grain, grime in corners, chips at edges; lamps with a bright core; fluid behind glass with swirls, dark rim and one highlight."""
    a = arr(n); al = a[..., 3] / 255; hw = al.shape; raw = a[..., :3] / 255; seed = sum(map(ord, n)); seam = sm(10, 34, grad(arr(n + '_id')[..., :3] * al[..., None], .8)); crease = sm(22, 60, grad(arr(n + '_n')[..., :3] * al[..., None], .8)) * (1 - seam)
    hue = arr(n + '_g')[..., :3] / 255; glow = sm(.25, .55, hue.max(2))
    detail = arr(n + '_k')[..., 0] / 255
    glass = sm(.3, .7, detail) * glow; lamp = glow; N = arr(n + '_n')[..., :3] / 127.5 - 1
    vehicle = W[n][1] == CV
    if vehicle:
        ink = detail * (1 - maximum_filter(glow, 5))
        seam *= 1 - maximum_filter(ink, 5)
    w = gf(al, 2.2 * k) + 1e-3; up = gf(N[..., 1] * al, 2.2 * k) / w; right = gf(N[..., 0] * al, 2.2 * k) / w; c = raw * (1 - lamp[..., None]); m = c.mean(2, keepdims=True); c = m + (c - m) * (.84 if wear > .5 else 1.0); c = c / (1 + .42 * m); c *= np.clip(.88 + .30 * up - .12 * right, .5, 1.25)[..., None]
    side = 1 - .42 * np.clip(np.abs(N[..., 0]) - .45, 0, 1) - .30 * np.clip(-N[..., 1] - .4, 0, 1); c *= side[..., None]; c += (.13 * np.exp(-(((N[..., 0] + .30) ** 2) / .035)) * (np.abs(N[..., 1]) < .5) * (1 - lamp))[..., None] * (.25 + m) * (1.6 if wear < 1 else .5)      # vanilla's cylinders fall off to nearly black at the edge
    edge = np.maximum(seam, crease * .55); near = np.clip(gf(edge, 1.0 * k) * 2.4, 0, 1); wide = np.clip(gf(edge, 3 * k) * 2.0, 0, 1); cloud = noise(hw, 9 * k, 6 * k, seed); spot = noise(hw, 2.0 * k, 1.5 * k, seed + 1); grain = noise(hw, 2.6 * k, .30 * k, seed + 2, tilt); dust = noise(hw, .42 * k, .42 * k, seed + 3)
    grime = np.clip(wide * (.42 + .28 * cloud) + near * (.24 + .20 * spot), 0, 1) * (.4 + .6 * wear); c *= (1 - .38 * grime)[..., None]; c += (grime * np.array([.020, .014, .006])[:, None, None]).transpose(1, 2, 0); c *= (1 + (.05 * cloud + .035 * spot + .034 * grain + .022 * dust) * wear)[..., None]
    line = gf(seam if vehicle else maximum_filter(seam, max(1, round(.34 * k))), .28 * k)
    c *= (1 - line * (.45 if vehicle else .74))[..., None]
    inner = np.exp(-edt(al > .5) / (.55 * k)) * (al > .02)
    c *= (1 - (.32 if vehicle else .50) * inner)[..., None]
    lit = np.clip(np.roll(line, round(.9 * k), 0) - line, 0, 1) * np.clip(.6 + .4 * spot, 0, 1); m = c.mean(2, keepdims=True); c += (lit[..., None] * .16 + gf(crease, .3 * k)[..., None] * .12 * np.clip(.5 + .5 * spot, 0, 1)[..., None]) * (.35 + m)
    s = scratches(hw, k, seed, 150, tilt) * np.clip(.35 + .9 * near, 0, 1); chip = sm(1.45, 2.1, dust * .8 + spot * .55 + near * 1.1) * near; c += ((s * .34 * wear + chip * .30)[..., None]) * (np.array([.60, .62, .62]) * (.45 + 1.1 * m) - c * .5); c *= (1 - .30 * wear * scratches(hw, k, seed + 9, 70, tilt))[..., None]
    if vehicle:
        # Fine exposed primer on the high side of panel breaks and longer flank scrapes.
        lip = np.maximum(0, np.roll(edge, -round(.72*k), 0)-edge)
        wear_line = lip * sm(.49, 1.65, grain*.48 + spot*.68 + cloud*.34)
        scuff = scratches(hw, k*1.35, seed+22, 380, tilt) * (.20+.80*near)
        c += (.31*wear_line + .52*scuff)[..., None] * np.maximum(.78-c, 0)
        paint = np.array([.95, .76, .27] if n == 'rocket_chem' else [.86, .84, .71])
        c += ink[..., None] * (paint * (.94 + .045*grain[..., None]) - c)
    if lamp.max() > .1:
        h = hue / np.maximum(hue.max(2, keepdims=True), 1e-3); d = gf(np.clip(edt(lamp > .5) / (1.5 * k), 0, 1).astype(np.float32), .5 * k); b1 = h * (.62 + .30 * d)[..., None] + np.clip(d - .40, 0, 1)[..., None] * .75 * np.array([1., .97, .95])
        nz = np.clip(-N[..., 2], 0, 1); sw = noise(hw, 5 * k, 1.6 * k, seed + 5, 35); sw = np.abs(noise(hw, 7 * k, 2.4 * k, seed + 6, -28) + .5 * sw); vein = np.exp(-sw * 3.0); hot = np.exp(-(((N[..., 0] - .10) ** 2 + (N[..., 1] + .22) ** 2) / .16)); spec = np.exp(-(((N[..., 0] + .42) ** 2 + (N[..., 1] - .52) ** 2) / .018)); big = glass * (n in ('grenade_chem', 'alien_acid', 'alien_blood'))      # big = a vessel, not a lens
        v = (.18 + .72 * nz ** 1.5) * (1 - .42 * vein * big) + .30 * hot; v = v * big + (.42 + .60 * nz ** 2) * (1 - big); b2 = h ** (1 + .5 * (1 - np.clip(v, 0, 1)[..., None])) * v[..., None] * 1.08 + (hot ** 3 * .30 * big + nz ** 6 * .42 * (1 - big) + spec * .75)[..., None] * (h * .4 + .6); body = b1 * (1 - glass[..., None]) + b2 * glass[..., None]; body *= (1 - .45 * line)[..., None]
        if n in ('marker_strafe', 'alien_smoke'):
            # Keep the rim in colour. Only the small reflected light reaches white.
            glint = np.exp(-((N[..., 0]+.32)**2 + (N[..., 1]-.40)**2)/.049)
            lens = h**1.45 * (.19 + .81*nz**3)[..., None] + (.24*nz**12 + .89*glint)[..., None]
            if n == 'marker_strafe':
                lens = h**1.14 * (.42 + .83*nz**1.7)[..., None] + (.32*nz**7 + .81*glint)[..., None]
            body = body*(1-glass[..., None]) + lens*glass[..., None]
        if n == 'alien_blood':
            body *= 1 - .24*big[..., None]
        c = c * (1 - lamp[..., None]) + body * lamp[..., None]; q = 1 if n == 'beacon' else .62; spill = gf(lamp, 1.2 * k) * .30 + gf(lamp, 3.5 * k) * .42; col = np.stack([gf(h[..., i] * lamp, 3.5 * k) for i in range(3)], -1) / np.maximum(gf(lamp, 3.5 * k), 1e-3)[..., None]; c += (spill * (1 - lamp))[..., None] * col * (.22 + 1.1 * m) * q
    a[..., :3] = np.clip(c, 0, 1) * 255; return a, lamp * al
HD, HA = [0, 1, 2, 3, 4, 6, 8, 12, 16, 20, 25, 30], [255, 100, 31, 28, 26, 22, 19, 13, 7.5, 4, 1, 0]                       # vanilla's edge: thin dark line, then a wide faint shadow
def put(a, glow, size, box, at, gain, halo=.30, sharp=38):
    b = bbox(a); s = min(box[0] / (b[2] - b[0]), box[1] / (b[3] - b[1])); P = 60; a = np.pad(a, ((P, P), (P, P), (0, 0))); g = np.pad(glow, P); a[..., :3] *= a[..., 3:] / 255; w, h = round(a.shape[1] * s), round(a.shape[0] * s); f = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((w, h), LZ)); q = np.stack([f(a[..., i]) for i in range(4)], -1); g = f(g)
    M = 40; C = np.zeros((size[1] + 2 * M, size[0] + 2 * M, 4), np.float32); G = np.zeros(C.shape[:2], np.float32); x0, y0 = round(at[0] - ((b[0] + b[2]) / 2 + P) * s) + M, round(at[1] - ((b[1] + b[3]) / 2 + P) * s) + M; X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(C.shape[1], x0 + w), min(C.shape[0], y0 + h); C[Y0:Y1, X0:X1] = q[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; G[Y0:Y1, X0:X1] = g[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    al = np.clip(C[..., 3] / 255, 0, 1); rgb = np.clip(C[..., :3], 0, 255) / np.maximum(al, .02)[..., None]; o = np.asarray(pic(np.dstack([np.clip(rgb, 0, 255), al * 255])).filter(ImageFilter.UnsharpMask(1.0, sharp, 2))).astype(np.float32); rgb = o[..., :3]; al = o[..., 3] / 255; hard = (al > .9) & (G < .3)
    t = gain / max(1, rgb[hard].mean()); rgb = rgb * (t * (1 - G) + G)[..., None]; top = rgb.max(2, keepdims=True); rgb *= np.where(top > 200, (200 + 55 * (1 - np.exp(-(top - 200) / 55))) / np.maximum(top, 1), 1)          # soft shoulder, keeps the colour
    d = edt(al < .5); sh = np.interp(d, HD, HA) / 255 * (d > 0); oa = np.maximum(al, al + sh * (1 - al)); out = rgb * (al / np.maximum(oa, 1e-3))[..., None]
    if halo and G.max() > .1:
        F = lambda z: gf(G, z); col = np.stack([gf(rgb[..., i] * G, 3) for i in range(3)], -1) / np.maximum(F(3), 1e-3)[..., None]; L = np.clip(F(1.8) * .55 + F(4) * .75 + F(8) * .6, 0, 1) * halo * (1 - al); n = oa + L * (1 - oa); out = (out * oa[..., None] * (1 - L)[..., None] + col * L[..., None]) / np.maximum(n, 1e-3)[..., None]; oa = n
    return np.dstack([out, oa * 255])[M:-M, M:-M], al[M:-M, M:-M]
def column(a, at=(56, 68)):                                   # the violet light of the effect in the field: white core, violet edge, fades upwards; stands behind the front claws
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u = (x - at[0]) / (13.5 + 2.5 * np.clip((at[1] - y) / 60, 0, 1)); v = np.clip((at[1] - y) / (at[1] - 3), -1, 1); fade = np.where(v >= 0, (1 - v) ** .75, np.clip(1 + (at[1] - y) / 7 - np.abs(u) * .4, 0, 1)); soft = np.exp(-(np.abs(u) ** 2.6) * 1.5) * fade; core = np.exp(-(np.abs(u * 2.1) ** 2)) * fade; streak = 1 + .10 * noise((h, w), .9, 40, 5); A = np.clip(soft * .80 * streak, 0, 1); col = np.array([168, 104, 255]) * (1 - core[..., None]) + np.array([252, 246, 255]) * core[..., None]
    al = a[..., 3] / 255; oa = A + al * (1 - A); a[..., :3] = (col * A[..., None] + a[..., :3] * (al * (1 - A))[..., None]) / np.maximum(oa, 1e-3)[..., None]; a[..., 3] = oa * 255; return a
def mask(al, seams):                                      # 96 x 24, white side view on transparent with thin gaps, as vehicle_rocket_mask.png
    y, x = np.where(al > .5); q = np.s_[y.min():y.max() + 1, x.min():x.max() + 1]; al = al[q] * (1 - .8 * sm(16, 40, maximum_filter(gf(seams[q], 1), 5)) * (edt(al[q] > .5) > 14)); s = min(17 / al.shape[0], 62 / al.shape[1]); w, h = round(al.shape[1] * s), round(al.shape[0] * s); m = np.asarray(Image.fromarray(al.astype(np.float32)).resize((w, h), Image.BOX)); C = np.zeros((24, 96, 4), np.uint8); C[..., :3] = 255; x0, y0 = (96 - w) // 2, (24 - h) // 2; C[y0:y0 + h, x0:x0 + w, 3] = np.clip(m * 1.15, 0, 1) * 255; return Image.fromarray(C, 'RGBA')
def finish(n):
    f, size, box, at, gain = W[n]; b = bbox(arr(n)); k = max((b[2] - b[0]) / box[0], (b[3] - b[1]) / box[1]); a, g = shade(n, k, 16 if size == CV else 0 if size == C2 else 90, .55 if size == CV else .45); p, al = put(a, g, size, box, at, gain, .45 if n == 'beacon' else .30)
    if n == 'beacon':
        q = column(p.copy()); s = W[n]; front, _ = put(a, g, size, box, at, gain, 0); y = np.arange(112)[:, None]; w = sm(70, 74, y.astype(np.float32)) * (al > .5) * sm(150, 60, front[..., :3].mean(2)) * 0; p = q * (1 - w[..., None]) + front * w[..., None]
    pic(p).save(O / f'{f}.png')
    if size == CV: mask(arr(n + '_side')[..., 3] / 255, grad(arr(n + '_side_id')[..., :3], 2)).save(O / f'{f}_mask.png')
if __name__ == '__main__':
    n = [x for x in sys.argv[1:] if x in W] or list(W); O.mkdir(exist_ok=True)
    if '--render' in sys.argv: R.render(n)
    [finish(x) for x in n]
