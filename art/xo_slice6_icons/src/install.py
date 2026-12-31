"""Install the slice 6 pictures. Never replaces a file that a frozen slice ships: a collision is reported and skipped.
  python art/xo_slice6_icons/src/install.py mods/_xo_next [--dry]        (--list prints file -> asset path)"""
import filecmp, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; I = HERE / 'icons'; OLD = [R / f'mods/_xo_slice{k}/texture' for k in (2, 3, 4, 5)]; GI, ST = 'groundcombat/ui/item', 'strategy/ui'
def target(n):
    if n.endswith(('^armour', '^weapon')): return f'{ST}/paperdoll/armour/{n}.png'
    if n.endswith('^head'): return f'{ST}/portraits/character/{n}.png'
    if '^' in n: return f'{GI}/corpse/{n}.png'
    if n.startswith('xo_mech_cell') or n == 'alien_lance_clip': return f'{GI}/ammo/{n}.png'
    if n.startswith(('xo_mech_gun_', 'xo_mech_cannon_', 'alien_lance')): return f'{GI}/weapon/{n}.png'
    if n.endswith('_composite'): return f'{GI}/armor/{n}.png'
    if n == 'xo_vehicle_plates_item': return f'{GI}/armor/xo_vehicle_plates.png'
    return f"{ST}/engineering/{n}.png"
if __name__ == '__main__':
    if '--list' in sys.argv: [print(p.name, '->', target(p.stem)) for p in sorted(I.glob('*.png'))]; sys.exit()
    T = R / sys.argv[1] / 'texture'; dry = '--dry' in sys.argv; new = same = upd = 0; bad = []; assert T.parent.name == '_xo_next', 'only the working copy'
    for p in sorted(I.glob('*.png')):
        rel = target(p.stem); q = T / rel
        if any((o / rel).exists() for o in OLD): bad.append(rel); continue
        if q.exists() and filecmp.cmp(p, q, False): same += 1; continue
        upd += q.exists(); new += not q.exists()
        if not dry: q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q)
    print(f'new {new}, updated {upd}, same {same}, collisions {bad}')
