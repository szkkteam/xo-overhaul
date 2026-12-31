"""Blender background QA on the deliverables, including all supplied palm poses."""
from pathlib import Path
import bpy,sys,math,json,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
G=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(G.parent/'src'))
sys.dont_write_bytecode=True
import geo
file=G/'models/twin_gun_v2'
data=json.loads(file.with_suffix('.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(file.with_suffix('.blend')))
def check(o):
    assert o.name=='twin_gun' and len(o.data.materials)==1
    print('world transform',o.matrix_world)
    assert np.allclose(np.array(o.matrix_world),np.eye(4),atol=.000001)
    m=o.data
    assert len(m.polygons)==data['tris'] and all(len(f.vertices)==3 for f in m.polygons)
    v=np.array([p.co[:] for p in m.vertices])
    assert np.allclose(v.min(0),data['bounds']['min'],atol=1e-6)
    assert np.allclose(v.max(0),data['bounds']['max'],atol=1e-6)
    vertset=set(map(tuple,(v*1e5).round().astype(int)))
    assert all((-x,y,z) in vertset for x,y,z in vertset)
    print('Verified',o.name,len(m.vertices),len(m.polygons),'custom normals',m.has_custom_normals)
    return np.array([a.uv[:] for a in m.uv_layers.active.data]).reshape(-1,3,2)
def check_socket():
    assert len(bpy.context.scene.objects)==2
    m=bpy.data.objects['muzzle']
    print('Socket',m.matrix_world,flush=True)
    assert m.type=='EMPTY' and m.parent is None
    assert np.allclose(m.location, data['muzzle_socket'],atol=1.e-6)
    assert np.allclose(m.matrix_world.to_3x3(),np.eye(3),atol=1.e-6)
    assert abs(m.location.y-data['bounds']['min'][1]+.01)<1.e-6
check_socket()
src=check(bpy.data.objects['twin_gun'])
assert sum(bool(i.packed_file) for i in bpy.data.images)==4
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(file.with_suffix('.fbx')),bake_space_transform=True)
check_socket()
gun=bpy.data.objects['twin_gun']
dst=check(gun)
assert np.allclose(src,dst,atol=1.e-6)
assert dst.min()>=0 and dst.max()<=1
bm=bmesh.new()
bm.from_mesh(gun.data)
assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
bm.faces.ensure_lookup_table()
A=BVHTree.FromBMesh(bm)
bad=[(i,j) for i,j in A.overlap(A) if i<j and not set(bm.faces[i].verts)&set(bm.faces[j].verts)]
assert not bad,bad[:10]
for pose,(h,d,t) in {'none':(.798,.485,0),'idle1':(.797,.486,0),'shoot':(.835,.314,-5.8),'tleftFootRun':(.717,.495,12.7)}.items():
    xyz,_,_,f=next(a for (group,mat),a in geo.load(geo.GEO/f'drone_{pose}.obj').items() if mat=='cyberdrone_lower_heavy')
    v=(xyz-[0,h,d])[:,[0,2,1]]*[-1,-1,1]
    v=v@np.array(Matrix.Rotation(math.radians(t),3,'X'))
    B=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    centres=np.array([bm.faces[i].calc_center_median()[:] for i,j in A.overlap(B)])
    print(pose,'hull intersection pairs',len(centres),'gun faces at',centres.min(0).round(3),centres.max(0).round(3))
    assert centres[:,0].min()<-.10 and centres[:,0].max()>.10
    assert centres[:,1].min()>-.100
bm.free()
print('PASS: blend, FBX, shell and pose contacts')
