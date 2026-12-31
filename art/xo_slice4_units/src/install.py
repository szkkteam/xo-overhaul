"""Copy the finished textures and pictures into a mod: python art/xo_slice4_units/src/install.py mods/_xo_next [praetor droid gundrone pictures]"""
import shutil, sys
from pathlib import Path
from PIL import Image
A = Path(__file__).resolve().parents[1]; M = Path(sys.argv[1]); W = sys.argv[2:] or ['praetor', 'droid', 'gundrone', 'pictures']; T = M/'texture'; B = T/'groundcombat/actor/combatant'
def put(s, d): d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(s, d); print(d.as_posix(), Image.open(d).size, Image.open(d).mode)
for u, d in (('praetor', 'brute/xo_praetor'), ('droid', 'mechanical/xo_droid'), ('gundrone', 'drone/xo_gundrone')):
    if u in W: [put(p, B/d/p.name) for p in sorted((A/'textures').glob(f'xo_{u}_*.png'))]
if 'pictures' in W:
    for p in sorted((A/'pictures').glob('*.png')):
        n = p.name; put(p, T/('groundcombat/ui/item/corpse' if '^dead^' in n or '^stunned^' in n else 'strategy/ui/portraits/character' if n.endswith('^head.png') else 'strategy/ui/paperdoll/armour' if n.endswith('^armour.png') else 'strategy/ui/engineering' if '_mk' in n else 'groundcombat/ui/item/weapon')/n)
