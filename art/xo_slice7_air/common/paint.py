"""Paints the pictures of one plane in the picture plane (2D over the raw layers of passes.py; no Blender needed to change paint).
class Paint gives a scheme file (<plane>/src/paint.py) the tools: masks in plane coordinates (x = left of the plane, y = back, metres), panel lines, camouflage, stencils, wear, bays, plates, tanks."""
import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)       # below normal: the user may be playing
import json, os, copy
from pathlib import Path
import numpy as np, cv2; cv2.setNumThreads(6)
from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parents[1]; W, H = 1536, 864; STENCIL = 'C:/Windows/Fonts/STENCIL.TTF'
MATS = ['hull', 'hull2', 'dark', 'gun', 'tyre', 'steel', 'glass', 'lamp', 'inside', 'orange', 'red', 'brass', 'tarp', 'alien', 'glow', 'mark', 'mark2']; ID = {n: i+1 for i, n in enumerate(MATS)}
C = {'olive': (94, 103, 62), 'olivelight': (139, 144, 96), 'dark': (40, 43, 48), 'metal': (84, 87, 92), 'gun': (46, 49, 56), 'glass': (16, 40, 52), 'sheen': (78, 138, 150), 'glow': (64, 196, 200), 'orange': (226, 110, 28), 'yellow': (232, 176, 26), 'black': (28, 27, 24), 'brass': (168, 126, 50), 'ink': (240, 236, 220), 'dust': (150, 126, 94), 'chip': (176, 172, 158), 'streak': (46, 42, 32)}
lin = lambda c: (np.asarray(c, np.float32)/255)**2.2
srgb = lambda a: np.clip(a, 0, 1)**(1/2.2)
L = np.array([.50, .55, 1.0]); L = L/np.linalg.norm(L)       # picture right, picture down, up: same key light as passes.py
blur = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s) if s > .3 else a.astype(np.float32)
def step(a, lo, hi): t = np.clip((a-lo)/(hi-lo), 0, 1); return t*t*(3-2*t)

