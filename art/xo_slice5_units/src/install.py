"""Copy the finished textures and pictures into a mod (only after the coordinator's go): python art/xo_slice5_units/src/install.py mods/_xo_next"""
import shutil, sys
from pathlib import Path
A = Path(__file__).resolve().parents[1]; T = Path(sys.argv[1])/'texture'; B = T/'groundcombat/actor/combatant'
D = {'xo_psion_master': 'psyon/xo_psion_master', 'xo_andronx': 'andron/xo_andronx', 'xo_scuttler': 'servitor/xo_scuttler', 'xo_brood_mother': 'reaper/xo_brood_mother', 'xo_broodling': 'biter/xo_broodling', 'xo_droid': 'mechanical/xo_droid'}
def put(s, d): d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(s, d); print(d.as_posix())
for p in sorted((A/'textures').glob('*.png')): put(p, B/next(v for k, v in D.items() if p.name.startswith(k+'_'))/p.name)
for p in sorted((A/'pictures').glob('*.png')): put(p, T/('strategy/ui/portraits/character' if p.name.endswith('^head.png') else 'strategy/ui/paperdoll/armour' if p.name.endswith('^armour.png') else 'groundcombat/ui/item/corpse')/p.name)
