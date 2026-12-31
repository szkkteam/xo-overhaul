"""Harridan v2. Blender 5.3 --background --factory-startup --python <this file>
Optional -- --study v2_form for a quick geometry proof, or -- --study v2_paint
for a baked proof in tmp/. Without arguments, write the model and fixed views.
The supplied Psyon is only loaded by the comparison step, after export.
"""
import sys, json, math, ast
from pathlib import Path
from math import sin, cos, pi, sqrt, atan2
sys.dont_write_bytecode=True
import bpy, bmesh, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parents[1]
ROOT=H.parents[2]
sys.path[:0]=[str(H/'src'),str(ROOT/'tools/art/blender')]
import _game as G, _char_render as R
J={k:V(p) for k,p in json.loads((H/'ref/harridan_target_joints.json').read_text())['joints'].items()}
study=sys.argv[sys.argv.index('--study')+1] if '--study' in sys.argv else None
D=H/'tmp'/study if study else H/'renders/v2'
D.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='Standard'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
modules=dict(Body='body',Helmet='helmet',ChestShell='shell',ArmsArmor='arms',LegsArmor='legs',BackArmor='back')
pieces={m:[] for m in modules}
charts=[]
bind={}
def power(x,e):
    return math.copysign(abs(x)**e,x)
def frame(w,ref=X):
    w=V(w).normalized()
    if abs(w.dot(ref))>.955: ref=Y
    v=w.cross(ref).normalized()
    return v.cross(w),v,w

# Each section carries its own local frame. Angles start at the back seam.
# Quad strips use arc length in the long direction. Caps have their own UV discs.
def part(m,name,bone,style,rows,n=16,exp=1,warp=None,density=1):
    ring=[]
    for i,(p,u,v,a,b) in enumerate(rows):
        r=[]
        for j in range(n):
            t=2*pi*j/n-pi
            x,y=power(sin(t),exp),-power(cos(t),exp)
            q=p+u*(a*x)+v*(b*y)
            if warp: q=warp(q,i,x,y,t)
            r.append(q)
        ring.append(r)
    rr=np.array(ring)
    lens=np.r_[0,np.cumsum(np.linalg.norm(np.diff(rr,axis=0),axis=-1).mean(1))]
    circ=np.linalg.norm(rr-np.roll(rr,1,1),axis=-1).sum(1)
    w=(circ.mean()*.63+circ.max()*.37)*density
    h=lens[-1]*density
    chart=dict(style=style,w=w,h=h,ts=lens/lens[-1],cap=False,xyz=rr)
    charts.append(chart)
    vs=[v for r in ring for v in r]
    fs=[]
    for i in range(len(ring)-1):
        for j in range(n):
            if style=='suit' and 11<=i<15 and (4<=j<10 or 18<=j<24):
                continue  # open armholes, welded to the sleeve chart boundaries
            a=i*n+j
            b=i*n+(j+1)%n
            l,r=j/n,(j+1)/n
            f,g=chart['ts'][i:i+2]
            fs.append(((a,b,b+n,a+n),chart,[(l,f),(r,f),(r,g),(l,g)]))
    for k,i in enumerate((0,len(rows)-1)):
        if k==0 and style in ('suit','leg','sleeve'): continue
        c=len(vs)
        vs.append(sum(ring[i],V())/n)
        a,b=rows[i][-2:]
        cap=dict(style=style,w=2*a*density,h=2*b*density,cap=True,end=k)
        charts.append(cap)
        def uv(j):
            t=2*pi*j/n-pi
            return (.5+.5*power(sin(t),exp),.5-.5*power(cos(t),exp))
        for j in range(n):
            l,r=(j,j+1) if k else (j+1,j)
            fs.append(((c,i*n+l%n,i*n+r%n),cap,[(.5,.5),uv(l),uv(r)]))
    pieces[m].append((name,vs,fs))
    if bone: bind[m+'/'+name]='Bip001 '+bone
def lathe(m,name,bone,style,profile,n=16,**kw):
    part(m,name,bone,style,[(V((x,y,z)),X,Y,a,b) for z,x,y,a,b in profile],n,**kw)
def axis(m,name,bone,style,base,vec,profile,n=12,ref=X,**kw):
    u,v,w=frame(vec,ref)
    part(m,name,bone,style,[(V(base)+w*t,u,v,a,b) for t,a,b in profile],n,**kw)
def sweep(m,name,bone,style,points,n=12,ref=X,**kw):
    ps=[V(q[0]) for q in points]
    rows=[]
    for i,(p,a,b) in enumerate(points):
        tangent=V()
        if i: tangent+=(ps[i]-ps[i-1]).normalized()
        if i<len(ps)-1: tangent+=(ps[i+1]-ps[i]).normalized()
        # Distribute the elbow/knee turn over 13 cm so inner rings don't fold.
        if style in ('sleeve','leg'):
            pivot=11 if style=='sleeve' else 13
            d=(ps[i]-ps[pivot]).length
            if d<.065:
                t=.5+math.copysign(d/.13,i-pivot)
                before=(ps[pivot]-ps[pivot-1]).normalized()
                after=(ps[pivot+1]-ps[pivot]).normalized()
                tangent=before.lerp(after,t)
        u,v,w=frame(tangent,ref)
        rows.append((V(p),u,v,a,b))
    part(m,name,bone,style,rows,n,**kw)
def circle(prof): return [(t,r,r) for t,r in prof]
def mid(p,q,t): return p.lerp(q,t)
def rad(p,r): return (p,r,r)
def axial(m,name,bone,style,prof,n=16,**kw):
    lathe(m,name,bone,style,[(z,0,y,a,b) for z,y,a,b in prof],n,**kw)
B='Body'
C='ChestShell'
A='ArmsArmor'
L='LegsArmor'
K='BackArmor'
E='Helmet'
# The yoke, neck, sleeves and both thighs share vertices after welding.
# The pelvic ring divides into two D sections, joined across a six-edge saddle.
def body_shape(q,i,x,y,t):
    if i<5:
        q.z-=max(0,1-i/3)*(.036*(1-x*x)**3+.012*y)
        q.y+=(1-i/5)*max(0,y)**2*(.02*sin(3.35*x)**2-.013*math.exp(-85*x*x))
    if 4<=i<=10:
        q.y+=.004*cos(6*t)*max(0,-y)*sin(pi*(i-4)/6)
    return q
axial(B,'Flight suit',None,'suit',[
 (.733,.030,.181,.105),(.749,.027,.175,.108),(.763,.024,.161,.107),
 (.777,.021,.149,.103),(.797,.017,.138,.100),(.818,.012,.124,.095),
 (.841,.008,.116,.089),(.865,.005,.114,.088),(.898,.003,.121,.092),
 (.938,.002,.131,.099),(.995,.006,.144,.107),
 (1.066,.018,.154,.103),(1.107,.023,.163,.104),(1.149,.03,.165,.105),
 (1.191,.034,.155,.100),(1.226,.031,.134,.09),
 (1.249,.025,.096,.083),(1.268,.021,.085,.075),(1.288,.018,.081,.072),
 (1.31,.012,.083,.073),(1.342,-.01,.082,.078)],28,warp=body_shape)
