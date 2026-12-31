"""Copy the slice 8 item pictures into a mod. Only when the coordinator has opened it; never over a file of a frozen slice or of somebody else.
  python art/xo_slice8_icons/src/install.py --list
  python art/xo_slice8_icons/src/install.py mods/<mod> [--dry]"""
import filecmp, json, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; UI = 'groundcombat/ui/item'; LOG = H / 'installed.json'; ALLOWED = ('_xo_next',)
def target(n): return f"{UI}/{'ammo' if 'hevy' in n else 'weapon/vehicle' if 'vehicle' in n else 'weapon'}/{n}.png"
if __name__ == '__main__':
    F = sorted((H / 'icons').glob('*.png'))
    if '--list' in sys.argv: [print(p.name, '->', 'texture/' + target(p.stem)) for p in F]; sys.exit()
    M = R / sys.argv[1]; assert M.name in ALLOWED, f'only {ALLOWED}'; dry = '--dry' in sys.argv; old = [m for m in (R / 'mods').glob('_xo_slice*')]; mine = json.loads(LOG.read_text()) if LOG.exists() else {}; have = mine.setdefault(M.name, []); new = upd = same = 0; bad = []
    for p in F:
        rel = target(p.stem); q = M / 'texture' / rel
        if q.exists() and filecmp.cmp(p, q, False): same += 1; continue
        if any((o / 'texture' / rel).exists() for o in old) or q.exists() and rel not in have: bad.append(rel); continue
        upd += q.exists(); new += not q.exists()
        if not dry: q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q); rel in have or have.append(rel)
    dry or LOG.write_text(json.dumps(mine, indent=1)); print(f'new {new}, updated {upd}, same {same}, collisions {bad}')
