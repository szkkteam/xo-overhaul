"""AntiMatter Heavy v2 | system Python builds, bakes, renders, checks the FBX and makes sheets.
python art/xo_weapons_division/src/antimatter_heavy_v2.py [--mark 1] [--draft | --count | --sheets | --grip-only]
For geometry only, use Blender 5.3 -b --factory-startup -P <script> -- --mark 1 --draft.
Hull, joint atlas, ray bake and portable export from AntiMatter Rifle v2. Folded legs adapted from Rail Heavy v2.
Construction uses (forward, lateral, up) in mm. world() maps to Blender metres.
"""
from pathlib import Path
import math, sys, json, os, subprocess, shutil
from math import sin, cos, pi
ROOT=Path(__file__).resolve().parents[1]
tmp=ROOT/'tmp/antimatter_heavy/antimatter_heavy_v2'
tmp.mkdir(exist_ok=True,parents=True)
os.environ.update(TEMP=str(tmp),TMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
MARKS={
    1:dict(origin=388,front=716,cage=74,sphere=41,jaws=4,plates=0,arcs=((94,216),),cables=2,foot=621),
    2:dict(origin=407,front=788,cage=78,sphere=43,jaws=4,plates=0,arcs=((90,170),(270,98)),cables=1,foot=646),
    3:dict(origin=413,front=814,cage=81,sphere=45,jaws=6,plates=5,arcs=((90,152),(210,74),(330,74)),cables=1,foot=657),
    4:dict(origin=408,front=806,cage=83,sphere=46,jaws=0,plates=5,arcs=(),cables=0,foot=649)
}
marks=[int(sys.argv[sys.argv.index('--mark')+1])] if '--mark' in sys.argv else list(MARKS)

def sheets():
    from PIL import Image,ImageDraw,ImageFont
    def label(im,x,y,s,size=21):
        ImageDraw.Draw(im).text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size),fill='#dce2ed')
    def place(im,t,cx,cy,w):
        t=t.resize((w,round(t.height*w/t.width)),Image.Resampling.LANCZOS)
        im.paste(t,(round(cx-w/2),round(cy-t.height/2)),t)
    views=Image.new('RGB',(3330,470*len(marks)),'#4c525c')
    ref=Image.new('RGB',(1820,1360*len(marks)),'#303640')
    small=Image.new('RGB',(124,72*len(marks)),'#4c525c')
    draft='--draft' in sys.argv
    for i,n in enumerate(marks):
        def tile(tag):
            if draft:tag='draft_'+tag
            t=Image.open(tmp/f'antimatter_heavy_mk{n}_v2_{tag}.png').convert('RGBA')
            l,b,r,h=t.getchannel('A').getbbox()
            assert min(l,b,t.width-r,t.height-h)>1,(tag,l,b,r,h)
            return t
        y=i*470
        label(views,24,y+17,f'ANTIMATTER HEAVY    /    MK-{n}')
        for tag,cx,cy,w in [('side',475,246,940),('top',1355,238,782),('iso',2140,236,806),('battle',2920,236,728)]:
            place(views,tile(tag),cx,y+cy,w)
        t=tile('battle')
        t=t.crop(t.getchannel('A').getbbox())
        place(views,t,2680,y+425,90)
        place(small,t,62,72*i+36,90)
        label(views,2565,y+417,'90 PX',16)
        if i:ImageDraw.Draw(views).line((20,y,3310,y),fill='#68717c')
        # Finished icons have added padding. Align muzzle tips at the requested 3 px / 2 mm.
        y=i*1360
        icon=Image.open(ROOT/f'refs/xo_antimatter_heavy_mk{n}_x3.png').convert('RGB')
        ref.paste(icon,(70,y+2))
        label(ref,26,y+14,f'MK-{n}    /    ICON')
        label(ref,26,y+685,f'MK-{n}    /    MESH')
        tip=3*(MARKS[n]["origin"]-MARKS[n]["front"]/2)
        mid=70+tip+(MARKS[n]['front']+275)*.75
        place(ref,tile('side'),mid,y+1022,round(1160*1.5))
        if i:ImageDraw.Draw(ref).line((24,y,1796,y),fill='#626b76')
    dest=ROOT/'renders' if len(marks)==4 and not draft else tmp
    for name,im in [('views',views),('vs_ref',ref),('90px',small)]:
        im.save(dest/f'antimatter_heavy_v2_{name}.png')


    if not draft:
        compare=Image.new('RGB',(2220,len(marks)*652+92),'#4c525c')
        battle=Image.new('RGB',(1480,len(marks)*306+94),'#4c525c')
        for sheet,w in [(compare,1110),(battle,740)]:
            for j,version in enumerate(['V1    /    ORIGINAL','V2    /    HEAVY']):
                label(sheet,j*w+25,20,version,25)
                label(sheet,j*w+25,53,'48\u00b0 ABOVE AND BEHIND     /     90 PX   +   4\u00d7 NEAREST',16)
        for i,n in enumerate(marks):
            pair=[]
            for j,pre in enumerate(('before_','')):
                def read(view):
                    return Image.open(tmp/f'antimatter_heavy_mk{n}_v2_{pre}{view}.png').convert('RGBA')
                raw=read('battle')
                pair.append((read('side'),raw,raw.getchannel('A').getbbox()))
            assert all(pair[0][k].size==pair[1][k].size for k in (0,1))
            # Use a common crop and one fixed reduction for each pair.
            bounds=[min(v) if k<2 else max(v) for k,v in enumerate(zip(pair[0][2],pair[1][2]))]
            for j,(side,raw,_) in enumerate(pair):
                crop=raw.crop(bounds)
                native=crop.resize((90,round(crop.height*90/crop.width)),Image.Resampling.LANCZOS)
                zoom=native.resize((360,native.height*4),Image.Resampling.NEAREST)
                y=92+i*652
                x=j*1110
                place(compare,side,x+555,y+208,1020)
                label(compare,x+24,y+16,f'MK-{n}',21)
                place(compare,raw,x+305,y+509,435)
                for sheet,sx,sy in [(compare,x+645,y+509),(battle,740*j+235,94+i*306+155)]:
                    sheet.paste(native,(sx-45,sy-native.height//2),native)
                    sheet.paste(zoom,(sx+75,sy-zoom.height//2),zoom)
                label(battle,740*j+26,94+i*306+139,f'MK-{n}',22)
            for sheet,yy in [(compare,y),(battle,94+i*306)]:
                ImageDraw.Draw(sheet).line((20,yy,sheet.width-20,yy),fill='#717985')
        compare.save(dest/'antimatter_heavy_v2_before_after.png')
        battle.save(dest/'antimatter_heavy_v2_battle.png')

def main():
    blender='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
    base=[blender,'--background','--factory-startup','--python-exit-code','1','--python']
    if '--sheets' not in sys.argv:
        for i in marks:
            stem=f'antimatter_heavy_mk{i}_v2'
            if '--grip-only' not in sys.argv:
                subprocess.run(base+[__file__,'--','--mark',str(i)]+[v for v in sys.argv if v in ('--draft','--count','--reuse-before')],check=True)
            if set(sys.argv).intersection(['--skip-grip','--draft','--count']):continue
            out=tmp/(stem+'_grip_'+str(os.getpid())+'.png')
            grip=subprocess.run(base+[str(ROOT/'src/grip_views.py'),'--','--fbx',str(ROOT/'models'/(stem+'.fbx')),
                '--tex',str(ROOT/'textures'/(stem+'_d.png')),'--out',str(out)],stdout=subprocess.PIPE,text=True,errors='replace')
            print(grip.stdout,flush=True)
            if grip.returncode or 'vertices inside = 0 (want 0)' not in grip.stdout:raise RuntimeError(stem+' grip test')
            shutil.copyfile(out,ROOT/'renders'/(stem+'_grip.png'))
    if not set(sys.argv).intersection(['--count','--grip-only','--no-sheets']):sheets()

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
S.cycles.samples=2 if DRAFT else 5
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
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.31,.33,.36,1)
COL=dict(poly='18161a',rubber='100f13',blued='252329',black='0b0a0e',frame='1b181c',plate='343135',
    steel='413e41',lead='322f34',ceramic='867f70',slot='0c0b10',stock='181519',butt='121015',mag='353236',
    fore='19171b',sight='201e23',glass='16141b',window='09080b',shield='322f33',tape='241e1c',clamp='262327',
    cage='312e33',inner='17141d',rim='5f5a73',light='5f5a73',void='000000',pipe='403d40',cable='302a2b',
    copper='523c2f',jaw='867f70',paw='413e40',barrel='19161b',bone='867f70',flange='867f70',seal='867f70',
    dorsal='867f70',lug='867f70',lens='09090e',collar='867f70',block='343136',ridge='302c31',
    arris='48454b',bridge='302c32',boot='29262b',shoulder='231f25',crown='302e34',slit='5f5a73',roof='5f5a73')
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
    shader.inputs['Roughness'].default_value=.9
    shader.inputs['Specular IOR Level'].default_value=0.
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

def circle(x,r,z,n=16):
    return [(x,r*cos(t*2*pi/n),z+r*sin(t*2*pi/n)) for t in range(n)]
def turned(h,table,z,n=16,first=None,last=None):
    h.sweep([(circle(x,r,z,n),c) for x,r,c in table],first,last)

def hand(h):
    # Continuous tapered throat. Cross-sections follow the Division palm and
    # heel, narrowing to 26 mm across at the head and flaring into the action.
    rows=[]
    for z,back,front,w,c in [(-90,-62,-18,16,4),(-82,-65,-16,17,5),(-10,-28,18,17,5),
                             (-5,-25,23,17,4),(2,-23,20,16,4),(15,-19,25,13,3),
                             (26,-22,35,13,3),(43,-37,46,13,3),(61,-61,52,13,3)]:
        rows.append(([(x,y,z) for x,y in [(front,w-c),(front-c,w),(back+c,w),(back,w-c),
              (back,-w+c),(back+c,-w),(front-c,-w),(front,-w+c)]],'poly'))
    h.sweep(rows)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,63),(71,63),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(32,32),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,33),(40,45)],-5,5,'black',1.25)


