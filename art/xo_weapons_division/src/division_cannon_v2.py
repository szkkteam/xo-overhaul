"""Division Cannon v2. Run at repo root with Blender 5.3 -b --factory-startup -P
art/xo_weapons_division/src/division_cannon_v2.py [-- --draft]. Requires Python + Pillow
for sheet layout. Hull tables are millimetres forward, across, up. The angular
atlas, grip design and paint pipeline derive from Division Rifle MK-1 V2.
"""
from pathlib import Path
import math, sys, json, subprocess, shutil
from math import sin, cos, pi
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(REPO/'tools/art/blender'))
from _game import apply_mod, tri_count
MESH = 'division_cannon'  # Keep the original importer and magazine bindings.
NAME = MESH + '_v2'
for folder in ['models','textures','renders','tmp']:
    (ROOT/folder).mkdir(exist_ok=True)
DRAFT = '--draft' in sys.argv
TMP=ROOT/'tmp/cannon'
TMP.mkdir(exist_ok=True,parents=True)
S = bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.preferences.filepaths.save_version = 0
S.unit_settings.system='METRIC'
S.view_settings.view_transform='Standard'
S.render.engine='CYCLES'
S.cycles.samples=3 if DRAFT else 8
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
     'alloy':'333e40','alloy2':'424d4d','mag':'4c4c49','maglip':'414446',
     'lens':'273e44','slot':'16191b','rib':'292f31'}
COL.update(case='50514f',frame='3b3d3f',rim='656663',alloy='455355',alloy2='596665',
           rail='323638',collar='8e7348',brace='383a3b',brake='484a4b',ring='333537',
           foot='424648',panel='51524f',brass='b78a45',copper='ae6036',light='10151a',
           carrier='444643',sleeve='3a3b3c',face='353737',inset='252829')
# Raise the matte metal midtones without lifting polymer, recesses or brass.
COL.update(poly='1c1e20',rubber='181a1d',cheek='202226',black='14181c',
           bore='07090c',step='33393e',ledge='676b6c',stamp='44494e')
for key in ('case','frame','rim','mag','maglip','brake','panel','carrier','sleeve','foot','blued'):
    COL[key]=bytes(round(1.15*v) for v in bytes.fromhex(COL[key])).hex()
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
            if c=='carrier' and i==0:
                self.port(face)
            elif c=='alloy' and i in (0,8):
                self.inlet(face)
            else:
                self.face(face,c if isinstance(c,str) else c[i])
    def port(self,outer):
        # Cut an octagonal extractor pocket directly into the starboard skin.
        def loop(w,h,cut,depth):
            return self.ring([(113+dx,34-depth,110+dz) for dx,dz in [
                (-w,-h+cut),(-w+cut,-h),(w-cut,-h),(w,-h+cut),
                (w,h-cut),(w-cut,h),(-w+cut,h),(-w,h-cut)]][::-1])
        # Section edge runs from bottom to top, then toward the muzzle.
        lip=loop(43,19,4,0)
        lip=lip[-2:]+lip[:-2]
        for i,j in enumerate(outer):
            self.face([j,lip[2*i+1],lip[2*i]],'carrier')
            self.face([j,outer[(i+1)%4],lip[(2*i+2)%8],lip[2*i+1]],'carrier')
        prev=lip
        for w,h,d,c in [(41,17,2,'rim'),(40,16,5,'black'),(40,16,18,'bore')]:
            cur=loop(w,h,3,d);cur=cur[-2:]+cur[:-2]
            self.band(prev,cur,c);prev=cur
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
                    z=116+su*h*(1 if b.z>a.z else -1)
                    left=a.lerp(b,(z-a.z)/(b.z-a.z))
                    right=d.lerp(c,(z-d.z)/(c.z-d.z))
                    p=left.lerp(right,.5)
                    p.y-=sv*w
                    p.x-=math.copysign(depth,p.x)
                    ids.append(len(self.v))
                    self.v.append(tuple(p*.001))
            return ids
        lip=loop(27,7,3,0)
        for i,j in enumerate(outer):
            self.face([j,lip[2*i+1],lip[2*i]],'alloy')
            self.face([j,outer[(i+1)%4],lip[(2*i+2)%8],lip[2*i+1]],'alloy')
        inner=loop(25,5,2,2)
        back=loop(24,4.5,2,8)
        self.band(lip,inner,'alloy2')
        self.band(inner,back,'slot')
        self.face(back,'light')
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

