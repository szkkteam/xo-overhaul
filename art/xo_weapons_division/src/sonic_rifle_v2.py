"""Sonic rifle family, review pass v2. Run from repository root with Blender 5.3:
blender -b --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/sonic_rifle_v2.py
Optional -- --mark 1, --draft, --count, --skip-grip or --sheets-only.
Hull, joint atlas packer, CPU AO and export adapted from mag_rifle_v2.
All modelling dimensions in mm: longitudinal x forward, lateral y left, z up.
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
S.cycles.samples=3 if DRAFT else 6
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
from mathutils.geometry import tessellate_polygon
COL=dict(olive='706e4b',drab='52523b',dark='393a2d',cheek='76744f',steel='a4a6a4',
         shell='4d5051',well='25272a',black='111214',plate='858785',slot='101114',
         pad='232426',frame='605f45',rib='3e4040',cell='252729',array='27282a',
         poly='222325',rubber='171819',blued='343735',mag='636667',press='393c3d',
         fore='54533c',scope='51513b',shoe='484839',lip='909291',sight='414343',
         rail='454748',glass='1c2425',trim='6d6d50',amber='572d0c',stem='383933',
         cap='545858',flute='111315',ledge='858889',tab='757978',inlay='414645',
         lens='472107',bezel='0b0c0d',shade='383b3c')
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
def cut_cap(bm,face):
    """Replace the top quad with a continuous depressed panel and two blind flutes."""
    z=face.calc_center_median().z*1000
    f=spec['front']
    def loop(points,d):
        return [bm.verts.new(world(x,y,z-d)) for x,y in points]
    def add(vertices,key):
        p=bm.faces.new(vertices)
        p.material_index=keys.index(key)
    def join(a,b,key):
        for i in range(len(a)):
            add([a[i-1],a[i],b[i],b[i-1]],key)
    outer=list(face.verts)
    start=min(range(4),key=lambda i:outer[i].co.x-outer[i].co.y)
    outer=outer[start:]+outer[:start]
    bm.faces.remove(face)
    w=spec['width']/2
    # Leave space for four fasteners on the land around the pocket.
    a=box(f-55,-w+12,f-12,w-12)
    b=box(f-53.2,-w+13.8,f-13.8,w-13.8)
    c=box(f-52.6,-w+14.4,f-14.4,w-14.4)
    rim=loop(a,0);wall=loop(b,1.8);bed=loop(c,2.4)
    join(outer,rim,'lip');join(rim,wall,'rib');join(wall,bed,'black')
    rings=[c];vs=bed[:]
    for xc in (f-41,f-26):
        tr=slot(xc-6.8,-w+20,xc-.6,w-20,7.4)
        rings.append(tr[::-1])
        edge=loop(tr,2.4)
        vs+=edge[::-1]
        inner=loop(inset(tr[::-1],.95)[::-1],3.4)
        floor=loop(inset(tr[::-1],1.2)[::-1],5.4)
        join(edge,inner,'ledge');join(inner,floor,'well');add(floor,'flute')
    tris=tessellate_polygon([[Vector(v) for v in q] for q in rings])
    assert len(tris)==14
    for tri in tris:
        a,b,c=[vs[i] for i in tri]
        add([a,b,c] if (b.co-a.co).cross(c.co-a.co).z>0 else [a,c,b],'cap')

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
        bm.normal_update()
        if not name.endswith('_mag'):
            caps=[p for p in bm.faces if p.material_index==keys.index('lip') and
                  p.normal.z>.999 and p.calc_area()>.002 and p.calc_center_median().z>.15]
            assert len(caps)==1 and len(caps[0].verts)==4
            cut_cap(bm,caps[0])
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

def box(a,b,c,d,r=0):
    if not r:return [(a,b),(c,b),(c,d),(a,d)]
    return [(a+r,b),(c-r,b),(c,b+r),(c,d-r),(c-r,d),(a+r,d),(a,d-r),(a,b+r)]

# Finished icons are centred after drawing. Translate original coordinates into their
# final frames, with explicit overrides at the barrel axis, butt and hand contacts.
MARKS={
  1:dict(front=595,x0=363,dx=-25,dy=3,back=437,half=61,width=80,grooves=5,cells=(5,4),irons=True,lower=False),
  2:dict(front=627,x0=370,dx=-17,dy=9,back=447,half=70,width=85,grooves=6,cells=(7,6),irons=False,lower=False),
  3:dict(front=657,x0=378,dx=-9,dy=9,back=458,half=76,width=90,grooves=8,cells=(8,7),irons=False,lower=True)
}
def F(u):return (spec['x0']-spec['dx']-u)*1.9
def Z(v):return 120+(91-spec['dy']-v)*1.9
def profile(pts):return [(F(u),Z(v)) for u,v in pts]
def slab(h,pts,w,k,b=1.6):h.plate(profile(pts),-w/2,w/2,k,b)
def pair(h,pts,a,b,k,r=1.1):h.pair(profile(pts),a,b,k,r)
def cw(p):
    return p[::-1] if sum(a*d-b*c for (a,b),(c,d) in zip(p,p[1:]+p[:1]))>0 else p
def inset(p,r):
    # Offset a clockwise polygon by intersecting consecutive parallel edge lines.
    e=[(Vector(b)-Vector(a)).normalized() for a,b in zip(p,p[1:]+p[:1])]
    return [tuple(Vector(v)+Vector((u.y+w.y,-u.x-w.x))*(r/(1+u.dot(w))))
            for v,u,w in zip(p,e[-1:]+e[:-1],e)]
def panel(h,p,w,k,bevel,details):
    """Prismatic shell with continuous bevel and genuine machined pockets.
    Each pocket is a contour and a sequence (inset, depth, wall paint), then floor."""
    p=cw(p)
    edge=inset(p,bevel)
    h.sweep([([(x,y,z) for x,z in loop],k) for loop,y in
             [(edge,-w),(p,-w+bevel),(p,w-bevel),(edge,w)]])
    # Share vertices with rim on welding. Keep aperture boundary edges unsplit.
    loops=[edge]+[cw(q)[::-1] for q,_,_ in details]
    tris=tessellate_polygon([[Vector(v) for v in q] for q in loops])
    assert len(tris)==sum(map(len,loops))+2*len(details)-2
    for s in [-1,1]:
        def ring(q,d=0):return h.ring([(x,s*(w-d),z) for x,z in q])
        ids=ring([v for q in loops for v in q])
        for tri in tris:
            a,b,c=[ids[j] for j in tri]
            va,vb,vc=map(Vector,(h.v[a],h.v[b],h.v[c]))
            h.face([a,b,c] if (vb-va).cross(vc-va).x*s>0 else [a,c,b],k)
        for q,steps,base in details:
            p=cw(q)
            if s<0:p=p[::-1]
            a=ring(p)
            for radius,depth,wall in steps:
                b=ring(inset(p,radius*s),depth)
                h.band(a,b,wall);a=b
            if base!='plate':
                h.face(a,base)
                continue
            # Recess the service window into the actual plate surface on each side.
            length=178*(.17+.05*mk)
            aperture=cw(profile(box(283.5,75.8,288.5+length,81.9)))
            if s<0:aperture=aperture[::-1]
            outer=inset(p,steps[-1][0]*s)
            rim=ring(aperture,1.4)
            ids=a+rim[::-1]
            window_tris=tessellate_polygon([[Vector(v) for v in poly] for poly in (outer,aperture[::-1])])
            assert len(window_tris)==10
            for tri in window_tris:
                i,j,l=[ids[t] for t in tri]
                x,y,z=map(Vector,(h.v[i],h.v[j],h.v[l]))
                h.face([i,j,l] if (y-x).cross(z-x).x*s>0 else [i,l,j],'plate')
            for size,depth,key in [(1.2,2.45,'shade'),(1.6,3.55,'bezel'),(3.0,3.55,'bezel')]:
                inner=ring(inset(aperture,size*s),depth)
                h.band(rim,inner,key);rim=inner
            h.face(rim,'lens')
def pocket(q,paint='slot',depth=4,r=1.35):
    return (q,[(r,1,'rib'),(r+.35,depth,'well')],paint)
def slot(a,b,c,d,slant=0):
    return [(a+slant,b),(c+slant,b),(c,d),(a,d)]

def screw(h,x,z,w,r=4.2):
    # Captive, countersunk fastener. The seating ring and dark socket catch oblique light.
    for s in (-1,1):
        rings=[]
        for d,rad,k in [(-.2,r,'well'),(.8,r,'rib'),(1.7,r-.95,'steel'),
                        (1.7,r-1.6,'rib'),(.9,r-2.2,'black')]:
            rings.append(([(x+rad*sin(j*pi*s/5),s*(w+d),z+rad*cos(j*pi*s/5)) for j in range(10)],k))
        h.sweep(rings,None,'well')

def hardware(h):
    for u,v in [(262,76),(262,92)]:
        screw(h,F(u),Z(v),29)
    f=spec['front'];w=spec['width']/2
    for s in [-1,1]:
        for dx in (19,45):screw(h,f-dx,120+s*(spec['half']-6.5),w-1.7,4.7)
    # Serrated rubber face of the recoil pad, kept inside the 280 mm butt plane.
    for i in range(11):
        z=Z(132)+i*10.4
        h.plate([(-276,z),(-280,z+.8),(-280,z+6.6),(-276,z+7.4)],-21.5,21.5,'rubber',.9)

def stock(h):
    # The butt is fixed at -280, with a swept comb and moulded sling pocket.
    B=-261; T=Z(69); L=Z(134)
    p=[(F(425),Z(74)),(F(446),Z(70)),(B,T),(B,L),(-218,L),
       (F(454),Z(108)),(F(425),Z(104))]
    panel(h,p,21.5,'drab',4.3,[
        ([(F(466),Z(89)),(-246,Z(88)),(-246,L+16),(-220,L+16),(F(468),Z(102))],
         [(2.6,2.4,'dark'),(3.2,4.2,'well')],'poly')])
    h.pair([(F(448),Z(71)),(-257,T-1),(-257,Z(82)),(F(456),Z(83))],20,23,'cheek',1.7)
    h.plate([(-258,T+5),(-274,T+2),(-277,T-7),(-277,L+3),(-274,L-6),(-258,L-6)],-24,24,'pad',3.3)
    h.plate([(-255,T),(-261,T),(-261,L),(-255,L)],-22,22,'black',1.1)
    pair(h,[(429,77),(442,74),(440,102),(429,101)],20,23.5,'trim',1.8)

def receiver(h):
    # Coordinates are from son_recv in rail_sonic, prior to icon centring.
    p=profile([(254,64),(260,58),(406,58),(432,74),(432,107),(422,119),
               (307.4,119),(296.7,110.5),(254,110.5)])
    cuts=[pocket(profile(slot(375+i*11.57,74.5,380.7+i*11.57,88,4)),depth=5,r=1.05) for i in range(4)]
    plate=[(271.8,72.6),(353.7,72.6),(362.6,78.7),(362.6,89.7),(353.7,94.6),(271.8,94.6)]
    cuts.append((profile(plate),[(1.4,1.3,'dark'),(2.8,3.8,'black'),(5,1.4,'steel')],'plate'))
    panel(h,p,29,'olive',4.4,cuts)
    # A shallow stamped recess on each charging tab. Leave the buried base open.
    for sign in (-1,1):
        p=cw(profile([(398,64),(402,59),(418,65.6),(414,69.8)]))
        if sign<0:p=p[::-1]
        h.sweep([([(x,sign*t,z) for x,z in inset(p,off*sign)],col) for off,t,col in
                 [(0,27.5,'tab'),(0,31,'tab'),(.85,32,'tab'),(2.15,32,'tab'),
                  (2.8,31.25,'well')]],None,'inlay')
    # Flush pivot, short stamped selector and a return seam above the trigger.
    h.pair([(-22,31),(-12,39),(48,39),(62,32),(48,25),(-12,25)],19.6,22,'blued',1.5)
    h.pair([(6,28),(15,36),(38,34),(38,30),(15,28)],21.6,23.8,'plate',.95)
    screw(h,-10,32,22,4.5)
    # Lower action adapts the icon to the unshifted Division trigger and hand.
    h.plate([(-33,Z(115)),(105,Z(115)),(96,36),(79,16),(15,16),(-23,22)],-20,20,'dark',2.6)
    h.plate([(85,Z(115)),(175,Z(106)),(175,46),(165,38),(91,38)],-23,23,'drab',2.5)
    h.plate([(86,47),(175,47),(175,37),(86,37)],-24,24,'blued',1.5)
    slab(h,box(272,55,392,59,1),30,'dark',1.4)
    for i in range(17):
        u=274+7*i
        slab(h,box(u,51,u+4,55.8),32,'rail',1.15)
    if spec['irons']:
        slab(h,[(280,53),(283,39),(288,39),(292,53)],11,'sight',1.4)
        for s in [-1,1]:
            a,b=sorted((7*s,15*s))
            h.plate(profile([(376,53),(377,40),(389,40),(391,53)]),a,b,'sight',1.5)
        slab(h,box(376,48,391,53),29,'rib',1.3)
    else:
        for u in (308,364):slab(h,box(u,43,u+9,54,1.5),23,'rib')
        panel(h,profile([(296,29),(370,29),(384,36),(384,46),(296,46)]),15,'scope',2.5,
              [pocket(profile([(310,33),(368,33),(376,38),(310,38)]),'dark',2.2,1)])
        slab(h,box(292,27,301,48),35,'sight',2.5)
        slab(h,box(291,30,293,45),27,'glass',1.1)
        slab(h,box(383,37,385,45),22,'glass',.9)

def hand(h):
    # Raked grip, flared toe, open trigger bow and swept trigger.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,20),(71,19),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],-5,5,'black',1.25)

    grip=[(395,87),(390,64),(382,50),(178,50),(173,56),(173,85)]
    panel(h,grip,27,'fore',1.8,[pocket(slot(a,70,a+6,56,-4),'dark',2.7,.85) for a in range(296 if mk==3 else 266,366,15)])

def magazine(h):
    # Removable pressed magazine, including both long pressed recesses.
    def m(t,z):return 161-65*t+(56-z)*.12,z
    panel(h,[m(0,55),m(1,55),m(1,-43),m(0,-43)],16,'mag',2.5,
        [([m(t,34),m(t+.15,34),m(t+.15,-7),m(t,-7)],[(1.8,2,'rib'),(2.35,2.7,'press')],'press') for t in (.15,.405)])
    h.plate([(179,-39),(96,-39),(97,-51),(180,-51)],-17.5,17.5,'shoe',1.7)

def emitter(h,front,back,z,half,width,low=False):
    # Forward-facing annular loft folds inward at the mouth, ending in a recessed grille.
    w=width/2; r=half-4; step=8 if low else 19
    def rim(x,a,b,c):
        return [(x,y,z+t) for y,t in box(-a,-b,a,b,c)]
    rows=[]
    for x,a,b,c,col in [(back,w-9,r-step,4,'rib'),(back+step,w-3,r,7,'shell'),
          (front-27,w-3,r,7,'shell'),(front-23,w-6,r-3,6,'rib'),
          (front-21,w-6,r-5,6,'black'),(front-19,w-4,r-6,5,'shell'),
          (front-10,w-4,r-6,5,'rib'),(front-8,w-6,r-8,5,'steel'),
          (front-8,w-10,r-11,4,'rib'),(front-12,w-12,r-13,3,'well'),
          (front-26,w-12,r-13,3,'black')]:
        rows.append((rim(x,a,b,c),col))
    h.sweep(rows,'rib','array')
    # Cast cheek frames stand above the outside skin. The field sits back from the rim.
    A=back+step+2;B=front-27.5; R=half-(8 if low else 18)
    outer=box(A,z-R,B,z+R,3 if low else 6)
    border=3.1 if low else 6.1
    for s in [-1,1]:
        p=cw(outer)
        if s<0:p=p[::-1]
        rings=[]
        for delta,side,col in [(0,w-3.5,'dark'),(0,w-1.6,'dark'),(1.4,w,'frame'),
                   (border-1.35,w,'frame'),(border,w-1.15,'dark'),(border+(.65 if low else 1.65),w-2.75,'black')]:
            rings.append(([(x,s*side,t) for x,t in inset(p,delta*s)],col))
        h.sweep(rings,None,'cell')
    for s in [-1,1]:
        length=67 if not low else 66
        H=10 if low else 20
        h.plate([(front-d,z+s*(half+3-t)) for d,t in
                 [(0,0),(length,0),(length-11,H),(6,H),(0,H*.59)]],-w+1.7,w-1.7,'lip',1.75 if low else 2.6)

def forward(h):
    f=spec['front'];b=spec['back']
    emitter(h,f,b,120,spec['half'],spec['width'])
    if spec['lower']:
        h.plate([(617,49),(428,49),(428,26),(617,26)],-29,29,'drab',2.8)
        emitter(h,626,412,13,26,71,True)
    # Shallow segmented spine visible from the tactical camera.
    h.plate(box(b+24,120+spec['half']-5,f-63,120+spec['half']-1.2),-19,19,'rib',1.3)
    # Louvered resonator. No open gaps through to the other side.
    a=F(254)-4;c=b+5;n=spec['grooves'];pitch=(c-a-29)/n
    p=box(a,77,c,163,6)
    grooves=[pocket(slot(a+14+pitch*(i+.22),145,a+14+pitch*(i+.76),88,-6),'slot',6,1.55)
             for i in range(n)]
    panel(h,p,28,'shell',5,grooves)
    h.plate(box(a+10,162,c-10,166),-17,17,'rib',1.35)
    for e in [a+3,c-4]:
        h.plate(box(e-5,76,e+5,164,3),-29.8,29.8,'rib',1.5)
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
            scale=.82
            if role in ('cell','array'):scale=2.1
            elif role in ('tab','inlay'):scale=3.1
            elif role in ('cap','lip','lens','bezel'):scale=1.75
            elif role in ('plate','olive','mag') and lateral:scale=1.6
            elif role in ('lip','shell','drab','poly','fore','pad','scope') and lateral:scale=1.18
            elif role in ('slot','well','rail','black') or areas[group].sum()<.00009:scale=.65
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
    # Finite-radius, cosine-weighted hemispherical visibility, including magazine contact.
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



def paint(x,y,z,kind,wear,up):
    a=abs(y);u=spec['x0']-spec['dx']-x/1.9;v=91-spec['dy']+(120-z)/1.9
    rgb=palette[kind].copy()
    def k(name):return kind==keys.index(name)
    def mark(mask,col):rgb[mask]=col
    def bolt(mask,dx,dz,r):
        d=dx*dx+dz*dz
        mark(mask&(d<(r+1)**2),[157,156,141])
        mark(mask&(d<r*r),[18,19,19])
        mark(mask&(d<(.68*r)**2),[71,72,69])
        mark(mask&(d<(.55*r)**2)&(abs(dz+dx*.42)<.75),[17,18,18])
    # Gunmetal has a broad light shoulder, a charcoal skirt and a smoky leading edge.
    def ramp(v):
        t=np.clip(v,0,1)
        return t*t*(3-2*t)
    head=x>spec['back']+4
    low_head=(z<41)&(x>410)&(mk==3)
    height=np.where(low_head,(z-13)/22,np.where(head,(z-120)/(spec['half']-4),(z-120)/43))
    steel=k('shell')|(k('rib')&(x>F(254))&(a>22))
    tint=.68+.23*ramp((height+.98)/1.5)+.39*ramp((height-.20)/.77)
    rgb[steel]*=tint[steel,None]
    nose=np.where(low_head,626,spec['front'])-x
    soot=(1-ramp((nose-6)/39))*(.85+.15*np.sin(y*.16+z*.32))
    smoky=(k('lip')|k('rib')|k('shell')|k('well')|k('frame')|k('steel'))&(x>410)
    rgb[smoky]*=(1-.31*soot[smoky,None])
    lid=k('lip')&(up>.97)&(z>155)
    bolt(lid,abs(nose-33.5)-25.1,a-(spec['width']/2-8.8),2.95)
    # Miniature stamped version of the same motif on the sloping side tabs.
    across=(u-408)*1.9
    along=(v-64.6-(u-408)*.365)*1.9
    tab=k('tab')|k('inlay')
    bolt(tab&(a>31),abs(across)-11.1,abs(along)-2.87,.94)
    etch=k('inlay')&(abs(along)<2.05)
    mark(etch&(abs(abs(across+along*.53)-3.4)<1.52),[122,124,118])
    mark(etch&(abs(abs(across+along*.53)-3.1)<1.04),[12,14,15])
    reson=(x>F(254))&(x<spec['back']+5)&(z>85)&(z<149)
    mark(reson&k('slot'),[6,7,9])
    mark(reson&(k('rib')|k('well'))&(z<90)&(up>.32),[129,133,132])
    phase=((x-(F(254)+10))/((spec['back']-F(254)-20)/spec['grooves']))%1
    mark(reson&k('shell')&(z>86.9)&(z<88.1)&(a>27.9)&(phase>.23)&(phase<.76),[117,120,119])
    # Aperture walls, cavity, diaphragm and highlighted lower bevel are all paint.
    def honey(mask,U,V,w,h,nx,ny):
        if not mask.any():return
        U=U[mask];V=V[mask]
        pitch=min(w/(nx+.5),h/(ny*.865+.32))
        j=np.rint(V/(pitch*.865)+(ny-1)/2)
        dv=V-(j-(ny-1)/2)*pitch*.865
        i=np.rint(U/pitch+(nx-1)/2+.25-(j%2)*.5)
        du=U-(i-(nx-1)/2-.25+(j%2)*.5)*pitch
        footprint=np.maximum(abs(du),abs(du)*.5+abs(dv)*.866)/pitch
        good=(i>=0)&(i<nx)&(j>=0)&(j<ny)
        shade=np.full(len(j),25.)
        edge=good&(footprint<.432)
        shade[edge]=np.clip(60-126*dv[edge]/pitch-17*du[edge]/pitch,30,125)
        shade[good&(footprint<.336)]=10
        inner=good&(footprint<.19)
        shade[inner]=46+42*dv[inner]/pitch
        rgb[mask]=shade[:,None]*[.98,1,.97]
    for low in ([False,True] if spec['lower'] else [False]):
        mask=(z<41) if low else (z>=41)
        front,back,half,w,cz=(626,412,26,35.5,13) if low else (spec['front'],spec['back'],spec['half'],spec['width']/2,120)
        A=back+(10 if low else 21);B=front-27.5
        honey(mask&k('cell'),x-(A+B)/2,z-cz,B-A-(8 if low else 16),
              2*half-(23 if low else 53),*((11,2) if low else spec['cells']))
        honey(mask&k('array'),y,z-cz,2*w-24,2*half-34,3,1 if low else [6,7,8][mk-1])
        # Segmented protective edge of the aperture.
        guard=mask&k('rib')&(x>front-19.2)&(x<front-9.9)&(a>w-5)
        mark(guard&(((z-cz+3)%14)<3.7),[13,14,14])
        mark(guard&(((z-cz+3)%14)>12.5),[113,114,110])
        bolt(mask&k('lip')&low&(a>w-2),abs(front-x-32)-13,abs(z-cz)-half+(2 if low else 5.2),2.1 if low else 3.6)
        bolt(mask&k('shell')&(a>w-8),x-back-(5 if low else 12),abs(z-cz)-half*.3,2.25 if low else 3.05)
    top=k('rib')&(up>.85)&(x>F(254)+7)
    line=abs(y)
    mark(top&(line>12)&(line<14),[135,136,132])
    mark(top&(line<10)&(((x+y*.22)%15)<7),[23,25,26])
    mark(top&(line<10)&(((x+y*.22)%15)<1.4),[113,114,114])
    olive=k('olive')&(a>24)
    seam=np.clip((u-357)/11,0,1)
    line=98.4-seam*5
    mark(olive&(v>line),[58,58,41])
    mark(olive&(abs(v-line)<.57),[39,39,30])
    mark(olive&(v<66.6)&(v>61)&(u>262)&(u<401+v-61),[129,127,88])
    mark(olive&(abs(v-66.5)<.44)&(u>262)&(u<406),[96,96,65])
    joint=369-8*np.clip((v-92)/6,0,1)
    mark(olive&(v>68)&(abs(u-joint-.6)<.7),[146,144,122])
    mark(olive&(v>68)&(abs(u-joint)<.63),[30,30,29])
    for U,V in [(262,76),(262,92),(425,82),(419,111),(318,113),(379,102),(263,104)]:
        bolt(olive,(u-U)*1.9,(v-V)*1.9,3.35)
    for i in range(mk):
        mark(olive&(abs(v-105)<4.35)&(abs(u-388-i*6+(v-105)*.28)<1.72),[223,218,184])
    plate=k('plate')
    rgb[plate]*=(.69+.29*ramp((93-v[plate])/17))[:,None]
    for U in (277.8,355):bolt(plate,(u-U)*1.9,(v-77.4)*1.9,2.5)
    inset=(u>278)&(u<355-(v-85)*.45)
    mark(plate&inset&(abs(v-88)<3.15),[55,56,54])
    mark(plate&inset&(abs(v-88)<2.13),[81,82,80])
    mark(plate&inset&(abs(v-91.3)<.38),[175,175,169])
    # Keep the light inside the lens. Rim texels remain amber at grazing angles.
    lit=k('lens')
    edge=np.minimum(np.minimum(u-285.08,286.92+178*(.17+.05*mk)-u),1.47-abs(v-78.85))
    core=lit&(edge>.43)
    emission=np.zeros_like(rgb)
    emission[lit]=[156,65,10]
    emission[core]=[255,150,45]
    mark(lit,[61,29,8])
    # Stock, sling point, pad, grip checkering, magazine witness bars.
    for U,V in [(456,78),(519,76),(435,80),(435,96)]:
        bolt((k('cheek')|k('trim'))&(a>20),(u-U)*1.9,(v-V)*1.9,3)
    mark(k('pad')&(z>Z(133))&(z<Z(69))&(((z+2)%10)<3.2),[10,11,12])
    stock=k('poly')&(x<-126)
    mark(stock&(abs(x+233)<5.4)&(abs(z-Z(115))<11.5),[11,12,12])
    mark(stock&(abs(x+233)<5.5)&(abs(z-Z(121))<1),[116,118,116])
    grip=k('poly')&(a>15)&(z<-20)&(z>-80)&(abs(x-.5*z+1)<15)
    mark(grip,[95,94,66])
    mark(grip&(((z-.09*x)%11)<2.6),[36,36,29])
    mark(grip&(((z-.09*x)%11)>9.7),[134,132,90])
    mark(grip&(((x+z)%4)<1)&(((z-x)%4)<1),[39,39,33])
    press=k('mag')&(a>14)
    t=161-x+(56-z)*.12
    mark(press&(t>50)&(t<60),[135,137,137])
    mark(press&(abs(t-50)<.75),[72,75,77])
    for i in range(mk):mark(press&(abs(z+15+i*9)<2.3)&(abs(t-26)<17.4),[227,222,193])
    mark(k('fore')&(z<50.3)&((x%13)<4),[40,41,33])
    # Recessed sight adjustment and the two comb fasteners read directly from above.
    if not spec['irons']:
        dial=k('scope')&(up>.9)
        mark(dial&(abs(y)<8)&(u>310)&(u<365),[48,48,38])
        mark(dial&(abs(y)<6.5)&(u>311)&(u<364),[68,68,51])
        for U in (305,368):bolt(dial,(u-U)*1.9,y,3)
        for U in [314,377]:bolt(k('scope')&(a>14),(u-U)*1.9,(v-42)*1.9,2.4)
    # Light scuffing at convex edges and fine broken abrasions in the base coat.
    noise=np.random.default_rng(763).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*4+brushed+mottled+scratch*33+wear*(30+14*noise))[:,None]
    # Attenuate upward steel another 35 percent relative to the v1 top coat.
    rgb*=(1-.20*np.maximum(up,0)**2)[:,None]
    bright=k('steel')|k('lip')|k('tab')|k('ledge')
    rgb[bright]*=(1-.35*np.maximum(up[bright],0)**2)[:,None]
    rgb[k('mag')]*=.84
    return np.clip(rgb,4,255),emission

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
    assert lit.any()
    emission=atlas_image('_e',lit,bins,counts)
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=emission
    tex.location=(-560,-110)
    mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value=1.25
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return img

def publish():
    bake()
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
    assert np.allclose([coords[:,1].min(),coords[:,1].max()], [sockets['muzzle'][1],.280],atol=1e-6)
    assert all(-.180001<=v.co.y<=-.089999 for v in objects[1].data.vertices)
    assert all(len(o.data.materials)==1 for o in objects)
    meta=dict(name='Sonic Rifle MK-%d'%mk,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in ('_d','_e')],
              material='m_'+NAME,reference='../refs/xo_sonic_rifle_mk%d_x3.png'%mk)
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
    S.render.filepath='//../tmp/sonic_rifle/'+NAME+'_'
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
        S.render.resolution_x=1250 if DRAFT else 1920
        S.render.resolution_y=round(S.render.resolution_x*height/span)
        S.render.filepath=str(tmp/(NAME+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    mid=(0,(280-spec['front'])/2000,.064)
    take('side',(1,0,0),.39,mid,1.06)
    take('top',(0,0,1),.16,mid,1.06)
    take('iso',(1,-.85,.56),.58,mid,1.03)
    take('battle',(1,-.38,math.hypot(1,.38)),.43,mid,1.06)

def prior(mark):
    global mk,spec,NAME
    mk=mark;spec=MARKS[mk];base='sonic_rifle_mk%d'%mk
    NAME=base+'_v2_prior'
    for ob in list(S.objects):bpy.data.objects.remove(ob,do_unlink=True)
    with bpy.data.libraries.load(str(ROOT/'models'/(base+'.blend')),link=False) as (src,dst):
        dst.objects=[base,base+'_mag']
    for ob in dst.objects:
        S.collection.objects.link(ob)
        for node in ob.data.materials[0].node_tree.nodes:
            if node.type=='TEX_IMAGE':
                node.image.filepath=str(ROOT/'textures'/(node.image.name+'.png'))
                node.image.reload()
                assert node.image.size[0]==1024
    boards()

def build(mark):
    global mk,spec,NAME,objects,uv
    mk=mark;spec=MARKS[mk];NAME='sonic_rifle_mk%d_v2'%mk
    for ob in list(S.objects):bpy.data.objects.remove(ob,do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:bpy.data.meshes.remove(mesh)
    body=Hull();clip=Hull()
    stock(body);receiver(body);hand(body);forward(body);hardware(body);magazine(clip)
    base=NAME.removesuffix('_v2')
    objects=[body.build(base),clip.build(base+'_mag')]
    for obj in objects:
        strip_buried(obj)
        assert not any(abs(v.co.x)<.06 and -.38<v.co.y<-.19 and -.05<v.co.z<.047 for v in obj.data.vertices)
    from collections import Counter
    tally=Counter(keys[p.material_index] for p in objects[0].data.polygons)
    print('surviving surfaces',tally,flush=True)
    assert tally['lens']==4 and tally['cap']==14 and tally['flute']==4 and tally['inlay']==4
    for side in (-1,1):
        assert sum(p.material_index==keys.index('lens') and p.normal.x*side>.99 for p in objects[0].data.polygons)==2
    if '--count' in sys.argv:return
    if not DRAFT:
        uv=unwrap()
        publish()
    boards()

tmp=ROOT/'tmp/sonic_rifle'
tmp.mkdir(exist_ok=True,parents=True)
marks=[int(sys.argv[sys.argv.index('--mark')+1])] if '--mark' in sys.argv else [1,2,3]
if '--sheets-only' not in sys.argv:
    for mark in marks:
        build(mark)
        if not DRAFT and '--count' not in sys.argv and '--skip-prior' not in sys.argv:prior(mark)


SHEET=r"""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys,json
root=Path(sys.argv[1]);tmp=root/'tmp/sonic_rifle'
cream='#f2f1e7';accent='#ffad59';muted='#c0cad1';line='#59626b'
def text(b,x,y,t,size=24,color=cream,anchor='lm'):
    ImageDraw.Draw(b).text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size),fill=color,anchor=anchor)
