"""Unity job list of the trial: python jobs.py -> tmp/trial.txt"""
from pathlib import Path
A = Path(__file__).resolve().parents[1]; E = '^default^default'; S = 'andron^2h^default^default'; B = 'sebillian_brute^2h^rifle^default'
S5 = A.parent/'xo_slice5_units/textures'
M = A.parents[1]/'mods/_xo_next/texture/groundcombat/actor/combatant/mechanical/xo_droid'
MARS, MARSX = 'mechanical/xenonaut/mars_steel', 'mechanical/xenonaut/mars_steel_extra_armour'
BIG = 'human_xo_division_cannon_mk3'
def stem(p): return p.with_suffix('').as_posix().replace(':', '%')
def ours(unit):
    out = {}
    for f in (A/'textures'/unit).glob('*.png'):
        if f.stem.endswith('_em'): out[f.stem[:-3]+':_EmissionMap'] = stem(f)
        else: out[f.stem+':_MainTex'] = stem(f)
    return out
def peer(mat, d, name, em=True):
    x = {mat+':_MainTex': stem(d/f'{name}_clr.png')}
    if em: x[mat+':_EmissionMap'] = stem(d/f'{name}_em.png')
    return x
# name: body, gun, off hand, animation set, scale, maps
U = {
 'hunter': (MARS, 'vehicle_rocket_standard', '-', '-', .9, ours('hunter')),
 'scimitar': (MARSX, 'vehicle_lmg_ballistic', 'vehicle_smg', '-', 1.0, ours('scimitar')),
 'siege': (MARSX, 'vehicle_cannon_gauss', '-', '-', 1.2, ours('siege')),
 'spiritwolf': ('andron/default/andron_tier3', 'human_gauss_lmg', '-', S, 1.2, ours('spiritwolf')),
 'timberwolf': ('andron/default/andron_tier2_large', 'human_gauss_lmg', '-', S, 1.3, ours('timberwolf')),
 'enforcer': ('brute/default/large_powerarmor_helmet', 'human_gauss_lmg', '-', B, 1.3, ours('enforcer')),
 'fallback': ('andron/default/andron_tier2_large', 'human_gauss_lmg', '-', S, 1.45, ours('enforcer_fallback')),
 'warrior': ('andron/default/andron_tier2', 'alien_plasma_rifle', '-', S, 1.0, {}),
 'elite': ('andron/default/andron_tier2_large', 'alien_plasma_rifle', '-', S, 1.0, {}),
 'andronx': ('andron/default/andron_tier2_large', 'alien_fusion_lmg', '-', S, 1.0, peer('andron_guard_blue_dark', S5, 'xo_andronx')),
 'mk3': ('andron/default/andron_tier3', 'human_gauss_lmg', '-', S, 1.0, peer('andron_warrior_red', S5, 'xo_droid_mk3')),
 'mk4': ('andron/default/andron_tier2_large', 'human_gauss_lmg', '-', S, 1.0, peer('andron_guard_blue_dark', S5, 'xo_droid_mk4'))}
MACHINES = ('hunter', 'scimitar', 'siege', 'spiritwolf', 'timberwolf', 'enforcer', 'fallback')
def job(out, u, pose, yaw, fl='', gun=None, scale=None):
    body, g, off, aset, k, tex = U[u]
    flags = ' '.join(f'tex={a}:{v}' for a, v in tex.items())+f' scale={scale or k}'+(' rep' if u == 'enforcer' else '')+' '+fl
    return '|'.join((out, body+E, gun or g, off, aset, pose, str(yaw), flags))
J = []
for u in MACHINES:
    J += [job(f'{u}_front', u, 'idle1', 155), job(f'{u}_back', u, 'idle1', 335, 'pitch=30'), job(f'{u}_game', u, 'idle1', 150, 'pitch=48 soldier'),
          job(f'{u}_gameb', u, 'idle1', 320, 'pitch=48 soldier')]
for u in ('hunter', 'siege'):
    J += [job(f'{u}_gunnormal', u, 'idle1', 125, 'pitch=20'), job(f'{u}_gunbig', u, 'idle1', 125, 'pitch=20 gunbig')]
for u in ('spiritwolf', 'timberwolf', 'enforcer', 'fallback'):
    J += [job(f'{u}_walk', u, 't:leftFootRun', 105), job(f'{u}_walk2', u, 't:leftFootRun@0.0', 105),
          job(f'{u}_aim', u, 'aim', 115, 'pitch=10', BIG), job(f'{u}_aimbig', u, 'aim', 115, 'pitch=10 gunbig', BIG),
          job(f'{u}_aimf', u, 'aim', 150, 'pitch=30', BIG), job(f'{u}_aimfbig', u, 'aim', 150, 'pitch=30 gunbig', BIG),
          job(f'{u}_stairs', u, 't:leftFootRun', 100, 'pitch=14 stairs')]
J += [job('enforcer_side', 'enforcer', 'idle1', 90), job('enforcer_rear', 'enforcer', 'idle1', 0, 'pitch=20')]
for u in ('warrior', 'elite', 'andronx', 'mk3', 'mk4', 'spiritwolf', 'timberwolf', 'fallback'):
    J += [job(f'row_{u}_game', u, 'idle1', 150, 'pitch=48'), job(f'row_{u}_gameb', u, 'idle1', 320, 'pitch=48')]
if __name__ == '__main__': (A/'tmp/trial.txt').write_text('\n'.join(J)); print(len(J))
