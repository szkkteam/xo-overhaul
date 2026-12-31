"""MK4 paint on the Andron Elite atlas. Run with python src/build_droid_mk4.py."""
from paint import *

A = Atlas('androl')
rgb, al = van('andron_guard_blue_dark')
em, ea = van('andron_guard_blue_dark', '_EmissionMap')
r, g, b = rgb.transpose(2, 0, 1)
lum = rgb @ Y
y, ax, z, x = A.y, A.ax, A.z, A.x
plate = smooth(1.45, 1.9, b/np.maximum(r, 5))*smooth(26, 46, b)
tone_blue = rel(b, plate > .5, hi=3)
# Roll off the bright bevels gently so the sunward plates keep their modelling.
shade = np.minimum(tone_blue, 1) + .28*np.maximum(tone_blue-1, 0)
shade = np.minimum(shade, 1.27)[..., None]
vis = np.maximum(em.max(-1)/255, smooth(170, 215, r)*smooth(110, 150, g)*smooth(110, 60, b))
out = mix(lum[..., None]*C(.86, .90, .96), C(77, 84, 96)*shade, plate)


def paint(mask, colour):
    global out
    out = mix(out, C(*colour)*shade, mask)


def island(u, v):
    return A.isl[int(v*N/700), int(u*N/700)]


pads = [island(70, 330), island(70, 490)]
pad = np.isin(A.isl, pads)
chest = A.isl == island(480, 60)
back = (A.isl == island(360, 72)) & (z < -.06)
helm = (y > 1.20) & (ax < .13) & ~pad & ~chest
front = A.nrm[..., 2] > .15
thigh = np.isin(A.isl, [island(469, 336), island(619, 336)])
# The hands hang against the thighs in bind pose. Keep their paint independent.
hands = (ax > .20) & (y < .685) & (y > .48)
white = (helm | pad | chest | ((y > .97) & (ax < .19)) |
         (front & (y > .16) & (y < .42)) | (hands & (y > .58) & (ax > .248)))
paint(plate*white, (153, 158, 164))

# The chest chevron terminates at the light housing. Pinstripe on the gauntlet.
arm = np.isin(A.isl, [island(68, 126), island(70, 211)])
orange = np.maximum.reduce([
    helm*smooth(.019, .017, ax)*(z < .115),
    pad*smooth(.050, .053, np.abs(z+.012)),
    chest*smooth(.016, .013, np.abs(np.maximum(ax, .038)*.65+y-1.128))*(z > .02),
    thigh*band(y, .56, .68, .002)*smooth(.113, .117, ax),
    band(y, .41, .46, .002)*front,
    arm*band(y, .708, .724, .0015),
    hands*band(y, .634, .646, .001)*(ax > .245),
])*plate
paint(np.minimum(gf(orange, 1.6)*(1-orange)*2, 1)*plate, (48, 54, 65))
paint(orange, (207, 87, 12))

# Recessed shoulder glass. Derive a continuous gasket and luminous rim from
# the existing inset, then put the insignia under a soft reflection.
lens = np.zeros_like(y)
for k in pads:
    components, _ = label((A.isl == k) & (plate < .5) & (A.edge > 12))
    counts = np.bincount(components.ravel())
    counts[0] = 0
    lens[components == counts.argmax()] = 1
q = lens > .5
inner = edt(q).astype(np.float32)
lens = gf(lens, 1.25)
cy, cz, cx = np.median(y[q]), np.median(z[q]), np.median(ax[q])
# Project on the sloping glass so the roundel clears the overhanging armour.
u = -np.sign(x)*(z-cz)
v = .86*(y-cy) - .51*(ax-cx) + .018
glass = mix(C(17, 26, 38), C(74, 109, 133), smooth(-.05, .06, v))
glass *= np.clip(lum/np.median(lum[q]), .6, 1.25)[..., None]
out = mix(out, glass, lens)
out = decal(out, roundel(), u, v, .070, lens)
out = mix(out, C(181, 220, 234), .22*band(v+.38*u, .013, .023, .004)*smooth(20, 32, inner))
ring = band(inner, 6, 23, 1.4)*lens
out = decal(out, roundel(), -x, y-1.027, .101, back*plate)


def lamp(surface, height, half_width):
    """Chamfered metal surround, dark seal, then a cyan aperture."""
    d = np.abs(y-height)
    edge = np.maximum.reduce([ax-half_width, d-.013, (ax+d-half_width-.005)*.707])
    paint(surface*smooth(.012, .010, edge), (37, 43, 55))
    paint(surface*band(edge, .005, .009, .001), (91, 103, 116))
    paint(surface*smooth(.005, .003, edge), (11, 23, 33))
    # Keep a bright continuous core at battle scale with darker glass at the lip.
    return surface*smooth(.001, -.001, edge)*(.66 + .34*smooth(.000, -.006, edge))


bar = lamp(chest & (z > .065), 1.101, .053)
rear = lamp(back, 1.140, .059)
# Three angled cooling slots per side of the rear plate and below the breast lamp.
for face, height, centre in [(back, 1.138, .091), (chest & (z > .09), 1.059, .032)]:
    dy = y-height
    dx = np.abs(ax-centre+.38*dy)
    slots = np.minimum(dx, np.abs(dx-.012))
    paint(face*band(dy, -.009, .009, .001)*smooth(.0045, .0025, slots), (37, 44, 55))

lights = np.maximum.reduce([vis, ring, bar, rear])
out = mix(out, C(42, 138, 170), lights)
E = lights[..., None]*C(40, 195, 255)
# Extend only RGB through empty gutters. Both original alpha planes stay exact.
save(pad_out(out, A.cov), al, 'xo_droid_mk4_clr')
save(pad_out(E, A.cov), ea, 'xo_droid_mk4_em')
