"""Hunter, Scimitar, Siege on the vanilla MARS hull: python build_tanks.py"""
from lib import *

G = load_groups(GEO/'marsx_none.obj')
M = {m: pads(*raster(G[m])) for m in ('mars_body_mat', 'mars_base_mat', 'mars_tracks_mat', 'mars_armour_mat')}
SUN = {'mars_body_mat': .89, 'mars_base_mat': .47, 'mars_tracks_mat': .66, 'mars_armour_mat': .78}   # the material tint darkens our paint

def painted(s):
    """vanilla's olive paint, as against dark steel, rubber and glass"""
    return smooth(.10, .2, s.sat)*smooth(16, 40, s.lum)*(s.rgb[..., 1] >= s.rgb[..., 2])

TANKS = {
 'hunter':   dict(col=C(172, 142, 96), dark=C(116, 92, 62), num='H-07', ink=(34, 30, 26), chips=.55, dust=.5),
 'scimitar': dict(col=C(92, 100, 60), dark=C(64, 72, 44), num='S-12', ink=(238, 238, 228), chips=.55, dust=.3),
 'siege':    dict(col=C(78, 80, 82), dark=C(54, 56, 58), num='G-01', ink=(228, 184, 40), chips=1.0, dust=.55)}

def erase_factory_name(s):
    """M.A.R.S on both flanks (vanilla paint at z 0..0.2, y 0.37..0.42): fill with the panel's own colour before anything else"""
    box = s.cov & (s.ax > .15) & (np.abs(s.nrm[..., 0]) > .5) & (s.z > -.012) & (s.z < .212) & (s.y > .355) & (s.y < .428)
    if not box.sum(): return
    panel = box & (s.lum < 70) & (s.sat > .15)
    col = np.median(s.rgb[panel], axis=0)
    fill = col*(.94+.12*noise(9, 77))[..., None]
    s.rgb = np.where(box[..., None], fill, s.rgb).astype(np.float32); s.out = s.rgb.copy()
    s.lum = s.rgb@Y; s.sat = np.where(box, (col.max()-col.min())/max(col.max(), 1), s.sat)
    for a, v in ((s.rel, 1.0), (s.edge, 0.0), (s.groove, 0.0)): a[box] = v

def body_mats(unit):
    k = TANKS[unit]
    for mat, maps in M.items():
        s = Sheet(mat, maps); gain = 1/SUN[mat]**.8
        erase_factory_name(s)
        p = painted(s); col = k['col']*gain
        if mat == 'mars_tracks_mat':
            s.plate(k['dark']*gain, p, 1.0)
        else:
            s.plate(col, p, .85)
            if unit == 'hunter': s.plate(k['dark']*gain, p*smooth(.56, .6, noise3(s.pos, .11, 11))*(1-s.up), .85)
            if unit == 'scimitar': s.plate(k['dark']*gain, p*smooth(.55, .59, noise3(s.pos, .13, 21)), .85)
        hull = p*s.cov
        if unit == 'scimitar':       # white markings: a band along both flanks and two bars over the armour roof
            s.plate(C(222, 224, 216), hull*band(s.y, .205, .235)*smooth(.2, .23, s.ax))
            s.plate(C(222, 224, 216), hull*s.up*band(s.z, -.27, -.235)*(s.y > .2))
            s.plate(C(222, 224, 216), hull*s.up*band(s.z, -.215, -.2)*(s.y > .2))
        if unit == 'siege':          # one yellow warning stripe round the hull
            m = hull*band(s.y, .19, .25)
            s.paint(YELLOW*gain*np.clip(s.rel, .7, 1.2)[..., None], m); s.paint(BLACK, m*hazard(s.x+s.z+s.y, .075))
        s.wear(np.maximum(hull, p), k['chips'], k['dust'], low=(.02, .22), seed=31)
        if unit == 'siege': s.paint(C(110, 72, 48), s.cov*smooth(.62, .82, noise3(s.pos, .07, 41))*p*.55)
        num = number(k['num'], k['ink'])
        for side in (-1, 1):
            s.decal(num, (side*.3, .39, .095), (0, 0, side), (0, 1, 0), .2, (side, 0, 0), .2)    # where the factory name was
            s.decal(roundel(), (side*.3, .50, -.19), (0, 0, side), (0, 1, 0), .13, (side, 0, 0), .2)
        s.decal(num, (0, .22, .42), (-1, 0, 0), (0, 1, 0), .2, (0, 0, 1), .15)
        for side in (-1, 1): s.decal(roundel(), (side*.22, .5, -.14), (1, 0, 0), (0, 0, 1), .17, (0, 1, 0), .16)
        s.save(unit, mat)

def weapon(unit, mat):
    """turret guns have no readable mesh: repaint by colour class only"""
    if not (GEO/f'van_{mat}_MainTex.png').exists(): return
    k = TANKS[unit]; s = Sheet(mat)
    p = painted(s); s.plate(k['col'], p, .9); s.wear(p, k['chips']*.7, seed=51); s.save(unit, mat)

for u in TANKS:
    body_mats(u)
    for f in GEO.glob('van_mars_*_MainTex.png'):
        m = f.name[4:-12]
        if m not in M and ('lmg' in m or 'rocket' in m or 'cannon' in m): weapon(u, m)
    print(u)
