"""python gifs.py sheet | walk | fire | stomp | death | turn: renders/ursa_sheet.png and renders/ursa_<clip>.gif"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; C = A/'tmp/cells'
F = ImageFont.truetype('arialbd.ttf', 20); H = ImageFont.truetype('arialbd.ttf', 28); BG = (24, 26, 32); Y = (255, 210, 120); W = (240, 240, 240)
def label(d, xy, t):
    d.rectangle([xy[0]-6, xy[1]-3, xy[0]+d.textlength(t, font=F)+6, xy[1]+26], fill=BG); d.text(xy, t, font=F, fill=Y)
def sheet():
    im = Image.new('RGB', (2560, 55+2*640+640), BG); d = ImageDraw.Draw(im)
    d.text((12, 10), 'XW-7 URSA: 3 x a soldier (3.75 units), 3 x 3 tiles (grid = 1 tile), soldier and M.A.R.S. at game size', font=H, fill=W)
    cells = [('front', 'front'), ('side', 'side'), ('back', 'back'), ('face', 'the nose'), ('q_front', 'three quarter'), ('q_back', 'three quarter, back'),
             ('battle', 'battle camera'), ('open', 'missile lids open')]
    for i, (n, t) in enumerate(cells):
        x, y = (i % 4)*640, 55+(i//4)*640; im.paste(Image.open(C/f'p_{n}.png').convert('RGB'), (x, y)); label(d, (x+12, y+10), t)
    y = 55+1280
    for i, (n, t) in enumerate((('compare', 'beside a soldier and the M.A.R.S.'), ('compare_battle', 'the same from the battle camera'))):
        im.paste(Image.open(C/f'p_{n}.png').convert('RGB').resize((1280, 853)).crop((0, 110, 1280, 750)), (i*1280, y)); label(d, (i*1280+12, y+10), t)
    im.save(A/'renders/ursa_sheet.png'); print(im.size)
def gif(clip, title):
    frames = [Image.open(p).convert('RGB') for p in sorted((A/'tmp/anim'/clip).glob('f*.png'))]
    for f in frames: label(ImageDraw.Draw(f), (12, 10), title)
    n = len(frames); strip = Image.new('RGB', (frames[0].width, frames[0].height*6))
    for k in range(6): strip.paste(frames[k*n//6], (0, k*frames[0].height))
    cols = 255; pal = strip.quantize(cols, method=Image.MEDIANCUT)
    out = A/f'renders/ursa_{clip}.gif'; size = frames[0].size
    while True:
        q = [f.resize(size, Image.LANCZOS).quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
        q[0].save(out, save_all=True, append_images=q[1:], duration=50, loop=0, optimize=True)
        mb = out.stat().st_size/1e6
        if mb < 7.9: break
        if cols > 96: cols = int(cols*.75); pal = strip.quantize(cols, method=Image.MEDIANCUT)
        else: size = (int(size[0]*.93), int(size[1]*.93))
    print(out.name, n, 'frames', size, round(mb, 2), 'MB')
    contact = Image.new('RGB', (frames[0].width*3, frames[0].height*3), BG)
    for k in range(9): contact.paste(frames[min(n-1, int((k+.5)*n/9))], ((k % 3)*frames[0].width, (k//3)*frames[0].height))
    contact.resize((1800, 1280)).save(A/f'tmp/contact_{clip}.png')
TITLES = {'walk': 'walk past a soldier (one step = one tile)', 'fire': 'aim and fire everything', 'stomp': 'stomp', 'death': 'power-down and death', 'turn': 'turn on the spot, 90 degrees'}
if __name__ == '__main__':
    for a in sys.argv[1:]: sheet() if a == 'sheet' else gif(a, TITLES[a])
