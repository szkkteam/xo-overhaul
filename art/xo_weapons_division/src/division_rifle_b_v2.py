"""Division rifle review. Blender 5.3 from the repository root.
blender -b --factory-startup -P art/xo_weapons_division/src/division_rifle_b_v2.py -- --grips
Optional --draft (materials only), --mk2 or --mk3, --uv-check, --baseline-only, --reuse-baseline.
Stations in millimetres, forward / across / up. Pillow via system Python.
"""
from pathlib import Path
import math, sys, json, subprocess, shutil, os
from math import sin, cos, pi
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT/'tmp/division_rifle_b'
TMP.mkdir(parents=True,exist_ok=True)
os.environ.update(TEMP=str(TMP),TMP=str(TMP),PYTHONDONTWRITEBYTECODE='1')
DRAFT = '--draft' in sys.argv
def tri_count(obj):
    return sum(len(f.vertices)-2 for f in obj.data.polygons)
def apply_mod(obj,kind,**props):
    mod=obj.modifiers.new(kind,kind)
    for k,v in props.items():setattr(mod,k,v)
    bpy.ops.object.modifier_apply(modifier=mod.name)
MARKS={
  2:dict(start=201,pitch=82,plates=4,rake=.31,barrel=20,front=549,
         base=70,crown=136,rail=False,light=False,
         colors=dict(alloy='526062',alloy2='697879',case='535453',frame='444648',
                     blued='393e43',mag='575855',rim='74756e')),
  3:dict(start=179,pitch=81,plates=3,rake=.30,barrel=12,front=448,
         base=70,crown=126,rail=True,light=True,
         colors=dict(alloy='242a32',alloy2='424951',case='31363d',frame='252a31',
                     blued='1c2128',mag='30343b',maglip='21252b',rim='474d56',
                     poly='15171b',rubber='101216',cheek='1e2125',rib='111419',black='0b0d11',slot='080b10',bore='07090d'))
}
S = bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.preferences.filepaths.save_version = 0
S.unit_settings.system='METRIC'
S.view_settings.view_transform='Standard'
S.render.engine='CYCLES'
S.cycles.samples=2 if DRAFT else 6
S.cycles.max_bounces=2
S.cycles.use_denoising=True
S.cycles.seed=13
if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):
    bpy.context.preferences.filepaths.file_preview_type='NONE'
S.render.resolution_percentage=100
S.render.film_transparent=True
S.render.image_settings.file_format='PNG'
S.render.image_settings.color_mode='RGBA'
S.world.color=(.54,.59,.65)
if S.world.node_tree is None:S.world.use_nodes=True
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.48,.53,.61,1)
BASE={'rubber':'151719','poly':'1b1d20','cheek':'242628','frame':'353739',
     'case':'424341','rim':'5b5c59','black':'14181d','bore':'080c11','blued':'303438',
     'alloy':'333e40','alloy2':'424d4d','mag':'4c4c49','maglip':'414446',
     'lens':'273e44','slot':'121519','rib':'252b31','brass':'977039','gold':'be985a',
     'ice':'092547','brassedge':'574020','gun':'474e54'}
keys=list(BASE)
def linear(v):
    c=np.asarray(v)/255.
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def world(x,y,z):
    return (y*.001,-x*.001,z*.001)
def material(name):
    m=bpy.data.materials.new(name)
    if m.node_tree is None:m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.59
    shader.inputs['Specular IOR Level'].default_value=.13
    return m,shader
def prepare():
    global paints,palette
    colors={**BASE,**P['colors']}
    palette=np.array([list(bytes.fromhex(c)) for c in colors.values()],float)
    paints=[]
    for k,c in zip(keys,palette):
        m,shader=material(k)
        shader.inputs[0].default_value=(*linear(c),1)
        if k=='ice':
            shader.inputs['Emission Color'].default_value=(*linear([120,190,255]),1)
            shader.inputs['Emission Strength'].default_value=.94
        paints.append(m)
class Hull:
    def __init__(self):
        self.v=[]; self.f=[]; self.c=[]; self.chamfers=[]
    def ring(self,points):
        start=len(self.v)
        self.v.extend(world(*p) for p in points)
        return list(range(start,len(self.v)))
    def face(self,ids,c):
        self.f.append(ids); self.c.append(keys.index(c))
    def band(self,a,b,c):
        assert len(a)==len(b)
        for i in range(len(a)):
            face=[a[i-1],a[i],b[i],b[i-1]]
            if c=='vent' and i in (0,2,5,8,10,13):
                self.brake_slot(face)
            elif c=='vent': self.face(face,'case')
            elif c=='alloy' and i in (0,8):
                self.inlet(face)
            else:
                self.face(face,c if isinstance(c,str) else c[i])
    def brake_slot(self,outer):
        q=[Vector(self.v[j]) for j in outer]
        prev=outer
        for axial,side,depth,color in [(.116,.055,0,'case'),(.15,.16,.001,'rim'),(.15,.16,.007,'bore')]:
            cur=[]
            for j,p in enumerate(q):
                v=p.lerp(q[3-j],axial).lerp(q[j^1].lerp(q[3-(j^1)],axial),side)
                v-=Vector((v.x,0,v.z-.09)).normalized()*depth
                cur.append(len(self.v));self.v.append(tuple(v))
            self.band(prev,cur,color)
            prev=cur
        self.face(prev,'bore')
    def inlet(self,outer):
        # Replace the panel quad itself. Each corner connects to two points
        # on a clipped lip, then a short bevel and a recessed, closed pocket.
        # Local U runs along the first edge, V toward the next plate seam.
        a,b,c,d=[Vector(self.v[j])*1000 for j in outer]
        def loop(half_w,half_h,cut,depth):
            ids=[]
            for su,sv in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                pairs=[(half_h,half_w-cut),(half_h-cut,half_w)]
                if su!=sv:pairs.reverse()
                for h,w in pairs:
                    z=(102 if MK==2 else 97)+su*h*(1 if b.z>a.z else -1)
                    left=a.lerp(b,(z-a.z)/(b.z-a.z))
                    right=d.lerp(c,(z-d.z)/(c.z-d.z))
                    p=left.lerp(right,.5)
                    p.y-=sv*w
                    p.x-=math.copysign(depth,p.x)
                    ids.append(len(self.v))
                    self.v.append(tuple(p*.001))
            return ids
        lip=loop(25,7,3,0)
        for i,j in enumerate(outer):
            self.face([j,lip[2*i+1],lip[2*i]],'alloy')
            self.face([j,outer[(i+1)%4],lip[(2*i+2)%8],lip[2*i+1]],'alloy')
        inner=loop(23,5,2,2)
        back=loop(20 if MK==3 else 22,4.25 if MK==3 else 4.5,2,7)
        self.band(lip,inner,'alloy2')
        self.band(inner,back,'slot')
        self.face(back,'ice' if P['light'] else 'bore')
    def sweep(self,rows,first=None,last=None):
        prev=None
        for pts,c in rows:
            cur=self.ring(pts)
            if prev is None:
                if first: self.face(cur[::-1],first)
            else: self.band(prev,cur,c)
            prev=cur
        if last:self.face(cur,last)
    def plate(self,coords,y0,y1,c,bevel=1.6,openbase=False):
        # Clockwise elevation gives outward +Y on the front face.
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(coords,coords[1:]+coords[:1]))>0:
            coords=coords[::-1]
        a=len(self.v)
        self.sweep([([(x,y,z) for x,z in coords],c) for y in (y0,y1)],
                   None if openbase and y0>0 else c,None if openbase and y1<0 else c)
        if bevel:self.chamfers.append((a,len(self.v),bevel))
    def pair(self,coords,y0,y1,c,bevel=1.6):
        self.plate(coords,y0,y1,c,bevel,True)
        self.plate(coords,-y1,-y0,c,bevel,True)
    def build(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for m in paints:mesh.materials.append(m)
        for p,c in zip(mesh.polygons,self.c):p.material_index=c
        obj=bpy.data.objects.new(name,mesh)
        S.collection.objects.link(obj)
        bm=bmesh.new();bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table();bm.edges.index_update()
        groups=[(set(bm.verts[i] for i in range(a,b)),w) for a,b,w in self.chamfers]
        for group,w in groups:
            edges={e for v in group for e in v.link_edges if e.is_manifold}
            bmesh.ops.bevel(bm,geom=sorted(edges,key=lambda e:e.index)+sorted(group,key=lambda v:v.index),offset=w*.001,segments=1,
                            affect='EDGES',clamp_overlap=True,harden_normals=True)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
        bm.normal_update()
        bm.to_mesh(mesh);bm.free()
        bpy.context.view_layer.objects.active=obj
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(49))
        apply_mod(obj,'WEIGHTED_NORMAL',keep_sharp=True,weight=60,mode='FACE_AREA_WITH_ANGLE')
        apply_mod(obj,'TRIANGULATE',quad_method='BEAUTY',ngon_method='BEAUTY',keep_custom_normals=True)
        print(name,tri_count(obj),flush=True)
        return obj

