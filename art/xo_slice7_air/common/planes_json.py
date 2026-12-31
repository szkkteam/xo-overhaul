"""python common/planes_json.py -> planes.json (entries for the code, format of code.md) and pivots.json (PaperDollPivot per weapon slot), slots in the profile's order, the plane's left one first (= upper one in the hangar picture)"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R/'common'))
import glyphs
from loaded import pivot
SZ = json.load(open(R/'common/sizes.json')); PH = (.475/1.10, .416/.76, .6)      # the parent's prefab: drawing wide, long, and its scale. Hit shape = our size through its drawing, muzzles = world units through its scale
PARENT = {'contrail': (.443, .499, .5), 'awacs': (.342, .499, .5)}          # Gemini, Falcon (code.md); the others fly on the Phantom
two = lambda *q: [(s*x, y) for x, y in q for s in (1, -1)]
MUZZLE = {'corsair': two((4.05, -3.92), (5.22, -2.05)), 'lancer': two((1.62, -5.9), (2.96, -4.7))+[(0, 1.45)], 'merlin': two((1.66, -4.7), (2.84, -3.0), (4.44, -3.0))+[(0, 1.45)], 'contrail': two((1.95, -4.7))+[(0, -6.9), (0, 1.0)], 'z1': [(-2.45, -4.6), (2.45, -2.9)], 'awacs': []}
LAYER = {'corsair': two((4.05, -1.30), (5.16, -1.0)), 'lancer': two((1.50, -2.15), (2.62, -1.70))+[(-3.6, 3.35)], 'merlin': two((1.5, -2.35), (2.62, -2.0), (3.74, -1.65))+[(-5.1, 3.75)],         # middle of the 400x120 weapon picture on the plane
 'contrail': two((1.95, -2.95))+[(0, -4.8), (-3.3, -.2)], 'z1': [(-2.45, -2.1), (2.45, -1.7)], 'awacs': []}
P = {}
for n, m in MUZZLE.items():
    if n == 'corsair': u, mid = .475/11.56, 0.0
    else: s = glyphs.U(glyphs.PL[n]['sil']); b = s.bounds; u, mid = glyphs.PL[n]['u'], -(b[1]+b[3])/2
    w, l, sc = PARENT.get(n, PH); P[f'ac_combatant_xo_{n}'] = {'sprite': f'aircombat/actor/xenonaut/xo_{n}.png', 'width': SZ[n][0], 'collider': [round(SZ[n][0]/w, 2), round(SZ[n][1]/l, 2)], 'hardpoints': [[round(-x*u/sc, 3)+0., round(-(y-mid)*u/sc, 3)] for x, y in m]}
line = lambda k, v: f'    "{k}": {{"sprite": "{v["sprite"]}", "width": {v["width"]}, "collider": {json.dumps(v["collider"])}, "hardpoints": {json.dumps(v["hardpoints"])}}}'
txt = '{\n  "version": 1,\n  "planes": {\n'+',\n'.join(line(k, v) for k, v in P.items())+'\n  }\n}'; json.loads(txt); (R/'planes.json').write_text(txt+'\n', 'utf-8')
json.dump({n: [pivot(n, *q) for q in v] for n, v in LAYER.items()}, open(R/'pivots.json', 'w'), indent=1); print(txt); print(open(R/'pivots.json').read())
