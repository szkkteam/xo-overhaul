"""zoomed crop with a coordinate grid: python zoom.py image x0 y0 x1 y1 scale out [step]"""
import sys
from PIL import Image, ImageDraw
f, x0, y0, x1, y1, s, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
step = int(sys.argv[8]) if len(sys.argv) > 8 else 20
im = Image.open(f).convert('RGBA')
bg = Image.new('RGBA', im.size, (130, 130, 140, 255)); bg.alpha_composite(im)
c = bg.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * s), int((y1 - y0) * s)), Image.BICUBIC)
c = c.point(lambda v: min(255, int(v * 1.5)))
d = ImageDraw.Draw(c)
for x in range((x0 // step + 1) * step, x1, step):
    X = (x - x0) * s
    d.line([(X, 0), (X, 10)], fill='yellow'); d.text((X - 9, 12), str(x), fill='yellow')
for y in range((y0 // step + 1) * step, y1, step):
    Y = (y - y0) * s
    d.line([(0, Y), (10, Y)], fill='yellow'); d.text((13, Y - 5), str(y), fill='yellow')
c.save(out)
