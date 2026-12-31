"""Unity jobs: every gun and its vanilla peer in the hands of a Sebillian, a Wraith and an Andron, day and night, and a close view. python src/jobs.py -> tmp/jobs.txt (run with ../src/run.sh)"""
from pathlib import Path
G = Path(__file__).resolve().parents[1]; E = '^default^default'; t = lambda n: (G/'textures'/n).as_posix().replace(':', '%')
B = {'seb': ('sebillian/default/small_heavy', 'sebillian_warrior^2h^rifle^default', 'sebillian_warrior^1h^pistol^default'), 'wra': ('wraith/default/wraith_elite', 'wraith^2h^rifle^default', 'wraith^1h^pistol^default'), 'and': ('andron/default/andron_tier2_large', 'andron^2h^default^default', None)}
def tex(m, n, spec=False): return ' '.join(f'tex={m}:{p}:{t(n+s)}' for p, s in (('_MainTex', '_clr'), ('_EmissionMap', '_em'))+((('_SpecGlossMap', '_spec'),) if spec else ()))
W = {'fusr': ('alien_fusion_rifle', ''), 'massr': ('alien_fusion_rifle', tex('alien_fusion_rifle', 'xo_alien_mass_rifle')), 'fusl': ('alien_fusion_lmg', ''), 'massl': ('alien_fusion_lmg', tex('alien_fusion_lmg', 'xo_alien_mass_lmg')), 'plar': ('alien_plasma_rifle', ''), 'ionr': ('alien_plasma_rifle', tex('alien_plasma_rifle', 'xo_alien_ion_rifle', True)+' '+tex('alien_plasma_rifle_glow', 'xo_alien_ion_rifle')),
     'plap': ('alien_plasma_pistol', ''), 'ionp': ('alien_plasma_pistol', tex('alien_pistol', 'xo_alien_ion_pistol', True)+' '+tex('alien_pistol_glow', 'xo_alien_ion_pistol'))}
if __name__ == '__main__':
    J = []
    for b, (body, s2, s1) in B.items():
        for w, (g, x) in W.items():
            a = s1 if w in ('plap', 'ionp') else s2
            if a: J += ['|'.join((f'g_{b}_{w}_{v}', body+E, g, '-', a, 'idle1', str(y), f'{x} {f}')) for v, y, f in (('game', 210, 'pitch=48'), ('night', 210, 'pitch=48 night'))+((('close', 250, 'fov=11'),) if b == 'wra' else ())]
    (G/'tmp/jobs.txt').write_text('\n'.join(J)); print(len(J))
