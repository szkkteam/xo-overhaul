"""All shipped pictures of one plane except the battle drawing's own shape: python common/pictures.py <plane> [part,part|all]
parts: body cons layers small; reads tmp/pass (passes.py) and tmp/clay/glyph.png (glyphs), writes <plane>/export/texture/strategy/... under the stem xo_<plane> and pivots/box to <plane>/export/info.json"""
import sys, json, importlib.util, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from paint import *
P = sys.argv[1]; WANT = sys.argv[2] if len(sys.argv) > 2 else 'all'; S = 'xo_'+P; X = R/P/'export/texture/strategy'; on = lambda n: WANT == 'all' or n in WANT.split(',')
sp = importlib.util.spec_from_file_location('scheme', R/P/'src/paint.py'); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
def save(im, rel): f = X/rel; f.parent.mkdir(parents=True, exist_ok=True); im.save(f, optimize=True)
def bbox(im, t=8): return im.getchannel('A').point(lambda v: 255 if v > t else 0).getbbox()
def small(im, size, h, v=False):         # base picture: hangar picture scaled to the same share of the tile as vanilla's
    c = im.crop(bbox(im)); c = c.rotate(90, expand=True) if v else c; f = np.asarray(c, np.float32)/255; f = np.dstack([f[..., :3]*f[..., 3:], f[..., 3]]); k = min(h/(c.width if v else c.height), (max(size)-24)/max(c.size)); n = (round(c.width*k), round(c.height*k)); f = cv2.resize(f, n, interpolation=cv2.INTER_AREA); sh = f+(f-blur(f, .9))*.7; a = np.clip(f[..., 3:], 0, 1)
    c = Image.fromarray((np.dstack([np.clip(sh[..., :3]/np.maximum(a, 1e-3), 0, 1), a])*255).astype(np.uint8), 'RGBA'); o = Image.new('RGBA', size, (0, 0, 0, 0)); o.alpha_composite(c, ((size[0]-n[0])//2, (size[1]-n[1])//2)); return o
def hangar(rgb, a, box, ss): return ground(on_canvas(shrink(rgb, a, ss), box))
def pair(im, full, tile, cons=''):
    save(im, full); [save(small(im, z, 130, v), f'ui/aircraft/building/{tile}/{S}_hangar_{t}{cons}.png') for t, z, v in (('h', (284, 142), False), ('v', (142, 284), True))]
T0 = time.time(); info = {}
def body():
    p = Paint(P); A.lines(p); A.coat(p); lab = cv2.connectedComponents(((p.panel < .3) & ~p.drop & ~p.seam & p.a).astype(np.uint8), connectivity=4)[1]; v = np.random.default_rng(4).uniform(-.55, .55, lab.max()+1); v[0] = 0; p.cells += blur(v[lab].astype(np.float32), 1); p.finish(); return p
if on('body') or on('small') or on('layers'): p = body()
if on('body'): im = hangar(p.rgb, p.a, p.b, p.ss); print('hangar box', bbox(im), 'allowed', p.b); pair(im, f'ui/aircraft/portrait/normal/{S}.png', 'normal')
if on('cons'):
    import props
    c = Paint(P, 'cons'); A.lines(c); A.primer(c); c.finish(); c.flush(); im = props.dress(hangar(c.rgb, c.a, c.b, c.ss), c, getattr(A, 'PROPS', None)); print('construction box', bbox(im)); pair(im, f'ui/aircraft/portrait/cons/{S}_constr.png', 'cons', '_cons')
if on('layers'):
    none = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for e in (1, 2): save(none, f'ui/aircraft/equipment/engine_tier{e}^{S}^default.png')          # ours keep one engine for good: it is part of the body picture
    m = np.zeros((p.h, p.w), np.float32); h = np.zeros_like(m); o = np.zeros((p.h, p.w, 3), np.float32); q = body(); q.panel[:] = 0; q.cells[:] = 0
    for pts in A.PLATES:
        for both in (True,):
            k = (q.poly(pts, both) > .5)*q.a; k = k*(~q.ism('glass', 'glow', 'dark', 'gun')); dt = cv2.distanceTransform(k.astype(np.uint8), cv2.DIST_L2, 5)/q.pm; m = np.maximum(m, k); h = np.maximum(h, np.clip(dt/.03, 0, 1)*.045*k)
            cx, cy = np.mean([a for a, _ in pts]), np.mean([b for _, b in pts]); [q.dots([(cx+(a-cx)*.84, cy+(b-cy)*.90)], .024, both, m) for a, b in pts]
    q.put(m, (62, 66, 68), 1, .10); q.mul(m*q.noise(.8, 4, 2, 90), .74); q.put(m*(q.noise(.05, 2, 2, 91) > .95), C['chip'], .3); q.put(m*(h < .03)*(q.noise(.12, 3, 1, 92) > .45), (150, 152, 148), .7, .3); q.finish(ink=.3, light=.2); sh = q.shade(h); al = blur(np.roll(m, (-int(.05*q.pm),)*2, (0, 1)), 3)*.55*q.a; a = np.maximum(m, al); rgb = q.rgb*sh[..., None]*m[..., None]/np.maximum(a, 1e-3)[..., None]
    pl = on_canvas(shrink(rgb, a, q.ss), q.b); [save(pl, f'ui/aircraft/equipment/armor_tier1^{S}^engine_tier{e}.png') for e in (1, 2)]
    a = np.zeros_like(m); h = np.zeros_like(m); col = np.zeros((p.h, p.w, 3), np.float32)
    for x, y0, y1, r in A.TANKS:
        for sg in ((1, -1) if x else (1,)):
            t = (p.Y-y0)/(y1-y0); prof = r*np.sqrt(np.clip(1-np.clip((.26-t)/.26, 0, 1)**2.0, 0, 1))*np.sqrt(np.clip(1-np.clip((t-.62)/.38, 0, 1)**2.2, 0, 1))*(t > 0)*(t < 1); d = abs(p.X-sg*x); k = (d < prof); h = np.maximum(h, np.sqrt(np.clip(prof**2-d**2, 0, None))*k); a = np.maximum(a, k); c0 = np.where((t < .15)[..., None], lin(A.TANK_COAT[1]), lin(A.TANK_COAT[0])); col = np.where(k[..., None], c0, col)
            for tt in (.15, .34, .66, .86): col *= 1-.6*(k*(abs(t-tt)*(y1-y0) < .010))[..., None]
            col = np.where((k*p.poly([(sg*x-.07, y0+.45*(y1-y0)), (sg*x+.07, y0+.45*(y1-y0)), (sg*x+.07, y0+.50*(y1-y0)), (sg*x-.07, y0+.50*(y1-y0))]) > .5)[..., None], lin(C['metal']), col); tx = p.text('FUEL', sg*x, y0+.72*(y1-y0), .13)*k; col += (lin(C['ink'])-col)*tx[..., None]*.8
            for yy in (.36, .60): st = p.poly([(sg*x-r-.13, y0+yy*(y1-y0)), (sg*x+r+.13, y0+yy*(y1-y0)), (sg*x+r+.13, y0+yy*(y1-y0)+.09), (sg*x-r-.13, y0+yy*(y1-y0)+.09)]); s2 = st*(1-k); a = np.maximum(a, s2); h = np.maximum(h, s2*.04); col = np.where((s2 > .5)[..., None], lin(C['dark']), col)
    col *= (.72+.5*p.noise(.6, 4, 3, 60))[..., None]; hh = h; gx = cv2.Sobel(blur(hh*p.pm, 1), cv2.CV_32F, 1, 0, ksize=3)/8; gy = cv2.Sobel(blur(hh*p.pm, 1), cv2.CV_32F, 0, 1, ksize=3)/8; n = 1/np.sqrt(gx**2+gy**2+1); d = np.clip((-gx*L[0]-gy*L[1]+L[2])*n, 0, 1); hv = np.array([.3, .3, 1.35]); hv = hv/np.linalg.norm(hv); sp_ = np.clip((-gx*hv[0]-gy*hv[1]+hv[2])*n, 0, 1)**26
    rgb = col*(.36+.72*d)[..., None]+(sp_*.13)[..., None]; e = np.clip(blur(a, 1)-cv2.erode(a, np.ones((5, 5))), 0, 1); rgb *= (1-.6*e)[..., None]; sh = blur(np.roll(a, (-int(.13*p.pm), -int(.13*p.pm)), (0, 1)), 7)*.55*p.a; al = np.maximum(a, sh); save(on_canvas(shrink(rgb*a[..., None]/np.maximum(al, 1e-3)[..., None], al, p.ss), p.b), f'ui/aircraft/equipment/fuel_tanks^{S}^default.png')
if on('small'):
    g = Image.open(R/P/'tmp/clay/glyph.png').convert('RGBA'); g = g.crop(bbox(g)); save(g.resize((512, round(512*g.height/g.width)), Image.LANCZOS), f'aircombat/actor/xenonaut/{S}.png')
    # fight card: line drawing nose up, filled green from below as far as the plane is whole
    ln = np.maximum.reduce([p.panel*.55, (p.drop | p.seam)*1., p.rim*1.2, np.clip(p.convex*1.4, 0, 1)*.6]); ln[p.ism('mark', 'mark2')] *= .3; gl = p.ism('glass')*1.; ys, xs = np.where(p.a); y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1; k = 172/max(y1-y0, x1-x0)
    f = lambda a: cv2.resize(np.rot90(a[y0:y1, x0:x1].astype(np.float32)), (round((y1-y0)*k), round((x1-x0)*k)), interpolation=cv2.INTER_AREA); a, li, gl = f(p.a), np.clip(f(cv2.dilate(ln.astype(np.float32), np.ones((3, 3))))*1.55, 0, 1), f(gl); hgt, wid = a.shape; oy, ox = (180-hgt)//2, (180-wid)//2
    def paint(fill, line, lamp): c = np.array(fill, np.float32)+(np.array(line, np.float32)-fill)*li[..., None]; c = c+(np.array(lamp, np.float32)-c)*(gl*.9)[..., None]; o = np.zeros((180, 180, 4), np.float32); o[oy:oy+hgt, ox:ox+wid] = np.dstack([c, a*255*(.80+.20*li)]); return o
    green, red = paint((30, 84, 66), (62, 214, 146), (82, 240, 170)), paint((112, 40, 38), (240, 112, 104), (250, 128, 118))
    for q in range(0, 101, 10): cut = oy+hgt-round(hgt*q/100); o = green.copy(); o[:cut] = red[:cut]; save(Image.fromarray(o.round().clip(0, 255).astype(np.uint8), 'RGBA'), f'ui/aircombat/aircraft/ac_combatant_{S}^{q:03}.png')
    # small icon: solid bright silhouette with darker seams, from the battle drawing
    k = min(66/g.width, 70/g.height); b = np.asarray(g.resize((round(g.width*k*4), round(g.height*k*4)), Image.LANCZOS), np.float32); v = np.clip((b[..., 1]-62)/(224-62), 0, 1); c = np.array((30, 128, 14), np.float32)+(np.array((52, 214, 28), np.float32)-(30, 128, 14))*(v[..., None]); t = Image.fromarray(np.dstack([c, b[..., 3]]).astype(np.uint8), 'RGBA').resize((round(g.width*k), round(g.height*k)), Image.LANCZOS); o = Image.new('RGBA', (72, 72), (0, 0, 0, 0)); o.alpha_composite(t, ((72-t.width)//2, (72-t.height)//2)); save(o, f'ui/aircombat/combatants/ac_combatant_{S}.png')
print('pictures', len(list(X.rglob('*.png'))), round(time.time()-T0, 1), 's')
