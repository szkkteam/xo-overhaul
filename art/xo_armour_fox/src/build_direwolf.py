"""Direwolf on the Guardian body: dark steel plates, hydraulic braces, black sleeves. python build_direwolf.py"""
from paint import *

BLACK = C(33, 34, 37)
STEEL = C(94, 101, 111)
STEEL_D = C(61, 67, 76)
CHROME = C(163, 172, 181)
HELMET_STEEL = C(88, 96, 108)
HELMET_CHROME = C(168, 176, 188)
WEB = C(24, 24, 26)
ORANGE = C(218, 106, 26)

t = Tex('guardian/t_guardiansoldier_d.png', 'guardian')
y, ax, z, lum = t.y, t.ax, t.z, t.lum
red = ((t.hue < 28) | (t.hue > 345))*smooth(.5, .65, t.sat)*smooth(.16, .28, t.val)
patch = smooth(28, 34, t.hue)*(1-smooth(55, 62, t.hue))*smooth(.45, .6, t.sat)
olive = smooth(52, 62, t.hue)*(1-smooth(175, 195, t.hue))*smooth(.05, .09, t.sat)*smooth(9, 16, lum)
neutral = (1-olive)*(1-red)*(1-patch)

# the white cloth of the Guardian: black, with a dull sheen on the folds
white = neutral*smooth(62, 80, t.near)
dark = neutral*(1-smooth(62, 80, t.near))
ridge = np.clip((lum-t.local)/90, 0, .5)
t.paint(BLACK*(np.clip(lum/120, .35, 1.5)**1.6)[..., None]+(ridge*60)[..., None], white)
t.paint(WEB*np.clip(lum/30, .3, 2.6)[..., None], dark)
# The Guardian insignia peeks out as a gold crescent above the elbow.
t.paint(BLACK*t.shade[..., None], patch*t.body*(ax > .15)*(y > .86))

# dark steel where the plates were olive; edges are worn bright, faces carry fine scratches
edge = np.clip((lum-t.near)/14, 0, 1)
scratch = smooth(.70, .82, noise(2, 21))*smooth(.5, .7, noise(32, 23))
def steel(mask, col, med=None, helmet=False):
    t.dye(mask, col, gamma=1.3, lo=.3, hi=1.9, med=med)
    wear = np.clip(edge*.55+scratch*.35, 0, .7) if helmet else np.clip(edge*.46+scratch*.17, 0, .6)
    t.paint(HELMET_CHROME if helmet else CHROME, mask*wear*smooth(20, 45, lum))
# The helmet shares this atlas. Keep its original paint under the shell pass.
red_med = np.median(lum[red > .6]) if (red > .6).any() else 60
steel(olive*~t.body, HELMET_STEEL, med=66, helmet=True)
steel(red*~t.body, C(58, 63, 72), med=red_med, helmet=True)
steel(olive*t.body, STEEL, med=62)
steel(red*t.body, STEEL_D, med=red_med)
# knee and elbow pads
knee = t.body*dark*(z > .025)*band(y, .34, .43)*(ax > .03)*(ax < .15)*smooth(22, 34, lum)
steel(knee, STEEL_D, med=48)

# gloves and boots
glove = t.body*(ax > .3)*smooth(.93, .97, t.uf)*(y < .75)
t.paint(BLACK*.95*np.clip(t.shade, .6, 2.2)[..., None], glove)
boot = t.body*(1-smooth(.150, .156, y))
t.paint(BLACK*.85*np.clip(lum/np.maximum(t.local, 6), .55, 2.4)[..., None], boot)
steel(t.body*band(y, .02, .075)*(z > .04), STEEL_D, med=25)   # toe caps

# Project each linkage in one plane. Adjacent runs share the same pivot,
# including at the elbow where the two bone-local frames disagree.
def brace(region, horizontal, pivots, width):
    u, v = horizontal[region], y[region]
    rgb = t.out[region]
    def layer(col, mask):
        rgb[:] += (col-rgb)*mask[:, None]

    for i, ((u0, v0, _), (u1, v1, _)) in enumerate(zip(pivots, pivots[1:])):
        du, dv = u1-u0, v1-v0
        length = np.hypot(du, dv)
        run = ((u-u0)*du+(v-v0)*dv)/length
        across = ((v-v0)*du-(u-u0)*dv)/length
        span = band(run, 0, length, .001)
        d = abs(across)
        layer(rgb*.24, span*(1-smooth(width*1.15, width*1.65, d)))
        layer(C(15, 17, 20), span*(1-smooth(width, width+.003, d)))

        def cylinder(w, col, mask):
            k = np.clip(across/w, -1, 1)
            light = .35+.67*np.sqrt(1-k*k)-.19*k
            glint = 54*np.exp(-((k+.34)/.19)**2)
            layer(col*light[:, None]+glint[:, None], mask*(1-smooth(w-.001, w+.001, d)))

        # A fixed upper link, then a polished ram sliding into a sleeved cylinder.
        moving = i == len(pivots)-2
        if moving:
            cylinder(width*.59, CHROME, span)
        lip = length*.53 if moving else .018
        cylinder(width, STEEL, band(run, lip, length, .001))
        cylinder(width*1.16, WEB, band(run, lip-.004, lip+.010, .001))
        cylinder(width*1.12, STEEL*1.32, band(run, lip, lip+.006, .001))

    for pu, pv, r in pivots:
        d = np.hypot(u-pu, v-pv)
        bevel = np.clip(1+.48*(v-pv)/r, .48, 1.5)
        layer(C(15, 16, 19), 1-smooth(r+.002, r+.005, d))
        layer(STEEL*bevel[:, None], 1-smooth(r-.001, r+.001, d))
        layer(CHROME*bevel[:, None], band(d, r*.61, r*.81, .001))
        layer(WEB, 1-smooth(r*.44, r*.55, d))
        layer(STEEL_D, 1-smooth(r*.17, r*.28, d))
    t.out[region] = rgb

# Terminate on the thigh below the cargo pocket instead of striping its flap.
leg = t.body & (y < .55) & (ax > .135-.064*y) & (ax < .18)
brace(leg, z, [(.006, .503, .018), (.019, .373, .025), (-.018, .171, .018)], .016)
arm = t.body & (y > .69) & (y < .961) & (ax > .267+.75*(.833-y))
brace(arm, z, [(-.033, .929, .015), (-.014, .843, .020), (.045, .732, .015)], .014)
front = t.body & (z > .055) & (ax < .114) & (y > .79)
brace(front, ax, [(.078, .971, .016), (.057, .837, .016)], .015)

# Inset amber strips follow the slope of the shoulder caps.
def mark(mask):
    t.paint(ORANGE*np.clip(t.shade, .75, 1.25)[..., None], mask)
cap = t.body*smooth(1.039, 1.043, y+.45*(ax-.18))
t.paint(WEB, cap*band(ax, .143, .187, .001)*band(z, -.022, .001, .001))
mark(cap*band(ax, .149, .181, .001)*band(z, -.017, -.005, .001))
mark(t.body*(z < -.05)*band(y, .945, .954, .0015)*(ax < .027))

# helmet: steel shell
h = t.helmet*1.0
t.dye(h*(1-patch)*smooth(10, 22, lum), HELMET_STEEL, gamma=1.1, lo=.35, hi=1.8)
t.paint(HELMET_CHROME, h*np.clip(edge*.5+scratch*.3, 0, .6))
mark(h*band(t.y, -.004, .008, .0015)*(t.ax > .055)*band(t.z, -.03, .01, .002))
t.save('xo_direwolf', 'xo_direwolf_guardian_clr.png', 13)
