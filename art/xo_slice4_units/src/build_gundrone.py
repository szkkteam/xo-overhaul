"""Paint the heavy cyberdrone's original UVs. Run after posmap.py."""
import numpy as np
from PIL import Image
from paint import Atlas, GEO, TEX, Y, band, gf, mix, save, smooth, van

BROWN = (106, 76, 53)
EDGE = (197, 155, 117)
RED = (214, 36, 24)
RED_EDGE = (255, 103, 55)
GASKET = (34, 21, 17)
# Both body shaders multiply by green (.54, .86, .29). Keep red at full
# output and spend the remaining headroom on a warm core, never on blue.
HOT = (255, 87, 9)


def upper(a):
    x, z = a.ax, a.z
    # The raised fins have their own UVs. Follow their sweep and taper the
    # inlays to points before the tips. All distances are in bind-pose metres.
    fin = np.isin(a.isl, (3, 65))
    t = np.clip((z + .15) / .50, 0, 1)
    inner = .151 - .034*t
    outer = .252 - .021*t - .105*t**3
    d = np.minimum.reduce([x - inner, outer - x, z + .155 - .32*(x - inner), .346 - z])
    blade = smooth(-.002, .002, d) * fin
    rim = band(d, -.007, .001, .0015) * fin
    # A recessed luminous edge along the inside of each red panel.
    width = .027 - .009*t - .016*smooth(.23, .304, z)
    rail = band(x - inner, .005, .005 + width, .002) * band(z, -.125, .304, .004) * fin
    # Follow the end of the last rib with a shallow V across the brow.
    brow = (a.isl == 44)
    cut = z - .29 + .32*x
    nose = np.maximum(a.isl == 58, smooth(-.002, .002, cut)*brow)
    rim += band(cut, -.008, 0, .002)*brow
    return np.maximum(blade, nose), rim, rail


def lower(a):
    # The two small mandibles are complete plates. Continue their colour
    # up the outer cheeks, stopping short of the sockets and side pods.
    jaw = np.isin(a.isl, (124, 156))
    d = np.minimum(a.z - .297 - .16*(a.y - .68), a.y - .533 - .26*a.ax)
    cheek = (a.isl == 24)
    red = np.maximum(jaw, smooth(-.002, .002, d) * cheek)
    rim = band(d, -.007, .001, .0015) * cheek
    return red, rim, None


def body(part, masks):
    mat = f'cyberdrone_{part}_heavy'
    a = Atlas('gun_' + part)
    rgb, alpha = van(mat)
    lum = rgb @ Y
    # Keep dark joints, coloured inserts and the source's own sculpted light.
    neutral = 1 - smooth(30, 47, np.ptp(rgb, axis=-1))
    shell = gf(neutral * smooth(68, 122, lum), .7)
    shade = np.clip((.7*lum + .3*gf(lum, 4)) / 174, .32, 1.24)
    # Don't turn the AO falloff around sockets into a bright outline.
    local = lum / np.maximum(gf(lum, 8), 20)
    bevel = smooth(1.08, 1.33, local) * smooth(96, 182, lum)
    bevel = np.maximum(bevel, smooth(188, 233, lum))
    red, rim, rail = masks(a)
    paint = mix(BROWN, RED, red) * shade[..., None]
    paint = mix(paint, mix(EDGE, RED_EDGE, red), .88*bevel)
    paint = mix(paint, GASKET, .9*rim)
    if rail is not None:
        rail *= shell
        e, ea = van(mat, '_EmissionMap')
        native = np.clip(e.max(-1) / 206, 0, 1)**.65
        paint = mix(paint, RED_EDGE, np.maximum(rail, native))
        # A soft red reflection stays on each inlay. The lower lip of
        # the brow catches the eye's light when seen from above.
        spill = .92*gf(rail, 17)*red*shell
        lip = .54*(a.isl == 58)*smooth(1.015, .92, a.y)*shell
        hot = np.maximum(native, rail)[..., None]*HOT
        bounce = np.maximum(spill, lip)[..., None]*(255, 25, 4)
        save(np.maximum(hot, bounce), ea, 'xo_gundrone_upper_em')
    # Unity (gamma space, like the game) shows paint far brighter than Blender: dark brown must start dark.
    paint = paint*(1-(1-red)[..., None]*(1-np.array([.62, .57, .52], np.float32)))*(1-red[..., None]*(1-np.array([.84, .66, .66], np.float32)))
    out = mix(rgb * np.array([.80, .74, .70], np.float32), paint, shell)
    save(out, alpha, f'xo_gundrone_{part}_clr')


def lights():
    rgb, alpha = van('cyberdrone_lower_emis')
    v = np.clip((rgb @ Y) / 176, 0, 1)
    save(v[..., None]*(221, 39, 16), alpha, 'xo_gundrone_glow_clr')
    # This material has no vanilla emission texture. The lens and hoses
    # share the shader, so retain their value differences in the hot core.
    glow = mix((206, 15, 3), (255, 56, 6), smooth(.07, .66, v))
    # The eye occupies a separate disc on the 2048 map. The outer ring
    # and individual ticks stay crimson around a hotter central lens.
    y, x = np.ogrid[:v.shape[0], :v.shape[1]]
    radius = np.hypot(x - 1975, y - 892)
    core = 1 - smooth(6, 14, radius)
    eye = mix((255, 42, 5), (255, 86, 9), core)
    glow = mix(glow, eye, 1 - smooth(57, 65, radius))
    save(glow, alpha, 'xo_gundrone_glow_em')

    # Native 256px transparent engine sprites encode intensity in alpha.
    for name, prop in [('clr', '_MainTex'), ('em', '_EmissionMap')]:
        fx = Image.open(GEO/f'van_cyberdrone_engine_fx{prop}.png').convert('RGBA')
        al = np.asarray(fx.getchannel('A'))
        save(mix((210, 19, 3), HOT, al.astype(np.float32)/255), al, f'xo_gundrone_fx_{name}')


if __name__ == '__main__':
    body('upper', upper)
    body('lower', lower)
    rgb, alpha = van('cyberdrone_organic')
    save((rgb @ Y)[..., None]/110 * np.array([92, 58, 50])*1.15, alpha, 'xo_gundrone_organic_clr')
    lights()