def brake(h,start):
    """Two swept baffles, with a square mounting collar and a round muzzle face."""
    prev=start
    def swept(x,r,lean):
        return [(u-lean*(z-110)/r,y,z) for u,y,z in circle(x,r,110,24)]
    def step(x,r,c,lean=0):
        nonlocal prev
        cur=h.ring(swept(x,r,lean))
        h.band(prev,cur,c);prev=cur
    for x,r,c in [(495,27,'rim'),(505,27,'sleeve'),(509,24,'frame'),
                  (535,24,'sleeve'),(538,26,'rim'),(544,26,'frame'),
                  (547,24,'black'),(583,24,'sleeve'),(586,26,'frame'),
                  (597,26,'frame'),(600,24,'black'),(605,24,'sleeve'),
                  (610,32,'ring'),(620,32,'brake')]:
        step(x,r,c)
    for x in (630,708):
        # The waist and shoulder share the rake. A straight front lip keeps
        # the bore exactly on the socket plane at 780 mm.
        step(x,32,'black',6)
        step(x+7,42,'ledge',6)
        a=prev;b=h.ring(swept(x+61,42,6))
        for i in range(24):
            if i not in (1,2,9,10,13,14,21,22):
                j=(i+1)%24
                h.face([a[i],a[j],b[j],b[i]],'brake')
        for k in (1,9,13,21):
            outer=[a[k],a[k+1],a[k+2],b[k+2],b[k+1],b[k]]
            def arc(dx,dt,r):
                angle=(k+1+dt)*pi/12
                # Cant the slot ends in the direction of the baffle and
                # rake the interior walls back toward the collar.
                return (x+34+dx-6*sin(angle)-.24*(42-r)-4*dt*cos(angle),
                        r*cos(angle),110+r*sin(angle))
            def slot(w,t,r):
                return h.ring([arc(u,v,r) for u,v in [
                    (-w,-t*.58),(-w,0),(-w,t*.58),(-w+4,t),(0,t),(w-4,t),
                    (w,t*.58),(w,0),(w,-t*.58),(w-4,-t),(0,-t),(-w+4,-t)]])
            lip=slot(22.5,.94,42)
            for i,j in enumerate(outer):
                p=[0,1,2,6,7,8][i];q=[1,2,6,7,8,12][i]
                ids=[lip[u%12] for u in range(p,q+1)]
                if q-p==4:
                    h.face([j,ids[2],ids[1],ids[0]],'brake')
                    h.face([j,outer[(i+1)%6],ids[2]],'brake')
                    h.face([outer[(i+1)%6],ids[4],ids[3],ids[2]],'brake')
                else:h.face([j,outer[(i+1)%6],ids[1],ids[0]],'brake')
            inner=slot(20.8,.80,39.5);back=slot(17,.75,22)
            h.band(lip,inner,'rim');h.band(inner,back,'black');h.face(back,'bore')
        prev=b
        if x==630:
            step(697,38,'rim',6)
            step(699,31,'black',6)
            step(705,31,'ring',6)
    for x,r,c in [(776,39,'brake'),(780,35,'rim'),(780,25,'frame'),
                  (779,22,'ledge'),(774,19,'black'),(766,13,'bore'),(721,13,'bore')]:
        step(x,r,c)
    h.face(prev,'bore')

