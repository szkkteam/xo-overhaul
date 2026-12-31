"""Field officers: violet crown, shoulders, chest bar and greave cuffs.
Paint the armour in model space so the trim crosses UV seams. Skin stays vanilla.
python paint.py -> textures/<species>/...
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ME.parent/'xo_slice6_units/src'))
import lib as L
from lib import *
L.GEO = ME/'tmp/geo'

PLATE = C(31, 33, 45)
TOP = C(82, 88, 110)
EDGE = C(161, 172, 202)
DARK = C(13, 14, 23)
# Leave red headroom for the lit tops, where blue saturates first.
VIOLET = C(108, 48, 226)
LILAC = C(181, 149, 255)
CORE = C(206, 170, 255)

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
    for k, name in enumerate(pick):
        if name not in F: continue
        p, q, c = L.raster((v, t, n, np.array(F[name])))
        pos[c] = p[c]; nrm[c] = q[c]; cov[c] = True; part[c] = k
    from scipy.ndimage import distance_transform_edt as edt
    d, i = edt(~cov, return_indices=True); near = d < 6
    pos = np.where(near[..., None], pos[i[0], i[1]], 0); nrm = np.where(near[..., None], nrm[i[0], i[1]], 0); part = np.where(near, part[i[0], i[1]], -1)
    return (pos, nrm, near), part

def sign(s, stripes):
    """Each stripe selects a plate, bottom, optional top and lilac trim width.
    Open-ended caps have trim at the base, closed bars along their upper edge.
    """
    a = s.cov.astype(np.float32)
    violet = np.zeros_like(a)
    trim = np.zeros_like(a)
    for plate, lo, hi, width in stripes:
        if hi is None:
            stripe = smooth(lo-.003, lo+.003, s.y)
            line = 1-smooth(lo+width-.003, lo+width+.003, s.y)
        else:
            stripe = band(s.y, lo, hi, .003)
            line = smooth(hi-width-.003, hi-width+.003, s.y)
        violet = np.maximum(violet, plate*stripe)
        trim = np.maximum(trim, plate*stripe*line)

    # Lift the sloping facets seen from above. Soft shoulders to the painted
    # bevels keep them legible when the texture is reduced to battle size.
    slope = smooth(.08, .92, s.nrm[..., 1])
    bevel = np.maximum(s.edge, .65*gf(s.edge, 3))
    s.plate(mix(PLATE, TOP, slope), a, .9)
    s.paint(EDGE, a*bevel*.88)
    s.paint(DARK, a*s.groove*.78)

    # Preserve the source panel modelling through both colours. A lilac lip
    # carries the light value without whitening the entire violet panel.
    tint = mix(VIOLET, LILAC, np.maximum(.25*slope, trim))
    s.plate(tint, a*violet, .75)
    s.paint(CORE, a*violet*bevel*.78)
    s.paint(C(45, 24, 95), a*violet*s.groove*.58)

def save(s, species, name):
    d = ME/'textures'/species; d.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.dstack([np.clip(s.out, 0, 255).astype(np.uint8), s.alpha]), 'RGBA').save(d/f'{name}.png'); print(species, name)

def psyon():
    pick = ['PsyonArmor', 'PsyonBackArmor', 'PsyonHelmet', 'PsyonLegsArmor', 'PsyonThighArmor', 'PysonArmsArmor']
    m, part = maps('psyon', pick)
    s = L.Sheet('psyon_large_mediumarmour_purple', m)
    # The face and hands share this atlas but are outside the selected meshes.
    sign(s, [
        (part == 2, 1.175, None, .024),
        (part == 0, .865, None, .034),
        (part == 0, .742, .807, .021),
        ((part == 0) | (part == 3), .181, .242, .019),
    ])
    save(s, 'psyon', 'xo_field_officer_clr')

def sebillian():
    pick = ['chest_armour_mesh', 'foot_armour_mesh', 'shoulderpad_l_mesh', 'shoulderpad_r_mesh', 'shoulderpad_under_l_mesh', 'shoulderpad_under_r_mesh', 'upperleg_armour_mesh']
    m, part = maps('sebillian', pick)
    s = L.Sheet('alb_armour', m)
    chest = part == 0
    # The back is exposed between the high collar and the lower harness.
    # Split the twisted torso along its own forward axis in this rifle pose.
    rear = .63*s.x + .78*s.z < .02
    sign(s, [
        ((part == 2) | (part == 3), 1.073, None, .039),
        (chest & rear, 1.174, None, .045),
        (chest & ~rear, 1.005, 1.091, .028),
        (chest & rear, .927, .996, .023),
        (part == 1, .305, .383, .025),
    ])
    save(s, 'sebillian', 'xo_field_officer_clr')
    m, part = maps('sebillian', ['helmet_novisor_mesh'])
    s = L.Sheet('alb_helmet', m)
    sign(s, [(part == 0, 1.337, None, .029)])
    save(s, 'sebillian', 'xo_field_officer_helmet_clr')

def wraith():
    pick = ['wraith_light_chestOnly', 'wraith_light_helmet', 'wraith_light_lower_legs']
    m, part = maps('wraith', pick)
    s = L.Sheet('wraith_light_mat', m)
    sign(s, [
        (part == 1, 1.235, None, .024),
        (part == 0, .974, None, .034),
        (part == 0, .842, .913, .023),
        (part == 2, .218, .283, .021),
    ])
    save(s, 'wraith', 'xo_field_officer_clr')

if __name__ == '__main__':
    for f in (sys.argv[1:] or ['psyon', 'sebillian', 'wraith']): globals()[f]()
