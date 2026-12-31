"""Paperdolls (1313x1750) and heads (500x500) of droid MK3 and MK4, rendered from our textured bodies like those of slice 4.   python src/pictures.py"""
import sys
from PIL import ImageEnhance, ImageFilter
from shots import *
O = ART/'pictures'; O.mkdir(exist_ok=True); D = {'mk3': ('andron3', 'andronWarrior', U['droid_mk3'][1]), 'mk4': ('androl', 'andronGuard', U['droid_mk4'][1])}
def raw():
    sh = []
    for k, (b, mesh, tex) in D.items():
        hide = sorted({l.split()[1] for l in (GEO/f'{b}_idle1.obj').read_text().splitlines() if l[:2] in ('g ', 'o ') and mesh not in l}); f = [{'obj': str(GEO/f'{b}_idle1.obj'), 'hide': hide, 'tex': tex}]
        sh += [dict(name=f'doll_{k}', res=[1313*2, 1750*2], yaw=28, pitch=12, scale=1.86, target=[0, .74, 0], bg=None, samples=64, light=LIGHT, figures=f), dict(name=f'head_{k}', res=[1500, 1500], yaw=32, pitch=6, scale=.52, target=[.0, 1.215, .02], bg=None, samples=64, light=LIGHT, figures=f)]
    return render(sh, 'pics')
LIGHT = .78
def finish(p, size):
    a = Image.open(p).convert('RGBA'); f = np.asarray(a, np.float32).copy(); al = f[..., 3:]/255; l = f[..., :3]/255; yy = np.linspace(0, 1, f.shape[0])[:, None, None]
    l = np.clip((l-.02)/.92, 0, 1)**.86; l = l*l*(3-2*l)*.35+l*.65; m = l.mean(-1, keepdims=True); l = np.clip(m+(l-m)*.96, 0, 1)*(1.04-.16*yy); f[..., :3] = np.clip(l, 0, 1)*255; a = Image.fromarray(f.astype(np.uint8), 'RGBA')        # deeper shadows, richer colour: the vanilla pictures are painted
    a = a.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2))
    e = Image.new('RGBA', size, (12, 14, 18, 255)); e.putalpha(a.getchannel('A').filter(ImageFilter.MaxFilter(3))); return Image.alpha_composite(e, a)
if __name__ == '__main__':
    raw(); T = TMP/'review/pics'; W = Image.new('RGB', (2100, 1250), (70, 74, 82)); S4 = ROOT/'art/xo_slice4_units/pictures'
    for k in D:
        d = finish(T/f'doll_{k}.png', (1313, 1750)); yy, xx = np.mgrid[:1750, :1313]; box = d.getbbox(); cx, cy = (box[0]+box[2])/2, box[3]-60
        sh = np.exp(-(((xx-cx)/300)**2+((yy-cy)/75)**2)**1.3)*150; g = np.zeros((1750, 1313, 4), np.uint8); g[..., 3] = sh; Image.alpha_composite(Image.fromarray(g, 'RGBA'), d).save(O/f'xo_droid_{k}^default^armour.png'); finish(T/f'head_{k}.png', (500, 500)).save(O/f'xo_droid_{k}^head.png'); print(k, box)
    for i, n in enumerate((S4/'xo_droid', O/'xo_droid_mk3', O/'xo_droid_mk4')):
        a = Image.open(f'{n}^default^armour.png'); a = a.resize((600, 800), Image.LANCZOS); W.paste(a, (i*700, 5), a); a = Image.open(f'{n}^head.png').resize((430, 430), Image.LANCZOS); W.paste(a, (i*700+80, 810), a)
    W.save(TMP/'pics.png')
