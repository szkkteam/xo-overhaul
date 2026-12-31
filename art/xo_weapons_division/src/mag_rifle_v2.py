"""MAG rifles | Blender 5.3 from repo root, system Python with Pillow for sheets.
blender -b --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/mag_rifle_v2.py
Optional -- --mark 1 --draft for a single geometry proof, --skip-grip for look development.
--reuse-baseline uses existing v1 tiles only when lighting and framing are unchanged.
--sheets-only assembles all comparison sheets from the scratch renders.
Mesh, atlas packing and AO derived from the Division rifle and minigun pipelines.
"""
from pathlib import Path
import math, sys, json, subprocess
from math import sin, cos, pi
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(REPO/'tools/art/blender'))
from _game import apply_mod, tri_count
for folder in ['models','textures','renders','tmp']:
    (ROOT/folder).mkdir(exist_ok=True)
DRAFT = '--draft' in sys.argv
S = bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.preferences.filepaths.save_version = 0
S.unit_settings.system='METRIC'
S.view_settings.view_transform='Standard'
S.render.engine='CYCLES'
S.cycles.samples=3 if DRAFT else 9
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
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.31,.33,.36,1)
COL=dict(soot='3e3d3c',steel='8e9090',plate='727474',rubber='252526',poly='373534',
         blued='363535',black='1c1c1d',frame='504f4d',slot='121416',rib='2a2a2b',rim='5c5e5f',
         bore='212124',pad='858786',scope='545558',collar='858785',handle='777775',
         mag='656768',foot='373739',wire='b2643e',flange='858688',band='ba693e',inlay='33312f',
         fore='424141',rail='909292',rod='646668',cable='302e34',tooth='514c49',yoke='919394')
COL.update(soot='262320',poly='282423',black='111010',rubber='191819',blued='211f20',
           fore='343131',plate='888989',frame='504e4c',rim='646466',mag='616364',foot='262526',
           inlay='343131',slot='0e0e10',cable='232026',rod='434140',tooth='68615a',
           scope='606163',band='c37345',pad='898b8b',steel='989a9a',handle='92918e')
keys=list(COL)
palette=np.array([list(bytes.fromhex(c)) for c in COL.values()],float)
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
paints=[]
for k,c in zip(keys,palette):
    m,shader=material(k)
    shader.inputs[0].default_value=(*linear(c),1)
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
            self.face(face,c if isinstance(c,str) else c[i])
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
        bm.normal_update()
        for group,w in groups:
            edges={e for v in group for e in v.link_edges if e.is_manifold and e.calc_face_angle(0)>.05}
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

# Outlines in icon pixels, transverse dimensions and bevel radii in mm.
MARKS={
    1:dict(front=627,coils=(106,222),length=42,yoke=None,iron=True,closed=False,hot=False),
    2:dict(front=688,coils=(70,142,222),length=46,yoke=66,iron=False,closed=False,hot=False),
    3:dict(front=752,coils=(30,88,146,222),length=44,yoke=26,iron=False,closed=True,hot=True)
}
def F(u):return (392-u)*1.9
def Z(v):return 116+(91-v)*1.9
def profile(points):return [(F(u),Z(v)) for u,v in points]
def box(a,b,c,d,r=0):
    if not r:return [(a,b),(c,b),(c,d),(a,d)]
    return [(a+r,b),(c-r,b),(c,b+r),(c,d-r),(c-r,d),(a+r,d),(a,d-r),(a,b+r)]
def slab(h,pts,w,k,b=1.6):
    h.plate(profile(pts),-w/2,w/2,k,b)
def pair(h,pts,a,b,k,r=1.1):
    h.pair(profile(pts),a,b,k,r)
def spindle(h,u,v,base,rad):
    # Recessed screw with a chamfered head. No back caps against the plate.
    for sign in (-1,1):
        rings=[]
        for a,r,k in [(base-.2,rad,'black'),(base+.9,rad,'black'),(base+1.6,rad-.8,'steel'),(base+1.6,rad-1.6,'steel'),(base+1,rad-2.1,'frame')]:
            rings.append(([(F(u)+r*sin(t*sign*pi/8),sign*a,Z(v)+r*cos(t*sign*pi/8)) for t in range(16)],k))
        h.sweep(rings,None,'frame')
