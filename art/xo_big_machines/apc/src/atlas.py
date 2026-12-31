"""One 2048 atlas for all parts + occlusion bake.  blender -b --factory-startup --python src/atlas.py
-> apc.blend (parts with UVs, modifiers applied), tmp/atlas.npz (triangles, UVs, material, part, piece), tmp/ao.png. The four wheels share one place."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apc as A
from kit import *
import numpy as np
N = 2048; T0 = time.time(); o = A.build(); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
for n, x in o.items():       # apply weighted normals and triangulation
    me = bpy.data.meshes.new_from_object(x.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); x.modifiers.clear(); x.data = me; me.name = n
# throw away triangles that lie completely inside other solids of the same moving part
from mathutils.bvhtree import BVHTree
def cull(group):
    vs, fs, of = [], [], []
    for n in group: off = len(vs); x = o[n]; vs += [x.matrix_world@q.co for q in x.data.vertices]; fs += [[i+off for i in p.vertices] for p in x.data.polygons]; of += [(n, p.index) for p in x.data.polygons]
    t = BVHTree.FromPolygons(vs, fs, epsilon=0); D = [V((.31, .17, .93)).normalized(), V((-.83, .29, .47)).normalized(), V((.13, -.89, .44)).normalized()]; dead = defaultdict(list)
    def buried(p):
        c = 0
        for d in D:
            q, w = p.copy(), 0
            for _ in range(60):
                h, n, i, l = t.ray_cast(q, d)
                if h is None: break
                w += 1 if n.dot(d) > 0 else -1; q = h+d*2e-5
            c += w > 0
        return c >= 2
    for f, (n, i) in zip(fs, of):
        a, b, c = (vs[k] for k in f); nn = (b-a).cross(c-a).normalized()*8e-4; ok = False
        m = min(max(int(max((b-a).length, (c-b).length, (a-c).length)/.022), 4), 60)       # a sample every 2 cm: a big plate that only peeps out somewhere must stay
        for u, v, w in (((i+.1)/(m+.3), (j+.1)/(m+.3), (m-i-j+.1)/(m+.3)) for i in range(m+1) for j in range(m+1-i)):
            if not buried(a*u+b*v+c*w+nn): ok = True; break
        if not ok: dead[n].append(i)
    for n, l in dead.items(): bm = new(); bm.from_mesh(o[n].data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in l], context='FACES'); bm.to_mesh(o[n].data); bm.free(); print('  buried', n, len(l))
from collections import defaultdict
for g in [('hull', 'inside')]+[(n,) for n in o if n not in ('hull', 'inside')]: cull(g)
print('TRIANGLES', sum(len(x.data.polygons) for x in o.values()), round(time.time()-T0), 's')
U = [n for n in o if n not in ('wheel_FR', 'wheel_RL', 'wheel_RR')]; vs, fs, own, off = [], [], [], 0
for k, n in enumerate(U):
    x = o[n]; v = np.array([x.matrix_world@q.co for q in x.data.vertices]); f = np.array([list(p.vertices) for p in x.data.polygons])+off; vs.append(v); fs.append(f); own += [k]*len(f); off += len(v)
vs, fs, own = np.concatenate(vs), np.concatenate(fs), np.array(own); me = bpy.data.meshes.new('all'); me.from_pydata(vs.tolist(), [], fs.tolist()); al = bpy.data.objects.new('all', me); sc.collection.objects.link(al)
bpy.context.view_layer.objects.active = al; al.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='OBJECT')
from uv_check import overlap
from collections import defaultdict
def getuv(): q = np.zeros(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv', q); return q.reshape(-1, 3, 2)
def islands(uv):
    par, d = list(range(len(uv))), {}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i in range(len(uv)):
        for j in range(3):
            a, b = (int(fs[i, j]), *np.round(uv[i, j], 6)), (int(fs[i, (j+1) % 3]), *np.round(uv[i, (j+1) % 3], 6)); e = (min(a, b), max(a, b))
            if e in d: par[find(i)] = find(d[e])
            else: d[e] = i
    return np.array([find(i) for i in range(len(uv))])
me.uv_layers.new(name='UVMap') if not me.uv_layers else None; todo = np.ones(len(fs), bool)
for ang in (66, 45, 25, 8, 2):       # islands that fold onto themselves are cut again at a flatter angle
    bpy.ops.object.mode_set(mode='OBJECT'); me.polygons.foreach_set('select', todo); bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode='OBJECT'); me.polygons.foreach_set('select', todo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=0, area_weight=0, scale_to_bounds=False)
    bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=.0009, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    b, c, who = overlap(getuv()); isl = islands(getuv()); hit = {isl[f] for pr, n in who.items() if n > 1 for f in pr}; todo = np.isin(isl, list(hit)); print('  unwrap', ang, 'overlap', b, 'islands', len(np.unique(isl)), 'to cut again', len(hit), round(time.time()-T0), 's')
    if not hit: break
uv = np.zeros(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2)
mat = np.concatenate([[p.material_index for p in o[n].data.polygons] for n in U]); part = own
inside = (part == U.index('inside'))|(mat == ID['inside']); under = (mat == ID['dark'])&(vs[fs][:, :, 2].max(1) < .16)       # little texture where nobody looks
k = np.where(inside, .50, np.where(under, .30, 1.0)); k = np.where((part == U.index('wheel_FL')), .9, k); k = np.where(np.isin(part, [U.index(q) for q in ('mount', 'main_gun', 'mg', 'turret')]), k*1.12, k)
isl = islands(uv)
for i in np.unique(isl): m = isl == i; uv[m] *= k[m].min()
from uv_check import overlap
start, tries = uv.copy(), []
for shape in ('CONCAVE', 'CONVEX', 'AABB'):       # the concave packer is checked, the simpler ones are the fallback
    for mar in (.0009,):
        for rm in ('ANY',):
            me.uv_layers.active.data.foreach_set('uv', start.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT')
            bpy.ops.uv.pack_islands(rotate=True, rotate_method=rm, scale=True, margin_method='FRACTION', margin=mar, shape_method=shape); bpy.ops.object.mode_set(mode='OBJECT')
            me.uv_layers.active.data.foreach_get('uv', q := np.zeros(len(me.loops)*2)); q = q.reshape(-1, 3, 2); b, c, _ = overlap(q); print('  packing', shape, mar, rm, 'overlap', b, 'covered', round(c, 3), round(time.time()-T0), 's'); tries.append((b > 60, -c, len(tries), q))
    if any(not t[0] for t in tries): break
uv = min(tries, key=lambda t: t[:3])[3]; me.uv_layers.active.data.foreach_set('uv', uv.ravel()); i = 0
area = lambda p: np.abs(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])).reshape(len(p), -1); A2 = area(uv).sum()/2; W = vs[fs]; A3 = np.linalg.norm(np.cross(W[:, 1]-W[:, 0], W[:, 2]-W[:, 0]), axis=1).sum()/2
ta = np.linalg.norm(np.cross(W[:, 1]-W[:, 0], W[:, 2]-W[:, 0]), axis=1)/2; ua = area(uv).sum(1)/2; print({(U[k], MATS[m]): (round(float(ta[(part == k)&(mat == m)].sum()), 1), round(float(ua[(part == k)&(mat == m)].sum()), 3)) for k in range(len(U)) for m in range(len(MATS)) if ua[(part == k)&(mat == m)].sum() > .008}); print('islands', len(np.unique(isl)), 'atlas used', round(float(A2), 3), 'surface', round(float(A3), 1), 'texels per unit', round(float(N*math.sqrt(A2/A3))), round(time.time()-T0), 's')
for n in U:
    m = o[n].data; c = len(m.polygons); l = m.uv_layers.new(name='UVMap') if not m.uv_layers else m.uv_layers[0]; l.data.foreach_set('uv', uv[i:i+c].ravel()); i += c
for n in ('wheel_FR', 'wheel_RL', 'wheel_RR'): o[n].data = o['wheel_FL'].data
# pieces = pieces of mesh that hang together
par = list(range(len(vs)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
key = {}; 
for a, p in enumerate(np.round(vs, 5).tolist()): 
    kk = tuple(p)
    if kk in key: par[find(a)] = find(key[kk])
    else: key[kk] = a
for f in fs: r = find(int(f[0])); par[find(int(f[1]))] = r; par[find(int(f[2]))] = find(int(f[0]))
piece = np.unique([find(int(f[0])) for f in fs], return_inverse=True)[1]
np.savez_compressed(os.path.join(A.ROOT, 'tmp/atlas.npz'), P=W.astype(np.float32), UV=uv.astype(np.float32), MAT=np.array(MATS)[mat], PART=part, names=np.array(U), PIECE=piece)
bpy.data.objects.remove(al)
for m in bpy.data.materials: m.use_nodes = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(A.ROOT, 'apc.blend'), compress=True)
if '--noao' not in sys.argv:
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; im = bpy.data.images.new('ao', N, N); w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = .45; sc.render.bake.margin = 6; sc.render.bake.use_clear = False
    for m in bpy.data.materials: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t
    TG = ['turret', 'mount', 'main_gun', 'mg']; DO = ['side_door', 'ramp', 'rear_hatch']       # moving parts throw no baked shadow on their neighbours
    for grp in (TG, DO, [n for n in U if n not in TG+DO]):
        for n in o: o[n].hide_render = not (n in grp or (grp[0] == 'hull' and n.startswith('wheel')))
        bpy.ops.object.select_all(action='DESELECT'); [o[n].select_set(True) for n in grp]; bpy.context.view_layer.objects.active = o[grp[0]]; bpy.ops.object.bake(type='AO')
    im.filepath_raw = os.path.join(A.ROOT, 'tmp/ao.png'); im.file_format = 'PNG'; im.save(); print('AO', round(time.time()-T0), 's')
print('ATLAS DONE')
