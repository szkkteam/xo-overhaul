"""Texel -> bind pose point for the slice 5 bodies (function taken from the slice 3 posmap)."""
from s5 import *
import numpy as np
from common import load_obj, mesh_path
src = (FOX/'posmap.py').read_text()
exec(src.split('def raster(meshes):')[0].replace('from common import *', '') + 'def raster(meshes):' + src.split('def raster(meshes):')[1].split('\nimport sys')[0].split('\nfor mat')[0])
for name, meshes in {'colossus': [('colossus_mesh', 28342)], 'exo': [('Xeno_Exosuit', 13630)]}.items():
    pos, part = raster(meshes)
    np.savez_compressed(TMP/f'pos_{name}.npz', pos=pos, part=part)
    print(name, (part > 0).mean())
N = 1024      # the jetpack's own texture
pos, part = raster([('jetpack_lp', None)])
np.savez_compressed(TMP/'pos_pack.npz', pos=pos, part=part)
print('pack', (part > 0).mean())
