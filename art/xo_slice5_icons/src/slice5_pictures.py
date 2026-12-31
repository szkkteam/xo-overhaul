"""Slice 5 pictures beside the guns: droid guns, vehicle mounts, AntiMatter core and Dark strip project, aircraft builds, four suits, mind shield MK2, Eternal serum.

  python art/xo_slice5_icons/src/slice5_pictures.py [--only droidguns,vehicles,core,air,suits,shield,serum]

Needs vanilla pictures: python tools/art/unity_extract.py textures "mind_shield|missile_tier[34]|torpedo_tier[34]" --out art/_reference/slice5
"""
import argparse, sys, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parents[1]; R = HERE.parents[1]; I = HERE / 'icons'; sys.path[:0] = [str(HERE / "src"), str(R / 'art/xo_slice4_items'), str(R / 'art/xo_weapons_division/src')]
import slice4_projects as P4, slice4_pictures as P, slice3_pictures as P3, gunkit
from slice4_projects import *
import antimatter as AM
from antimatter import sphere, ribs, LITE, ARCS, BONE, LEAD, CHAR, SOOTY, polar
from rail_sonic import beams, clamp, comb, hotline, emitter, HOT, GRAPH, COLD, OLIVE, GUN, AMB, PAINT
from mag_pulse_extra import shear
P.OUT = I; P3.OUT = I; VW = 'groundcombat/ui/item/weapon/'; REF5 = R / 'art/_reference/slice5/texture'; ref5 = lambda n: Image.open(REF5 / n).convert('RGBA')
RAILS = R / 'art/xo_weapons_division/icons/xo_rail_heavy_mk1.png'

def cut(im, boxes):
    """Remove the stock; also vanilla's loose specks."""
    from scipy.ndimage import label, binary_dilation
    a = arr(im); [a.__setitem__((slice(y0, y1), slice(x0, x1), 3), 0) for x0, y0, x1, y1 in boxes]
    L, n = label(a[..., 3] > 128); sz = np.bincount(L.ravel()); sz[0] = 0; near = binary_dilation(L == sz.argmax(), iterations=14); a[..., 3] *= near; return pic(a)

def droidguns():
    """As slice 4: the hand gun with the droid's white arm lock where a soldier has the stock."""
    old = P4.vref; own = {f'{VW}plasma_lmg.png': lambda: cut(old(f'{VW}plasma_lmg.png'), [(432, 56, 560, 200)]), f'{VW}rail_lmg.png': lambda: cut(Image.open(RAILS).convert('RGBA'), [(446, 40, 560, 170)])}
    P4.vref = lambda rel: own[rel]() if rel in own else old(rel); P4.SHELL = {'plasma': ([(402, 72), (540, 72), (548, 80), (548, 128), (540, 136), (402, 122)], (360, 108)), 'rail': ([(430, 70), (536, 70), (544, 78), (544, 126), (536, 134), (430, 120)], (392, 124))}; P4.droidguns(); P4.vref = old

def white_hot(a, gain=1.0):                              # cyan light -> Rail's white
    c = a[..., :3]; w = np.clip((np.minimum(c[..., 1], c[..., 2]) - c[..., 0] - 26) / 50, 0, 1)[..., None]; hi = c.max(2, keepdims=True); a[..., :3] = c * (1 - w) + hi * np.array(HOT) / 255 * gain * w; return a