def board(w,h,title,legend,bg='#353d45'):
    b=Image.new('RGB',(w,h),bg)
    ImageDraw.Draw(b).rectangle((0,0,w,88),fill='#212831')
    ImageDraw.Draw(b).rectangle((38,27,45,60),fill=accent)
    text(b,64,44,title,33)
    text(b,w-40,44,legend,21,muted,'rm')
    return b
def row(b,y,n,info):
    ImageDraw.Draw(b).line((38,y,b.width-38,y),fill=line,width=2)
    text(b,39,y+34,'MK-%d'%n,25,accent)
    text(b,148,y+34,info,21,muted)
def tile(n,tag,old=False):
    return Image.open(tmp/('sonic_rifle_mk%d_v2_%s%s.png'%(n,'prior_' if old else '',tag))).convert('RGBA')
def paste(b,im,x,y,width):
    im=im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
    b.paste(im,(round(x-im.width/2),round(y-im.height/2)),im)
def total(m):return sum(m['triangles'].values())
views=board(3120,1660,'SONIC RIFLE    /    V2','PROFILE         /         TOP         /         FRONT THREE-QUARTER')
ref=board(1776,3620,'SONIC RIFLE    /    PROFILE','ICON ABOVE     /     V2 BELOW          •          1.9 mm PER ICON PIXEL','#303640')
proof=board(2840,3260,'SONIC RIFLE    /    MODEL REVIEW','V1   LEFT        /        V2   RIGHT           •           MATCHED ORTHOGRAPHIC CAMERAS AND LIGHTING')
for n in (1,2,3):
    base='sonic_rifle_mk%d'%n
    old,new=[json.loads((root/'models'/(base+p+'.json')).read_text()) for p in ('','_v2')]
    length=round(new['dimensions_m']['length']*1000)
    y=90+520*(n-1)
    row(views,y,n,f"{length} mm      /      {total(new):,} TRIANGLES")
    for j,key in enumerate(('side','top','iso')):
        paste(views,tile(n,key),530+j*1030,y+273,1040)
    y=90+1174*(n-1)
    icon=Image.open(root/'refs'/('xo_'+base+'_x3.png')).convert('RGBA')
    paste(ref,icon.crop((0,70,1680,602)),888,y+317,1680)
    row(ref,y,n,'ICON')
    text(ref,148,y+609,'V2 MODEL',21,muted)
    cx=48+[363,370,378][n-1]*3+(280-[595,627,657][n-1])*1.5/1.9
    paste(ref,tile(n,'side'),cx,y+878,round(1060*3/1.9))
    y=90+1050*(n-1)
    row(proof,y,n,'PROFILE     /     TOP     /     45° ELEVATION')
    for j,prior in enumerate((True,False)):
        cx=720+1400*j
        text(proof,cx+638,y+35,'V%d     /     %s TRIANGLES'%(j+1,format(total([old,new][j]),',')),22,cream,'rm')
        paste(proof,tile(n,'side',prior),cx,y+283,1380)
        paste(proof,tile(n,'top',prior),cx,y+605,1380)
        battle=tile(n,'battle',prior)
        paste(proof,battle,cx-120,y+854,990)
        # One identical scale for both 90 px samples in each row.
        box=tile(n,'battle',True).getbbox()
        paste(proof,battle,cx+493,y+829,round(90*battle.width/(box[2]-box[0])))
        text(proof,cx+493,y+882,'90 px',18,muted,'mm')
    ImageDraw.Draw(proof).line((1420,y+65,1420,y+1025),fill=line,width=1)
views.save(root/'renders/sonic_rifle_v2_views.png')
ref.save(root/'renders/sonic_rifle_v2_vs_ref.png')
proof.save(root/'renders/sonic_rifle_v2_before_after.png')
"""

def grip(n):
    name='sonic_rifle_mk%d_v2'%n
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