def butt(h):
    outer=[(424,78),(532,76),(532,134),(506,134),(446,102),(424,102)]
    if spec['closed']:
        slab(h,outer,32,'soot',3)
        pair(h,box(448,84,524,106,3),15.6,19,'steel',1.8)
        pair(h,box(438,98,512,124,4),15,24,'rim',2)
        for i in range(4):
            u=445+15.5*i
            pair(h,box(u,103,u+13.5,119,1.5),23.8,27,'band',1.1)
    else:
        # Continuous annulus, including the inside walls of the stock window.
        inner=[(458,90),(518,89),(518,118),(506,116),(464,93.25),(460,91.08)]
        start=len(h.v)
        def loop(pts,a):return h.ring([(x,a,z) for x,z in profile(pts)])
        a,b,c,d=loop(outer,-16),loop(outer,16),loop(inner,16),loop(inner,-16)
        for p,q in ((a,b),(b,c),(c,d),(d,a)):h.band(q,p,'soot')
        h.chamfers.append((start,len(h.v),2.3))
        pair(h,[(452,79.8),(525,78.8),(525,85.5),(458,86.3)],15.7,17.8,'frame',1)
        pair(h,box(519,88,528,129),15.8,17,'poly',.7)
    slab(h,[(531,74),((392+281/1.9),76),((392+281/1.9),134),(531,136)],38,'pad',2)
    pair(h,[(429,80),(442,80),(437,100),(429,100)],15.6,18.3,'frame',1.1)

def action(h):
    slab(h,[(278,68),(284,64),(422,64),(432,72),(432,110),(426,114),(278,114)],50,'soot',3.3)
    pair(h,[(288,74),(412,74),(420,82),(420,95),(392,95),(384,104),(300,104),(288,95)],24.7,28.7,'plate',2)
    pair(h,[(394,103),(398,102),(426,102),(426,109),(394,111)],24.7,26.2,'frame',.8)
    pair(h,[(386,65),(404,65),(404,72.5),(386,72.5)],24,30,'handle',2)
    slab(h,box(276,66,284,112),56,'collar',1.7)
    # Give the three-bar port an angled shoulder to clear the sloped vent insert.
    bezel=box(316,77.5,339+9*(mk-1),98.5,3)
    if mk==3:bezel=[(319,77.5),(354,77.5),(357,80.5),(357,85),(349,98.5),(319,98.5),(316,95.5),(316,80.5)]
    pair(h,[(364,75.75),(406,75.75),(415,82.5),(415,93.25),(386,93.25),(378,99),(350,99)],28.4,30.2,'inlay',.85)
    pair(h,bezel,28.4,30.3,'frame',.95)
    pair(h,[(290,66.1),(380,66.1),(376,71.5),(290,71.5)],24.7,26.4,'rim',.6)
    pair(h,box(321,81,325+9*mk,95),30,31.2,'slot',.7)
    for i in range(mk):
        u=323.4+i*9
        pair(h,box(u,83.5,u+6.8,92.5),31,32.8,'band',.65)
    for u,v in [(295,80.5),(305,98),(412,88)]:
        spindle(h,u,v,30.2 if u==412 else 28.7,4.35)
    # Bake the four vent pockets into the insert, avoiding raised black fins.
    if spec['iron']:
        slab(h,box(300,56,420,65,2),29,'soot',2.2)
        slab(h,[(306,57),(311,42),(317,42),(320,57)],13,'steel',1.4)
        for sign in (-1,1):h.plate(profile([(396,57),(400,44),(410,44),(414,57)]),min(sign*6,sign*13),max(sign*6,sign*13),'steel',1.4)
        slab(h,[(396,57),(398,51),(412,51),(414,57)],21,'steel',1.1)
    else:
        slab(h,box(324,56,396,65),24,'soot',2)
        slab(h,[(312,40),(400,40),(408,45),(408,57),(316,57),(312,53)],32,'scope',2.8)
        slab(h,box(308,38,316,58,1.5),36,'steel',1.6)
        pair(h,box(326,45,390,49),15.9,17,'slot',.6)

