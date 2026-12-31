"""Step 1: bake each body (rest and idle) and export its vanilla maps: python dump.py -> tmp/dump.txt"""
from pathlib import Path
A = Path(__file__).resolve().parents[1]; J = []; E = '^default^default'
def job(n, body, gun, off, aset, pose, fl): J.append('|'.join((n, body+E, gun, off, aset, pose, '150', fl)))
for k, b, g, o, s in (('mars', 'mechanical/xenonaut/mars_steel', 'vehicle_rocket_standard', '-', '-'),
                      ('marsx', 'mechanical/xenonaut/mars_steel_extra_armour', 'vehicle_lmg_ballistic', 'vehicle_smg', '-'),
                      ('a3', 'andron/default/andron_tier3', 'human_gauss_lmg', '-', 'andron^2h^default^default'),
                      ('al', 'andron/default/andron_tier2_large', 'human_gauss_lmg', '-', 'andron^2h^default^default'),
                      ('brute', 'brute/default/large_powerarmor_helmet', 'human_gauss_lmg', '-', 'sebillian_brute^2h^rifle^default')):
    r = ' rep' if k == 'brute' else ''
    job(f'bake_{k}_none', b, '-', '-', s, 'none', f'bake={k}_none{r}')
    job(f'bake_{k}_idle', b, g, o, s, 'idle1', f'bake={k}_idle mats{r}')
(A/'tmp/dump.txt').write_text('\n'.join(J)); print(len(J))
