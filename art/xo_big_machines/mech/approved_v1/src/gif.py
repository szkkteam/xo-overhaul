"""python gif.py: renders/ursa_clay_sheet.png from tmp/cells, renders/ursa_walk_clay.gif from tmp/walk"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys
A = Path(__file__).resolve().parents[1]; C = A/'tmp/cells'; W = A/'tmp/walk'
F = ImageFont.truetype('arialbd.ttf', 20); H = ImageFont.truetype('arialbd.ttf', 28); BG = (24, 26, 32); Y = (255, 210, 120)
def sheet():
    im = Image.new('RGB', (1920, 3*640+620+60), BG); d = ImageDraw.Draw(im)
    d.text((12, 10), 'XW-7 URSA, clay: 3 x a soldier (3.75 units), 3 x 3 tiles (grid = 1 tile). Colours only separate armour, mechanics and glass; no paint yet.', font=H, fill=(240, 240, 240))
    cells = [('front', 'front'), ('side', 'side'), ('back', 'back'), ('q_front', 'three quarter'), ('q_back', 'three quarter, back'), ('battle', 'battle camera')]
    for i, (n, label) in enumerate(cells):
        x, y = (i % 3)*640, 55+(i//3)*640; im.paste(Image.open(C/f'{n}.png').convert('RGB'), (x, y)); d.text((x+10, y+8), label, font=F, fill=Y)
    y = 55+1280
    for i, (n, label) in enumerate((('compare', 'beside a soldier (left) and the M.A.R.S. (right)'), ('compare_battle', 'the same from the battle camera'))):
        im.paste(Image.open(C/f'{n}.png').convert('RGB'), (i*960, y)); d.text((i*960+10, y+8), label, font=F, fill=Y)
    y += 640
    im.paste(Image.open(C/'sizes.png').convert('RGB'), (0, y))
    for i, t in enumerate(('2x a soldier', '2.5x a soldier', '3x a soldier (as shown above)')): d.text((180+i*615, y+8), t, font=F, fill=Y)
    im.save(A/'renders/ursa_clay_sheet.png'); print(im.size)
def walk(name='ursa_walk_clay'):
    n = len(list(W.glob('battle_*.png'))); frames = []
    for i in range(n):
        im = Image.new('RGB', (900, 500), BG); d = ImageDraw.Draw(im)
        im.paste(Image.open(W/f'battle_{i:03d}.png').convert('RGB'), (0, 0)); im.paste(Image.open(W/f'side_{i:03d}.png').convert('RGB'), (450, 0))
        d.text((8, 6), 'battle camera, beside a soldier', font=F, fill=Y); d.text((458, 6), 'side: grid = 1 tile', font=F, fill=Y)
        frames.append(im)
    strip = Image.new('RGB', (900, 500*4))
    for k in range(4): strip.paste(frames[k*n//4], (0, k*500))
    pal = strip.quantize(128, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(A/f'renders/{name}.gif', save_all=True, append_images=q[1:], duration=50, loop=0, optimize=True)
    print(n, 'frames', (A/f'renders/{name}.gif').stat().st_size/1e6, 'MB')
{'sheet': sheet, 'walk': walk}[sys.argv[1]]()
