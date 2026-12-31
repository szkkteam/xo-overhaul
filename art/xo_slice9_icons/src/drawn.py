"""The URSA's singularity gun, its cell and its plate, with the same kit as the other mech guns (art/xo_slice6_icons/src/mech_guns.py).
  python art/xo_slice9_icons/src/drawn.py [gun] [cell] [plate]"""
import sys, zlib
from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; sys.path[:0] = [str(R / 'art/xo_slice6_icons/src'), str(H / 'src')]
import workshop as WS, mech_guns as MG, gunkit
from mech_guns import *
from workshop import slab, inset, crop_out, STL, UL
from PIL import ImageDraw, ImageFilter
import hole as HO
FI.H = H; WS.O = H / 'icons'
FORGE, IRONB, OX, EDGE = (74, 78, 87), (44, 47, 53), (84, 33, 31), (148, 152, 158); SKIN['singularity'] = (FORGE, OX)
def flip(P, y): return [(a, 2 * y - b) for a, b in P]
def window(g, P, r, at, **k):                             # black hole seen through an opening with outline P
    xs, ys = [p[0] for p in P], [p[1] for p in P]; x0, y0 = min(xs), min(ys); w, h = round((max(xs) - x0) * K), round((max(ys) - y0) * K); m = Image.new('L', (w * 3, h * 3)); ImageDraw.Draw(m).polygon([((a - x0) * K * 3, (b - y0) * K * 3) for a, b in P], fill=255); m = np.asarray(m.resize((w, h), Image.LANCZOS)) / 255.
    g.comp(HO.patch(w, h, r * K, m, at=((at[0] - x0) * K, (at[1] - y0) * K), **k), g.xy(x0, y0))
def clamp4(g, x, y, sx, sy, s=1.0, col=EDGE):            # heavy claw on a corner of the frame, pointing at the core
    f = lambda a, b: (x + sx * a * s, y + sy * b * s); g.shape([f(-6, -8), f(20, -8), f(30, 4), f(34, 22), f(26, 26), f(16, 14), f(6, 24), f(-6, 24)], col, bevel=2.8, mottle=.03, light=1 if sy > 0 else .84); g.bolt(*f(6, 4), 3 * s, IRONB)
    g.recess([f(12, -2), f(19, -2), f(25, 5), f(25, 11)], mul=.58, inset=.8)
    g.dot(*f(1, 15), 1.4*s)

def cell_cap(g, Y, sign):
    """Recessed contact block with a keyed central catch and two end screws."""
    def rect(x, b, w, h):
        return x, min(Y + sign*b, Y + sign*(b+h)), x+w, max(Y + sign*b, Y + sign*(b+h))
    g.block(*rect(30, 8, 52, 13), IRONB, cut=2, bevel=1.2, ao=.25)
    g.slot(*rect(34, 11, 44, 7))
    for x in (36, 41, 46, 63, 68, 73):
        g.block(*rect(x, 12, 2.6, 5.5), (118, 110, 93), cut=.5, bevel=.7, ao=.12)
    g.block(*rect(52, 7, 9, 15), FORGE, cut=1.5, bevel=1.3)
    g.dot(56.5, Y + sign*14, 1.5)
    for x in (24, 88):
        g.dot(x, Y + sign*16, 1.3)
    for x in (34, 45, 56, 67):
        for b in (29, 34):
            g.flat(box_pts(*rect(x, b, 6, 1.2)), (63, 59, 57))

def charge(g, x0, y0, x1, y1):
    """One big round of the magazine: steel drum with dark red ends and its own small core behind an eight-sided port."""
    m = (y0 + y1) / 2; c = (x0 + x1) / 2; h = y1 - y0
    g.block(x0, y0, x1, y1, FORGE, cut=7, bevel=4.2, mottle=.03)
    for s in (-1, 1):
        a, b = sorted((c + s * 41, c + s * 29)); g.block(a, y0 - 1.5, b, y1 + 1.5, OX, cut=4, bevel=2.8, mottle=.04); g.bolt((a + b) / 2, y0 + 8, 2.2, EDGE); g.bolt((a + b) / 2, y1 - 8, 2.2, EDGE); g.slot((a + b) / 2 - 2, m - 7, (a + b) / 2 + 2, m + 7)
    r = h / 2 - 3; g.shape(oct_pts(c - r - 5, m - r, c + r + 5, m + r, 11), IRONB, bevel=2.2, mottle=.03); g.shape(oct_pts(c - r - 2.5, m - r + 2.5, c + r + 2.5, m + r - 2.5, 10), EDGE, bevel=1.8, mottle=.03, light=.85); window(g, oct_pts(c - r + .5, m - r + 5, c + r - .5, m + r - 5, 8.5), 8.6, (c, m), reach=1.7)

