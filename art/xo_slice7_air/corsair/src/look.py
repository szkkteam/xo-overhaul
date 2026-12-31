import sys
from PIL import Image
ims=[]
for n in sys.argv[2:]:
    a=Image.open(f'tmp/clay/{n}.png').convert('RGBA'); b=Image.new('RGBA',a.size,(74,84,96,255)); b.alpha_composite(a); ims.append(b.convert('RGB'))
v=sys.argv[1]=='v'; W=max(i.width for i in ims) if v else sum(i.width for i in ims); H=sum(i.height for i in ims) if v else max(i.height for i in ims)
s=Image.new('RGB',(W,H)); x=y=0
for i in ims: s.paste(i,(x,y)); x,y=(x,y+i.height) if v else (x+i.width,y)
s.save('tmp/look.png'); print(s.size)
