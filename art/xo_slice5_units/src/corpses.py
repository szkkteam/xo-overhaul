"""Fallen pictures of the slice 5 units, painted over the vanilla picture of the same body.   python src/corpses.py -> pictures/*.png
Vanilla copies in tmp/van: python tools/art/unity_extract.py textures "item/corpse/(psyon|andron|servitor|reaper|biter)" --out art/xo_slice5_units/tmp/van"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
A = Path(__file__).resolve().parents[1]; V = A/'tmp/van/texture/groundcombat/ui/item/corpse'; O = A/'pictures'; O.mkdir(exist_ok=True); E = '^default^default.png'
van = lambda n: np.asarray(Image.open(V/f'{n}{E}').convert('RGBA')).astype(float).copy(); C = lambda *c: np.array(c, float)
def out(a, *names):
    for n in names: Image.fromarray(a.clip(0, 255).round().astype(np.uint8), 'RGBA').save(O/f'{n}{E}')
def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def mix(a, col, m): a[..., :3] = a[..., :3]*(1-m[..., None])+np.clip(col, 0, 250)*m[..., None]
def poly(s, *P, soft=.5):
    m = Image.new('L', (s[1]*4, s[0]*4)); d = ImageDraw.Draw(m)
    for p in P: d.polygon([(x*4, y*4) for x, y in p], fill=255)
    return gf(np.asarray(m.resize((s[1], s[0]), Image.LANCZOS))/255., soft)
ch = lambda a: (a[..., 0].copy(), a[..., 1].copy(), a[..., 2].copy())
def rgb(c, t, p=1.): return c*(t**p)[..., None]

def master():
    st = van('psyon^default^psyon_powerarmour_purple^stunned'); s = st.shape[:2]; r, g, b = ch(st); lum = st[..., :3].max(2); pur = smooth(b-g, 12, 34)*smooth(b/np.maximum(g, 4), 1.25, 1.6); skin = smooth(r-b, 14, 40)
    v = poly(s, [(27, 56), (72, 50), (74, 92), (68, 100), (34, 98)], [(82, 40), (102, 28), (106, 40), (118, 92), (108, 100), (98, 96), (80, 60)], [(104, 128), (124, 114), (140, 122), (134, 150), (118, 146)], [(94, 168), (118, 166), (118, 178), (93, 180)], [(176, 172), (190, 178), (180, 206), (168, 196)])
    for k in ('dead', 'stunned'):
        a = van(f'psyon^default^psyon_powerarmour_purple^{k}'); r2, g2, b2 = ch(a); blood = smooth(r2-b2, 0, 26)*pur if k == 'dead' else np.zeros(s); m = a[..., :3].max(2); keep = np.clip(m/np.maximum(lum, 8), 0, 1.05); t = np.clip(lum/165, 0, 1.3)
        white = rgb(C(214, 206, 204), t, .95); vio = rgb(C(76, 38, 98), np.clip(lum/140, 0, 1.5), 1.15); col = white*(1-v[..., None])+vio*v[..., None]; mix(a, col*(keep**1.1)[..., None], pur*(1-.75*blood))
        l = a[..., :3]@C(.3, .59, .11); mix(a, l[..., None]*C(1.12, 1.05, 1.03)+8*(l/160)[..., None], skin*(1-pur)*(smooth(r2-b2, 10, 30) if k == 'stunned' else smooth(g2-b2, 8, 24))); out(a, f'psyon^default^xo_psion_master^{k}')

def android(base, blue):
    a = van(base); s = a.shape[:2]; r, g, b = ch(a); lum = a[..., :3].max(2)
    pl = smooth(b-r, 14, 34)*smooth(b/np.maximum(r, 4), 1.3, 1.6) if blue else smooth(r-np.maximum(g, b), 5, 18)*smooth(r/np.maximum(np.maximum(g, b), 3), 1.2, 1.45)
    pl *= a[..., 3] > 90; glow = (a[..., 3] < 200)*1.; return a, s, lum, pl, np.clip(lum/(150 if blue else 165), 0, 1.35), glow
def quiet(a, glow): a[..., :3] = a[..., :3]*(1-glow[..., None])+a[..., :3].mean(2, keepdims=True)*.35*glow[..., None]
HEAD = [(30, 0), (56, 0), (58, 30), (50, 44), (54, 66), (30, 72), (24, 50)]; PAD = [(98, 34), (118, 28), (140, 42), (152, 70), (148, 96), (128, 104), (100, 84), (96, 56)]
STRIPE = [(38, 12), (46, 9), (42, 62), (33, 60)]; ARC = [(100, 40), (118, 35), (140, 48), (147, 80), (141, 80), (134, 54), (117, 42), (101, 46)]; HIP = [(122, 150), (158, 152), (158, 160), (122, 158)]; KNEE = [(82, 172), (98, 182), (94, 190), (74, 182)]
def andronx():
    a, s, lum, pl, t, glow = android('andron^default^andron_tier2_large^dead', True); inn = edt(pl > .5); hp = np.clip(lum/np.maximum(gf(lum, 3), 8)-1, 0, 1); lines = np.clip(np.exp(-((inn-1.6)/.8)**2)*(inn > 0)*.30+smooth(hp, .26, .50)*.8, 0, 1)*pl
    mix(a, rgb(C(58, 63, 68), t, 1.0), pl); mix(a, rgb(C(16, 176, 116), np.clip(t*1.2, .3, 1.2)), lines*.6); o = poly(s, [(41, 12), (45, 11), (41, 62), (37, 61)], ARC[:4]+[(145, 80), (137, 52), (117, 38), (101, 42)], [(122, 153), (158, 155), (158, 159), (122, 157)], KNEE); mix(a, rgb(C(20, 200, 130), np.clip(t*1.25, .4, 1.2)), o*pl*.9); quiet(a, glow); out(a, 'andron^default^xo_andronx^dead', 'andron^default^xo_andronx^stunned')
def mk4():
    a, s, lum, pl, t, glow = android('andron^default^andron_tier2_large^dead', True); yy = np.mgrid[:s[0], :s[1]][0]; w = np.clip(1-smooth(yy, 118, 124)+poly(s, [(68, 172), (96, 172), (134, 236), (112, 246), (70, 200)], soft=.8), 0, 1)[..., None]
    mix(a, rgb(C(104, 112, 126), t, .9)*(1-w)+rgb(C(228, 232, 234), t, .66)*w, pl); o = poly(s, STRIPE, ARC, HIP, KNEE, [(66, 92), (84, 84), (100, 104), (96, 112), (82, 96), (68, 100)]); mix(a, rgb(C(240, 116, 26), t, .75), o*pl); quiet(a, glow); out(a, *(f'mechanical^xenonaut^xo_droid_mk4^{k}' for k in ('dead', 'stunned')))
def mk3():
    a, s, lum, pl, t, glow = android('andron^default^andron_tier3^dead', False); w = poly(s, HEAD, PAD, soft=.7)[..., None]; low = smooth(np.mgrid[:s[0], :s[1]][0], 118, 126)[..., None]
    mix(a, (rgb(C(92, 97, 106), t, .85)*(1-low)+rgb(C(72, 84, 106), t, .85)*low)*(1-w)+rgb(C(226, 230, 232), t, .64)*w, pl); o = poly(s, STRIPE, ARC, HIP, KNEE, [(108, 112), (150, 118), (150, 126), (112, 121)]); mix(a, rgb(C(240, 116, 26), t, .72), o*pl); quiet(a, glow); out(a, *(f'mechanical^xenonaut^xo_droid_mk3^{k}' for k in ('dead', 'stunned')))

def scuttler():
    a = van('servitor^default^servitor^dead'); s = a.shape[:2]; r, g, b = ch(a); lum = a[..., :3]@C(.3, .59, .11); mx, mn = a[..., :3].max(2), a[..., :3].min(2); al = smooth(a[..., 3], 120, 235)
    lens = smooth(b-r, 45, 85)*smooth(b, 90, 130); star = poly(s, [(4, 128), (30, 128), (54, 116), (112, 136), (126, 136), (150, 140), (186, 134), (216, 130), (206, 152), (220, 176), (190, 172), (148, 168), (132, 168), (150, 210), (134, 252), (120, 250), (122, 200), (112, 174), (80, 210), (66, 246), (22, 232), (24, 224), (84, 158), (60, 146), (4, 138)], [(14, 78), (28, 78), (44, 96), (42, 102), (24, 102)], soft=1.2)
    grey = 1-smooth(b-r, 14, 30); cream = smooth(r-b, 12, 30); yel = star*grey*(1-cream)*(1-lens)*al; t = np.clip(lum/118, 0, 1.6); mix(a, a[..., :3].mean(2, keepdims=True)*C(1.02, .98, .93), al*(1-cream)*(1-lens)*(1-yel)); mix(a, rgb(C(214, 152, 34), t, .85), yel)
    rim = np.exp(-(edt(yel > .5)/1.7)**2)*(yel > .5); n = gf(np.random.default_rng(3).random(s), 1.2); n = (n-n.min())/np.ptp(n); mix(a, rgb(C(120, 60, 28), t, .9), rim*smooth(n, .42, .60)*.85*yel)
    haz = poly(s, [(186, 132), (194, 131), (192, 176), (184, 174)], [(201, 130), (208, 128), (202, 150), (207, 178), (200, 177), (196, 152)], [(36, 206), (42, 199), (70, 222), (67, 230)], [(47, 193), (53, 187), (82, 208), (77, 215)], [(24, 126), (31, 126), (31, 142), (24, 141)], [(11, 128), (17, 127), (17, 140), (11, 139)]); mix(a, rgb(C(34, 32, 31), np.clip(t, .4, 1.4)), haz*yel*.95); mix(a, rgb(C(255, 150, 40), b/200.), lens); out(a, 'servitor^default^xo_scuttler^dead', 'servitor^default^xo_scuttler^stunned')

def brood():
    for k in ('dead', 'stunned'):
        a = van(f'reaper^default^alpha^{k}'); r, g, b = ch(a); lum = a[..., :3]@C(.3, .59, .11); al = smooth(a[..., 3], 110, 235); red = smooth(r/np.maximum(g, 4), 1.35, 1.8)*smooth(r, 22, 44); blood = smooth(b/np.maximum(g, 3), 1.25, 1.5)*(1-red); eye = smooth(r-g, 90, 140); t = np.clip(lum/92, 0, 1.9)
        mix(a, rgb(C(212, 198, 178), t, .74), al*(1-red)*(1-blood)); mix(a, rgb(C(214, 78, 112), np.clip(r/95, 0, 1.4), .8), red*(1-eye)*al); out(a, f'reaper^default^xo_brood^{k}')
        a = van(f'biter^default^default^{k}'); s = a.shape[:2]; r, g, b = ch(a); lum = a[..., :3]@C(.3, .59, .11); al = smooth(a[..., 3], 110, 235); blood = smooth(b/np.maximum(g, 3), 1.02, 1.3); shell = al*(1-blood)*smooth(lum, 26, 62); t = np.clip(lum/125, 0, 1.6)
        mix(a, rgb(C(214, 200, 176), t, .85), shell); line = poly(s, [(38, 44), (50, 24), (68, 13), (90, 4), (110, 5), (132, 14), (152, 30), (145, 36), (126, 23), (108, 14), (90, 13), (72, 21), (56, 31), (45, 48)], soft=.9); mix(a, rgb(C(206, 70, 106), t, .8), line*shell*.9); leg = al*(1-blood)*(1-smooth(lum, 26, 62)); mix(a, rgb(C(120, 70, 72), np.clip(lum/70, 0, 1.5)), leg*.55); out(a, f'biter^default^xo_broodling^{k}')
if __name__ == '__main__':
    master(); andronx(); mk4(); mk3(); scuttler(); brood(); W = Image.new('RGB', (2450, 1330), (70, 74, 82)); x = y = 0
    for n in ('psyon^default^xo_psion_master^dead', 'psyon^default^xo_psion_master^stunned', 'andron^default^xo_andronx^dead', 'mechanical^xenonaut^xo_droid_mk4^dead', 'mechanical^xenonaut^xo_droid_mk3^dead', 'servitor^default^xo_scuttler^dead', 'reaper^default^xo_brood^dead', 'reaper^default^xo_brood^stunned', 'biter^default^xo_broodling^dead', 'biter^default^xo_broodling^stunned'):
        p = Image.open(O/f'{n}{E}'); p = p.resize((int(p.width*2.15), int(p.height*2.15)), Image.LANCZOS)
        if x+p.width > 2450: x = 0; y += 660
        W.paste(p, (x, y+8), p); x += p.width
    W.save(A/'tmp/corpses.png')