def cell():
    """Open rack with three big charges: one turn of fire. Handle on top, keeper bar down both sides."""
    g = Gun((112, 224))
    g.shape([(30, 10), (82, 10), (87, 17), (87, 36), (25, 36), (25, 17)], (40, 41, 45), bevel=2.6, holes=[box_pts(37, 18, 75, 27)])
    g.shape(oct_pts(13, 32, 99, 206, 11), IRONB, bevel=3.6, mottle=.03); g.recess(oct_pts(19, 50, 93, 190, 5), mul=.5)
    for y0, y1, l in ((28, 50, 1.0), (188, 211, .84)):
        g.shape(oct_pts(10, y0, 102, y1, 7), FORGE, bevel=3.4, mottle=.03, light=l); g.slot(34, (y0 + y1) / 2 - 4, 78, (y0 + y1) / 2 + 4); [g.block(37 + q * 7, (y0 + y1) / 2 - 2.4, 40.5 + q * 7, (y0 + y1) / 2 + 2.6, (118, 110, 93), cut=.5, bevel=.7, ao=.12) for q in range(6)]; [g.bolt(q, (y0 + y1) / 2, 2.8, EDGE) for q in (21, 91)]
    for k in range(3): charge(g, 14, 53.5 + k * 46, 98, 95 + k * 46)
    for x in (8, 98): g.block(x, 44, x + 6, 194, EDGE, cut=2, bevel=1.8, mottle=.03, light=.85); [g.block(x - 1.5, y, x + 7.5, y + 9, FORGE, cut=2, bevel=1.5) for y in (93, 139)]
    return g
def cell_pic(): keep = gunkit.RNG; gunkit.RNG = np.random.default_rng(11); im = cell().im; gunkit.RNG = keep; return im.crop(im.getchannel('A').point(lambda v: 255 * (v > 90)).getbbox())