torso=pieces[B][0][1]
axial(B,'Harness','Spine','belt',[(.762,.024,.163,.111),(.767,.022,.165,.114),(.779,.02,.157,.113),(.802,.014,.142,.107),(.807,.013,.135,.101)],24,
      warp=lambda p,i,x,y,t:p-Z*.022*max(-y,0)**5)
axis(B,'Clasp','Spine','buckle',(0,-.093,.762),-Y,[(-.013,.051,.022),(.003,.059,.026),(.013,.054,.022),(.016,.043,.018)],12,exp=.58)
# Swept egg. Forward chin, higher and fuller towards the occiput.
egg=[(1.307,-.094,.035,.046),(1.316,-.089,.066,.081),(1.336,-.078,.108,.117),
 (1.366,-.069,.132,.148),(1.402,-.060,.149,.174),(1.444,-.049,.163,.193),
 (1.487,-.037,.169,.204),(1.528,-.024,.172,.207),(1.567,-.012,.169,.199),
 (1.602,-.002,.158,.184),(1.634,.004,.14,.164),(1.66,.01,.119,.137),
 (1.682,.014,.091,.102),(1.695,.016,.06,.065),(1.701,.017,.031,.034),(1.703,.017,.002,.002)]
axial(E,'Ovoid','Head','egg',egg,36,density=1.23)
def front(x,z):
    y,a,b=[np.interp(z,[r[0] for r in egg],[r[i] for r in egg]) for i in (1,2,3)]
    return y-b*sqrt(max(.001,1-(x/a)**2))
for k,(x,z) in enumerate([(0,1.55),(-.073,1.476),(.073,1.476),(0,1.402)]):
    normal=V(((front(x+.003,z)-front(x-.003,z))/.006,-1,(front(x,z+.003)-front(x,z-.003))/.006)).normalized()
    axis(E,'Ocular '+str(k),'Head','lens',(x,front(x,z),z),normal,circle([
        (-.012,.037),(-.001,.040),(.004,.037),(.007,.0325),(.005,.0305),(.014,.029),
        (.022,.023),(.028,.014),(.030,.0035)]),20,density=1.92)
axis(E,'Rangefinder','Head','sensor',(.157,-.063,1.548),(.97,-.27,.1),circle([
    (-.008,.026),(.003,.028),(.009,.023),(.0095,.017),(.016,.013),(.018,.006)]),14,ref=Y,density=1.6)
axis(E,'Intake','Head','filter',(0,-.153,1.315),-Y,circle([
    (-.029,.017),(-.003,.022),(.009,.021),(.015,.016),(.017,.011)]),12)
# Collar and carapace. Ventral plates tuck under the main breast.
axial(C,'Gorget','Spine1','collar',[(1.224,.01,.121,.106),(1.252,.006,.127,.113),(1.276,.003,.135,.124),
 (1.295,.001,.144,.142),(1.312,-.003,.145,.143),(1.338,-.012,.132,.134)],24,
 warp=lambda p,i,x,y,t:p+Z*(y*.029))
def breast_shape(q,i,x,y,t):
    # Scallop the lower lip below the pectorals, with a swept underarm cut.
    f=max(-y,0)
    q.z+=(.077*x*x+.029*f**16-.018*f**3)*max(0,1-i/9)+.018*y
    q.y-=(.027*f**45+.012*f**4-.013*f**11)*sin(pi*i/13)
    q.y+=.014*max(y,0)**3*sin(pi*i/13)
    return q
axial(C,'Breast','Spine1','shell',[
 (.966,-.008,.112,.119),(.973,-.009,.143,.143),(.984,-.01,.159,.151),
 (1.004,-.009,.168,.155),(1.038,-.007,.178,.161),(1.082,-.004,.187,.167),
 (1.121,.001,.197,.167),(1.155,.004,.198,.162),(1.186,.008,.191,.153),
 (1.211,.011,.182,.145),(1.233,.012,.17,.138),(1.258,.009,.155,.133),
 (1.275,.006,.144,.127),(1.284,.005,.132,.122)],36,exp=.94,warp=breast_shape)
axial(C,'Floating rib','Spine1','rib',[
 (.896,-.014,.06,.085),(.903,-.016,.087,.107),(.92,-.015,.113,.119),
 (.944,-.014,.128,.126),(.975,-.011,.142,.133),(.998,-.009,.147,.13),
 (1.025,-.005,.137,.116)],24,
 warp=lambda p,i,x,y,t:p+Z*(.052*x*x+.016*y+.014*max(0,-y)**10))
axial(K,'Spinal fairing','Spine1','pack',[(.947,.11,.056,.031),(.963,.118,.098,.056),(1.02,.124,.139,.076),
 (1.142,.125,.155,.087),(1.221,.122,.147,.08),(1.265,.113,.113,.059),(1.283,.11,.066,.036)],18,exp=.79)
