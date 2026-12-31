"""Copy one gun version into the Unity kit under its shipping name: python gun/src/to_kit.py v2 (metallic 0 like vanilla laser/plasma maps, smoothness kept in alpha)"""
import shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
G = Path(__file__).resolve().parents[1]; K = G.parents[2]/'unity/X2ModKit/Assets/Assets/xenonauts'; R = 'groundcombat/item/weapon/alien/gundrone'; v = f'twin_gun_{sys.argv[1]}'
for d in ('model', 'texture'): (K/d/R).mkdir(parents=True, exist_ok=True)
shutil.copyfile(G/f'models/{v}.fbx', K/'model'/R/'xo_gundrone_twin.fbx'); T = lambda n: K/'texture'/R/f'xo_gundrone_twin_{n}.png'
shutil.copyfile(G/f'textures/{v}_basecolor.png', T('basecolor')); shutil.copyfile(G/f'textures/{v}_ao.png', T('ao')); shutil.copyfile(G/f'textures/{v}_emission.png', T('emissive'))
m = np.array(Image.open(G/f'textures/{v}_metallic.png').convert('RGBA')); m[..., :3] = 0; Image.fromarray(m).save(T('metallic')); print('ok', v)
