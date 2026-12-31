"""Recoloured paperdoll + portrait torso overlays for the xo soldier armours, and the Jackal battle texture.

The game draws the vanilla ArmorID layer first and the item's PortraitAndPaperdollLayers images with the same
suffix on top (PortraitLayerManagementSystem / PaperDollSpriteMerger), so every file here is the vanilla layer
recoloured, keeping only the pixels that changed.

  python paint.py [name ...]        overlays for those suits (default all) + Jackal texture when jackal is listed
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = 'C:/workspace/xenonauts-mods/'
ART = ROOT + 'art/xo_release_paperdoll/'
VAN = ART + 'tmp/texture/'
UI = VAN + 'strategy/ui/'
MOD = ROOT + 'mods/_xo_next/texture/'

SUITS = {  # name: ArmorID
    'jackal': 'combat', 'buzzard': 'warden', 'direwolf': 'guardian', 'alphawolf': 'guardian',
    'ripper': 'colossus', 'devastator': 'colossus', 'sentinel': 'exosuit', 'warder': 'exosuit', 'paragon': 'exosuit',
}


def hsv(rgb):
    im = np.asarray(Image.fromarray(rgb.astype(np.uint8), 'RGB').convert('HSV')).astype(float)
    return im[..., 0] * 360 / 255, im[..., 1] / 255, im[..., 2] / 255


def lum(rgb):
    return rgb[..., 0] * .299 + rgb[..., 1] * .587 + rgb[..., 2] * .114


def paint(out, mask, colour, gamma=1.0, ref=None):
    """colour with the source's shading: ref luminance maps to colour, highlights run towards white"""
    if mask.sum() == 0:
        return
    L = lum(SRC)
    ref = ref or max(np.median(L[mask]), 8)
    k = (L / ref) ** gamma
    col = np.array(colour, float)
    new = col * np.minimum(k, 1.0)[..., None]
    hi = np.clip((k - 1.0) * .45, 0, .8)[..., None]
    new = new + (255 - new) * hi * (.35 + .65 * col.mean() / 255)
    out[mask] = new[mask]


def poly(size, pts, mirror):
    """mask from polygons given for the viewer's left half; mirror = x of the symmetry axis or None"""
    m = Image.new('L', size, 0)
    d = ImageDraw.Draw(m)
    for p in pts:
        d.polygon(p, fill=255)
        if mirror:
            d.polygon([(2 * mirror - x, y) for x, y in p], fill=255)
    return np.asarray(m) > 127


def accent(out, pts, within, colour, mirror, soft=True):
    """a coloured plate: the polygon follows an edge of the drawing, and the drawing's light and lines stay
    (the colour is multiplied with the source's shading, nothing is painted flat or outlined)"""
    h, w = SRC.shape[:2]
    m = Image.new('L', (w * 4, h * 4), 0)
    d = ImageDraw.Draw(m)
    for p in pts:
        d.polygon([(x * 4, y * 4) for x, y in p], fill=255)
        if mirror:
            d.polygon([((2 * mirror - x) * 4, y * 4) for x, y in p], fill=255)
    m = np.asarray(m.resize((w, h), Image.LANCZOS)).astype(float) / 255 * within
    hit = m > .02
    if not hit.any():
        return
    L = lum(SRC)
    ref = max(np.percentile(L[m > .5] if (m > .5).any() else L[hit], 85), 8)
    new = out.copy()
    paint(new, hit, colour, ref=ref)
    out[hit] = (out + (new - out) * m[..., None])[hit]


