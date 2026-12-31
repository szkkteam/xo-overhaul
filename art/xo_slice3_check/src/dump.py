"""Dump prefabs + animation sets from the vanilla bundles to tmp/dump.json (read-only on the game). Run: python src/dump.py"""
import sys, json, re, zlib, os
R = 'C:/workspace/xenonauts-mods/'
sys.path[:0] = [R + 'tools/art', R + 'tools']
import unity_extract as u, x2
OUT = R + 'art/xo_slice3_check/tmp/'
rx = (r'prefab/groundcombat/(actor/combatant/(psyon|andron|sebillian|secton|wraith|mechanical|human|brute|eternal|cleaner|mantid|drone)/'
      r'|animation/weapon_override/|item/weapon/)')
names = [p.name for p in x2.bundle_dir().iterdir() if not p.name.endswith('.manifest') and p.name.startswith('generated_')
         and re.search('model|animat|prefab_ground|material|texture_ground|shader', p.name)]
env = u.load_env(names)
cabs = {k.lower(): v for k, v in env.cabs.items()}
def res(p, f):
    if p['m_PathID'] == 0: return None
    if p['m_FileID']:
        n = f.externals[p['m_FileID'] - 1].name.lower(); f = cabs.get(n)
        if f is None: return 'MISSING ' + n
    return f.objects.get(p['m_PathID'], 'DANGLING')
crc = lambda s: zlib.crc32(s.encode()) & 0xffffffff
gopath = {}
def nm(o):
    if o is None: return 'NULL'
    if isinstance(o, str): return o
    k = (id(o.assets_file), o.path_id)
    if k in gopath: return o.type.name + ':' + gopath[k]
    try: return o.type.name + ':' + (o.peek_name() or '')
    except Exception: return o.type.name
def walk(x, f):
    if isinstance(x, dict):
        if set(x) == {'m_FileID', 'm_PathID'}: return '-> ' + nm(res(x, f))
        return {k: walk(v, f) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [walk(v, f) for v in x]
    return x.hex()[:40] if isinstance(x, (bytes, bytearray)) else x
clips = {}
def clip(o):
    k = f'{o.assets_file.name}:{o.path_id}'
    if k not in clips:
        t = o.read_typetree(); b = t['m_ClipBindingConstant']['genericBindings']; m = t['m_MuscleClip']
        clips[k] = dict(name=t['m_Name'], len=round(m['m_StopTime'] - m['m_StartTime'], 3), tr=sorted({x['path'] for x in b if x['typeID'] == 4}),
                        muscle=sum(1 for x in b if x['typeID'] == 95), n=len(b), events=len(t.get('m_Events', [])))
    return k
out = dict(prefabs={}, sets={}, controllers={}, avatars={}, clips=clips)
for rel, ref in u.container_items(env, rx):
    if not rel.endswith('.prefab'): continue
    o = ref.deref() if hasattr(ref, 'deref') else ref
    root = o.read(); nodes = []; gopath.clear()
    def index(go, goo, p):
        gopath[(id(goo.assets_file), goo.path_id)] = p; kids = []
        for c in go.m_Component:
            co = c.component.deref(); gopath[(id(co.assets_file), co.path_id)] = p
            if co.type.name == 'Transform': kids = co.read().m_Children
        nodes.append((p, go, goo))
        for i, c in enumerate(kids):
            g2 = c.deref().read().m_GameObject.deref(); g3 = g2.read(); q = (p + '/' if p else '') + g3.m_Name
            index(g3, g2, q)
    index(root, o, '')
    if 'weapon_override' in rel:
        for c in root.m_Component:
            co = c.component.deref()
            if co.type.name != 'MonoBehaviour' or co.read().m_Script.read().m_ClassName != 'CombatantAnimations': continue
            t, f = co.read_typetree(), co.assets_file
            vals = dict(zip(t['_serializedStateKeys'], t['_serializedStateValues'])); refs = [res(p, f) for p in t['_objectReferences']]
            par = res(t['Parent'], f); pn = par.read().m_GameObject.deref().read().m_Name if par is not None and not isinstance(par, str) else None
            pairs = json.loads(vals.get('_clipOverrides') or '[]') or []
            def rf(i):
                if i is None: return None
                v = refs[i]; return clip(v) if v is not None and not isinstance(v, str) else str(v)
            co_ = [[rf(p['Key']), rf(p['Value'])] for p in pairs]
            tg = {}
            for k, v in vals.items():
                m = re.search(r'"target":(\d+)', v or '')
                if m: tg[k] = rf(int(m[1]))
            out['sets'][rel.split('/')[-1][:-7]] = dict(parent=pn, over=co_, targets=tg, raw={k: v for k, v in vals.items() if k != '_clipOverrides' and 'isplacement' not in k})
        continue
    P = {}
    for p, go, goo in nodes:
        comps = []
        for c in go.m_Component:
            co = c.component.deref(); n = co.type.name
            try:
                t = co.read_typetree()
                if n == 'MonoBehaviour': n = co.read().m_Script.read().m_ClassName
            except Exception as e: t = {'ERR': repr(e)[:200]}
            t = {k: v for k, v in t.items() if k not in ('m_GameObject', 'm_Father', 'm_Children', 'm_ObjectHideFlags', 'm_CorrespondingSourceObject', 'm_PrefabInstance', 'm_PrefabAsset')}
            if n == 'Animator':
                for kk, store in (('m_Controller', 'controllers'), ('m_Avatar', 'avatars')):
                    r = res(t[kk], co.assets_file)
                    if r is not None and not isinstance(r, str) and nm(r) not in out[store]:
                        rt = r.read_typetree()
                        if store == 'controllers' and 'm_AnimationClips' in rt:
                            out[store][nm(r)] = [clip(q) if q is not None and not isinstance(q, str) else str(q) for q in (res(z, r.assets_file) for z in rt['m_AnimationClips'])]
                        elif store == 'avatars': out[store][nm(r)] = [q for _, q in rt['m_TOS']]
            if n in ('MeshRenderer', 'SkinnedMeshRenderer'):
                mats = []
                for mp in t['m_Materials']:
                    mo = res(mp, co.assets_file)
                    if mo is None or isinstance(mo, str): mats.append(str(mo)); continue
                    mt = mo.read_typetree(); sh = res(mt['m_Shader'], mo.assets_file)
                    try: shn = sh.read_typetree()['m_ParsedForm']['m_Name']
                    except Exception: shn = nm(sh)
                    tex = {s: nm(res(e['m_Texture'], mo.assets_file)) for s, e in mt['m_SavedProperties']['m_TexEnvs'] if e['m_Texture']['m_PathID']}
                    mats.append(dict(name=mt['m_Name'], shader=shn, tex=tex, colors={k: [round(v[c], 3) for c in 'rgba'] for k, v in mt['m_SavedProperties']['m_Colors']}))
                t['MATS'] = mats
            comps.append([n, walk(t, co.assets_file)])
        P[p] = dict(layer=go.m_Layer, active=bool(go.m_IsActive), comps=comps)
    out['prefabs'][rel.replace('prefab/groundcombat/', '')] = P
json.dump(out, open(OUT + 'dump.json', 'w'), default=str)
print(len(out['prefabs']), len(out['sets']), len(clips), list(out['controllers']), len(out['avatars']))
