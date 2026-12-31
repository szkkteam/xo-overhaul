"""python src/clay_sheet.py -> renders/clay_sheet.png from tmp/clay"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; C = A/'tmp/clay'; F = lambda s, b='bd': ImageFont.truetype(f'arial{b}.ttf', s); W = 1920
R = [[('q', 'Three-quarter view', 1130), ('game', 'Battle camera: white square = 3 x 3 tiles, vanilla soldiers and M.A.R.S. at game size', 790)], [('side', 'Side: low wedge, four sunken wheels, one turret with two muzzles', 960), ('front', 'Front', 480), ('back', 'Rear', 480)],
     [('open', 'Ramp, rear hatch and side door open', 960), ('cut', 'Roof removed: six soldiers and the driver, seated', 960)]]
H = [706, 432, 600]; im = Image.new('RGB', (W+4*(3), 60+sum(h+4 for h in H)), (20, 21, 24)); d = ImageDraw.Draw(im); d.text((14, 14), 'MASTIFF troop carrier: clay model, no paint yet', font=F(30), fill='white'); y = 60
for row, h in zip(R, H):
    x = 0
    for n, t, w in row:
        a = Image.open(C/f'{n}.png').convert('RGB'); k = max(w/a.width, h/a.height); a = a.resize((round(a.width*k), round(a.height*k)), Image.LANCZOS); l, u = (a.width-w)//2, (a.height-h)//2; im.paste(a.crop((l, u, l+w, u+h)), (x, y))
        d.rectangle((x, y, x+int(d.textlength(t, font=F(17, '')))+16, y+27), fill=(20, 21, 24)); d.text((x+8, y+4), t, font=F(17, ''), fill=(255, 225, 90)); x += w+4
    y += h+4
(A/'renders').mkdir(exist_ok=True); im.save(A/'renders/clay_sheet.png'); print(im.size)
