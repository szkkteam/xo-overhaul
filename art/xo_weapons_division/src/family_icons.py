"""Division MK2/MK3 and laser MK3 icons, built from the finished MK1 / vanilla laser icons (no image generator).

  python art/xo_weapons_division/src/family_icons.py [--install mods/_xo_next] [--only rifle,laser_rifle]

MK2 = longer and thicker alloy shroud, second ochre ring at its front, brass (recoil tube, muzzle ring, magazine, shells).
MK3 = dark plating, long vented barrel jacket with a forked muzzle, cooling fins on top, cold-blue lights.
Laser MK3 = vanilla laser with ivory ceramic panels instead of red paint, focusing coils on a longer barrel, a second cell.
"""
import argparse, shutil
import numpy as np
from PIL import Image, ImageDraw
from finish_icons import H, V, ROOT, SETS, load, place, solid_box, finish
from gunkit import *
import kitbash_icons as KB

FULL = KB.plates                                       # n painted plates + ochre ring at the rear
RING = KB.poly(KB.HV, [(957, 200), (985, 203), (994, 345), (960, 345)])


def base(k):
    peer = SETS[k][0]; pv = np.asarray(Image.open(V / f'{peer}.png').convert('RGBA')); w, h = pv.shape[1], pv.shape[0]
    b = solid_box(pv); b = (max(b[0], 6), max(b[1], 6), min(b[2], w - 6), min(b[3], h - 6))
    a = place(load(H / f'icons/raw/xo_division_{k}_mk1.png'), (w * K, h * K), tuple(v * K for v in b))
    g = Gun((w, h)); g.comp(KB.rgba(a), g.xy(0, 0)); return g


def outlined(part, box, g, rim=2):                     # painted part with a dark contact edge
    x0, y0, x1, y1 = box; X, Y = g.xy(x0, y0)
    l = g.new(); KB.put(l, part, X / K, Y / K, X / K + x1 - x0, Y / K + y1 - y0, k=K, rim=rim)
    g.im = Image.alpha_composite(g.im, l)


def shroud(g, x0, y0, x1, y1, n, ring=7, dark=False):
    """Alloy shroud with an ochre ring at both ends; dark = MK3 plating with lit slots."""
    p = FULL(n)
    if dark:
        a = np.asarray(p).astype(float).copy(); l = a[..., :3].mean(2, keepdims=True)
        och = ((a[..., 0] - a[..., 2]) > 40)[..., None]
        a[..., :3] = np.where(och, a[..., :3], np.clip((255 * (l / 255) ** 1.12) * .66 * np.array([.90, 1.0, 1.14]), 0, 255))
        p = KB.rgba(a)
    outlined(p, (x0, y0, x1, y1), g)
    outlined(RING.transpose(Image.FLIP_LEFT_RIGHT) if not dark else KB.rgba(np.asarray(RING.transpose(Image.FLIP_LEFT_RIGHT)).astype(float) * [.9, .9, .9, 1]),
             (x0 - ring, y0 - 1, x0 + 1, y1 + 1), g)
    if dark:                                           # light in every slot of the painted plates
        W = p.width; h = p.height; sx = (x1 - x0) / W; sy = (y1 - y0) / h
        for i in range(n):
            cx = 90 + 155 * i; g.light(x0 + (cx - 30) * sx, y0 + 51 * sy, x0 + (cx + 32) * sx, y0 + 63 * sy, halo=1.4, power=.55, core=.45)


