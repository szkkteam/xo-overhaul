"""Every hangar layer the game can ask for: planes x equipment (PaperDollSpriteMerger skips a missing one without a word).
python coverage.py -> missing layers; plane key = file name of the plane's Portrait, engine key = ids of the engine (ContributeToPaperDollKey)."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R / 'tools')); import xo_air as A, xo_crews; xo_crews.use('_xo_next')
M, V = R / 'mods/_xo_next', R / 'reference/vanilla'; T, P = 'template/strategy/item/aircraft_equipment', 'template/strategy/aircraft/profiles/xenonaut'
have = {p.stem for p in (M / 'texture/strategy/ui/aircraft/equipment').glob('*.png')}
have |= {l.strip().rsplit('/', 1)[1][:-4] for l in (R / 'art/xo_slice7_air/common/tmp/van_layers.txt').read_text().split('\n') if l.strip()}
draw, key = {}, {}
for n in sorted({p.stem for b in (V, M) for p in (b / T).glob('*.json')}):
    if 'ufo_' in n or 'alien' in n: continue
    e = A.equipment(n); meta, i = str(e.get('AircraftEquipmentMeta', {}).get('$content')), e.get('AircraftEquipmentID', {}).get('$content')
    if 'ContributeLayerToPaperDoll' in meta: draw.setdefault(i, []).append(n)
    if 'ContributeToPaperDollKey' in meta: key.setdefault(i, []).append(n)
print('layer items', draw); print('key items', key)
planes = {}
for n in sorted({p.stem for b in (V, M) for p in (b / P).glob('*.json')}):
    por = xo_crews.template(f'strategy/aircraft/profiles/xenonaut/{n}.json').get('Portrait', {}).get('$content', '')
    if por and 'dropship' not in n: planes.setdefault(Path(por).stem, []).append(n)
print('planes', planes)
for pl in planes:
    miss = [f'{i}^{pl}^{k}' for i in draw for k in (key or ['default']) if not {f'{i}^{pl}^{k}', f'{i}^{pl}^default', f'{i}^default^default', f'{i}^default^{k}'} & have]
    print(f'{pl:20}', 'complete' if not miss else 'missing ' + ' '.join(miss))
