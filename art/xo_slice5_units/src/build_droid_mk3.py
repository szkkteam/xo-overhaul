"""Droid MK3: the combat droid of slice 4 (build_droid.py) inverted: graphite and dark blue-grey, white head and left shoulder, orange stripes, same badge. Both alphas kept. Colours are made for gamma space."""
from paint import *

WHITE = C(155, 160, 163)
BLUE = C(36, 46, 61)
GRAPHITE = C(53, 59, 68)
SLATE = C(78, 86, 96)
ORANGE = np.array([228, 102, 18], np.float32)
DARK = np.array([26, 29, 35], np.float32)
CYAN = np.array([90, 215, 255], np.float32)
STEEL = np.array([104, 112, 122], np.float32)

A = Atlas('andron3')
rgb, alpha = van('andron_warrior_red')
em, ema = van('andron_warrior_red', '_EmissionMap')
x, y, z, ax = A.x, A.y, A.z, A.ax
r, g, b = rgb.transpose(2, 0, 1)
plate = gf(smooth(1.5, 2., r/np.maximum(g, 5))*smooth(30, 48, r), .7)*(b > .55*g)
tone_red = np.clip(gf(r, .5)/128, .2, 1.22)
lit = smooth(1.18, 1.50, r/np.maximum(gf(r, 12), 10))*plate
out = (rgb@Y)[..., None]*np.array([.92, 1., 1.12], np.float32)
lights = np.zeros_like(r)


def on(*points):
    """Pick whole islands by sample points on the 1900 px reference sheet."""
    ids = [A.isl[int(v*N/1900), int(u*N/1900)] for u, v in points]
    if not all(ids) or len(set(ids)) != len(points):
        raise ValueError(f'Empty or duplicate droid UV selection: {list(zip(points, ids))}')
    return np.isin(A.isl, ids)


def paint(mask, colour, power=.72):
    # Keep baked light and wear under the enamel, including printed graphics.
    i = (mask > 0) & (plate > 0)
    out[i] = mix(out[i], colour*(tone_red[i]**power)[:, None], plate[i]*mask[i])


def box(u, v, w, h, cut=.005):
    """Signed distance to a chamfered inspection plate, negative inside."""
    a, b = np.abs(u)-w/2, np.abs(v)-h/2
    return np.maximum(np.maximum(a, b), (a+b+cut)*.7071)


def inside(d):
    return smooth(.0012, -.0012, d)


def roundel(mask, u, v, radius):
    # Circular stencil on the local tangent plane. A tiny overlap avoids dark haloes.
    d = np.hypot(u, v)
    paint(mask*inside(d-radius), DARK)
    paint(mask*inside(d-.88*radius), ORANGE)
    paint(mask*inside(d-.72*radius), DARK)
    cross = np.abs(np.abs(u)-np.abs(v))*.7071
    paint(mask*inside(d-.69*radius)*inside(cross-.10*radius-.105*d), WHITE, .48)
    paint(mask*inside(d-.145*radius), ORANGE)


def beacon(mask, u, v, width):
    # A recessed, shielded recognition light. Only its centre emits.
    slot = box(u, v, width, .018, .003)
    paint(mask*inside(slot-.006), DARK)
    core = mask*inside(slot)*plate
    out[:] = mix(out, [36, 126, 158], core)
    np.maximum(lights, core, out=lights)


helmet = on((520, 1450), (870, 1450)) | ((y > 1.30) & (ax < .075))
chest = on((1630, 480))
chest_lining = on((1360, 1140))
collar = on((1640, 330), (1220, 900))
back = on((1000, 150))
pads = on((600, 540), (600, 950))
hips = on((1540, 1030), (1740, 1030), (1640, 1120))
arms = on((490, 270), (700, 270), (1060, 820), (1060, 1180))
upper_arms = on((1030, 420), (1310, 420))
thighs = on((1300, 1350), (1750, 1350))
shins = on((190, 250), (190, 700))
toes = on((730, 1270), (910, 1270))

# Separate the raised shells from the darker collar and recessed joint armour.
paint(A.cov, BLUE, .96)
paint(back | pads | arms | hips, GRAPHITE, .88)
paint(collar | chest_lining, DARK, .88)
paint(chest | (collar & (z < -.064)), SLATE, .85)
paint(back*inside(box(x, y-1.095, .147, .172, .039))*(z < -.115), BLUE)
enamel = helmet | (pads & (x < 0))
paint(enamel, WHITE, .65)
crest = helmet & ((y > 1.310) | (z < 0)) & (z < .125)
paint(crest*inside(ax-.022), DARK)
paint(crest*inside(ax-.018), ORANGE)
paint(hips*band(y, .770, .806, .0015), ORANGE)

# One continuous shallow V hugs the lower breastplate and wraps around its sides.
seam = y-.18*np.maximum(ax-.018, 0)
paint(chest*inside(seam-1.053), DARK)
paint(chest*inside(seam-1.019), BLUE)
paint(chest*band(seam, 1.024, 1.048, .0012), ORANGE)

