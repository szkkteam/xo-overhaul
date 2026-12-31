"""Step 1: andron_tier2_large with two-hand LMGs against tier3 and tier2 (control), and baked meshes + vanilla maps of all slice 5 bodies and their peers."""
import sys
from pathlib import Path
A = Path(__file__).resolve().parents[1]; J = []; E = '^default^default'
def add(n, body, main, off, aset, pose, yaw, fl=''): J.append('|'.join((n, body+E, main, off, aset, pose, str(yaw), fl)))
S = 'andron^2h^default^default'
for b, guns in (('andron_tier2_large', ('alien_fusion_lmg', 'alien_plasma_lmg', 'human_gauss_lmg', 'human_laser_hmg', 'human_ballistic_lmg')), ('andron_tier3', ('alien_plasma_lmg',)), ('andron_tier2', ('alien_plasma_lmg',))):
    for i, g in enumerate(guns):
        for n, p in (('idle', 'idle1'), ('aim', 'aim'), ('shoot', 'shoot'), ('run', 't:leftFootRun'), ('hit', 'hitreact'), ('down', 'death@0.97')):
            if i and n in ('run', 'hit', 'down'): continue
            for v, y in (('a', 140), ('b', 230)): add(f'k_{b}_{g}_{n}_{v}', 'andron/default/'+b, g, '-', S, p, y)
B = {'androl': 'andron/default/andron_tier2_large', 'andron1': 'andron/default/andron_tier1', 'andron2': 'andron/default/andron_tier2', 'andron3': 'andron/default/andron_tier3', 'psyp': 'psyon/default/psyon_powerarmour_purple', 'psyr': 'psyon/default/psyon_powerarmour_red', 'psyh': 'psyon/default/psyon_armour_heavy_purple', 'archon': 'psyon/default/large_archon', 'serv': 'servitor/default/servitor', 'servh': 'servitor/default/servitor_heavy', 'alpha': 'reaper/default/alpha', 'reaper': 'reaper/default/reaper', 'zombie': 'reaper/zombie/zombie', 'biter': 'biter/default/biter', 'drone': 'drone/default/cyberdrone'}
SET = {'and': (S, 'alien_plasma_lmg'), 'psy': ('psyon_officer^2h^rifle^default', 'alien_plasma_rifle'), 'arc': ('psyon_archon^2h^rifle^default', 'alien_plasma_rifle'), 'alp': ('reaper_alpha^default^default^default', '-'), 'rea': ('reaper^default^default^default', '-'), 'zom': ('-', '-'), 'bit': ('biter^default^default^default', '-'), 'dro': ('drone^default^default^default', '-')}
for k, b in B.items():
    s, g = SET.get(k[:3]) or (('servitor_heavy' if k == 'servh' else 'servitor')+'^default^default^default', '-')
    for p in ('none', 'idle1'): add(f'b_{k}_{p}', b, g if p != 'none' else '-', '-', s, p, 150, f'bake={k}_{p}'+(' mats' if p == 'idle1' else ''))
for b, g in (('andron_tier1', 'alien_plasma_rifle'), ('andron_tier3', 'alien_plasma_rifle'), ('andron_tier2_large', 'alien_plasma_rifle')):      # is the raised elbow in 'aim' the gun, the body or 12 IK steps?
    for f in ('', 'it1'):
        for v, y in (('a', 140), ('b', 230)): add(f'e_{b}_{g}_{f}_{v}', 'andron/default/'+b, g, '-', S, 'aim', y, f)
for v, y in (('a', 140), ('b', 230)): add(f'e_andron_tier2_large_lmg_it1_{v}', 'andron/default/andron_tier2_large', 'alien_fusion_lmg', '-', S, 'aim', y, 'it1')
(A/'tmp/jobs1.txt').write_text('\n'.join(J)); print(len(J))
