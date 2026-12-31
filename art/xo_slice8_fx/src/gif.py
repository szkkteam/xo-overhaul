"""gif.py <render dir> <out.gif> : mark, one turn of warning, alien lance; 2.5 s loops, small palette"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1:3]; f = ImageFont.truetype('arial.ttf', 15); F = []
for k, t, n in (('g1', '1  The mark: smoke', 12), ('g2', '2  One turn of warning', 25), ('g3', 'The alien lance', 25)):
    for i in range(0, n, 2 if n < 25 else 1):
        if n == 25 and i % 2 and i != 0: continue
        x = Image.open(f'{d}/{k}_{i:02d}_day.png').convert('RGB').crop((80, 50, 560, 350)); q = ImageDraw.Draw(x); q.rectangle((0, 0, 175, 22), fill=(24, 24, 28)); q.text((6, 3), t, font=f, fill=(255, 255, 255)); F.append(x)
a, b, c = F[:6], F[6:19], F[19:]; F = a + b + b + c + c
def seg(fr):  # own palette per segment; saturated pixels are repeated so that the grass does not eat the amber and violet
    im = Image.new('RGB', (480, 300*len(fr))); [im.paste(x, (0, j*300)) for j, x in enumerate(fr)]; px = np.asarray(im).reshape(-1, 3); s = px.max(1).astype(int) - px.min(1); hot = px[(s > 90)]; cold = px[s <= 90][::7]
    q = np.concatenate([cold, np.repeat(hot, 3, 0)]); q = q[:len(q)//480*480].reshape(-1, 480, 3); pal = Image.fromarray(q).quantize(256, dither=0); return [x.quantize(palette=pal, dither=0) for x in fr]
a, b, c = seg(a), seg(b), seg(c); P = a + b + b + c + c
P[0].save(out, save_all=True, append_images=P[1:], duration=200, loop=0, optimize=False); print(len(P))
