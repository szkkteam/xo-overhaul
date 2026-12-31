"""Praetor lacquer and rank inlays on the original Brute albedo and emission UVs."""
from paint import *

IVORY = np.array([238, 229, 204], np.float32)
BLACK = np.array([29, 30, 37], np.float32)
GOLD = np.array([246, 184, 55], np.float32)
GOLD_L = np.array([255, 232, 150], np.float32)
AMBER = np.array([255, 155, 32], np.float32)

A = Atlas('praetor')
rgb, alpha = van('brute_armoured')
em, ema = van('brute_armoured', '_EmissionMap')
lum = rgb @ Y
r, g, b = rgb.transpose(2, 0, 1)
up = A.nrm[..., 1]
armour = A.part >= 2  # BODY_low includes the mouth, eyes, dorsal scales and both crest halves.
M = A.median(rgb)
red = ((M[:, 0] > 1.55*M[:, 1]) & (M[:, 0] > 26))[A.isl] & armour
dark = ((M.max(1) < 92) & (np.ptp(M, axis=1) < 22))[A.isl] & armour
# The collar catch is black hardware with a tiny red fastener. Its red
# centre and rubbed edges must not be classified as full ivory panels.
catch = A.isl == A.isl[242, 1212]
paint = smooth(1.35, 1.7, r/np.maximum(g, 4)) * (b < 1.5*g+6) * smooth(26, 40, r)
plate = gf(paint*(red | dark)*~catch, .8)*armour
d = gf(edt(plate > .5).astype(np.float32), 1.15)
T = tone(lum, A.isl, A.n, .12, 1.7, .85)

# Keep the baked broad shading and bright bevels. Suppress the speckled
# red paint inside the panels, allowing more of its wear through at edges.
base = gf(T, 3.2)
detail = T-base
wear = 1-smooth(3, 12, d)
shade = .25 + .72*base + detail*(.25 + .48*wear) + .48*np.maximum(detail, 0)
shade += .038*up
ivory = IVORY*np.clip(shade, .33, 1.10)[..., None]
black = BLACK*np.clip(.34+.68*T+1.15*np.maximum(T-1.20, 0), .4, 2.2)[..., None]
out = mix(rgb, black, red | dark)
out = mix(out, ivory, plate)

# Satin gold has a warm midtone even on downward faces. A narrow bright
# lip belongs to the inlay itself, not to every highlight on black rubber.
def gild(mask, lip=0):
    global out
    light = np.clip(.30 + .35*up + .36*detail + lip, 0, 1)
    color = mix(GOLD, GOLD_L, light)*np.clip(.95+.09*up+.15*detail, .80, 1.06)[..., None]
    out = mix(out, color, mask)

# Select complete plates by an interior UV sample, avoiding cuts across
# posed joints. No gold on the collar's painted reflections or the boots.
def islands(*samples):
    return np.isin(A.isl, [A.isl[y, x] for x, y in samples])

cuirass = islands((270, 1080), (750, 540), (974, 206))
lamp_bezel = islands((685, 1270))
bracers = islands((112, 416), (1572, 1855))
greaves = islands((216, 596), (715, 285), (1279, 1024))
trim = cuirass | bracers | greaves | lamp_bezel
out = mix(out, black, band(d, 11, 14.5, 1)*trim)
gild(band(d, 3, 11.5, 1)*trim, .6*band(d, 4, 6, .7))
# Reuse the stock bent stripe on the outer thigh, with a dark keyline.
thigh = islands((396, 1850))
inset = thigh & (lum > 56) & (np.abs(r-b) < 26) & (np.abs(r-g) < 22) & (A.edge > 8)
dist = edt(inset).astype(np.float32)
gild(smooth(2, 4, dist), .6*band(dist, 3, 5, .7))

# A single forward-facing chevron across the shared shoulder cap.
# Stop at the black shoulder socket so the mark cannot repeat below it.
pad = (A.part == 4)*plate*smooth(1.263, 1.275, A.y)*(1-smooth(.344, .349, A.ax))
v = A.z + .84*np.abs(A.ax-.278) - .086
out = mix(out, black*.77, pad*band(v, -.062, .061, .0018))
rank = pad*band(v, -.037, .037, .0016)
gild(rank, .65*band(v, .029, .037, .0015))

# Swept, tapered wings below the rear lamps. The upper and lower blades
# end at different lengths and frame the natural row of dorsal scales.
wings = np.zeros_like(plate)
back = islands((270, 1080))*plate*(A.z < -.10)*(A.nrm[..., 2] < .1)
for height, length, width in ((1.049, .222, .029), (.965, .178, .019)):
    u = A.ax
    h = A.y-height-.52*u
    blade = np.maximum(np.abs(h)-width, (u-length)*.68-h*.55)
    out = mix(out, black, back*(1-smooth(.007, .011, blade)))
    inlay = back*(1-smooth(-.002, .002, blade))
    wings = np.maximum(wings, inlay)
    gild(inlay, .62*band(h, width-.007, width, .0015))

# Preserve the stock lamps and slit pupils. Give the shoulder insignia
# a luminous core. Keep a clean gold border visible by daylight.
e = np.clip(em.max(-1)/235, 0, 1)**1.1
E = e[..., None]*AMBER+(e**4)[..., None]*np.array([0, 70, 90], np.float32)
eye = (A.isl == A.isl[1350, 1965])*smooth(1.9, 2.6, r/np.maximum(g, 6))*smooth(110, 170, r)*(b < 90)
E = np.maximum(E, eye[..., None]*AMBER*.74)
core = pad*band(v, -.020, .020, .002)
E = np.maximum(E, core[..., None]*AMBER*.90)
# Low warm fill on the swept rear inlays keeps them gold in cast shadow.
E = np.maximum(E, wings[..., None]*GOLD*.31)
# Unity (gamma space, like the game) shows light paint far brighter than Blender: tone it to vanilla's white cyberdrone (median 150-185).
mx = out.max(-1); sat = (mx-out.min(-1))/np.maximum(mx, 1)
ivory = smooth(.34, .22, sat)*smooth(95, 150, mx)*(out[..., 0] >= out[..., 2]-2)
out *= 1-ivory[..., None]*(1-np.array([.77, .74, .68], np.float32))
goldm = smooth(.40, .52, sat)*smooth(120, 165, mx)*(out[..., 1] > .55*out[..., 0])*(out[..., 1] < .95*out[..., 0])
out *= 1-goldm[..., None]*(1-np.array([.90, .64, .30], np.float32))
E = np.where((np.maximum(wings, core) > .02)[..., None], E*np.array([.42, .17, .02], np.float32), E)
# Extend the final edge colours into unused UV space for mip filtering.
# Preserve every covered texel and both vanilla alpha channels.
gutter = ~A.cov
nearest = edt(gutter, return_distances=False, return_indices=True)
source = tuple(nearest[:, gutter])
out[gutter] = out[source]
E[gutter] = E[source]
save(out, alpha, 'xo_praetor_clr')
save(E, ema, 'xo_praetor_em')