def chassis(h):
    rows=[]
    def shell(x,w,b,t,r,c):rows.append((section(x,w,b,t,r),c))
    # Heel to action. Split the rear truss around a recessed triangular web.
    shell(-340,23,-25,135,9,'rubber')
    shell(-336,27,-29,139,12,'rubber')
    shell(-322,27,-29,139,12,'poly')
    shell(-318,24,-26,136,10,'black')
    shell(-315,24,-24,136,10,'frame')
    shell(-299,24,-13,136,10,'poly')
    shell(-288,23,91,136,10,'poly')
    shell(-245,22,93,135,11,'poly')
    shell(-171,21,89,127,11,'poly')
    shell(-151,21,80,127,10,'poly')
    shell(-146,20,81,126,9,'black')
    shell(-142,24,76,131,10,'frame')
    shell(-127,24,76,131,10,'frame')
    shell(-119,28,64,139,10,'blued')
    shell(-105,34,46,161,10,'case')
    shell(174,34,46,161,10,'carrier')
    shell(183,32,52,155,10,'frame')
    shell(186,31,57,148,10,'black')
    shell(190,36,62,151,11,'blued')
    shell(198,36,62,151,11,'blued')
    shell(205,36,62,151,11,'collar')
    shell(213,36,62,151,11,'frame')
    shell(216,32,66,147,10,'black')
    for i in range(3):
        def shield(offset,w,b,t,r,c):
            x=216+i*86+offset
            f=(x-216)/258
            pts=section(x,w-3*f,b+3*f,t-6*f,r)
            rows.append(([(a+(z-109)*.325*min(1,(a-216)/28,(474-a)/28),y,z) for a,y,z in pts],c))
        shield(6,37,67,151,12,'alloy2')
        shield(76,37,67,151,12,'alloy')
        shield(82,32,72,146,11,'rib')
        shield(86,32,72,146,11,'black')
    shell(478,32,72,145,12,'brace')
    shell(486,32,72,145,12,'brace')
    shell(492,28,77,141,11,'blued')
    h.sweep(rows,'rubber')
    end=list(range(len(h.v)-16,len(h.v)))
    shoulder=h.ring(circle(492,26,110,24))
    # Stitch round barrel shoulder to the chamfered handguard without caps.
    for i in range(16):
        j=round(i*1.5);k=round((i+1)*1.5)
        h.face([end[i],end[(i+1)%16]]+[shoulder[p%24] for p in range(k,j-1,-1)],'frame')
    brake(h,shoulder)
    # Recess the lower strut 1 mm to avoid coplanar faces at the wrist.
    h.plate([(-315,-24),(-299,-16),(-165,77),(-148,81),(-148,113),
             (-181,121),(-298,30),(-315,21)],-20,20,'poly',3.3)
    h.plate([(-310,6),(-310,120),(-198,117),(-177,87)],-12,12,'inset',3)
    h.pair([(-297,22),(-297,113),(-287,120),(-219,115),(-197,104),
            (-204,89),(-284,21)],11,25,'face',2.2)
    h.plate([(-302,128),(-292,139),(-260,141),(-200,134),(-181,126)],-16,16,'cheek',2.2)
    # Continuous hand contact from 180 to 390. Rear edge clears the magazine.
    h.plate([(174,66),(176,50),(394,50),(442,57),(464,74),(449,83),
             (210,81),(185,73)],-28,28,'poly',2.7)
    h.pair([(187,68),(195,52),(389,52),(442,59),(453,73),(439,75),
            (212,75)],26,33,'rail',1.8)
    h.plate([(187,143),(200,155),(257,155),(284,150),(430,148),(452,151),
             (466,151),(478,140)],-15,15,'blued',2.1)
    # Serrated non-slip shoulders above the uninterrupted flat palm bed.
    for i in range(12):
        x=206+16*i
        h.pair([(x,54),(x+6,54),(x+12,72),(x+6,72)],32,34.4,'rib',0)
    # Lower receiver and magazine socket.
    h.plate([(-103,65),(-91,49),(-68,47),(-57,33),(-35,33),(-18,20),
             (45,20),(54,14),(164,14),(179,26),(179,63)],-28,28,'case',3)
    h.plate([(44,33),(44,12),(50,7),(169,7),(175,14),(175,32)],-34,34,'blued',2)
    # Raked grip, flared toe, open trigger bow and swept trigger.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-24),(44,-24),(54,-16),(54,20),(47,19),(47,-11),
             (41,-17),(26,-17),(15,-5)],-8,8,'blued',1.8)
    h.plate([(31,25),(34,12),(32,1),(27,-6),(33,-5),(40,3),(43,22)],-5,5,'black',1.25)
    # Counterbored side armour and breech shoulder.
    h.pair([(-108,80),(-108,122),(-94,136),(48,136),(62,123),(62,83),
            (52,72),(17,72),(8,79),(-88,79),(-98,74)],33,37,'black',1.7)
    h.pair([(-105,84),(-105,121),(-93,133),(46,133),(59,121),(59,85),
            (50,75),(19,75),(10,82),(-89,82),(-98,77)],36,41,'panel',2.1)
    h.plate([(71,95),(77,90),(147,90),(157,101),(157,122),(151,129),
             (78,129),(71,124)],-38,-33,'blued',2,True)
    h.plate([(-99,155),(-87,174),(117,174),(130,168),(159,168),
             (168,155)],-24,24,'case',3)
    h.pair([(-38,46),(-28,55),(14,55),(25,46),(19,38),(-20,38)],27,31,'blued',1.5)
    # Overhanging dust cover above the action and a stepped locking shoe.
    # Open backs terminate within their respective side skins.
    h.pair([(-90,139),(-80,151),(21,151),(36,145),(135,145),
            (144,137),(28,137),(13,142),(-61,142),(-66,139)],32,38,'step',1.25)
    h.pair([(-81,92),(-68,123),(29,123),(36,116),(32,97),
            (-36,97),(-44,92)],40,43,'step',1.2)
    h.pair([(-79,87),(-72,96),(-42,96),(-34,101),(27,101),
            (24,93),(-30,93),(-39,87)],40,44,'ledge',1.25)
    # Visible round in the machined recess.
    h.sweep([([(xx,yy+20,zz) for xx,yy,zz in circle(x,r,110,16)],c)
             for x,r,c in [(77,9,'brass'),(80,10,'brass'),(82,8,'black'),(85,8,'black'),
             (86,10,'brass'),(115,9.5,'brass'),(121,7,'brass'),(128,7,'brass'),
             (129,6,'rim'),(138,6,'copper'),(149,2,'copper')]],'brass','copper')
    h.plate([(-15,173),(-9,177),(107,177),(114,173)],-12,12,'frame',1.25)
    h.pair([(-86,67),(-76,52),(15,52),(33,68)],30,35.5,'frame',1.3)
    # Low, protected backsight with a channel between the ears.
    h.plate([(-99,165),(-88,177),(-40,177),(-20,170),(-18,165)],-18,18,'blued',1.4)
    h.pair([(-92,175),(-87,194),(-72,194),(-64,183),(-35,176)],6,16,'frame',1.6)
    h.plate([(-85,174),(-85,186),(-73,186),(-67,174)],-7,7,'black',1.2)
    # Captive round pins with a bevelled head.
    for x,z,d in [(45,100,41),(-92,111,41),(-78,183,16),(-10,46,31)]:
        for sign in (-1,1):
            h.sweep([([(x+r*cos(a*pi/8),sign*(d+v),z-sign*r*sin(a*pi/8)) for a in range(16)],c)
                     for v,r,c in [(-1,7,'slot'),(1.2,7,'black'),(2.5,5.6,'rim')]],None,'frame')