def slab(h,p,w,k,b=1.6):
    h.plate(p,-w,w,k,b)

def box(h,x1,x2,z1,z2,w,k,b=1.6):
    slab(h,[(x1,z1),(x2,z1),(x2,z2),(x1,z2)],w,k,b)

def hose(h,points,r,k,n=10):
    # Parallel binormals give clean bends without an elliptical squash.
    path=[Vector(v if len(v)==3 else (v[0],0,v[1])) for v in points]
    rows=[]
    for i,p in enumerate(path):
        d=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        a=Vector((0,1,0)); b=d.cross(a).normalized();a=b.cross(d)
        rows.append(([(p+r*(cos(t)*a+sin(t)*b))[:] for t in np.arange(n)*2*pi/n],k))
    h.sweep(rows)

def curve(h,ctrl,r,k,steps=9,n=10):
    a,b,c,d=map(Vector,ctrl)
    hose(h,[a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3 for t in np.linspace(0,1,steps+1)],r,k,n)

def chamber(h):
    R=spec['cage'];r=spec['sphere'];N=32
    # In the side plane 0 points toward the receiver and 90 points up.
    def xyz(a,q,l):return (140-q*cos(a),l,135+q*sin(a))
    def octagon(a):return R/cos((a+pi/8)%(pi/4)-pi/8)
    def loop(l,q):
        return h.ring([xyz(a,q(a) if callable(q) else q,l(a) if callable(l) else l) for a in np.arange(N)*2*pi/N])
    def connect(A,B,k,s=1,indices=range(N)):
        for i in indices:
            j=(i+1)%N
            f=[A[i],A[j],B[j],B[i]]
            h.face(f if s>0 else f[::-1],k)
    # The centre web is interrupted for a quarter turn. Each cheek has its
    # own chamfered lip, gasket, conical seat and bevelled violet light guide.
    edge=r-12
    gap=list(range(4,12))
    rest=[j for j in range(N) if j not in gap]
    ins=r-2
    web={}
    for s in (-1,1):
        rail=loop(15*s,octagon)
        last=rail
        # Width in side projection 11 mm, up to 4 mm axial rise, 11.70 mm on
        # the cone. The upper half faces the sky. A black return hides the seat.
        # Full 74 mm flange over a 60 mm neck. Keep the sphere seat recessed
        # by 12 mm from the pole. Only the perimeter catches the lead wear.
        for l,q,k in [(25,octagon,'light'),(33,octagon,'cage'),
                      (37,lambda a:octagon(a)-4,'arris'),(37,lambda a:octagon(a)-10,'cage'),
                      (edge-3,r+12,'inner'),(edge-4,r+8,'inner'),(edge,r-3,'rim'),
                      (15,ins,'black')]:
            # Ease the lower lip toward the viewer so its cone also
            # tilts up in the battle view. Keep the 11 mm radial span.
            if q==r+8:
                cur=loop(lambda a:s*(l+6*max(0,-sin(a))),q)
            else:
                cur=loop(l*s,q)
            if mk==4 and k=='light':k='cage'
            if k=='light':
                connect(last,cur,'light',s,gap)
                connect(last,cur,'crown',s,[3,12])
                connect(last,cur,'cage',s,[i for i in rest if i not in (3,12)])
            else:connect(last,cur,k,s)
            last=cur
        web[s]=rail,last
        if mk!=4:connect(last,rail,'inner',s,gap)
    inds=rest if mk!=4 else range(N)
    # Two ten-mm bridges across the crown, measured on the sloping facets.
    connect(web[-1][0],web[1][0],'cage',1,[i for i in inds if i not in (3,12)])
    connect(web[-1][0],web[1][0],'crown' if mk<4 else 'cage',1,[3,12])
    connect(web[1][1],web[-1][1],'inner',1,inds)
    if mk!=4:
        for i in (4,12):
            f=[web[-1][0][i],web[1][0][i],web[1][1][i],web[-1][1][i]]
            h.face(f if i==12 else f[::-1],'inner')
    # Open marks have a spherical surface. MK-4 only needs the recessed black shutter backing.
    last=None
    sphere_n=8 if mk==1 else 10
    for j in range(1,sphere_n) if mk<4 else ():
        a=-pi/2+j*pi/sphere_n
        cur=loop(sin(a)*r,r*cos(a))
        if last is None:
            v=h.ring([(140,-r,135)])[0]
            for i in range(N):h.face([v,cur[i],cur[i-1]],'void')
        else:connect(last,cur,'void')
        last=cur
    if mk<4:
        v=h.ring([(140,r,135)])[0]
        for i in range(N):h.face([v,last[i-1],last[i]],'void')
    for j in range(spec['jaws']):
        a=j*2*pi/spec['jaws']+(pi/6 if mk==3 else 0)
        def local(q,t):return (140-q*cos(a)+t*sin(a),135+q*sin(a)+t*cos(a))
        p=[local(q,t) for q,t in [(r+5,-6),(r+14,-10),(R-1,-10),(R-1,10),(r+14,10),(r+5,6)]]
        h.pair(p,edge-5,41,'paw' if mk==1 else 'jaw',1.8)
    if mk==4:
        shutters(h)
        # Narrow stepped seal shoe below the containment shutters.
        box(h,94,186,45,57,29,'inner',1.8)
        slab(h,[(64,51),(188,51),(171,23),(87,23)],34,'seal',3.2)

