"""python src/clay_sheet.py -> renders/clay_sheet.png from tmp/clay, tmp/clay/glyph.png and tmp/vanilla (vanilla only for size)"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
A = Path(__file__).resolve().parents[1]; C = A/'tmp/clay'; N = A/'tmp/vanilla'; F = lambda s, b='bd': ImageFont.truetype(f'arial{b}.ttf', s); W = 1920; BG = (74, 84, 96); G = 6
def on(im, col=BG): b = Image.new('RGBA', im.size, (*col, 255)); b.alpha_composite(im.convert('RGBA')); return b.convert('RGB')
def fit(n, w, h, trim=True):          # object cut to its box, fitted with a margin
    a = Image.open(C/f'{n}.png').convert('RGBA'); a = a.crop(a.getbbox()) if trim else a; k = min((w-50)/a.width, (h-70)/a.height); a = a.resize((round(a.width*k), round(a.height*k)), Image.LANCZOS); b = Image.new('RGBA', (w, h), (0, 0, 0, 0)); b.alpha_composite(a, ((w-a.width)//2, (h-a.height)//2+12)); return on(b)
def cap(d, x, y, t): d.rectangle((x, y, x+int(d.textlength(t, font=F(17, '')))+16, y+27), fill=(20, 21, 24)); d.text((x+8, y+4), t, font=F(17, ''), fill=(255, 225, 90))
R = [(700, [('q', 'Three-quarter view', 1180), ('top', 'From above', 734)]), (400, [('side', 'Side', 1000), ('front', 'Front', 914)]),
     (520, [('under', 'Underside with loads: 2 heavy cannon pods, 2 light missiles, bay and gear doors shut', 957), ('qb', 'Rear: captured impeller between the booms, chevron tail', 957)])]
H = 60+sum(h+G for h, _ in R)+(560+G)+(520+G)+(430+G)+40; im = Image.new('RGB', (W, H), (20, 21, 24)); d = ImageDraw.Draw(im); d.text((14, 14), 'XF-26 CORSAIR dogfighter: clay model with grey markings, no paint yet', font=F(30), fill='white'); y = 60
for h, row in R:
    x = 0
    for n, t, w in row: im.paste(fit(n, w, h), (x, y)); cap(d, x, y, t); x += w+G
    y += h+G
# ---- battle pictures: units long x wide from the prefabs (scaler x sprite scale x sprite size)
SP = [('Angel', 'spr_angel', .342, .499), ('Phantom', 'spr_phantom', .425, .548), ('CORSAIR', None, .475, .416), ('Alien Fighter', 'spr_fighter', .636, .660)]
def spr(n): a = Image.open(N/f'{n}.png' if n else C/'glyph.png').convert('RGBA'); return a.crop(a.getbbox())
bg = Image.open(N/'bg_background^mountains.png').convert('RGB'); bg = ImageEnhance.Brightness(bg).enhance(.75)
def field(w, h): return bg.crop((300, 300, 300+w, 300+h)).convert('RGBA')
def put(pan, a, cx, cy, w, l): a = a.resize((max(1, round(w)), max(1, round(l))), Image.LANCZOS); pan.alpha_composite(a, (round(cx-w/2), round(cy-l/2)))
p = field(1180, 560); e = ImageDraw.Draw(p); K = 440
for i, (t, n, w, l) in enumerate(SP): cx = (150, 420, 700, 1010)[i]; put(p, spr(n), cx, 290, w*K, l*K); e.text((cx, 505), t, font=F(22), fill=(255, 255, 255) if n else (255, 225, 90), anchor='mm')
im.paste(p.convert('RGB'), (0, y)); cap(d, 0, y, 'Air battle drawings, enlarged. Vanilla shows planes as flat outline pictures; ours is drawn from the model')
p = field(734, 560); e = ImageDraw.Draw(p)
for K, cy, t in ((108, 150, 'camera closest, 1080p'), (45, 380, 'camera farthest, 1080p')):
    for i, (nm, n, w, l) in enumerate(SP): cx = (110, 270, 440, 620)[i]; put(p, spr(n), cx, cy, w*K, l*K); e.text((cx, cy+(62 if K > 50 else 38)), nm, font=F(14, ''), fill='white', anchor='mm')
    e.text((367, cy+(92 if K > 50 else 64)), t, font=F(16, ''), fill=(200, 210, 215), anchor='mm')
im.paste(p.convert('RGB'), (1180+G, y)); cap(d, 1180+G, y, 'Real game size (view at 100 percent)'); y += 560+G
# ---- hangar picture: vanilla portraits and ours, same frame
x = 0
for t, f in (('Hangar picture, vanilla Angel', 'interceptor_tier1.png'), ('Hangar picture, vanilla Phantom', 'interceptor_tier2.png'), ('Hangar picture, Corsair (clay, nose to the right)', None)):
    w = 636; b = Image.new('RGBA', (w, 520), (0, 0, 0, 0))
    if f: a = Image.open(N/f).convert('RGBA'); a = a.crop(a.getbbox())
    else: a = Image.open(C/'top.png').convert('RGBA'); a = a.crop(a.getbbox()).rotate(-90, expand=True)
    k = min(560/a.width, 440/a.height); a = a.resize((round(a.width*k), round(a.height*k)), Image.LANCZOS); b.alpha_composite(a, ((w-a.width)//2, (520-a.height)//2+12)); im.paste(on(b), (x, y)); cap(d, x, y, t); x += w+G
y += 520+G
for n, t, x, w in (('parts_top', 'Moving parts (orange), from above', 0, 560), ('parts_low', 'Moving parts, from below', 566, 560)): im.paste(fit(n, w, 430), (x, y)); cap(d, x, y, t)
L = ['Moving parts:', 'canopy, opens to the rear', '3 flap pairs: inner, outer, aileron', '2 rudders, 2 elevators on the chevron tail', '2 bay doors under the pod (ammunition, service)', '3 gear doors (legs and wells not built yet)', 'later also: fans, nozzle petals, impeller', 'loads are separate: 2 cannon pods, 2 missiles', '', 'Size: 11.6 m wide, 10.2 m long without the pitot; 21,800 triangles in clay']
for i, t in enumerate(L): d.text((1160, y+24+i*38), t, font=F(23, '' if i else 'bd'), fill='white')
(A/'renders').mkdir(exist_ok=True); im = im.crop((0, 0, W, y+430)); im.save(A/'renders/clay_sheet.png'); print(im.size)
