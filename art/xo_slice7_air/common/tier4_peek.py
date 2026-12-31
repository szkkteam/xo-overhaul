from PIL import Image
from pathlib import Path
H = Path(__file__).resolve().parent; O = H.parent / 'tier4/out'
s=Image.new('RGB',(1900,1500),(60,64,68))
def put(f,x,y,k,cr=None):
    im=Image.open(O/f).convert('RGBA'); im=im.crop(cr) if cr else im; im=im.resize((int(im.width*k),int(im.height*k)),3); s.paste(im,(x,y),im)
for i,n in enumerate(('cannon','missile','torpedo')): put(n+'_tier4^default^default.png',0,i*245,2.3)
put('xo_missile_tier4.png',930,0,1.6); put('xo_torpedo_tier4.png',1410,0,1.6)
put('xo_vehicle_cannon_mag^weapon.png',930,430,.95,(180,550,1080,1080)); put('xo_vehicle_cannon_rail^weapon.png',930,960,.95,(180,550,1080,1080)); put('xo_vehicle_cannon_rail_xo_siege^weapon.png',0,800,1,(180,550,1080,1080))
s.save(H/'tmp/a.png')