def shutters(h):
    # Two opposed ceramic shutters on each flank. Inner edges frame a
    # full almond-shaped light guide. Repeat the slit across the crown.
    for side in (-1,1):
        def pos(u,v,d):
            return (140-u*cos(.30)+v*sin(.30),side*d,135+u*sin(.30)+v*cos(.30))
        for sign in (-1,1):
            last=None
            for i in range(21):
                t=i/10-1
                v=t*60
                inner=sign*19*(1-t*t)
                outer=sign*math.sqrt(68**2-v*v)
                cur=h.ring(
                    [pos(u,v,d) for u,d in [(0,46.25),(inner,47),(inner+sign*10,48),(inner+sign*12,49),
                     (outer-sign*2,40),(outer,38),(outer,23)]])
                if last is not None:
                    for j,k in enumerate(['void','slit','seal','seal','seal','inner']):
                        f=[last[j],last[j+1],cur[j+1],cur[j]]
                        h.face(f if sign*side>0 else f[::-1],k)
                else:
                    cap=cur+h.ring([pos(0,v,22)])
                    h.face(cap if sign*side<0 else cap[::-1],'seal')
                last=cur
            cap=last+h.ring([pos(0,v,22)])
            h.face(cap[::-1] if sign*side<0 else cap,'seal')
    # Recessed overhead aperture within the flat upper facet.
    box(h,113,167,217,219,35,'void',.5)
    for sign in (-1,1):
        last=None
        for i in range(11):
            t=i/5-1
            q=140+10*t+sign*15*(1-t*t)
            end=34-7*max(0,abs(t)-.6)/.4
            cur=h.ring([(a,35*t,z) for a,z in [(q,219.1),(q+sign*10,221),(q+sign*12,224),
                             (140+sign*(end-2),222),(140+sign*end,217.7)]])
            if last:
                for j,k in enumerate(['roof','seal','seal','seal']):
                    f=[last[j],last[j+1],cur[j+1],cur[j]]
                    h.face(f if sign>0 else f[::-1],k)
            else:
                cap=cur+h.ring([(q,35*t,217.7)])
                h.face(cap if sign<0 else cap[::-1],'seal')
            last=cur
        cap=last+h.ring([(q,35*t,217.7)])
        h.face(cap[::-1] if sign<0 else cap,'seal')

def cell(h):
    k='steel' if mk==1 else 'ceramic'
    # Recessed display cut into the broad lead walls, with an unlit machined reveal.
    box(h,100,172,26,139-spec['cage'],33,k,2.4)
    # The broad pressed faces are the walls themselves. No solid box behind
    # the recessed screen. Close the perimeter between left and right walls.
    def loop(lo,hi,base,top,w):
        return [(x,w,z) for x,z in [(lo,base),(lo,top),(hi,top),(hi,base)]]
    h.sweep([(loop(92,180,-92,32,w),'mag') for w in (-39,39)])
    for sign in (-1,1):
        h.sweep([(loop(lo,hi,b,t,w*sign)[::sign],c) for lo,hi,b,t,w,c in [
            (92,180,-92,32,39,'mag'),(96,176,-89,28,44,'mag'),
            (114,168,-67,17,44,'mag'),(117,165,-64,14,41,'steel'),
            (117,165,-64,14,39,'inner')]],None,'window')
    box(h,90,182,-105,-88,45,k,2.8)
    h.pair([(100,26),(109,26),(109,-86),(100,-86)],43,45,'steel',.9)

def studs(h):
    # Four fasteners run through the shield. Keep the caps within +/-52 mm.
    for z in (76,108,172,204):
        x=53-(z-60)*5/160
        for sign in (-1,1):
            rows=[]
            for depth,r,k in [(50,4.1,'inner'),(52,3.6,'steel'),(52,1.65,'lead')]:
                rows.append(([(x-sign*r*cos(t),sign*depth,z+r*sin(t)) for t in np.arange(10)*pi/5],k))
            h.sweep(rows,None,'black')

def trim(h):
    # Tight-fitting rear ocular, recessed glass and a stepped front lens.
    if mk>1:
        for x,s in [(-77,-1),(32,1)]:
            rows=[]
            for dx,r,k in [(-3,10.5,'blued'),(1.3,10.5,'blued'),(2.2,9,'lead'),(2.2,7.8,'lead'),(.15,7,'black')]:
                rows.append(([(x+dx*s,r*cos(t),195.8+s*r*sin(t)) for t in np.arange(16)*pi/8],k))
            h.sweep(rows,None,'glass')
        # Raised longitudinal sight ribs and the dovetail seat.
        for sign in (-1,1):
            h.plate([(-50,214),(-48,217),(15,217),(17,214)],sign*12-1.6,sign*12+1.6,'ridge',.65)
        h.pair([(-49,175),(-42,184),(-1,184),(6,175)],12,19,'blued',1.25)
    else:
        # Raised supports for the rear notch.
        for sign in (-1,1):
            h.plate([(-85,197),(-82,202),(-66,202),(-65,197)],sign*8-3,sign*8+3,'blued',.8)

