"""All pictures of the four aircraft weapons from the models (models.py): item 300x280 or 640x280, card 100x34 or 251x44, hangar layer 400x120, project 248x165, Xenopedia 1500x1750; and the missing red hangar layer of vanilla's Advanced Laser Lance.
  python art/xo_slice7_icons/src/pictures.py [--finish] [name ...]      --finish: no new render"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf, maximum_filter, distance_transform_edt as edt, label
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; T = H / 'tmp/r'; O = H / 'icons'; V = R / 'art/_reference/slice7/texture/strategy/ui'; T.mkdir(parents=True, exist_ok=True); BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; LZ = Image.LANCZOS
# box = where the solid part lies on the item picture; layer = length on the hangar layer; card = (size, view)
W = {'pointdefence': dict(item=(300, 280), box=(276, 150), layer=172, card=(100, 34), view='top', light=1.0), 'mines': dict(item=(300, 280), box=(232, 176), layer=176, card=(100, 34), view='side', light=1.25), 'salvo': dict(item=(300, 280), box=(250, 160), layer=178, card=(100, 34), view='side', light=1.05), 'focus': dict(item=(640, 280), box=(486, 204), layer=332, card=(251, 44), view='top', light=1.05), 'lance2': dict(layer=328, light=.9)}
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); arr = lambda p: np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)
pic = lambda a: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), 'RGBA')
def bbox(a, t=60): y, x = np.where(a[..., 3] > t); return x.min(), y.min(), x.max() + 1, y.max() + 1
def grad(a, s): a = np.stack([gf(a[..., i], s) for i in range(a.shape[2])], -1); gy = np.abs(np.roll(a, -1, 0) - np.roll(a, 1, 0)).max(2); gx = np.abs(np.roll(a, -1, 1) - np.roll(a, 1, 1)).max(2); return np.maximum(gx, gy)
def load(n, k):                                          # render, seams (object borders), creases (inside an object); k = pixels of the render per final pixel
    a, i, m = arr(T / f'{n}.png'), arr(T / f'{n}_id.png')[..., :3], arr(T / f'{n}_n.png')[..., :3]; al = a[..., 3:] / 255; seam = sm(10, 34, grad(i * al, .8)); crease = sm(22, 60, grad(m * al, .8)) * (1 - seam); return a, seam, crease
def noise(shape, sx, sy, seed, tilt=0.):                # smooth unit noise, stretched sx by sy, turned by tilt degrees; made small and enlarged when it is coarse
    h, w = shape; f = max(1, int(min(sx, sy) / 1.5)); P = int(max(h, w) * .25 / f); r = np.random.default_rng(seed).normal(size=(h // f + 2 * P, w // f + 2 * P)).astype(np.float32); n = gf(r, (sy / f, sx / f))
    if tilt: n = np.asarray(Image.fromarray(n).rotate(tilt, Image.BICUBIC))
    n = n[P:P + h // f, P:P + w // f]; n = (n - n.mean()) / n.std(); return np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC)) if f > 1 else n
def scratches(shape, k, seed, n=230):                    # thin straight marks, mostly along the body
    from PIL import ImageDraw; r = np.random.default_rng(seed); h, w = shape; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    for _ in range(n): x, y = r.uniform(0, w), r.uniform(0, h); a = np.radians(r.normal(16, 26) if r.random() < .7 else r.uniform(0, 180)); q = r.uniform(3, 17) * k; d.line([(x, y), (x + q * np.cos(a), y - q * np.sin(a))], fill=int(r.uniform(70, 255)), width=max(1, round(r.uniform(.25, .5) * k)))
    return gf(np.asarray(im).astype(np.float32) / 255, .16 * k)
def shade(n, k, lines=.8):
    """Vanilla's paint: light from above that rolls off softly on every plate, soft thin seams, brushed grain, grime in the corners, scratches near the edges, lamps with a bright core."""
    a, seam, crease = load(n, k); al = a[..., 3] / 255; hw = al.shape; raw = a[..., :3] / 255; top = n.endswith('_top'); seed = sum(map(ord, n)); tilt = 0 if top else 16
    b_r, r_g = raw[..., 2] - raw[..., 0], raw[..., 0] - raw[..., 1]
    if n.startswith('mines'): lamp = sm(.22, .45, r_g) * sm(.55, .85, raw[..., 0])
    elif n.startswith('lance2'): lamp = sm(.35, .6, r_g) * sm(.6, .9, raw[..., 0])
    elif n.startswith('salvo'): lamp = np.zeros(hw, np.float32)
    else: e = .30 if n.startswith('point') else .10; lamp = sm(e, e + .15, b_r) * sm(.29, .55, raw[..., 1])
    core = lamp * sm(.42, .94, raw.max(2)); N = arr(T / f'{n}_n.png')[..., :3] / 127.5 - 1; w = gf(al, 3.2 * k) + 1e-3; up = gf(N[..., 1] * al, 3.2 * k) / w; right = gf(N[..., 0] * al, 3.2 * k) / w      # blurred normals: a plate gets darker towards its lower edge
    c = raw * (1 - lamp[..., None]); m = c.mean(2, keepdims=True); c = m + (c - m) * .84; c = c / (1 + .42 * m); c *= np.clip(.86 + .34 * up - .10 * right, .5, 1.25)[..., None]
    yy = np.linspace(0, 1, hw[0])[:, None]; b = bbox(a); c *= (1.07 - .20 * np.clip((yy - b[1] / hw[0]) / max(1e-3, (b[3] - b[1]) / hw[0]), 0, 1))[..., None] if not top else 1
    edge = np.maximum(seam, crease * .55); near = np.clip(gf(edge, 1.5 * k) * 2.4, 0, 1); wide = np.clip(gf(edge, 5 * k) * 2.2, 0, 1); cloud = noise(hw, 11 * k, 7 * k, seed); spot = noise(hw, 2.4 * k, 1.7 * k, seed + 1); grain = noise(hw, 3.2 * k, .30 * k, seed + 2, tilt); dust = noise(hw, .42 * k, .42 * k, seed + 3)
    grime = np.clip(wide * (.50 + .30 * cloud) + near * (.30 + .22 * spot), 0, 1); c *= 1.14; c *= (1 - .40 * grime)[..., None]; c += (grime * np.array([.020, .014, .006])[:, None, None]).transpose(1, 2, 0); c *= (1 + .050 * cloud + .030 * spot + .034 * grain + .022 * dust)[..., None]
    line = gf(maximum_filter(seam, max(1, round((.20 if top else .32) * k))), .30 * k); c *= (1 - np.clip(line * lines * (.62 if top else .74), 0, .8))[..., None]; inner = np.exp(-edt(al > .5) / (.55 * k)) * (al > .02); c *= (1 - .50 * inner)[..., None]
    lit = np.clip(np.roll(line, round(.9 * k), 0) - line, 0, 1) * np.clip(.6 + .4 * spot, 0, 1); m = c.mean(2, keepdims=True); c += (lit[..., None] * .16 + gf(crease, .3 * k)[..., None] * .10 * np.clip(.5 + .5 * spot, 0, 1)[..., None]) * (.35 + m)
    s = scratches(hw, k, seed) * np.clip(.35 + .9 * near, 0, 1); chip = sm(1.55, 2.2, dust * .8 + spot * .55 + near * 1.1) * near; c += ((s * .34 + chip * .30)[..., None]) * (np.array([.60, .62, .62]) * (.45 + 1.1 * m) - c * .5); c *= (1 - .30 * scratches(hw, k, seed + 9, 110))[..., None]
    if lamp.max() > .1:
        hue = np.array([1, .10, .07]) if n.startswith(('mines', 'lance2')) else np.array([.16, .66, .92]); d = np.clip(edt(lamp > .5) / (2.0 * k), 0, 1); d = gf(d.astype(np.float32), .5 * k); body = hue * (.62 + .30 * d)[..., None] + np.clip(d - .45, 0, 1)[..., None] * (.62 if hue[2] > .5 else .30) * np.array([1., .95, .95]) * core[..., None]; body *= (1 - .35 * line * (1 - lamp))[..., None]; c = c * (1 - lamp[..., None]) + body * lamp[..., None]; spill = gf(lamp, 1.6 * k) * .30 + gf(lamp, 5 * k) * .42; c += (spill * (1 - lamp))[..., None] * hue * (.30 + 1.2 * m)
    a[..., :3] = np.clip(c, 0, 1) * 255; return a, lamp * al
