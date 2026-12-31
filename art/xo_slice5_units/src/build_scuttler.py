"""Scuttler body maps. Run python src/build_scuttler.py, then review in shots.py."""
import numpy as np
from paint import Atlas, C, Y, band, edt, gf, mix, noise, save, smooth, van

A = Atlas('serv')
rgb, al = van('servitor')
em, ea = van('servitor', '_EmissionMap')
lum = rgb @ Y
r, g = rgb[..., 0], rgb[..., 1]
cy = smooth(1.8, 3, g/np.maximum(r, 6))*smooth(120, 200, g)
vis = em.max(-1)/255
vis = np.maximum(vis*(vis > .25), cy)
del em, r, g, rgb


def islands(*points):
    # Sample the original 800 px UV guide, so island numbering can change.
    return np.isin(A.isl, [A.isl[int(v*2.56), int(u*2.56)] for u, v in points])


legs = islands((60, 560), (570, 600))
cap = islands((660, 180), (322, 40))
plate = (legs | cap)*smooth(20, 32, lum)*(1-cy)
R = np.hypot(A.x, A.z)
fine = gf(lum, .65)
contrast = fine/np.maximum(gf(lum, 14), 6)
T = np.clip(fine/np.where(legs, np.float32(50), np.float32(36)), .45, 1.45)
grain = noise(5, 3)
wear = noise(22, 2)

# Preserve the dark channels. Let the original bevels catch a little more light.
out = lum[..., None]*C(.98, 1, 1.055)
paint = plate > .5
edge = np.clip(1-edt(paint).astype(np.float32)/26, 0, 1)*plate
lip = smooth(1.09, 1.38, contrast)
shade = T**1.13*(.945+.085*noise(90, 1))
yellow = mix(C(160, 113, 22)*shade[..., None], C(182, 149, 73)*T[..., None], lip*.54)
out = mix(out, yellow, plate)
haz = legs*paint*(band(R, .285, .315, .0015)+band(R, .345, .375, .0015)
                  + band(R, .405, .50, .0015))
out = mix(out, C(22, 22, 24)*np.clip(T, .7, 1.3)[..., None], haz)
del yellow, shade, R, T, paint

# Oxide stays inside the joint line. Small flakes expose a dark undercoat
# with a narrow steel glint on the high side, including the raised ribs.
pit = .49*wear+.35*grain+.16*noise(2, 4)
rust = smooth(.46, .74, edge*(.34+pit))*plate
out = mix(out, C(88, 42, 19)*(.65+.65*grain)[..., None], rust*(1-.65*haz))
dirt = (1-smooth(.62, .99, contrast))*(.1+.23*wear)*(legs | cap)
out *= (1-dirt)[..., None]
exposed = np.maximum(edge, .78*lip*plate)
flake = smooth(.785, .86, pit+.22*exposed)*smooth(.14, .52, exposed)
out = mix(out, C(45, 40, 35), flake)
glint = smooth(.85, .91, pit+.22*exposed)*flake*(.4+.55*lip)
out = mix(out, C(136, 130, 113), glint)
del pit, rust, edge, dirt, flake, glint, exposed, plate, haz, lip, contrast

# Shell coordinates in mm, measured from the centre of the rear hatch.
# The stripe follows the crown over the ribbing and stops at both moulded rims.
head = (A.y > .70) & ~cap & (A.z < .050)
x, y, z = (p[head]*1000 for p in (A.x, A.y, A.z))
y -= 832.5
rad = np.hypot(x, y)
shell = out[head]
value = fine[head]
side = band(z, -84, 31, 1.1)
shell *= 1 + side[:, None]*C(.23, .24, .26)
width = 28+12*smooth(-78, 20, z)
dist = np.abs(x)-width
stripe = side*smooth(48, 62, y)*(1-smooth(-.6, .6, dist))
rib = np.clip(.34+value/49, .38, 1.32)
nick = smooth(.72, .87, .6*wear[head]+.4*grain[head])*smooth(-6, 0, dist)
shell = mix(shell, C(161, 113, 22)*rib[:, None], stripe*(1-nick))
shell = mix(shell, C(13, 14, 16)*rib[:, None], side*band(dist, 0, 3, .5)*(y > 48))

# Three guarded arcs distinguish the back from the single circular eye.
rear = 1-smooth(-90, -87, z)
theta = np.arctan2(x, y)
sector = np.cos(3*theta)
seat = band(rad, 42, 76, .9)*rear
metal = np.clip(value/12, .43, 1.25)
shell = mix(shell, C(35, 38, 42)*metal[:, None], rear)
shell = mix(shell, C(9, 10, 12)*metal[:, None], seat)
shell = mix(shell, C(68, 70, 71)*metal[:, None], rear*band(rad, 39, 42, .65))
guard = rear*band(rad, 63, 75, .7)*smooth(-.92, -.85, sector)
# A bevel and a few small chips tie the new paint to the worn body.
bevel = 1+.17*band(rad, 72.8, 75, .6)-.27*band(rad, 63, 65.2, .6)
chips = smooth(.71, .86, .6*wear[head]+.4*grain[head])*smooth(71, 75, rad)
shell = mix(shell, C(148, 101, 19)*(metal*bevel)[:, None], guard*(1-chips))
arc = rear*band(rad, 49, 55, .8)*smooth(-.66, -.57, sector)
out[head] = mix(shell, C(119, 43, 6), arc)

# Separate the lens from the dimmer thrusters. Keep headroom for daylight
# diffuse added to emission in the game's gamma-space material.
out = mix(out, C(21, 14, 3), vis)
emission = vis[..., None]*C(164, 71, 6)
eye = (A.z > .10) & (A.y > .70)
lens_r = np.hypot(A.x[eye], A.y[eye]-.8325)
core = 1-smooth(.002, .018, lens_r)
emission[eye] = vis[eye, None]*(C(224, 96, 7)+core[:, None]*C(9, 74, 34))
emission[head] += arc[:, None]*C(104, 35, 2)

# Nearest painted texel in the UV gutters, shared by both colour and light.
iy, ix = edt(~A.cov, return_distances=False, return_indices=True)
save(out[iy, ix], al, 'xo_scuttler_clr')
save(emission[iy, ix], ea, 'xo_scuttler_em')

