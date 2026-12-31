"""Buzzard and Direwolf sheets against vanilla. python review2.py [--suffix name] [buzzard direwolf]"""
import subprocess, sys, json
from PIL import Image, ImageDraw, ImageFont
from common import *
from review import BLENDER, NEW, FACE, SHOTS, VIEWS, face

HELMET = {'warden': [0, 1.2319, .001], 'guardian': [0, 1.2189, -.0018]}
PACK = {'warden': [0, .9899, -.1072], 'guardian': [0, .9877, -.1174]}
BODY = {'warden': ('Xeno_Warden_Body_L', 10864), 'guardian': ('Xeno_Guardian_Body_L', 11570)}
FILE = {'warden': ('warden/t_warden', 't_warden', '_n'), 'guardian': ('guardian/t_guardiansoldier', 't_guardiansoldier', '_n')}
ARMOUR = {'buzzard': ('warden', 'Warden', 'BUZZARD'), 'direwolf': ('guardian', 'Guardian', 'DIREWOLF')}

def normal(kind):
    import numpy as np
    out = TMP/f'{kind}_nrm_rgb.png'
    if not out.exists():
        a = np.array(Image.open(TMP/(FILE[kind][1]+'_n.png')).convert('RGBA'), np.float32)/255
        x, y = a[..., 3]*2-1, a[..., 1]*2-1; z = np.sqrt(np.clip(1-x*x-y*y, 0, 1))
        Image.fromarray(((np.stack([x, y, z], -1)*.5+.5)*255).astype(np.uint8)).save(out)
    return str(out)

def job(name, kind, sex, clr, helmet=False, pack=False, dark=False):
    mat = {'d': str(clr), 'n': normal(kind), 'ao': str(TMP/(FILE[kind][1]+'_ao.png'))}
    mesh, tris = BODY[kind]
    parts = [{'mesh': mesh, 'tris': tris, 'mat': mat}, {'mesh': 'Xeno_Head_Male' if sex == 'male' else 'Xeno_Head_Female', 'mat': face(sex, dark)}]
    if helmet: parts.append({'mesh': f'Xeno_{kind.title()}_Helmet', 'mat': mat, 'pos': HELMET[kind]})
    if pack: parts.append({'mesh': 'jetpack_lp', 'mat': {'d': str(TMP/'jetpack_MainTex.png')}, 'pos': PACK[kind], 'scale': .95})
    return {'name': name, 'parts': parts}

def main():
    args = sys.argv[1:]
    suffix = args.pop(args.index('--suffix')+1) if '--suffix' in args else ''
    if suffix: args.remove('--suffix')
    for armour in args or list(ARMOUR):
        kind, vname, ours = ARMOUR[armour]
        van = NEW/(FILE[kind][0]+'_d.png')
        new = ROOT/f'mods/_xo_next/texture/groundcombat/actor/combatant/human/xo_{armour}/xo_{armour}_{kind}_clr.png'
        rows = [(f'{armour}_v', f'vanilla {vname}', van, False, False), (f'{armour}_o', ours, new, False, False),
                (f'{armour}_vj', f'vanilla {vname}\n+ armour, jetpack', van, True, True), (f'{armour}_oj', f'{ours}\n+ armour, jetpack', new, True, True),
                (f'{armour}_oh', f'{ours}\n+ extra armour', new, True, False), (f'{armour}_op', f'{ours}\n+ jetpack', new, False, True)]
        jobs = [job(f'{r}_{s}', kind, s, c, helmet=h, pack=p) for r, _, c, h, p in rows for s in ('male', 'female')]
        jobs += [job(f'{armour}_skin_{s}_{d}', kind, s, new, dark=bool(d)) for s in ('male', 'female') for d in (0, 1)]
        cfg = TMP/f'jobs_{armour}.json'; cfg.write_text(json.dumps({'out': str(SHOTS), 'views': VIEWS, 'jobs': jobs}))
        r = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(ART/'src/render.py'), '--', str(cfg)], capture_output=True, text=True)
        if r.returncode: sys.exit(r.stdout[-3000:]+r.stderr[-3000:])
        F = ImageFont.truetype('arialbd.ttf', 16)
        cols = [('front', 300), ('side', 300), ('back', 300), ('near', 300), ('game', 200), ('gameb', 200)]
        heads = ['front', 'side', 'back', 'game camera (large)', 'game distance x3', 'game dist. back x3']
        sheet = Image.new('RGB', (150+1600, 30+436*len(rows)*2), (38, 40, 46)); d = ImageDraw.Draw(sheet)
        x = 150
        for (_, w), h in zip(cols, heads): d.text((x+8, 6), h, font=F, fill=(255, 210, 120)); x += w
        y = 30
        for rk, label, *_ in rows:
            for sex in ('male', 'female'):
                for i, t in enumerate(label.split('\n')+[sex]): d.text((6, y+180+i*20), t, font=F, fill=(255, 210, 120))
                x = 150
                for v, w in cols:
                    p = Image.open(SHOTS/f'{rk}_{sex}_{v}.png').convert('RGB')
                    if v.startswith('game'): sheet.paste(p.resize((198, 288), Image.NEAREST), (x, y+72))
                    else: sheet.paste(p.resize((298, 434), Image.LANCZOS), (x, y))
                    x += w
                y += 436
        sheet.save(ART/f'renders/{armour}_vs_{kind}{suffix}.png')
        print('ok', armour)

if __name__ == '__main__':
    main()