# ---------------------------------------------------------------- suit families
def exo(out, a, y, doll, P):
    H, S, V = HSVc
    green = a & (H > 45) & (H < 170) & (S > .10)
    vis = a & ((H < 40) | (H > 345)) & (S > .55) & (V > .25) & (y < (262 if doll else 0))
    brown = a & ~green & ~vis & ((H <= 45) | (H > 340)) & (S > .12) & (V < .45)
    def smooth(m):
        return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(7))) > 127
    green = smooth(green) & a & ~vis
    brown = smooth(brown) & a & ~vis & ~green
    brown |= a & ~green & ~vis & (V < .32) & (y > (1000 if doll else 9999))  # recesses and knee pads
    paint(out, green, P['plate'], gamma=P.get('g', .9))
    paint(out, vis, P['visor'])
    paint(out, brown, P['under'])
    if doll:
        pts = {'shoulder': [[(542, 348), (565, 384), (598, 458), (578, 466), (567, 458), (523, 483), (527, 517),
                             (497, 523), (463, 547), (456, 563), (440, 565), (437, 542), (445, 500), (480, 397),
                             (510, 360)]],
               'chest': [[(677, 358), (701, 360), (693, 405), (678, 405)]],
               'thigh': [[(565, 1012), (590, 1012), (602, 1040), (630, 1052), (657, 1040), (676, 1048), (688, 1130),
                          (690, 1262), (662, 1300), (662, 1346), (640, 1362), (618, 1348), (594, 1362), (568, 1340),
                          (548, 1332), (543, 1230)]],
               'fore': [[(509, 725), (570, 722), (580, 770), (598, 815), (570, 840), (550, 842), (535, 820),
                         (520, 760)]]}
        axis = 764  # the light suit stands right of the canvas centre
        chev = [[(697, 405), (722, 450), (765, 450), (765, 427), (731, 427), (711, 391)]]
        line = [[(695, 413), (720, 458), (765, 458), (765, 467), (716, 467), (689, 418)]]
    else:
        pts = {'shoulder': [[(0, 343), (29, 326), (53, 362), (88, 437), (67, 449), (61, 441), (11, 471), (0, 471)]],
               'chest': [[(167, 341), (188, 340), (179, 383), (169, 383)]]}
        axis = 250
        chev = [[(183, 384), (215, 432), (250, 432), (250, 409), (224, 409), (197, 366)]]
        line = [[(180, 393), (212, 440), (250, 440), (250, 448), (208, 448), (175, 398)]]
    paintable = green | brown
    for k in P.get('white', []):
        if k in pts:
            accent(out, pts[k], paintable, P['wc'], axis)
    if P.get('chevron'):
        accent(out, chev, paintable, P['wc'], axis)
        accent(out, line, paintable, P['visor'], axis)


def colossus(out, a, y, doll, P):
    H, S, V = HSVc
    red = a & ((H < 14) | (H > 330)) & (S > .6) & (V > .2)
    gold = a & (H > 20) & (H < 55) & (S > .4) & (V > .18)
    cross = a & (H > 80) & (H < 160) & (S > .5) & (V > .3)  # the medical cross of the extra armour stays green
    steel = a & ~red & ~gold & ~cross
    paint(out, steel, P['plate'], gamma=P.get('g', 1.0))
    paint(out, red, P['visor'])
    paint(out, gold, P['trim'], gamma=.8)
    if doll:
        axis = 750
        sh = [[(530, 270), (539, 269), (561, 353), (553, 362), (507, 370), (472, 391), (460, 388), (431, 372),
               (431, 327), (460, 297), (497, 276)]]
        chest = [[(750, 320), (697, 321), (664, 362), (664, 369), (710, 408), (717, 412), (750, 412)]]
        thigh = [[(637, 1208), (684, 1204), (690, 1213), (658, 1316), (649, 1321), (613, 1317), (609, 1309)]]
        stripes = [[(540 + i * 15, 1396), (547 + i * 15, 1396), (536 + i * 15, 1420), (529 + i * 15, 1420)]
                   for i in range(3)]
        crest = [[(737, 60), (750, 58), (750, 117), (735, 117)]]
    else:
        axis = 250
        sh = [[(0, 267), (35, 260), (44, 267), (62, 340), (58, 352), (17, 362), (0, 362)]]
        chest = [[(250, 311), (189, 311), (161, 354), (161, 364), (208, 398), (250, 398)]]
        thigh = []
        stripes = [[(17 + i * 12, 382), (23 + i * 12, 382), (15 + i * 12, 404), (9 + i * 12, 404)] for i in range(3)]
        crest = [[(240, 21), (250, 20), (250, 34), (239, 34)]]
    accent(out, sh, steel, P['accent'], axis)
    accent(out, chest, steel, P['accent'], axis)
    if thigh:
        accent(out, thigh, steel, P['accent'], axis)
    if P.get('stripes'):
        accent(out, stripes, steel, P['stripes'], None)
    if P.get('crest'):
        accent(out, crest, a & ~red, P['accent'], axis)


