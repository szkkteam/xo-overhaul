"""No stray hull triangle may stand in the cabin, the ramp opening or the side door.  sh src/bl.sh hole_check.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_apc as A
from kit import *
from mathutils.bvhtree import BVHTree
o = A.build(); dg = bpy.context.evaluated_depsgraph_get(); m = o['hull'].evaluated_get(dg).to_mesh(); t = BVHTree.FromPolygons([o['hull'].matrix_world@v.co for v in m.vertices], [list(p.vertices) for p in m.polygons]); bad = {}
def ray(n, a, b): a, b = V(a)*K, V(b)*K; h = t.ray_cast(a, (b-a).normalized(), (b-a).length)[0]; bad.setdefault(n, []).append(None if h is None else tuple(round(x/K, 2) for x in h))
Z = [.18+.04*j for j in range(30)]
for z in Z:
    for i in range(-11, 12): z < 1.17 and ray('ramp', (i*.05, 2.8, z), (i*.05, 1.8, z)); ray('cabin along', (i*.066, 1.95, z), (i*.066, -.66, z))
    for i in range(-32, 38): ray('cabin across', (-.76, i*.02, z), (.76, i*.02, z)); z < .95 and ray('bays', (-1.28, i*.02, z), (1.28, i*.02, z))
    for i in range(12): z < 1.3 and ray('side door', (2, -.68+i*.052, z), (.9, -.68+i*.052, z))
for n, r in bad.items(): h = [x for x in r if x]; print('HOLES', n, 'blocked', len(h), 'of', len(r), sorted(set(h))[::max(len(h)//12, 1)])
