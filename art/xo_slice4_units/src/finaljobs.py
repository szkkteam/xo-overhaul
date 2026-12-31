"""Jobs for the last check in Unity: vanilla against ours, textures from mods/_xo_next as looks.json lists them, gun from the built bundle (X2XB)."""
import json
from pathlib import Path
A = Path(__file__).resolve().parents[1]; M = A.parents[1]/'mods/_xo_next'; L = json.loads((M/'assembly/common/looks.json').read_text(encoding='utf-8-sig')); J = []
def tex(t):
    l = next(x for k in ('body', 'material') for x in L[k] if x['template'].endswith(t) and x.get('textures')); return ' '.join(f"tex={m}:{p}:{(M/'texture/groundcombat'/f).with_suffix('').as_posix().replace(':', '%')}" for m, d in l['textures'].items() for p, f in d.items())
def add(n, body, main, off, aset, pose, yaw, fl=''): J.append('|'.join((n, body, main, off, aset, pose, str(yaw), fl)))
B = {l.split('|')[0]: l.split('|') for l in (A/'tmp/bake_jobs.txt').read_text().splitlines()}
for u, van, t in (('praetor', ('elite', 'chief'), 'xo_praetor'), ('droid', ('andron1', 'droid'), 'xo_droid'), ('drone', ('drone',), 'xo_gundrone')):
    for v in van: b = B[f'{v}_idle1']; add(f'f_{u}_van_{v}', b[1], b[2], b[3], b[4], 'idle1', 150, 'pitch=48'+(' rep' if u == 'praetor' else ''))
    b = B[f'{u}_idle1']; main = 'xo_gundrone_twin' if u == 'drone' else b[2]; fl = tex(t)+(' rep' if u == 'praetor' else '')
    for n, p, yaw, x in (('game', 'idle1', 150, 'pitch=48'), ('front', 'idle1', 150, 'mats mounts'), ('back', 'idle1', 330, 'pitch=30'), ('fire', 'aim' if u == 'praetor' else 'shoot', 130, ''), ('run', 't:leftFootRun', 130, ''), ('hit', 'hitreact', 150, ''), ('dead', 'death@0.97', 150, 'pitch=48')): add(f'f_{u}_{n}', b[1], main, b[3], b[4], p, yaw, f'{fl} {x}')
(A/'tmp/final.txt').write_text('\n'.join(J)); print(len(J))
