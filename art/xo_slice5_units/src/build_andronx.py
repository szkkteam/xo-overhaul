"""Andronx. Run with python src/build_andronx.py, judge in gamma space."""
from paint import Atlas, C, Y, band, edt, mix, noise, np, rel, save, smooth, van


def build():
    atlas = Atlas('androl')
    rgb, alpha = van('andron_guard_blue_dark')
    em, em_alpha = van('andron_guard_blue_dark', '_EmissionMap')
    r, g, b = rgb.transpose(2, 0, 1)
    plate = smooth(1.45, 1.9, b / np.maximum(r, 5)) * smooth(26, 46, b)
    tone = rel(b, plate > .5, hi=3)
    optic = np.maximum(em.max(-1) / 255, smooth(170, 215, r) *
                       smooth(110, 150, g) * smooth(110, 60, b))
    # Work in bind space. Island numbers refer to the fixed androl UV unwrap.
    cov = atlas.cov
    part = atlas.isl[cov]
    ax, y, z = atlas.ax[cov], atlas.y[cov], atlas.z[cov]
    plate, tone, optic = plate[cov], tone[cov], optic[cov]
    lum = rgb[cov] @ Y
    del rgb, r, g, b, em
    bevel = smooth(1.30, 1.62, tone) * plate
    shade = np.minimum(tone, 1.50)

    # Retain the painted falloff. Break the satin finish only on raised lips.
    grain = noise(3, 340)[cov]
    fleck = noise(10, 341)[cov]
    wear = smooth(.58, .86, grain * .55 + fleck * .45) * smooth(1.10, 1.40, tone)
    steel = C(34, 38, 42) * (shade + .038 * (grain - .5))[:, None]
    out = mix(lum[:, None] * C(.62, .72, .74), steel, plate)
    out = mix(out, C(0, 111, 63), bevel * .94)
    out = mix(out, C(91, 107, 100), wear * plate * .52)
    glow = bevel * (.30 - .14 * wear)

    # A shallow inset behind each original stripe. Distances are in metres.
    # Mitre the ends of the breast V and stop the crest at the lens bezel.
    chest = np.maximum(abs(ax * .8 - (y - 1.045)) - .010,
                       ax + .33 * (y - 1.115) - .092)
    crest = np.maximum(ax - .010, 1.333 + .35 * ax - y)
    socket = np.hypot(ax, y - 1.347)
    crest = np.where(z > .10, np.maximum(crest, .011 - socket), crest)
    # Carry the short shoulder insert over the join onto the cap.
    cap = np.maximum(abs(z + .012) - .011, ax + .65 * abs(z + .012) - .170)
    d = np.select([part == 105, part == 3,
                   np.isin(part, (5, 6, 7, 19)) & (y > 1.10)],
                  [chest, crest, cap], default=1.)
    d = np.minimum(d, np.where(ax > .03, abs(y - .6125) - .0125, 1.))
    d = np.minimum(d, abs(y - .310) - .010)
    strip = smooth(.0015, -.0015, d) * plate
    key = smooth(.0045, .002, d) * plate
    out = mix(out, C(9, 15, 17), key * .87)
    out = mix(out, C(0, 122, 70) * (.8 + .2 * shade)[:, None], strip)
    glow = np.maximum(glow * (1 - key), strip * (.80 + .10 * smooth(0, -.005, d)))

    # The upper back shell sits between the collar and the exposed spine.
    # A low chevron let into a dark, chamfered vent echoes the breast plate.
    back = (part == 46) & (z < -.055)
    u, v = ax[back], y[back]
    h = v - 1.124 - .35 * np.maximum(u - .012, 0)
    edge = np.maximum(abs(h) - .018, u + .55 * abs(h) - .089)
    recess = smooth(.0016, -.0016, edge)
    panel = out[back]
    panel *= (1 - .61 * recess)[:, None]
    lip = band(edge, .0005, .003, .0012) * np.where(h < 0, .48, .15)
    panel = mix(panel, C(77, 89, 90), lip)
    light = smooth(.0015, -.0015, np.maximum(abs(h) - .0055,
                   u + .7 * abs(h) - .076)) * plate[back]
    out[back] = mix(panel, C(0, 107, 60), light)
    glow[back] = np.maximum(glow[back] * (1 - recess), light * .69)

    # Green cores retain headroom when diffuse and emission are added.
    out = mix(out, C(15, 143, 69), optic)
    emission = np.maximum(optic[:, None] * C(21, 174, 85),
                          glow[:, None] * C(0, 120, 67))

    # Share a nearest-covered-texel lookup across both maps. Alpha is vanilla,
    # including in the gutters that feed the smaller mip levels.
    index = np.empty(cov.shape, np.int32)
    index[cov] = np.arange(cov.sum(), dtype=np.int32)
    nearest = edt(~cov, return_distances=False, return_indices=True)
    lookup = index[nearest[0], nearest[1]]
    save(out[lookup], alpha, 'xo_andronx_clr')
    save(emission[lookup], em_alpha, 'xo_andronx_em')


if __name__ == '__main__':
    build()
