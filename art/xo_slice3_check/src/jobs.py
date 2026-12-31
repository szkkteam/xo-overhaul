"""Write tmp/jobs.txt for Check.cs. Sets are chosen with the game's own fallback (anim.select)."""
from anim import *
J = []
def job(out, body, main='-', off='-', q=None, pose='aim', yaw=115, flags=''):
    s = select(['animations', fam(f'actor/combatant/{body}.prefab')[0]] + q) if q else []
    J.append('|'.join([out, body, main, off, s[0][11:] if s else '-', pose, str(yaw), flags]))
clean = lambda po: po.replace(':', '').replace('@0.97', '')
E1 = '^default^default'
B = dict(psyon='psyon/default/psyon_armour_light_red' + E1, sebillian='sebillian/default/small_medium' + E1, wraith='wraith/default/wraith_warrior' + E1,
         andron='andron/default/andron_tier2' + E1, secton='secton/default/small_mediumarmored_red' + E1)
R2 = ['2h', 'rifle']
G = [('0_sibling_plasma_rifle', 'alien_plasma_rifle', R2), ('1_magsniper_shipped', 'human_mag_sniper', ['2h', 'sniper']), ('2_magsniper_rifleset', 'human_mag_sniper', R2),
     ('3_plasniper_shipped', 'alien_plasma_sniper', R2), ('4_magshotgun_shipped', 'human_mag_shotgun', R2), ('5_plashotgun_shipped', 'alien_plasma_shotgun', ['2h', 'lmg']),
     ('6_plashotgun_rifleset', 'alien_plasma_shotgun', R2)]
for s, b in B.items():
    for n, w, q in G:
        job(f'w_{s}_{n}', b, w, '-', q)
        for po in ('idle1', 'shoot', 'lowcov_aim', 'lowcov_idle', 'death@0.97', 't:leftFootRun'): job(f'x_{s}_{n}_{clean(po)}', b, w, '-', q, po)
SH = [('andron', B['andron']), ('sebillian', 'sebillian/default/small_light' + E1), ('brute', 'brute/default/large_light' + E1), ('psyon', B['psyon']),
      ('wraith', B['wraith']), ('secton', B['secton']), ('human', 'human/xenonaut/warden^default^male')]
for s, b in SH:
    for po in ('idle1', 'aim', 'shoot', 't:leftFootRun', 'lowcov_idle', 'hitreact'):
        job(f's_{s}_shield_{clean(po)}', b, 'alien_plasma_pistol', 'human_shield_combat', ['1h', 'pistol', 'shield'], po, 150)
        job(f's_{s}_noshield_{clean(po)}', b, 'alien_plasma_pistol', '-', ['1h', 'pistol'], po, 150)
        job(f's_{s}_rifle_{clean(po)}', b, 'alien_plasma_rifle', '-', R2, po, 150)
for c in ('red', 'blue', 'purple'):
    for po in ('idle1', 'aim', 't:leftFootRun', 'death@0.97'):
        for y in (150, 330): job(f'p_{c}_{clean(po)}_{y}', f'psyon/default/psyon_jumpsuit_{c}' + E1, 'alien_plasma_rifle', '-', R2, po, y)
for w in ('vehicle_cannon_ballistic', 'vehicle_rocket_standard', 'vehicle_lmg_ballistic', 'vehicle_smg', 'human_ballistic_rifle', '-'):
    for y in (130, 40): job(f'v_{w if w != "-" else "none"}_{y}', 'mechanical/xenonaut/mars_steel' + E1, w, '-', ['1h', 'lmg'], 'aim', y)
for a in ('warden', 'warden_jetpack', 'warden_extra_armour_jetpack', 'tactical_jetpack'):
    for g in ('male', 'female'):
        for po, fl in (('idle1', ''), ('t:idleFlying', 'glow'), ('t:idleFlying', ''), ('aim', ''), ('t:leftFootRun', '')):
            if fl == 'glow' and 'jet' not in a: continue
            for y in (150, 330): job(f'j_{a}_{g}_{clean(po)}{fl}_{y}', f'human/xenonaut/{a}^default^{g}', 'human_ballistic_rifle', '-', R2, po, y, fl)
for b in ('secton', 'psyon', 'sebillian'):
    for n, w, q in G: job(f'it1_{b}_{n}', B[b], w, '-', q, 'aim', 115, 'it1')
for g in ('male', 'female'):
    for po in ('t:liftOffFlying', 't:landFlying'): job(f'j_warden_jetpack_{g}_{clean(po)}_150', f'human/xenonaut/warden_jetpack^default^{g}', 'human_ballistic_rifle', '-', R2, po, 150)
open(os.path.dirname(os.path.abspath(__file__)) + '/../tmp/jobs.txt', 'w').write('\n'.join(J)); print(len(J), 'jobs')
