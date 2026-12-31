"""Pale Reaper Alpha with raw pink membranes. Run python src/build_brood_mother.py."""
from paint import Atlas, C, Y, gf, mix, np, pad_out, save, smooth, van


def tint_horns(bone, atlas):
    # Bind-pose apex and fade distance in metres. Mirrored horns share a recipe.
    for islands, apex, length in (
        ((1,), (.000, 1.406, -.209), .148),
        ((24, 25), (.159, 1.306, -.311), .121),
        ((7, 20), (.337, 1.199, -.326), .115),
        ((2, 19), (.200, 1.073, -.449), .106),
    ):
        mask = np.isin(atlas.isl, islands)
        p = atlas.pos[mask]
        p[:, 0] = abs(p[:, 0] - .0055)
        d = np.linalg.norm(p - C(*apex), axis=1)
        tip = 1 - smooth(.012, length, d)
        bone[mask] = mix(bone[mask], C(82, 61, 55), tip)


def tint_belly(bone, atlas):
    # Three hazy forms beneath the ventral folds. Keep the centre of each
    # pale and leave a little more blood colour around its lower edge.
    mask = (atlas.isl == 15) & (atlas.ax < .14) & (atlas.y < .74)
    x, y, z = atlas.pos[mask].T
    x = abs(x - .0055)
    skin = bone[mask]
    for cx, cy, width, height, tilt in (
        (.048, .616, .034, .051, .27), (.000, .548, .032, .046, 0)
    ):
        v = (y - cy) / height
        u = (x - cx) / width - tilt * v
        radius = np.hypot(u, v)
        wash = 1 - smooth(.64, 1.58, radius)
        core = 1 - smooth(.12, 1.05, np.hypot(u, v - .17))
        skin = mix(skin, C(154, 72, 81), .54 * wash)
        skin = mix(skin, C(192, 151, 129), .67 * core)
    bone[mask] = skin


def main():
    atlas = Atlas('alpha')
    rgb, alpha = van('reaper_alpha')
    red, green = rgb[..., 0], rgb[..., 1]
    lum = gf(rgb @ Y, .55)
    # Preserve the source bevels and recesses. Roll off the bright ridges
    # gradually so the crown still has texture in the daylight view.
    light = np.maximum(lum / 68, .18) ** .85
    excess = np.maximum(light - 1.04, 0)
    light += excess / (1 + 1.85 * excess) - excess
    crease = smooth(1.5, 13, gf(lum, 6) - lum)
    light *= 1 - .16 * crease

    # Body-space colour variation continues over the shoulder and spine seams.
    x, y, z = atlas.x, atlas.y, atlas.z
    blush = .5 + .25 * np.sin(27*x + 19*y - 14*z) + .25 * np.sin(35*z - 31*y + 9*x)
    bone = mix(C(142, 131, 115), C(130, 110, 102), blush)
    tint_horns(bone, atlas)
    tint_belly(bone, atlas)
    bone *= light[..., None]

    # Let the red source pigment reach into shadowed joints. The narrow
    # exposed lines between abdominal plates are deeper than the leg tissue.
    raw = smooth(1.26, 2.36, red / np.maximum(green, 5)) * smooth(17, 58, red)
    raw = gf(raw, 1.15)
    rim = np.maximum(gf(raw, 5) - raw, 0)
    bone *= 1 - rim[..., None] * C(.18, .49, .43)
    flesh = mix(C(171, 53, 78), C(117, 43, 56), np.isin(atlas.isl, (3, 15)))
    flesh[atlas.isl == 12] = C(181, 56, 88)  # eyes
    flesh *= np.clip(gf(red, .65) / 118, .23, 1.45)[..., None]
    out = mix(bone, flesh, raw)
    save(pad_out(out, atlas.cov), alpha, 'xo_brood_mother_clr')


if __name__ == '__main__':
    main()
