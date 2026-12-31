"""Blender 5.3, background factory startup. Dimensions below are millimetres.
Run with --python twin_gun_v2.py. Use system Python review_v2.py for FBX turnarounds.
"""
from pathlib import Path
import math, os, sys, json, shutil, subprocess
sys.dont_write_bytecode=True
import bpy, bmesh
import numpy as np
G = Path(__file__).resolve().parents[1]
for d in ('tmp','models','textures','renders'):
    (G/d).mkdir(exist_ok=True)
os.environ['TEMP']=os.environ['TMP']=str(G/'tmp')
sys.path.insert(0,str(G.parents[2]/'tools/art/blender'))
sys.path.insert(0,str(G.parent/'src'))
import _game, geo

NAME='twin_gun_v2'
STEM=G/'textures'/NAME
MODEL=G/'models'/NAME
X,Z=140,-311
N=22
verts,faces,paint=[],[],[]
def point(x,y,z):
    verts.append((x*.001,y*.001,z*.001))
    return len(verts)-1
def face(indices,tone):
    faces.append(indices)
    paint.append(tone)

# Each half is a single continuous skin from the bore floor to the rear plug.
# Cross-section from the red spine out over the rail and down to the keel.
rail=[(8,38),(8,51),(14,56),(32,54),(47,44),(55,26),(55,6),
      (50,-18),(39,-38),(23,-48),(9,-50)]
def profile(y,w,h,kind,sweep=0):
    half=rail
    return [(x*w, y+sweep*(z/106)+(.20*sweep if 5<=z<=27 else 0), z*h) for x,z in half+[(-x,z) for x,z in half[::-1]]],kind
def roundel(y,r,kind,p=2):
    def power(t): return math.copysign(abs(t)**(2/p),t)
    return [(r*power(math.sin(a)),y,r*power(math.cos(a)))
             for a in [(j+.5)*math.tau/N for j in range(N)]],kind

def barrel(sign):
    sections=[roundel(-354,17,'bore'),roundel(-377,19,'bore'),roundel(-392,23,'inner'),
              roundel(-398,24,'bore'),roundel(-402,28,'rim'),roundel(-402,34,'ring'),
              roundel(-406,38,'inner',2.4),roundel(-406,48,'steel',3.1),
              roundel(-397,55,'edge',3.3),roundel(-353,59,'nose',3.3),
              roundel(-346,53,'rim',3.2),roundel(-343,46,'inner',3),
              roundel(-334,46,'gasket',3)]
    for i in range(3):
        y=-326+i*74
        sections.extend([profile(y,.85,.82,'seat',-5),
                         profile(y+8,.96,.96,'edge',-12),
                         profile(y+19,1,1,'lip',-17),
                         profile(y+56,1.08,1.07,'coil'+str(i),-29),
                         profile(y+62,1,.98,'rim',-21),
                         profile(y+67,.86,.84,'seat',-12)])
    sections.extend([profile(-99,.89,.87,'seat'), profile(-86,1.03,1.10,'rim'),
                     profile(-58,1.09,1.20,'hood'),profile(-41,1.09,1.21,'collar')])
    start=len(sections)-1
    sections.extend([profile(-23,1.08,1.23,'housing'),profile(33,1.08,1.30,'housing'),
                     profile(95,1.04,1.31,'housing'),profile(135,.99,1.25,'housing'),
                     profile(152,.84,1.08,'back')])
    rings=[]
    for i,(section,kind) in enumerate(sections):
        ring=[point(sign*(X+x),y,Z+z) for x,y,z in section]
        if i==0: face(ring,'bore')
        else:
            for j in range(N):
                if start<i<=start+4 and 13<=j<17: continue
                a,b=j,(j+1)%N
                t=kind
                k=min(j,20-j)
                if i>=13:
                    if j==21: t='red' if 13<i<=start-1 else 'inner'
                    elif k==0: t='inner'
                    elif k==1: t='edge' if i<=start else 'brown'
                    if kind=='collar' and k==2: t='lamp' if j==2 else 'rim'
                    if kind=='hood' and k>=2: t='brown'
                face([rings[-1][a],rings[-1][b],ring[b],ring[a]],t)
        rings.append(ring)
    face(rings[-1],'back')
    # Actual opening in the inner wall. No intersecting caps under the bridge.
    return ([rings[start][i] for i in range(17,13-1,-1)] +
            [rings[start+k][13] for k in (1,2,3,4)] +
            [rings[start+4][i] for i in (14,15,16,17)] +
            [rings[start+k][17] for k in (3,2,1)])
