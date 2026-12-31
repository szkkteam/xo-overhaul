"""Aircraft parts shared by the slice 7 planes (built on kit.py). Metres, front -Y, up Z, left = +X. both=True mirrors to the other side."""
from kit import *
Q = dict(wb=.5, wt=.52, z1=.40, z2=.66)
def pod(part, S, mat='hull', x=0, both=False, w=.03, seg=2, **k): add(part, loft([oct8(x, y, a, b, t, **{**Q, **k}) for y, a, b, t in S]), mat, w, seg, both)
def fan(x, y, z, r, both=False):
    add('body', cyl((x, y, z), (x, y+.5, z), r, n=20), 'dark', 0, 1, both); add('body', lathe([(r*.32, 0), (r*.24, r*.43), (0, r*.7)], (x, y, z), (0, -1, 0), 16), 'steel', 0, 1, both)
    for i in range(14): add('body', move(box(-.012, .012, -.05, .05, r*.27, r*1.02), M.Translation((x, y-.03, z))@M.Rotation(2*math.pi*i/14, 4, 'Y')@M.Rotation(.5, 4, 'Z')), 'steel', 0, 1, both)
def duct(x, S, depth=1.3, lip=.09, both=False, rake=0, mat='hull', **k):       # engine tunnel with an open, sharp-lipped front and a fan inside
    kw = {**dict(wb=.62, wt=.58, z1=.34, z2=.66), **k}; bm = loft([oct8(x, *s, **kw) for s in S]); y0, w, b, t = S[0]
    if rake: cut(bm, (x, y0+.02, t), (0, -1, rake))
    bev(bm, .03, 2); H = [(y0-1, w-lip, b+lip, t-lip), (y0+depth, (w-lip)*.95, b+lip*1.2, t-lip*1.2)]; bm = solid([('+', bm), ('-', loft([oct8(x, *s, **kw) for s in H]))]); zc = (b+t)/2
    for f in bm.faces: c = f.calc_center_median(); f.material_index = ID['dark' if y0+.03 < c.y < y0+depth+.05 and abs(c.x-x) < w-lip*.5 and b+lip*.5 < c.z < t-lip*.5 and abs(f.normal.y) < .99 or abs(c.y-y0-depth) < .02 else mat]
    add('body', bm, mat, 0, 1, both, True); fan(x, y0+depth*.6, zc, min(w, (t-b)/2)-lip*1.4, both)
def nozzle(x, y, z, r, both=False):
    s = r/.33; add('body', cyl((x, y-.25*s, z), (x, y+.04, z), r, r*.91, 16), 'steel', .01, 1, both); add('body', lathe([(.30*s, 0), (.33*s, .02), (.27*s, .36*s), (.235*s, .36*s), (.22*s, .05), (0, .02)], (x, y, z), (0, 1, 0), 16), 'gun', 0, 1, both)
    for i in range(8): add('body', move(box(-.045*s, .045*s, .0, .33*s, .275*s, .325*s), M.Translation((x, y, z))@M.Rotation(2*math.pi*(i+.5)/8, 4, 'Y')@M.Rotation(-.17, 4, 'X')), 'dark', .008, 1, both)
def canopy(C, bows, part='mv_canopy', n=11):      # C = [(y, half width, height, sill z)]
    def sec(y, w, h, z0): return [(w*math.cos(math.pi*i/(n-1))*(1.0+.10*math.sin(math.pi*i/(n-1))), y, z0+h*math.sin(math.pi*i/(n-1))**.9) for i in range(n)]
    add(part, loft([sec(*c) for c in C]), 'glass', 0)
    for i in bows: tube(part, [(x*1.01, y, z+.005) for x, y, z in sec(*C[i])], .036, 'dark', 6)
    tube(part, [(c[1], c[0], c[3]+.02) for c in C], .035, 'dark', 6, True)
def surf(S, hinge=.72, body='body', flap='mv_flap', mat='hull', both=True, w=.01, lead=None):      # wing panel split at the hinge line; lead = material of the leading edge
    u0 = .10 if lead else 0
    if lead: add(body, wing(S, 0, u0-.004), lead, w, 1, both)
    add(body, wing(S, u0, hinge), mat, w, 1, both)
    if flap: add(flap, wing(shrink(S, .03), hinge+.012, 1), 'hull2', w*.8, 1, both)
def shrink(S, d): f = lambda a, b: tuple(p+(q-p)*d/max(abs(b[0]-a[0]), .1) for p, q in zip(a, b)); return [f(S[0], S[1])]+S[1:-1]+[f(S[-1], S[-2])]
def finmap(root, deg):
    a = math.radians(deg); x, z = root; return lambda h, y, d: (x+h*math.sin(a)+d*math.cos(a), y, z+h*math.cos(a)-d*math.sin(a))
