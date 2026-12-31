"""Resolve weapon animation sets the way the game does (PathUtility.SelectExactWithFallback...) and check the clips."""
import json, re, zlib, collections, os
D = json.load(open(os.path.dirname(__file__) + '/../tmp/dump.json')); C = D['clips']; S = D['sets']
def select(q):
    bag = [f.split('^') for f in S if len(f.split('^')) >= len(q)]
    for i, v in enumerate(q):
        if not bag: return []
        bag = [a for a in bag if a[i] == v or a[i] == 'default']
        if any(a[i] == v for a in bag) and any(a[i] == 'default' for a in bag): bag = [a for a in bag if a[i] != 'default']
    return ['^'.join(a) for a in bag]
def find(s, key):
    while s:
        for k, v in S[s]['over']:
            if k == key and v in C: return v, s
        s = S[s]['parent']
    return None, None
def target(s, key):
    while s:
        v = S[s]['targets'].get(key)
        if v in C: return v, s
        s = S[s]['parent']
    return None, None
TG = 'idleToRun leftFootRun rightFootRun leftFootRunToIdle rightFootRunToIdle idleToX leftFootToX rightFootToX xToRightFootRun xToIdle vaultOver jumpDown climbUp climbUpLadder jumpDownLadder'.split()
def rootcomp(p):
    return {n: t for n, t in D['prefabs'][p]['']['comps']}
def fam(p):
    c = rootcomp(p)
    for n, t in c.items():
        if n.endswith('DataBehaviour') and '_serializedStateKeys' in t:
            v = dict(zip(t['_serializedStateKeys'], t['_serializedStateValues']))
            return re.sub(r'[{}"$a-z]*?:"|"}', '', v.get('_unitAnimationFamily') or '?'), n
    return None, None
if __name__ == '__main__':
    for k, v in D['controllers'].items(): print(k, len(v), sorted({C[x]['name'] for x in v if x in C}))
    fs = {}
    for p in sorted(D['prefabs']):
        if p.startswith('actor'):
            f = fam(p); c = rootcomp(p); a = c.get('Animator', {}); fs.setdefault(f[0], []).append(p)
            print(p[16:-7], f, a.get('m_Controller', ''), a.get('m_Avatar', ''))
    print()
