"""Goliath, Walker and the guns they and the Lance carriers hold: black iron, old brass edges, cobalt light (the icon artist's look).
python build_aliens.py   (after dump3 for the plasma sniper's maps)"""
import sys
sys.dont_write_bytecode = True
from lib import *
S4 = ART/'xo_slice4_units'; sys.path.append(str(S4/'src'))
import paint as P4                       # read only: the gundrone's atlas, islands and panel masks
import build_gundrone as G4

IRON = C(36, 38, 46); IRON2 = C(58, 60, 70); BRASS = C(136, 100, 44); BRASSHI = C(184, 144, 74); DARK = C(18, 18, 22); COB = C(70, 122, 255)
BLUE_EM = 255      # the drone's glow colour is fixed green (.54, .86, .29): a pure blue map stays blue, the albedo carries the cobalt

def write(rgb, alpha, unit, name):
    (OUT/unit).mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha]), 'RGBA').save(OUT/unit/f'{name}.png'); print(unit, name)

def blue(mask, alpha, unit, name, level=BLUE_EM):
    write(np.clip(mask, 0, 1)[..., None]*C(0, 0, level), alpha, unit, name)

# ---------- Goliath: the heavy drone's own islands ----------
def goliath_shell(part, masks):
    mat = f'cyberdrone_{part}_heavy'; a = P4.Atlas('gun_'+part); rgb, alpha = P4.van(mat); lum = rgb@Y
    neutral = 1-smooth(30, 47, np.ptp(rgb, axis=-1)); shell = gf(neutral*smooth(68, 122, lum), .7)
    shade = np.clip((.7*lum+.3*gf(lum, 4))/174, .3, 1.25)
    local = lum/np.maximum(gf(lum, 8), 20)
    bevel = np.maximum(smooth(1.08, 1.33, local)*smooth(96, 182, lum), smooth(188, 233, lum))
    plate, rim, rail = masks(a)
    paint = mix(IRON, BRASS, plate)*shade[..., None]                                       # fins, brow and jaws: thick old brass
    paint = mix(paint, mix(BRASS, BRASSHI, plate), .9*bevel)                                # every edge of the iron is brass
    paint = mix(paint, DARK, .9*rim)
    paint = mix(paint, C(110, 72, 44), .5*smooth(.62, .8, noise(14, 91)*.6+noise(52, 92)*.4)*(1-plate))
    glow = np.zeros_like(lum)
    if rail is not None:
        glow = rail*shell
        e, ea = P4.van(mat, '_EmissionMap'); glow = np.maximum(glow, np.clip(e.max(-1)/206, 0, 1)**.65)
        paint = mix(paint, COB, glow)
        blue(glow, ea, 'goliath', 'cyberdrone_upper_heavy_em')
    out = mix(rgb*np.array([.34, .35, .40], np.float32), paint, shell)
    write(mix(out, COB, glow), alpha, 'goliath', mat)

def goliath_rest():
    rgb, alpha = P4.van('cyberdrone_organic')
    write((rgb@Y)[..., None]/110*np.array([72, 60, 82], np.float32), alpha, 'goliath', 'cyberdrone_organic')
    rgb, alpha = P4.van('cyberdrone_lower_emis'); v = np.clip((rgb@Y)/176, 0, 1)
    write(v[..., None]*COB*1.1, alpha, 'goliath', 'cyberdrone_lower_emis')
    blue(.45+.55*smooth(.07, .66, v), alpha, 'goliath', 'cyberdrone_lower_emis_em')
    for prop, name in (('_MainTex', 'cyberdrone_engine_fx'), ('_EmissionMap', 'cyberdrone_engine_fx_em')):
        fx = Image.open(P4.GEO/f'van_cyberdrone_engine_fx{prop}.png').convert('RGBA'); al = np.asarray(fx.getchannel('A'))
        write(mix((24, 50, 190), (120, 180, 255), al.astype(np.float32)/255), al, 'goliath', name)

