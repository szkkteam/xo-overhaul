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
STEM = 'brute_shield_v1'
for d in (TMP, MOD, TEX, REN): d.mkdir(exist_ok=True)
os.environ.update(TEMP=str(TMP), TMP=str(TMP), PYTHONDONTWRITEBYTECODE='1')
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
crest=[(0,488),(111,466),(188,442),(242,473),(229,420),(153,427),(0,403),(-153,427),(-229,420),(-242,473),(-188,442),(-111,466)]
shoulder=[(246,405),(267,484),(320,518),(316,442),(377,346),(404,267),(384,150),(346,112),(341,292),(304,350)]
flank=[(399,132),(404,49),(365,-129),(336,-220),(295,-250),(309,-63),(345,55)]
heel=[(320,-254),(297,-352),(267,-465),(212,-549),(86,-594),(73,-508),(213,-411),(274,-283)]
keel=[(0,-122),(37,-145),(19,-214),(17,-411),(44,-487),(0,-570),(-44,-487),(-17,-411),(-19,-214),(-37,-145)]
hub=[(0,53),(58,67),(94,5),(75,-60),(0,-111),(-75,-60),(-94,5),(-58,67)]
edge=[(92,492),(181,467),(244,493),(323,548),(337,548),(339,457),(401,354),(426,279),(416,180),(427,98),(425,36),(389,-141),(352,-234),(353,-270),(312,-381),(277,-504),(234,-568),(165,-601),(79,-620)]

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
        right[5:6]=[(372,401),(354,365),(364,355),(355,331),(387,335),(406,317)]
    rim=[(0,501)]+right+mirror(edge)
    cells=[crown]+wings+[mirror(p) for p in wings]
    plates=[crest,shoulder,flank,heel,mirror(shoulder),mirror(flank),mirror(heel),keel,hub]
    if dmg:
        plates[1]=[(246,405),(267,484),(320,518),(316,442),(353,389),(337,364),(344,338),(332,318),(302,360)]
        plates.append([(347,308),(386,310),(404,267),(384,150),(346,112)])
        plates[5]=mirror([(399,132),(404,49),(383,-60),(354,-42),(349,-88),(372,-99),(365,-129),(336,-220),(295,-250),(309,-63),(345,55)])
    def inset(p,w):
        q=Polygon(p).buffer(-w,join_style='mitre',mitre_limit=2.2)
        assert q.geom_type=='Polygon' and q.area>50,(p,w,q)
        return list(q.exterior.coords)[:-1]
    def xyz(p,h): return (p[0],-safe(p[1])-h,p[1])
    for back in (False,True):
        if back:
            # One forked power carrier behind the field, with four cast lobes.
            # The two left-hand lobes terminate the open grip tubes.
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
            hh={tuple(a):height(b) for q,b in [(p,h)]+holes for a in q}
            for f in cdt(poly).geoms:
                v=list(f.exterior.coords)[:3]
                m.face([xyz(a,hh[a]) for a in v],[uv(a) for a in v],tag)
        def slope(p,h,w,k,tag):
            q=inset(p,w); fill(p,h,[(q,k)],tag); return q
        flat=slope(rim,11,9,20,'lip')
        fill(flat,20,[(p,20) for p in cells+plates],'web')
        for i,p in enumerate(cells):
            q=slope(p,20,6,23,'socket')
            q=slope(q,23,10,9,'well')
            q=slope(q,9,5,8,'seal')
            fill(q,8,[],'cell'+str(i))
        for i,p in enumerate(plates):
            h=42 if i in (0,1,4,8) else 38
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
        m.quad([xyz(a,34),xyz(b,34),xyz(b,56),xyz(a,56)],
               [(u,v),(u+length*.74,v),(u+length*.74,v+29),(u,v+29)],'rim')
        distance+=length
    return m.data()

