"""Jetpack prefabs and flying clips, from tmp/dump.json only."""
from table import *
X='actor/combatant/human/xenonaut/'
for p in sorted(D['prefabs']):
    if p.startswith(X) and 'jetpack' in p:
        P=D['prefabs'][p]; c=rootcomp(p)['HumanoidDataBehaviour']; g=[k for k in P if k.endswith('jetpack_glow')]; j=[k for k in P if k.endswith('/jetpack')]
        mats=[t['MATS'] for k in j for n,t in P[k]['comps'] if 'MATS' in t]
        print(p.split('/')[-1][:-7],'| ref',str(c.get('JumpPackParticleEffect'))[-14:],'| glow active',[P[k]['active'] for k in g],'| on',[k.split('/')[-2] for k in j],[m[0]['name'] for m in mats],'layers',{P[k]['layer'] for k in P},'fx',{P[k]['layer'] for k in P if 'vfx' in k})
for q in (['1h','pistol'],['2h','rifle'],['2h','sniper'],['2h','lmg'],['2h','heavy'],['1h','melee_swing'],['1h','pistol','shield']):
    r=select(['animations','human']+q); s=r[0]
    print('human',q,r,{t:(C[target(s,t)[0]]['name'],target(s,t)[1]) if target(s,t)[0] else None for t in('liftOffFlying','landFlying','idleFlying')})
for f in ('mars','ares'):
    r=select(['animations',f,'2h','lmg']); print(f,r,{C[k]['name']:C[v]['name'] for k,v in S[r[0]]['over'] if k in C and v in C},list(S[r[0]]['targets']))
