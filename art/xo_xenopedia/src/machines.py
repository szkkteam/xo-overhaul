"""URSA and Mastiff, whole and large, from the finished rigs (art/xo_big_machines, read only).   python art/xo_xenopedia/src/machines.py"""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; A = H.parent; B = A / 'xo_big_machines'; T = H / 'tmp'; BL = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'; Q = '--quick' in sys.argv
def s(n, clip, frame, yaw, pitch, target, scale, res, light=.54, glow=1.2): return dict(name=n, clip=clip, frame=frame, yaw=yaw, pitch=pitch, target=target, scale=scale, res=[v // (4 if Q else 1) for v in res], light=light, glow=glow)
JOBS = [(B / 'mech/export/ursa.blend', B / 'mech/textures/ursa', [s('ursa', 'idle', 0, 28, 1, [0, -.2, 1.84], 4.5, [2600, 2700]), s('ursa_full', 'walk', 8, -34, -3, [0, -.2, 1.84], 4.5, [2600, 2700])]),
        (B / 'apc/mastiff_rig.blend', B / 'apc/textures/mastiff', [s('mastiff', 'idle', 0, 38, 16, [0, 0, .72], 2.95, [3000, 2000])])]
for b, t, shots in JOBS:
    c = T / f'{b.stem}.json'; c.write_text(json.dumps({'tex': str(t), 'out': str(T / 'raw'), 'shots': shots})); r = subprocess.run([BL, '-b', '--factory-startup', str(b), '--python-exit-code', '1', '--python', str(A / 'xo_slice6_icons/src/big_render.py'), '--', str(c)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode or 'BIG RENDER DONE' not in r.stdout: sys.exit(r.stdout[-2500:] + r.stderr[-1500:])
