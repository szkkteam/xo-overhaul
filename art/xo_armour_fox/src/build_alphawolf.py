"""Alphawolf on the Guardian body: black angular plates over slate cloth, big white hazard ticks. python build_alphawolf.py"""
from paint import *

SLATE = C(108, 114, 126)      # cloth: clearly lighter than the plates, clearly darker than the Guardian's white
PLATE = C(34, 37, 44)
BEVEL = C(128, 136, 150)
WEB = C(17, 18, 21)
WHITE = C(226, 228, 228)

t = Tex('guardian/t_guardiansoldier_d.png', 'guardian')
y, ax, z, lum, x = t.y, t.ax, t.z, t.lum, t.x
red = ((t.hue < 28) | (t.hue > 345))*smooth(.5, .65, t.sat)*smooth(.16, .28, t.val)
patch = smooth(28, 34, t.hue)*(1-smooth(55, 62, t.hue))*smooth(.45, .6, t.sat)
olive = smooth(52, 62, t.hue)*(1-smooth(175, 195, t.hue))*smooth(.05, .09, t.sat)*smooth(9, 16, lum)
neutral = (1-olive)*(1-red)*(1-patch)
white = neutral*smooth(62, 80, t.near)
dark = neutral*(1-smooth(62, 80, t.near))
ridge = np.clip((lum-t.local)/90, 0, .5)
t.paint(SLATE*(np.clip(lum/125, .35, 1.4)**1.3)[..., None]+(ridge*45)[..., None], white)
t.paint(WEB*np.clip(lum/28, .3, 3.0)[..., None], dark)

edge = np.clip((lum-t.near)/13, 0, 1)
def armour(mask, med):
    t.dye(mask, PLATE, gamma=1.25, lo=.3, hi=1.9, med=med)
    t.paint(BEVEL, mask*edge*.75*smooth(18, 40, lum))
armour(olive, 66)
armour(red, None)
knee = t.body*dark*(z > .025)*band(y, .34, .43)*(ax > .03)*(ax < .15)*smooth(22, 34, lum)
armour(knee, 48)

glove = t.body*(ax > .3)*smooth(.93, .97, t.uf)*(y < .75)
t.paint(WEB*1.3*np.clip(t.shade, .6, 2.2)[..., None], glove)
boot = t.body*(1-smooth(.150, .156, y))
t.paint(WEB*1.4*np.clip(lum/np.maximum(t.local, 6), .55, 2.4)[..., None], boot)

# The two breast plates lean up towards the shoulder straps. Work in the
# frontal projection, clipping to the chest so the side webbing stays exposed.
front = t.body & (z > .059) & (ax < .125) & (y > .825) & (y < 1.005)
u, v = ax[front]*1000, y[front]*1000
chest = t.out[front]
grain = np.clip(t.shade[front], .76, 1.18)[:, None]

def panel(points, steel, studs=()):
    # Clockwise edge distances in mm. Keep a wide bevel on the lit edges
    # and a narrow reflected edge above the shadow on the bottom lip.
    edges = []
    for (a, b), (c, e) in zip(points, points[1:]+points[:1]):
        edges.append(((u-a)*(e-b)-(v-b)*(c-a))/np.hypot(c-a, e-b))
    d = np.minimum.reduce(edges)
    def layer(col, weight):
        chest[:] += (col-chest)*weight[:, None]
    layer(WEB*.56, smooth(-5, -1, d)*.92)
    face = 1.12-.33*smooth(0, 7, u*.44+948-v)
    layer(steel*grain*face[:, None], smooth(-.7, .7, d))
    rim = np.where(edges[0] < 6, 1.18, np.where(u < 46, .83, .62))
    layer(BEVEL*grain*rim[:, None], band(d, .3, 5, .8))
    layer(PLATE*.68, band(d, 5, 6.5, .6)*.72)
    for a, b in studs:
        r = np.hypot(u-a, v-b)
        layer(WEB, 1-smooth(4, 5, r))
        layer(BEVEL*grain, 1-smooth(2, 3, r))

panel([(35, 973), (94, 990), (109, 965), (103, 910), (55, 895), (35, 907)],
      C(72, 81, 94), [(91, 978), (46, 911)])
panel([(34, 885), (99, 899), (93, 858), (35, 846)], C(57, 65, 77))
# One continuous centre piece, with the point below the paired plates.
u = x[front]*1000
panel([(-24, 974), (24, 974), (28, 905), (0, 882), (-28, 905)], C(47, 53, 62))
t.out[front] = chest