for s,side in [(1,'L'),(-1,'R')]:
    def j(n): return J['Bip001 '+side+' '+n]
    def bone(n): return side+' '+n
    def p(x,y,z): return V((s*x,y,z))
    sh,el,wr,hip,kn,an=map(j,('UpperArm','Forearm','Hand','Thigh','Calf','Foot'))
    # Traverse the shoulder boundary in the same orientation as frame(tangent,Y).
    shoulder_col=14+7*s
    path=[(k,2) for k in range(0,4)]+[(3,k) for k in range(1,-3,-1)]
    path+=[(k,-2) for k in range(2,-4,-1)]+[(-3,k) for k in range(-1,3)]+[(-2,2),(-1,2)]
    armhole=[torso[(13+s*z)*28+shoulder_col-s*k] for k,z in path]
    def sleeve_shape(q,i,x,y,t):
        k=round((t+pi)*10/pi)%20
        if not i: return armhole[k]
        if i==1: return armhole[k].lerp(q,.68)
        # Triceps sweep, brachioradialis, oblique gathers on the flexor side.
        q+=p(.004,-.007,0)*sin(pi*min(1,i/11))
        fall=math.exp(-((i-11)/3.3)**2)
        q+=p(.002*s*y,x*.003,0)*fall*sin(2.4*i+1.6*y)
        q+=p(.0025*s*y,.0025*x,0)*sin(3*t)*math.exp(-((i-20)/3)**2)
        return q
    sweep(B,side+' sleeve',None,'sleeve',[
        rad(p(.135,.038,1.146),.065),rad(p(.176,.052,1.157),.065),
        rad(mid(sh,el,.105),.065),rad(mid(sh,el,.215),.062),rad(mid(sh,el,.345),.057),
        (mid(sh,el,.48),.056,.05),(mid(sh,el,.62),.054,.046),
        (mid(sh,el,.73),.049,.043),rad(mid(sh,el,.813),.043),
        rad(mid(sh,el,.88),.044),rad(mid(sh,el,.944),.0425),rad(el,.043),
        rad(mid(el,wr,.052),.042),rad(mid(el,wr,.111),.043),rad(mid(el,wr,.18),.045),
        (mid(el,wr,.27),.049,.045),rad(mid(el,wr,.4),.043),rad(mid(el,wr,.56),.036),
        rad(mid(el,wr,.72),.032),rad(mid(el,wr,.822),.029),rad(mid(el,wr,.935),.026),
        rad(wr,.026),rad(mid(el,wr,1.045),.024)],20,ref=Y,warp=sleeve_shape)
    def thigh_shape(q,i,x,y,t):
        k=(s*round((t+pi)*10/pi)-8)%20
        if k<=14:
            edge=torso[(-s*k)%28]
        else:
            f=(k-14)/6
            edge=torso[14].lerp(torso[0],f)-Z*(.067*sin(pi*f))
        if i==0: return edge
        # Expand the seat below the yoke and roll into the hamstrings.
        if i<5:
            q.y+=max(0,-y)**2*[0,.024,.021,.012,.004][i]
            q=edge.lerp(q,[0,.38,.68,.89,1][i])
            q.z=min(q.z,edge.z-[0,.017,.037,.060,.082][i]+max(0,-s*x)*[0,.016,.035,.057,.077][i])
            q.z-=max(0,y)*[0,.011,.016,.014,.006][i]
        q+=p(.006,-.007,0)*sin(pi*min(1,i/13))*(1+.45*sin(3*t)*s)
        q.y-=.006*max(0,y)**4*math.exp(-((i-12)/3)**2)
        q.x+=x*.0035*math.exp(-((i-13)/3)**2)*sin(2.4*i+1.9*s*x)*max(0,-y)
        return q
    sweep(B,side+' leg',None,'leg',[
        (mid(hip,kn,-.1),.061,.068),(mid(hip,kn,.04),.091,.089),
        (mid(hip,kn,.115),.086,.092),(mid(hip,kn,.20),.081,.094),
        (mid(hip,kn,.29),.077,.091),(mid(hip,kn,.4),.071,.086),
        (mid(hip,kn,.525),.066,.079),(mid(hip,kn,.64),.059,.069),
        (mid(hip,kn,.73),.054,.063),(mid(hip,kn,.804),.052,.059),
        (mid(hip,kn,.862),.051,.055),(mid(hip,kn,.91),.053,.054),
        (mid(hip,kn,.957),.054,.054),(kn,.055,.054),
        (mid(kn,an,.047),.053,.052),rad(mid(kn,an,.103),.049),
        (mid(kn,an,.157),.048,.052),(mid(kn,an,.224),.049,.055),
        (mid(kn,an,.315),.052,.058),(mid(kn,an,.421),.049,.054),
        rad(mid(kn,an,.585),.039),rad(mid(kn,an,.72),.034),rad(mid(kn,an,.86),.031),
        rad(mid(kn,an,.955),.031),rad(an,.032),rad(mid(kn,an,1.045),.029)],20,warp=thigh_shape)
    lathe(C,side+' mantle',bone('UpperArm'),'mantle',[
        (1.052,s*.263,.048,.019,.032),(1.059,s*.259,.05,.033,.052),
        (1.078,s*.251,.051,.05,.072),(1.11,s*.24,.052,.064,.089),
        (1.151,s*.228,.052,.075,.099),(1.181,s*.218,.05,.08,.102),
        (1.208,s*.208,.048,.078,.096),(1.23,s*.2,.046,.069,.083),
        (1.248,s*.194,.045,.054,.064),(1.259,s*.19,.043,.036,.043),(1.265,s*.188,.043,.013,.017)],24,
        warp=lambda q,i,x,y,t:q-Z*(s*x*.032*(1-i/10)))
    axis(E,side+' scrubber','Head','filter',p(.088,-.138,1.331),p(.44,-.89,-.2),
         circle([(-.025,.022),(-.017,.03),(.005,.031),(.011,.026),(.016,.024),(.018,.016)]),12)
    sweep(E,side+' oxygen return','Head','hose',[
        rad(p(.094,-.142,1.33),.012),rad(p(.093,-.17,1.316),.012),
        rad(p(.077,-.187,1.305),.011),rad(p(.047,-.19,1.303),.011),rad(p(.021,-.177,1.311),.011),
        rad(p(.009,-.148,1.326),.011)],8,ref=Z)
    axis(A,side+' bracer',bone('Forearm'),'guard',el,wr-el,[
        (.047,.048,.049),(.06,.052,.054),(.081,.054,.056),(.107,.052,.054),
        (.138,.047,.049),(.177,.041,.042),(.206,.036,.037),(.23,.033,.034),
        (.25,.032,.033),(.258,.031,.032)],16,exp=.94,
        warp=lambda q,i,x,y,t:q+(wr-el).normalized()*(.019*x*s*max(0,1-i/4)))
    wristdir=p(.43,-.78,-.47).normalized()
    axis(A,side+' glove',None,'glove',wr,wristdir,[
        (-.013,.027,.026),(.012,.036,.029),(.05,.052,.034),(.081,.056,.037),
        (.106,.049,.035),(.119,.041,.027),(.125,.032,.018)],14,ref=p(.88,.49,0))
    axis(A,side+' metacarpal',bone('Hand'),'knuckle',wr+p(.037,-.063,-.011),p(.23,-.39,.9),
        [(-.019,.044,.036),(-.005,.046,.039),(.011,.042,.034),(.018,.03,.023)],10,ref=p(.88,.49,0),exp=.8)
    for f in ('0','1','2','shared'):
        if f=='shared':
            a,b,c=[mid(j('Finger1'+t),j('Finger2'+t),.51)+p(0,-.007,-.002) for t in ('','1','2')]
            chain='2'
        else:
            a,b,c=[j('Finger'+f+t) for t in ('','1','2')]
            chain=f
        scale=1.17 if f=='0' else 1
        sweep(A,side+' digit '+f,None,'digit',[
            rad(mid(a,wr,.28),.014*scale),rad(a,.015*scale),rad(mid(a,b,.36),.013*scale),
            rad(mid(a,b,.8),.011*scale),rad(b,.012*scale),rad(mid(b,c,.55),.0105*scale),rad(c,.009*scale),
            rad(mid(b,c,1.25),.005*scale)],8,ref=Y)
    axis(L,side+' greave',bone('Calf'),'shin',an,kn-an,[
        (-.012,.038,.042),(.015,.043,.047),(.043,.041,.044),(.082,.039,.042),
        (.118,.041,.047),(.154,.048,.056),(.194,.055,.064),(.221,.059,.067),
        (.244,.06,.066),(.26,.059,.065),(.277,.057,.063),(.284,.055,.061)],18,
        warp=lambda q,i,x,y,t:q+Z*(max(0,-y)**3*.026*(i/11)**3))
    axis(L,side+' patella',bone('Calf'),'knee',kn,p(.07,-1,.02),[
        (.028,.041,.049),(.041,.047,.056),(.053,.042,.052),(.063,.029,.042),(.069,.011,.02)],14,exp=.86,
        warp=lambda q,i,x,y,t:q+p(-.012*x*max(0,y),.006*y,0))
    # A thin, upswept sole and a long tapered sabaton. The forefoot covers the
    # splayed outer toes, then narrows to a slightly off-centre prow.
    a=p(.944,.33,0).normalized()*s
    b=Z.cross(a)
    def last(q,i,x,y,t):
        toe=max(0,-y)
        q-=a*(x*(.031*toe**3+.014*max(0,y)**2))
        q-=a*(s*.005*max(0,-s*x)**4*max(0,1-i/7))
        q-=b*(.024*toe**10*max(0,1-i/7))
        q+=Z*((.010*toe**7+.006*max(0,1-abs(y)*3))*max(0,1-i/6))
        q+=Z*(.011*toe**5*(1-x*x)*sin(pi*i/9))
        return q
    part(L,side+' boot',bone('Foot'),'boot',[
        (p(x,y,z),a,b,u,v) for z,x,y,u,v in [
        (0,.23,-.036,.075,.158),(.004,.23,-.036,.079,.161),(.012,.23,-.036,.079,.162),
        (.018,.23,-.035,.078,.16),(.034,.228,-.028,.076,.152),(.049,.221,-.009,.068,.134),
        (.071,.209,.02,.056,.101),(.096,.2,.043,.05,.078),
        (.119,.196,.05,.045,.056),(.138,.196,.046,.039,.042)]],24,exp=.73,warp=last)
    # Thrusters and lance assemblies.
    root=p(.112,.182,1.224)
    up=p(.115,.12,.986).normalized()
    axis(K,side+' thruster','Spine1','pod',root,up,circle([
        (-.232,.045),(-.216,.061),(-.2,.068),(-.149,.074),(-.065,.073),
        (0,.061),(.025,.055),(.043,.042)]),16)
    axis(K,side+' exhaust','Spine1','bell',root,up,circle([
        (-.252,.026),(-.282,.042),(-.282,.054),(-.275,.057),(-.235,.043),(-.222,.047)]),14)
    base=root+up*.02
    direction=p(.456,.168,.874).normalized()
    axis(K,side+' mast socket','Spine1','socket',base,direction,circle([
        (-.012,.044),(.019,.053),(.056,.042),(.12,.03),(.142,.029),(.161,.024)]),12)
    axis(K,side+' aerial','Spine1','rod',base,direction,circle([
        (.15,.023),(.18,.024),(.214,.0225),
        (.385,.020),(.389,.022),(.407,.022),(.411,.0195),
        (.623,.016),(.627,.018),(.644,.018),(.648,.0155),
        (.839,.0105),(.849,.013),(.859,.012),(.878,.01),(.884,.005)]),12)

    # Recessed mechanical seals and inset platework.
    axis(C,side+' glenoid seal',bone('Clavicle'),'socketpad',sh,p(.85,0,-.52),
         [(-.033,.065,.074),(-.012,.078,.082),(.006,.08,.084),(.049,.069,.072),(.066,.06,.064)],16,ref=Y)
    axis(L,side+' tibial shield',bone('Calf'),'blade',an,kn-an,[
        (.026,.015,.008),(.054,.025,.013),(.119,.032,.016),(.19,.042,.018),(.234,.045,.018),(.269,.03,.011)],16,
        warp=lambda q,i,x,y,t:q+frame(kn-an)[1]*(-[.042,.040,.044,.057,.058,.053][i])+Z*(.013*(1-x*x)))
    axis(A,side+' dorsal guard',bone('Forearm'),'blade',el,wr-el,[
        (.06,.022,.009),(.079,.039,.013),(.107,.04,.016),(.167,.033,.014),(.204,.024,.012),(.228,.014,.007)],14,
        ref=p(.78,.625,0),warp=lambda q,i,x,y,t:q+frame(wr-el,p(.78,.625,0))[1]*(s*[.044,.046,.046,.039,.032,.03][i]))
    axis(K,side+' jet turbine','Spine1','jet',root+up*(-.146)+Y*.065,Y,circle([
        (-.009,.038),(.008,.04),(.014,.032),(.012,.024),(.016,.017),(.021,.009)]),14)
    axis(K,side+' vector coupling','Spine1','joint',base,direction,circle([
        (.123,.029),(.143,.033),(.158,.033),(.166,.026),(.183,.024)]),12)
