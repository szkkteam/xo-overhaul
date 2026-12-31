"""shst.py <bundle dir> <name regex> : read-only; prints queue, depth, blend and stencil state of the shaders in the game's bundles"""
import UnityPy, glob, re, os, sys
B, rx = sys.argv[1:3]
fs = [f for f in glob.glob(B + '/**/*', recursive=True) if os.path.isfile(f) and 'shader' in os.path.basename(f).lower() and not f.endswith('.manifest')]
print([os.path.basename(f) for f in fs])


def v(x):
    if not isinstance(x, dict): return x
    n = x.get('name', '')
    return f"{x.get('val')}" + (f"[{n}]" if n and n != '<noninit>' else '')


for f in fs:
    for o in UnityPy.load(f).objects:
        if o.type.name != 'Shader': continue
        p = o.read_typetree()['m_ParsedForm']; n = p['m_Name']
        if not re.search(rx, n, re.I): continue
        for s in p['m_SubShaders'][:1]:
            print('##', n, dict(s['m_Tags']['tags']))
            for q in s['m_Passes'][:8]:
                st = q['m_State']; so = st['stencilOp']; b = st['rtBlend0']
                print('   ', st['m_Name'] or '-', dict(q['m_Tags']['tags']).get('LIGHTMODE', ''), '| ZTest', v(st['zTest']), 'ZWrite', v(st['zWrite']), 'blend', v(b['srcBlend']), v(b['destBlend']), 'offset', v(st['offsetFactor']), v(st['offsetUnits']),
                      '| stencil ref', v(st['stencilRef']), 'comp', v(so['comp']), 'pass', v(so['pass']), 'zfail', v(so['zFail']), 'rm', v(st['stencilReadMask']), 'wm', v(st['stencilWriteMask']))
