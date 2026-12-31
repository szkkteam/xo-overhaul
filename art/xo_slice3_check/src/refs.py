"""Resolve asset refs (icons, sounds, prefabs) of the checked templates against the core index, and compare shield clip sets."""
from anim import *
import sys
R='C:/workspace/xenonauts-mods/'; sys.path.insert(0,R+'tools'); import x2
idx=set(x2.core_assets()); V=R+'reference/vanilla/template/'
SC=dict(GC='groundcombat',ST='strategy',NL='common',MM='mainmenu'); T=dict(png='texture',ogg='audio',prefab='prefab')
for f in ['item/weapon/'+w for w in 'alien_magnetic_sniper alien_plasma_sniper alien_magnetic_shotgun alien_plasma_shotgun alien_shield_energy vehicle_lmg_laser vehicle_lmg_gauss vehicle_smokelauncher vehicle_rangefinder_advanced'.split()]+['item/ammo/'+w for w in 'alien_mag_clip alien_plasma_cell vehicle_lmg_laser vehicle_lmg_gauss vehicle_smokelauncher'.split()]:
    for s in ('groundcombat','strategy'):
        t=open(V+f'{s}/{f}.json',encoding='utf-8-sig').read(); rs=set(re.findall(r'"(GC|ST|NL)-::-([^"]+\.(png|ogg|prefab))"',t))
        bad=[p for a,p,e in rs if f'{T[e]}/{SC[a]}/{p}' not in idx]; print(s[:2],f,len(rs),'refs, missing:',bad)
def clipset(n): 
    s='animations^'+n; o={}
    for k in {k for c in D['controllers'].values() for k in c if k in C}:
        v,_=find(s,k)
        if v: o[C[k]['name']]=v
    for t in TG: o['t:'+t]=target(s,t)[0]
    return o
for a,b in (('sebillian_warrior^1h^pistol^shield','sebillian_warrior^1h^pistol^default'),('sebillian_brute^1h^pistol^shield','sebillian_brute^1h^pistol^default'),('human^1h^pistol^shield','human^1h^pistol^default')):
    x,y=clipset(a),clipset(b); same=[k for k in x if x[k]==y.get(k)]; print(a,'clips',len(x),'identical to no-shield set:',len(same),'different:',[k for k in x if x[k]!=y.get(k)][:12],'none:',[k for k in x if not x[k]])
