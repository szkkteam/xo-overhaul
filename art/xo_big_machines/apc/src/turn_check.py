"""Does the turret touch the hull anywhere in a full turn?  sh src/bl.sh turn_check.py   (uses mastiff_rig.blend)"""
import bpy, os, math, numpy as np
from mathutils import Matrix as M, Vector as V
from mathutils.bvhtree import BVHTree
R = os.environ.get('SNAP', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); bpy.ops.wm.open_mainfile(filepath=os.path.join(R, 'mastiff_rig.blend')); me = bpy.data.objects['mastiff'].data; rig = bpy.data.objects['mastiff_rig']
g = {x.index: x.name for x in bpy.data.objects['mastiff'].vertex_groups}; vg = [g[v.groups[0].group] for v in me.vertices]; co = [v.co.copy() for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]
def part(names, m=lambda n, p: p):
    ix = [i for i, n in enumerate(vg) if n in names]; mp = {i: k for k, i in enumerate(ix)}; return BVHTree.FromPolygons([m(vg[i], co[i]) for i in ix], [[mp[i] for i in f] for f in F if vg[f[0]] in names])
T, P = (rig.data.bones[n].head_local for n in ('turret', 'mount')); base = len(part(('turret', 'mount', 'gun', 'mg')).overlap(part(('hull',)))); H = part(('hull',)); H2 = part(('rear_hatch',), lambda n, p: rig.data.bones['rear_hatch'].head_local+M.Rotation(math.radians(80), 3, 'X')@(p-rig.data.bones['rear_hatch'].head_local)); print('touching at rest (turret ring):', base)
for e in (0, 1, 2, 3, -12):
    bad, hat = {}, []
    for y in range(0, 360, 6):
        def mv(n, p):
            if n != 'turret': p = P+M.Rotation(math.radians(e), 3, 'X')@(p-P)
            return T+M.Rotation(math.radians(y), 3, 'Z')@(p-T)
        t = part(('turret', 'mount', 'gun', 'mg'), mv); o = t.overlap(H)
        if len(o) > base+12: bad[y] = len(o)
        if t.overlap(H2): hat.append(y)
    print('elevation', -e, 'hull hits', bad, '| open hatch hits at', hat)
near = part(('hull',)); ix = [f for f in F if vg[f[0]] == 'hull']; tx = [f for f in F if vg[f[0]] in ('turret', 'mount', 'gun', 'mg')]
rest = {b for a, b in part(('turret', 'mount', 'gun', 'mg')).overlap(H)}
for y in range(270, 331, 6):
    t = part(('turret', 'mount', 'gun', 'mg'), lambda n, p: T+M.Rotation(math.radians(y), 3, 'Z')@(p-T)); o = [(a, b) for a, b in t.overlap(H) if b not in rest]
    if o: c = [sum((co[i] for i in ix[b]), V())/3 for a, b in o]; q = [sum((co[i] for i in tx[a]), V())/3 for a, b in o]; print(y, len(o), 'hull at', *(tuple(round(v, 2) for v in p) for p in c[:3]), 'turret part at', *(tuple(round(v, 2) for v in p) for p in q[:3]), {vg[tx[a][0]] for a, b in o})
