"""Trial sheet of the four slice 5 outfits beside their vanilla bodies, and a friend-or-foe row. python review5.py"""
import subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from s5 import *

BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
SHOTS = TMP/'shots'; SHOTS.mkdir(exist_ok=True)
MODS = ART.parents[1]/'mods/_xo_next/texture/groundcombat/actor/combatant'
BRUTE = ['BODY_low', 'BodyArmor_low', 'HipArmor_low', 'ShoulderPads_low']

def normal(src):
    out = TMP/(Path(src).stem+'_rgb.png')
    if not out.exists():
        a = np.array(Image.open(TMP/src).convert('RGBA'), np.float32)/255
        x, y = a[..., 3]*2-1, a[..., 1]*2-1; z = np.sqrt(np.clip(1-x*x-y*y, 0, 1))
        Image.fromarray(((np.stack([x, y, z], -1)*.5+.5)*255).astype(np.uint8)).save(out)
    return str(out)

def opaque(p, name):
    out = TMP/f'rgb_{name}.png'; Image.open(p).convert('RGB').resize((2048, 2048), Image.LANCZOS).save(out); return str(out)

def colossus(name, clr):
    mat = {'d': opaque(clr, name), 'n': normal('colossus_n.png'), 'ao': str(TMP/'colossus_ao.png'), 'e': str(TMP/'colossus_EmissionMap.png')}
    return {'name': name, 'parts': [{'mesh': 'colossus_mesh', 'mat': mat}]}

def guard(name, clr):
    mat = {'d': opaque(clr, name), 'n': str(TMP/'guardian_nrm_rgb.png'), 'ao': str(TMP/'t_guardiansoldier_ao.png')}
    return {'name': name, 'parts': [{'mesh': 'Xeno_Guardian_Body_L', 'mat': mat}, {'mesh': 'Xeno_Head_Male', 'mat': {'d': str(TMP/'face.png')}}]}

def exo(name, clr, pack, steel=False):
    ours = 'xo_jetpack_paragon' if name == 'paragon' else 'xo_jetpack_steel'
    mat = {'d': opaque(clr, name), 'n': normal('xenonaut_exosuit_BumpMap.png'), 'ao': str(TMP/'xenonaut_exosuit_OcclusionMap.png')}
    parts = [{'mesh': 'Xeno_Exosuit', 'mat': mat}]
    if pack: parts.append({'mesh': 'jetpack_lp', 'mat': {'d': opaque(OUT/ours/f'{ours}_clr.png', ours) if steel else opaque(TMP/'jetpack_MainTex.png', 'pack')}, 'pos': [0, 1.026, -.112], 'scale': .95})
    return {'name': name, 'parts': parts}

def brute(name, clr, em, helmet):
    mat = {'d': opaque(clr, name), 'n': normal('brute_armoured_BumpMap.png'), 'e': str(em)}
    return {'name': name, 'parts': [{'mesh': 'brute_'+m, 'mat': mat} for m in BRUTE+(['Helmet_low'] if helmet else [])]}

# one camera for everybody, so that sizes compare
VIEWS = {'front': {'yaw': 0, 'pitch': 3, 'scale': 1.9, 'res': [640, 640]},
         'side': {'yaw': 90, 'pitch': 3, 'scale': 1.9, 'res': [640, 640]},
         'back': {'yaw': 180, 'pitch': 3, 'scale': 1.9, 'res': [640, 640]},
         'near': {'yaw': 35, 'pitch': 45, 'scale': 1.9, 'res': [440, 440]},
         'game': {'yaw': 35, 'pitch': 45, 'scale': 1.9, 'res': [134, 134]},
         'gameb': {'yaw': 215, 'pitch': 45, 'scale': 1.9, 'res': [134, 134]}}