def jacket(g, x0, y0, x1, y1, n, fork=14, col=DARK):
    """Vented barrel jacket: slanted openings with the steel barrel behind, two-pronged muzzle in front."""
    h = y1 - y0; m = (y0 + y1) / 2; c = h * .22
    g.cyl(x0 - fork * .45, m - h * .17, x1, m + h * .17, STEEL)
    pts = [(x0 - fork, y0 + c * .4), (x0 + 4, y0), (x1, y0), (x1, y1), (x0 + 4, y1), (x0 - fork, y1 - c * .4), (x0 - fork, y1 - h * .30), (x0, y1 - h * .34),
           (x0, y0 + h * .34), (x0 - fork, y0 + h * .30)]
    p = (x1 - x0 - 8) / n; s = h * .22
    holes = [slant_pts(x0 + 7 + i * p, m - h * .21, x0 + 7 + i * p + p * .62, m + h * .21, -s * .6) for i in range(n)]
    g.shape(pts, col, bevel=1.8, holes=holes)
    g.light(x0 - fork + 2, y0 + h * .13, x0 - fork + 8, y0 + h * .21, halo=1.5)
    g.light(x0 - fork + 2, y1 - h * .21, x0 - fork + 8, y1 - h * .13, halo=1.5)


def fins(g, x0, x1, y, h, n, col=DARK, s=3):
    p = (x1 - x0) / n
    g.block(x0 - 3, y - 2, x1 + 3, y + 3, col, cut=1)
    for i in range(n): g.shape(slant_pts(x0 + i * p, y - h, x0 + i * p + p * .58, y, s), col, bevel=.9)


def bar(g, x, y, n, w=5, h=3.2, gap=3, slant=1.2, col=BLUE):   # row of indicator lights in a dark recess
    g.slot(x - 2.5, y - 2, x + n * (w + gap) - gap + 2.5, y + h + 2)
    for i in range(n): g.light(x + i * (w + gap), y, x + i * (w + gap) + w, y + h, slant=slant, halo=1.4, col=col)


def brass_tube(g, x0, y0, x1, y1):
    g.cyl(x0, y0, x1, y1, BRASS, cut=2, bands=[(x0 + 5, x0 + 9, STEEL), (x1 - 9, x1 - 5, STEEL)])


def shells(g, x0, y0, n, w=7, h=18, gap=2.5):
    g.block(x0 - 3, y0 + h * .30, x0 + n * (w + gap) - gap + 3, y0 + h * .82, BLACK, cut=1)
    for i in range(n): g.vcyl(x0 + i * (w + gap), y0, x0 + i * (w + gap) + w, y0 + h, BRASS)
    g.block(x0 - 3, y0 + h * .46, x0 + n * (w + gap) - gap + 3, y0 + h * .66, (70, 74, 74), cut=1)


# ------------------------------------------------------------------------------------------------------------ MK2
def mk2_pistol(g):
    g.block(78, 88, 158, 101, STEEL, cut=3); brass_tube(g, 84, 91, 146, 99)
    g.cyl(46, 60, 72, 84, STEEL, bands=[(50, 55, BRASS)]); g.slot(58, 66, 68, 69); g.slot(58, 75, 68, 78)
    shroud(g, 72, 57, 172, 91, 3)
    g.shape([(204, 168), (254, 166), (258, 180), (203, 182)], BRASS)

def mk2_smg(g):
    brass_tube(g, 46, 104, 112, 113)
    g.cyl(-6, 82, 34, 101, STEEL, bands=[(0, 5, BRASS), (24, 29, BRASS)]); g.slot(8, 87, 21, 90); g.slot(8, 94, 21, 97)
    shroud(g, 37, 75, 115, 105, 3, ring=6)
    g.shape([(91, 157), (110, 168), (105, 177), (86, 166)], BRASS)
    g.shape([(103, 128), (124, 135), (121.5, 141), (100.5, 134)], BRASS, bevel=1.2)

def mk2_rifle(g):
    g.cyl(60, 74, 124, 94, STEEL); brass_tube(g, 132, 104, 286, 115)
    g.cyl(20, 71, 66, 97, STEEL, bands=[(26, 32, BRASS), (54, 60, BRASS)]); g.slot(36, 77, 50, 81); g.slot(36, 87, 50, 91)
    shroud(g, 112, 61, 285, 105, 4, ring=8)
    g.shape([(292, 172), (344, 169), (346, 183), (290, 187)], BRASS); g.shape([(297, 146), (344, 146), (343.5, 153), (296, 153)], BRASS, bevel=1.2)

