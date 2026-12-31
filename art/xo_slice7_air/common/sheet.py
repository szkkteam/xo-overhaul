"""python common/sheet.py <plane>... -> <plane>/renders/clay_sheet.png, same layout as the Corsair's (vanilla only for size)"""
import sys, json
from outlines import *
T = {
 'lancer': ('XF-27 LANCER', 'torpedo carrier', 'Underside: 4 torpedoes in two cradles', 'Rear: one engine on the back, small canted tail, point defence turret', ['4 heavy torpedoes, 10.6 m, almost as long as the body', '1 point defence turret on the back'], ['2 flaps, 2 rudders, canopy', '2 bay doors, 1 gear door']),
 'merlin': ('XF-28 MERLIN', 'heavy torpedo carrier', 'Underside: 6 torpedoes hung across both wing pairs', "Rear: the Lancer's body with armoured flanks and a second wing pair", ['6 heavy torpedoes, 9.2 m', '1 point defence turret on the back'], ['4 flaps, 2 rudders, canopy', '2 bay doors, 1 gear door']),
 'contrail': ('XF-44 CONTRAIL', 'late dogfighter', 'Underside: 3 cannons and 1 missile', 'Rear: glowing spine, twin nozzles, captured panels on the wings', ['3 cannons: 1 under the nose, 2 at the wing roots', '1 light missile on the belly'], ['4 flaps, 2 rudders, canopy', 'bay door, 3 gear doors']),
 'z1': ('XZ-1', 'prototype interceptor', 'Underside: 1 cannon and 1 missile', "Rear: no tail, two slot nozzles, saucer's rim along the front", ['1 cannon under the right wing', '1 light missile under the left wing'], ['6 flaps, canopy', 'bay door, 3 gear doors']),
 'awacs': ('XE-19 AWACS', 'flying radar', 'Underside: no weapons; wheel housings and lower sensor', 'Rear: disc on its pylon, butterfly tail, crew door', ['no weapons', 'radar disc 6.8 m across'], ['disc turns, 2 propellers turn', '6 flaps, 2 rudders, crew door', '3 gear doors, bay door'])}
