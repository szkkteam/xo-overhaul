import sys; from PIL import Image,ImageDraw,ImageFont; S=sys.argv[1]; f=ImageFont.truetype('arialbd.ttf',19); W=Image.new('RGB',(1408,3000),(24,24,28)); d=ImageDraw.Draw(W); y=0
def row(t,a,b,box,size,k=1):
    global y; d.text((8,y+5),t+'     before | after',font=f,fill=(255,210,90)); y+=30
    for j,v in enumerate((a,b)): W.paste(Image.open(f'{S}/fx/{v}_day.png').convert('RGB').point(lambda p:int(p*k)).crop(box).resize(size,Image.LANCZOS),(j*706,y))
    y+=size[1]+4
B=(225,170,665,390); T='left: standing, top: Sebillian, middle: soldier, right: a man on a layer the projector cannot see'
row('Bare ground, normal zoom ('+T+')','bo7.5/bodybare_ours','bn7.5/bodybare_ours',B,(702,351)); row('Cabbage field, normal zoom','bo7.5/bodycrop_ours','bn7.5/bodycrop_ours',B,(702,351))
row('Alien lance in the field, normal zoom','bo7.5/bodycrop_theirs','bn7.5/bodycrop_theirs',B,(702,351))
row('Bare ground, widest zoom','bo11/bodybare_ours','bn11/bodybare_ours',(275,185,626,360),(702,350)); row('Cabbage field, widest zoom','bo11/bodycrop_ours','bn11/bodycrop_ours',(275,185,626,360),(702,350))
for g,t in (('ours_grass','grass'),('ours_asphalt','asphalt'),('crop_ours','cabbages')): row('Fog of war, '+t,f'fo/{g}',f'fn/{g}',(100,150,802,390),(702,240),.37)
W.crop((0,0,1408,y)).save('C:/workspace/xenonauts-mods/art/xo_slice8_fx/renders/bodies_before_after.png')
