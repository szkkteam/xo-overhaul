"""Large transparent renders of the machines and enemies for the Xenopedia pages.   python art/xo_xenopedia/src/units.py [name ...] [--quick]
Bodies in the game's own idle pose (bakes of the slice folders, read only), our textures as they are in the mod."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parents[1]; A = H.parent; T = H / 'tmp'; O = H / 'renders'; M = H.parents[1] / 'mods/_xo_next/texture/groundcombat/actor/combatant'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
G = {n: A / f'xo_slice{n}/tmp/geo' for n in ('4_units', '5_units', '6_units', '8_officers', '5_icons')}
def normals():      # DXT5nm: x in alpha, y in green
    (T / 'nrm').mkdir(exist_ok=True)
    for g in G.values():
        for p in g.glob('van_*_BumpMap.png'):
            q = T / 'nrm' / p.name
            if q.exists(): continue
            a = np.asarray(Image.open(p).convert('RGBA'), np.float32) / 255; x, y = a[..., 3] * 2 - 1, a[..., 1] * 2 - 1
            if a[..., 3].min() > .99: x = a[..., 0] * 2 - 1
            Image.fromarray(((np.stack([x, y, np.sqrt(np.clip(1 - x * x - y * y, 0, 1))], -1) * .5 + .5) * 255).astype(np.uint8)).save(q)
def t(c, e=None): return {'_MainTex': str(M / f'{c}.png'), **({'_EmissionMap': str(M / f'{e}.png')} if e else {})}
def f(g, n, tex=None, **k): return {'obj': str(G[g] / f'{n}.obj'), 'tex': tex or {}, **k}
def drone(tex, pre='4_units'):
    s = A / 'xo_slice4_units'; g = sorted((s / 'gun/models').glob('twin_gun_v*.fbx'))[-1]
    return [f(pre, 'drone_idle1', tex), {'obj': str(s / 'tmp/shell/mesh/upper_heavy_mesh_u.obj'), 'mat': 'cyberdrone_upper_heavy', 'tex': tex, 'at': [0, -.0016, .0008]}], [{'path': str(g), 'stem': str(s / 'gun/textures' / g.stem), 'at': [0, .797, .486]}]
def shield():
    sys.path.insert(0, str(A / 'xo_enemies/brute/shield/src')); import fitlib as F; C = np.array([[-1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); fit = F.Fit('large_light'); L = next(x for x in fit.fr if x[0] == 'idle1')[4]; P = np.eye(4); P[:3, :3] = F.R; P[:3, 3] = F.T
    S = A / 'xo_enemies/brute/shield'; return {'path': str(S / 'models/brute_shield_v2.fbx'), 'stem': str(S / 'textures/brute_shield_v2'), 'part': ['grip', 'shield_undamaged'], 'matrix': (C @ L @ P @ np.linalg.inv(C)).tolist()}
gd = {k: t(f'drone/xo_gundrone/xo_gundrone_{c}', e and f'drone/xo_gundrone/xo_gundrone_{e}') for k, c, e in (('cyberdrone_upper_heavy', 'upper_clr', 'upper_em'), ('cyberdrone_lower_heavy', 'lower_clr', None), ('cyberdrone_organic', 'organic_clr', None), ('cyberdrone_lower_emis', 'glow_clr', 'glow_em'))}
go = {k: t(f'drone/xo_goliath/{k}', f'drone/xo_goliath/{k}_em' if (M / f'drone/xo_goliath/{k}_em.png').exists() else None) for k in gd}
W = lambda k, c=None: {k: t(c or k, (c or k) + '_em')}; X = 'mechanical/'
gauss = {'human_gauss_lmg': {'_MainTex': str(G['6_units'] / 'van_human_gauss_lmg_MainTex.png')}}
def droid(o, tex, g='4_units'): return [f(g, o, {**tex, **gauss})]
def units():
    dr = {'andron_warrior_red': t(X + 'xo_droid/xo_droid_clr', X + 'xo_droid/xo_droid_em')}; mk = lambda n, m: {m: t(X + f'xo_droid/xo_droid_mk{n}_clr', X + f'xo_droid/xo_droid_mk{n}_em')}
    # name: figures, fbx, yaw, pitch, light
    return {
     'spiritwolf': (droid('a3_idle', {'andron_warrior_red': t(X + 'xo_spiritwolf/andron_warrior_red', X + 'xo_spiritwolf/andron_warrior_red_em')}, '6_units'), [], -30, 7, .58),
     'timberwolf': (droid('al_idle', {'andron_guard_blue_dark': t(X + 'xo_timberwolf/andron_guard_blue_dark', X + 'xo_timberwolf/andron_guard_blue_dark_em')}, '6_units'), [], -26, 3, .75),
     'droid_mk1': (droid('droid_idle1', dr), [], -30, 7, .5), 'droid_mk2': (droid('droid_shoot', dr), [], 34, 7, .5),
     'droid_mk3': (droid('droid_idle1', mk(3, 'andron_warrior_red')), [], -30, 7, .68), 'droid_mk4': (droid('al_idle', mk(4, 'andron_guard_blue_dark'), '6_units'), [], -30, 7, .62),
     'gundrone': (*drone(gd), -32, 6, .85), 'goliath': (*drone(go), 32, 2, .95),
     'walker': ([f('5_units', 'androl_idle1', {'andron_guard_blue_dark': t('andron/xo_walker/andron_guard_blue_dark', 'andron/xo_walker/andron_guard_blue_dark_em')})], [], -30, 0, 1.0),
     'andronx': ([f('5_units', 'androl_idle1', {'andron_guard_blue_dark': t('andron/xo_andronx/xo_andronx_clr', 'andron/xo_andronx/xo_andronx_em')})], [], -30, 6, 1.0),
     'andronx_head': ([f('5_units', 'androl_idle1', {'andron_guard_blue_dark': t('andron/xo_andronx/xo_andronx_clr', 'andron/xo_andronx/xo_andronx_em')})], [], 22, 2, 1.0),
     'andron_elite': ([f('5_units', 'androl_idle1')], [], -30, 6, .9), 'andron_warrior': ([f('5_units', 'andron2_idle1')], [], -30, 6, .9),
     'praetor': ([f('4_units', 'praetor_idle1', {'brute_armoured': t('brute/xo_praetor/xo_praetor_clr', 'brute/xo_praetor/xo_praetor_em')})], [], -28, 4, .55),
     'praetor_head': ([f('4_units', 'praetor_idle1', {'brute_armoured': t('brute/xo_praetor/xo_praetor_clr', 'brute/xo_praetor/xo_praetor_em')}, hide=['alien_fusion_lmg'])], [], 26, 2, .55),
     'psion': ([f('5_units', 'psyp_idle1', {'psyon_large_armoured_purple': t('psyon/xo_psion_master/xo_psion_master_suit_clr'), 'psyon_large_red': t('psyon/xo_psion_master/xo_psion_master_body_clr')}, hide=['polySurface1', 'polySurface52'])], [], -30, 6, .75),
     'brood': ([f('5_units', 'alpha_idle1', {'reaper_alpha': t('reaper/xo_brood_mother/xo_brood_mother_clr')})], [], -34, 6, .85),
     'scuttler': ([f('5_units', 'serv_idle1', {'servitor': t('servitor/xo_scuttler/xo_scuttler_clr', 'servitor/xo_scuttler/xo_scuttler_em')})], [], -34, 10, .85),
     'caller': ([f('5_units', 'archon_idle1', {'psyon_large_black': {k: str(G['5_units'] / f'van_psyon_large_purple{k}.png') for k in ('_MainTex', '_BumpMap', '_OcclusionMap')}}, only=['AlienArmor_low', 'AlienBody_low'])], [], -30, 6, .8), 'stalker': ([f('8_officers', 'wraith_idle', hide=['wraith_light_helmet'])], [], -30, 6, .9),
     'shieldbearer': ([f('4_units', 'elite_idle1', {'sebillian_brute_heavy': {'_MainTex': str(G['4_units'] / 'van_sebillian_brute_MainTex.png')}}, hide=['alien_plasma_lmg'])], [shield()], 24, 5, .85)}
def box(fs, fb, yaw, pitch):                              # ortho window around the figure
    y, p = np.radians(yaw), np.radians(pitch); r = np.array([np.cos(y), np.sin(y), 0]); d = np.array([np.sin(y) * np.cos(p), -np.cos(y) * np.cos(p), np.sin(p)]); u = np.cross(d, r); u = u if u[2] > 0 else -u; pts = []
    for g in fs:
        on = True
        for l in open(g['obj']):
            if l.startswith('g '): n = l[2:].strip(); on = 'dropshadow' not in n and 'engine_fx' not in n and n not in g.get('hide', []) and (not g.get('only') or n in g['only'])
            elif on and l.startswith('v '): v = np.array([float(x) for x in l.split()[1:4]]) + g.get('at', [0, 0, 0]); pts.append((-v[0], -v[2], v[1]))
    return np.array(pts) @ r, np.array(pts) @ u, r, u
BUST = {'andronx_head': (1.13, .62), 'praetor_head': (1.05, .95)}      # close-ups: middle and height
def main(names, quick):
    normals(); U = units(); shots = []; S = 700 if quick else 2400; out = T / 'raw'; out.mkdir(exist_ok=True)
    for n in names or U:
        fs, fb, yaw, pitch, light = U[n]; a, b, r, u = box(fs, fb, yaw, pitch); m = 1.0 if n == 'shieldbearer' else .5 if fb else .10; w, h = np.ptp(a) + m, np.ptp(b) + (.6 if n == 'shieldbearer' else .25 if fb else .06); c = r * (a.min() + a.max()) / 2 + u * (b.min() + b.max()) / 2; k = S / max(w, h)
        if n in BUST: y0, hh = BUST[n]; c = c + u * (y0 - c @ u); h = hh; w = hh * .95; k = S / h
        shots.append(dict(name=n, figures=fs, fbx=fb, yaw=yaw, pitch=pitch, light=light, scale=h, target=[-c[0], c[2], -c[1]], res=[int(w * k) // 2 * 2, int(h * k) // 2 * 2], bg=None, samples=32 if quick else 96))
    cfg = T / 'units.json'; cfg.write_text(json.dumps({'out': str(out), 'shots': shots})); r = subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(H / 'src/render.py'), '--', str(cfg)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode: sys.exit(r.stdout[-2500:] + r.stderr[-2500:])
    print('rendered', len(shots))
if __name__ == '__main__': main([x for x in sys.argv[1:] if x[0] != '-'], '--quick' in sys.argv)