# ---------- Walker: the large Andron ----------
def walker():
    z = np.load(ART/'xo_slice5_units/tmp/pos_androl.npz'); cov = z['cov'] > 0
    s = Sheet('andron_guard_blue_dark', pads(z['pos'].astype(np.float32), z['nrm'].astype(np.float32), cov))
    armour = smooth(.28, .45, s.sat)*smooth(10, 20, s.lum); m = armour*s.cov
    y, ax = s.y, s.ax
    s.paint(s.rgb.mean(-1)[..., None]*C(.5, .5, .56), (1-armour))                             # joints and hoses: near black
    s.plate(IRON, armour, .95)
    s.plate(IRON2, armour*smooth(.58, .62, noise3(s.pos, .12, 101)), .9)
    brass = np.clip(band(y, .47, .60)*(ax > .03)*(ax < .25)                                   # knee blades
                    + smooth(1.13, 1.17, y)*smooth(.17, .2, ax)*(y < 1.34)                    # shoulders
                    + smooth(1.47, 1.5, y)*(ax < .06)                                         # crest
                    + band(y, .86, .91)*(ax < .2)                                             # belt
                    + band(y, 0, .09), 0, 1)*m                                                # claws
    s.plate(BRASS, brass, .9)
    s.plate(BRASS, np.clip(s.edge*1.6, 0, 1)*armour, .5)                                      # brass edges everywhere else
    s.paint(BRASSHI, s.edge*brass*.8)
    s.paint(DARK, s.groove*armour*.7)
    s.wear(armour, .35, .25, low=(.02, .35), seed=111)
    em, alpha = van('andron_guard_blue_dark', '_EmissionMap'); v = np.clip(em.max(-1)/255, 0, 1)
    z = s.z
    lines = np.clip(band(y, 1.125, 1.147, .002)*(ax < .12)*(z > .02)                           # chest bar
                    + (ax < .012)*band(y, .93, 1.32)*(z < -.02)                               # spine
                    + (ax < .011)*smooth(1.47, 1.5, y)                                        # crest
                    + band(y, .29, .315, .002)*(ax > .02)*(ax < .25)                          # shins
                    + band(y, .72, .742, .002)*(ax > .04)*(ax < .25), 0, 1)*s.cov*armour       # thighs
    v = np.maximum(v, lines)
    s.paint(COB, smooth(.12, .5, v))
    s.save('walker', 'andron_guard_blue_dark')
    write(v[..., None]*C(88, 140, 255)*1.15, alpha, 'walker', 'andron_guard_blue_dark_em')

# ---------- held guns (no readable mesh: by colour) ----------
def walker_gun():
    rgb, alpha = P4.van('alien_fusion_lmg'); em, ea = P4.van('alien_fusion_lmg', '_EmissionMap')
    lum = rgb@Y; t = np.clip(lum/np.maximum(np.median(lum[lum > 8]), 20), .2, 1.9)
    edge = smooth(3, 14, gf(lum, 1.2)-gf(lum, 6)); sat = (rgb.max(-1)-rgb.min(-1))/np.maximum(rgb.max(-1), 1)
    out = mix(IRON*t[..., None], BRASS*t[..., None], np.maximum(edge, smooth(.3, .5, sat)*smooth(40, 90, lum)))
    v = np.clip(em.max(-1)/255, 0, 1)
    write(mix(out, COB, smooth(.12, .5, v)), alpha, 'walker', 'alien_fusion_lmg')
    write(v[..., None]*C(88, 140, 255)*1.15, ea, 'walker', 'alien_fusion_lmg_em')

def lance_gun():
    """the icon artist's recolour: red shell to old brass, cyan light to cobalt, rubber stays"""
    def recolour(c):
        r, g, b = c[..., 0], c[..., 1], c[..., 2]
        red = np.clip((r-np.maximum(g, b)-18)/34, 0, 1)[..., None]; cy = np.clip((np.minimum(g, b)-r-14)/30, 0, 1)[..., None]
        v = (c[..., :1]*.72+c.mean(2, keepdims=True)*.28)/255; o = c*(1-red)+np.clip(v, 0, 1)**1.25*200*C(.80, .64, .36)*red; hi = c.max(2, keepdims=True)/255
        return o*(1-cy)+(C(96, 146, 255)*hi*.9+255*np.clip(hi-.8, 0, 1)*.9)*cy
    found = sorted(GEO.glob('van_alien_plasma_sniper*_MainTex.png'))
    for f in found:
        mat = f.name[4:-12]
        rgb, alpha = van(mat); write(recolour(rgb), alpha, 'lance', mat)
        spec = Image.open(TMP/'spec/texture/groundcombat/item/weapon/alien_plasma_sniper/alien_plasma_sniper_specularsmoothness.png').convert('RGBA')     # specular setup: the colour lives here
        a = np.asarray(spec, np.float32); write(recolour(a[..., :3]), a[..., 3].astype(np.uint8), 'lance', mat+'_spec')
        if (GEO/f'van_{mat}_EmissionMap.png').exists():
            em, ea = van(mat, '_EmissionMap'); write(recolour(em), ea, 'lance', mat+'_em')
    if not found: print('NO PLASMA SNIPER MAPS YET')

if __name__ == '__main__':
    goliath_shell('upper', G4.upper); goliath_shell('lower', G4.lower); goliath_rest()
    walker(); walker_gun(); lance_gun()
