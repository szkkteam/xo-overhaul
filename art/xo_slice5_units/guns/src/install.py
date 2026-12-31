"""python src/install.py <mod>: checks sizes and alpha, copies the maps to mods/<mod>/texture/groundcombat/item/weapon/alien/{mass,ion}/"""
import shutil
from common import *
D = G.parents[2]/'mods'/sys.argv[1]/'texture/groundcombat/item/weapon/alien'; assert (G.parents[2]/'mods'/sys.argv[1]/'manifest.json').exists() and '_xo_slice' not in sys.argv[1]
for n, d, s, vs in (('xo_alien_mass_rifle', 'mass', 1024, None), ('xo_alien_mass_lmg', 'mass', 2048, None), ('xo_alien_ion_rifle', 'ion', 1024, 'alien_plasma_rifle/alien_plasma_rifle_specular'), ('xo_alien_ion_pistol', 'ion', 2048, 'alien_pistol/alien_pistol_specular')):
    for k in ('_clr', '_em')+(('_spec',) if vs else ()):
        im = Image.open(TEX/f'{n}{k}.png'); assert im.size == (s, s) and im.mode == 'RGBA', (n, k, im.size, im.mode); (D/d).mkdir(parents=True, exist_ok=True); shutil.copyfile(TEX/f'{n}{k}.png', D/d/f'{n}{k}.png'); print(d, n+k, s, 'alpha', im.getchannel('A').getextrema(), round((TEX/f'{n}{k}.png').stat().st_size/1e6, 2), 'MB')
