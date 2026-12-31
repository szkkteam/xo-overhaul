"""Brute shield. Run Blender 5.3 -b --factory-startup -P <this file> [-- --model-only | -- --qa-only].
System python (numpy, scipy, shapely >=2.1, Pillow, OpenCV) handles planar CDT,
map painting and sheet assembly. Geometry is specified in millimetres, Xb/Zb.
The two faces are height fields joined at the perimeter. Every bevel is actual
geometry. No stacked shells, intersecting panels or hidden cell caps.
"""
import os, sys, json, math, subprocess, ast
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
TMP, MOD, TEX, REN = [ROOT / f for f in ('tmp','models','textures','renders')]
STEM = 'brute_shield_v2'
TMP=TMP/"v2"
for d in (TMP, MOD, TEX, REN): d.mkdir(exist_ok=True)
os.environ.update(TEMP=str(ROOT/"tmp"), TMP=str(ROOT/"tmp"), PYTHONDONTWRITEBYTECODE='1')
MAPS = ['basecolor','emission','metallic','ao']
N = 1024
def name(d): return STEM + ('_damaged' if d else '')
def safe(z): return 155 - .175*(z+50)
def mirror(p): return [(-x,z) for x,z in p[::-1]]
def oval(x,z,a,b,n=10):
    return [(x+a*math.cos(2*math.pi*i/n),z+b*math.sin(2*math.pi*i/n)) for i in range(n)]

# Wing roots, flanks and lower vanes surround a seventh, central crown cell.
wings=[
 [(31,386),(139,409),(244,372),(314,298),(319,214),(249,153),(120,193),(95,284)],
 [(112,159),(240,118),(326,171),(326,69),(288,-66),(145,-126),(99,-72),(115,9),(87,82)],
 [(73,-102),(133,-163),(275,-102),(254,-241),(200,-387),(65,-474),(34,-406),(35,-185)]]
crown=[(0,359),(60,287),(88,187),(56,102),(0,62),(-56,102),(-88,187),(-60,287)]
# Rims laid out as replaceable carapace scales.
crest=[(0,471),(99,467),(184,441),(228,457),(221,419),(150,428),(0,402),(-150,428),(-221,419),(-228,457),(-184,441),(-99,467)]
shoulder=[(242,402),(265,466),(353,520),(339,432),(390,346),(407,303),(381,219),(344,188),(339,298),(298,354)]
flank=[(401,194),(414,74),(383,-37),(344,-110),(318,-143),(320,-36),(346,71),(345,146)]
heel=[(349,-141),(329,-267),(266,-455),(205,-537),(93,-556),(72,-505),(216,-411),(283,-264),(295,-207)]
keel=[(0,-130),(25,-148),(14,-211),(14,-408),(51,-482),(44,-550),(-44,-550),(-51,-482),(-14,-408),(-14,-211),(-25,-148)]
hub=[(0,53),(58,67),(94,5),(75,-60),(0,-111),(-75,-60),(-94,5),(-58,67)]
# Each swept scale overhangs the root of the next. Third coordinate is
# half-depth at the outer wall. Narrow necks break up the luminous spine.
edge_spec=[(86,493,34),(165,469,31),(196,459,19),(232,474,18),
 (252,500,35),(367,548,37),(381,543,32),(365,441,31),
 (401,376,37),(430,310,38),(422,252,31),(398,208,15),
 (430,224,33),(429,74,37),(397,-39,33),(359,-114,16),
 (387,-97,32),(350,-276,37),(308,-356,32),(284,-385,14),
 (308,-379,32),(269,-512,36),(221,-572,32),(124,-583,30),
 (93,-578,16),(68,-620,31)]
edge=[(x,z) for x,z,h in edge_spec]
wall={(x,z):h for x,z,h in edge_spec}

class Mesh:
    def __init__(self):
        self.v=[]; self.lut={}; self.tri=[]; self.uv=[]; self.tags=[]
    def face(self,points,uv,tag):
        ids=[]
        for p in points:
            key=tuple(round(float(x),5) for x in p)
            if key not in self.lut:
                self.lut[key]=len(self.v); self.v.append([x/1000 for x in key])
            ids.append(self.lut[key])
        assert len(set(ids))==3,(points,tag)
        self.tri.append(ids); self.uv.append(uv); self.tags.append(tag)
    def quad(self,p,u,t):
        for abc in [(0,1,2),(0,2,3)]: self.face([p[i] for i in abc],[u[i] for i in abc],t)
    def data(self):
        return dict(v=self.v,f=self.tri,uv=self.uv,t=self.tags)

