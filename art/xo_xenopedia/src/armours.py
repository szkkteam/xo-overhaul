"""Large transparent renders of our armours (bodies of the game in the bind pose, arms lowered; textures as in the mod).   python art/xo_xenopedia/src/armours.py [name ...] [--quick]"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image
H = Path(__file__).resolve().parents[1]; A = H.parent; T = H / 'tmp'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
F, S = A / 'xo_armour_fox/tmp', A / 'xo_slice5_armour/tmp'; HU = H.parents[1] / 'mods/_xo_next/texture/groundcombat/actor/combatant/human'; FACE = F / 'faces/texture/groundcombat/actor/combatant/human/new/shared/head'
def opaque(p): o = T / f'rgb_{Path(p).stem}.png'; Image.open(p).convert('RGB').save(o); return str(o)       # the alpha of these maps is not transparency
face = {'d': str(FACE / 'xenonaut_face_male_clr_type1.png')}; head = {'mesh': 'Xeno_Head_Male', 'mat': face}
def soldier(clr, n, ao, mesh, tris, helmet=None, pack=None):
    m = {'d': opaque(clr), 'n': str(F / n), 'ao': str(F / ao)}; q = [{'mesh': mesh, 'tris': tris, 'mat': m}, head]
    if helmet: q.append({'mesh': helmet[0], 'mat': m, 'pos': helmet[1]})
    if pack: q.append({'mesh': 'jetpack_lp', 'mat': {'d': opaque(F / 'jetpack_MainTex.png')}, 'pos': pack, 'scale': .95})
    return q
def heavy(clr, e): return [{'mesh': 'colossus_mesh', 'tris': 28342, 'mat': {'d': opaque(clr), 'e': str(e), 'n': str(F / 'colossus_nrm_rgb.png'), 'ao': str(F / 'colossus_ao.png')}}]
def exo(k, pack): return [{'mesh': 'Xeno_Exosuit', 'mat': {'d': opaque(HU / f'xo_{k}/xo_{k}_exosuit_clr.png'), 'n': str(S / 'xenonaut_exosuit_BumpMap_rgb.png'), 'ao': str(S / 'xenonaut_exosuit_OcclusionMap.png')}}, {'mesh': 'jetpack_lp', 'mat': {'d': opaque(HU / f'{pack}/{pack}_clr.png')}, 'pos': [0, 1.026, -.112], 'scale': .95}]
NEW = F / 'texture/groundcombat/actor/combatant/human/new'; G = ('guardian_nrm_rgb.png', 't_guardiansoldier_ao.png', 'Xeno_Guardian_Body_L', 11570)
fingers = {'mesh': 'Xeno_Fingers', 'mat': face}
ARMOURS = {
 'fox': lambda: soldier(HU / 'xo_fox/xo_fox_tactical_clr.png', 'tactical_nrm_rgb.png', 't_tacticalsolider_clothing_ao.png', 'Xeno_Tactical_Body_FlatBP', 10644) + [fingers],
 'jackal': lambda: soldier(NEW / 'combat/t_combatsolider_clothing_d.png', 'combat_nrm_rgb.png', 't_combatsolider_clothing_ao.png', 'Xeno_Combat_Body_L', 11008, ('Xeno_Combat_Helmet', [0, .0404, 0])) + [fingers],
 'buzzard': lambda: soldier(HU / 'xo_buzzard/xo_buzzard_warden_clr.png', 'warden_nrm_rgb.png', 't_warden_ao.png', 'Xeno_Warden_Body_L', 10864, None, [0, .9899, -.1072]),
 'direwolf': lambda: soldier(HU / 'xo_direwolf/xo_direwolf_guardian_clr.png', *G), 'alphawolf': lambda: soldier(HU / 'xo_alphawolf/xo_alphawolf_guardian_clr.png', *G, ('Xeno_Guardian_Helmet', [0, 1.2189, -.0018])),
 'ripper': lambda: heavy(HU / 'xo_ripper/xo_ripper_colossus_clr.png', HU / 'xo_ripper/xo_ripper_colossus_emi.png'), 'devastator': lambda: heavy(HU / 'xo_devastator/xo_devastator_colossus_clr.png', F / 'colossus_EmissionMap.png'),
 'sentinel': lambda: exo('sentinel', 'xo_jetpack_steel'), 'warder': lambda: exo('warder', 'xo_jetpack_steel'), 'paragon': lambda: exo('paragon', 'xo_jetpack_paragon')}
def main(names, quick):
    r = [700, 1000] if quick else [1700, 2430]; jobs = [{'name': f'armour_{n}', 'parts': ARMOURS[n]()} for n in names or ARMOURS]
    for g, js in (('h', [j for j in jobs if j['name'][7:] in ('ripper', 'devastator')]), ('m', [j for j in jobs if j['name'][7:] not in ('ripper', 'devastator')])):
        if not js: continue
        cfg = T / f'armours_{g}.json'; cfg.write_text(json.dumps({'out': str(T / 'raw'), 'views': {'x': {'yaw': 24, 'pitch': 5, 'scale': 1.5, 'res': r}}, 'jobs': js, 'height': .67, 'mesh_dir': [str(F / 'mesh'), str(S / 'mesh')], 'lower': 12 if g == 'h' else 20, 'thick': .11 if g == 'h' else .08}))
        q = subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(H / 'src/armour_render.py'), '--', str(cfg)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if q.returncode: sys.exit(q.stdout[-2500:] + q.stderr[-2500:])
    print('rendered', len(jobs))
if __name__ == '__main__': main([x for x in sys.argv[1:] if x[0] != '-'], '--quick' in sys.argv)