def hand(h):
    # Division MK-1 finger clearances and rake, raised to the MAG receiver.
    def grip(points,w,k,r):
        h.plate([(x,z+54) for x,z in points],-w,w,k,r)
    grip([(-22,30),(-19,15),(-25,-4),(-63,-74),(-61,-80),(-22,-90),
          (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],17,'poly',5.5)
    grip([(-64,-69),(-71,-77),(-70,-83),(-16,-98),(-13,-85)],18,'rubber',2.5)
    grip([(13,-12),(22,-20),(62,-20),(80,-7),(79,24),(71,24),(70,-4),
          (59,-13),(26,-13),(15,-5)],8,'blued',1.8)
    grip([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],5,'black',1.25)
    # Continuous hand rest, slightly extended past the measured contact patch.
    h.plate([(384,83),(384,66),(373,50),(178,50),(178,82)],-27,27,'fore',1.7)

def magazine(h):
    h.plate([(168,77),(85,77),(94,-46),(177,-46)],-15,15,'mag',2.4)
    for i in range(mk):
        z=46-i*25
        x=168+(77-z)*9/123
        h.plate([(x+2,z),(x-85,z),(x-84.4,z-8.5),(x+2.6,z-8.5)],-17,17,'band',1.2)
    h.plate([(178,-42),(89,-42),(89,-55),(178,-55)],-17,17,'foot',1.7)

def coil(h,u,w):
    # Hollow sleeve. A continuous return through the bore avoids internal caps.
    a=F(u+spec['length']);b=F(u)
    rings=[]
    for x,r,d,role in [(a,12,37,'bore'),(a,w-2,51,'flange'),(a+2,w,53,'flange'),
       (a+7,w,53,'flange'),(a+8.5,w-1.5,51.5,'flange'),(a+8.5,w-3,49,'black'),
       (a+10,w-2,50,'wire'),(b-10,w-2,50,'wire'),(b-8.5,w-3,49,'wire'),
       (b-8.5,w-1.5,51.5,'black'),(b-7,w,53,'flange'),(b-2,w,53,'flange'),
       (b,w-2,51,'flange'),(b,12,37,'flange')]:
        rings.append((section(x,r,116-d,116+d,3 if r==12 else 10+(r-w)*.65),role))
    h.sweep(rings+[rings[0]])

def cable(h):
    # Braided feed on the visible cheek, routed up and over the palm limit.
    pts=[(263 if mk==1 else 266,28,77),(266 if mk==1 else 269,32,74),
         (271,33,65),(275,33,59),(279,33,56.7),(283,33,56.5),(287,33,58),(293,31,63),(295,24,66),(295,19,68)]
    path=[Vector((F(u),a,z)) for u,a,z in pts]
    rings=[]
    for i,p in enumerate(path):
        axis=(path[min(len(pts)-1,i+1)]-path[max(0,i-1)]).normalized()
        a=axis.cross(Vector((0,0,1))).normalized()
        b=axis.cross(a)
        rings.append(([p+5.9*(a*cos(j*pi/8)+b*sin(j*pi/8)) for j in range(16)],'cable'))
    h.sweep(rings)
    # Feed socket on the cable side. Solid back where the plug projects below the action.
    h.plate(profile(box(288,112,298,121,2)),18,27,'black',1)

def forward(h):
    m=392-spec['front']/1.9
    for v in (72,99):
        points=[(m+7,v),(280,v),(280,v+11),(m,v+11),(m,v+6)] if v==72 else [(m,v),(280,v),(280,v+11),(m+7,v+11),(m,v+5)]
        slab(h,points,22,'rail',1.8)
    for u in spec['coils']:coil(h,u,30 if u==222 else 37.5)
    a=spec['yoke']
    if a is not None:slab(h,[(a+5,58),(267,58),(272,65),(a,65)],30,'yoke',1.5)
    # Thin axial guide, daylight on both sides.
    turned(h,[(F(278),3,'rod'),(spec['front']-(15 if mk==3 else 26),3,'rod')],116,16,None,'rod')
    # Put the teeth only in open bays, with no end caps against the rails.
    ends=[m+11]+[u+spec['length'] for u in spec['coils']]
    for lo,hi in zip(ends,spec['coils']):
        count=int((hi-lo)/12.6)
        for i in range(count):
            u=(lo+hi)/2+(i-(count-1)/2)*12.6
            for v,sg in [(83,1),(99,-1)]:
                rings=[]
                for depth,r,w in [(-.35,4.4,7.5),(3.5,2.55,7.5),(4,2.05,6.6)]:
                    rings.append(([(F(u+j*r),q*w,Z(v+sg*depth)) for j,q in
                                   [(-1,-sg),(1,-sg),(1,sg),(-1,sg)]],'tooth'))
                h.sweep(rings,None,'tooth')
    if mk<3:
        for v in (77.5,104.5):
            spindle(h,m+7,v,11,3.55)
    cable(h)
def bind_texture(m,shader,img):
    tex=m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    tex.location=(-560,240)
    m.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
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
    """Deterministic angular charts and joint skyline packing in half-pixel units."""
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
            # Allocate atlas space by visibility, keeping both sides unique.
            main=me.polygons[int(group[np.argmax(areas[group])])]
            role=keys[main.material_index]
            lateral=abs(n[0])>.82
            scale=.91
            if role in ('plate','inlay','mag','rim') and lateral:scale=1.65
            elif role in ('frame','band','slot','collar','scope','foot') and lateral:scale=1.25
            elif role=='soot' and lateral and abs(pts[main.index,:,0].mean())>22:scale=1.29
            elif role=='wire':scale=1.18
            elif role in ('bore','tooth','rod','cable') or areas[group].sum()<.00009:scale=.68
            elif role=='flange' and abs(n[1])>.8:scale=.78
            local*=scale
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
    # keeps the narrow chamfers and recessed edges from vanishing at 1024.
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
    # Finite-radius, cosine-weighted hemispherical visibility, including feed-tray contact.
    tree=BVHTree.FromPolygons([Vector(v) for v in geo.reshape(-1,3)],np.arange(len(geo)*3).reshape(-1,3).tolist(),all_triangles=True)
    y,x,ids,bc=raster(uv,1024)
    points=(geo[ids]*bc[:,:,None]).sum(1)
    ns=normals[ids]
    base=np.cross(ns,np.where((abs(ns[:,2])>.94)[:,None],[1.,0,0],[0.,0,1.]))
    base/=np.linalg.norm(base,axis=1)[:,None]
    other=np.cross(ns,base)
    count=12
    theta=np.random.default_rng(763).uniform(0,2*pi,len(x))
    origin=[Vector(p) for p in points+ns*.00006]
    shade=np.zeros(len(x))
    for j in range(count):
        r=math.sqrt((j+.5)/count)
        angle=theta+j*2.399963
        direction=(base*np.cos(angle)[:,None]+other*np.sin(angle)[:,None])*r+ns*math.sqrt(1-r*r)
        distances=np.fromiter((tree.ray_cast(p,Vector(d),.044)[3] or .044 for p,d in zip(origin,direction)),float,len(x))
        shade+=np.maximum(0,1-distances/.044)
    ao=np.ones((1024,1024));ao[y,x]=1-.82*shade/count
    print('AO texels',len(y),'mean',ao[y,x].mean(),flush=True)
    return ao


def paint(x,y,z,kind,wear,up):
    # All marks use the same material recipes, indexed before the final material merge.
    u=392-x/1.9;v=91+(116-z)/1.9;a=abs(y)
    rgb=palette[kind].copy()
    def k(name):return kind==keys.index(name)
    def mark(test,color,alpha=1.):
        rgb[test]=rgb[test]*(1-alpha)+np.array(color)*alpha
    def box2(x,y,w,h):return (abs(x)<w*.5)&(abs(y)<h*.5)
    def dot(mask,du,dv,r):
        d=du**2+dv**2
        mark(mask&(d<(r+.32)**2),[172,171,168])
        mark(mask&(d<r*r),[23,24,25])
        mark(mask&(d<(r*.62)**2),[69,67,65])
        mark(mask&(d<(r*.64)**2)&(abs(dv+.14*du)<.29),[15,16,19])
    # Each exposed length contains an integer number of turns, wound around all four sides.
    start=np.searchsorted(spec['coils'],u+.01)-1
    offset=(u-np.asarray(spec['coils'])[start])*1.9
    length=spec['length']*1.9
    wire=k('wire')
    t=(offset-8.5)/(length-17)*(11 if mk==1 else 12)
    # A thin specular crest rolls across the turns. Keep the valleys burnt brown.
    phase=t%1
    groove=np.minimum(phase,1-phase)
    ridge=np.exp(-((phase-.39)/.125)**2)
    belly=np.clip((z-87)/65,0,1)
    shoulder=np.exp(-((z-139)/15)**2)
    core=np.clip((groove-.130)*7.5,0,1)
    copper=(np.array([27.,10.,6.])+core[:,None]*(
        np.array([64.,29.,14.])+belly[:,None]*[79,49,26]+shoulder[:,None]*[54,36,21]
        +ridge[:,None]*(.24+.76*belly[:,None])*[87,73,55]))
    copper*= (.79+.21*np.clip((z-108)/22,0,1))[:,None]
    rgb[wire]=copper[wire]
    dot(k('flange')&(a>27),np.minimum(offset,length-offset)/1.9-2.25,abs(v-91)-22,1.05)
    lit=(k('rod')|(wire&(abs(z-73.5)<2.9)&(a>24)))&spec['hot']
    rail=k('rail')&(a>9.7)
    d=abs(v-91)
    mark(rail&(x<spec['front']-31)&(abs(d-13.2)<1.9),[69,70,72])
    mark(rail&(x<spec['front']-31)&(abs(d-11.45)<.35),[183,185,187])
    mark(rail&(x>spec['front']-21),[103,104,104],.65)
    # Butt tread, clamp grooves, yoke fasteners and longitudinal brushed strip.
    for mask,start,step in [(k('pad')&(u>533)&(u<538.5),81,5),(k('collar')&(u>277.5)&(u<282.5),73,6)]:
        vv=(v-start)%step
        mark(mask&(v>=start)&(v<start+step*10)&(vv<1.46),[50,51,53])
        mark(mask&(v>=start)&(v<start+step*10)&(abs(vv-1.85)<.42),[183,184,182])
    if mk>1:
        f=spec['yoke'];mask=k('yoke')
        dot(mask&(a>13),((u-f-2)%24)-12,v-61.5,1.72)
        dot(mask&(v<59),((u-f-2)%24)-12,y*.6,2.1)
        mark(mask&(v<58.5)&(abs(y)>9)&(abs(y)<11),[85,88,89])
        # Milled flats alternate with the countersunk yoke bolts.
        flat=mask&(a>13)&(abs(((u-f-2)%24)-12)>6)&(abs(v-61.7)<1.9)
        mark(flat,[75,76,77])
        mark(flat&(v>62.8),[182,183,181])
        mark(k('scope')&(a>15)&box2(u-358,v-53,76,3),[57,57,59])
        dot(k('scope')&(a>15),abs(u-358)-33,v-53,1.26)
        mark(k('scope')&(a>15)&(u>394)&(v<48)&(v>41+.4*(u-394)),[133,134,135])
    if mk==3:
        dot(k('rim')&(a>23),abs(u-475)-34,abs(v-111)-9,1.13)
        dot(k('steel')&(u>440),abs(u-486)-35,v-87,1.12)
        mark(k('steel')&box2(u-480,v-94.5,53,12)&((u-455)%9<5),[18,19,21])
    mask=k('fore')&(a>25)
    p=u-.34*(122-v)
    mark(mask&(p>210)&(p<275)&(v>116)&(v<122.6)&((p-210)%11<6.4),[17,18,19])
    mark(mask&(p>210)&(p<275)&(abs(v-122.8)<.37)&((p-210)%11<6.4),[128,129,130])
    mark(mask&(u>198)&(u<277)&box2(u-241,v-112,89,2.3),[92,90,88])
    # Pressed magazine and individually numbered witness bands.
    q=x-(85+(77-z)*9/123)
    mask=k('mag')&(a>14)
    rgb[mask]*=(.78+.29*np.clip((z[mask]+45)/110,0,1))[:,None]
    mark(mask&(q<15),[39,38,38])
    mark(mask&(abs(q-15)<.9),[128,129,127])
    low=46-(mk-1)*25-21
    well=mask&(q>25)&(q<73)
    stamped=((z<70)&(z>54))|((z<low)&(z>-37))
    mark(well&stamped,[57,56,55])
    mark(well&stamped&((q>71)|(z>low-1.6)&(z<=low)|(z>68)),[23,22,22])
    mark(well&stamped&((q<26.5)|(z<-35.4)),[116,115,113])
    mark(mask&((abs((z-37.5+25*(mk-1))%25-.7)<1.1)&(z>34-25*(mk-1))&(z<46)),[31,29,28])
    mark(well&((abs(z-low)<1)|(abs(z-54)<1)),[139,141,142])
    if mk<3:dot(well&(q>28)&(q<71),(q-49+8)%16/1.9-8/1.9,(z-(low-37)/2)/1.9,1.43)
    mark(k('foot')&(a>16)&box2(x-134,z+49,68,4),[89,90,91])
    rgb[k('band')]*=(.78+.4*np.clip((z[k('band')]+36)%25/20,0,1))[:,None]
    # Checkered insert in the pistol grip.
    q=x-.49*z+25
    mask=k('poly')&(a>15)&(z<51)&(z>-25)&(abs(q)<15)
    mark(mask,[76,72,68])
    mark(mask&(((q+z)%6<1.75)|((q-z)%6<1.75)),[39,37,35])
    mark(mask&((q+z)%6>5.35),[108,102,93])
    mark(mask&((z-.13*q)%11<3),[30,29,28])
    dot(k('poly')&(a>15),u-407,v-125,1.35)
    mask=k('soot')&(a>24)
    seam=v-np.clip(109-.9*(u-388),100,109)
    mark(mask&(abs(seam)<.61),[17,16,17])
    mark(mask&(abs(seam+.96)<.35),[127,126,126])
    # Shared receiver detailing on both sides. Bevel lighting stays in the bake.
    strip=k('rim')&(u>295)&(u<364)&((u-296)%8<3.65)
    mark(strip&(abs(v-68.8)<2.33),[12,12,14])
    mark(strip&(abs(v-71.12)<.30),[171,170,165])
    plate=k('plate')&(a>28)
    rgb[plate]*=(.67+.40*np.clip((104-v[plate])/26,0,1))[:,None]
    mark(plate&box2(u-300,v-90.4,14,1.55)&((u-293)%5<3.9),[227,224,210])
    dot(plate,u-(344 if mk==1 else 353 if mk==2 else 362),abs(v-88)-8.5,1.22)
    vent=k('inlay')&(a>29.9)
    slant=u-372+(v-91.5)*.37
    cut=vent&(slant>=0)&(slant<30)&(slant%8.5<3.92)
    mark(cut&(v>80)&(v<91.7),[10,10,12])
    mark(cut&(v>91.65)&(v<92.45),[133,132,129])
    mark(vent&(v<76.7),[21,20,19])
    dot(vent&(mk==3),u-361,abs(v-88)-8.5,1.18)
    mark(mask&(u>421)&(u<429)&(v>77)&(v<97),[76,74,72])
    mark(mask&(u>421)&(u<429)&(abs(v-77.2)<.42),[135,134,130])
    # Dark seating line at the base of each large plate.
    mark(plate&(v>102.8),[57,55,53])
    mark(k('frame')&(v>77)&(v<99)&(u>315)&(u<359)&(a>29.9)&(v<78.55),[32,30,28])
    dot(k('frame')&(v>103)&(u>398),abs(u-411)-9,v-106,1.25)
    # Broken edge polish and narrow, discontinuous scratches.
    noise=np.random.default_rng(1784).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=2.3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*4+brushed+mottled+scratch*34+wear*(19+10*noise))[:,None]
    # A small amount of broken edge wear survives the engine's directional key.
    steel=k('yoke')|k('flange')|k('rail')|k('steel')|k('collar')|k('pad')|k('handle')
    rgb[steel]*=(1-.25*np.maximum(up[steel],0)**2)[:,None]
    rgb[wire]*=(1-.11*np.maximum(up[wire],0))[:,None]
    # Dark optic glass on both ends, clear of the satin rim.
    if mk>1:
        lens=((k('steel')&(u<308.35))|(k('scope')&(u>407.65)))&box2(y,v-48,23,10)
        mark(lens,[25,28,30])
        mark(lens&(v<46.5),[61,61,60])
        mark(lens&(v<45.2),[114,105,90])
    if mk==3:
        cells=k('band')&(u>440)
        rgb[cells]*=(.56+.51*np.clip((119-v[cells])/15,0,1))[:,None]
        mark(cells&(((u-445)%15.5)<1.6),[86,44,27],.67)
    mark(lit,[255,121,34])
    return np.clip(rgb,5,255),lit

