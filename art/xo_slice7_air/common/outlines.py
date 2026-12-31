"""python common/outlines.py -> outlines.png: every plane's outline at battle size, plus a likeness table (overlap of the bare outlines at the far camera)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import numpy as np
R = Path(__file__).resolve().parents[1]; N = R/'corsair/tmp/vanilla'; F = lambda s, b='': ImageFont.truetype(f'arial{b}.ttf', s); S = json.load(open(R/'common/sizes.json'))
V = [('Falcon, Angel', 'spr_angel', .342, .499), ('Phantom', 'spr_phantom', .425, .548), ('Gemini', 'spr_gemini', .443, .499)]
O = [(n.upper().replace('Z1', 'Z-1'), n, *S[n]) for n in ('corsair', 'lancer', 'merlin', 'contrail', 'z1', 'awacs')]; A = V+O; X = [('Alien Fighter', 'spr_fighter', .636, .660)]
def pic(n): a = Image.open(N/f'{n}.png' if n.startswith('spr') else R/n/'tmp/clay/glyph.png').convert('RGBA'); return a.crop(a.getbbox())
def scaled(a, w, l): return a.resize((max(1, round(w)), max(1, round(l))), Image.LANCZOS)
def strip(W=1920, H=560):
    bg = ImageEnhance.Brightness(Image.open(N/'bg_background^mountains.png').convert('RGB')).enhance(.75); p = bg.crop((60, 300, 60+W, 300+H)).convert('RGBA'); d = ImageDraw.Draw(p); B = A+X; step = (W-20)/len(B)
    for i, (t, n, w, l) in enumerate(B):
        cx = 10+step*(i+.5); a = pic(n)
        for K, cy in ((250, 130), (108, 330), (45, 450)): b = scaled(a, w*K, l*K); p.alpha_composite(b, (round(cx-b.width/2), round(cy-b.height/2)))
        d.text((cx, 250), t, font=F(18, 'bd'), fill='white' if n.startswith('spr') else (255, 225, 90), anchor='mm')
    for y, t in ((385, 'real size, camera closest (1080p)'), (490, 'real size, camera farthest (1080p)')): d.text((W/2, y), t, font=F(16), fill=(200, 210, 215), anchor='mm')
    return p.convert('RGB')
def likeness(K=45, grid=48):          # same scale, same centre: shared area / joined area
    M = []
    for t, n, w, l in A: a = np.array(scaled(pic(n), w*K, l*K))[..., 3]/255.; m = np.zeros((grid, grid)); y, x = (grid-a.shape[0])//2, (grid-a.shape[1])//2; m[y:y+a.shape[0], x:x+a.shape[1]] = a; M.append(m)
    def best(a, b): return max(np.minimum(a, np.roll(b, (dy, dx), (0, 1))).sum()/np.maximum(a, np.roll(b, (dy, dx), (0, 1))).sum() for dy in range(-3, 4) for dx in (-1, 0, 1))
    return [[best(a, b) for b in M] for a in M]
if __name__ == '__main__':
    p = strip(); p.save(R/'outlines.png'); T = likeness(); print(' '*14+' '.join(f'{a[0][:8]:>8}' for a in A)); [print(f'{a[0]:14}'+' '.join(f'{v:8.2f}' for v in r)) for a, r in zip(A, T)]
