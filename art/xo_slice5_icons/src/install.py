"""Install the slice 5 pictures. Never replaces a file that another slice already ships: a collision is reported and skipped.

  python art/xo_slice5_icons/src/install.py mods/_xo_next [--dry]
"""
import filecmp, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; I = HERE / 'icons'; OLD = [R / f'mods/{m}/texture' for m in ('_xo_slice2', '_xo_slice3', '_xo_slice4')]
def target(n):
    if n.startswith('xo_vehicle'): return 'groundcombat/ui/item/weapon/vehicle'
    if '_clip' in n or 'antimatter_cell' in n: return 'groundcombat/ui/item/ammo'
    if n.startswith(('xo_antimatter', 'xo_plasma', 'alien_dark', 'xo_droid_lmg')) or n == 'xo_mind_shield_mk2': return 'groundcombat/ui/item/weapon'
    if n.endswith('^armour'): return 'strategy/ui/paperdoll/armour'
    if n.startswith('mechanical^'): return 'groundcombat/ui/item/corpse'
    if n == 'xo_reactor_plasma': return 'strategy/ui/aircraft_weapons'
    if n in ('xo_missile_tier4', 'xo_torpedo_tier4'): return 'strategy/ui/aircombat/weapons'
    return 'strategy/ui/engineering'
RETIRED = {'xo_air_missile_tier4', 'xo_air_torpedo_tier4'}      # drawn again in art/xo_slice7_air/common/tier4.py, which installs them itself
if __name__ == '__main__':
    T = R / sys.argv[1] / 'texture'; dry = '--dry' in sys.argv; new = same = upd = 0; bad = []
    assert T.parent.name == '_xo_next', 'only the working copy'
    for p in sorted(I.glob('*.png')):
        if p.stem in RETIRED: continue
        rel = f'{target(p.stem)}/{p.name}'; q = T / rel
        if any((o / rel).exists() for o in OLD): bad.append(rel); continue
        if q.exists() and filecmp.cmp(p, q, False): same += 1; continue
        upd += q.exists(); new += not q.exists()
        if not dry: q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q)
    print(f'new {new}, updated {upd}, same {same}, collisions {bad}')
