"""Division Minigun v2. Blender 5.3 from repository root
blender -b --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/division_minigun_v2.py
Optional -- --draft for untextured previews or -- --skip-grip to skip the separate grip run. Tables use mm forward/across/up.
Sheet assembly requires system Python + Pillow. Comparison reopens the original .blend in the same scene and light rig.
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
ASSET = 'division_minigun'  # preserve the two production mesh IDs and material
NAME = ASSET+'_v2'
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
S.cycles.samples=3 if DRAFT else 12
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
COL={'rubber':'1f2021','poly':'232425','cheek':'242526','frame':'353739',
     'case':'424341','rim':'5b5c59','black':'1b1e22','bore':'0c1014','blued':'303438',
     'alloy':'3a4648','alloy2':'495555','mag':'4c4c49','maglip':'414446',
     'steel':'595b5e','collar':'3d4044','gold':'a5874b','clamp':'515356',
     'band':'5f615f','cap':'575958','bronze':'886337','brass':'b58b47','copper':'a05f3e','slot':'16191b','rib':'292f31'}
# Lift steel without lifting the polymer shadow floor. Separate the lid from its frame.
COL.update(case='50514f',frame='3d4043',steel='66696c',clamp='66696c',rim='737774',
           band='737673',mag='575854',maglip='4c5155',cap='707371',collar='494d51',
           blued='363c40',bridge='585d60',spine='636766',heel='464a4d')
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
            if c=='alloy' and i in (0,8):
                self.inlet(face)
            else:
                self.face(face,c if isinstance(c,str) else c[i])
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
                    z=132+su*h*(1 if b.z>a.z else -1)
                    left=a.lerp(b,(z-a.z)/(b.z-a.z))
                    right=d.lerp(c,(z-d.z)/(c.z-d.z))
                    p=left.lerp(right,.5)
                    p.y-=sv*w
                    p.x-=math.copysign(depth,p.x)
                    ids.append(len(self.v))
                    self.v.append(tuple(p*.001))
            return ids
        lip=loop(20,8,3,0)
        for i,j in enumerate(outer):
            self.face([j,lip[2*i+1],lip[2*i]],'alloy')
            self.face([j,outer[(i+1)%4],lip[(2*i+2)%8],lip[2*i+1]],'alloy')
        inner=loop(18,6,2,2)
        back=loop(17,5.5,2,7)
        self.band(lip,inner,'alloy2')
        self.band(inner,back,'slot')
        self.face(back,'slot')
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
    # One skin from the recoil pad to the rotary bearing.
    for row in [
        (-340,22,-4,114,10,'rubber'),(-336,26,-8,118,11,'rubber'),
        (-319,26,-8,118,11,'rubber'),(-316,23,-5,115,10,'black'),
        (-312,24,-4,116,10,'poly'),(-255,23,9,116,11,'poly'),
        (-187,20,48,115,12,'poly'),(-156,18,57,102,12,'poly'),
        (-132,18,57,102,12,'poly'),(-127,21,54,105,12,'blued'),
        (-105,21,54,105,12,'frame'),(-101,25,48,114,12,'black'),
        (-82,33,45,138,15,'case'),(-52,33,45,138,15,'frame'),
        (-38,33,45,147,14,'blued'),(104,33,45,147,14,'frame'),
        (114,37,48,150,15,'case'),(118,37,48,150,15,'black'),
        (124,48,56,177,20,'collar'),(132,49,56,178,20,'gold'),
        (139,49,56,178,20,'collar'),(143,46,60,174,18,'black')]:
        shell(*row)
    for i in range(3):
        x=143+i*68
        def shield(offset,w,b,t,r,c):
            pts=section(x+offset,w,b,t,r)
            rows.append(([(a+(z-117)*.255*min(1,(a-143)/18,(347-a)/18),y,z) for a,y,z in pts],c))
        shield(6,53,60,181,20,'alloy2')
        shield(57,53,60,181,20,'alloy')
        shield(63,47,65,175,18,'rib')
        shield(68,47,65,175,18,'black')
    shell(352,54,59,181,24,'collar')
    shell(363,54,59,181,24,'collar')
    shell(368,51,62,178,25,'blued')
    for x,r,c in [(372,61.5,'case'),(377,61.5,'frame'),(377,56,'rim'),(379,55,'black')]:
        rows.append((circle(x,r,120),c))
    h.sweep(rows,'rubber','blued')
    # Moulded cheek piece and triangulated butt reinforcement.
    h.plate([(-309,106),(-302,119),(-216,119),(-182,109),(-195,100)],-19,19,'cheek',3)
    h.pair([(-303,20),(-307,27),(-307,85),(-300,94),(-211,94),(-186,78),
            (-201,66),(-289,20)],18,26,'rubber',2.4)
    h.plate([(-86,53),(-73,33),(-42,25),(-17,21),(37,21),(47,35),(105,39),(122,59)],-24,24,'case',3.3)
    # Rifle palm and flared toe, shortened bow for the rotary feed.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(11,-10),(16,-6),(12,2),(19,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(9,-11),(14,-19),(29,-19),(36,-12),(45,22),(38,25),(30,-8),
             (25,-12),(19,-12),(14,-6)],-8,8,'blued',1.45)
    h.plate([(19,26),(24,12),(23,3),(20,-3),(25,-2),(30,6),(30,22)],-5,5,'black',1.05)
    # Receiver cover, recessed inspection port, cocking slide and selector.
    h.pair([(-84,65),(-84,105),(-67,121),(80,121),(96,110),(96,65),(85,56),
            (54,56),(44,62),(-15,62),(-23,56),(-75,56)],31,37,'case',2.1)
    h.pair([(-26,76),(-20,103),(37,103),(49,95),(45,76)],36,39,'slot',1.15)
    h.pair([(-14,82),(-10,96),(33,96),(38,82)],38,40,'rim',.85)
    h.pair([(-57,36),(-53,46),(-32,50),(-13,44),(-14,37),(-35,33)],22,28,'blued',1.6)
    # Low folded steel service cover with a clipped rear latch. Bedded into the roof.
    h.plate([(-36,144),(-30,151),(-16,155),(78,155),(94,150),(97,144)],
            -18,18,'spine',2.2)
    h.plate([(-80,135),(-74,143),(-58,143),(-49,135)],-21,21,'heel',1.8)
    # Flat palm land, serrated shoe, and handle with through opening.
    h.plate([(151,74),(175,50),(393,50),(397,63),(361,80),(182,81)],-29,29,'poly',2.5)
    h.pair([(150,77),(177,55),(367,55),(382,71),(351,76)],26,52,'blued',2.2)
    h.plate([(140,173),(174,230),(180,234),(308,234),(315,230),(349,173),
             (316,173),(321,187),(301,216),(188,216),(169,187),(174,173)],-16,16,'bridge',3)
    for x in (161,329):
        h.pair([(x-15,177),(x-10,191),(x,197),(x+11,191),(x+17,177)],12,21,'blued',1.9)
    # Six separate turned tubes. The return profile forms a deep open bore.
    for i in range(6):
        angle=i*pi/3  # three even side rows, two tubes per row
        dy,dz=47*cos(angle),47*sin(angle)
        tube=[(376,14,'frame'),(395,14,'blued'),(398,12.4,'rim'),
              (646,12.4,'steel'),(648,14,'frame'),(652,14,'rim'),(654,13.3,'black'),
              (657,14,'blued'),(678,14,'steel'),(680,12,'rim'),(680,8.5,'frame'),
              (678,7.5,'black'),(645,7.5,'bore')]
        h.sweep([([(u,v+dy,w) for u,v,w in circle(x,r,120+dz,12)],c) for x,r,c in tube],None,'bore')
    turned(h,[(375,19,'case'),(409,19,'frame'),(413,11,'blued'),(537,11,'blued'),
              (541,10,'rim'),(541,7,'black'),(538,6,'bore')],120,16,None,'black')
    for x in (409,578):
        # Annular bands, including the inner wall between tubes.
        profile=[(-15,56,'black'),(-15,63,'frame'),(-12,66,'clamp'),(12,66,'clamp'),
                 (15,63,'clamp'),(15,56,'frame'),(13,53,'black'),(-13,53,'rib'),(-15,56,'black')]
        turned(h,[(x+dx,r,c) for dx,r,c in profile],120,24)
        for z in (88,152):
            h.pair([(x-12,z-8),(x-8,z-13),(x+8,z-13),(x+12,z-8),
                    (x+12,z+10),(x+7,z+13),(x-7,z+13),(x-12,z+10)],48,63,'clamp',1.8)

def magazine(h):
    # Lathed drum with two stepped covers. Axis is the soldier's transverse axis.
    # Spend radial samples on the silhouette. The inner concentric score is painted.
    profile=[(42.5,12,'cap'),(40,15,'rim'),(37,16,'black'),(37,47,'mag'),
             (41,51,'frame'),(41,59,'band'),(35,63,'rim'),(35,68,'black'),
             (31,72,'maglip'),(25,72,'maglip'),(23,70,'black')]
    full=[(-a,b,c) for a,b,c in profile]+[(23,70,'frame')]
    full.extend((a,b,profile[i+1][2]) for i,(a,b,_) in reversed(list(enumerate(profile[:-1]))))
    n=40
    rows=[([(107+r*cos(t*2*pi/n),y,-30-r*sin(t*2*pi/n)) for t in range(n)],c)
          for y,r,c in full]
    h.sweep(rows,'cap','cap')
    for x,z in [(107,-96),(41,-30),(173,-30)]:
        w,d=(14,6) if x==107 else (6,14)
        h.plate([(x-w,z-d),(x+w,z-d),(x+w,z+d),(x-w,z+d)],-38,38,'case',2.5)
    # Right-hand feed tray, paired guides and seven exposed brass cartridges.
    h.plate([(58,12),(64,93),(72,102),(134,102),(142,92),(137,14)],-46,-28,'blued',2.8)
    for x in (64,135):
        h.plate([(x-6,9),(x-5,91),(x+2,100),(x+7,93),(x+5,9)],-59,-43,'frame',2)
    for i in range(7):
        z=20+i*11
        h.sweep([([(u,v-48,w) for u,v,w in circle(x,r,z,16)],c) for x,r,c in
                 [(69,5,'brass'),(111,5,'brass'),(116,3.8,'brass'),
                  (124,3.8,'bronze'),(132,1.3,'copper')]])
body=Hull();chassis(body)
clip=Hull();magazine(clip)
objects=[body.build(ASSET),clip.build(ASSET+'_mag')]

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
for obj in objects:strip_buried(obj)
if not DRAFT or '--uv-check' in sys.argv:uv=unwrap()
if '--uv-check' in sys.argv:sys.exit(0)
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
    count=14
    theta=np.random.default_rng(763).uniform(0,2*pi,len(x))
    origin=[Vector(p) for p in points+ns*.00006]
    shade=np.zeros(len(x))
    for j in range(count):
        r=math.sqrt((j+.5)/count)
        angle=theta+j*2.399963
        direction=(base*np.cos(angle)[:,None]+other*np.sin(angle)[:,None])*r+ns*math.sqrt(1-r*r)
        distances=np.fromiter((tree.ray_cast(p,Vector(d),.044)[3] or .044 for p,d in zip(origin,direction)),float,len(x))
        shade+=np.maximum(0,1-distances/.044)
    ao=np.ones((1024,1024));ao[y,x]=1-.57*shade/count
    print('AO texels',len(y),'mean',ao[y,x].mean(),flush=True)
    return ao


def paint(x,y,z,kind,wear,mk):
    k=lambda role:kind==keys.index(role)
    colors=palette.copy()
    if mk==2:
        for role,c in [('clamp',[159,127,68]),('collar',[155,120,59]),('band',[184,144,74])]:
            colors[keys.index(role)]=c
    if mk==3:
        for role,c in dict(alloy=[37,48,62],alloy2=[61,73,86],case=[51,58,66],frame=[35,42,51],
                steel=[48,56,66],clamp=[49,58,68],mag=[44,53,64],cap=[40,46,54],
                bridge=[47,57,69],spine=[67,79,92],heel=[45,55,67],band=[57,66,79],collar=[40,47,56],blued=[33,39,47],rim=[70,80,89]).items():
            colors[keys.index(role)]=c
    rgb=colors[kind].copy()
    a=abs(y)
    def mark(test,color,alpha=1.):
        rgb[test]=rgb[test]*(1-alpha)+np.array(color)*alpha
    def box(u,v,w,h):
        return (abs(u)<w/2)&(abs(v)<h/2)
    def pin(cx,cz,r,mask):
        d=np.hypot(x-cx,z-cz)
        mark(mask&(d<r+1.6),[23,26,29])
        mark(mask&(d<r),[118,119,114])
        mark(mask&(d<r-1.6),[69,72,73])
        mark(mask&(d<r*.62)&(abs(z-cz+.42*(x-cx))<1.15),[19,23,24])
    def slot(mask,u,v,w,h):
        d=np.hypot(np.maximum(abs(u)-(w-h)*.5,0),v)
        mark(mask&(d<h*.5+1.5),[98,101,100],.6)
        mark(mask&(d<h*.5+.5),[29,32,35])
        mark(mask&(d<h*.5-1.2),[13,17,20])
    # Brushed instrument lid, ochre witness bars and screw heads.
    side=(a>35)&(a<38)&(x<100)&k('case')
    for u,v in [(-70,68),(-63,110),(81,109),(82,68)]:pin(u,v,5,side)
    mark(side&box(x+39,z-89,4.6,21),[174,138,76])
    mark(side&box(x+59,z-92,28,2.7),[183,178,151])
    mark(side&box(x+55,z-86,20,2.4),[146,144,122])
    mark((a>39)&(x>16)&(x<33)&(z>81)&(z<97)&(x%6<2),[43,46,49])
    pin(-34,42,6.6,a>26)
    mark((a>22)&box(x+9,z-35,5,4),[184,80,40])
    mark((a>22)&box(x-10,z-38,19,3),[28,30,31])
    mark((a>24)&(x<-317)&(z%8<3),[18,21,24])
    pin(-290,39,5.5,a>24)
    pin(-211,78,5.5,a>24)
    slot((a>24)&(x<-160),x+263,z-75,62,11)
    mark((z>105)&(x<-188)&(x>-310)&(a<16)&(abs(y)>12),[18,21,23])
    # Dark gasket and polished edge on the lid, recessed cooling bank and safety tab.
    top=k('spine')&(z>149)
    mark(top&(a>14),[34,39,43])
    mark(top&(a>15.5),[115,121,125],.85)
    for u in (8,24,40,56,72):
        slot(top,y,x-u,24,7.5)
    mark(top&box(x+12,y,10,26),[42,46,48])
    mark(top&box(x+12,y,6,22),[182,145,78])
    mark(k('heel')&(z>140)&(a<16)&(a%7<3.4),[28,31,34])
    # Rear shoulder vents wrap onto the two upper corners of the case.
    shoulder=(x>-79)&(x<-47)&(z>117)&(a>24)&k('frame')
    mark(shoulder&((x+.32*z)%10<4.6),[23,26,30])
    mark(shoulder&((x+.32*z)%10<1.6),[98,101,103])
    # Inset top strip leaves the bright side chamfers of the bridge intact.
    mark(k('bridge')&(z>233)&(a<11)&(x>189)&(x<299),[47,51,54])
    mark(k('bridge')&(z>233)&(a<11)&(abs(x-201)<4),[172,137,78])
    rail=    rail=(x>149)&(x<390)&(a>45)&(z<82)&(z>53)&k('blued')
    mark(rail&((x-z*.47)%15<5.4),[25,29,30])
    mark(rail&((x-z*.47)%15<1.6),[82,85,84])
    mark((x>179)&(x<388)&(z<52)&(x%15<5.5),[15,18,22])
    grip=(z<-6)&(z>-77)&(a>15)&(abs(x-z*.52+11)<17)&k('poly')
    mark(grip,[24,26,28])
    mark(grip&(((z+x)%8<2.15)|((z-x)%8<2.15)),[56,57,56])
    for u in (161,329):pin(u,186,6,(a>19)&(a<23))
    for u in (179,247,315):
        for d in (-1,1):
            slot((z>173)&k('alloy'),x-u-10,y-d*24,27,6.4)
    lit=(k('slot')&(x>140)&(a>45)&(a<47)&(abs(z-132)<4.4))
    # Ring latch pads. Only the MK-3 gets illuminated windows.
    for u in (409,578):
        for v in (88,152):
            pad=(a>60)&k('clamp')
            if mk==3:
                mark(pad&box(x-u,z-v,13,22),[17,24,31])
                lit|=pad&box(x-u,z-v,7.5,17)
            else:pin(u,v,6.4,pad)
    # Model-space radial falloff follows the indexed six-pack, including oblique views.
    steel=k('steel')
    dz=z-120
    angle=np.round(np.arctan2(dz,y)*3/pi)*(pi/3)
    rz=dz-47*np.sin(angle)
    rgb[steel]*=(1-.26*np.clip((abs(rz[steel,None])-8)/4.5,0,1))
    mark(k('steel')&((abs(x-404)<2)|(abs(x-626)<1.6)|(abs(x-632)<1.6)),[46,50,54])
    drum=(a>34)&(a<43)&(x>35)&(x<180)&(z<43)
    rad=np.hypot(x-107,z+30)
    mark(drum&(rad>48)&(rad<51),[25,28,30])
    mark(drum&(rad>51)&(rad<60),[174,137,69] if mk==2 else ([114,118,119] if mk==1 else [51,60,71]))
    mark(drum&(rad>30)&(rad<32),[33,37,41])
    if mk==3:
        for u,v in [(107,1),(73,-49),(141,-49)]:
            mark(drum&box(x-u,z-v,16,16),[20,25,32])
            lit|=drum&box(x-u,z-v,10.5,10.5)
    mark(k('brass')&(x>73)&(x<77),[77,59,38])
    mark(k('brass')&(x>76)&(x<78),[222,176,99])
    mark(k('brass')&(x>83)&(x<91),[103,83,50],.75)
    mark(k('brass')&(x>82)&(x<84),[239,196,116])
    # Broken edge polish and narrow, discontinuous scratches.
    noise=np.random.default_rng(1784).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=2.3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*2.7+.75*brushed+.8*mottled+scratch*27+wear*(32+7*noise))[:,None]
    if mk==3:mark(lit,[88,173,237])
    return np.clip(rgb,6,240),lit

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
    images=[]
    for mk in [1,2,3]:
        rgb,lit=paint(-pos[:,1],pos[:,0],pos[:,2],np.array(kinds)[ids],wear,mk)
        images.append(atlas_image('_mk%d_d'%mk,rgb,bins,counts,ao))
    images.append(atlas_image('_mk3_e',lit[:,None]*[83.,176.,255.],bins,counts))
    mat,bsdf=material('m_'+ASSET)
    bind_texture(mat,bsdf,images[0])
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return images,mat,bsdf

def publish():

    sockets={'muzzle':(0,-.68,.120),'left_handler':(0,-.285,.050)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 6000<=sum(tri_count(o) for o in objects)<=9000
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    assert l==1.02 and coords[:,2].max()<=.235
    assert all(-.180001<=v.co.y<=-.029999 for v in objects[1].data.vertices)
    # Continuous flat palm land. Keep these probes in Blender object space, before FBX conversion.
    for y in np.linspace(-.390,-.180,22):
        for x in (-.024,0,.024):
            hit,p,n,_=objects[0].ray_cast(Vector((x,y,0)),Vector((0,0,1)))
            assert hit and abs(p.z-.05)<1e-5 and n.z<-.999,(x,y,p[:])

    assert not any(abs(x)<.06 and -.38<y<-.19 and -.05<z<.047 for x,y,z in coords)
    images,mat,bsdf=bake()
    meta=dict(name='Division Minigun v2',units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              socket_rotation_degrees=[0,0,0],sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+img.name+'.png' for img in images],material='m_'+ASSET,
              reference=dict(mesh='accelerated_lmg.obj',icon_px=[560,224],
                             prefab_model_scale=.66,axes='Unity +Z forward, +Y up, unscaled local sockets'))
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
            view.region_3d.view_location=(0,-.17,.064)
            view.region_3d.view_rotation=Vector((-1,.44,-.28)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=True,compress=True)

    return images,mat,bsdf

if not DRAFT:images,mat,bsdf=publish()

def boards(tmp):
    # Identical orthographic settings and light rig for both peers.
    for index,(pos,power,size,col) in enumerate([((-.7,-.4,1.3),33,1.05,(1,.96,.89)),
                 ((-1.2,.7,.2),17,1.1,(.82,.89,1)),((.6,.2,.9),22,.85,(.86,.91,1))]):
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power; data.shape='DISK';data.size=size;data.color=col
        light=bpy.data.objects.new('Light',data)
        S.collection.objects.link(light)
        light.location=pos
        light.rotation_euler=(Vector((0,-.2,.05))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Ortho')
    cam=bpy.data.objects.new('Camera',data)
    S.collection.objects.link(cam); S.camera=cam
    data.type='ORTHO';data.ortho_scale=1.135
    def take(name,direction,height,centre):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if not name.endswith('_top') else (0,0,pi/2)
        S.render.resolution_x=1220 if DRAFT else 2160
        S.render.resolution_y=round(S.render.resolution_x*height/1600)
        S.render.filepath=str(tmp/(name.replace(ASSET,NAME,1)+'.png'))
        bpy.ops.render.render(write_still=True)

    mid=(0,-.17,.064)
    take('division_minigun_side',(-1,0,0),540,mid)
    take('division_minigun_top',(0,0,1),250,mid)
    take('division_minigun_iso',(-.98,-.92,.52),710,mid)
    battle=(-1,-.48,math.hypot(1,.48))  # exactly 45 degrees elevation
    take('division_minigun_battle',battle,620,mid)
    if DRAFT:return
    diffuse=bsdf.inputs['Base Color'].links[0].from_node
    diffuse.image=images[1]
    take('division_minigun_mk2',(-.98,-.92,.52),710,mid)
    diffuse.image=images[2]
    node=mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=images[3]
    mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value=.85
    take('division_minigun_mk3',(-.98,-.92,.52),710,mid)
    for o in objects:o.hide_render=True
    # Bring in v1 as a local copy. Resolve the MK-1 texture explicitly after appending.
    with bpy.data.libraries.load(str(ROOT/'models'/(ASSET+'.blend')),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n in (ASSET,ASSET+'_mag')]
    assert len(dst.objects)==2
    old,shader=material('Original MK-1')
    bind_texture(old,shader,bpy.data.images.load(str(ROOT/'textures'/(ASSET+'_mk1_d.png'))))
    for obj in dst.objects:
        S.collection.objects.link(obj)
        obj.data.materials.clear()
        obj.data.materials.append(old)
    take('division_minigun_before',(-1,0,0),540,mid)
    take('division_minigun_oldbattle',battle,620,mid)
tmp=ROOT/'tmp/minigun'
tmp.mkdir(exist_ok=True,parents=True)
boards(tmp)

SHEET=r"""
from PIL import Image,ImageDraw,ImageFont,ImageOps
from pathlib import Path
import sys
tmp,out=map(Path,sys.argv[1:])
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size)
def assemble(fname,title,subtitle,rows):
    im=Image.new('RGB',(1800,145+sum(h+50 for h,_ in rows)),(37,42,49))
    d=ImageDraw.Draw(im)
    d.rectangle((65,43,73,78),fill='#cb9959')
    d.text((92,40),title,font=font(37),fill='#eef0ed')
    d.text((1734,52),subtitle,font=font(19),anchor='ra',fill='#acb6be')
    y=112
    for h,entries in rows:
        d.line((66,y,1734,y),fill='#495057')
        w=1800//len(entries)
        for i,(name,cap) in enumerate(entries):
            d.text((66+i*w,y+16),cap,font=font(21),fill='#c0c6ca')
            a=Image.open(tmp/('division_minigun_v2_'+name+'.png')).convert('RGBA')
            # The physical feed is at -X. Mirror this camera for the icon's nose-left presentation.
            if name!='top':a=ImageOps.mirror(a)
            a.thumbnail((w,h),Image.Resampling.LANCZOS)
            im.paste(a,(i*w+(w-a.width)//2,y+46+(h-a.height)//2),a)
        y+=h+50
    im.save(out/('division_minigun_v2_'+fname+'.png'))
side=('side','01    /    MK-1     FEED SIDE')
assemble('views','DIVISION MINIGUN    /    V2','X-DIVISION     /     BALLISTICS     +     ROTARY',[
    (608,[side]),(281,[('top','02    /    MK-1     PLAN')]),
    (700,[('iso','03    /    MK-1     FRONT QUARTER')]),
    (399,[('mk2','04    /    MK-2     BRASS'),('mk3','05    /    MK-3     ICE')])])
# Side and 45 degree tests share their scale, crop, lighting and downsampling.
# The small strips are deliberately native pixels even on the full-resolution board.
im=Image.new('RGB',(1800,2020),'#252a31')
d=ImageDraw.Draw(im)
d.rectangle((65,43,73,78),fill='#cb9959')
d.text((92,40),'DIVISION MINIGUN   /   MK-1',font=font(37),fill='#eef0ed')
d.text((1734,52),'MODEL REVIEW     /     SAME SCALE     +     LIGHTING',font=font(19),anchor='ra',fill='#acb6be')
def tile(key):
    return ImageOps.mirror(Image.open(tmp/('division_minigun_v2_'+key+'.png')).convert('RGBA'))
for i,(state,sidekey,battlekey) in enumerate([('BEFORE    /    V1','before','oldbattle'),('AFTER      /    V2','side','battle')]):
    y=112+i*945
    d.line((66,y,1734,y),fill='#535b64')
    d.text((66,y+18),state,font=font(25),fill='#edc283')
    d.text((1734,y+19),'FEED SIDE     /     1020 mm',font=font(20),fill='#c0c6ca',anchor='ra')
    a=tile(sidekey); b=tile(battlekey)
    large=a.resize((1600,540),Image.Resampling.LANCZOS)
    im.paste(large,(100,y+50),large)
    lower=b.resize((886,343),Image.Resampling.LANCZOS)
    im.paste(lower,(48,y+588),lower)
    d.text((956,y+635),'45\u00b0 ELEVATION',font=font(23),fill='#c0c6ca')
    d.text((956,y+687),'90 px    /    NATIVE SIZE',font=font(19),fill='#9faeb9')
    for j,(key,img) in enumerate([('SIDE',a),('45\u00b0',b)]):
        small=img.crop(img.getchannel('A').getbbox())
        small=small.resize((90,round(90*small.height/small.width)),Image.Resampling.LANCZOS)
        im.paste(small,(956,y+762+j*88-small.height//2),small)
        d.text((1068,y+762+j*88),key,anchor='lm',font=font(17),fill='#9faeb9')
        zoom=small.resize((360,4*small.height),Image.Resampling.NEAREST)
        # Enlarged oblique crop for inspecting the original sampled pixels.
        if j:im.paste(zoom,(1320,y+797-zoom.height//2),zoom)
    d.text((1320,y+687),'45\u00b0    /    4x PIXELS',font=font(19),fill='#9faeb9')
im.save(out/'division_minigun_v2_before_after.png')
"""
if not DRAFT:
    subprocess.run(['python','-B','-c',SHEET,str(tmp),str(ROOT/'renders')],check=True)
    # Re-open the actual FBX in the unmodified independent hand checker.
    # Absolute output paths keep Blender from resolving the tiles against the drive root.
    if '--skip-grip' not in sys.argv:
        import os, shutil
        target=tmp/(NAME+'_grip.png')
        args=[bpy.app.binary_path,'--background','--factory-startup','--python-exit-code','1',
              '--python',str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(NAME+'.fbx')),
              '--tex',str(ROOT/'textures'/(NAME+'_mk1_d.png')),'--out',str(target)]
        result=subprocess.run(args,cwd=REPO,env=dict(os.environ,TEMP=str(tmp),TMP=str(tmp)),
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
        print(result.stdout,flush=True)
        result.check_returncode()
        assert 'vertices inside = 0 (want 0)' in result.stdout and 'wrote '+str(target) in result.stdout
        shutil.copyfile(target,ROOT/'renders'/target.name)
