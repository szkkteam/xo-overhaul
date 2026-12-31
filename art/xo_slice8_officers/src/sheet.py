"""renders/officers.png from tmp/shots: game size (1080p, shown 1:1), day, night lit, night unlit, fog; big views below."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; S = A/'tmp/shots'
F = ImageFont.truetype('arialbd.ttf', 17); H = ImageFont.truetype('arialbd.ttf', 23); BG = (24, 25, 30); Y = (255, 210, 110); W = (235, 235, 235)
CREW = {'psyon': [('field', 'FIELD OFFICER'), ('warrior', 'warrior'), ('elite', 'elite'), ('officer_van', 'officer (vanilla)')],
        'sebillian': [('field', 'FIELD OFFICER'), ('soldier', 'soldier'), ('warrior', 'warrior'), ('officer_van', 'officer (vanilla)')],
        'wraith': [('field', 'FIELD OFFICER'), ('soldier', 'soldier'), ('warrior', 'warrior'), ('officer_van', 'officer (vanilla)')]}
VIEWS = [('day', 'day'), ('fog', 'day, fog'), ('lit', 'night, lit tile'), ('dark', 'night, unlit')]
CW, CH = 150, 150

def shot(n, ground, view):
    im = Image.open(S/f'{n}_{ground}_{"day" if view == "fog" else view}.png').convert('RGB').crop((35, 60, 185, 210))
    return im.point(lambda p: int(p*.37)) if view == 'fog' else im      # fog factor measured in the running game (slice 8 fx)

blockw = 4*CW
im = Image.new('RGB', (110+3*blockw+20, 80+2*len(VIEWS)*CH*2+40+640), BG); d = ImageDraw.Draw(im)
d.text((8, 8), 'Field officers beside their crews, battle camera at game size (1080p, 1:1), from two sides; grass above, snow below', font=H, fill=W)
y0 = 76
for i, (sp, crew) in enumerate(CREW.items()):
    x = 110+i*(blockw+10); d.text((x+4, 40), sp.upper(), font=H, fill=Y)
    for k, (u, label) in enumerate(crew): d.text((x+k*CW+4, y0-18), label, font=F, fill=Y if u == 'field' else W)
    for g, ground in enumerate(('farm_grass', 'snow')):
        for j, (v, _) in enumerate(VIEWS):
            y = y0+g*(len(VIEWS)*CH+14)+j*CH
            for k, (u, _) in enumerate(crew): im.paste(shot(f'{sp}_{u}_{"a" if j % 2 == 0 else "b"}', ground, v), (x+k*CW, y))
for g in range(2):
    for j, (_, t) in enumerate(VIEWS): d.multiline_text((8, y0+g*(len(VIEWS)*CH+14)+j*CH+60), t.replace(', ', ',\n'), font=F, fill=W)
yb = y0+2*(len(VIEWS)*CH+14)+20; d.text((8, yb), 'Big view: field officer (1.12 x), then the vanilla officer of the same species', font=H, fill=W)
for i, sp in enumerate(CREW):
    for k, u in enumerate(('field', 'officer_van')):
        p = Image.open(S/f'{sp}_{u}_big.png').convert('RGB').crop((150, 120, 570, 660)).resize((308, 396), Image.LANCZOS)
        im.paste(p, (110+i*(blockw+10)+k*310, yb+34))
im = im.crop((0, 0, im.width, yb+34+396+8))
(A/'renders').mkdir(exist_ok=True); im.save(A/'renders/officers.png'); print(im.size)
