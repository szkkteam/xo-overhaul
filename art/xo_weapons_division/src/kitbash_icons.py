"""Fallback raws for the MK1 icons Codex image generation refused (moderation_blocked): pistol, shotgun, sniper, cannon.

Pistol/shotgun/sniper = the vanilla ballistic icon, recoloured to the Division grey and re-marked with alloy plates,
ochre ring, side panel and muzzle parts cut from our own generated heavy/SMG icons. Cannon = the Division heavy icon with a
new barrel, receiver and magazine. Canvas = 3x icon size. Then run finish_icons.py.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from finish_icons import H, V, load

RAW = H / 'icons/raw'
def rgba(a): return Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')
HV, SM = rgba(load(RAW / 'xo_division_heavy_mk1.png')), rgba(load(RAW / 'xo_division_smg_mk1.png'))
OUT = (22, 23, 23, 255)


def poly(src, pts, soft=1.0):
    """Cut a polygon out of a part sheet."""
    m = Image.new('L', src.size, 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(soft))
    im = src.copy(); im.putalpha(Image.fromarray(np.minimum(np.asarray(m), np.asarray(src.getchannel('A')))))
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return im.crop((min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2))


def backed(im, col=OUT):                              # fill see-through slots inside a cut part
    b = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    w, h = im.size; d.rectangle((w * .06, h * .15, w * .94, h * .85), fill=col); b.alpha_composite(im); return b


def put(dst, part, x0, y0, x1, y1, k=3, rim=0):       # box in icon pixels
    p = part.resize((round((x1 - x0) * k), round((y1 - y0) * k)), Image.LANCZOS)
    if rim:                                           # dark contact edge so the part sits on the gun
        pad = Image.new('RGBA', (p.width + 4 * rim, p.height + 4 * rim)); pad.paste(p, (2 * rim, 2 * rim))
        e = pad.getchannel('A').point(lambda v: 255 if v > 100 else 0).filter(ImageFilter.MaxFilter(2 * rim + 1)).filter(ImageFilter.GaussianBlur(.8))
        s = Image.new('RGBA', pad.size, OUT); s.putalpha(e)
        dst.alpha_composite(s, (round(x0 * k) - 2 * rim, round(y0 * k) - 2 * rim))
    dst.alpha_composite(p, (round(x0 * k), round(y0 * k)))


def plates(n):                                        # n slanted plates + ochre ring, from the heavy
    full = poly(HV, [(487, 200), (957, 200), (985, 203), (994, 345), (930, 345), (915, 330), (505, 318)])
    per, W = 155, full.width
    out = Image.new('RGBA', (W + per * (n - 3), full.height))
    out.paste(full, (per * (n - 3), 0))
    for i in range(n - 3):                            # prepend: left-of-gap part (plates 1-2) shifted left
        o = per * (n - 4 - i)
        m = Image.new('L', full.size, 0); ImageDraw.Draw(m).polygon([(0, 0), (150, 0), (190, full.height), (0, full.height)], fill=255)
        out.paste(full, (o, 0), m)
    return out


PANEL = poly(SM, [(782, 262), (800, 250), (870, 250), (890, 240), (1212, 240), (1230, 250), (1280, 250), (1280, 325), (870, 325), (840, 350), (795, 350), (782, 335)])
TRI = poly(HV, [(1643, 290), (1660, 273), (1810, 255), (1827, 270), (1827, 400), (1805, 408), (1655, 305)])
MUZ = backed(poly(HV, [(84, 243), (196, 243), (196, 306), (84, 306)]))
PL2 = poly(SM, [(320, 235), (335, 222), (728, 222), (728, 206), (762, 206), (762, 390), (728, 390), (728, 342), (335, 342), (320, 330)])


def vanilla(name, tint=(1.0, 1.02, 1.02), gain=1.0, gamma=1.0):
    im = Image.open(V / f'{name}.png').convert('RGBA'); a = np.asarray(im).astype(float)
    a[..., 3] = np.where(a[..., 3] < 90, 0, a[..., 3])           # drop halo; finish_icons adds the measured one
    l = a[..., :3] @ [.3, .55, .15]; l = 255 * (np.clip(l * gain, 0, 255) / 255) ** gamma
    a[..., :3] = np.clip(l[..., None] * np.array(tint), 0, 255)
    im = rgba(a); return im.resize((im.width * 3, im.height * 3), Image.LANCZOS)


def tick(im, x, y, w=1.6, h=8):
    ImageDraw.Draw(im).rectangle([v * 3 for v in (x, y, x + w, y + h)], fill=(176, 132, 66, 255))


def pistol():
    im = vanilla('ballistic_pistol', gain=1.12, gamma=.92)
    put(im, PL2, 86, 63, 172, 92, rim=2)
    tick(im, 199, 70)
    im.save(RAW / 'xo_division_pistol_mk1.png')


def shotgun():
    im = vanilla('ballistic_shotgun', gain=1.18, gamma=.88)
    put(im, plates(5), 96, 70, 279, 97, rim=2)
    put(im, MUZ, 22, 74, 62, 96, rim=1)
    put(im, PANEL, 288, 86, 362, 105, rim=1)
    put(im, TRI, 452, 109, 512, 150, rim=1)
    im.save(RAW / 'xo_division_shotgun_mk1.png')


def sniper():
    im = vanilla('ballistic_sniper', gain=.92)
    put(im, plates(3), 190, 88, 296, 121, rim=2)
    put(im, PANEL, 303, 101, 366, 116, rim=1)
    im.save(RAW / 'xo_division_sniper_mk1.png')


def cannon():
    P = 60                                            # extra canvas on the left
    im = Image.new('RGBA', (HV.width + P, HV.height)); b = HV.copy(); a = np.asarray(b).copy()
    recv = a[160:352, 1008:1018].mean(1)              # receiver shading, before the box goes away
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    kill = (xx < 455) | ((yy > 349) & (xx < 935)) | ((yy > 322) & (xx < 540)) | ((yy > 385) & (xx < 1237)) | ((yy > 470) & (xx < 1300))
    a[kill, 3] = 0
    a[215:352, 1012:1184, :3] = recv[55:, None, :3]; a[215:352, 1012:1184, 3] = 255
    a[352:392, 1000:1240, :3] = np.linspace(82, 60, 40)[:, None, None]; a[352:392, 1000:1240, 3] = 255
    d = ImageDraw.Draw(b := Image.fromarray(a, 'RGBA'))
    d.line((935, 392, 1240, 392), fill=OUT, width=7); d.line((1000, 352, 1240, 352), fill=(48, 49, 48, 255), width=5)
    d.rounded_rectangle((1030, 238, 1166, 300), 12, fill=OUT)                 # breech port with one big shell in it
    shell = poly(HV, [(1036, 245), (1152, 243), (1152, 270), (1036, 270)]).resize((122, 46), Image.LANCZOS); b.alpha_composite(shell, (1037, 246))
    box = poly(HV, [(955, 420), (975, 396), (1215, 396), (1237, 420), (1237, 675), (1220, 698), (972, 698), (955, 675)])
    mag = box.resize((222, 176), Image.LANCZOS)
    im.alpha_composite(mag, (P + 1000, 386)); im.alpha_composite(b, (P, 0))
    barrel = poly(HV, [(196, 246), (440, 246), (440, 297), (196, 297)]).resize((215, 100), Image.LANCZOS)
    im.alpha_composite(barrel, (P + 236, 222))
    brake = MUZ.resize((150, 146), Image.LANCZOS)
    im.alpha_composite(brake, (P - 50, 199)); im.alpha_composite(brake, (P + 98, 199))
    slv = poly(HV, [(196, 246), (246, 246), (246, 297), (196, 297)]).resize((60, 132), Image.LANCZOS)
    im.alpha_composite(slv, (P + 412, 206))
    im.save(RAW / 'xo_division_cannon_mk1.png')


if __name__ == '__main__':
    pistol(); shotgun(); sniper(); cannon()
