"""Fallen pictures, painted over the vanilla picture of the same body: Praetor (dead, stunned), Gundrone (dead), combat droid (dead, stunned).
  python src/corpses.py   -> pictures/*.png   (vanilla copies in tmp/van, extracted with tools/art/unity_extract.py)"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, label
A = Path(__file__).resolve().parents[1]; V = A/'tmp/van/texture/groundcombat/ui/item/corpse'; O = A/'pictures'; O.mkdir(exist_ok=True)
van = lambda n: np.asarray(Image.open(V/f'{n}^default^default.png').convert('RGBA')).astype(float).copy()
def out(a, n): Image.fromarray(a.clip(0, 255).round().astype(np.uint8), 'RGBA').save(O/f'{n}^default^default.png')
def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def mix(a, col, m): a[..., :3] = a[..., :3]*(1-m[..., None])+col*m[..., None]
def poly(s, pts, soft=.5):
    m = Image.new('L', (s[1]*4, s[0]*4)); ImageDraw.Draw(m).polygon([(x*4, y*4) for x, y in pts], fill=255); return gf(np.asarray(m.resize((s[1], s[0]), Image.LANCZOS))/255., soft)

def praetor():
    st = van('brute^default^large_powerarmor^stunned'); s = st.shape[:2]; r, g, b = (st[..., k] for k in range(3)); yy, xx = np.mgrid[:s[0], :s[1]].astype(float)
    red = smooth(r-np.maximum(g, b), 3, 14)*smooth(r/np.maximum(np.maximum(g, b), 3), 1.2, 1.5)
    head = poly(s, [(30, 0), (128, 0), (128, 14), (112, 40), (104, 60), (92, 92), (80, 100), (30, 100)], .8); red *= 1-head          # crest and scale stripes stay
    lampm = smooth(b, 150, 215)*smooth(b-r, 20, 60)
    lum = st[..., :3].max(2); inn = edt(red > .5); edge = np.exp(-((inn-1.9)/1.0)**2)*(inn > 0)*red
    for k in ('dead', 'stunned'):
        a = van(f'brute^default^large_powerarmor^{k}'); v = a[..., :3].max(2); keep = np.clip(v/np.maximum(lum, 8), 0, 1.05)
        t = np.clip(lum/150, 0, 1.25)**.72; iv = np.array([232, 222, 198])*t[..., None]; mix(a, np.clip(iv, 0, 250)*(keep**1.15)[..., None], red)
        gold = np.array([236, 172, 58])*(np.clip(lum/135, .25, 1.2)**.8)[..., None]*keep[..., None]; mix(a, gold, edge*.95)
        mix(a, np.array([255, 205, 110]), lampm*.9); out(a, f'brute^default^xo_praetor^{k}')

def gundrone():
    a = van('drone^default^cyberdrone_heavy^dead'); r, g, b = (a[..., k].copy() for k in range(3)); l = a[..., :3].mean(2); mx, mn = a[..., :3].max(2), a[..., :3].min(2); s = l.shape
    grey = (1-smooth(mx-mn, 14, 34)); green = smooth(g-np.maximum(r, b*.9), 2, 40); t = l/255.
    mix(a, np.clip(np.array([150, 116, 88])*(t**1.15)[..., None]+60*(t**5)[..., None], 0, 255), grey)
    lab, n = label((grey > .5) & (a[..., 3] > 200)); mix(a, np.clip(g[..., None]*np.array([1.08, .20, .08])+np.array([0, 70, 40])*(smooth(g, 200, 255)*.6)[..., None], 0, 255), green)
    yy, xx = np.mgrid[:s[0], :s[1]].astype(float); np.save(A/'tmp/drone_grey.npy', grey)
    band = np.zeros(s)
    for P in RED: band = np.maximum(band, poly(s, P))
    mix(a, np.clip(np.array([214, 40, 32])*(t**.95)[..., None]+46*(t**5)[..., None], 0, 255), band*grey); e = np.clip(gf(band, 1)*(1-band)*2.4, 0, 1)*grey; a[..., :3] *= (1-.5*e)[..., None]
    out(a, 'drone^default^xo_gundrone^dead')
RED = [[(48, 22), (62, 14), (52, 95), (36, 100)], [(98, 64), (112, 58), (102, 150), (86, 142)], [(146, 98), (158, 96), (154, 118), (140, 112)]]

def droid():
    a0 = van('andron^default^andron_tier3^dead'); s = a0.shape[:2]; r, g, b = (a0[..., k].copy() for k in range(3)); lum = a0[..., :3].max(2); red = smooth(r-np.maximum(g, b), 5, 18)*smooth(r/np.maximum(np.maximum(g, b), 3), 1.2, 1.45); yy, xx = np.mgrid[:s[0], :s[1]].astype(float)
    glow = (a0[..., 3] < 200)*1.; t = np.clip(lum/165, 0, 1.3); upper = 1-smooth(yy, 118, 124); shin = poly(s, [(68, 172), (96, 172), (134, 236), (112, 246), (70, 200)])
    white = np.clip(upper+shin, 0, 1); a = a0.copy()
    col = np.array([104, 126, 154])*(t**.85)[..., None]*(1-white[..., None])+np.array([232, 236, 238])*(t**.62)[..., None]*white[..., None]; mix(a, np.clip(col, 0, 250), red)
    o = np.zeros(s)
    for P in ORA: o = np.maximum(o, poly(s, P))
    mix(a, np.clip(np.array([246, 122, 30])*(t**.7)[..., None], 0, 255), o*red); a[..., :3] = a[..., :3]*(1-glow[..., None])+a[..., :3].mean(2, keepdims=True)*.35*glow[..., None]
    out(a, 'mechanical^xenonaut^xo_droid^dead'); out(a, 'mechanical^xenonaut^xo_droid^stunned')
ORA = [[(38, 12), (46, 9), (42, 62), (33, 60)], [(100, 40), (118, 35), (140, 48), (147, 80), (141, 80), (134, 54), (117, 42), (101, 46)], [(122, 150), (158, 152), (158, 160), (122, 158)], [(82, 172), (98, 182), (94, 190), (74, 182)]]
if __name__ == '__main__':
    praetor(); gundrone(); droid(); W = Image.new('RGB', (2000, 1000), (70, 74, 82)); x = 0
    for n, k in (('brute^default^xo_praetor^dead', 2.2), ('brute^default^xo_praetor^stunned', 2.2), ('mechanical^xenonaut^xo_droid^dead', 3), ('drone^default^xo_gundrone^dead', 1.7)):
        p = Image.open(O/f'{n}^default^default.png'); p = p.resize((int(p.width*k), int(p.height*k)), Image.LANCZOS); W.paste(p, (x, 10), p); x += p.width
    W.save(A/'tmp/corpses.png')
