"""The drawn and rendered item pictures of the slices again, large and without the last reduction to icon size -> tmp/raw/item_*.png.   python art/xo_xenopedia/src/items.py [group ...]
Runs the drawing code of the slice folders on a canvas of 8 px per icon px; every file they would write goes to tmp/items (nothing in the slice folders changes)."""
import sys, traceback, types
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parents[1]; A = H.parent; T = H / 'tmp/items'; T.mkdir(parents=True, exist_ok=True); RAW = H / 'tmp/raw'; RAW.mkdir(exist_ok=True); K = 8
def kit():                                                # gunkit with a finer canvas
    s = (A / 'xo_weapons_division/src/gunkit.py').read_text(encoding='utf-8'); assert 'K, SS, PX, PY = 3, 3, 90, 30' in s; s = s.replace('K, SS, PX, PY = 3, 3, 90, 30', f'K, SS, PX, PY = {K}, 1, 90, 30')
    m = types.ModuleType('gunkit'); m.__file__ = str(A / 'xo_weapons_division/src/gunkit.py'); sys.modules['gunkit'] = m; exec(compile(s, m.__file__, 'exec'), m.__dict__)
    def save(g, name, halo=True): g.im.crop((*g.xy(0, 0), *g.xy(g.w, g.h))).save(RAW / f'item_{name}.png'); print('  ', name, flush=True)
    m.save = save; return m
_s = Image.Image.save
def guarded(self, fp, *a, **k):                           # everything else the scripts save lands in tmp/items
    p = Path(str(fp)); p = p if H in p.resolve().parents else T / p.name; return _s(self, p, *a, **k)
Image.Image.save = guarded
for p in ('xo_weapons_division/src', 'xo_slice3_items', 'xo_slice4_items', 'xo_slice5_icons/src'): sys.path.append(str(A / p))
def g4(fn):
    G = kit(); import slice4_pictures as P; P.gunkit.RNG = np.random.default_rng(17); [m.__dict__.update(save=G.save) for m in (P, P.P3)]
    P.save_keep = lambda g, n: G.save(g, n); fn(P)
def g5(fn):
    G = kit(); import slice5_pictures as Q; Q.gunkit.RNG = np.random.default_rng(17); [m.__dict__.update(save=G.save) for m in (Q, Q.P3, Q.P, Q.P4)]; Q.save_keep5 = lambda g, n: G.save(g, n); fn(Q)
def pouch(): g4(lambda P: (P.P3.trauma(), P.P3.gasfilter()))
def slice8():
    sys.path.insert(0, str(A / 'xo_slice8_icons/src')); import pictures as P8
    for n in ('marker_artillery', 'marker_battery', 'grenade_chem', 'smoke_dense', 'whistle', 'hevy_emp'):
        n = next((x for x in P8.W if x == n or x.startswith(n)), None)
        if not n: continue
        f, size, box, at, gain = P8.W[n]; b = P8.bbox(P8.arr(n)); k = max((b[2] - b[0]) / box[0], (b[3] - b[1]) / box[1]); a, g = P8.shade(n, k, 90, .45); hard = (a[..., 3] > 230) & (g < 80); a[..., :3] = np.clip(a[..., :3] * np.where(g[..., None] > 80, 1, gain / max(1, a[..., :3][hard].mean())), 0, 255); Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA').save(RAW / f'item_{f}.png'); print('  ', f, a.shape)
def plates():
    kit(); sys.path.insert(0, str(A / 'xo_slice6_icons/src')); import workshop as W
    def crop_out(g, name, frame=None): q = g.im.crop((*g.xy(0, 0), *g.xy(g.w, g.h))); q.save(RAW / f'item_{name}.png'); print('  ', name); return q
    W.crop_out = crop_out; W.plates('hunter')
GROUPS = {'rounds': lambda: g4(lambda P: [P.rounds(k) for k in P.HEVY]), 'emp': lambda: g4(lambda P: P.emp()), 'insert': lambda: g4(lambda P: P.insert()), 'fuel': lambda: g4(lambda P: P.fuel()), 'serums4': lambda: g4(lambda P: P.serums()),
          'serums3': lambda: g4(lambda P: [P.P3.serum(k) for k in ('dense_nerves', 'thick_skin', 'night_eyes')]), 'serum5': lambda: g5(lambda Q: Q.serum()), 'reactor': lambda: g5(lambda Q: Q.reactor()), 'air': lambda: g5(lambda Q: Q.air()), 'pouch': pouch, 'plates': plates, 'slice8': slice8}
if __name__ == '__main__':
    for n in sys.argv[1:] or GROUPS:
        print(n, flush=True)
        try: GROUPS[n]()
        except Exception: traceback.print_exc(limit=-3)