left,right=barrel(-1),barrel(1)
def bridge(x,front,top,bottom):
    yz=[(front+9,top-10),(front,top-26),(front+1,-313),(front+14,bottom+13),
        (front+29,bottom),(-12,bottom-3),(38,bottom-2),(96,bottom+4),
        (132,bottom+14),(142,bottom+26),(144,-304),(144,top-23),
        (132,top-4),(97,top),(30,top),(-12,top-2)]
    return [point(x,y,z) for y,z in yz]
prev=left
for x in (-75,-62,-46,-26,0,26,46,62,75,None):
    if x is None: row=right
    else:
        f,t,b={75:(-50,-251,-357),62:(-67,-232,-366),46:(-77,-221,-371),
               26:(-72,-213,-376),0:(-65,-209,-378)}[abs(x)]
        row=bridge(x,f,t,b)
    for j in range(16):
        k=(j+1)%16
        col='leather' if j in (0,3,12,15) else 'brown'
        if x in (-75,None): col='inner'
        if x in (-46,62): col='bronze'
        if x in (0,26) and j in (1,2): col='oxblood'
        face([prev[j],prev[k],row[k],row[j]],col)
    prev=row

sc=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
me=bpy.data.meshes.new('twin_gun')
me.from_pydata(verts,[],faces)
obj=bpy.data.objects.new('twin_gun',me)
sc.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
tones=sorted(set(paint))
attr=me.attributes.new('finish','INT','FACE')
attr.data.foreach_set('value',np.array([tones.index(t) for t in paint],np.int32))
bm=bmesh.new()
bm.from_mesh(me)
# Remove unused interior samples of the two bridge windows.
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold for e in bm.edges)
bm.to_mesh(me)
bm.free()
_game.game_ready(obj,sharp_angle=33)
_game.smart_uv(obj,angle=38,margin=.004)
# Preserve face-weighted split normals on the final triangles.
_game.apply_mod(obj,'WEIGHTED_NORMAL',keep_sharp=True,mode='FACE_AREA',weight=50)
bm=bmesh.new()
bm.from_mesh(me)
assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
assert len(bm.verts)-len(bm.edges)+len(bm.faces)==2 and bm.calc_volume(signed=True)>0
assert all(len(f.verts)==3 and f.calc_area()>1e-10 for f in bm.faces)
from mathutils.bvhtree import BVHTree
bm.faces.ensure_lookup_table()
tree=BVHTree.FromBMesh(bm,epsilon=0.0)
crossings=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)]
assert not crossings, crossings[:8]
bm.free()
position=np.array([v.co[:] for v in me.vertices])
assert (position.min(0)>=[-.24001,-.42001,-.46001]).all()
assert (position.max(0)<=[.24001,.16001,-.19999]).all()
stats=dict(tris=len(me.polygons),bounds={'min':position.min(0).round(6).tolist(),'max':position.max(0).round(6).tolist()},
           muzzle_centres=[[s*X/1000,-.406,Z/1000] for s in (-1,1)],muzzle_centre=[0,-.406,Z/1000],
           units='metres',forward='-Y',up='+Z',origin='eye',vertices=len(position))
