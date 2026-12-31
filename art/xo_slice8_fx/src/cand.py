import sys,os,re; sys.path.insert(0,'art/xo_slice8_fx/src'); from live import *; from PIL import ImageDraw
S=sys.argv[1]; D='tools/harness/shots/xo_slice8/s8_1_impact/'; src=open('art/xo_slice8_fx/src/tex_v3.py',encoding='utf-8').read()
C={'A':dict(rim=(.205,.42,.955),ink=(.115,.325,.912),al=.86,ra=.62,col=(255,192,58)),'B':dict(rim=(.245,.47,.965),ink=(.145,.37,.915),al=.92,ra=.72,col=(255,200,70)),'C':dict(rim=(.27,.62,.965),ink=(.135,.51,.898),al=.80,ra=.62,col=(255,196,64))}
for n,c in C.items():
    s=re.sub(r"def zone\(al, rim\):.*?\n\n\nsave|def zone\(al, rim\):.*?\n\nsave",f"def zone(al, rim):\n    return [(corners{c['rim']}, DK, rim), (corners{c['ink']}, {c['col']}, al)]\n\nsave",src,count=1,flags=re.S)
    s=s.replace("zone(.61, .44)",f"zone({c['al']}, {c['ra']})").replace("zone(.78, .56)",f"zone({c['al']}, {c['ra']})"); assert s!=src
    os.makedirs(f'{S}/c{n}',exist_ok=True); open(f'{S}/c{n}.py','w',encoding='utf-8').write(s); assert os.system(f'python {S}/c{n}.py {S}/c{n}')==0
mk=Image.open(D+'artillery_mark.png').convert('RGB'); k=7.5/11; sm=mk.resize((round(1600*k),round(900*k)),Image.LANCZOS); wm=Image.new('RGB',(1600,900)); wm.paste(sm,((1600-sm.width)//2,(900-sm.height)//2))
rings=[(-2,-1),(0,0),(1,1),(1,2)]; tiles=[(i-1,j-1) for i,j in disc(4) if j>=0]
def scene(z,t): return comp(comp(mk if z<8 else wm,t+'/xo_strike_zone.png',tiles,(800,449),z,.97),t+'/xo_strike_ring.png',rings,(800,449),z,.97)
if __name__=='__main__':
    R=[]
    for f,z,box in (('artillery_zone.png',7.5,(520,330,960,590)),('artillery_zone_wide.png',11,(610,370,910,547))):
        R.append([Image.open(D+f).convert('RGB').crop(box)]+[scene(z,f'{S}/{n}').crop(box) for n in ('cA','cB','cC')])
    W=Image.new('RGB',(1760,1040)); 
    for r,row in enumerate(R):
        for i,im in enumerate(row): W.paste(im,(i%2*880+(0 if r==0 else 0),0)) if 0 else None
    for i,im in enumerate(R[0]): W.paste(im,((i%4)*440,0))
    for i,im in enumerate(R[1]): W.paste(im,((i%4)*440,270)); 
    for i,im in enumerate(R[1]): W.paste(im.resize((im.width*2,im.height*2),Image.NEAREST).crop((60,0,500,354)),((i%4)*440,460))
    W.crop((0,0,1760,820)).save(S+'/cand.png')
