"""Build Pulse Rifle review pass V2 with Blender 5.3 from the repository root.
blender -b --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/pulse_rifle_v2.py
Optional arguments after -- are --mark 1 (single build), --draft (preview),
--skip-grip (omit separate Blender processes). Sheets require Python + Pillow.
Construction coordinates in mm: forward, across, up. Export in metres.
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

MARKS={
    1: dict(bell=612, vanes=7, cells=1, lights=1, vents=5, scope=False, crown=0, loop=True, segments=24, pack=154),
    2: dict(bell=673, vanes=10, cells=2, lights=2, vents=7, scope=True, crown=0, loop=True, segments=20, pack=139),
    3: dict(bell=714, vanes=11, cells=3, lights=3, vents=7, scope=True, crown=30, loop=False, segments=18, pack=123.5)}
TMP=ROOT/'tmp/pulse'
TMP.mkdir(parents=True,exist_ok=True)
import os
os.environ['TEMP']=os.environ['TMP']=str(TMP)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SHEETS=r"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
root=Path(sys.argv[1])
tmp=root/'tmp/pulse'
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size)
def tile(board,im,x,y,scale):
    image=im.convert('RGBA')
    size=tuple(round(n*scale) for n in image.size)
    image=image.resize(size,Image.Resampling.LANCZOS)
    board.paste(image,(round(x-size[0]/2),round(y-size[1]/2)),image)
def sheet(w,h,title,legend):
    board=Image.new('RGB',(w,h),'#262932')
    d=ImageDraw.Draw(board)
    d.rectangle((44,35,51,65),fill='#c18ef6')
    d.text((72,50),title,font=font(34),fill='#f0eef5',anchor='lm')
    d.text((w-45,50),legend,font=font(20),fill='#bbb8c8',anchor='rm')
    return board,d
def rule(draw,width,y,mk,info):
    draw.line((44,y,width-44,y),fill='#515461',width=2)
    draw.text((46,y+27),'MK-%d'%mk,font=font(22),fill='#c498f2',anchor='lm')
    draw.text((142,y+27),info,font=font(19),fill='#bcc2cc',anchor='lm')
def load(file):
    return Image.open(tmp/(name+'_'+file+'.png')).convert('RGBA')
views,a=sheet(3060,1640,'PULSE RIFLE    /    V2','SIDE     /     TOP     /     FRONT THREE-QUARTER')
compare,b=sheet(1840,3310,'PULSE RIFLE    /    PROFILE','DESIGN ABOVE     /     MODEL BELOW     /     1.9 mm PER ICON PIXEL')
proof,c=sheet(2760,2280,'PULSE RIFLE    /    MODEL REVIEW','V1   LEFT      /      V2   RIGHT          •          FIXED ORTHOGRAPHIC CAMERAS')
for i in [1,2,3]:
    base=f'pulse_rifle_mk{i}'
    name=base+'_v2'
    m=json.loads((root/'models'/(name+'.json')).read_text())
    dims=m['dimensions_m']
    y=92+510*(i-1)
    rule(a,3060,y,i,'%d mm     /     %s TRIANGLES'%(round(dims['length']*1000),format(sum(m['triangles'].values()),',')))
    for j,k in enumerate(['side','top','iso']):
        im=load(k)
        im=im.crop(im.getbbox())
        tile(views,im,548+989*j,y+263,1.05*1000/1920 if j!=2 else min(980/im.width,425/im.height))
    ref=Image.open(root/'refs'/('xo_'+base+'_x3.png'))
    side=load('side')
    y=96+1060*(i-1)
    rule(b,1840,y,i,'%.0f mm'%round(dims['length']*1000))
    tile(compare,ref,920,y+270,1)
    scale=1135/side.width*3/1.9
    # Match the barrel axis to the reference, compensating for the icon crop.
    axis=[144,168,168][i-1]
    tile(compare,side,920,y+270+axis-ref.height/2+493+50*3/1.9,scale)
    y=94+722*(i-1)
    old=json.loads((root/'models'/(base+'.json')).read_text())
    rule(c,2760,y,i,'{:,.0f}    /    {:,.0f} TRIANGLES'.format(sum(old['triangles'].values()),sum(m['triangles'].values())))
    for col,prefix in enumerate(['prior_','']):
        cx=703+1354*col
        tile(proof,load(prefix+'side'),cx,y+223,1330/1920)
        battle=load(prefix+'battle')
        tile(proof,battle,cx-72,y+572,975/1920)
        tile(proof,battle,cx+517,y+541,90/(battle.getbbox()[2]-battle.getbbox()[0]))
        c.text((cx+517,y+592),'45°   /   90 px',font=font(17),fill='#bfc0d1',anchor='mm')
views.save(root/'renders/pulse_rifle_v2_views.png')
compare.save(root/'renders/pulse_rifle_v2_vs_ref.png')
proof.save(root/'renders/pulse_rifle_v2_before_after.png')
"""
 
