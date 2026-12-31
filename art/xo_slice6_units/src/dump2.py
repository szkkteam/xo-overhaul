"""Siege's cannon and the smoke launcher: their vanilla maps. python dump2.py -> tmp/dump2.txt"""
from pathlib import Path
A = Path(__file__).resolve().parents[1]
E = '^default^default'
(A/'tmp/dump2.txt').write_text('\n'.join(f'bake_{g}|mechanical/xenonaut/mars_steel_extra_armour{E}|{g}|-|-|idle1|150|mats' for g in ('vehicle_cannon_gauss', 'vehicle_cannon_ballistic')))
