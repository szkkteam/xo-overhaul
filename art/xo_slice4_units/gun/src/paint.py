"""Bake procedural lacquer, exposed chamfers and luminous inlays on the UV atlas."""
from pathlib import Path
import numpy as np
import shapely
from PIL import Image
from scipy.ndimage import distance_transform_edt
G=Path(__file__).resolve().parents[1]
a=np.load(G/'tmp/surface.npz')
uv,xyz,ids,tones,idx=[a[k] for k in ('uv','xyz','ids','tones','idx')]
P={'bore':(46,47,51),'inner':(51,57,65),'rim':(83,95,107),'edge':(129,147,157),
   'nose':(101,119,132),'gasket':(59,64,70),'steel':(112,126,133),'lip':(115,133,145),
   'seat':(64,75,82),'coil0':(95,114,129),'coil1':(102,120,133),'coil2':(106,125,137),
   'keel':(65,74,85),'flank':(77,88,102),'red':(121,46,46),'ring':(130,46,46),
   'hood':(85,101,114),'collar':(62,69,75),'housing':(79,67,61),'back':(55,51,48),
   'leather':(101,83,72),'brown':(77,65,57),'bronze':(94,77,65),'oxblood':(123,48,46),'lamp':(150,76,45)}
size=1024
polys=shapely.polygons(uv)
ii,jj=shapely.STRtree(polys).query(polys)
sel=ii<jj
areas=shapely.area(shapely.intersection(polys[ii[sel]],polys[jj[sel]]))
assert not (areas>1.e-14).any()
print('UV overlaps',int((areas>1e-14).sum()),'area px',areas.sum()*size**2,flush=True)
face=np.full((size,size),-1,int)
pos=np.zeros((size,size,3))
edge=np.zeros((size,size))
count=0
# Distance to real folded edges only, omitting tessellation diagonals.
adj={}
norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
norm/=np.linalg.norm(norm,axis=1)[:,None]
creases=np.zeros((len(idx),3),bool)
for i,f in enumerate(idx):
    for j in range(3):
        key=tuple(sorted([f[j-2],f[j-1]]))
        if key in adj:
            k,l=adj[key]
            if norm[i]@norm[k]<.945 or ids[i]!=ids[k]: creases[i,j]=creases[k,l]=True
        adj[key]=(i,j)
for i,U in enumerate(uv*size-.5):
    lo=np.maximum(np.ceil(U.min(0)).astype(int),0)
    hi=np.minimum(np.floor(U.max(0)).astype(int),size-1)
    y,x=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
    M=np.vstack((U.T,np.ones(3)))
    w=np.linalg.inv(M)@np.array([x.ravel(),y.ravel(),np.ones(x.size)])
    good=w.min(0)>-1e-7
    y,x=y.ravel()[good],x.ravel()[good]
    w=w[:,good].T
    count+=np.count_nonzero((face[y,x]>=0)&(w.min(1)>1e-5))
    face[y,x]=i
    pos[y,x]=w@xyz[i]*1000
    lengths=np.linalg.norm(np.roll(xyz[i],1,axis=0)-np.roll(xyz[i],-1,axis=0),axis=1)
    area=np.linalg.norm(np.cross(xyz[i,1]-xyz[i,0],xyz[i,2]-xyz[i,0]))
    dist=np.min(np.where(creases[i],w*area*1000/lengths,100),axis=1)
    edge[y,x]=np.maximum(0,1-dist/1.65)
print('atlas coverage', (face>=0).mean(),'overlapping pixels',count,flush=True)
mask=face>=0
f=face[mask]
t=tones[ids[f]]
x,y,z=pos[mask].T
x=abs(x)
base=np.array([P[k] for k in tones],float)[ids[f]]
ao=np.clip(np.load(G/'tmp/ao.npy')[mask],0,1)
rng=np.random.default_rng(413)
grain=rng.normal(0,1.35,len(x))
patina=1.6*np.sin(x*.45+y*.14)+1.4*np.sin(z*.29+x*.16-y*.042)
wear=edge[mask]*(14+8*np.sin(x*.51+y*.32)+rng.normal(2,6,len(x)))
tone=grain+patina*.65+wear*.63+2*norm[f,2]+2*np.cos(y*.060)
# A charcoal saddle follows the leading edge of each coil.
u=abs(x-140)
v=z+311
# Trace the chamfer around each coil using its actual swept section.
shoulder=np.clip((v-3)/5,0,1)*np.clip((43-v)/16,0,1)
for start in (-326,-252,-178):
    d=y-(start+19-17*(v/106+.20*shoulder))
    exposed=(u>15)&(v>-20)
    tone-=np.where(exposed & (d>-13)&(d<0),22,0)
    tone-=np.where(exposed & (abs(d)<2),16,0)
    tone+=np.where(exposed & (d>2)&(d<5),8,0)
