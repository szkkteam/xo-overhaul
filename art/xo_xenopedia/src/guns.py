"""The guns of the weapon pages as they were drawn, before the reduction to the icon (3 px per icon px, a rifle is about 1500 wide) -> tmp/raw/gun_<name>.png.
  python art/xo_xenopedia/src/guns.py [part of a name ...]      runs the drawing code of the slice folders; whatever it saves itself goes to tmp/items"""
import sys, zlib, traceback
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parents[1]; A = H.parent; T = H / 'tmp/items'; T.mkdir(parents=True, exist_ok=True); RAW = H / 'tmp/raw'; SHOW = {1: ('rifle', 'smg', 'shotgun'), 2: ('sniper', 'heavy', 'rifle'), 3: ('rifle', 'minigun', 'cannon'), 4: ('heavy', 'sniper', 'rifle')}
OLD = {k: SHOW[k] for k in SHOW} | {3: ('rifle', 'sniper', 'heavy')}      # gauss, laser and plasma have five classes
PAGES = {**{f'xo_{f}_tech{s}': [f'xo_{f}_{c}_mk{m}' for c in SHOW[m]] for f in ('division', 'mag', 'pulse', 'rail', 'sonic', 'antimatter') for m, s in ((1, ''), (2, '_advanced'), (3, '_ultimate'), (4, '_ancient')) if m < 4 or f == 'antimatter'},
         **{f'xo_{f}_tech_ultimate': [f'xo_{f}_{c}_mk3' for c in OLD[3]] for f in ('gauss', 'laser', 'plasma')}, 'xo_vehicle_gun_mag': ['xo_vehicle_cannon_mag', 'xo_vehicle_smg_mag'], 'xo_vehicle_gun_pulse': ['xo_vehicle_smg_pulse'], 'xo_ares_weapons': ['xo_vehicle_cannon_rail', 'xo_vehicle_lmg_sonic'],
         'xo_mech_guns_mag': ['xo_mech_cannon_mag', 'xo_mech_gun_mag'], 'xo_mech_guns_rail': ['xo_mech_cannon_gauss', 'xo_mech_gun_rail', 'xo_mech_cannon_rail'], 'xo_mech_guns_ion': ['xo_mech_cannon_pulse', 'xo_mech_gun_ion', 'xo_mech_cannon_ion'], 'xo_lance_study': ['alien_lance'], 'xo_singularity_weapons': ['xo_mech_gun_singularity']}
def setup():
    _s = Image.Image.save
    def guarded(self, fp, *a, **k): p = Path(str(fp)); p = p if H in p.resolve().parents else T / p.name; return _s(self, p, *a, **k)
    if Image.Image.save.__name__ != 'guarded': Image.Image.save = guarded
    for p in ('xo_weapons_division/src', 'xo_slice3_items', 'xo_slice4_items', 'xo_slice5_icons/src', 'xo_slice6_icons/src', 'xo_slice9_icons/src'):
        if str(A / p) not in sys.path: sys.path.append(str(A / p))
    import finish_icons as F
    def keep(i, raw, peer, mpeer, target=F.TARGET, frame=None):
        a = (raw if isinstance(raw, np.ndarray) else F.load(raw)).copy(); s = a[..., 3] > 250; a[..., :3] *= target / a[s][:, :3].mean() if target else 1; q = a[..., 3] > 60; ys, xs = np.where(q); Image.fromarray(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].clip(0, 255).astype(np.uint8), 'RGBA').save(RAW / f'gun_{i}.png'); print('  ', i, xs.max() - xs.min(), ys.max() - ys.min(), flush=True)
    F.finish = keep; return F
def draw(n):
    try:
        F = setup(); p = n.split('_'); F.H = A / 'xo_weapons_division'     # antimatter.py turns it to its own folder
        if n.startswith('xo_mech'):
            if p[3] == 'singularity': import drawn as D; D.one(n, D.gun)
            else: import mech_guns as M; M.job(f'{p[2]}_{p[3]}')
        elif n == 'alien_lance': import lance as L; L.one(n, L.lance, 'alien_plasma_sniper', 'laser_sniper_mask')
        elif n in ('xo_vehicle_cannon_rail', 'xo_vehicle_lmg_sonic'): import slice5_pictures as Q; Q.gunkit.RNG = np.random.default_rng(17); Q.save_keep5 = lambda g, m: F.finish(m, g.array(), '', '', target=None); (Q.cannon_rail if 'rail' in n else Q.lmg_sonic)()
        elif n.startswith('xo_vehicle'): import mag_pulse_extra as E; fn, a, b, _ = E.EXTRA[n]; E.finish(n, fn().array(), a, b, target=None)
        else:
            f, c, k = p[1], p[2], int(p[3][2:])
            if f == 'division' and k == 1: F.finish(n, F.H / f'icons/raw/{n}.png', '', '', None if c == 'rifle' else F.TARGET)
            elif f == 'division': import family_icons as Y; g = Y.base(c); getattr(Y, f'mk{k}_{c}')(g); F.finish(n, g.array(), '', '', target={2: 90, 3: 66}[k])
            elif f == 'laser': import family_icons as Y; g = Y.laser_base(c, Y.EMIT[c]); getattr(Y, f'l3_{c}')(g); F.finish(n, g.array(), '', '', target=None)
            elif f == 'gauss': import gauss_mk3 as G, gunkit; gunkit.RNG = np.random.default_rng(zlib.crc32(n.encode())); F.finish(n, getattr(G, f'g_{c}')().array(), '', '', target=None)
            elif f in ('mag', 'pulse'): import mag_pulse as M; M.build((f, c, k))
            elif f in ('rail', 'sonic'): import rail_sonic as M; M.build((f, c, k))
            else: import antimatter as M; M.build((f, c, k, n, 'ghost'))
    except Exception: print('FAILED', n); traceback.print_exc(limit=-2)
if __name__ == '__main__':
    from multiprocessing import Pool
    todo = sorted({g for v in PAGES.values() for g in v}); todo = [n for n in todo if len(sys.argv) < 2 or any(w in n for w in sys.argv[1:])]; print(len(todo))
    with Pool(3) as p: p.map(draw, todo, chunksize=1)