def guardian(out, a, y, doll, P):
    H, S, V = HSVc
    L = lum(SRC)
    patch = a & (H > 20) & (H < 60) & (S > .45) & (V > .2)
    if doll:  # upper sleeve above the elbow pad, forearm below it, and the trousers from the belt down
        sleeves = [[(420, 420), (532, 428), (566, 468), (594, 512), (600, 560), (592, 622), (578, 655), (572, 683),
                    (474, 654), (420, 640)],
                   [(478, 814), (520, 795), (560, 781), (583, 780), (594, 794), (567, 806), (565, 860), (569, 914),
                    (545, 914), (512, 888), (486, 862), (460, 822)]]
        cloth = (poly((SRC.shape[1], SRC.shape[0]), sleeves, 764) | (((y > 990) | ((y > 962) & (np.abs(np.arange(SRC.shape[1])[None, :] - 764) < 142))) & (y < 1692))) & a & ~patch
    else:
        sleeves = [[(0, 403), (28, 388), (42, 406), (72, 475), (80, 500), (0, 500)]]
        cloth = poly((SRC.shape[1], SRC.shape[0]), sleeves, 250) & a & ~patch
    gear = a & ~cloth & ~patch & ((y < 1692) if doll else True)  # the boots stay as they are
    paint(out, gear, P['gear'], gamma=P.get('g', .9), ref=40)
    paint(out, cloth, P['cloth'], gamma=.85, ref=120)
    if doll:
        axis = 764
        band = [[(563, 419), (649, 391), (660, 421), (574, 452)]]
        tab = [[(608, 495), (660, 485), (679, 553), (627, 565)]]
    else:
        axis = 250
        band = [[(47, 375), (131, 350), (139, 388), (59, 409)]]
        tab = [[(95, 453), (147, 442), (155, 499), (108, 500)]]
    if P.get('stripes'):
        accent(out, band, a, P['stripes'], axis)
    if P.get('tab'):
        accent(out, tab, a, P['tab'], axis)


def warden(out, a, y, doll, P):
    H, S, V = HSVc
    cloth = a & (H > 165) & (H < 240) & (S > .16)
    patch = a & (H > 20) & (H < 60) & (S > .45)
    paint(out, cloth, P['cloth'], gamma=.85, ref=70)
    rest = a & ~cloth & ~patch & (lum(SRC) > 62)
    paint(out, rest, P['plate'], gamma=1.0, ref=130)


def combat(out, a, y, doll, P):
    H, S, V = HSVc
    cloth = a & (H > 165) & (H < 240) & (S > .16)
    patch = a & (H > 20) & (H < 60) & (S > .45)
    dark = a & ~cloth & ~patch
    x = np.arange(SRC.shape[1])[None, :].repeat(SRC.shape[0], 0)
    if doll:
        gearline = [[(764, 270), (420, 290), (400, 620), (540, 720), (570, 830), (594, 830), (594, 1000), (622, 1120),
                     (764, 1120)]]
        vest = dark & (poly((SRC.shape[1], SRC.shape[0]), gearline, 764) | (y < 262))
        plate = [[(764, 488), (724, 488), (690, 462), (682, 452), (609, 480), (620, 536), (642, 594), (660, 615),
                  (764, 615)]]
        axis = 764
    else:
        vest = dark
        plate = [[(250, 458), (213, 458), (182, 430), (175, 422), (170, 427), (118, 450), (107, 445), (95, 449),
                  (95, 480), (105, 500), (250, 500)]]
        axis = 250
    paint(out, cloth, P['cloth'], gamma=.9, ref=75)
    paint(out, vest, P['vest'], gamma=.8, ref=34)
    if y.max() > 1000 and y[a].max() < 260:  # helmet layer
        return
    accent(out, plate, vest, P['plate'], axis)