def section(x,w,lo,hi,r):
    # 16-sided rounded rectangle, tangent breaks on the flats.
    ret=[]
    for i,(a,b) in enumerate([(w-r,hi-r),(-w+r,hi-r),(-w+r,lo+r),(w-r,lo+r)]):
        for j in range(4):
            t=i*pi/2+j*pi/6
            ret.append((x,a+r*cos(t),b+r*sin(t)))
    return ret
def circle(x,r,z,n=16):
    return [(x,r*cos(t*2*pi/n),z+r*sin(t*2*pi/n)) for t in range(n)]
def turned(h,table,z,n=16,first=None,last=None):
    h.sweep([(circle(x,r,z,n),c) for x,r,c in table],first,last)

def chassis(h):
    rows=[]
    def shell(x,w,b,t,r,c): rows.append((section(x,w,b,t,r),c))
    # One uninterrupted skin from the recoil pad through the receiver to the crown.
    shell(-292,20,-13,110,9,'rubber')
    shell(-288,24,-17,114,11,'rubber')
    shell(-275,24,-17,114,11,'rubber')
    shell(-273,22,-15,112,10,'black')
    shell(-263,23,-12,113,11,'poly')
    shell(-184,20,29,111,14,'poly')
    shell(-132,18,62,107,14,'poly')
    shell(-76,18,66,106,14,'poly')
    shell(-72,16,68,104,13,'rubber')
    shell(-69,19,65,108,14,'blued')
    shell(-50,19,65,108,14,'blued')
    shell(-39,26,47,117,10,'case')
    a=P['start']
    shell(a-26,26,47,117,13,'frame')
    shell(a-18,27,63,117,10,'case')
    shell(a-15,27,65,115,10,'black')
    shell(a-11,31,65,P['crown']-1,11,'blued')
    shell(a-6,31,65,P['crown']-1,11,'brass')
    shell(a-3,31,65,P['crown']-3,11,'frame')
    shell(a,28,66,P['crown']-5,10,'black')
    # Raked plate breaks. Keep both outer collars square.
    end=a+P['pitch']*P['plates']
    for i in range(P['plates']):
        x=a+i*P['pitch']
        def shield(offset,w,b,t,r,c):
            pts=section(x+offset,w,b,t,r)
            rows.append(([(f+(z-100)*P['rake']*min(1,(f-a)/22,(end-f)/22),y,z) for f,y,z in pts],c))
        shield(6,30,P['base'],P['crown'],11,'alloy2')
        shield(P['pitch']-8,30,P['base'],P['crown'],11,'alloy')
        shield(P['pitch']-4,25,74,P['crown']-5,8,'rib')
        if i==P['plates']-1:
            shield(P['pitch']-1,24,75,P['crown']-6,8,'bore')
        shield(P['pitch'],26,73,P['crown']-4,9,'black')
    shell(end+1,25,69,P['crown']-4,8,'bore')
    shell(end+4,30,51,P['crown']+1,9,'black')
    shell(end+9,30,51,P['crown']+1,9,'brass')
    shell(end+14,30,51,P['crown']+1,9,'blued')
    shell(P['front'],25,58,P['crown']-6,9,'case')
    if MK==2:
        # Machined brake with two stepped brass hoops and a deep muzzle recess.
        profile=[(550,22,'blued'),(553,22,'black'),(556,P['barrel'],'rim'),
            (621,20,'gun'),(624,24,'black'),(627,26,'frame'),(636,26,'case'),
            (637,28,'brassedge'),(639,29,'gold'),(646,29,'brass'),(648,26,'brassedge'),
            (651,25,'slot'),(691,25,'vent'),(694,26,'slot'),(696,29,'gold'),
            (704,29,'brass'),(706,26,'brassedge'),(714,26,'frame'),(717,23,'rim'),
            (717,15,'case'),(714,13,'black'),(663,13,'bore')]
        for x,r,c in profile:
            pts=[(x,r*cos((j-.5)*pi/8),90+r*sin((j-.5)*pi/8)) for j in range(16)]
            rows.append((pts,c))
        h.sweep(rows,'rubber','bore')
        # Broad oval section under the hand, flattened crown below the shroud.
        tube=[]
        for x,w,r,c in [(180,20,9,'black'),(183,25,11,'gold'),(190,25,11,'brass'),
            (192,28,11,'frame'),(203,28,11,'blued'),(207,25,11,'brassedge'),
            (473,25,11,'brass'),(476,27,11,'rim'),(482,27,11,'blued'),
            (484,24,11,'brassedge'),(491,24,11,'brass'),(494,21,8,'gold')]:
            tube.append(([(x,w*cos(j*pi/10),61+r*sin(j*pi/10)) for j in range(20)],c))
        h.sweep(tube,'black','brassedge')
        # The tube already seats into the shroud. No enclosed filler slab.
    else:
        rows.extend([(circle(x,r,90),c) for x,r,c in [(449,17,'black'),(455,16,'frame'),
                    (458,P['barrel'],'rim'),(691,12,'rim'),(695,11,'rim'),(695,7,'black'),(674,7,'bore')]])
        h.sweep(rows,'rubber','bore')
        fork(h)
    h.plate([(-260,104),(-254,114),(-242,119),(-152,119),(-110,110),(-96,100),(-247,98)],-18,18,'cheek',3.5)
    if MK==3:
        h.pair([(-265,15),(-265,88),(-166,79),(-166,62),(-203,37)],16,24,'blued',2.2)
        h.pair([(-254,57),(-254,64),(-234,64),(-234,57)],23,25,'ice',.7)
    else:h.pair([(-253,22),(-259,32),(-259,76),(-250,84),(-181,84),(-163,74),(-180,65)],18,24,'rubber',2.2)
    # Continuous lower action with a flared magazine well.
    h.plate([(-41,54),(-32,30),(-16,21),(59,21),(76,12),(104,16),(115,54)],-21,21,'case',3)
    h.plate([(65,27),(76,-8),(170,-15),(182,5),(182,49),(91,49)],-25,25,'frame',2.8)
    h.plate([(73,3),(75,-10),(170,-17),(176,-5)],-27,27,'blued',2.1)
    # Raked grip, flared toe, open trigger bow and swept trigger.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,20),(71,19),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],-5,5,'black',1.25)
    # Forged shoulder drops into the well. Only the right side has an extractor.
    h.pair([(-34,60),(-34,90),(-19,104),(133,104),(142,99),(164,99),
            (169,91),(169,65),(152,55),(93,55),(79,63),(35,63),(28,60)],25,29,'case',1.7)
    if MK==2:
        h.plate([(47,77),(54,94),(143,94),(153,88),(148,74),(54,74)],28,31,'slot',1.1,True)
        h.plate([(62,79),(66,90),(136,90),(136,79)],30,32,'rim',.8,True)
        h.plate([(90,75),(101,75),(106,92),(98,94)],-32,-28,'blued',1,True)
    else:
        h.pair([(46,72),(46,96),(147,96),(151,72)],28,31,'bore',1.4)
        for x in (79,103,127):
            h.pair([(x-7,79),(x-10,89),(x+7,89),(x+10,79)],30,32,'ice',.7)
    h.pair([(-18,36),(-20,47),(8,52),(25,46),(24,38),(11,39),(3,34)],20,25,'blued',1.3)

