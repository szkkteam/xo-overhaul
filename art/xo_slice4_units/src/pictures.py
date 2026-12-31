"""Droid paperdoll (1313x1750) and portrait (500x500), rendered from our textured body.   python src/pictures.py [pose]"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
S = Path(__file__).resolve().parent; A = S.parent; T = A/'tmp'; G = T/'geo'; X = A/'textures'; O = A/'pictures'; BL = __import__('shots').BL
pose = sys.argv[1] if len(sys.argv) > 1 else 'idle1'
hide = sorted({l.split()[1] for l in (G/f'droid_{pose}.obj').read_text().splitlines() if l[:2] in ('g ', 'o ') and 'andronWarrior' not in l})
fig = [{'obj': str(G/f'droid_{pose}.obj'), 'hide': hide, 'tex': {'andron_warrior_red': {'_MainTex': str(X/'xo_droid_clr.png'), '_EmissionMap': str(X/'xo_droid_em.png')}}}]
J = {'out': str(T), 'shots': [dict(name='doll_raw', res=[1313*2, 1750*2], yaw=28, pitch=12, scale=1.86, target=[0, .74, 0], bg=None, samples=64, light=.8, figures=fig),
                              dict(name='head_raw', res=[1500, 1500], yaw=32, pitch=6, scale=.52, target=[.0, 1.215, .02], bg=None, samples=64, light=.8, figures=fig)]}
(T/'pics.json').write_text(json.dumps(J)); subprocess.run([BL, '-b', '--factory-startup', '--python', str(S/'render.py'), '--', str(T/'pics.json')], check=True, stdout=subprocess.DEVNULL)
def finish(p, size):
    a = Image.open(p).convert('RGBA'); f = np.asarray(a, np.float32).copy(); al = f[..., 3:]/255; l = f[..., :3]/255; yy = np.linspace(0, 1, f.shape[0])[:, None, None]
    l = np.clip((l-.10)/.80, 0, 1); l = l*l*(3-2*l)*.55+l*.45; m = l.mean(-1, keepdims=True); l = np.clip(m+(l-m)*1.10, 0, 1)*(1.04-.16*yy); f[..., :3] = np.clip(l, 0, 1)*255; a = Image.fromarray(f.astype(np.uint8), 'RGBA')        # deeper shadows, richer colour: the vanilla pictures are painted
    a = a.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 70, 2))
    e = Image.new('RGBA', size, (12, 14, 18, 255)); e.putalpha(a.getchannel('A').filter(ImageFilter.MaxFilter(3))); return Image.alpha_composite(e, a)
d = finish(T/'doll_raw.png', (1313, 1750)); sh = np.zeros((1750, 1313)); yy, xx = np.mgrid[:1750, :1313]; box = d.getbbox(); cx, cy = (box[0]+box[2])/2, box[3]-60
sh = np.exp(-(((xx-cx)/300)**2+((yy-cy)/75)**2)**1.3)*150; g = np.zeros((1750, 1313, 4), np.uint8); g[..., 3] = sh; Image.alpha_composite(Image.fromarray(g, 'RGBA'), d).save(O/'xo_droid^default^armour.png'); print('doll', box, hide)
finish(T/'head_raw.png', (500, 500)).save(O/'xo_droid^head.png')
W = Image.new('RGB', (1500, 900), (70, 74, 82)); a = Image.open(O/'xo_droid^default^armour.png'); a = a.resize((660, 880), Image.LANCZOS); W.paste(a, (0, 5), a); a = Image.open(O/'xo_droid^head.png'); W.paste(a, (700, 5), a); W.save(T/f'pics_{pose}.png')
