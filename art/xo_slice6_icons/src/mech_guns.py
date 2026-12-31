"""Mech guns (5 branches x gun, cannon) and their cells: machine weapons without a shoulder stock.

  python art/xo_slice6_icons/src/mech_guns.py [--only gun_mag,cannon_ion,cell]

Common frame: an open arm yoke instead of a stock, closed loop handles for a steel hand, a worn yellow and black band on the breech.
Step = where the cell sits and what the muzzle does: 1 MAG one cell hangs below, blunt coil block; 2 Gauss and Rail the cell lies on the back,
long forked barrel; 3 Pulse and Ion two cells above and below, wide emitter head.
"""
import argparse, sys, zlib
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; sys.path[:0] = [str(R / 'art/xo_weapons_division/src')]
import gunkit, mag_pulse as MP, rail_sonic as RS, mag_pulse_extra, finish_icons as FI
from gunkit import *
from mag_pulse import disc, hull, grooves, capbank, yoke, coilset, choke, collar, plate, grille, horn, mag_recv, fore, housing
from rail_sonic import beams, clamp, comb, hotline, rail_recv, side_armour, GRAPH, INK, COLD, HOT, cells
FI.H = HERE
WHITE, GBLUE, ORG = (176, 180, 184), (34, 72, 134), (255, 150, 52)            # Gauss
SHELL, MOSS, AMBER, IRON = (70, 73, 52), (46, 48, 36), (232, 146, 52), (74, 76, 78)      # Ion
YEL, INKY = (146, 112, 34), (26, 26, 27)
SKIN = {'mag': (SOOT, (106, 108, 108)), 'gauss': (WHITE, GBLUE), 'rail': (GRAPH, COLD), 'pulse': (PLUM, TITAN), 'ion': (IRON, SHELL)}

def hazard(g, x0, y0, x1, y1, w=9, s=9):                 # worn warning band, sunk into the plate it lies on
    g.recess(box_pts(x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5), mul=.6); g.flat(box_pts(x0, y0, x1, y1), YEL); h = y1 - y0
    for x in np.arange(x0 - s, x1, 2 * w):
        P = [(x + s, y0), (x + s + w, y0), (x + w, y1), (x, y1)]; g.flat([(min(max(a, x0), x1), b) for a, b in P], INKY)
    r = gunkit.RNG; [g.flat([(a, b), (a + r.uniform(1, 3.4), b - .5), (a + r.uniform(1, 3), b + r.uniform(.8, 2))], (112, 112, 108)) for a, b in zip(r.uniform(x0, x1 - 4, int((x1 - x0) * h / 55)), r.uniform(y0 + 1, y1 - 2, 400))]

def arm(g, x, y0, y1, fam, L=88):
    """Open yoke that closes round the machine's forearm: two jaws with rubber pads and a hydraulic ram."""
    a, b = SKIN[fam]; h = y1 - y0; j = h * .30
    U, D = L - 30, L; q = y1 - y0
    P = [(x, y0 + 4), (x + 22, y0), (x + U - 16, y0 + 2), (x + U, y0 + 16), (x + U, y0 + j + 2), (x + 40, y0 + j + 4), (x + 30, y0 + j + 13), (x + 30, y1 - j - 13), (x + 40, y1 - j - 4), (x + D - 16, y1 - j - 4), (x + D - 6, y1 - j - 16), (x + D, y1 - j - 16), (x + D, y1 - 14), (x + D - 14, y1), (x + 26, y1), (x, y1 - 4)]
    g.shape(P, a, bevel=3, mottle=.03)
    g.shape([(x + 28, y0 + 5), (x + U - 18, y0 + 7), (x + U - 5, y0 + 18), (x + U - 5, y0 + j - 3), (x + 28, y0 + j - 3)], b, bevel=1.8, mottle=.03); g.shape([(x + 28, y1 - j + 4), (x + D - 6, y1 - j + 4), (x + D - 6, y1 - 15), (x + D - 16, y1 - 5), (x + 28, y1 - 5)], b, bevel=1.8, mottle=.03, light=.84)
    for X0, X1, Y in ((44, U - 4, y0 + j + 1), (44, D - 14, y1 - j - 9)): g.shape(oct_pts(x + X0, Y, x + X1, Y + 8, 2), (30, 30, 32), bevel=1.6); [g.recess(box_pts(v, Y + 1, v + 2, Y + 7), mul=1.9, line=0) for v in np.arange(x + X0 + 4, x + X1 - 4, 7)]
    g.bolt(x + 37, y0 + j * .55, 3, IRON); g.bolt(x + 37, y1 - j * .45, 3, IRON); g.bolt(x + D - 16, y1 - j * .45, 2.4, IRON); g.slot(x + 48, y1 - j * .60, x + D - 28, y1 - j * .32)
    m = (y0 + y1) / 2; g.vcyl(x + 12, y0 + j * .7, x + 22, y1 - j * .7, (150, 152, 154)); g.block(x + 8, m - 9, x + 26, m + 9, b, cut=3); g.dot(x + 17, m, 2)

