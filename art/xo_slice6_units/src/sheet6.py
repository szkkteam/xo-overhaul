"""renders/final_sheet.png from tmp/shots/f_*: battle camera, each unit beside its vanilla neighbours."""
from sheet import shot, A, F, H, BG, Y, W, R
from PIL import Image, ImageDraw
ROWS = [('TANKS', [('mars', 'M.A.R.S. (vanilla)'), ('hunter', 'HUNTER H-07'), ('scimitar', 'SCIMITAR S-12'), ('siege', 'SIEGE G-01'), ('laser', 'Siege, laser turret')]),
        ('MECHS', [('spiritwolf', 'SPIRITWOLF SW-01'), ('timberwolf', 'TIMBERWOLF TW-02'), ('elite', 'Andron Elite (vanilla)'), ('andronx', 'Andronx (slice 5)')]),
        ('GOLIATH', [('cyberdrone', 'Heavy cyberdrone (vanilla)'), ('gundrone', 'Gundrone (ours)'), ('goliath', 'GOLIATH 1.35')]),
        ('WALKER, LANCE', [('elite', 'Andron Elite (vanilla)'), ('walker', 'WALKER 1.45'), ('sniper', 'Plasma sniper (vanilla)'), ('lance', 'LANCE carrier')])]
CELL = 420; CROP = (20, 30, 700, 710)
W_ = 10+5*CELL
im = Image.new('RGB', (W_, 50+len(ROWS)*(30+2*CELL)), BG); d = ImageDraw.Draw(im)
d.text((8, 10), 'Slice 6 paint in Unity, battle camera (two sides), one distance for all, a Guardian soldier beside each', font=H, fill=W)
for j, (title, units) in enumerate(ROWS):
    y = 50+j*(30+2*CELL)
    for i, (k, label) in enumerate(units):
        d.text((10+i*CELL, y+5), label, font=F, fill=Y if label.isupper() or label.split()[0].isupper() else W)
        for r, v in enumerate(('game', 'gameb')): im.paste(shot(f'f_{k}_{v}', CELL-6, CROP), (10+i*CELL, y+30+r*CELL))
im.save(A/'renders/final_sheet.png'); print(im.size)
