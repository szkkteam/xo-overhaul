"""python art/xo_slice8_icons/src/render.py [model ...]     renders the raw passes into tmp/r"""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; T = H / 'tmp/r'; T.mkdir(parents=True, exist_ok=True); BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
K = 9                                                    # pixels of the render per pixel of the picture
ST = dict(view='stand', res=[118 * K, 118 * K], scale=11.8); RD = dict(view='item', yaw=0, pitch=0, res=[112 * K, 160 * K], scale=16.0)
V = {n: ST for n in 'marker_artillery marker_battery marker_bomb smoke_thermal smoke_dense grenade_chem alien_acid alien_blood alien_smoke whistle'.split()} | {
    'marker_strafe': dict(ST, scale=12.6), 'hevy_smoke': RD, 'hevy_emp': RD, 'beacon': dict(view='item', yaw=0, pitch=33, res=[118 * K, 118 * K], scale=11.8, target=[0, 0, 1.0])} | {
    n: dict(view='item', yaw=40, pitch=20, res=[2240, 1120], scale=8.6, target=[0, 0, .1]) for n in ('rocket_emp', 'rocket_chem')} | {'mortar': dict(view='item', yaw=22, pitch=16, res=[2240, 1120], scale=8.6, target=[-.4, 0, .9])}
def render(names):
    f = T / f'jobs_{names[0]}.json'; f.write_text(json.dumps({'out': str(T), 'shots': [dict(V[n], model=n) for n in names] + [dict(view='item', yaw=0, pitch=0, res=[1400, 800], scale=8, model=n, name=n + '_side') for n in names if V[n]['res'][0] == 2240]})); r = subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', str(H / 'src/shots.py'), '--', str(f)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode or 'SHOTS DONE' not in r.stdout: sys.exit(r.stdout[-1500:] + r.stderr[-2500:])
if __name__ == '__main__': render([a for a in sys.argv[1:] if a in V] or list(V)); print('rendered')
