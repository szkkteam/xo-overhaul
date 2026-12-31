"""before_after.py <scratch> : live pictures (after = v4 laid over the live plate) and Unity renders of both bundles, normal and widest zoom"""
import sys; S=sys.argv[1]; sys.path.insert(0,S); sys.argv=[0,S]; from cand import scene; from PIL import Image,ImageDraw,ImageFont
f=ImageFont.truetype('arialbd.ttf',18); D='tools/harness/shots/xo_slice8/s8_1_impact/'; CW,L=460,0
W=Image.new('RGB',(4*CW+12,2420),(24,24,28)); d=ImageDraw.Draw(W); y=0
def head(t):
    global y; d.text((8,y+6),t,font=f,fill=(255,210,90)); y+=32
head('LIVE PICTURE   normal zoom: before | after            widest zoom: before | after   (after = new mark laid over the live ground)')
bx=(500,330,960,610); T=S+'/c4'
for i,im in enumerate((Image.open(D+'artillery_zone.png').convert('RGB').crop(bx),scene(7.5,T).crop(bx),Image.open(D+'artillery_zone_wide.png').convert('RGB').crop(bx),scene(11,T).crop(bx))): W.paste(im,(i*(CW+4),y))
y+=284
for side,t in (('ours','OURS'),('theirs','THEIRS')):
    head(f'{t}, Unity with the built bundles   normal zoom: before | after            widest zoom: before | after')
    for g in ('grass','sand','asphalt','snow'):
        for i,(v,z) in enumerate((('old','7.5'),('new','7.5'),('old','11'),('new','11'))):
            im=Image.open(f'{S}/fx/{v}{z}/{side}_{g}_day.png').convert('RGB'); cx,cy=450,275; W.paste(im.crop((cx-230,cy-128,cx+230,cy+128)),(i*(CW+4),y))
        y+=260
W=W.crop((0,0,W.width,y)); W.save('art/xo_slice8_fx/renders/zone_before_after.png'); print(W.size)
