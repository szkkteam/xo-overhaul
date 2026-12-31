"""Repaint Fusion maps for the alien Mass guns. Run python src/build_mass.py."""
from common import *


def steel(lum, ao, up, rifle, k):
    n = len(lum)
    # Keep vanilla panel lines. Roll off thin, bright baked edges on the dark frame.
    local = gf(lum, 3*k)
    base = np.minimum(lum, local + 26 + 65*smooth(110, 190, local))
    values = [6, 14, 23, 31, 60, 85, 109] if rifle else [5, 11, 19, 26, 38, 53, 78]
    tone = np.interp(base, [0, 40, 85, 115, 170, 215, 255], values).astype(np.float32)
    grain = noise(n, 3*k, 2) - .5
    mottling = noise(n, 49*k, 1) - .5
    tone *= (.6 + .4*ao) * (1 + .06*grain + .09*mottling + .10*up)
    # Broad patches interrupt the edge catch. No individual bright flecks.
    patches = smooth(.69, .93, noise(n, 31*k, 8))
    rubbed = gf(smooth(12, 42, lum-local)*patches, 1.4*k)
    return (tone + 19*rubbed)[..., None]*C(.97, .99, 1.04)


def barrel(colour, p, nr, isl, ao, rifle):
    # The upper and lower shells have separate UV islands. End the straps
    # at their lips, leaving the central tube and the undercarriage untouched.
    upper, lower = (15, 21) if rifle else (4, 12)
    mask = (isl == upper) | (isl == lower)
    top = isl[mask] == upper
    y, z = p[mask, 1], p[mask, 2]
    up = nr[mask, 1]
    centres = (.43, .33, .23) if rifle else (.585, .525)
    width = .017 if rifle else .019
    # Slight inward rake at the crown mirrors the Mass inventory silhouettes.
    # The rifle's two rear lower straps sit on a much shallower ledge.
    bottom_y = np.where(z < .38, .0585, .042) if rifle else .050
    dy = y - np.where(top, .137 if rifle else .166, bottom_y).astype(np.float32)
    dz = z + np.where(top, .14, -.14).astype(np.float32)*dy
    offset = np.minimum.reduce([abs(dz-c) for c in centres])
    edge = width - offset
    face = smooth(-.0012, .0012, edge)
    under = smooth(-.010, -.001, edge)
    panel = colour[mask]*(1-.72*under[:, None])
    panel = mix(panel, C(9, 10, 13), smooth(-.003, -.001, edge))

    # Polished top lip, narrow side bevels and a shaded return under each strap.
    h = np.where(top, y-(.161 if rifle else .191), y-(.067 if rifle else .076))
    lip = band(h, -.006, -.0005, .002)
    bevel = band(edge, .0005, .0035, .0012)
    brushing = noise(len(isl), 4 if rifle else 8, 6)[mask] - .5
    light = 128 + 13*up + 30*lip + 20*bevel + 245*h + 8*brushing
    light *= .76 + .24*ao[mask]
    strap = light[:, None]*C(.96, .99, 1.04)

    # One countersunk fastener per half, with a bright lower rim.
    r = np.hypot(offset, dy)
    rim = 1-smooth(.0052, .0068, r)
    strap = mix(strap, C(93, 96, 101) - 74*np.clip(dy/.005, -1, 1)[:, None], rim)
    strap = mix(strap, C(22, 23, 26), 1-smooth(.0032, .0047, r))
    colour[mask] = mix(panel, strap, face)


def gun(kind, mesh, n, glow):
    rifle = kind == 'rifle'
    k = n//1024
    src = f'alien/fusion/alien_fusion_{kind}'
    lum = van(src+'_clr', n)[0] @ Y
    vis = van(src+'_em', n)[0].max(-1)/255
    ao = van(src+'_ao', n)[0][..., 0]/255
    p, nr, isl, cov = posmap(mesh, n)
    colour = steel(lum, ao, nr[..., 1], rifle, k)
    barrel(colour, p, nr, isl, ao, rifle)

    if not rifle:
        # Six knobs share cap and barrel UVs. Reflect a sky band in the
        # chrome and leave only a faint warm light in the recessed rings.
        knobs = (isl == 29) | (isl == 32)
        up = nr[knobs, 1]
        shine = 26 + 70*smooth(-.2, .8, up) + 77*band(up, .24, .52, .11)
        chrome = shine[:, None]*C(.98, .99, 1.02)
        colour[knobs] = mix(chrome, C(157, 151, 139), vis[knobs])
        vis[knobs] *= .12

    halo = np.clip(gf(vis, 6*k)*1.4, 0, 1)*(1-vis)
    colour += halo[..., None]*C(56, 49, 39)
    colour = mix(colour, C(222, 214, 195), vis)
    strength = vis + .08*halo
    if rifle:
        # At a steep viewing angle the overhanging shell hides most of the
        # emitter. Catch its warm reflection on the lip directly below.
        y, z = p[..., 1], p[..., 2]
        lip_y = .079 + .42*np.clip(.164-z, 0, .065)
        catch = (isl == 17)*band(z, .100, .457, .007)*smooth(-.009, -.001, y-lip_y)
        strength += .34*catch + .18*halo*(isl == 19)
    emission = strength[..., None]*C(*glow)

    # Extend painted edges into the gutters so filtered samples stay on steel.
    dist, nearest = edt(~cov, return_indices=True)
    pad = (~cov) & (dist <= 8*k)
    source = tuple(a[pad] for a in nearest)
    for suffix, pixels in (('clr', colour), ('em', emission)):
        pixels[pad] = pixels[source]
        save(f'xo_alien_mass_{kind}_{suffix}', pixels)


if __name__ == '__main__':
    gun('rifle', 'alien_fusion_rifle_lp__3', 1024, (74, 65, 50))
    gun('lmg', 'alien_fusion_lmg_lp', 2048, (103, 91, 71))
