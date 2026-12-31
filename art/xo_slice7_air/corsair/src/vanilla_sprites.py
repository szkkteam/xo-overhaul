"""Draw vanilla's air combat sprites (vector meshes with vertex colours) as PNG, for size comparison only.
Output: ../tmp/vanilla/spr_<name>.png at PX pixels per sprite unit, plus spr_info.json. Never ship them."""
import UnityPy, json, os, struct
from PIL import Image, ImageDraw
B='C:/Steam/steamapps/common/Xenonauts2/Assets/Assets/xenonauts/assetbundle/windows/'
H=os.path.dirname(os.path.abspath(__file__)); OUT=H+'/../tmp/vanilla/'; os.makedirs(OUT,exist_ok=True)
PX=800; SS=2
env=UnityPy.load(B+'generated_texture_strategy_1'); info={}
for k,v in env.container.items():
    k=k.lower()
    if '/aircombat/actor/' not in k or not k.endswith('.svg'): continue
    o=v.deref() if hasattr(v,'deref') else v
    if o.type.name!='Sprite': continue
    n=os.path.basename(k)[:-4]; t=o.read_typetree(); rd=t['m_RD']; vd=rd['m_VertexData']; N=vd['m_VertexCount']
    raw=bytes(vd['m_DataSize']) if not isinstance(vd['m_DataSize'],bytes) else vd['m_DataSize']
    s1=(N*12+15)//16*16
    pos=[struct.unpack_from('<3f',raw,i*12) for i in range(N)]; col=[struct.unpack_from('<4B',raw,s1+i*12) for i in range(N)]
    ib=bytes(rd['m_IndexBuffer']); idx=struct.unpack('<%dH'%(len(ib)//2),ib)
    xs=[p[0] for p in pos]; ys=[p[1] for p in pos]; bb=(min(xs),min(ys),max(xs),max(ys)); info[n]=bb
    m=0.02; W=int((bb[2]-bb[0]+2*m)*PX); HH=int((bb[3]-bb[1]+2*m)*PX)
    im=Image.new('RGBA',(W*SS,HH*SS),(0,0,0,0)); 
    f=lambda p:((p[0]-bb[0]+m)*PX*SS,(bb[3]+m-p[1])*PX*SS)
    for i in range(0,len(idx),3):
        a,b,c=idx[i:i+3]; cc=[sum(col[j][q] for j in(a,b,c))//3 for q in range(4)]
        if cc[3]<8: continue
        d=ImageDraw.Draw(im) if cc[3]>250 else None
        if d: d.polygon([f(pos[a]),f(pos[b]),f(pos[c])],fill=tuple(cc))
    im.resize((W,HH),Image.LANCZOS).save(OUT+'spr_%s.png'%n); print(n,[round(x,3) for x in bb])
json.dump(info,open(OUT+'spr_info.json','w'))
