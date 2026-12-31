"""python sheet_tw.py -> renders/timberwolf_armour.png (from tmp/shots/tw_*)"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; S = A/'tmp/shots'
F = ImageFont.truetype('arialbd.ttf', 20); H = ImageFont.truetype('arialbd.ttf', 26)
BG = (26, 28, 34); Y = (255, 210, 120); W = (235, 235, 235)
C = 430; CROP = (100, 60, 620, 640); CH = C*580//520
def shot(n, crop=CROP): return Image.open(S/f'{n}.png').convert('RGB').crop(crop).resize((C, CH), Image.LANCZOS)
cols = [('front', 'front'), ('back', 'back, from above'), ('side', 'side'), ('aim', 'aim MK3 cannon'), ('aimf', 'aim, from above')]
cols2 = [('walk', 'walk'), ('walk2', 'walk, other foot'), ('death', 'death'), ('stairs', 'stairs (walk clip)')]
full = (0, 0, 720, 720)
im = Image.new('RGB', (150+5*C, 70+2*(CH+34)*2+2*500+90), BG); d = ImageDraw.Draw(im)
d.text((10, 10), 'TIMBERWOLF with BOLT-ON ARMOUR: rigid parts on the bones of the vanilla Andron body, scale 1.3, gun scaled with him (Unity, game body and clips)', font=H, fill=W)
y = 56
for row, crop_ in ((cols, CROP), (cols2, None)):
    for i, (k, label) in enumerate(row): d.text((156+i*C, y), label, font=F, fill=Y)
    y += 28
    for who, name in (('armed', 'ARMOUR'), ('bare', 'bare body')):
        d.text((10, y+CH//2), name, font=F, fill=Y)
        for i, (k, label) in enumerate(row): im.paste(shot(f'tw_{who}_{k}', (80, 0, 640, 625) if k == 'death' else CROP).resize((C, CH)), (150+i*C, y))
        y += CH+4
    y += 10
d.text((10, y), 'BATTLE CAMERA beside a Guardian soldier, about screen size on 1080p (left) and twice that (right). Top: armour, bottom: bare body.', font=F, fill=Y); y += 30
for who in ('armed', 'bare'):
    x = 150
    for v in ('game', 'gameb'):
        s = Image.open(S/f'tw_{who}_{v}.png').convert('RGB')
        im.paste(s.resize((220, 220), Image.LANCZOS), (x, y+130)); im.paste(s.resize((220, 220), Image.LANCZOS).resize((480, 480), Image.NEAREST), (x+240, y)); x += 800
    y += 490
im.crop((0, 0, im.width, y+6)).save(A/'renders/timberwolf_armour.png'); print(im.size)