def place(a, glow, size, box, at=None, line=.16, halo=.55, sharp=34):          # scale to the box, a breath of dark edge, light with a long soft falloff around the glowing parts
    b = bbox(a); s = min(box[0] / (b[2] - b[0]), box[1] / (b[3] - b[1])); P = 40; q = np.pad(a, ((P, P), (P, P), (0, 0))); gl = np.pad(glow, P); w, h = round(q.shape[1] * s), round(q.shape[0] * s); pm = q.copy(); pm[..., :3] *= pm[..., 3:] / 255; pm = np.stack([np.asarray(Image.fromarray(pm[..., i]).resize((w, h), LZ)) for i in range(4)], -1); g = np.asarray(Image.fromarray((gl * 1.0).astype(np.float32)).resize((w, h), LZ)); cx, cy = (b[0] + b[2]) / 2 + P, (b[1] + b[3]) / 2 + P
    C = np.zeros((size[1], size[0], 4), np.float32); G = np.zeros((size[1], size[0]), np.float32); X, Y = at or (size[0] / 2, size[1] / 2); x0, y0 = round(X - cx * s), round(Y - cy * s); xs, ys = max(0, x0), max(0, y0); xe, ye = min(size[0], x0 + w), min(size[1], y0 + h); C[ys:ye, xs:xe] = pm[ys - y0:ye - y0, xs - x0:xe - x0]; G[ys:ye, xs:xe] = g[ys - y0:ye - y0, xs - x0:xe - x0]
    al = np.clip(C[..., 3] / 255, 0, 1); rgb = np.clip(C[..., :3], 0, 255) / np.maximum(al, .02)[..., None]; o = pic(np.dstack([rgb, al * 255])).filter(ImageFilter.UnsharpMask(1.0, sharp, 2)); a = np.asarray(o).astype(np.float32); al = a[..., 3] / 255
    e = np.clip(gf(maximum_filter(al, 3), .45), 0, 1) * line; oa = np.maximum(al, al + e * (1 - al)); a[..., :3] = a[..., :3] * (al / np.maximum(oa, 1e-3))[..., None] + 12 * (1 - al / np.maximum(oa, 1e-3))[..., None]
    if halo and G.max() > .1:
        q = size[0] / 640 if size[0] > 1000 else 1; F = lambda s: gf(G, s * q); col = np.stack([gf(rgb[..., i] * G, 4 * q) for i in range(3)], -1) / np.maximum(F(4), 1e-3)[..., None]; far = np.stack([gf(col[..., i] * F(4), 6 * q) for i in range(3)], -1) / np.maximum(gf(F(4), 6 * q), 1e-3)[..., None]
        L = np.clip(F(2.2) * .55 + F(5) * .75 + F(10) * .8, 0, 1) * halo * (1 - oa); n = oa + L; a[..., :3] = (a[..., :3] * oa[..., None] + far * L[..., None]) / np.maximum(n, 1e-3)[..., None]; oa = n
    a[..., 3] = oa * 255; return a
