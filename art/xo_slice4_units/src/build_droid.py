"""Combat droid. Paint the Andron warrior maps in bind-pose metres, retaining both alphas."""
from paint import *

WHITE = np.array([226, 230, 232], np.float32)
BLUE = np.array([96, 116, 142], np.float32)
ORANGE = np.array([238, 112, 22], np.float32)
DARK = np.array([38, 44, 54], np.float32)
CYAN = np.array([90, 215, 255], np.float32)
STEEL = .52*BLUE + .48*WHITE

A = Atlas('droid')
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
    out[:] = mix(out, CYAN, core)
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

# Cool neutral hydraulics, darker blue understructure and a continuous white gorget.
paint(A.cov, BLUE, .96)
shell = helmet | chest | chest_lining | back | pads | collar
paint(shell, WHITE, .59)
paint(helmet*band(ax, -1, .018, .0012)*(y > 1.26)*(z < .125), ORANGE)
paint(hips*band(y, .775, .800, .0015), ORANGE)
paint(chest*band(y, .905, .925, .0015), ORANGE)

# Shoulder slope runs outwards and down. Its crest is clear of the lens and vents.
u = z+.013
v = .79*(ax-.250)-.61*(y-1.189)
paint(pads*band(v, -.096, -.076, .0015), ORANGE)
roundel(pads, u, v, .048)
beacon(pads, u, v-.063, .071)
roundel(back & (z < -.03), x, y-1.095, .059)
beacon(collar & (z < -.064), x, y-1.238, .076)

# Three slanted unit bars and a recessed service hatch on the opposite breast.
u = x-.072-.22*(y-1.076)
bars = np.minimum(np.abs(u), np.abs(np.abs(u)-.018))
paint(chest*inside(bars-.006)*band(y, 1.060, 1.092, .001), DARK)
hatch = box(x+.070, y-1.066, .068, .048, .010)
paint(chest*inside(hatch), BLUE)
paint(chest*inside(hatch+.0035), .70*WHITE+.30*STEEL)
paint(chest*inside(box(x+.087, y-1.066, .009, .021, .002)), DARK)

# Gauntlet cuffs and elbow caps are separated by the original metal pistons.
wrist = y+.24*z
paint(arms*band(wrist, .692, .771, .0015), DARK)
paint(arms*band(wrist, .697, .766, .0015), WHITE)
paint(arms*band(wrist, .702, .718, .0015), ORANGE)
paint(arms*band(wrist, .846, .868, .002), STEEL)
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
paint(guard*band(height, .189, .393), WHITE)
paint(shins*band(height, .182, .228, .0015), DARK)
paint(shins*band(height, .189, .228, .0015), WHITE)
paint(shins*band(height, .201, .211, .0015), BLUE)
paint(shins*band(height, .228, .271, .0015)*smooth(-.035, -.049, z), STEEL)
paint(shins*smooth(-.008, .015, z)*band(y, .405, .455), ORANGE)
paint(toes*band(z, .127, .158), STEEL)

# Retain highlights from the original red paint and chip only exposed bevels.
out = mix(out, np.minimum(out*1.22+15, 252), lit*.84)
n1, n2 = noise(36, 2), noise(5, 8)
chips = smooth(.66, .74, n2*.6+n1*.4)*np.clip(lit*2, 0, 1)*plate
out = mix(out, [120, 126, 132], chips*.8)
low = smooth(.42, .05, y)*(.35+.65*n1)
out = mix(out, [92, 84, 74], low*.31)
out *= (.95+.10*n1)[..., None]
vis = np.clip(em.max(-1)/255, 0, 1)
yellow = smooth(150, 200, r)*smooth(110, 150, g)*smooth(120, 70, b)
out = mix(out, CYAN, np.maximum(yellow, vis))
E = np.maximum(vis, lights)[..., None]*np.array([40, 195, 255], np.float32)

# Extend final colours into the UV gutters so lower mip levels sample matching paint.
rows, cols = edt(~A.cov, return_distances=False, return_indices=True)
for img, a, name in ((out, alpha, 'xo_droid_clr'), (E, ema, 'xo_droid_em')):
    save(img[rows, cols], a, name)
