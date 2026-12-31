"""Division MK-1 • review revision 2 | Blender 5.3, from repo root: blender -b --factory-startup -P art/xo_weapons_division/src/division_rifle_mk1_v2.py
Optional -- --draft for geometry previews. Sheet lettering uses system Python + Pillow.
Dimensions in the section tables are millimetres, forward / across / up.
"""
from pathlib import Path
import math, sys, json, subprocess, shutil, tempfile
from math import sin, cos, pi
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0,str(REPO/'tools/art/blender'))
from _game import apply_mod, tri_count
NAME = 'division_rifle_mk1_v2'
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
S.cycles.samples=4 if DRAFT else 9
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
                    z=98+su*h*(1 if b.z>a.z else -1)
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
        back=loop(22,4.5,2,7)
        self.band(lip,inner,'alloy2')
        self.band(inner,back,'slot')
        self.face(back,'bore')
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
    shell(174,26,47,117,13,'frame')
    shell(183,28,47,117,10,'case')
    shell(195,28,51,117,10,'case')
    shell(199,27,55,115,10,'black')
    shell(205,31,50,123,12,'blued')
    shell(224,31,50,123,12,'blued')
    shell(227,29,53,121,11,'black')
    # Alloy heat shield, black interleaves. Replace these stations for Mk II/III.
    for i in range(3):
        x=227+i*88
        def shield(offset,w,b,t,r,c):
            t0=(x+offset-227)/264
            pts=section(x+offset,w-4*t0,b+7*t0,t-6*t0,r)
            # Rake the sheet-metal seams; shallower at the two end caps.
            rows.append(([(a+(z-87)*.32*min(1,(a-227)/28,(491-a)/28),y,z) for a,y,z in pts],c))
        shield(7,33,51,126,12,'alloy2')
        shield(74,33,51,126,12,'alloy')
        shield(81,28,56,120,11,'rib')
        shield(88,28,56,120,11,'black')
    h.plate([(216,66),(246,40),(355,43),(427,50),(458,65)],-24,24,'poly',3)
    h.pair([(226,62),(247,48),(352,50),(415,56),(437,68),(298,68),(273,65)],20,33,'blued',2)
    h.plate([(205,113),(223,131),(270,131),(294,126),(439,123),(472,128),
             (491,128),(507,114)],-12,12,'blued',2)
    shell(495,28,58,120,13,'blued')
    shell(506,28,58,120,13,'frame')
    shell(516,24,63,115,12,'blued')
    for x,r,c in [(520,22,'blued'),(523,20,'rim'),(523,15,'black'),(530,15,'blued'),
                  (532,12,'case'),(626,12,'blued'),(630,14,'frame'),(641,14,'frame'),
                  (647,18,'blued'),(695,18,'blued'),(698,16,'black'),(702,16,'black'),(704,18,'frame'),
                  (715,18,'blued'),(717,16,'rim'),(717,10,'frame'),(714,8,'black'),(677,8,'bore')]:
        rows.append((circle(x,r,90),c))
    h.sweep(rows,'rubber','bore')
    h.plate([(-260,104),(-254,114),(-242,119),(-152,119),(-110,110),(-96,100),(-247,98)],-18,18,'cheek',3.5)
    h.pair([(-253,22),(-259,32),(-259,76),(-250,84),(-181,84),(-163,74),(-180,65)],18,24,'rubber',2.2)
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
    h.plate([(47,77),(54,94),(143,94),(153,88),(148,74),(54,74)],28,31,'slot',1.1,True)
    h.plate([(62,79),(66,90),(136,90),(136,79)],30,32,'rim',.8,True)
    h.plate([(90,75),(101,75),(106,92),(98,94)],-32,-28,'blued',1,True)
    h.pair([(-18,36),(-20,47),(8,52),(25,46),(24,38),(11,39),(3,34)],20,25,'blued',1.3)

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
    mid=h.ring(ring(-45,3,17,2.4,3))
    end=h.ring(ring(-92,14,17,3,7))
    h.face(top[::-1],'mag')
    h.band(top,mid,'mag')
    h.band(mid,end,'mag')
    def floor(z,w,e):
        half=[(-e,w-4),(4-e,w),(78+e,w),(82+e,w-4)]
        return h.ring([(96+x,y,z-7*x/82) for x,y in half+[(x,-y) for x,y in half[::-1]]])
    lip=floor(-94,20,2)
    # Map the fluted long sides to straight floorplate edges.
    corners=[0,1,10,11,12,13,22,23,24]
    for i,(a,b) in enumerate(zip(corners,corners[1:])):
        h.face([end[j%24] for j in range(a,b+1)]+[lip[(i+1)%8],lip[i]],'maglip')
    pad=floor(-101,20,2)
    sole=floor(-103,18,0)
    h.band(lip,pad,'maglip')
    h.band(pad,sole,'blued')
    h.face(sole,'maglip')
