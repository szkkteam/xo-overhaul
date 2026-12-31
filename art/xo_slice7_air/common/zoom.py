import sys
from PIL import Image
o,x0,y0,x1,y1,k=sys.argv[1],*map(float,sys.argv[2:7]); s=[]
for f in sys.argv[7:]:
    b=Image.new('RGBA',(1536,864),(88,96,86,255)); b.alpha_composite(Image.open(f).convert('RGBA')); c=b.crop(tuple(map(int,(x0,y0,x1,y1)))); s.append(c.resize((int(c.width*k),int(c.height*k)),3).convert('RGB'))
w=Image.new('RGB',(sum(i.width for i in s),s[0].height)); x=0
for i in s: w.paste(i,(x,0)); x+=i.width
w.save(o)
