"""python src/final_sheet.py -> renders/mastiff_sheet.png from tmp/final (Blender, game colours) and tmp/shots/m_*.png (Unity)"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; C, U = A/'tmp/final', A/'tmp/shots'; F = lambda s, b='bd': ImageFont.truetype(f'arial{b}.ttf', s)
R = [(700, [(C/'q', 'Three-quarter view', 1120), (C/'game', 'Battle camera: white square = 3 x 3 tiles, vanilla soldiers and M.A.R.S. at game size', 796)]),
     (430, [(C/'side', 'Side', 912), (C/'front', 'Front', 500), (C/'back', 'Rear', 500)]),
     (590, [(C/'open', 'Ramp, rear hatch and side door open', 956), (C/'inside', 'The cabin: warm light, two benches face to face', 960)]),
     (590, [(C/'cut', 'Roof off: six soldiers and the driver', 956), (C/'gun', 'Main gun, rotary gun with feed chute', 960)]),
     (520, [(C/'beside', 'Beside vanilla soldiers and the M.A.R.S.', 956), (U/'m_ramp_night', 'Unity, night, ramp open', 960)]),
     (470, [(U/'m_game', 'Unity, day', 637), (U/'m_ramp', 'Unity, clip "ramp_open"', 637), (U/'m_wreck', 'Unity, clip "destroyed"', 638)])]
W = 1920; im = Image.new('RGB', (W, 56+sum(h+4 for h, _ in R)), (20, 21, 24)); d = ImageDraw.Draw(im); d.text((14, 12), 'XC-12 MASTIFF troop carrier: 3.8 x 2.1 tiles, hull 1.07 high (soldier 1.25)', font=F(28), fill='white'); y = 56
for h, row in R:
    x = 0
    for f, t, w in row:
        a = Image.open(f'{f}.png').convert('RGB'); k = max(w/a.width, h/a.height); a = a.resize((round(a.width*k), round(a.height*k)), Image.LANCZOS); l, u = (a.width-w)//2, (a.height-h)//2; im.paste(a.crop((l, u, l+w, u+h)), (x, y))
        d.rectangle((x, y, x+int(d.textlength(t, font=F(16, '')))+14, y+25), fill=(20, 21, 24)); d.text((x+7, y+4), t, font=F(16, ''), fill=(255, 225, 90)); x += w+4
    y += h+4
im.save(A/'renders/mastiff_sheet.png'); print(im.size)