# A single vertex group for the deforming skin. Remove vertices orphaned
# by cutting the armholes. G.game_ready welds the matching perimeter pairs.
skin_v=[]; skin_f=[]
for block in pieces[B][:]:
    name,vs,fs=block
    if name not in ('Harness','Clasp'):
        pieces[B].remove(block)
        remap={}
        for f,c,uv in fs:
            for j in f:
                if j not in remap:
                    remap[j]=len(skin_v)
                    skin_v.append(vs[j])
            skin_f.append((tuple(remap[j] for j in f),c,uv))
pieces[B].insert(0,('Flight suit',skin_v,skin_f))
# Deterministic skyline packing, integer texel bounds and five pixels on each side.
S=2048
def pack(scale):
    sky=np.zeros(S,dtype=np.int32)
    for c in sorted(charts,key=lambda c:-max(c['w'],c['h'])):
        w,h=[max(5,int(np.ceil(c[a]*scale))) for a in ('w','h')]
        opt=[]
        for r,(a,b) in enumerate(((w,h),(h,w))):
            a+=10; b+=10
            if a>S or b>S: continue
            idx=np.where(np.r_[True,sky[:-1]!=sky[1:],True])[0]
            idx=np.unique(np.r_[idx,idx-a])
            scores=[(int(sky[i:i+a].max())+b,int(i)) for i in idx if 0<=i<=S-a]
            y,x=min(scores)
            opt.append((y,x,r,a,b))
        if not opt or min(opt)[0]>S: return False
        y,x,r,a,b=min(opt)
        sky[x:x+a]=y
        c.update(x=x+5,y=y-b+5,r=r,W=w,H=h)
    return True
density=1100
while not pack(density): density-=20
print('Atlas:',density,'px/m',len(charts),'charts',flush=True)
objs=[]

def build():
    for m,blocks in pieces.items():
        vs=[]; faces=[]; uv=[]
        spans=[]
        for name,verts,fs in blocks:
            offset=len(vs)
            vs.extend(verts)
            spans.append((name,offset,len(vs)))
            for face,c,coords in fs:
                faces.append(tuple(offset+k for k in face))
                for u,v in coords:
                    a,b=u*c['W'],v*c['H']
                    if c['r']: a,b=c['H']-b,a
                    uv.extend(((c['x']+a)/S,(c['y']+b)/S))
        mesh=bpy.data.meshes.new('Harridan_'+m)
        mesh.from_pydata(vs,[],faces)
        mesh.update()
        ob=bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(ob)
        layer=mesh.uv_layers.new(name='Atlas')
        layer.data.foreach_set('uv',np.asarray(uv,dtype=np.float32))
        for name,lo,hi in spans:
            ob.vertex_groups.new(name=name).add(list(range(lo,hi)),1,'REPLACE')
        G.game_ready(ob,sharp_angle=55)
        mat=bpy.data.materials.new('m_harridan_'+modules[m])
        mesh=ob.data
        mesh.materials.append(mat)
        tree=mat.node_tree
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Roughness'].default_value=.38 if m!='Body' else .73
        node=tree.nodes.new('ShaderNodeTexImage')
        node.location=(-520,280)
        tree.nodes.active=node
        tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
        objs.append(ob)
        print(ob.name,len(mesh.polygons),'triangles',flush=True)
    print('Total',sum(len(o.data.polygons) for o in objs),flush=True)
build()
def assign(img):
    for ob in objs:
        tree=ob.data.materials[0].node_tree
        tree.nodes.active.image=img
def renderstudy(img):
    assign(img)
    R.render_views(D,'harridan',views=('front','34front','side','back','tactical'),mode='textured',center_z=1.,ortho=2.4)
