import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import jobs2 as j; J=j.J; J.clear(); E=j.E
for b in('andron_tier3','andron_tier2_large'):
    for g in('alien_plasma_rifle','alien_plasma_lmg','human_gauss_lmg'):
        for p in('aim@0.0','aim@1.0','shoot'): j.job(f'k_{b}_{g}_{p.replace("@","")}',f'andron/default/{b}'+E,g,'-',['2h','lmg'],p,150,'')
t='rep tex=brute_armoured:_MainTex:praetor_ivory2 tex=brute_armoured:_EmissionMap:praetor_em '
for p in('idle1','aim','shoot','t:leftFootRun','lowcov_idle','lowcov_aim','hitreact','death@0.97'):
    for v,x in(('front',''),('game','pitch=48')): j.job(f'q_{j.clean(p)}_{v}','brute/default/large_powerarmor'+E,'alien_fusion_lmg','-',['2h','rifle'],p,150,t+x)
W=' twin=alien_magnetic_lmg@'
for n,o,f in(('chin',j.SH,W+'0.13,-0.38,-0.12,1.0'),('side',j.SH,W+'0.43,-0.12,-0.10,1.0'),('show','-',' show=upper_heavy_mesh'+W+'0.13,-0.38,-0.12,1.0')):
    for p in('idle1','shoot','t:leftFootRun','hitreact'):
        for v,y,x in(('front',150,''),('game',150,' pitch=48'),('side',90,'')): j.job(f'i_{n}_{j.clean(p)}_{v}',j.B,'empty',o,['1h','invisible','shield'],p,y,j.T+f+x+(' mounts' if v=='front' else ''))
open(H+'/../tmp/jobs3.txt','w').write('\n'.join(J)); print(len(J))