def plate(dmg):
    from shapely import Polygon, constrained_delaunay_triangles as cdt
    m=Mesh()
    right=edge.copy()
    if dmg:
        right[8:9]=[(388,398),(366,381),(374,366),(353,331),(387,335),(409,328)]
    rim=[(0,492)]+right+mirror(edge)
    def relief(p): return wall.get((abs(p[0]),p[1]),34 if p[0]==0 else 17)

    cells=[crown]+wings+[mirror(p) for p in wings]
    plates=[crest,shoulder,flank,heel,mirror(shoulder),mirror(flank),mirror(heel),keel,hub]
    if dmg:
        plates[1]=[(242,402),(265,466),(353,520),(339,432),(360,400),(338,379),(338,354),(300,371)]
        plates.append([(347,308),(386,310),(407,299),(381,219),(344,188)])
        plates[5]=mirror([(401,194),(414,74),(391,-7),(363,5),(349,-38),(366,-49),(344,-110),(318,-143),(320,-36),(346,71),(345,146)])
    def inset(p,w):
        q=Polygon(p).buffer(-w,join_style='mitre',mitre_limit=2.2)
        assert q.geom_type=='Polygon' and q.area>50,(p,w,q)
        return list(q.exterior.coords)[:-1]
    def xyz(p,h): return (p[0],-safe(p[1])-h,p[1])
    for back in (False,True):
        if back:
            # One forked power carrier behind the field, with four cast lobes.
            # The two left-hand lobes seat the flared struts.
            arm=[(66,136),(104,107),(96,66),(111,4),(96,-48),
                 (147,-122),(145,-166),(107,-184),(67,-158),(53,-117)]
            plates[8]=[(0,100)]+arm+[(0,-112)]+mirror(arm)
            cells[0]=crown[:3]+[(57,155),(0,121),(-57,155)]+crown[-2:]
            cells[2]=[(135,155),(240,118),(326,171),(326,69),(288,-66),(167,-111),
                      (121,-49),(137,7),(119,77)]
            cells[3]=[(58,-177),(115,-206),(164,-191),(275,-111)]+wings[2][3:]
            cells[5]=mirror(cells[2]); cells[6]=mirror(cells[3])
        def height(h): return 45+(-1 if back else 1)*h
        def uv(p): return ((766 if back else 258)+p[0]*.57,12+(p[1]+620)*.57)
        def fill(p,h,holes,tag):
            poly=Polygon(p,[q for q,_ in holes])
            if not poly.is_valid:
                from shapely.validation import explain_validity
                raise ValueError((tag,explain_validity(poly)))
            hh={tuple(a):height(b(a) if callable(b) else b) for q,b in [(p,h)]+holes for a in q}
            for f in cdt(poly).geoms:
                v=list(f.exterior.coords)[:3]
                m.face([xyz(a,hh[a]) for a in v],[uv(a) for a in v],tag)
        def slope(p,h,w,k,tag):
            q=inset(p,w); fill(p,h,[(q,k)],tag); return q
        # Rolled shoulder bevel, then a short return to the recessed web.
        def ridge(a):
            p=min(rim,key=lambda p:math.dist(a,p))
            return min(44,relief(p)+7)
        roll=slope(rim,relief,6,ridge,'roll')
        flat=slope(roll,ridge,5,20,'lip')
        envelope=Polygon(flat).buffer(-3,join_style='mitre')
        for i,p in enumerate(plates):
            if not envelope.contains(Polygon(p)):
                plates[i]=list(Polygon(p).intersection(envelope).simplify(.5).exterior.coords)[:-1]
        fill(flat,20,[(p,20) for p in cells+plates],'web')
        for i,p in enumerate(cells):
            q=slope(p,20,6,23,'socket')
            q=slope(q,23,10,6,'well')
            q=slope(q,6,5,5,'seal')
            fill(q,5,[],'cell'+str(i))
        for i,p in enumerate(plates):
            h=43 if i in (0,1,4) else 42 if i==8 else 40
            if back and i!=8: h-=4
            if dmg and i==9: h=29
            q=slope(p,20,5,29,'groove')
            if i!=8:
                top=Polygon(q).buffer(-(9 if i!=7 else 5),join_style='mitre')
                pieces=[list(a.exterior.coords)[:-1] for a in getattr(top,'geoms',[top]) if a.area>75]
                fill(q,29,[(a,h) for a in pieces],'edge')
                for a in pieces: fill(a,h,[],'panel'+str(i))
                continue
            q=slope(q,29,9,h,'edge')
            # Raised emitter at the heart, with different armour rings front and rear.
            if i==8:
                a=oval(0,-16,49 if back else 43,53 if back else 47,12)
                if back:
                    cover=oval(0,-16,76,75,12)
                    fill(q,h,[(cover,h)],'carrier')
                    cover=slope(cover,h,8,36,'steel')
                    fill(cover,36,[(a,h)],'red')
                else: fill(q,h,[(a,h)],'navy')
                a=slope(a,h,8,32,'alloy')
                a=slope(a,32,8,30,'groove')
                a=slope(a,30,6,40,'red' if not back else 'steel')
                fill(a,40,[],'reactor')
            
    distance=0; row=0; start=0
    for a,b in zip(rim,rim[1:]+rim[:1]):
        length=math.dist(a,b)
        if distance+length-start>1330: start=distance; row+=1
        assert row<4
        u=12+(distance-start)*.74; v=710+row*48
        m.quad([xyz(a,45-relief(a)),xyz(b,45-relief(b)),xyz(b,45+relief(b)),xyz(a,45+relief(a))],
               [(u,v),(u+length*.74,v),(u+length*.74,v+29),(u,v+29)],'rim')
        distance+=length
    return m.data()