def preview():
    pal={'suit':'484878','sleeve':'484878','leg':'484878','glove':'303453','digit':'303453',
         'cuff':'2a2c40','belt':'2a2c40','collar':'2a2c40','rubber':'292d40','lens':'c41e1a','sensor':'5fcfd6',
         'hose':'d8752a','bell':'36394a','socket':'707884','filter':'464856'}
    a=np.zeros((S,S,4),np.float32)
    for c in charts:
        x,y,w,h=[c[k] for k in ('x','y','W','H')]
        if c['r']: w,h=h,w
        v=bytes.fromhex(pal.get(c['style'],'e6e8ea'))
        a[y-5:y+h+5,x-5:x+w+5]=[*(t/255 for t in v),1]
    img=bpy.data.images.new('proof',S,S,alpha=False)
    img.pixels.foreach_set(a.ravel())
    img.update()
    renderstudy(img)



# Cycles supplies the occlusion field. The surface painting below works in the
# native coordinates of each wrap, including physically sized pinstriping.
def bake():
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=40
    sc.cycles.seed=314
    sc.cycles.use_denoising=False
    sc.world=bpy.data.worlds.new('Studio')
    img=bpy.data.images.new('Occlusion',S,S,alpha=False,float_buffer=True)
    img.colorspace_settings.name='Non-Color'
    for ob in objs:
        tree=ob.data.materials[0].node_tree
        no=tree.nodes.new('ShaderNodeTexImage')
        no.image=img
        tree.nodes.active=no
        ob.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.bake(type='AO',margin=5,margin_type='EXTEND',use_clear=True)
    buf=np.empty(S*S*4,np.float32)
    img.pixels.foreach_get(buf)
    ao=buf.reshape(S,S,4)[:,:,0].copy()
    for ob in objs:
        tree=ob.data.materials[0].node_tree
        tree.nodes.remove(tree.nodes.active)
        tree.nodes.active=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
    bpy.data.images.remove(img)
    print('AO',np.percentile(ao,[0,25,50,75,99,100]),flush=True)
    return ao
def png(path,arr):
    # Write byte-accurate RGB, without view transforms. UV origin is bottom left.
    import struct,zlib
    def u(n): return struct.pack('>I',n)
    def chunk(t,d): return u(len(d))+t+d+u(zlib.crc32(t+d))
    b=np.clip(arr+.5,0,255).astype('uint8')[::-1]
    raw=b''.join(b'\0'+row.tobytes() for row in b)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',u(S)+u(S)+bytes([8,2,0,0,0]))+
                     (chunk(b'sRGB',b'\0') if 'color' in path.name else chunk(b'gAMA',u(100000)))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b''))
