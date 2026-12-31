"""All weapon families side by side: rifle, heavy, pistol; then the same at a quarter size in colour and in grey (mix-up check).

  python art/xo_weapons_division/src/family_sheet.py
"""
from PIL import Image, ImageDraw
from finish_icons import H, V

OLD = [('ballistic', V, 'ballistic_{}'), ('accelerated', V, 'accelerated_{}'), ('DIVISION MK3', H / 'icons', 'xo_division_{}_mk3'), ('laser', V, 'laser_{}'), ('LASER MK3', H / 'icons', 'xo_laser_{}_mk3'), ('MAG MK3', H / 'icons', 'xo_mag_{}_mk3'),
       ('PULSE MK3', H / 'icons', 'xo_pulse_{}_mk3'), ('gauss', V, 'gauss_{}'), ('plasma', V, 'plasma_{}'), ('alien magnetic', V, 'alien_magnetic_{}'), ('alien plasma', V, 'alien_plasma_{}'), ('alien fusion', V, 'alien_fusion_{}')]
NEW = [('GAUSS MK3  (new)', H / 'icons', 'xo_gauss_{}_mk3')] + [(f'{f.upper()} MK{k}  (new)', H / 'icons', f'xo_{f}_{{}}_mk{k}') for f in ('rail', 'sonic') for k in (1, 2, 3)]
CLASSES = ('rifle', 'heavy', 'pistol'); BG = (40, 44, 52, 255)

def icon(src, pat, c):
    p = src / f"{pat.format('lmg' if c == 'heavy' and src == V else c)}.png"; im = Image.open(p).convert('RGBA'); w = Image.new('RGBA', (560, 224), (0, 0, 0, 0)); w.alpha_composite(im.crop((0, 0, 560, min(im.height, 224))), ((560 - im.width) // 2, 0)); return w

def main():
    fams = OLD + NEW; cols = 5; rows = -(-len(fams) // cols); cw, ch = 3 * 420 + 20, 190; z = .75
    small = 74; S = Image.new('RGBA', (2 * cw, 20 + (rows * cols + 1) // 2 * ch + 2 * (3 * small + 40)), BG); d = ImageDraw.Draw(S); n = (len(fams) + 1) // 2
    for i, (t, src, pat) in enumerate(fams):
        x, y = i // 10 * cw, 10 + i % 10 * ch
        if '(new)' in t: d.rectangle((x + 2, y, x + cw - 6, y + ch - 4), fill=(52, 58, 70, 255))
        d.text((x + 10, y + 4), t, fill='white')
        for k, c in enumerate(CLASSES): im = icon(src, pat, c); S.alpha_composite(im.resize((420, 168), Image.LANCZOS), (x + 6 + k * 415, y + 14))
    y0 = 20 + 10 * ch
    for g in (0, 1):
        for r, c in enumerate(CLASSES):
            for i, (t, src, pat) in enumerate(fams):
                im = Image.alpha_composite(Image.new('RGBA', (560, 224), BG), icon(src, pat, c)).resize((134, 54), Image.LANCZOS)
                if g: im = im.convert('L').convert('RGBA')
                S.paste(im, (4 + i * 134, y0 + g * (3 * 58 + 20) + r * 58))
    S = S.crop((0, 0, S.width, y0 + 2 * (3 * 58 + 20))); S.convert('RGB').save(H / 'renders/families_rifle_heavy_pistol.png')

def sonic():
    """New Sonic beside its neighbours at 100 %, then all families at a quarter size in colour and grey."""
    I = H / 'icons'; rows = [('DIVISION MK3', 'xo_division_{}_mk3'), ('PULSE MK3', 'xo_pulse_{}_mk3'), ('RAIL MK3', 'xo_rail_{}_mk3')] + [(f'SONIC MK{k}', f'xo_sonic_{{}}_mk{k}') for k in (1, 2, 3)]
    S = Image.new('RGBA', (3 * 565, 24 + 6 * 232 + 2 * 3 * 50 + 30), BG); d = ImageDraw.Draw(S)
    for r, (t, q) in enumerate(rows):
        for k, c in enumerate(CLASSES): S.alpha_composite(icon(I, q, c), (k * 565, 10 + r * 232))
        d.text((8, 12 + r * 232), t, fill='white')
    fams = OLD + NEW; w = S.width // len(fams)
    for g in (0, 1):
        for r, c in enumerate(CLASSES):
            for i, (t, src, pat) in enumerate(fams):
                im = Image.alpha_composite(Image.new('RGBA', (560, 224), BG), icon(src, pat, c)).resize((w, round(w * .4)), Image.LANCZOS)
                if g: im = im.convert('L').convert('RGBA')
                S.paste(im, (i * w, 24 + 6 * 232 + g * 160 + r * 50))
    S.convert('RGB').save(H / 'renders/sonic_redesign.png')

def guns():
    """All eight classes: slice 3 neighbours, vanilla gauss, then the new families, at 100 %, with their masks."""
    from mag_pulse import CL
    cols = [('MAG MK3', 'xo_mag_{}_mk3'), ('PULSE MK3', 'xo_pulse_{}_mk3'), ('VANILLA GAUSS', None), ('GAUSS MK3', 'xo_gauss_{}_mk3')] + [(f'{f.upper()} MK{k}', f'xo_{f}_{{}}_mk{k}') for f in ('rail', 'sonic') for k in (1, 2, 3)]
    S = Image.new('RGBA', (570 * len(cols), 24 + 8 * 236), BG); d = ImageDraw.Draw(S)
    for k, (t, q) in enumerate(cols):
        d.text((k * 570 + 8, 6), t, fill='white')
        for r, c in enumerate(CL):
            p = H / f'icons/{q.format(c)}.png' if q else V / f"gauss_{'lmg' if c == 'heavy' else c}.png"
            if not p.exists(): continue
            S.alpha_composite(Image.open(p).convert('RGBA'), (k * 570 + 5, 24 + r * 236)); m = p.with_name(p.stem + '_mask.png'); d.text((k * 570 + 8, 24 + r * 236 + 218), p.stem, fill=(205, 205, 205))
            if m.exists(): S.alpha_composite(Image.open(m).convert('RGBA'), (k * 570 + 460, 24 + r * 236 + 206))
    S.convert('RGB').save(H / 'renders/rail_sonic_gauss_vs_families.png')

if __name__ == '__main__': main(); sonic(); guns()