def loop(g, x, y, fam, w=46, h=56, lean=8):              # closed loop handle under the frame
    a, b = SKIN[fam]; f = lambda p, q: (x + p * w - lean * q, y + q * h)
    g.shape([f(-.06, -.1), f(1.08, -.1), f(1.02, .86), f(.88, 1), f(.10, 1), f(-.02, .86)], a if fam not in ('gauss', 'ion') else b, bevel=2.6, mottle=.03, holes=[[f(.17, .12), f(.62, .12), f(.60, .78), f(.18, .78)]])
    g.shape([f(.63, .06), f(.93, .06), f(.90, .84), f(.60, .84)], (32, 32, 34), bevel=1.8); [g.recess([f(.64, .14 + i * .13), f(.92, .14 + i * .13), f(.92, .18 + i * .13), f(.64, .18 + i * .13)], mul=2.0, line=0) for i in range(5)]; g.dot(*f(.06, .02), 1.3); g.dot(*f(1.0, .02), 1.3)

# ---------------------------------------------------------------------------------------------------------------- cells
def draw_cell(fam):
    """Upright, ribs and handle on top; about 84 x 176 in a 112 x 224 frame."""
    g = Gun((112, 224)); x0, x1, y0, y1 = 14, 98, 30, 204
    a, b = SKIN[fam]
    g.shape([(34, 12), (78, 12), (82, 18), (82, 34), (30, 34), (30, 18)], (40, 40, 42), bevel=2.4, holes=[box_pts(40, 19, 72, 28)])                          # carry handle
    if fam == 'mag':                                     # armoured shell box: three copper hoops, slugs behind a slit
        g.shape(oct_pts(x0, y0, x1, y1, 9), a, bevel=3.4, mottle=.03); g.shape(oct_pts(x0 + 8, y0 + 9, x1 - 8, y1 - 9, 6), b, bevel=2, mottle=.04, light=.9)
        g.slot(42, 46, 70, 188); [g.cyl(44, 49 + i * 15.4, 68, 61 + i * 15.4, COPPER, cut=2) for i in range(9)]
        for y in (56, 106, 156): g.shape(oct_pts(x0 - 4, y, x1 + 4, y + 17, 3), COPPER, bevel=2.2); g.recess(box_pts(x0 + 2, y + 7, x1 - 2, y + 10), mul=.6); [g.bolt(q, y + 8.5, 2.6, BARE) for q in (x0 + 3, x1 - 3)]
    if fam == 'gauss':                                   # white case, blue ends, three orange windows
        g.shape(oct_pts(x0, y0, x1, y1, 14), WHITE, bevel=3.4, mottle=.03); [g.shape(P, GBLUE, bevel=3, mottle=.03) for P in ([(x0 + 14, y0 - 2), (x1 - 14, y0 - 2), (x1 + 2, y0 + 14), (x1 + 2, y0 + 34), (x0 - 2, y0 + 34), (x0 - 2, y0 + 14)], [(x0 - 2, y1 - 34), (x1 + 2, y1 - 34), (x1 + 2, y1 - 14), (x1 - 14, y1 + 2), (x0 + 14, y1 + 2), (x0 - 2, y1 - 14)])]
        g.shape(oct_pts(26, 72, 86, 162, 8), (72, 75, 79), bevel=2.4); [g.slot(35, 81 + i * 26, 77, 100 + i * 26) or g.light(38, 84 + i * 26, 74, 97 + i * 26, col=ORG, halo=2.4, core=.35) for i in range(3)]; [g.bolt(q, y, 2.4, IRON) for q in (24, 88) for y in (48, 187)]; g.recess(box_pts(38, 42, 74, 53), mul=.6); g.recess(box_pts(38, 181, 74, 192), mul=.6)
    if fam == 'rail':                                    # eight-sided graphite block, one stack of white bars
        g.shape(oct_pts(x0, y0, x1, y1, 22), GRAPH, bevel=3.6, mottle=.03); g.shape(oct_pts(x0 + 9, y0 + 10, x1 - 9, y1 - 10, 17), COLD, bevel=2.4, mottle=.03, light=.85); g.shape(oct_pts(x0 + 17, y0 + 20, x1 - 17, y1 - 20, 12), (25, 26, 29), bevel=1.8, ao=0)
        [g.light(39, 62 + i * 23, 73, 74 + i * 23, col=HOT, halo=2.2) for i in range(5)]; [g.dot(q, y, 1.6) for q in (19.5, 92.5) for y in (62, 117, 172)]
        for y in (84, 144): [g.shape([(q, y), (q + 9, y + 3), (q + 9, y + 15), (q, y + 18)] if q < 50 else [(q + 9, y), (q, y + 3), (q, y + 15), (q + 9, y + 18)], INK, bevel=1.4) for q in (x0 - 6, x1 - 3)]
    if fam == 'pulse':                                   # two glowing tubes in a cage
        g.shape(oct_pts(22, 34, 90, 200, 6), (38, 34, 48), bevel=2); [vcapsule(g, q, 38, q + 36, 196, cap=17) for q in (17, 59)]
        hull(g, [(10, 100), (102, 100), (102, 134), (10, 134)], PLUM); g.recess(box_pts(22, 107, 90, 127), mul=.62); [g.bolt(q, 117, 2.8, TITAN) for q in (30, 82)]; g.mark(44, 116, (8, 3, 10))
        for y, q in ((28, 0), (182, 1)): hull(g, [(10, y), (102, y), (102, y + 26), (10, y + 26)], PLUM, bevel=3); g.recess(box_pts(22, y + 8, 90, y + 18), mul=1.5, up=True)
    if fam == 'ion':                                     # captured pod: grown shell, one long amber glass in three chambers
        S_ = [(34, 26), (78, 26), (98, 52), (101, 116), (98, 180), (78, 206), (34, 206), (14, 180), (11, 116), (14, 52)]; hull(g, S_, SHELL, n=1, bevel=5)
        g.recess(smooth([(24, 62), (38, 34), (50, 32), (36, 70), (32, 160), (22, 164)], 2), mul=1.35, up=True, line=.6); g.shape(smooth([(38, 54), (74, 54), (82, 74), (82, 158), (74, 178), (38, 178), (30, 158), (30, 74)], 1), (34, 33, 28), bevel=2.4)
        g.light(42, 64, 70, 168, col=AMBER, halo=3, power=.8, core=.30); [g.shape(oct_pts(28, q, 84, q + 10, 3), IRON, bevel=1.8, mottle=.03) for q in (60, 84, 108, 132, 156)]
        for q in (-1, 1): g.shape([(56 + q * 38, 96), (56 + q * 50, 102), (56 + q * 50, 130), (56 + q * 38, 136)], IRON, bevel=2); g.bolt(56 + q * 44, 116, 2.4, (120, 122, 122))
        g.shape(oct_pts(30, 190, 82, 212, 5), IRON, bevel=2.4, mottle=.03); [g.slot(37 + i * 11, 196, 43 + i * 11, 206) for i in range(4)]
    return g

