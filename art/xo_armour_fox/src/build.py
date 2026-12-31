"""Fox body textures: edits the vanilla colour maps. Regions by colour (cloth, straps, pads) and by 3D position
(cuff tape, seam tape, gloves, boots, hazard bands), so the paint runs across UV seams.  python build.py"""
import numpy as np
from PIL import Image, ImageFilter
from common import *
N = 2048
OUT = ROOT/'mods/_xo_next/texture/groundcombat/actor/combatant/human/xo_fox'
NEW = TMP/'texture/groundcombat/actor/combatant/human/new'

# sRGB 0-255
GREEN = np.array([87, 103, 65], np.float32)     # olive rubber, slightly lifted for the game camera
GREEN_D = np.array([55, 66, 43], np.float32)
BLACK = np.array([30, 31, 29], np.float32)      # gloves, boots
TAPE = np.array([175, 146, 65], np.float32)
HAZ = np.array([202, 158, 38], np.float32)

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def band(x, lo, hi, soft=.0025):
    return smooth(lo-soft, lo+soft, x)*(1-smooth(hi-soft, hi+soft, x))

def seg(p, a, b):
    """parameter along a->b and distance from that line"""
    a, b = np.array(a, np.float32), np.array(b, np.float32); d = b-a
    t = ((p-a)@d)/(d@d)
    return t, np.linalg.norm(p-a-np.clip(t, -.2, 1.4)[..., None]*d, axis=-1)