def layer(a, glow, length):                 # from above, nose right, shadow up and to the left as in vanilla
    b = bbox(a); s = length / (b[2] - b[0])
    x = place(a, glow * .7, (400, 120), (length, (b[3] - b[1]) * s + 1),
              (208, 62), line=.10, halo=.35, sharp=30)
    al = x[..., 3] / 255; sh = gf(np.roll(al, (-7, -13), (0, 1)), 5) * .52; sh[:, 387:] = 0; oa = al + sh * (1 - al); x[..., :3] *= (al / np.maximum(oa, 1e-3))[..., None]; x[..., 3] = oa * 255; return x
def card(n, size, S=8):
    """Line art of the battle card: grey 72 inside, light lines, no colour; only parts big enough to be seen."""
    a, seam, crease = load(n, 1); ids = arr(T / f'{n}_id.png')[..., :3]; b = bbox(a); w, h = size[0] - 10, size[1] - 3; s = min(w / (b[2] - b[0]), h / (b[3] - b[1])); k = 1 / s; al = a[..., 3] > 128
    q = (ids // 6).astype(np.int64); key = q[..., 0] * 4096 + q[..., 1] * 64 + q[..., 2]; key[~al] = -1
    u, c = np.unique(key, return_counts=True); lim = (2.3 * k) ** 2
    small = np.isin(key, u[(u >= 0) & (c < lim)])
    ids2 = ids.copy(); ids2[~al] = 0
    if small.any(): i = edt(small, return_distances=False, return_indices=True); ids2 = ids2[i[0], i[1]]
    if n == 'salvo_side':
        # A rim, socket and pin individually fall below the area cutoff.
        # Trace them as one port against the common backplate. Sample the
        # plate between the rows in the orthographic side shot (+X right).
        h, w = al.shape
        scale = h / 6.4
        cy, cx = round(h/2 - .02*scale), round(w/2 + .90*scale)
        dy, dx = round(.475*scale), round(.775*scale)
        window = np.s_[cy-dy:cy+dy, cx-dx:cx+dx]
        ports = np.abs(ids[window] - ids[cy, cx]).max(2) > 12
        ids2[window] = np.where(ports[..., None], 230, 30)
    g = sm(8, 30, grad(ids2, .8)); inner = gf(maximum_filter(g, max(1, round(.62 * k))), .20 * k); out = gf(al.astype(np.float32), .1 * k); rim = np.clip(edt(np.pad(al, 2))[2:-2, 2:-2] / (1.05 * k), 0, 1); L = np.maximum(inner * .85, (1 - sm(.7, 1.0, rim)) * 1.0) * out
    f = lambda z: np.asarray(Image.fromarray(z.astype(np.float32)).resize((round(z.shape[1] * s), round(z.shape[0] * s)), Image.BOX)); l, o = f(L * 1.0), f(out); y, x = np.where(o > .3); l, o = l[y.min():y.max() + 1, x.min():x.max() + 1], o[y.min():y.max() + 1, x.min():x.max() + 1]
    C = np.zeros((size[1], size[0], 4), np.float32); C[..., :3] = 203; y0 = (size[1] - o.shape[0]) // 2; x0 = 2 if size[0] == 100 else 9; z = np.clip(l / np.maximum(o, .05), 0, 1); C[y0:y0 + o.shape[0], x0:x0 + o.shape[1], :3] = (72 + (208 - 72) * np.clip(z * 1.15, 0, 1))[..., None]; C[y0:y0 + o.shape[0], x0:x0 + o.shape[1], 3] = np.clip(o * 1.1, 0, 1) * 255; return C
def paper(parts):                                        # vanilla's Xenopedia background with one or two weapons
    y = np.linspace(0, 1, 1750)[:, None, None]; B = (np.array([62, 62, 68]) * (1 - y) + np.array([96, 97, 116]) * y) * np.ones((1750, 1500, 1)); B = np.dstack([B, np.full((1750, 1500), 255.)])
    im = pic(B)
    for a, g, box, at in parts: im = Image.alpha_composite(im, pic(place(a, g, (1500, 1750), box, at, halo=.5)))
    return im.convert('RGB')
def render(names):
    J = []
    for n in names:
        w = W[n]; full = n in ('focus', 'lance2'); L = w['light']
        if 'item' in w: J.append(dict(name=f'{n}_item', model=n, view='item', res=[2700, 1500 if full else 1900], scale=11.4 if full else 8.2, target=[0, 0, .1 if full else .3], light=L))
        J.append(dict(name=f'{n}_top', model=n, view='top', res=[2200, 700 if full else 1100], scale=6.6 if full else 6.4, target=[0, 0, 0], light=L * .92))
        if w.get('view') == 'side': J.append(dict(name=f'{n}_side', model=n, view='side', res=[2200, 1100], scale=6.4, target=[0, 0, 0], light=L))
    f = T / 'jobs.json'; f.write_text(json.dumps({'out': str(T), 'shots': J})); r = subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(H / 'src/shots.py'), '--', str(f)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode or 'SHOTS DONE' not in r.stdout: sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
def finish(names):
    X = {}
    for n in names:
        w = W[n]; i = f'xo_air_{n}'; wide = lambda v: (lambda b: b[2] - b[0])(bbox(arr(T / f'{n}_{v}.png')))
        t, g = shade(f'{n}_top', wide('top') / w['layer'], .75); pic(layer(t, g, w['layer'])).save(O / ('lance_tier2^default^default.png' if n == 'lance2' else f'{i}^default^default.png'))
        if 'item' not in w: continue
        a, g = shade(f'{n}_item', wide('item') / w['box'][0]); X[n] = (a, g); pic(place(a, g, w['item'], w['box'])).save(O / f'{i}_item.png'); pic(place(a, g, (248, 165), (222, 100) if n == 'focus' else (206, 116))).save(O / f'{i}_project.png'); pic(card(f"{n}_{w['view']}", w['card'])).save(O / f'{i}_card.png')
    if {'pointdefence', 'mines'} <= set(X): paper([(*X['pointdefence'], (1180, 640), (750, 500)), (*X['mines'], (1000, 760), (750, 1150))]).save(O / 'xo_air_antimissile_paper.png')
    if 'salvo' in X: paper([(*X['salvo'], (1080, 700), (750, 830))]).save(O / 'xo_air_salvo_paper.png')
    if 'focus' in X: paper([(*X['focus'], (1330, 700), (750, 830))]).save(O / 'xo_air_focus_paper.png')
if __name__ == '__main__':
    n = [x for x in sys.argv[1:] if x in W] or list(W); O.mkdir(exist_ok=True)
    if '--finish' not in sys.argv: render(n)
    finish(n)