def mk2_shotgun(g):
    g.cyl(122, 79, 236, 105, (74, 78, 78), bands=[(127, 133, BRASS), (225, 231, BRASS)])
    for i in range(8): g.slot(139 + i * 10.5, 84, 144 + i * 10.5, 100)
    g.cyl(6, 53, 60, 83, STEEL, bands=[(12, 18, BRASS)]); g.slot(24, 60, 50, 64); g.slot(24, 71, 50, 75)
    shroud(g, 62, 50, 281, 80, 6, ring=8)
    shells(g, 294, 69, 6, w=8, h=22)

def mk2_sniper(g):
    g.cyl(50, 82, 150, 103, STEEL, bands=[(98, 104, BRASS)])
    g.cyl(-4, 76, 54, 109, STEEL, cut=3, bands=[(0, 6, BRASS), (44, 50, BRASS)])
    for x in (12, 28): g.slot(x, 82, x + 10, 103)
    shroud(g, 142, 77, 297, 114, 4, ring=8)
    g.shape([(318, 134), (353, 134), (352, 146), (318, 145)], BRASS)
    shells(g, 452, 103, 6, w=6, h=21)
    g.cyl(228, 50, 233, 80, BRASS); g.cyl(402, 56, 407, 76, BRASS)

def mk2_heavy(g):
    g.cyl(40, 71, 112, 96, STEEL, bands=[(62, 67, BRASS), (86, 91, BRASS)])
    g.cyl(4, 67, 44, 100, STEEL, cut=3, bands=[(8, 14, BRASS)]); g.slot(20, 74, 38, 79); g.slot(20, 87, 38, 92)
    g.shape([(57, 74), (59, 52), (65, 52), (69, 74)], STEEL)
    shroud(g, 108, 54, 279, 104, 4, ring=9)
    g.shape([(264, 172), (351, 172), (351, 183), (264, 183)], BRASS); g.shape([(264, 128), (351, 128), (351, 136), (264, 136)], BRASS)
    g.block(284, 141, 332, 167, (92, 95, 94)); [g.slot(290 + i * 9, 146, 294 + i * 9, 162) for i in range(5)]

def mk2_minigun(g):
    for a, b in ((38, 50), (91, 108), (136, 152), (181, 198)): g.cyl(a, 60, b, 138, BRASS, cut=2.5)
    for a in (99.5, 144, 189.5): g.bolt(a, 72); g.bolt(a, 127)
    shroud(g, 206, 58, 337, 126, 3, ring=10)
    g.block(206, 124, 300, 143, STEEL, cut=4); brass_tube(g, 212, 128, 294, 138)
    t = np.linspace(0, 2 * np.pi, 41)[:-1]
    g.shape([(347 + 30 * np.cos(v), 161 + 30 * np.sin(v)) for v in t], BRASS, holes=[[(347 + 22 * np.cos(v), 161 + 22 * np.sin(v)) for v in t]])

def mk2_cannon(g):
    g.cyl(84, 84, 136, 116, STEEL)
    for x in (-40, 6, 52):
        g.cyl(x, 74, x + 42, 126, STEEL, cut=4); g.slot(x + 10, 82, x + 34, 90); g.slot(x + 10, 110, x + 34, 118)
    for x in (-1, 45, 91): g.cyl(x, 80, x + 9, 120, BRASS)
    brass_tube(g, 140, 119, 298, 133)
    shroud(g, 124, 70, 297, 120, 4, ring=10)
    g.shape([(296, 165), (357, 165), (357, 181), (296, 181)], BRASS)


# ------------------------------------------------------------------------------------------------------------ MK3
def dark(g, keep=()): g.tone(.70, (.94, 1.0, 1.08), .35, keep=keep)

