"""Small hard-surface kit for bmesh. Blender axes: front -Y, up Z, the vehicle's left = +X. 1 unit = 1 m.
Pieces are convex solids made of a polygon and cut planes, bevelled, then collected per part. Material = slot number."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix as M
MATS = ['hull', 'hull2', 'dark', 'gun', 'tyre', 'steel', 'glass', 'lamp', 'inside', 'orange', 'red', 'brass', 'tarp', 'alien', 'glow', 'mark', 'mark2']
K = 1.0            # modelled in metres; the picture scripts scale to game units
PARTS = {}          # part -> bmesh
ID = {n: i for i, n in enumerate(MATS)}

def new(): return bmesh.new()
def fix(bm): bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def frame(o, u, v):          # matrix of a plane: local x = u, y = v, z = normal
    u = V(u).normalized(); v = V(v).normalized(); n = u.cross(v); return M(((u.x, v.x, n.x, o[0]), (u.y, v.y, n.y, o[1]), (u.z, v.z, n.z, o[2]), (0, 0, 0, 1)))
def poly(pts, h0, h1, mat=None, top=1.0, c=None):       # polygon in local xy, extruded along local z; top = scale of the end face about c
    bm = new(); c = V(c) if c else sum((V(p) for p in pts), V((0, 0)))/len(pts)
    a = [bm.verts.new((p[0], p[1], h0)) for p in pts]; b = [bm.verts.new((*(c+(V(p)-c)*top), h1)) for p in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b); n = len(pts)
    for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    if mat: bm.transform(mat)
    return fix(bm)
YZ = M(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # local (x, y, z) -> world (y, z, x)
XZ = M(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # local (x, y, z) -> world (x, z, y)
def side(pts, x0, x1): return poly(pts, x0, x1, YZ)                    # pts = (y, z)
def cross(pts, y0, y1, top=1.0, c=None): return poly(pts, y0, y1, XZ, top, c)      # pts = (x, z)
def flat(pts, z0, z1, top=1.0, c=None): return poly(pts, z0, z1, None, top, c)     # pts = (x, y)
def box(x0, x1, y0, y1, z0, z1): return flat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def ring(n, r, a0=0.0): return [(r*math.cos(a0+2*math.pi*i/n), r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]
def axis(p, d):              # matrix whose local z runs along d from p
    d = V(d).normalized(); q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); q.translation = V(p); return q
def cyl(p, q, r, r2=None, n=12, a0=None):
    p, q = V(p), V(q); a0 = math.pi/n if a0 is None else a0; r2 = r if r2 is None else r2
    return poly(ring(n, r, a0), 0, (q-p).length, axis(p, q-p), r2/r, (0, 0))
def lathe(prof, p, d, n=24):  # prof = [(radius, along)], closed outside
    bm = new(); m = axis(p, d); rows = []
    for r, h in prof: rows.append([bm.verts.new(m@V((r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), h))) for i in range(n)] if r > 1e-5 else [bm.verts.new(m@V((0, 0, h)))])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            j = (i+1) % n
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
            else: bm.faces.new((a[i], a[j], b[j], b[i]))
    return bm
def cut(bm, co, no):         # throw away what lies in front of the plane, close the hole
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=co, plane_no=V(no).normalized(), clear_outer=True, dist=1e-5)
    e = [x for x in r['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
    if e: bmesh.ops.edgeloop_fill(bm, edges=e)
    return fix(bm)
def bev(bm, w=.012, seg=1, ang=24):
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang)]
    if w > 0 and es: bmesh.ops.bevel(bm, geom=es, offset=w, offset_type='OFFSET', segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    return bm
def move(bm, m): bm.transform(m); return bm
def mirror(bm):
    b = bm.copy(); b.transform(M.Scale(-1, 4, (1, 0, 0))); bmesh.ops.reverse_faces(b, faces=b.faces); return b
def add(part, bm, mat='hull', w=.012, seg=1, both=False, keep=False):     # bevel, colour and collect; both = also on the other side
    if not keep: bev(bm, w, seg)
    for f in bm.faces: f.material_index = ID[mat] if not keep else f.material_index
    for b in ([bm, mirror(bm)] if both else [bm]):
        me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free(); t = PARTS.setdefault(part, new()); t.from_mesh(me); bpy.data.meshes.remove(me)
def plate(part, o, u, v, pts, h, mat='hull', w=.01, both=False, h0=-.02, top=1.0): add(part, poly(pts, h0, h, frame(o, u, v), top), mat, w, 1, both)
def bolts(part, pts, n, r=.016, h=.012, mat='steel', both=False, sides=6):
    n = V(n).normalized()
    for p in pts: add(part, cyl(V(p)-n*.004, V(p)+n*h, r, r*.8, sides), mat, 0, 1, both)
def line(a, b, n): a, b = V(a), V(b); return [a+(b-a)*i/(n-1) for i in range(n)]
def tube(part, pts, r, mat='steel', n=8, both=False):
    bm = new(); pts = [V(p) for p in pts]; rows = []; up = V((0, 0, 1)); prev = None
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); a = prev if prev else (up if abs(d.z) < .9 else V((1, 0, 0))); s = d.cross(a).normalized(); t = s.cross(d).normalized(); prev = t
        rows.append([bm.verts.new(p+(s*math.cos(2*math.pi*k/n)+t*math.sin(2*math.pi*k/n))*r) for k in range(n)])
    for a, b in zip(rows, rows[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k+1) % n], b[(k+1) % n], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); fix(bm); add(part, bm, mat, 0, 1, both)
def obj(name, bm, col=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o
def solid(ops):              # [('+' or '-', bmesh)] -> bmesh, exact booleans
    base = obj('b', ops[0][1])
    for s, bm in ops[1:]:
        t = obj('t', bm); m = base.modifiers.new('x', 'BOOLEAN'); m.operation = 'UNION' if s == '+' else 'DIFFERENCE'; m.solver = 'EXACT'; m.object = t
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(base.evaluated_get(dg)); base.modifiers.clear(); base.data = me; bpy.data.objects.remove(t)
    bm = new(); bm.from_mesh(base.data); bpy.data.objects.remove(base); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges); return fix(bm)
def finish(part, pivot, col):     # part -> object with its origin in the pivot
    bm = PARTS.pop(part); bm.transform(M.Translation(-V(pivot))); bm.transform(M.Scale(K, 4)); o = obj(part, bm, col); o.location = V(pivot)*K
    for n in MATS: o.data.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(32)); m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.weight = 60; t = o.modifiers.new('tri', 'TRIANGULATE'); t.keep_custom_normals = True
    return o
def loft(secs, cap=True):    # secs = [[(x, y, z)...]...] same count each, closed
    bm = new(); rows = [[bm.verts.new(p) for p in s] for s in secs]; n = len(secs[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    if cap: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    return fix(bm)
def oct8(x, y, w, zb, zt, wb=.55, wt=.5, z1=.38, z2=.62):     # eight-sided body section around x: bottom flat, two sides, top flat
    h = zt-zb; return [(x-w*wb, y, zb), (x+w*wb, y, zb), (x+w, y, zb+h*z1), (x+w, y, zb+h*z2), (x+w*wt, y, zt), (x-w*wt, y, zt), (x-w, y, zb+h*z2), (x-w, y, zb+h*z1)]
UP = [(0, .02), (.05, .30), (.18, .55), (.62, .55), (1, .06)]; LO = [(0, -.02), (.05, -.24), (.18, -.42), (.62, -.40), (1, -.06)]
def ip(tab, u):
    for (a, p), (b, q) in zip(tab, tab[1:]):
        if u <= b: return p+(q-p)*(u-a)/(b-a)
    return tab[-1][1]
def foil(u0, u1):            # faceted wing section between two chord fractions -> [(u, thickness factor)]
    us = [u0]+[u for u, _ in UP if u0 < u < u1]+[u1]; return [(u, ip(UP, u)) for u in us]+[(u, ip(LO, u)) for u in us[::-1]]
def wing(st, u0=0, u1=1, vert=None):   # st = [(x, y_leading, chord, thickness, z)...]; vert(x, y, z) -> point for fins
    f = foil(u0, u1); s = [[(x, yl+u*c, z+t*h) for u, h in f] for x, yl, c, t, z in st]
    return loft([[vert(*p) for p in q] for q in s] if vert else s)