def cell_im(fam):
    keep = gunkit.RNG; gunkit.RNG = np.random.default_rng(11); im = draw_cell(fam).im; gunkit.RNG = keep; return im.crop(im.getchannel('A').point(lambda v: 255 * (v > 90)).getbbox())
def put(g, fam, box, turn=0, under=False):
    im = cell_im(fam); im = im.rotate(turn, expand=True) if turn else im; x0, y0, x1, y1 = box; s = min((x1 - x0) / im.width, (y1 - y0) / im.height); w, h = im.width * s, im.height * s; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if not under: g.shadow(np.pad(np.asarray(im.resize((round(w * K), round(h * K))))[..., 3] / 255., 0), g.xy(cx - w / 2, cy - h / 2), .5)
    g.paste(im, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), under=under)

def well(g, x0, y0, x1, y1, col, dark):                  # clamp that holds the cell
    g.shape(oct_pts(x0, y0, x1, y1, 5), col, bevel=2.6, mottle=.03); g.recess(box_pts(x0 + 8, y0 + 4, x1 - 8, y1 - 4), mul=dark); [g.bolt(x, (y0 + y1) / 2, 2.4, IRON) for x in (x0 + 5, x1 - 5)]

# --------------------------------------------------------------------------------------------------------------- step 1
def mag_frame(g, y):
    loop(g, 420, y + 40, 'mag'); arm(g, 462, y - 46, y + 44, 'mag'); put(g, 'mag', (318, y + 34, 398, y + 134)); well(g, 306, y + 34, 408, y + 54, SOOT, 1.4)
    P = [(262, y - 46), (274, y - 54), (464, y - 54), (476, y - 42), (476, y + 36), (464, y + 46), (276, y + 46), (262, y + 34)]; g.shape(P, SOOT, bevel=3.6, mottle=.03)
    C = [(276, y - 40), (404, y - 40), (416, y - 30), (416, y + 22), (404, y + 34), (276, y + 34)]; g.shape(C, (106, 108, 108), bevel=2.4, mottle=.04, light=.92); [g.bolt(q, z, 2.4, SOOT) for q in (283, 408) for z in (y - 32, y + 26)]
    g.recess([(276, y - 51), (460, y - 51), (468, y - 44), (276, y - 44)], P, mul=1.5, up=True); hazard(g, 424, y - 38, 466, y + 30, 10, 14)