def grip():
    # Open bracket ends terminate inside the plate. Cross sections follow the
    # tangent around both elbows. The straight bar is 27 mm in diameter.
    m=Mesh(); n=12
    rings=[(-safe(-147)-3.4,-147,16,0),(-116,-147,16,0),(-100,-147,14,0),
           (13,-147,14,0),(25.02,-142.02,13,45),(30,-130,13,90),(30,-109,14,90),
           (30,-102,13.5,90),(30,58,13.5,90),(30,65,14,90),(30,75,13,90),
           (25.02,87.02,13,135),(13,92,13,180),(-85,92,14,180),(-101,92,16,180),(-safe(92)-3.4,92,15,180)]
    u=12
    for j,(y,z,r,deg) in enumerate(rings):
        t=math.radians(deg)
        cx=(-110 if j<=10 else (-88 if j==11 else -63))
        ring=[(cx+r*math.cos(a),y-r*math.sin(t)*math.sin(a),z+r*math.cos(t)*math.sin(a)) for a in np.arange(n)*math.tau/n]
        if j<=5: assert max(p[2] for p in ring)<=-130
        if j>=10: assert min(p[2] for p in ring)>=75
        if j in (0,len(rings)-1):
            ring=[(xx,-safe(zz)-3.4,zz) for xx,yy,zz in ring]
        if j:
            w=u+math.dist((y,z),rings[j-1][:2])*1.22
            for i in range(n):
                k=(i+1)%n; v=908+i*8
                m.quad([prev[i],prev[k],ring[k],ring[i]],[(u,v),(u,v+8),(w,v+8),(w,v)],
                       'wrap' if j==8 else 'red' if j in (2,7,9,14) else 'steel')
            u=w
        prev=ring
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
        grain=fine*3.5+med*2.7+mott*3.0+coarse*2.2
        ao=np.load(TMP/f'ao{d}.npy')
        ao=cv2.bilateralFilter(ao.copy(),7,.18,2).clip(.16,1)
        al=np.zeros((N,N,3),np.float32); em=al.copy()
        met=np.full((N,N),.31); gloss=np.full_like(met,.44)
        def coat(k,col,metal=.28,smooth=.43):
            al[k]=col; met[k]=metal; gloss[k]=smooth
        def glow(k,col,power=1):
            em[k]=np.asarray(col)*power
        colors={'lip':(72,85,110),'web':(43,49,66),'socket':(87,106,131),'well':(42,65,84),
            'seal':(47,106,126),'groove':(39,44,55),'edge':(79,92,121),'navy':(48,57,84),
            'alloy':(145,154,168),'carrier':(54,63,92),'steel':(81,92,115),'wrap':(43,45,57),'rim':(44,52,70)}
        for t,col in colors.items(): coat(mask(t),col)
        for i in range(10):
            k=mask('panel'+str(i))
            coat(k,np.array((49,57,83))+[7,0,4,-3,0,4,-3,7,0,5][i])
        red=mask('red')|((mask('panel1')|mask('panel4'))&(Z>354)&(Z<454))
        # Oblique red vambraces and forward-facing heart bezel.
        red|=(mask('panel2')|mask('panel5'))&(abs(Z+0.93*(abs(X)-358)+109)<28)
        red|=mask('navy')
        radial=np.minimum(np.hypot(abs(X)-63,Z-92),np.hypot(abs(X)-110,Z+147))
        red|=mask('carrier')&(radial<25)
        coat(mask('carrier')&(radial>=25)&(radial<32),(124,133,147))
        glow(mask('carrier')&(X>0)&(radial<15),(36,232,248) if not d else (210,42,19))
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
        edgewear=mask('edge')|mask('lip')|mask('socket')
        wear=(edt(edgewear)<1.5)&edgewear
        al+=np.maximum(0,(med+fine*.45+mott*.8+.4)*32)[:,:,None]*wear[:,:,None]
        al+=(grain+Z.clip(-620,520)*.011)[:,:,None]
        al*=((.42+.58*ao)[:,:,None])
        # Directional wear. Raised ridges reveal the lighter alloy under the dye.
        exposed=(edgewear & ((med+.37*fine+.42*mott)>1.3))
        al[exposed]+=np.array([23,22,18])
        gloss+=.03*med+.018*fine
        # A continuous hot filament follows the edge around the shield.
        k=mask('rim')
        rx,ry,rz=world.transpose(2,0,1); side=-ry-safe(rz)
        line=k&(abs(side-45)<7)&((rz>423)|((rz<309)&(rz>5))|((rz<-240)&(rz>-445)))
        clamp=k&(abs(rx)>315)&(rz>351)&(rz<452)
        coat(clamp,(184,46,39),.16,.65); line&=~clamp
        if d: line&=(rx<70)&((rz<0)|(rz>465))&((rx<-184)|(rx>-105))
        glow(line,(39,254,255),.59 if d else .98)
        coat(line,(35,151,179))
        dead=(1,3,5,0) if d else ()
        cracks=np.zeros(idx.shape,np.uint8)
        for j in range(7):
            k=mask('cell'+str(j))
            dist=edt(k); D=dist[k]
            level=[.05,0,.69,0,.44,0,.56][j] if d else 1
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
                coat(k,(24,98,138),.04,.56)
                core=(D/D.max())**1.55
                p=X[k]; q=Z[k]
                # Fine interference contours underneath a smooth, hot plasma pool.
                ripple=np.sin(.39*D+.7*np.sin(.048*q+.014*p))**12
                power=.34+.76*np.exp(-D/5)+.72*core+.06*ripple+.018*med[k]+.028*mott[k]
                if d: power*=.88+.11*np.sin(Z[k]*.26+.09*X[k])+.13*coarse[k]
                em[k]=np.stack([10+153*np.exp(-D/2.5)+130*core,282*power,308*power**.72],1)*level
                al[k]*=max(.38,level)
        if d:
            deadmask=np.isin(idx,[tags['cell'+str(i)] for i in dead])
            cw=(cracks/255)*deadmask
            al+=((np.roll(cw,1,0)*143-cw*116)[:,:,None])
            for px,pz,r in [(351,355,105),(-348,-67,94),(139,-279,95),(-170,62,80)]:
                burn=np.clip(1.35-np.hypot(X-px,Z-pz)/r+.16*mott+.14*med,0,1)
                soot=burn*(y<693)*(1-.56*deadmask)
                al=al*(1-soot[:,:,None])+(np.array([40,38,38])+grain[:,:,None])*soot[:,:,None]
                gloss*=1-.8*soot; em*=1-soot[:,:,None]
        k=mask('reactor')
        coat(k,(41,187,209) if not d else (213,73,26),.05,.68)
        glow(k,(103,255,255) if not d else (255,64,7))
        # Warm point of maximum charge and a halo of cold light on the sockets.
        ds=edt(~(em[:,:,1]>56))
        al+=np.exp(-ds[:,:,None]/6)*np.array([0,31,42])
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
        print(totals,flush=True); assert len(totals)==2 and not any(a or b for k,a,b,c in totals)
        report['key_totals_body_pistol_arm'][state]={k:[a,b,c] for k,a,b,c in totals}
        subprocess.run(args+[str(ROOT/'src/pose_render.py'),'--',fbx,str(REN/(STEM+'_poses'+('_damaged' if d else '')+'.png')),'--state',state,'--tex',str(TEX/name(d))],check=True)
    (MOD/(STEM+'.json')).write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    if 'bpy' in sys.modules or '--background' in sys.argv or '-b' in sys.argv:
        if '--qa-only' in sys.argv: qa()
        else: build()
    else: {'geo':generate,'paint':paint,'sheet':sheet}[sys.argv[1]]()

