"""Warder: dark steel blue with off-white plates, more plate over the soft parts. python build_warder.py"""
from exo_base import *

s = Suit(plate=C(60, 75, 88), under=C(33, 37, 41))
t, y, ax, z = s.t, s.y, s.ax, s.z

# Closing the recessed bolts can spread their bright rims across the entire
# fastener. Match those fills to the surrounding steel, retaining real ridges.
filled = flt(smooth(2, 8, s.lum-t.lum)*255, ImageFilter.GaussianBlur(3))/255
base = np.clip(t.local, 28, 40)
lum = s.lum - filled*np.maximum(s.lum-base, 0)
lum = np.minimum(lum, 41) + .23*np.maximum(lum-41, 0)
s.edge *= 1-filled
steel = np.clip(lum/37, .44, 1.32)[..., None]
t.paint(s.PLATE*steel, s.plate)

# Overlapping abdominal lames above the web belt. Keep the elbow bellows,
# armpits and waist dark so flex material stays distinct from the shells.
trunk = (ax < .124)*band(y, .765, .91, .004)
biceps = (ax > .148)*(s.de < .063)*band(s.ue, .18, .68, .025)
soft = s.cloth*t.body*np.maximum(trunk, biceps)*smooth(15, 26, lum)
t.paint(s.PLATE*.91*np.clip(t.shade, .65, 1.22)[..., None], soft)
s.plate = np.clip(s.plate+soft, 0, 1)
for joint_y in (.797, .843):
    seam = y-joint_y-.24*ax
    t.paint(t.out*.53, trunk*s.plate*band(seam, -.007, 0, .0015))
    t.paint(t.out*1.19, trunk*s.plate*band(seam, 0, .003, .001))

# Cut the ceramic panels to the armour in bind space. A dark reveal runs
# under the bib and around the vambraces, leaving the wrist seals exposed.
ivory = C(180, 179, 170)
def panel(mask, inset, colour=ivory):
    area = mask*s.plate
    t.paint(t.out*.54, area*smooth(-.005, -.002, inset))
    t.paint(colour*np.clip(lum/38, .56, 1.12)[..., None], area*smooth(-.001, .002, inset))

bottom = .924 + .61*np.maximum(ax-.044, 0)
top = 1.027 - .48*np.maximum(ax-.061, 0)
panel(s.front*(ax < .135), np.minimum(np.minimum(y-bottom, top-y), .114-ax))
panel((ax > .106)*(ax < .253), np.minimum(y-.999-.12*(ax-.16), ax-.117))
panel((s.df < .091)*(ax > .213), .18*np.minimum(s.uf-.19, .804-s.uf))

# Subdued outer thigh armour and tapered shin guards below the knee cups.
leg = (ax < .196)*(ax > .016)
outer = ax-.089+.062*(y-.477)
panel(leg*(z > -.032), np.minimum(outer-.022, np.minimum(y-.439, .572-y)-.38*abs(outer-.05)), C(81, 94, 103))
shin = abs(ax-(.088+.053*(.37-y)))
panel(leg*(z > -.006), np.minimum(.054-shin, np.minimum(y-.205-.79*shin, .365-y)))

# Keep the vanilla shoulder insignia in subdued aluminium on slate.
badge = (ax > .12)*band(y, .97, 1.10, .004)*smooth(.26, .48, t.sat)*(t.hue < 65)
t.paint(C(133, 142, 145)*np.clip(t.lum/117, .36, 1.16)[..., None], badge)
s.wear(col=C(148, 153, 154), amount=.49)
s.dirt(strength=.79)
s.visor(C(72, 127, 149), C(161, 197, 207))
s.save('xo_warder')
