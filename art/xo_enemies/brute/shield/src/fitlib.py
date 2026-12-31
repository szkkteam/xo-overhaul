"""Body-vs-shield maths in prefab-root space (= Brute left palm). Plate space = vanilla shield_body mesh axes: x width, y up, z depth."""
import numpy as np, os
H=os.path.dirname(os.path.abspath(__file__))+'/../'
def qm(x,y,z,w):
    n=(x*x+y*y+z*z+w*w)**.5; x,y,z,w=x/n,y/n,z/n,w/n
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
MR=qm(.707,0,0,.707); BR=qm(-.013,-.08,-.025,.996); BT=np.array([-.127,.03,.022])
R=MR@BR; T=MR@BT                 # root = R @ plate + T
to_plate=lambda p:(p-T)@R
to_root=lambda p:p@R.T+T
class Fit:
    def __init__(s,body='large_light'):
        s.fr=[]; off=0
        for l in open(H+f'tmp/fit/{body}.frames').read().splitlines():
            n,t,c,l2w,rp=l.split('|'); s.fr.append((n,float(t),off,int(c),np.array(l2w.split(),float).reshape(4,4),np.array(rp.split(),float).reshape(4,4))); off+=int(c)
        s.v=np.fromfile(H+f'tmp/fit/{body}.verts','<f4').reshape(-1,3); s.t=np.array(open(H+f'tmp/fit/{body}.tris').read().split(),int).reshape(-1,3)
        s.parts=[l.rsplit(' ',1) for l in open(H+f'tmp/fit/{body}.parts').read().splitlines()]
    def verts(s,i): return s.v[s.fr[i][2]:s.fr[i][2]+s.fr[i][3]]
