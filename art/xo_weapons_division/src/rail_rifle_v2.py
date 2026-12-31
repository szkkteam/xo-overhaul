"""Rail Rifle v2 | run with system Python from repo root to rebuild all assets.
python art/xo_weapons_division/src/rail_rifle_v2.py [--mark 1] [--skip-grip]
--draft renders geometry only. --sheets recomposes the three existing sets.
Blender 5.3 also accepts this script directly after -P, with options after --.
Hull, joint atlas and ray baking adapted from Division Rifle / MAG v2.
"""
from pathlib import Path
import math, sys, json, os, subprocess, shutil
from math import sin, cos, pi
ROOT=Path(__file__).resolve().parents[1]
tmp=ROOT/'tmp/rail_rifle/rail_rifle_v2'
tmp.mkdir(exist_ok=True,parents=True)
os.environ.update(TEMP=str(tmp),TMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
MARKS={
    1:dict(origin=380,front=665,clamps=(128,226),fins=0,armour=False),
    2:dict(origin=392,front=716,clamps=(78,152,226),fins=11,armour=False),
    3:dict(origin=403,front=758,clamps=(40,102,164,226),fins=14,armour=True)
}
marks=[int(sys.argv[sys.argv.index('--mark')+1])] if '--mark' in sys.argv else list(MARKS)

def sheets():
    from PIL import Image,ImageDraw,ImageFont
    def label(im,x,y,s,size=22,col='#d7dbde'):
        ImageDraw.Draw(im).text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size),fill=col)
    def place(im,t,cx,cy,w):
        t=t.resize((w,round(t.height*w/t.width)),Image.Resampling.LANCZOS)
        im.paste(t,(round(cx-w/2),round(cy-t.height/2)),t)
    views=Image.new('RGB',(2750,1434),'#4c525c')
    ref=Image.new('RGB',(1840,3240),'#303640')
    compare=Image.new('RGB',(2220,804*len(marks)),'#404752')
    pen=ImageDraw.Draw(compare)
    for i,n in enumerate(marks):
        def tile(tag):
            if '--draft' in sys.argv:tag='draft_'+tag
            return Image.open(tmp/f'rail_rifle_mk{n}_v2_{tag}.png').convert('RGBA')
        # Paired renders use identical lights, view direction, centre and span.
        if '--draft' not in sys.argv:
            y=i*804
            for col,prefix in enumerate(('before_','')):
                cx=555+1110*col
                side,battle=tile(prefix+'side'),tile(prefix+'battle')
                for t in (side,battle):
                    l,b,r,h=t.getchannel('A').getbbox()
                    assert min(l,b,t.width-r,t.height-h)>1, (n,prefix,t.size,(l,b,r,h))
                label(compare,cx-514,y+22,f'MK-{n}    /    '+('V1    BEFORE' if not col else 'V2    AFTER'),23)
                place(compare,side,cx,y+232,1040)
                place(compare,battle,cx,y+606,1040)
                # Full-size raster thumbnail, using the visible silhouette.
                box=battle.getchannel('A').getbbox()
                small=battle.crop(box)
                label(compare,cx-506,y+753,'50 DEG    /    90 PX',17,'#c1c9d1')
                place(compare,small,cx-278,y+761,90)
                stem=f'rail_rifle_mk{n}'+('_v2' if col else '')
                tris=sum(json.loads((ROOT/'models'/(stem+'.json')).read_text())['triangles'].values())
                label(compare,cx+387,y+24,f'{tris:,} TRIS',18,'#c1c9d1')
            pen.line((1110,y+20,1110,y+782),fill='#646d78')
            if i:pen.line((25,y,2195,y),fill='#747e88')
        y=i*478
        label(views,28,y+15,'RAIL RIFLE    /    MK-%d    /    V2'%n)
        for tag,cx,cy,w in [('side',528,254,1032),('top',1433,240,782),('iso',2278,239,925)]:
            place(views,tile(tag),cx,y+cy,w)
        if i:ImageDraw.Draw(views).line((20,y,2730,y),fill='#676d74')
        y=i*1080
        # Same metric scale, align the rail tips and axes. The finished icons
        # are auto-centred, so register on the first white core pixel.
        icon=Image.open(ROOT/f'refs/xo_rail_rifle_mk{n}_x3.png').convert('RGBA')
        box=icon.convert('L').point(lambda p:255 if p>223 else 0).getbbox()
        tip=box[0]
        rows=[j for j in range(icon.height) if icon.getpixel((tip+40,j))[0]>225]
        axis=(min(rows)+max(rows))/2
        ref.paste(icon.crop((0,72,icon.width,600)),(80,y+round(312-axis)))
        label(ref,25,y+15,'MK-%d    /    ICON'%n,20)
        label(ref,25,y+495,'MK-%d    /    V2 MESH'%n,20)
        width=round(1100*3/1.9)
        mid=80+tip+(MARKS[n]['front']+288)*1.5/1.9
        place(ref,tile('side'),mid,y+701+(120-60)*3/1.9,width)
        if i:ImageDraw.Draw(ref).line((20,y,1820,y),fill='#676d74')
    dest=ROOT/'renders' if len(marks)==3 and '--draft' not in sys.argv else tmp
    if '--draft' not in sys.argv:compare.save(dest/'rail_rifle_v2_before_after.png')
    views.crop((0,0,2750,478*len(marks))).save(dest/'rail_rifle_v2_views.png')
    ref.crop((0,0,1840,1080*len(marks))).save(dest/'rail_rifle_v2_vs_ref.png')