body=Hull();chassis(body);sight(body)
clip=Hull();magazine(clip)
objects=[body.build(NAME),clip.build(NAME+'_mag')]

def bind_texture(m,shader,img):
    tex=m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    tex.location=(-560,240)
    m.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
def reference():
    base=REPO/'reference/assets'
    m,shader=material('Reference')
    bind_texture(m,shader,bpy.data.images.load(str(base/'texture/groundcombat/item/weapon/ballistic_rifle/ballistic_rifle_diffuse.png')))
    for fname in ('ballistic_rifle_obj__6','ballistic_rifle_mag_obj'):
        bpy.ops.wm.obj_import(filepath=str(base/'mesh'/(fname+'.obj')))
        o=bpy.context.object
        o.data.materials.clear()
        o.data.materials.append(m)
        o.location.x+=.0255
        bpy.context.view_layer.update()
        if fname.endswith('__6'):
            ys=[(o.matrix_world@Vector(v)).y for v in o.bound_box]
            assert abs(max(ys)-min(ys)-.99)<.002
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
    data.type='ORTHO';data.ortho_scale=1.135
    def take(name,direction,height,centre):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if name!='top' else (0,0,pi/2)
        S.render.resolution_x=1440 if DRAFT else 2400
        S.render.resolution_y=int(S.render.resolution_x*height/1600)
        S.render.filepath=str(tmp/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    mid=(0,-.21,.04)
    take('side',(1,0,0),460,mid)
    take('top',(0,0,1),182,mid)
    take('iso',(.98,-.78,.6),666,(0,-.21,.055))
    for o in objects:o.hide_render=True
    # Read the saved first revision into this exact scene and rig for the A/B.
    with bpy.data.libraries.load(str(ROOT/'models/division_rifle_mk1.blend'),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n in ('division_rifle_mk1','division_rifle_mk1_mag')]
    assert len(dst.objects)==2
    for o in dst.objects:S.collection.objects.link(o)
    take('before',(1,0,0),460,mid)
    for o in dst.objects:o.hide_render=True
    reference()
    take('vanilla',(1,0,0),460,mid)
    subprocess.run([shutil.which('python'),'-B','-c',SHEET,str(tmp),str(ROOT/'renders')],check=True)
SHEET=r"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
tmp,out=map(Path,sys.argv[1:])
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size)
def assemble(fname,title,labels):
    width=1600
    im=Image.new('RGB',(width,138+sum(h+45 for _,_,h in labels)),(37,42,49))
    d=ImageDraw.Draw(im)
    d.rectangle((65,43,73,78),fill='#cb9959')
    d.text((92,40),title,font=font(37),fill='#eef0ed')
    d.text((1532,52),'X–DIVISION     /     BALLISTICS     +     MK  01',font=font(19),anchor='ra',fill='#acb6be')
    y=112
    for i,(name,cap,h) in enumerate(labels):
        d.line((66,y,1534,y),fill='#444951')
        d.text((66,y+15),'0%d    /    '%(i+1)+cap,font=font(20),fill='#c0c6ca')
        a=Image.open(tmp/(name+'.png')).convert('RGBA').resize((1600,h),Image.Resampling.LANCZOS)
        im.paste(a,(0,y+42),a)
        y+=h+45
    im.save(out/fname)
