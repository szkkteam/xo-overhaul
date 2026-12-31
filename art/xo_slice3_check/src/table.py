from anim import *
crc=lambda s: zlib.crc32(s.encode())&0xffffffff
ctl=[c for c in D['controllers']['AnimatorController:basic'] if c in C]
def check(p,q):
    """query like game: family^hands^set[^off]"""
    f=fam(p)[0]; r=select(['animations',f]+q)
    if not r: return None
    s=r[0]; miss=[];own=collections.Counter();vals=[]
    for k in ctl:
        v,o=find(s,k)
        if v: own[o]+=1; vals.append((C[k]['name'],v,o))
        else: miss.append(C[k]['name'])
    for t in TG:
        v,o=target(s,t)
        if v: vals.append((t,v,o))
        else: miss.append(t)
    av=rootcomp(p)['Animator']['m_Avatar'][3:]; paths=set(D['prefabs'][p])
    hs={crc(x) for x in paths}
    un={}
    for n,v,o in vals:
        t=set(C[v]['tr']); u=t-hs
        if t and u: un[n]=(len(u),len(t))
    return s,len(r),miss,own,vals,un
SP={'psyon':['psyon_jumpsuit_red','psyon_jumpsuit_purple','psyon_armour_light_red','psyon_armour_heavy_purple','psyon_armour_heavy_red','psyon_powerarmour_red'],
 'sebillian':['small_light','small_medium','small_heavy','small_powerarmor'],'wraith':['wraith_soldier','wraith_warrior','wraith_officer','wraith_elite'],
 'andron':['andron_tier1','andron_tier2','andron_tier2_large','andron_tier3'],'secton':['small_red','small_mediumarmored_red','small_armored_red'],'brute':['large_light']}
if __name__=='__main__':
    for sp,l in SP.items():
        for a in l:
            p=f'actor/combatant/{sp}/default/{a}^default^default.prefab'
            for q in (['1h','pistol'],['2h','rifle'],['2h','sniper'],['2h','lmg'],['1h','shield'],['1h','pistol','shield'],['1h','default','shield']):
                r=check(p,q)
                if not r: print(sp,a,q,'-> NO SET (engine logs error, keeps previous clips)'); continue
                s,n,miss,own,vals,un=r
                shoot={x:C[v]['name']+'@'+o.split('^',1)[1] for x,v,o in vals if x in('aim','shoot','startshoot','idle1','lowcov_aim','death')}
                print(sp,a,q,'->',s,'n=',n,'miss',[m for m in miss if 'psionic' not in m and 'empty' not in m],'unbound',un); print('      ',shoot)
