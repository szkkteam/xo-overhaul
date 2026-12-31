# Trial colour sets for the check (tinted from the vanilla maps, for review renders only; the shipped maps are drawn by an artist).
import numpy as np, os
from PIL import Image, ImageFilter
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tmp','tex')
def rd(n,s=2048): return np.asarray(Image.open(f'{T}/van_{n}.png').convert('RGB').resize((s,s),Image.LANCZOS)).astype(float)/255
def wr(a,n): Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(f'{T}/{n}.png')
def blur(m,r=1.5): return np.asarray(Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(float)/255
lum=lambda a:a@np.array([.35,.5,.15])
def mix(a,b,m): return a*(1-m[...,None])+b*m[...,None]
def ramp(l,c,gain,gamma=.8): return np.clip((l*gain)**gamma,0,1.25)[...,None]*np.array(c)
def redmask(a,lo=1.75):
    r,g,b=a[...,0],a[...,1],a[...,2]; return ((r>.16)&(r>lo*g)&(r>lo*b)&(b<g*1.45)).astype(float)
yy,xx=np.mgrid[0:2048,0:2048]/2048
# Praetor
a=rd('brute_armoured_MainTex'); m=blur(redmask(a)); dark=(1-m)*((a.max(-1)-a.min(-1))<.07)*(a.max(-1)<.45); dark=blur(dark)
l=a[...,0]
for n,main,trim in(('ivory',(.93,.88,.74),(.80,.56,.16)),('violet',(.44,.17,.62),(.85,.62,.2)),('gold',(.86,.60,.16),(.12,.12,.15))):
    b=mix(a,ramp(l,main,1.5),m); b=mix(b,ramp(lum(a),trim,2.6),dark*.9); wr(b,'praetor_'+n)
bx=lambda x0,y0,x1,y1:((xx>x0/396)&(xx<x1/396)&(yy>y0/396)&(yy<y1/396)).astype(float)
skin=np.clip(bx(368,95,396,165)+bx(256,185,284,250)+bx(284,150,396,250)+bx(362,250,396,320)+bx(255,0,396,165),0,1); m2=m*(1-skin); d2=dark*(1-skin)
edge=blur(((lum(a)>.24)&(dark>.5)).astype(float),1.2)*(1-skin)
b=mix(a,ramp(l,(.95,.89,.74),1.5),m2); b=mix(b,ramp(lum(a),(.13,.13,.16),2.6),d2); b=mix(b,ramp(lum(a),(1.,.70,.18),3.0),edge*d2)
b=mix(b,ramp(l,(1.,.68,.16),1.5),m2*np.clip(bx(140,40,180,95)+bx(175,40,225,95)+bx(135,95,175,200),0,1)); wr(b,'praetor_ivory2')
e=rd('brute_armoured_EmissionMap'); g=np.clip(e.max(-1)*1.2,0,1); wr(g[...,None]*np.array([1,.55,.08]),'praetor_em')
# Droid: warrior and guard mesh
for src,out in(('andron_warrior_red','droid_w'),('andron_guard_blue_dark','droid_g')):
    a=rd(src+'_MainTex'); mx,mn=a.max(-1),a.min(-1)
    m=blur(redmask(a) if 'red' in src else ((a[...,2]>.16)&(a[...,2]>1.6*a[...,0])).astype(float)); l=mx
    b=mix(a,ramp(l,(.37,.46,.58),1.35),m)
    box=(lambda x0,y0,x1,y1:((xx>x0/396)&(xx<x1/396)&(yy>y0/396)&(yy<y1/396)).astype(float))
    if 'red' in src:
        white=np.clip(box(300,82,392,162)+box(165,0,300,66)+box(75,90,160,242)+box(58,243,212,368),0,1)
        orange=np.clip(box(75,90,160,242)*(((np.hypot(xx*396-118,yy*396-128)>31)&(yy*396<168))|((np.hypot(xx*396-118,yy*396-206)>31)&(yy*396>=168)))+box(290,205,392,243)+box(110,243,160,275),0,1)
    else:
        white=np.clip(box(130,0,265,68)+box(240,160,396,240)+box(75,240,150,368)+box(0,145,80,300),0,1); orange=np.clip(box(268,20,365,72)+box(0,0,80,48)+box(96,240,124,300),0,1)
    b=mix(b,ramp(l,(.90,.91,.90),1.5,.6),m*white); b=mix(b,ramp(l,(.98,.45,.06),1.6,.7),m*orange)
    eye=((a[...,0]>.85)&(a[...,1]>.6)&(a[...,2]<.35)).astype(float); b=mix(b,np.ones_like(a)*np.array([.25,.85,1]),blur(eye)); wr(b,out+'_clr')
    e=rd(src+'_EmissionMap'); wr(e.max(-1)[...,None]*np.array([.15,.8,1]),out+'_em')
# Gundrone
def drone(n,out):
    a=rd(n); mx,mn=a.max(-1),a.min(-1); w=blur(((mx-mn<.14)&(mx>.42)).astype(float)); b=mix(a,ramp(mx,(.34,.30,.24),1.05,1.3),w)
    s=((np.floor((xx+yy)*2048/52)%2)==0)
    return a,b,w,mx,s
a,b,w,mx,s=drone('cyberdrone_upper_heavy_MainTex','u')
bx=lambda x0,y0,x1,y1:((xx>x0/396)&(xx<x1/396)&(yy>y0/396)&(yy<y1/396)).astype(float)
org=np.clip(bx(160,275,228,396)+bx(80,0,130,40)+bx(265,0,315,40)+bx(268,260,365,300),0,1); b=mix(b,ramp(mx,(.78,.05,.04),1.15),w*org); wr(b,'gun_upper')
a,b,w,mx,s=drone('cyberdrone_lower_heavy_MainTex','l'); b=mix(b,ramp(mx,(.78,.05,.04),1.15),w*bx(130,165,292,215)*0+w*bx(90,28,300,60)); wr(b,'gun_lower')
wr(rd('cyberdrone_upper_heavy_EmissionMap').max(-1)[...,None]*np.array([1.,.10,.0])*1.2,'gun_upper_em')
wr(np.ones((8,8,3))*np.array([1.,.10,.0]),'gun_glow_em'); wr(np.ones((8,8,3))*np.array([.55,.03,.0]),'gun_glow')
a=rd('cyberdrone_organic_MainTex'); wr(a*np.array([.55,.6,.45]),'gun_organic')
