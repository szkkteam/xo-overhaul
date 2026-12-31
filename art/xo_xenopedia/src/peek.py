"""python peek.py out.png a.png b.png ...: quick contact sheet on the page ground"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
o, *f = sys.argv[1:]; c = min(7, len(f)); W = Image.new('RGB', (c * 270, -(-len(f) // c) * 380), (74, 75, 85)); d = ImageDraw.Draw(W)
for k, p in enumerate(f): i = Image.open(p).convert('RGBA'); i.thumbnail((262, 355)); x, y = k % c * 270 + 4, k // c * 380 + 20; W.paste(i, (x, y), i); d.text((x, y - 15), Path(p).stem)
W.save(o)