def atlas_image(name,rgb,bins,counts,ao=None):
    size=1024
    atlas=np.stack([np.bincount(bins,weights=c,minlength=size*size)/np.maximum(counts,1) for c in rgb.T],1).reshape(size,size,3)
    if ao is not None:atlas*=ao[:,:,None]
    occupied=counts.reshape(size,size)>0
    for _ in range(5):
        old=occupied.copy()
        for offset in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            extend=np.roll(old,offset,(0,1))&~occupied
            atlas[extend]=np.roll(atlas,offset,(0,1))[extend]
            occupied|=extend
    if ao is not None:atlas[~occupied]=[29,31,34]
    img=bpy.data.images.new(NAME+name,size,size,alpha=False,float_buffer=False)
    img.colorspace_settings.name='sRGB'
    pixels=np.ones((size,size,4),np.float32)
    pixels[:,:,:3]=np.clip(atlas/255.,0,1)
    img.pixels.foreach_set(pixels.ravel())
    img.file_format='PNG';img.filepath_raw=str(ROOT/'textures'/(img.name+'.png'));img.save()
    print(img.name,flush=True)
    return img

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

    bins=(y//ss)*size+x//ss
    counts=np.bincount(bins,minlength=size*size)
    rgb,lit=paint(-pos[:,1],pos[:,0],pos[:,2],np.array(kinds)[ids],wear,np.asarray(normals)[ids,2])
    img=atlas_image('_d',rgb,bins,counts,ao)
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,img)
    if spec['hot']:
        emission=atlas_image('_e',lit[:,None]*[255.,100.,18.],bins,counts)
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image=emission
        tex.location=(-560,-110)
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value=1.65
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return img

