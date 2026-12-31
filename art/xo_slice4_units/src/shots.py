"""Review sheet of one unit: python shots.py praetor|droid|gundrone [--out name].  Top row: next to vanilla at battle-camera size and enlarged; below: poses, close-ups."""
import subprocess, sys, json
from PIL import Image, ImageDraw, ImageFont
from geo import *
BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; S = 380
def look(u):
    q = lambda n: str(TEX/f'{n}.png'); P = {}
    if u == 'praetor': P = {'brute_armoured': {'_MainTex': q('xo_praetor_clr'), '_EmissionMap': q('xo_praetor_em')}}
    if u == 'droid': P = {'andron_warrior_red': {'_MainTex': q('xo_droid_clr'), '_EmissionMap': q('xo_droid_em')}}
    if u == 'gundrone': P = {'cyberdrone_upper_heavy': {'_MainTex': q('xo_gundrone_upper_clr'), '_EmissionMap': q('xo_gundrone_upper_em')}, 'cyberdrone_lower_heavy': {'_MainTex': q('xo_gundrone_lower_clr')},
        'cyberdrone_organic': {'_MainTex': q('xo_gundrone_organic_clr')}, 'cyberdrone_lower_emis': {'_MainTex': q('xo_gundrone_glow_clr'), '_EmissionMap': q('xo_gundrone_glow_em')}}
    return P
PALM = {'none': (0, .798, .485, 0), 'idle1': (0, .797, .486, 0), 'shoot': (0, .835, .314, -5.8), 'tleftFootRun': (0, .717, .495, 12.7)}
SHELL = {'none': (0, 0, 0, 0), 'idle1': (0, -.0016, .0008, 0), 'shoot': (0, -.0096, -.0861, -5.84), 'tleftFootRun': (0, .0433, -.1538, 12.76)}
def drone(pose, tex, at=(0, 0, 0), yaw=0, gun=True):
    x, y, z, t = SHELL[pose]; f = [{'obj': str(GEO/f'drone_{pose}.obj'), 'tex': tex, 'at': at, 'yaw': yaw}, {'obj': str(TMP/'shell/mesh/upper_heavy_mesh_u.obj'), 'mat': 'cyberdrone_upper_heavy', 'tex': tex, 'at': [at[0]+x, at[1]+y, at[2]+z], 'tilt': t, 'yaw': yaw}]
    x, y, z, t = PALM[pose]; g = sorted((ART/'gun/models').glob('twin_gun_v*.fbx'))
    return f, [{'path': str(g[-1]), 'stem': str(ART/'gun/textures'/g[-1].stem), 'at': [at[0]+x, at[1]+y, at[2]+z], 'tilt': t}] if g and gun else []
def fig(n, tex=None, at=(0, 0, 0), yaw=0, **k): return {'obj': str(GEO/f'{n}.obj'), 'tex': tex or {}, 'at': at, 'yaw': yaw, **k}
def normals():
    for p in GEO.glob('van_*_BumpMap.png'):
        q = TMP/'nrm'/p.name
        if q.exists(): continue
        a = np.asarray(Image.open(p).convert('RGBA'), np.float32)/255; x, y = a[..., 3]*2-1, a[..., 1]*2-1
        if a[..., 3].min() > .99: x = a[..., 0]*2-1
        q.parent.mkdir(exist_ok=True); Image.fromarray(((np.stack([x, y, np.sqrt(np.clip(1-x*x-y*y, 0, 1))], -1)*.5+.5)*255).astype(np.uint8)).save(q)