def noise(scale, seed):
    r = np.random.default_rng(seed).random((N//scale, N//scale))
    return np.array(Image.fromarray((r*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255

def mix(a, b, m):
    return a+(b-a)*m[..., None]

def harness(out, body, ax, y, z, shade, kind):
    """Wrap the workshop picture's paired webbing and pale tabs over the shoulder crowns."""
    i = body & (ax > .052) & (ax < .148) & (y > .955) & (z > -.077)
    # Unroll the curve from back to chest. Both carriers share the same shoulder spacing.
    s = .76*z[i] + .77*(1.06-y[i])*np.sign(z[i]+.024)
    d = ax[i] - (.103 - .13*np.maximum(s, 0))
    if kind == 'combat':
        s += .009
    a = np.abs(d)
    light = np.clip(shade[i], .74, 1.24)[:, None]
    strap = band(s, -.068, .119, .004)
    web = mix(out[i], np.array([22, 23, 21])*light, strap*band(a, -.01, .026, .002))
    web += (strap*band(a, .020, .023, .001)*33)[:, None]
    # Bone-coloured reflective inserts with a diagonal break and a rolled lower edge.
    tab = band(a, -.01, .017, .0015)*band(s, -.021, .068, .002)
    tab *= 1-.72*band(s+.95*d, .031, .037, .0015)
    web = mix(web, np.array([161, 151, 129])*light, tab)
    frame = np.maximum(a-.021, np.abs(s-.086)-.012)
    buckle = band(frame, -.004, 0, .0015)
    web = mix(web, np.array([89, 86, 76])*light, buckle)
    out[i] = web

def build(kind):
    src = Image.open(NEW/f'{kind}/t_{kind}solider_clothing_d.png').convert('RGBA').resize((N, N), Image.LANCZOS)
    rgb = np.array(src, np.float32)[..., :3]; alpha = np.array(src)[..., 3]
    z = np.load(TMP/f'pos_{kind}.npz'); p = z['pos']; part = z['part']
    j = json.loads((TMP/'joints.json').read_text())
    hsv = np.array(src.convert('RGB').convert('HSV'), np.float32)
    hue, sat, val = hsv[..., 0]*360/255, hsv[..., 1]/255, hsv[..., 2]/255
    lum = rgb@np.array([.299, .587, .114], np.float32)
    local = np.array(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(24)), np.float32)
    x, y, zz = p[..., 0], p[..., 1], p[..., 2]; ax = np.abs(x)
    m = np.stack([ax, y, zz], -1)          # mirrored: one description for both sides
    body = part == 1
    helmet = part == 2

    cloth = smooth(175, 190, hue)*(1-smooth(235, 250, hue))*smooth(.14, .24, sat)
    orange = ((hue < 32) | (hue > 345))*smooth(.5, .65, sat)*smooth(.18, .3, val)

    # --- cloth: green rubber; folds are deepened and get a dull gloss on their ridges
    med = np.median(lum[cloth > .9])
    # Suppress the fabric grain. Give the broad folds a lighter, less saturated crest.
    soft = np.array(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32)
    base = lum + .78*np.clip(soft-lum, -10, 10)
    r = np.clip(base/med, .25, 1.85)
    ridge = smooth(.025, .24, (base-local)/med)
    rubber = GREEN*(r**1.25)[..., None] + (ridge*33)[..., None]*np.array([.95, 1, .91], np.float32)
    out = mix(rgb, rubber, cloth)
    del rubber, base, soft, r, ridge

    # --- gear: black webbing and pouches, flat neutral; the lit piping turns olive
    neutral = (1-cloth)*(1-orange)
    grey = (lum*.9)[..., None]*np.array([.98, 1.0, .95])
    out = mix(out, grey, neutral)
    # large matte panels of the vest and plates: dark green rubber over the carrier, so the trunk does not read black
    panel = neutral*body*band(y, .62, 1.04, .004)*(1-smooth(.13, .15, ax))*smooth(15, 25, lum)*(1-smooth(55, 76, lum))
    pmed = np.median(lum[panel > .5])
    out = mix(out, GREEN_D*(np.clip(lum/pmed, .35, 2.0)**.78)[..., None], panel*.92)
    # orange pads of the Combat body: green armour shells
    if kind == 'combat':   # on Tactical the only orange is the unit patch, as on the Fox workshop picture
        omed = np.median(lum[orange > .5]) if (orange > .5).any() else 60
        out = mix(out, GREEN*(np.clip(lum/omed, .3, 1.7))[..., None], orange*body)
        white = body*(sat < .12)*smooth(70, 95, lum)*smooth(.86, .9, y)*smooth(.12, .15, ax)
        out = mix(out, GREEN_D*(lum/110)[..., None], white)

    shade = np.clip(lum/np.maximum(local, 8), .55, 1.6)     # wrinkles and stitching, without the base tone
    harness(out, body, ax, y, zz, shade, kind)

    # --- arms and legs
    ue, de = seg(m, *[[abs(j[n][0]), j[n][1], j[n][2]] for n in ('Bip001 L UpperArm', 'Bip001 L Forearm')])
    uf, df = seg(m, *[[abs(j[n][0]), j[n][1], j[n][2]] for n in ('Bip001 L Forearm', 'Bip001 L Hand')])
    forearm = body & (df < .085) & (uf > 0) & (ax > .2)
    upper = body & (de < .085) & (ue > .1) & (ue < 1) & (ax > .15)

    glove = body*(ax > .3)*smooth(.93, .97, uf)*(y < .75)
    out = mix(out, BLACK*(np.clip(lum/np.maximum(local, 8), .6, 2.2))[..., None], glove)
    boot = body*(1-smooth(.150, .156, y))
    out = mix(out, np.clip(BLACK*.85*(np.clip(lum/np.maximum(local, 6), .55, 2.4))[..., None], 0, 255), boot)

    # welded seams: a darker glossy strip with a light edge
    def seam(mask_dist, where, width=.0065):
        nonlocal out
        core = (1-smooth(width-.0015, width+.0015, mask_dist))*where
        edge = band(mask_dist, width+.0005, width+.0035, .001)*where
        out = mix(out, out*.55, core)
        out = mix(out, np.minimum(out*1.45+8, 255), edge*.8)

    # Keep seam tape off the rigid plates, belt, backpack and holsters.
    seam(ax, body*cloth*band(y, .68, 1.055), .009)
    # outer seam of the legs, top seam of the sleeves
    seam(np.abs(zz-np.interp(y, [.08, .37, .62], [-.028, .012, -.004])), body*cloth*band(y, .19, .56)*(ax > .1), .0055)
    # A continuous weld along the outside of the bent arm, under the tape.
    arm_z = np.interp(ax, [.134, .255, .356], [-.035, -.019, .058])
    seam(np.abs(zz-arm_z), (upper | forearm)*cloth*(.8*ax+.6*y > .728)*(uf < .9), .004)
    # Rounded, bonded knee overlays follow the bend, with a narrow raised rim.
    knee = ((np.abs(ax-.087)/.059)**4 + (np.abs(y-.378)/.066)**4)**.25
    front = body*cloth*smooth(.018, .035, zz)
    out *= (1-.32*front*(1-smooth(.96, 1.02, knee)))[..., None]
    seam(np.abs(knee-.94)*.06, front, .002)

    # --- taped cuffs: wrists and boot tops, two turns of tape, wrinkled with the cloth below
    def tape(mask, t, lo, hi):
        nonlocal out
        a = mask*band(t, lo, hi, .012)
        turn = (t-lo)/(hi-lo)
        shine = .94+.13*band(turn, .055, .15, .035)+.08*band(turn, .54, .62, .03)
        col = TAPE*(np.clip(shade, .71, 1.28)*shine)[..., None]
        edge = mask*(band(t, lo-.035, lo, .01)+band(t, hi, hi+.035, .01))
        out = mix(out, out*.45, np.clip(edge, 0, 1))
        out = mix(out, col, a)
        out = mix(out, out*.6, a*band(t, (lo+hi)/2-.008, (lo+hi)/2+.008, .006))
    tape(forearm*(1-glove), uf, .66, .88)
    legs = body*(ax > .03)*(y < .3)
    tape(legs, (y-.150)/.11, .08, .50)

    # --- fewer, broader diagonals survive minification. Use full turns around the
    # actual arm axis so the first and last stripe meet at the angle wrap.
    def hazard(mask, phase):
        nonlocal out
        i = mask > 0
        stripe = smooth(-.28, .10, np.sin(phase[i]))
        col = mix(BLACK*.75, HAZ, stripe)
        out[i] = mix(out[i], col*np.clip(shade[i], .72, 1.3)[:, None], mask[i])
    angle = np.arctan2(zz+.03564-.01673*ue, .8*(ax-.13357)+.6*(y-.99297))
    out = mix(out, BLACK*.78, upper*band(ue, .54, .92, .009))
    hazard(upper*band(ue, .58, .88, .012), 6*angle + 2*np.pi*ue*3.1)
    # Framed marker centred on the pack. Keep the thigh pocket and its straps clear.
    back = body*(zz < -.058)
    out = mix(out, BLACK*.72, back*band(y, .917, .970)*band(ax, -.01, .079))
    hazard(back*band(y, .925, .962)*band(ax, -.01, .071), 2*np.pi*(x+y-.943)/.047)

    if kind == 'combat':
        # the helmet shell becomes the green hood shell, with a yellow sealing band
        h = helmet & (lum < 120)
        hmed = np.median(lum[h]) if h.any() else 40
        out = mix(out, np.array([80, 104, 58], np.float32)*(np.clip(lum/hmed, .35, 1.9)**.8)[..., None], helmet)
        out = mix(out, np.array([172, 142, 44], np.float32)*np.clip(lum/hmed, .6, 1.3)[..., None], helmet*band(y, 1.203, 1.214))

    # Preserve the helmet treatment. Mute grain on clean rubber above the boot seals.
    wear = (.93+.14*noise(16, 7)*noise(4, 11)*2).clip(.88, 1.08)
    out *= np.where(helmet, wear, 1+(wear-1)*(.18+.6*(1-smooth(.14, .31, y))))[..., None]
    res = np.dstack([np.clip(out, 0, 255).astype(np.uint8), alpha])
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(res, 'RGBA').save(OUT/f'xo_fox_{kind}_clr.png', optimize=True)
    print(kind, 'cloth med', med, 'panel med', pmed)

for k in ('tactical', 'combat'):
    build(k)
