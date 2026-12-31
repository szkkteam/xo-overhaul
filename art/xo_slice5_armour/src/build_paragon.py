"""Paragon: near-black navy, worn silver edges, a few cold cyan lines. python build_paragon.py"""
from exo_base import *

SILVER = C(157, 165, 171)
CYAN = C(91, 166, 184)
s = Suit(plate=C(25, 32, 43), under=C(15, 17, 20))
t, y, ax = s.t, s.y, s.ax
# The filled luminance in Suit leaves rectangular highlights on dark paint.
lum = t.lum

# The vanilla gloss channel separates flexible joints (~16), painted shell
# (~44) and harder inserts (~88). Use it only as a stencil for the albedo.
with Image.open(TMP/'xenonaut_exosuit_SpecGlossMap.png') as spec:
    gloss = np.array(spec.getchannel('A').resize((N, N), Image.BILINEAR), np.float32)
    metal = np.array(spec.getchannel('R').resize((N, N), Image.BILINEAR), np.float32)
hard = smooth(57, 82, gloss)
shell = np.maximum(s.plate, smooth(25, 42, gloss)*smooth(12, 24, lum))
shade = np.clip(lum/37, .42, 1.45)
t.paint(s.PLATE*shade[..., None], shell)
t.paint(C(43, 51, 60)*shade[..., None], hard)

# Follow the original bevel highlights. Outlining every colour boundary
# also outlines fasteners and compression blocks on the flat panels.
ridge = flt(lum, ImageFilter.GaussianBlur(1.2))-flt(lum, ImageFilter.GaussianBlur(6))
bevel = smooth(1.5, 8, ridge)*smooth(34, 48, lum)
wear = np.maximum(.55*bevel, smooth(65, 110, metal))
wear *= .48+.34*smooth(.28, .74, noise(28, 73))
t.paint(SILVER, wear*shell)
# the worn silver rims of the last step: along the border of every plate, broken by chips
rim = np.clip(s.plate-flt(s.plate*255, ImageFilter.MinFilter(9))/255, 0, 1)
t.paint(SILVER, np.clip(rim*1.1+bevel*.5, 0, 1)*(.3+.6*smooth(.32, .7, noise(16, 75)))*shell)
badge = (ax > .12)*band(y, .99, 1.11)*smooth(44, 98, t.lum)
t.paint(C(79, 87, 94)*shade[..., None], np.maximum(s.patch, badge))
s.dirt(.7)

# Smoked glass with a narrow cold reflection just under the brow.
lens = s.orange*s.head
glass = np.clip(lum/78, .45, 1.35)*(.72+.42*smooth(1.155, 1.235, y))
t.paint(C(40, 78, 93)*glass[..., None], lens)
t.paint(CYAN*glass[..., None], lens*band(y-.14*ax, 1.203, 1.224, .003))

# Axial inset on each vambrace. Distance to the bone alone would colour
# entire patches wherever the curved shell follows a constant radius.
along = band(s.uf, .28, .70, .024)*(s.df < .08)*(ax > .22)
across = (ax-.2542)*.80+(y-.8326)*.60
s.line(along*(s.z > .025), np.abs(across-.016), CYAN, .005)
# Rear helmet identification tick remains visible above either pack.
s.line((s.z < -.045)*band(y, 1.192, 1.238, .003), ax, CYAN, .006)

# Brushed silver surfaces, so that the last step is read at a glance: shoulder caps, the upper breast
# plate and the outer half of the shins (Warder's white is on the forearms and across the chest).
grain = np.array(Image.fromarray((np.random.default_rng(91).random((N//2, N//64))*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
silver = C(188, 195, 204)*(np.clip(lum/40, .72, 1.12)*(.9+.2*grain)*(.95+.1*noise(64, 93)))[..., None]
z = s.z
caps = (ax > .108)*smooth(.978, .988, y)*(ax < .2)*(1-s.head)
chest = band(y, .982+.25*np.maximum(ax-.05, 0), 1.072, .004)*smooth(.02, .032, z)*(ax < .112)*(1-s.head)
centre = .088+.053*(.37-y)
shins = band(y, .135, .352, .004)*smooth(-.012, -.004, ax-centre+.006*(z < 0))*(ax < .24)
for mask in (caps, chest, shins):
    mask = mask*t.body
    edge = np.clip(mask-flt(mask*255, ImageFilter.MinFilter(11))/255, 0, 1)
    t.paint(silver, mask)
    t.paint(C(52, 60, 72), edge*.85)
    groove = smooth(3, 9, flt(lum, ImageFilter.GaussianBlur(5))-lum)
    t.paint(C(80, 88, 100), mask*groove*.7)
s.save('xo_paragon')
