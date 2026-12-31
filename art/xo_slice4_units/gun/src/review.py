"""Run with system Python after Blender. Reads exported FBX via the project's pose renderer."""
from pathlib import Path
import sys,os,math
from PIL import Image,ImageDraw,ImageFont
G=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(G.parent/'src'))
os.environ['TEMP']=os.environ['TMP']=str(G/'tmp')
import shots
n=sys.argv[1]
T=G/'tmp'/('pass'+n)
T.mkdir(exist_ok=True)
name='twin_gun_v1'
gun={'path':str(G/'models'/(name+'.fbx')),'stem':str(G/'textures'/name)}
jobs=[]
def add(label,yaw,pitch,h,w,scale,body=False,pose='idle1'):
    figs,fb=shots.drone(pose,shots.look('gundrone')) if body else ([],[gun])
    jobs.append(dict(name='gunreview_'+label,figures=figs,fbx=fb,yaw=yaw,pitch=pitch,
                     scale=scale,target=[0,.66,.17] if body else [0,-.309,.127],
                     res=[w,h],samples=24,bg=[.043,.052,.066],light=.84))
add('front',0,0,320,700,.225)
add('side',90,0,320,840,.235)
add('top',0,89.999,730,600,.625)
add('hero',37,28,730,940,.54)
add('battle',0,48,620,600,1.65,True)
for i,(pose,yaw) in enumerate([('idle1',0),('shoot',30),('tleftFootRun',-35)]):
    add('size'+str(i),yaw,48,102,105,1.70,True,pose)
    add('pose'+str(i),yaw,48,360,360,1.70,True,pose)
add('mounted_side',90,3,640,900,1.56,True)
add('mounted_oblique',-32,48,640,680,1.68,True)
shots.run(jobs,T)
def get(k): return Image.open(T/('gunreview_'+k+'.png')).convert('RGB')
out=Image.new('RGB',(1588,1844),'#111820')
d=ImageDraw.Draw(out)
def title(x,y,s,size=21,c='#d7e5ef'):
    d.text((x,y),s,font=ImageFont.truetype('arialbd.ttf',size),fill=c)
title(20,15,'GUNDRONE    /    TWIN MASS DRIVER',30)
title(1120,23,'CHIN MOUNT     •     48° BATTLE CAMERA',18,'#ff815e')
def panel(k,x,y,label):
    out.paste(get(k),(x,y))
    title(x+12,y+10,label,17)
panel('hero',16,68,'01    /    THREE-QUARTER')
panel('top',972,68,'02    /    DORSAL')
panel('front',16,814,'03    /    MUZZLES')
panel('side',732,814,'04    /    PROFILE')
panel('battle',16,1150,'05    /    MOUNTED')
for i,p in enumerate(('IDLE','FIRING','RUNNING')):
    x=628+i*316
    out.paste(get('pose'+str(i)).resize((310,310),Image.Resampling.LANCZOS),(x,1215))
    title(x+10,1544,p,18)
    out.paste(get('size'+str(i)),(x+90,1625))
title(640,1167,'POSE CHECK     /     48°',21)
title(640,1587,'NATIVE SCALE      •      60 PX / M',17,'#ff815e')
title(20,1796,'X O     /     0 4                                         MAGNETIC ACCELERATOR                                      EYE-RELATIVE ORIGIN     •     METRES',18,'#91a7bc')
out.save(T/'views.png')
out.save(G/'renders'/(name+'_views.png'))
out.resize((1010,1173),Image.Resampling.LANCZOS).save(T/'preview.png')

wide=Image.new('RGB',(1596,640),'#111820')
wide.paste(get('mounted_side'),(0,0))
wide.paste(get('mounted_oblique'),(916,0))
wide.save(G/'renders/twin_gun_v1_fit.png')
