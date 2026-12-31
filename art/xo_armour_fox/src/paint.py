"""Shared painting helpers for the body texture edits (same method as build.py)."""
import numpy as np
from PIL import Image, ImageFilter
from common import *
N = 2048
NEW = TMP/'texture/groundcombat/actor/combatant/human/new'
OUT = ROOT/'mods/_xo_next/texture/groundcombat/actor/combatant/human'
J = json.loads((TMP/'joints.json').read_text())

def C(*v): return np.array(v, np.float32)
def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def band(x, lo, hi, soft=.0025):
    return smooth(lo-soft, lo+soft, x)*(1-smooth(hi-soft, hi+soft, x))
def noise(scale, seed):
    r = np.random.default_rng(seed).random((N//scale, N//scale))
    return np.array(Image.fromarray((r*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
def joint(n):   # mirrored to the side +x
    p = J['Bip001 L '+n]; return C(abs(p[0]), p[1], p[2])
def seg(p, a, b):
    d = b-a; t = ((p-a)@d)/(d@d)
    return t, np.linalg.norm(p-a-np.clip(t, -.2, 1.4)[..., None]*d, axis=-1)

class Tex:
    def __init__(self, vanilla, pos):
        full = Image.open(NEW/vanilla).convert('RGBA')
        # colour and alpha apart: a joint resize would weight the colour by the alpha, which is not transparency here
        src = full.convert('RGB').resize((N, N), Image.LANCZOS)
        self.rgb = np.array(src, np.float32); self.alpha = np.array(full.getchannel('A').resize((N, N), Image.LANCZOS))
        z = np.load(TMP/f'pos_{pos}.npz'); p = z['pos']; part = z['part']
        hsv = np.array(src.convert('HSV'), np.float32)
        self.hue, self.sat, self.val = hsv[..., 0]*360/255, hsv[..., 1]/255, hsv[..., 2]/255
        self.lum = self.rgb@C(.299, .587, .114)
        blur = lambda r: np.array(Image.fromarray(self.lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)
        self.local, self.near = blur(24), blur(4)
        self.x, self.y, self.z = p[..., 0], p[..., 1], p[..., 2]; self.ax = np.abs(self.x)
        self.m = np.stack([self.ax, self.y, self.z], -1)
        self.body, self.helmet = part == 1, part == 2
        self.out = self.rgb.copy()
        self.shade = np.clip(self.lum/np.maximum(self.local, 8), .55, 1.6)
        self.ue, self.de = seg(self.m, joint('UpperArm'), joint('Forearm'))
        self.uf, self.df = seg(self.m, joint('Forearm'), joint('Hand'))

    def paint(self, col, mask):
        """col: colour or per-texel image; mask 0..1"""
        self.out = self.out+(col-self.out)*np.clip(mask, 0, 1)[..., None]

    def dye(self, mask, col, gamma=1.0, lo=.3, hi=2.0, med=None):
        """replace the base colour but keep the light and shade of the source"""
        core = mask > .6
        if med is None: med = np.median(self.lum[core]) if core.any() else 60
        self.paint(col*(np.clip(self.lum/med, lo, hi)**gamma)[..., None], mask)

    def save(self, folder, name, seed=7):
        out = self.out*(.93+.14*noise(16, seed)*noise(4, seed+4)*2)[..., None].clip(.88, 1.08)
        res = np.dstack([np.clip(out, 0, 255).astype(np.uint8), self.alpha])
        (OUT/folder).mkdir(parents=True, exist_ok=True)
        Image.fromarray(res, 'RGBA').save(OUT/folder/name, optimize=True)
        print(folder, name)
