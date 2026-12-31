import UnityPy,struct,sys,os
from UnityPy.helpers.MeshHelper import MeshHandler
out=sys.argv[1]; want=sys.argv[3].split(';')
def dump(b,filt):
    e=UnityPy.load(b)
    for o in e.objects:
        if o.type.name!='Mesh': continue
        n=o.peek_name() or ''
        if filt and not any(w in n.lower() for w in want): continue
        m=o.read(); h=MeshHandler(m); h.process(); v=h.m_Vertices; tr=[i for sub in h.get_triangles() for t in sub for i in t]
        with open(f'{out}/{n}_{len(v)}.bin','wb') as f:
            f.write(struct.pack('<i',len(v))); [f.write(struct.pack('<3f',*p[:3])) for p in v]; f.write(struct.pack('<i',len(tr))); f.write(struct.pack(f'<{len(tr)}i',*tr))
        print(n,len(v),len(tr)//3,[round(max(p[k] for p in v)-min(p[k] for p in v),3) for k in range(3)])
for b in sys.argv[2].split(';'): dump(b,'generated_' in b)
