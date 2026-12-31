"""python src/film_gif.py <fire|ramp> [threshold] [width]: tmp/film_<name>/*.png -> renders/mastiff_<name>.gif (15 per second, one palette, pixels that hardly change stay transparent)"""
import sys, glob, os
from pathlib import Path
import numpy as np
from PIL import Image
A = Path(__file__).resolve().parents[1]; n = sys.argv[1]; T = int(sys.argv[2]) if len(sys.argv) > 2 else 10; W = int(sys.argv[3]) if len(sys.argv) > 3 else 800
F = [Image.open(f).convert('RGB') for f in sorted(glob.glob(str(A/f'tmp/film_{n}/*.png')))]; F = [f if f.width == W else f.resize((W, round(f.height*W/f.width)), Image.LANCZOS) for f in F]; pick = F[::max(len(F)//12, 1)]
s = Image.new('RGB', (W, F[0].height*len(pick))); [s.paste(f, (0, i*F[0].height)) for i, f in enumerate(pick)]; q = np.asarray(s).reshape(-1, 3); sat = q.max(1).astype(int)-q.min(1); hot = q[sat > 75]; hot = np.repeat(hot, max(len(q)//3//max(len(hot), 1), 1), 0); mix = np.concatenate([q, hot]); mix = mix[:len(mix)//W*W].reshape(-1, W, 3)      # strong colours count more
pal = Image.fromarray(mix).quantize(254, method=Image.MEDIANCUT); p = (pal.getpalette()+[0]*768)[:765]+[255, 0, 255]
G, last = [], None
for f in F:
    a = np.asarray(f, np.int16); q = np.asarray(f.quantize(palette=pal, dither=Image.Dither.NONE), np.uint8).copy()
    if last is None: last = a.copy()
    else: same = np.abs(a-last).max(-1) <= T; q[same] = 255; last[~same] = a[~same]
    g = Image.fromarray(q, 'P'); g.putpalette(p); g.info['transparency'] = 255; G.append(g)
hold = Image.fromarray(np.full_like(np.asarray(G[0]), 255), 'P'); hold.putpalette(p)
o = A/f'renders/mastiff_{n}.gif'; G[0].save(o, save_all=True, append_images=G[1:]+[hold], duration=[67]*len(G)+[900], loop=0, optimize=False, disposal=1, transparency=255); i = Image.open(o); print(o, F[0].size, i.n_frames, 'frames', round(os.path.getsize(o)/1e6, 2), 'MB')
