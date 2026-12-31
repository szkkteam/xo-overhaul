import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../../xo_slice3_check/src')
from anim import *
J=[]; clean=lambda p:p.replace(':','').replace('@0.97','')
def job(out,body,main,off,q,pose,yaw=150,flags=''):
    s=select(['animations',fam(f'actor/combatant/{body}.prefab')[0]]+q)
    J.append('|'.join([out,body,main,off,s[0][11:] if s else '-',pose,str(yaw),flags]))
E='^default^default'; PO=['idle1','aim','shoot','t:leftFootRun','lowcov_idle','lowcov_aim','hitreact','death@0.97']
for n,b,w,f in(('elite','brute/default/large_heavy','alien_plasma_lmg',''),('chief','brute/default/large_powerarmor_helmet','alien_plasma_lmg','rep '),('praetor','brute/default/large_powerarmor','alien_fusion_lmg','rep '),('praetor_norep','brute/default/large_powerarmor','alien_fusion_lmg','')):
    for p in PO:
        if n=='praetor_norep' and p!='aim': continue
        for v,y,x in(('front',150,''),('game',150,'pitch=48')): job(f'b_{n}_{clean(p)}_{v}',b+E,w,'-',['2h','rifle'],p,y,f+x+(' mats' if p=='idle1' and v=='front' else ''))
for t in('andron_tier1','andron_tier2','andron_tier2_large','andron_tier3'):
    job(f'd_{t}_line','andron/default/'+t+E,'alien_plasma_rifle','-',['2h','rifle'],'idle1',150,'mats')
for g in('human_ballistic_lmg','human_laser_hmg','human_gauss_lmg','human_fusion_lmg','vehicle_lmg_ballistic'):
    for p in PO+(['idle2','jumpdown','t:idleToRun','t:jumpDown','t:climbUp','lowcov_shoot'] if g=='human_gauss_lmg' else []): job(f'd_{g}_{clean(p)}','andron/default/andron_tier3'+E,g,'-',['2h','lmg'],p,150,'mats' if p=='idle1' else '')
for b,sh in(('cyberdrone','alien_shield_cyberdrone'),('cyberdrone_heavy','alien_shield_cyberdrone_heavy')):
    for p in('idle1','aim','shoot','t:leftFootRun','hitreact','death@0.97'):
        for y,v,x in((150,'front',''),(150,'game','pitch=48'),(330,'back','')): job(f'g_{b}_{clean(p)}_{v}',f'drone/default/{b}'+E,'empty',sh,['1h','invisible','shield'],p,y,x+(' mats mounts' if p=='idle1' and v=='front' else ''))
    job(f'g_{b}_noshield',f'drone/default/{b}'+E,'empty','-',['1h','invisible'],'idle1',150,'')
    job(f'g_{b}_side',f'drone/default/{b}'+E,'empty',sh,['1h','invisible','shield'],'idle1',90,'')
open(H+'/../tmp/jobs1.txt','w').write('\n'.join(J)); print(len(J)); print('\n'.join(j for j in J if 'line' in j or 'noshield' in j))
