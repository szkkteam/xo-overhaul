"""grid.py helper: g(rows of shot names, out png)"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
T = Path(__file__).resolve().parents[1]/'tmp'; F = ImageFont.truetype('arial.ttf', 13)
def g(rows, out, s=330, crop=(110, 110, 610, 610)):
    W = Image.new('RGB', (max(len(r) for r in rows)*s, len(rows)*s)); d = ImageDraw.Draw(W)
    for y, r in enumerate(rows):
        for x, n in enumerate(r): W.paste(Image.open(T/f'shots/{n}.png').convert('RGB').crop(crop).resize((s, s)), (x*s, y*s)); d.text((x*s+4, y*s+4), n.replace('k_andron_', '').replace('alien_', ''), fill='yellow', font=F)
    W.save(T/out)
