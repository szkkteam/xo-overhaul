"""The two button pictures of the machines: python icons.py <mod folder> [<mod folder>]"""
from PIL import Image, ImageDraw
S=4; W,H=160,130
def hull(d,c,x=0):
    P=lambda pts:[(int((a+x)*S),int(b*S)) for a,b in pts]
    d.polygon(P([(62,56),(128,56),(150,70),(150,92),(142,100),(58,100),(54,94),(54,66)]),fill=c)      # hull
    d.polygon(P([(84,40),(112,40),(118,54),(78,54)]),fill=c)                                          # turret
    d.rectangle([int((112+x)*S),44*S,int((148+x)*S),49*S],fill=c)                                    # barrel
    for cx in (72,100,128):
        for r,f in ((14,(0,0,0,0)),(11,c),(4,(0,0,0,0))):
            d.ellipse([int((cx+x-r)*S),(102-r)*S,int((cx+x+r)*S),(102+r)*S],fill=f)
def make(name,out):
    im=Image.new('RGBA',(W*S,H*S),(0,0,0,0)); d=ImageDraw.Draw(im)
    hull(d,(205,210,205,255))
    g=(122,214,40,255); o=(240,160,40,255); c=o if out else g
    a=[(8,70),(8,84),(34,84),(34,96),(58,77),(34,58),(34,70)]
    if out: a=[(66-x,y) for x,y in a]
    e=[(x*S,y*S) for x,y in a]
    d.line(e+[e[0],e[1]],fill=(0,0,0,0),width=9*S,joint='curve')
    d.polygon(e,fill=c)
    im=im.resize((W,H),Image.LANCZOS); im.save(name)
import os, sys
for m in sys.argv[1:]:   # mod folders
    p=f'{m}/texture/groundcombat/ui/xo_machines'; os.makedirs(p,exist_ok=True)
    make(p+'/get_in.png',False); make(p+'/get_out.png',True)
