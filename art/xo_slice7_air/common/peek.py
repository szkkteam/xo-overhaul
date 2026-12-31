import sys
from PIL import Image
o=sys.argv[1]; s=[]
for f in sys.argv[2:]:
    b=Image.new('RGBA',(1536,864),(88,96,86,255)); b.alpha_composite(Image.open(f).convert('RGBA')); s.append(b.crop((195,60,1245,780)).convert('RGB'))
w=Image.new('RGB',(1050*min(2,len(s)),720*((len(s)+1)//2))); [w.paste(x,((i%2)*1050,(i//2)*720)) for i,x in enumerate(s)]; w.save(o)
