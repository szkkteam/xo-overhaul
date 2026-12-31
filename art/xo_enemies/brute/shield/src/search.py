import sys; from fitlib import *
SKIP=('death','t:vaultOver','t:jumpDown','t:climbUp','t:climbUpLadder','t:idleToX','t:leftFootToX','t:rightFootToX','t:xTo')
def cloud(b,key=True):
    f=Fit(b); P=[]
    for i,fr in enumerate(f.fr):
        if any(fr[0].startswith(k) for k in SKIP)==key: continue
        P.append(np.unique((to_plate(f.verts(i))/.01).round().astype(np.int32),axis=0))
    return np.unique(np.concatenate(P),axis=0)*.01
if __name__=='__main__':
    for b in ('large_light','large_heavy','large_powerarmor_helmet'):
        P=cloud(b); np.save(H+f'tmp/{b}_key.npy',P); print(b,len(P))
        Z=np.full((14,14),-9.); 
        ix=((P[:,0]+.56)/.08).astype(int); iy=((P[:,1]+.68)/.09).astype(int); ok=(P[:,0]>-.56)&(P[:,1]>-.68)&(ix<14)&(iy<14)
        np.maximum.at(Z,(iy[ok],ix[ok]),P[ok,2]); print('max body z per cell (rows y top->bottom, cols x -.56..)'); 
        for r in range(13,-1,-1): print(f'{-.68+.09*r:5.2f}',' '.join(f'{v:5.2f}' if v>-9 else '  .  ' for v in Z[r]))
    P=np.concatenate([np.load(H+f'tmp/{b}_key.npy') for b in ('large_light','large_powerarmor_helmet')])
    for a in (0,10,20,30,40):
        for r in (0,10,18):
            ca,sa=np.cos(np.radians(a)),np.sin(np.radians(a)); n=np.array([sa,0,ca]); x0=np.array([ca,0,-sa]); y0=np.array([0,1,0]); c,s=np.cos(np.radians(r)),np.sin(np.radians(r)); y=y0*c-x0*s; x=x0*c+y0*s
            q=np.stack([P@x,P@y,P@n],1); out=[]
            for W,xc in ((.7,0),(.8,0),(.8,.1),(.8,-.1)):
                for sg in (0,.08):
                    u=(q[:,0]-xc)/(W/2); m=(abs(u)<1)&(q[:,1]>-.66)&(q[:,1]<.52); out.append((q[m,2]+sg*u[m]**2).max())
            print(a,r,' '.join(f'{v:.2f}' for v in out))
