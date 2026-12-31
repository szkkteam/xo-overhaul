"""asheet.py <dir> <out> <gun;gun> <pose> : rows gun x body, columns left, right, battle camera"""
import sys
from PIL import Image, ImageDraw
d,out,guns,pose=sys.argv[1],sys.argv[2],sys.argv[3].split(';'),sys.argv[4]; B=['seb','wra','psy','and']; s=430
W=Image.new('RGB',(s*len(B),s*3*len(guns))); D=ImageDraw.Draw(W)
for g,n in enumerate(guns):
    for c,b in enumerate(B):
        for r,v in enumerate(('l','r','game')):
            i=Image.open(f'{d}/{n}_{b}_{pose}_{v}.png'); i=i.crop((130,110,590,570)).resize((s,s),Image.LANCZOS); W.paste(i,(c*s,(g*3+r)*s)); D.text((c*s+5,(g*3+r)*s+5),f'{n} {b} {pose} {v}',fill=(255,255,0))
W.save(out)
