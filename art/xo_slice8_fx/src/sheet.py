"""sheet.py <render dir> <out.png> : six vanilla candidates in four states, then the four strike patterns. Fog = day x 0.37, measured in art/xo_live/ursa_run5.png."""
import sys
from PIL import Image, ImageDraw, ImageFont
d, out = sys.argv[1:3]; f = ImageFont.truetype('arial.ttf', 17); g = ImageFont.truetype('arialbd.ttf', 20)
six = [('smoke', '1 smoke (grey, loops)'), ('stungas', '2 stun gas (purple, loops)'), ('fire', '3 fire (loops)'), ('flare', '4 flare (warm yellow, loops)'), ('endpad', '5 endgame spawn pad (stays)'), ('teleport', '6 teleport (GONE after 2 s)')]
st = [('day', 'day'), ('fog', 'day, fogged tile'), ('lit', 'night, lit tile'), ('dark', 'night, unlit tile')]
def im(n, v): return Image.open(f'{d}/{n}_day.png').point(lambda p: int(p*.37)) if v == 'fog' else Image.open(f'{d}/{n}_{v}.png')
cw, ch, L = 270, 190, 130; W = Image.new('RGB', (L + 6*cw, 40 + 4*ch + 50 + 4*(300 + 34)), (24, 24, 28)); D = ImageDraw.Draw(W)
for i, (k, t) in enumerate(six):
    D.text((L + i*cw + 6, 10), t, font=f, fill=(255, 255, 255))
    for j, (v, _) in enumerate(st): W.paste(im('one_' + k, v).crop((40, 40, 310, 230)), (L + i*cw, 40 + j*ch))
for j, (_, t) in enumerate(st): D.multiline_text((6, 40 + j*ch + 80), t.replace(', ', ',\n'), font=f, fill=(255, 255, 255))
y = 40 + 4*ch + 14; D.text((6, y), 'Strike patterns: grass by day, snow by day, grass at night with light', font=g, fill=(255, 210, 90)); y += 36
for k, t in (('ours', 'OURS, vanilla only: smoke on the marker, flares on six shell tiles'), ('oursring', 'OURS, small own effect: flat ring per shell tile (sketch; needs alpha blending on snow)'), ('theirs', 'THEIRS, vanilla only: endgame spawn pad on five tiles'), ('theirsown', 'THEIRS, small own effect: standing column on five tiles (sketch)')):
    D.text((6, y + 6), t, font=f, fill=(255, 255, 255)); y += 34
    for i, (gr, v) in enumerate((('grass', 'day'), ('snow', 'day'), ('grass', 'lit'))): W.paste(im(f'{k}_{gr}', v).crop((160, 120, 740, 420)), (i*583, y))
    y += 300
W.save(out)
