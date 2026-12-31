"""The field officers: vanilla officer armour, near-black plates with a light edge, and one sign in the lance's violet on all three
(shoulders, chest bar, helmet crest, thigh band). python paint.py -> textures/<species>/... . Bands go by height and by the distance
from the body's own axis, so they do not care which way the baked pose faces."""
import sys, shutil
from pathlib import Path
sys.dont_write_bytecode = True
ME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ME.parent/'xo_slice6_units/src'))
import lib as L
from lib import *
L.GEO = ME/'tmp/geo'

PLATE = C(30, 29, 38); EDGE = C(132, 128, 158); TOP = C(64, 62, 80); VIOLET = C(168, 78, 255); CORE = C(222, 186, 255); DARK = C(12, 11, 16)

def maps(kind, pick):
    """raster of the picked renderers' faces -> pos, nrm, cov; part = renderer number per texel"""
    v, n, t, F, g = [], [], [], {}, None
    for line in open(L.GEO/f'{kind}_none.obj'):
        s = line.split()
        if not s: continue
        if s[0] == 'v': v.append(s[1:4])
        elif s[0] == 'vt': t.append(s[1:3])
        elif s[0] == 'vn': n.append(s[1:4])
        elif s[0] == 'g': g = s[1]
        elif s[0] == 'f' and g in pick: F.setdefault(g, []).append([int(c.split('/')[0])-1 for c in s[1:4]])
    v, t, n = (np.array(a, np.float32) for a in (v, t, n))
    pos = np.zeros((N, N, 3), np.float32); nrm = np.zeros((N, N, 3), np.float32); cov = np.zeros((N, N), bool); part = np.full((N, N), -1, np.int8)
    body = v[np.unique(np.concatenate([np.array(f).ravel() for f in F.values()]))]
    axis = np.array([np.median(body[:, 0]), np.median(body[:, 2])])
    for k, name in enumerate(pick):
        if name not in F: continue
        p, q, c = L.raster((v, t, n, np.array(F[name])))
        pos[c] = p[c]; nrm[c] = q[c]; cov[c] = True; part[c] = k
    from scipy.ndimage import distance_transform_edt as edt
    d, i = edt(~cov, return_indices=True); near = d < 6
    pos = np.where(near[..., None], pos[i[0], i[1]], 0); nrm = np.where(near[..., None], nrm[i[0], i[1]], 0); part = np.where(near, part[i[0], i[1]], -1)
    return (pos, nrm, near), part, axis

def band_(s, lo, hi): return band(s.y, lo, hi, .003)

def finish(s, armour, violet):
    """armour: what becomes near-black; violet: the sign (both masks over the texture)"""
    a = np.clip(armour, 0, 1); v = np.clip(violet, 0, 1)*a
    s.plate(PLATE, a, .7)
    s.paint(TOP*np.clip(s.rel, .7, 1.3)[..., None], a*s.up*.85)                       # what the camera sees from above stays apart from dark ground
    s.paint(EDGE*np.clip(s.rel, .8, 1.3)[..., None], np.clip(s.edge*1.5, 0, 1)*a)
    s.paint(DARK, s.groove*a*.7)
    s.plate(VIOLET, v, .35)
    s.paint(CORE, np.clip(s.edge*1.6, 0, 1)*v)

def rim(mask, width=7):
    """a bright line along the inside of a band, a black one outside it: the band reads on black and on snow"""
    from scipy.ndimage import binary_erosion, binary_dilation
    m = mask > .5
    return (m & ~binary_erosion(m, iterations=width)).astype(np.float32), (binary_dilation(m, iterations=width) & ~m).astype(np.float32)

def sign(s, a, v):
    finish(s, a, v)
    inner, outer = rim(v*a, 5)
    s.paint(CORE, inner*.8*a); s.paint(DARK, outer*a)

def save(s, species, name):
    d = ME/'textures'/species; d.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.dstack([np.clip(s.out, 0, 255).astype(np.uint8), s.alpha]), 'RGBA').save(d/f'{name}.png'); print(species, name)

def psyon():
    pick = ['PsyonArmor', 'PsyonBackArmor', 'PsyonHelmet', 'PsyonLegsArmor', 'PsyonThighArmor', 'PysonArmsArmor']
    m, part, axis = maps('psyon', pick)
    s = L.Sheet('psyon_large_mediumarmour_purple', m)
    r = np.hypot(s.x-axis[0], s.z-axis[1])
    # only the purple and grey plates; head and hands on the same picture stay (they are not in these meshes)
    a = m[2].astype(np.float32)
    helmet = part == 2
    v = (band_(s, .86, 1.04)*(r > .085)*~helmet                       # shoulders
         + band_(s, .755, .80)*~helmet                                # chest bar
         + band_(s, .42, .50)*(part == 4)                             # thighs
         + helmet*smooth(1.19, 1.205, s.y)                            # crest
         + (part == 5)*band_(s, .69, .72))                            # forearms
    sign(s, a, v)
    save(s, 'psyon', 'xo_field_officer_clr')

def sebillian():
    pick = ['chest_armour_mesh', 'foot_armour_mesh', 'shoulderpad_l_mesh', 'shoulderpad_r_mesh', 'shoulderpad_under_l_mesh', 'shoulderpad_under_r_mesh', 'upperleg_armour_mesh']
    m, part, axis = maps('sebillian', pick)
    s = L.Sheet('alb_armour', m)
    pads = (part == 2) | (part == 3)
    v = (pads*smooth(1.09, 1.11, s.y) + band_(s, 1.02, 1.085)*(part == 0) + band_(s, .57, .66)*(part == 6))
    sign(s, m[2].astype(np.float32), v)
    save(s, 'sebillian', 'xo_field_officer_clr')
    m, part, axis = maps('sebillian', ['helmet_novisor_mesh'])
    s = L.Sheet('alb_helmet', m)
    sign(s, m[2].astype(np.float32), smooth(1.355, 1.37, s.y))
    save(s, 'sebillian', 'xo_field_officer_helmet_clr')

def wraith():
    pick = ['wraith_light_chestOnly', 'wraith_light_helmet', 'wraith_light_lower_legs']
    m, part, axis = maps('wraith', pick)
    s = L.Sheet('wraith_light_mat', m)
    r = np.hypot(s.x-axis[0], s.z-axis[1])
    chest = part == 0; helmet = part == 1
    v = (chest*(band_(s, .99, 1.15)*(r > .11) + band_(s, .86, .915)*(r < .2) + band_(s, .40, .49))
         + helmet*smooth(1.245, 1.26, s.y) + (part == 2)*band_(s, .23, .28))
    sign(s, m[2].astype(np.float32), v)
    save(s, 'wraith', 'xo_field_officer_clr')

if __name__ == '__main__':
    for f in (sys.argv[1:] or ['psyon', 'sebillian', 'wraith']): globals()[f]()
