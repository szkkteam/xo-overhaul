"""Buzzard on the Warden body: sand suit, dark harness, light grey plates, small orange marks. python build_buzzard.py"""
from paint import *

SAND = C(134, 106, 70)
TROUSER = C(112, 90, 62)
PLATE = C(156, 153, 143)
WEB = C(34, 32, 29)
BROWN = C(62, 48, 34)
ORANGE = C(214, 112, 30)

t = Tex('warden/t_warden_d.png', 'warden')
y, ax, z, lum = t.y, t.ax, t.z, t.lum
cloth = smooth(175, 190, t.hue)*(1-smooth(235, 250, t.hue))*smooth(.14, .24, t.sat)
red = ((t.hue < 30) | (t.hue > 345))*smooth(.5, .65, t.sat)*smooth(.16, .28, t.val)
patch = smooth(28, 34, t.hue)*(1-smooth(55, 62, t.hue))*smooth(.45, .6, t.sat)
neutral = (1-cloth)*(1-red)*(1-patch)

ridge = np.clip((lum-t.local)/55, 0, .6)
legs = 1-smooth(.605, .63, y)
# Keep the helmet and atlas padding on their original palette.
jacket, pants = C(126, 103, 77), C(110, 89, 66)
col = np.where(t.body[..., None], jacket+(pants-jacket)*legs[..., None],
               SAND+(TROUSER-SAND)*legs[..., None])
t.paint(col*(np.clip(lum/57, .3, 2.0)**1.25)[..., None]+(ridge*55)[..., None], cloth)

# light grey armour plates and dark webbing: split by the source brightness
plate = neutral*smooth(56, 72, lum)
web = neutral*(1-smooth(56, 72, lum))
shell = np.where(t.body[..., None], C(151, 151, 148), PLATE)
tone = np.where(t.body, (lum+21)/139, lum/118)
t.paint(shell*np.clip(tone, .35, 1.45)[..., None], plate)
t.paint(WEB*np.clip(lum/30, .25, 2.4)[..., None], web)
# the red shells become plates of the same grey
t.dye(red, shell*.9, lo=.35, hi=1.5)

# gloves and boots
glove = t.body*(ax > .3)*smooth(.93, .97, t.uf)*(y < .75)
t.paint(BROWN*np.clip(t.shade, .6, 2.0)[..., None], glove)
boot = t.body*(1-smooth(.150, .156, y))
t.paint(BROWN*.8*np.clip(lum/np.maximum(t.local, 6), .55, 2.2)[..., None], boot)

# Run the welt beneath the holster, knee straps and boot cuff.
dist = np.abs(z-np.interp(y, [.08, .37, .62], [-.028, .012, -.004]))
where = t.body*cloth*band(y, .154, .60)*(ax > .1)
t.paint(t.out*.65, (1-smooth(.002, .004, dist))*where)
t.paint(t.out*1.28, band(dist, .004, .006, .001)*where)

# Project mirrored harness straps onto the front shell. Work in the strap's
# transverse/longitudinal coordinates so the keepers sit square on the web.
def harness(region):
    x, v = ax[region], y[region]-.902
    rgb = t.out[region]
    def layer(col, mask):
        rgb[:] += (col-rgb)*mask[:, None]

    top = v > 0
    slope = np.where(top, .77, .87)
    norm = np.hypot(1, slope)
    u = (x-slope*abs(v))/norm
    s = (abs(v)+slope*x)/norm
    d = abs(u)
    end = np.where(top, .169, .146)
    span = 1-smooth(end-.005, end+.002, s)
    layer(rgb*.30, (1-smooth(.021, .030, d))*span)
    layer(C(14, 14, 17), (1-smooth(.019, .021, d))*span)
    weave = 1 + .11*np.cos(2*np.pi*s/.004)
    layer(C(38, 37, 40)*(weave*t.shade[region])[:, None], (1-smooth(.015, .017, d))*span)
    layer(C(82, 80, 77), band(d, .012, .014, .0008)*span*.72)
    # Gunmetal slide buckles with a transverse bar and bevel.
    b = s-np.where(top, .124, .106)
    rim = np.maximum(d-.020, abs(b)-.014)
    layer(C(16, 16, 18), 1-smooth(.002, .005, rim))
    layer(C(88, 88, 91), 1-smooth(-.001, .001, rim))
    layer(C(145, 145, 145), band(rim, -.002, 0, .0008)*(b > 0))
    layer(WEB, band(b, -.009, .009, .001)*(d < .015))
    layer(C(68, 67, 69), band(b, -.002, .002, .001)*(d < .015))
    # Four flared catches meet at a circular quick-release boss.
    catch = np.maximum.reduce([x-.043, abs(v)-.032, d-.014, s-.047])
    layer(C(14, 14, 16), 1-smooth(.003, .007, catch))
    layer(C(91, 91, 93), 1-smooth(-.001, .001, catch))
    layer(C(162, 162, 160), band(catch, -.003, 0, .001)*(u < 0))
    layer(C(52, 52, 55), (catch < -.005)*(s > .021))
    r = np.hypot(x, v)
    layer(C(22, 21, 22), 1-smooth(.017, .020, r))
    layer(C(132, 133, 134)*(1+v/.041)[:, None], band(r, .010, .015, .001))
    layer(C(55, 55, 58), 1-smooth(.005, .008, r))
    t.out[region] = rgb

harness(t.body & (z > .017) & (ax < .135) & (y > .755) & (y < 1.05))

# Recessed orange tabs on top of the pauldrons, clear of the sleeve and badge.
def mark(mask):
    t.paint(ORANGE*np.clip(t.shade, .75, 1.25)[..., None], mask)
cap = t.body*(y > 1.005)
t.paint(WEB, cap*band(ax, .156, .184)*band(z, -.061, -.009))
mark(cap*band(ax, .162, .178, .001)*band(z, -.055, -.015, .001))
back = t.body*(z < -.04)*band(y, .945, .955, .0015)*band(ax, .003, .031, .001)
mark(back)

# helmet: sand shell, grey crown rail and an orange tick
h = t.helmet*1.0
t.dye(h*(1-patch), SAND*1.05, gamma=.7, lo=.45, hi=1.7)
hy = t.y
t.paint(PLATE*np.clip(t.shade, .7, 1.3)[..., None], h*band(hy, .030, .075, .003)*band(t.x, -.018, .018, .002))
mark(h*band(hy, -.004, .008, .0015)*(t.ax > .055)*band(t.z, -.03, .01, .002))
t.save('xo_buzzard', 'xo_buzzard_warden_clr.png', 7)
