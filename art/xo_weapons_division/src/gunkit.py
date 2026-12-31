"""Small painted-look drawing kit for icon kitbashes. All coordinates are icon pixels of the 112-px-per-cell icon."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf

K, SS, PX, PY = 3, 3, 90, 30          # canvas px per icon px, extra supersampling of drawn parts, canvas margins
STEEL, DARK, BLACK = (104, 106, 105), (58, 63, 70), (40, 42, 45)
BRASS, OCHRE, BLUE, RED = (158, 128, 72), (190, 142, 66), (86, 172, 245), (238, 14, 12)
RNG = np.random.default_rng(7)


class Gun:
    def __init__(s, size):
        s.w, s.h = size
        s.im = s.new()

    def new(s): return Image.new('RGBA', ((s.w + 2 * PX) * K, (s.h + 2 * PY) * K), (0, 0, 0, 0))
    def xy(s, x, y): return round((x + PX) * K), round((y + PY) * K)

    def paste(s, part, box, under=False, flip=False):
        x0, y0, x1, y1 = box
        p = part.resize((max(1, round((x1 - x0) * K)), max(1, round((y1 - y0) * K))), Image.LANCZOS)
        if flip: p = p.transpose(Image.FLIP_LEFT_RIGHT)
        s.comp(p, s.xy(x0, y0), under)

    def comp(s, p, at, under=False):
        b = (at[0], at[1], at[0] + p.width, at[1] + p.height); w = s.im.crop(b); p = p.convert('RGBA')
        s.im.paste(Image.alpha_composite(p, w) if under else Image.alpha_composite(w, p), at)

    def erase(s, *pts):
        a = np.asarray(s.im).copy(); m = Image.new('L', s.im.size, 0)
        ImageDraw.Draw(m).polygon([s.xy(*p) for p in (pts if len(pts) > 2 else box_pts(*pts[0]))], fill=255)
        a[np.asarray(m) > 0, 3] = 0; s.im = Image.fromarray(a, 'RGBA')

    def tone(s, mul=1.0, tint=(1, 1, 1), sat=1.0, gamma=1.0, keep=()):
        a = np.asarray(s.im).astype(float).copy(); o = a.copy()
        l = a[..., :3].mean(2, keepdims=True)
        c = l + (a[..., :3] - l) * sat
        a[..., :3] = np.clip(255 * (np.clip(c, 0, 255) / 255) ** gamma * mul * np.array(tint), 0, 255)
        for b in keep:
            x0, y0 = s.xy(b[0], b[1]); x1, y1 = s.xy(b[2], b[3]); a[y0:y1, x0:x1] = o[y0:y1, x0:x1]
        s.im = Image.fromarray(a.round().astype(np.uint8), 'RGBA')

    # --- drawn parts -------------------------------------------------------------------------------------------
    def shape(s, pts, col, bevel=2.0, under=False, holes=(), rim=1.0, light=1.0, shade=None, mottle=0.0, wear=None, ao=.5):
        """Bevelled plate: light top edges, dark lower edges, dark outline. holes = list of polygons cut through."""
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; x0, y0 = min(xs) - 3, min(ys) - 3
        W, Hh = round((max(xs) + 3 - x0) * K) * SS, round((max(ys) + 3 - y0) * K) * SS; q = K * SS
        m = Image.new('L', (W, Hh), 0); d = ImageDraw.Draw(m); f = lambda P: [((x - x0) * q, (y - y0) * q) for x, y in P]
        d.polygon(f(pts), fill=255)
        for h in holes: d.polygon(f(h), fill=0)
        m = np.asarray(m) > 0
        di = edt(m); b = bevel * q
        hgt = gf(np.minimum(di, b), q * .35)
        gy, _ = np.gradient(hgt); edge = np.clip(gy, -1, 1)
        v = np.linspace(1.08, .86, Hh)[:, None] if shade is None else shade(np.linspace(0, 1, Hh))[:, None]
        n = gf(RNG.normal(size=m.shape), (q * .25, q * 1.6)); n = n / (n.std() + 1e-6) * .018
        if mottle: b2 = gf(RNG.normal(size=m.shape), q * 3); n = n + b2 / (b2.std() + 1e-6) * mottle
        lum = v * light * (1 + edge * .55) + n
        rgb = np.clip(np.array(col)[None, None] * lum[..., None], 0, 255)
        big = min(max(xs) - min(xs), max(ys) - min(ys))
        if shade is None and big > 9:                 # large plates: darker underside, thin lit top edge, chipped paint on the edges
            rgb *= (1.10 - .34 * np.linspace(0, 1, Hh) ** 1.6)[:, None, None]
            ring = np.clip(1 - np.abs(di / q - 1.05) / .55, 0, 1); rgb += (ring * np.clip(edge * 1.5, 0, 1) * 46)[..., None]
            w = .55 if wear is None else wear
            if w:
                nk = gf(RNG.normal(size=m.shape), (q * .45, q * 1.1)); nk = np.clip(nk / (nk.std() + 1e-6) - 1.25, 0, 1)
                chip = nk * np.clip(1 - np.abs(di / q - 1.1) / .9, 0, 1) * (.35 + .65 * np.clip(edge + .4, 0, 1)) * w; rgb = rgb * (1 - chip[..., None]) + chip[..., None] * 176
        line = np.clip(1 - (di / (rim * q * .55) - .6), 0, 1)[..., None]
        rgb = rgb * (1 - line * .82)
        im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), m * 255.]).astype(np.uint8), 'RGBA').resize((W // SS, Hh // SS), Image.LANCZOS)
        if ao and not under: s.shadow(np.asarray(im)[..., 3] / 255., s.xy(x0, y0), ao)
        s.comp(im, s.xy(x0, y0), under)

    def shadow(s, m, at, k=.5):
        """Contact shadow of a part on what lies under it (colour only, alpha is never touched)."""
        p = 3 * K; m = gf(np.pad(m, p), 1.0 * K); m = np.roll(m, round(.9 * K), 0); X, Y = at[0] - p, at[1] - p
        a0, b0 = max(0, -X), max(0, -Y); x0, y0 = max(0, X), max(0, Y); x1, y1 = min(s.im.width, X + m.shape[1]), min(s.im.height, Y + m.shape[0])
        if x1 <= x0 or y1 <= y0: return
        w = np.asarray(s.im.crop((x0, y0, x1, y1))).astype(float).copy(); w[..., :3] *= (1 - k * m[b0:b0 + y1 - y0, a0:a0 + x1 - x0])[..., None]
        s.im.paste(Image.fromarray(w.astype(np.uint8), 'RGBA'), (x0, y0))

    def recess(s, pts, within=None, mul=.78, tint=(1, 1, 1), up=False, line=1.0, inset=1.6, add=0.0):
        """Second tone with a machined step, painted into what is there (colour only). up=True = raised instead of sunk.
        within = outline of the parent part: the tone stays `inset` px inside it."""
        P = [((x + PX) * K, (y + PY) * K) for x, y in pts]; X0, Y0 = int(min(p[0] for p in P)) - 6, int(min(p[1] for p in P)) - 6; X1, Y1 = int(max(p[0] for p in P)) + 7, int(max(p[1] for p in P)) + 7
        def mk(Q):
            i = Image.new('L', ((X1 - X0) * 2, (Y1 - Y0) * 2), 0); ImageDraw.Draw(i).polygon([((x - X0) * 2, (y - Y0) * 2) for x, y in Q], fill=255); return i.resize((X1 - X0, Y1 - Y0), Image.LANCZOS)
        m = np.asarray(mk(P)) / 255.
        if within is not None: m = m * np.clip(edt(np.asarray(mk([((x + PX) * K, (y + PY) * K) for x, y in within])) > 127) / K - inset, 0, 1)
        a = np.asarray(s.im.crop((X0, Y0, X1, Y1))).astype(float).copy(); c = a[..., :3]
        c *= 1 + (np.array(tint, float) * mul - 1) * m[..., None]; c += add * m[..., None]
        if line:
            di = edt(m > .5) / K; b = gf(m, .5 * K); gy, gx = np.gradient(b); n = np.hypot(gx, gy) + 1e-6; t = (gy + .35 * gx) / n * (-1 if up else 1)
            e = np.clip(1 - np.abs(di - .55) / .6, 0, 1) * line; dk = np.clip(t, 0, 1) * e; lt = np.clip(-t, 0, 1) * e
            c *= 1 - .62 * dk[..., None]; c += (lt * 52)[..., None]
        a[..., :3] = np.clip(c, 0, 255); s.im.paste(Image.fromarray(a.astype(np.uint8), 'RGBA'), (X0, Y0))

    def dot(s, x, y, r=1.15):                           # screw hole / rivet: dark, lit lower lip
        t = np.linspace(0, 2 * np.pi, 13)[:-1]; f = lambda R, dy, c: s.flat([(x + R * np.cos(v), y + dy + R * np.sin(v)) for v in t], c)
        f(r + .35, .55, (150, 150, 152)); f(r, 0, (18, 18, 20))

    def mark(s, x, y, ws=(5, 2, 7), h=1.3, col=(206, 206, 202)):   # tiny stencil line
        for w in ws: s.flat(box_pts(x, y, x + w, y + h), col); x += w + 1.4

    def block(s, x0, y0, x1, y1, col, cut=2.5, **k): s.shape(oct_pts(x0, y0, x1, y1, cut), col, **k)

    def cyl(s, x0, y0, x1, y1, col, under=False, cut=1.2, bands=()):
        """Horizontal cylinder; bands = [(x0, x1, colour)] slightly raised rings."""
        prof = lambda t: .52 + .72 * np.exp(-((t - .30) / .20) ** 2) + .10 * np.exp(-((t - .95) / .06) ** 2)
        s.shape(oct_pts(x0, y0, x1, y1, cut), col, bevel=.8, under=under, shade=prof)
        for a, b, c in bands: s.shape(oct_pts(a, y0 - 1.2, b, y1 + 1.2, .8), c, bevel=.7, shade=prof)

    def vcyl(s, x0, y0, x1, y1, col, tip=None):
        """Upright round (shell/cartridge)."""
        g = Gun((s.h, s.w)); w, h = x1 - x0, y1 - y0
        q = Gun((max(1, int(h) + 1), int(w) + 1)); q.cyl(0, 0, h, w, col, cut=.6)
        if tip: q.cyl(0, .4, h * .3, w - .4, tip, cut=w * .3)
        x, y = q.xy(0, 0); r = q.im.crop((x - 6, y - 6, x + round(h * K) + 6, y + round(w * K) + 6)).transpose(Image.ROTATE_270)
        X, Y = s.xy(x0, y0); s.comp(r, (X - 6, Y - 6))

    def slot(s, x0, y0, x1, y1, col=(16, 17, 19), slant=0.0, grow=False):
        s.flat([(x0 + slant * .5, y1 - .4), (x1 + slant * .5, y1 - .4), (x1, y1 + .9), (x0, y1 + .9)], (112, 112, 116))       # lit lower lip
        s.flat([(x0 + slant, y0), (x1 + slant, y0), (x1, y1), (x0, y1)], (24, 26, 28), grow=grow); e = .55
        s.flat([(x0 + slant + e, y0 + e), (x1 + slant - e, y0 + e), (x1 - e, y1 - e * .4), (x0 + e, y1 - e * .4)], col)

    def flat(s, pts, col, blur=0.0, grow=False):
        P = [((x + PX) * K, (y + PY) * K) for x, y in pts]; r = int(blur * K * 4) + 3
        X0, Y0 = max(0, int(min(p[0] for p in P)) - r), max(0, int(min(p[1] for p in P)) - r); X1, Y1 = int(max(p[0] for p in P)) + r, int(max(p[1] for p in P)) + r
        w = s.im.crop((X0, Y0, X1, Y1)); m = Image.new('L', (w.width * 2, w.height * 2), 0)
        ImageDraw.Draw(m).polygon([((x - X0) * 2, (y - Y0) * 2) for x, y in P], fill=255); m = m.resize(w.size, Image.LANCZOS)
        if blur: m = m.filter(ImageFilter.GaussianBlur(blur * K))
        l = Image.new('RGBA', w.size, tuple(int(v) for v in col) + (0,)); l.putalpha(m); o = Image.alpha_composite(w, l); grow or o.putalpha(w.getchannel('A')); s.im.paste(o, (X0, Y0))      # paint only: never grows the silhouette unless grow

    def light(s, x0, y0, x1, y1, col=BLUE, halo=2.6, power=1.0, slant=0.0, core=.6, pts=None):
        """Small light: hot core, coloured rim, soft spill that stays on the weapon."""
        pts = pts or [(x0 + slant, y0), (x1 + slant, y0), (x1, y1), (x0, y1)]
        P = [s.xy(*p) for p in pts]; r = int(halo * K * 4.5) + 6        # work on a window around the light only
        X0, Y0 = max(0, min(p[0] for p in P) - r), max(0, min(p[1] for p in P) - r)
        X1, Y1 = min(s.im.width, max(p[0] for p in P) + r), min(s.im.height, max(p[1] for p in P) + r)
        a = np.asarray(s.im.crop((X0, Y0, X1, Y1))).astype(float).copy(); m = Image.new('L', (X1 - X0, Y1 - Y0), 0)
        ImageDraw.Draw(m).polygon([(x - X0, y - Y0) for x, y in P], fill=255); m = np.asarray(m) / 255.
        sp = gf(m, halo * K); sp = sp / (sp.max() + 1e-6) * .75 * power; col = np.array(col, float)
        solid = a[..., 3:] / 255
        a[..., :3] += sp[..., None] * col * solid * .75
        rim = gf(m, .35 * K)[..., None]; a[..., :3] = a[..., :3] * (1 - rim) + rim * col
        di = edt(m > 0)
        if col[0] > 200: c = np.clip((di / max(di.max(), 1) - .45) / .4, 0, 1)[..., None] * .95      # laser: red body, thin white-hot line
        else: c = np.clip((di / K - .35) / .6, 0, 1)[..., None] * core
        a[..., :3] = a[..., :3] * (1 - c) + c * (col * .25 + 255 * .75)
        s.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA'), (X0, Y0))

    def bolt(s, x, y, r=2.0, col=STEEL):
        t = np.linspace(0, 2 * np.pi, 17)[:-1]
        s.shape([(x + r * np.cos(v), y + r * np.sin(v)) for v in t], col, bevel=.8)
        s.flat([(x - r * .5, y - .3), (x + r * .5, y - .3), (x + r * .5, y + .3), (x - r * .5, y + .3)], (25, 26, 27))

    def array(s): return np.asarray(s.im).astype(float)


def box_pts(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def oct_pts(x0, y0, x1, y1, c):
    c = min(c, (x1 - x0) / 2.01, (y1 - y0) / 2.01)
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
def slant_pts(x0, y0, x1, y1, s): return [(x0 + s, y0), (x1 + s, y0), (x1, y1), (x0, y1)]


def smooth(pts, n=3):
    """Chaikin corner cutting: hard polygon -> rounded shell."""
    for _ in range(n):
        q = []
        for i, (x, y) in enumerate(pts):
            X, Y = pts[(i + 1) % len(pts)]; q += [(x * .75 + X * .25, y * .75 + Y * .25), (x * .25 + X * .75, y * .25 + Y * .75)]
        pts = q
    return pts


COPPER, BARE, SOOT = (178, 100, 62), (142, 144, 144), (62, 61, 60)            # MAG
PLUM, TITAN, VIOLET, ARC = (66, 60, 80), (134, 134, 142), (150, 66, 240), (255, 138, 44)   # Pulse, light colours


def coil(g, x0, y0, x1, y1, flange=4.0, pitch=3.0, hot=False):
    """Magnet coil: square-shouldered copper winding between two steel flanges (axis = barrel)."""
    prof = lambda t: .50 + .80 * np.exp(-((t - .26) / .20) ** 2) + .10 * np.exp(-((t - .92) / .07) ** 2)
    g.shape(oct_pts(x0 + 1, y0 + 2, x1 - 1, y1 - 2, 3), COPPER, bevel=1.5, shade=prof)
    n = max(3, round((x1 - x0 - 2 * flange) / pitch)); p = (x1 - x0 - 2 * flange) / n
    for i in range(n + 1):
        x = x0 + flange + i * p; g.flat([(x - .55, y0 + 3), (x + .55, y0 + 3), (x + .55, y1 - 3), (x - .55, y1 - 3)], (62, 27, 15))
        if i < n: h = y1 - y0; g.flat([(x + p * .42, y0 + h * .16), (x + p * .42 + .8, y0 + h * .16), (x + p * .42 + .8, y0 + h * .40), (x + p * .42, y0 + h * .40)], (242, 172, 124), blur=.12)
    for x in (x0, x1 - flange):
        g.shape(oct_pts(x, y0, x + flange, y1, 1.6), BARE if not hot else (120, 120, 122), bevel=1.0)
        for y in (y0 + 6, y1 - 6): g.dot(x + flange / 2, y, .85)
    if hot: g.light(x0 + flange + 1, y1 - 7, x1 - flange - 1, y1 - 4.4, col=ARC, halo=1.8)


def capsule(g, x0, y0, x1, y1, cap=7.0, col=VIOLET, power=1.0):
    """Power cell: glowing glass cylinder between two machined caps (axis = barrel)."""
    h = y1 - y0
    g.cyl(x0 + 2, y0 + 1.5, x1 - 2, y1 - 1.5, (60, 34, 92), cut=2)
    g.light(x0 + cap, y0 + h * .24, x1 - cap, y1 - h * .20, col=col, halo=2.4, power=power, core=.0)
    g.light(x0 + cap + 2, y0 + h * .42, x1 - cap - 2, y1 - h * .40, col=(220, 180, 255), halo=1.2, power=.6, core=.8)
    g.flat([(x0 + cap, y0 + h * .17), (x1 - cap, y0 + h * .17), (x1 - cap, y0 + h * .25), (x0 + cap, y0 + h * .25)], (235, 220, 250), blur=.3)
    for x in np.arange(x0 + cap + 4, x1 - cap - 2, 6): g.recess(box_pts(x, y0 + h * .22, x + 1.4, y1 - h * .18), mul=.62, line=0)
    for a, b in ((x0, x0 + cap), (x1 - cap, x1)):
        g.cyl(a, y0, b, y1, TITAN, cut=2)
        if cap >= 6: g.recess(box_pts(a + cap * .42, y0 + 1, a + cap * .42 + 1.3, y1 - 1), mul=.45, line=0)
    m = (x0 + x1) / 2
    if x1 - x0 > 46: g.cyl(m - 2, y0, m + 2, y1, TITAN, cut=.8)


def vanes(g, x0, y0, x1, y1, n, taper=0.0, col=TITAN, lit=True):
    """Cooling vanes of an emitter: round discs with light between; taper > 0 = wider at the muzzle."""
    p = (x1 - x0) / n; m = (y0 + y1) / 2; H = (y1 - y0) / 2
    g.cyl(x0, m - H * .45, x1, m + H * .45, (70, 60, 92))
    if lit:
        for i in range(n): g.light(x0 + i * p + p * .58, m - H * .40, x0 + (i + 1) * p, m + H * .40, col=VIOLET, halo=1.6, core=.4)
        for i in range(n):                              # inner structure: two dark guide rods and a white-hot electrode
            a, b = x0 + i * p + p * .56, x0 + (i + 1) * p + .4
            for t in (-.24, .24): g.flat(box_pts(a, m + H * t - .9, b, m + H * t + .9), (34, 24, 50)); g.flat(box_pts(a, m + H * t - .9, b, m + H * t - .4), (150, 130, 176))
            g.flat(box_pts(a, m - .8, b, m + .8), (244, 228, 255), blur=.15)
            g.recess(box_pts(a, m - H * .44, b, m - H * .30), mul=.5, line=0); g.recess(box_pts(a, m + H * .30, b, m + H * .44), mul=.4, line=0)
    for i in range(n):
        r = H * (1 + taper * (1 - (i + .5) / n)); g.cyl(x0 + i * p, m - r, x0 + i * p + p * .58, m + r, col, cut=1); g.recess(box_pts(x0 + i * p + p * .36, m - r + 1, x0 + i * p + p * .55, m + r - 1), mul=.62, line=0)


def seam(g, *pts, w=.8):
    """Panel gap: dark line with a light lower lip."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = max(1e-6, ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5); nx, ny = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
        q = lambda o: [(x0 + nx + o[0], y0 + ny + o[1]), (x1 + nx + o[0], y1 + ny + o[1]), (x1 - nx + o[0], y1 - ny + o[1]), (x0 - nx + o[0], y0 - ny + o[1])]
        g.flat(q((.55, .75)), (128, 128, 132), grow=True); g.flat(q((0, 0)), (20, 20, 22), grow=True)


