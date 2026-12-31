"""The Andron rig from the game bundles (only read): python rig.py
-> armour/ref/rig.json (bones: name, parent, bind pose position and axes) and armour/ref/body.obj (bind pose, one group per
dominant bone). ARMOUR SPACE = Blender coordinates: X = Unity x (the unit's right), Y = Unity z (front), Z = Unity y (up),
metres of the unscaled body, mesh bind space."""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tools/art')); sys.path.insert(0, str(ROOT/'tools'))
import unity_extract as ux
from UnityPy.helpers.MeshHelper import MeshHandler
OUT = ROOT/'art/xo_slice6_units/armour/ref'; OUT.mkdir(parents=True, exist_ok=True)
RX = r'prefab/groundcombat/actor/combatant/andron/default/andron_tier2_large\^default\^default'
env = ux.load_env(ux.bundles_for(RX).values(), deps=True)
(_, ref), = list(ux.container_items(env, RX))[:1]
def walk(go):
    yield go
    for c in go.m_Component:
        o, d = ux.deref(c.component if hasattr(c, 'component') else c[1])
        if o is not None and o.type.name in ('Transform', 'RectTransform'):
            for child in d.m_Children:
                _, t = ux.deref(child); _, g = ux.deref(t.m_GameObject); yield from walk(g)
smr = None
for go in walk(ref.deref().read()):
    for c in go.m_Component:
        o, d = ux.deref(c.component if hasattr(c, 'component') else c[1])
        if o is not None and o.type.name == 'SkinnedMeshRenderer' and 'andron' in ux.deref(d.m_Mesh)[1].m_Name.lower(): smr = d
mesh = ux.deref(smr.m_Mesh)[1]
h = MeshHandler(mesh); h.process()
V = np.array(h.m_Vertices, float)[:, :3]
tris = np.array([t for sub in h.get_triangles() for t in sub])
bi = np.array(h.m_BoneIndices); bw = np.array(h.m_BoneWeights) if h.m_BoneWeights else np.ones(bi.shape, float)
dom = bi[np.arange(len(bi)), bw.argmax(1)]
def arm(p): return np.array([p[0], p[2], p[1]])      # unity -> armour space
M = [np.array([[getattr(m, f'e{r}{c}') for c in range(4)] for r in range(4)]) for m in mesh.m_BindPose]
names, parents = [], []
for b in smr.m_Bones:
    _, t = ux.deref(b); _, g = ux.deref(t.m_GameObject); names.append(g.m_Name)
    _, pt = ux.deref(t.m_Father); parents.append(ux.deref(pt.m_GameObject)[1].m_Name if pt else None)
bones = []
for i, (n, p) in enumerate(zip(names, parents)):
    W = np.linalg.inv(M[i])      # bone -> mesh
    bones.append({'name': n, 'parent': p, 'head': arm(W[:3, 3]).round(4).tolist(),
                  'axes': [arm(W[:3, k]/np.linalg.norm(W[:3, k])).round(3).tolist() for k in range(3)],
                  'bindpose': M[i].round(6).tolist(), 'vertices': int((dom == i).sum())})
json.dump({'mesh': mesh.m_Name, 'bones': bones}, open(OUT/'rig.json', 'w'), indent=1)
with open(OUT/'body.obj', 'w') as f:
    for p in V: q = arm(p); f.write('v %.5f %.5f %.5f\n' % tuple(q))
    tb = dom[tris]
    group = np.array([np.bincount(r).argmax() for r in tb])
    for g in np.unique(group):
        f.write(f'g {names[g]}\no {names[g]}\n')
        for t in tris[group == g]: f.write('f %d %d %d\n' % (t[0]+1, t[2]+1, t[1]+1))      # the axis swap mirrors the winding
print(mesh.m_Name, len(V), 'verts', len(names), 'bones')
for b in bones:
    if b['vertices']: print(b['name'], b['parent'], b['head'], b['vertices'])
np.savez_compressed(OUT/'body.npz', v=V, t=tris, bi=bi, bw=bw, dom=dom)      # v in Unity mesh space