def grip():
    # A continuous grip surface: the circular handhold transitions into
    # chamfered rectangular, flared pauldrons beyond the two knuckles.
    m=Mesh(); n=8
    # x, y, z, lateral and vertical radii, turn angle, finish of preceding band
    rings=[
       (-110,-178,-147,20,16,0,'steel'),(-110,-161,-159,27,28,0,'alloy'),
       (-110,-146,-165,31,34,0,'red'),(-110,-123,-168,32,37,0,'strut'),
       (-105,-60,-157,26,26,0,'strut'),(-104,-46,-156,25,25,0,'red'),
       (-104,-33,-154,22,22,0,'steel'),(-106,0,-147,15,15,0,'strut'),
       (-110,13,-147,14,14,0,'steel'),(-110,25.02,-142.02,13,13,45,'steel'),
       (-110,30,-130,13,13,90,'steel'),(-110,30,-109,14,14,90,'steel'),
       (-110,30,-102,13.5,13.5,90,'red'),(-110,30,58,13.5,13.5,90,'wrap'),
       (-110,30,65,14,14,90,'red'),(-110,30,75,13,13,90,'steel'),
       (-88,25.02,87.02,13,13,135,'steel'),(-63,13,92,13,13,180,'steel'),
       (-63,-10,94,15,17,180,'strut'),(-63,-32,98,21,21,180,'steel'),
       (-63,-46,101,25,24,180,'red'),(-63,-85,107,30,31,180,'strut'),
       (-63,-100,107,30,31,180,'strut'),(-63,-112,103,26,27,180,'red'),
       (-63,-128,92,20,16,180,'alloy')]
    u=12
    for j,(cx,y,z,rx,rz,deg,tag) in enumerate(rings):
        t=math.radians(deg)
        def section(a):
            c,b=math.cos(a),math.sin(a)
            if j<8 or j>17:
                c,b=(math.copysign(abs(v)**.49,v) for v in (c,b))
            return (cx+rx*c,y-rz*math.sin(t)*b,z+rz*math.cos(t)*b)
        ring=[section(a) for a in np.arange(n)*math.tau/n]
        if j<=10: assert max(p[2] for p in ring)<=-130
        if j>=15: assert min(p[2] for p in ring)>=75
        if j in (0,len(rings)-1):
            ring=[(xx,-safe(zz)-3.4,zz) for xx,yy,zz in ring]
        if j:
            w=u+math.dist((cx,y,z),rings[j-1][:3])*1.15
            for i in range(n):
                k=(i+1)%n; v=908+i*12
                band='chamfer' if tag=='strut' and i%2==1 else tag
                m.quad([prev[i],prev[k],ring[k],ring[i]],[(u,v),(u,v+12),(w,v+12),(w,v)],band)
            u=w
        prev=ring
    assert u<1012
    return m.data()

def generate():
    data={'grip':grip()}
    for d in (0,1):
        data['shield_'+('damaged' if d else 'undamaged')]=plate(d)
    for k,m in data.items(): print(k,len(m['f']),flush=True)
    (TMP/'mesh.json').write_text(json.dumps(data))

