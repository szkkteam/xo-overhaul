"""Timberwolf bolt-on trial: python jobs_tw.py -> tmp/tw.txt (needs tmp/timberwolf_local.obj from rigfit.py --local)"""
from pathlib import Path
import jobs as j
A = j.A
ARMOUR = f"armour={(A/'tmp/timberwolf_local.obj').as_posix().replace(':', '%')}+{j.stem(A/'textures/timberwolf_armour/timberwolf_armour')}"
J = []
for who, extra in (('armed', ARMOUR+' gunbig'), ('bare', 'gunbig')):
    def job(n, pose, yaw, fl='', gun=None): J.append(j.job(f'tw_{who}_{n}', 'timberwolf', pose, yaw, extra+' '+fl, gun))
    job('front', 'idle1', 155, '', j.BIG); job('back', 'idle1', 335, 'pitch=30', j.BIG); job('side', 'idle1', 90, '', j.BIG)
    job('walk', 't:leftFootRun@0.0', 115, 'pitch=14', j.BIG); job('walk2', 't:leftFootRun@0.5', 150, 'pitch=30', j.BIG)
    job('aim', 'aim', 115, 'pitch=10', j.BIG); job('aimf', 'aim', 150, 'pitch=30', j.BIG)
    job('death', 'death@0.97', 150, 'pitch=45'); job('stairs', 't:leftFootRun', 100, 'pitch=14 stairs', j.BIG)
    job('game', 'idle1', 150, 'pitch=48 soldier', j.BIG); job('gameb', 'idle1', 320, 'pitch=48 soldier', j.BIG)
(A/'tmp/tw.txt').write_text('\n'.join(J)); print(len(J))