def guard(h):
    # Bevelled shield, 5 mm of rake inside an 18 mm total envelope.
    def cross(d):
        return [(d-(z-60)*5/160,y,z) for y,z in [(41,220),(-41,220),(-50.9,209),(-50.9,71),
                                                  (-41,60),(41,60),(50.9,71),(50.9,209)]]
    start=len(h.v)
    h.sweep([(cross(47),'shield'),(cross(60),'shield')],'shield','shield')
    h.chamfers.append((start,len(h.v),1.25))
    studs(h)
    first=len(h.v)
    trim(h)
    for i in range(first,len(h.v)):
        X,Y,Z=h.v[i]
        h.v[i]=(X,Y,Z+.019)
    slab(h,[(44,59),(80,59),(88,82),(88,155),(44,158)],22,'frame',2)
    if spec['cables']:
        for j in range(spec['cables']):
            lat=[-11,11][j] if mk==1 else 12
            z=231-6*j
            # A flat run over the shield keeps the insulation clear of the lead.
            if mk>1:
                h.plate([(4,189),(5,198),(21,198),(24,188)],18,27,'clamp',1.3)
            hose(h,[(x,lat if mk==1 else min(23.5,12+max(0,83-x)*.245),v) for x,v in [(89,150),(77-3*j,183-6*j),(76-4*j,208-6*j),(72-5*j,z-6-4*j),(66-4*j,z-2-2*j),
                      (59,z),(43,z),(33,z-2-3*j),(25,215-7*j),(17+j*4,195-5*j),(12+j*6,188)]],3.7 if j==0 else 3.2,'copper' if j else 'cable')

def receiver(h):
    # Full depth breech, 58 mm beam. Leave the shield's own z=60
    # bottom intact and run the receiver sill to +100 mm behind the grip.
    begin=len(h.v)
    end=128 if mk==1 else 120
    slab(h,[(46,170),(35,177),(46-end,177),(-end,146),(-end,84),
            (-100,58),(51,58)],29,'frame',2.4)
    h.pair([(36,144),(45-end,144),(19-end,126),(19-end,99),(36,99)],28,33,'flange' if mk==4 else 'plate',2)
    if mk==1:
        slab(h,[(14,175),(7,200),(-7,200),(-7,175)],6,'lead',1.4)
        slab(h,[(-65,174),(-65,198),(-84,198),(-95,174)],12,'lead',1.6)
    else:
        box(h,-56,6,174,190,14,'black',1.8)
        slab(h,[(28,186),(28,215),(-52,215),(-77,202),(-77,186)],18,'bone' if mk==4 else 'sight',2.4)
        box(h,21,32,180,215,19,'lead',1.4)

    # Raise the lid and sight assembly while holding the sill at the grip datum.
    for i in range(begin,len(h.v)):
        X,Y,Z=h.v[i]
        h.v[i]=(X,Y,Z+.019*max(0,min(1,(Z-.058)/.119)))
    hand(h)

def stock(h):
    index=len(h.v)
    stock_frame(h)
    for i in range(index,len(h.v)):
        X,Y,Z=h.v[i]
        h.v[i]=(X,Y,Z+.019*min(1,max(0,(Z-.038)/.108)))

def stock_frame(h):
    end=128 if mk==1 else 120
    slab(h,[(-254,153),(-254,23),(-266,23),(-275,32),(-275,143),(-269,150)],19.5,'butt',2.3)
    if mk==1:
        turned(h,[(-261,7,'steel'),(-end+9,7,'steel')],139,16)
        hose(h,[(-260,42),(-end+5,91)],6,'steel',10)
        hose(h,[(-212,58),(-212,141)],5.4,'pipe')
        turned(h,[(-191,7,'tape'),(-190,10,'tape'),(-143,10,'tape'),(-141,7,'tape')],139,16)
        return
    a=-end+8
    outline=[(a,142),(a-22,149),(-259,149),(-259,30),(-219,30),(a-40,89),(a,89)]
    if mk==4:
        slab(h,outline,17,'stock',3.6)
        h.pair([(a-37,133),(-246,133),(-246,45),(-220,45),(a-58,98)],16,19,'lug',2.4)
    else:
        slab(h,outline[:4]+[(-232,30),(-232,122),(a-63,122),(a-43,89),(a,89)],17,'stock',2.7)
        slab(h,[(a-33,107),(a-45,89),(-219,30),(-238,30),(-238,52),(a-72,106)],16.8,'stock',2.3)
        turned(h,[(-238,6.5,'pipe'),(a-43,6.5,'pipe')],104,12)
        if mk==3:
            h.pair([(a-31,152),(-251,152),(-251,42),(-225,48),(-225,124),(a-46,124)],15.5,19.5,'lug',2.4)

def section(x,w,lo,hi,r):
    return [(x,y,z) for y,z in [(w,hi-r),(w-r,hi),(-w+r,hi),(-w,hi-r),
                                 (-w,lo+r),(-w+r,lo),(w-r,lo),(w,lo+r)]]

def handle(h):
    # Chamfered bridge with flared saddles keyed into the tube / casing.
    start=2*(spec['origin']-250)+18
    seat=[0,163,191,210,207][mk]
    for x in (start+34,start+148):
        def foot(z,l,w,b):
            return [(x+a,y,z) for a,y in [(l,w-b),(l-b,w),(-l+b,w),(-l,w-b),
                                           (-l,-w+b),(-l+b,-w),(l-b,-w),(l,-w+b)]]
        h.sweep([(foot(z,l,w,b),c) for z,l,w,b,c in [
            (seat-(14 if mk==1 else 5),26,23,6,'boot'),(seat+4,26,23,6,'boot'),
            (seat+12,16,16,4,'bridge'),(234,13,14,4,'boot'),(240,15,16,4,'boot')]])
    h.sweep([(section(start+x,w,lo,hi,4),'rubber') for x,w,lo,hi in
             [(0,16,235,252),(9,20,232,258),(177,20,232,258),(182,17,235,255)]],
            'boot','boot')
    # Rib crowns and bevels catch alternating highlights at grazing angles.
    for i in range(9):
        x=start+22+17*i
        slab(h,[(x-6,257),(x-4,262),(x+4,262),(x+6,257)],16,'rubber',0)

