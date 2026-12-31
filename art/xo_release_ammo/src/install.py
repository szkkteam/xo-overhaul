"""Pictures into the mod, icon column of balance/ammo.csv, clip templates through xo_gen.build_ammo; the droid clips have no table.   python art/xo_release_ammo/src/install.py [--write]"""
import csv, io, json, re, shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R / 'tools')); import xo_gen as X
W = '--write' in sys.argv; M = R / 'mods/_xo_next'; I = R / 'art/xo_release_ammo/icons'; T = M / 'texture/groundcombat/ui/item/ammo'; ref = lambda n: f'GC-::-ui/item/ammo/{n}.png'
new = {p.stem: ref(p.stem) for p in I.glob('*.png') if '_workshop' not in p.stem}; droid = {n for n in new if '_droid_' in n}
f = R / 'balance/ammo.csv'; raw = f.read_bytes().decode('utf-8'); nl = '\r\n' if '\r\n' in raw else '\n'; L = raw.split(nl); n = 0
rows = {r['id']: r for r in csv.DictReader(io.StringIO(raw))}
for k, s in enumerate(L):
    i = s.split(',')[0]
    if i in new and i not in droid and rows[i]['icon'] != new[i]: assert s.count(rows[i]['icon']) == 1, s; L[k] = s.replace(rows[i]['icon'], new[i]); n += 1
out = nl.join(L); after = {r['id']: r for r in csv.DictReader(io.StringIO(out))}
assert all({k: v for k, v in rows[i].items() if k != 'icon'} == {k: v for k, v in after[i].items() if k != 'icon'} for i in rows) and set(new) - droid <= set(rows)
br = X.by_key(X.read_csv('branches.csv'), 'branch'); T_ = []
for i in sorted(set(new) - droid):
    if '_mech_' in i:                                     # these clips are built with their gun
        read = X.read_csv; X.read_csv = lambda n: list(after.values()) if n == 'ammo.csv' else read(n); w = next(w for w in read('weapons.csv') if w['ammo'] == i); made = {k: v for k, v in X.build_mech(w).items() if k == f'template/groundcombat/item/ammo/{i}.json'}; X.read_csv = read
    else: made = X.build_ammo(after[i], br.get(after[i]['branch']))
    assert made, i
    for rel, d in made.items():
        p = M / rel; a, b = p.read_text(encoding='utf-8').splitlines(), X.dump(d).splitlines(); diff = [(x, y) for x, y in zip(a, b) if x != y]
        if len(a) != len(b) or any('ui/item/ammo' not in y for _, y in diff): print('OTHER DIFFERENCE', rel, len(a), len(b), diff[:3]); continue
        if diff: T_.append((p, X.dump(d)))
for i in sorted(droid):
    p = M / f'template/groundcombat/item/ammo/{i}.json'; s = p.read_bytes().decode('utf-8'); t, c = re.subn(r'GC-::-ui/item/ammo/[^"]+\.png', new[i], s); assert c == 1, i
    if t != s: T_.append((p, t))
print(n, 'table rows,', len(T_), 'templates,', len(new), 'pictures', '' if W else '(dry run)')
if W:
    for i in new: shutil.copy2(I / f'{i}.png', T / f'{i}.png')
    assert f.read_bytes().decode('utf-8') == raw, 'table changed meanwhile'
    f.write_bytes(out.encode('utf-8')); [p.write_bytes(t.encode('utf-8')) for p, t in T_]
