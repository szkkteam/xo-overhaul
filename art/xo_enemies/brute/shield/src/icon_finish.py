"""python src/icon_finish.py <raw.png> <icon.png>: 560x224, upright, top part only (vanilla shield_combat.png framing), dark outline + soft halo; writes <icon>_mask.png too."""
import sys
from PIL import Image,ImageFilter,ImageEnhance
raw=Image.open(sys.argv[1]).convert('RGBA'); raw=raw.crop(raw.getbbox()); W=300; k=raw.resize((W,round(raw.height*W/raw.width)),Image.LANCZOS); k=ImageEnhance.Contrast(k).enhance(1.08)
full=Image.new('RGBA',(560,k.height+60)); full.paste(k,((560-W)//2,12)); a=full.split()[3]
halo=a.filter(ImageFilter.GaussianBlur(9)).point(lambda v:int(v*.28)); edge=a.filter(ImageFilter.MaxFilter(3)); o=Image.new('RGBA',full.size,(0,0,0,0)); o.putalpha(halo); e=Image.new('RGBA',full.size,(8,9,12,255)); e.putalpha(edge); o=Image.alpha_composite(Image.alpha_composite(o,e),full).crop((0,0,560,224)); o.save(sys.argv[2])
# mask: 48x24 like vanilla, 36 px wide, cells cut out so that it reads as this shield
r,g,b,al=full.split(); import numpy as np
R_,B_,A_=(np.asarray(x).astype(int) for x in (r,b,al)); m=((A_>100)&~((B_>120)&(B_-R_>60)))*255; m=Image.fromarray(m.astype('uint8')).filter(ImageFilter.MedianFilter(7))
c=m.crop(((560-W)//2,12,(560+W)//2,12+200)).resize((36,24),Image.LANCZOS); q=Image.new('RGBA',(48,24),(255,255,255,0)); al=Image.new('L',(48,24)); al.paste(c,(6,0)); q.putalpha(al); q.save(sys.argv[2][:-4]+'_mask.png'); print(o.size,q.size)
