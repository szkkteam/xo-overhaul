"""Division Machinegun v2. Keep the v1 blends available for the comparison. Run with system Python from repo root to build all marks,
grip checks and sheets. Or Blender -b --factory-startup -P <this file> -- --mark 1
[--draft] for one model. Sections use millimetres forward, across, up.
Hull, charting and ray bake adapted from the Division Rifle and Minigun v2.
"""
from pathlib import Path
import math, sys, json, subprocess, shutil, os
from math import sin, cos, pi
ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/'tmp/division_heavy/division_heavy_v2_work'
TMP.mkdir(parents=True,exist_ok=True)
os.environ.update(TEMP=str(TMP),TMP=str(TMP),PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
MARKS={
    1:dict(count=3,rear=228,front=533,high=151,slot=114,neck=552,box=50),
    2:dict(count=4,rear=219,front=567,high=161,slot=121,neck=586,box=48),
    3:dict(count=3,rear=204,front=441,high=150,slot=117,neck=460,box=50)
}

def main():
    blender='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
    base=[blender,'--background','--factory-startup','--python-exit-code','1','--python']
    for i in MARKS:
        stem='division_heavy_mk%d_v2'%i
        if '--sheets' not in sys.argv:
            subprocess.run(base+[__file__,'--','--mark',str(i)],check=True)
            # Background Blender may resolve relative tile names from the drive
            # root. Always pass the fixed checker an absolute scratch path.
            out=(TMP/(stem+'_grip.png')).resolve()
            check=subprocess.run(base+[str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(stem+'.fbx')),
                         '--tex',str(ROOT/'textures'/(stem+'_d.png')),'--out',str(out)],
                         stdout=subprocess.PIPE,text=True,errors='replace',check=True)
            print(check.stdout,flush=True)
            if 'vertices inside = 0 (want 0)' not in check.stdout or not out.is_file():
                raise RuntimeError(f'{stem} did not pass the hand check')
            shutil.copyfile(out,ROOT/'renders'/out.name)
    sheets()

