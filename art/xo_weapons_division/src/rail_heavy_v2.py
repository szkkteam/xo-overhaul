"""Rail Machinegun V2 | run with system Python from repo root to rebuild all assets.
python art/xo_weapons_division/src/rail_heavy_v2.py [--mark 1] [--skip-grip]
--draft renders geometry only. --sheets recomposes the three existing sets.
Blender 5.3 also accepts this script directly after -P, with options after --.
Hull, joint atlas and ray baking adapted from Division Rifle / MAG v2.
"""
from pathlib import Path
import math, sys, json, os, subprocess, shutil
from math import sin, cos, pi
ROOT=Path(__file__).resolve().parents[1]
tmp=ROOT/'tmp/rail_heavy'
tmp.mkdir(exist_ok=True,parents=True)
os.environ.update(TEMP=str(tmp),TMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
MARKS={
    1:dict(origin=402,front=762,clamps=(118,222),fins=0,armour=False,foot=604),
    2:dict(origin=413,front=806,clamps=(76,149,222),fins=12,armour=False,foot=622),
    3:dict(origin=420,front=834,clamps=(46,105,164,223),fins=17,armour=True,foot=636)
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
    ref=Image.new('RGB',(1840,4140),'#303640')
    compare=Image.new('RGB',(2220,870*len(marks)),'#404752')
    pen=ImageDraw.Draw(compare)
    for i,n in enumerate(marks):
        def tile(tag):
            if '--draft' in sys.argv:tag='draft_'+tag
            return Image.open(tmp/f'rail_heavy_mk{n}_v2_{tag}.png').convert('RGBA')
        # Paired renders use identical lights, view direction, centre and span.
        if '--draft' not in sys.argv:
            y=i*870
            for col,prefix in enumerate(('before_','')):
                cx=555+1110*col
                side,battle=tile(prefix+'side'),tile(prefix+'battle')
                for t in (side,battle):
                    l,b,r,h=t.getchannel('A').getbbox()
                    assert min(l,b,t.width-r,t.height-h)>1, (n,prefix,t.size,(l,b,r,h))
                label(compare,cx-514,y+22,f'MK-{n}    /    '+('V1    BEFORE' if not col else 'V2    AFTER'),23)
                place(compare,side,cx,y+234,1040)
                place(compare,battle,cx,y+639,1040)
                # Full-size raster thumbnail, using the visible silhouette.
                box=battle.getchannel('A').getbbox()
                small=battle.crop(box)
                label(compare,cx-506,y+815,'45 DEG    /    90 PX',17,'#c1c9d1')
                place(compare,small,cx-278,y+824,90)
                stem=f'rail_heavy_mk{n}'+('_v2' if col else '')
                tris=sum(json.loads((ROOT/'models'/(stem+'.json')).read_text())['triangles'].values())
                label(compare,cx+387,y+24,f'{tris:,} TRIS',18,'#c1c9d1')
            pen.line((1110,y+20,1110,y+846),fill='#646d78')
            if i:pen.line((25,y,2195,y),fill='#747e88')
        y=i*478
        label(views,28,y+15,'RAIL MACHINEGUN    /    MK-%d    /    V2'%n)
        for tag,cx,cy,w in [('side',528,254,1032),('top',1433,240,782),('iso',2278,239,925)]:
            place(views,tile(tag),cx,y+cy,w)
        if i:ImageDraw.Draw(views).line((20,y,2730,y),fill='#676d74')
        y=i*1380
        # Both rows are 1.5 pixels/mm. Align on the white tip and the bore axis.
        icon=Image.open(ROOT/f'refs/xo_rail_heavy_mk{n}_x3.png').convert('RGBA')
        tip=icon.convert('L').point(lambda p:255 if p>223 else 0).getbbox()[0]
        ref.paste(icon,(80,y))
        label(ref,25,y+12,'MK-%d    /    ICON'%n,20)
        label(ref,25,y+688,'MK-%d    /    V2 MESH'%n,20)
        mid=80+tip+(MARKS[n]['front']+274)*.75
        place(ref,tile('side'),mid,y+961+(135-66)*1.5,1740)
        if i:ImageDraw.Draw(ref).line((20,y,1820,y),fill='#676d74')
    dest=ROOT/'renders' if len(marks)==3 and '--draft' not in sys.argv else tmp
    if '--draft' not in sys.argv:compare.save(dest/'rail_heavy_v2_before_after.png')
    views.crop((0,0,2750,478*len(marks))).save(dest/'rail_heavy_v2_views.png')
    ref.crop((0,0,1840,1380*len(marks))).save(dest/'rail_heavy_v2_vs_ref.png')

def main():
    blender='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
    base=[blender,'--background','--factory-startup','--python-exit-code','1','--python']
    if '--sheets' not in sys.argv:
        for i in marks:
            stem=f'rail_heavy_mk{i}_v2'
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
COL=dict(poly='1b1c1f',rubber='141518',blued='303338',black='111316',frame='333539',
    plate='b0b5b9',steel='b5bbc1',rim='767b82',beam='2a2c30',slot='15171b',
    pad='1c1d20',stock='1e2124',butt='393c41',mag='393c40',foot='a4a8ae',
    fore='1e2022',rail='96928c',jaw='b9bec4',comb='989b9f',handle='202125',
    window='151618',cap='858b92',base='26292e',strip='989da3',pin='54575b',well='303337',
    knuckle='363a3f',leg='505359',deck='34383d',grille='35383b')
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
# register the beam noses to the measured socket, and fit stock to 274 mm.
def F(u):return (spec['origin']-u)*2
def Z(v):return 135+(88-v)*2
def profile(p):return [(F(u),Z(v)) for u,v in p]
def box(l,t,r,b,c=0):
    if not c:return [(l,t),(r,t),(r,b),(l,b)]
    return [(l+c,t),(r-c,t),(r,t+c),(r,b-c),(r-c,b),(l+c,b),(l,b-c),(l,t+c)]
def slab(h,p,w,k,b=1.6):h.plate(profile(p),-w,w,k,b)
def pair(h,p,a,b,k,r=1.1):h.pair(profile(p),a,b,k,r)
def spindle(h,x,z,w,r):
    # Recessed hex-drive insert with a bright machined seat.
    for sign in (-1,1):
        def loop(offset,rad):
            return [(x+rad*cos(t),sign*(w+offset),z-sign*rad*sin(t)) for t in (i*2*pi/10 for i in range(10))]
        h.sweep([(loop(-.5,r),'black'),(loop(.9,r*.82),'rim'),(loop(.9,r*.58),'pin')],None,'slot')

def stock(h):
    # The rear wall moves with the icon's frame. Register the piston to
    # that wall and hold the pad at the same shoulder plane on every mark.
    root=F(450)
    h.plate([(root+14,139),(root-4,125),(-258,125),(-258,-11),
             (-207,-11),(-125,89),(root+14,94)],-17,17,'stock',3.3)
    h.pair([(-139,111),(-246,111),(-246,6),(-213,6),(-154,78)],16,18.7,'butt',1.8)
    h.plate([(-251,150),(-265,150),(-272,137),(-272,-10),(-265,-20),(-251,-20)],-20,20,'pad',2.4)
    turned(h,[(-255,9,'steel'),(-249,11,'rim'),(-246,10,'steel'),(-186,10,'steel'),
       (-184,12,'black'),(-182,14,'rim'),(-179,14,'blued'),(root-20,14,'blued'),
       (root-18,12,'slot'),(root-15,12,'slot'),(root-14,14,'blued'),(root-7,14,'blued'),
       (root-4,12,'rim'),(root+8,11,'black')],135)
    for j in range(13):
        z=-4+j*11
        h.plate([(-270,z+3.1),(-274,z+3.1),(-274,z-3.1),(-270,z-3.1)],-17.5,17.5,'rubber',.85)
    if mk==3:h.pair([(-104,114),(-150,114),(-150,99),(-104,99)],16,19.5,'window',1.45)

def receiver(h):
    # Icon positions are relative to the grip. Keep the beam-to-cheek throat straight.
    slab(h,[(276,57),(288,52),(416,52),(444,62),(450,72),(450,121),
        (438,130),(spec["origin"]-84,130),(spec["origin"]-94,119),(280,119),(276,116),(276,98),(360,98),(365,88),(360,78),(276,78)],34,'frame',3.3)
    slab(h,[(275,77),(361,77),(367,88),(361,99),(275,99)],26,'slot',1.65)
    pair(h,[(284,75),(284,65),(290,61),(408,61),(434,80),(434,96),
        (412,116),(343,116),(329,108),(284,108),(284,101),
        (364,101),(371,88),(364,75)],33,37.5,'plate',2.15)
    pair(h,[(290,54),(411,54),(421,59),(286,59)],32,35.6,'rim',1)
    pair(h,[(440,80),(447,81),(447,111),(440,111)],32,35.4,'rim',1)
    q=380
    pair(h,box(q-5,70,q+mk*9.5+5,104,3),36.7,40,'window',1.5)
    for u,v in [(291,67.5),(404,66),(427,88),(408,111)]:
        spindle(h,F(u),Z(v),37.5,4.4)
    # Pair of raised shoulders along the deck leave a central race.
    for a,b in [(-23,-12),(12,23)]:
        h.plate([(F(294),205),(F(298),210),(F(405),210),(F(413),205)],a,b,'base',1.3)
    # Posts and bridge in absolute millimetres. Keep the rear edge ahead of the face.
    for x in (199,62):
        h.plate([(x-11,203),(x-9,248),(x+9,248),(x+11,203)],-11,11,'poly',2)
        h.plate([(x-13,206),(x-12,216),(x+12,216),(x+13,206)],-15,15,'blued',1.75)
    h.plate([(234,262),(44,262),(32,241),(234,241)],-16,16,'handle',2.6)
    for x in (221,50):spindle(h,x,251,16,4.2)
    # Forged grip tang and magazine collar.
    h.plate([(-48,59),(-31,39),(-19,22),(-10,16),(55,16),(72,9),(87,16),
             (94,39),(158,47),(173,61)],-19,19,'well',3.2)
    h.plate([(79,59),(83,42),(173,42),(177,59)],-39,39,'blued',2.2)
    h.pair([(-24,52),(-18,32),(-7,26),(49,26),(64,35),(66,52)],18,21,'base',1.8)
    spindle(h,2,39,21,5)

def hand(h):
    # Raked grip, flared toe, open trigger bow and swept trigger.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,20),(71,19),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],-5,5,'black',1.25)

    # Steel cheeks on the pivot boss and the vented palm shoe.
    # Two ventilated panels flank the rear clamp's tapered heel.
    c=F(spec['clamps'][-1]+16)
    h.pair([(225,77),(226,55),(c-22,55),(c-30,77)],27,29.6,'grille',1.25)
    h.pair([(c+26,77),(c+20,55),(390,55),(415,73),(409,77)],27,29.6,'grille',1.25)
    # Palm shoe and inset folded Division legs. All dimensions in mm forward/up.
    h.plate([(441,80),(430,63),(407,50),(175,50),(171,58),(171,81)],-28,28,'fore',2.3)
    h.pair([(187,77),(188,55),(195,50),(211,50),(221,60),(216,77)],26,29.8,'knuckle',1.5)
    spindle(h,202,64,29.8,10)
    for side in (-15,15):
        foot=spec['foot']+(0 if side<0 else 17)
        level=34 if side<0 else 43
        rings=[(207,11,62,'frame'),(368,11,62,'leg'),(371,10,62,'rim'),
               (400,10,62,'steel'),(433,10,level,'knuckle'),(foot-18,10,level,'leg'),
               (foot-15,13,level,'rim'),(foot-7,13,level,'knuckle'),(foot-6,14,level,'black'),
               (foot+5,14,level,'knuckle'),(foot+8,11,level,'rim')]
        h.sweep([([(u,v+side,w) for u,v,w in circle(x,r,z,16)],c) for x,r,z,c in rings],None,'blued')

def magazine(h):
    h.plate([(179,49),(79,49),(79,-89),(92,-104),(179,-104)],-42,42,'mag',4.2)
    h.pair([(169,34),(111,34),(111,-81),(169,-81)],41,44,'window',1.75)
    h.pair([(102,40),(87,40),(87,-83),(102,-86)],41,44,'rim',1.6)
    # Recessed front and rear spines on the broad box magazine.
    for x,s in [(179,1),(81,-1)]:
        h.plate([(x-s,28),(x+2*s,24),(x+2*s,-76),(x-s,-81)],-30,30,'base',1.3)
    h.plate([(182,-91),(79,-91),(87,-110),(182,-110)],-46,46,'foot',2.4)

def forward(h):
    tip=spec['front']
    nose=spec['origin']-tip/2+2
    for s in (1,-1):
        start=nose if s==1 else nose+21
        def P(p):return [(start+u,88-s*v) for u,v in p]
        edge=[(26,38),(285-start,38),(285-start,11),(5,11),(0,15),(0,21)] if s==1 else [
            (22,38),(spec["origin"]-225-start,38),(spec["origin"]-204-start,28),(285-start,28),(285-start,11),(0,11),(-2,24)]
        slab(h,P(edge),32,'beam',3.5)
        cut=[(1,21),(26,37.6),(31,37.6),(24,12),(5,12),(1,15)] if s==1 else [
            (0,12),(14,12),(24,37),(21,37),(-1,24)]
        pair(h,P(cut),29,33,'cap',1.35)
        if s<0 or mk!=3:
            pair(h,P([(40,30),(276-start,30 if s>0 else 26),(276-start,19),(34,19)]),31,32.9,'slot',.9)
    h.plate([(tip,135),(tip-12,148.5),(F(356),148.5),(F(358),145),(F(358),125),
             (F(356),121.5),(tip-12,121.5)],-30.5,30.5,'rail',0)
    for u in spec['clamps']:
        for s in (-1,1):
            outer=42 if s==1 or F(u+27)>430 else 29
            p=[(u+5,88-s*outer),(u+27,88-s*outer),(u+22,88-s*8),(u+3,88-s*8),(u,88-s*13)]
            if outer==29:
                # A continuous flared jaw rolls in to a narrower shoe. Keep
                # all metal below the beams inside the 60 mm palm envelope.
                c=F(u+16)
                def ring(z,x,w,d):
                    return [(x+dx,y,z) for dx,y in [(w-3,-d),(w,-d+3),(w,d-3),(w-3,d),
                            (-w+3,d),(-w,d-3),(-w,-d+3),(-w+3,-d)]]
                h.sweep([(ring(z,c+dx,w,d),'jaw') for z,dx,w,d in
                    [(56,0,14,28.6),(59,0,17,29.8),(71,0,20,29.8),(78,0,22,38.8),
                     (110,5,22,38.8),(117,7,19,38.8),(119,7,17,36.8)]],'rim','jaw')
            else:slab(h,p,38.8,'jaw',2.65)
            spindle(h,F(u+13),Z(88-s*min(26,outer-8)),38.8,5.25)
    # Inset top rail in two raised graphite shoulders, broken at the jaws.
    start=tip-66
    for end in [F(u)+3 for u in spec['clamps']]+[F(278)]:
        if start-end>23:
            for a,b in [(-26,-11),(11,26)]:
                h.plate([(start,210),(start-6,215),(end+4,215),(end,210)],a,b,'deck',1)
        start=end-59
    if mk==1:
        for x in (tip-93,tip-325):
            for y in (-19,19):
                h.sweep([([(x+rad*cos(t*pi/5),y+rad*sin(t*pi/5),z) for t in range(10)],c)
                    for z,rad,c in [(214,5,'black'),(216,4,'rim'),(216,2.7,'pin')]],None,'slot')
    if spec['armour']:
        pair(h,[(nose+74,55),(266,55),(266,71),(nose+66,71)],31,35.4,'strip',1.65)
        for u in (nose+76,261):spindle(h,F(u),Z(63),35.4,3.8)
    if spec['fins']:
        l=nose+84
        slab(h,box(l-3,45.45,276,51),17,'base',1.65)
        teeth=[(l-1,48)]
        for i,u in enumerate(np.arange(l,271,7.5)):
            height=spec['fins']*min(1,.55+.12*i)
            teeth.extend([(u,46),(u+2.5,50-height),(u+6,50-height),(u+3.6,46)])
        slab(h,teeth+[(teeth[-1][0]+2,48)],13,'comb',0)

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
            if role in ('plate','window','mag','jaw','strip','rail','butt') and lateral:scale=1.48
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
    count=10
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
    u=spec['origin']-x/2
    v=88+(135-z)/2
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
    # Keep a continuous, constant-width luminous core across the breech.
    rail=k('rail')
    dye(rail,[102,98,93])
    dz=abs(z-135)
    tip=spec['front']
    lit|=rail&(dz<10.15)&(u<356.4)
    win=k('window')
    q=380
    mask=win&(a>38)&(z>95)
    dye(mask,[48,50,53])
    dye(mask&box2(u-q-mk*4.75,v-87,mk*9.5+3,23.5),[9,10,12])
    for i in range(mk):
        light(mask,u-q-4.6-9.5*i,v-87,5.75,15.2)
        light(win&(a>43),x-140,z-15+33*i,42,14)
    if mk==3:
        light(win&(x<0)&(a>18.8),x+127,z-106.5,30,6.6)
        start=spec['origin']-tip/2+68
        light(k('strip')&(a>34.2),u-(start+16+254)/2,v-63,254-start-16,3.2)
    side=k('frame')&(a>32)
    slots(side,u-293+(v-115)*.52,v-109.7,3,8,4.7,7.5)
    seam=v-123+np.maximum(0,u-432)*.8-np.minimum(0,u-spec['origin']+82)*.39
    dye(side&(abs(seam)<1.12)&(u<443)&(u>321),[13,14,16])
    dye(side&(abs(seam-.84)<.35)&(u<443)&(u>321),[121,123,126])
    dye(k('plate')&(v>110.3)&(v<111.9)&(u>346)&(u<368)&((u-346)%6<4),[60,64,69])
    screw(k('plate'),u-291,v-104.5,1.43)
    dye(k('plate')&(a>36)&(v<63),[214,217,220],.55)
    dye(k('mag')&(a>40)&(abs(x-107)<1.1),[19,21,24])
    dye(k('foot')&(z>-95),[76,80,85])
    for xx in (92,173):
        screw(k('mag')&(a>41),x-xx,z+85,2.4)
    spine=k('base')&(x>75)&(z<26)
    dye(spine&(a>20),[62,65,68])
    dye(spine&(z>-70)&(z<18)&(abs(a-16)<2),[12,14,16])
    dye(spine&(z>-70)&(z<18)&(abs(a-13)<1),[98,101,103])
    dye(k('grille')&(z>72),[73,76,80])
    c=F(spec['clamps'][-1]+16)
    for l,r in [(228,c-26),(c+28,400)]:
        cnt=max(1,round((r-l)/20))
        step=(r-l)/cnt
        slots(k('grille')&(a>28),x-l-(z-57)*.35,70-z,cnt,step,step*.6,12)
    dye(k('fore')&(up<-.9)&(x%13<3),[14,15,16])
    # Stagger the legs' ferrules so both feet read in a side elevation.
    dist=spec['foot']+np.where(y>0,17,0)-x
    level=np.where(y>0,43,34)
    leg=k('leg')&(x>430)
    dye(leg&(dist>53),[49,52,55])
    dye(leg&(dist>49)&(dist<54),[22,24,27])
    dye(leg&(dist>43)&(dist<=49),[143,147,152])
    dye(leg&(abs(z-level-3)<1.15),[151,155,158],.58)
    dye(k('knuckle')&(x>480)&(dist>7),[112,117,122])
    dye(k('knuckle')&(x>480)&(dist<5),[31,33,36])
    dye(k('knuckle')&(x>480)&(abs(dist)<1.55),[13,14,16])
    # Serrated polymer grip, selector and stock.
    g=k('poly')&(a>15)
    pitch=x-.51*z
    dye(g&(abs(pitch+7)<15.4)&(z<-10)&(z>-79),[57,60,65])
    dye(g&(abs(pitch+7)<15.4)&(z<-10)&(z>-79)&((z+x*.14)%11<3.6),[16,18,21])
    screw(g,x+10,z-3,2.8)
    slots(k('base')&(a>19)&(z<60)&(x<65),x-15-(z-32)*.44,45-z,3,11,6,12)
    dye(k('well')&(z>51),[29,31,34])
    slots(k('butt')&(a>17),-x-186+(96-z)*.18,96-z,4,14,7.8,56)
    dye(k('pad')&(x<-257)&(z>-9)&(z<134)&((z+7)%11<5),[9,11,13])
    dye(k('stock')&(z>119)&(z<124),[12,13,14])
    # Pocketed crown and upper beam. Each bolt and seam spans adjacent charts.
    top=((k('beam')&(z>205))|k('deck')|(k('frame')&(z>202))|(k('base')&(z>204)))&(up>.85)
    dye(top&(a<11),[15,17,20])
    dye(top&(abs(a-11)<1),[99,103,109])
    dye(top&(a<5.5),[39,42,45])
    dye(top&(a>23),[98,103,109])
    dye(k('base')&(z>206)&(a>16)&(up>.75),[127,131,138])
    d=(tip-95-x)%78
    dye(top&(d<2.8),[11,12,14])
    dye(top&(d>2.8)&(d<4.2),[98,101,106])
    screw(top,d-10,a-19,3.3)
    jaw=k('jaw')
    dye(jaw&(abs(v-88)>37)&(abs(v-88)<39.5)&(a>34),[109,113,119])
    crown=jaw&(abs(up)>.94)
    dye(crown&(a<14),[106,110,115])
    dye(crown&(abs(a-14)<1.3),[47,49,53])
    for u0 in spec['clamps']:screw(crown,u-u0-16,a-26,1.9)
    dye(k('comb')&(v>45.8),[45,47,51])
    d=k('handle')&(x>61)&(x<211)
    dye(d&(z>247)&(z<253),[12,14,15])
    dye(d&(z>245.5)&(z<247),[108,111,115])
    dye(d&(z>253)&(x%11<3.6),[10,12,13])
    dye(d&(up>.92)&(x%11<1.3),[82,85,88])
    dye(d&(up>.92)&(a<6),[19,21,23])
    # Abrasion is driven by convex dihedrals, with fine cross-grain scratches.
    noise=rng.standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=3.4*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*4+brushed+mottled+scratch*35+wear*(26+11*noise))[:,None]
    steel=k('jaw')|k('steel')|k('plate')|k('foot')|k('comb')|k('strip')|k('cap')|k('rim')
    # Satin flank roll-off. Keep convex edge glints intact.
    fall=np.where(k('plate'),np.clip((v-66)/47,0,1),np.clip((v%49)/48,0,1))
    flank=(k('plate')|k('jaw'))&(abs(up)<.45)
    rgb[flank]*=(1-(.02+.115*fall[flank])*(1-wear[flank]))[:,None]
    rgb[steel]*=(1-.25*np.maximum(up[steel],0)**2)[:,None]
    # Rifle V2 family values, subdued crown and bright satin returns.
    lip=steel&(up>.12)&(up<.93)&(rgb[:,0]>78)
    rgb[lip]+=24
    spill=(k('beam')|k('slot')|k('jaw'))&(dz<27)&(u<276)&(a>20)
    rgb[spill]+=np.array([74,57,38])*np.clip((27-dz[spill])/8,0,1)[:,None]
    rgb[rail]=[125,118,107]
    rgb[lit]=[150,146,140]
    energy=lit.astype(float)
    # The small falloff at a joint never cuts the glowing strip in two.
    joint=abs((tip-x+32)%64-32)
    core=rail&lit
    energy[core]*=1-.19*np.clip((1.7-joint[core])/.9,0,1)
    energy[core&(dz>8.85)]*=.78
    facet=rail&(x>tip-12.1)&(a<30.45)
    energy[facet]=np.where(up[facet]>.1,.80,.69)
    rgb[facet]=[131,125,115]
    return np.clip(rgb,5,255),energy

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
    sockets={'muzzle':(0,-spec['front']/1000,.135),'left_handler':(0,-.285,.050)}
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
    meta=dict(name='Rail Machinegun MK-%d'%mk,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in ['_d','_e']],
              material='m_'+NAME,reference='../refs/xo_rail_heavy_mk%d_x3.png'%mk)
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
    mid=(0,(274-spec['front'])/2000,.066)
    if '--battle-only' not in sys.argv:take('side',(1,0,0),.422,mid,1.16)
    take('battle',(1,-.28,math.hypot(1,.28)),.54,mid,1.16)
    if '--baseline' in sys.argv or '--battle-only' in sys.argv:return
    take('top',(0,0,1),.16,mid,1.16)
    take('iso',(1,-.85,.56),.590,mid,1.045)

def build(mark):
    global mk,spec,NAME,objects,uv,S
    mk=mark;spec=MARKS[mk];NAME='rail_heavy_mk%d_v2'%mk
    if '--baseline' in sys.argv or '--battle-only' in sys.argv:
        v1='--baseline' in sys.argv
        source=f'rail_heavy_mk{mk}' if v1 else NAME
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
    mag=np.array([v.co[:] for v in objects[1].data.vertices])
    assert mag[:,1].min()>=-.182001 and mag[:,1].max()<=-.077999
    assert .085<=np.ptp(mag[:,0])<=.095 and abs(mag[:,2].min()+.110)<1e-5
    assert max(v.co.z for v in objects[0].data.vertices)<=.262001
    pad=np.array([v.co[:] for v in objects[0].data.vertices if v.co.y>.250])
    assert np.allclose([pad[:,2].min(),pad[:,2].max()],[-.020,.150],atol=1.e-7)
    assert np.ptp(pad[:,0])<=.040001 and pad[:,1].max()<=.275
    if '--count' in sys.argv:return
    if DRAFT:NAME+='_draft'
    if not DRAFT:
        uv=unwrap()
        publish()
    boards()


for mark in marks:build(mark)
