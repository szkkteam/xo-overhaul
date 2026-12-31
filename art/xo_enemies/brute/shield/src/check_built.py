"""check_fit.py on the BUILT prefab (tmp/item.txt from src/unity/DumpItem.cs): python src/check_built.py"""
from check_fit import *
T={}
for l in open(H+'tmp/item.txt'):
    n,*v=l.split(); T.setdefault(n,[]).append(v)
T={k:to_plate(np.array(v,float).reshape(-1,3)).reshape(-1,3,3) for k,v in T.items()}
for s in('undamaged','damaged'):
    p=np.concatenate([v for k,v in T.items() if k.startswith(s+'/shield')]); g=np.concatenate([v for k,v in T.items() if k.startswith(s+'/grip')]); print('##',s,len(p),'+',len(g),'tris, plate bounds',p.reshape(-1,3).min(0).round(3),p.reshape(-1,3).max(0).round(3)); report(p,g)