def main():
    blender='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
    base=[blender,'--background','--factory-startup','--python-exit-code','1','--python']
    if '--sheets' not in sys.argv:
        for i in marks:
            stem=f'rail_rifle_mk{i}_v2'
            compare=not set(sys.argv).intersection(['--count','--draft','--grip-only','--no-sheets'])
            if compare or '--baseline' in sys.argv:
                args=['--baseline']+(['--battle-only'] if '--battle-only' in sys.argv else [])
                subprocess.run(base+[__file__,'--','--mark',str(i)]+args,check=True)
                if '--baseline' in sys.argv:continue
            if '--battle-only' in sys.argv:
                subprocess.run(base+[__file__,'--','--mark',str(i),'--battle-only'],check=True)
                continue
            if '--grip-only' not in sys.argv:
                subprocess.run(base+[__file__,'--','--mark',str(i)]+[v for v in sys.argv if v in ('--draft','--count')],check=True)
            if set(sys.argv).intersection(['--skip-grip','--draft','--count']):continue
            out=tmp/(stem+'_grip.png')
            grip=subprocess.run(base+[str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(stem+'.fbx')),
                '--tex',str(ROOT/'textures'/(stem+'_d.png')),'--out',str(out)],stdout=subprocess.PIPE,text=True,errors='replace')
            print(grip.stdout,flush=True)
            if grip.returncode or 'vertices inside = 0 (want 0)' not in grip.stdout:raise RuntimeError(stem+' grip test')
            shutil.copyfile(out,ROOT/'renders'/out.name)
    if not set(sys.argv).intersection(['--count','--grip-only','--no-sheets','--baseline']):sheets()

if 'bpy' not in sys.modules and not Path(sys.executable).stem.lower().startswith('blender'):
    main()
    sys.exit(0)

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
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.31,.33,.36,1)
COL=dict(poly='242529',rubber='191b1e',blued='393c40',black='111316',frame='44474b',
    plate='999da1',steel='a5a9ae',rim='73777d',beam='383b40',slot='15171b',
    pad='25262a',stock='292c30',butt='474b51',mag='494c50',foot='989ca0',
    fore='282a2d',rail='96928c',jaw='a1a5aa',comb='929599',sight='414447',glass='202123',
    window='191a1c',cap='81868d',base='303338',strip='888c91',pin='54575b',well='373a3f')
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