def magazine(h):
    # Swaged box with three shallow integral stiffening beads on either face.
    def ring(z,w,ext,depth):
        side=[(50+ext,w-6),(56+ext,w)]
        for x in (72,106,140):
            side.extend([(x,w),(x+3,w+depth),(x+11,w+depth),(x+14,w)])
        side.extend([(164-ext,w),(170-ext,w-6)])
        return h.ring([(x,y,z) for x,y in side+[(x,-y) for x,y in side[::-1]]])
    prev=None
    for z,w,e,d,c in [(13,27,4,0,'blued'),(5,32,1,0,'maglip'),(-5,32,1,0,'maglip'),
                      (-9,28,3,0,'step'),(-15,28,3,4.5,'mag'),(-43,28,3,4.5,'mag'),
                      (-48,28,3,0,'stamp'),(-52,31,1,0,'ledge'),(-65,31,1,0,'stamp'),
                      (-69,29,2,0,'step'),(-72,32.5,0,0,'foot'),
                      (-82,32.5,0,0,'foot'),(-85,30,2,0,'blued')]:
        cur=ring(z,w,e,d)
        if prev is None:h.face(cur[::-1],'mag')
        else:h.band(prev,cur,c)
        prev=cur
    h.face(prev,'foot')
    # Hemmed side corners frame the stamped field, short of the removable shoe.
    for x in (61,159):
        h.pair([(x-5,-46),(x-5,-9),(x+5,-9),(x+5,-46)],27,32,'maglip',1.5)

