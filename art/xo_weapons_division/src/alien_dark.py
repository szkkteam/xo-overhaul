"""Alien Dark | run python art/xo_weapons_division/src/alien_dark.py [--draft | --sheets | --count].
Blender 5.3 with factory settings. One process per model. The two illustrations and
aim meshes are read only. Dimensions in millimetres, elevations in (Y,Z).
Hull, ray visibility bake, chart packer & FBX settings adapted from antimatter_rifle_v2.
"""
from pathlib import Path
import math,sys,os,json,subprocess
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parents[1]
tmp=ROOT/'tmp/alien_dark'
tmp.mkdir(exist_ok=True,parents=True)
os.environ.update(TEMP=str(tmp),TMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
guns=['rifle','lmg']
draft='--draft' in sys.argv
def sheets():
    from PIL import Image,ImageDraw,ImageFont
    def title(im,x,y,s,size=21):
        ImageDraw.Draw(im).text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size),fill='#e2e7f2')
    def place(im,t,cx,cy,w):
        t=t.resize((w,round(t.height*w/t.width)),Image.Resampling.LANCZOS)
        im.paste(t,(round(cx-w/2),round(cy-t.height/2)),t)
    views=Image.new('RGB',(2460,1740),'#4c525c')
    ref=Image.new('RGB',(1780,2250),'#969ba1')
    hands=Image.new('RGB',(2280,8*456),'#535965')
    for j,g in enumerate(guns):
        name='alien_dark_'+g
        def tile(tag):
            return Image.open(tmp/(name+'_'+tag+'.png')).convert('RGBA')
        x=1230*j
        title(views,x+44,27,'ALIEN DARK   /   '+g.upper(),29)
        for tag,cx,cy,w in [('side',615,265,1180),('top',615,583,1180),('iso',615,952,1050),('battle',558,1464,927)]:
            im=tile(tag)
            box=im.getchannel('A').getbbox()
            assert min(box[0],box[1],im.width-box[2],im.height-box[3])>0,(g,tag,box)
            place(views,im,x+cx,cy,w)
        battle=tile('battle')
        crop=battle.crop(battle.getchannel('A').getbbox())
        place(views,crop,x+1115,1464,90)
        title(views,x+1086,1514,'90 PX',18)
        y=j*1125
        icon=Image.open(ROOT/'refs'/(name+'_x3.png')).convert('RGBA')
        ref.paste(icon.crop((0,icon.height//2-270,1680,icon.height//2+270)),(50,y+10))
        place(ref,tile('side'),890,y+817,round((.972 if j else .862)*3000/(1.75 if j else 1.73)))
        for dy,s in [(10,'ICON'),(536,'MESH')]:
            ImageDraw.Draw(ref).text((22,y+dy),g.upper()+'   /   '+s,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',21),fill='#24202b')
        for i,k in enumerate(['seb','wra','psy','and']):
            if '--quick' in sys.argv:continue
            yy=(j*4+i)*456
            for n,view in enumerate(['left','right','game']):
                place(hands,tile(k+'_'+view),n*760+380,yy+230,754)
            title(hands,15,yy+8,g.upper()+'   /   '+['SEBILLIAN','WRAITH','PSYON','ANDRON'][i],18)
            ImageDraw.Draw(hands).line((0,yy,2280,yy),fill='#707783')
    for im,k in [(views,'views'),(hands,'hands'),(ref,'vs_ref')]:
        if '--quick' in sys.argv and k=='hands':continue
        im.save((tmp if draft else ROOT/'renders')/('alien_dark_'+k+'.png'))
        im.thumbnail((1650,1850),Image.Resampling.LANCZOS)
        im.save(tmp/('alien_dark_'+k+'_preview.png'))

# The embedded interpreter may also be python.exe. Never recurse into the driver.
if '--' not in sys.argv and 'bpy' not in sys.modules:
    if '--sheets' not in sys.argv:
        cmd=['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe','--background','--factory-startup','-t','8','--python-exit-code','1','-P',str(Path(__file__).resolve()),'--']
        for g in guns:
            if '--only' in sys.argv and g!=sys.argv[sys.argv.index('--only')+1]:continue
            subprocess.run(cmd+[g]+sys.argv[1:],check=True)
    if '--count' not in sys.argv and '--only' not in sys.argv:sheets()
    sys.exit()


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
S.cycles.samples=2 if DRAFT else 4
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
COL=dict(poly='1e1b1f',frame='19171b',stock='171619',fore='1a171b',bone='867f70',jaw='867f70',
    cage='2d2935',lead='322f34',slot='0b0910',barrel='19161b',inner='15121d',rim='6a6487',light='6a6487',void='040406',black='09080b')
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
    shader.inputs['Roughness'].default_value=.46
    shader.inputs['Specular IOR Level'].default_value=0. if name=='void' else .105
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
                            affect='EDGES',material=next(iter(group)).link_faces[0].material_index,clamp_overlap=True,harden_normals=True)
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

G=sys.argv[sys.argv.index('--')+1]
LM=G=='lmg'
NAME='alien_dark_'+G
r,R,Z,front,seat=(62,85,104,632,34) if LM else (44,60,100,520,46)
sockets={'muzzle':(0,-front/1000,.104 if LM else .099),'left_handler':(0,-.225,.030) if LM else (0,-.235,.042)}
# The right and left cheeks meet the dorsal port on one swept seam.
# Changing the aperture does not require boolean cuts in the ball.
def eye(h):
    N=32
    angles=[i*2*pi/N for i in range(N)]
    def join(a,b,c,flip=False):
        for i in range(N):
            f=[a[i-1],a[i],b[i],b[i-1]]
            h.face(f[::-1] if flip else f,c)
    def side(q,l):
        return h.ring([(425-q*cos(t),l,Z+q*sin(t)) for t in angles])
    # Sphere with axis through the two lateral ports.
    last=None
    for j in range(1,16):
        t=-pi/2+j*pi/16
        cur=side(r*cos(t),r*sin(t))
        if last is None:
            v=h.ring([(425,-r,Z)])[0]
            for i in range(N):h.face([v,cur[i],cur[i-1]],'void')
        else:join(last,cur,'void')
        last=cur
    v=h.ring([(425,r,Z)])[0]
    for i in range(N):h.face([v,last[i-1],last[i]],'void')
    c=.69*r
    outer={}
    for s in (-1,1):
        a=h.ring([(425-R*cos(t),s*R*.795*max(0,sin(t)),Z+R*sin(t)*(.795 if sin(t)>0 else 1)) for t in angles])
        outer[s]=a
        # The three ports meet along a shared arched seam. Stay strictly on
        # the proper side of X=Z through each annulus to prevent folded lips.
        for rad,off,high,rise,key in [
                (.966*R,.355,.788,.808,'cage'),(.903*R,.53,.772,.808,'cage'),
                (.80*R,.603,.743,.788,'cage'),(c+13,.61,.702,.764,'cage'),
                (c+10,.59,.664,.745,'inner'),(c,.632,c/R,.696,'rim'),(c-1,.40,(c-1)/R,.418,'inner')]:
            def cheek(t):
                p=max(0,sin(t))
                z=rad*sin(t)+(high*R-rad)*p**3
                x=R*(off+(rise-off)*p**1.55)
                if key!='inner' or rad>c:x=max(x,z+(rise-high)*R)
                return (425-rad*cos(t),s*x,Z+z)
            b=h.ring([cheek(t) for t in angles])
            join(a,b,key,s<0);a=b
    a=outer[1][:N//2]+outer[-1][N//2:0:-1]
    for rad,off,key in [(.84*R,.81*R,'cage'),(c+13,.777*R,'cage'),(c+10,.748*R,'inner'),
                       (c,.645*R,'rim'),(c-1,.402*R,'inner')]:
        b=h.ring([(425-rad*cos(t),rad*sin(t)*.93,Z+off) for t in angles])
        join(a,b,key,True);a=b
    # Hook section: a wide root, swollen knuckle, arched back and tapering point.
    for s in (-1,1):
        for angle in ((2.4,.70,-.8,-2.30) if LM else (2.30,.52,-1.2,-2.6)):
            top=angle>0
            rows=[]
            for q,w,offset,drift,thick in [(1.025,.075,.28,.00,.075),(1.01,.17,.48,.01,.129),
                     (.90,.191,.61,.015,.142),(.735,.155,.689,.00,.121),(.566,.098,.72,-.028,.082),
                     (.423,.018,.692,-.075,.022)]:
                ring=[]
                for i in range(8):
                    t=i*pi/4
                    u=q+thick*sin(t)*.42
                    v=drift+w*cos(t)
                    ring.append((425-R*(u*cos(angle)-v*sin(angle)),s*R*(offset+thick*sin(t)),Z+R*(u*sin(angle)+v*cos(angle))))
                rows.append((ring if s<0 else ring[::-1],'jaw'))
            h.sweep(rows,'jaw','jaw')
            if top:
                # The upper knuckle branches over the dorsal rim.
                d=1 if angle<1.5 else -1
                rows=[]
                for along,off,z,w,tall in [(.69,.56,.58,.113,.1),(.62,.47,.718,.157,.109),(.51,.36,.78,.128,.09),(.403,.237,.764,.018,.016)]:
                    ring=[(425-d*R*(along+w*cos(t)),s*R*(off-w*cos(t)*.77),Z+R*(z+tall*sin(t))) for t in (i*pi/3 for i in range(6))]
                    rows.append((ring if s*d<0 else ring[::-1],'jaw'))
                h.sweep(rows,'jaw','jaw')

def plate(h,p,w,key,b=3,lo=None):
    p=[(-y,z) for y,z in p]
    if lo is None:h.plate(p,-w,w,key,b)
    else:h.pair(p,lo,w,key,b)

def bore(h):
    # A returned lip leads into a blind axial cavity, recessed 27 mm.
    z=104 if LM else 99
    rows=[]
    for depth,w,b,k in [(36,23,26,'barrel'),(9,24,26,'barrel'),(2,22,23,'lead'),(0,19,20,'lead'),
                        (1,15,16,'cage'),(6,12,13,'slot'),(28,11,12,'void')]:
        sc=1 if LM else .83
        rows.append(([(front-depth,sc*w*cos(i*pi/10),z+sc*b*sin(i*pi/10)) for i in range(20)],k))
    h.sweep(rows,None,'void')

def butt(h):
    # Continuous lower return around the trigger, palm and stock cut-outs.
    if not LM:
        plate(h,[(-139,60),(-69,80),(-27,80),(-4,76),(7,60),(4,39),(-8,23),(-23,10),(-40,11),(-34,28),(-35,42),(-43,50),(-60,51),(-82,49),(-107,40),(-114,28),(-119,13),(-116,1),(-106,-10),(-98,-19),(-45,-42),(-27,-46),(-10,-44),(9,-38),(43,-14),(71,-1),(104,10),(145,17),(236,18),(250,25),(256,46),(254,130),(266,132),(278,122),(282,109),(282,25),(275,11),(263,4),(160,3),(110,-1),(83,-9),(57,-21),(24,-53),(5,-66),(-18,-77),(-28,-83),(-35,-85),(-42,-85),(-57,-76),(-80,-67),(-118,-51),(-131,-39),(-137,-28),(-139,-10),(-139,31)],15,'bone',4)
        plate(h,[(-363,46),(-134,46),(-102,60),(-70,71),(-18,70),(-9,60),(-7,46),(-14,28),(-28,17),(13,-40),(50,-11),(23,19),(18,31),(20,47),(29,62),(42,73),(98,73),(149,68),(183,59),(201,48),(210,35),(213,17),(230,17),(245,47),(256,86),(260,135),(68,135),(52,129),(34,108),(18,102),(-79,102),(-163,72),(-361,72)],22.6,'frame',5)
        plate(h,[(-378,63),(-171,63),(-108,88),(-77,97),(23,97),(39,103),(60,126),(72,131),(146,132),(123,151),(-377,152)],16,'bone',3)
        plate(h,[(-376,108),(-179,108),(-153,114),(-111,130),(-76,134),(14,134),(25,137),(31,146),(31,158),(25,165),(-369,165)],23,'poly',5)
        plate(h,[(78,147),(96,166),(104,170),(123,170),(142,155),(199,134),(140,131)],13,'frame',3)
        plate(h,[(72,-2),(117,6),(144,29),(210,33),(216,14),(194,-3),(171,-13),(126,-14),(89,-23),(77,-19)],12,'stock',3)
        plate(h,[(-502,107),(-500,149),(-496,160),(-486,165),(-464,165),(-466,109)],23,'poly',4)
        plate(h,[(-498,85),(-465,85),(-451,49),(-458,9),(-476,-3),(-488,0),(-497,12)],22,'frame',4)
        plate(h,[(-498,77),(-458,77),(-456,123),(-498,124)],15,'bone',2)
        plate(h,[(-66,54),(-48,47),(-41,35),(-39,17),(-46,17),(-51,33),(-62,39)],7,'lead',2)
    else:
        plate(h,[(-139,58),(-104,76),(-60,73),(-39,66),(-26,49),(-25,29),(-34,10),(-44,1),(-57,0),(-52,21),(-54,36),(-63,46),(-88,48),(-107,43),(-113,31),(-119,13),(-116,-6),(-106,-19),(-66,-46),(-47,-53),(-24,-50),(1,-39),(30,-18),(71,1),(107,8),(204,10),(235,17),(251,33),(254,134),(267,129),(274,113),(274,19),(268,3),(255,-9),(240,-14),(156,-14),(106,-20),(66,-28),(29,-47),(-5,-75),(-43,-86),(-59,-95),(-72,-95),(-81,-93),(-95,-80),(-121,-61),(-133,-48),(-138,-29),(-139,-3)],17,'bone',4)
        plate(h,[(-369,38),(-207,38),(-177,42),(-137,64),(-112,70),(-55,70),(-39,62),(-31,49),(-31,27),(-43,8),(-6,-53),(32,-24),(7,3),(2,23),(6,46),(18,62),(37,72),(68,72),(88,66),(116,83),(135,85),(142,75),(143,49),(137,35),(106,29),(85,6),(206,4),(245,14),(264,39),(260,132),(225,138),(109,131),(70,111),(-161,111),(-206,77),(-373,77)],22,'frame',4)
        plate(h,[(87,67),(116,88),(139,91),(149,85),(154,68),(154,38),(161,25),(174,22),(223,22),(239,30),(250,46),(254,103),(130,103),(92,83)],23.7,'bone',3)
        plate(h,[(74,-18),(103,-31),(151,-25),(232,-24),(255,-20),(271,-8),(280,13),(280,113),(271,128),(264,126),(262,20),(243,0),(118,-4)],14,'stock',4)
        plate(h,[(-368,72),(-216,72),(-173,103),(-92,119),(88,119),(133,135),(251,135),(86,165),(-99,166),(-187,134),(-365,133)],20,'poly',4)
        plate(h,[(-365,131),(-171,130),(-102,163),(-152,189),(-181,195),(-355,195)],28.5,'poly',5)
        plate(h,[(-372,34),(-135,34),(-129,45),(-118,71),(-105,75),(-101,106),(-165,106),(-201,78),(-365,79)],33.8,'fore',4)
        plate(h,[(-623,131),(-625,177),(-617,189),(-610,193),(-493,193),(-485,131)],28.5,'poly',5)
        plate(h,[(-625,80),(-492,80),(-485,36),(-515,29),(-548,11),(-607,15),(-622,27)],33,'frame',4)
        plate(h,[(-609,81),(-475,81),(-484,133),(-610,133)],24,'inner',3)
        plate(h,[(-78,50),(-60,45),(-49,31),(-47,15),(-55,14),(-60,28),(-72,39)],8,'lead',2)
        plate(h,[(-411,45),(-340,45),(-346,26),(-357,9),(-384,-44),(-398,-58),(-424,-44),(-398,9),(-396,24)],15,'bone',4)
        # Studs sit in a recessed bone channel on the dorsal shell.
        for start,end in [(-596,-512),(-343,-197)]:
            plate(h,[(start,153),(start+6,146),(end-5,146),(end,155),(end,173),(start+5,173)],30,'bone',2,25)
        for y in [-569,-529,-320,-270,-220]:
            for s in [-1,1]:
                h.sweep([([( -y+rad*cos(i*pi/5),s*depth,165-s*rad*sin(i*pi/5)) for i in range(10)],key)
                         for depth,rad,key in [(27,13,'slot'),(32,12,'slot'),(34,9,'lead'),(33,6,'black')]],None,'black')
    if LM:
        plate(h,[(-194,89),(-144,118),(81,121),(130,135),(250,136),(250,110),(128,109),(85,94)],17,'bone',3)
        plate(h,[(-363,135),(-361,162),(-355,186),(-349,190),(-310,190),(-312,136)],24,'frame',3)
        plate(h,[(-537,135),(-530,187),(-489,188),(-488,172),(-490,146)],25,'frame',3)
    else:
        plate(h,[(-496,14),(-482,5),(-411,5),(-397,9),(-372,30),(-355,42),(-346,46),(-342,53),(-346,73),(-491,78)],19,'frame',5)
        plate(h,[(-494,116),(-490,160),(-465,161),(-461,154),(-467,128)],16,'frame',3)
        plate(h,[(-383,136),(-379,152),(-373,161),(-350,160),(-350,118)],17,'frame',3)
        plate(h,[(104,9),(241,7),(256,32),(269,109),(264,132),(240,129),(197,39),(177,26),(117,25)],10,'bone',4)
    # The narrow guide is let into a softly rounded black recess.
    if LM:
        runs=[(-589,-483,104,104,31),(-365,-198,104,104,32)]
    else:
        runs=[(-495,-461,99,99,20),(-378,-173,95,95,21),(-177,-111,95,122,21.3)]
    for start,end,z0,z1,w in runs:
        def strip(hh,d,dep,col,b):
            plate(h,[(start+d,z0-hh),(end-d,z1-hh),(end-d+min(4,d),z1),(end-d,z1+hh),(start+d,z0+hh),(start,z0)],dep,col,b,dep-6)
        strip(14,4,w-1,'slot',2)
        strip(2.2,2,w,'light',.6)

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
        # Clamps can hide the entire seven-point probe set while leaving
        # most of a long beam exposed. Sweep each edge and its inner parallel
        # before discarding a candidate. Only covered faces pay this cost.
        for e in f.edges:
            length=e.calc_length()
            steps=math.ceil(length/.008)
            for i in range(1,steps):
                p=e.verts[0].co.lerp(e.verts[1].co,i/steps)
                for t in (.006,.42):
                    q=p.lerp(center,t)+n*.000002
                    if tree.ray_cast(q,n)[0] is None:return False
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
            scale=.86
            if role in ('rim','light','window','slit','crown','roof'):scale=2.15
            elif role in ('dorsal','cage','sight') and n[2]>.85:scale=1.18
            elif role in ('plate','mag','jaw','paw','shield','flange','lug','dorsal','seal','ceramic','cage') and lateral:scale=1.48
            elif role in ('frame','stock','sight','fore','well','poly') and lateral:scale=1.23
            elif role in ('void','black','rubber') or areas[group].sum()<.00009:scale=.72
            local*=scale
            charts.append((np.array(group)+start,local,local.max((0,1))))
        for seed in np.argsort(-areas,kind='stable'):
            if seed in seen:continue
            group=[seed];seen.add(seed)
            for i in group:
                for j in adjacent[i]:
                    if j not in seen and (keys[me.polygons[j].material_index]=='void')==(keys[me.polygons[seed].material_index]=='void') and normals[j]@normals[seed]>.595 and normals[j]@normals[i]>.47:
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
    # Finite-radius, cosine-weighted hemispherical visibility, including the chamber and cell.
    tree=BVHTree.FromPolygons([Vector(v) for v in geo.reshape(-1,3)],np.arange(len(geo)*3).reshape(-1,3).tolist(),all_triangles=True)
    y,x,ids,bc=raster(uv,1024)
    points=(geo[ids]*bc[:,:,None]).sum(1)
    ns=normals[ids]
    base=np.cross(ns,np.where((abs(ns[:,2])>.94)[:,None],[1.,0,0],[0.,0,1.]))
    base/=np.linalg.norm(base,axis=1)[:,None]
    other=np.cross(ns,base)
    count=7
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



def paint(x,y,z,kind,wear,up,rng):
    rgb=palette[kind].copy()
    def k(key):return kind==keys.index(key)
    bone=k('bone')|k('jaw')
    lit=k('light')|k('rim')
    # World-space gradients and shallow paired pores grown into the chitin.
    a=abs(y)
    rgb+=np.where(bone,3,2)[:,None]*np.sin(.023*z+.008*x)[:,None]
    pores=[(-185,119),(-60,125),(176,99),(227,41)] if LM else [(-177,131),(-273,139),(185,103),(-484,140),(-123,-23)]
    for u,v in pores:
        for du,dv in [(0,0),(6,6)]:
            q=np.hypot(x+u+du,z-v-dv)
            mask=(a>12)&(q<4.4)
            rgb[mask]*=(.21+1.6*np.exp(-((q[mask]-3.4)/.8)**2))[:,None]

    grain=rng.normal(0,1.35,len(x))
    patina=np.sin(.15*x+.38*z)*np.cos(.19*y+.27*z)+np.sin(.062*x-.13*z)
    # Short, sparse directional abrasion. Vary orientation and length
    # along the ceramic spine so each panel wears independently.
    pat=np.sin(.16*x+.22*y+.34*z)+np.sin(.83*x-.41*y-.37*z)+.27*grain
    scratch=((np.sin(z*1.52+x*.51+y*.62)>.928)&(pat>.88)) | (
              (np.sin(x*1.72-.93*y+.37*z)>.95)&(pat<-1.42))
    broken=(np.sin(.31*x-.47*y+.18*z)+np.sin(.46*z+.37*y+.125*x)
            +.55*np.cos(.24*x-.87*z)+.78*np.sin(.91*x+.53*z-.77*y)+.36*grain)
    chip=bone&(wear>.23)&(broken>1.36)
    rgb+=(grain+patina*np.where(bone,2.7,1.1)-scratch*np.where(bone,32,5))[:,None]
    rgb[chip]*=.32
    catch=wear*(broken<.17)*(1+np.clip(broken,-1,0)*.62)
    rgb+=np.where(bone,catch*13,catch*(16+28*rng.random(len(x))))[:,None]
    rgb[~bone]=np.minimum(rgb[~bone],115)
    rgb*=1-(.25*np.clip(up,0,1)**2)[:,None]
    # Shallow moulded oblongs, dark bands on the grip, and the inset return
    # along the inner guard. Distance fields keep details continuous across charts.
    def hollow(d,mask):
        rgb[mask]*=(1-.60*np.clip(1-d[mask]/1.8,0,1)+.57*np.exp(-((d[mask]-1.2)/1.1)**2))[:,None]
    for yc,zc,hw,hh in ([(46,130,16,10),(-46,116,18,5)] if LM else [(-235,137,19,10),(-27,120,14,9),(225,107,16,11),(-474,37,11,9)]):
        d=np.hypot(np.maximum(abs(x+yc)-hw,0),z-zc)-hh
        hollow(d,(a>11)&(abs(up)<.5)&~k('jaw'))
    # Split the blank dorsal surface with a tapering, paired inset.
    u=(x-244)/96 if LM else (x-196)/155
    ridge=np.maximum((abs(u)-.95)*65,abs(a-10+4*u*u)-1.75)
    hollow(ridge,k('poly')&(up>.85)&(z>(181 if LM else 159)))
    if LM:
        stripe=((z-x*.48)%14)<4.4
        rgb[k('bone')&(x>350)&(z<2)&stripe]*=.29
        rgb[k('frame')&(x<35)&(x>-27)&(z<13)&(((z-.67*x)%15)<4)]*=2.6
    v=np.interp(-x,[-140,-131,-115,-80,-48,-28,-5,18,57,90,145,250],
        [-15,-31,-42,-57,-68,-71,-61,-48,-24,-14,-9,-8] if LM else [-18,-29,-38,-53,-64,-68,-55,-42,-18,-9,4,8])
    rgb[k('bone')&(x<140)&(z<v)&(z<9)]*=.34
    # Restrained reflected violet at the lip, matte black centre.
    q=np.minimum(np.hypot(x-425,z-Z),np.hypot(x-425,a))
    rgb+=(k('cage')*np.exp(-abs(q-.69*r-10)/6))[:,None]*[24,20,38]
    rgb[k('void')]=[4,4,6]
    rgb[lit]=[106,100,135]
    return np.clip(rgb,0,180),lit.astype(int)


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
    rgb=np.empty((len(ids),3));lit=np.empty(len(ids),float)
    rng=np.random.default_rng(1784)
    for begin in range(0,len(ids),131072):
        j=slice(begin,begin+131072)
        rgb[j],lit[j]=paint(-pos[j,1],pos[j,0],pos[j,2],np.array(kinds)[ids[j]],wear[j],np.asarray(normals)[ids[j],2],rng)
    ao.flat[np.unique(bins[lit>0])]=1.
    ao.flat[np.unique(bins[np.array(kinds)[ids]==keys.index('void')])]=1.
    img=atlas_image('_d',rgb,bins,counts,ao)
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,img)
    # Keep specular off the black core inside the shared material.
    tone=mat.node_tree.nodes.new('ShaderNodeMapRange')
    tone.inputs['From Min'].default_value=.002
    tone.inputs['From Max'].default_value=.013
    tone.inputs['To Max'].default_value=.13
    mat.node_tree.links.new(bsdf.inputs[0].links[0].from_socket,tone.inputs[0])
    mat.node_tree.links.new(tone.outputs[0],bsdf.inputs['Specular IOR Level'])
    assert lit.any()
    if lit.any():
        emission=atlas_image('_e',np.array([[0,0,0],[178,171,216],[215,210,240]],float)[lit.astype(int)],bins,counts)
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image=emission
        tex.location=(-560,-110)
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value=.82
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return img

def publish():
    img=bake()
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 0 < sum(tri_count(o) for o in objects) <= (6000 if LM else 5000)
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    meta=dict(name=NAME,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in ['_d','_e']],
              material='m_'+NAME,reference='../refs/'+NAME+'_x3.png')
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
    for tex in objects[0].data.materials[0].node_tree.nodes:
        if tex.type=='TEX_IMAGE':
            tex.image.filepath='//../textures/'+tex.image.name+'.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=False,compress=True)


def boards():
    for pos,power,size,col in [((.9,-.55,1.3),39,1.05,(1,.96,.89)),((1.2,.7,.2),17,1.1,(.86,.91,1)),((-.6,.2,.9),36,.85,(.86,.91,1))]:
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power;data.shape='DISK';data.size=size;data.color=col
        light=bpy.data.objects.new('Light',data)
        S.collection.objects.link(light)
        light.location=pos
        light.rotation_euler=(Vector((0,-.2,.05))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Ortho')
    cam=bpy.data.objects.new('Camera',data)
    S.collection.objects.link(cam); S.camera=cam
    data.type='ORTHO'
    def take(name,direction,height,centre,span,width):
        d=Vector(direction).normalized()
        cam.location=Vector(centre)+d*2
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler() if name!='top' else (0,0,pi/2)
        data.ortho_scale=span
        S.render.resolution_x=width
        S.render.resolution_y=round(width*height/span)
        S.render.filepath=str(tmp/(NAME+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    mid=(0,-.176 if LM else -.119,.05 if LM else .0425)
    span=.972 if LM else .862
    width=920 if draft else 1576
    battle=(1,.64,math.hypot(1,.64)*math.tan(math.radians(48)))
    take('side',(1,0,0),.36,mid,span,width)
    take('top',(0,0,1),.23,mid,span,width)
    take('iso',(1,-.77,.57),.48,mid,span*.94,width)
    take('battle',battle,.67,mid,span*1.04,width)
    if '--quick' in sys.argv:return
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.obj_import(filepath=str(ROOT.parent/'_reference/hands'/('alien_'+G+'_aim.obj')),forward_axis='Y',up_axis='Z')
    guides={o.name:o for o in bpy.context.selected_objects}
    assert sorted(guides)==['and','psy','seb','wra']
    S.cycles.samples=2
    for o in guides.values():o.hide_render=True
    for k,color in zip(['seb','wra','psy','and'],['88915e','599f99','b87663','537ca6']):
        o=guides[k];o.hide_render=False
        m,sh=material(k)
        sh.inputs[0].default_value=(*linear(list(bytes.fromhex(color))),1)
        o.data.materials.clear();o.data.materials.append(m)
        guide=BVHTree.FromPolygons([v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons])
        for key,tree in zones.items():
            overlap=tree.overlap(guide)
            print('FIT',G,k,key,'intersections',len(overlap),flush=True)
            assert not overlap,(k,key,len(overlap))
        for tag,d in [('left',(1,0,0)),('right',(-1,0,0)),('game',battle)]:
            take(k+'_'+tag,d,.68,(0,-.12,.06),1.15,500 if draft else 768)
        o.hide_render=True

h=Hull()
butt(h);bore(h);eye(h)
obj=h.build(NAME)
objects=[obj]
strip_buried(obj)
# Test the whole support slab including triangles crossing both ends.
def check_seat(obj):
    pts=np.array([v.co[:] for v in obj.data.vertices])*1000
    limits=[(-330 if LM else -340,-140,34 if LM else 24,seat),(-100,300,24,-150)]
    for low,high,hw,floor in limits:
        for poly in obj.data.polygons:
            tri=pts[list(poly.vertices)]
            if tri[:,1].max()<low or tri[:,1].min()>high:continue
            cut=list(tri)
            for y,sgn in [(low,1),(high,-1)]:
                clipped=[]
                for a,b in zip(cut,cut[1:]+cut[:1]):
                    if (a[1]-y)*sgn>=0:clipped.append(a)
                    if (a[1]-y)*(b[1]-y)<0:clipped.append(a+(b-a)*((y-a[1])/(b[1]-a[1])))
                cut=clipped
            for x,y,z in cut:
                assert abs(x)<=hw+.01 and z>=floor-.01,(low,high,x,y,z)
    # Test edge roll-off as well as protrusions, all the way to -140 mm.
    tree=BVHTree.FromPolygons([v.co for v in obj.data.vertices],[face.vertices[:] for face in obj.data.polygons],all_triangles=True)
    for x in (-10,0,10):
        for y in range(140,331 if LM else 341):
            hit=tree.ray_cast(Vector((x*.001,-y*.001,0)),Vector((0,0,1)))[0]
            assert hit is not None and abs(hit.z*1000-seat)<.01,(x,y,hit)
    print('Bounds mm',pts.min(0),pts.max(0),flush=True)
check_seat(obj)
zones={key:BVHTree.FromPolygons([v.co for v in obj.data.vertices],[p.vertices[:] for p in obj.data.polygons if keys[p.material_index]==key],all_triangles=True) for key in ['void','jaw','rim']}
print('TOTAL',G,tri_count(obj),flush=True)
if '--count' not in sys.argv:
    if draft:
        for key in ['light','rim']:
            bsdf=paints[keys.index(key)].node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Emission Color'].default_value=(*linear([178,171,216]),1)
            bsdf.inputs['Emission Strength'].default_value=.82
    else:
        uv=unwrap()
        publish()
    boards()
    if not draft:
        # Validate a clean FBX round trip, including the actual socket nodes.
        expected=tri_count(obj)
        for o in list(S.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.ops.import_scene.fbx(filepath=str(ROOT/'models'/(NAME+'.fbx')),use_custom_normals=True,bake_space_transform=True)
        assert sorted(o.name for o in S.objects)==sorted([NAME,*sockets])
        imported=S.objects[NAME]
        assert len(imported.data.materials)==1 and tri_count(imported)==expected
        assert imported.data.has_custom_normals and len(imported.data.uv_layers)==1
        for key,point in sockets.items():
            assert (S.objects[key].matrix_world.translation-Vector(point)).length<.00001
        print('Round trip OK',NAME,expected,flush=True)
