"""python src/sheet.py [out name] -> renders/<name>.png from the last Unity run"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
G = Path(__file__).resolve().parents[1]; T = G.parent/'tmp/shots'; F = ImageFont.truetype('arialbd.ttf', 18); f = ImageFont.truetype('arial.ttf', 15); P = G.parents[2]/'mods/_xo_next/texture/groundcombat/ui/item/weapon'
W = [('fusr', 'Fusion rifle', 0), ('massr', 'MASS RIFLE', 'alien_mass_rifle'), ('fusl', 'Fusion LMG', 0), ('massl', 'MASS LMG', 'alien_mass_lmg'), ('plar', 'Plasma rifle', 0), ('ionr', 'ION RIFLE', 'alien_ion_rifle'), ('plap', 'Plasma pistol', 0), ('ionp', 'ION PISTOL', 'alien_ion_pistol')]
S = 300; im = Image.new('RGB', (8*(S+4)+4, 60+S+4*(S//2+0)+2*140+3*(S-60)+40), (24, 25, 29)); d = ImageDraw.Draw(im); d.text((8, 6), 'ALIEN GUNS IN THE HAND  (Unity: game bodies, meshes and materials; grey names = vanilla, yellow = ours; small picture = our inventory icon)', fill='white', font=F); y = 34
def shot(n, c): p = T/f'g_{n}.png'; return Image.open(p).convert('RGB').crop(c) if p.exists() else None
for i, (k, n, ic) in enumerate(W):
    x = 4+i*(S+4); a = shot(f'wra_{k}_close', (60, 90, 660, 690)); im.paste(a.resize((S, S), Image.LANCZOS), (x, y)); d.text((x+5, y+4), n, fill=(255, 225, 70) if ic else (190, 195, 205), font=F)
    if ic: g = Image.open(P/f'{ic}.png').convert('RGBA'); g = g.resize((130, 130*g.height//g.width), Image.LANCZOS); im.paste((70, 74, 82), (x+S-132, y+S-g.height-2, x+S-2, y+S-2)); im.paste(g, (x+S-132, y+S-g.height-2), g)
    for r, b in enumerate(('seb', 'wra', 'and')):
        a = shot(f'{b}_{k}_game', (150, 130, 570, 550))
        if a: im.paste(a.resize((S-60,)*2, Image.LANCZOS), (x+30, y+S+6+r*(S-58)))
    for r, v in enumerate(('game', 'night')):
        for q, b in enumerate(('seb', 'and') if k[-1] != 'p' else ('seb', 'wra')): im.paste(shot(f'{b}_{k}_{v}', (90, 90, 630, 630)).resize((112, 112), Image.LANCZOS), (x+36+q*116, y+S+16+3*(S-58)+r*116))
h = y+S+16+3*(S-58)+236; im.crop((0, 0, im.width, h)).save(G/f'renders/{sys.argv[1] if len(sys.argv) > 1 else "guns"}.png')