def cannon_rail():
    """Vanilla plasma cannon body; the lens and its shroud give way to two rails with the white line."""
    src = white_hot(arr(P4.vref(f'{VW}vehicle/vehicle_cannon_plasma.png'))); body = src.copy(); xx = np.arange(560)[None, :]; body[..., 3] *= np.clip((xx - 291) / 1.5, 0, 1); g = Gun((560, 224)); s = .15; xc = 292
    def d(q):
        q.shape([(40, 50), (300, 50), (300, 64), (24, 64)], (74, 78, 86), bevel=2, light=1.25)      # top face: the vanilla body is seen a little from above
        beams(q, 6, 304, 60, 150, 29, 15, mk=2, lead=18); comb(q, 92, 284, 50, 15, 8); hotline(q, 8, 272, 105, 15)
        for x in (74, 146, 218): clamp(q, x, 60, 150, 29, 15, 26); q.shape([(x + 5, 46), (x + 31, 46), (x + 31, 58), (x + 5, 58)], COLD, bevel=1.6, light=1.2)
        q.block(268, 46, 306, 160, GRAPH, cut=4, mottle=.03); q.block(278, 42, 292, 164, COLD, cut=3, mottle=.03); [q.bolt(285, y, 2.4, SOOTY) for y in (54, 84, 126, 154)]
    shear(g, d, s, xc); B = base(pic(body)); g.im = Image.alpha_composite(g.im, B.im); import finish_icons as FI; keep = FI.H; FI.H = HERE
    FI.finish('xo_vehicle_cannon_rail', g.array(), 'vehicle/vehicle_cannon_plasma', 'vehicle/vehicle_cannon_plasma_mask', target=None); FI.H = keep

def lmg_sonic():
    """Vanilla plasma machinegun of the vehicles in olive drab, amber cell, blunt honeycomb head in place of the muzzle."""
    a = arr(P4.vref(f'{VW}vehicle/vehicle_lmg_plasma.png')); c = a[..., :3]; l = c.mean(2, keepdims=True); w = np.clip((c[..., 2] - c[..., 0] - 14) / 40, 0, 1)[..., None]
    from scipy.ndimage import binary_fill_holes, binary_closing; hole = binary_fill_holes(binary_closing(w[..., 0] > .35, iterations=3)); hole[102:129, 206:262] |= l[102:129, 206:262, 0] > 150; w = np.maximum(w, gf(hole.astype(float), .6)[..., None]); red = np.clip((c[..., 0] - np.maximum(c[..., 1], c[..., 2]) - 25) / 30, 0, 1)[..., None]
    t = np.clip((l - 70) / 120, 0, 1); body = l * (np.array([.50, .50, .39]) * t + np.array([.72, .72, .66]) * (1 - t)); hi = c.max(2, keepdims=True) / 255; a[..., :3] = body * (1 - w) * (1 - red) + c * red * (1 - w) + np.array(AMB) * (.10 + .80 * np.clip(hi, 0, 1) ** 1.5) * w; a[..., 3] *= 1 - np.clip((66 - np.arange(540)[None, :]) / 1.5, 0, 1) * (np.arange(160)[:, None] < 150)
    g = base(pic(a)); g.block(100, 8, 132, 108, GUN, cut=3, mottle=.03); [g.slot(108 + i * 8, 18, 112 + i * 8, 98, slant=2) for i in range(3)]; emitter(g, 4, 108, 0, 116, 5.0); save_keep5(g, 'xo_vehicle_lmg_sonic')
def save_keep5(g, name): g.im.crop((*g.xy(0, 0), *g.xy(g.w, g.h))).resize((g.w, g.h), Image.LANCZOS).save(I / f'{name}.png')
def vehicles(): cannon_rail(); lmg_sonic()