def mk3_pistol(g):
    dark(g); g.erase((60, 50, 90, 80))
    g.block(76, 88, 160, 106, DARK, cut=4); bar(g, 92, 96, 2, w=7, h=2.6)
    shroud(g, 92, 56, 172, 91, 2, dark=True); jacket(g, 34, 58, 90, 89, 3, fork=12)
    fins(g, 96, 166, 57, 7, 6); bar(g, 184, 69, 3, w=4, h=5, gap=2.5)
    g.shape([(203, 168), (254, 166), (262, 188), (200, 190)], DARK); g.light(214, 178.5, 224, 181.5)

def mk3_smg(g):
    dark(g); g.erase((0, 60, 47, 104))
    shroud(g, 44, 75, 115, 105, 2, ring=6, dark=True); jacket(g, -22, 77, 40, 102, 4, fork=12)
    g.shape([(52, 104), (96, 104), (90, 113), (80, 134), (66, 134), (64, 113)], DARK, holes=()); g.light(71, 117, 74.5, 125)
    fins(g, 52, 112, 76, 7, 6); bar(g, 140, 89, 4, w=6)
    g.shape([(212, 90), (246, 86), (246, 112), (212, 97)], DARK); g.light(234, 94, 242, 97)

def mk3_rifle(g):
    dark(g); g.erase((0, 60, 146, 104))
    shroud(g, 146, 61, 285, 105, 3, ring=8, dark=True); jacket(g, 14, 65, 140, 99, 7, fork=18)
    fins(g, 156, 280, 62, 8, 9); g.block(150, 104, 268, 117, DARK, cut=5); [g.slot(166 + i * 13, 108, 175 + i * 13, 113, slant=2) for i in range(7)]
    g.shape([(316, 46), (330, 43), (398, 43), (410, 50), (410, 66), (396, 70), (330, 70), (316, 66)], DARK)
    g.light(317, 50, 321, 63); g.bolt(364, 56, 5, DARK); g.block(352, 40, 376, 46, DARK, cut=2)
    g.slot(309, 80, 364, 92); [g.light(313 + i * 12.5, 83.5, 322 + i * 12.5, 88.5, halo=1.6, slant=1.5) for i in range(3)]
    g.shape([(462, 88), (512, 84), (512, 122), (486, 113), (462, 98)], DARK); g.light(494, 94, 505, 97.5)

def mk3_shotgun(g):
    dark(g); g.erase((0, 45, 98, 81)); g.erase((0, 78, 60, 98))
    g.cyl(40, 82, 126, 95, STEEL)
    shroud(g, 118, 50, 281, 80, 4, ring=8, dark=True); jacket(g, 2, 47, 112, 81, 6, fork=20)
    g.block(120, 80, 238, 107, DARK, cut=6); [g.slot(134 + i * 12, 85, 141 + i * 12, 94, slant=2) for i in range(8)]; g.light(218, 99, 228, 102)
    fins(g, 132, 276, 51, 8, 10); g.slot(296, 74, 362, 88); [g.light(301 + i * 12, 78, 309 + i * 12, 84, halo=1.6, slant=1.5) for i in range(5)]
    g.block(462, 105, 518, 139, DARK, cut=6); g.slot(472, 113, 508, 117); g.slot(472, 121, 508, 125); g.light(496, 129, 508, 132.5)

def mk3_sniper(g):
    dark(g); g.erase((0, 70, 196, 100))
    shroud(g, 206, 76, 297, 115, 2, ring=8, dark=True); jacket(g, -30, 77, 200, 107, 11, fork=22)
    fins(g, 150, 216, 78, 7, 5); g.light(225.5, 58, 228.5, 74, halo=1.2)
    g.slot(306, 95, 360, 107); [g.light(311 + i * 12, 98.5, 319 + i * 12, 103.5, halo=1.6, slant=1.5) for i in range(4)]
    g.block(450, 106, 510, 134, DARK, cut=5); g.slot(460, 112, 500, 116); g.slot(460, 119, 500, 123); g.light(488, 126.5, 500, 129.5)
    g.block(314, 119, 356, 148, DARK, cut=4); g.light(322, 139, 332, 142)

