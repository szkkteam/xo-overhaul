"""Review sheet of one unit beside its peers, Blender with the game's gamma-space colours: python src/shots.py <unit> [--out name] -> renders/review/<name>.png
units: psion_master andronx scuttler brood_mother broodling droid_mk3 droid_mk4"""
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from geo import *
BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; S = 400; DR = ROOT/'art/xo_slice4_units/textures'
t = lambda n, em=False, d=TEX: {'_MainTex': str(d/f'{n}_clr.png'), **({'_EmissionMap': str(d/f'{n}_em.png')} if em else {})}
MK1 = ('our Droid MK1/MK2', 'andron3', {'andron_warrior_red': t('xo_droid', True, DR)}); H = 1.0
U = {  # body, maps, peers, size of the figure, height of its middle, close-up height
 'psion_master': ('psyp', {'psyon_large_armoured_purple': t('xo_psion_master_suit'), 'psyon_large_red': t('xo_psion_master_body')}, [('Psyon Leader', 'psyp', {}), ('Psyon Praetorian', 'psyr', {})], 1.65, .66, .98),
 'andronx': ('androl', {'andron_guard_blue_dark': t('xo_andronx', True)}, [('Andron Elite', 'androl', {}), ('Andron Praetorian', 'andron3', {}), MK1], 1.75, .72, 1.08), 'droid_mk4': ('androl', {'andron_guard_blue_dark': t('xo_droid_mk4', True)}, [('enemy ANDRONX', 'androl', {'andron_guard_blue_dark': t('xo_andronx', True)}), ('Andron Elite', 'androl', {}), MK1], 1.75, .72, 1.08),
 'droid_mk3': ('andron3', {'andron_warrior_red': t('xo_droid_mk3', True)}, [('Andron Praetorian', 'andron3', {}), ('enemy ANDRONX', 'androl', {'andron_guard_blue_dark': t('xo_andronx', True)}), MK1], 1.75, .72, 1.08),
 'scuttler': ('serv', {'servitor': t('xo_scuttler', True)}, [('Servitor', 'serv', {}), ('Heavy Servitor', 'servh', {})], 1.25, .66, .68), 'brood_mother': ('alpha', {'reaper_alpha': t('xo_brood_mother')}, [('Reaper Alpha', 'alpha', {}), ('Reaper', 'reaper', {})], 2.1, .85, 1.15),
 'broodling': ('biter', {'biter_clr': t('xo_broodling')}, [('Symbiote', 'biter', {}), ('our BROOD MOTHER', 'alpha', {'reaper_alpha': t('xo_brood_mother')})], .75, .16, .18)}
def normals():      # DXT5nm: x in alpha, y in green
    for p in GEO.glob('van_*_BumpMap.png'):
        q = TMP/'nrm'/p.name
        if q.exists(): continue
        a = np.asarray(Image.open(p).convert('RGBA'), np.float32)/255; x, y = a[..., 3]*2-1, a[..., 1]*2-1
        if a[..., 3].min() > .99: x = a[..., 0]*2-1
        q.parent.mkdir(exist_ok=True); Image.fromarray(((np.stack([x, y, np.sqrt(np.clip(1-x*x-y*y, 0, 1))], -1)*.5+.5)*255).astype(np.uint8)).save(q)
def render(shots, tag):
    normals(); out = TMP/'review'/tag; out.mkdir(parents=True, exist_ok=True); cfg = out/'job.json'; cfg.write_text(json.dumps({'out': str(out), 'shots': shots}))
    r = subprocess.run([BL, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(ART/'src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-2500:]+r.stderr[-2500:])
    return lambda n: Image.open(out/f'{n}.png')
GUN = ('gun', 'rifle', 'lmg', 'weapon')
def fig(b, tex, at=(0, 0, 0), yaw=0): return {'obj': str(GEO/f'{b}_idle1.obj'), 'tex': tex, 'at': at, 'yaw': yaw}
def main(u, out):
    b, tex, peers, sz, mid, close = U[u]; row = peers+[(u.upper().replace('_', ' '), b, tex)]; gap = 1.15 if u not in ('brood_mother', 'broodling') else 1.6; n = len(row); W = n*gap; sh = []
    line = [fig(k, x, ((n/2-.5-i)*gap, 0, 0), 30) for i, (_, k, x) in enumerate(row)]
    def add(name, f, yaw, pitch, scale, y, res, **k): sh.append({'name': name, 'figures': f, 'yaw': yaw, 'pitch': pitch, 'scale': scale, 'target': [0, y, 0], 'res': list(res), **k})
    lw = 1200; lh = 520; ls = W*lh/lw; ls = max(ls, 1.9); add('line', line, 0, 48, ls, .55, (lw, lh)); px = .0135      # metres per pixel at the usual battle zoom on a 1080p screen
    sm = (int(W/px), int(1.9/px)); add('small', line, 0, 48, 1.9, .55, sm); add('dark', line, 0, 48, 1.9, .55, sm, light=.2)
    for name, y, p in (('front', 0, 6), ('left', -90, 6), ('back', 180, 6), ('right', 90, 6)): add(name, [fig(b, tex)], y, p, sz, mid, (S, S))
    add('close', [fig(b, tex)], -30, 14, sz*.5, close, (800, 800), samples=48); add('closeb', [fig(b, tex)], 150, 40, sz*.6, close*.95, (800, 800), samples=48)
    I = render(sh, out); F = ImageFont.truetype('arialbd.ttf', 20); im = Image.new('RGB', (1600, 560+S+800), (24, 25, 29)); d = ImageDraw.Draw(im); im.paste(I('line'), (0, 34)); d.text((8, 6), f'{out}:  '+' | '.join(r[0] for r in row)+'   (battle camera; right: true size on a 1080p screen, day and night)', fill='white', font=F)
    im.paste(I('small'), (1205, 60)); im.paste(I('dark'), (1205, 70+sm[1]))
    for i, k in enumerate(('front', 'left', 'back', 'right')): im.paste(I(k), (i*S, 560)); d.text((i*S+6, 564), k, fill='yellow', font=F)
    im.paste(I('close'), (0, 560+S)); im.paste(I('closeb'), (800, 560+S)); (ART/'renders/review').mkdir(parents=True, exist_ok=True); im.save(ART/f'renders/review/{out}.png'); print(ART/f'renders/review/{out}.png')
if __name__ == '__main__': a = sys.argv[1:]; main(a[0], a[a.index('--out')+1] if '--out' in a else a[0]+'_wip')
