"""Finished Xenopedia page pictures 1500x1750 (vanilla's size; the game shows all of it at about 617x721 on a 1600x900 screen).
  python art/xo_xenopedia/src/pages.py            -> pages/<research id>.png on the grey ground of the other pages, hangar/<id>.png (machines in the game's hangar, a choice), renders/<id>.png cut-outs"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf, maximum_filter
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; RAW = H / 'tmp/raw'; M = R / 'mods/_xo_next/texture'; V = H.parent / '_reference'; LZ = Image.LANCZOS; W, HH = 1500, 1750
doll = lambda n: M / f'strategy/ui/paperdoll/armour/{n}.png'; it = lambda n: RAW / f'item_{n}.png'; ar = lambda n: RAW / f'armour_{n}_x.png'
def tank(u, sign): return lambda: Image.alpha_composite(Image.open(doll(f'xo_{u}^default^armour')).convert('RGBA'), Image.open(doll(f'{sign}_xo_{u}^weapon')).convert('RGBA'))
def fusion():                                             # what the research unlocks: Fusion Cannon, Heavy Fusion Missile, Heavy Fusion Torpedo, in the colours of their icons (art/xo_slice7_air/common/tier4.py)
    import importlib.util as U; q = U.spec_from_file_location('tier4', H.parent / 'xo_slice7_air/common/tier4.py'); t4 = U.module_from_spec(q); q.loader.exec_module(t4)
    a = np.asarray(Image.open(V / 'slice7/texture/strategy/ui/research/research_missiles_plasma.png').convert('RGB')).astype(float); base = np.median(np.concatenate([a[:, :30], a[:, -30:]], 1), 1)[:, None]; al = np.clip((gf(np.abs(a - base).max(2), 1.2) - 7) / 10, 0, 1)
    from scipy.ndimage import label, binary_fill_holes; m = binary_fill_holes(al > .5); L, n = label(m); sz = np.bincount(L.ravel()); sz[0] = 0; keep = np.isin(L, np.argsort(sz)[-2:]); al = np.where(keep, 1., al * (gf(keep.astype(float), 2) > .05)); a = t4.fusion(np.dstack([a, al * 255])); mid = a.shape[0] * 870 // 1750
    cut = lambda q: (lambda i: i.crop(solid(i)))(Image.fromarray(q.clip(0, 255).astype(np.uint8), 'RGBA')); mis, tor = cut(a[:mid]), cut(a[mid:]); c = Image.open(V / 'slice7/texture/strategy/ui/aircraft_weapons/cannon_tier4.png').convert('RGBA'); c = c.crop(solid(c, 200)); c = c.resize((1000, round(c.height * 1000 / c.width)), Image.BICUBIC); k = np.asarray(c).astype(float).copy(); k[..., 3] = np.clip((k[..., 3] - 150) / 80, 0, 1) * 255; c = Image.fromarray(k.astype(np.uint8), 'RGBA').filter(ImageFilter.UnsharpMask(3, 90, 2))
    mis, tor = (i.resize((round(i.width * w / i.width), round(i.height * w / i.width)), LZ) for i, w in ((mis, 1130), (tor, 1230))); g = 30; C = Image.new('RGBA', (1330, c.height + mis.height + tor.height + 2 * g)); print('fusion', c.size, mis.size, tor.size); C.alpha_composite(c, (60, 0)); C.alpha_composite(mis, (200, c.height + g)); C.alpha_composite(tor, (40, c.height + mis.height + 2 * g)); return C
def airframe():                                           # hangar portrait with its tail layer and one whole missile on each of the four hardpoints
    E = V / 'xenopedia/texture/strategy/ui/aircraft/equipment'; im = Image.open(H.parent / 'xo_slice4_items/icons/hangar_portraits/xo_interceptor_tier1_hp4.png').convert('RGBA'); hull = np.asarray(im)[..., 3] > 200; im.alpha_composite(Image.open(E / 'engine_tier1^interceptor_tier1^default.png').convert('RGBA'))
    m = Image.open(E / 'missile_tier2^default^default.png').convert('RGBA'); a = np.asarray(m).copy(); row = (a[..., 3] > 200).sum(1); gap = 45 + int(row[45:85].argmin()); a[gap:] = 0; a[..., 3] = np.where(a[..., 3] > 170, a[..., 3], 0); m = Image.fromarray(a, 'RGBA'); m = m.crop(m.getbbox()); m = m.resize((round(m.width * 1.15), round(m.height * 1.15)), LZ)
    sh = Image.new('RGBA', im.size); top = sh.copy()
    for y in (200, 285, 576, 661): x = int(np.where(hull[y])[0].max()) + 70 - m.width; top.alpha_composite(m, (x, y - m.height // 2))
    d = np.asarray(top.getchannel('A')).astype(float) / 255; d = gf(np.roll(np.roll(d, -8, 0), -9, 1), 4) * .6; sh = np.zeros((*d.shape, 4), np.uint8); sh[..., 3] = d * 255; im.alpha_composite(Image.fromarray(sh, 'RGBA')); im.alpha_composite(top); return im
def workshop():                                           # the workshop arm welding on the Hunter
    sys.path.insert(0, str(H / 'src')); import items as I; I.kit(); sys.path.insert(0, str(I.A / 'xo_slice6_icons/src')); import workshop as K; g = K.Gun((330, 330)); X, Y = K.arm_(g, 58, 300, (152, 205)); im = g.im.crop((*g.xy(0, 0), *g.xy(330, 330))); s = K.K
    t = tank('hunter', 'vehicle_cannon')(); t = t.crop(t.getchannel('A').point(lambda v: 255 * (v > 60)).getbbox()); k = 225 * s / t.width; t = t.resize((round(t.width * k), round(t.height * k)), LZ); C = Image.new('RGBA', im.size); C.alpha_composite(t, (102 * s, 312 * s - t.height)); C.alpha_composite(im); q = C.resize((C.width // 2, C.height // 2), LZ); return K.spark(q, X * s / 2, (Y + 3) * s / 2, 3.2).crop((0, 300, *q.size))
def stack(names, tilt=6):                                 # guns of one research below each other, muzzles a little up, smaller ones shifted in turn
    from guns import PAGES
    G = [Image.open(RAW / f'gun_{n}.png').convert('RGBA') for n in PAGES[names]]; w = max(g.width for g in G); G = [g.resize((round(w * .68), round(g.height * w * .68 / g.width)), LZ) if '_smg_mk' in n else g for n, g in zip(PAGES[names], G)]; w = max(g.width for g in G); gap = 90 if len(G) > 1 else 0; C = Image.new('RGBA', (w, sum(g.height for g in G) + gap * (len(G) - 1))); y = 0
    for i, g in enumerate(G): C.alpha_composite(g, ((0, w - g.width, (w - g.width) // 2)[i % 3], y)); y += g.height + gap
    return C.rotate(-tilt, expand=True, resample=Image.BICUBIC)
from guns import PAGES as GUNS
PLANES = {'xo_air_prototype': 'z1', **{f'xo_air_{n}': n for n in ('awacs', 'corsair', 'contrail', 'merlin', 'lancer')}}
P = {  # id: (source, height or width limit in px, finish 0..1)
 'xo_mech_ursa': (RAW / 'ursa.png', 1), 'xo_mech_ursa_full': (RAW / 'ursa_full.png', 1), 'xo_apc_mastiff': (RAW / 'mastiff.png', 1), 'xo_mech_timberwolf': (RAW / 'timberwolf.png', 1), 'xo_mech_spiritwolf': (RAW / 'spiritwolf.png', 1),
 'xo_tank_hunter': (tank('hunter', 'vehicle_rockets'), 0), 'xo_tank_scimitar': (tank('scimitar', 'vehicle_lmg'), 0), 'xo_tank_siege': (tank('siege', 'vehicle_cannon'), 0), 'xo_field_workshop': (workshop, 0),
 **{f'xo_droid_mk{i}': (RAW / f'droid_mk{i}.png', .35 if i < 3 else .7) for i in (1, 2, 3, 4)},
 'xo_dis_goliath': (RAW / 'goliath.png', 1), 'xo_dis_walker': (RAW / 'walker.png', 1), 'xo_dis_gundrone': (RAW / 'gundrone.png', 1), 'xo_autopsy_praetor': (RAW / 'praetor.png', .4), 'xo_int_praetor_overmind': (RAW / 'praetor_head.png', .4),
 'xo_dis_andronx': (RAW / 'andronx.png', 1), 'xo_andronx_command': (RAW / 'andronx_head.png', 1), 'xo_psion_study': (RAW / 'psion.png', 1), 'xo_brood_study': (RAW / 'brood.png', 1), 'xo_dis_scuttler': (RAW / 'scuttler.png', 1),
 'xo_shieldbearer_study': (RAW / 'shieldbearer.png', 1), 'xo_stalker_study': (RAW / 'stalker.png', 1), 'xo_caller_study': (RAW / 'caller.png', 1), 'xo_dis_andron_warrior': (RAW / 'andron_warrior.png', 1), 'xo_dis_andron_elite': (RAW / 'andron_elite.png', 1),
 **{f'xo_armour_{n}': (ar(n), .55) for n in ('fox', 'jackal', 'buzzard', 'direwolf', 'alphawolf', 'ripper', 'devastator', 'sentinel', 'warder', 'paragon')},
 'xo_hardpoint_airframes': (airframe, 0), 'xo_air_plasma_weapons': (fusion, 0), 'xo_singularity_harness': (it('xo_reactor_plasma'), 0), 'xo_escort_doctrine': (it('aircraft_xo_fuel_pod'), 0),
 'xo_vehicle_plates': (it('xo_hunter_composite'), 0), 'xo_alloy_hardening': (it('xo_module_insert_tier4'), 0), 'xo_control_hub': (it('xo_grenade_emp'), 0), 'xo_toxin_samples': (it('xo_gas_filter'), 0), 'xo_trauma_kit': (it('xo_trauma_kit'), 0),
 'xo_rally_doctrine': (it('xo_rally'), 0), 'xo_fs_artillery': (it('xo_marker_artillery'), 0), 'xo_fs_heavy_battery': (it('xo_marker_battery'), 0), 'xo_smoke_ladder': (it('xo_grenade_smoke_dense'), 0), 'xo_chem_gas': (it('xo_grenade_chem'), 0), 'xo_emp_cloud': (it('xo_hevy_emp'), 0),
 'xo_flame_tech': (it('xo_hevy_incendiary'), 0), 'xo_stun_gas_advanced': (it('xo_hevy_stun'), 0), 'xo_rocket_alenium': (it('xo_hevy_fusion'), 0),
 **{f'xo_genome_{a}': (it(f'xo_serum_{b}'), 0) for a, b in (('secton', 'dense_nerves'), ('sebillian', 'thick_skin'), ('wraith', 'night_eyes'), ('psyon', 'calm_mind'), ('mantid', 'spring_legs'), ('eternal', 'eternal_flesh'))}}
P |= {n: ((lambda n=n: stack(n)), 0) for n in GUNS} | {k: ((lambda v=v: Image.open(RAW / f'plane_{v}.png').transpose(Image.ROTATE_90)) if v in ('merlin', 'lancer') else RAW / f'plane_{v}.png', 0) for k, v in PLANES.items()}      # the two long ones nose up: the page is tall
GAIN = {'xo_droid_mk1': .78, 'xo_droid_mk2': .78, 'xo_droid_mk3': .88, 'xo_droid_mk4': .86, 'xo_mech_spiritwolf': .80, 'xo_mech_timberwolf': .84, 'xo_dis_andron_warrior': .86}      # nearer to their portraits
BUST = {'xo_andronx_command', 'xo_int_praetor_overmind'}; FLOAT = {'xo_dis_goliath', 'xo_dis_gundrone', 'xo_dis_scuttler'}; FIGURE = [k for k in P if k.startswith(('xo_mech', 'xo_apc', 'xo_tank', 'xo_droid', 'xo_dis', 'xo_autopsy', 'xo_int', 'xo_psion', 'xo_brood', 'xo_shield', 'xo_stalker', 'xo_caller', 'xo_armour', 'xo_field'))]; HANGAR = [k for k in P if k.startswith(('xo_mech', 'xo_apc', 'xo_tank', 'xo_droid', 'xo_field'))]
FIGURE, HANGAR = ([k for k in q if k not in GUNS] for q in (FIGURE, HANGAR))
def ground(): g = np.linspace(0, 1, HH)[:, None, None]; a = np.array([62, 62, 68.]) * (1 - g) + np.array([96, 97, 116.]) * g; return np.repeat(a, W, 1)      # vanilla's page ground (weapons), as on the slice 7 pages
def finish(im, k):                                        # contrast of the painted pictures; a render is flatter
    a = np.asarray(im).astype(float).copy(); l = a[..., :3] / 255; q = np.clip((l - .07) / .86, 0, 1); q = q * q * (3 - 2 * q) * .55 + q * .45; m = q.mean(2, keepdims=True); q = np.clip(m + (q - m) * 1.06, 0, 1) * (1.04 - .14 * np.linspace(0, 1, a.shape[0])[:, None, None]); q = q + np.clip(q - np.stack([gf(q[..., i], a.shape[0] / 260) for i in range(3)], -1), -.2, .2) * .35; a[..., :3] = np.clip(l * (1 - k) + q * k, 0, 1) * 255; return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
def solid(im, t=60): return im.getchannel('A').point(lambda v: 255 * (v > t)).getbbox()
def put(n):
    src, k = P[n]; im = src() if callable(src) else Image.open(src); 
    if im.mode == 'RGB': im.resize((W, HH), LZ).save(H / 'pages' / f'{n}.png'); return n, im.size, 'whole page'
    im = im.convert('RGBA'); 
    if n in BUST: b = im.getbbox(); im = im.crop(b)
    else: im = im.crop(solid(im))
    size = im.size; bx = (1500, 1500) if n in BUST else (1290, 1440) if n in FIGURE else (1400, 1560) if n in GUNS or n in PLANES or n == 'xo_air_plasma_weapons' else (1130, 900); s = min(bx[0] / im.width, bx[1] / im.height, 2.0); im = Image.merge('RGBA', [c.point(lambda v: v * GAIN.get(n, 1)) for c in im.split()[:3]] + [im.getchannel('A')]) if n in GAIN else im; im = finish(im, k) if k else im; im = im.resize((round(im.width * s), round(im.height * s)), LZ); im = im.filter(ImageFilter.UnsharpMask(1.4, 55, 2))
    hang = n in HANGAR; foot = 1625 if im.height > 1200 or n.startswith('xo_tank') else 1310; x = (W - im.width) // 2; y = HH - im.height if n in BUST else foot - im.height if n in FIGURE and n not in FLOAT else (HH - im.height) // 2 - (70 if n in FLOAT else 0); y0 = y
    im.save(H / 'renders' / f'{n}.png'); L = Image.new('RGBA', (W, HH)); L.alpha_composite(im, (x, max(y, 0)) if y >= 0 else (x, 0), (0, max(-y, 0))); a = np.asarray(L).astype(float); al = a[..., 3:] / 255; sh = np.zeros((HH, W))
    if n in BUST: pass
    elif n in FIGURE:                                     # contact shadow under feet, tracks and wheels; a soft pool under a hovering body
        m = a[..., 3] / 255
        if n in FLOAT: yy, xx = np.mgrid[:HH, :W]; sh = np.exp(-(((xx - W / 2) / (im.width * .33)) ** 2 + ((yy - (y + im.height + 190)) / 42) ** 2) ** 1.2) * .5
        else:
            low = m.copy(); low[:y + im.height - round(im.height * (.07 if im.height > 1200 else .30))] = 0; sh = np.clip(gf(np.roll(low, 14, 0), (20, 38)) * 1.0 + gf(np.roll(low, 6, 0), (7, 12)) * .5, 0, .78)
    else: sh = gf(np.roll(np.roll(a[..., 3] / 255, 26, 0), 14, 1), 26) * .42
    def on(bg): q = bg * (1 - sh[..., None]) + np.array([14, 15, 18]) * sh[..., None]; return Image.fromarray((q * (1 - al) + a[..., :3] * al).clip(0, 255).astype(np.uint8))
    on(ground()).save(H / 'pages' / f'{n}.png')
    if hang and (H / 'tmp/hangar.png').exists(): on(np.asarray(Image.open(H / 'tmp/hangar.png').convert('RGB')).astype(float)).save(H / 'hangar' / f'{n}.png')
    return n, size, f'x{s:.2f} at {x},{y0} {im.size}'
if __name__ == '__main__':
    [(H / d).mkdir(exist_ok=True) for d in ('pages', 'hangar', 'renders')]
    for n in sys.argv[1:] or P:
        try: print(*put(n), flush=True)
        except FileNotFoundError as e: print('MISSING', n, e.filename)