def mk3_heavy(g):
    dark(g, keep=[(289, 70, 326, 116)]); g.erase((0, 50, 138, 98))
    shroud(g, 146, 54, 279, 104, 3, ring=9, dark=True); jacket(g, -8, 57, 138, 101, 7, fork=22)
    fins(g, 156, 274, 56, 9, 8)
    g.block(276, 132, 340, 196, (48, 53, 60), cut=5); [g.slot(288, 142 + i * 11, 328, 148 + i * 11) for i in range(3)]; g.light(288, 180, 298, 184); g.light(303, 180, 313, 184)
    bar(g, 346, 84, 4, w=7, h=4); g.shape([(468, 80), (516, 74), (516, 124), (498, 122), (468, 96)], DARK); g.light(500, 84, 511, 88)

def mk3_minigun(g):
    dark(g, keep=[(343, 94, 381, 137)]); g.erase((30, 55, 96, 140))
    for y in (62, 80, 98, 116): g.cyl(-14, y, 206, y + 17, (92, 98, 106), under=True)
    for a, b in ((40, 60), (104, 124), (168, 188)):
        g.block(a, 56, b, 139, DARK, cut=5); g.light(a + 8, 72, b - 8, 84); g.light(a + 8, 111, b - 8, 123)
    g.shape([(-20, 58), (8, 52), (8, 143), (-20, 137), (-20, 116), (-10, 112), (-10, 83), (-20, 79)], DARK)
    shroud(g, 206, 58, 337, 126, 3, ring=10, dark=True)
    g.block(208, 124, 302, 146, DARK, cut=5); [g.slot(216 + i * 13, 131, 225 + i * 13, 139, slant=2) for i in range(6)]
    t = np.linspace(0, 2 * np.pi, 49)[:-1]; c = lambda r: [(347 + r * np.cos(v), 161 + r * np.sin(v)) for v in t]
    g.shape(c(33), DARK, holes=[c(10)])
    for v in np.arange(0, 3) * np.pi * 2 / 3 + .52:
        x, y = 347 + 21 * np.cos(v), 161 + 21 * np.sin(v); g.light(x - 3.2, y - 3.2, x + 3.2, y + 3.2, halo=1.8)

def mk3_cannon(g):
    dark(g, keep=[(305, 90, 342, 108)]); g.erase((0, 70, 164, 126))
    shroud(g, 172, 70, 297, 120, 3, ring=10, dark=True); jacket(g, -34, 68, 162, 128, 7, fork=34)
    fins(g, 182, 292, 71, 10, 7); g.block(176, 119, 296, 137, DARK, cut=6); [g.slot(192 + i * 13, 124, 201 + i * 13, 132, slant=2) for i in range(7)]
    g.block(294, 132, 362, 188, DARK, cut=5); [g.slot(306, 145 + i * 11, 350, 151 + i * 11) for i in range(2)]; g.light(306, 171, 317, 175); g.light(322, 171, 333, 175)
    bar(g, 360, 94, 3, w=9, h=4)


# ------------------------------------------------------------------------------------------------------- laser MK3
LAS = {'pistol': 'laser_pistol', 'shotgun': 'laser_shotgun', 'rifle': 'laser_rifle', 'sniper': 'laser_sniper', 'heavy': 'laser_lmg'}
IVORY, LSTEEL = (196, 192, 180), (66, 66, 68)

def laser_base(k, emit):
    a = np.asarray(Image.open(V / f'{LAS[k]}.png').convert('RGBA')).astype(float).copy(); a[..., 3] = np.where(a[..., 3] < 90, 0, a[..., 3])
    r, gb = a[..., 0], np.maximum(a[..., 1], a[..., 2])
    w = np.clip(((r - gb) / np.maximum(r, 1) - .38) / .22, 0, 1)
    yel = np.abs(a[..., 1] - a[..., 2]) > np.maximum(18, .35 * (r - a[..., 2])); w[yel] = 0
    for x0, y0, x1, y1 in emit: w[y0:y1, x0:x1] = 0
    l = np.clip(r * 1.62 + 6, 0, 235)[..., None] * np.array([1.0, .98, .92])
    a[..., :3] = a[..., :3] * (1 - w[..., None]) + l * w[..., None]
    im = KB.rgba(a); g = Gun(im.size); g.comp(im.resize((im.width * K, im.height * K), Image.LANCZOS), g.xy(0, 0)); return g

