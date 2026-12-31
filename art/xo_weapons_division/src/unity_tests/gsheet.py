import sys
from PIL import Image, ImageDraw
d,out,guns,poses=sys.argv[1],sys.argv[2],sys.argv[3].split(';'),sys.argv[4].split(';'); vs=(sys.argv[5] if len(sys.argv)>5 else 'left;right;front;top;full').split(';'); s=int(sys.argv[6]) if len(sys.argv)>6 else 380
rows=[(g,p) for g in guns for p in poses]; W=Image.new('RGB',(s*len(vs),s*len(rows))); D=ImageDraw.Draw(W)
for r,(g,p) in enumerate(rows):
    for c,v in enumerate(vs):
        try: W.paste(Image.open(f'{d}/{g}_{p}_{v}.png').resize((s,s),Image.LANCZOS),(c*s,r*s))
        except FileNotFoundError: pass
        D.text((c*s+6,r*s+6),f'{g} / {p} / {v}',fill=(255,255,0))
W.save(out)
