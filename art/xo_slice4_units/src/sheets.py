"""One sheet per unit from the last Unity check: python src/sheets.py -> renders/{praetor,droid,gundrone}.png"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; T = A/'tmp/shots'; F = ImageFont.truetype('arialbd.ttf', 22); f = ImageFont.truetype('arial.ttf', 17); BG = (24, 25, 29); S = 480
I = lambda n: Image.open(T/f'{n}.png').convert('RGB')
def sheet(o, u, title, van, pics):
    W = Image.new('RGB', (4*S+50, 60+S+34+2*(S+34)+10), BG); d = ImageDraw.Draw(W); d.text((10, 8), title, fill='white', font=F); d.text((10, 36), 'Unity render: game prefab, game animation, our shipped files. Battle camera (48 deg) in the top row; right: about the size on a 1080p screen.', fill=(185, 190, 200), font=f)
    row = [(I(f'f_{u}_van_{v}'), n+' (vanilla)') for v, n in van]+[(I(f'f_{u}_game'), 'OURS')]; y = 88
    for i, (p, n) in enumerate(row): W.paste(p.resize((S, S), Image.LANCZOS), (10+i*(S+10), y)); d.text((16+i*(S+10), y+4), n, fill='yellow', font=F)
    x = 10+3*(S+10); q = 130; k = 0
    for p, n in row: W.paste(p.resize((q, q), Image.LANCZOS), (x+k*(q+6), y)); k += 1
    y += S+10; c = 0
    for i, (n, lab) in enumerate(pics):
        p = I(f'f_{u}_{n}').resize((S, S), Image.LANCZOS); a, b = i % 4, i//4; W.paste(p, (10+a*(S+10), y+b*(S+10))); d.text((16+a*(S+10), y+b*(S+10)+4), lab, fill='yellow', font=F)
    i = len(pics); a, b = i % 4, i//4; X, Yy = 10+a*(S+10), y+b*(S+10)
    for n, w, dx, dy in P[u]: g = Image.open(A/'pictures'/n).convert('RGBA'); g = g.resize((w, g.height*w//g.width), Image.LANCZOS); W.paste((70, 74, 82), (X+dx, Yy+dy, X+dx+g.width, Yy+dy+g.height)); W.paste(g, (X+dx, Yy+dy), g)
    W = W.crop((0, 0, W.width, min(W.height, y+2*(S+10)))); W.save(A/f'renders/{o}.png')
C = '^default^default.png'
P = {'praetor': [(f'brute^default^xo_praetor^dead{C}', 270, 0, 0), (f'brute^default^xo_praetor^stunned{C}', 270, 280, 0)], 'droid': [('xo_droid^default^armour.png', 330, 0, 0), ('xo_droid^head.png', 270, 340, 0), (f'mechanical^xenonaut^xo_droid^dead{C}', 110, 340, 280)],
     'drone': [('xo_gundrone_twin.png', 470, 0, 0), (f'drone^default^xo_gundrone^dead{C}', 250, 0, 200), ('xo_gundrone_twin_mask.png', 192, 262, 200)]}
Q = [('front', 'idle'), ('back', 'back'), ('fire', 'aim / fire'), ('run', 'run'), ('hit', 'hit'), ('dead', 'down')]
sheet('praetor', 'praetor', 'PRAETOR: ivory, black and gold commander of the alien crews', (('elite', 'Brute Elite'), ('chief', 'Chieftain')), Q)
sheet('droid', 'droid', 'COMBAT DROID: captured Andron body in Xenonaut white, blue-grey and orange', (('andron1', 'Andron tier 1'), ('droid', 'Andron tier 3')), Q)
sheet('gundrone', 'drone', 'GUNDRONE: dark brown and red heavy drone with a twin mass gun', (('drone', 'Heavy cyberdrone'),), Q)
