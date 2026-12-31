"""Review sheet with large figures (art/release_review/armour_after2.png) and full-size crops to check by eye.

  python sheet2.py sheet
  python sheet2.py full out.png name [name ...]     paperdoll at 1:1 next to the male torso at 2x
"""
import sys
from PIL import Image, ImageDraw
from sim import picture, template, ROOT

NAMES = ['fox', 'jackal', 'buzzard', 'direwolf', 'alphawolf', 'ripper', 'devastator', 'sentinel', 'warder', 'paragon']
BG = (92, 94, 104, 255)


def sheet():
    cw, ch = 900, 1060
    S = Image.new('RGBA', (cw * 5, ch * 2), BG)
    d = ImageDraw.Draw(S)
    for n, name in enumerate(NAMES):
        x, y = (n % 5) * cw, (n // 5) * ch
        t = template(name)
        for gi, g in enumerate(('male', 'female')):
            doll = picture(t, 'Paperdoll', False, g).crop((360, 0, 1140, 1960))
            if gi == 0:
                S.alpha_composite(doll.resize((414, 1040), Image.LANCZOS), (x, y + 16))
            por = picture(t, 'Portrait', False, g).resize((480, 480), Image.LANCZOS)
            S.alpha_composite(por, (x + 418, y + 20 + gi * 500))
            d.text((x + 424, y + 24 + gi * 500), 'torso ' + g, fill='white')
            if gi and name == 'fox':  # the only suit whose paperdoll differs by sex
                S.alpha_composite(doll.resize((116, 291), Image.LANCZOS), (x + 600, y + 505))
                d.text((x + 720, y + 530), 'female doll', fill='white')
        d.text((x + 8, y + 4), name, fill='yellow')
        d.line([(x + cw - 2, y), (x + cw - 2, y + ch)], fill='black', width=4)
        d.line([(x, y + ch - 2), (x + cw, y + ch - 2)], fill='black', width=4)
    S.save(ROOT + 'art/release_review/armour_after2.png')


def full(out, names):
    S = Image.new('RGBA', (len(names) * 800, 1500 + 640), BG)
    d = ImageDraw.Draw(S)
    for n, name in enumerate(names):
        t = template(name)
        S.alpha_composite(picture(t, 'Paperdoll', False, 'male').crop((370, 40, 1130, 1540)), (n * 800, 0))
        por = picture(t, 'Portrait', False, 'male').crop((0, 180, 500, 500)).resize((800, 512), Image.BICUBIC)
        S.alpha_composite(por, (n * 800, 1510))
        d.text((n * 800 + 8, 4), name, fill='yellow')
    S.save(out)


if __name__ == '__main__':
    sheet() if sys.argv[1] == 'sheet' else full(sys.argv[2], sys.argv[3:])