def paint():
    import cv2
    from scipy.ndimage import distance_transform_edt as edt
    from PIL import Image
    data=json.loads((TMP/'mesh.json').read_text())
    for d in (0,1):
        m=data['shield_'+('damaged' if d else 'undamaged')]; grip=data['grip']
        rng=np.random.default_rng(413)
        y,x=np.mgrid[0:N,0:N].astype('f')+.5
        X=(x-np.where(x>512,766,258))/.57; Z=(y-12)/.57-620
        tags={}; idx=np.zeros((N,N),np.uint8)
        world=np.zeros((N,N,3),np.float32)
        for obj in (m,grip):
            verts=np.array(obj['v'])*1000
            for uv,f,t in zip(obj['uv'],obj['f'],obj['t']):
                p=np.array(uv); a,b=np.floor(p.min(0)).astype(int); c,e=np.ceil(p.max(0)).astype(int)
                assert a>=0 and b>=0 and c<N and e<N
                r=np.s_[b:e,a:c]; w=np.linalg.inv(np.column_stack([p,np.ones(3)]))
                weights=x[r][...,None]*w[0]+y[r][...,None]*w[1]+w[2]
                hit=weights.min(2)>=-1e-6
                idx[r][hit]=tags.setdefault(t,len(tags)+1)
                if t=='rim': world[r][hit]=weights[hit]@verts[f]
        def mask(t): return idx==tags.get(t,255)
        def noise(n):
            return cv2.resize(rng.standard_normal((n,n)).astype('f'),(N,N),interpolation=cv2.INTER_CUBIC)
        fine=noise(1024); med=noise(250); mott=noise(65); coarse=noise(16)
        grain=fine*2.5+med*2.1+mott*2.5+coarse*2.8
        ao=np.load(TMP/f'ao{d}.npy')
        ao=cv2.bilateralFilter(ao.copy(),7,.18,2).clip(.16,1)
        al=np.zeros((N,N,3),np.float32); em=al.copy()
        met=np.full((N,N),.31); gloss=np.full_like(met,.44)
        def coat(k,col,metal=.28,smooth=.43):
            al[k]=col; met[k]=metal; gloss[k]=smooth
        def glow(k,col,power=1):
            em[k]=np.asarray(col)*power
        colors={'strut':(56,69,99),'chamfer':(97,112,139),'roll':(97,111,139),'lip':(48,57,79),'web':(43,49,66),'socket':(83,101,128),'well':(38,49,78),
            'seal':(39,66,106),'groove':(39,44,55),'edge':(79,92,121),'navy':(48,57,84),
            'alloy':(145,154,168),'carrier':(54,63,92),'steel':(81,92,115),'wrap':(43,45,57),'rim':(44,52,70)}
        for t,col in colors.items(): coat(mask(t),col)
        for i in range(10):
            k=mask('panel'+str(i))
            coat(k,np.array((49,57,83))+[7,0,4,-3,0,4,-3,7,0,5][i])
        red=mask('red')|((mask('panel1')|mask('panel4'))&(Z+.48*(abs(X)-324)>372)&(Z+.48*(abs(X)-324)<449))
        # Oblique red vambraces and forward-facing heart bezel.
        red|=(mask('panel2')|mask('panel5'))&(abs(Z+0.93*(abs(X)-358)-44)<24)
        red|=mask('navy')
        # Dark undercuts where each carapace scale tucks beneath its neighbour.
        for pair,base in [((1,4),307),((2,5),71),((3,6),-345)]:
            k=mask('panel'+str(pair[0]))|mask('panel'+str(pair[1]))
            sweep=(Z-base)+.58*(abs(X)-345)
            al[k]+=(16*np.exp(-((sweep[k]-35)/48)**2)-11*np.exp(-((sweep[k]+45)/32)**2))[:,None]
        # The lower spine has two overlapping bands instead of a spear tip.
        k=mask('panel7')
        al[k]+=((Z[k]<-451)*13-(abs(Z[k]+449)<6)*28)[:,None]
        radial=np.minimum(np.hypot(abs(X)-63,Z-92),np.hypot(abs(X)-110,Z+147))
        red|=mask('carrier')&(radial<25)
        coat(mask('carrier')&(radial>=25)&(radial<32),(124,133,147))
        glow(mask('carrier')&(X>0)&(radial<15),(38,153,176) if not d else (166,42,19))
        coat(red,(210,48,38),.17,.65)
        # Hand-painted contact shade and curved specular line in the lacquer.
        rd=edt(red)
        al[red]+=((np.minimum(rd[red],9)-4)*4)[:,None]
        al[red]+=np.exp(-((rd[red]-2.3)**2)/1.9)[:,None]*np.array([48,54,46])
        # Tapered bands of reflected sky on the broad armour.
        glint=np.exp(-((Z-.48*abs(X)+569)/23)**2)
        al[mask('panel3')|mask('panel6')]+=glint[mask('panel3')|mask('panel6')][:,None]*np.array([15,17,22])
        # Anodised centre stripe and pale scuffs follow the ridges of the scales.
        plates=np.isin(idx,[v for t,v in tags.items() if t.startswith('panel')])
        pa=edt(plates)
        al[plates]+=((np.minimum(pa[plates],14)-6)*1.6)[:,None]
        # Intermittent abrasion gathers on raised edges.
        edgewear=mask('roll')|mask('edge')|mask('lip')|mask('socket')
        wear=(edt(edgewear)<1.5)&edgewear
        al+=np.maximum(0,(med+fine*.45+mott*.8+.4)*24)[:,:,None]*wear[:,:,None]
        al+=(grain+Z.clip(-620,520)*.011)[:,:,None]
        al*=((.42+.58*ao)[:,:,None])
        # Directional wear. Raised ridges reveal the lighter alloy under the dye.
        exposed=(edgewear & ((med+.37*fine+.42*mott)>1.3))
        al[exposed]+=np.array([23,22,18])
        gloss+=.03*med+.018*fine
        # Vented, stepped side plates. Strips remain visible from a grazing angle.
        k=mask('rim')
        rx,ry,rz=world.transpose(2,0,1); side=-ry-safe(rz)
        ax=abs(rx); ds=abs(side-45)
        seam=rz+.54*(ax-380)+.31*(side-45)
        coat(k,(65,77,104))
        coat(k&(ds>24),(89,104,132))
        coat(k&(ds<15),(38,43,59))
        cut=(abs(seam-215)<13)|(abs(seam+119)<14)|(abs(seam+427)<13)
        coat(k&cut,(40,45,59))
        clamp=k&(((seam>377)&(seam<435)&(ax>330))|((seam<-191)&(seam>-233))|
                 ((ax>201)&(ax<246)&(rz>442)))
        coat(clamp,(192,46,38),.16,.65)
        line=k&(ds<9)&~cut&~clamp&((rz>450)|((rz<348)&(rz>-117))|((rz<-240)&(rz>-470)))
        if d: line&=(rx<70)&((rz<0)|(rz>465))&((rx<-184)|(rx>-105))
        glow(line,(34,171,187),.57 if d else 1)
        coat(line,(38,100,132))
        al[k]+=grain[k,None]
        dead=(1,3,5,0) if d else ()
        cracks=np.zeros(idx.shape,np.uint8)
        for j in range(7):
            k=mask('cell'+str(j))
            dist=edt(k); D=dist[k]
            level=[0,0,.82,0,.50,0,.66][j] if d else 1
            if j in dead:
                for back in (False,True):
                    b=k&((x>512)==back); yy,xx=np.where(b)
                    origin=np.array([xx.mean()+rng.uniform(-10,10),yy.mean()+rng.uniform(-12,12)])
                    for a in np.arange(8)*math.pi/4+rng.normal(0,.15,8):
                        pts=[origin.astype(int)]
                        for it in range(12):
                            turn=a+rng.uniform(-.58,.58)
                            pts.append((pts[-1]+rng.uniform(6,14)*np.array([math.cos(turn),math.sin(turn)])).round().astype(int))
                            if it in (2,4,6):
                                v=turn+rng.choice([-1,1])*.83
                                cv2.line(cracks,pts[-1],(pts[-1]+23*np.array([math.cos(v),math.sin(v)])).astype(int),175,1,cv2.LINE_AA)
                        cv2.polylines(cracks,[np.int32(pts)],False,255,1,cv2.LINE_AA)
                coat(k,(45,63,79),.15,.26)
                al[k]+=(grain[k]*1.25+np.exp(-D/5)*23)[:,None]
            else:
                # A broad charge pool behind a cobalt moat, with a refracted
                # inner crescent. Normalise each face separately (rear sockets differ).
                for back in (False,True):
                    b=k&((x>512)==back)
                    D=dist[b]; p=X[b]; q=Z[b]
                    # Smoothed distance softens the medial ridges of concave cells.
                    w=cv2.GaussianBlur(dist.astype('f'),(0,0),4)[b]
                    r=(w/w.max()).clip(0,1)
                    ramp=np.clip((D-1)/13,0,1)
                    ramp=ramp*ramp*(3-2*ramp)
                    arc=np.exp(-((D-6.2-1.6*np.cos(q*.042+p*.025))/1.55)**2)
                    arc*=.48+.52*np.cos(q*.029+p*.034+j)
                    lens=np.exp(-((r-.99)/.35)**2)
                    surf=.5+.5*np.sin(.052*q+.032*p+2.7*r+j)
                    fil=np.exp(-((r-.48-.11*surf)/.033)**2)*surf
                    field=.49*ramp+.39*lens+.095*surf*ramp+.20*arc+.084*fil
                    field=np.clip(field+.013*mott[b],0,1)
                    if d:
                        field*=np.clip(.85+.17*np.sin(q*.24+.085*p)+.09*coarse[b],.5,1.04)
                    al[b]=np.stack([38+16*lens,45+59*field,86+45*field],1)*max(.48,level)
                    gloss[b]=.58; met[b]=.04
                    em[b]=np.stack([6+83*lens+35*arc,28+154*field,
                                    82+101*field**.64+9*arc],1)*level
        if d:
            deadmask=np.isin(idx,[tags['cell'+str(i)] for i in dead])
            cw=(cracks/255)*deadmask
            al+=((np.roll(cw,1,0)*170-cw*135)[:,:,None])
            for px,pz,r in [(351,355,105),(-348,-67,94),(139,-279,95),(-170,62,80)]:
                burn=np.clip(1.35-np.hypot(X-px,Z-pz)/r+.16*mott+.14*med,0,1)
                soot=burn*(y<693)*(1-.56*deadmask)
                al=al*(1-soot[:,:,None])+(np.array([40,38,38])+grain[:,:,None])*soot[:,:,None]
                gloss*=1-.8*soot; em*=1-soot[:,:,None]
        k=mask('reactor')
        coat(k,(41,104,126) if not d else (157,62,26),.05,.68)
        glow(k,(91,179,187) if not d else (183,56,7))
        # Warm point of maximum charge and a halo of cold light on the sockets.
        ds=edt(~(em[:,:,1]>56))
        al+=np.exp(-ds[:,:,None]/6)*np.array([0,16,19])
        al=np.maximum(al,38)
        metallic=np.dstack([met,met,met,gloss.clip(.08,.82)])*255
        pad=edt(idx==0,return_distances=False,return_indices=True)
        for t,arr in zip(MAPS,[al,em,metallic,ao*255]):
            rgba=arr[tuple(pad)][::-1].clip(0,255).round().astype('uint8')
            Image.fromarray(rgba).save(TEX/(name(d)+'_'+t+'.png'))

