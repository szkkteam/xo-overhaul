"""python gun/src/icon_finish.py <raw.png> <icon.png>: 560x224 in the vanilla style (dark outline, soft halo) and the 96x24 white mask"""
import sys
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
raw = Image.open(sys.argv[1]).convert('RGBA'); raw = raw.crop(raw.getbbox()); raw.save('art/xo_slice4_units/tmp/icon_crop.png'); print(raw.size, raw.width/raw.height)
if raw.getpixel((raw.width//8, raw.height//2)) is None: sys.exit()
k = min(530/raw.width, 206/raw.height); g = raw.resize((round(raw.width*k), round(raw.height*k)), Image.LANCZOS); al = g.getchannel('A'); g = ImageEnhance.Contrast(g.convert('RGB')).enhance(1.12); g.putalpha(al)
f = Image.new('RGBA', (560, 224)); f.paste(g, ((560-g.width)//2, (224-g.height)//2)); a = f.getchannel('A'); halo = Image.new('RGBA', f.size); halo.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v*.28))); e = Image.new('RGBA', f.size, (8, 9, 12, 255)); e.putalpha(a.filter(ImageFilter.MaxFilter(3)))
Image.alpha_composite(Image.alpha_composite(halo, e), f).save(sys.argv[2]); c = a.crop(a.getbbox()); s = min(76/c.width, 24/c.height); c = c.resize((round(c.width*s), round(c.height*s)), Image.LANCZOS); m = Image.new('L', (96, 24)); m.paste(c, ((96-c.width)//2, (24-c.height)//2)); q = Image.new('RGBA', (96, 24), (255, 255, 255, 0)); q.putalpha(m); q.save(sys.argv[2][:-4]+'_mask.png')
