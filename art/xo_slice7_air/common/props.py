"""Workshop things round a plane under construction: work stands, trolley, crates, tool chest, tow bar, cables. Painted by height, own designs."""
from paint import *
def dress(im, p, want=None):
    ss = p.ss; Hh, Ww = p.h, p.w; h = np.zeros((Hh, Ww), np.float32); col = np.zeros((Hh, Ww, 3), np.float32); a = np.zeros((Hh, Ww), np.float32); r = np.random.default_rng(12); u = p.pm; Y, X = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
    taken = np.asarray(im.crop(p.b).resize((Ww, Hh)).getchannel('A'), np.float32)/255
    def rect(cx, cy, w, l, rot, height, c, ox=0, oy=0, bevel=.02, force=False):       # canvas centre in pixels, metres, degrees
        g = np.hypot(w/2+abs(ox), l/2+abs(oy))*u+4; mx, my = (cx-p.b[0])*ss, (cy-p.b[1])*ss; K = (slice(int(max(0, my-g)), int(max(0, my+g))), slice(int(max(0, mx-g)), int(max(0, mx+g))))
        t = np.radians(rot); dx, dy = (X[K]-mx)/u, (Y[K]-my)/u; q, v = dx*np.cos(t)+dy*np.sin(t)-ox, -dx*np.sin(t)+dy*np.cos(t)-oy; d = np.minimum(w/2-abs(q), l/2-abs(v)); k = d > 0; hh = height*np.clip(d/bevel, 0, 1)*k; up = k & ((hh+.001 >= h[K]) | force); h[K][up] = hh[up]; col[K][up] = lin(c); a[K][k] = 1; return q, v, k, K
    def stand(cx, cy, l, rot):          # steel work platform with a grating, rails and steps
        rect(cx, cy, l, .74, rot, .30, (178, 152, 40)); q, v, k, K = rect(cx, cy, l-.14, .60, rot, .305, (92, 97, 90)); g = k & ~(((q/.085) % 1 < .35) | ((v/.15) % 1 < .16)); col[K][g] = lin((34, 38, 36)); h[K][g] -= .05
        for s in (1, -1): rect(cx, cy, l, .045, rot, .42, (210, 178, 48), 0, s*.36)
        for i in range(4): rect(cx, cy, .055, .66, rot, .24-.05*i, (196, 168, 46), l/2+.06+.13*i, 0)
        q, v, k, K = rect(cx, cy, .16, .60, rot, .31, C['yellow'], -l/2+.12, 0); col[K][k & (((q+v)/.13) % 1 < .5)] = lin(C['black'])
    def crate(cx, cy, w, l, rot, c=(98, 80, 50)):
        rect(cx, cy, w, l, rot, .34, c); rect(cx, cy, w-.10, l-.10, rot, .12, tuple(int(x*.45) for x in c), force=True); [rect(cx, cy, w-.02, .06, rot, .35, tuple(int(x*1.2) for x in c), 0, (l/2-.05)*s) for s in (1, -1)]; [rect(cx, cy, .06, l-.02, rot, .35, tuple(int(x*1.2) for x in c), (w/2-.05)*s, 0) for s in (1, -1)]
        for i in range(9): rect(cx, cy, r.uniform(.12, .30), r.uniform(.08, .22), rot, r.uniform(.18, .26), [(128, 130, 126), (76, 80, 84), (156, 62, 34), (168, 126, 50)][i % 4], r.uniform(-w/3.4, w/3.4), r.uniform(-l/3.2, l/3.2))
    def chest(cx, cy, rot, c=(146, 44, 32)):
        rect(cx, cy, .95, .52, rot, .40, c); rect(cx, cy, .80, .38, rot, .41, (62, 64, 66)); [rect(cx, cy, .30, .035, rot, .44, (186, 188, 184), -.18+.02*i, -.12+.075*i) for i in range(4)]; rect(cx, cy, .2, .16, rot, .45, C['orange'], .24, 0); [rect(cx, cy, .10, .07, rot, .2, (26, 26, 28), sx*.42, sy*.29) for sx in (1, -1) for sy in (1, -1)]
    def engine(cx, cy, rot):            # spare fan engine on its cradle
        rect(cx, cy, 2.1, .78, rot, .12, (92, 100, 62)); rect(cx, cy, 1.96, .62, rot, .10, (34, 36, 36)); t = np.radians(rot); dx, dy = (X-(cx-p.b[0])*ss)/u, (Y-(cy-p.b[1])*ss)/u; q, v = dx*np.cos(t)+dy*np.sin(t), -dx*np.sin(t)+dy*np.cos(t)
        rad = np.interp(q, [-.95, -.88, -.50, -.45, -.1, .35, .42, .80, .86], [.20, .24, .26, .32, .33, .27, .30, .31, .26]); k = (abs(v) < rad) & (abs(q) < .9); h[k] = .15+np.sqrt(np.clip(rad**2-v**2, 0, None))[k]; col[k] = lin((132, 134, 134)); a[k] = 1
        for q0, q1, c in ((-.95, -.74, (112, 74, 48)), (-.74, -.52, (74, 82, 112)), (-.12, .02, (52, 56, 60)), (.40, .84, (92, 98, 104)), (.18, .22, (30, 30, 32))): col[k & (q > q0) & (q < q1)] = lin(c)
        g = k & ((q/.10) % 1 < .12); col[g] *= .35
        for i in range(5): z = -.42+.17*i; g = k & (abs(q-z-.05*np.sin(v*18)) < .016) & (v > -.25); col[g] = lin((176, 150, 60)); h[g] += .02
    def cable(pts, c=(24, 24, 26), w=.035):
        q = [((x-p.b[0])*ss, (y-p.b[1])*ss) for x, y in pts]; n = 40; P0 = []
        for i in range(len(q)-1):
            a0, b0, c0, d0 = q[max(i-1, 0)], q[i], q[i+1], q[min(i+2, len(q)-1)]
            for j in range(n): t = j/n; P0.append(tuple(.5*(2*b0[m]+(c0[m]-a0[m])*t+(2*a0[m]-5*b0[m]+4*c0[m]-d0[m])*t*t+(3*b0[m]-a0[m]-3*c0[m]+d0[m])*t**3) for m in (0, 1)))
        i = Image.new('L', (Ww, Hh), 0); ImageDraw.Draw(i).line(P0+[q[-1]], fill=255, width=int(w*u), joint='curve'); k = (np.asarray(i) > 128) & (a < .5); a[k] = 1; col[k] = lin(c); h[k] = .04
    T = dict(stand=stand, crate=crate, chest=chest, engine=engine, cable=cable)
    for n, *v in (want or []): T[n](*v)
    s = p.shade(h); rgb = col*s[..., None]*(.80+.35*p.noise(.5, 4, 1, 15))[..., None]; e = np.clip(a-cv2.erode(a, np.ones((5, 5))), 0, 1); rgb *= (1-.55*blur(e, .8))[..., None]; o = ground(on_canvas(shrink(rgb, a, ss), p.b), (-7, -6), .55); m = Image.new('L', (W, H), 0); m.paste(255, p.b); clear = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o = Image.composite(o, clear, m); o.alpha_composite(im); return o