def fin(root, deg, S, hinge=.68, cap=True, both=True, mat='hull'):      # S = [(height, y leading, chord, thickness)]
    m = finmap(root, deg); T = [(h, y, c, t, 0) for h, y, c, t in S]; add('body', wing(T, 0, hinge, m), mat, .01, 1, both)
    add('mv_rudder', wing(T, hinge+.02, 1, m), 'hull2', .008, 1, both)
    if cap: h, y, c, t = S[-1]; add('body', loft([[m(k, a, b) for a, b in ((y-.1, -.05), (y+c, -.05), (y+c+.07, 0), (y+c, .05), (y-.1, .05), (y-.2, 0))] for k in (h-.02, h+.09)]), 'dark', .01, 1, both)
def torpedo(x, y0, z, L, r=.34, both=True, part='loads'):       # blunt warhead, collar, long body, ring tail
    add(part, lathe([(0, 0), (r*.55, .03), (r*.88, .22), (r, .50), (r, 1.5)], (x, y0, z), (0, 1, 0), 20), 'orange', 0, 1, both)
    add(part, lathe([(r*1.07, 1.5), (r*1.07, 1.66), (r*.97, 1.68), (r*.97, L*.80), (r*.66, L*.93), (r*.66, L*.95), (0, L*.95)], (x, y0, z), (0, 1, 0), 20), 'hull', 0, 1, both)
    for k in (.42, .60): add(part, lathe([(r*1.05, L*k), (r*1.05, L*k+.10)], (x, y0, z), (0, 1, 0), 20), 'dark', 0, 1, both)
    add(part, lathe([(r*1.22, L*.92), (r*1.22, L), (r*1.12, L), (r*1.12, L*.92), (r*1.22, L*.92)], (x, y0, z), (0, 1, 0), 20), 'dark', 0, 1, both)
    for i in range(4): add(part, move(box(-.018, .018, y0+L*.84, y0+L*.99, .1, r*1.2), M.Translation((x, 0, z))@M.Rotation(math.pi/4+i*math.pi/2, 4, 'Y')), 'dark', .004, 1, both)
def cannon(x, y0, z, both=True, L=3.6, s=1.0, part='loads', body=True, mat='gun'):      # y0 = muzzle; barrel, jacket, magazine pod
    add(part, cyl((x, y0+.3, z), (x, y0+L*.42, z), .07*s, n=12), mat, .004, 1, both); add(part, cyl((x, y0, z), (x, y0+.42, z), .115*s, n=8), 'dark', .015, 1, both); add(part, cyl((x, y0+L*.36, z), (x, y0+L*.62, z), .125*s, n=12), mat, .012, 1, both)
    for i in range(4): add(part, cyl((x, y0+L*.39+i*.2, z), (x, y0+L*.39+.06+i*.2, z), .148*s, n=12), 'dark', .006, 1, both)
    if body: add(part, loft([oct8(x, y, a, z-b, z+b) for y, a, b in ((y0+L*.60, .17*s, .17*s), (y0+L*.72, .27*s, .27*s), (y0+L*1.2, .28*s, .28*s), (y0+L*1.45, .15*s, .15*s))]), 'hull', .02, 2, both)
def missile(x, y0, z, both=True, part='loads', rail=True):
    add(part, lathe([(0, 0), (.05, .06), (.10, .24), (.115, .42), (.115, 2.35), (.085, 2.45), (0, 2.45)], (x, y0, z), (0, 1, 0), 14), 'steel', 0, 1, both); add(part, lathe([(.118, .60), (.118, .70)], (x, y0, z), (0, 1, 0), 14), 'orange', 0, 1, both)
    for y, h, c in ((y0+.67, .20, .24), (y0+2.10, .27, .34)):
        for i in range(4): add(part, move(loft([[(-.010, y, .09), (.010, y, .09), (.010, y+c, .09), (-.010, y+c, .09)], [(-.008, y+c*.55, .09+h), (.008, y+c*.55, .09+h), (.008, y+c, .09+h), (-.008, y+c, .09+h)]]), M.Translation((x, 0, z))@M.Rotation(math.pi/4+i*math.pi/2, 4, 'Y')), 'dark', 0, 1, both)