def gun():
    """A cannon: one massive barrel with a blunt brake, the core sits in a chamber in the barrel itself. Behind it the breech with three charges let in."""
    g = Gun((560, 224)); y = 110
    arm(g, 462, y - 48, y + 48, 'singularity'); loop(g, 428, y + 44, 'singularity', w=46, h=52, lean=4)
    g.cyl(264, y - 40, 300, y + 40, (64, 67, 74), bands=[(272, 277, IRONB)])                                    # neck between chamber and breech
    for s in (-1, 1):                                    # recoil cylinders, outside the barrel
        g.cyl(56, y + s * 66 - 9, 296, y + s * 66 + 9, (92, 95, 102), bands=[(68, 74, IRONB), (104, 112, IRONB)]); g.cyl(276, y + s * 66 - 5.5, 306, y + s * 66 + 5.5, (150, 153, 158))
    g.cyl(40, y - 54, 170, y + 54, FORGE, cut=3); [g.recess(box_pts(66, y + q, 140, y + q + 5), mul=.55) for q in (-34, 28)]; g.recess(box_pts(66, y - 49, 140, y - 44), mul=1.35, up=True)          # the barrel
    for x in (80, 100, 120): g.block(x, y - 60, x + 9, y + 60, EDGE, cut=3, bevel=2.4, mottle=.03, light=.86); [g.bolt(x + 4.5, y + q, 2, IRONB) for q in (-50, -18, 18, 50)]
    M = [(5, y - 60), (16, y - 72), (52, y - 72), (62, y - 62), (62, y + 62), (52, y + 72), (16, y + 72), (5, y + 60)]; g.shape(M, FORGE, bevel=4.8, mottle=.035)                                              # brake
    g.shape([(5, y - 60), (16, y - 72), (24, y - 72), (24, y + 72), (16, y + 72), (5, y + 60)], EDGE, bevel=3, mottle=.03, light=.95); g.shape(box_pts(4, y - 38, 13, y + 38), (18, 17, 20), bevel=1, ao=0); g.light(5, y - 24, 10, y + 24, col=(255, 150, 116), halo=3.4, core=.55, power=.8)
    for q in (-56, -30, 10, 36): g.slot(31, y + q, 55, y + q + 19)
    g.shape(box_pts(26, y - 7, 60, y + 7), OX, bevel=2, mottle=.04); [g.bolt(q, y, 2.4, EDGE) for q in (33, 53)]
    for s in (-1, 1):                                    # dark red saddles that hold chamber and cylinders together
        P = [(152, y + s * 60), (168, y + s * 98), (252, y + s * 98), (268, y + s * 60)]; g.shape(P, OX, bevel=3.4, mottle=.04, light=1 if s < 0 else .84); a, b = sorted((y + s * 86, y + s * 92)); g.slot(180, a, 240, b); g.cyl(184, a + .5, 236, b - .5, (112, 114, 116), bands=[(206, 214, IRONB)]); [g.bolt(q, y + s * 80, 2.6, EDGE) for q in (170, 250)]
    g.shape(oct_pts(138, y - 74, 282, y + 74, 34), IRONB, bevel=5, mottle=.03); g.shape(oct_pts(146, y - 66, 274, y + 66, 30), EDGE, bevel=3, mottle=.03, light=.82); g.shape(oct_pts(150, y - 62, 270, y + 62, 28), (22, 22, 26), bevel=1.6, ao=0); window(g, oct_pts(153, y - 59, 267, y + 59, 27), 28, (210, y + 1), reach=1.75)
    [clamp4(g, *q, s=1.0) for q in ((148, y - 64, 1, 1), (272, y - 64, -1, 1), (148, y + 64, 1, -1), (272, y + 64, -1, -1))]
    B = [(286, y - 46), (302, y - 62), (446, y - 62), (480, y - 38), (480, y + 38), (452, y + 60), (306, y + 60), (286, y + 42)]; g.shape(B, FORGE, bevel=4.6, mottle=.035); g.recess([(308, y - 58), (442, y - 58), (456, y - 48), (302, y - 48)], B, mul=1.45, up=True)
    [g.shape([(x, y - 72), (x + 20, y - 72), (x + 26, y - 50), (x - 6, y - 50)], EDGE, bevel=2.4, mottle=.03, light=.9) for x in (320, 382)]; [g.shape([(x - 6, y + 48), (x + 26, y + 48), (x + 20, y + 68), (x, y + 68)], EDGE, bevel=2.4, mottle=.03, light=.74) for x in (320, 382)]
    g.shape(oct_pts(294, y - 37, 415, y + 37, 8), IRONB, bevel=2.8, mottle=.03); g.recess(oct_pts(298, y - 33, 411, y + 33, 6), mul=.55); im = cell_pic().rotate(90, expand=True); g.paste(im, (299, y - 28, 410, y + 28))
    for x in (330, 392):
        for cy in (y-61, y+58):
            g.block(x-7, cy-5, x+7, cy+5, FORGE, cut=2, bevel=1.2, ao=.25)
            g.bolt(x, cy, 2.4, IRONB)
    g.mark(423, y+39, (6, 2, 4, 9), col=(164, 162, 151))
    g.shape(oct_pts(420, y - 34, 474, y + 32, 7), OX, bevel=3, mottle=.04); hazard(g, 428, y - 24, 466, y + 2, 9, 10); [g.slot(430 + i * 10, y + 9, 436 + i * 10, y + 24) for i in range(4)]; [g.dot(*q, 1.8) for q in ((291, y - 38), (291, y + 36), (440, y - 54), (440, y + 50))]
    return g

def backing(g):
    """Reinforced spine and a removable heat exchanger behind the green face."""
    g.shape([(124, 36), (137, 23), (210, 23), (223, 35), (202, 56), (124, 56)],
            IRONB, bevel=1.8, mottle=.03)
    g.cyl(138, 27, 207, 37, (114, 118, 121),
          bands=[(143, 149, FORGE), (165, 170, IRONB), (191, 197, FORGE)])
    g.block(209, 31, 259, 126, FORGE, cut=10, bevel=2.6, mottle=.04)
    g.recess(oct_pts(214, 37, 254, 118, 7), mul=.6)
    for y in range(44, 110, 9):
        g.slot(217, y, 250, y+5, slant=2)
        g.recess([(218, y+5), (250, y+5), (248, y+8), (216, y+8)],
                 up=True, mul=1.65, line=.7)
    g.block(226, 36, 233, 119, FORGE, cut=2, bevel=1.3, light=.83)
    for y in (41, 114):
        g.bolt(229.5, y, 2.1, EDGE)
    for y in (53, 96):
        g.block(251, y, 265, y+19, IRONB, cut=3, bevel=1.5)
        g.bolt(258, y+9, 3.2, STL)
    g.mark(209, 130, (8, 2, 5, 3, 10), col=(151, 151, 144))

