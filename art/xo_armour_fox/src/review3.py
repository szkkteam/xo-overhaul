"""Alphawolf and Ripper sheets against vanilla. python review3.py [--suffix _x] [alphawolf ripper]"""
import subprocess, sys, json
from PIL import Image, ImageDraw, ImageFont
from common import *
from review import BLENDER, NEW, SHOTS, VIEWS
import review2

SHIP = ROOT/'mods/_xo_next/texture/groundcombat/actor/combatant/human'
F = ImageFont.truetype('arialbd.ttf', 16)
COLS = [('front', 300), ('side', 300), ('back', 300), ('near', 300), ('game', 200), ('gameb', 200)]
HEADS = ['front', 'side', 'back', 'game camera (large)', 'game distance x3', 'game dist. back x3']

def render(name, jobs, views, height=.63):
    cfg = TMP/f'jobs_{name}.json'; cfg.write_text(json.dumps({'out': str(SHOTS), 'views': views, 'jobs': jobs, 'height': height}))
    r = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(ART/'src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-3000:]+r.stderr[-3000:])

def sheet(path, rows):
    """rows: (label, shot name prefix)"""
    im = Image.new('RGB', (150+1600, 30+436*len(rows)), (38, 40, 46)); d = ImageDraw.Draw(im)
    x = 150
    for (_, w), h in zip(COLS, HEADS): d.text((x+8, 6), h, font=F, fill=(255, 210, 120)); x += w
    for j, (label, shot) in enumerate(rows):
        y = 30+436*j
        for i, t in enumerate(label.split('\n')): d.text((6, y+180+i*20), t, font=F, fill=(255, 210, 120))
        x = 150
        for v, w in COLS:
            p = Image.open(SHOTS/f'{shot}_{v}.png').convert('RGB')
            if v.startswith('game'): im.paste(p.resize((198, 288), Image.NEAREST), (x, y+72))
            else: im.paste(p.resize((298, 434), Image.LANCZOS), (x, y))
            x += w
    im.save(path)

def alphawolf(suffix):
    van = NEW/'guardian/t_guardiansoldier_d.png'
    new = SHIP/'xo_alphawolf/xo_alphawolf_guardian_clr.png'
    dire = SHIP/'xo_direwolf/xo_direwolf_guardian_clr.png'
    rows, jobs = [], []
    for key, label, clr, helmet, pack in (('v', 'vanilla Guardian', van, False, False), ('d', 'Direwolf', dire, False, False),
                                          ('o', 'ALPHAWOLF', new, False, False), ('vj', 'vanilla Guardian\n+ armour, jetpack', van, True, True),
                                          ('oj', 'ALPHAWOLF\n+ armour, jetpack', new, True, True), ('oh', 'ALPHAWOLF\n+ extra armour', new, True, False),
                                          ('op', 'ALPHAWOLF\n+ jetpack', new, False, True)):
        for sex in ('male', 'female'):
            n = f'aw_{key}_{sex}'
            jobs.append(review2.job(n, 'guardian', sex, clr, helmet=helmet, pack=pack)); rows.append((f'{label}\n{sex}', n))
    render('alphawolf', jobs, VIEWS)
    sheet(ART/f'renders/alphawolf_vs_guardian{suffix}.png', rows)

def ripper(suffix):
    def job(n, clr, emi):
        mat = {'d': str(clr), 'e': str(emi), 'n': str(TMP/'colossus_nrm_rgb.png'), 'ao': str(TMP/'colossus_ao.png')}
        return {'name': n, 'parts': [{'mesh': 'colossus_mesh', 'tris': 28342, 'mat': mat}]}
    import numpy as np
    if not (TMP/'colossus_nrm_rgb.png').exists():
        a = np.array(Image.open(TMP/'colossus_n.png').convert('RGBA'), np.float32)/255
        x, y = a[..., 3]*2-1, a[..., 1]*2-1; z = np.sqrt(np.clip(1-x*x-y*y, 0, 1))
        Image.fromarray(((np.stack([x, y, z], -1)*.5+.5)*255).astype(np.uint8)).save(TMP/'colossus_nrm_rgb.png')
    # the alpha of the vanilla colour map is not transparency: render from opaque copies
    clr = {}
    for k, p in (('v', TMP/'colossus_MainTex.png'), ('o', SHIP/'xo_ripper/xo_ripper_colossus_clr.png')):
        clr[k] = TMP/f'colossus_{k}_rgb.png'; Image.open(p).convert('RGB').resize((2048, 2048), Image.LANCZOS).save(clr[k])
    views = {k: dict(v, scale=1.52) for k, v in VIEWS.items()}
    render('ripper', [job('rip_v', clr['v'], TMP/'colossus_EmissionMap.png'), job('rip_o', clr['o'], SHIP/'xo_ripper/xo_ripper_colossus_emi.png')], views, .68)
    sheet(ART/f'renders/ripper_vs_colossus{suffix}.png', [('vanilla Colossus\n(male = female,\n+ extra armour\nidentical)', 'rip_v'), ('RIPPER', 'rip_o')])

if __name__ == '__main__':
    args = sys.argv[1:]
    suffix = ''
    if '--suffix' in args:
        i = args.index('--suffix'); suffix = args[i+1]; del args[i:i+2]
    for a in args or ['alphawolf', 'ripper']:
        {'alphawolf': alphawolf, 'ripper': ripper}[a](suffix); print('ok', a)