body=Hull();chassis(body)
clip=Hull();magazine(clip)
objects=[body.build(MESH),clip.build(MESH+'_mag')]
def bind_texture(m,shader,img):
    tex=m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    tex.location=(-560,240)
    m.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
def boards(tmp):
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
    data.type='ORTHO';data.ortho_scale=1.235
    def take(name,direction,height,centre):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if name!='top' else (0,0,pi/2)
        S.render.resolution_x=1400 if DRAFT else 2160
        S.render.resolution_y=int(S.render.resolution_x*height/1600)
        S.render.filepath=str(tmp/(NAME+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    mid=(0,-.22,.044)
    take('side',(1,0,0),460,mid)
    take('top',(0,0,1),182,mid)
    take('iso',(.98,-.78,.6),666,(0,-.22,.055))
    if DRAFT:return
    shader=mat.node_tree.nodes.get('Principled BSDF')
    tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
    for mk in (2,3):
        tex.image=images[mk-1]
        if mk==3:
            node=mat.node_tree.nodes.new('ShaderNodeTexImage')
            node.image=images[3]
            mat.node_tree.links.new(node.outputs['Color'],shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value=1.35
        for o in objects:o.hide_render=False
        take('mk'+str(mk),(.98,-.78,.6),666,(0,-.22,.055))
    for o in objects:o.hide_render=True
    # Compare against the actual saved v1, without rebuilding or modifying it.
    with bpy.data.libraries.load(str(ROOT/'models'/(MESH+'.blend')),link=False) as (old,load):
        load.objects=[MESH,MESH+'_mag']
    for ob in load.objects:
        S.collection.objects.link(ob)
        ob.hide_render=False
        assert ob.data.materials[0].node_tree.nodes.get('Image Texture').image.size[0]==1024
    take('before',(1,0,0),460,mid)
    take('before_iso',(.98,-.78,.6),666,(0,-.22,.055))
    subprocess.run([shutil.which('python'),'-B','-c',SHEET,str(tmp),str(ROOT/'renders')],check=True)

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
assert 5000 <= sum(map(tri_count,objects)) <= 7500, "Outside cannon budget"
if not DRAFT:uv=unwrap()
if '--uv-check' in sys.argv:sys.exit(0)
if DRAFT:boards(TMP)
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
    # Finite-radius cosine-weighted visibility includes contact at the well.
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
    ao=np.ones((1024,1024));ao[y,x]=1-.64*shade/count
    print('AO texels',len(y),'mean',ao[y,x].mean(),flush=True)
    return ao

def paint(x,y,z,kind,wear,mk):
    # Analytic masks in model space carry the paint across seams.
    colors=palette.copy()
    if mk==2:
        for part,col in [('ring','bb9043'),('brace','c39b54'),('foot','bd9448'),('collar','d5a855')]:
            colors[keys.index(part)]=list(bytes.fromhex(col))
    if mk==3:
        for part,col in dict(alloy='273344',alloy2='3f4a59',frame='2d333f',case='3a414c',
                             panel='38414d',brake='313946',rail='222932',carrier='303743',
                             sleeve='272c36',foot='29323e',mag='343c49',collar='826842',
                             blued='262d39',brace='394451',face='2b323a',step='19232f',ledge='505d71',stamp='2d3948').items():
            colors[keys.index(part)]=list(bytes.fromhex(col))
    rgb=colors[kind].copy()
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
    def ispart(key):return kind==keys.index(key)
    # Serration tops, vent clefts, case seams, lever and recoil stop.
    mark(ispart('rail')&(z<58),[38,40,41])
    if mk==2:
        mark((ispart('rail')|ispart('rib'))&(z<61),[184,139,65])
        u=x+6*(z-110)/np.maximum(np.hypot(y,z-110),1.)
        mark(((x>609)&(x<621))|((u>697)&(u<710))|((x>774)&(x<779)&(np.hypot(y,z-110)>29)),[180,139,65])
        mark((x>188)&(x<195)&(z>65),[165,125,62])
    mark((x>218)&(x<451)&(z>145)&(a<=15)&(x%13<5),[27,31,34])
    mark((x>181)&(x<436)&(z<51)&(x%13<4),[27,29,30])
    mark((x>516)&(x<603)&((x<544)|(x>585))&(x%5<1.6),[35,38,41],.62)
    mark((x>545)&(x<584)&((np.arctan2(z-110,y)*8/pi)%1<.47),[27,30,34],.68)
    mark((x>620)&(np.hypot(y,z-110)<13.3),[9,11,14])
    mark((x>762)&(np.hypot(y,z-110)<19.5),[6,8,11])
    mark((x>6)&(x<105)&(z>176)&(x%12<4),[26,29,33])
    for i in range(3):
        q=x-(257+86*i)-(z-109)*(.19 if i!=1 else .325)
        for t in [-23,-8,7,22]:
            slot((z>135)&(a>15)&(a<28),y-np.sign(y)*21,q-t,9,5.5)
        mark(ispart('alloy')&(a>30)&(abs(q)<25)&(z>81)&(z<84),[30,35,38],.45)
    # Hinges and the recessed panel edge.
    for cx,cz,r,dep in [(45,100,5.7,40),(-92,111,5.7,40),(-78,183,5,15),(-10,46,5.5,30),
                        (-279,100,6,23),(-280,43,5,23),(-225,97,5,23),
                        (132,62,5.5,32),(-48,60,4.6,34),(171,138,4.5,31),
                        (-98,143,4,30),(72,20,4,33),(149,20,4,33)]:
        pin(cx,cz,r,a>dep)
    mark((x<-320)&((z%9)<3),[19,21,23])
    mark((x<-317)&(a>21)&(abs(x+324)<1.9),[18,19,21])
    mark((x<-175)&(x>-307)&(a>17)&(abs(z-127)<1.4),[17,20,21])
    mark((a>33)&box(x-91,z-63,49,3),[32,36,37])
    mark((a>33)&box(x-54,z-64,11,4),[122,120,105])
    mark((a>30)&box(x-15,z-46,11,3),[19,22,25])
    mark((a>27)&box(x+12,z-33,5,4),[173,78,40])
    mark((a>28)&box(x-116,z-33,110,2.4),[25,27,30])
    mark((a>36)&(y<0)&box(x-113,z-110,58,8),[21,26,30])
    mark(ispart('brass')&(x<95)&(x>91),[90,65,35])
    mark(ispart('copper')&(x>131)&(x<134),[128,65,36])
    panel=(ispart('panel')|ispart('step'))&(a>39)
    mark(ispart('step')&(a>42)&(z>100)&(z<120),[20,25,30],.46)
    mark(ispart('step')&(z>140)&(x>-68)&(x<10)&(z<145),[18,21,24])
    mark(ispart('step')&(z>138)&(x>54)&(x<99),[164,127,69],.93)
    mark(ispart('step')&(z>138)&(x>102)&(x<110),[180,145,79])
    mark(panel&box(x+50,z-110,4.5,20),[181,139,70])
    mark(panel&box(x+18,z-111,46,2.5),[123,123,111],.72)
    mark(panel&box(x+25,z-105,32,2.2),[123,123,111],.62)
    p=x-z*.52
    grip=(z<-6)&(z>-77)&(a>15)&(abs(p+11)<17)
    mark(grip,[26,28,29])
    mark(grip&(((z+x)%8<2)|((z-x)%8<2)),[57,58,56])
    mag=(ispart('mag')|ispart('stamp')|ispart('maglip'))&(a>27.5)
    mark(mag&(a<28.3)&(z<-11)&(z>-47),[22,27,30],.53)
    mark(mag&(z<-63)&(z>-66),[27,29,33])
    mark(ispart('foot')&(z<-79),[28,30,32],.36)
    mark(mag&box(x-110,z+57,70,7),[34,39,42])
    for cx in (61,159):
        for cz in (-16,-39):pin(cx,cz,3.5,mag)
    for cx in (79,113,147):
        mark(mag&box(x-cx,z+29,7,26)&(a>32),[120,122,118] if mk<3 else [68,79,97],.64)
    if mk<3:
        for cx in (88,97,106):
            mark(mag&box(x-cx-(z+57)*.55,z+57,5,6),[177,146,86])
    # Independent light mask. Only the three inset strips and two readouts emit.
    lights=np.zeros(len(x),bool)
    if mk==3:
        for i in range(3):
            q=x-(257+86*i)-(z-109)*(.19 if i!=1 else .325)
            lights|=ispart('light')&box(q,z-116,32,7)
        mark(panel&box(x+4,z-110,82,16),[16,21,28])
        for cx in (-27,-4,19):lights|=panel&box(x-cx-(z-110)*.35,z-110,18,8)
        for cz in (-21,-36):mark(mag&box(x-110,z-cz,77,8),[15,20,27])
        mark(mag&box(x-110,z+54,64,12),[18,25,32])
        for cx in (94,125):lights|=mag&box(x-cx,z+54,22,6.5)
        mark(lights,[102,178,234])
    # Broken edge polish, fine tooling marks and sparse paint scratches.
    noise=np.random.default_rng(1784).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=2.3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93
    scratch&=(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*2.7+.66*brushed+.8*mottled+scratch*29+wear*(29+7*noise))[:,None]
    return np.clip(rgb,8,235),lights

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
    wear=(np.clip(1-bc*heights[ids]/.0018,0,1)*np.array(seams)[ids]).max(1)
    pos=(geo[ids]*bc[:,:,None]).sum(1)*1000
    bins=(y//ss)*size+x//ss
    counts=np.bincount(bins,minlength=size*size)
    images=[]
    def save(paint,suffix,emit=False):
        atlas=np.stack([np.bincount(bins,weights=c,minlength=size*size)/np.maximum(counts,1) for c in paint.T],1).reshape(size,size,3)
        if not emit:atlas*=ao[:,:,None]
        occupied=counts.reshape(size,size)>0
        for _ in range(4):
            old=occupied.copy()
            for offset in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                extend=np.roll(old,offset,(0,1))&~occupied
                atlas[extend]=np.roll(atlas,offset,(0,1))[extend]
                occupied|=extend
        if not emit:atlas[~occupied]=[29,31,34]
        img=bpy.data.images.new(NAME+suffix,size,size,alpha=False,float_buffer=False)
        img.colorspace_settings.name='sRGB'
        pixels=np.ones((size,size,4),np.float32)
        pixels[:,:,:3]=np.clip(atlas/255.,0,1)
        img.pixels.foreach_set(pixels.ravel())
        img.file_format='PNG';img.filepath_raw=str(ROOT/'textures'/(NAME+suffix+'.png'));img.save()
        images.append(img)
    for mk in range(1,4):
        rgb,lights=paint(-pos[:,1],pos[:,0],pos[:,2],np.array(kinds)[ids],wear,mk)
        save(rgb,'_mk%d_d'%mk)
        if mk==3:save(lights[:,None]*[88,175,255],'_mk3_e',True)
        print('Baked MK',mk,'light samples',lights.sum(),flush=True)
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,images[0])
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return images,mat

def publish():
    sockets={'muzzle':(0,-.78,.11),'left_handler':(0,-.285,.05)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p
        assert tuple(empty.rotation_euler)==(0.,0.,0.)
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 5000<=sum(map(tri_count,objects))<=7500
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    assert np.allclose([coords[:,1].min(),coords[:,1].max()],[-.78,.34]) and coords[:,2].max()<=.2
    assert not np.any((abs(coords[:,0])<.06)&(coords[:,1]>-.38)&(coords[:,1]<-.19)&(coords[:,2]>-.05)&(coords[:,2]<.047))
    meta=dict(name='Division Cannon',units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+img.name+'.png' for img in images],material='m_'+NAME,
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
    # The importer adds a shared +90 degree scene-axis conversion to every
    # node. Check stored FBX transforms directly, before that conversion.
    from io_scene_fbx import parse_fbx
    data=parse_fbx.parse(str(ROOT/'models'/(NAME+'.fbx')))[0]
    nodes=next(e for e in data.elems if e.id==b'Objects')
    found=set()
    for node in nodes.elems:
        if node.id!=b'Model' or node.props[2]!=b'Null':continue
        name=node.props[1].split(bytes([0]))[0].decode()
        values={p.props[0]:p.props[-3:] for section in node.elems if section.id==b'Properties70' for p in section.elems}
        assert np.allclose(values.get(b'Lcl Rotation',[0,0,0]),0,atol=1e-6)
        assert np.allclose(values[b'Lcl Translation'],meta['sockets_unity_local_m'][name],atol=1e-6)
        found.add(name)
    assert found==set(sockets)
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
    for img in images:
        img.filepath='//../textures/'+img.name+'.png'
        img.use_fake_user=True
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=False,compress=True)
SHEET=r"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
tmp,out=map(Path,sys.argv[1:])
def font(size):return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size)
def assemble(fname,title,labels):
    width=1600
    im=Image.new('RGB',(width,138+sum(h+45 for _,_,h in labels)),(37,42,49))
    d=ImageDraw.Draw(im)
    d.rectangle((65,43,73,78),fill='#cb9959')
    d.text((92,40),title,font=font(37),fill='#eef0ed')
    d.text((1532,52),'X–DIVISION     /     HEAVY WEAPONS',font=font(19),anchor='ra',fill='#acb6be')
    y=112
    for i,(name,cap,h) in enumerate(labels):
        d.line((66,y,1534,y),fill='#444951')
        d.text((66,y+15),'0%d    /    '%(i+1)+cap,font=font(20),fill='#c0c6ca')
        a=Image.open(tmp/('division_cannon_v2_'+name+'.png')).convert('RGBA').resize((1600,h),Image.Resampling.LANCZOS)
        im.paste(a,(0,y+42),a)
        y+=h+45
    im.save(out/('division_cannon_v2_'+fname+'.png'))
assemble('views','DIVISION CANNON    /    V2',[
    ('side','MK–1     /     SIDE',460),('top','MK–1     /     TOP',182),
    ('iso','MK–1     /     FRONT QUARTER',666),('mk2','MK–2     /     FRONT QUARTER',666),
    ('mk3','MK–3     /     FRONT QUARTER',666)])
assemble('before_after','DIVISION CANNON    /    MK-1',[
    ('before','BEFORE     /     V1       1120 mm',460),
    ('side','AFTER       /     V2       1120 mm',460)])
# A native-size read and an enlarged nearest-neighbour view of the same pixels.
path=out/'division_cannon_v2_before_after.png'
board=Image.open(path)
im=Image.new('RGB',(1600,board.height+241),'#252a31')
im.paste(board,(0,0))
d=ImageDraw.Draw(im)
y=board.height-14
d.line((66,y,1534,y),fill='#444951')
d.text((66,y+18),'03    /    BATTLE CAMERA     /     90 PX',font=font(20),fill='#c0c6ca')
for i,name in enumerate(('before_iso','iso')):
    a=Image.open(tmp/('division_cannon_v2_'+name+'.png')).convert('RGBA')
    a=a.crop(a.getchannel('A').getbbox())
    a=a.resize((90,round(a.height*90/a.width)),Image.Resampling.LANCZOS)
    x=66+i*760
    d.text((x,y+118),('V1','V2')[i],font=font(22),fill='#cb9959')
    im.paste(a,(x+62,y+131-a.height//2),a)
    b=a.resize((360,a.height*4),Image.Resampling.NEAREST)
    im.paste(b,(x+225,y+131-b.height//2),b)
    d.text((x+626,y+118),'4x',font=font(20),fill='#acb6be')
im.save(path)
"""
if not DRAFT:
    images,mat=bake()
    publish()
    boards(TMP)
