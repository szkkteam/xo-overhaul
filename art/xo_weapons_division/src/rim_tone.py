"""Engine tone for the violet rims: diffuse under a light almost black (the game adds diffuse and emission), emission pale grey-violet.
python rim_tone.py <in stem> <out stem> ... (pairs; textures/<stem>_{d,e}.png)"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
T = Path(__file__).resolve().parents[1] / 'textures'
def tone(src, dst):
    e = np.array(Image.open(T / f'{src}_e.png').convert('RGB')).astype(float); D = Image.open(T / f'{src}_d.png'); d = np.array(D.convert('RGB')).astype(float)
    l = e.max(-1) / 255; k = np.clip(l / .5, 0, 1)[..., None]                     # 1 = lit
    x = [0, .5, .86, 1]; c = np.array([(0, 0, 0), (86, 80, 114), (156, 147, 190), (204, 197, 230)], float)
    Image.fromarray(np.stack([np.interp(l, x, c[:, i]) for i in range(3)], -1).astype('uint8')).save(T / f'{dst}_e.png')
    Image.fromarray(np.clip(d * (1 - k) + np.array((9, 8, 13)) * k, 0, 255).astype('uint8')).save(T / f'{dst}_d.png'); print(dst, 'lit', round(float((l > .3).mean()) * 100, 2), '%')
if __name__ == '__main__':
    a = sys.argv[1:]
    for s, o in zip(a[::2], a[1::2]): tone(s, o)
