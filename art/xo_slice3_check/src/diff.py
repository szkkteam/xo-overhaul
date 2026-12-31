"""Structural prefab diff. python diff.py <a> <b> [max]  (paths under prefab/groundcombat/, no .prefab)"""
import sys
from anim import *
def flat(x,p=''):
    if isinstance(x,dict):
        for k,v in x.items(): yield from flat(v,p+'.'+str(k))
    elif isinstance(x,list):
        for i,v in enumerate(x): yield from flat(v,p+f'[{i}]')
    else: yield p,x
def diff(a,b,maxn=40):
    A,B=D['prefabs'][a+'.prefab'],D['prefabs'][b+'.prefab']; print('\n#####',a.split('/')[-1],'|vs|',b.split('/')[-1]); print(' only A:',[k for k in A if k not in B][:40]); print(' only B:',[k for k in B if k not in A][:40]); c=0
    for n in A:
        if n not in B: continue
        g,h=A[n],B[n]
        if g['layer']!=h['layer'] or g['active']!=h['active']: print('  LAYER/ACTIVE',n,g['layer'],h['layer'],g['active'],h['active'])
        ca,cb=[x[0] for x in g['comps']],[x[0] for x in h['comps']]
        if sorted(ca)!=sorted(cb): print('  COMPS',n,'A:',ca,'B:',cb)
        db={}
        for k,t in h['comps']: db.setdefault(k,[]).append(t)
        for k,t in g['comps']:
            if not db.get(k): continue
            u=db[k].pop(0); fa,fb=dict(flat(t)),dict(flat(u))
            for q in sorted(set(fa)|set(fb)):
                x,y=fa.get(q),fb.get(q)
                if x!=y and 'default' not in q and not (isinstance(x,(int,float)) and isinstance(y,(int,float)) and abs(x-y)<2e-3):
                    c+=1
                    if c<=maxn: print('   ',n[-40:],k,q[:70],'|',str(x)[:110],'|',str(y)[:110])
    print('  value diffs:',c)
def nulls(a):
    for n,g in D['prefabs'][a+'.prefab'].items():
        for k,t in g['comps']:
            l=[q for q,v in flat(t) if isinstance(v,str) and ('DANG' in v or 'MISSING' in v or (v=='-> NULL' and k not in('Transform','ParticleSystem','ParticleSystemRenderer','AudioSource')))]
            l=[q for q in l if not re.search('m_ProbeAnchor|m_LightProbe|m_StaticBatch|m_AdditionalVertex|m_Material$|bendGoal|\.target$|m_Script|Navigation',q)]
            if l: print('  null',n[-40:] or '(root)',k,len(l),l[:8])
if __name__=='__main__': 
    a,b=sys.argv[1:3]; diff(a,b,int(sys.argv[3]) if len(sys.argv)>3 else 40); print('nulls',a); nulls(a); print('nulls',b); nulls(b)
