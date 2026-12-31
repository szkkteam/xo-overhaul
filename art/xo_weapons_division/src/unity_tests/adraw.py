"""Side view (X from left) and top view of the alien bodies near the gun: only triangles within |x|<0.07, with a 5 cm grid."""
import sys,glob,os,numpy as np
from PIL import Image,ImageDraw
d,out=sys.argv[1],sys.argv[2]; F=sorted(glob.glob(d+'/*'+sys.argv[3]+'*.tri')); sc=560; W=Image.new('RGB',(2*640,380*((len(F)+1)//2)),(30,30,34)); D=ImageDraw.Draw(W)
for n,f in enumerate(F):
    T=np.loadtxt(f).reshape(-1,3,3); ox,oy=(n%2)*640,(n//2)*380; P=lambda y,z:(ox+(y+.75)*500,oy+(.42-z)*560)
    T=T[np.abs(T[:,:,0]).min(1)<.06]; T=T[np.argsort(-np.abs(T.mean(1)[:,0]))]
    for t in T:
        x=t.mean(0)[0]; c=int(230-abs(x)*2200); c=max(60,c); D.polygon([P(v[1],v[2]) for v in t],fill=(c,c//2,60) if x>0 else (60,c//2,c))
    for y in np.arange(-.7,.45,.1): D.line([P(y,-.25),P(y,.42)],fill=(90,90,90)); D.text(P(y,-.2),f'{y:.1f}',fill=(255,255,255))
    for z in np.arange(-.2,.41,.1): D.line([P(-.75,z),P(.5,z)],fill=(90,90,90)); D.text(P(-.74,z+.03),f'{z:.1f}',fill=(255,255,255))
    D.text((ox+5,oy+5),os.path.basename(f),fill=(255,255,0))
W.save(out)