def fork(h):
    # Reinforced barrel shoulders register behind each fork web.
    for i in range(8):
        x=460+32*i
        turned(h,[(x-3,11,'black'),(x-2,13,'slot'),(x+4,13,'black'),(x+6,11,'slot')],90,16)
    for sign in (-1,1):
        outline=[(445,14),(445,32),(678,32),(716,26),(716,14)]
        h.plate([(x,90+z*sign) for x,z in outline],-19,19,'blued',2)
        h.pair([(701,90+sign*18),(701,90+sign*24),(713,90+sign*24),
                (713,90+sign*18)],18,19.5,'ice',.55)
        h.plate([(715,90+sign*17),(715,90+sign*23),(717,90+sign*23),(717,90+sign*17)],-12,12,'ice',0)
    # Continuous webs meet both bars; the centre tube is visible in the open bays.
    for j in range(8):
        x=455+32*j
        h.plate([(x-1,74),(x+9,74),(x+19,106),(x+9,106)],-18,18,'black',1.1)
    h.plate([(181,123),(188,131),(404,131),(421,125)],-17,17,'black',1.4)
    for j in range(9):
        x=192+26*j
        h.plate([(x,129),(x-5,142),(x+10,142),(x+15,129)],-20,20,'frame',1.55)
    h.plate([(180,62),(191,50),(396,50),(406,60),(396,74),(191,74)],-26,26,'blued',2.6)
    for j in range(7):
        x=202+j*25
        h.pair([(x,55),(x-4,66),(x+12,66),(x+16,55)],25,27.2,'bore',.85)
def block_sight(h):
    h.plate([(-40,115),(-31,125),(80,125),(98,115)],-17,17,'black',1.8)
    # A single loft forms a stepped lid, gasket and bevel, without coincident caps.
    def housing(z,rear,front,w,cut,color):
        corners=[(rear,-w+cut),(rear+cut,-w),(front-cut,-w),(front,-w+cut),
                 (front,w-cut),(front-cut,w),(rear+cut,w),(rear,w-cut)]
        return [(x,y,z) for x,y in corners],color
    h.sweep([housing(118,-45,83,18,3,'black'),housing(121,-54,96,21,4,'blued'),
             housing(127,-72,108,22,4,'frame'),housing(151,-72,108,22,4,'frame'),
             housing(154,-71,108,21,4,'case'),housing(159,-61,108,19,4,'frame'),
             housing(160,-59,107,18,4,'black'),housing(161,-57,106,18,4,'bore'),
             housing(162,-55,100,19,4,'blued'),housing(166,-49,80,16,3,'case')],
             'black','frame')
    h.plate([(108,127),(111,129),(111,156),(108,158),(101,158),(101,127)],-18,18,'ice',1.1)
    h.pair([(98,129),(98,154),(105,154),(105,129)],19.5,22.5,'ice',.7)
    for side in (-1,1):
        rings=[]
        for d,r,c in [(21,10,'black'),(23,10,'slot'),(24,8,'rim'),(24,6.5,'frame'),(23,6,'slot')]:
            rings.append(([(17+r*cos(j*pi/8),side*d,145-side*r*sin(j*pi/8)) for j in range(16)],c))
        h.sweep(rings,None,'blued')
    h.plate([(-10,164),(-6,171),(31,171),(36,165),(30,161),(-6,161)],-16,16,'blued',1.45)
def sight(h):
    # Slim saddle with two feet and daylight below the optical tube.
    h.plate([(-26,113),(-20,122),(102,122),(114,113)],-15,15,'blued',1.8)
    turned(h,[(-44,12,'lens'),(-50,12,'black'),(-50,16,'rubber'),(-47,18,'rubber'),
              (-23,18,'poly'),(-19,15,'black'),(-13,15,'frame'),(-11,12,'blued'),
              (57,12,'blued'),(86,20,'frame'),(108,20,'frame'),(110,19,'black'),
              (113,21,'blued'),(126,21,'blued'),(128,19,'rim'),
              (128,16,'black'),(117,16,'black')],143,20,'lens','lens')
    for x in (-5,44):
        h.plate([(x-7,120),(x,134),(x,148),(x+11,148),(x+11,135),
                 (x+17,120)],-11,11,'blued',1.6)
        turned(h,[(x-1,11,'poly'),(x+1,14,'frame'),(x+10,14,'poly'),
                  (x+12,11,'frame')],143,20)
    for side in (False,True):
        rows=[]
        for d,r,c in [(6,9,'blued'),(14,11,'frame'),(18,11,'poly'),(20,9,'frame')]:
            pts=[]
            for j in range(20):
                u,v=r*cos(j*pi/10),r*sin(j*pi/10)
                pts.append((25+u,d,143-v) if side else (25+u,v,143+d))
            rows.append((pts,c))
        h.sweep(rows,None,'blued')