def vcapsule(g, x0, y0, x1, y1, cap=7.0):
    """Upright power cell."""
    w, h = x1 - x0, y1 - y0; q = Gun((int(h) + 2, int(w) + 2)); capsule(q, 0, 0, h, w, cap)
    X, Y = q.xy(0, 0); r = q.im.crop((X - 9, Y - 9, X + round(h * K) + 9, Y + round(w * K) + 9)).transpose(Image.ROTATE_270)
    a, b = g.xy(x0, y0); g.comp(r, (a - 9, b - 9))


def cable(g, pts, r=2.2, col=(44, 43, 46)):
    """Thick flexible lead through pts (smoothed)."""
    P = np.array(pts, float)
    for _ in range(4): P = np.concatenate([P[:1], np.stack([P[:-1] * .75 + P[1:] * .25, P[:-1] * .25 + P[1:] * .75], 1).reshape(-1, 2), P[-1:]])
    for rr, c, dy in ((r + .8, (18, 18, 20), 0), (r, col, 0), (r * .42, tuple(min(255, int(v * 1.9)) for v in col), -r * .35)):
        l = Image.new('L', (g.im.width * 2, g.im.height * 2), 0); d = ImageDraw.Draw(l); k = K * 2
        for x, y in P: d.ellipse(((x + PX - rr) * k, (y + dy + PY - rr) * k, (x + PX + rr) * k, (y + dy + PY + rr) * k), fill=255)
        d.line([((x + PX) * k, (y + dy + PY) * k) for x, y in P], fill=255, width=round(2 * rr * k))
        im = Image.new('RGBA', g.im.size, c + (0,)); im.putalpha(l.resize(g.im.size, Image.LANCZOS)); g.im = Image.alpha_composite(g.im, im)
