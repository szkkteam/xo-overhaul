"""python common/look.py <out.png> <plane:view>... : quick contact picture, 3 per row"""
import sys
from PIL import Image
I = []
for a in sys.argv[2:]:
    p, v = a.split(':'); i = Image.open(f'{p}/tmp/clay/{v}.png').convert('RGBA'); i = i.crop(i.getbbox()); k = min(620/i.width, 560/i.height); i = i.resize((round(i.width*k), round(i.height*k)), Image.LANCZOS); b = Image.new('RGBA', (640, 580), (74, 84, 96, 255)); b.alpha_composite(i, ((640-i.width)//2, (580-i.height)//2)); I.append(b)
s = Image.new('RGB', (640*min(3, len(I)), 580*((len(I)+2)//3)))
for n, i in enumerate(I): s.paste(i.convert('RGB'), (640*(n % 3), 580*(n//3)))
s.save(sys.argv[1])