# Fresh scene per mark. This keeps names and UV packing independent of build order.
if '--sheets' in args:
    subprocess.run(['python','-B','-c',SHEETS,str(ROOT)],check=True)
    sys.exit(0)
if '--mark' not in args:
    for number in MARKS:
        subprocess.run([bpy.app.binary_path,'-b','--factory-startup','--python-exit-code','1',
            '-P',__file__,'--','--mark',str(number),*args],check=True)
    if '--draft' not in args and '--uv-check' not in args:
        subprocess.run(['python','-B','-c',SHEETS,str(ROOT)],check=True)
    sys.exit(0)
MK=int(args[args.index('--mark')+1])
spec=MARKS[MK]
BASE='pulse_rifle_mk%d'%MK
NAME=BASE+'_v2'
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
S.cycles.samples=3 if DRAFT else 6
S.render.threads_mode='FIXED'
S.render.threads=6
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
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.35,.36,.39,1)

COL=dict(plum='524864',poly='40394f',rubber='282431',blued='302b3d',black='100d18',
         ti='85838a',rim='aaa7b0',steel='514f59',dark='332d41',vent='312b3e',
         stock='494059',spine='86838d',core='3c146e',lens='3c146e',cell='3c146e',light='3c146e',
         vane='4b4853',lip='928e9b',tube='41394f',glass='2a203c',pad='322e3d',panel='96949c',
         saddle='2b2536',tray='85838d')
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
        for group,w in groups:
            edges={e for v in group for e in v.link_edges if e.is_manifold}
            # Roll only the outer and inner contours of the stock. Beveling
            # coplanar bridges leaves radial shading marks around the cutout.
            loop_stock=(w==5.4)
            if loop_stock:
                bm.normal_update()
                edges={e for e in edges if e.calc_face_angle(0)>pi/4 and abs(e.verts[0].co.x-e.verts[1].co.x)<1e-6}
                group={v for e in edges for v in e.verts}
            bmesh.ops.bevel(bm,geom=sorted(edges,key=lambda e:e.index)+sorted(group,key=lambda v:v.index),offset=w*.001,segments=2 if loop_stock else 1,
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


def elevation(points):
    return [((392-u)*1.9,105+(91-v)*1.9) for u,v in points]

def stock(h):
    # Matched loops around the thumb opening give a real rolled inner edge.
    outer=[(432,76),(456,75),(478,74),(497,73.5),(514,73.5),(525,74),(533,77),
           (535,84),(535,100),(535,118),(534,129),(529,134),(521,135),(511,133),
           (498,128),(481,120),(460,110),(442,104),(432,102)]
    inner=[(472,89),(477,87),(485,86),(494,86),(502,87),(508,89),(512,92),
           (515,96),(517,102),(517,110),(516,116),(514,119),(510,120),(505,119),
           (498,116),(489,111),(479,105),(471,99),(469,94)]
    if spec['loop']:
        a=len(h.v)
        def contour(shape,y):
            return h.ring([(x,y,z) for x,z in elevation(shape)[::-1]])
        outside,inside=[(contour(path,-17),contour(path,17)) for path in (outer,inner)]
        h.band(*outside,'stock')
        h.band(inside[1],inside[0],'stock')
        h.band(inside[0],outside[0],'stock')
        h.band(outside[1],inside[1],'stock')
        h.chamfers.append((a,len(h.v),5.4))
    else:
        h.plate(elevation(outer),-17,17,'stock',5)
    # Curved rubber pad. Taper both ends in profile, retaining the 281 mm stop.
    pad=[]
    for z,rx,ry in [(15,2,6),(18,5,12),(26,8,17),(42,10,19),(77,11,20),
                     (112,10,19),(128,8,17),(136,5,12),(139,2,6)]:
        pad.append(([(-270+rx*cos(t*pi/8),ry*sin(t*pi/8),z) for t in range(16)],'pad'))
    h.sweep(pad,'pad','pad')

def receiver(h):
    # The long palm contact runs across the same rounded section at every station.
    rows=[]
    for x,w,b,t,r,c in [
        (-95,15,84,124,8,'plum'),(-92,19,80,128,10,'plum'),(-72,26,63,146,11,'plum'),
        (-59,27,59,149,10,'plum'),(-55,26,60,148,10,'dark'),(-52,27.5,57,151,10,'black'),
        (-32,27.5,54,158,10,'plum'),(24,27.5,53,162,10,'plum'),
        (155,27.5,51,160,10,'plum'),(158,26,52,159,10,'dark'),(161,26,52,159,10,'black'),
        (164,25,50,160,9,'plum'),(188,24.5,50,159,9,'plum'),(372,24.5,50,153,9,'plum'),
        (393,24.5,59,148,10,'plum'),(410,23,70,142,10,'plum'),(424,21,79,132,9,'dark')]:
        rows.append((section(x,w,b,t,r),c))
    h.sweep(rows,'plum','dark')
    # Spine and separate inset heat shield.
    h.plate([(x,z+4) for x,z in elevation([(198,64),(202,59),(231,56),(297,54),(330,55),(338,62),
                       (334,66),(311,69),(223,72),(202,70),(198,67)])],-12.5,12.5,'spine',2.4)
    h.pair(elevation([(188,85),(215,78),(269,76),(297,78),(302,85),(301,92),
                      (295,99),(265,104),(215,104),(188,98)]),23,27.3,'vent',1.8)
    h.pair(elevation([(316,81),(337,77),(378,75),(402,76),(411,80),(414,86),
                      (411,94),(389,99),(346,100),(326,98),(317,93),(314,88)]),26,32,'panel',2.5)
    # Scalloped action. Leave the web of the hand and trigger pivot in place.
    nose=77 if MK<3 else 60
    h.plate([(-29,60),(-23,46),(-19,31),(-21,21),(-12,16),(16,17),
             (25,25),(34,35),(47,40),(nose,40),(nose,58)],-18,18,'saddle',2.4)
    h.plate([(-22,30),(-19,15),(-25,-4),(-53,-68),(-51,-75),(-10,-84),
             (-6,-72),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',4.5)
    h.plate([(-54,-62),(-59,-73),(-56,-77),(-4,-88),(0,-76),(-4,-73)],-18,18,'rubber',2.2)
    if MK<3:
        h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,46),(71,45),(70,-4),
                 (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    else:
        h.plate([(13,-12),(22,-20),(53,-20),(61,-7),(60,46),(53,45),(53,-4),
             (48,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,44),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,46)],-5,5,'black',1.25)

    if not spec['scope']:
        for pts in [[(212,58),(218,44),(224,44),(226,58)],[(392,63),(398,47),(408,47),(410,64)]]:
            h.plate(elevation(pts),-7,7,'ti',1.6)
    else:
        for x in (32,134):
            h.plate([(x-9,157),(x-9,190),(x+9,190),(x+9,157)],-8,8,'dark',1.8)
        turned(h,[(-12,8,'glass'),(-15,9,'black'),(-15,11,'tube'),(-12,12.5,'tube'),
                  (148,12.5,'tube'),(151,15,'black'),(155,18,'ti'),(177,18,'ti'),
                  (182,14,'rim'),(182,12,'light'),(180,10,'black')],197,16,'glass','lens')
    # Bake the flush vent slots on the shield, avoiding fourteen stacked plaques.
    end=344+12*spec['lights']
    h.pair(elevation([(342,84),(end,84),(end,93),(342,93)]),31,33.4,'black',.8)
    for i in range(spec['lights']):
        u=344.5+i*12
        h.pair(elevation([(u,86.5),(u+7.5,86.5),(u+7.5,90.5),(u,90.5)]),33,34.3,'light',.52)
    stock(h)

def emitter(h):
    f=spec['bell']
    # A single turned surface. The root of every vane joins the luminous shaft.
    profile=[(404,20,'steel'),(412,31,'steel'),(418,40,'ti'),(430,40,'ti'),
             (437,26,'ti'),(437,12,'steel'),(440,10,'dark')]
    pitch=(f-31-440)/spec['vanes']
    for i in range(spec['vanes']):
        x=440+pitch*(i+.48)
        r=29+8.5*i/(spec['vanes']-1)
        w=pitch*.255
        profile.extend([(x-w,10,'core'),(x-w,r-1.6,'steel'),(x-w+1.6,r,'lip'),
                        (x+w-1.6,r,'vane'),(x+w,r-1.6,'lip'),(x+w,10,'steel')])
    profile.extend([(f-30,10,'core'),(f-30,32,'steel'),(f-28,34,'ti'),(f-6,40,'ti'),
                    (f-2,42,'rim'),(f,41,'ti'),(f,34,'steel'),(f-7,23,'dark'),
                    (f-8,20,'black'),(f-6,18,'lens'),(f-5,11,'lens')])
    turned(h,profile,105,spec['segments'],None,'lens')
    if spec['crown']:
        for s in (-1,1):
            h.plate([(x,105+s*r) for x,r in [(f-8,33),(f-8,42),(f+21,39),(f+21,29)]],-7,7,'ti',1.3)
        rings=[h.ring(circle(f+dx,r,105)) for dx,r in [(16,32),(16,40),(18,42),(28,42),(30,40),(30,32),(28,30),(18,30)]]
        for j,c in enumerate(['dark','steel','ti','ti','rim','ti','steel','dark']):
            h.band(rings[j-1],rings[j],c)

def magazine(h):
    count=spec['cells']
    center=spec['pack']
    radius=18 if MK==3 else 19 if MK==2 else 20
    step=40 if MK==3 else 44
    for i in range(count):
        x=center+(i-(count-1)*.5)*step
        rows=[]
        for z,r,c in [(-43,radius-2,'black'),(-40,radius,'steel'),(-36,radius,'ti'),(-34,radius-1,'dark'),
                      (0,radius-1,'cell'),(1,radius+1,'steel'),(6,radius+1,'ti'),(7,radius-1,'steel'),
                      (44,radius-1,'cell'),(46,radius,'dark'),(52,radius,'ti'),(54,radius-2,'steel')]:
            rows.append(([(x+r*cos(t*pi/8),r*sin(t*pi/8),z) for t in range(16)],c))
        h.sweep(rows,'steel','steel')
    w=min(20.5*count+8,center-62.5,184.5-center)
    h.plate([(center+dx,z) for dx,z in [(-w,-41),(-w+10,-37),(w-10,-37),(w,-41),
           (w,-52),(w-6,-58),(w-14,-60),(-w+14,-60),(-w+6,-58),(-w,-52)]],-21,21,'tray',2.5)

body=Hull();receiver(body);emitter(body)
clip=Hull();magazine(clip)
objects=[body.build(BASE),clip.build(BASE+'_mag')]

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
    # Finite-radius, cosine-weighted hemispherical visibility, including tray contact.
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
    ao=np.ones((1024,1024));ao[y,x]=1-.64*shade/count
    print('AO texels',len(y),'mean',ao[y,x].mean(),flush=True)
    return ao


def paint(x,y,z,kind,wear):
    # Analytic masks in model space carry the paint across seams.
    rgb=palette[kind].copy()
    a=np.abs(y)
    def mark(test,color,alpha=1.):
        rgb[test]=rgb[test]*(1-alpha)+np.array(color)*alpha
    def pin(cx,cz,r,mask):
        d=np.hypot(x-cx,z-cz)
        mark(mask&(d<r+1.6),[29,32,34])
        mark(mask&(d<r),[96,98,95])
        mark(mask&(d<r-1.6),[66,69,69])
        mark(mask&(d<r*.62)&(abs(z-cz+.42*(x-cx))<1.1),[19,23,24])

    def ismat(name):
        return kind==keys.index(name)
    # Side coordinates in the original, uncropped design frame.
    u=392-x/1.9
    v=91-(z-105)/1.9
    def rivet(mask,cx,cz,r=2.8):
        d=np.hypot(x-cx,z-cz)
        mark(mask&(d<r+1.25),[33,29,39])
        mark(mask&(d<r+1.1)&(z<cz),[164,156,176])
        mark(mask&(d<r),[17,15,23])

    # Split the casing into a matte belly, violet shoulder and rounded top rail.
    shell=ismat('plum')
    belly=81+np.clip((8-x)*.84,0,15)+np.clip((x-355)*.19,0,13)
    mark(shell&(z<belly),[28,23,37])
    mark(shell&(abs(z-belly)<1.45),[13,10,20])
    mark(shell&(z>belly)&(z<belly+2.6),[72,63,88],.6)
    roof=np.interp(x,[-95,-72,-55,-32,24,155,188,372,393,410,424],
                   [124,146,149,158,162,160,159,153,148,142,132])
    dz=roof-z
    mark(shell&(dz<12)&(a>16),[112,98,137])
    mark(shell&(dz<5)&(a>17),[145,130,169])
    mark(shell&(dz>11)&(dz<13)&(a>16),[49,42,62])
    mark(shell&(a<=16)&(dz<2),[78,69,96])
    mark(shell&((x<-57)|(x>395-.12*(z-94)))&(z>belly+2),[94,85,115],.68)
    for seam in (x-159,x+55,x-172+.24*(z-90)):
        use=shell&(a>18)&(seam<3)&(seam>-2)
        mark(use,[21,17,29])
        mark(use&(seam>1.3),[127,115,148])
    for cx,cz in [(399,127),(400,90),(197,65),(-38,78),(-69,108),(-70,126)]:
        rivet(shell&(a>17),cx,cz)
    shoulder=shell&(a>25)&(z>59)&(z<73)&(x>-18)&(x<33)
    slot=(x+18-.34*(z-59))%13
    mark(shoulder&(slot<7),[11,9,17])
    mark(shoulder&(slot<7)&(z<61),[96,87,109])
    mark(shell&(x>187)&(x<372)&(z<54)&(x%13<3),[14,11,19],.65)

    # Slot faces have a shadow at the top and a short bevel catching light below.
    shield=ismat('vent')
    mark(shield&(a<26),[22,18,30])
    mark(shield&(a>26)&(v<80),[69,61,83])
    l=u-194-(99-v)*.23
    vents=shield&(l>=0)&(l<13.5*spec['vents'])&(l%13.5<8.5)
    mark(vents&(v>84.2)&(v<99.8),[118,107,131])
    mark(vents&(v>84.2)&(v<99),[12,11,17])
    spine=ismat('spine')
    louver=(u-215+(v-61)*.38)%13
    rail=(u>214)&(u<319)&spine
    mark(rail&(louver<9)&(v>58.7)&(v<63.4),[172,168,181])
    mark(rail&(louver<8.4)&(v>58.7)&(v<62.6),[23,22,29])
    top=spine&(a<11.1)
    mark(top,[101,99,110])
    grooves=top&(a<8.6)&(u>215)&(u<319)
    mark(grooves&((u-215)%13<8.5),[61,57,69])
    mark(grooves&((u-215)%13<6.9),[34,31,42])

    plate=ismat('panel')
    mark(plate&(a<28.4),[40,36,49])
    field=plate&(v>80-.015*(u-328))&(v<97-.02*(u-328))&(u>325+abs(v-90)*.48)&(u<406-abs(v-87)*.93)
    mark(field,[108,106,115])
    mark(field&(v<81-.015*(u-328)),[47,43,56])
    mark(field&(v>95.8-.02*(u-328)),[180,178,187])
    cut=field&(u>383-.51*(v-81))&(u<404-.85*abs(v-87))&(v>80.3)&(v<94.5)
    mark(cut,[29,25,40])
    mark(cut&(u>384-.51*(v-81))&(v>81.5),[54,48,66])
    pin(127.3,106.9,4.2,plate)
    pin(-24.7,110.7,4.2,plate)
    stock=ismat('stock')
    mark(stock&(a<14.5),[32,28,44],.49)
    mark(stock&(z>118-.024*(x+115))&(x<-100)&(x>-249)&(a>14),[106,94,129])
    if spec['loop']:
        ridge=stock&(a>15)&(z>117-.024*(x+115))&(z<127-.024*(x+115))&(x<-114+.9*(z-117))&(x>-249)
        mark(ridge,[132,119,153])
        mark(ridge&(z<119-.024*(x+115)),[52,45,65])
    else:
        inset=stock&(a>15)&(z<90)&(z>90-.47*(-x-130))&(x<-135)&(x>-249)
        mark(inset,[36,31,47])
        mark(inset&(z>87),[20,16,29])
        mark(inset&(x<-197)&(x>-239)&(z>57)&(z<82)&((x+z*.18)%14<6),[11,10,17])
    tread=ismat('pad')&(z>30)&(z<130)&(x<-265)
    mark(tread&(z%10<4),[15,13,22])
    mark(tread&(z%10<1.3),[97,89,109])
    mark(ismat('tube')&(((x<2)&(x%4<1.6))|(abs(x-141)<1.9)),[23,20,31])
    scope=ismat('tube')&(a>10)
    mark(scope&(x>7)&(x<137)&(z>189)&(z<195),[19,16,28])
    mark(scope&(abs(x-80)<11)&(abs(z-198)<6),[30,25,37])
    mark(scope&(abs(x-80)<9)&(abs(z-198)<4.5),[138,134,148])
    mark(ismat('ti')&(x>150)&(x<185)&(z>170)&(abs(x-159)<1.8),[54,49,61])

    # Turned parts. Keep the specular ring narrow so the gaps stay visible.
    f=spec['bell']
    mark(ismat('ti')&(abs(x-f+16)<2.5),[53,48,65])
    mark(ismat('ti')&(abs(x-426)<2.15),[55,51,62])
    for cx in (419,f-24):
        for cz in (84,105,126):rivet(ismat('ti')&(a>17),cx,cz,2.1)
    mark(ismat('steel')&(x>438)&(np.hypot(y,z-105)<19),[70,35,111],.65)
    shoe=ismat('tray')&(a>18)
    edge=min(20.5*MK+8,spec['pack']-62.5,184.5-spec['pack'])-8
    for side in (-1,1):pin(spec['pack']+edge*side,-47,2.3,shoe)
    groove=shoe&(abs(x-spec['pack'])<edge-5)
    mark(groove&(abs(z+50)<3.7),[193,188,199])
    mark(groove&(abs(z+49)<3.4),[44,40,52])
    mark(groove&(abs(z+50)<1.8),[82,78,92])

    # Ribbed rubber and a shaped fillet under the action.
    g=x-.415*z+20
    grip=ismat('poly')&(z<-6)&(z>-71)&(a>14.5)&(abs(g)<16.5)
    mark(grip,[86,78,102])
    mark(grip&(((z+x)%7<1.55)|((z-x)%7<1.55)),[115,103,127])
    mark(grip&((z-.08*g)%12<4.2),[37,32,46])
    mark(grip&((z-.08*g)%12<1.4),[27,23,36])
    rivet(ismat('poly')&(a>14),-13,5,2.4)
    action=ismat('saddle')&(a>15)
    mark(action&(z>46),[18,14,25])
    mark(action&(x<20)&(z<44)&(x>-16+.25*(z-30)),[63,55,78])
    mark(action&(x>24)&(z<42+.18*(x-26)),[26,21,34])

    # The engine adds the two maps. Only the emission map carries a filament.
    power=np.zeros(len(x))
    pale=np.zeros(len(x))
    def glow(mask,intensity,white):
        power[mask]=np.broadcast_to(intensity,mask.shape)[mask]
        pale[mask]=np.broadcast_to(white,mask.shape)[mask]
    t=np.abs(z-105)/10
    glow(ismat('core'),.99-.46*np.minimum(t,1)**3,.48*np.exp(-56*t*t))
    q=np.abs(x-spec['pack'])
    if MK==2:q=abs(q-22)
    if MK==3:q=np.minimum(q,abs(q-40))
    q/=(20-MK)
    cells=ismat('cell')
    amp=(1-.64*np.minimum(q,1)**3)*np.clip(np.minimum(46-z,z+36)/7,.4,1)
    bands=np.minimum(abs(abs(z-3.5)-14),abs(abs(z-3.5)-26))
    amp*=np.where(bands<1.55,.29,1.)
    glow(cells,amp,.62*np.exp(-110*q*q))
    mark(ismat('ti')&(abs(z-3.5)<1.4)&(x<187),[59,55,71])
    t=np.hypot(y,z-np.where(x>400,105,197))
    glow(ismat('lens'),1-.35*np.minimum(t/18,1)**3,.62*np.exp(-t*t/9))
    glow(ismat('light'),1,.28*np.exp(-((z-109.7)/1.1)**2))
    if spec['scope']:
        glow((ismat('rim')|ismat('ti'))&(x>175.8)&(x<181.8)&(abs(z-197)<10),.94,.04)
    if MK==3:
        for mask,cx,cz,width in [(shell,287,68,186),(stock,-171,111,132)]:
            k=mask&(a>16)
            d=np.maximum(abs(z-cz),abs(x-cx)-width/2+2.6)
            mark(k&(d<6.2),[16,13,23])
            glow(k&(d<2.8),1,.25*np.exp(-(d/.93)**2))
    lit=power>0
    emission=power[:,None]*([150,66,240]+pale[:,None]*[94,143,15])
    # Broken edge polish, fine tooling marks and sparse paint scratches.
    noise=np.random.default_rng(1784).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=2.3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93
    scratch&=(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*2.8+.51*brushed+.58*mottled+scratch*39+wear*(17+8*noise))[:,None]
    rgb[lit]=[60,20,110]
    return np.clip(rgb,8,255),emission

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

    rgb,emission=paint(-pos[:,1],pos[:,0],pos[:,2],np.array(kinds)[ids],wear)
    images=[atlas_image('_d',rgb,bins,counts,ao),atlas_image('_e',emission,bins,counts)]
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,images[0])
    node=mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=images[1]
    node.location=(-560,-100)
    mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value=1.0
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return images,mat,bsdf

def publish():
    sockets={'muzzle':(0,-(spec['bell']+spec['crown'])/1000,.105),'left_handler':(0,-.285,.050)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 5000<=sum(tri_count(o) for o in objects)<=7000
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)

    assert abs(l-(.281-sockets['muzzle'][1]))<1e-6
    assert all(-.185001<=v.co.y<=-.061999 for v in objects[1].data.vertices)
    for y in np.linspace(-.37,-.19,37):
        for x in (-.015,0,.015):
            hit,p,n,_=objects[0].ray_cast(Vector((x,y,0)),Vector((0,0,1)))
            assert hit and abs(p.z-.05)<1e-5 and n.z<-.999,(x,y,p[:])
    assert not any(abs(x)<.06 and -.38<y<-.19 and -.05<z<.047 for x,y,z in coords)
    images,mat,bsdf=bake()
    meta=dict(name=NAME,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              socket_rotation_degrees=[0,0,0],sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+img.name+'.png' for img in images],material='m_'+NAME,
              construction=spec)
    print(json.dumps(meta),flush=True)
    (ROOT/'models'/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
    # Reimport with bake_space_transform=True to compare in Blender axes.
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

def boards(tmp,prior=False):
    # Identical orthographic settings and light rig for all marks.
    for index,(pos,power,size,col) in enumerate([(( .7,-.4,1.3),24,1.05,(1,.96,.89)),
                 ((1.2,.7,.2),9,1.1,(.82,.89,1)),((-.6,.2,.9),22,.85,(.86,.91,1))]):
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
        S.render.resolution_x=1200 if DRAFT else 1920
        S.render.resolution_y=round(S.render.resolution_x*height/1600)
        S.render.filepath=str(tmp/(name+'.png'))
        bpy.ops.render.render(write_still=True)


    mid=(0,(281-spec['bell']-spec['crown'])*.0005,.055)
    tag=NAME+('_prior' if prior else '')
    take(tag+'_side',(1,0,0),510,mid)
    take(tag+'_battle',(1,-.38,1.07),700,mid)
    if not prior:
        take(tag+'_top',(0,0,1),200,mid)
        take(tag+'_iso',(1,-.63,.49),765,mid)
boards(TMP)

if not DRAFT and '--skip-grip' not in args:
    import shutil
    sheet=TMP/(NAME+'_grip.png')
    result=subprocess.run([bpy.app.binary_path,'-b','--factory-startup','--python-exit-code','1',
        '-P',str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(NAME+'.fbx')),
        '--tex',str(ROOT/'textures'/(NAME+'_d.png')),'--out',str(sheet)],
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
    report=result.stdout.decode(errors='replace')
    print(report,flush=True)
    assert 'vertices inside = 0 ' in report
    shutil.copyfile(sheet,ROOT/'renders'/sheet.name)

if not DRAFT and '--reuse-prior' not in args:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/(BASE+'.blend')))
    S=bpy.context.scene
    boards(TMP,prior=True)

