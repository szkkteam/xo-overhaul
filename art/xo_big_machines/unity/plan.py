"""machines.json -> plan_<model>.txt for BigBundle.cs (that project has no JSON reader for it)."""
import json, sys
for name, m in json.load(open(sys.argv[1], encoding='utf-8'))['models'].items():
    if name.startswith('_'): continue
    out = {f'clip.{k}': v for k, v in m.get('clips', {}).items()}
    for k, s in m.get('shots', {}).items(): out[f'shot.{k}'] = ','.join(str(x) for x in (s['clip'], s.get('from', 0), s.get('to', -1), s.get('aim', -1), s.get('aimTo', -1), int(s.get('burst', False))))
    for k, d in m.get('doors', {}).items(): out[f'door.{k}'] = ','.join([d['clip']] + d['parts'])
    for k in ('pitchDown', 'pitchDownRear', 'rearFrom', 'hatchFrom'):
        if k in m: out[k] = m[k]
    lst = lambda v: ','.join([v] if isinstance(v, str) else v)
    out.update(stride=m.get('stride', 0), walkFrom=m.get('walkFrom', 0), turnDegrees=m.get('turnDegrees', 90), turnEase=int(m.get('turnEase', False)), turnLead=m.get('turnLead', 0),
               feet=lst(m.get('feet', [])), torso=m.get('torso', 'turret'), pitch=lst(m.get('pitch', 'mount')), main=m['muzzles']['main'], mg=m['muzzles']['mg'], wheels=m.get('wheels', 'wheel'))
    open(f'{sys.argv[2]}/plan_{name}.txt', 'w').write('\n'.join(f'{k}={v}' for k, v in out.items()))