def coils(g, x0, y0, x1, y1, n, lens=10):
    """Focusing barrel: light tube, dark coil rings, red light between them, ivory lens hood."""
    h = y1 - y0; m = (y0 + y1) / 2; p = (x1 - x0) / n
    g.cyl(x0, y0 + h * .22, x1, y1 - h * .22, (120, 118, 114))
    for i in range(n):
        g.light(x0 + i * p + p * .52, y0 + h * .27, x0 + (i + 1) * p, y1 - h * .27, col=RED, halo=1.6)
        g.cyl(x0 + i * p, y0, x0 + i * p + p * .56, y1, LSTEEL)
    g.shape([(x0 - lens, y0 - 1), (x0 + 3, y0 - 4), (x0 + 3, y1 + 4), (x0 - lens, y1 + 1), (x0 - lens * .6, m)], IVORY)
    inlay(g, x0 - lens * .35, m - h * .2, x0 + 1, m + h * .2)

def cell(g, x0, y0, x1, y1, n, vertical=False):
    g.block(x0, y0, x1, y1, LSTEEL, cut=5); g.block(x0 + 4, y0 + 4, x1 - 4, y1 - 4, BLACK, cut=3)
    p = (y1 - y0 - 14) / n
    for i in range(n): g.light(x0 + 9, y0 + 7 + i * p + p * .18, x1 - 9, y0 + 7 + i * p + p * .72, col=RED, halo=2.4)

def ivory(g, *pts, **k): g.shape(list(pts), IVORY, **k)

def inlay(g, x0, y0, x1, y1, slant=0):                 # red light in a dark recess, for ivory panels
    g.slot(x0 - 2, y0 - 2, x1 + 2, y1 + 2, slant=slant); g.light(x0, y0, x1, y1, col=RED, slant=slant, halo=1.6)

def l3_pistol(g):
    g.erase((60, 45, 104, 90)); coils(g, 52, 56, 106, 88, 4, lens=12)
    ivory(g, (128, 48), (196, 48), (206, 56), (206, 66), (190, 60), (128, 60)); fins(g, 140, 190, 49, 7, 5, LSTEEL)
    g.block(96, 98, 130, 146, LSTEEL, cut=5); g.block(100, 102, 126, 142, BLACK, cut=3); [g.light(104, 106 + i * 9, 122, 110.5 + i * 9, col=RED) for i in range(4)]

def l3_shotgun(g):
    coils(g, -34, 66, 30, 90, 4); coils(g, -34, 94, 30, 116, 4)
    ivory(g, (108, 80), (232, 80), (244, 94), (244, 110), (106, 110), (106, 88)); [g.bolt(x, 104, 2.4) for x in (114, 236)]
    for i in range(6): inlay(g, 126 + i * 17, 92, 137 + i * 17, 98, slant=2)
    fins(g, 120, 270, 65, 8, 10, LSTEEL); cell(g, 186, 116, 252, 150, 2)

def l3_rifle(g):
    coils(g, -34, 77, 34, 113, 5, lens=14)
    ivory(g, (146, 97), (236, 97), (228, 119), (138, 119)); [inlay(g, 158 + i * 14, 105, 168 + i * 14, 110, slant=2) for i in range(5)]
    fins(g, 142, 226, 78, 8, 7, LSTEEL); cell(g, 158, 120, 220, 160, 2)
    ivory(g, (482, 90), (532, 86), (532, 98), (500, 100)); ivory(g, (446, 92), (482, 92), (482, 100), (446, 100), bevel=1.4)