def mag_gun(g):
    y = 78
    for q in (-40, -20, 0, 20): g.block(6, y + q, 272, y + q + 15, BARE, cut=3, light=1.05 + q * .003); g.recess(box_pts(18, y + q + 8, 270, y + q + 12), mul=.6); g.recess(box_pts(7.5, y + q + 2, 14, y + q + 13), mul=.55, line=.6)
    coilset(g, (26, 80, 134, 188), 44, y - 54, y + 50, 1); yoke(g, 22, 246, y - 53, 9); g.block(20, y + 48, 250, y + 60, SOOT, cut=4); [g.slot(34 + i * 14, y + 51, 42 + i * 14, y + 57) for i in range(15)]
    g.shape([(238, y - 56), (268, y - 62), (268, y + 56), (238, y + 50)], BARE, bevel=3, mottle=.03); [g.bolt(253, y + q, 2.6, SOOT) for q in (-46, -3, 40)]
    mag_frame(g, y); capbank(g, 290, y - 28, 400, y + 22, 6)

def mag_cannon(g):
    y = 78; RAIL = BARE
    for s, l in ((-1, 1.05), (1, .8)): g.shape([(30, y + s * 34), (270, y + s * 34), (270, y + s * 14), (30, y + s * 14)], RAIL, bevel=3, light=l)
    g.shape(box_pts(30, y - 14, 270, y + 14), (28, 28, 30), bevel=1); g.light(20, y - 4, 262, y + 4, col=ARC, halo=3, power=.8)
    g.shape([(2, y - 64), (60, y - 54), (60, y + 54), (2, y + 64), (2, y + 22), (22, y + 14), (22, y - 14), (2, y - 22)], BARE, bevel=4, mottle=.03)
    for s in (-1, 1): g.recess([(8, y + s * 54), (54, y + s * 46), (54, y + s * 32), (8, y + s * 36)], mul=.6); [g.slot(28 + i * 11, y + (s * 23 - 5), 34 + i * 11, y + (s * 23 + 5)) for i in range(3)]
    coilset(g, (66, 166), 94, y - 60, y + 58, 1); [coil(g, x + 22, y - 68, x + 72, y + 66, flange=7) for x in (66, 166)]; yoke(g, 62, 264, y - 66, 8)
    mag_frame(g, y); g.block(290, y - 28, 402, y + 22, (84, 86, 86), cut=6); [g.cyl(298, y - 22 + i * 21, 394, y - 6 + i * 21, COPPER, cut=4) for i in range(2)]; [g.block(x, y - 26, x + 9, y + 20, BARE, cut=2) for x in (318, 366)]