def turret(p, up=1, r=.42):             # point defence: flat ring, half ball, two short barrels to the front
    x, y, z = p; add('loads', cyl((x, y, z-.08*up), (x, y, z+.10*up), r*1.12, n=20), 'dark', .02); add('loads', lathe([(r, 0), (r*.96, r*.35), (r*.72, r*.72), (r*.35, r*.92), (0, r*.96)] if up > 0 else [(0, r*.96), (r*.35, r*.92), (r*.72, r*.72), (r*.96, r*.35), (r, 0)][::-1], (x, y, z+.08*up), (0, 0, up), 20), 'hull2', 0)
    for s in (-1, 1): add('loads', cyl((x+s*.13, y-.2, z+.26*up), (x+s*.13, y-1.05, z+.34*up), .045, n=8), 'gun', .004); add('loads', cyl((x+s*.13, y-1.1, z+.345*up), (x+s*.13, y-.92, z+.325*up), .07, n=8), 'dark', .006)
    add('loads', box(x-.07, x+.07, y-r*.98, y-r*.7, min(z+.30*up, z+.44*up), max(z+.30*up, z+.44*up)), 'glow', .01)
def louvres(x, y0, z, w, n=4, both=False, slope=0): [add('body', box(x-w, x+w, y0+i*.17, y0+.08+i*.17, z-.06+slope*i, z+.02+slope*i), 'dark', .006, 1, both) for i in range(n)]
def panel(x, y, z, w, l, both=False, slope=0, part='body', mat='hull2', n=(0, 0, 1)):      # raised cover; n = 1 up, -1 down
    d = -1 if n == -1 else 1; plate(part, (x, y, z), (d, 0, 0), (0, 1, slope), [(-w, -l), (w, -l), (w, l), (-w, l)], .018, mat, .008, both)
def pitot(x, y, z, L=1.7): tube('body', [(x, y, z), (x, y-L*.35, z+.02), (x, y-L, z)], .018, 'steel', 6)
class Marks:             # clay-tone markings thrown on the surface
    def __init__(s):
        from mathutils.bvhtree import BVHTree
        t = new()
        for n in PARTS:
            if n != 'loads' and 'canopy' not in n: me = bpy.data.meshes.new('x'); PARTS[n].to_mesh(me); t.from_mesh(me)
        s.tree = BVHTree.FromBMesh(t); s.T = M.Translation; s.up = M.Rotation(math.pi, 4, 'Z'); s.dn = M.Rotation(math.pi, 4, 'X')
    def put(s, bm, m, mat, d):
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .15], cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.transform(m); n = -(m.to_3x3()@V((0, 0, 1))).normalized()
        for v in bm.verts: h = s.tree.ray_cast(v.co-n*.7, n, 2.0); v.co = (h[0] if h[0] else v.co)-n*d
        bm.normal_update()
        if sum((f.normal*f.calc_area() for f in bm.faces), V()).dot(n) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        add('marks', bm, mat, 0)
    def disc(s, r0, r1, n=40):
        bm = new(); a = [bm.verts.new((*p, 0)) for p in ring(n, r1)]
        if r0 <= 0: bm.faces.new(a); return bm
        b = [bm.verts.new((*p, 0)) for p in ring(n, r0)]; [bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])) for i in range(n)]; return bm
    def quad(s, *p): bm = new(); bm.faces.new([bm.verts.new((*q, 0)) for q in p]); return bm
    def text(s, t, h, m):
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = h; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.font = bpy.data.fonts.load('C:/Windows/Fonts/STENCIL.TTF', check_existing=True); q = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(q); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(q); bm = new(); bm.from_mesh(me); s.put(bm, m, 'mark', .010)
    def roundel(s, r, m):
        s.put(s.disc(0, r), m, 'mark', .008); s.put(s.disc(r*.60, r*.86), m, 'orange', .012); s.put(s.disc(0, r*.60), m, 'mark2', .012)
        for a in (45, 135): c, e = r*.46, r*.12; s.put(s.quad((-c, -e), (c, -e), (c, e), (-c, e)), m@M.Rotation(math.radians(a), 4, 'Z'), 'mark', .016)
    def hazard(s, w, l, n, m):
        s.put(s.quad((-l/2, -w/2), (l/2, -w/2), (l/2, w/2), (-l/2, w/2)), m, 'mark', .008); k = l/n
        for i in range(n): x = -l/2+i*k; s.put(s.quad((x, -w/2), (x+k*.5, -w/2), (x+k, w/2), (x+k*.5, w/2)), m, 'mark2', .012)
    def top(s, x, y, a=0): return s.T((x, y, 0))@s.up@M.Rotation(math.radians(a), 4, 'Z')       # readable with the nose away from the reader; rays start at z .7
    def topz(s, x, y, z, a=0): return s.T((x, y, z))@s.up@M.Rotation(math.radians(a), 4, 'Z')
    def low(s, x, y, z=0): return s.T((x, y, z))@s.dn
    def side(s, x, y, z): k = 1 if x > 0 else -1; return s.T((x, y, z))@frame((0, 0, 0), (0, k, 0), (0, 0, 1))
def done(marks):
    marks(Marks()); col = bpy.context.scene.collection; return {n: finish(n, (0, 0, 0), col) for n in list(PARTS)}