spine=(y>-325)&(y<-86)&(v>33)
tone+=np.where(spine & (u>10)&(u<24),12,0)
tone-=np.where(spine & (u>32),6,0)
tone-=np.where(np.isin(t,['seat','gasket']),12,0)
# Split cladding and bevel highlight around the chin saddle.
saddle=(x<73)&(z>-279)&(y<130)
# Tapered lacquer tongue follows the V profile of the chin and the drone's crest.
width=23+.115*(y+64)
outline=x-width
tongue=saddle & (y<92-.45*x)
tone-=np.where(tongue & (abs(outline-3)<3),24,0)
tone+=np.where(tongue & (abs(outline-7.5)<1.9),16,0)
panel=tongue & (outline<0)
base[panel]=[95,46,46]
# Recessed chevrons continue the two rows of panels over the drone's spine.
for station in (-29,9,47):
    cut=y-station+.40*x
    vent=panel & (x>4)&(x<width-5)&(abs(cut)<10)
    base[vent]=[65,45,46]
    tone+=np.where(vent & (cut>5),14,0)
    tone-=np.where(vent & (cut<-6),12,0)
# Shade the root casings as two nested armour leaves over a cooler inner frame.
root=(x>177)&(y>-39)&(y<133)&(abs(v)<50)
contour=y+14-.32*v
for station in (15,58,101):
    cut=contour-station
    tongue=root & (abs(cut)<12)&(abs(v-6)<18)
    base[tongue]=[48,49,53]
    tone+=np.where(tongue & (cut>7),13,0)
    tone-=np.where(tongue & (cut<-7),8,0)
cold=np.isin(t,['edge','nose','steel','lip','coil0','coil1','coil2','rim','flank','hood'])
warm=np.isin(t,['brown','bronze','housing','leather','back'])
base[cold]*=[.89,.86,.84]
base[warm & ~panel]*=[.72,.74,.77]
# Muzzle block has a stepped, wraparound inset.
nose=(y>-397)&(y<-353)
band=np.abs(y+374+.18*v)
base[nose & (band<9)]*=[.59,.62,.65]
tone+=np.where(nose & (abs(band-10)<1.9),9,0)
# Stepped inset around the accelerator aperture.
base[(t=='steel') & (np.hypot(u,v)<44)]*=.60
base[(t=='inner') & (y<-394)]*=.73
base=np.clip(base*(.85+.15*ao[:,None])+tone[:,None],45,210)
em=np.zeros_like(base)
red=t=='red'
strength=np.clip((8.5-u)/4.5,0,1)
em[red,0]=148+strength[red]*94
em[red,1]=6+strength[red]*9
em[red,2]=4
base[red,0]=85+strength[red]*26
em[t=='ring']=(236,13,5)
lamp=t=='lamp'
r=np.sqrt(((x-165)/10)**2+((y+49)/8.5)**2)
base[lamp]=[50,49,47]
base[lamp & (r<1)]=[144,60,45]
em[lamp & (r<.95)]=(245,104,4)
em[lamp & (r<.49)]=(251,150,19)
met=np.zeros((len(x),4))
metal=np.where(np.isin(t,['brown','housing','leather','back','bronze','oxblood']),18,40)
met[:,:3]=metal[:,None]
met[:,3]=np.clip(93+grain+wear*.35+patina*2,64,112)
near=distance_transform_edt(~mask,return_distances=False,return_indices=True)
for name,data in [('basecolor',base),('emission',em),('metallic',met),('ao',ao[:,None]*255)]:
    out=np.zeros((size,size,data.shape[1]),np.uint8)
    out[mask]=np.rint(data).astype(np.uint8)
    out=out[tuple(near)][::-1]
    if name=='emission':
        # Keep unused space black beyond the island bleed.
        out[distance_transform_edt(~mask)[::-1]>5]=0
    if name=='ao': out=np.repeat(out,3,axis=2)
    Image.fromarray(out).save(G/'textures'/('twin_gun_v1_'+name+'.png'))