# --------------------------------------------------------------------------------------------------------------- step 2
def gblade(g, P, col=WHITE, light=1): g.shape(P, col, bevel=3, mottle=.03, light=light)
def gauss_frame(g, y):
    put(g, 'gauss', (262, y - 116, 440, y - 34), 90); loop(g, 404, y + 32, 'gauss', w=48); arm(g, 462, y - 44, y + 48, 'gauss')
    P = [(236, y - 30), (262, y - 46), (452, y - 46), (476, y - 28), (476, y + 32), (460, y + 44), (300, y + 44), (236, y + 26)]; g.shape(P, WHITE, bevel=3.6, mottle=.03)
    g.shape([(236, y + 10), (300, y + 22), (404, y + 22), (416, y + 34), (416, y + 48), (300, y + 48), (236, y + 30)], GBLUE, bevel=3, mottle=.03); [g.shape([(x, y - 56), (x + 20, y - 56), (x + 24, y - 38), (x - 4, y - 38)], GBLUE, bevel=2) for x in (284, 398)]
    g.shape(oct_pts(270, y - 34, 372, y + 14, 9), (78, 82, 86), bevel=2.6, mottle=.03); hazard(g, 424, y - 32, 466, y + 14, 10, 12); [g.dot(q, z, 1.6) for q in (382, 414) for z in (y - 30, y + 8)]; g.recess(box_pts(386, y - 24, 410, y + 2), mul=.7)

def gauss_gun(g):
    y = 142
    for q in (-30, 22):                                  # two forked accelerators, one above the other
        z = y + q; g.shape(box_pts(24, z - 9, 250, z + 9), (30, 32, 35), bevel=1); [g.light(60 + i * 46, z - 2.6, 86 + i * 46, z + 2.6, col=ORG, halo=2, core=.35) for i in range(4)]
        gblade(g, [(4, z - 22), (18, z - 27), (250, z - 27), (250, z - 8), (22, z - 8), (4, z - 13)]); gblade(g, [(4, z + 13), (22, z + 8), (250, z + 8), (250, z + 26), (30, z + 26), (4, z + 20)], light=.86)
        for x in (44, 98, 152): g.shape([(x + 4, z - 29), (x + 24, z - 29), (x + 20, z - 7), (x, z - 7)], GBLUE, bevel=2); g.shape([(x, z + 7), (x + 20, z + 7), (x + 24, z + 28), (x + 4, z + 28)], GBLUE, bevel=2, light=.9)
        [g.recess(box_pts(x, z - 23, x + 20, z - 18), mul=.62) for x in (72, 126, 180)]
    g.shape([(196, y - 62), (238, y - 62), (246, y - 54), (246, y + 48), (238, y + 54), (196, y + 54), (190, y + 46), (190, y - 54)], (84, 88, 92), bevel=3.2, mottle=.03); [g.slot(201 + i * 12, y - 48, 208 + i * 12, y + 40) for i in range(3)]
    gauss_frame(g, y); [g.slot(280, y - 27 + i * 14, 362, y - 18 + i * 14) or [g.light(284 + k * 20, y - 24.6 + i * 14, 298 + k * 20, y - 20.4 + i * 14, col=ORG, halo=1.4, core=.3) for k in range(4)] for i in range(3)]

def gauss_cannon(g):
    y = 138
    g.shape(box_pts(30, y - 20, 262, y + 18), (28, 30, 33), bevel=1); g.light(18, y - 6, 236, y + 4, col=ORG, halo=4, power=.8, core=.5)
    gblade(g, [(2, y - 44), (26, y - 58), (262, y - 58), (262, y - 18), (34, y - 18), (2, y - 28)]); gblade(g, [(2, y + 26), (34, y + 16), (262, y + 16), (262, y + 50), (40, y + 56), (2, y + 40)], light=.86)
    g.shape([(66, y - 66), (232, y - 66), (246, y - 46), (52, y - 46)], GBLUE, bevel=3, mottle=.03); g.shape([(70, y + 38), (240, y + 34), (240, y + 58), (94, y + 62)], GBLUE, bevel=3, mottle=.03, light=.9)
    for x in (92, 160): g.shape([(x, y - 44), (x + 34, y - 44), (x + 26, y - 10), (x + 26, y + 8), (x + 34, y + 40), (x, y + 40), (x + 8, y + 8), (x + 8, y - 10)], (84, 88, 92), bevel=2.8, mottle=.03); g.bolt(x + 17, y - 32, 3.2, IRON); g.bolt(x + 17, y + 28, 3.2, IRON); g.light(x + 13, y - 5, x + 21, y + 3, col=ORG, halo=2, core=.4)
    g.recess([(10, y - 42), (28, y - 51), (62, y - 51), (48, y - 38), (10, y - 34)], mul=.68); gauss_frame(g, y); disc(g, 320, y - 10, 21, (52, 55, 60)); disc(g, 320, y - 10, 14, (26, 27, 30)); g.light(0, 0, 0, 0, col=ORG, halo=3, core=.5, pts=[(320 + 9 * np.cos(v), y - 10 + 9 * np.sin(v)) for v in np.linspace(0, 6.283, 28)[:-1]]); [g.slot(x, y - 20, x + 5, y) for x in (280, 289, 347, 356)]