def sheet():
    from PIL import Image,ImageDraw,ImageFont
    sheet=Image.new('RGB',(1920,1280),(25,31,42))
    small=Image.new('RGB',(480,140),(74,81,94))
    for d in (0,1):
        for i in range(4):
            im=Image.open(TMP/f'view{d}{i}.png').convert('RGBA')
            box=im.getbbox(); im=im.crop(box)
            th=im.copy(); th.thumbnail((114,60),Image.Resampling.LANCZOS)
            small.paste(th,(60+120*i-th.width//2,35+70*d-th.height//2),th)
            im.thumbnail((443,565),Image.Resampling.LANCZOS)
            if i==3: im=im.resize((440,round(440*im.height/im.width)),Image.Resampling.LANCZOS)
            grad=np.linspace(0,1,638)[:,None,None]
            bg=(np.array([86,94,110])*(1-grad)+np.array([44,51,65])*grad)
            tile=Image.fromarray(np.repeat(bg.astype('uint8'),478,1))
            tile.paste(im,((478-im.width)//2,(638-im.height)//2),im)
            sheet.paste(tile,(480*i+1,640*d+1))
    sheet.save(REN/(STEM+'_views.png')); small.save(TMP/'thumb.png')

def external(mode):
    subprocess.run(['python',str(Path(__file__).resolve()),mode],check=True)

def build():
    import bpy,bmesh
    from mathutils import Vector
    sys.path.insert(0,str(ROOT.parents[3]/'tools/art/blender'))
    import _game
    external('geo')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=20
    s.cycles.seed=5; s.render.bake.margin=6; s.render.bake.margin_type='EXTEND'
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new('Studio'); s.world.use_nodes=True
    if hasattr(s.world,'light_settings'): s.world.light_settings.distance=.16
    data=json.loads((TMP/'mesh.json').read_text())
    obs={}; info={}
    for k,g in data.items():
        me=bpy.data.meshes.new(k); me.from_pydata(g['v'],[],g['f']); me.update()
        ob=bpy.data.objects.new(k,me); s.collection.objects.link(ob); obs[k]=ob
        uv=me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',(np.array(g['uv'],np.float32)/1024).ravel())
        bm=bmesh.new(); bm.from_mesh(me)
        if k=='grip': bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        else:
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            assert all(e.is_manifold for e in bm.edges)
            assert bm.calc_volume(signed=True)>0
        bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(47))
        _game.apply_mod(ob,'WEIGHTED_NORMAL',keep_sharp=True,mode='FACE_AREA',weight=55)
        xyz=np.array(g['v']); depth=-xyz[:,1]-safe(xyz[:,2]*1000)/1000
        info[k]=dict(tris=len(me.polygons),min_m=xyz.min(0).round(6).tolist(),max_m=xyz.max(0).round(6).tolist())
        if k!='grip':
            assert depth.min()>=0 and depth.max()<=.09
            info[k]['offset_from_safe_plane_m']=[round(depth.min(),6),round(depth.max(),6)]
        assert all(len(p.vertices)==3 for p in me.polygons)
    assert 2000<=info['grip']['tris']+info['shield_undamaged']['tris']<=3500 and info['shield_damaged']['tris']<=3500
    grip=obs['grip']; plates=[obs['shield_undamaged'],obs['shield_damaged']]
    for d,ob in enumerate(plates):
        mat=bpy.data.materials.new(name(d)); mat.use_nodes=True; ob.data.materials.append(mat)
        if d==0: grip.data.materials.append(mat)
        else: grip.data.materials[0]=mat
        nt=mat.node_tree; slot=nt.nodes.new('ShaderNodeTexImage')
        im=bpy.data.images.new('occlusion',N,N,alpha=False,float_buffer=True)
        im.colorspace_settings.name='Non-Color'; slot.image=im; nt.nodes.active=slot
        bpy.ops.object.select_all(action='DESELECT')
        plates[1-d].hide_render=True; ob.hide_render=False; ob.select_set(True); grip.select_set(True)
        bpy.context.view_layer.objects.active=ob
        bpy.ops.object.bake(type='AO',margin=6,use_clear=True)
        px=np.empty(N*N*4,np.float32); im.pixels.foreach_get(px)
        np.save(TMP/f'ao{d}.npy',px.reshape(N,N,4)[:,:,0])
        nt.nodes.remove(slot); bpy.data.images.remove(im)
    grip.data.materials[0]=plates[0].data.materials[0]
    external('paint')
    for d,ob in enumerate(plates):
        mat=ob.data.materials[0]; nt=mat.node_tree; bs=nt.nodes.get('Principled BSDF')
        for i,(suffix,key) in enumerate(zip(MAPS,['Base Color','Emission Color','Metallic',None])):
            node=nt.nodes.new('ShaderNodeTexImage'); node.location=(-730,340-330*i)
            img=bpy.data.images.load(str(TEX/(name(d)+'_'+suffix+'.png'))); node.image=img
            if i>=2: img.colorspace_settings.name='Non-Color'
            if key: nt.links.new(node.outputs[0],bs.inputs[key])
            if i==2:
                img.alpha_mode='CHANNEL_PACKED'
                minus=nt.nodes.new('ShaderNodeMath'); minus.operation='SUBTRACT'
                minus.inputs[0].default_value=1; minus.location=(-385,-310)
                nt.links.new(node.outputs[1],minus.inputs[1]); nt.links.new(minus.outputs[0],bs.inputs['Roughness'])
            if i==3: node.label='AO • baked into paint at reduced strength'
        bs.inputs['Emission Strength'].default_value=1.5
    for ob in plates: ob.hide_render=False
    _game.export_fbx(MOD/(STEM+'.fbx'),list(obs.values()))
    report=dict(objects=info,textures=[name(d)+'_'+t+'.png' for d in (0,1) for t in MAPS])
    (MOD/(STEM+'.json')).write_text(json.dumps(report,indent=2))
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.27,.34,1)
    for rot,power in [((42,-25,-28),2.15),((126,12,164),1.6),((56,0,105),1.05)]:
        light=bpy.data.lights.new('Softbox','SUN'); light.energy=power; light.angle=.43
        ob=bpy.data.objects.new('Softbox',light); s.collection.objects.link(ob)
        ob.rotation_euler=[math.radians(x) for x in rot]
    cam=bpy.data.objects.new('Product',bpy.data.cameras.new('Product'))
    s.collection.objects.link(cam); s.camera=cam; cam.data.type='ORTHO'
    s.render.film_transparent=True; s.cycles.samples=16; s.cycles.use_denoising=True
    s.render.resolution_percentage=100; s.render.resolution_x=510; s.render.resolution_y=650
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    for d in (0,1):
        plates[d].hide_render=False; plates[1-d].hide_render=True
        for i,angle in enumerate([(0,-1,0),(.27,1,.12),(.85,-1,.78),(0,-.02,1)]):
            target=Vector((0,-.18,-.035))
            cam.location=target+Vector(angle)*4
            cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
            cam.data.ortho_scale=[1.33,1.33,1.55,1.22][i]
            s.render.filepath=str(TMP/f'view{d}{i}.png')
            bpy.ops.render.render(write_still=True)
    external('sheet')
    plates[1].hide_render=True; plates[1].hide_set(True); plates[0].hide_render=False
    bpy.ops.object.select_all(action='DESELECT'); plates[0].select_set(True)
    bpy.context.view_layer.objects.active=plates[0]
    cam.location=Vector((0,-4,-.035)); cam.rotation_euler=(Vector((0,1,0))).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=1.33; s.render.filepath='//../tmp/studio.png'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active; space.clip_start=.001; space.region_3d.view_distance=1.8
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.region_3d.view_perspective='ORTHO'; space.shading.color_type='TEXTURE'
    bpy.context.preferences.filepaths.save_version=0
    for img in bpy.data.images:
        if img.source=='FILE' and img.filepath and img.filepath.endswith('.png'):
            img.filepath='//../textures/'+Path(img.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(MOD/(STEM+'.blend')),relative_remap=False)
    if '--model-only' not in sys.argv: qa()

def qa():
    import bpy
    report=json.loads((MOD/(STEM+'.json')).read_text())
    report['key_totals_body_pistol_arm']={}
    for d,state in enumerate(('undamaged','damaged')):
        args=[bpy.app.binary_path,'--background','--factory-startup','--python-exit-code','1','--python']
        fbx=str(MOD/(STEM+'.fbx'))
        log=subprocess.check_output(args+[str(ROOT/'src/check_fit.py'),'--',fbx,'^shield_'+state],text=True)
        (TMP/f'fit_{state}.txt').write_text(log)
        totals=[ast.literal_eval(l.split('poses ')[1]) for l in log.splitlines() if 'TOTAL key poses' in l]
        print(totals,flush=True); assert len(totals)==2 and not any(a or b or c for k,a,b,c in totals)
        report['key_totals_body_pistol_arm'][state]={k:[a,b,c] for k,a,b,c in totals}
        subprocess.run(args+[str(ROOT/'src/pose_render.py'),'--',fbx,str(REN/(STEM+'_poses'+('_damaged' if d else '')+'.png')),'--state',state,'--tex',str(TEX/name(d))],check=True)
    (MOD/(STEM+'.json')).write_text(json.dumps(report,indent=2))
    if (ROOT/'tmp/view00.png').is_file(): external('compare')

def compare():
    # Keep raw camera coordinates for both rows. Do not fit each object to
    # its own box, which would mask changes to the width of the shoulders.
    from PIL import Image,ImageDraw,ImageFont
    sheet=Image.new('RGB',(2020,1190),'#1a2230')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
    label=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
    for x,txt in [(26,'BRUTE    /    ENERGY SHIELD'),(444,'REAR'),(848,'DAMAGED'),(1266,'TOP   /   IDLE   /   GAME CAMERA'),(1818,'60 PX')]:
        draw.text((x,14),txt,font=font,fill='#c0d0e2')
    for row,src in enumerate((ROOT/'tmp',TMP)):
        y=56+row*566
        draw.rectangle((12,y,2007,y+550),fill='#404958')
        draw.text((25,y+9),'V'+str(row+1),font=font,fill='#7ee1f1')
        for x,key in [(18,'00'),(420,'01'),(822,'10')]:
            im=Image.open(src/f'view{key}.png').convert('RGBA')
            im=im.resize((410,523),Image.Resampling.LANCZOS)
            sheet.paste(im,(x,y+18),im)
        im=Image.open(src/'view03.png').convert('RGBA').crop((0,184,510,436))
        sheet.paste(im,(1250,y+2),im)
        poses=Image.open(REN/f'brute_shield_v{row+1}_poses.png').convert('RGB')
        sheet.paste(poses.crop((95,35,355,375)).resize((217,284),Image.Resampling.LANCZOS),(1252,y+255))
        sheet.paste(poses.crop((56,879,404,1219)).resize((291,284),Image.Resampling.LANCZOS),(1475,y+255))
        for j,(key,txt) in enumerate([('00','Intact'),('10','Damaged'),('02','Oblique'),('01','Rear')]):
            im=Image.open(src/f'view{key}.png').convert('RGBA')
            im=im.crop(im.getbbox()); im.thumbnail((92,60),Image.Resampling.LANCZOS)
            sheet.paste(im,(1888-im.width//2,y+38+j*128),im)
            draw.text((1888,y+108+j*128),txt,anchor='mt',font=label,fill='#d1dae4')
    sheet.save(REN/'brute_shield_before_after.png')
    sheet.thumbnail((1250,850),Image.Resampling.LANCZOS)
    sheet.save(TMP/'compare_small.png')

if __name__=='__main__':
    if 'bpy' in sys.modules or '--background' in sys.argv or '-b' in sys.argv:
        if '--qa-only' in sys.argv: qa()
        else: build()
    else: {'geo':generate,'paint':paint,'sheet':sheet,'compare':compare}[sys.argv[1]]()

