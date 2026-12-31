"""Sonic Machinegun family. Run from repository root with Blender 5.3:
blender -b --factory-startup --python-exit-code 1 -P art/xo_weapons_division/src/sonic_heavy_v2.py
Optional -- --mark 1, --draft, --count, --skip-grip or --sheets-only.
Review of sonic_heavy.py using sonic_rifle_v2.py surface details, with a folded bipod from division_heavy_v2.py.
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
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.24,.26,.29,1)
from mathutils.geometry import tessellate_polygon
COL=dict(olive='636447',drab='52523b',dark='393a2d',cheek='76744f',steel='a4a6a4',
         shell='4d5051',well='25272a',black='111214',plate='727472',slot='101114',
         pad='232426',frame='464738',rib='3e4040',cell='252729',array='27282a',
         poly='222325',rubber='171819',blued='343735',mag='474a4b',press='2b2e2f',
         fore='54533c',scope='51513b',shoe='484839',lip='909291',sight='414343',
         rail='454748',glass='1c2425',trim='6d6d50',amber='572d0c',handle='353634',leg='77776e',tab='626463',inlay='363938',
         lens='472107',bezel='0b0c0d',shade='383b3c',cap='545858',flute='111315',ledge='858889')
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
  1:dict(front=712,x0=386,back=502,half=90,width=104,grooves=5,cells=(6,6),lower=False),
  2:dict(front=756,x0=398,back=514,half=104,width=112,grooves=6,cells=(8,8),lower=False),
  3:dict(front=788,x0=406,back=530,half=110,width=120,grooves=8,cells=(8,9),lower=True)
}
# The illustrator centres each drawing at x0-403, y+3.
def F(u):return (403-u)*2
def Z(v):return 135+(86-v)*2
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
            length=188*(.17+.05*mk)
            aperture=cw(profile(box(292.34,70.15,295.34+length,76.25)))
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
    for u,v in [(269,70),(269,91)]:
        screw(h,F(u),Z(v),36)
    f=spec['front'];w=spec['width']/2
    for s in [-1,1]:
        for dx in (21,47):screw(h,f-dx,135+s*(spec['half']-7),w-1.7,4.7)
    # Fourteen ribs keep the same 275 mm shoulder plane over the taller pad.
    for i in range(14):
        z=-14+i*11.5
        h.plate([(-271,z),(-275,z+.8),(-275,z+6.6),(-271,z+7.4)],-18,18,'rubber',.9)

def stock(h):
    # Straight comb from the 173.4 mm tang. Only the heel breaks down to the pad.
    p=[(-80,173.4),(-231,173.4),(-258,148),(-258,-14),
       (-216,-14),(-126,84),(-80,91)]
    panel(h,p,18,'drab',4,[
        ([(-143,135),(-241,135),(-241,4),(-221,4),(-146,85)],
         [(2.6,2.4,'dark'),(3.2,4.2,'well')],'poly')])
    h.pair([(-107,171),(-230,171),(-253,149),(-253,144),(-121,148)],16,19.5,'cheek',1.8)
    h.plate([(-256,150),(-267,150),(-272,141),(-272,-13),(-268,-20),(-256,-20)],-20,20,'pad',3.3)
    h.plate(box(-259,-16,-251,148),-19,19,'black',1.1)
    h.pair([(-86,168),(-110,162),(-108,92),(-86,89)],16,20,'trim',2)

def receiver(h):
    p=profile([(260,55),(266,49),(422,49),(448,66.8),(448,110),(438,126),
               (316.4,126),(305.12,114.8),(260,114.8)])
    cuts=[pocket(profile(slot(387.84+i*12.22,67.6,393.856+i*12.22,85.2,4)),depth=6,r=1.35) for i in range(4)]
    plate=[(278.8,65.2),(365.28,65.2),(374.68,73.2),(374.68,87.6),(365.28,94),(278.8,94)]
    cuts.append((profile(plate),[(1.4,1.3,'dark'),(2.8,3.8,'black'),(5,1.4,'steel')],'plate'))
    panel(h,p,36,'olive',5,cuts)
    # A shallow stamped recess on each charging tab. Leave the buried base open.
    for sign in (-1,1):
        p=cw(profile([(414,56),(418,50.6),(434,58.4),(430,61.6)]))
        if sign<0:p=p[::-1]
        h.sweep([([(x,sign*t,z) for x,z in inset(p,off*sign)],col) for off,t,col in
                 [(0,32,'tab'),(0,37.6,'tab'),(.85,39,'tab'),(2.15,39,'tab'),
                  (2.8,38.15,'well')]],None,'inlay')
    # Lower action adapts the icon to the unshifted Division trigger and hand.
    h.plate([(-45,64),(103,64),(96,36),(79,16),(15,16),(-23,22)],-20,20,'dark',2.6)
    h.pair([(-22,31),(-12,39),(48,39),(62,32),(48,25),(-12,25)],19.6,22,'blued',1.5)
    h.pair([(6,28),(15,36),(38,34),(38,30),(15,28)],21.6,23.8,'plate',.95)
    screw(h,-10,32,22,4.5)
    h.plate([(78,61),(178,62),(178,44),(167,37),(91,37)],-35,35,'drab',2.5)
    h.plate(box(79,35,178,45),-39,39,'blued',1.6)
    # Move the three lugs forward of the long front stanchion.
    slab(h,box(266,45,289,50,1),30,'drab',1.35)
    for u in [268,275,282]:
        slab(h,box(u,42,u+4,46),32,'rail',1.2)
    for t in (58,208):
        h.plate(box(t-10,207,t+10,248),-11,11,'rib',2)
        h.plate(box(t-14,208,t+14,212),-15,15,'blued',1)
    panel(h,[(32,246),(39,262),(227,262),(234,246)],15,'handle',2,[
        pocket(box(49,250,217,257),'poly',2.3,.85)])

def hand(h):
    # Raked grip, flared toe, open trigger bow and swept trigger.
    h.plate([(-22,30),(-19,15),(-25,-4),(-67,-85),(-62,-94),(-18,-87),
             (-15,-77),(18,-10),(24,-6),(20,2),(27,24)],-17,17,'poly',5.5)
    h.plate([(-67,-82),(-74,-93),(-71,-99),(-14,-91),(-13,-80)],-18,18,'rubber',2.5)
    h.plate([(13,-12),(22,-20),(62,-20),(80,-7),(79,20),(71,19),(70,-4),
             (59,-13),(26,-13),(15,-5)],-8,8,'blued',1.8)
    h.plate([(36,25),(39,12),(37,1),(32,-6),(38,-5),(45,3),(48,22)],-5,5,'black',1.25)

    # Flat palm shoe. Model the legs above it, then drop the feet beyond its nose.
    h.plate([(174,58),(178,50),(393,50),(399,55),(399,58)],-28,28,'blued',1.4)
    if mk==3:
        # Beyond the palm, step down 10 mm into a deeper vented nose.
        panel(h,[(175,81),(462,81),(470,65),(470,47),(461,40),
                 (411,40),(396,55),(177,55)],27,'fore',2,
              [pocket(slot(a,69,a+7,59,-3),'dark',2.8,.85) for a in range(299,386,16)]+
              [pocket(slot(a,67,a+9,47,-5),'dark',3,1) for a in (415,432,449)])
        return
    h.pair([(177,79),(177,55),(184,51),(204,51),(215,62),(207,81)],24,36,'blued',2)
    h.plate([(175,74),(178,55),(212,55),(232,73),(214,83)],-27,27,'rib',2)
    screw(h,194,65,36,9.5)
    # Adapted from division_heavy_v2.chassis, twin sixteen-sided telescoping tubes.
    for side in (-14,14):
        foot=spec['back']-(11 if side>0 else 31)
        level=35 if side>0 else 46
        rings=[(193,10,64,'frame'),(218,10,64,'blued'),(224,10,64,'plate'),
               (365,10,64,'leg'),(369,8.5,64,'rib'),(394,8.5,64,'steel'),
               (418,8.5,level,'blued'),(foot-18,8.5,level,'leg'),(foot-15,12,level,'plate'),
               (foot-7,12,level,'blued'),(foot-6,14,level,'black'),(foot+5,14,level,'blued'),
               (foot+8,11,level,'plate')]
        h.sweep([([(x,side+r*cos(i*pi/8),z+r*sin(i*pi/8)) for i in range(16)],k)
                  for x,r,z,k in rings],None,'blued')

def magazine(h):
    panel(h,box(83,-100,177,40),44,'mag',3.5,
        [(box(t,-38,t+13,26),[(2.2,2,'rib'),(2.8,4,'press')],'press') for t in (126,149)])
    h.plate(box(78,-110,182,-94),-47,47,'shoe',2.2)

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
    border=4.5 if low else 6.4
    for s in [-1,1]:
        p=cw(outer)
        if s<0:p=p[::-1]
        rings=[]
        for delta,side,col in [(0,w-3.5,'dark'),(0,w-1.6,'dark'),(1.4,w,'frame'),
                   (border-1,w,'frame'),(border,w-1.3,'drab'),(border+.6,w-2.85,'black')]:
            rings.append(([(x,s*side,t) for x,t in inset(p,delta*s)],col))
        h.sweep(rings,None,'cell')
    for s in [-1,1]:
        length=70 if not low else 66
        H=10 if low else 20
        h.plate([(front-d,z+s*(half+3-t)) for d,t in
                 [(0,0),(length,0),(length-11,H),(6,H),(0,H*.59)]],-w+1.7,w-1.7,'lip',1.75 if low else 2.6)

def forward(h):
    f=spec['front'];b=spec['back']
    emitter(h,f,b,135,spec['half'],spec['width'])
    if spec['lower']:
        h.plate(box(482,7,700,34,4),-32,32,'drab',2.8)
        emitter(h,748,473,-16,37,93,True)
    h.plate(box(b+24,135+spec['half']-5,f-63,135+spec['half']-1.2),-22,22,'rib',1.3)
    a=F(260)-4;c=b+5;n=spec['grooves'];pitch=(c-a-24)/n
    grooves=[pocket(slot(a+12+pitch*(i+.22),174,a+12+pitch*(i+.76),86,-6),'slot',7,1.7)
             for i in range(n)]
    panel(h,box(a,69,c,201,7),35,'shell',5,grooves)
    h.plate(box(a+10,200,c-10,204),-21,21,'rib',1.35)
    for e in [a+3,c-4]:
        h.plate(box(e-5,68,e+5,202,3),-36.5,36.5,'rib',1.5)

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
    # A thin sliver of a long triangle can be visible between trim pieces even
    # when all seven probes are blocked. Preserve the first hits at both cheeks.
    seen=set()
    if not o.name.endswith('_mag'):
        for side in (-1,1):
            for yy in range(89,257):
                for zz in range(80,174):
                    seen.add(tree.ray_cast((side*.08,(yy+.3)*.001,(zz+.2)*.001),(-side,0,0))[2])
    hidden=[f for f in bm.faces if f.index not in seen and covered(f)]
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
            if role in ('cell','array','lens','tab','inlay','cap','flute'):scale=2.1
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
    # Check the final float32 coordinates before committing. Nearly collinear
    # triangles can cross at float precision despite a clean double projection.
    # Retry a slightly smaller scale inside each reserved rectangle.
    for attempt in range(32):
        scale=lo*(1-attempt*.00043)
        for (ids,local,_),p in zip(charts,best):packed[ids]=(local*scale+p)/2048
        if not len(intersections(packed.astype(np.float32).astype(float))):break
    else:raise ValueError("No overlap-free float32 packing found")
    print("UV packing attempt",attempt+1,flush=True)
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
    a=abs(y);u=403-x/2;v=86+(135-z)/2
    rgb=palette[kind].copy()
    def k(name):return kind==keys.index(name)
    def mark(mask,col):rgb[mask]=col
    def bolt(mask,dx,dz,r):
        d=dx*dx+dz*dz
        mark(mask&(d<(r+1)**2),[157,156,141])
        mark(mask&(d<r*r),[18,19,19])
        mark(mask&(d<(.68*r)**2),[71,72,69])
        mark(mask&(d<(.55*r)**2)&(abs(dz+dx*.42)<.75),[17,18,18])
    # Keep identification bars and fasteners independent of the darker base coat.
    rgb[k('olive')|k('drab')|k('cheek')|k('fore')|k('trim')]*=.88
    rgb[k('shell')|k('rib')|k('lip')|k('plate')|k('steel')]*=.82
    across=(u-424)*2
    along=(v-56.65-(u-424)*.422)*2
    etch=k('inlay')&(abs(along)<2.35)
    mark(etch&(abs(abs(across+along*.48)-3.8)<1.9),[105,109,104])
    mark(etch&(abs(abs(across+along*.48)-3.8)<1.25),[13,14,15])
    bolt(k('tab')&(a>38),abs(across)-11.8,abs(along)-2.4,1.05)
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
        shade=np.full(len(j),27.)
        edge=good&(footprint<.432)
        shade[edge]=np.clip(60-126*dv[edge]/pitch-17*du[edge]/pitch,30,125)
        shade[good&(footprint<.336)]=10
        inner=good&(footprint<.19)
        shade[inner]=46+42*dv[inner]/pitch
        rgb[mask]=shade[:,None]*[.98,1,.97]
    for low in ([False,True] if spec['lower'] else [False]):
        mask=(z<24.5) if low else (z>=24.5)
        front,back,half,w,cz=(748,473,37,46.5,-16) if low else (spec['front'],spec['back'],spec['half'],spec['width']/2,135)
        A=back+(10 if low else 21);B=front-27.5
        honey(mask&k('cell'),x-(A+B)/2,z-cz,B-A-(8 if low else 16),
              2*half-(23 if low else 53),*((11,2) if low else spec['cells']))
        honey(mask&k('array'),y,z-cz,2*w-24,2*half-34,4,2 if low else [8,9,10][mk-1])
        # Segmented protective edge of the aperture.
        guard=mask&k('rib')&(x>front-19.2)&(x<front-9.9)&(a>w-5)
        mark(guard&(((z-cz+3)%14)<3.7),[13,14,14])
        mark(guard&(((z-cz+3)%14)>12.5),[113,114,110])
        bolt(mask&k('lip')&low&(a>w-2),abs(front-x-32)-13,abs(z-cz)-half+(2 if low else 5.2),2.1 if low else 3.6)
        bolt(mask&k('shell')&(a>w-8),x-back-(5 if low else 12),abs(z-cz)-half*.3,2.25 if low else 3.05)
    # Restrained value ramps keep the vents legible under the strong tactical light.
    low_head=(z<24.5)&(x>470)&(mk==3)
    centre=np.where(low_head,-16,135)
    nose=np.where(low_head,748,spec['front'])-x
    shell=k('shell')|k('rib')|k('lip')
    rgb[shell]*=(1+.18*np.clip((z[shell]-centre[shell])/75,-1,1)
                 -.20*np.clip((x[shell]-spec['back'])/190,0,1))[:,None]
    mark(k('slot')&(x>286),[6,7,9])
    mark(k('rib')&(x>286)&(x<spec['back'])&(z>85)&(z<89)&(up>.3),[113,116,115])
    top=k('rib')&(up>.85)&(x>F(260)+7)
    mark(top&(a>15)&(a<17),[135,136,132])
    mark(top&(a<13)&(((x+y*.22)%15)<7),[23,25,26])
    mark(top&(a<13)&(((x+y*.22)%15)<1.4),[113,114,114])
    lid=k('lip')&(up>.97)&(z>155)
    bolt(lid,abs(nose-33.5)-25.1,a-(spec['width']/2-8.8),2.95)
    # Top of the handle has anti-slip serrations and captive fasteners.
    handle=k('handle')&(up>.75)
    mark(handle&(abs(x-133)<78)&(a<11),[33,35,34])
    mark(handle&(abs(x-133)<78)&(a<11)&((x%11)<6),[77,78,74])
    bolt(handle,abs(x-133)-87,y,3.5)
    bolt(k('handle')&(a>14),abs(x-133)-90,z-254,3.3)
    bolt(k('rib')&(a>10)&(abs(x-133)<78),abs(x-133)-75,z-230,3)
    olive=k('olive')&(a>30)
    seam=np.clip((u-369)/11,0,1)
    line=98.8-seam*6.4
    rgb[olive]*=(1+.09*(z[olive]-137)/78)[:,None]
    mark(olive&(v>line),[57,56,40])
    mark(olive&(abs(v-line)<.57),[39,39,30])
    mark(olive&(v<58.8)&(v>52)&(u>268)&(u<418+v-50),[101,101,71])
    mark(olive&(abs(v-58.8)<.55)&(u>268)&(u<425),[84,84,57])
    joint=381.26-8.46*np.clip((v-90.8)/8,0,1)
    mark(olive&(v>60)&(abs(u-joint-1.05)<.76),[154,153,131])
    mark(olive&(v>60)&(abs(u-joint)<.66),[30,30,29])
    for U,V in [(440,78),(435,116),(328,119),(392,104),(269,107)]:
        bolt(olive,(u-U)*2,(v-V)*2,3.65)
    for i in range(mk):
        mark(olive&(abs(v-107.6)<5.6)&(abs(u-401-i*6+(v-107.6)*.24)<1.77),[223,218,184])
    roof=k('olive')&(up>.9)
    mark(roof&(abs(a-24)<1.1)&(x>-32)&(x<269),[61,61,44])
    bolt(roof,abs(x-120)-143,a-24,3.35)
    plate=k('plate')&(a>31)&(z>110)
    rgb[plate]*=(1+.12*(z[plate]-148)/28)[:,None]
    for U in (284,363):bolt(plate,(u-U)*2,(v-69.5)*2,2.9)
    inset=(u>284)&(u<367-(v-81)*.45)
    mark(plate&inset&(abs(v-85.8)<4.4),[55,56,54])
    mark(plate&inset&(abs(v-85.8)<3.15),[69,70,68])
    mark(plate&inset&(abs(v-90.25)<.52),[175,175,169])
    # Keep the light inside the lens. Rim texels remain amber at grazing angles.
    lit=k('lens')
    edge=np.minimum(np.minimum(u-293.84,293.84+188*(.17+.05*mk)-u),1.55-abs(v-73.2))
    core=lit&(edge>.43)
    emission=np.zeros_like(rgb)
    emission[lit]=[156,65,10]
    emission[core]=[255,150,45]
    mark(lit,[61,29,8])
    # Stock, sling point, pad, grip checkering, magazine witness bars.
    for X,H in [(-128,158),(-225,158),(-99,148),(-99,104)]:
        bolt((k('cheek')|k('trim'))&(a>18),x-X,z-H,3.2)
    mark(k('pad')&(z>-16)&(z<141)&(((z+14)%11.5)>7.4),[10,11,12])
    stock=k('poly')&(x<-126)
    mark(stock&(abs(x+229)<4.4)&(abs(z-23)<13),[11,12,12])
    mark(stock&(abs(x+229)<4.5)&(abs(z-10)<1),[116,118,116])
    grip=k('poly')&(a>15)&(z<-20)&(z>-80)&(abs(x-.5*z+1)<15)
    mark(grip,[95,94,66])
    mark(grip&(((z-.09*x)%11)<2.6),[36,36,29])
    mark(grip&(((z-.09*x)%11)>9.7),[134,132,90])
    mark(grip&(((x+z)%4)<1)&(((z-x)%4)<1),[39,39,33])
    press=k('mag')&(a>40)
    t=177-x
    rgb[press]*=(1+.18*(z[press]+30)/70)[:,None]
    mark(press&(t>73)&(t<87),[90,93,93])
    mark(press&(abs(t-73)<.85),[42,44,44])
    for i in range(mk):mark(press&(abs(z+54+i*13)<3.2)&(abs(t-38)<24.4),[227,222,193])
    mark(k('fore')&(z<50.3)&((x%13)<4),[40,41,33])
    mark(k('mag')&(a<37)&(z>-90)&(z<29)&(abs(a-22)<4),[62,65,66])
    # Recessed hex key in the larger hinge, oxide bands on the two folded tubes.
    dx=x-194
    dz=z-65
    mark(k('well')&(a>36)&(np.maximum(abs(dx),abs(dx)*.5+abs(dz)*.866)<4),[8,9,10])
    mark(k('leg')&(x>430)&(((x-437)%40)<3.2),[48,49,45])
    mark(k('leg')&(x>430)&(((x-437)%40)>38.5),[142,144,135])
    # Light scuffing at convex edges and fine broken abrasions in the base coat.
    noise=np.random.default_rng(763).standard_normal(len(x))
    brushed=np.sin(z*1.41+x*.06+y*.21)*1.65+np.sin(.12*x+.8*z)*1.2
    mottled=3*np.sin(x*.065+y*.28+np.sin(z*.19))*np.sin(z*.092+x*.04)
    scratch=(np.sin(z*2.17+x*.71+.2*np.sin(x*.16))>.93)&(np.sin(x*.19+np.sin(z*.6))>.65)&(noise>1.3)
    rgb+=(noise*4+brushed+mottled+scratch*33+wear*(30+14*noise))[:,None]
    rgb*=(1-np.where(k('lip')|k('steel')|k('cap')|k('ledge')|k('tab'),.35,.20)*np.maximum(up,0)**2)[:,None]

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
    # Stage the write so a reader can never see a partially encoded atlas.
    import time
    dest=ROOT/'textures'/(img.name+'.png')
    staged=tmp/dest.name
    img.file_format='PNG';img.filepath_raw=str(staged);img.save()
    for attempt in range(31):
        try:
            staged.replace(dest)
            break
        except PermissionError:
            if attempt==30:raise
            time.sleep(.5)
    img.filepath_raw=str(dest)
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
    bsdf.inputs['Emission Strength'].default_value=1.35
    for o in objects:
        o.data.materials.clear();o.data.materials.append(mat)
        for f in o.data.polygons:f.material_index=0
    return img

def publish():
    bake()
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
    assert np.allclose([coords[:,1].min(),coords[:,1].max()], [sockets['muzzle'][1],.275],atol=1e-6)
    assert all(-.182001<=v.co.y<=-.077999 for v in objects[1].data.vertices)
    assert all(len(o.data.materials)==1 for o in objects)
    assert np.allclose(objects[1].dimensions[:],(.094,.104,.15),atol=.00001)
    assert np.allclose([w,h],[spec['width']*.001,.372])
    assert all(not any(e.rotation_euler) for e in S.objects if e.type=='EMPTY')
    meta=dict(name='Sonic Machinegun MK-%d'%mk,units='metres',objects=[o.name for o in objects],triangles={o.name:tri_count(o) for o in objects},
              dimensions_m=dict(length=l,width=w,height=h),origin='grip',blender_axes='-Y forward, +Z up',
              uv=dict(size_px=[1024,1024],overlap_pairs=0,coverage_percent=round(float(abs(np.linalg.det(uv[:,1:]-uv[:,:1])).sum()*50),2)),
              sockets_blender_m=sockets,sockets_unity_local_m={k:[-x,z,-y] for k,(x,y,z) in sockets.items()},
              textures=['../textures/'+NAME+ext+'.png' for ext in ('_d','_e')],
              material='m_'+NAME,reference='../refs/xo_sonic_heavy_mk%d_x3.png'%mk)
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
            view.region_3d.view_location=(0,-.235,.06)
            view.region_3d.view_rotation=Vector((-1,.44,-.28)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective='ORTHO'
    S.render.filepath='//../tmp/sonic_heavy/'+NAME+'_'
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models'/(NAME+'.blend')),relative_remap=True,compress=True)


def boards():
    for pos,power,size,col in [((.9,-.55,1.3),32,1.05,(1,.96,.89)),
                 ((1.2,.7,.2),15,1.1,(.86,.91,1)),((-.6,.2,.9),29,.85,(.86,.91,1))]:
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power*.81; data.shape='DISK';data.size=size;data.color=col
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
    mid=(0,(275-spec['front'])/2000,.0675)
    take('side',(1,0,0),.405,mid,1.13)
    take('top',(0,0,1),.18,mid,1.13)
    take('iso',(1,-.95,.58),.615,mid,1.08)
    take('battle',(1,-.38,math.hypot(1,.38)),.52 if mk==3 else .46,mid,1.13)
def prior(mark):
    global mk,spec,NAME
    mk=mark;spec=MARKS[mk];base='sonic_heavy_mk%d'%mk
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
    mk=mark;spec=MARKS[mk];NAME='sonic_heavy_mk%d_v2'%mk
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
    # A vertex-only hand box misses the magwell at the rear endpoint.
    # Require continuous contact at centre and both sides of the flat shoe.
    bpy.context.view_layer.update()
    for forward_mm in range(180,391):
        for lateral_mm in (-23,0,23):
            hit,p,_,_=objects[0].ray_cast(world(forward_mm,lateral_mm,0),(0,0,1))
            assert hit and abs(p.z-.050)<.00001,(mk,forward_mm,lateral_mm,p.z)
    print("Flat rail verified at 633 points",flush=True)
    for sign in (-1,1):
        for yy in range(91,126):
            for zz in range(158,173):
                hit,pt,normal,_=objects[0].ray_cast((sign*.08,yy*.001,zz*.001),(-sign,0,0))
                assert hit and pt.x*sign>.013 and normal.x*sign>0,(yy,zz,pt)
    pad=[v.co for v in objects[0].data.vertices if v.co.y>.25599]
    assert np.allclose([min(v.z for v in pad),max(v.z for v in pad),max(abs(v.x) for v in pad)],
                       [-.020,.150,.020],atol=1e-6)
    from collections import Counter
    tally=Counter(keys[p.material_index] for p in objects[0].data.polygons)
    print('surviving surfaces',tally,flush=True)
    assert tally['lens']==4 and tally['cap']==14 and tally['flute']==4 and tally['inlay']==4
    for side in (-1,1):
        assert sum(p.material_index==keys.index('lens') and p.normal.x*side>.99 for p in objects[0].data.polygons)==2
    assert sum(tri_count(o) for o in objects)<=6500
    if '--count' in sys.argv:return
    if not DRAFT:
        uv=unwrap()
        publish()
    boards()

tmp=ROOT/'tmp/sonic_heavy'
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
root=Path(sys.argv[1]);tmp=root/'tmp/sonic_heavy'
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
    return Image.open(tmp/('sonic_heavy_mk%d_v2_%s%s.png'%(n,'prior_' if old else '',tag))).convert('RGBA')
def paste(b,im,x,y,width):
    im=im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
    b.paste(im,(round(x-im.width/2),round(y-im.height/2)),im)
def total(m):return sum(m['triangles'].values())
views=board(3120,1660,'SONIC MACHINEGUN    /    V2','PROFILE         /         TOP         /         FRONT THREE-QUARTER')
ref=board(1776,4070,'SONIC MACHINEGUN    /    PROFILE','ICON ABOVE     /     V2 BELOW          •          2 mm PER ICON PIXEL','#303640')
proof=board(2840,3470,'SONIC MACHINEGUN    /    MODEL REVIEW','V1   LEFT        /        V2   RIGHT           •           MATCHED ORTHOGRAPHIC CAMERAS AND LIGHTING')
for n in (1,2,3):
    base='sonic_heavy_mk%d'%n
    old,new=[json.loads((root/'models'/(base+p+'.json')).read_text()) for p in ('','_v2')]
    length=round(new['dimensions_m']['length']*1000)
    y=90+520*(n-1)
    row(views,y,n,f"{length} mm      /      {total(new):,} TRIANGLES")
    for j,key in enumerate(('side','top','iso')):
        paste(views,tile(n,key),530+j*1030,y+273,1040)
    y=90+1324*(n-1)
    icon=Image.open(root/'refs'/('xo_'+base+'_x3.png')).convert('RGBA')
    paste(ref,icon.crop((0,24,1680,648)),888,y+345,1680)
    row(ref,y,n,'ICON')
    text(ref,148,y+674,'V2 MODEL',21,muted)
    cx=48+[386,398,406][n-1]*3+(275-[712,756,788][n-1])*.75
    paste(ref,tile(n,'side'),cx,y+992,round(1130*1.5))
    y=90+1120*(n-1)
    row(proof,y,n,'PROFILE     /     TOP     /     45° ELEVATION')
    for j,prior in enumerate((True,False)):
        cx=720+1400*j
        text(proof,cx+638,y+35,'V%d     /     %s TRIANGLES'%(j+1,format(total([old,new][j]),',')),22,cream,'rm')
        paste(proof,tile(n,'side',prior),cx,y+308,1380)
        paste(proof,tile(n,'top',prior),cx,y+657,1380)
        battle=tile(n,'battle',prior)
        paste(proof,battle,cx-120,y+912,990)
        # One identical scale for both 90 px samples in each row.
        box=tile(n,'battle',True).getbbox()
        paste(proof,battle,cx+493,y+887,round(90*battle.width/(box[2]-box[0])))
        text(proof,cx+493,y+940,'90 px',18,muted,'mm')
    ImageDraw.Draw(proof).line((1420,y+65,1420,y+1095),fill=line,width=1)
views.save(root/'renders/sonic_heavy_v2_views.png')
ref.save(root/'renders/sonic_heavy_v2_vs_ref.png')
proof.save(root/'renders/sonic_heavy_v2_before_after.png')
"""

def grip(n):
    name='sonic_heavy_mk%d_v2'%n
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