def paint(ao):
    from numpy import exp, sin, cos, abs, minimum as mn, maximum as mx, clip
    rng=np.random.default_rng(2807)
    canvas=np.full((S,S,3),[62,68,85],dtype=np.float32)
    def col(h): return np.array(list(bytes.fromhex(h)),float)
    white=col('eceef0'); grey=col('a9adb5'); blue=col('484878'); shade=col('303060')
    ink=col('2a2c40'); teal=col('5fcfd6'); black=col('151925'); brass=col('b08a3a')
    def mix(a,b,t): return a+(b-a)*np.asarray(t)[...,None]
    def sat(t): return clip(t,0,1)
    def g(t): return exp(-t*t)
    def noise(h,w,step):
        sy,sx=max(2,h//step+2),max(2,w//step+2)
        ar=rng.normal(size=(sy,sx))
        xi=np.linspace(0,sx-1.001,w); yi=np.linspace(0,sy-1.001,h)
        ix=xi.astype(int); iy=yi.astype(int)
        row=ar[:,ix]+(ar[:,ix+1]-ar[:,ix])*(xi-ix)
        return row[iy]+(row[iy+1]-row[iy])*(yi-iy)[:,None]
    for c in charts:
        k=c['style']; w,h=c['W'],c['H']
        cloth=k in ('leg','suit','sleeve')
        dark=k in ('belt','collar','rubber','cuff','socketpad','ankle','bell','glove','digit')
        yy,xx=np.mgrid[:h,:w]
        u=(xx+.5)/w; v=(yy+.5)/h
        t=(u-.5)*2*pi
        fv=cos(t); av=abs(t)
        if c['cap']:
            v=v*0+c['end']
            ring=v
            nz=2*v-1
            fv=fv*0
            av=av*0+pi/2
        else:
            ring=np.interp(v,c['ts'],np.arange(len(c['ts'])))
            r=c['xyz']
            normal=np.cross(np.roll(r,-1,axis=1)-np.roll(r,1,axis=1),np.gradient(r,axis=0))
            normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-10)
            def interp(grid):
                f=u*grid.shape[1]; ix=f.astype(int); iy=ring.astype(int)
                def sample(row):
                    a=grid[row,ix]; b=grid[row,(ix+1)%grid.shape[1]]
                    return a+(b-a)*(f-ix)
                a=sample(iy)
                return a+(sample(iy+1)-a)*(ring-iy)
            nz=interp(normal[:,:,2])
        fine=noise(h,w,1); mottle=noise(h,w,5); clouds=noise(h,w,21)
        mott=mottle*.48+clouds*.52
        light=sat(.70+.37*nz+.066*fv+.027*mott)
        if cloth:
            rgb=mix(shade,col('6a6aa8'),light**1.68)
        elif dark:
            rgb=mix(black,col('454c64'),light**1.6)
        else:
            rgb=mix(col('92a2bd'),white,sat(light*1.42+.04))
            rgb+=((light-.53)*26)[...,None]
        def coat(color,mask):
            nonlocal rgb
            rgb=mix(rgb,color,sat(mask))
        def seam(d,depth=.46,size=1.):
            nonlocal rgb
            e=d/(size*1.18)
            rgb*= (1-mn(.94,depth*1.22)*(.64*g(e/.97)+.36*g(e/3.6)))[...,None]
            rgb+= (g((e-1.95)/1.07)*depth*83)[...,None]
        def line(d,color,width):
            coat(color,sat(width+.5-abs(d)))
        def band(a,b,color):
            coat(color,sat((v-a)*h+.5)*sat((b-v)*h+.5))
        def seg(i,j,color):
            if not c['cap']: coat(color,(ring>=i)&(ring<j))
        def inlay(d,width=2.2):
            seam(abs(d)-width-.45,.47,.86)
            line(d,mix(col('157385'),col('72f2f6'),light),width)
            line(d-width*.56,col('a0fbf9'),.43)
        rim=mn(v,1-v)*h
        if not c['cap']:
            if cloth:
                # Shaped side panels, inset double stitching, woven pressure fabric.
                d=(av-(1.26+.18*cos(v*9)+.16*sin(v*15)))*w/(2*pi)
                coat(rgb*.7,sat(d)*sat(2.4-av)*.78)
                seam(d,.56); seam(d-4,.38,.72)
                line(d-2,col('8789af'),.4)
                seam((av-2.67+.12*sin(v*13))*w/(2*pi),.5)
                if k=='leg':
                    # Stretch seams follow the outside of each quadriceps and
                    # sweep round the seat. The leg strip starts on the front.
                    out=(pi-av)
                    rise=(v-.139-.065*fv+.025*cos(2*t))*h
                    seam(rise,.48);seam(rise-4,.24)
                    d=(out-.72-.18*cos(9*v))*w/(2*pi)
                    coat(rgb*1.145,sat(-d)*sat((.44-v)*24))
                    seam(d,.44)
                    coat(rgb*.63,sat((av-1.24)*5)*sat((1.98-av)*6))
                    q=(v-.425+.075*fv-.045*cos(2*t))*h
                    seam(q,.48);seam(q-5,.24)
                    coat(rgb*.72,sat(q/6)*sat((.67-v)*23))
                    # Shallow, staggered compression folds behind the knee.
                    bend=sat(.64+.76*fv)
                    pivot=13
                elif k=='sleeve':
                    d=(ring-6.36-.74*cos(2*t))*19
                    seam(abs(d)-9,.56)
                    line(d,mix(grey,white,light),9)
                    line(d+12,grey,1.2)
                    bend=sat(.6-.84*sin(t))
                    pivot=11
                else:
                    seam((av-.41-.15*cos(10*v))*w/(2*pi),.5)
                    seam((v-.23+.048*fv)*h,.38)
                    d=(v-.089+.042*fv+.02*cos(3*t))*h
                    seam(d,.52);seam(d+5,.29)
                    coat(rgb*.72,sat(-d/3))
                    seam((av-.12-.45*v)*w/(2*pi),.37)
                    seam((v-.413-.034*cos(4*t))*h,.32)
                    d=(pi-av)*w/(2*pi)
                    seam(d,.52)
                if k in ('suit','leg'):
                    # Give both sides of the joined hip a common tailored welt.
                    join=v*h
                    coat(col('383956'),sat((9-join)/9))
                    seam(join-1.4,.51)
                    line(join-4,col('676996'),.53)
                if k!='suit':
                    for r in (-2,-.92,.17,1.42,2.5):
                        fold=ring-pivot-r+.54*sin(2*t+r)+.15*sin(4*t-r)
                        weight=bend*(.72+.25*cos(t+r))
                        rgb*= (1-.42*weight*g(fold/.29))[...,None]
                        rgb+= (weight*26*g((fold-.37)/.24))[...,None]
                    stitch=(av-.91-.17*cos(v*9))*w/(2*pi)
                    seam(stitch,.38)
                    rgb+=(g((stitch-2)/.74)*sat(2*sin(yy*.98))*36)[...,None]
                weave=sin(xx*2.7+yy*1.6)*sin(yy*1.53-xx*.6)
                rgb+=(weave*6.6+fine*3.1+mott*6)[...,None]
            elif k=='egg':
                # Curved faceplate rails follow the cheeks, then join over the crown.
                arc=1.015+.125*np.tanh((v-.45)*32)+.33*v**4+.105*cos(9*v)
                arc+=sat((v-.86)/.14)*(pi/2-arc)
                radius=np.interp(ring,np.arange(len(egg)),[row[2] for row in egg])
                d=(av-arc)*w/(2*pi)*mn(1.,radius/.139)
                coat(rgb*.965,sat(d/6)*(1-sat((v-.83)/.17)))
                inlay(d,5.6)
                seam(d-8,.19,.72)
                coat(teal,sat((v-.992)/.007))
                seam((v-.166+.048*fv)*h,.45)
                panel=(av-2.54+.18*cos(9*v))*w/(2*pi)
                seam(panel,.48)
                coat(rgb*.89,sat(panel/5))
                for q in range(5):
                    a=(v-.305-q*.022)*h+abs(d-101)*.35
                    line(a, mix(rgb,ink,sat((19-abs(d-101))*.5)),1.6)
            elif k=='shell':
                d=(av-.54-.065*sin(5*v)-.105*np.tanh(33*(v-.715)))*w/(2*pi)
                inlay(d,4.6)
                lip=(v-.102-.13*(1-fv))*h
                seam(lip,.58);seam(lip-5,.21)
                coat(rgb*.78,sat(-lip/3))
                sidepanel=(av-1.11-.18*cos(6*v))*w/(2*pi)
                seam(sidepanel,.64);seam(sidepanel-5,.28)
                coat(rgb*.66,sat(sidepanel/5))
                centre=t*w/(2*pi)
                inlay(centre,2.65)
                coat(col('ffffff'),.62*g((abs(centre)-9)/5))
                # Etched V runs from the sternum into the arm sockets.
                seam((v-.645-.158*mn(av,1.63)+.025*cos(6*t))*h,.28)
            elif k in ('mantle','rib','knee','blade','knuckle','buckle'):
                edge={'mantle':.122,'rib':.16,'knee':.404,'blade':.12,'knuckle':.16,'buckle':.31}[k]
                d=(v-edge-.04*fv)*h
                coat(mix(ink,grey,light*.55),sat(-d))
                seam(d,.75);seam(d-4,.3)
                if k=='mantle':
                    d=(av-1.045+.15*cos(v*6))*w/(2*pi)
                    inlay(d,3.8)
                    seam((v-.72+.102*fv)*h,.37)
                    seam(d-9,.31)
                    for a in [.46,.52,.58]:
                        line((v-a)*h,mix(rgb,teal,sat((7-abs(d-18))*.7)),1.8)
                if k=='blade':
                    seam((v-.24-.052*cos(t*2))*h,.39)
                    seam((av-1.45-.18*cos(v*7))*w/(2*pi),.45)
                if k=='knee':
                    seam((v-.61-.072*cos(t*2))*h,.53)
                    band(.2,.41,ink)
                if k=='knuckle':
                    seam((v-.57-.063*cos(t*3))*h,.52)
                if k=='buckle': band(.45,.55,teal)
            elif k in ('lens','sensor','jet'):
                lens=k=='lens'
                coat(black,1.)
                seg(.84,3.57,brass if lens else grey)
                seg(1.83,2.52,col('f8d68c') if lens else white)
                seg(3.57,4.07,ink)
                f=sat((ring-4)/(len(c['ts'])-5))
                r=1-f
                glass=mix(col('690809') if lens else col('083e51'),col('ff3522') if lens else teal,sat(.37+1.1*f-.19*sin(t)*r))
                glass+=g((r-.61)/.19)[...,None]*mx(0,-cos(t))[...,None]*[47,34,25]
                glass+=g((r*sin(t)+.31)/.22)[...,None]*g((r*cos(t)+.42)/.24)[...,None]*[270,286,300]
                glass+=g((r-.7)/.075)[...,None]*mx(0,cos(t+.55))[...,None]*[105,53,30]
                coat(glass,ring>=4)
            elif k in ('pod','pack','guard','shin','boot','rod','socket','joint','filter'):
                if k=='boot':
                    seg(0,1.98,ink);seg(1.82,2.22,grey)
                    seam((av-.41-.15*cos(v*6))*w/(2*pi),.28)
                    d=(ring-6.15-.72*fv+.31*cos(t*2))*15
                    coat(rgb*.83,sat(d)*sat((7.45-ring)*6))
                    seam(d,.64);seam(d-4,.31)
                    seam((ring-4.68+.54*fv)*13,.49)
                    seam((av-.85-.28*cos(v*6))*w/(2*pi),.51)
                    seg(7.7,9,ink)
                if k in ('guard','shin'):
                    d=(av-1.39-.31*cos(v*6))*w/(2*pi)
                    seam(d,.58);coat(rgb*.84,sat(d/4))
                    if k=='shin':
                        band(.867,1.01,ink);band(.90,.918,grey)
                    else:
                        band(0,.034,ink);band(.82,.86,grey);band(.945,1,ink)
                    seam((v-.7-.12*fv)*h,.47)
                if k=='pod':
                    band(0,.15,ink);band(.18,.212,grey);band(.78,1.01,ink)
                    inlay((av-1.67-.18*cos(v*6))*w/(2*pi))
                    for f in range(4):
                        d=(v-.51-.038*f)*h
                        line(d,mix(rgb,ink,sat((.64-(pi-av))*44)),1.8)
                if k=='pack':
                    seam((av-2.83+.18*cos(v*6))*w/(2*pi))
                    band(.13,.21,ink)
                if k=='socket':
                    coat(mix(ink,grey,light*.72),1)
                    band(.0,.4,ink);band(.56,.64,white)
                if k=='joint':
                    coat(ink,1);band(.21,.57,grey);band(.38,.47,teal)
                if k=='rod':
                    seg(0,1.5,grey)
                    for j in (3,7):
                        seg(j,j+3,ink);seg(j+.65,j+2.35,grey)
                    seg(11,13,ink);seg(13,15,teal)
                if k=='filter':
                    coat(ink,1);seg(1.2,1.65,grey);seg(2,3,brass);seg(4,5,black)
            elif k=='hose':
                coat(mix(col('85321b'),col('f69938'),light),1)
                rgb*= (1-.32*g(sin(v*pi*12)*3))[...,None]
            elif dark:
                seam((v-.18)*h,.78);seam((v-.79)*h,.7)
                if k in ('ankle','cuff','bell','collar'):
                    band(.32,.43,grey);band(.47,.52,black);band(.81,.88,grey)
                if k=='bell': band(.04,.26,teal)
                if k=='digit':
                    seam((ring-4)*6,.74)
                    seg(3.7,4.17,col('737b94'))
                if k=='belt':
                    for a in (.63,1.32,2.15,2.68):
                        d=(av-a)*w/(2*pi)
                        seam(abs(d)-5,.7);line(d,col('535973'),3.6)
            if k not in ('lens','sensor','jet') and not cloth:
                rgb+=(fine*3.35+mottle*3.6+clouds*4.85)[...,None]
                # Ochre-grey dust is concentrated on the sole and low greave.
                if k in ('boot','shin','blade','knee'):
                    z=interp(c['xyz'][:,:,2])
                    dust=sat((.38-z)*2.46)*(1+.31*mott+.14*fine)
                    coat(col('736d67'),.255*dust**2)
                if not dark:
                    # Worn edges, chips through the enamel and bright lips.
                    lip=g((rim-5)/4)+.48*g((rim-12)/9)
                    rgb+=((lip*32-13*g(rim/3))*(1+.35*mottle))[...,None]
                    chip=sat((mottle+.52*fine+clouds*.42-1.13)*2)*sat(.12+.85*lip)
                    coat(col('57677b'),chip*.81)
                    rgb+=np.roll(chip,1,axis=0)[...,None]*34
                rgb+=((g((rim-2)/1.5)*12-g(rim/.9)*18)*(1+.26*fine))[...,None]
                # Irregular hairline scuffs, biased toward the edges.
                for _ in range(int(h*w/1390)):
                    x,y=rng.integers([w,h]); size=int(rng.integers(4,20))
                    sl=np.s_[max(0,y-size):y+size,max(0,x-size):x+size]
                    xp=xx[sl]-x; yp=yy[sl]-y; a=rng.uniform(-pi,pi)
                    d=xp*sin(a)+yp*cos(a)+fine[sl]*.23
                    rgb[sl]+=((g(d/.72)*-56+g((d-1.2)/.76)*36)*g((xp**2+yp**2)/(.61*size**2)))[...,None]
        else:
            if k in ('lens','jet','sensor'): rgb[:]=col('db2017') if k=='lens' else teal
            if k in ('boot','filter','bell','pod','guard','shin'): rgb[:]=ink
            if k=='rod': rgb[:]=teal
            if k=='hose': rgb[:]=col('d8752a')
            if k=='egg' and c['end']: rgb[:]=teal
            if k=='socket': rgb[:]=ink
        art=np.pad(rgb,((5,5),(5,5),(0,0)),mode='edge')
        if c['r']: art=np.rot90(art,-1)
        x=c['x']-5; y=c['y']-5
        canvas[y:y+art.shape[0],x:x+art.shape[1]]=art
    # Smooth only the AO pass. Keep the woven pattern and specular paint sharp.
    for _ in range(3):
        ao=(ao*4+sum(np.roll(ao,d,i) for i in (0,1) for d in (-1,1)))/8
    # Gentle cool shadow colour, deep at plate contacts. Preserve open white.
    occ=np.clip((.975-ao)*1.21,0,1)[...,None]
    return canvas*(1-occ*[.82,.78,.70])
