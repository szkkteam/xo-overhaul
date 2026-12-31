"""Print atlas checks and combine same-camera render passes without rescaling native views."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
G=Path(__file__).resolve().parents[1]
n=int(sys.argv[1])
for kind in ['basecolor','emission','metallic','ao']:
    tex=Image.open(G/'textures'/('twin_gun_v1_'+kind+'.png'))
    assert tex.size==(1024,1024)
    a=np.asarray(tex)
    print(kind, tex.getextrema())
    if kind=='metallic': assert a.shape[2]==4 and a[:,:,:3].max()<=51 and a[:,:,3].max()<=114
    if kind=='basecolor': assert a.min()>=45
    if kind=='emission': assert np.any(a[:,:,0]>200) and a[:,:,1].max()<180 and a[:,:,2].max()<40
    if kind=='ao': assert a.min()<130 and a.max()>235
W,H=1440,585
out=Image.new('RGB',(W,2*H),'#121922')
d=ImageDraw.Draw(out)
font=ImageFont.truetype('arialbd.ttf',21)
for row,i in enumerate((1,n)):
    y=row*H
    def read(label):
        return Image.open(G/'tmp'/('pass'+str(i))/('gunreview_'+label+'.png')).convert('RGB')
    d.text((18,y+12),('FIRST FIT','FINAL')[row]+'     /     PASS '+str(i),font=font,fill='#ecf2fa')
    d.text((1145,y+12),'BATTLE CAMERA    /    48?',font=font,fill='#ff9165')
    d.text((1145,y+351),'60 PX / M',font=font,fill='#ff9165')
    out.paste(read('hero').resize((672,522),Image.Resampling.LANCZOS),(14,y+50))
    out.paste(read('top').resize((429,522),Image.Resampling.LANCZOS),(697,y+50))
    out.paste(read('pose1').resize((290,290),Image.Resampling.LANCZOS),(1136,y+50))
    for j in range(3): out.paste(read('size'+str(j)),(1125+105*j,y+385))
out.save(G/'renders/twin_gun_v1_before_after.png')