# Shoulder slope runs outwards and down. Its crest is clear of the lens and vents.
u = z+.013
v = .79*(ax-.250)-.61*(y-1.189)
paint(pads*band(v, -.119, -.060, .0012), DARK)
paint(pads*band(v, -.113, -.066, .0012), ORANGE)
roundel(pads, u, v, .048)
beacon(pads, u, v-.068, .081)
roundel(back & (z < -.03), x, y-1.095, .059)
beacon(collar & (z < -.064), x, y-1.238, .084)
beacon(chest & (z > .106), x, y-1.112, .070)

# Three slanted unit bars and a recessed service hatch on the opposite breast.
u = x-.071-.22*(y-1.087)
bars = np.minimum(np.abs(u), np.abs(np.abs(u)-.018))
paint(chest*inside(bars-.006)*band(y, 1.072, 1.102, .001), DARK)
hatch = box(x+.071, y-1.087, .058, .036, .008)
paint(chest*inside(hatch), DARK)
paint(chest*inside(hatch+.0035), GRAPHITE)
paint(chest*inside(box(x+.084, y-1.087, .008, .016, .002)), DARK)

# Gauntlet cuffs and elbow caps are separated by the original metal pistons.
wrist = y+.24*z
paint(arms*band(wrist, .692, .771, .0015), DARK)
paint(arms*band(wrist, .697, .766, .0015), GRAPHITE)
paint(arms*band(wrist, .702, .736, .0015), ORANGE)
paint(arms*band(wrist, .846, .868, .002), ORANGE)
paint(arms*band(wrist, .868, .875, .0015), DARK)
paint(arms*(ax > .274)*inside(box(z-.009, wrist-.744, .044, .014, .004)), DARK)
paint(upper_arms*band(y, .942, .978, .0015), DARK)
paint(upper_arms*band(y, .948, .972, .0015), STEEL)

# Recessed thigh guards. The diagonal lower edge follows the knee inclination.
u = z-.008+.13*(y-.58)
v = y-.572+.23*z
panel = box(u, v, .082, .156, .019)
side = thighs & (ax > .121)
paint(side*inside(panel-.004), DARK)
paint(side*inside(panel), STEEL)
paint(side*inside(panel+.005), .62*BLUE+.38*STEEL)
paint(side*inside(panel+.005)*smooth(-.038, -.041, v), DARK)
ticks = np.abs(u-.42*(v+.055))
paint(side*inside(np.minimum(ticks, np.abs(ticks-.018))-.005)*band(v, -.066, -.046, .001), ORANGE)
paint(thighs*band(y+.16*z, .451, .474, .002), STEEL)

# Wrap the greave's double lower edge around the calf, below the exposed drive.
height = y-.32*np.abs(ax-.143)
guard = shins*smooth(-.049, -.035, z)
paint(guard*band(height, .182, .399), DARK)
paint(guard*band(height, .189, .393), SLATE)
paint(shins*band(height, .182, .228, .0015), DARK)
paint(shins*band(height, .189, .228, .0015), GRAPHITE)
paint(shins*band(height, .201, .211, .0015), BLUE)
paint(shins*band(height, .228, .271, .0015)*smooth(-.035, -.049, z), STEEL)
cap = y+.36*abs(ax-.132)
paint(shins*band(cap, .388, .451, .0015), DARK)
paint(shins*band(cap, .395, .444, .0015), ORANGE)
paint(toes*band(z, .127, .158), STEEL)

# Retain highlights from the original red paint and chip only exposed bevels.
out = mix(out, out*1.20+10, lit*.80)
# Roll off the bright enamel bevels before the battle lighting clips them.
peak = np.maximum(out.max(-1)-145, 0)*enamel*smooth(.65, .90, out[..., 1]/np.maximum(out[..., 0], 1))
out *= (1 - peak**2/((peak+23)*(peak+145)))[..., None]
n1, n2 = noise(36, 2), noise(5, 8)
chips = smooth(.60, .75, n2*.65+n1*.35)*np.clip(lit*2, 0, 1)*plate
out = mix(out, [120, 126, 132], chips*.72)
low = smooth(.42, .05, y)*(.35+.65*n1)
out = mix(out, [92, 84, 74], low*.17)
out *= (.95+.10*n1)[..., None]
vis = np.clip(em.max(-1)/255, 0, 1)
yellow = smooth(150, 200, r)*smooth(110, 150, g)*smooth(120, 70, b)
out = mix(out, CYAN, np.maximum(yellow, vis))
E = np.maximum(vis, lights)[..., None]*np.array([40, 195, 255], np.float32)

# Extend final colours into the UV gutters so lower mip levels sample matching paint.
rows, cols = edt(~A.cov, return_distances=False, return_indices=True)
for img, a, name in ((out, alpha, 'xo_droid_mk3_clr'), (E, ema, 'xo_droid_mk3_em')):
    save(img[rows, cols], a, name)