def core():
    """Same housing as the other two cores: lead ends, dead black tube, the lightless sphere in ceramic jaws. Then the Dark gun strip project."""
    a = arr(Image.open(R / 'mods/_xo_slice3/texture/strategy/ui/engineering/xo_core_energy.png').convert('RGBA')); c = a[..., :3]; r, g_, b = c[..., 0], c[..., 1], c[..., 2]; w = np.clip((np.minimum(g_, b) - r - 10) / 30, 0, 1)[..., None]; l = c.mean(2, keepdims=True); hi = c.max(2, keepdims=True)
    from scipy.ndimage import binary_fill_holes; fill = binary_fill_holes(w[..., 0] > .5); w = np.maximum(w, gf(fill.astype(float), .5)[..., None]); yy, xx = np.mgrid[:165, :248]
    glass = np.clip((r[..., None] - 60) / 190, 0, 1) * ((yy - (83 - (xx - 130) * .20)) < -17)[..., None]; dark = np.array([15, 15, 18]) + glass * np.array([120, 118, 130]); a[..., :3] = l * .74 * np.array([1.0, .99, 1.02]) * (1 - w) + dark * w
    g = base(pic(a)); al = g.im.getchannel('A').copy(); x, y = 131, 81
    for q in (-36, 36):                                  # ceramic rings that carry the jaws
        X, Y = x + q, y - q * .17; g.shape(ell(X, Y, 8, 28), BONE, bevel=2.2, mottle=.05, light=1 if q < 0 else .86); g.shape(ell(X + (3 if q < 0 else -3), Y, 5, 22), (18, 18, 21), bevel=1, ao=0)
        s = 1 if q < 0 else -1; [g.shape([(X + s * 5, Y + v * 1.0 - 4), (X + s * 19, Y + v * .62 - 3), (X + s * 19, Y + v * .62 + 3), (X + s * 5, Y + v + 4)], BONE, bevel=1.6, mottle=.04, light=.95) for v in (-15, 15)]
    sphere(g, x, y, 20, ARCS[4], 1.15)
    for q in (-1, 1): g.shape([(x + q * 34, y - q * 5.8 - 3.4), (x + q * 17, y - q * 2.9 - 2.4), (x + q * 17, y - q * 2.9 + 2.4), (x + q * 34, y - q * 5.8 + 3.4)], BONE, bevel=1.4, light=.9)
    g.shape(ell(45, 94, 8.4, 11), (12, 12, 14), bevel=1.4, ao=0); g.light(0, 0, 0, 0, col=LITE, halo=1.6, power=.7, pts=[(45 + 6.2 * np.cos(v), 94 + 8.4 * np.sin(v)) for v in np.linspace(-2.6, -.6, 12)] + [(45 + 5.0 * np.cos(v), 94 + 7.0 * np.sin(v)) for v in np.linspace(-.6, -2.6, 12)])
    save_keep5(g, 'xo_core_anti'); P4.strips({'dark': ('alien_dark_rifle', 'anti')}, I)

