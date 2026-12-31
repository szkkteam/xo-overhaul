"""python jobs.py [name ...] -> tmp/game.txt: each field officer beside his crew, seen by the battle camera at game size"""
import sys
from pathlib import Path
A = Path(__file__).resolve().parents[1]; E = '^default^default'
T = lambda s, f: (A/'textures'/s/f).with_suffix('').as_posix()
SP = {'psyon': dict(body='psyon/default/psyon_armour_heavy_purple', set='psyon_officer^2h^rifle^default',
                    tex=[('psyon_large_mediumarmour_purple', 'xo_field_officer_clr'), ('psyon_large_armoured_helmet_purple', 'xo_field_officer_clr')],
                    crew=[('warrior', 'psyon/default/psyon_armour_light_red'), ('elite', 'psyon/default/psyon_armour_heavy_red'), ('officer_van', 'psyon/default/psyon_armour_heavy_purple')]),
      'sebillian': dict(body='sebillian/default/small_medium_helmet', set='sebillian_warrior^2h^rifle^default',
                    tex=[('alb_armour', 'xo_field_officer_clr'), ('alb_helmet', 'xo_field_officer_helmet_clr')],
                    crew=[('soldier', 'sebillian/default/small_light'), ('warrior', 'sebillian/default/small_medium'), ('officer_van', 'sebillian/default/small_medium_helmet')]),
      'wraith': dict(body='wraith/default/wraith_officer', set='wraith^2h^rifle^default', tex=[('wraith_light_mat', 'xo_field_officer_clr')],
                    crew=[('soldier', 'wraith/default/wraith_soldier'), ('warrior', 'wraith/default/wraith_warrior'), ('officer_van', 'wraith/default/wraith_officer')])}
J = []
for s, k in SP.items():
    units = [('field', k['body'], ' '.join(f'tex={m}:_MainTex:{T(s, f)}' for m, f in k['tex'])+' scale=1.12')]+[(n, b, '') for n, b in k['crew']]
    for n, body, fl in units:
        for v, yaw in (('a', 200), ('b', 30)):
            J.append(f'{s}_{n}_{v}|{body}{E}|alien_plasma_rifle|-|{k["set"]}|idle1|{yaw}|{fl} game')
        J.append(f'{s}_{n}_big|{body}{E}|alien_plasma_rifle|-|{k["set"]}|idle1|155|{fl} pitch=30')
(A/'tmp/game.txt').write_text('\n'.join(J)); print(len(J))
