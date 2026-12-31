"""Pictures for the final sheet, light from the camera's side as in the Unity check.  sh src/bl.sh final_shots.py [size] -> tmp/final/*.png ; then python src/final_sheet.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage
from stage import *
a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; S = int(a[0]) if a else 900; OUT = os.path.join(ROOT, 'tmp/final'); os.makedirs(OUT, exist_ok=True); sc, o, cam = setup(samples=48, ground=(.30, .29, .27))
def shot(n, yaw, pitch, at, ortho=None, dist=6.5, lens=50, res=(1.6, 1)):
    look(cam, yaw, pitch, at, ortho, dist, lens)
    for q, dz in (('key', -4), ('second', -98)): bpy.data.objects[q].rotation_euler.z = math.radians(yaw+dz)
    sc.render.resolution_x, sc.render.resolution_y = int(S*res[0]), int(S*res[1]); sc.render.filepath = os.path.join(OUT, n+'.png'); bpy.ops.render.render(write_still=True)
crew = lambda: [man('sit', s[:3], s[3]) for s in SEATS]+[man('sit', (0, -.86*K, -.207), 0)]
gone = lambda x: [bpy.data.objects.remove(i) for i in x]
shot('q', 38, 18, (0, -.05, .56), dist=6.5); shot('gun', 44, 22, (.02, -.10, 1.20), dist=3.3)
shot('front', 0, 4, (0, 0, .78), 2.75, res=(1, .9)); shot('back', 180, 4, (0, 0, .78), 2.75, res=(1, .9)); shot('side', 90, 4, (0, 0, .74), 4.25, res=(1.6, .75))
grid(); x = [man('idle', (2, -1, 0), -30), man('idle', (2, 1, 0), 20), mars((-2, -1, 0))]; shot('game', 35, 48, (0, 0, .4), 6.4, res=(1.35, 1)); gone(x)
x = [man('aim', (1.55, -.9, 0), -10), man('idle', (1.75, .5, 0), 60), mars((-1.62, -1.75, 0), 12)]; shot('beside', 24, 12, (0, -.1, .55), dist=7.6, res=(1.6, .9)); gone(x)
openup(o); x = [man('idle', (1.45, 2.5, 0), 200), man('runL2', (-.1, 3.4, 0), 180), man('stR1', (.1, 2.1, .06), 180)]+[man('sit', s[:3], s[3]) for s in SEATS[:4]]; shot('open', 148, 28, (0, .85, .42), dist=8.2); gone(x)
x = crew(); shot('inside', 173, 13, (0, .9, .58), dist=3.7, lens=42)
for n in ('turret', 'mount', 'main_gun', 'mg', 'rear_hatch'): o[n].hide_render = True
for n in ('hull', 'inside', 'side_door'):
    y = o[n]; bm = new(); bm.from_mesh(y.data); bm.transform(y.matrix_world); bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, 1.30*K), plane_no=(0, 0, 1), clear_outer=True); me = bpy.data.meshes.new('c'); bm.to_mesh(me); [me.materials.append(m) for m in y.data.materials]; y.hide_render = True; z = bpy.data.objects.new('cut', me); sc.collection.objects.link(z)
shot('cut', 62, 56, (0, 0, .5), 4.9); print('FINAL SHOTS DONE')
