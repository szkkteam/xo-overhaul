"""Unity job list of the finished paint: python jobs6.py -> tmp/final6.txt. Battle camera, one distance for every unit."""
from jobs import U, E, S, A, ours, stem, MARS, MARSX
MODS = A.parents[1]/'mods/_xo_next/texture/groundcombat/actor/combatant/drone/xo_gundrone'
def maps(unit, only=None):
    x = {}
    for f in (A/'textures'/unit).glob('*.png'):
        if only and not f.stem.startswith(only): continue
        if f.stem.endswith('_em'): x[f.stem[:-3]+':_EmissionMap'] = stem(f)
        elif f.stem.endswith('_spec'): x[f.stem[:-5]+':_SpecGlossMap'] = stem(f)
        else: x[f.stem+':_MainTex'] = stem(f)
    return x
GUNDRONE = {k: stem(MODS/f'xo_gundrone_{v}.png') for k, v in (('cyberdrone_upper_heavy:_MainTex', 'upper_clr'), ('cyberdrone_upper_heavy:_EmissionMap', 'upper_em'),
    ('cyberdrone_lower_heavy:_MainTex', 'lower_clr'), ('cyberdrone_organic:_MainTex', 'organic_clr'), ('cyberdrone_lower_emis:_MainTex', 'glow_clr'),
    ('cyberdrone_lower_emis:_EmissionMap', 'glow_em'))}
DR, DS = 'drone/default/cyberdrone_heavy', 'drone^default^default^default'
AT2, ATL = 'andron/default/andron_tier2', 'andron/default/andron_tier2_large'
# name: body, gun, off hand, animation set, scale, maps, flags
V = {k: U[k]+('',) for k in ('hunter', 'scimitar', 'siege', 'spiritwolf', 'timberwolf')}
V.update({
 'mars': (MARSX, 'vehicle_lmg_ballistic', 'vehicle_smg', '-', 1.0, {}, ''),
 'laser': (MARSX, 'vehicle_cannon_laser', '-', '-', 1.2, ours('siege'), ''),
 'goliath': (DR, '-', 'alien_shield_cyberdrone_heavy', DS, 1.35, maps('goliath'), 'gunbig'),
 'gundrone': (DR, '-', 'alien_shield_cyberdrone_heavy', DS, 1.0, GUNDRONE, ''),
 'cyberdrone': (DR, '-', 'alien_shield_cyberdrone_heavy', DS, 1.0, {}, ''),
 'walker': (ATL, 'alien_fusion_lmg', '-', S, 1.45, maps('walker'), ''),
 'elite': (ATL, 'alien_plasma_rifle', '-', S, 1.0, {}, ''),
 'andronx': U['andronx']+('',),
 'lance': (AT2, 'alien_plasma_sniper', '-', S, 1.0, maps('lance'), ''),
 'sniper': (AT2, 'alien_plasma_sniper', '-', S, 1.0, {}, '')})
def job(out, u, yaw, fl='', pose='idle1'):
    body, g, off, aset, k, tex, extra = V[u]
    flags = ' '.join(f'tex={a}:{v}' for a, v in tex.items())+f' scale={k} {extra} {fl}'
    return '|'.join((out, body+E, g, off, aset, pose, str(yaw), flags))
J = []
for u in V:
    J += [job(f'f_{u}_game', u, 150, 'pitch=48 soldier'), job(f'f_{u}_gameb', u, 320, 'pitch=48 soldier'), job(f'f_{u}_front', u, 155)]
if __name__ == '__main__': (A/'tmp/final6.txt').write_text('\n'.join(J)); print(len(J))
