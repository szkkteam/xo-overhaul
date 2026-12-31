import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../../xo_slice3_check/src')
from anim import *
J=[]; clean=lambda p:p.replace(':','').replace('@0.97','')
def job(out,body,main,off,q,pose,yaw=150,flags=''):
    s=select(['animations',fam(f'actor/combatant/{body}.prefab')[0]]+q); J.append('|'.join([out,body,main,off,s[0][11:],pose,str(yaw),flags]))
E='^default^default'
for n in('ivory','violet','gold'):
    t=f'rep tex=brute_armoured:_MainTex:praetor_{n} tex=brute_armoured:_EmissionMap:praetor_em '
    for p in ['idle1','aim','t:leftFootRun','death@0.97']+(['shoot','lowcov_idle','lowcov_aim','hitreact'] if n=='ivory' else []):
        for v,x in(('front',''),('game','pitch=48')): job(f'p_{n}_{clean(p)}_{v}','brute/default/large_powerarmor'+E,'alien_fusion_lmg','-',['2h','rifle'],p,150,t+x)
for b,m,k in(('andron_tier3','andron_warrior_red','w'),('andron_tier2_large','andron_guard_blue_dark','g')):
    t=f'tex={m}:_MainTex:droid_{k}_clr tex={m}:_EmissionMap:droid_{k}_em '
    for g in('human_ballistic_lmg','human_laser_hmg','human_gauss_lmg','human_fusion_lmg'):
        for p in(['idle1','aim','shoot','t:leftFootRun','lowcov_idle','lowcov_aim','hitreact','death@0.97'] if g=='human_gauss_lmg' and k=='w' else ['idle1','shoot']):
            for v,x in(('front',''),('game','pitch=48')): job(f'e_{k}_{g}_{clean(p)}_{v}',f'andron/default/{b}'+E,g,'-',['2h','lmg'],p,150,t+x)
for t in('andron_tier1','andron_tier2','andron_tier2_large','andron_tier3'): job(f'd_{t}_game',f'andron/default/{t}'+E,'alien_plasma_rifle','-',['2h','rifle'],'idle1',150,'pitch=48')
T=' '.join(f'tex={a}' for a in('cyberdrone_upper_heavy:_MainTex:gun_upper','cyberdrone_upper_heavy:_EmissionMap:gun_upper_em','cyberdrone_lower_heavy:_MainTex:gun_lower','cyberdrone_lower_emis:_MainTex:gun_glow','cyberdrone_lower_emis:_EmissionMap:gun_glow_em','cyberdrone_organic:_MainTex:gun_organic'))
SH='alien_shield_cyberdrone_heavy'; B='drone/default/cyberdrone_heavy'+E
V=[('a_vanilla','empty',SH,''),('b_single','alien_magnetic_lmg',SH,T),('c_side','empty',SH,T+' twin=alien_magnetic_lmg@0.52,-0.12,-0.15,1.0'),('d_chin','empty',SH,T+' twin=alien_magnetic_lmg@0.13,-0.38,-0.12,1.0'),('e_show','empty','-',T+' show=upper_heavy_mesh twin=alien_magnetic_lmg@0.52,-0.12,-0.15,1.0')]
for n,w,o,f in V:
    for p in('idle1','shoot') if n!='c_side' else('idle1','shoot','t:leftFootRun','hitreact'):
        for v,y,x in(('front',150,''),('game',150,' pitch=48'),('side',90,'')): job(f'h_{n}_{clean(p)}_{v}',B,w,o,['1h','invisible','shield'],p,y,f+x+(' mounts' if v=='front' else ''))
open(H+'/../tmp/jobs2.txt','w').write('\n'.join(J)); print(len(J))
