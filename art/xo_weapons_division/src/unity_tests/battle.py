"""battle.py <dir> <out> <gun;gun> : near view from behind (left, right) + true battle distance (gun ~90 px, 1:1 and 2x)"""
import sys
from PIL import Image, ImageDraw
d, out, guns = sys.argv[1], sys.argv[2], sys.argv[3].split(';'); W = Image.new('RGB', (420*3 + 260*3, 420*len(guns)), (77, 82, 92)); D = ImageDraw.Draw(W)
for r, g in enumerate(guns):
    for c, y in enumerate((40, -40, 140)):
        n = Image.open(f'{d}/{g}_aim_near{y}.png'); W.paste(n.resize((420, 420), Image.LANCZOS), (c*420, r*420))
        b = Image.open(f'{d}/{g}_aim_battle{y}.png'); s = b.size[0]; k = 520/s; b = b.resize((520, 520), Image.LANCZOS).crop((195, 195, 325, 325)); W.paste(b, (1260 + c*260 + 65, r*420 + 5)); W.paste(b.resize((260, 260), Image.NEAREST), (1260 + c*260, r*420 + 150))
    D.text((6, r*420 + 6), g, fill=(255, 255, 0))
W.save(out)