def fasteners(h):
    for x,z,y in [(98,32,25),(0,44,25)]:
        rows=[([(x+r*cos(a*pi/8),y+d,z-r*sin(a*pi/8)) for a in range(16)],c)
              for d,r,c in [(-1,7,'black'),(2,7,'blued'),(3.5,5.5,'rim')]]
        h.sweep(rows,None,'frame')
def magazine(h):
    # Two broader stamped channels. Skin and floor are one continuous mesh.
    def ring(z,move,w,r,tilt):
        profile=[(0,w-4),(4,w)]
        for a in (19,49):
            profile.extend([(a,w),(a+3,w-r),(a+12,w-r),(a+15,w)])
        profile.extend([(78,w),(82,w-4)])
        return [(82+x+move,y,z-tilt*x/82) for x,y in profile+[(x,-y) for x,y in profile[::-1]]]
    top=h.ring(ring(-7,0,17,2,6))
    if MK==3:mid=h.ring(ring(-45,3,17,2.4,3))
    end=h.ring(ring(-78 if MK==2 else -92,12 if MK==2 else 14,17,3,7))
    h.face(top[::-1],'mag')
    if MK==2:
        # Interrupt the stamped channels at the ferrule. No band ends buried in the magazine.
        last=top
        for z,w,r,c in [(-32,17,2,'mag'),(-33,19,.9,'brassedge'),(-35,20,.5,'gold'),
                        (-44,20,.5,'brass'),(-46,19,.9,'brassedge'),(-47,17,2.4,'slot')]:
            cur=h.ring(ring(z,2+(-z-32)*.12,w,r,2))
            h.band(last,cur,c);last=cur
        h.band(last,end,'mag')
    else:
        h.band(top,mid,'mag')
        h.band(mid,end,'mag')
    def floor(z,w,e):
        half=[(-e,w-4),(4-e,w),(78+e,w),(82+e,w-4)]
        return h.ring([((93-e if MK==2 else 96)+x,y,z-7*x/82) for x,y in half+[(x,-y) for x,y in half[::-1]]])
    lip=floor(-80,20,2) if MK==2 else floor(-94,20,2)
    corners=[0,1,10,11,12,13,22,23,24]
    for i,(a,b) in enumerate(zip(corners,corners[1:])):
        h.face([end[j%24] for j in range(a,b+1)]+[lip[(i+1)%8],lip[i]],'gold' if MK==2 else 'maglip')
    if MK==2:
        # Second band flows into the flared floorplate with a narrow turned seam.
        for z,w,e,c in [(-87,21,3,'brass'),(-88,20,3,'brassedge'),(-89,21,4,'gold')]:
            cur=floor(z,w,e);h.band(lip,cur,c);lip=cur
    pad=floor(-110,23,9) if MK==2 else floor(-101,20,2)
    sole=floor(-112,21,8) if MK==2 else floor(-103,18,0)
    h.band(lip,pad,'brass' if MK==2 else 'maglip')
    h.band(pad,sole,'gold' if MK==2 else 'blued')
    h.face(sole,'brassedge' if MK==2 else 'maglip')

def bind_texture(m,shader,img):
    tex=m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    tex.location=(-560,240)
    m.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
