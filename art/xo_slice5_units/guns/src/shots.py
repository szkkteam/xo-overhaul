"""Quick view without Unity: python src/shots.py <mass|ion> [--out name] -> renders/review/<name>.png  (both sides, top, battle size by day and night; vanilla peers beside it).
The reflection map is added to the colour map (x .55), as the game's light does it roughly; the last word has the Unity check (jobs.py, sheet.py)."""
import json, subprocess
from common import *
from PIL import ImageDraw, ImageFont
BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; P = 'alien_plasma_rifle/alien_plasma_rifle_'; Q = 'alien_pistol/alien_pistol_'; F = 'alien/fusion/alien_fusion_'
def maps(tag, clr, em, spec, mats, gain):
    d = TMP/'view'; d.mkdir(exist_ok=True); a = np.asarray(Image.open(clr).convert('RGB').resize((1024,)*2), np.float32); e = np.asarray(Image.open(em).convert('RGB').resize((1024,)*2), np.float32)
    if spec: a = a+.55*np.asarray(Image.open(spec).convert('RGB').resize((1024,)*2), np.float32)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(d/f'{tag}_clr.png'); r = {}
    for m, g in zip(mats, gain): Image.fromarray(np.clip(e*g, 0, 255).astype(np.uint8)).save(d/f'{tag}_{m}_em.png'); r[m] = {'_MainTex': str(d/f'{tag}_clr.png'), '_EmissionMap': str(d/f'{tag}_{m}_em.png')}
    return r
v = lambda s: V/f'{s}.png'; o = lambda s: TEX/f'{s}.png'; PR = ('alien_plasma_rifle', 'alien_plasma_rifle_glow'); PP = ('alien_pistol', 'alien_pistol_glow')
def ours(n, mats, gain, spec): return maps(n, o(n+'_clr'), o(n+'_em'), o(n+'_spec') if spec else None, mats, gain)
SETS = {'mass': [('Fusion rifle', 'fusr', lambda: maps('fr', v(F+'rifle_clr'), v(F+'rifle_em'), None, ('alien_fusion_rifle',), (4,))), ('MASS RIFLE', 'fusr', lambda: ours('xo_alien_mass_rifle', ('alien_fusion_rifle',), (4,), 0)), ('Fusion LMG', 'fusl', lambda: maps('fl', v(F+'lmg_clr'), v(F+'lmg_em'), None, ('alien_fusion_lmg',), (2.53,))), ('MASS LMG', 'fusl', lambda: ours('xo_alien_mass_lmg', ('alien_fusion_lmg',), (2.53,), 0))],
        'ion': [('Plasma rifle', 'plar', lambda: maps('pr', v(P+'diffuse_fusion'), v(P+'emit'), v(P+'specular'), PR, (1.5, .9))), ('ION RIFLE', 'plar', lambda: ours('xo_alien_ion_rifle', PR, (1.5, .9), 1)), ('Plasma pistol', 'plap', lambda: maps('pp', v(Q+'diffuse'), v(Q+'emit'), v(Q+'specular'), PP, (3.68, 1.5))), ('ION PISTOL', 'plap', lambda: ours('xo_alien_ion_pistol', PP, (3.68, 1.5), 1))]}
def main(s, out):
    sh = []; row = [(n, {'obj': str(TMP/f'geo_{g}.obj'), 'tex': t(), 'at': (0, 0, 0), 'yaw': 0}, g) for n, g, t in SETS[s]]
    for i, (n, f, g) in enumerate(row):
        (z, h) = {'fusr': (.07, .56), 'fusl': (.115, .62), 'plar': (.13, .54), 'plap': (.03, .30)}[g]
        for k, y, p, L in (('left', 90, 4, 1), ('right', -90, 4, 1), ('top', 90, 48, 1), ('game', 60, 48, 1), ('night', 60, 48, .2)):
            small = k in ('game', 'night'); sh.append({'name': f'{i}{k}', 'figures': [f], 'yaw': y, 'pitch': p, 'scale': 80*.0135 if small else h*400/560, 'target': [0, .02, z], 'res': [80, 80] if small else [560, 400], 'samples': 48, 'light': L})
    d = TMP/'view'; (d/'job.json').write_text(json.dumps({'out': str(d), 'shots': sh})); r = subprocess.run([BL, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(G.parent/'src/render.py'), '--', str(d/'job.json')], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-2000:]+r.stderr[-2000:])
    im = Image.new('RGB', (2250, 1290), (24, 25, 29)); D = ImageDraw.Draw(im); f = ImageFont.truetype('arialbd.ttf', 20)
    for i, (n, *_) in enumerate(row):
        x = i*563; D.text((x+6, 4), n, fill='yellow' if n.isupper() else 'white', font=f)
        for j, k in enumerate(('left', 'right', 'top')): im.paste(Image.open(d/f'{i}{k}.png'), (x, 30+j*403))
        for j, k in enumerate(('game', 'night')): im.paste(Image.open(d/f'{i}{k}.png'), (x+390+j*84, 34))
    (G/'renders/review').mkdir(parents=True, exist_ok=True); im.save(G/f'renders/review/{out}.png'); print(G/f'renders/review/{out}.png')
if __name__ == '__main__': a = sys.argv[1:]; main(a[0], a[a.index('--out')+1] if '--out' in a else a[0]+'_wip')
