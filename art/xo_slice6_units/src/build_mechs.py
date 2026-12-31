"""Spiritwolf (andron_tier3), Timberwolf (andron_tier2_large), Enforcer (armoured Brute) and its fallback: python build_mechs.py"""
from lib import *

def andron_maps(npz):
    z = np.load(npz); cov = z['cov'] > 0 if z['cov'].dtype != bool else z['cov']
    return pads(z['pos'].astype(np.float32), z['nrm'].astype(np.float32), cov)

def lights(unit, mat):
    """the body's own glow in our cyan, so no mech looks at you with alien eyes"""
    rgb, alpha = van(mat, '_EmissionMap'); v = rgb.max(-1)[..., None]
    Image.fromarray(np.dstack([np.clip(v*(C(64, 196, 200)/255), 0, 255).astype(np.uint8), alpha]), 'RGBA').save(OUT/unit/f'{mat}_em.png')

# camouflage tones, unit number and where the hazard stripes go
ANDRON = {
 'spiritwolf': dict(mat='andron_warrior_red', pos=ART/'xo_slice4_units/tmp/pos_droid.npz', base=C(166, 139, 96), tones=[(C(118, 90, 60), .13, 3, .57), (C(196, 176, 136), .10, 9, .62)], num='SW-01', ink=(30, 28, 24)),
 'timberwolf': dict(mat='andron_guard_blue_dark', pos=ART/'xo_slice5_units/tmp/pos_androl.npz', base=C(96, 108, 62), tones=[(C(52, 64, 38), .12, 13, .53), (C(116, 92, 58), .10, 19, .62), (C(30, 32, 26), .07, 23, .68)], num='TW-02', ink=(236, 236, 224)),
 'enforcer_fallback': dict(mat='andron_guard_blue_dark', pos=ART/'xo_slice5_units/tmp/pos_androl.npz', base=C(112, 110, 106), tones=[(C(66, 66, 64), .13, 33, .54), (C(158, 154, 146), .09, 39, .66)], num='EN-03', ink=(245, 245, 240))}

def stripes(s, m, pitch=.045):
    s.paint(YELLOW*np.clip(s.rel, .7, 1.2)[..., None], m); s.paint(BLACK, m*hazard(s.x+s.y, pitch))

def andron(unit):
    k = ANDRON[unit]; s = Sheet(k['mat'], andron_maps(k['pos']))
    armour = smooth(.28, .45, s.sat)*smooth(10, 20, s.lum)
    body = 1-armour
    s.plate(k['base'], armour, .75)
    for col, cell, seed, level in k['tones']: s.plate(col, armour*smooth(level-.015, level+.015, noise3(s.pos, cell, seed)*.75+noise3(s.pos, cell*.4, seed+1)*.25), .75)
    s.paint(s.rgb.mean(-1)[..., None]*C(.92, .95, 1.0), body*smooth(.1, .2, s.sat))       # any coloured grey to plain steel
    y, ax, z = s.y, s.ax, s.z
    m = armour*s.cov
    stripes(s, m*band(y, .30, .365)*(ax > .03)*(ax < .2))                                   # shins
    if unit == 'enforcer_fallback': stripes(s, m*band(y, .935, .985)*(ax < .13)); stripes(s, m*band(y, 1.135, 1.19)*(ax > .15))
    if unit == 'timberwolf': stripes(s, m*band(y, .66, .71)*(ax > .06)*(ax < .2))             # thighs
    s.wear(armour, .6, .35, low=(.02, .35), seed=61)
    # friendly mark flat on both shoulders (seen from above) and on their outer side; number on chest and back
    for side in (-1, 1):
        f = np.array((side*.72, .69, 0))                                                   # outward and up: seen from above and from the side
        s.decal(roundel(), (side*.22, 1.18, -.005), (0, 0, side), (-side*.69, .72, 0), .15, f, .1)
    num = number(k['num'], k['ink'])
    s.decal(num, (0, 1.06, .12), (-1, 0, 0), (0, 1, 0), .17, (0, 0, 1), .12)
    s.save(unit, k['mat']); lights(unit, k['mat']); print(unit)

def enforcer():
    G = load_groups(GEO/'brute_none.obj')
    s = Sheet('brute_armoured', pads(*raster(G['brute_armoured'])))
    r, g, b = (s.rgb[..., i] for i in range(3)); lum = s.lum
    red = smooth(.38, .52, s.sat)*(r > g*1.45)*(lum > 9)
    skin = smooth(.12, .2, s.sat)*(g >= r*.93)*(g > b*1.12)*(lum > 14)
    skin = np.clip(gf(skin.astype(np.float32), 2)*1.4, 0, 1)*(1-red)
    y, ax, z, m = s.y, s.ax, s.z, red*s.cov
    base = C(66, 68, 66)
    s.plate(base, red, .8)
    s.plate(C(40, 42, 42), red*smooth(.54, .57, noise3(s.pos, .16, 71)), .8)
    s.plate(C(96, 96, 90), red*smooth(.63, .66, noise3(s.pos, .11, 73)), .8)
    s.paint(C(38, 40, 46)*np.clip(s.rel, .5, 1.4)[..., None], skin)                              # hands, face, tail: dark gunmetal gloves and hose
    stripes(s, m*smooth(1.17, 1.19, y)*(ax > .24)*(ax < .46)*(z > .04), .07)                    # shoulder pads, front
    stripes(s, m*band(y, .22, .30)*(ax > .1), .07)                                             # shins
    stripes(s, m*band(ax, .53, .60)*(y > .9), .07)                                             # forearm bands
    s.wear(red, .45, .4, low=(.02, .4), seed=81)
    for side in (-1, 1): s.decal(roundel(), (side*.31, 1.33, .03), (1, 0, 0), (0, 0, 1), .19, (0, 1, 0), .16)
    num = number('EN-03', (245, 245, 240))
    s.decal(num, (0, 1.02, .3), (-1, 0, 0), (0, 1, 0), .26, (0, 0, 1), .35)
    s.decal(num, (0, 1.12, -.25), (1, 0, 0), (0, 1, 0), .3, (0, 0, -1), .35)
    s.save('enforcer', 'brute_armoured'); lights('enforcer', 'brute_armoured'); print('enforcer')

for u in ANDRON: andron(u)
enforcer()
