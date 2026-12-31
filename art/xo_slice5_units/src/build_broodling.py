"""Broodling: pale biter with a pink back line, child of the Brood Mother. UV layout and vanilla alpha kept. Colours are made for gamma space: judge them with src/shots.py or Unity.   python src/build_broodling.py"""
from paint import Atlas, C, Y, mix, np, pad_out, save, smooth, van

A = Atlas('biter')
rgb, alpha = van('biter_clr')
lum = rgb @ Y
up = A.nrm[..., 1]
top = smooth(0, .5, up)

# Keep the vanilla bevels and scratches. Roll bright texels into a warm ivory
# shoulder so that a sunlit rim still has headroom in the battle camera.
tone = np.maximum(lum / 72, .15) ** .8
bright = np.maximum(tone - 1, 0)
tone = np.minimum(tone, 1) + bright / (1 + 1.9 * bright)
shell = C(164, 151, 136) * (tone * (.72 + .28 * top))[..., None]

# The five overlapping shields have separate outer faces. Follow their
# backward-tilting lips, not the cut edges of the UVs.
plates = np.isin(A.isl, [53, 55, 54, 57, 56])
lip = plates * smooth(.28, .82, -A.nrm[..., 2]) * smooth(.06, .48, up)
shell *= (1 + .16 * lip)[..., None]

# One dorsal marking in bind space. Taper it inside the forehead shield
# and last plate, leaving the face and the terminal barb unmarked.
ends = smooth(-.235, -.157, A.z) * smooth(.119, .073, A.z)
width = .018 * np.sqrt(ends)
stripe = plates * smooth(-.002, .002, width - A.ax) * smooth(0, .08, ends)
stripe *= smooth(-.06, .38, up)
pink = C(177, 47, 82) * (tone * (.80 + .20 * top))[..., None]
out = mix(shell, pink, .94 * stripe)

# Inner/outer leg segments, barbs and the paired mandibles. Keep the dark
# chitin cool and let its original highlights describe the cutting edges.
legs = [21, 22, 23, 24, 25, 27, 28, 30, 31, 34, 38, 39, 40, 41, 42,
        43, 45, 46, 47, 48, 49, 50, 51, 52]
jaws = [17, 18, 20, 26]
chitin = np.isin(A.isl, legs + jaws)
out[chitin] = C(96, 86, 88) * (tone[chitin] * (.82 + .18 * top[chitin]))[:, None]

save(pad_out(out, A.cov), alpha, 'xo_broodling_clr')