def circle(x,r,z,n=16):
    return [(x,r*cos(t*2*pi/n),z+r*sin(t*2*pi/n)) for t in range(n)]
def turned(h,table,z,n=16,first=None,last=None):
    h.sweep([(circle(x,r,z,n),c) for x,r,c in table],first,last)

# F : forward distance in mm. Keep the receiver's icon coordinates,
# register the beam noses to the measured socket, and fit stock to 286 mm.
def F(u):return (spec['origin']-u)*1.9
def Z(v):return 120+(91-v)*1.9
def profile(p):return [(F(u),Z(v)) for u,v in p]
def box(l,t,r,b,c=0):
    if not c:return [(l,t),(r,t),(r,b),(l,b)]
    return [(l+c,t),(r-c,t),(r,t+c),(r,b-c),(r-c,b),(l+c,b),(l,b-c),(l,t+c)]
def slab(h,p,w,k,b=1.6):h.plate(profile(p),-w,w,k,b)
def pair(h,p,a,b,k,r=1.1):h.pair(profile(p),a,b,k,r)
def spindle(h,x,z,w,r):
    # Flush captive screw with annular seat, open against its parent.
    for sign in (-1,1):
        def loop(y,rad):
            return [(x+rad*cos(t),sign*(w+y),z-sign*rad*sin(t)) for t in (i*2*pi/12 for i in range(12))]
        if mk>1 and (w==31.5 or w==20 or w==29.7 or (w==32.4 and mk==3)):
            h.sweep([(loop(-.45,r),'black'),(loop(.8,r*.81),'rim'),(loop(.8,r*.57),'pin')],None,'slot')
            continue
        h.sweep([(loop(-.5,r),'black'),(loop(.65,r),'black'),(loop(1.35,r*.77),'rim'),
                 (loop(1.35,r*.56),'pin'),(loop(.75,r*.46),'black')],None,'slot')

def stock_u(u):
    return F(430)-(u-430)*(286+F(430))/112
def stock(h):
    B=stock_u
    def buttplate(p,w,k,b):h.plate([(B(u),Z(v)) for u,v in p],-w,w,k,b)
    buttplate([(424,75),(438,82),(531,82),(531,136),(502,136),(448,108),(424,106)],21,'stock',4)
    h.pair([(B(u),Z(v)) for u,v in [(456,90),(522,90),(522,128),(504,128),(460,102)]],20,23,'butt',1.45)
    buttplate([(529,68),(539,71),(542,78),(542,134),(536,140),(529,140)],25,'pad',2.8)
    # The recoil piston is a continuous turned part, no coincident end caps.
    turned(h,[(B(u),r,k) for u,r,k in [(531,9,'steel'),(528,10,'rim'),(526,10,'steel'),
       (524,9,'steel'),(491,9,'steel'),(490,11,'black'),(489,13,'rim'),(487,14,'blued'),
       (446,14,'blued'),(445,12,'slot'),(443,12,'slot'),(442,14,'blued'),
       (437,14,'blued'),(435,12,'rim'),(434,9,'black'),(430,9,'steel')]],Z(77))
    for j in range(11):
        z=Z(79+j*5.2)
        h.plate([(-280,z+2.55),(-288,z+2.55),(-288,z-2.55),(-280,z-2.55)],-21,21,'rubber',.85)
    if mk==3: h.pair([(B(u),Z(v)) for u,v in box(448,97,481,103,1)],19.5,24.5,'window',.85)

