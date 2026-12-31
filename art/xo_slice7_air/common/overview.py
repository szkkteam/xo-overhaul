"""python common/overview.py -> overview.png: all six planes for the user (three-quarter views, tops in one scale, battle outlines)"""
from sheet import *
D = [('corsair', 'XF-26 CORSAIR', 'dogfighter: 2 cannons, 2 missiles'), ('lancer', 'XF-27 LANCER', 'torpedo carrier: 4 torpedoes, point defence'), ('merlin', 'XF-28 MERLIN', 'heavy torpedo carrier: 6 torpedoes, point defence'),
     ('contrail', 'XF-44 CONTRAIL', 'late dogfighter: 3 cannons, 1 missile'), ('z1', 'XZ-1', 'prototype: 1 cannon, 1 missile'), ('awacs', 'XE-19 AWACS', 'flying radar, no weapons')]
MIN = {'corsair': (11.56, 10.94)}          # width, length in metres of the pictures "top"
CW, CH, TH, OH = 636, 500, 420, 560
im = Image.new('RGB', (W, 60+2*(CH+G)+TH+G+OH), (20, 21, 24)); d = ImageDraw.Draw(im); d.text((14, 14), 'Six own aircraft for the Air War: clay models with grey markings, no paint yet', font=F(30, 'bd'), fill='white'); y = 60
for i, (n, t, j) in enumerate(D):
    x, yy = (i % 3)*(CW+G), y+(i//3)*(CH+G); im.paste(fit(R/n/'tmp/clay/q.png', CW, CH), (x, yy)); d.rectangle((x, yy, x+CW, yy+54), fill=(20, 21, 24)); d.text((x+8, yy+4), t, font=F(21, 'bd'), fill=(255, 225, 90)); d.text((x+8, yy+30), j, font=F(17), fill='white')
y += 2*(CH+G); b = Image.new('RGBA', (W, TH), (*BG, 255)); K = 19.5; e = ImageDraw.Draw(b); size = {}
for n, *_ in D: size[n] = MIN.get(n) or json.load(open(R/n/'tmp/clay/info.json'))['size'][:2]
gap = (W-sum(s[0] for s in size.values())*K)/7; x = gap
for n, t, _ in D:
    w = size[n][0]*K; a = Image.open(R/n/'tmp/clay/top.png').convert('RGBA'); a = a.crop(a.getbbox()); a = a.resize((round(w), round(a.height*w/a.width)), Image.LANCZOS); b.alpha_composite(a, (round(x), round(205-a.height/2))); e.text((x+w/2, 395), f'{t.split()[-1]}  {size[n][0]:.1f} x {size[n][1]:.1f} m', font=F(17), fill='white', anchor='mm'); x += w+gap
im.paste(b.convert('RGB'), (0, y)); cap(d, 0, y, 'From above, all in one scale'); y += TH+G
im.paste(strip(W, OH), (0, y)); cap(d, 0, y, 'How the air battle shows them: outlines beside the vanilla planes (vanilla draws Falcon and Angel alike)')
im.save(R/'overview.png'); print(im.size)
