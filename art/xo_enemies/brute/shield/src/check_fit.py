"""Does the Brute (or his pistol) pass through the shield? Measured on every clip of animations^sebillian_brute^1h^pistol^shield.
  blender --background --factory-startup --python src/check_fit.py -- <model.fbx> [<object regex, default ^shield_undamaged>]
Counts body vertices at or in front of the shield's back surface inside its outline (= inside the plate or poking through it),
per clip, for the two Brute bodies. Objects named grip* are checked only against the body away from the left hand.
Coordinates: Blender (x,y,z) = plate (-x,-z,y). Needs tmp/fit (written by src/unity/Fit.cs)."""
import sys,os,re; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fitlib import *
G=.01; X0,Y0,NX,NY=-.7,-1.0,140,180
def raster(tris,front=False):
    B=np.full((NY,NX),9. if not front else -9.)
    for t in tris:
        n=max(2,int(max(np.ptp(t[:,0]),np.ptp(t[:,1]))/G*2)+2); a=np.linspace(0,1,n); u,v=np.meshgrid(a,a); k=u+v<=1.0001; u,v=u[k],v[k]
        p=t[0]+u[:,None]*(t[1]-t[0])+v[:,None]*(t[2]-t[0]); ix=((p[:,0]-X0)/G).astype(int); iy=((p[:,1]-Y0)/G).astype(int)
        (np.maximum if front else np.minimum).at(B,(iy.clip(0,NY-1),ix.clip(0,NX-1)),p[:,2])
    return B
KEY=lambda n:not re.match(r'death|t:(vaultOver|jumpDown|climb|idleToX|leftFootToX|rightFootToX|xTo)',n)
def report(plate,grip=None,bodies=('large_light','large_powerarmor_helmet'),quiet=False):
    B=raster(plate); F=raster(plate,True); GB=raster(grip) if grip is not None and len(grip) else None; GF=raster(grip,True) if GB is not None else None
    gun=np.array([l.split() for l in open(H+'tmp/fit/pistol.txt').read().splitlines()],float); palm=to_plate(np.zeros(3)); tot=0; where=[]
    V=plate.reshape(-1,3); out=[]
    for b in bodies:
        f=Fit(b); res={}
        for i,fr in enumerate(f.fr):
            q=to_plate(f.verts(i)); g=to_plate(gun@fr[5][:3,:3].T+fr[5][:3,3])
            def bad(p,B,F=None,far=0):
                ix=((p[:,0]-X0)/G).astype(int); iy=((p[:,1]-Y0)/G).astype(int); ok=(ix>=0)&(iy>=0)&(ix<NX)&(iy<NY); m=np.zeros(len(p),bool)
                z=B[iy[ok],ix[ok]]; mm=(p[ok,2]>z)&(z<9); 
                if F is not None: mm&=p[ok,2]<F[iy[ok],ix[ok]]
                m[ok]=mm
                if far: m&=np.linalg.norm(p-palm,axis=1)>far
                return m
            m=bad(q,B); n=m.sum()
            ix=((q[:,0]-X0)/G).astype(int).clip(0,NX-1); iy=((q[:,1]-Y0)/G).astype(int).clip(0,NY-1); zb=B[iy,ix]; cov=zb<9; tc=f.t[cov[f.t].all(1)]; sd=(q[:,2]>zb)[tc]; cr=int((sd.any(1)&~sd.all(1)).sum())
            gn=bad(g,B).sum(); gr=bad(q,GB,GF,.17).sum() if GB is not None else 0
            h=(to_root(V)@fr[4][1,:3]+fr[4][1,3]).min(); r=res.setdefault(fr[0],[0,0,0,0,9.,0,0]); r[0]=max(r[0],n); r[1]+=n>0; r[2]=max(r[2],gn); r[3]=max(r[3],gr); r[4]=min(r[4],h); r[5]=max(r[5],cr); r[6]+=cr>0
            if n and KEY(fr[0]): where.append(q[m])
        if not quiet: print(f'[fit] {b}: clip | worst body verts through plate (of {f.fr[0][3]}), frames hit | pistol verts | arm verts in grip | lowest point (m over ground) | worst body triangles really crossing the plate, frames')
        for n,r in res.items():
            if not quiet: print(f'[fit]   {"key " if KEY(n) else "     "}{n:26}{r[0]:5}{r[1]:4} |{r[2]:5} |{r[3]:4} | {r[4]:.2f} | {r[5]:4}{r[6]:4}')
        k=sum(r[0] for n,r in res.items() if KEY(n)); out.append((b,k,sum(r[2] for n,r in res.items() if KEY(n)),sum(r[3] for n,r in res.items() if KEY(n)))); print('[fit] TOTAL key poses',out[-1])
    if where:
        w=np.concatenate(where); print('[fit] through at plate x',w[:,0].min().round(3),w[:,0].max().round(3),'y',w[:,1].min().round(3),w[:,1].max().round(3))
        z=[]; 
        for p in w:
            z.append(p[2]-B[int((p[1]-Y0)/G),int((p[0]-X0)/G)])
        print('[fit] deepest',round(max(z),3),'m at plate',w[int(np.argmax(z))].round(3))
    return out
if __name__=='__main__' and 'bpy' in sys.modules or 'blender' in sys.executable.lower():
    import bpy
    a=sys.argv[sys.argv.index('--')+1:]; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); bpy.ops.import_scene.fbx(filepath=os.path.abspath(a[0])); rx=a[1] if len(a)>1 else '^shield_undamaged'
    def tris(pat):
        T=[]
        for o in bpy.data.objects:
            if o.type!='MESH' or not re.search(pat,o.name): continue
            me=o.data; me.calc_loop_triangles(); v=np.array([o.matrix_world@x.co for x in me.vertices]); T.append(v[np.array([t.vertices for t in me.loop_triangles])])
            print('[fit] object',o.name,len(me.loop_triangles),'tris')
        if not T: return np.zeros((0,3,3))
        t=np.concatenate(T); return np.stack([-t[...,0],t[...,2],-t[...,1]],-1)
    report(tris(rx),tris('^grip'))