def air():
    """Vanilla has a project picture for the tier 4 cannon only; missile and torpedo are its item pictures in the pose of tier 1-3."""
    for k, w in (('missile', 236), ('torpedo', 226)):
        im = ref5(f'strategy/ui/aircraft_weapons/{k}_tier4.png').transpose(Image.FLIP_LEFT_RIGHT); im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 60 else 0).getbbox()); S = 4; im = im.resize((w * S, round(im.height * w * S / im.width)), Image.LANCZOS).rotate(15, Image.BICUBIC, expand=True); im = im.crop(im.getbbox())
        f = min(1, 236 * S / im.width); im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS); B = Image.new('RGBA', (248 * S, 165 * S)); B.alpha_composite(im, ((B.width - im.width) // 2, (B.height - im.height) // 2)); a = arr(B.resize((248, 165), Image.LANCZOS)); a[..., :3] = a[..., :3] * 1.12 + 4; pic(a).save(I / f'xo_air_{k}_tier4.png')

# --------------------------------------------------------------------------------------------------------------- suits
HC = 124
def mirror(P, s): return [(HC + s * p, v) for p, v in P]
def devastator():
    """Colossus as a wall: gunmetal, blood red slabs, a gorget up to the visor and a visor behind three bars."""
    a = arr(vref('strategy/ui/engineering/soldier_armour_colossus.png')); c = a[..., :3]; l = c.mean(2, keepdims=True); hot = np.clip((c[..., 0] - np.maximum(c[..., 1], c[..., 2]) - 60) / 50, 0, 1)[..., None]
    a[..., :3] = (l * .98 * np.array([1.0, 1.0, 1.04]) + 2) * (1 - hot) + c * hot * np.array([1.0, .8, .8]); g = base(pic(a)); RED_, G_, D_ = (112, 32, 28), (64, 66, 71), (36, 37, 41)
    for s in (-1, 1):
        q = 1.06 if s < 0 else .84; X = lambda P_: mirror(P_, s)
        g.shape(X([(44, 74), (62, 60), (78, 66), (74, 98), (56, 112), (44, 104)]), G_, bevel=3, light=q, mottle=.03); g.recess(X([(50, 80), (62, 69), (71, 73), (68, 93), (56, 102), (50, 98)]), mul=.70); g.bolt(HC + s * 61, 66, 2, D_)
        for dy, k in ((40, .72), (20, .86), (0, 1)): g.shape(X([(68, 62 + dy), (84, 46 + dy), (112, 56 + dy), (126, 82 + dy), (126, 104 + dy), (96, 90 + dy), (72, 86 + dy)]), RED_ if dy == 0 else G_, bevel=3.2, light=q * k, mottle=.05, wear=.4)
        g.recess(X([(78, 63), (87, 53), (107, 61), (117, 80), (97, 78), (80, 76)]), mul=.72); [g.bolt(HC + s * x, y, 2.4, D_) for x, y in ((75, 80), (120, 92), (87, 49.5))]
    g.shape([(HC - 48, 66), (HC - 34, 58), (HC + 34, 58), (HC + 48, 66), (HC + 40, 84), (HC - 40, 84)], G_, bevel=3, mottle=.03); g.recess([(HC - 34, 63), (HC + 34, 63), (HC + 38, 68), (HC - 38, 68)], mul=1.4, up=True); [g.slot(HC - 25 + i * 11, 71, HC - 19 + i * 11, 80) for i in range(5)]
    g.shape([(HC - 30, 104), (HC + 30, 104), (HC + 38, 124), (HC + 22, 148), (HC - 22, 148), (HC - 38, 124)], RED_, bevel=3, mottle=.05, wear=.4); g.recess([(HC - 22, 110), (HC + 22, 110), (HC + 28, 124), (HC + 16, 141), (HC - 16, 141), (HC - 28, 124)], mul=.72); g.shape([(HC - 5, 112), (HC + 5, 112), (HC + 5, 139), (HC - 5, 139)], G_, bevel=1.5)
    g.shape([(HC - 7, 0), (HC + 7, 0), (HC + 9, 25), (HC - 9, 25)], RED_, bevel=2.4, mottle=.05)
    for x in (-18, 0, 18): g.shape([(HC + x - 3, 35), (HC + x + 3, 35), (HC + x + 2.6, 63), (HC + x - 2.6, 63)], D_, bevel=1.4)
    g.shape([(HC - 40, 30), (HC - 30, 24), (HC + 30, 24), (HC + 40, 30), (HC + 36, 38), (HC - 36, 38)], G_, bevel=2.4, mottle=.03); save(g, 'soldier_armour_xo_devastator', halo=False)

BLUES = {'sentinel': (146, 163, 182), 'warder': (58, 78, 106), 'paragon': (30, 34, 43)}; ICE = (150, 206, 236)
def exo(k):
    """Exosuit in steel blue with white panels and a cold blue visor; lift jets behind the shoulders. Each step deeper in colour and heavier. Colours follow the outfits in art/xo_slice5_armour."""
    a = arr(vref('strategy/ui/engineering/soldier_armour_exosuit.png')); c = a[..., :3]; r, g_, b = c[..., 0], c[..., 1], c[..., 2]; l = c.mean(2, keepdims=True); yy, xx = np.mgrid[:165, :248]
    vis = np.clip((r - b - 40) / 40, 0, 1) * (yy < 74) * (np.abs(xx - 124) < 40); org = np.clip((r - b - 40) / 40, 0, 1) * (vis < .02); grn = np.clip((g_ - b - 5) / 10, 0, 1) * (1 - org) * (1 - vis); B_ = np.array(BLUES[k]) / 105.
    o = c * (1 - grn[..., None]) + (l * B_ * 1.05 + 3) * grn[..., None]; o = o * (1 - org[..., None]) + l * np.array([1.4, 1.45, 1.5]) * org[..., None]; hi = c.max(2, keepdims=True); vv = np.clip(hi / 215, 0, 1.1); o = o * (1 - vis[..., None]) + (np.array([30, 96, 146]) * vv + np.array([70, 100, 110]) * np.clip(vv - .55, 0, 1) * 1.5) * vis[..., None]; a[..., :3] = o
    g = base(pic(a)); W, D_, T = (186, 192, 198) if k != 'paragon' else (204, 210, 216), (48, 52, 60) if k != 'paragon' else (30, 33, 40), BLUES[k]; under = Gun((248, 165)); step = {'sentinel': 0, 'warder': 1, 'paragon': 2}[k]
    for s in (-1, 1):                                    # lift jets, drawn behind the suit
        X = lambda P_: mirror(P_, s); q = 1.05 if s < 0 else .85; u = 10 - step * 3; under.shape(X([(30, 92), (44, 52 + u), (56, 20 + u), (72, 10 + u), (90, 26 + u), (104, 74 + u), (100, 128), (40, 128)]), D_, bevel=3.4, light=q * 1.25, mottle=.03)
        under.shape(X([(59, 25 + u), (71, 17 + u), (85, 30 + u), (92, 58 + u), (66, 60 + u)]), W if step != 1 else T, bevel=2.4, light=q * .9, mottle=.04); under.recess(X([(62, 64 + u), (93, 62 + u), (96, 74 + u), (62, 78 + u)]), mul=.55); [under.slot(min(HC + s * 68, HC + s * 81), 33 + u + i * 8, max(HC + s * 68, HC + s * 81), 36 + u + i * 8) for i in range(3)]
        under.light(0, 0, 0, 0, col=ICE, halo=2.4, power=.8, pts=X([(94, 36 + u), (96.5, 36 + u), (106, 68 + u), (103, 69 + u)])); [under.bolt(HC + s * x, y + u, 1.8, D_) for x, y in ((50, 50), (76, 14))]
    g.im = Image.alpha_composite(under.im, g.im)
    for s in (-1, 1):
        X = lambda P_: mirror(P_, s); q = 1.04 if s < 0 else .84
        g.shape(X([(30, 88), (47, 84), (55, 92), (52, 112), (38, 120), (29, 110)]), W, bevel=2.2, light=q * .92, mottle=.03); g.recess(X([(35, 93), (46, 90), (49, 95), (47, 108), (39, 112), (35, 107)]), mul=.80); g.dot(HC + s * 33, 91, 1.1)
        if step:                                         # Warder and Paragon: real plate over the shoulder
            for dy, k_ in ((22, .80), (0, 1)): g.shape(X([(62, 84 + dy), (76, 72 + dy), (100, 82 + dy), (117, 106 + dy), (112, 120 + dy), (88, 106 + dy), (66, 102 + dy)]), W if step == 2 and not dy else T, bevel=3, light=q * k_, mottle=.03)
            if step == 2: g.light(0, 0, 0, 0, col=ICE, halo=2, power=.8, pts=X([(74, 98), (90, 101), (108, 115), (106, 117.5), (89, 104), (74, 101)]))
            else: g.shape(X([(74, 80), (80, 77), (99, 86), (108, 100), (101, 98), (88, 92), (75, 89)]), W, bevel=1.6, light=q * .9, mottle=.03); g.bolt(HC + s * 69, 95, 2, D_); g.bolt(HC + s * 108, 112, 2, D_)
        if step == 2: g.shape(X([(34, 30), (43, 20), (47, 44), (42, 62), (36, 52)]), W, bevel=2.2, light=q * .95, mottle=.03)
    if step: g.shape([(HC - 32, 76), (HC + 32, 76), (HC + 26, 92), (HC, 99), (HC - 26, 92)], T, bevel=2.8, mottle=.03, light=1.05); g.recess([(HC - 23, 80), (HC + 23, 80), (HC + 19, 88), (HC, 93), (HC - 19, 88)], mul=.72)
    if step == 1:                                        # Warder: two white chest panels
        for q in (-1, 1): g.shape(mirror([(6, 108), (27, 104), (31, 126), (26, 140), (6, 132)], q), W, bevel=2.4, mottle=.03, light=1 if q < 0 else .88); g.recess(mirror([(10, 113), (23, 110), (26, 125), (22, 133), (10, 127)], q), mul=.82)
    if step == 2:                                        # Paragon: white crest, a white V over the chest, cold light in its fold
        g.shape([(HC - 5, 0), (HC + 5, 0), (HC + 7, 9), (HC, 15), (HC - 7, 9)], W, bevel=1.8)
        for q in (-1, 1): g.shape(mirror([(0, 128), (52, 102), (56, 109), (50, 116), (0, 142)], q), W, bevel=2.4, mottle=.03, light=1 if q < 0 else .88); g.light(0, 0, 0, 0, col=ICE, halo=2, power=.8, pts=mirror([(0, 145), (44, 122.5), (44, 125), (0, 148)], q))
    save(g, f'soldier_armour_xo_{k}', halo=False)
def suits(): devastator(); [exo(k) for k in BLUES]

def shield():
    """Vanilla's blue orb in a cage: a steel equator with four clamps and a cold inner ring."""
    g = base(ref5('groundcombat/ui/item/weapon/mind_shield.png')); x, y, r = 135, 113, 67; al = arr(ref5('groundcombat/ui/item/weapon/mind_shield.png'))[..., 3]; ys, xs = np.where(al > 128); x, y, r = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2, (xs.max() - xs.min() + 1) / 2
    for q, w_, pw in ((.40, 1.6, .75), (.56, 1.1, .45)): g.light(0, 0, 0, 0, col=(96, 214, 236), halo=3, power=pw, pts=AM.ring_pts(x, y + 4, r * q - w_, r * q + w_, 0, 2 * np.pi - .001, 60))
    g.shape(AM.ring_pts(x, y, r * .86, r * 1.13, 0, 2 * np.pi - .0005, 90), (70, 78, 90), bevel=3.4, mottle=.03)
    for v in np.arange(16) * np.pi / 8 + np.pi / 16: g.dot(*polar(x, y, r * 1.0, v), 1.3)
    for v in np.arange(4) * np.pi / 2 + np.pi / 4: f = lambda k, t: (x + k * r * np.cos(v) - t * r * np.sin(v), y + k * r * np.sin(v) + t * r * np.cos(v)); g.shape([f(.62, -.08), f(.84, -.17), f(1.22, -.17), f(1.22, .17), f(.84, .17), f(.62, .08)], (150, 156, 164), bevel=2.6, mottle=.03); g.recess([f(.90, -.09), f(1.14, -.09), f(1.14, .09), f(.90, .09)], mul=.58); g.bolt(*f(1.02, 0), 2.4, (190, 194, 198))
    P3.save(g, 'xo_mind_shield_mk2')

def reactor():
    """Vanilla's plasma reactor bolted into the airframe's cradle (item 560x224, project 248x165)."""
    im = ref5('strategy/ui/aircraft_weapons/engine_tier3.png'); a = arr(im); ys, xs = np.where(a[..., 3] > 128); cx, cy = 273, 112; G_, D_ = (92, 98, 106), (46, 49, 55); u = Gun((560, 224)); o = Gun((560, 224))
    u.shape([(cx - 118, 150), (cx + 118, 150), (cx + 132, 176), (cx + 112, 206), (cx - 112, 206), (cx - 132, 176)], D_, bevel=4, mottle=.03); u.recess([(cx - 100, 156), (cx + 100, 156), (cx + 108, 166), (cx - 108, 166)], mul=1.5, up=True)
    for q in (-1, 1): u.shape(mir(cx, [(84, 44), (104, 34), (126, 52), (130, 168), (92, 176), (84, 120)], q), G_, bevel=3.4, light=1.08 if q < 0 else .84, mottle=.03); u.recess(mir(cx, [(100, 58), (114, 62), (117, 118), (102, 122)], q), mul=.6)
    for q in (-1, 1):
        o.shape(mir(cx, [(56, 158), (100, 128), (118, 140), (116, 162), (78, 190), (52, 184)], q), G_, bevel=3.4, light=1.08 if q < 0 else .84, mottle=.03); o.shape(mir(cx, [(70, 164), (96, 146), (104, 151), (102, 160), (80, 176), (68, 174)], q), (176, 98, 34), bevel=1.6, light=1 if q < 0 else .84, wear=.4)
        for x, y in ((62, 174), (110, 144), (118, 60), (118, 156)): (o if y > 140 else u).bolt(cx + q * x, y, 3, D_)
        [u.light(cx + q * 108 - 4, 72 + i * 15, cx + q * 108 + 4, 77 + i * 15, col=(84, 214, 232), halo=2, power=.8) for i in range(3)]
    o.shape([(cx - 44, 176), (cx + 44, 176), (cx + 54, 200), (cx - 54, 200)], G_, bevel=3, mottle=.03); [o.slot(cx - 34 + i * 15, 182, cx - 26 + i * 15, 194) for i in range(5)]
    B = base(im); u.im = Image.alpha_composite(Image.alpha_composite(u.im, B.im), o.im); P3.save(u, 'xo_reactor_plasma'); q = Image.open(I / 'xo_reactor_plasma.png'); q = q.crop((cx - 160, 0, cx + 160, 213)); q.resize((248, 165), Image.LANCZOS).save(I / 'xo_air_reactor_plasma.png')
def mir(c, P_, s): return [(c + s * p, v) for p, v in P_]

def outlines():
    """Air combat outlines of the Heavy Fusion missile and torpedo in vanilla's style: grey body, light lines (100x34)."""
    S = 8; L_, F_ = (214, 216, 212, 255), (92, 94, 94, 235)
    def draw(n, polys, lines, dots):
        im = Image.new('RGBA', (100 * S, 34 * S)); d = ImageDraw.Draw(im); z = lambda P_: [(x * S, y * S) for x, y in P_]
        for P_ in polys: d.polygon(z(P_), fill=F_); d.line(z(P_ + P_[:1]), fill=L_, width=int(1.1 * S), joint='curve')
        for P_ in lines: d.line(z(P_), fill=L_, width=int(.9 * S))
        for x, y, r_ in dots: d.ellipse(((x - r_) * S, (y - r_) * S, (x + r_) * S, (y + r_) * S), fill=(255, 255, 255, 255), outline=L_)
        im.resize((100, 34), Image.LANCZOS).save(I / f'{n}.png')
    draw('xo_missile_tier4', [[(2, 12), (9, 12), (9, 22), (2, 22)], [(8, 5), (15, 5), (19, 9), (19, 25), (15, 29), (8, 29)], [(19, 11), (80, 11), (90, 14), (95, 17), (90, 20), (80, 23), (19, 23)]], [[(25, 11), (25, 23)], [(29, 11), (29, 23)], [(68, 11), (68, 23)], [(76, 11), (76, 23)], [(34, 14), (62, 14)], [(34, 20), (62, 20)], [(83, 12), (83, 22)]], [(72, 17, 1.7)])
    draw('xo_torpedo_tier4', [[(1, 8), (9, 8), (9, 26), (1, 26)], [(4, 1), (9, 1), (10, 33), (4, 33)], [(9, 10), (26, 7), (26, 27), (9, 24)], [(26, 5), (68, 5), (68, 29), (26, 29)], [(68, 1), (73, 1), (74, 33), (68, 33)], [(74, 9), (86, 12), (97, 17), (86, 22), (74, 25)]], [[(17, 9), (17, 25)], [(31, 5), (31, 29)], [(63, 5), (63, 29)], [(36, 9), (42, 9)], [(36, 25), (42, 25)], [(86, 12), (86, 22)]], [(47, 14, 1.8), (47, 20, 1.8), (52.5, 17, 1.8)])

def serum():
    old = P3.sign
    def sign(kind, S=512):
        if kind != 'eternal_flesh': return old(kind, S)
        m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m); t = np.linspace(0, 2 * np.pi, 200); P_ = [((1 + .86 * np.cos(v) / (1 + np.sin(v) ** 2)) * S / 2, (1 + 1.25 * np.sin(v) * np.cos(v) / (1 + np.sin(v) ** 2)) * S / 2) for v in t]
        [d.ellipse((x - S * .075, y - S * .075, x + S * .075, y + S * .075), fill=255) for x, y in P_]      # endless loop
        return m
    P3.sign = sign; P3.SPECIES['eternal'] = (206, 200, 226); P3.SERUMS['eternal_flesh'] = 'eternal'; P3.serum('eternal_flesh'); P3.sign = old

GROUPS5 = dict(droidguns=droidguns, vehicles=vehicles, core=core, air=air, suits=suits, shield=shield, serum=serum, reactor=reactor, outlines=outlines)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--only'); ns = ap.parse_args()
    for k, fn in GROUPS5.items():
        if not ns.only or k in ns.only.split(','): gunkit.RNG = np.random.default_rng(zlib.crc32(k.encode())); fn(); print('done', k)