def sheets():
    from PIL import Image,ImageDraw,ImageFont,ImageOps
    def label(im,x,y,s,c='#c4ccd4',size=20):
        ImageDraw.Draw(im).text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size),fill=c)
    def paste(im,tile,x,y,w,flip=False):
        a=Image.open(tile).convert('RGBA')
        if flip:a=ImageOps.mirror(a)
        a=a.resize((w,round(a.height*w/a.width)),Image.Resampling.LANCZOS)
        im.paste(a,(x-w//2,y-a.height//2),a)
    # Compose at fixed metres per pixel, retaining the native 90 px inspection row.
    base='#252b32'; rule='#49515b'; accent='#e5b16b'
    def head(width,height,title,detail):
        im=Image.new('RGB',(width,height),base)
        draw=ImageDraw.Draw(im)
        draw.rectangle((38,34,46,66),fill=accent)
        label(im,65,28,title,'#eff2f1',36)
        draw.text((width-38,50),detail,fill='#aeb8bf',anchor='rm',
                  font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',20))
        draw.line((38,97,width-38,97),rule,2)
        return im
    board=head(3000,1650,'DIVISION   /   MACHINEGUN     V2','FEED SIDE      /      TOP      /      FRONT QUARTER')
    ref=Image.new('RGB',(1680,3*1190),'#303640')
    comp=head(2460,2670,'DIVISION   /   MACHINEGUN     COMPARISON','ORTHOGRAPHIC      /      1.176 m FIELD      /      45° ELEVATION')
    for col,name in enumerate(('01     /     ORIGINAL','02     /     V2')):
        label(comp,45+col*1230,119,name,accent,27)
    for n in MARKS:
        stem='division_heavy_mk%d_v2'%n
        t=(n-1)*510+104
        label(board,40,t+20,'MK-%d'%n,accent,27)
        for view,cx in [('side',515),('top',1500),('iso',2495)]:
            paste(board,TMP/(stem+'_'+view+'.png'),cx,t+259,993,view!='top')
        if n>1:ImageDraw.Draw(board).line((38,t,2962,t),rule,2)
        r=(n-1)*1190
        ref.paste(Image.open(ROOT/('refs/xo_division_heavy_mk%d_x3.png'%n)).convert('RGB').crop((0,48,1680,655)),(0,r))
        paste(ref,TMP/(stem+'_side.png'),830,r+849,1680,True)
        label(ref,30,r+16,'MK-%d    /    ICON'%n,accent,23)
        label(ref,30,r+609,'MK-%d    /    V2'%n,accent,23)
        top=164+(n-1)*830
        ImageDraw.Draw(comp).line((38,top,2422,top),rule,2)
        for col,suffix in enumerate(('_original','')):
            mid=615+1230*col
            label(comp,mid-570,top+19,'MK-%d     /     FEED SIDE'%n,'#bfc9cf',20)
            tile=TMP/(stem+suffix+'_battle.png')
            paste(comp,TMP/(stem+suffix+'_side.png'),mid,top+215,1190,True)
            label(comp,mid-570,top+380,'45°     /     TACTICAL VIEW','#bfc9cf',20)
            paste(comp,tile,mid,top+570,1180,True)
            label(comp,mid-335,top+751,'90 px     /     1:1','#bfc9cf',18)
            # Compare the native silhouette against three common ground values.
            for dx,bg in [(-143,'#58604e'),(143,'#918c80')]:
                ImageDraw.Draw(comp).rectangle((mid+dx-67,top+730,mid+dx+67,top+794),fill=bg)
                paste(comp,tile,mid+dx,top+762,99,True)
            paste(comp,tile,mid,top+762,99,True)
    board.save(ROOT/'renders/division_heavy_v2_views.png')
    ref.save(ROOT/'renders/division_heavy_v2_vs_ref.png')
    comp.save(ROOT/'renders/division_heavy_v2_before_after.png')

if 'bpy' not in sys.modules and '--background' not in sys.argv and '-b' not in sys.argv:
    main()
    sys.exit(0)

MK=int(sys.argv[sys.argv.index('--mark')+1]) if '--mark' in sys.argv else 1
P=MARKS[MK]
NAME=ASSET='division_heavy_mk%d_v2'%MK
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
# Warm phosphate on the first two lids. Reserve cool highlights for moving parts.
COL.update(case='454340',frame='393836',steel='676966',clamp='585956',rim='74746e',
           mag='50504c',maglip='3a3b39',blued='303233',bolt='565653',cover='504e4a',
           panel='514f4b',cheek='313131',alloy='465657',alloy2='586867',door='565653',
           rail='3e4242',skid='1c1d1e',brake='4b4c4a',tube='414240',fork='252a31',
           gold='976d32',brass='ad8242',copper='a96941',leg='797974',knuckle='535450',
           saddle='373735',lidstep='5b5954',catch='656663',web='383a38')
if MK==3:
    COL.update(poly='1a1b1e',cheek='272c32',cover='272d34',panel='30353b',frame='1e2329',
               case='282d33',alloy='252b32',alloy2='363e47',door='232931',rail='2e353c',
               mag='2c3138',maglip='22262b',blued='1c2026',fork='212730',lidstep='333a42',
               catch='495159',leg='5b6065',knuckle='3e444a',saddle='20252a',web='171d25')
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
            if c=='brake' and i in (2,4,7,10,12,15):
                self.port(face)
            elif c=='alloy' and i in (0,8):
                self.inlet(face)
            else:
                self.face(face,c if isinstance(c,str) else c[i])
    def port(self,outer):
        a,b,c,d=[Vector(self.v[j]) for j in outer]
        prev=outer
        for margin,edge,depth,role in [(.04,.13,0,'brake'),(.14,.17,.002,'rim'),(.16,.18,.007,'slot')]:
            inner=[]
            for u,v in [(margin,edge),(1-margin,edge),(1-margin,1-edge),(margin,1-edge)]:
                p=a.lerp(b,u).lerp(d.lerp(c,u),v)
                p-=Vector((p.x,0,p.z-.105)).normalized()*depth
                inner.append(len(self.v))
                self.v.append(tuple(p))
            self.band(prev,inner,role if role!='brake' else ['brake']*4)
            prev=inner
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
                    z=P["slot"]+su*h*(1 if b.z>a.z else -1)
                    left=a.lerp(b,(z-a.z)/(b.z-a.z))
                    right=d.lerp(c,(z-d.z)/(c.z-d.z))
                    p=left.lerp(right,.5)
                    p.y-=sv*w
                    p.x-=math.copysign(depth,p.x)
                    ids.append(len(self.v))
                    self.v.append(tuple(p*.001))
            return ids
        lip=loop(24,7,3,0)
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
    # Stock, wrist ferrule, breech and feed channel share a continuous skin.
    rows=[]
    def shell(x,w,b,t,r,c):
        rows.append((section(x,w,b,t,r),c))
    for station in [
        (-313,20,-18,138,8,'rubber'),(-308,25,-24,144,10,'rubber'),
        (-292,25,-24,144,10,'rubber'),(-289,23,-22,141,10,'black'),
        (-286,24,-24,145,10,'poly'),(-269,24,-23,145,10,'poly'),
        (-229,23,1,143,12,'poly'),(-137,21,62,130,13,'poly'),
        (-124,21,65,129,12,'poly'),(-121,24,62,134,10,'blued'),
        (-101,24,62,134,10,'case'),(-98,26,60,134,11,'black'),
        (-92,30,54,151,9,'frame'),(-84,31,50,154,9,'case'),
        (75,31,50,154,9,'frame'),(83,22,50,154,8,'blued'),
        (172,22,50,154,8,'black'),(178,31,50,154,9,'blued'),
        (max(179,P['rear']-19),31,54,154,8,'frame'),(P['rear']-16,34,58,152,8,'case'),
        (P['rear']-8,34,58,152,8,'frame'),(P['rear']-2,34,58,152,8,'gold'),
        (P['rear'],32,60,150,9,'blued')]:
        shell(*station)
    # Inclined dividers and a machined lip around each deep pocket.
    pitch=(P['front']-P['rear'])/P['count']
    for i in range(P['count']):
        def sh(dx,w,b,t,c):
            x=P['rear']+pitch*i+dx
            pts=section(x,w,b,t,11)
            rows.append(([(u+(z-106)*.32*min(1,(x-P['rear'])/30,(P['front']-x)/24),v,z) for u,v,z in pts],c))
        sh(6,35,69,P['high'],'alloy2')
        sh(pitch-9,35,69,P['high'],'alloy')
        sh(pitch-4,31,74,P['high']-5,'rib')
        sh(pitch,31,74,P['high']-5,'black')
    front=P['front']
    if MK==1:
        shell(542,26,75,134,12,'case')
        shell(P['neck'],20,82,128,12,'blued')
    else:
        shell(front+3,36,57,164 if MK==2 else 155,9,'frame')
        shell(front+9,36,57,164 if MK==2 else 155,9,'gold')
        shell(front+15,36,57,164 if MK==2 else 155,9,'case')
        shell(P['neck'],32,62,151,9,'blued')
    if MK!=3:
        for x,r,c in barrel():
            rows.append((circle(x,r,105),c))
        h.sweep(rows,'rubber','bore')
        u=686 if MK==1 else 663
        w=7 if MK==1 else 12
        h.plate([(u-14,115),(u-11,132),(u+11,132),(u+15,115)],-12,12,'blued',2)
        h.plate([(u-w,127),(u-5,156 if MK==1 else 166),(u+5,156 if MK==1 else 166),(u+w,127)],-6,6,'case',1.8)
    else:
        h.sweep(rows,'rubber','frame')
        split(h)
    # Heel insert, raised cover, fixed rear notch and underside of the action.
    cheek=[(-274,30),(-274,105),(-267,115),(-177,104),(-161,94),(-164,86),(-258,23),(-267,23)]
    if MK==3:cheek=[(-274,19),(-274,115),(-181,104),(-181,73),(-244,24)]
    h.pair(cheek,19,26,'cheek',2.4)
    h.plate([(-75,139),(-70,155),(-54,174),(P['rear']-49,174),(P['rear']-38,168),(P['rear']-20,168),
             (P['rear']-16,157),(P['rear']-18,114),(168,114),(164,131),(85,131),
             (81,114),(65,114),(60,132),(-60,132)],-35,35,'cover',3)
    # Transverse hinge knuckles straddle the break in the cover. The centre
    # leaf is set slightly proud of a dark foot, with a sprung tab at the sight.
    hx=P['rear']-58
    h.sweep([([(hx+r*sin(t*pi/8),v,174+r*cos(t*pi/8)) for t in range(16)],role)
             for v,r,role in [(-36,6,'bolt'),(-33,9,'rim'),(-17,9,'knuckle'),(-15,7,'black'),
                              (15,7,'saddle'),(17,9,'black'),(33,9,'knuckle'),(36,6,'rim')]],'bolt','bolt')
    h.plate([(8,172),(15,179),(hx-19,179),(hx-9,173)],-24,24,'lidstep',1.8)
    h.plate([(-10,172),(-5,182),(13,182),(20,178),(20,173)],-14,14,'catch',1.65)
    h.plate([(-60,170),(-56,181),(-43,185),(-1,180),(3,171)],-19,19,'blued',2)
    h.pair([(-57,176),(-54,198),(-34,198),(-23,180),(-22,176)],6,18,'case',2)
    h.plate([(-62,56),(-52,33),(-40,31),(-35,21),(71,21),(81,32),(82,55)],-23,23,'case',3)
    h.plate([(65,26),(68,15),(80,15),(84,29),(76,39)],-12,12,'blued',1.6)
    h.plate([(79,55),(85,22),(173,22),(177,52)],-22,22,'blued',2)
    h.plate([(76,48),(82,28),(175,28),(178,53),(178,131),(76,131)],19,31,'frame',2,True)
    h.pair([(-89,105),(-81,126),(56,126),(66,119),(74,119),(74,80),(66,72),
            (35,72),(25,83),(-71,83)],29,35,'panel',2.3)
    h.pair([(-17,41),(-17,49),(7,54),(25,49),(24,42),(11,43),(4,38)],22,26,'blued',1.4)
    # The rifle's grip, guard and trigger use the identical stations and chamfers.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,20),(71,19),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],-5,5,'black',1.25)

    # The open right feed tray is recessed 9 mm. Five linked cartridges.
    h.plate([(94,23),(94,127),(151,127),(151,23)],-30,-21,'slot',1.2,True)
    for i in range(5):
        z=42+18*i
        rings=[(90,6,'brass'),(92,8,'brass'),(97,8,'brass'),(98,7,'bronze'),
               (120,7,'rib'),(137,7,'brass'),(145,5,'brass'),
               (165,1,'copper')]
        h.sweep([([(u,v-31.4,w) for u,v,w in circle(x,r,z,10)],c) for x,r,c in rings],'bronze','copper')
    # Twin folded tubes nest on a flat palm shoe. The jog in both tubes starts
    # past the entire palm plane, including the 10 mm lead beyond the hand box.
    h.plate([(173,55),(177,50),(393,50),(398,54),(398,55),(174,55)],-28,28,'skid',1.3)
    end=min(506,front-13)
    start=P['rear']+12
    h.pair([(start,88),(start+9,72),(end-33,72),(end-9,85),(end-12,89),(start+2,89)],22,37,'rail',1.6)
    h.pair([(169,77),(174,54),(181,50),(204,50),(215,62),(207,81)],25,36,'knuckle',2)
    h.plate([(173,74),(178,55),(212,55),(232,73),(214,83)],-27,27,'blued',2)
    for side in (-15,15):
        foot=(453 if MK==3 else (536 if MK==1 else 521))+(0 if side<0 else 17)
        level=34 if side<0 else 43
        rings=[(193,12,64,'frame'),(218,12,64,'knuckle'),(224,11.8,64,'rim'),
               (365,11.8,64,'leg'),(369,10,64,'frame'),(394,10,64,'steel'),
               (418,10,level,'knuckle'),(foot-18,10,level,'leg'),(foot-15,13,level,'rim'),
               (foot-7,13,level,'knuckle'),(foot-6,14,level,'black'),(foot+5,14,level,'knuckle'),
               (foot+8,11,level,'rim')]
        h.sweep([([(u,v+side,w) for u,v,w in circle(x,r,z,16)],c) for x,r,z,c in rings],None,'blued')
    # Flush shoulder screws on the feed cover, hinge and selector.
    for x,z,w,r in [(-76,105,35,6),(59,93,35,6),(-16,70,31,5),(192,65,36,10),(-44,187,18,6),(4,46,26,6)]:
        rivets(h,x,z,w,r)
    if MK==3:
        h.plate([(195,144),(445,144),(438,153),(200,153)],-13,13,'blued',1.7)
        for i in range(8):
            x=207+i*29
            h.plate([(x,151),(x-5,169),(x+12,169),(x+18,151)],-16,16,'rail',1.3)
    else:
        h.plate([(P['rear']-6,142),(P['rear']+8,P['high']+7),(front-21,P['high']+7),
                 (front+2,141)],-12,12,'blued',2)

def rivets(h,x,z,w,r):
    for s in [-1,1]:
        h.sweep([([(x+rad*math.sin(t*pi/5),s*at,z+s*rad*math.cos(t*pi/5)) for t in range(10)],c)
                 for at,rad,c in [(w-.7,r+1,'slot'),(w+.7,r+1,'slot'),(w+1.9,r-1,'rim')]],None,'bolt')

def barrel():
    if MK==1:
        return [(558,18,'case'),(565,18,'blued'),(568,14,'rim'),(707,14,'tube'),(712,16,'blued'),
                (718,16,'case'),(722,19,'frame'),(777,19,'brake'),(781,16,'rim'),(781,10,'blued'),
                (779,8,'black'),(750,8,'bore')]
    table=[(591,26,'case')]
    for x in [605,655]:
        table.extend([(x,26,'tube'),(x+2,28,'blued'),(x+10,28,'gold'),(x+12,26,'frame')])
    return table+[(696,26,'tube'),(700,32,'frame'),(705,35,'case'),(759,35,'brake'),
                  (762,36,'frame'),(773,36,'gold'),(774,35,'rim'),(781,29,'case'),
                  (781,18,'frame'),(778,15,'rim'),(768,12,'black'),(740,12,'bore')]

def split(h):
    # A recessed core is visible through the inclined cage. The muzzle itself is open.
    turned(h,[(456,16,'frame'),(738,16,'steel'),(751,14,'case'),(756,14,'rim'),
              (756,9,'frame'),(752,7,'black'),(723,7,'bore')],105,16,None,'bore')
    for s in (-1,1):
        h.plate([(x,105+s*z) for x,z in [(457,16),(457,43),(729,43),(781,36),(781,16)]],
                -26,26,'fork',3)
    for i in range(8):
        x=466+i*38
        for a,b in [(-25.5,-15),(15,25.5)]:
            h.plate([(x,84),(x+12,84),(x+23,126),(x+11,126)],a,b,'fork',1.2)

def magazine(h):
    w=P['box']
    # Recess the tin under its bands to leave continuous wraps on both ends.
    lo,hi=(80,180) if MK==2 else (78,182)
    # Sink the front wall by four mm to house a vertical web and buckle.
    hi=176
    h.plate([(lo,-114),(89,-125),(171,-125),(hi,-114),(hi,20),(171,34),(89,34),(lo,20)],-w,w,'mag',4)
    h.plate([(174,-114),(179,-110),(179,16),(174,20)],-12,12,'web',1.2)
    h.plate([(178,-55),(182,-52),(182,-28),(178,-25)],-17,17,'catch',1.15)
    h.pair([(86,-104),(93,-112),(167,-112),(174,-104),(174,4),(168,10),(92,10),(86,4)],w-2,w+2,'door',1.65)
    if MK==2:
        for z,b in [(4,7),(-79,10)]:
            h.plate([(78,z-b),(182,z-b),(182,z+b),(78,z+b)],-52,52,'gold',1.5)
        h.pair([(94,-58),(99,-63),(161,-63),(166,-58),(166,-19),(161,-14),(99,-14),(94,-19)],49,52,'maglip',1.3)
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
if '--count' in sys.argv:
    print('TOTAL',MK,sum(tri_count(o) for o in objects),flush=True)
    sys.exit(0)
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


def paint(x,y,z,kind,wear,mk,up):
    k=lambda role:kind==keys.index(role)
    rgb=palette[kind].copy()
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
        mark(mask&(d<h*.5+1.6),[108,115,119],.54)
        mark(mask&(d<h*.5+.5),[31,35,36])
        mark(mask&(d<h*.5-1),[14,17,20])
    lit=np.zeros(x.shape,bool)
    grip=k('poly')&(z<-6)&(z>-77)&(a>15)&(abs(x-z*.52+11)<17)
    mark(grip,[24,26,29])
    mark(grip&(((z+x)%8<2)|((z-x)%8<2)),[58,59,58])
    mark(k('rubber')&(x<-290)&(z%8<3),[17,19,21])
    mark(k('rail')&(a>29)&((x-z*.37)%13<4),[28,31,34])
    mark(k('skid')&(x%12<3),[19,20,22])
    for cx,cz in [(-76,105),(59,93),(-16,70),(192,65),(-44,187),(4,46)]:
        mark(k('bolt')&box(x-cx,z-cz+.4*(x-cx),6,2.1),[21,23,24])
    # Sight witness, stock inserts and receiver controls.
    for cx,cz in [(-260,39),(-260,101),((-194,93) if mk==3 else (-186,94))]:
        pin(cx,cz,5.7,k('cheek'))
    mark(k('panel')&box(x+30,z-105,4.2,21),[163,128,69])
    mark(k('case')&box(x-20,z-36,4,4),[184,81,39])
    mark(k('case')&box(x-46,z-41,20,3.8),[44,47,51])
    slot((y>30)&k('frame'),x-129,z-103,62,13)
    for cx in [93,163]:pin(cx,66,5.5,(y>30)&k('frame'))
    # Dark reveals around the pressed ribs. Use painted keeper detail where
    # the camera would see only a fraction of a triangle at tactical scale.
    lip=k('lidstep')&(z>178)
    for side in (-1,1):
        slot(lip,x-(P['rear']-58+10)*.5,y-side*13,P['rear']-113,6.5)
    tab=k('catch')&(z>180)
    mark(tab&(abs(x-5)<3),[176,134,67])
    mark(k('knuckle')&(z>170)&(abs(y)>29),[91,92,89])
    for cy in (-10,10):
        mark(k('catch')&(x>181)&box(y-cy,z+40,4,15),[29,31,32])
    mark(k('catch')&(x>181)&box(y,z+40,13,9),[47,48,47])
    mark(k('catch')&(x>181)&box(y,z+38,10,3),[154,126,78])
    mark(k('web')&(abs(y)>8.5),[92,93,87],.7)
    mark(k('leg')&(x>229)&(x<361)&(abs(z-62)<2.1),[55,56,55],.65)
    mark(k('leg')&(x>229)&(x<361)&(abs(z-66)<1.2),[154,153,146],.6)
    # Lid stamped channels; treatment on the top survives at tactical zoom.
    top=k('cover')&(z>170)
    for s in [-1,1]:
        slot(top,x-72,y-s*27,155,4)
    for cx in (-31,P['rear']-58):
        mark(k('cover')&(abs(x-cx)<1.2)&(z>151),[42,46,49],.65)
    mark(k('blued')&(z>P['high']+3)&(x>220)&(x%11<3.8),[23,26,28])
    mark(k('tube')&(x%5<2)&(mk==1),[30,32,36])
    mark(k('tube')&(x%5<1)&(mk==1),[99,103,106])
    mark(k('brass')&((abs(x-123)<1.3)|(abs(x-94)<1.1)),[213,168,90])
    mark(k('rib')&(x<135)&(abs(x-110)<7),[36,38,42])
    mark(k('bronze')&(x<100),[91,65,41])
    if mk==1:
        # Shallow pressed edge on the unvented lid. Leave the centre plain.
        u,v=np.abs(x-130),np.abs(z+51)
        lip=np.maximum(np.maximum(u-37,v-51),(u+v-81)*.707)
        mark(k('door')&(lip>-1.2)&(lip<.4),[43,46,48],.8)
        mark(k('door')&(lip>-2.4)&(lip<=-1.2),[126,129,130],.65)
    if mk!=3:
        for cx in (96,164):
            for cz in (-101,-1) if mk==1 else (-101,):
                pin(cx,cz,5.7,k('door'))
    if mk==2:
        for cx in range(104,157,13):
            slot(k('maglip')&(a>51),z+38,x-cx,30,8)
    # Stamped end ribs on the broad forward wall of the belt tin.
    wall=k('mag')&(x>175.8)&(z<-2)&(z>-108)
    for cy in (-27,27):
        slot(wall,z+56,y-cy,86,6)
    if mk==3:
        slot(k('fork')&(z>147),x-610,y,236,10)
        for cz in (-16,-36,-56):
            slot(k('door'),x-130,z-cz,56,11)
        for cx in (119,141):
            mark(k('door')&box(x-cx,z+86,19,13),[18,23,30])
            lit|=k('door')&box(x-cx,z+86,14,7)
        mark(k('cheek')&box(x+243,z-90,29,14),[19,25,32])
        mark(k('fork')&(x>763)&(abs(abs(z-105)-26)<7),[19,25,32])
        mark(k('steel')&(x>458)&(z>85),[136,136,132])
        lit|=k('cheek')&box(x+243,z-90,23,8)
        lit|=k('fork')&(x>766)&(abs(abs(z-105)-26)<4.5)&((a>25)|(x>780))
        lit|=k('bore')&(a>25)&(x<451)&(abs(z-P['slot'])<3.8)
        mark(k('panel')&box(x-14-(z-103)*.28,z-103,78,15),[15,20,26])
        for cx in (-13,5,23,41):
            lit|=k('panel')&box(x-cx-(z-103)*.28,z-103,13,8)
    # Satin steel, brighter on side planes, suppressed under overhead lighting.
    steel=~(k('poly')|k('rubber')|k('gold')|k('copper')|k('brass')|k('bore'))
    rgb[steel]*=.93
    rgb*=1-(.25*steel*np.clip(up,0,1)**3)[:,None]
    noise=np.random.default_rng(1784).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=2.3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*3.1+.75*brushed+.8*mottled+scratch*27+wear*(30+7*noise))[:,None]
    # A thin cool roll along the blued edges and abraded brass lips.
    if mk==3:
        rgb[steel]+=(wear[steel]**2*14)[:,None]
    gold=k('gold')
    if mk==2:
        # Turned rings and the box wraps have separate wear lines.
        border=np.minimum.reduce([abs(x-i) for i in (607,615,657,665,762,773,211,217,570,576)])
        wrap=np.minimum.reduce([abs(z-i) for i in (-89,-69,-3,11)])
        edge=np.where(z>30,border,wrap)
        rub=np.clip(1-edge/1.9,0,1)*(.87+.13*np.sin(x*.45+y*.6+z*.75))
        rgb[gold]+=rub[gold,None]*[59,55,37]
    mark(lit,[11,24,43])
    distance=np.minimum.reduce([abs(z-i) for i in (-86,79,90,103,117,131)])
    core=np.clip(1-distance/2.65,0,1)
    emission=lit[:,None]*([119.,188.,255.]+core[:,None]*[28.,19.,0.])
    return np.clip(rgb,6,240),emission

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
    rgb,emission=paint(-pos[:,1],pos[:,0],pos[:,2],np.array(kinds)[ids],wear,MK,np.array(normals)[ids,2])
    images=[atlas_image('_d',rgb,bins,counts,ao)]
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,images[0])
    if MK==3:
        images.append(atlas_image('_e',emission,bins,counts))
        node=mat.node_tree.nodes.new('ShaderNodeTexImage')
        node.image=images[1]
        node.location=(-560,-110)
        mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value=.94
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return images,mat,bsdf

def publish():

    sockets={'muzzle':(0,-.781,.105),'left_handler':(0,-.285,.050)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert sum(tri_count(o) for o in objects)<=6500
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    print('Palm and bounds check',NAME,flush=True)
    assert l==1.094 and coords[:,2].max()<=.200001 and .095<=w<=.105
    assert all(abs(v.co.x)<=.040001 for v in objects[0].data.vertices)
    assert all(-.182001<=v.co.y<=-.077999 for v in objects[1].data.vertices)
    # The feed-tray ramp can cross the back edge even when every vertex passes
    # the hand-box count. Test the actual skid plane, including both endpoints.
    for y in np.linspace(-.390,-.180,22):
        for x in (-.024,0,.024):
            hit,p,n,_=objects[0].ray_cast(Vector((x,y,0)),Vector((0,0,1)))
            assert hit and abs(p.z-.05)<1e-5 and n.z<-.999,(x,y,p[:])
    assert not any(abs(x)<.06 and -.38<y<-.19 and -.05<z<.047 for x,y,z in coords)
    print('66 flat palm probes passed at z=0.050',flush=True)
    images,mat,bsdf=bake()
    meta=dict(name='Division Machinegun MK-%d'%MK,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              socket_rotation_degrees=[0,0,0],sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+img.name+'.png' for img in images],material='m_'+ASSET,
              reference=dict(sheet='../../_reference/renders/vanilla_lmg_views.png',icon_px=[560,224],
                             prefab_model_scale=.66,axes='Unity +Z forward, +Y up, unscaled local sockets'))
    print(json.dumps(meta),flush=True)
    (ROOT/'models'/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
    # In the Y-up FBX the mesh and both sockets have identity local rotations.
    # A Blender reimport rotates all three by the same Y-up to Z-up conversion.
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
            view.region_3d.view_location=(0,-.234,.036)
            view.region_3d.view_rotation=Vector((1,.44,-.28)).to_track_quat('-Z','Y')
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
    data.type='ORTHO';data.ortho_scale=1.176
    def take(name,direction,height,centre):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if not name.endswith('_top') else (0,0,pi/2)
        S.render.resolution_x=1250 if DRAFT else 2016
        S.render.resolution_y=round(S.render.resolution_x*height/1600)
        S.render.filepath=str(tmp/(name.replace(ASSET,NAME,1)+'.png'))
        bpy.ops.render.render(write_still=True)

    mid=(0,-.234,.036)
    take(NAME+'_side',(-1,0,0),500,mid)
    take(NAME+'_top',(0,0,1),214,mid)
    take(NAME+'_iso',(-1,-.82,.48),770,mid)
    take(NAME+'_battle',(-.96,-.28,1),660,mid)
    if DRAFT:return
    # Append only the old weapon meshes after export, keeping camera, colour
    # management, data scale, light rig, seed and background identical.
    original=NAME.removesuffix('_v2')
    for o in objects:o.hide_render=True
    with bpy.data.libraries.load(str(ROOT/'models'/(original+'.blend')),link=False) as (src,dst):
        dst.objects=[original,original+'_mag']
    for o in dst.objects:
        S.collection.objects.link(o)
    take(NAME+'_original_side',(-1,0,0),500,mid)
    take(NAME+'_original_battle',(-.96,-.28,1),660,mid)

boards(TMP)
