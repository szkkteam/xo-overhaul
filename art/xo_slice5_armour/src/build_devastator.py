"""Devastator on the Colossus body: dark gunmetal, bolted appliqué plates, red markings. python build_devastator.py"""
from s5 import *
from paint import *

GUN = C(74, 78, 84)
GUN_D = C(46, 49, 54)
UNDER = C(20, 20, 22)
STEEL = C(166, 170, 176)
RED = C(158, 44, 38)

t = Tex(TMP/'colossus_MainTex.png', 'colossus')
y, ax, z, lum, x = t.y, t.ax, t.z, t.lum, t.x
red = ((t.hue > 325) | (t.hue < 14))*smooth(.55, .7, t.sat)*smooth(.15, .3, t.val)
trim = smooth(14, 24, t.hue)*(1-smooth(55, 68, t.hue))*smooth(.22, .45, t.sat)
other = (1-red)*(1-trim)
plate = smooth(30, 52, t.near)*other
t.paint(UNDER*np.clip(lum/22, .2, 2.6)[..., None], (1-smooth(30, 52, t.near))*other)
t.paint(GUN*(np.clip(lum/78, .3, 1.8)**1.25)[..., None], plate)
edge = np.clip((lum-t.near)/20, 0, 1)*smooth(60, 110, lum)
# Break up the existing bevel highlights without scattering silver across flat panels.
wear = smooth(.34, .78, noise(24, 53))
t.paint(STEEL*np.clip(lum/120, .6, 1.26)[..., None], plate*edge*(.47+.28*wear))
t.paint(GUN*np.clip(lum/112, .48, 1.2)[..., None], trim)

def red_paint(mask):
    # Keep bright ridges metallic and leave recessed hardware in shadow.
    enamel = np.clip(lum/80, .42, 1.12)
    cover = smooth(12, 39, lum)*(1-edge*(.35+.55*wear))
    t.paint(RED*enamel[..., None], mask*cover*other)

# --- appliqué plates bolted over the armour: the suit reads thicker
def applique(where, u, v, hu, hv, col=GUN_D, cut=.4):
    a, b = np.abs(u)/hu, np.abs(v)/hv
    d = (np.maximum(np.maximum(a, b), (a+b)/(2-cut))-1)*min(hu, hv)
    t.paint(t.out*.3, where*(1-smooth(.007, .011, d))*.9)
    inside = where*(1-smooth(-.001, .001, d))
    t.paint(col*(np.clip(t.shade, .8, 1.2)*(1.1-.25*smooth(-.3, .3, -v/hv)))[..., None], inside)
    bevel = band(d, -.0055, -.0008, .0008)
    t.paint(STEEL*((.48+.38*smooth(-.6, .6, v/hv))*(.85+.22*wear))[..., None], inside*bevel)
    for su in (-1, 1):
        for sv in (-1, 1):
            r = np.hypot(u-su*hu*.68, v-sv*hv*.72)
            t.paint(WEB, inside*(1-smooth(.0065, .008, r)))
            t.paint(STEEL, inside*(1-smooth(.0035, .0048, r)))
    return inside*(1-bevel)
WEB = C(14, 14, 16)
front = z > .02
thigh = applique((ax > .03)*(ax < .2)*(z > -.01), ax-.098, y-.50, .045, .068)
shin = applique((ax > .04)*(ax < .2)*(z > -.01), ax-.113, y-.215, .042, .072)
applique(front*(ax < .17), x, y-.935, .105, .038, GUN_D, .7)

# --- red: shoulder tops, chest chevron, knee and helmet bars, a broad back bar
pauldron = smooth(1.085, 1.10, y)*smooth(.17, .185, ax)
red_paint(pauldron*smooth(1.10, 1.112, y))
t.paint(t.out*.35, smooth(.17, .185, ax)*band(y, 1.09, 1.103, .002))
chev = front*(ax < .12)*band(y-ax*.55, .965, 1.000, .002)
red_paint(chev)
red_paint(thigh*band(y, .515, .540, .002))
red_paint(shin*band(y, .245, .262, .002))
red_paint(band(ax, .0, .020, .002)*(y > 1.235)*1.0)
back_plate = (z < -.07)*smooth(.037, .041, ax)*(1-smooth(.124, .128, ax))
red_paint(back_plate*band(y, 1.01, 1.045, .002))
for k, (p, a, b) in enumerate((('arm', (.277, .879, -.05), (.345, .779, .027)),)):
    u, d = seg(t.m, C(*a), C(*b))
    red_paint((d < .1)*(ax > .25)*band(u, .12, .36, .02))

# Dust settles on boot faces and the forward knee guards, below the red bars.
boots = 1-smooth(.045, .155, y)
knees = band(y, .30, .405, .034)*smooth(.015, .062, z)
dust = (.32*boots+.19*knees)*(.48+.52*noise(48, 59))*t.body
t.paint(C(110, 97, 84)*np.clip(lum/75, .32, 1.38)[..., None], dust*(1-.65*edge))

t.save('xo_devastator', 'xo_devastator_colossus_clr.png', 29)
