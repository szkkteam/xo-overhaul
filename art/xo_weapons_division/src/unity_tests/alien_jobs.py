"""alien_jobs.py <out file> <gun;gun> [poses;] : carriers of the late alien guns, clips as the game picks them"""
import sys,os; sys.path.insert(0,'C:/workspace/xenonauts-mods/art/xo_slice3_check/src')
from anim import *
E='^default^default'; J=[]
B={'seb':'sebillian/default/large_heavy','wra':'wraith/default/wraith_elite','psy':'psyon/default/psyon_powerarmour_red','and':'andron/default/andron_tier2_large'}
poses=sys.argv[3].split(';') if len(sys.argv)>3 else ['idle1','aim','lowcov_aim','t:leftFootRun']
for g in sys.argv[2].split(';'):
    for k,b in B.items():
        f=fam(f'actor/combatant/{b}{E}.prefab')[0]; s=select(['animations',f,'2h','rifle'])
        if g==sys.argv[2].split(';')[0]: print(k,f,s)
        for p in poses:
            for v,y,x in(('l',90,'pitch=8'),('r',-90,'pitch=8'),('game',40,'pitch=48')): J.append('|'.join([f'{g}_{k}_{p.replace(":","")}_{v}',b+E,g,'-',s[0][11:],p,str(y),x]))
open(sys.argv[1],'w').write('\n'.join(J)); print(len(J))