def rail_frame(g, y):
    put(g, 'rail', (262, y - 120, 440, y - 34), 90); loop(g, 408, y + 34, 'rail', w=48); arm(g, 462, y - 46, y + 48, 'rail')
    P = [(250, y - 34), (270, y - 50), (450, y - 50), (476, y - 32), (476, y + 32), (456, y + 48), (280, y + 48), (250, y + 32)]; g.shape(P, GRAPH, bevel=3.8, mottle=.03); g.recess([(274, y - 47), (450, y - 47), (462, y - 38), (264, y - 38)], P, mul=1.55, up=True)
    [g.shape([(x, y - 58), (x + 18, y - 58), (x + 24, y - 40), (x - 6, y - 40)], COLD, bevel=2) for x in (286, 400)]; g.shape([(262, y - 30), (406, y - 30), (416, y - 18), (416, y + 20), (404, y + 32), (262, y + 32)], COLD, bevel=2.4, mottle=.03, light=.84); g.recess([(270, y - 22), (400, y - 22), (408, y - 14), (408, y + 16), (398, y + 24), (270, y + 24)], mul=.42); hazard(g, 424, y - 30, 466, y + 28, 10, 14)

def rail_gun(g):
    y = 144
    for q in (-36, 0, 36):
        z = y + q; g.shape([(24, z - 15), (256, z - 15), (256, z + 15), (24, z + 15), (10, z + 6), (10, z - 6)], GRAPH, bevel=2.6, mottle=.03, light=1.05 - q * .003); g.recess(box_pts(34, z - 12, 250, z - 8), mul=1.6, up=True); g.slot(14, z - 5, 256, z + 5); hotline(g, 2, 250, z, 5.6)
    for x in (46, 106, 166): [g.shape([(x + 4, a), (x + 24, a), (x + 20, b), (x, b)], COLD, bevel=2, mottle=.03) for a, b in ((y - 58, y - 42), (y - 30, y - 6), (y + 6, y + 30), (y + 42, y + 57))]; [g.bolt(x + 12, y + q, 2.6, INK) for q in (-18, 18)]
    g.shape([(216, y - 60), (250, y - 66), (262, y - 58), (262, y + 54), (250, y + 62), (216, y + 56)], GRAPH, bevel=3.2, mottle=.03); [g.slot(224, y - 48 + i * 17, 254, y - 40 + i * 17) for i in range(6)]
    rail_frame(g, y); [g.slot(276, y - 15 + i * 13, 400, y - 7 + i * 13) or hotline(g, 278, 398, y - 11 + i * 13, 4, 1.8) for i in range(3)]

def rail_cannon(g):
    y = 144
    beams(g, 4, 300, y - 54, y + 54, 36, 14, mk=1, lead=22); comb(g, 96, 250, y - 54, 13, 9)
    for x in (44, 116, 188): clamp(g, x, y - 54, y + 54, 36, 14, 34)
    rail_frame(g, y); hotline(g, 4, 398, y + 1, 17, 4); [g.shape([(x, y - 16), (x + 12, y - 16), (x + 12, y + 18), (x, y + 18)], INK, bevel=1.4) for x in (268, 398)]

# --------------------------------------------------------------------------------------------------------------- step 3
def twin(g, fam, y):
    for q in (-1, 1): put(g, fam, (286, y - 100, 424, y - 38) if q < 0 else (286, y + 36, 424, y + 98), 90)

def pulse_frame(g, y):
    twin(g, 'pulse', y); arm(g, 462, y - 46, y + 46, 'pulse'); loop(g, 432, y + 40, 'pulse', w=44, h=52, lean=4)
    housing(g, [(246, y - 44), (270, y - 52), (440, y - 52), (478, y - 32), (478, y + 32), (440, y + 50), (268, y + 50), (246, y + 42)]); collar(g, 232, y, 62, 22); [hull(g, [(x, y - 62), (x + 14, y - 62), (x + 14, y - 40), (x, y - 40)], TITAN, bevel=2) or hull(g, [(x, y + 40), (x + 14, y + 40), (x + 14, y + 60), (x, y + 60)], TITAN, bevel=2) for x in (300, 396)]