def plate():
    """The URSA's plate outline in forged steel, green only on the border; a block of ultradense alloy with a small core sits in the middle, claws hold it."""
    g = Gun((290, 206)); green, cam = (92, 101, 61), (122, 126, 82); up = 9; WS.COPP = OX; WS.CER = EDGE
    slab(g, [(160, 6), (262, 6), (284, 28), (284, 96), (264, 116), (160, 116), (140, 96), (140, 26)], 13, IRONB, None, '', None, 14)
    back = [(128, 12), (246, 12), (272, 38), (272, 120), (250, 142), (128, 142), (106, 118), (106, 34)]; slab(g, back, 13, FORGE, None, '', None, 4); g.recess(inset(back, .84), mul=.80); [g.bolt(*q, 3.6, STL) for q in inset(back, .91)[1:4]]
    backing(g)
    P = [(x, y - up) for x, y in [(44, 50), (92, 50), (104, 62), (134, 62), (146, 50), (194, 50), (212, 84), (196, 148), (150, 190), (88, 190), (42, 148), (26, 84)]]; slab(g, P, 22, green, cam, '', None, 9); I = inset(P, .80); g.shape(I, FORGE, bevel=3.4, mottle=.035)
    c = (119, 111); [g.shape([(c[0] + a * np.cos(v + s), c[1] + a * np.sin(v + s)) for a, s in ((40, -.16), (62, -.13), (62, .13), (40, .16))], IRONB, bevel=2.4, mottle=.03) for v in np.radians((22, 158, 270))]
    g.shape(oct_pts(c[0] - 41, c[1] - 41, c[0] + 41, c[1] + 41, 24), IRONB, bevel=3.6, mottle=.03); g.shape(oct_pts(c[0] - 37, c[1] - 37, c[0] + 37, c[1] + 37, 21), EDGE, bevel=2.2, mottle=.03, light=.8); window(g, oct_pts(c[0] - 33, c[1] - 33, c[0] + 33, c[1] + 33, 19), 14.5, c, reach=1.7); [clamp4(g, c[0] + a * 38, c[1] + b * 38, -a, -b, s=.62) for a in (-1, 1) for b in (-1, 1)]
    for side in (-1, 1):
        def wing(points):
            return [(119 + side*x, y) for x, y in points]
        g.recess(wing([(51, 77), (66, 66), (72, 81), (64, 117), (51, 111)]), mul=.68)
        for y in (84, 91, 98):
            g.recess(wing([(54, y), (65, y-4), (64, y), (54, y+4)]), mul=.43)
        g.bolt(119 + side*55, 134, 3.2, STL)
    [g.bolt(*q, 4.2, STL) for i, q in enumerate(inset(P, .905)) if i in (0, 5, 6, 7, 8, 9, 10, 11)]
    t = UL.number('XW-7', (232, 228, 214)); w = 40; t = t.resize((round(w * K), round(w * t.height / t.width * K)), Image.LANCZOS); g.comp(t, g.xy(56, 50)); hazard(g, 98, 159, 142, 167, 6, 7)
    big = crop_out(g, 'xo_ursa_plate_full'); q = big.resize((222, 158), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 60, 2)); B = Image.new('RGBA', (248, 165)); B.alpha_composite(q, (13, 4)); B.save(H / 'icons/xo_ursa_plate_full_project.png')

if __name__ == '__main__':
    a = sys.argv[1:] or ['gun', 'cell', 'plate']
    if 'gun' in a: one('xo_mech_gun_singularity', gun)
    if 'cell' in a: one('xo_mech_cell_singularity', cell, '../ammo/ammo_gauss_lmg', None)
    if 'plate' in a: gunkit.RNG = np.random.default_rng(5); plate()