def publish():
    img=bake()
    sockets={'muzzle':(0,-spec['front']/1000,.116),'left_handler':(0,-.285,.050)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 4500<=sum(tri_count(o) for o in objects)<=6500
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    meta=dict(name='MAG Rifle MK-%d'%mk,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in (['_d','_e'] if spec['hot'] else ['_d'])],
              material='m_'+NAME,reference='../refs/xo_mag_rifle_mk%d_x3.png'%mk)
    print(json.dumps(meta),flush=True)
    (ROOT/'models'/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
    # RELATIVE preserves ../textures for the portable FBX + PNG pair.
    bpy.ops.export_scene.fbx(filepath=str(ROOT/'models'/(NAME+'.fbx')),use_selection=True,
        object_types={'MESH','EMPTY'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',global_scale=1.,
        axis_forward='-Z',axis_up='Y',bake_space_transform=True,use_mesh_modifiers=True,
        mesh_smooth_type='FACE',use_tspace=True,use_triangles=True,add_leaf_bones=False,
        path_mode='RELATIVE',embed_textures=False,bake_anim=False)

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
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=True,compress=True)


def boards():
    for pos,power,size,col in [((.9,-.55,1.3),32,1.05,(1,.96,.89)),
                 ((1.2,.7,.2),15,1.1,(.86,.91,1)),((-.6,.2,.9),29,.85,(.86,.91,1))]:
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power; data.shape='DISK';data.size=size;data.color=col
        light=bpy.data.objects.new('Light',data)
        S.collection.objects.link(light)
        light.location=pos
        light.rotation_euler=(Vector((0,-.2,.05))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Ortho')
    cam=bpy.data.objects.new('Camera',data)
    S.collection.objects.link(cam); S.camera=cam
    data.type='ORTHO'
    def take(name,direction,height,centre,span):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if name!='top' else (0,0,pi/2)
        data.ortho_scale=span
        S.render.resolution_x=1250 if DRAFT else 2100
        S.render.resolution_y=round(S.render.resolution_x*height/span)
        S.render.filepath=str(tmp/(NAME+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    mid=(0,(281-spec['front'])/2000,.079)
    take('side',(1,0,0),.318,mid,1.10)
    take('top',(0,0,1),.16,mid,1.10)
    take('iso',(1,-.85,.56),.55,mid,.97)
    take('battle',(1,-.40,math.sqrt(1.16)),.47,mid,1.1)
    # Bring in the preserved source for a true A/B, sharing lights, exposure and camera.
    if not DRAFT and '--reuse-baseline' not in sys.argv:
        for obj in objects:obj.hide_render=True
        original=NAME.removesuffix('_v2')
        with bpy.data.libraries.load(str(ROOT/'models'/(original+'.blend')),link=True) as (src,dst):
            dst.objects=[original,original+'_mag']
        for obj in dst.objects:S.collection.objects.link(obj)
        take('before',(1,0,0),.318,mid,1.10)
        take('before_battle',(1,-.40,math.sqrt(1.16)),.47,mid,1.1)
        for obj in dst.objects:S.collection.objects.unlink(obj)


def build(mark):
    global mk,spec,NAME,objects,uv
    mk=mark;spec=MARKS[mk];NAME='mag_rifle_mk%d_v2'%mk
    for ob in list(S.objects):bpy.data.objects.remove(ob,do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:bpy.data.meshes.remove(mesh)
    body=Hull();clip=Hull()
    butt(body);action(body);hand(body);forward(body);magazine(clip)
    objects=[body.build(NAME),clip.build(NAME+'_mag')]
    for obj in objects:
        strip_buried(obj)
        assert not any(abs(v.co.x)<.06 and -.38<v.co.y<-.19 and -.05<v.co.z<.047 for v in obj.data.vertices)
    if '--count' in sys.argv:return
    if not DRAFT:
        uv=unwrap()
        publish()
    boards()

tmp=ROOT/'tmp/mag/mag_rifle_v2_pass'
tmp.mkdir(exist_ok=True,parents=True)
marks=[int(sys.argv[sys.argv.index('--mark')+1])] if '--mark' in sys.argv else [1,2,3]
if '--sheets-only' not in sys.argv:
    for mark in marks:build(mark)

SHEET=r"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
root=Path(sys.argv[1])
tmp=root/'tmp/mag/mag_rifle_v2_pass'
def font(size):return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size)
def shot(n,tag):
    name='mag_rifle_mk%d_v2_'%n+tag+'.png'
    img=Image.open(tmp/name).convert('RGBA')
    return img.crop(img.getchannel('A').point(lambda a:255 if a>90 else 0).getbbox())
def paste(board,img,x,y,w,maxh=2000):
    scale=min(w/img.width,maxh/img.height)
    img=img.resize((round(img.width*scale),round(img.height*scale)),Image.Resampling.LANCZOS)
    board.paste(img,(round(x-img.width/2),round(y-img.height/2)),img)
def base(w,h,title,sub):
    out=Image.new('RGB',(w,h),(49,55,64))
    d=ImageDraw.Draw(out)
    d.rectangle((0,0,w,92),fill=(34,39,46))
    d.rectangle((42,27,49,65),fill='#db8653')
    d.text((70,46),title,font=font(36),anchor='lm',fill='#f3f2f0')
    d.text((w-45,46),sub,font=font(21),anchor='rm',fill='#b9c3cf')
    return out,d
out,d=base(2880,1397,'MAG RIFLE    /    COIL SERIES     V2','FRONT THREE-QUARTER')
d.text((1145,46),'TOP',font=font(21),anchor='lm',fill='#b9c3cf')
d.text((756,46),'SIDE',font=font(21),anchor='lm',fill='#b9c3cf')
comp,c=base(1860,2942,'MAG RIFLE    /    PROFILE STUDY     V2','WORKSPACE REFERENCE     +     BAKED MODEL      /      EQUAL SCALE')
for n,mm in enumerate([908,969,1033],1):
    y=92+435*(n-1)
    d.line((42,y,2838,y),fill='#515962',width=2)
    d.text((45,y+25),'MK-%d'%n,font=font(25),fill='#f0a16c')
    d.text((130,y+27),'%d mm'%mm,font=font(21),fill='#bdc4ca')
    for tag,x,width in [('side',514,935),('top',1475,880),('iso',2390,922)]:
        paste(out,shot(n,tag),x,y+232,width*mm/1033,377)
    y=92+950*(n-1)
    c.line((42,y,1818,y),fill='#59636d',width=2)
    ref=Image.open(root/'refs'/('xo_mag_rifle_mk%d_x3.png'%n)).convert('RGBA')
    ref=ref.crop(ref.getchannel('A').point(lambda a:255 if a>90 else 0).getbbox())
    for i,img in enumerate([ref,shot(n,'side')]):
        cy=y+238+466*i
        c.text((36,cy-24),'MK-%d'%n,font=font(26),fill='#ee9b65')
        c.text((36,cy+13),['DESIGN','V2 MODEL'][i],font=font(18),fill='#cbd1d9')
        paste(comp,img,974,cy,1640*mm/1033)
out.save(root/'renders/mag_rifle_v2_views.png')
comp.save(root/'renders/mag_rifle_v2_vs_ref.png')
# A fixed uncropped frame keeps the physical scale and grip alignment identical.
board,pen=base(2520,1634,'MAG RIFLE    /    SURFACE REVIEW','SIDE   +   45\N{DEGREE SIGN} BATTLE CAMERA     /     MATCHED SCALE')
def frame(n,tag):
    return Image.open(tmp/('mag_rifle_mk%d_v2_%s.png'%(n,tag))).convert('RGBA')
for col,label in enumerate(['V1     /     BEFORE','V2     /     AFTER']):
    cx=688+1210*col
    pen.text((cx,140),label,font=font(27),anchor='mm',fill=['#bec9d4','#f0a16c'][col])
pen.line((1293,114,1293,1590),fill='#4c5661',width=2)
for n,mm in enumerate([908,969,1033],1):
    y=183+(n-1)*478
    pen.line((42,y,2478,y),fill='#59636d',width=2)
    pen.text((41,y+24),'MK-%d'%n,font=font(26),fill='#f0a16c')
    pen.text((41,y+59),'%d mm'%mm,font=font(18),fill='#bdc4ca')
    for col,(side,battle) in enumerate([('before','before_battle'),('side','battle')]):
        cx=688+1210*col
        paste(board,frame(n,side),cx,y+185,1180)
        elevated=frame(n,battle)
        paste(board,elevated,cx-110,y+400,321)
        paste(board,elevated,cx+195,y+400,107)
        pen.text((cx+99,y+400),'3x',font=font(17),fill='#b5bec8',anchor='rm')
        pen.text((cx+260,y+400),'1x',font=font(17),fill='#b5bec8',anchor='lm')
board.save(root/'renders/mag_rifle_v2_before_after.png')
"""
def grip(n):
    name='mag_rifle_mk%d_v2'%n
    # Blender resolves bare render paths against the drive root. Always use an absolute path.
    target=tmp/(name+'_grip.png')
    subprocess.run([bpy.app.binary_path,'--background','--factory-startup','--python-exit-code','1',
        '--python',str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(name+'.fbx')),
        '--tex',str(ROOT/'textures'/(name+'_d.png')),'--out',str(target)],check=True)
    (ROOT/'renders'/target.name).write_bytes(target.read_bytes())

if not DRAFT and '--count' not in sys.argv:
    if len(marks)==3 or '--sheets' in sys.argv:
        subprocess.run(['python','-B','-c',SHEET,str(ROOT)],check=True)
    if '--skip-grip' not in sys.argv and '--sheets-only' not in sys.argv:
        for mark in marks:grip(mark)