def pulse_gun(g):
    y = 110; ys = (y - 42, y - 14, y + 14, y + 42); p = 26
    for z in ys: g.cyl(8, z - 11, 240, z + 11, (110, 108, 120)); [g.light(26 + i * p + 13, z - 6, 26 + (i + 1) * p - 1, z + 6, col=VIOLET, halo=1.6, core=.4) for i in range(8)]
    for i in range(8): g.cyl(26 + i * p, y - 58, 26 + i * p + 12, y + 58, TITAN, cut=3); g.recess(box_pts(33 + i * p, y - 55, 36 + i * p, y + 55), mul=.6, line=0)
    g.shape([(2, y - 62), (26, y - 66), (26, y + 66), (2, y + 62)], TITAN, bevel=3, mottle=.03)
    for z in ys: g.shape([(0, z - 9), (12, z - 9), (12, z + 9), (0, z + 9)], (32, 24, 44), bevel=1); g.light(1, z - 6, 8, z + 6, col=VIOLET, halo=2.4)
    pulse_frame(g, y); grille(g, 262, y - 26, 356, y + 22); plate(g, 366, y - 28, 462, y + 24); hazard(g, 384, y - 16, 432, y + 8, 9, 9)

def pulse_cannon(g):
    y = 110; horn(g, 22, 240, y, 56, 6, 3, bell=1.5)
    pulse_frame(g, y); g.block(262, y - 28, 392, y + 26, (44, 40, 56), cut=6); capsule(g, 268, y - 22, 386, y + 20, 15); plate(g, 400, y - 28, 470, y + 24); hazard(g, 412, y - 15, 452, y + 8, 9, 9)

def ion_head(g, x0, x1, y0, y1, r):
    """Blunt array of the captured guns: steel brows, dark honeycomb, one amber slit in the face."""
    P = [(x0 + 12, y0), (x1 - 10, y0), (x1, y0 + 10), (x1, y1 - 10), (x1 - 10, y1), (x0 + 12, y1)]; g.shape([(x0 + 4, y0 + 4), (x0 + 22, y0 + 4), (x0 + 22, y1 - 4), (x0 + 4, y1 - 4)], (26, 26, 25), bevel=1); g.light(x0 + 6, y0 + (y1 - y0) * .22, x0 + 10, y0 + (y1 - y0) * .78, col=AMBER, halo=3)
    g.shape(P, IRON, bevel=3, mottle=.03); cells(g, x0 + 24, y0 + 11, x1 - 12, y1 - 11, r)
    for s, Y in ((1, y0), (-1, y1)): f = lambda dx, dy: (x0 + dx, Y + s * dy); g.shape([f(-2, -4), f(44, -4), f(36, 10), f(4, 10), f(-2, 6)], (128, 130, 128), bevel=2.2, mottle=.03, light=1 if s > 0 else .84); g.bolt(*f(12, 3), 2.2, IRON); g.bolt(*f(32, 3), 2.2, IRON)

def ion_frame(g, y):
    twin(g, 'ion', y); arm(g, 462, y - 46, y + 46, 'ion'); loop(g, 432, y + 40, 'ion', w=44, h=52, lean=4)
    P = smooth([(226, y - 30), (258, y - 56), (430, y - 56), (478, y - 40), (480, y + 36), (436, y + 54), (258, y + 54), (226, y + 32)], 1); g.shape(P, SHELL, bevel=5, mottle=.04); g.shape([(236, y - 34), (264, y - 50), (300, y - 50), (286, y + 46), (262, y + 46), (236, y + 30)], MOSS, bevel=3, mottle=.04, light=1.2); [g.dot(*q, 1.6) for q in ((246, y - 30), (280, y - 42), (272, y + 38), (246, y + 24))]
    g.recess(smooth([(256, y - 50), (420, y - 50), (466, y - 34), (420, y - 38), (262, y - 38)], 1), P, mul=1.35, up=True, line=.6); g.recess([(226, y + 16), (400, y + 16), (416, y + 4), (482, y + 4), (482, y + 60), (226, y + 60)], P, mul=.70)
    [g.shape(oct_pts(x, y - 66, x + 16, y - 38, 3), IRON, bevel=2) or g.shape(oct_pts(x, y + 36, x + 16, y + 64, 3), IRON, bevel=2) for x in (300, 396)]; g.shape(oct_pts(414, y - 28, 470, y + 18, 5), IRON, bevel=2.4, mottle=.03); hazard(g, 420, y - 22, 464, y + 12, 9, 9)

