"""Copy the eight singularity pictures into a mod, only when the coordinator has opened it. Never over a frozen slice's or somebody else's file.
  python art/xo_slice9_icons/src/install.py --list | mods/_xo_next [--dry]"""
import filecmp, json, shutil, sys
from sheet import KIND, H, R, I
LOG = H / 'installed.json'
if '--list' in sys.argv: [print(f'{n}.png -> texture/{t}.png') for n, (_, t) in KIND.items()]; sys.exit()
M = R / sys.argv[1]; assert M.name == '_xo_next', 'only the working copy'; dry = '--dry' in sys.argv; mine = json.loads(LOG.read_text()) if LOG.exists() else []; new = upd = same = 0; bad = []
for n, (_, t) in KIND.items():
    p = I / f'{n}.png'; rel = f'texture/{t}.png'; q = M / rel
    if q.exists() and filecmp.cmp(p, q, False): same += 1; continue
    if any((o / rel).exists() for o in (R / 'mods').glob('_xo_slice*')) or q.exists() and rel not in mine: bad.append(rel); continue
    upd += q.exists(); new += not q.exists()
    if not dry: q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q); rel in mine or mine.append(rel)
dry or LOG.write_text(json.dumps(mine, indent=1)); print(f'new {new}, updated {upd}, same {same}, collisions {bad}')