# --- angular plates strapped over the cloth: cut-corner hexagons, lit upper rim, dark drop shadow
def angular(where, u, v, hu, hv, cut=.45):
    """u across, v up, both centred; half sizes hu, hv"""
    a, b = np.abs(u)/hu, np.abs(v)/hv
    d = (np.maximum(np.maximum(a, b), (a+b)/(2-cut))-1)*min(hu, hv)      # <0 inside, metres
    t.paint(t.out*.35, where*(1-smooth(.006, .009, d))*.9)
    inside = where*(1-smooth(-.001, .001, d))
    facet = (1.18-.38*smooth(-.2, .2, (u/hu)*.6-(v/hv)))       # two flat faces
    t.paint(PLATE*(facet*np.clip(t.shade, .8, 1.2))[..., None], inside)
    t.paint(BEVEL*np.where(v > 0, 1.1, .7)[..., None], inside*band(d, -.0045, -.0005, .0007))
    return inside

leg_x = np.interp(y, [.08, .37, .62], [.103, .087, .07])
leg_z = np.interp(y, [.08, .37, .62], [-.035, .019, -.002])
theta = np.arctan2(ax-leg_x, z-leg_z)          # 0 = front, +pi/2 = outer side
around = lambda deg: (theta-np.radians(deg))*.052
legs = t.body*(ax > .012)*(ax < .2)
thigh = angular(legs, around(55), y-.509, .040, .055)

# Wrap the greave around the calf. The V at the shin and the cut high
# above the heel leave the knee and the boot free to flex.
outer = np.sin(theta)
rear = -np.cos(theta)
crest = y-.297-.023*outer+.012*rear
calf = legs*band(y, .169+.024*rear, .337, .003)*(1-smooth(.019, .025, crest))
facet = .82+.51*smooth(-.2, .08, outer)+.28*smooth(.65, .71, rear)
t.paint(PLATE*(facet*np.clip(t.shade, .78, 1.18))[..., None], calf)
t.paint(BEVEL*.65, calf*band(crest, .015, .020, .001))
t.paint(WEB, calf*band(outer, .03, .11, .02))

def arm_plate(u, d, a, b, lo, hi, w):
    line = a+np.clip(u, 0, 1)[..., None]*(b-a)
    dirn = (b-a)/np.linalg.norm(b-a); n = C(-dirn[1], dirn[0], 0); n /= np.linalg.norm(n)
    if n[1] < 0: n = -n
    rel = t.m-line
    phi = np.arctan2(rel@np.cross(dirn, n), rel@n)  # 0 = outer side of the sleeve
    length = np.linalg.norm(b-a)
    along = ((lo+hi)/2-u)*length
    mask = angular(t.body*(d < .09)*(ax > .15), phi*.04, along, w, (hi-lo)/2*length)
    return mask, along, phi

# Paired diagonal identification bands on exposed hard surfaces. The
# broad stroke survives downsampling even with a pack over the back marks.
def flashes(mask, offset):
    stripe = band(offset, -.012, .012, .0015)+band(offset, -.031, -.023, .0015)
    t.paint(WEB*.6, mask*band(offset, -.036, .017, .002))
    t.paint(WHITE*np.clip(t.shade, .76, 1.12)[..., None], mask*stripe)

flashes(calf*smooth(-.48, -.40, outer), crest+.009)
arm_plate(t.ue, t.de, joint('UpperArm'), joint('Forearm'), .38, .86, .030)
guard, along, phi = arm_plate(t.uf, t.df, joint('Forearm'), joint('Hand'), .18, .86, .062)
flashes(guard, along+.005+.016*np.abs(phi))

# --- white hazard ticks: three slanted bars
def ticks(where, u, v, pitch, height, slant=.6, count=3):
    """u runs along the row, v across it, both centred on the group"""
    s = u-v*slant+pitch*count/2
    inside = (s > 0) & (s < pitch*count)
    f = np.mod(s, pitch)/pitch
    m = where*inside*band(f, .14, .66, .05)*band(v, -height/2, height/2, .0015)
    t.paint(t.out*.3, where*inside*band(f, .06, .74, .05)*band(v, -height/2-.004, height/2+.004, .0015))
    t.paint(WHITE*np.clip(t.shade, .82, 1.15)[..., None], m)

# Project along the slope of each cap. A vertical projection also hits
# the underside of the outer lip and leaves stray bars on the sleeve.
cap = t.body*(ax > .100)*smooth(1.045, 1.050, y+.44*(ax-.16))
ticks(cap, .91*(ax-.156)-.41*(y-1.057), z+.036, .034, .108, slant=.22)
ticks(thigh*(x > 0), around(55), y-.509, .021, .051, slant=.38)
ticks(t.body*(z > .060)*(x < 0), x+.071, y-.940, .018, .035, slant=.40)
ticks(t.body*(z < -.045), x, y-.945, .030, .042, count=4)

h = t.helmet*1.0
t.dye(h*(1-patch)*smooth(10, 22, lum), PLATE*1.15, gamma=1.1, lo=.35, hi=1.8)
t.paint(BEVEL, h*edge*.6)
t.paint(WHITE*np.clip(t.shade, .8, 1.15)[..., None], h*band(t.ax, .012, .024, .0015)*smooth(.02, .035, t.y))
t.save('xo_alphawolf', 'xo_alphawolf_guardian_clr.png', 17)
