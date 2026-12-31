"""Bodies, sets, guns and our maps for the Unity sheets: python src/looks.py -> tmp/trial.txt"""
from pathlib import Path
A = Path(__file__).resolve().parents[1]; E = '^default^default'; S = 'andron^2h^default^default'; P = 'psyon_officer^2h^rifle^default'; M = A.parents[1]/'mods/_xo_next/texture/groundcombat/actor/combatant'
t = lambda n: (A/'textures'/n).as_posix().replace(':', '%'); m = lambda n: (M/n).as_posix().replace(':', '%')
U = {  # name: body, main, off, set, maps
 'psyp': ('psyon/default/psyon_powerarmour_purple', 'alien_plasma_rifle', '-', P, {}), 'psyr': ('psyon/default/psyon_powerarmour_red', 'alien_plasma_rifle', '-', P, {}), 'archon': ('psyon/default/large_archon', 'alien_plasma_rifle', '-', 'psyon_archon^2h^rifle^default', {}),
 'androl': ('andron/default/andron_tier2_large', 'alien_fusion_lmg', '-', S, {}), 'andron3': ('andron/default/andron_tier3', 'alien_fusion_lmg', '-', S, {}), 'serv': ('servitor/default/servitor', '-', '-', 'servitor^default^default^default', {}), 'servh': ('servitor/default/servitor_heavy', '-', '-', 'servitor_heavy^default^default^default', {}),
 'alpha': ('reaper/default/alpha', '-', '-', 'reaper_alpha^default^default^default', {}), 'reaper': ('reaper/default/reaper', '-', '-', 'reaper^default^default^default', {}), 'biter': ('biter/default/biter', '-', '-', 'biter^default^default^default', {}),
 'praetor': ('brute/default/large_powerarmor', 'alien_fusion_lmg', '-', 'sebillian_brute^2h^rifle^default', {'brute_armoured:_MainTex': m('brute/xo_praetor/xo_praetor_clr'), 'brute_armoured:_EmissionMap': m('brute/xo_praetor/xo_praetor_em')}),
 'mk1': ('andron/default/andron_tier3', 'human_gauss_lmg', '-', S, {'andron_warrior_red:_MainTex': m('mechanical/xo_droid/xo_droid_clr'), 'andron_warrior_red:_EmissionMap': m('mechanical/xo_droid/xo_droid_em')}),
 'master': ('psyon/default/psyon_powerarmour_purple', 'alien_plasma_rifle', '-', P, {'psyon_large_armoured_purple:_MainTex': t('xo_psion_master_suit_clr'), 'psyon_large_red:_MainTex': t('xo_psion_master_body_clr')}),
 'andronx': ('andron/default/andron_tier2_large', 'alien_fusion_lmg', '-', S, {'andron_guard_blue_dark:_MainTex': t('xo_andronx_clr'), 'andron_guard_blue_dark:_EmissionMap': t('xo_andronx_em')}),
 'scuttler': ('servitor/default/servitor', '-', '-', 'servitor^default^default^default', {'servitor:_MainTex': t('xo_scuttler_clr'), 'servitor:_EmissionMap': t('xo_scuttler_em')}),
 'mother': ('reaper/default/alpha', '-', '-', 'reaper_alpha^default^default^default', {'reaper_alpha:_MainTex': t('xo_brood_mother_clr')}), 'broodling': ('biter/default/biter', '-', '-', 'biter^default^default^default', {'biter_clr:_MainTex': t('xo_broodling_clr')}),
 'mk3': ('andron/default/andron_tier3', 'human_gauss_lmg', '-', S, {'andron_warrior_red:_MainTex': t('xo_droid_mk3_clr'), 'andron_warrior_red:_EmissionMap': t('xo_droid_mk3_em')}),
 'mk4': ('andron/default/andron_tier2_large', 'human_gauss_lmg', '-', S, {'andron_guard_blue_dark:_MainTex': t('xo_droid_mk4_clr'), 'andron_guard_blue_dark:_EmissionMap': t('xo_droid_mk4_em')})}
def job(n, u, pose, yaw, fl=''): b, g, o, s, x = U[u]; return '|'.join((n, b+E, g, o, s, pose, str(yaw), ' '.join(f'tex={k}:{v}' for k, v in x.items())+(' rep' if u == 'praetor' else '')+' '+fl))
if __name__ == '__main__':
    J = [job(f'u_{u}_{v}', u, 'idle1', y, f) for u in U for v, y, f in (('game', 150, 'pitch=48'), ('front', 160, ''), ('back', 330, 'pitch=30'), ('night', 150, 'pitch=48 night'))]; J += [job(f'u_{u}_{v}', u, p, y, f) for u in ('master', 'andronx', 'scuttler', 'mother', 'broodling', 'mk3', 'mk4') for v, p, y, f in (('run', 't:leftFootRun', 130, ''), ('dead', 'death@0.97', 150, 'pitch=48'))]
    J += [job(f'u_{u}_fire', u, 'shoot', 130) for u in ('master', 'andronx', 'mk3', 'mk4')]+[job(f'u_{u}_fire', u, 'attack', 130) for u in ()]
    (A/'tmp/trial.txt').write_text('\n'.join(J)); print(len(J))
