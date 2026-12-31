"""Bone matrices of the Timberwolf's clips (body at size 1, the MK3 cannon scaled with it): python dump_rig.py -> tmp/rig.txt"""
from pathlib import Path
A = Path(__file__).resolve().parents[1]
POSES = {'idle': ('idle1', 'human_gauss_lmg'), 'aim': ('aim', 'human_xo_division_cannon_mk3'), 'shoot': ('shoot', 'human_xo_division_cannon_mk3'),
         'walk0': ('t:leftFootRun@0.0', 'human_xo_division_cannon_mk3'), 'walk1': ('t:leftFootRun@0.25', 'human_xo_division_cannon_mk3'),
         'walk2': ('t:leftFootRun@0.5', 'human_xo_division_cannon_mk3'), 'walk3': ('t:leftFootRun@0.75', 'human_xo_division_cannon_mk3'),
         'hit': ('hitreact', 'human_gauss_lmg'), 'fall': ('death@0.5', 'human_gauss_lmg'), 'death': ('death@0.97', 'human_gauss_lmg')}
(A/'tmp/rig.txt').write_text('\n'.join(f'rig_{k}|andron/default/andron_tier2_large^default^default|{g}|-|andron^2h^default^default|{p}|150|rig={k}' for k, (p, g) in POSES.items()))
