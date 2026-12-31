"""Shield FBX held by the posed Brute (vanilla clips), front / left / game camera. Fixed cameras: do not edit, compare versions with it.
  blender --background --factory-startup --python src/pose_render.py -- <model.fbx> <out.png> [--state undamaged|damaged] [--poses idle1,aim,lowcov_idle] [--tex <stem>]
<stem>_basecolor.png and <stem>_emission.png are bound to every object. One row per camera, one column per pose."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,math,argparse,numpy as np
from mathutils import Matrix,Vector
from fitlib import *
ap=argparse.ArgumentParser(); ap.add_argument('fbx'); ap.add_argument('out'); ap.add_argument('--state',default='undamaged'); ap.add_argument('--poses',default='idle1,aim,lowcov_idle,t:leftFootRun'); ap.add_argument('--tex'); ap.add_argument('--px',type=int,default=420)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]); C=np.array([[-1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1.]]); f=Fit('large_light'); P=a.poses.split(',')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); S=bpy.context.scene
def mat(n,col,stem=None):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=.6
    if stem:
        for suf,sock in(('_basecolor','Base Color'),('_emission','Emission Color')):
            if os.path.exists(stem+suf+'.png'):
                t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.abspath(stem+suf+'.png')); m.node_tree.links.new(t.outputs[0],b.inputs[sock])
                if suf=='_emission': b.inputs['Emission Strength'].default_value=1.4
    return m
skin=mat('skin',(.16,.2,.09)); arm=mat('arm',(.05,.06,.12)); sh=mat('sh',(.1,.1,.12),a.tex)
bpy.ops.import_scene.fbx(filepath=os.path.abspath(a.fbx)); src=[o for o in S.objects if o.type=='MESH' and (o.name.startswith('grip') or o.name.startswith('shield_'+a.state))]
loc={o:np.array(o.matrix_world) for o in src}
for o in list(S.objects):
    o.hide_render=True
W=2.0
for i,p in enumerate(P):
    k=[j for j,x in enumerate(f.fr) if x[0]==p][0]; L=f.fr[k][4]; w=(f.verts(k)@L[:3,:3].T+L[:3,3]); w=np.c_[-w[:,0]+i*20,-w[:,2],w[:,1]]
    me=bpy.data.meshes.new(p); me.from_pydata(w.tolist(),[],f.t.tolist()); me.materials.append(skin); me.materials.append(arm); n0=len(f.t)
    pa=np.repeat(np.arange(len(f.parts)),[int(x[1]) for x in f.parts]); me.polygons.foreach_set('material_index',(pa[f.t[:,0]]==4).astype(int)); me.polygons.foreach_set('use_smooth',[True]*n0); S.collection.objects.link(bpy.data.objects.new(p,me))
    PL=np.eye(4); PL[:3,:3]=R; PL[:3,3]=T; M=C@L@PL@np.linalg.inv(C); M[0,3]+=i*20
    for o in src:
        c=bpy.data.objects.new(o.name+str(i),o.data); S.collection.objects.link(c); c.matrix_world=Matrix((M@loc[o]).tolist())
        if a.tex: c.material_slots[0].link='OBJECT'; c.material_slots[0].material=sh
S.render.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=24; S.cycles.use_denoising=True; S.render.resolution_x=S.render.resolution_y=a.px; S.view_settings.view_transform='Standard'
wd=bpy.data.worlds.new('w'); S.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.3,.32,.36,1)
for r,e in(((50,0,30),2.2),((60,0,-60),1.0)): l=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); l.data.energy=e; l.rotation_euler=[math.radians(v) for v in r]; S.collection.objects.link(l)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera=cam; cam.data.angle=math.radians(22)
os.makedirs(H+'tmp/pr',exist_ok=True); im=[]
for v,(yaw,pit) in(('front',(0,12)),('left',(40,12)),('game',(35,48))):
    for i,p in enumerate(P):
        t=Vector((i*20,0,.68)); y,q=math.radians(yaw),math.radians(pit); cam.location=t+5.2*Vector((math.sin(y)*math.cos(q),-math.cos(y)*math.cos(q),math.sin(q))); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
        S.render.filepath=os.path.abspath(H+f'tmp/pr/{v}{i}.png'); bpy.ops.render.render(write_still=True); g=bpy.data.images.load(S.render.filepath); x=np.empty(a.px*a.px*4,np.float32); g.pixels.foreach_get(x); im.append(x.reshape(a.px,a.px,4)); bpy.data.images.remove(g)
n=len(P); A=np.concatenate([np.concatenate(im[r*n:(r+1)*n],1) for r in(2,1,0)],0); o=bpy.data.images.new('o',A.shape[1],A.shape[0]); o.pixels.foreach_set(A.ravel()); o.filepath_raw=os.path.abspath(a.out); o.file_format='PNG'; o.save(); print('[pose]',a.out)
