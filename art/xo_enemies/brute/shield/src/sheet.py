"""renders/shieldbearer.png: old and new shield, front / front-left / game camera, plus the damaged state. Needs tmp/shots (Check.cs)."""
import os
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__))+'/../'; F=ImageFont.truetype('arial.ttf',18); FB=ImageFont.truetype('arialbd.ttf',22); S=300
P=[('idle','idle'),('aim','aim'),('shoot','shoot'),('run','run'),('cover','low cover'),('coveraim','cover aim'),('hit','hit')]
R=[('old','front','OLD\nfront'),('new','front','NEW\nfront'),('old','left','OLD\nfront left'),('new','left','NEW\nfront left'),('old','game','OLD\ngame camera'),('new','game','NEW\ngame camera')]
W=140+S*len(P); D=[('idle','left'),('idle','game'),('aim','left'),('aim','game'),('cover','front'),('cover','left'),('cover','game')]
im=Image.new('RGB',(W,70+S*(len(R)+1)+30),(24,26,30)); d=ImageDraw.Draw(im); d.text((10,8),'Shield-bearer: Brute with plasma pistol. Old = human combat shield, new = xo_brute_shield. Vanilla shield clips, preview render, not the game',font=FB,fill='white')
cell=lambda n:Image.open(H+f'tmp/shots/{n}.png').crop((90,50,670,630)).resize((S-4,S-4),Image.LANCZOS)
for i,(p,l) in enumerate(P): d.text((146+i*S,42),l,font=F,fill=(255,210,120))
for j,(o,v,l) in enumerate(R):
    for k,t in enumerate(l.split('\n')): d.text((8,80+j*S+k*22),t,font=F,fill=(120,220,255) if o=='new' else (255,170,120))
    for i,(p,_) in enumerate(P): im.paste(cell(f'{o}_{p}_{v}'),(140+i*S,70+j*S))
y=70+S*len(R)+30
for k,t in enumerate(('NEW\ndamaged\n(first lost\nhit point)').split('\n')): d.text((8,y+10+k*22),t,font=F,fill=(120,220,255))
for i,(p,v) in enumerate(D): im.paste(cell(f'dmg_{p}_{v}'),(140+i*S,y)); d.text((146+i*S,y-24),dict(P)[p]+', '+dict(front='front',left='front left',game='game camera')[v],font=F,fill=(255,210,120))
im.save(H+'../renders/shieldbearer.png'); print(im.size)
