import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../xo_slice3_check/src']
from anim import *
J=[]; E='^default^default'
def job(out,body,main,off,q,pose,flags=''):
    s=select(['animations',fam(f'actor/combatant/{body}.prefab')[0]]+q); J.append('|'.join([out,body,main,off,s[0][11:],pose,'150',flags+f' bake={out}'+(' mats' if pose=='idle1' else '')]))
for n,b,w,f in(('praetor','large_powerarmor','alien_fusion_lmg','rep'),('chief','large_powerarmor_helmet','alien_plasma_lmg','rep'),('elite','large_heavy','alien_plasma_lmg','')):
    for p in('none','idle1','aim','t:leftFootRun','death@0.97'):
        if p in('none','death@0.97') and n!='praetor': continue
        job(f'{n}_{p.replace(":","").replace("@0.97","")}','brute/default/'+b+E,w,'-',['2h','rifle'],p,f)
for n,b,w in(('droid','andron_tier3','human_gauss_lmg'),('andron1','andron_tier1','alien_plasma_rifle')):
    for p in('none','idle1','shoot','t:leftFootRun','death@0.97'):
        if n!='droid' and p!='idle1': continue
        job(f'{n}_{p.replace(":","").replace("@0.97","")}','andron/default/'+b+E,w,'-',['2h','lmg'],p)
for p in('none','idle1','shoot','t:leftFootRun'): job(f'drone_{p.replace(":","")}','drone/default/cyberdrone_heavy'+E,'empty','alien_shield_cyberdrone_heavy',['1h','invisible','shield'],p)
open(H+'/../tmp/bake_jobs.txt','w').write('\n'.join(J)); print(len(J))