class Paint:
    def __init__(s, plane, kind='body', seed=7):
        s.plane, s.kind = plane, kind; d = R/plane/'tmp/pass'; f = s.fit = json.load(open(d/'fit.json')); s.k = f['px_per_m']; s.ss = f['ss']; s.pm = s.k*s.ss; s.um = 58*s.ss; s.b = f['box']; s.parts = f['parts']; s.rng = np.random.default_rng(seed)
        rd = lambda m: cv2.imread(str(d/f'{kind}_{m}.png'), -1).astype(np.float32)/65535
        i = rd('info'); s.a = (i[..., 3] > .5); s.h, s.w = s.a.shape; s.mat = np.round(i[..., 2]*32).astype(int)*s.a; s.part = np.round(i[..., 1]*64).astype(int)*s.a; s.z = (f['z'][0]+i[..., 0]*(f['z'][1]-f['z'][0]))*s.a
        if kind == 'cons': s.mat[np.isin(s.mat, [ID[n] for n in ('mark', 'mark2', 'orange')])] = ID['hull']      # no markings yet
        n = rd('nrm')[..., :3]*2-1; s.n = np.dstack([-n[..., 1], -n[..., 2], n[..., 0]])*s.a[..., None]          # BGR -> picture right (-Y), picture down (-X), up
        g = lambda m: cv2.cvtColor(rd(m)[..., :3], cv2.COLOR_BGR2GRAY)**2.2; s.lit, s.met, s.gls = g('lit'), g('met'), g('gls')
        fl = s.a & (s.n[..., 2] > .995); s.flat = float(np.percentile(s.lit[fl], 60)); s.lit = s.lit/s.flat          # 1 = open flat top
        X, Y = np.meshgrid(np.arange(s.w), np.arange(s.h)); s.X = f['mid_x']-(s.b[1]+(Y+.5)/s.ss-f['cy'])/s.k; s.Y = f['mid_y']-(s.b[0]+(X+.5)/s.ss-f['cx'])/s.k; s.X, s.Y = s.X.astype(np.float32), s.Y.astype(np.float32)
        s.panel = np.zeros((s.h, s.w), np.float32); s.cells = np.zeros((s.h, s.w), np.float32); s.edges(); s.col = np.zeros((s.h, s.w, 3), np.float32); s.gloss = np.zeros((s.h, s.w), np.float32); s.emit = np.zeros((s.h, s.w, 3), np.float32); s.over = []; s.tone = .90+.16*s.noise(2.2, 2, 1, 2); s.depth()
    # places
    def p(s, x, y): return ((s.fit['cx']-(y-s.fit['mid_y'])*s.k-s.b[0])*s.ss, (s.fit['cy']-(x-s.fit['mid_x'])*s.k-s.b[1])*s.ss)
    def canvas(s, x, y): q = s.p(x, y); return q[0]/s.ss+s.b[0], q[1]/s.ss+s.b[1]
    def ism(s, *names): return np.isin(s.mat, [ID[n] for n in names])
    def isp(s, *names): return np.isin(s.part, [s.parts.index(n)+1 for n in names if n in s.parts])
    def edges(s):
        k = np.ones((3, 3), np.uint8); z = s.z.astype(np.float32); a = s.a.astype(np.uint8); zz = np.where(s.a, z, 99).astype(np.float32); s.drop = (cv2.dilate(z, k)-cv2.erode(zz, k) > .035) & s.a          # steps in height
        n = np.dstack([blur(s.n[..., i], .8) for i in range(3)]); e = lambda c, ax: cv2.Sobel(c, cv2.CV_32F, *((1, 0) if ax else (0, 1)), ksize=3)
        inner = cv2.erode(a, np.ones((5, 5), np.uint8)) > 0; cu = (e(n[..., 0], 1)+e(n[..., 1], 0))*inner; s.convex = np.clip(cu, 0, 2)/2; s.concave = np.clip(-cu, 0, 2)/2
        p = s.part.astype(np.float32); m = s.mat.astype(np.float32); s.seam = ((cv2.dilate(p, k) != cv2.erode(p, k)) | (cv2.dilate(m, k) != cv2.erode(m, k))) & s.a; s.rim = (a - cv2.erode(a, np.ones((5, 5), np.uint8))) > 0
    def depth(s):       # forms: rounding towards the contours, shadow of one part on another, light edge on the upper contours; 1 = no change
        k3 = np.ones((3, 3), np.uint8); f = s.ss; small = lambda a: cv2.resize(a.astype(np.float32), (s.w//f, s.h//f), interpolation=cv2.INTER_NEAREST); up = lambda a: cv2.resize(a, (s.w, s.h), interpolation=cv2.INTER_LINEAR); a = small(s.a) > .5; z = np.where(a, small(s.z), -20).astype(np.float32); zin = np.where(a, z, 99).astype(np.float32)
        big = (cv2.dilate(z, k3)-cv2.erode(zin, k3) > .11) & a; free = (a & ~big).astype(np.uint8); free[[0, -1]] = 0; free[:, [0, -1]] = 0; d = cv2.distanceTransform(free, cv2.DIST_L2, 5)/58; h = np.zeros_like(d)
        for rr, hh in ((.16, .10), (.55, .26)): q = np.clip(d/rr, 0, 1); h += hh*np.sqrt(np.clip(1-(1-q)**2, 0, 1))
        h = blur(h*58, 1.1); gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3)/8; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3)/8; n = 1/np.sqrt(gx*gx+gy*gy+1); g = np.clip((-gx*L[0]-gy*L[1]+L[2])*n/L[2], .15, 1.5); hollow = np.clip(1-(blur(np.where(a, h, 0), .30*58)-h)/(.16*58), .55, 1.1); s.form = up((1+(g-1)*.95)*hollow)
        hi = small(s.isp('mv_radar')) > .5; zl = np.where(hi, np.median(z[a & ~hi]), z); z, zk = zl, z; za, fa = np.where(a, z, 0).astype(np.float32), a.astype(np.float32); near = lambda q: blur(za, q*58)/np.maximum(blur(fa, q*58), .02)-z; oc = np.clip(near(.22)/.22, -.35, .65)*.36+np.clip(near(.65)/.55, -.45, .7)*.44; s.form = s.form*up(np.where(a & ~hi, 1-oc, 1).astype(np.float32)); z = zk          # low places between high ones lie in the dark, backs catch the light
        sh = np.zeros_like(z)
        for i in range(1, 34):
            t = i*.045; dx, dy = t*.62*s.k, t*.68*s.k; m = cv2.warpAffine(z, np.float32([[1, 0, -dx], [0, 1, -dy]]), (z.shape[1], z.shape[0]), flags=cv2.INTER_NEAREST, borderValue=-20); sh = np.maximum(sh, ((m > z+t+.03) & (m < z+t+4))*(1-.35*i/34))
        s.cast = up(blur(sh, 1.7)*a)*s.a
        zz = np.where(s.a, s.z, -20).astype(np.float32); low = cv2.erode(zz, np.ones((9, 9), np.uint8)); ed = (zz-low > .07) & s.a; top = cv2.dilate(zz, np.ones((5, 5), np.uint8))-zz < .05; line = ed & top; ink = cv2.dilate(((zz-cv2.erode(zz, k3)) > .035).astype(np.uint8), k3) > 0; s.crest = blur((line & ~ink).astype(np.float32), .7)
    # masks
    def img(s): return Image.new('L', (s.w, s.h), 0)
    def out(s, im): return np.asarray(im, np.float32)/255
    def poly(s, pts, both=False):
        im = s.img(); d = ImageDraw.Draw(im); [d.polygon([s.p(x*q, y) for x, y in pts], fill=255) for q in ((1, -1) if both else (1,))]; return s.out(im)
    def line(s, pts, w=1.3, both=True, where=None):      # panel line; w = width in canvas pixels
        im = s.img(); d = ImageDraw.Draw(im)
        for q in ((1, -1) if both else (1,)): d.line([s.p(x*q, y) for x, y in pts], fill=255, width=max(1, round(w*s.ss)))
        m = s.out(im)*(s.a if where is None else where); s.panel = np.maximum(s.panel, m); return m
    def hatch(s, x0, x1, y0, y1, both=True, where=None, c=.05, tone=None):       # closed cover with cut corners and screws
        pts = [(x0+c, y0), (x1-c, y0), (x1, y0+c), (x1, y1-c), (x1-c, y1), (x0+c, y1), (x0, y1-c), (x0, y0+c), (x0+c, y0)]; m = s.line(pts, 1.1, both, where); f = s.poly(pts, both)*(s.a if where is None else where)
        s.cells += f*(s.rng.uniform(-1, 1) if tone is None else tone); i = c*1.3; s.dots([(x, y) for x in np.linspace(x0+i, x1-i, max(2, int((x1-x0)/.22))) for y in (y0+i, y1-i)], .018, both, where); return f
    def dots(s, pts, r=.016, both=True, where=None):
        im = s.img(); d = ImageDraw.Draw(im); R_ = max(1, r*s.pm)
        for q in ((1, -1) if both else (1,)):
            for x, y in pts: u, v = s.p(x*q, y); d.ellipse((u-R_, v-R_, u+R_, v+R_), fill=150)
        m = s.out(im)*(s.a if where is None else where); s.panel = np.maximum(s.panel, m*.8); return m
    def rivets(s, a, b, gap=.13, **kw): n = max(2, int(np.hypot(b[0]-a[0], b[1]-a[1])/gap)); return s.dots([(a[0]+(b[0]-a[0])*i/(n-1), a[1]+(b[1]-a[1])*i/(n-1)) for i in range(n)], .010, **kw)
    def text(s, t, x, y, h, rot=0, font=STENCIL):        # rot 0 = reads left to right in the hangar picture; middle in (x, y), h = letter height in metres
        px = h*s.pm/.72; f = ImageFont.truetype(font, max(6, round(px))); im = Image.new('L', (int(px*len(t))+20, int(px*1.6)+20), 0); d = ImageDraw.Draw(im); d.text((im.width/2, im.height/2), t, fill=255, font=f, anchor='mm'); im = im.rotate(rot, expand=True, resample=Image.BICUBIC); o = s.img(); u, v = s.p(x, y); o.paste(im, (round(u-im.width/2), round(v-im.height/2))); return s.out(o)
    def disc(s, x, y, r, r0=0): d = np.hypot(s.X-x, s.Y-y)*s.pm; return np.clip(r*s.pm-d+.5, 0, 1)*np.clip(d-r0*s.pm+.5, 0, 1)
    def bars(s, x0, x1, y0, y1, pitch=.16, slant=.5): u = (s.Y-y0)+(s.X-x0)*slant; return ((u/pitch) % 1 < .5)*(s.X > min(x0, x1))*(s.X < max(x0, x1))*(s.Y > min(y0, y1))*(s.Y < max(y0, y1))*1.
    def noise(s, size, oct=4, stretch=1, seed=0):        # size of the largest spots in metres; stretch along the airflow; 0..1
        r = np.random.default_rng(seed+101); o = np.zeros((s.h, s.w), np.float32); t = 0
        for i in range(oct):
            c = max(1.2, size*s.um/2**i); g = r.random((int(s.h/c)+3, int(s.w/c/stretch)+3)).astype(np.float32); o += cv2.resize(g, (s.w, s.h), interpolation=cv2.INTER_CUBIC)*.5**i; t += .5**i
        o /= t; lo, hi = np.percentile(o, (1, 99)); return np.clip((o-lo)/(hi-lo), 0, 1)
    def back(s, m, length):       # drag a mask backwards (picture left) with the airflow
        n = max(3, int(length*s.um)); k = np.linspace(1, 0, n, dtype=np.float32)**1.6; k = np.concatenate([np.zeros(n-1, np.float32), k])[None]; k = k/k.sum(); return cv2.filter2D(m.astype(np.float32), -1, k[:, ::-1][:, ::-1], borderType=cv2.BORDER_CONSTANT)
    # paint
    def mark(s, t, x, y, h, rot=0, c=C['ink'], k=.85, on=('hull', 'hull2')): s.put(s.text(t, x, y, h, rot)*s.ism(*on), c, k)
    def both(s, t, x, y, h, rot=0, c=C['ink'], k=.85): s.mark(t, x, y, h, rot, c, k); s.mark(t, -x, y, h, rot if abs(rot) != 90 else rot, c, k)
    def cloud(s, size, level, seed, soft=.02, stretch=1.6): return step(s.noise(size, 3, stretch, seed), level-soft, level+soft)       # sprayed camouflage patches
    def put(s, m, c, t=1.0, gloss=None):
        m = np.clip(m, 0, 1)*t; s.col += (lin(c)-s.col)*m[..., None]
        if gloss is not None: s.gloss += (gloss-s.gloss)*m
    def mul(s, m, k): s.col *= 1-np.clip(m, 0, 1)[..., None]*(1-k)
    def glow(s, m, c, r=.05, k=1.0): m = np.clip(m, 0, 1); s.emit += (m*k*(.55+.45*np.clip(cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5)/(.05*s.pm), 0, 1))+blur(m, r*s.pm)*k*.45*s.a)[..., None]*lin(c)
    def base(s, hull, hull2):     # first coat by material
        for n, c, g in (('hull', hull, .05), ('hull2', hull2, .05), ('dark', C['dark'], .06), ('gun', C['gun'], .22), ('tyre', (30, 30, 32), 0), ('steel', C['metal'], .30), ('lamp', (210, 205, 180), .3), ('inside', (34, 36, 38), .03), ('orange', C['orange'], .05), ('red', (150, 34, 26), .05), ('brass', C['brass'], .3), ('tarp', (98, 90, 66), 0), ('alien', (50, 56, 66), .20), ('glow', (30, 110, 116), 0), ('mark', C['ink'], .04), ('mark2', C['black'], .04)): s.put(s.ism(n), c, 1, g)
    def wear(s, amount=1.0, chip=C['chip'], where=None):
        w = s.ism('hull', 'hull2', 'orange', 'mark', 'mark2') if where is None else where
        s.mul((s.noise(1.7, 4, 2.5, 3)-.35)*.5*w, .72); s.put((s.noise(1.1, 4, 3, 9)-.55)*.5*w, C['dust'], .30*amount)                 # uneven, sun-bleached coat
        pts = (s.noise(.16, 2, 1, 21) > .86)*w*1.; s.mul(s.back(pts, .55)*3.2*w, .62); s.mul(s.back(s.panel*(s.noise(.4, 3, 1, 5) > .5), .30)*4.0*w, .55)      # streaks behind spots and gaps
        dirt = blur(np.maximum(s.panel, s.drop*1.), .035*s.um)*2.2+blur(s.concave, .05*s.um)*3; s.mul(dirt*w*(.5+.5*s.noise(.5, 3, 1, 8)), .60)
        e = blur(np.maximum(s.convex*2.2, s.rim*.9), .8); c = step(e*(.15+s.noise(.16, 3, 1.6, 31)), .60, .74)*w*step(s.noise(.9, 3, 1, 33), .30, .62); s.put(c, chip, .62*amount, .25)                 # chips on edges
        f = (s.noise(.04, 2, 1.4, 44) > .93)*(s.noise(.8, 3, 1.5, 45) > .74)*w*1.; s.put(f, chip, .38*amount, .2)
    def finish(s, ink=.72, light=.55):         # coat x light + shine + drawn edges -> linear RGB
        cells = np.clip(s.cells, -1.5, 1.5)[..., None]; col = s.col*(1+.10*cells); soft = blur(np.maximum(s.drop*1., s.rim*.8), .10*s.um)/(s.a*.35+.65); lit = np.clip(s.lit, .16, 1.9)**1.45*(1-.35*np.clip(soft*2.6, 0, .8))*s.tone*s.form*(1-.50*np.clip(s.cast, 0, 1))*1.12; o = col*lit[..., None]*np.array([1.03, 1.0, .95]); g = s.gloss[..., None]; o = o*(1-.45*g)+np.clip(s.met, 0, 1.6)[..., None]*g*(.35+.65*col/np.maximum(col.max(-1, keepdims=True), .05))*.85*(s.form*(1-.5*np.clip(s.cast, 0, 1)))[..., None]
        ln = np.clip(s.panel, 0, 1); hi = np.roll(ln, (-1*s.ss//2, -1*s.ss//2), (0, 1))*(1-ln); o *= (1-.80*ln)[..., None]; o += (o*.75+.010)*(hi*.70)[..., None]                                       # a gap has a lit far edge
        o *= (1-ink*np.clip(blur(np.maximum(s.drop, s.rim*.55), .9)*1.15, 0, 1))[..., None]; o *= (1-.35*np.clip(blur(s.seam, .8), 0, 1))[..., None]; e = blur(s.convex, .9); o += (o*.9+.02)*(np.clip(e*light*1.5, 0, .55))[..., None]
        o += (o*.95+.035)*(s.crest*.85*light/.55*np.clip(s.form, .5, 1.3))[..., None]
        s.rgb = np.clip(o+s.emit*(1-.4*np.clip(s.cast, 0, 1))[..., None], 0, 1); return s.rgb
    def glass(s, m, body=(12, 26, 32), sky=C['sheen'], k=1.0):       # canopy
        g = np.clip(s.gls, 0, 1.4)*k; f = 1-np.clip(s.n[..., 2], 0, 1); s.put(m, body, 1, 0); s.emit += (m*g)[..., None]*(lin(sky)*.55+.30)+(m*step(f, .02, .55)*.55)[..., None]*lin(sky)*.55
    # raised or sunk things painted by height, in metres
    def shade(s, h): q = blur(h*s.pm, .9); gx = cv2.Sobel(q, cv2.CV_32F, 1, 0, ksize=3)/8; gy = cv2.Sobel(q, cv2.CV_32F, 0, 1, ksize=3)/8; n = 1/np.sqrt(gx*gx+gy*gy+1); d = np.clip((-gx*L[0]-gy*L[1]+L[2])*n, 0, 1); ao = np.clip(1-(blur(q, .06*s.pm)-q)/(.10*s.pm), .35, 1.15); return (.42+.58*d/L[2])*ao
    def window(s, pts, m=.35):      # small view of the picture round some points: painting there is fast
        q = [s.p(*a) for a in pts]; g = m*s.pm; f = lambda v: int(v//s.ss)*s.ss; x0, x1 = max(0, f(min(a for a, _ in q)-g)), min(s.w, f(max(a for a, _ in q)+g)); y0, y1 = max(0, f(min(b for _, b in q)-g)), min(s.h, f(max(b for _, b in q)+g))
        v = copy.copy(s); v.b = (s.b[0]+x0//s.ss, s.b[1]+y0//s.ss, 0, 0); v.w, v.h = x1-x0, y1-y0; v.sl = (slice(y0, y1), slice(x0, x1)); v.a = s.a[v.sl]; v.X, v.Y = s.X[v.sl], s.Y[v.sl]; return v
    def bay(s, pts, seed=1, style='wires'):       # open bay with ribs, pipes, boxes and cables, or a cockpit without its canopy; -> frame round it
        full, s = s, s.window(pts); both = False
        m = s.poly(pts)*s.a; r = np.random.default_rng(seed); xs = [q[0] for q in pts]; ys = [q[1] for q in pts]; h = np.zeros((s.h, s.w), np.float32); col = np.zeros((s.h, s.w, 3), np.float32)+lin((40, 42, 42))
        def lay(k, height, c): h[:] = np.maximum(h, k*height); col[:] = col*(1-(k > .02)[..., None])+lin(c)*(k > .02)[..., None]
        def pipe(pl, rad, c, z=.0):
            im = s.img(); d = ImageDraw.Draw(im); d.line([s.p(*q) for q in pl], fill=255, width=max(2, int(rad*2*s.pm)), joint='curve'); i = s.out(im) > .5; dt = cv2.distanceTransform(i.astype(np.uint8), cv2.DIST_L2, 5)/(rad*s.pm); lay(np.sqrt(np.clip(1-(1-np.clip(dt, 0, 1))**2, 0, 1))*i, rad*1.6+z, c)
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if style == 'pit':
            xm = (x0+x1)/2; w, l = x1-x0, y1-y0; R4 = lambda a, b, c, d: s.poly([(xm+a*w, y0+c*l), (xm+b*w, y0+c*l), (xm+b*w, y0+d*l), (xm+a*w, y0+d*l)])
            lay(m, .02, (30, 32, 34)); lay(R4(-.42, .42, .08, .22)*m, .20, (52, 55, 58)); [lay(s.disc(xm+a*w, y0+.15*l, .045), .22, (18, 40, 44)) for a in (-.24, -.08, .08, .24)]          # panel with dials
            [lay(R4(a, b, .26, .92)*m, .14, (70, 73, 72)) for a, b in ((-.48, -.30), (.30, .48))]; [lay(R4(a, a+.05, y, y+.03)*m, .17, c) for a in (-.45, -.38, .33, .40) for y, c in ((.36, (180, 60, 40)), (.44, (196, 160, 60)), (.52, (170, 172, 168)), (.60, (170, 172, 168)))]
            lay(R4(-.24, .24, .48, .78)*m, .12, (78, 74, 54)); [lay(R4(a, a+.11, .50, .76)*m, .16, (94, 90, 66)) for a in (-.21, -.055, .10)]; lay(R4(-.26, .26, .78, .88)*m, .32, (58, 60, 58)); lay(R4(-.15, .15, .80, .90)*m, .40, (120, 44, 34)); [lay(R4(a, a+.05, .50, .86)*m, .34, (150, 136, 92)) for a in (-.14, .09)]; pipe([(xm, y0+.46*l), (xm, y0+.33*l)], .022, (24, 24, 26), .2)      # seat with belts, stick
        for sg in ((1,) if style == 'wires' else ()):
            for i in range(1, max(2, int((y1-y0)/.24))): y = y0+(y1-y0)*i/max(2, int((y1-y0)/.24)); lay(s.poly([(x0*sg, y-.02), (x1*sg, y-.02), (x1*sg, y+.02), (x0*sg, y+.02)]), .05, (96, 104, 74))
            for i in range(int(3+(x1-x0)*(y1-y0)*7)):
                w, l = r.uniform(.07, .20), r.uniform(.09, .30); x, y = r.uniform(x0+.05, x1-w), r.uniform(y0+.05, y1-l); lay(s.poly([(x*sg, y), ((x+w)*sg, y), ((x+w)*sg, y+l), (x*sg, y+l)]), r.uniform(.06, .13), [(78, 82, 84), (110, 108, 96), (52, 56, 60), (134, 104, 44)][r.integers(4)])
            for i in range(int(5+(x1-x0)*(y1-y0)*9)):
                x, y = r.uniform(x0, x1), r.uniform(y0, y1); pl = [(x*sg, y)]
                for j in range(r.integers(2, 5)):
                    if j % 2: x = r.uniform(x0, x1)
                    else: y = r.uniform(y0, y1)
                    pl.append((x*sg, y))
                pipe(pl, r.choice([.012, .012, .018, .03]), [(168, 164, 150), (150, 40, 30), (196, 150, 40), (40, 40, 44), (70, 110, 120), (120, 118, 110)][r.integers(6)], r.uniform(.02, .10))
        im = m > .5; dt = cv2.distanceTransform(im.astype(np.uint8), cv2.DIST_L2, 5)/s.pm; sh = np.zeros_like(m); d = int(.07*s.pm); sh = np.roll(1-m, (-d, -d), (0, 1))*m; o = col*s.shade(h)[..., None]*(1-.55*blur(sh, .02*s.pm))[..., None]*np.clip(.45+dt/.08, 0, 1)[..., None]
        full.over.append((s.sl, m, o)); full.panel = full.panel.copy(); full.panel[s.sl] *= 1-m; fr = np.zeros((full.h, full.w), np.float32); fr[s.sl] = cv2.dilate(m, np.ones((int(.05*s.pm),)*2, np.uint8))-m; return fr
    def flush(s):               # lays the bays over the finished coat
        for k, m, o in s.over: s.rgb[k] = s.rgb[k]*(1-m[..., None])+np.clip(o, 0, 1)*m[..., None]
        s.over = []

def shrink(rgb, a, ss):         # linear RGB + alpha at SS -> 8 bit RGBA
    a = a.astype(np.float32); f = lambda q: cv2.resize(q, (q.shape[1]//ss, q.shape[0]//ss), interpolation=cv2.INTER_AREA); A = f(a); c = srgb(f(rgb*a[..., None])/np.maximum(A, 1e-4)[..., None]); w = blur(A, .8)[..., None]; c = np.clip(c+(c-blur(c*A[..., None], .8)/np.maximum(w, .05))*.45*(A > .5)[..., None], 0, 1); return np.dstack([c*255, A*255]).round().clip(0, 255).astype(np.uint8)
def on_canvas(im, box): o = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o.paste(Image.fromarray(im, 'RGBA'), (box[0], box[1])); return o
def ground(im, d=(-13, -12), k=.50):       # soft shadow to the upper left like vanilla's
    a = np.asarray(im.getchannel('A'), np.float32)/255; m = np.float32([[1, 0, d[0]], [0, 1, d[1]]]); far = blur(cv2.warpAffine(a, m, (im.width, im.height)), 4); near = blur(cv2.warpAffine(a, np.float32([[1, 0, d[0]*.4], [0, 1, d[1]*.4]]), (im.width, im.height)), 2.2); s = np.maximum(far*k, near*k*.9)
    s[s < .035] = 0; o = Image.fromarray(np.dstack([np.full(a.shape+(3,), (8, 10, 14), np.uint8), (s*255).astype(np.uint8)]), 'RGBA'); o.alpha_composite(im); return o
