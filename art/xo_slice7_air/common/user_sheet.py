"""python common/user_sheet.py : the six hangar pictures with their usual load in one sheet, names only -> hangar_overview.png"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R/'common'))
from loaded import *
from PIL import ImageDraw, ImageFont
from paint import np, cv2
c, m, t, d = 'cannon_tier1', 'missile_tier1', 'torpedo_tier1', 'xo_air_pointdefence'; L = {'corsair': [c]*2+[m]*2, 'lancer': [t]*4+[d], 'merlin': [t]*6+[d], 'contrail': [c]*3+[m], 'z1': [c, m], 'awacs': []}; N = {'corsair': 'Corsair', 'lancer': 'Lancer', 'merlin': 'Merlin', 'contrail': 'Contrail', 'z1': 'Z-1', 'awacs': 'AWACS'}
CW, CH = 1090, 740; r = np.random.default_rng(3); g = cv2.resize(r.random((CH*3//60+2, CW*2//60+2)).astype('float32'), (CW*2, CH*3), interpolation=cv2.INTER_CUBIC); s = Image.fromarray((np.array((88, 96, 86), 'float32')+(g[..., None]-.5)*14).clip(0, 255).astype('uint8')).convert('RGBA'); D = ImageDraw.Draw(s); PV = json.load(open(R/'pivots.json')); f = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 34)
for i, p in enumerate(L):
    x, y = i % 2*CW, i//2*CH; im = stack(p, list(zip(L[p], PV[p]))).crop((175, 55, 175+CW, 55+CH)); s.alpha_composite(im, (x, y)); D.rectangle((x, y, x+CW, y+CH), outline=(24, 26, 28), width=4); D.text((x+24, y+14), N[p], font=f, fill=(240, 240, 232))
s.convert('RGB').save(R/'hangar_overview.png'); print(s.size)
