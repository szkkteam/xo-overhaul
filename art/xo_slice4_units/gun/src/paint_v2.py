"""Bake procedural lacquer, exposed chamfers and luminous inlays on the UV atlas."""
from pathlib import Path
import numpy as np
import shapely
from PIL import Image
from scipy.ndimage import distance_transform_edt
G=Path(__file__).resolve().parents[1]
a=np.load(G/'tmp/v2_surface.npz')
uv,xyz,ids,tones,idx=[a[k] for k in ('uv','xyz','ids','tones','idx')]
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
            if norm[i]@norm[k]<.72: creases[i,j]=creases[k,l]=True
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
# Work in continuous object-space millimetres. Neither UV seams nor polygon
# indices determine the paint on a shell. Match highlights across the keel.
u,v=abs(x-140),z+311
ao=np.clip(np.load(G/'tmp/v2_ao.npy')[mask],0,1)
P={'bore':(45,46,49),'inner':(46,50,54),'rim':(57,66,72),'edge':(76,88,96),
   'nose':(66,78,87),'gasket':(46,49,53),'steel':(81,93,101),'lip':(69,82,91),
   'seat':(49,56,62),'coil0':(68,81,91),'coil1':(68,81,91),'coil2':(68,81,91),
   'red':(61,9,4),'ring':(66,9,4),'hood':(60,70,78),'collar':(52,59,65),
   'housing':(52,39,31),'back':(45,35,30),'leather':(54,41,33),'brown':(51,38,30),
   'bronze':(60,45,34),'oxblood':(79,24,21),'lamp':(47,45,45)}
base=np.array([P[k] for k in tones],float)[ids[f]]
def smooth(q):
    q=np.clip(q,0,1)
    return q*q*(3-2*q)
def line(d,r=1.6):
    return smooth((r+.75-np.abs(d))/1.5)
def blend(c,w):
    base[:]+=w[:,None]*(np.asarray(c)-base)
rng=np.random.default_rng(413)
grain=rng.normal(0,.84,len(x))
patina=1.1*np.sin(x*.29+y*.097)+1.2*np.sin(z*.18+x*.12-y*.044)
# Narrow scuffed chamfers, with breaks along the edge rather than face noise.
wear=edge[mask]*(9+5*np.sin(x*.47+y*.29)+rng.normal(2,3,len(x)))
tone=grain+.65*patina+wear
shell=np.isin(t,['edge','nose','steel','lip','coil0','coil1','coil2','rim','hood'])
# A satin roll on the sides and a subdued dorsal plane under the battle key.
tone+=shell*(5*np.exp(-((v-12)/23)**2)-7*smooth((v-24)/31)-10*smooth((-v-7)/37))
# Each coil has a swept engraved seam with a small polished trailing lip.
# The sweep is interpolated at the same section stations as the geometry.
sweep=np.interp(v,[-50,-38,-18,6,26,44,54,56],[-50,-38,-18,27.2,47.2,44,54,56])/106
coils=(y>-336)&(y<-99)&shell
for start in (-326,-252,-178):
    d=y-(start+23-18*sweep)
    tone+=coils*(-17*line(d,1.65)+8*line(d-3.1,1.05)+4*np.exp(-((d-11)/13)**2)
                  -8*smooth((d-18)/20)*smooth((47-d)/9))
# Fluting follows the whole upper rail, terminating under the chin ferrule.
rail=shell*(y<-85)*(y>-334)*smooth((v-24)/16)
tone+=rail*(12*line(u-13.4,1.8)-8*line(u-19,1.15))
# Flush, swept access seam on the muzzle cap and a stepped aperture bezel.
nose=t=='nose'
d=y+367+.18*v
tone+=nose*(-20*line(d,2)+9*line(d+3.1,1.2)-5*smooth(d/4))
r=np.hypot(u,v)
tone+=(t=='steel')*(-23*smooth((43.5-r)/3)+10*line(r-45,1.1))
tone+=(t=='rim')*(y<-390)*5
# A dark warm mounting saddle. The oxide-red tongue wraps over its front
# edge, with paired insets following the drone's dorsal panel spacing.
warm=np.isin(t,['housing','brown','bronze','leather','back','oxblood'])
saddle=(x<73)&warm&(y<134)
width=22+.093*(y+65)
d=x-width
tail=96-.40*x-y
tongue=saddle*smooth(tail/3)
blend([73,24,21],tongue*smooth(-d/1.6))
tone+=tongue*(-13*line(d-1.6,2.1)+7*line(d-5,1.2))
for station in (-29,9,47):
    cut=y-station+.40*x
    vent=tongue*smooth((x-3)/2)*smooth((-d-4)/2)*line(cut,8)
    blend([46,24,22],vent)
    tone+=vent*line(cut-6,1.5)*10
# One continuous, tapered side inlay and three recessed cooling cuts.
side=(t=='housing')*(x>173)
dy=y-.33*v
inset=side*smooth((dy+26)/9)*smooth((122-dy)/14)*smooth((24-abs(v-3)+.043*dy)/3)
blend([46,48,51],inset)
tone+=inset*(5*line(v-23-.043*dy,1.7)-3)
for station in (2,42,82):
    cut=dy-station
    vent=inset*line(cut,6)*smooth((16-abs(v-4))/3)
    blend([29,30,33],vent)
    tone+=vent*line(cut-4,1.3)*8
tone+=warm*(2.5*np.cos((y+.24*v)*.045)-4*smooth((-v-4)/34))
base=base*(.87+.13*ao[:,None])+tone[:,None]
base=np.clip(base,np.where(warm,23,45)[:,None],145)
em=np.zeros_like(base)
# Dark insulating shoulders, a vermilion filament, and no white centre.
red=t=='red'
core=smooth((7.8-u)/5.3)*smooth((y+322)/9)*smooth((-y-87)/10)
base[red]=[48,7,3]+core[red,None]*[32,3,0]
em[red]=[33,1,0]+core[red,None]*[205,11,2]
ring=t=='ring'
hot=smooth((3.35-abs(r-30.8))/2.15)
base[ring]=[62,8,3]
em[ring]=[72,2,0]+hot[ring,None]*[163,12,2]
lamp=t=='lamp'
r=np.hypot((x-165)/10,(y+49)/8.5)
base[lamp]=[46,46,46]
lit=lamp&(r<.96)
base[lit]=[109,42,9]
em[lit]=[210,61,1]+smooth((.95-r[lit])/ .65)[:,None]*[36,64,5]
met=np.zeros((len(x),4))
met[:,:3]=np.where(warm,15,37)[:,None]
met[:,3]=np.clip(np.where(warm,76,88)+grain+wear*.46+patina*2,64,112)
print('shell median RGB',np.median(base[shell],axis=0),'warm median RGB',np.median(base[warm],axis=0))
near=distance_transform_edt(~mask,return_distances=False,return_indices=True)
for name,data in [('basecolor',base),('emission',em),('metallic',met),('ao',ao[:,None]*255)]:
    out=np.zeros((size,size,data.shape[1]),np.uint8)
    out[mask]=np.rint(data).astype(np.uint8)
    out=out[tuple(near)][::-1]
    if name=='emission':
        # Keep unused space black beyond the island bleed.
        out[distance_transform_edt(~mask)[::-1]>5]=0
    if name=='ao': out=np.repeat(out,3,axis=2)
    Image.fromarray(out).save(G/'textures'/('twin_gun_v2_'+name+'.png'))
