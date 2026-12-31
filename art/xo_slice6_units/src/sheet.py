"""Sheets from tmp/shots: python sheet.py -> renders/trial_sheet.png, renders/poses.png"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = Path(__file__).resolve().parents[1]; S = A/'tmp/shots'
F = ImageFont.truetype('arialbd.ttf', 18); H = ImageFont.truetype('arialbd.ttf', 24)
BG = (26, 28, 34); Y = (255, 210, 120); W = (235, 235, 235); R = (255, 120, 100)
def shot(n, size, crop=None):
    im = Image.open(S/f'{n}.png').convert('RGB')
    if crop: im = im.crop(crop)
    return im.resize((size, size*im.height//im.width), Image.LANCZOS)
def battle(n):
    """about the size on a 1080p screen, shown twice as large"""
    return Image.open(S/f'{n}.png').convert('RGB').resize((220, 220), Image.LANCZOS).resize((440, 440), Image.NEAREST)

def grid(path, title, rows, cols, cell):
    im = Image.new('RGB', (170+len(cols)*cell, 70+len(rows)*(cell+4)), BG); d = ImageDraw.Draw(im)
    d.text((8, 8), title, font=H, fill=W)
    for i, (h, _) in enumerate(cols): d.text((176+i*cell, 42), h, font=F, fill=Y)
    for j, (key, label) in enumerate(rows):
        y = 70+j*(cell+4)
        d.multiline_text((8, y+cell//2-30), label, font=F, fill=Y, spacing=6)
        for i, (h, f) in enumerate(cols):
            p = f(key, cell-4)
            if p: im.paste(p, (170+i*cell, y))
    return im

if __name__ == '__main__':
    machines = [('hunter', 'HUNTER\nsand, 0.9'), ('scimitar', 'SCIMITAR\nolive, 1.0'), ('siege', 'SIEGE\ngrey, 1.2'), ('spiritwolf', 'SPIRITWOLF\ndesert, 1.2'),
                ('timberwolf', 'TIMBERWOLF\nwoodland, 1.3'), ('enforcer', 'ENFORCER\nBrute, 1.3'), ('fallback', 'ENFORCER\nfallback\nAndron, 1.45')]
    mid = (60, 40, 660, 640)
    top = grid(None, 'SLICE 6 machines, trial paint (Unity, game bodies). Last two columns: battle camera beside a Guardian soldier, about screen size x2.', machines,
               [('front', lambda k, c: shot(f'{k}_front', c, mid)), ('back', lambda k, c: shot(f'{k}_back', c, mid)),
                ('battle, front', lambda k, c: shot(f'{k}_game', c)), ('battle, back', lambda k, c: shot(f'{k}_gameb', c))], 430)
    peers = [('warrior', 'Andron warrior', R), ('elite', 'Andron Elite', R), ('andronx', 'Andronx', R), ('mk3', 'Droid MK3', Y), ('mk4', 'Droid MK4', Y),
             ('spiritwolf', 'SPIRITWOLF', Y), ('timberwolf', 'TIMBERWOLF', Y), ('fallback', 'Enforcer fallback', Y)]
    row = Image.new('RGB', (top.width, 40+2*290+10), BG); d = ImageDraw.Draw(row); w = (top.width-10)//len(peers)
    d.text((8, 6), 'FRIEND OR FOE: all Andron bodies, same camera, planned sizes (red = enemy)', font=H, fill=W)
    for i, (k, label, col) in enumerate(peers):
        d.text((10+i*w, 38), label, font=F, fill=col)
        for j, v in enumerate(('game', 'gameb')): row.paste(shot(f'row_{k}_{v}', w-4, (160, 110, 560, 610)), (5+i*w, 62+j*((w-4)*5//4+4)))
    row = row.crop((0, 0, row.width, 62+2*((w-4)*5//4+4)))
    full = Image.new('RGB', (top.width, top.height+row.height), BG); full.paste(top, (0, 0)); full.paste(row, (0, top.height)); full.save(A/'renders/trial_sheet.png')

    mechs = machines[3:]
    grid(None, 'Mechs: walk (two moments), stairs (flat walk clip on a schematic flight), aiming the Division cannon MK3: gun at normal size / scaled with the body', mechs,
         [(h, (lambda s, cr: lambda k, c: shot(f'{k}_{s}', c, cr))(s, (80, 40, 640, 600))) for h, s in
          (('walk', 'walk'), ('walk, other step', 'walk2'), ('stairs', 'stairs'), ('aim, gun normal', 'aim'), ('aim, gun scaled', 'aimbig'), ('high view, normal', 'aimf'), ('high view, scaled', 'aimfbig'))], 330).save(A/'renders/poses.png')
    im = grid(None, 'Turret at normal size / scaled with the hull (Scimitar is 1.0: no difference). Enforcer body from the side and rear.', [('hunter', 'HUNTER 0.9'), ('siege', 'SIEGE 1.2'), ('enforcer', 'ENFORCER\nbody')],
              [('normal / side', lambda k, c: shot(f'{k}_side' if k == 'enforcer' else f'{k}_gunnormal', c, (110, 90, 610, 590))),
               ('scaled / rear', lambda k, c: shot(f'{k}_rear' if k == 'enforcer' else f'{k}_gunbig', c, (110, 90, 610, 590)))], 440)
    im.save(A/'renders/turrets.png'); print('ok')