def receiver(h):
    # Forked shell: beam roots run under both lips, and the light terminates
    # inside a stepped dark throat between the two cheek plates.
    slab(h,[(272,65),(284,56),(400,56),(428,70),(434,80),(434,115),
        (422,124),(280,124),(272,116),(272,99.5),(352,99.5),(357,91),(352,82.5),(272,82.5)],28,'frame',3.3)
    slab(h,[(271,82),(353,82),(359,91),(353,100),(271,100)],24,'slot',1.5)
    pair(h,[(280,79.5),(280,72.3),(286,69),(392,69),(418,84.6),(418,96.8),
        (396,113.1),(335,113.1),(322,106.3),(280,106.3),(280,102.5),
        (354.5,102.5),(361,91),(354.5,79.5)],27,31.5,'plate',1.95)
    pair(h,[(286,59),(396,59),(408,66),(282,66)],26.8,29.3,'rim',1)
    pair(h,[(424,85),(431,86),(431,109),(424,109)],26.5,29.6,'rim',1)
    q=369.2
    pair(h,box(q-5,76.4,q+mk*9.5+5,103.6,3),30.7,33.6,'window',1.45)
    for u,v in [(287,74.4),(388,73.7),(411,90.7),(392,108.4)]:
        spindle(h,F(u),Z(v),31.5,3.8)
    # Receiver crown and sight line.
    # Buried underside, sloping inner walls and a recessed centre track.
    section=[(-15,184),(15,184),(15,188),(13,190.5),(9,190.5),
             (7,188),(-7,188),(-9,190.5),(-13,190.5),(-15,188)]
    h.sweep([([(F(u),y,z) for y,z in section],'base') for u in (397,289)],'base','base')
    if mk==1:
        slab(h,[(292,57),(298,44),(305,44),(305,57)],8,'steel',1.6)
        pair(h,[(376,57),(376,45),(387,45),(393,57)],5,13,'steel',1.35)
        slab(h,box(376,51,391,57),10,'blued',1.4)
    else:
        slab(h,box(314,51,378,58),17,'base',1.5)
        slab(h,[(300,36),(306,32),(376,32),(392,41),(392,52),(300,52)],20,'sight',2.4)
        slab(h,[(297,34),(304,32),(304,53),(297,51)],21.5,'steel',1.45)
        for u in (313,383):spindle(h,F(u),Z(47.5),20,3.1)
    # The finger bow and grip root sit below the taller rail breech.
    h.plate([(-37,64),(-28,39),(-19,22),(-10,16),(55,16),(72,9),(87,16),
             (94,39),(158,47),(173,61)],-19,19,'well',3.2)
    h.plate([(84,62),(87,45),(170,45),(178,62)],-22,22,'blued',2.2)

    h.pair([(-24,52),(-18,32),(-7,26),(49,26),(64,35),(66,52)],18,21,'base',1.8)
    h.pair([(73,52),(74,31),(82,26),(86,51)],17,20.8,'rim',1)
    if mk==1:
        spindle(h,2,39,21,5)
        h.pair([(F(380),Z(48)),(F(387),Z(48)),(F(389),Z(52)),(F(380),Z(52))],12,14,'blued',.85)

def hand(h):
    # Raked grip, flared toe, open trigger bow and swept trigger.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,20),(71,19),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],-5,5,'black',1.25)

    h.plate([(451,69),(442,57),(418,50),(175,50),(172,58),(172,70)],-27.5,27.5,'fore',1.25)

def magazine(h):
    def shell(p,a,b,k,r):
        h.pair([(x-.12*z,z) for x,z in p],a,b,k,r)
    h.plate([(161,59),(90,59),(101,-44),(173,-44)],-15,15,'mag',2.7)
    shell([(157,40),(112,40),(112,-35),(157,-35)],14.5,16.9,'window',1.5)
    shell([(106,43),(97,43),(97,-37),(106,-39)],14.2,17,'rim',1.15)
    h.plate([(175,-38),(98,-38),(103,-51),(177,-51)],-18,18,'foot',1.8)

