"""Renders + contact sheets. python review.py [--out fox_vs_tactical] [--clr-dir <dir with xo_fox_*_clr.png>]"""
import subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from common import *
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
NEW = TMP/'texture/groundcombat/actor/combatant/human/new'
FACE = TMP/'faces/texture/groundcombat/actor/combatant/human/new/shared/head'
SHIP = ROOT/'mods/_xo_next/texture/groundcombat/actor/combatant/human/xo_fox'
SHOTS = TMP/'shots'; SHOTS.mkdir(exist_ok=True)

def normal_maps():
    for k in ('tactical', 'combat'):
        out = TMP/f'{k}_nrm_rgb.png'
        if out.exists(): continue
        a = np.array(Image.open(TMP/f't_{k}solider_clothing_n.png').convert('RGBA'), np.float32)/255
        x, y = a[..., 3]*2-1, a[..., 1]*2-1; z = np.sqrt(np.clip(1-x*x-y*y, 0, 1))
        Image.fromarray(((np.stack([x, y, z], -1)*.5+.5)*255).astype(np.uint8)).save(out)

def cloth(kind, clr):
    return {'d': str(clr), 'n': str(TMP/f'{kind}_nrm_rgb.png'), 'ao': str(TMP/f't_{kind}solider_clothing_ao.png')}

def face(sex, dark=False):
    typ = 'type4' if dark and sex == 'female' else 'type1'
    m = {'d': str(FACE/f'xenonaut_face_{sex}_clr_{typ}.png')}
    if dark and sex == 'male': m['tint'] = [.20, .13, .09]
    return m

def job(name, body, sex, clr, dark=False, helmet=False):
    kind = body
    mat = cloth(kind, clr)
    parts = [{'mesh': 'Xeno_Tactical_Body_FlatBP', 'tris': 10644, 'mat': mat}] if body == 'tactical' else [{'mesh': 'Xeno_Combat_Body_L', 'tris': 11008, 'mat': mat}]
    if helmet: parts.append({'mesh': 'Xeno_Combat_Helmet', 'mat': mat, 'pos': [0, .0404, 0]})
    parts.append({'mesh': 'Xeno_Head_Male' if sex == 'male' else 'Xeno_Head_Female', 'mat': face(sex, dark)})
    parts.append({'mesh': 'Xeno_Fingers', 'mat': face('male', dark)})
    return {'name': name, 'parts': parts}

VIEWS = {'front': {'yaw': 0, 'pitch': 3, 'scale': 1.36, 'res': [440, 640]},
         'side':  {'yaw': 90, 'pitch': 3, 'scale': 1.36, 'res': [440, 640]},
         'back':  {'yaw': 180, 'pitch': 3, 'scale': 1.36, 'res': [440, 640]},
         # game camera: looks down at about 45 degrees, a soldier is about 80-90 px tall on a 1080p screen
         'game':  {'yaw': 35, 'pitch': 45, 'scale': 1.36, 'res': [66, 96]},
         'gameb': {'yaw': 215, 'pitch': 45, 'scale': 1.36, 'res': [66, 96]},
         'near':  {'yaw': 35, 'pitch': 45, 'scale': 1.36, 'res': [220, 320]}}

def main():
    args = sys.argv[1:]
    out = args[args.index('--out')+1] if '--out' in args else 'fox_vs_tactical'
    ship = Path(args[args.index('--clr-dir')+1]).resolve() if '--clr-dir' in args else SHIP
    normal_maps()
    vt, vc = NEW/'tactical/t_tacticalsolider_clothing_d.png', NEW/'combat/t_combatsolider_clothing_d.png'
    ft, fc = ship/'xo_fox_tactical_clr.png', ship/'xo_fox_combat_clr.png'
    rows = [('tac', 'vanilla Tactical', 'tactical', vt, False), ('fox', 'FOX', 'tactical', ft, False), ('jack', 'Jackal (vanilla Combat)', 'combat', vc, False),
            ('foxx', 'FOX + extra armour', 'combat', fc, True)]
    jobs = [job(f'{r}_{s}', b, s, c, helmet=h) for r, _, b, c, h in rows for s in ('male', 'female')]
    skin = [job(f'skin_{s}_{int(d)}', 'tactical', s, ft, dark=d) for s in ('male', 'female') for d in (False, True)]
    cfg = TMP/'jobs.json'; cfg.write_text(json.dumps({'out': str(SHOTS), 'views': VIEWS, 'jobs': jobs+skin}))
    r = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(ART/'src/render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-3000:]+r.stderr[-3000:])
    F = ImageFont.truetype('arialbd.ttf', 16)
    cols = [('front', 300), ('side', 300), ('back', 300), ('near', 300), ('game', 200), ('gameb', 200)]
    heads = ['front', 'side', 'back', 'game camera (large)', 'game distance x3', 'game dist. back x3']
    W = 130+sum(w for _, w in cols); H = 30+436*len(rows)*2
    for sex in ('male', 'female'): pass
    sheet = Image.new('RGB', (W, H), (38, 40, 46)); d = ImageDraw.Draw(sheet)
    x = 130
    for (_, w), h in zip(cols, heads): d.text((x+8, 6), h, font=F, fill=(255, 210, 120)); x += w
    y = 30
    for rk, label, *_ in rows:
        for sex in ('male', 'female'):
            for i, t in enumerate(label.replace(' (', '\n(').replace(' + ', '\n+ ').split('\n')+[sex]): d.text((6, y+180+i*20), t, font=F, fill=(255, 210, 120))
            x = 130
            for v, w in cols:
                p = Image.open(SHOTS/f'{rk}_{sex}_{v}.png').convert('RGB')
                if v.startswith('game'):
                    p = p.resize((198, 288), Image.NEAREST); sheet.paste(p, (x, y+72))
                else:
                    sheet.paste(p.resize((298, 434), Image.LANCZOS), (x, y))
                x += w
            y += 436
    (ART/'renders').mkdir(exist_ok=True); sheet.save(ART/f'renders/{out}.png')
    s2 = Image.new('RGB', (4*440, 640))
    for i, (s, dk) in enumerate((s, dk) for s in ('male', 'female') for dk in (0, 1)):
        s2.paste(Image.open(SHOTS/f'skin_{s}_{dk}_front.png'), (i*440, 0))
    s2.save(ART/f'renders/{out}_skin.png')
    # actual size strip
    s3 = Image.new('RGB', (66*8, 96*2), (38, 40, 46))
    for j, v in enumerate(('game', 'gameb')):
        for i, n in enumerate(f'{r}_{s}' for r, *_ in rows for s in ('male', 'female')):
            s3.paste(Image.open(SHOTS/f'{n}_{v}.png'), (i*66, j*96))
    s3.save(ART/f'renders/{out}_actualsize.png')
    print('ok')
if __name__ == "__main__":
    main()