def texture():
    (H/'textures').mkdir(exist_ok=True)
    path=(D if study else H/'textures')/'harridan_color.png'
    ao=bake()
    png(path.with_name('harridan_ao.png'),np.repeat(ao[:,:,None],3,axis=2)*255)
    png(path,paint(ao))
    img=bpy.data.images.load(str(path))
    assign(img)
    return img



# Post-triangulation fit: query each closed component separately so a joint
# inside two overlapping plates counts as inside the union, not outside it.
def verify():
    stats={}; trees={}; bounds=[]
    for o in objs:
        me=o.data
        vs=[v.co.copy() for v in me.vertices]
        bounds.extend(vs)
        assert all(len(f.vertices)==3 and f.area>1e-10 for f in me.polygons)
        bm=bmesh.new();bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        bm.free()
        names=[g.name for g in o.vertex_groups]
        assert len(me.vertices)-len(me.edges)+len(me.polygons)==2*len(names),o.name
        groups={n:[] for n in names}
        uv=me.uv_layers.active.data
        for f in me.polygons:
            a,b,c=[uv[i].uv for i in f.loop_indices]
            assert abs((a-b).cross(c-b))>1.e-12
            groups[names[me.vertices[f.vertices[0]].groups[0].group]].append(tuple(f.vertices))
        for name,faces in groups.items():
            tree=BVHTree.FromPolygons(vs,faces,all_triangles=True)
            hits=[(a,b) for a,b in tree.overlap(tree) if a<b and set(faces[a]).isdisjoint(faces[b])]
            if hits:
                print(name,len(hits),[(a,b,tuple(round(z,3) for z in vs[faces[a][0]])) for a,b in sorted(hits)[::max(1,len(hits)//16)]],flush=True)
            assert not hits,name
            # One closed genus-zero surface per named part, including all
            # four limbs and neck in the same connected Flight suit island.
            adjacent={}
            for face in faces:
                for v in face: adjacent.setdefault(v,set()).update(face)
            seen=set()
            stack=[faces[0][0]]
            while stack:
                v=stack.pop()
                if v not in seen:
                    seen.add(v)
                    stack.extend(adjacent[v]-seen)
            assert len(seen)==len(adjacent),name
            trees[name]=tree
        stats[o.name]=dict(tris=len(me.polygons),vertices=len(vs),material=me.materials[0].name,
                           bounds_m=[np.min(vs,axis=0).astype(float).round(6).tolist(),np.max(vs,axis=0).astype(float).round(6).tolist()],
                           min_face_area_m2=min(f.area for f in me.polygons))
    def distance(pt,tree):
        hit,n,i,d=tree.find_nearest(pt)
        if d<1.e-6: return 0.
        direction=V((.2327,-.3951,.8886)).normalized()
        q=pt.copy();hits=0
        while hits<64:
            hit=tree.ray_cast(q,direction)[0]
            if hit is None: break
            q=hit+direction*.000002
            hits+=1
        return d if hits%2==0 else 0.
    fit={}
    for name,q in J.items():
        key=name.split()[-1]
        sd='L' if ' L ' in name or name=='LeftPalm' else 'R'
        if key.startswith('Finger'): parts=[sd+' digit '+key[6]]
        elif key.startswith('Toe'): parts=[sd+' boot']
        elif 'Palm' in key: parts=[sd+' glove']+[sd+' digit '+f for f in ('0','1','2','shared')]
        elif key in ('Thigh','Calf','Foot'): parts=['Flight suit']
        elif key in ('UpperArm','Forearm','Hand'): parts=['Flight suit']
        elif key=='Clavicle': parts=[sd+' glenoid seal','Flight suit','Breast']
        elif key=='Head': parts=['Ovoid']
        elif key=='Neck': parts=['Flight suit']
        else: parts=['Flight suit']
        d,component=min((distance(q,trees[p]),p) for p in parts)
        fit[name]=dict(distance_m=round(d,6),volume=component)
    size=np.ptp(bounds,axis=0).astype(float).round(6).tolist()
    worst=max(v['distance_m'] for v in fit.values())
    print('XYZ',size,'outside',[(k,v['distance_m']) for k,v in fit.items() if v['distance_m']],flush=True)
    alt={}
    for a,b,factor in [('UpperArm','Forearm',.07),('Forearm','Hand',.09),('Thigh','Calf',.055),('Calf','Foot',.065)]:
        length=(J['Bip001 L '+b]-J['Bip001 L '+a]).length
        alt[a]=dict(current_m=round(length,5),add_m=round(length*factor,5),increase_percent=round(100*factor,1))
    rects=[]
    for c in charts:
        x,y,w,h=[int(c[k]) for k in ('x','y','W','H')]
        if c['r']: w,h=h,w
        assert x>=5 and y>=5 and x+w<=S-5 and y+h<=S-5
        assert all(x+w+10<=i or i+a+10<=x or y+h+10<=j or j+b+10<=y for i,j,a,b in rects)
        rects.append((x,y,w,h))
    return dict(model='Harridan v2',version=2,review_changes=[
        'Welded yoke, neck, sleeves and legs with shaped seat, flexion folds and cloth seams.',
        'Cool contact shading, edge wear, dust, enamel chips and woven suit panels.',
        'Ridged scalloped shell, close shoulder eggs, cyan piping and slimmer bracers.',
        'Tapered thin-soled sabatons, contoured greaves and smaller kneecaps.',
        'Larger projecting brass-rimmed lenses with painted reflections.',
        'Two ferrules per tapered aerial, cyan emitters and broader roots.'],axes='metres, +Z up, -Y facing, floor origin',modules=stats,
        triangles_total=sum(r['tris'] for r in stats.values()),dimensions_xyz_m=size,
        bounds_m=[np.min(bounds,axis=0).astype(float).round(6).tolist(),np.max(bounds,axis=0).astype(float).round(6).tolist()],
        joint_source='ref/harridan_target_joints.json',fit_method='Minimum distance to corresponding triangulated volume. Inside = 0. Per-part ray parity and nearest triangle, not distance to skin or pivot error.',
        joint_fit=fit,max_distance_m=worst,tolerance_m=.03,within_tolerance=worst<=.03,
        rigid_bind=bind,flexible_parts={'suit':'Pelvis, Spine, Spine1','sleeves':'UpperArm / Forearm / Hand',
        'legs':'Thigh / Calf / Foot','gloves':'Hand, Finger0 thumb, Finger1 index, shared middle follows Finger2, Finger2 outer. Use 01/02, 11/12 and 21/22 for bends.',
        'boot':'Foot drives the rigid last. Blend the toe box to Toe0 when rigging. Toe1 and Toe2 stay enclosed.',
        'neck':'Neck / Head'},proportion_delta={'actual_bone_delta_m':0,'unbuilt_long_limb_variant_bilateral':alt},
        textures=['textures/harridan_color.png','textures/harridan_ao.png'],
        atlas=dict(size=[S,S],format='RGB8',base_color='sRGB',ao='linear data, Cycles CPU 40 samples',
        uv_charts=len(charts),minimum_gutter_px=10,nominal_px_per_m=density,face_scale=1.23,lens_scale=1.92),
        materials=[o.data.materials[0].name for o in objs],rigged=False,geometry_checks=dict(all_triangles=True,closed_components=True,single_connected_flight_suit=True,within_part_self_intersections=0,positive_triangle_areas=True,uv_rectangles_disjoint=True))
report=verify()
if study and study.startswith('v2_form'):
    preview()
    R.render_views(D,'harridan',views=('front','34front','side','back'),mode='matte',center_z=1.,ortho=2.4)
elif study: renderstudy(texture())


def compare():
    # Read only the reference constants. Importing the script would execute main().
    spec=ast.parse((H/'src/psyon_reference.py').read_text(encoding='utf-8-sig'))
    data={n.targets[0].id:ast.literal_eval(n.value) for n in spec.body
          if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
          and n.targets[0].id in ('PARTS','VAR_Y')}
    ghost=[]
    for fn,(x,y,z),tex,active in data['PARTS'].values():
        if not active: continue
        bpy.ops.wm.obj_import(filepath=str(ROOT/'reference/assets/mesh'/fn))
        o=bpy.context.selected_objects[0]
        o.scale=(1.3,)*3
        ghost.append((o,V((-x,-z,data['VAR_Y']+y))*1.3))
    scene,cam=R._setup('matte',768,2.4)
    for view,right in [('front',X),('side',Y)]:
        for o in objs: o.location=right*.582
        for o,base in ghost: o.location=base-right*.582
        R._shot(scene,cam,V((0,0,1)),R.VIEWS[view],D/('harridan_fit_'+view+'.png'))
    for o,base in ghost: bpy.data.objects.remove(o,do_unlink=True)
    for o in objs: o.location=V()
def finish():
    assert report['within_tolerance'] and 15000<=report['triangles_total']<=20000
    img=texture()
    G.export_fbx(str(H/'harridan.fbx'),objs)
    img.filepath='//textures/harridan_color.png'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.display.shading.color_type='TEXTURE'
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.type='SOLID'
            space.shading.color_type='TEXTURE'
            space.overlay.show_overlays=False
            space.region_3d.view_distance=3.12
            space.region_3d.view_location=V((0,0,1))
            space.region_3d.view_rotation=(-R.VIEWS['34front']).to_track_quat('-Z','Y')
            space.region_3d.view_perspective='ORTHO'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.save_as_mainfile(filepath=str(H/'harridan.blend'),relative_remap=False)
    (H/'harridan.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    for mode in ('textured','matte'):
        R.render_views(D,'harridan',mode=mode,center_z=1.0,ortho=2.4)
    R.turntable(D,'harridan',n=8,mode='textured',center_z=1.0,ortho=2.4)
    compare()

if not study: finish()