def bipod(h):
    # The armoured palm shoe encloses the rear of the folded Rail Heavy legs.
    slab(h,[(412,78),(398,62),(390,50),(202,50),(197,59),(201,78)],28,
         'steel' if mk==1 else 'fore',1.7)
    h.pair([(195,75),(196,56),(203,51),(216,51),(227,61),(222,75)],26,30,'clamp',1.2)
    for sign in (-1,1):
        def pin(w,r):
            return [(210+r*cos(t),sign*w,63-sign*r*sin(t)) for t in np.arange(10)*pi/5]
        h.sweep([(pin(29,10),'black'),(pin(31.8,8.5),'steel'),(pin(31.8,5),'lead')],None,'slot')
    for side in (-15,15):
        foot=spec['foot']+(0 if side<0 else 17)
        level=34 if side<0 else 43
        rings=[(207,10,62,'frame'),
               (400,10,62,'steel'),(433,10,level,'clamp'),(foot-18,10,level,'blued'),
               (foot-14,14,level,'steel'),
               (foot+5,14,level,'clamp'),(foot+8,11,level,'steel')]
        h.sweep([([(u,v+side,w) for u,v,w in circle(x,r,z,16)],c) for x,r,z,c in rings],None,'blued')

def barrel(h):
    f=spec['front']
    if mk==1:
        # The tube grows from 54 to 67.5 mm. A short neck clears the cage.
        turned(h,[(209,29.5,'steel'),(225,29.5,'steel'),(233,33.75,'steel'),
                  (250,33.75,'steel'),(253,30,'steel'),(277,30,'steel'),
                  (280,33.75,'steel'),(f-25,33.75,'steel')],135,16)
        for side in (-14,14):
            h.sweep([([(u,v+side,z) for u,v,z in circle(x,r,88,10)],c)
                     for x,r,c in [(207,9,'pipe'),(662,9,'pipe'),(666,7,'lead')]],None,'black')
        # Four stepped yokes. Only the rearmost one is over the palm.
        for x in (265,396,530,650):
            def yoke(dx,w,lo,hi):
                p=section(x+dx,w,lo,hi,13)
                if x==265:
                    # High shoulders taper into a 63.4 mm lower saddle.
                    # Below Z 130 the full jaw remains inside the finger limit.
                    v=30 if w<38 else 31.7
                    p[3:]=[(x+dx,-w,142),(x+dx,-v,130),(x+dx,-v,lo+9),
                           (x+dx,-v+9,lo),(x+dx,v-9,lo),(x+dx,v,lo+9),
                           (x+dx,v,130),(x+dx,w,142)]
                    # The section starts at upper +X. Keep the negative
                    # shoulder above the tapered waist on the return run.
                    p.insert(3,(x+dx,-w,hi-13))
                    assert all(p[j][2]>=p[j+1][2] for j in range(3,7))
                return p
            h.sweep([(yoke(dx,w,lo,hi),c) for dx,w,lo,hi,c in [
                (-15,36,75,178,'clamp'),(-12,39,72,181,'bridge'),
                (12,39,72,181,'clamp'),(15,36,75,178,'bridge')]],'clamp','clamp')
        for x,end,z,offset in [(650,530,218,0),(530,396,213,24),(396,265,215,24)]:
            dx=x-end
            curve(h,[(x,offset,175),(x-dx*.29,offset,z),(end+dx*.33,offset,z-5),
                     (end,offset,175)],5,'cable',6,10)
            if end>=396:
                curve(h,[(x,14,81),(x-40,14,54),(end+40,14,54),(end,14,81)],4.3,'copper',5,10)
        curve(h,[(265,0,175),(249,0,200),(227,0,193),(201,0,161)],5,'cable',5,10)
        box(h,358,377,64,96,24,'clamp',1.8)
        # Broader axial band, recessed annular land and a dark bore.
        turned(h,[(f-46,33,'block'),(f-36,42,'block'),(f-4,42,'block'),(f,39,'lead'),
                  (f,24,'block'),(f-4,20,'black'),(f-32,19,'void')],135,16,None,'void')
        return
    tip=f-(55 if mk==2 else 52 if mk==3 else 96)
    def casing(x,w,r,c):
        ring=section(x,w,135-r,135+r,c)
        # Leave at least 1 mm beneath the ceramic cheek. A wider vertical
        # shoulder otherwise intersects the visible rear spine tile.
        if mk>=3 and w>35:
            for j in (0,3):
                u,v,z=ring[j]
                ring[j]=(u,math.copysign(35,v),z)
        if mk==3:
            # Undercut the two bottom cheeks. Leave the strake outside
            # this taper but inside the 32 mm finger envelope.
            for j in (4,7):
                u,v,z=ring[j]
                ring[j]=(u,math.copysign(min(29,abs(v)),v),z)
        return ring
    h.sweep([(casing(x,w,r,c),k) for x,w,r,c,k in
            [(206,30,49,12,'barrel'),(231,30,49,12,'barrel'),
             (239,37,62,15,'bridge'),(265,37,62,15,'shoulder'),(269,35,58,14,'bridge'),
             (tip-12,35,58,14,'barrel'),(tip,32,49,11,'barrel')]])
    if mk==2:
        for x in [400,626]:
            h.sweep([(section(x+dx,w,135-r,135+r,14),'collar') for dx,w,r in
                [(-14,34,55),(-11,39,63),(11,39,63),(14,34,55)]])
        turned(h,[(209,10,'pipe'),(704,10,'pipe'),(707,8,'lead')],63,16,None,'lead')
        for x in [431,670]:box(h,x-8,x+8,49,86,14,'clamp',2)
    if mk in (2,3):
        m=f if mk==2 else f-5
        # The jaws already give MK-3 its 84 mm envelope. Recess the
        # intervening metal so it cannot share a plane with either jaw.
        mw=42 if mk==2 else 40
        assert mk!=3 or mw<42
        h.sweep([(section(x,w,135-r,135+r,c),k) for x,w,r,c,k in
            [(tip-8,34,55,14,'block'),(tip+2,mw,67 if mk==2 else 58,14,'block'),
             (m-4,mw,62 if mk==2 else 55,12,'block'),(m,39,59 if mk==2 else 52,11,'block'),
             (m,23,23,8,'block'),(m-4,20,20,7,'black'),(m-45,19,19,6,'void')]],None,'void')
    if mk>=3:
        for sign in (-1,1):
            coords=([(0,22),(16,60),(54,70),(98,66),(106,34),(34,21)] if mk==3 else
                    [(0,16),(24,45),(72,66),(128,66),(144,56),(108,18)])
            slab(h,[(f-x,135+sign*z) for x,z in coords],42,'bone',2.4)
        if mk==4:
            turned(h,[(tip-8,34,'black'),(tip+5,41,'block'),(tip+22,41,'block'),(tip+27,36,'black'),(f-10,26,'void'),(f-10,17,'inner'),
                      (f-52,17,'void')],135,16,None,'void')
        stop=f-(118 if mk==3 else 164)
        n=spec['plates']
        pitch=(stop-222)/n
        for i in range(n):
            x=222+i*pitch
            def point(t,z):return (x+t-(z-168)*8/39,z)
            if mk==4:
                back=0 if i==0 else 6
                lip=pitch-1 if i==n-1 else pitch+5
                outline=[point(0,168),point(0,187)]
                if back:outline.extend([point(back,187),point(back,207)])
                else:outline[-1]=point(0,207)
                outline.extend([point(lip,207),point(lip,188)])
                if i<n-1:outline.extend([point(pitch-1,188),point(pitch-1,168)])
                else:outline[-1]=point(lip,168)
            else:
                outline=[point(0,168),point(0,210),point(pitch-1,210),point(pitch-1,168)]
            # Broken outer corner on the forward tile, full-depth silhouette.
            if i==n-1:
                outline[-2:-1]=[point(pitch-17,207 if mk==4 else 210),
                                point(pitch-9,201),point(pitch-1,199)]
            slab(h,outline,36.5,'dorsal',1.75)
        if mk==3:
            # Slotted ceramic shoe, with the upper lip above the casing rebate.
            slab(h,[(218,69),(f-168,69),(f-124,102),(218,102)],31.8,'ceramic',2)
        else:
            slab(h,[(224,51),(f-228,51),(f-192,84),(224,84)],30,'fore',1.8)
    if mk==2:box(h,215,377,73,87,21,'clamp',1.4)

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
    # All marks use the same world-space stencil and seeded finish.
    a=abs(y)
    rgb=palette[kind].copy()
    def k(key):return kind==keys.index(key)
    def dye(mask,col):rgb[mask]=col
    def rect(u,v,w,h):return (abs(u)<w/2)&(abs(v)<h/2)
    def pin(mask,u,v,r=3):
        q=np.hypot(u,v)
        dye(mask&(q<r+1.35),(152,151,151))
        dye(mask&(q<r+.55),(33,33,38))
        dye(mask&(q<r-.7),(83,80,78))
        dye(mask&(q<r-.9)&(abs(u+.46*v)<.66),(23,22,25))
    dark=(8,7,10); mid=(53,49,46)
    r=spec['sphere'];R=spec['cage']
    theta=np.arctan2(z-135,140-x)
    rad=np.hypot(z-135,140-x)
    lit=k('light')
    crownDist=(abs(x-140)-(z-135))/math.sqrt(2)
    lit|=(k('crown')&(crownDist<=10))|k('slit')|k('roof')
    for deg,width in spec['arcs']:
        lit|=k('rim')&(np.cos(theta-math.radians(deg))>=cos(math.radians(width/2)))
    innerLine=(k('rim')&(rad<r-.7))|(k('light')&(a<17.3))|(k('crown')&(crownDist<2.3))
    if mk==4:
        u=(140-x)*cos(.30)+(z-135)*sin(.30)
        v=(z-135)*cos(.30)-(140-x)*sin(.30)
        innerLine|=k('slit')&(abs(u)<19*(1-(v/60)**2)+2.3)
        innerLine|=k('roof')&(abs(x-140-10*y/35)<15*(1-(y/35)**2)+2.3)
    for j in range(mk):
        lit|=k('window')&rect(x-141,z+2+j*21,32,8.5)
    dye(k('window')&((abs(x-141)>21)|(abs(z+25)>36)),(62,60,67))
    dye(k('rim')&~lit,(28,25,37))
    jaw=k('jaw')|k('paw')
    if mk<4:
        rel=(theta-(pi/6 if mk==3 else 0)+pi/spec['jaws'])%(2*pi/spec['jaws'])-pi/spec['jaws']
        u=rad*np.sin(rel)
        dye(jaw&rect(u,rad-(r+18),9,13),(96,91,82) if mk>1 else (72,70,72))
        dye(jaw&rect(u,rad-(r+18),6,10),mid)
    for t in np.arange(8)*pi/4+pi/8:
        pin(k('cage'),x-140+(R-5)*cos(t)/cos(pi/8),z-135-(R-5)*sin(t)/cos(pi/8),2.6)
    if mk==4:
        mask=k('seal')&(a>29)
        dye(mask&(rad>50)&(rad<56)&(abs(np.cos(theta-.30))>.70),(86,80,73))
        for t in (1.07,-1.07,pi-1.07,pi+1.07):
            pin(mask,x-140+59*cos(t+.30),z-135-59*sin(t+.30),2.5)
    dx=x+(z-60)*5/160
    side=k('shield')&(a>50)
    dye(side&(dx>56.5),(164,164,168))
    dye(side&(dx<49),(58,57,62))

    # Back of the shield has a stepped rebate and four captive screw heads.
    face=k('shield')&(a<51)
    dye(face&((a>43)|((abs(z-140 )>71)&(a<41))),(61,60,68))
    dye(face&((abs(a-42)<1.1)|(abs(abs(z-140)-70)<1.1)),(151,149,150))
    for zz in [82,198]:pin(face,a-34,z-zz,3.8)
    end=128 if mk==1 else 120
    # Register stencils to the stock and the raised action before painting.
    lid=k('plate')|k('flange')|k('frame')|k('sight')|(k('bone')&(x<45))
    z=z.copy()
    z[lid]-=19*np.clip((z[lid]-58)/138,0,1)
    z[k('stock')|k('lug')]-=19*np.clip((z[k('stock')|k('lug')]-38)/127,0,1)
    q=k('plate')|k('flange')
    dye(q&rect(x-3,z-121,51,23),(57,55,59) if mk!=4 else (103,97,86))
    dye(q&rect(x-3,z-121,49,20),(39,37,42) if mk!=4 else (83,78,73))
    pin(q,x+end-43,z-135);pin(q,x+end-27,z-108)
    dye(k('frame')&(z>154)&(z<166)&(x>32-end+.9*(z-154)),(62,62,69))
    for j in range(4):
        u=x-33+14*j+.28*(z-80)
        dye(k('frame')&rect(u,z-75,8,18),dark)
        dye(k('frame')&rect(u,z-67,8,2),(99,95,90))
    for j in range(3):dye(k('frame')&rect(x+end-43-9*j,z-80,6,2.6),(155,144,122))
    dye(k('butt')&(np.mod(z,10)<3)&(x<-259),dark)
    dye(k('tape')&(np.mod(x+.2*z,12)<2),dark)
    dye(k('stock')&rect(x+173,z-138,146,5),(61,58,65))
    for i in range(3):
        if mk==3:dye(k('lug')&rect(x+238,z-106+i*16,15,7),mid)
        if mk==4:dye(k('lug')&rect(x+218-i*22,z-100+i*4,11,45+i*8)&(z>76+.65*(x+218)),mid)
    if mk>=2:
        # Serrations on the spine of the recoil pad and upper cheek rail.
        dye(k('stock')&(up>.92)&(abs(y)<10)&(x<-144)&(x>-248),(17,16,19))
        dye(k('stock')&(up>.92)&(abs(y)<9)&(x<-144)&(x>-248)&(np.mod(x,13)<2.7),(72,68,73))
    if mk==3:
        pin(k('lug'),x+238,z-58);pin(k('lug'),x+119,z-139)
    # Grip chequering, heel grooves and the trigger housing seam.
    u=x-.47*z
    grip=k('poly')&(z<-6)&(abs(u+4)<17)
    dye(grip,(53,51,53))
    dye(grip&(np.mod(z+.1*x,12)<3.8),dark)
    dye(grip&(np.mod(z+.1*x,12)>10),(77,73,71))
    pin(k('poly'),x-8,z-39)
    optic=k('sight')|(k('bone')&(x<45))
    dye(optic&(z>198)&(z<206)&(x<13)&(x>-65+.95*(z-198)),mid if mk==4 else dark)
    dye(optic&(up>.9)&rect(x+14,y,55,14),mid if mk==4 else dark)
    pin(optic,x+65,z-194,2.4)
    for xx in (265,396,530,650):
        for zz in (84,171):pin(k('clamp'),x-xx,z-zz,3.2)
    for xx in (400,626):
        dye(k('collar')&(abs(x-xx)<3),(102,93,78))
        for zz in (91,179):pin(k('collar'),x-xx,z-zz,2.5)
    f=spec['front']
    dye(k('barrel')&rect(x-483,z-155,535,18),(63,60,67))
    dye(k('barrel')&(abs(z-164)<1.3)&(x>229)&(x<715),(96,91,97))
    dye(k('barrel')&(abs(z-106)<1.25)&(x>229)&(x<715),(76,73,81))
    dye(k('barrel')&rect(x-483,z-115,535,24),dark)
    dye(k('barrel')&(up>.95)&(a<8),(23,22,26))
    dye(k('barrel')&(up>.95)&(abs(a-10)<1.4),(86,84,86))
    dye(k('block')&(abs(x-f+35)<3.4),(42,41,46))
    dye(k('block')&(x>f-24)&((mk!=1)|((x<f-4)&(a>24)))&(abs(z-135)<14-.29*(f-x)),(6,6,8))
    if mk in (2,3):
        dye(k('block')&(x>f-28)&(abs(z-135)<24-.38*(f-x)),(3,3,5))
    if mk==1:
        dye(k('block')&(x>f-17)&(x<f-4)&(a>24)&(abs(z-135)<18-.35*(f-x)),(2,2,3))
    for zz in [92,148]:pin(k('block'),x-f+43,z-zz)
    if mk>=3:
        pitch=(f-(118 if mk==3 else 164)-222)/spec['plates']
        u=(x-222+4+.205*(z-188))%pitch-pitch/2
        stud=u
        if mk==4:
            # Seam follows the overlap. Bolt heads stay on one continuous datum.
            stud=(u+pitch/2-3)%pitch-pitch/2
            u=(u+pitch/2-np.where(z>187,6,0))%pitch-pitch/2
        dye(k('dorsal')&(abs(u)>pitch/2-1.6)&((mk==3)|((x>223)&(x<f-165))),(61,56,52))
        pin(k('dorsal'),stud,z-188,2.5)
        dye(k('dorsal')&(up>.93)&(abs(y)<8)&(abs(u)<pitch*.38),(104,97,86))
        dye(k('dorsal')&(up>.93)&(abs(y)<6)&(abs(u)<pitch*.35),(72,69,67))
        for j in range(4):
            dye(k('ceramic')&rect(x-f+192+28*j+.34*(z-84),z-84,18,12),dark)
        if mk==3:pin(k('bone'),x-f+59,abs(z-135)-47,3)
        else:dye(k('bone')&rect(x-f+78,abs(z-135)-34-.16*(f-x-78),64,9),(103,96,81))
    dye(k('fore')&(z>59)&(z<66)&(x>221)&(x<380),(22,21,25))
    top=k('rubber')&(z>231)
    dye(top&(a>13)&(abs(z-251)<3.7),dark)
    dye(top&(up>.9)&(a<10)&(abs(x-2*(spec['origin']-205)+18)<77),(49,47,51))
    dye(top&(z>=257)&(z<259)&(a<16),dark)
    for xx in (2*(spec['origin']-250)+18+14,2*(spec['origin']-160)+18-12):
        pin(top&(a>13),x-xx,z-251,2.7)
    for j in range(7):
        dye((k('fore')|k('steel'))&(a>26)&rect(x-244-j*19,z-64,11,7),dark)
    # Stencils are defined separately from the albedo. Subdue ink and
    # fasteners without tinting exposed ceramic or lifting the gunmetal.
    bone=np.isin(kind,[keys.index(t) for t in ('ceramic','jaw','flange','seal','dorsal','lug','bone','collar')])
    ink=(rgb!=palette[kind]).any(1)
    rgb[ink&~bone]*=.57
    rgb[ink&bone]*=.77
    if mk==1:dye(k('frame')&(up>.95)&rect(x+37,y,41,12),(12,11,14))
    # A recessed dark key and scuffs follow the top joint of each tile.
    if mk>=3:
        seam=pitch/2-abs(u)
        rgb*=1-(.46*k('dorsal')*np.exp(-np.maximum(seam,0)/3.2))[:,None]
        rgb*=1-(.56*k('bone')*np.exp(-np.maximum(f-x,0)/28)*
                (.56+.44*np.cos(.17*y+.2*z)**2))[:,None]
    # Matte replacement tile, soot at the broken lip and an indexed shoulder.
    if mk>=3:
        tile_id=np.floor((x-222+(z-168)*8/39-(6 if mk==4 else 0))/pitch)
        rgb[k('dorsal')&(tile_id==3)]*=.74
        rgb[k('dorsal')&(x>222+5*pitch-25)&(z>198)]*=.83
    dye(k('shoulder')&(abs(x-247)<2.2),(12,11,15))
    dye(k('shoulder')&(abs(x-260)<1.6),(59,55,60))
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
    # Local broken lead glints, leaving the broad faces at the rifle values.
    edge=k('arris')|(top&(up>.45)&(a>15)&(z>253)&(z<259))
    rgb[edge]=(np.clip(93+9*broken[edge]+grain[edge]*2,60,114)[:,None]*[1,.965,1.015])
    rgb[edge&(broken>2.1)]*=.57
    # Soft bleed outside the light guides lives only in the diffuse.
    if mk<4:
        near=np.zeros(len(x),bool)
        for deg,width in spec['arcs']:
            near|=(np.cos(theta-math.radians(deg))>=cos(math.radians(width/2)))
        fade=(k('inner')&near&(rad>r+7))*np.exp(-np.maximum(0,rad-r-8)/4)
    else:
        d=abs((140-x)*cos(.30)+(z-135)*sin(.30))-19*(1-(((z-135)*cos(.30)-(140-x)*sin(.30))/60)**2)-10
        fade=(k('seal')&(a>38))*np.exp(-np.maximum(0,d)/3)
        rgb*=1-(.52*k('seal')*(a>37)*np.exp(-np.maximum(0,d)/7))[:,None]
    fade+=k('cage')*(z>135)*np.exp(-np.maximum(a-25,0)/2-np.maximum(crownDist,0)/6)*(rad>R-3)
    rgb+=fade[:,None]*[24,21,36]
    if mk==4:
        # Machined seams and paired locking pins around the crown shutters.
        head=k('seal')&(z>220)
        dye(head&(abs(x-140)>26)&(abs(y)<17),(69,65,57))
        pin(head,abs(x-140)-23,y,2.4)
    dye(k('void'),(0,0,0))
    dye(lit,(9,8,13))
    return np.clip(rgb,0,180),np.where(lit,np.where(innerLine,2,1),0)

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
    # Keep even antialiased boundary texels dark below additive emission.
    rgb[np.isin(bins,np.unique(bins[lit>0]))]=(9,8,13)
    img=atlas_image('_d',rgb,bins,counts,ao)
    mat,bsdf=material('m_'+NAME)
    bind_texture(mat,bsdf,img)
    assert lit.any()
    if lit.any():
        emission=atlas_image('_e',np.array([[0,0,0],[156,147,190],[204,197,230]],float)[lit.astype(int)],bins,counts)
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
    assert 0 < sum(tri_count(o) for o in objects) <= 6500
    for o in objects:
        assert o.data.has_custom_normals and all(len(p.vertices)==3 for p in o.data.polygons)
    coords=np.array([v.co[:] for o in objects for v in o.data.vertices])
    w,l,h=np.round(np.ptp(coords,axis=0),6)
    meta=dict(name='AntiMatter Heavy MK-%d'%mk,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in ['_d','_e']],
              material='m_'+NAME,reference='../refs/xo_antimatter_heavy_mk%d_x3.png'%mk)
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
        S.render.resolution_x=1250 if DRAFT else 1750
        S.render.resolution_y=round(S.render.resolution_x*height/span)
        S.render.filepath=str(tmp/(NAME+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)

    mid=(0,(275-spec['front'])/2000,.078)
    take('side',(1,0,0),.428,mid,1.16)
    if not NAME.endswith('_before'):
        take('top',(0,0,1),.18,mid,1.16)
        take('iso',(1,-.77,.57),.52,mid,1.024)
    take('battle',(1,.64,math.hypot(1,.64)*math.tan(math.radians(48))),.68,mid,1.06)

def build(mark):
    global mk,spec,NAME,objects,uv
    mk=mark;spec=MARKS[mk];NAME='antimatter_heavy_mk%d_v2'%mk
    for ob in list(S.objects):bpy.data.objects.remove(ob,do_unlink=True)
    body=Hull()
    for part in (receiver,stock,guard,chamber,barrel,bipod,handle):part(body)
    objects=[body.build(NAME.removesuffix('_v2'))]
    if mk<4:
        clip=Hull();cell(clip)
        objects.append(clip.build(NAME.removesuffix('_v2')+'_mag'))
    for obj in objects:
        strip_buried(obj)
        # Clip candidate faces in the YZ plane. The entire gun is narrower than the box.
        pts=np.array([v.co[:] for v in obj.data.vertices])
        tri=pts[np.array([p.vertices[:] for p in obj.data.polygons])]
        suspect=((tri.min(1)<[.06,-.19,.047])&(tri.max(1)>[-.06,-.38,-.05])).all(1)
        for face in tri[suspect]:
            cut=list(face)
            for i,edge,sgn in [(1,-.19,-1),(1,-.38,1),(2,.047,-1),(2,-.05,1)]:
                result=[]
                for a,b in zip(cut,cut[1:]+cut[:1]):
                    if (a[i]-edge)*sgn>0:result.append(a)
                    if (a[i]-edge)*(b[i]-edge)<0:result.append(a+(b-a)*((edge-a[i])/(b[i]-a[i])))
                cut=result
            assert not cut, ('face enters left-hand box',face)
        assert not any(abs(v.co.x)<.06 and -.38<v.co.y<-.19 and -.05<v.co.z<.047 for v in obj.data.vertices)
    print('TOTAL',mk,sum(tri_count(o) for o in objects),flush=True)
    if '--count' in sys.argv:return
    if DRAFT:
        NAME+='_draft'
        for key in ('light','rim','slit','roof'):
            sh=paints[keys.index(key)].node_tree.nodes.get('Principled BSDF')
            sh.inputs['Emission Color'].default_value=(*linear([156,147,190]),1)
            sh.inputs['Emission Strength'].default_value=.82
    else:
        assert sum(tri_count(o) for o in objects)<=6500
        uv=unwrap()
        publish()
    boards()
    # Optional reuse of the original production Cycles tiles. V1 and v2
    # use identical lights, sample settings, pixel dimensions and cameras.
    if not DRAFT and '--reuse-before' in sys.argv:
        for v in ('side','battle'):
            p=tmp.parent/(NAME.removesuffix('_v2')+'_'+v+'.png')
            if p.exists() and p.stat().st_mtime>=(ROOT/'models'/(NAME.removesuffix('_v2')+'.blend')).stat().st_mtime:
                shutil.copyfile(p,tmp/(NAME+'_before_'+v+'.png'))
    if not DRAFT and ('--reuse-before' not in sys.argv or not all((tmp/(NAME+'_before_'+v+'.png')).exists() for v in ('side','battle'))):
        # Re-light the actual first release in the identical studio. Use a
        # separate output prefix, never resave the original scene.
        for ob in list(S.objects):bpy.data.objects.remove(ob,do_unlink=True)
        old='antimatter_heavy_mk%d'%mk
        with bpy.data.libraries.load(str(ROOT/'models'/(old+'.blend')),link=False) as (available,loaded):
            loaded.objects=[k for k in available.objects if k in (old,old+'_mag')]
        assert len(loaded.objects)==(1 if mk==4 else 2)
        for obj in loaded.objects:S.collection.objects.link(obj)
        NAME+='_before'
        boards()

for mark in marks:build(mark)