def boards(tmp,baseline=False):
    # Identical orthographic settings and light rig for both peers.
    for index,(pos,power,size,col) in enumerate([((.7,-.4,1.3),33,1.05,(1,.96,.89)),
                 ((1.2,.7,.2),17,1.1,(.82,.89,1)),((-.6,.2,.9),22,.85,(.86,.91,1))]):
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power; data.shape='DISK';data.size=size;data.color=col
        light=bpy.data.objects.new('Light',data)
        S.collection.objects.link(light)
        light.location=pos
        light.rotation_euler=(Vector((0,-.2,.05))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Ortho')
    cam=bpy.data.objects.new('Camera',data)
    S.collection.objects.link(cam); S.camera=cam
    data.type='ORTHO';data.ortho_scale=1.148
    def take(name,direction,height,centre):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if name!='top' else (0,0,pi/2)
        S.render.resolution_x=1440 if DRAFT else 1920
        S.render.resolution_y=int(S.render.resolution_x*height/1600)
        S.render.filepath=str(tmp/(NAME+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    mid=(0,-.21115,.0326)
    take('side',(1,0,0),484,mid)
    if not baseline:
        take('top',(0,0,1),182,mid)
        take('iso',(.98,-.78,.6),740,(0,-.21,.035))
    take('battle',(.94,-.342,1),745,mid)
    for o in list(S.objects):
        if o.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(o,do_unlink=True)

def baseline_views(mark):
    """Render the saved V1 meshes and materials with the V2 rig."""
    global NAME
    stem='division_rifle_mk'+str(mark)
    NAME=stem+'_v2_before'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.data.orphans_purge(do_recursive=True)
    with bpy.data.libraries.load(str(ROOT/'models'/(stem+'.blend')),link=False) as (src,dst):
        dst.objects=[stem,stem+'_mag']
    for obj in dst.objects:
        S.collection.objects.link(obj)
        for node in obj.active_material.node_tree.nodes:
            if node.type=='TEX_IMAGE':
                node.image.filepath=str(ROOT/'textures'/(node.image.name+'.png'))
                node.image.reload()
                assert tuple(node.image.size)==(1024,1024)
    boards(TMP,True)

SHEET=r"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
tmp,root=map(Path,sys.argv[1:3])
marks=sys.argv[4:]
def font(n):return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',n)
def board(width,height,title):
    im=Image.new('RGB',(width,height),'#242931');d=ImageDraw.Draw(im)
    d.rectangle((45,31,53,62),fill='#cf9e5a')
    d.text((72,28),title,font=font(35),fill='#f0f3f5')
    d.text((width-44,39),'DIVISION    /    BALLISTICS     +     02   –   03',font=font(18),anchor='ra',fill='#acb6be')
    return im,d
def tile(im,m,view,x,y,w):
    a=Image.open(tmp/('division_rifle_mk'+m+'_v2_'+view+'.png')).convert('RGBA')
    a=a.resize((w,round(a.height*w/a.width)),Image.Resampling.LANCZOS)
    im.paste(a,(x,y),a)
def head(d,x,y,w,txt):
    d.line((x,y,x+w,y),fill='#48505c',width=1)
    d.text((x,y+12),txt,font=font(21),fill='#c4ccd4')
im,d=board(2400,1420,'DIVISION RIFLE     /     V2 MODEL VIEWS')
for i,m in enumerate(marks):
    x=1200*i
    head(d,x+44,100,1112,'MK–'+m+'     /     SIDE                                              1009 mm')
    tile(im,m,'side',x,153,1200)
    head(d,x+44,537,1112,'PLAN')
    tile(im,m,'top',x,592,1200)
    head(d,x+44,772,1112,'FRONT QUARTER')
    tile(im,m,'iso',x,828,1200)
out=tmp if len(marks)<2 or sys.argv[3]=='draft' else root/'renders'
im.crop((0,0,1200*len(marks),1420)).save(out/'division_rifle_b_v2_views.png')
im,d=board(1680,96+len(marks)*1090,'DIVISION RIFLE     /     V2 PROFILE STUDY')
for i,m in enumerate(marks):
    y=96+i*1090
    head(d,46,y,1588,'MK–'+m+'     /     INVENTORY REFERENCE')
    a=Image.open(root/'refs'/('xo_division_rifle_mk'+m+'_x3.png')).convert('RGB')
    im.paste(a.crop((0,80,1680,601)),(0,y+48))
    head(d,46,y+575,1588,'MK–'+m+'     /     MODEL      1 : 1')
    tile(im,m,'side',0,y+604,1680)
im.save(out/'division_rifle_b_v2_vs_ref.png')
if out!=tmp:
    im,d=board(2400,1900,'DIVISION RIFLE     /     SURFACE REVIEW')
    for col,(prefix,label) in enumerate([('before_','V1'),('','V2')]):
        x=1200*col
        for row,m in enumerate(marks):
            y=100+row*885
            head(d,x+44,y,1112,'MK-'+m+'      /      '+label+'      /      SIDE')
            tile(im,m,prefix+'side',x,y+40,1200)
            head(d,x+44,y+420,1112,'45° ELEVATION')
            tile(im,m,prefix+'battle',x+55,y+430,939)
            a=Image.open(tmp/('division_rifle_mk'+m+'_v2_'+prefix+'battle.png')).convert('RGBA')
            a=a.crop(a.getbbox())
            a=a.resize((90,round(a.height*90/a.width)),Image.Resampling.LANCZOS)
            cx=x+1045
            d.rounded_rectangle((cx-81,y+576,cx+81,y+672),5,fill='#505660')
            im.paste(a,(cx-45,y+624-a.height//2),a)
            d.text((cx,y+691),'90 px',font=font(19),anchor='ma',fill='#acb6be')
    im.save(out/'division_rifle_b_v2_before_after.png')
"""
def strip_buried(o):
    """Cull covered triangles before charting. Test each mesh separately, including the removable clip."""
    me=o.data
    bm=bmesh.new();bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    tree=BVHTree.FromBMesh(bm)
    # Probe the face, extremities and edge midpoints against the original uncut surface.
    directions=[Vector((cos(i*2.39996)*math.sqrt(1-z*z),sin(i*2.39996)*math.sqrt(1-z*z),z))
                for i in range(96) for z in [(i+.5)/48-1]]
    def covered(f):
        n=f.normal
        if n.length<.5:return True
        center=f.calc_center_median()
        rays=[n]+[d for d in directions if n.dot(d)>.015]
        for p in [center]+[v.co.lerp(center,.005) for v in f.verts]+[((e.verts[0].co+e.verts[1].co)*.5).lerp(center,.005) for e in f.edges]:
            q=p+n*.000002
            for d in rays:
                if tree.ray_cast(q,d)[0] is None:return False
        return True
    hidden=[f for f in bm.faces if covered(f)]
    bmesh.ops.delete(bm,geom=hidden,context='FACES')
    bm.to_mesh(me);bm.free()
    me.update()
    print(o.name,'buried removed',len(hidden),'triangles',tri_count(o),flush=True)

def uv_arrays():
    return np.concatenate([np.array([v.uv[:] for v in o.data.uv_layers.active.data]) for o in objects]).reshape(-1,3,2)
def intersections(uv):
    # Separating-axis test on candidate triangle pairs. Contacts at common edges are valid.
    lo,hi=uv.min(1),uv.max(1)
    pairs=[]
    for i,(l,h) in enumerate(zip(lo,hi)):
        candidates=np.where((lo[:i,0]<h[0])&(lo[:i,1]<h[1])&(hi[:i,0]>l[0])&(hi[:i,1]>l[1]))[0]
        if len(candidates):pairs.extend((i,j) for j in candidates)
    if not pairs:return []
    a,b=uv[np.array(pairs).T]
    edges=np.concatenate((a-np.roll(a,1,1),b-np.roll(b,1,1)),axis=1)
    axes=edges[:,:,::-1]*[1,-1]
    aa=a@axes.transpose(0,2,1);bb=b@axes.transpose(0,2,1)
    depth=np.minimum(aa.max(1),bb.max(1))-np.maximum(aa.min(1),bb.min(1))
    return np.array(pairs)[(depth>np.linalg.norm(axes,axis=2)*1e-8).all(1)]
def unwrap():
    """Deterministic angular charts and joint skyline packing in quarter-pixel units."""
    charts=[]
    start=0
    for o in objects:
        me=o.data
        bm=bmesh.new();bm.from_mesh(me);bm.normal_update();bm.faces.ensure_lookup_table()
        normals=np.array([f.normal[:] for f in bm.faces])
        areas=np.array([f.calc_area() for f in bm.faces])
        pts=np.array([[v.co[:] for v in f.verts] for f in bm.faces])*1000
        adjacent=[sorted({g.index for e in f.edges for g in e.link_faces if g!=f}) for f in bm.faces]
        bm.free()
        seen=set()
        def project(group):
            n=np.average(normals[group],axis=0,weights=areas[group])
            n/=np.linalg.norm(n)
            u=np.cross(n,np.eye(3)[np.argmin(abs(n))])
            u/=np.linalg.norm(u)
            v=np.cross(n,u)
            local=pts[group]@np.stack([u,v],1)
            bad=intersections(local)
            if len(bad):
                split=set(int(i) for i in bad[:,0])
                for i in sorted(split):project([group[i]])
                project([g for i,g in enumerate(group) if i not in split])
                return
            # Find the tightest rectangle, with long edge horizontal.
            theta=np.arange(90)*pi/180
            mats=np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]]).transpose(2,0,1)
            dims=np.ptp(local.reshape(-1,2)@mats,axis=1)
            best=np.argmin(dims.prod(1))
            local=local@mats[best]
            if dims[best,0]<dims[best,1]:local=local[:,:,[1,0]]*[1,-1]
            local-=local.min((0,1))
            charts.append((np.array(group)+start,local,local.max((0,1))))
        for seed in np.argsort(-areas,kind='stable'):
            if seed in seen:continue
            group=[seed];seen.add(seed)
            for i in group:
                for j in adjacent[i]:
                    if j not in seen and normals[j]@normals[seed]>.595 and normals[j]@normals[i]>.47:
                        group.append(j);seen.add(j)
            project(group)
        start+=len(areas)
    charts.sort(key=lambda c:(-round(c[2][1],3),-round(c[2][0],3),min(c[0])))
    dims=np.array([c[2] for c in charts])
    def fit(scale):
        line=np.zeros(2048,dtype=int)
        offsets=[]
        for w,h in np.ceil(dims*scale+10).astype(int):
            if w>2048:return None
            # Only consider the left border and downward steps in the skyline.
            candidates=np.r_[0,np.flatnonzero(line[1:2049-w]<line[:2048-w])+1]
            heights=np.maximum.reduce(np.lib.stride_tricks.sliding_window_view(line,w)[candidates],axis=1)
            j=heights.argmin()
            x,y=candidates[j],heights[j]
            if y+h>2048:return None
            line[x:x+w]=y+h
            offsets.append([x+5,y+5])
        return offsets
    lo,hi=0.,5.
    best=None
    for _ in range(13):
        mid=(lo+hi)/2
        positions=fit(mid)
        if positions is not None:lo=mid;best=positions
        else:hi=mid
    packed=np.zeros((start,3,2))
    for (ids,local,_),p in zip(charts,best):packed[ids]=(local*lo+p)/2048
    print('Charts',len(charts),'texels per metre',lo*500,flush=True)
    index=0
    for o in objects:
        me=o.data;layer=me.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv',packed[index:index+len(me.polygons)].astype(np.float32).ravel())
        index+=len(me.polygons)
        me.update()
    uv=uv_arrays()
    area=abs(np.linalg.det(uv[:,1:]-uv[:,:1]))*.5
    bad=intersections(uv)
    print('packed coverage',area.sum(),'minimum',area.min(),'overlaps',len(bad),'bounds',uv.min(),uv.max(),flush=True)
    assert not len(bad) and area.min()>1e-13 and uv.min()>=0 and uv.max()<=1.00001
    return uv
def raster(uv,size):
    # Return covered subpixels, triangle IDs and barycentrics. A supersampled atlas
    # keeps the narrow chamfers and recessed edges from vanishing at 512.
    ids=np.full((size,size),-1,np.int32)
    weights=np.zeros((size,size,3),np.float32)
    for i,tri in enumerate(uv*size-.5):
        x0,y0=np.ceil(tri.min(0)).astype(int)
        x1,y1=np.floor(tri.max(0)).astype(int)+1
        if x1<=x0 or y1<=y0:continue
        y,x=np.mgrid[y0:y1,x0:x1]
        ab=(np.stack([x,y],-1)-tri[0])@np.linalg.inv(tri[1:]-tri[0])
        ok=(ab.min(2)>=-1e-6)&(ab.sum(2)<=1.000001)
        x=x[ok];y=y[ok]
        ids[y,x]=i
        weights[y,x,0]=1-ab[ok].sum(1)
        weights[y,x,1:]=ab[ok]
    y,x=np.where(ids>=0)
    return y,x,ids[y,x],weights[y,x]

def occlusion(geo,normals):
    # Finite-radius, cosine-weighted hemispherical visibility. The clip is detachable
    # so it only casts a short contact shadow onto the well.
    tree=BVHTree.FromPolygons([Vector(v) for v in geo.reshape(-1,3)],np.arange(len(geo)*3).reshape(-1,3).tolist(),all_triangles=True)
    y,x,ids,bc=raster(uv,512)
    points=(geo[ids]*bc[:,:,None]).sum(1)
    ns=normals[ids]
    base=np.cross(ns,np.where((abs(ns[:,2])>.94)[:,None],[1.,0,0],[0.,0,1.]))
    base/=np.linalg.norm(base,axis=1)[:,None]
    other=np.cross(ns,base)
    count=20
    theta=np.random.default_rng(763).uniform(0,2*pi,len(x))
    origin=[Vector(p) for p in points+ns*.00006]
    shade=np.zeros(len(x))
    for j in range(count):
        r=math.sqrt((j+.5)/count)
        angle=theta+j*2.399963
        direction=(base*np.cos(angle)[:,None]+other*np.sin(angle)[:,None])*r+ns*math.sqrt(1-r*r)
        distances=np.fromiter((tree.ray_cast(p,Vector(d),.044)[3] or .044 for p,d in zip(origin,direction)),float,len(x))
        shade+=np.maximum(0,1-distances/.044)
    ao=np.ones((512,512));ao[y,x]=1-.64*shade/count
    print('AO texels',len(y),'mean',ao[y,x].mean(),flush=True)
    return ao

def paint(x,y,z,kind,wear):
    # Analytic masks in model space carry the paint across seams.
    rgb=palette[kind].copy()
    a=np.abs(y)
    def mark(test,color,alpha=1.):
        rgb[test]=rgb[test]*(1-alpha)+np.array(color)*alpha
    def box(u,v,w,h):
        return (abs(u)<w/2)&(abs(v)<h/2)
    def pin(cx,cz,r,mask):
        d=np.hypot(x-cx,z-cz)
        mark(mask&(d<r+1.6),[29,32,34])
        mark(mask&(d<r),[96,98,95])
        mark(mask&(d<r-1.6),[66,69,69])
        mark(mask&(d<r*.62)&(abs(z-cz+.42*(x-cx))<1.1),[19,23,24])
    def slot(mask,u,v,w,h):
        d=np.hypot(np.maximum(abs(u)-(w-h)*.5,0),v)
        mark(mask&(d<h*.5+1.4),[106,111,105],.64)
        mark(mask&(d<h*.5+.5),[31,35,36])
        mark(mask&(d<h*.5-1),[15,19,21])
    # Symmetric service grooves and dark top vents break up the plate crowns.
    for i in range(P['plates']):
        u=x-P['start']-P['pitch']*(i+.5)
        for t in (-18,-6,6,18):
            slot((z>P['crown']-3)&(abs(u)<31)&(kind==keys.index('alloy')),
                 y,u-t,28,5)
    lower=(x>75)&(x<181)&(a>23)&(z<48)&(z>0)
    # Recessed press marks on the magwell in place of lettering.
    for t in (123,134,145,156):
        slot(lower,z-23,x-t-(z-23)*.23,17,5)
    if MK==2:
        mark((x>557)&(x<574)&(x%5<2),[35,39,42])
        mark((x>608)&(x<620)&(x%5<2),[37,38,40])
        mark((x>213)&(x<468)&(z<69)&(z>66)&(a>17)&((x+z*.4)%12<3.2),[25,27,29])
        # Warm, muted brass. Roll the value across each part, with a thin worn crest.
        brass=np.isin(kind,[keys.index(k) for k in ('brass','gold','brassedge')])
        depth=-z-(x-90)*.085
        band=(z<0)&(z>-65)
        tube=(x>177)&(x<496)&(z<73)&(z>48)
        ring=x>620
        u=np.where(tube,(z-61)/11,np.where(ring,(z-90)/29,(z-93)/41))
        u=np.where(band,(z+39+(x-84)*.024)/7,u)
        u=np.where((z<-65)&(depth<88),(84-depth)/4,u)
        u=np.where((z<-65)&(depth>=88),(100-depth)/12,u)
        u=np.clip(u,-1,1)
        slope=.5+.5*np.tanh(2.6*(u+.04))
        polished=np.exp(-((u-.38)/.18)**2)
        rgb[brass]=([80,56,29]+slope[brass,None]*[83,68,33]+polished[brass,None]*[25,22,14])
        rgb[kind==keys.index('brassedge')]*=.67
        rgb[kind==keys.index('gold')]+=np.array([24,22,15])
        mark(brass&ring&(((x>639)&(x<641))|((x>696)&(x<698))),[78,52,24],.85)
        mark(brass&tube&(abs(z-57)<.95),[58,41,20],.88)
        mark(brass&tube&((abs(x-213)<1.1)|(abs(x-466)<1.1)),[63,46,26])
        mark(brass&(abs(depth-88)<1.0),[54,38,22])
        mark(brass&(abs(depth-90)<.8),[189,151,88])
        mark(brass&band&(abs(z+43+(x-84)*.024)<.9),[75,51,25])
    else:
        pin(17,145,7,(a>22)&(z>125))
        mark((x>457)&(x<676)&(z>120)&(a<11)&(abs(z-122)<1)&((x-453)%32<6),[30,37,44])
        # The steel core catches a narrow reflection, with deep shadow against both bars.
        core=(x>456)&(x<695)&(abs(z-90)<12.2)&(a<13.1)&(kind==keys.index('rim'))
        rgb[core]=[20,23,27]+np.exp(-((z[core,None]-92)/6.7)**2)*[77,79,80]
        web=(x>450)&(x<701)&(a>14)&(abs(z-90)<16)
        mark(web,[13,16,20],.85)
        mark((x>448)&(x<714)&(abs(abs(z-90)-15)<1.9)&(a>14),[9,11,14])
        # Continuous break on the upper cover and a narrow witness line below the cap.
        housing=(x>-71)&(x<107)&(z>125)&(a>17)&(kind!=keys.index('ice'))
        mark(housing&(abs(z-159.8)<1.45),[9,12,16])
        mark(housing&(abs(z-162)<.8),[84,90,98])
        mark(housing&(abs(z-128)<1.1),[16,19,23],.85)
        mark((z>169)&(x>-6)&(x<33)&(abs(y)<12)&(abs(x-13)<1.2),[15,18,22])
        mark((kind==keys.index('brass'))&(z<90),[94,69,34],.75)
        mark((x>190)&(x<420)&(z>140)&(a<10)&(a>7),[28,32,36])
    pin(98,32,5.4,(a>26)&(x>85))
    pin(0,44,5.3,a>25)
    pin(155,67,5.2,a>27)
    pin(-23,66,4.4,a>27)
    if MK==2:pin(174,100,4.5,a>24)
    else:pin(154,93,3.8,(a>27)&(a<30))
    if MK==2:
        pin(-244,36,5.5,a>23)
        pin(-185,74,4.5,a>23)
        slot((a>22)&(x<0),x+222,z-66,44,8)
    else:
        mark((a>23)&(x<-182)&(x>-257)&(abs(z-80+(x+222)*.092)<1.25),[83,94,105])
    mark((a>22)&(x<-269)&((z%8)<2.8),[23,24,26])
    mark((a>17)&(x<-115)&(x>-230)&(z>102)&(z<105),[21,22,25])
    # Selector, extractor, receiver markings.
    mark(box(x-6,z-83,47,19)&(a>28),[59,62,62])
    mark((a>28)&box(x-6,z-85,35,2.4),[154,149,130])
    mark((a>28)&box(x-12,z-79,23,2),[134,130,113])
    mark((a>28)&box(x-28,z-83,4,18),[134,108,66])
    if MK==2:mark((y>28)&(x>55)&(x<135)&(z>79)&(z<91)&(x<83)&(x%6<2),[45,44,45])
    mark((a>20)&box(x-45,z-34,22,4),[37,38,39])
    mark((a>20)&box(x-16,z-32,4,4),[151,72,48])
    # Grip chequering, floorplate, pressed channels.
    p=x-z*.52
    grip=(z<-6)&(z>-77)&(a>15)&(abs(p+11)<17)
    mark(grip,[26,28,29])
    mark(grip&(((z+x)%8<2)|((z-x)%8<2)),[57,58,56])
    mag=(kind==keys.index('mag'))&(a>13)
    mark(mag&(a<16),[55,55,53],.48)
    mark(mag&(z<-77)&(z>-82),[50,52,51],.6)
    mark((kind==keys.index('maglip'))&(z<-97)&(z>-101),[27,28,30])
    # Non-emissive coated glass, turrets and optical adjustment rings.
    if MK==2:
        glass=kind==keys.index('lens')
        rgb[glass]+=np.maximum(0,1-np.hypot(y[glass]+5,z[glass]-148)/14)[:,None]*[12,25,26]
        mark((z>125)&(x<-25)&(x>-51)&((np.arctan2(z-143,y)*5.1)%1<.36),[19,20,21])
        mark((z>123)&(x>85)&(x<108)&(x%6<2),[34,37,38])
        pin(25,143,7,(y>18)&(z>131))
        mark((z>161)&(x<36)&(x>14)&(abs(y)<10)&(abs(y+(x-25)*.37)<1.5),[19,22,23])
    # Broken edge polish, fine tooling marks and sparse paint scratches.
    noise=np.random.default_rng(1784).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=2.3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93
    scratch&=(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*3+brushed*.7+mottled*.85+scratch*31+wear**1.5*(34+10*noise))[:,None]
    rgb[kind==keys.index('bore')]*=.69
    # Keep the seam dark even beside high-wear edges, including in the plan view.
    end=P['start']+P['pitch']*P['plates']
    mark((x>end-3.6)&(x<end+2.9)&(z>68),[9,11,14],.96)
    if MK==3:
        mark(web,[12,15,19],.65)
        mark((x>449)&(x<712)&(abs(abs(z-90)-14)<1.5),[9,12,15],.9)
        mark((x>181)&(x<406)&(a>26)&(z<68)&(kind==keys.index('bore')),[8,10,14],.93)
    return np.clip(rgb,6,215)

def bake():
    geo=[];normals=[];kinds=[];seams=[]
    for o in objects:
        bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
        for f in bm.faces:
            geo.append([v.co[:] for v in f.verts])
            normals.append(f.normal[:]);kinds.append(f.material_index)
            seams.append([max(0,min(1,(e.calc_face_angle_signed(0)-.416)*2.8)) for e in [f.edges[1],f.edges[2],f.edges[0]]])
        bm.free()
    geo=np.array(geo)
    ao=occlusion(geo,np.array(normals))
    size=1024;ss=2
    y,x,ids,bc=raster(uv,size*ss)
    delta=geo[:,[1,2,0]]-geo[:,[2,0,1]]
    area=np.linalg.norm(np.cross(delta[:,0],delta[:,1]),axis=1)
    heights=area[:,None]/np.maximum(np.linalg.norm(delta,axis=2),1e-10)
    wear=(np.clip(1-bc*heights[ids]/.002,0,1)*np.array(seams)[ids]).max(1)
    pos=(geo[ids]*bc[:,:,None]).sum(1)*1000
    kinds=np.array(kinds)[ids]
    rgb=paint(-pos[:,1],pos[:,0],pos[:,2],kinds,wear)
    metal=~np.isin(kinds,[keys.index(k) for k in ('rubber','poly','cheek','bore','ice','lens','slot')])
    rgb*=1-.25*(np.clip(np.array(normals)[ids,2],0,1)**2*metal)[:,None]
    light=kinds==keys.index('ice')
    rgb[light]=[7,22,44]
    # Distance to each luminous stripe's centre in model space, independent of UV rotation.
    if P['light']:
        station=-pos[:,1]; height=pos[:,2]
        t=np.where(station>690,(abs(height-90)-20)/3,
            np.where(station>175,(height-97)/4.25,
            np.where(height>120,(height-142)/14,
            np.where(station<0,(height-60.5)/3.5,(height-84)/5))))
        ice=np.array([112.,182.,250.])+np.exp(-3.8*t*t)[:,None]*[25.,20.,5.]
        ice*=light[:,None]
    bins=(y//ss)*size+x//ss
    counts=np.bincount(bins,minlength=size*size)
    atlas=np.stack([np.bincount(bins,weights=c,minlength=size*size)/np.maximum(counts,1) for c in rgb.T],1).reshape(size,size,3)
    atlas*=np.repeat(np.repeat(ao,2,axis=0),2,axis=1)[:,:,None]
    glow=np.zeros_like(atlas)
    if P['light']:
        for j in range(3):
            glow[:,:,j]=(np.bincount(bins,weights=ice[:,j],minlength=size*size)/np.maximum(counts,1)).reshape(size,size)
        assert glow.max()>250
    occupied=counts.reshape(size,size)>0
    for _ in range(5):
        old=occupied.copy()
        for offset in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            extend=np.roll(old,offset,(0,1))&~occupied
            atlas[extend]=np.roll(atlas,offset,(0,1))[extend]
            glow[extend]=np.roll(glow,offset,(0,1))[extend]
            occupied|=extend
    atlas[~occupied]=[29,31,34]
    img=bpy.data.images.new(NAME+'_d',size,size,alpha=False,float_buffer=False)
    img.colorspace_settings.name='sRGB'
    pixels=np.ones((size,size,4),np.float32)
    pixels[:,:,:3]=np.clip(atlas/255.,0,1)
    img.pixels.foreach_set(pixels.ravel())
    img.file_format='PNG';img.filepath_raw=str(ROOT/'textures'/(NAME+'_d.png'));img.save()
    mat,bsdf=material('m_'+NAME)
    if MK==3:bsdf.inputs['Specular IOR Level'].default_value=.085
    bind_texture(mat,bsdf,img)
    if P['light']:
        emission=bpy.data.images.new(NAME+'_e',size,size,alpha=False,float_buffer=False)
        pixels[:,:,:3]=glow/255.
        emission.pixels.foreach_set(pixels.ravel())
        emission.file_format='PNG';emission.filepath_raw=str(ROOT/'textures'/(NAME+'_e.png'));emission.save()
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image=emission;tex.location=(-560,-130)
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value=.94
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return img
def publish():
    img=bake()
    sockets={'muzzle':(0,-.717,.090),'left_handler':(0,-.285,.050)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p
        empty.rotation_euler=(0,0,0)
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert sum(map(tri_count,objects))<=6500
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    assert w<=.075 and l==1.009
    assert not np.any((abs(coords[:,0])<.06)&(coords[:,1]>-.38)&(coords[:,1]<-.19)&(coords[:,2]>-.05)&(coords[:,2]<.047))
    meta=dict(name='Division Rifle MK-'+str(MK),units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+'_'+suffix+'.png' for suffix in ('de' if P['light'] else 'd')],material='m_'+NAME,
              reference=dict(mesh='ballistic_rifle_obj__6.obj',magazine='ballistic_rifle_mag_obj.obj',icon_px=[560,224],
                             prefab_model_scale=.66,axes='Unity +Z forward, +Y up, unscaled local sockets'))
    meta['socket_rotation_degrees']={name:[0,0,0] for name in sockets}
    print(json.dumps(meta),flush=True)
    (ROOT/'models'/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
    # RELATIVE preserves ../textures for the portable FBX + PNG pair.
    bpy.ops.export_scene.fbx(filepath=str(ROOT/'models'/(NAME+'.fbx')),use_selection=True,
        object_types={'MESH','EMPTY'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',global_scale=1.,
        axis_forward='-Z',axis_up='Y',bake_space_transform=True,use_mesh_modifiers=True,
        mesh_smooth_type='FACE',use_tspace=True,use_triangles=True,add_leaf_bones=False,
        path_mode='RELATIVE',embed_textures=False,bake_anim=False)
    for m in paints:
        if not m.users:bpy.data.materials.remove(m)
    bpy.ops.object.select_all(action='DESELECT')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.shading.color_type='TEXTURE'
            view.region_3d.view_distance=.81
            view.region_3d.view_location=(0,-.21,.04)
            view.region_3d.view_rotation=Vector((-1,.44,-.28)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective='ORTHO'
    # A second Save As to the same folder can retain absolute paths from the
    # newly generated images. Author explicit paths relative to models/.
    bpy.data.orphans_purge(do_recursive=True)
    for image in bpy.data.images:
        if image.name.startswith(NAME):image.filepath='//../textures/'+image.name+'.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=False,compress=True)
def build(mark):
    global MK,P,NAME,objects,uv
    MK=mark; P=MARKS[MK]; NAME='division_rifle_mk'+str(MK)+'_v2'
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.data.orphans_purge(do_recursive=True)
    prepare()
    body=Hull();chassis(body);fasteners(body)
    (block_sight if P['rail'] else sight)(body)
    clip=Hull();magazine(clip)
    stem=NAME.removesuffix('_v2')
    objects=[body.build(stem),clip.build(stem+'_mag')]
    for obj in objects:strip_buried(obj)
    if not DRAFT:
        uv=unwrap()
        if '--uv-check' in sys.argv:return
        publish()
    boards(TMP)
    if DRAFT:
        shutil.copyfile(TMP/(NAME+'_side.png'),TMP/(NAME+'_draft.png'))

chosen=[m for m in MARKS if '--mk'+str(m) in sys.argv] or list(MARKS)
if not any(flag in sys.argv for flag in ('--uv-check','--draft','--reuse-baseline')):
    for mark in chosen:baseline_views(mark)
if '--baseline-only' in sys.argv:sys.exit(0)
for mark in chosen:build(mark)
if '--uv-check' not in sys.argv:
    subprocess.run([shutil.which('python'),'-B','-c',SHEET,str(TMP),str(ROOT),'draft' if DRAFT else 'final',*map(str,chosen)],check=True)

def grip_check(mark):
    stem='division_rifle_mk'+str(mark)+'_v2'
    out=TMP/(stem+'_grip.png')
    result=subprocess.run([bpy.app.binary_path,'--background','--factory-startup','--python-exit-code','1',
        '--python',str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(stem+'.fbx')),
        '--tex',str(ROOT/'textures'/(stem+'_d.png')),'--out',str(out)],
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
    print(result.stdout,flush=True)
    result.check_returncode()
    assert 'vertices inside = 0 (want 0)' in result.stdout
    shutil.copyfile(out,ROOT/'renders'/out.name)
if '--grips' in sys.argv and not DRAFT and '--uv-check' not in sys.argv:
    for mark in chosen:grip_check(mark)

