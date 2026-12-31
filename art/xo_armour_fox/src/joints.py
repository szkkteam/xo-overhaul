"""Joint positions of the vanilla body in mesh space (OBJ convention: x flipped) -> tmp/joints.json."""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'tools/art')]
import unity_extract as ue
rx = r'xenonaut/tactical\^default\^male\.prefab'
env = ue.load_env(ue.bundles_for(rx).values(), deps=True)
out = {}
for o in env.objects:
    if o.type.name != 'SkinnedMeshRenderer': continue
    smr = o.read(); _, m = ue.deref(smr.m_Mesh)
    if not m or m.m_Name != 'Xeno_Tactical_Body_FlatBP' or out: continue
    for b, bp in zip(smr.m_Bones, m.m_BindPose):
        _, tr = ue.deref(b); _, go = ue.deref(tr.m_GameObject)
        M = np.array([[getattr(bp, f'e{r}{c}') for c in range(4)] for r in range(4)])
        p = np.linalg.inv(M)[:3, 3]; out[go.m_Name] = [-p[0], p[1], p[2]]
(ROOT/'art/xo_armour_fox/tmp/joints.json').write_text(json.dumps(out))
for k, v in out.items():
    if 'Finger' not in k: print(k, [round(float(x), 3) for x in v])