def forward(h):
    tip=spec['front']
    nose=spec['origin']-tip/1.9+2
    # Full depth bevels on both blade noses, with a vent channel on each flank.
    for s in (1,-1):
        start=nose if s==1 else nose+20
        def P(p):return [(start+u,91-s*v) for u,v in p]
        edge=[(26,29),(287-start,29),(287-start,8),(5,8),(0,12),(0,16)] if s==1 else [
            (22,29),(287-start,29),(287-start,8),(0,8),(-2,18.5)]
        slab(h,P(edge),26,'beam',3.45)
        cut=[(1,15),(26,28.6),(31,28.6),(24,9),(5,9),(1,12)] if s==1 else [
            (0,9),(14,9),(24,28),(21,28),(-1,18)]
        pair(h,P(cut),23,26.8,'cap',1.25)
        if s<0 or mk!=3:
            pair(h,[(start+u,91-s*v) for u,v in [(40,23.5),(273-start,23.5),(273-start,16),(35,16)]],25,26.7,'slot',.85)
    # Wrap the 17 mm core with two 1.5 mm bevels. A single section
    # continues through the throat. The point stays on the muzzle socket.
    def blade(y,d):
        outline=[(tip-d,0),(tip-11,10-d),(F(348),10-d),
                 (F(350)-d*.2,7-d),(F(350)-d*.2,-7+d),
                 (F(348),-10+d),(tip-11,-10+d)]
        return [(x,y,120+z) for x,z in reversed(outline)]
    h.sweep([(blade(y,d),'rail') for y,d in
             [(-26,1.5),(-24.5,0),(24.5,0),(26,1.5)]],'rail','rail')
    for u in spec['clamps']:
        for s in (-1,1):
            p=[(u+5,91-s*33),(u+22,91-s*33),(u+17,91-s*6.5),(u+3,91-s*6.5),(u,91-s*11)]
            slab(h,p,32.4,'jaw',2.5)
            spindle(h,F(u+11),Z(91-s*20),32.4,4.7)
    if spec['armour']:
        pair(h,[(nose+68,66),(262,66),(262,79),(nose+60,79)],25,29.7,'strip',1.7)
        for u in (nose+69,257):spindle(h,F(u),Z(72.5),29.7,3.6)
    if spec['fins']:
        l=nose+74
        slab(h,box(l-3,57.5,273,63),16,'base',1.55)
        # One sawtooth prism, including the shadowed floor between vanes.
        teeth=[(l-1,59)]
        for i,u in enumerate(np.arange(l,267,6.5)):
            height=spec['fins']*min(1,.55+.12*i)
            teeth.extend([(u,57),(u+2.5,62-height),(u+6,62-height),(u+3.6,57)])
        slab(h,teeth+[(teeth[-1][0]+2,59)],12,'comb',0)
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
            if role=='rail' and lateral:scale=1.76
            elif role in ('beam','base','sight') and n[2]>.85:scale=1.18
            elif role in ('plate','window','mag','jaw','strip','butt','fore') and lateral:scale=1.48
            elif role in ('frame','stock','sight','fore','well','poly') and lateral:scale=1.23
            elif role in ('pin','comb','black','rubber') or areas[group].sum()<.00009:scale=.72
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