side=('side','RIGHT ELEVATION',460)
assemble('division_rifle_mk1_v2_views.png','DIVISION RIFLE   MK–1     /     V2',[side,('top','PLAN',182),('iso','FRONT QUARTER',666)])
assemble('compare_vanilla_vs_division_v2.png','RIFLE COMPARISON',[('vanilla','X2    /    BALLISTIC RIFLE      990 mm',460),('side','DIVISION    /    MK–1  V2      1009 mm',460)])
assemble('division_rifle_mk1_v2_before_after.png','DIVISION RIFLE   MK–1',[
    ('before','BEFORE      /      V1',460),('side','AFTER      /      V2',460)])
# Scale the complete transparent render by its physical width, not its bounding box.
proof=Image.new('RGB',(820,3*206+64),(199,202,203))
pen=ImageDraw.Draw(proof)
pen.rectangle((0,0,820,53),fill='#252a31')
pen.text((22,15),'INVENTORY    /    560 × 224',font=font(20),fill='white')
pen.text((634,15),'128 px    /    DETAIL',font=font(17),fill='white')
for j,(key,label) in enumerate([('vanilla','X2'),('before','V1'),('side','V2')]):
    y=54+j*206
    a=Image.open(tmp/(key+'.png')).convert('RGBA')
    if j:pen.line((22,y,797,y),fill='#a2a7aa')
    pen.text((22,y+12),label,font=font(17),fill='#42494e')
    for cx,width in [(300,600),(710,144)]:
        b=a.resize((width,round(a.height*width/a.width)),Image.Resampling.LANCZOS)
        proof.paste(b,(cx-width//2,y+104-b.height//2),b)
proof.save(out/'division_rifle_mk1_v2_readability.png')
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
    print('Charts',len(charts),'texels per metre',lo*250,flush=True)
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
if not DRAFT:uv=unwrap()
if '--uv-check' in sys.argv:sys.exit(0)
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
    sh=(x>227)&(x<491)&(a>27)&(kind==keys.index('alloy'))
    for i in range(3):
        q=x-(269+88*i)-(z-87)*(.19 if i!=1 else .32)
        slot(sh,q+4, z-80,34,5.5)
        for t in [-24,-8,8,24]:
            slot((z>116)&(a>13)&(a<24),y-np.sign(y)*19,x-(269+i*88+t),8,5)
    # Serrated polymer grip and rail.
    mark((x>236)&(x<418)&(z<69)&(a>31)&(kind==keys.index('blued'))&((x-z*.33)%13<4),[24,27,28])
    mark((x>225)&(x<490)&(z>121)&(kind==keys.index("blued"))&(a<12)&(x%11<3.6),[25,29,30])
    mark((x>230)&(x<470)&(z<=49)&((x%15)<4),[22,23,25])
    # Slotted muzzle brake and witness grooves, projected around the bore.
    angle=np.arctan2(z-90,y)
    slot((x>646)&(x<695),x-671,((angle+pi/8)%(pi/4)-pi/8)*18,32,6)
    mark((x>610)&(x<626)&(x%5<2),[29,30,31])
    mark((x>194)&(x<221)&(abs(x-211)<2.3),[95,80,54])
    lower=(x>75)&(x<181)&(a>23)&(z<48)&(z>0)
    mark(lower&box(x-140,z-24,56,27),[47,50,51])
    mark(lower&box(x-140,z-24,52,23),[65,68,67])
    # Hand-cut stencil: D-01.
    glyphs=['110101101101110','000000111000000','111101101101111','010110010010111']
    for i,glyph in enumerate(glyphs):
        for j,bit in enumerate(glyph):
            if bit=='1':
                u=(1.5-i)*11+(1-j%3)*2.9
                mark(lower&box(x-140-u*np.sign(y),z-24-(2-j//3)*3,3,3.2),[155,151,134],.72)
    pin(98,32,5.4,(a>26)&(x>85))
    pin(0,44,5.3,a>25)
    pin(155,67,5.2,a>27)
    pin(-23,66,4.4,a>27)
    pin(174,100,4.5,a>24)
    pin(-244,36,5.5,a>23)
    pin(-185,74,4.5,a>23)
    slot((a>22)&(x<0),x+222,z-66,44,8)
    mark((a>22)&(x<-269)&((z%8)<2.8),[23,24,26])
    mark((a>17)&(x<-115)&(x>-230)&(z>102)&(z<105),[21,22,25])
    # Selector, extractor, receiver markings.
    mark(box(x-6,z-83,47,19)&(a>28),[59,62,62])
    mark((a>28)&box(x-6,z-85,35,2.4),[154,149,130])
    mark((a>28)&box(x-12,z-79,23,2),[134,130,113])
    mark((a>28)&box(x-28,z-83,4,18),[134,108,66])
    mark((y>28)&(x>55)&(x<135)&(z>79)&(z<91)&(x<83)&(x%6<2),[45,44,45])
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
    rgb+=(noise*4+brushed+mottled+scratch*34+wear*(15+9*noise))[:,None]
    return np.clip(rgb,8,215)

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
    size=512;ss=3
    y,x,ids,bc=raster(uv,size*ss)
    delta=geo[:,[1,2,0]]-geo[:,[2,0,1]]
    area=np.linalg.norm(np.cross(delta[:,0],delta[:,1]),axis=1)
    heights=area[:,None]/np.maximum(np.linalg.norm(delta,axis=2),1e-10)
    wear=(np.clip(1-bc*heights[ids]/.002,0,1)*np.array(seams)[ids]).max(1)
    pos=(geo[ids]*bc[:,:,None]).sum(1)*1000
    rgb=paint(-pos[:,1],pos[:,0],pos[:,2],np.array(kinds)[ids],wear)
    bins=(y//ss)*size+x//ss
    counts=np.bincount(bins,minlength=size*size)
    atlas=np.stack([np.bincount(bins,weights=c,minlength=size*size)/np.maximum(counts,1) for c in rgb.T],1).reshape(size,size,3)
    atlas*=ao[:,:,None]
    occupied=counts.reshape(size,size)>0
    for _ in range(5):
        old=occupied.copy()
        for offset in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            extend=np.roll(old,offset,(0,1))&~occupied
            atlas[extend]=np.roll(atlas,offset,(0,1))[extend]
            occupied|=extend
    atlas[~occupied]=[29,31,34]
    img=bpy.data.images.new(NAME+'_d',size,size,alpha=False,float_buffer=False)
    img.colorspace_settings.name='sRGB'
    pixels=np.ones((size,size,4),np.float32)
    pixels[:,:,:3]=np.clip(atlas/255.,0,1)
    img.pixels.foreach_set(pixels.ravel())
    img.file_format='PNG';img.filepath_raw=str(ROOT/'textures'/(NAME+'_d.png'));img.save()
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,img)
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return img
def publish():
    img=bake()
    sockets={'muzzle':(0,-.717,.090),'left_handler':(-.005,-.32,.066)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p
        if name=='muzzle':empty.rotation_euler.z=pi
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 3000<=tri_count(objects[0])<=4501 and tri_count(objects[1])<=200
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    meta=dict(name='Division Rifle MK-1 V2',units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[512,512],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+img.name+'.png'],material='m_'+NAME,
              reference=dict(mesh='ballistic_rifle_obj__6.obj',magazine='ballistic_rifle_mag_obj.obj',icon_px=[560,224],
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
            view.region_3d.view_location=(0,-.21,.04)
            view.region_3d.view_rotation=Vector((-1,.44,-.28)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=True,compress=True)
if not DRAFT:publish()
# EXPORT
with tempfile.TemporaryDirectory(dir=ROOT/'tmp') as tmp:
    boards(Path(tmp))
