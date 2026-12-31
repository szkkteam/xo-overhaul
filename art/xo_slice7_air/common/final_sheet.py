"""python common/final_sheet.py <plane> : review sheet, our pictures beside vanilla's at the same size -> <plane>/renders/final_sheet.png (vanilla parts only for comparison, never shipped)"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
from loaded import *
P = sys.argv[1]; S = 'xo_'+P; X = R/P/'export/texture/strategy'; SPR = R/'corsair/tmp/vanilla'; F = lambda n: ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', n)
van = lambda n: Image.open(VAN/n).convert('RGBA'); our = lambda n: Image.open(X/n).convert('RGBA'); T = __import__('PIL.ImageOps', fromlist=['x'])
def floor(w, h):       # own stand-in for the hangar floor, colours measured in a screenshot
    import numpy as np, cv2
    r = np.random.default_rng(3); g = cv2.resize(r.random((h//60+2, w//60+2)).astype('float32'), (w, h), interpolation=cv2.INTER_CUBIC); a = np.array((88, 96, 86), 'float32')+(g[..., None]-.5)*14; o = Image.fromarray(a.clip(0, 255).astype('uint8')).convert('RGBA'); return o
def phantom(loads=True):
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if loads:
        for n, u, v in (('cannon_tier1', .42, .72), ('cannon_tier1', .42, .28), ('missile_tier1', .38, .83), ('missile_tier1', .38, .17)): w = weapon(n); o.alpha_composite(w, (round(u*W-200), round((1-v)*H-60)))
    o.alpha_composite(van('portrait__normal__interceptor_tier2.png')); o.alpha_composite(van('equipment__engine_tier1~interceptor_tier2~default.png')); return o
PV = json.load(open(R/'pivots.json')).get(P, []); c, m, t = 'cannon_tier1', 'missile_tier1', 'torpedo_tier1'; L = {'corsair': [c]*2+[m]*2, 'lancer': [t]*4+['xo_air_pointdefence'], 'merlin': [t]*6+['xo_air_pointdefence'], 'contrail': [c]*3+[m], 'z1': [c, m], 'awacs': []}[P]
CW, CH = 1100, 790; s = Image.new('RGB', (CW*2, 40+CH*2+40+430), (24, 26, 28)); d = ImageDraw.Draw(s)
def cell(im, i, j, t):
    c = floor(CW-8, CH-8); c.alpha_composite(im.crop((172, 37, 172+CW-8, 37+CH-8))); s.paste(c.convert('RGB'), (i*CW+4, 40+j*CH+4)); d.text((i*CW+18, 40+j*CH+10), t, font=F(22), fill=(235, 235, 228))
d.text((12, 6), f'{P.upper()}   hangar pictures at the size of the game (1536x864 canvas), stacked as the game stacks them', font=F(22), fill=(235, 235, 228))
cell(stack(P, list(zip(L, PV))), 0, 0, 'Ours, usual load (weapons are vanilla\'s layers)'); cell(phantom(), 1, 0, 'Vanilla Phantom, same size, same weapons')
UP = {c: 'cannon_tier3', m: 'missile_tier3', t: 'torpedo_tier3'}; cell(stack(P, [(UP.get(n, n), v) for n, v in zip(L, PV)], [f'armor_tier1^{S}^engine_tier1', f'fuel_tanks^{S}^default']), 0, 1, 'Ours with plating and tanks, other weapons'); cell(our(f'ui/aircraft/portrait/cons/{S}_constr.png'), 1, 1, 'Ours under construction')
y = 40+CH*2+6; bg = Image.new('RGBA', (CW*2, 460), (24, 26, 28, 255)); x = 20; e = ImageDraw.Draw(bg)
def put(im, t, dy=60, k=1):
    global x
    im = im.resize((im.width*k, im.height*k), Image.LANCZOS) if k != 1 else im; w = max(im.width, int(e.textlength(t, font=F(18)))); e.rectangle((x-6, dy-6, x+im.width+6, dy+im.height+6), fill=(74, 84, 80)); bg.alpha_composite(im, (x, dy)); e.text((x, 24), t, font=F(18), fill=(225, 225, 218)); x += w+26
put(our(f'ui/aircraft/building/normal/{S}_hangar_h.png'), 'Base picture'); x0 = x; put(van('building__normal__interceptor_tier2_hangar_h.png'), 'Vanilla Phantom'); x1 = x
x = 20; bg.alpha_composite(Image.new('RGBA', (1, 1)), (0, 0)); put(our(f'ui/aircraft/building/cons/{S}_hangar_h_cons.png'), '', 230); x = x0; put(van('building__cons__interceptor_tier2_hangar_h_cons.png'), '', 230); x = x1
for q in ('100', '050'): put(our(f'ui/aircombat/aircraft/ac_combatant_{S}^{q}.png'), f'Fight card {int(q)} %')
put(van('aircraft__ac_combatant_interceptor_tier2~060.png'), 'Vanilla 60 %')
put(our(f'ui/aircombat/combatants/ac_combatant_{S}.png'), 'Icon', k=2); put(van('combatants__ac_combatant_interceptor_tier2.png'), 'Vanilla', k=2)
Z = json.load(open(R/'common/sizes.json')); info = json.load(open(SPR/'spr_info.json')); K = 400
for n, im, w in (({'z1': 'Z-1', 'awacs': 'AWACS'}.get(P, P.capitalize()), our(f'aircombat/actor/xenonaut/{S}.png'), Z[P][0]), ('Phantom', Image.open(SPR/'spr_phantom.png').convert('RGBA'), .432), ('Fighter', Image.open(SPR/'spr_fighter.png').convert('RGBA'), .36)):
    im = im.crop(im.getbbox()); im = im.resize((round(w*K), round(w*K*im.height/im.width)), Image.LANCZOS); put(im, n)
e.text((960, 330), 'right: battle drawings in the size they have towards each other', font=F(18), fill=(160, 165, 160)); s.paste(bg.convert('RGB'), (0, y)); o = R/P/'renders/final_sheet.png'; s.save(o); print(o, s.size)
