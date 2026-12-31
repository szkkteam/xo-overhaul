"""All slice 5 units beside their peers, from the last Unity check: python src/sheet.py -> renders/units.png, renders/body_check_tier2_large.png"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from grid import g
A = Path(__file__).resolve().parents[1]; T = A/'tmp/shots'; F = ImageFont.truetype('arialbd.ttf', 19); f = ImageFont.truetype('arial.ttf', 15); S = 300; BG = (24, 25, 29)
I = lambda n, c=(110, 110, 610, 610): Image.open(T/f'u_{n}.png').convert('RGB').crop(c)
R = [('PSION MASTER', 'master', [('psyp', 'Psyon Leader'), ('psyr', 'Psyon Praetorian')]), ('ANDRONX (enemy)', 'andronx', [('androl', 'Andron Elite'), ('andron3', 'Andron Praetorian')]), ('DROID MK4 (own side, same body)', 'mk4', [('mk1', 'our Droid MK1/MK2')]), ('DROID MK3 (own side)', 'mk3', [('mk1', 'our Droid MK1/MK2')]),
     ('SCUTTLER', 'scuttler', [('serv', 'Servitor'), ('servh', 'Heavy Servitor')]), ('BROOD MOTHER', 'mother', [('alpha', 'Reaper Alpha'), ('reaper', 'Reaper')]), ('BROODLING', 'broodling', [('biter', 'Symbiote')])]
COL = 9; W = COL*(S+6)+10; q = 118; per = W//(q+4); H = 60+len(R)*(S+34)+2*(q+4)*2+90; E = '^default^default.png'; PIC = {'master': [f'psyon^default^xo_psion_master^dead{E}'], 'andronx': [f'andron^default^xo_andronx^dead{E}'], 'scuttler': [f'servitor^default^xo_scuttler^dead{E}'], 'mother': [f'reaper^default^xo_brood^dead{E}'], 'broodling': [f'biter^default^xo_broodling^dead{E}'], **{k: [f'mechanical^xenonaut^xo_droid_{k}^dead{E}', f'xo_droid_{k}^default^armour.png', f'xo_droid_{k}^head.png'] for k in ('mk3', 'mk4')}}; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((8, 6), 'SLICE 5 UNITS', fill='white', font=F); d.text((8, 32), 'Unity render: game bodies and animations. Yellow = ours, grey = vanilla or an earlier unit of ours. Last column: fallen picture, paperdoll and head.', fill=(190, 195, 205), font=f); y = 60
for t, u, peers in R:
    d.text((8, y+3), t, fill=(255, 225, 70), font=F); x = 6
    for n, l, c in [(p+'_game', l, (185, 190, 200)) for p, l in peers]+[('', '', '')]*(2-len(peers))+[(u+'_game', 'battle camera', (255, 225, 70)), (u+'_front', 'front', (255, 225, 70)), (u+'_back', 'back', (255, 225, 70)), (u+'_fire', 'fire', (255, 225, 70)) if (T/f'u_{u}_fire.png').exists() else (u+'_run', 'run', (255, 225, 70)), (u+'_dead', 'down', (255, 225, 70)), (u+'_night', 'night', (255, 225, 70))]:
        if n: im.paste(I(n).resize((S, S), Image.LANCZOS), (x, y+26)); d.text((x+5, y+29), l, fill=c, font=f)
        x += S+6
    for i, n in enumerate(PIC[u]):
        g2 = Image.open(A/'pictures'/n).convert('RGBA'); g2 = g2.crop(g2.getbbox()); k = min((S if len(PIC[u]) == 1 else S//3-2)/g2.width, S/g2.height); g2 = g2.resize((int(g2.width*k), int(g2.height*k)), Image.LANCZOS); im.paste((70, 74, 82), (x, y+26, x+g2.width, y+26+g2.height)); im.paste(g2, (x, y+26), g2); x += g2.width+3
    y += S+34
d.text((8, y+4), 'About battle size on a 1080p screen, day and night. Row order: vanilla and earlier units, then the seven new ones.', fill='white', font=f); y += 28
full = (0, 0, 720, 720); old = ['psyp', 'psyr', 'archon', 'androl', 'andron3', 'serv', 'servh', 'alpha', 'reaper', 'biter', 'praetor', 'mk1']; new = [r[1] for r in R]
for k, names in ((0, old), (1, new)):
    for v, dx in (('game', 0), ('night', 0)):
        x = 6
        for n in names: im.paste(I(f'{n}_{v}', full).resize((q, q), Image.LANCZOS), (x, y)); x += q+4
        if k: d.text((x+8, y+50), 'NEW, '+('day' if v == 'game' else 'night'), fill=(255, 225, 70), font=F)
        y += q+4
im.crop((0, 0, W, y+6)).save(A/'renders/units.png')
P = ['idle', 'aim', 'shoot', 'run', 'hit', 'down']; L = 'k_andron_tier2_large_'
g([[f'{L}alien_fusion_lmg_{p}_{v}' for p in P] for v in 'ab']+[[f'{L}{w}_{p}_b' for w in ('human_ballistic_lmg', 'human_laser_hmg', 'human_gauss_lmg') for p in ('idle', 'shoot')], [f'e_{b}_alien_plasma_rifle__{v}' for b in ('andron_tier1', 'andron_tier3', 'andron_tier2_large') for v in 'ab']], '../renders/body_check_tier2_large.png')