def run(shots, out=None):
    normals()
    out = out or TMP/'shots'; out.mkdir(parents=True, exist_ok=True); cfg = TMP/f'job_{shots[0]["name"]}.json'; cfg.write_text(json.dumps({'out': str(out), 'shots': shots}))
    r = subprocess.run([BL, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(ART/'src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-2500:]+r.stderr[-2500:])
def main(u, out):
    T = look(u); sh = []; C = [0, .72, 0]
    def add(name, figs, fb=(), yaw=-30, pitch=8, scale=1.75, target=None, res=(S, S), **k): sh.append({'name': f'{u}_{name}', 'figures': figs, 'fbx': list(fb), 'yaw': yaw, 'pitch': pitch, 'scale': scale, 'target': target or C, 'res': list(res), **k})
    if u == 'praetor': line = [('Brute Elite', fig('elite_idle1')), ('Chieftain', fig('chief_idle1')), ('PRAETOR', fig('praetor_idle1', T)), ('PRAETOR without IK pose', None)][:3]; body = lambda p, **k: ([fig(f'praetor_{p}', T, **k)], ())
    if u == 'droid': line = [('enemy tier1', fig('andron1_idle1')), ('enemy tier3', fig('droid_idle1')), ('DROID', fig('droid_idle1', T))]; body = lambda p, **k: ([fig(f'droid_{p}', T, **k)], ())
    if u == 'gundrone': body = lambda p, **k: drone(p, T, **k)
    # line-up at the battle camera, all in one frame
    fl, gl = [], []
    if u == 'gundrone':
        for i, (t, g) in enumerate((({}, False), (T, True))): a, b = drone('idle1', t, at=((.5-i)*1.35, 0, 0), gun=g); fl += a; gl += b
        lab = 'heavy cyberdrone | GUNDRONE'
    else:
        for i, (n, f) in enumerate(line): fl.append({**f, 'at': ((1-i)*1.35, 0, 0), 'yaw': 30})
        lab = ' | '.join(n for n, _ in line)
    add('line', fl, gl, yaw=0, pitch=48, scale=2.0, target=[0, .6, 0], res=(1140, 520)); add('small', fl, gl, yaw=0, pitch=48, scale=2.0, target=[0, .6, 0], res=(274, 125)); add('dark', fl, gl, yaw=0, pitch=48, scale=2.0, target=[0, .6, 0], res=(760, 347), light=.22, bg=[.02, .024, .035])
    for n, p, y, pi in (('front', 'idle1', 0, 4), ('left', 'idle1', -90, 4), ('back', 'idle1', 180, 4), ('threeq', 'aim' if u == 'praetor' else 'shoot', 35, 12), ('run', 'tleftFootRun', -35, 12), ('gamef', 'idle1', 30, 48), ('gameb', 'idle1', 205, 48)): add(n, *body(p), yaw=y, pitch=pi)
    if u != 'gundrone': add('death', *body('death'), yaw=-30, pitch=48, target=[0, .35, 0])
    add('close', *body('idle1'), yaw=-25, pitch=14, scale=.85, target=[0, 1.05 if u != 'gundrone' else .72, .15], res=(760, 760), samples=48); add('closeb', *body('idle1'), yaw=205, pitch=30, scale=1.0, target=[0, 1.0 if u != 'gundrone' else .75, 0], res=(760, 760), samples=48)
    run(sh); F = ImageFont.truetype('arialbd.ttf', 20); W = 4*S; im = Image.new('RGB', (W, 560+2*S+760), (24, 25, 29)); d = ImageDraw.Draw(im); I = lambda n: Image.open(TMP/f'shots/{u}_{n}.png').convert('RGB')
    im.paste(I('line'), (0, 34)); d.text((8, 6), f'{out}: {lab}   (battle camera; right: true size on a 1080p screen, night light)', fill='white', font=F); im.paste(I('small'), (1160, 34)); im.paste(I('dark').resize((360, 164)), (1155, 200))
    for i, n in enumerate(('front', 'left', 'back', 'threeq', 'run', 'gamef', 'gameb', 'death')):
        if (TMP/f'shots/{u}_{n}.png').exists() and not (u == 'gundrone' and n == 'death'): im.paste(I(n), (i % 4*S, 560+i//4*S)); d.text((i % 4*S+6, 564+i//4*S), n, fill='yellow', font=F)
    im.paste(I('close'), (0, 560+2*S)); im.paste(I('closeb'), (760, 560+2*S)); im.save(ART/f'renders/{out}.png'); print(ART/f'renders/{out}.png')
if __name__ == '__main__': a = sys.argv[1:]; main(a[0], a[a.index('--out')+1] if '--out' in a else a[0]+'_wip')
