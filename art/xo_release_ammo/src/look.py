import sys
from pathlib import Path
from PIL import Image, ImageDraw
o, c, *f = sys.argv[1:]; c = int(c); W = Image.new('RGB', (c * 125, -(-len(f) // c) * 245), (56, 60, 66)); d = ImageDraw.Draw(W)
for k, p in enumerate(f): i = Image.open(p).convert('RGBA'); W.paste(i, (k % c * 125 + 6, k // c * 245 + 16), i); d.text((k % c * 125 + 2, k // c * 245 + 2), Path(p).stem.replace('xo_', '')[:20])
W.save(o)
