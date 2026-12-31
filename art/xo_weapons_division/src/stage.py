"""Copies finished weapon models into a Unity project (kit or scratch) under game names and writes the prefab job list.
python stage.py <unity project> <item>=<fbx stem>=<texture stem> ...     e.g. division_minigun_mk2=division_minigun_v2=division_minigun_v2_mk2
Items that start with alien_ keep their full name (alien_xo_dark_rifle), all others get the prefix human_xo_. Prints the job file path. Models are shared: the Unity model is named after the fbx stem."""
import re, sys, shutil
from pathlib import Path
A = Path(__file__).resolve().parents[1]; P = Path(sys.argv[1]); R = 'Assets/Assets/xenonauts'
jobs = []
for a in sys.argv[2:]:
    item, fbx, tex = a.split('='); al = item.startswith('alien_'); full = item if al else f'human_xo_{item}'; W = 'groundcombat/item/weapon/alien/xo_dark' if al else f"groundcombat/item/weapon/human/{item.split('_')[0]}"
    shared = re.sub(r'_v\d+$', '', fbx)
    m, t = f'{R}/model/{W}/{full if al else "human_xo_" + shared}.fbx', f'{R}/texture/{W}/{full}'
    for d in (m, t): (P / d).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(A / f'models/{fbx}.fbx', P / m)
    shutil.copyfile(A / f'textures/{tex}_d.png', P / f'{t}_basecolor.png')
    if (A / f'textures/{tex}_e.png').exists(): shutil.copyfile(A / f'textures/{tex}_e.png', P / f'{t}_emissive.png')
    jobs.append(f'{m}|{R}/prefab/groundcombat/item/weapon/{full}.prefab|{t}')
j = P / 'jobs.txt'; j.write_text('\n'.join(jobs)); print(j)
