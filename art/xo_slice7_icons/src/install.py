"""Install the slice 7 weapon pictures. Never replaces a file that a frozen slice ships or that somebody else put into the working copy.
  python art/xo_slice7_icons/src/install.py mods/_xo_next [--dry] [--only layer,item,card,project,paper]        (--list prints file -> asset path)"""
import filecmp, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; I = HERE / 'icons'; OLD = [R / f'mods/_xo_slice{k}/texture' for k in range(2, 7)]; UI = 'strategy/ui'; LOG = HERE / 'installed.json'
FOLDER = {'item': 'aircraft_weapons', 'card': 'aircombat/weapons', 'project': 'engineering', 'paper': 'research'}
kind = lambda n: 'layer' if n.endswith('^default^default') else n.rsplit('_', 1)[1]
def target(n): return f'{UI}/aircraft/equipment/{n}.png' if kind(n) == 'layer' else f"{UI}/{FOLDER[kind(n)]}/{n.rsplit('_', 1)[0]}.png"
if __name__ == '__main__':
    files = sorted(I.glob('*.png'))
    if '--list' in sys.argv: [print(p.name, '->', target(p.stem)) for p in files]; sys.exit()
    T = R / sys.argv[1] / 'texture'; dry = '--dry' in sys.argv; assert T.parent.name == '_xo_next', 'only the working copy'; only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None; mine = json.loads(LOG.read_text()) if LOG.exists() else []; new = same = upd = 0; bad = []
    for p in files:
        if only and kind(p.stem) not in only: continue
        rel = target(p.stem); q = T / rel
        if q.exists() and filecmp.cmp(p, q, False): same += 1; continue
        if any((o / rel).exists() for o in OLD) or q.exists() and rel not in mine: bad.append(rel); continue
        upd += q.exists(); new += not q.exists(); dry or (q.parent.mkdir(parents=True, exist_ok=True), shutil.copy2(p, q), rel in mine or mine.append(rel))
    dry or LOG.write_text(json.dumps(sorted(mine), indent=1)); print(f'new {new}, updated {upd}, same {same}, collisions {bad}')