FAMILY = {'exosuit': exo, 'colossus': colossus, 'guardian': guardian, 'warden': warden, 'combat': combat}

PALETTE = {
    'sentinel': dict(plate=(112, 130, 148), under=(42, 46, 54), visor=(52, 140, 205), wc=(214, 215, 208),
                     white=['shoulder', 'chest'], g=.8),
    'warder': dict(plate=(52, 74, 110), under=(32, 36, 46), visor=(52, 140, 205), wc=(212, 212, 204),
                   white=['shoulder', 'chest', 'thigh'], g=.85),
    'paragon': dict(plate=(36, 44, 66), under=(22, 24, 32), visor=(80, 200, 238), wc=(226, 230, 234),
                    white=['shoulder', 'thigh', 'fore'], chevron=True, g=.85),
    'ripper': dict(plate=(84, 76, 70), accent=(158, 88, 48), visor=(240, 160, 30), trim=(196, 120, 40),
                   stripes=(222, 170, 45), g=1.0),
    'devastator': dict(plate=(48, 48, 54), accent=(150, 32, 32), visor=(235, 20, 20), trim=(120, 34, 34),
                       crest=True, g=1.05),
    'direwolf': dict(gear=(78, 82, 92), cloth=(54, 55, 62), tab=(215, 130, 40)),
    'alphawolf': dict(gear=(46, 48, 56), cloth=(70, 74, 86), stripes=(224, 226, 228), g=1.0),
    'buzzard': dict(cloth=(148, 114, 76), plate=(132, 136, 142)),
    'jackal': dict(cloth=(72, 80, 94), vest=(116, 98, 62), plate=(140, 146, 154)),
}


def overlay(name, path):
    global SRC, HSVc
    im = np.asarray(Image.open(path).convert('RGBA')).astype(float)
    SRC, A = im[..., :3], im[..., 3]
    HSVc = hsv(SRC)
    doll = im.shape[0] > 1000
    y = np.arange(im.shape[0])[:, None].repeat(im.shape[1], 1)
    a = A > 8
    a &= ~((y > (1450 if doll else 9999)) & (lum(SRC) < 45) & (A < 250))  # floor shadow stays vanilla
    out = SRC.copy()
    FAMILY[SUITS[name]](out, a, y, doll, PALETTE[name])
    changed = (np.abs(out - SRC).max(axis=2) > 5) & a
    res = np.dstack([np.clip(out, 0, 255), np.where(changed, A, 0)])
    res[~changed] = 0
    return Image.fromarray(res.astype(np.uint8), 'RGBA')


def layers(armour_id, sub):
    return sorted(glob.glob(UI + sub + '/' + armour_id + '^*.png') +
                  glob.glob(UI + sub + '/' + armour_id + '_extra_armour^*.png'))


