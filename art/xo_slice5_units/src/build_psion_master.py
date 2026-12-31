"""Psion Master. Run with python src/build_psion_master.py, review with shots.py."""
from scipy.ndimage import uniform_filter
from paint import *


def diffuse(a, radius):
    # Two boxes give a soft falloff even at broad radii.
    return uniform_filter(uniform_filter(a, radius), radius)


def suit():
    a = Atlas('psyp')
    rgb, alpha = van('psyon_large_armoured_purple')
    r, g, b = rgb.transpose(2, 0, 1)
    y, x, z = a.y, a.ax, a.z
    plate = smooth(1.35, 1.7, (r+b)/2/np.maximum(g, 5))*smooth(28, 46, b)
    # Retain the Leader's baked lighting across each plate. Exclude the
    # undersuit from the local average so the borders don't acquire a halo.
    mask = (plate > .5).astype(np.float32)
    base = diffuse(b*mask, 119)/np.maximum(diffuse(mask, 119), .02)
    shade = np.clip(gf(b, .6)/np.maximum(base, 12), .22, 1.55)
    relief = gf(b, .65)/np.maximum(diffuse(b, 17), 9)
    bevel = smooth(1.08, 1.35, relief)*plate
    recess = smooth(.94, .68, relief)*plate
    rim = gf(1-plate, 4)*plate
    grit, fleck = noise(21, 21), noise(4, 22)
    # Dirt collects below lips and in channels. Vary the amount along
    # the edge, with more accumulated on the lower legs and breast seams.
    wash = diffuse(recess + 1.6*rim, 23)
    soil = np.clip((wash*1.65 + rim*.8 + recess*.42)*(.6 + grit)
                   + .16*smooth(.42, .08, y), 0, .88)
    ivory = C(132, 129, 126)*np.minimum(shade**1.16, 1.32)[..., None]
    ivory = mix(ivory, C(66, 55, 53)*shade[..., None], soil)

    # Full pauldrons, a taper on the breast and spine, belt and greaves.
    shoulder = np.isin(a.isl, [57, 90, 100])
    spine = band(x, -1, .028 + .15*np.clip(y-.82, 0, .12), .002)*(y > .60)
    purple = np.maximum.reduce([shoulder.astype(np.float32), spine,
                                band(y, .60, .645, .002), band(y, .235, .275, .002)])
    # Violet falls into ink at the lower flange and at panel breaks.
    flange = shoulder*smooth(.94, .85, y)
    violet = C(43, 21, 62)*(shade**1.42*(1-.35*flange))[..., None]
    violet = mix(violet, C(15, 9, 23), np.clip(.85*soil + .45*recess, 0, .88))
    violet = mix(violet, C(87, 65, 103)*shade[..., None], bevel*(.34+.42*grit))
    key = np.clip(gf(purple, 2.2)*(1-purple)*2.5, 0, 1)
    enamel = mix(mix(ivory, C(36, 27, 44), key*.86), violet, purple)

    # Intermittent exposed metal on raised edges, not stippling on flats.
    chips = smooth(.53, .69, .58*fleck+.42*grit)*np.clip(bevel*1.6 + rim*2.7, 0, 1)
    enamel = mix(enamel, C(61, 55, 59)*shade[..., None], chips*.94)
    # Tapered paired cuts across the leading shoulder, breast and knee.
    # Work in metres so a cut spans every UV seam on its path.
    def score(u, v, length, slope, width, where):
        nonlocal enamel
        d = v-slope*u
        w = width*np.maximum(0, 1-(u/length)**2)
        def stroke(offset):
            return smooth(w+.0007, w-.0007, abs(d-offset))*where*(w > 0)
        enamel = mix(enamel, C(156, 146, 132), stroke(-.0016)*.68)
        enamel = mix(enamel, C(36, 30, 34), stroke(0)*.91)
    lead = shoulder & (a.x < 0) & (z > -.034)
    score(x-.191, y-.943, .048, -.74, .00165, lead)
    score(x-.203, y-.943, .031, -.67, .0010, lead)
    score(x-.077, y-.878, .036, .58, .00125, (a.x > 0) & (z > .09))
    score(x-.136, y-.354, .029, -.58, .0014, (a.x < 0) & (z > .02))
    out = mix((rgb@Y)[..., None]*C(.74, .72, .84), enamel, plate)
    save(pad_out(out, a.cov), alpha, 'xo_psion_master_suit_clr')


def body():
    a = Atlas('psyb')
    rgb, alpha = van('psyon_large_red')
    r, g, b = rgb.transpose(2, 0, 1)
    red = smooth(1.7, 2.3, r/np.maximum(g, 5))*smooth(40, 70, r)
    out = mix(rgb, C(46, 22, 64)*np.clip(r/150, .2, 1.5)[..., None], red)
    skin = (a.isl == 1) | (a.isl == 2) | (a.isl == 4)
    # Keep the original freckles, creases and brow relief. Roll off the
    # upper mids before the rear of the skull catches the sun.
    lum = rgb@Y
    detail = (gf(lum, .85)/np.maximum(diffuse(lum, 42), 12))[skin]
    l = lum[skin]
    x, y, z = a.ax[skin], a.y[skin], a.z[skin]
    value = l*np.clip(detail, .5, 1.12)**.82
    value = np.minimum(value, 101+46*np.tanh((value-101)/60))
    value *= 1-.15*smooth(1.16, 1.26, y)*smooth(.13, -.04, z)
    bone = value[:, None]*C(1.04, .996, .93)
    # Bruised sockets and ink-dark folds framing the mandibles.
    face = smooth(.083, .132, z)*smooth(.91, .97, y)
    orbit = face*band(y-.19*x, 1.004, 1.06, .012)*band(x, .008, .076, .012)
    mouth = face*band(y, .936, 1.004, .011)*smooth(.071, .032, x)
    hollow = np.clip(orbit*.74 + mouth*.62, 0, 1)*smooth(1.14, .68, detail)
    bone = mix(bone, value[:, None]*C(.39, .24, .38), hollow)
    bone *= (1-.23*mouth-.16*orbit)[:, None]

    # The skull stays bone-white, without a painted mark: the coordinator asked for it.
    out[skin] = bone
    out[a.isl == 3] *= C(.50, .38, .62)
    save(pad_out(out, a.cov), alpha, 'xo_psion_master_body_clr')


if __name__ == '__main__':
    suit()
    body()