def paint(x,y,z,kind,wear,up,rng):
    # Masked, world-registered paint across unique charts on both flanks.
    u=spec['origin']-x/1.9
    v=91+(120-z)/1.9
    a=abs(y)
    rgb=palette[kind].copy()
    lit=np.zeros(len(x),bool)
    def k(name):return kind==keys.index(name)
    def dye(test,col,alpha=1.):
        rgb[test]=rgb[test]*(1-alpha)+np.array(col)*alpha
    def box2(x,y,w,h):return (abs(x)<w*.5)&(abs(y)<h*.5)
    def screw(mask,x,y,r):
        d=x*x+y*y
        dye(mask&(d<(r+.41)**2),[171,173,176])
        dye(mask&(d<r*r),[12,14,16])
        dye(mask&(d<(r*.7)**2),[75,76,80])
        dye(mask&(d<(r*.63)**2)&(abs(y+.33*x)<.37),[13,14,16])
    def slots(mask,d,t,num,pitch,width,h):
        cut=mask&(d>0)&(d<num*pitch)&(d%pitch<width)
        dye(cut&(t>0)&(t<h),[12,13,16])
        dye(cut&(t>h-.85)&(t<h),[118,121,125])
        dye(cut&(t>0)&(t<h-1)&(d%pitch<.65),[27,28,30])
    def light(mask,du,dv,w,h):
        nonlocal lit
        dye(mask&box2(du,dv,w+3.1,h+3.1),[19,19,19])
        dye(mask&box2(du,dv,w+1.35,h+1.35),[115,112,107])
        lit|=mask&box2(du,dv,w,h)
    # The long face and both chamfers of the tip form a single emitter.
    rail=k('rail')
    depth=spec['front']-x
    core=rail&(a>25.97)&(u<348.8)
    facet=rail&(depth<11)&~core
    lit|=core|facet
    win=k('window')
    q=369.2
    mask=win&(a>32)
    dye(mask,[48,50,53])
    dye(mask&box2(u-q-mk*4.75,v-90,mk*9.5+3,19.5),[9,10,12])
    for i in range(mk):
        light(mask,u-q-4.6-9.5*i,v-90,5.65,11.9)
        light(win&(a<18),x+.12*z-134.5,z-27+21*i,32,12.4)
    if mk==3:
        s=430+(F(430)-x)*112/(286+F(430))
        light(win&(s>440)&(a>22),s-464,v-100,25,2.55)
        start=spec['origin']-spec['front']/1.9+62
        light(k('strip')&(a>28.5),u-(start+16+250)/2,v-72.5,250-start-16,2.8)
    # Action seams, vent cuts and magazine shoe.
    side=k('frame')&(a>26)
    slots(side,u-288+(v-112)*.52,v-109.4,3,8,4.7,6.7)
    seam=v-117.1+np.maximum(0,u-416)*.67
    dye(side&(abs(seam)<1.15)&(u<426),[17,18,19])
    dye(side&(abs(seam-.84)<.35)&(u<426),[124,125,126])
    dye(k('plate')&(v>106.9)&(v<108.4)&(u>338)&(u<360)&((u-338)%6<4),[60,64,69])
    screw(k('plate'),u-287,v-104.2,1.28)
    dye(k('plate')&(a>30)&(v<71),[191,193,194],.45)
    dye(k('mag')&(a>14)&(abs(x+.12*z-109)<.85),[28,30,31])
    dye(k('foot')&(z>-41),[67,70,72])
    dye(k('fore')&(z>62)&(x<425),[64,67,71])
    # Lowest clamp reaches 57.3. Keep all ten vents below it, above
    # the 51.25 mm bevel and clear of the ramp at the leading end.
    slots(k('fore')&(a>27),x-190-(z-52)*.50,56.7-z,10,22,12.8,5.1)
    dye(k('fore')&(up<-.9)&(x%13<3),[14,15,16])
    # Ribbed pistol grip and fire-control recess.
    g=k('poly')&(a>15)
    pitch=x-.51*z
    dye(g&(abs(pitch+4)<14.4)&(z<-10)&(z>-79),[66,69,74])
    dye(g&(abs(pitch+4)<14.4)&(z<-10)&(z>-79)&((z+x*.14)%11<3.6),[23,24,27])
    screw(g,x+10,z-3,2.8)
    slots(k('base')&(a>19)&(z<60),x-15-(z-32)*.44,45-z,3,11,6,12)
    if mk>1:screw(k('base'),x-2,z-39,4.2)
    dye(k('well')&(z>51),[29,31,34])
    # Piston, ribbed pad and stock vents.
    s=430+(F(430)-x)*112/(286+F(430))
    slots(k('butt')&(a>21),s-484+(v-97)*.22,v-97,4,9,4.7,18.5)
    dye(k('pad')&(s>531)&(v>76)&(v<135)&((v-76)%5.2<2.1),[12,13,15])
    dye(k('stock')&(v>82)&(v<85),[12,13,14])
    dye(k('blued')&(s>430)&(a<9)&(z>155)&(abs(y)<5),[71,74,78])
    # A shallow milled race along the crown, with satin bevel returns.
    nose=spec['origin']-spec['front']/1.9+2
    top=k('beam')&(up>.85)&(z>168)&(u>nose+31)
    # Mill a dark bed with a lit return and two transverse joints.
    def channel(mask,axis,l,r,half,seams):
        d=np.minimum(axis-l,r-axis)
        edge=half-a-np.maximum(0,6-d)
        cut=mask&(d>0)&(edge>0)
        dye(cut,[13,15,17])
        dye(cut&(edge>2.6)&(d>3),[34,37,40])
        dye(mask&(d>0)&(edge<0)&(edge>-1.8),[118,122,127])
        for t in seams:
            dx=axis-t
            dye(mask&(abs(dx)<1.55),[9,11,13])
            dye(mask&(dx>1.55)&(dx<3.1),[126,129,132])
            for side in (-1,1):
                screw(mask,dx-10,y-side*(half+4.8),3.35)
    channel(top,x,F(271),spec['front']-72,11,(F(187),F(98)))
    dye(top&(a>20.6),[126,130,135])
    dye(k('jaw')&(abs(v-91)>29)&(abs(v-91)<31.5)&(a>29),[87,90,94])
    dye(k('jaw')&(abs(up)>.94)&(a<14),[110,114,119])
    dye(k('jaw')&(abs(up)>.94)&(abs(a-14)<1.3),[47,49,53])
    dye(k('comb')&(v>56.3),[47,49,51])
    crown=k('base')&(up>.45)&(z>187)&(u>288)&(u<398)
    dye(crown&(a>12.5),[134,137,142])
    channel(crown,x,F(375),F(306),6.8,(F(325),F(359)))
    deck=k('frame')&(up>.9)&(a>15)
    dye(deck&(a>22.4),[121,125,129])
    for joint in (325,359):
        dye(deck&(abs(u-joint)<.8),[13,14,16])
        dye(deck&(abs(u-joint+1.25)<.45),[134,139,145])
    if mk>1:
        channel(k('sight')&(up>.92),x,F(374),F(305),8,(F(318),F(361)))
    dye(k('plate')&(v>70),[105,109,114],.13)
    dye(k('stock')&(v>131),[21,22,25],.6)
    if mk>1:
        dye(k('sight')&(a>18)&(u>310)&(u<382+(v-42)*1.5)&(v>36)&(v<42),[19,21,24])
        dye(k('sight')&(a>18)&(u>322)&(u<337)&(v>46)&(v<47.5)&((u-322)%6<4),[190,192,192])
        glass=((k('steel')&(u<297.2))|(k('sight')&(u>391.7)))&box2(y,v-44,29,10.6)
        dye(glass,[13,15,17])
        dye(glass&(v<42),[56,56,55])
        dye(glass&(v<40),[103,100,98])
        dye(k('sight')&(up>.95)&(a<10)&(u>316)&(u<371),[35,37,40])
        slots(k('sight')&(up>.95),u-326,6-y,5,7,3,12)
    # Abrasion is driven by convex dihedrals, with fine cross-grain scratches.
    noise=rng.standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=3.4*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*4+brushed+mottled+scratch*35+wear*(26+11*noise))[:,None]
    steel=k('jaw')|k('steel')|k('plate')|k('foot')|k('comb')|k('strip')|k('cap')|k('rim')
    rgb[steel]*=(1-.25*np.maximum(up[steel],0)**2)[:,None]
    # Colour grading acts on side steel only. Retain the v1 overhead
    # compensation and leave painted bolt holes and glass dark.
    graphite=k('poly')|k('stock')|k('frame')|k('beam')|k('blued')|k('fore')|k('well')|k('butt')|k('pad')|k('sight')|k('base')|k('mag')
    rgb[graphite]*=.75
    lateral=steel&(rgb[:,0]>78)
    rgb[lateral]*=(1+.15*(1-np.clip(up[lateral],0,1)**2))[:,None]
    lip=lateral&(up>.12)&(up<.93)
    rgb[lip]+=27
    # Warm bounce stays in albedo. Cover both inward-facing lips.
    dz=abs(z-120)
    spill=(k('beam')|k('slot')|k('jaw'))&(dz<22)&(u<272)&(a>19)
    mix=np.clip((22-dz[spill])/7,0,1)[:,None]
    rgb[spill]+=(np.array([92,71,48])*mix)
    rgb[rail]=[128,120,108]
    rgb[core]=[150,146,140]
    rgb[facet]=[131,125,115]
    power=lit.astype(float)
    joint=abs((depth+32)%64-32)
    power[core]*=1-.19*np.clip((1.7-joint[core])/.9,0,1)
    power[facet]=np.where(up[facet]>.1,.80,.69)
    return np.clip(rgb,5,255),power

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
    img=atlas_image('_d',rgb,bins,counts,ao)
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,img)
    assert lit.any()
    if lit.any():
        emission=atlas_image('_e',lit[:,None]*[255.,249.,238.],bins,counts)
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
    sockets={'muzzle':(0,-spec['front']/1000,.120),'left_handler':(0,-.285,.050)}
    for name,p in sockets.items():
        empty=bpy.data.objects.new(name,None)
        S.collection.objects.link(empty)
        empty.empty_display_type='ARROWS';empty.empty_display_size=.023
        empty.location=p

    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()
    assert 5000<=sum(tri_count(o) for o in objects)<=6500
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    meta=dict(name='Rail Rifle MK-%d'%mk,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in ['_d','_e']],
              material='m_'+NAME,reference='../refs/xo_rail_rifle_mk%d_x3.png'%mk)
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
    mid=(0,(288-spec['front'])/2000,.060)
    if '--battle-only' not in sys.argv:take('side',(1,0,0),.365,mid,1.10)
    take('battle',(1,-.38,1.27),.52,mid,1.10)
    if '--baseline' in sys.argv or '--battle-only' in sys.argv:return
    take('top',(0,0,1),.16,mid,1.10)
    take('iso',(1,-.85,.56),.485,mid,.985)

def build(mark):
    global mk,spec,NAME,objects,uv,S
    mk=mark;spec=MARKS[mk];NAME='rail_rifle_mk%d_v2'%mk
    if '--baseline' in sys.argv or '--battle-only' in sys.argv:
        v1='--baseline' in sys.argv
        source=f'rail_rifle_mk{mk}' if v1 else NAME
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/(source+'.blend')))
        S=bpy.context.scene
        if v1:NAME+='_before'
        boards()
        return
    for ob in list(S.objects):bpy.data.objects.remove(ob,do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:bpy.data.meshes.remove(mesh)
    body=Hull();clip=Hull()
    stock(body);receiver(body);hand(body);forward(body);magazine(clip)
    objects=[body.build(NAME),clip.build(NAME+'_mag')]
    for obj in objects:
        strip_buried(obj)
        assert not any(abs(v.co.x)<.06 and -.38<v.co.y<-.19 and -.05<v.co.z<.047 for v in obj.data.vertices)
    if '--count' in sys.argv:return
    if DRAFT:NAME+='_draft'
    if not DRAFT:
        uv=unwrap()
        publish()
    boards()


for mark in marks:build(mark)
