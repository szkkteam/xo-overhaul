"""size in game units: blender -b export/ursa.blend --python src/dims.py"""
import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mech
arm = bpy.data.objects['ursa']; mech.apply(arm, mech.pose(feet={'R': ((0, .16, 0), 0, 0), 'L': ((0, -.20, 0), 0, 0)}, hips=(0, 0, -.04))); arm.animation_data_clear(); mech.apply(arm, mech.pose(feet={'R': ((0, .16, 0), 0, 0), 'L': ((0, -.20, 0), 0, 0)}, hips=(0, 0, -.04)))
bpy.context.view_layer.update()
pts = [o.matrix_world @ v.co for o in arm.children if o.type == 'MESH' for v in o.data.vertices]
for i, n in enumerate(('width', 'length', 'height')):
    lo, hi = min(p[i] for p in pts)*mech.SCALE, max(p[i] for p in pts)*mech.SCALE
    print('DIM', n, round(lo, 2), round(hi, 2), round(hi-lo, 2))
print('DIM stride per cycle (units)', round(mech.SPEED*mech.WALK_T*mech.SCALE, 3), 'cycle s', mech.WALK_T, 'speed units/s', round(mech.SPEED*mech.SCALE, 3))
