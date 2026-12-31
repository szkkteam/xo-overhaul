"""Ripper on the Colossus body: rust-brown plates, amber visor (colour and glow), yellow stripes. python build_ripper.py"""
from paint import *

RUST = C(103, 66, 45)
IRON = C(69, 64, 58)
UNDER = C(29, 28, 27)
STEEL = C(165, 157, 145)
YELLOW = C(213, 159, 38)
AMBER = C(232, 129, 22)

t = Tex(TMP/'colossus_MainTex.png', 'colossus')
y, ax, z, lum = t.y, t.ax, t.z, t.lum
red = ((t.hue > 325) | (t.hue < 14))*smooth(.55, .7, t.sat)*smooth(.15, .3, t.val)
gold = smooth(28, 36, t.hue)*(1-smooth(55, 62, t.hue))*smooth(.5, .65, t.sat)*smooth(.3, .42, t.val)
other = (1-red)*(1-gold)

plate = smooth(30, 52, t.near)*other
under = (1-smooth(30, 52, t.near))*other
t.paint(UNDER*np.clip(lum/22, .2, 2.6)[..., None], under)

# Dark frame, exposed actuators and boots. Keep the oxide finish on the shells.
frame = (1-smooth(.132, .166, ax))*smooth(.705, .745, y)
elbow = band(y, .902, 1.004, .018)*smooth(.18, .22, ax)
knee = band(y, .303, .387, .012)*(1-smooth(-.04, .025, z))
iron = np.maximum.reduce([frame, elbow, knee, 1-smooth(.065, .12, y)])
base = RUST+(IRON-RUST)*iron[..., None]
shade = np.clip(lum/75, .25, 2.0)
t.paint(base*shade[..., None], plate)
del base

# Key oxidation to recessed seams and fasteners. Keep broad plate faces smooth.
grain = noise(2, 33)
patina = .45*noise(55, 31)+.35*noise(10, 35)+.20*grain
seam = smooth(2, 15, t.local-t.near)
oxide = (.12+.53*seam)*(.32+.68*patina)*(1-.55*iron)
t.paint(C(139, 65, 30)*shade[..., None], plate*oxide)
t.paint(t.out*(.91+.18*patina)[..., None], plate)
worn = smooth(3, 25, lum-t.near)*smooth(65, 110, lum)
t.paint(STEEL*np.clip(lum/123, .55, 1.4)[..., None], plate*worn*(.58+.38*grain))

# Continue the adjacent steel across the small vanilla lettering above the inset.
patch = t.out[301:323, 523:559]
mix = np.linspace(0, 1, patch.shape[1], dtype=np.float32)[None, :, None]
patch[:] = patch[:, :1]*(1-mix)+patch[:, -1:]*mix

# The workshop chest has a small brown inset with a rolled steel lip.
# Distance to the five edges of one mirrored half, in bind-pose metres.
front = (z > .090)*band(y, .985, 1.070)*(ax < .080)
h = y-1.029
edge = np.minimum.reduce([.026-h, .024+h, .062-ax,
                          .052-.82*ax-.57*h, .040-.60*ax+.80*h])
t.paint(C(23, 21, 19), front*smooth(-.005, -.002, edge))
t.paint(C(127, 108, 89), front*band(edge, -.0015, .0005, .0009))
t.paint(C(97, 60, 39)*(shade*(.85+.25*patina))[..., None], front*smooth(0, .002, edge))

# Three short slashes follow the curvature of each pauldron. A bounded
# stencil keeps paint off the shoulder insignia, hinges and fabric.
def slashes(u, v, where, pitch, height):
    s = u-.34*v
    dist = np.minimum(abs(s), abs(abs(s)-pitch))
    mark = band(v, -height/2, height/2, .0012)*(1-smooth(.24*pitch, .32*pitch, dist))
    enamel = np.clip(t.shade, .66, 1.13)*(.86+.18*grain)
    t.paint(YELLOW*enamel[..., None], where*mark*plate*(1-.8*worn))

# The arm under the lip occupies the same projected space on a separate island.
pauldrons = np.zeros_like(t.body)
pauldrons[1460:2020, 1300:1610] = True
u = .86*(ax-.231)-.51*(z-.005)
slashes(u, y-1.077-.30*u, pauldrons*(z > -.030), .027, .056)
slashes(ax-.112, y-.208, z > .001, .022, .042)

# Restrict both colour and light to the lens. Preserve orange marker lights.
visor = red*band(y, 1.20, 1.26)*(ax < .075)
t.paint(AMBER*np.clip(lum/81, .22, 1.4)[..., None], visor)
t.save('xo_ripper', 'xo_ripper_colossus_clr.png', 19)

# the glow map: only the red visor turns amber, the small orange lamps stay
e = np.array(Image.open(TMP/'colossus_EmissionMap.png').convert('RGBA'), np.float32)
# The 1024 px emission map shares UVs with the 2048 px albedo.
lens = e[316:358, 440:565, :3]
light = lens[..., 0]+.16*lens[..., 2]
lens[:] = np.clip(light[..., None]*C(1.02, .54, .065), 0, 255)
Image.fromarray(e.astype(np.uint8), 'RGBA').save(OUT/'xo_ripper/xo_ripper_colossus_emi.png', optimize=True)
