"""Repaint the Plasma maps for the Ion pair. Run with python src/build_ion.py.
UV coordinates below are pixel centres in the output maps, origin at top left.
Emission colours are specified AFTER the material gain, before lit reflection.
"""
from common import C, gf, mix, np, save, smooth, van


def rifle(paint, u, v, light, white):
    # The recessed ring and the three vents use the main and glow materials
    # respectively. The old cyan bounce on the cell housings is suppressed.
    ring = (v > 835) & (v < 923)
    # The inside wall of the ring is visible at steep viewing angles.
    wall = (u > 790) & (u < 912) & (v > 588) & (v < 665)
    paint(wall * smooth(.18, .72, light), (44, 21, 6), (19, 14, 8),
          (207, 84, 13), 1.5)
    bore = (v < 145) & (u > 400) & (u < 770)
    paint(ring * smooth(.14, .8, light), (42, 18, 5), (24, 16, 9), (212, 87, 13), 1.5)
    paint(bore * smooth(.25, .75, light), (36, 16, 4), (29, 22, 16),
          mix(C(154, 52, 4), C(237, 133, 59), white), .9)
    paint((v > 925) * smooth(.3, .8, white), (59, 45, 28), (32, 29, 23),
          (237, 199, 157), .9)
    # Small rear sight.
    paint((v > 744) * (v < 820) * light, (37, 19, 6), (28, 21, 14), (218, 84, 15), 1.5)

    # Each bank unwraps across the crown, with the two exposed flanks at
    # opposite edges. Keep the borders orange around each individual window.
    x = np.abs(u - 117.75)
    strip = x < 32
    for lo, hi in [(186, 216), (218, 254), (256, 291), (293, 328), (331, 361)]:
        end = np.minimum(v - lo, hi - v)
        mask = strip & (end >= -1)
        core = smooth(3, 7, end) * smooth(3, 6, 28.5 - x) * smooth(5, 10, x)
        rim = smooth(.2, 2.4, end)
        paint(mask, mix(C(57, 25, 6), C(56, 49, 40), core), (26, 19, 12),
              mix((.38 + .62 * rim)[..., None] * C(205, 72, 5),
                  C(229, 198, 180), core), .9)

    # Lower bank is a single dark tray with a thin line just under its lip.
    seam = smooth(22, 24, x) * (1 - smooth(25, 27, x))
    shade = .67 + .33 * smooth(2, 22, x)
    paint(strip & (v >= 364) & (v < 545), shade[..., None] * C(24, 24, 24),
          shade[..., None] * C(36, 37, 38), seam[..., None] * C(111, 40, 4), .9)


def pistol(paint, u, v, light, white):
    # Recessed oval. Its wall gets 3.68x, the inset lens only 1.5x.
    paint((v > 1360) * smooth(.08, .68, light), (44, 18, 5), (21, 16, 11),
          (224, 90, 14), 3.68)
    paint((v > 1700) * smooth(.35, .9, white), (46, 37, 27), (32, 28, 21),
          (234, 187, 141), 1.5)
    # The small end pieces flank the three large rectangular sleeves.
    x = np.abs(u - 1024)
    paint((v < 890) * (x > 500) * smooth(.25, .85, light),
          (48, 21, 5), (30, 21, 11), (232, 90, 11), 1.5)
    # Soft lengthwise reflection on satin silver, with dark collars.
    flank = np.exp(-((x - 101) / 39)**2)
    silver = .52 + .37 * flank + .19 * (1 - smooth(110, 211, x))
    for lo, hi in [(648, 819), (828, 999), (1010, 1181)]:
        end = np.minimum(v - lo, hi - v)
        shade = silver * (.34 + .66 * smooth(7, 17, end))
        # Carry orange into the bevel to keep joints visible after mip filtering.
        lip = 1 - smooth(2, 9, end)
        paint((x < 234) & (end >= -3), shade[..., None] * C(49, 50, 50),
              shade[..., None] * C(117, 118, 119), lip[..., None] * C(182, 63, 6), 1.5)


def gun(kind, source, n, diffuse):
    prefix = f'{source}/{source}_'
    rgb, alpha = van(prefix + diffuse, n)
    emit, ea = van(prefix + 'emit', n)
    spec, sm = van(prefix + 'specular', n)
    ao = van(prefix + 'ao', n)[0][..., 0] / 255
    r, g = spec[..., 0], spec[..., 1]
    red = gf(smooth(1.5, 2.1, r / np.maximum(g, 8)) * smooth(90, 150, r), .5)
    # Preserve the original Ion smoothness byte for byte.
    gloss = mix(sm[..., None], (sm * .88)[..., None], red)[..., 0]
    detail = np.clip(sm / np.maximum(gf(sm, 5 * n / 1024), 20), .55, 1.35)
    shell = (.68 + .32 * ao) * detail * np.clip(r / 219, .78, 1.1)
    # The pistol's broad faces catch more of the key light than the rifle.
    shell *= 1.07 if kind is rifle else .91
    # Neutralize residual colour at mask edges. Keep vanilla dark grips,
    # lower the bright metal reflection at the muzzle and under the lamps.
    base = rgb.mean(-1) * (.8 + .2 * ao)
    metal = np.minimum(spec.mean(-1) * .79, 69) * (.69 + .31 * ao)
    colour = mix(base[..., None] * C(1, 1, .99), shell[..., None] * C(54, 54.6, 40), red)
    reflection = mix(metal[..., None] * C(1, 1, .99), shell[..., None] * C(34, 34.4, 27), red)
    emission = np.zeros_like(emit)

    def paint(mask, albedo, shine, glow, gain):
        for target, value in ((colour, albedo), (reflection, shine),
                              (emission, np.asarray(glow, np.float32) / gain)):
            target[:] = mix(target, value, mask)

    v, u = np.ogrid[:n, :n]
    kind(paint, u.astype(np.float32) + .5, v.astype(np.float32) + .5,
         emit.max(-1) / 255, emit.min(-1) / 255)
    out = 'xo_alien_ion_' + kind.__name__
    save(out + '_clr', colour, alpha)
    save(out + '_em', emission, ea)
    save(out + '_spec', reflection, gloss)


if __name__ == '__main__':
    gun(rifle, 'alien_plasma_rifle', 1024, 'diffuse_fusion')
    gun(pistol, 'alien_pistol', 2048, 'diffuse')