W = 1920; BG = (74, 84, 96); G = 6
def on(im, col=BG): b = Image.new('RGBA', im.size, (*col, 255)); b.alpha_composite(im.convert('RGBA')); return b.convert('RGB')
def fit(p, w, h):
    a = Image.open(p).convert('RGBA'); a = a.crop(a.getbbox()); k = min((w-50)/a.width, (h-70)/a.height); a = a.resize((round(a.width*k), round(a.height*k)), Image.LANCZOS); b = Image.new('RGBA', (w, h), (0, 0, 0, 0)); b.alpha_composite(a, ((w-a.width)//2, (h-a.height)//2+12)); return on(b)
def cap(d, x, y, t): d.rectangle((x, y, x+int(d.textlength(t, font=F(17)))+16, y+27), fill=(20, 21, 24)); d.text((x+8, y+4), t, font=F(17), fill=(255, 225, 90))
def hangar(t, f, w=636, h=420):          # inside the game's 1536 x 864 frame, nose to the right
    b = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(b); k = (w-16)/1536; fh = 864*k; y0 = (h-fh)/2+12; d.rectangle((8, y0, w-8, y0+fh), outline=(150, 160, 170, 255))
    a = Image.open(f).convert('RGBA'); a = a.crop(a.getbbox())
    if 'vanilla' in str(f): z = k
    else: a = a.rotate(-90, expand=True); z = min(1015/a.width, 790/a.height)*k
    a = a.resize((round(a.width*z), round(a.height*z)), Image.LANCZOS); b.alpha_composite(a, ((w-a.width)//2, round(y0+fh/2-a.height/2))); return on(b)
def sheet(n):
    nm, job, un, re, loads, mov = T[n]; C = R/n/'tmp/clay'; info = json.load(open(C/'info.json')); rows = [(700, [('q', 'Three-quarter view', 1180), ('top', 'From above', 734)]), (400, [('side', 'Side', 1000), ('front', 'Front', 914)]), (520, [('under', un, 957), ('qb', re, 957)])]
    im = Image.new('RGB', (W, 60+sum(h+G for h, _ in rows)+3*G+520+420+430), (20, 21, 24)); d = ImageDraw.Draw(im); d.text((14, 14), f'{nm} {job}: clay model with grey markings, no paint yet', font=F(30, 'bd'), fill='white'); y = 60
    for h, row in rows:
        x = 0
        for v, t, w in row: im.paste(fit(C/f'{v}.png', w, h), (x, y)); cap(d, x, y, t); x += w+G
        y += h+G
    SP = [V[0], V[1], next(o for o in O if o[1] == n), X[0]]; bg = ImageEnhance.Brightness(Image.open(N/'bg_background^mountains.png').convert('RGB')).enhance(.75); f = lambda w, h: bg.crop((300, 300, 300+w, 300+h)).convert('RGBA')
    p = f(1180, 520); e = ImageDraw.Draw(p); K = 440
    for i, (t, g, w, l) in enumerate(SP): cx = (130, 380, 690, 1020)[i]; a = scaled(pic(g), w*K, l*K); p.alpha_composite(a, (round(cx-a.width/2), round(268-a.height/2))); e.text((cx, 475), t, font=F(22, 'bd'), fill='white' if g.startswith('spr') else (255, 225, 90), anchor='mm')
    im.paste(p.convert('RGB'), (0, y)); cap(d, 0, y, 'Air battle drawings, enlarged, true to each other in size')
    p = f(734, 520); e = ImageDraw.Draw(p)
    for K, cy, t in ((108, 150, 'camera closest, 1080p'), (45, 365, 'camera farthest, 1080p')):
        for i, (tt, g, w, l) in enumerate(SP): cx = (100, 260, 430, 620)[i]; a = scaled(pic(g), w*K, l*K); p.alpha_composite(a, (round(cx-a.width/2), round(cy-a.height/2))); e.text((cx, cy+(62 if K > 50 else 38)), tt, font=F(14), fill='white', anchor='mm')
        e.text((367, cy+(92 if K > 50 else 64)), t, font=F(16), fill=(200, 210, 215), anchor='mm')
    im.paste(p.convert('RGB'), (1180+G, y)); cap(d, 1180+G, y, 'Real game size (view at 100 percent)'); y += 520+G; x = 0
    for t, q in (('Hangar picture, vanilla Angel', N/'interceptor_tier1.png'), ('Hangar picture, vanilla Phantom', N/'interceptor_tier2.png'), (f'Hangar picture, {nm.split()[-1]} (clay), fits the frame', C/'top.png')): im.paste(hangar(t, q), (x, y)); cap(d, x, y, t); x += 636+G
    y += 420+G
    for v, t, x in (('parts_top', 'Separate moving parts (orange), from above', 0), ('parts_low', 'From below', 566)): im.paste(fit(C/f'{v}.png', 560, 430), (x, y)); cap(d, x, y, t)
    s = info['size']; txt = [('Loads', 1)]+[(a, 0) for a in loads]+[('', 0), ('Separate parts (the game shows none of them moving)', 1)]+[(a, 0) for a in mov]+[('', 0), (f'Size: {s[0]:.1f} m wide, {s[1]:.1f} m long over all; {round(info["tris"], -2):,} triangles in clay', 0)]
    for i, (t, b) in enumerate(txt): d.text((1156, y+24+i*36), t, font=F(22, 'bd' if b else ''), fill='white')
    (R/n/'renders').mkdir(exist_ok=True); im.save(R/n/'renders/clay_sheet.png'); print(n, im.size)
if __name__ == '__main__':
    for n in sys.argv[1:] or T: sheet(n)
