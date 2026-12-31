"""First slice 5 sheet: the new guns beside every family at 100 %, then all at a quarter size in colour and grey -> renders/first_sheet.png"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
OUT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(OUT.parents[1] / 'art/xo_weapons_division/src'))
from family_sheet import OLD, NEW, CLASSES, BG
from finish_icons import H, V
I5 = OUT / 'icons'; I = H / 'icons'
def have(src, pat): return (src / f"{pat.format('rifle')}.png").exists()
OLD = OLD + [(t, s, p) for t, s, p in (('alien mass', I, 'xo_alien_mass_{}'), ('alien ion', I, 'xo_alien_ion_{}'), ('ALIEN MASS', I, 'alien_mass_{}'), ('ALIEN ION', I, 'alien_ion_{}')) if have(s, p)] + [(t.replace('  (new)', ''), s, p) for t, s, p in NEW if 'MK3' in t]
FRESH = [('PLASMA MK3', I5, 'xo_plasma_{}_mk3'), ('ALIEN DARK', I5, 'alien_dark_{}')] + [(f'ANTIMATTER MK{k}', I5, f'xo_antimatter_{{}}_mk{k}') for k in (1, 2, 3, 4)]
def icon(src, pat, c):
    p = src / f"{pat.format(c)}.png"; p = p if p.exists() else src / f"{pat.format('lmg')}.png"; W = Image.new('RGBA', (560, 224), BG)
    if p.exists(): im = Image.open(p).convert('RGBA'); f = min(1, 224 / im.height); im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS); W.alpha_composite(im, ((560 - im.width) // 2, 0))
    return W
fams = OLD + FRESH; cw, ch, z = 3 * 340 + 12, 152, .60; rows = -(-len(fams) // 2); n = len(fams); q = 2 * cw // n; S = Image.new('RGBA', (2 * cw, rows * ch + 2 * (3 * 60 + 14) + 20), BG); d = ImageDraw.Draw(S)
for i, f in enumerate(fams):
    x, y = i // rows * cw, i % rows * ch
    for k, c in enumerate(CLASSES): S.paste(icon(*f[1:], c).resize((336, 134), Image.LANCZOS), (x + 6 + k * 340, y + 14))
    d.text((x + 8, y + 3), f[0], fill=(255, 220, 120) if f in FRESH else 'white')
y0 = rows * ch + 10
for g in (0, 1):
    for r, c in enumerate(CLASSES):
        for i, f in enumerate(fams): im = icon(*f[1:], c).resize((140, 56), Image.LANCZOS).resize((q, round(q * .4)), Image.LANCZOS); S.paste(im.convert('L').convert('RGBA') if g else im, (i * q, y0 + g * 194 + r * 60))
S.convert('RGB').save(OUT / 'renders/first_sheet.png'); print(S.size, n)
L = [('PULSE MK3', I, 'xo_pulse_{}_mk3'), ('GAUSS MK3', I, 'xo_gauss_{}_mk3'), ('RAIL MK3', I, 'xo_rail_{}_mk3'), ('plasma (vanilla)', V, 'plasma_{}')] + FRESH      # 100 % sheet
S = Image.new('RGBA', (3 * 562, len(L) * 230), BG); d = ImageDraw.Draw(S)
for r, f in enumerate(L):
    for k, c in enumerate(CLASSES): S.paste(icon(*f[1:], c), (k * 562, r * 230 + 4))
    d.text((8, r * 230 + 4), f[0], fill='white')
S.convert('RGB').save(OUT / 'renders/first_sheet_100.png')