def amberglass(g, x0, y0, x1, y1, n):
    g.shape(oct_pts(x0 - 6, y0 - 6, x1 + 6, y1 + 6, 6), (32, 31, 27), bevel=2.2); w = (x1 - x0) / n
    m = (y0 + y1) / 2; g.light(x0, m - (y1 - y0) * .30, x1, m + (y1 - y0) * .30, col=AMBER, halo=2.6, power=.8, core=.30)
    for i in range(n + 1): g.shape([(x0 + i * w - 4, y0 - 4), (x0 + i * w + 4, y0 - 4), (x0 + i * w + 4, y1 + 4), (x0 + i * w - 4, y1 + 4)], IRON, bevel=1.6, mottle=.03)

def ion_gun(g):
    y = 110
    for z in (y - 48, y, y + 48): g.shape(smooth([(110, z - 15), (244, z - 17), (244, z + 17), (110, z + 15)], 1), SHELL, bevel=4, mottle=.03, light=1.04 - (z - y) * .002); [g.slot(130 + i * 13, z - 9, 136 + i * 13, z + 9, slant=3) for i in range(3)]; g.slot(174, z - 6, 232, z + 6); g.light(178, z - 3, 228, z + 3, col=AMBER, halo=2, core=.4)
    for z in (y - 48, y, y + 48): ion_head(g, 6, 120, z - 23, z + 22, 4.4)
    g.shape([(150, y - 72), (168, y - 72), (168, y + 70), (150, y + 70)], IRON, bevel=2.6, mottle=.03); [g.bolt(159, y + q, 2.8, (128, 130, 128)) for q in (-62, -24, 24, 60)]
    ion_frame(g, y); amberglass(g, 306, y - 26, 398, y + 6, 4)

def ion_cannon(g):
    y = 110
    g.shape(smooth([(140, y - 52), (250, y - 40), (250, y + 40), (140, y + 52)], 1), SHELL, bevel=5, mottle=.03); [g.slot(158 + i * 15, y - 30, 166 + i * 15, y + 30, slant=4) for i in range(5)]
    ion_head(g, 6, 160, y - 78, y + 76, 8.4); g.shape([(128, y - 66), (160, y - 58), (160, y + 56), (128, y + 64)], SHELL, bevel=3, mottle=.03, light=.9); [g.bolt(146, y + q, 3, IRON) for q in (-44, 0, 42)]
    ion_frame(g, y); disc(g, 348, y - 3, 38, IRON, mottle=.03); disc(g, 348, y - 3, 29, (30, 29, 26)); g.light(0, 0, 0, 0, col=AMBER, halo=4, core=.35, power=.8, pts=[(348 + 20 * np.cos(v), y - 3 + 20 * np.sin(v)) for v in np.linspace(0, 6.283, 40)[:-1]]); [g.dot(348 + 33.5 * np.cos(v), y - 3 + 33.5 * np.sin(v), 1.6) for v in np.arange(8) * np.pi / 4]; [g.shape(box_pts(348 + q, y - 32, 348 + q + 6, y + 26), IRON, bevel=1.6, mottle=.03) for q in (-15, -3, 9)]

BR = ('mag', 'gauss', 'rail', 'pulse', 'ion')
def one(n, fn, peer='gauss_lmg', mask='gauss_lmg_mask'): gunkit.RNG = np.random.default_rng(zlib.crc32(n.encode())); FI.finish(n, fn().array(), peer, mask, target=None, frame=K)
def gun_canvas(b, c): g = Gun((560, 224)); globals()[f'{b}_{c}'](g); return g
def job(n):
    c, b = n.split('_'); one(f'xo_mech_cell_{b}', lambda: draw_cell(b), '../ammo/ammo_gauss_lmg', None) if c == 'cell' else one(f'xo_mech_{c}_{b}', lambda: gun_canvas(b, c))
if __name__ == '__main__':
    from multiprocessing import Pool
    ap = argparse.ArgumentParser(); ap.add_argument('--only'); ns = ap.parse_args(); todo = [f'{c}_{b}' for b in BR for c in ('gun', 'cannon', 'cell')]; todo = [n for n in todo if not ns.only or any(w in n for w in ns.only.split(','))]
    with Pool(min(6, len(todo))) as p: p.map(job, todo, chunksize=1)