def main():
    T = OUT
    jobs = [colossus('colossus', TMP/'colossus_MainTex.png'), colossus('devastator', T/'xo_devastator/xo_devastator_colossus_clr.png'),
            colossus('ripper', MODS/'human/xo_ripper/xo_ripper_colossus_clr.png'),
            brute('chieftain', TMP/'brute_armoured_MainTex.png', TMP/'brute_armoured_EmissionMap.png', True),
            brute('praetor', TMP/'xo_praetor_clr.png', TMP/'xo_praetor_em.png', False),
            exo('exosuit', TMP/'exo_d.png', False), exo('exojet', TMP/'exo_d.png', True)]
    for n in ('sentinel', 'warder', 'paragon'):
        clr = T/f'xo_{n}/xo_{n}_exosuit_clr.png'
        jobs += [exo(n, clr, True, steel=True), exo(n+'_khaki', clr, True)]
    jobs += [guard('direwolf', MODS/'human/xo_direwolf/xo_direwolf_guardian_clr.png'), guard('alphawolf', MODS/'human/xo_alphawolf/xo_alphawolf_guardian_clr.png')]
    only = sys.argv[1] if len(sys.argv) > 1 else None
    views = VIEWS
    if only == 'row':      # the friend-or-foe row alone
        only, views = None, {k: VIEWS[k] for k in ('game', 'gameb')}
        jobs = [j for j in jobs if j['name'] not in ('exojet', 'sentinel_khaki', 'warder_khaki', 'paragon_khaki')]
    if only:      # one suit beside its vanilla body, for a review pass
        base = 'colossus' if only == 'devastator' else 'exojet'
        keep = [base, only] + ([] if only == 'devastator' else [only+'_khaki'])
        jobs = [j for j in jobs if j['name'] in keep]
    cfg = TMP/f'jobs_{only or "all"}.json'; cfg.write_text(json.dumps({'out': str(SHOTS), 'views': views, 'jobs': jobs, 'height': .72, 'mesh_dir': str(TMP/'mesh')}))
    r = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(FOX/'render.py'), '--', str(cfg)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout[-3000:]+r.stderr[-3000:])
    F = ImageFont.truetype('arialbd.ttf', 17)
    if only:
        im = Image.new('RGB', (4*440+2*268, 440*len(keep)), (38, 40, 46))
        for j, k in enumerate(keep):
            for i, v in enumerate(('front', 'side', 'back', 'near')): im.paste(Image.open(SHOTS/f'{k}_{v}.png').convert('RGB').resize((440, 440), Image.LANCZOS), (i*440, j*440))
            for i, v in enumerate(('game', 'gameb')): im.paste(Image.open(SHOTS/f'{k}_{v}.png').convert('RGB').resize((268, 268), Image.NEAREST), (1760+i*268, j*440+80))
        im.save(ART/f'renders/pass_{only}.png'); print('ok'); return
    rows = [('colossus', 'vanilla\nColossus'), ('devastator', 'DEVASTATOR'), ('exosuit', 'vanilla\nexosuit'), ('exojet', 'vanilla\nexosuit\n+ jetpack'),
            ('sentinel', 'SENTINEL'), ('sentinel_khaki', 'SENTINEL\nvanilla pack'), ('warder', 'WARDER'), ('warder_khaki', 'WARDER\nvanilla pack'),
            ('paragon', 'PARAGON'), ('paragon_khaki', 'PARAGON\nvanilla pack')]
    cell = 360
    W = 130+cell*4+260*2
    foe = [('colossus', 'Colossus'), ('ripper', 'Ripper'), ('devastator', 'DEVASTATOR'), ('chieftain', 'CHIEFTAIN (enemy)'),
           ('exosuit', 'exosuit'), ('sentinel', 'SENTINEL'), ('warder', 'WARDER'), ('paragon', 'PARAGON'), ('praetor', 'PRAETOR (enemy)'), ('direwolf', 'Direwolf'), ('alphawolf', 'Alphawolf')]
    if len(sys.argv) > 1:      # row mode
        rows = []
    H = 30+cell*len(rows)+40+2*330
    s = Image.new('RGB', (max(W, 20+len(foe)*260), H), (38, 40, 46)); d = ImageDraw.Draw(s)
    x = 130
    for h, w in (('front', cell), ('side', cell), ('back', cell), ('game camera (large)', cell), ('game distance x2', 260), ('back x2', 260)):
        if rows: d.text((x+8, 6), h, font=F, fill=(255, 210, 120))
        x += w
    for j, (k, label) in enumerate(rows):
        y = 30+cell*j
        for i, l in enumerate(label.split('\n')): d.text((8, y+150+i*22), l, font=F, fill=(255, 210, 120))
        x = 130
        for v in ('front', 'side', 'back', 'near'):
            s.paste(Image.open(SHOTS/f'{k}_{v}.png').convert('RGB').resize((cell-2, cell-2), Image.LANCZOS), (x, y)); x += cell
        for v in ('game', 'gameb'):
            s.paste(Image.open(SHOTS/f'{k}_{v}.png').convert('RGB').resize((258, 258), Image.NEAREST), (x, y+50)); x += 260
    y = 30+cell*len(rows)+8
    d.text((8, y), 'FRIEND OR FOE at battle distance (x2, same camera and scale): front above, back below', font=F, fill=(255, 255, 255))
    for i, (k, label) in enumerate(foe):
        x = 10+i*260
        d.text((x+6, y+28), label, font=F, fill=(255, 110, 90) if 'enemy' in label else (255, 210, 120))
        for n, v in enumerate(('game', 'gameb')):
            s.paste(Image.open(SHOTS/f'{k}_{v}.png').convert('RGB').resize((258, 258), Image.NEAREST), (x, y+52+n*264))
    if rows: s.save(ART/'renders/trial_sheet.png')
    else: s.crop((0, 30, 10+len(foe)*260, H-60)).save(ART/'renders/paragon_row.png')
    print('ok')

main()