def jackal_texture():
    global SRC, HSVc
    im = Image.open(VAN + 'groundcombat/actor/combatant/human/new/combat/t_combatsolider_clothing_d.png')
    im = im.convert('RGBA').resize((2048, 2048), Image.LANCZOS)
    arr = np.asarray(im).astype(float)
    SRC = arr[..., :3]
    H, S, V = hsv(SRC)
    y, x = np.mgrid[0:2048, 0:2048] / 2.048  # in the 1000 px view
    cloth = (H > 165) & (H < 240) & (S > .2)
    orange = ((H < 30) | (H > 345)) & (S > .5) & (V > .2)
    vestzone = (x < 335) & (y > 268)
    vest = vestzone & ~cloth & ~orange
    plate = poly((2048, 2048), [[(int(a * 2.048), int(b * 2.048)) for a, b in p] for p in
                                ([(95, 545), (262, 545), (262, 705), (235, 760), (122, 760), (95, 705)],)], None) & vest
    out = SRC.copy()
    paint(out, cloth, (66, 73, 86), ref=75)
    paint(out, vest, (108, 90, 58), gamma=.8, ref=34)
    paint(out, plate, (128, 134, 142), gamma=.75, ref=34)
    paint(out, orange, (120, 100, 66), ref=75)
    d = MOD + 'groundcombat/actor/combatant/human/xo_jackal/'
    os.makedirs(d, exist_ok=True)
    Image.fromarray(np.dstack([np.clip(out, 0, 255), arr[..., 3]]).astype(np.uint8), 'RGBA').save(d + 'xo_jackal_combat_clr.png')


def fox():
    """vanilla hazard suits refitted to the 1500x2000 canvas of the Tactical layers, and a mask that clears those"""
    van = UI + 'paperdoll/armour/'
    dest = MOD + 'strategy/ui/paperdoll/armour/'
    mask = np.zeros((2000, 1500), bool)
    for f in layers('tactical', 'paperdoll/armour'):
        mask |= np.asarray(Image.open(f).convert('RGBA'))[..., 3] > 4
    rgba = np.zeros((2000, 1500, 4), np.uint8)
    rgba[mask] = (255, 0, 255, 255)
    Image.fromarray(rgba, 'RGBA').save(dest + 'xo_fox^default^armour_mask.png', optimize=True)
    scale = (1948 - 8) / 1163  # feet and hood top where the other full suits have them
    for gender in ('male', 'female'):
        im = Image.open(van + 'hazard^%s^armour.png' % gender).convert('RGBA')
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        out = Image.new('RGBA', (1500, 2000), (0, 0, 0, 0))
        out.paste(im, (round(750 - 315 * scale), round(1948 - 1171 * scale)))
        out.save(dest + 'xo_fox^%s^helmet.png' % gender, optimize=True)


def fox_torso():
    """the hazard torso is narrower than the Tactical shirt under it; grow its edge until no shirt shows"""
    van = UI + 'portraits/torso/'
    for gender in ('male', 'female'):
        under = np.asarray(Image.open(van + 'tactical^%s^torso.png' % gender).convert('RGBA'))[..., 3] > 4
        im = np.asarray(Image.open(van + 'hazard^%s^torso.png' % gender).convert('RGBA')).copy()
        have = im[..., 3] >= 200
        todo = under & ~have
        todo[:340, 140:360] = False  # the neck opening stays open
        for _ in range(60):
            if not todo.any():
                break
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                src = np.roll(np.roll(have, dy, 0), dx, 1) & todo
                im[src, :3] = (np.roll(np.roll(im, dy, 0), dx, 1)[src, :3] * .985).astype(np.uint8)
                im[src, 3] = 255
                have |= src
                todo &= ~src
        Image.fromarray(im, 'RGBA').save(MOD + 'strategy/ui/portraits/torso/xo_fox^%s^torso.png' % gender, optimize=True)


if __name__ == '__main__':
    for name in sys.argv[1:] or list(SUITS) + ['fox']:
        if name == 'fox':
            fox()
            fox_torso()
            print('done fox', flush=True)
            continue
        armour = SUITS[name]
        for sub, dest in (('paperdoll/armour', 'paperdoll/armour'), ('portraits/torso', 'portraits/torso')):
            os.makedirs(MOD + 'strategy/ui/' + dest, exist_ok=True)
            for f in layers(armour, sub):
                fn = 'xo_' + name + os.path.basename(f)[len(armour):]
                overlay(name, f).save(MOD + 'strategy/ui/' + dest + '/' + fn, optimize=True)
        if name == 'jackal':
            jackal_texture()
        print('done', name, flush=True)