# The common firing socket sits 10 mm ahead of the actual face plane.
socket=bpy.data.objects.new('muzzle',None)
sc.collection.objects.link(socket)
socket.empty_display_type='PLAIN_AXES'
socket.empty_display_size=.025
stats['muzzle_socket']=[0.0,round(float(position[:,1].min())-.010,6),Z/1000]
socket.location=stats['muzzle_socket']
socket.rotation_euler=(0,0,0)
print(stats,flush=True)
assert 2500<=stats['tris']<=4000
# Fit reference is measured, never added to scene.
for path in [geo.GEO/'drone_idle1.obj',geo.TMP/'shell/mesh/upper_heavy_mesh_u.obj']:
    for (group,_),(v,_,_,tri) in geo.load(path).items():
        if group.startswith(('engine','dropshadow')): continue
        p=(v-[0,.798,.485])[:,[0,2,1]]*[-1,-1,1]
        print('Fit',group,p.min(0),p.max(0))
uv=np.array([x.uv[:] for x in me.uv_layers.active.data]).reshape(-1,3,2)
idx=np.array([p.vertices[:] for p in me.polygons])
ids=np.array([v.value for v in me.attributes['finish'].data])
np.savez(G/'tmp/v2_surface.npz',uv=uv,xyz=position[idx],ids=ids,tones=tones,idx=idx)
mat=bpy.data.materials.new('m_twin_gun')
if not mat.use_nodes: mat.use_nodes=True
me.materials.append(mat)
nt=mat.node_tree
bs=nt.nodes.get('Principled BSDF')
sc.render.engine='CYCLES'
sc.cycles.samples=16
sc.cycles.seed=71
sc.cycles.device='CPU'
ao=bpy.data.images.new('AO',1024,1024,alpha=False,float_buffer=True)
ao.colorspace_settings.name='Non-Color'
target=nt.nodes.new('ShaderNodeTexImage')
target.image=ao
nt.nodes.active=target
bpy.ops.object.bake(type='AO',margin=4,margin_type='EXTEND',use_clear=True)
np.save(G/'tmp/v2_ao.npy',np.array(ao.pixels[:],np.float32).reshape(1024,1024,4)[:,:,0])
nt.nodes.remove(target)
bpy.data.images.remove(ao)
subprocess.run([shutil.which('python.exe'),str(G/'src/paint_v2.py')],check=True)
def tex(name,y,data=False):
    n=nt.nodes.new('ShaderNodeTexImage')
    n.location=(-930,y)
    n.image=bpy.data.images.load(str(STEM)+'_'+name+'.png')
    n.image.alpha_mode='CHANNEL_PACKED'
    if data: n.image.colorspace_settings.name='Non-Color'
    n.image.pack()
    return n
base=tex('basecolor',560)
occ=tex('ao',260,True)
em=tex('emission',-60)
met=tex('metallic',-370,True)
mix=nt.nodes.new('ShaderNodeMixRGB')
mix.blend_type='MULTIPLY'
mix.inputs[0].default_value=.7
mix.location=(-540,470)
nt.links.new(base.outputs[0],mix.inputs[1])
nt.links.new(occ.outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
nt.links.new(em.outputs[0],bs.inputs['Emission Color'])
bs.inputs['Emission Strength'].default_value=1
nt.links.new(met.outputs[0],bs.inputs['Metallic'])
inv=nt.nodes.new('ShaderNodeMath')
inv.operation='SUBTRACT'
inv.location=(-480,-260)
inv.inputs[0].default_value=1
nt.links.new(met.outputs[1],inv.inputs[1])
nt.links.new(inv.outputs[0],bs.inputs['Roughness'])
me.attributes.remove(me.attributes['finish'])
sc.view_settings.view_transform='Standard'
_game.export_fbx(MODEL.with_suffix('.fbx'),[obj,socket])
bpy.ops.wm.save_as_mainfile(filepath=str(MODEL.with_suffix('.blend')))
MODEL.with_suffix('.json').write_text(json.dumps(stats,indent=2)+'\n')
