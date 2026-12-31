"""Sentinel: worn light grey-blue, a few off-white panels. python build_sentinel.py"""
from exo_base import *

s = Suit(plate=C(115, 128, 139), under=C(46, 50, 54))
t, y, ax, z = s.t, s.y, s.ax, s.z

# Compress the bright flecks baked into the green paint. Keep the recesses
# and reserve bare steel for raised edges, particularly on the helmet and hips.
shade = np.minimum(s.lum, 41) + .22*np.maximum(s.lum-41, 0)
t.paint(s.PLATE*np.clip(shade/36, .35, 1.28)[..., None], s.plate)

# Follow the lower lip of the breastplate up towards the armpits. The ribs
# and the small central abdominal plate belong to the blue-grey shell.
lip = .930 + .76*np.maximum(ax-.042, 0)
breast = band(y, lip, 1.058, .004)*smooth(.032, .046, z)*(1-smooth(.113, .123, ax))
caps = smooth(.111, .119, ax)*smooth(.982, .990, y)
pale = C(175, 174, 166)*np.clip(shade/37, .68, 1.07)[..., None]
t.paint(pale, np.maximum(breast, caps)*s.plate)

# The vanilla shoulder insignia has yellow ink over a dark backing.
# Retain its stamped detail in the same cool metal as the fasteners.
badge = (ax > .11)*(y > .98)*smooth(.24, .45, t.sat)*(t.hue < 64)
t.paint(C(112, 123, 130)*np.clip(t.lum/93, .48, 1.3)[..., None], badge)

# Distance along each forearm in elbow-to-wrist units. Carry the rubber
# cuff onto the fingers, leaving the raised knuckle guards a darker steel.
arm = (ax > .17)*(y < .98)
wrist = arm*smooth(.90, .95, s.uf)
flex = arm*(1-smooth(31, 37, s.lum))*smooth(.55, .7, s.ue)
rubber = np.maximum(wrist, flex)*s.plate
t.paint(C(60, 67, 72)*np.clip(shade/32, .48, 1.45)[..., None], rubber)

# Short, broken rubs along the ridges, without scattered paint dots.
rim = np.clip(s.plate-flt(s.plate*255, ImageFilter.MinFilter(7))/255, 0, 1)
wear = np.maximum(.60*rim, .48*s.edge*s.plate)*(.24+.76*smooth(.32, .74, noise(16, 73)))
t.paint(C(170, 174, 175), wear*(1-.83*rubber))
s.dirt(.83)

# Painted blue glass, shaded under the brow and at the lower seal.
glass = s.orange*s.head
light = .67+.34*smooth(1.145, 1.24, y)-.18*smooth(1.24, 1.27, y)
light *= np.clip(.53+s.lum/145, .68, 1.23)
t.paint(C(81, 132, 156)*light[..., None], glass)
t.paint(C(158, 187, 198), glass*smooth(92, 130, s.lum)*.47)
s.save('xo_sentinel')