def l3_sniper(g):
    g.erase((0, 70, 34, 120)); coils(g, -30, 79, 60, 117, 6, lens=16)
    ivory(g, (130, 84), (240, 84), (232, 100), (214, 112), (120, 112), (120, 92)); [inlay(g, 136 + i * 15, 94, 147 + i * 15, 99.5, slant=2) for i in range(6)]
    fins(g, 126, 214, 84, 8, 7, LSTEEL); cell(g, 176, 116, 242, 156, 3); g.light(228, 56, 233, 70, col=RED)
    ivory(g, (470, 104), (516, 104), (516, 116), (488, 116))

def l3_heavy(g):
    g.erase((0, 60, 44, 126)); coils(g, -40, 62, 42, 122, 5, lens=18)
    ivory(g, (102, 60), (240, 60), (240, 74), (102, 82)); fins(g, 116, 230, 61, 9, 8, LSTEEL)
    cell(g, 178, 116, 242, 176, 4); ivory(g, (372, 76), (412, 86), (412, 122), (372, 122)); [inlay(g, 382, 88 + i * 10, 402, 92.5 + i * 10) for i in range(3)]

EMIT = {'pistol': [(84, 58, 106, 88)], 'shotgun': [(252, 116, 308, 140)], 'rifle': [(222, 118, 308, 160), (16, 86, 22, 104)], 'sniper': [(312, 120, 368, 160)], 'heavy': [(248, 70, 300, 145)]}


# ---------------------------------------------------------------------------------------------------------- sheet
def sheet(path):
    f = lambda n: ImageDraw.Draw(S).text
    cw, ch = 570, 236; ks = list(SETS); S = Image.new('RGBA', (cw * 4, 24 + ch * (len(ks) + 5)), (40, 44, 52, 255)); d = ImageDraw.Draw(S)
    def put(c, r, p, name):
        if not p.exists(): return
        im = Image.open(p).convert('RGBA'); S.alpha_composite(im, (c * cw + 5, 24 + r * ch)); mk = p.with_name(p.stem + '_mask.png')
        if mk.exists(): S.alpha_composite(Image.open(mk).convert('RGBA'), (c * cw + cw - 105, 24 + r * ch + 206))
        d.text((c * cw + 8, 24 + r * ch + 218), name, fill=(205, 205, 205))
    for c, t in enumerate(('VANILLA', 'MK1', 'MK2', 'MK3')): d.text((c * cw + 8, 6), t, fill='white')
    for r, k in enumerate(ks):
        put(0, r, V / f'{SETS[k][0]}.png', SETS[k][0])
        for m in (1, 2, 3): i = f'xo_division_{k}_mk{m}'; put(m, r, H / f'icons/{i}.png', i)
    for r, k in enumerate(LAS):
        put(0, len(ks) + r, V / f'{LAS[k]}.png', LAS[k] + ' (vanilla v1 and v2)'); i = f'xo_laser_{k}_mk3'; put(3, len(ks) + r, H / f'icons/{i}.png', i)
    S.convert('RGB').save(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--install'); ap.add_argument('--only'); ns = ap.parse_args()
    only = ns.only.split(',') if ns.only else None; names = []
    for k in SETS:
        for m, lum in ((2, 90), (3, 66)):
            i = f'xo_division_{k}_mk{m}'; names.append(i)
            if only and k not in only: continue
            g = base(k); globals()[f'mk{m}_{k}'](g); finish(i, g.array(), *SETS[k], target=lum)
    for k, v in LAS.items():
        i = f'xo_laser_{k}_mk3'; names.append(i)
        if only and f'laser_{k}' not in only: continue
        g = laser_base(k, EMIT[k]); globals()[f'l3_{k}'](g); finish(i, g.array(), v, f'{v}_mask', target=None)
    sheet(H / 'renders/mk_family_vs_vanilla.png')
    if ns.install:
        t = ROOT / ns.install / 'texture/groundcombat/ui/item/weapon'; t.mkdir(parents=True, exist_ok=True)
        for i in names:
            for s in ('', '_mask'): shutil.copy2(H / f'icons/{i}{s}.png', t / f'{i}{s}.png')
        print('installed', len(names), '->', t)
