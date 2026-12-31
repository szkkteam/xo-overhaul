"""tmp/geo_<gun>.obj: each gun as one OBJ, y up, z to the muzzle, in metres of the prefab, material names of the game. Input: tools/art/unity_extract.py mesh -> tmp/mesh"""
from common import *
from geo import load
def rows(p): (v, t, n, f), = load(p).values(); return v*[-1, 1, 1], t, n*[-1, 1, 1], f[:, ::-1]
def rot(v, q): x, y, z, w = q; u = np.array([x, y, z]); return v+2*np.cross(u, np.cross(u, v)+w*v)
def T(v, n, pos, q, s): return rot(v*s, q)+pos, rot(n, q)
R = .70710678
def write(name, parts):
    o = []; b = 1
    for g, (v, t, n, f) in parts.items():
        o += [f'g {g}', f'usemtl {g}']+['v %.5f %.5f %.5f' % tuple(x) for x in v]+['vt %.6f %.6f' % tuple(x) for x in t]+['vn %.4f %.4f %.4f' % tuple(x) for x in n]+['f '+' '.join(f'{i+b}/{i+b}/{i+b}' for i in x) for x in f]; b += len(v)
    (TMP/f'geo_{name}.obj').write_text('\n'.join(o)); print(name, [np.round((v.min(0), v.max(0)), 3).tolist() for v, *_ in parts.values()])
def part(f, chain):
    v, t, n, tri = rows(TMP/'mesh'/(f.replace('.obj', '')+'.obj'))
    for c in chain: v, n = T(v, n, *c)
    return v, t, n, tri
M = ((0, 0, 0), (-R, 0, 0, R), .66)
if __name__ == '__main__':
    glow = 'polySurface1__11'
    write('fusr', {'alien_fusion_rifle': part('alien_fusion_rifle_lp__3', [((0, 0, 0), (0, 0, 0, 1), .667)])}); write('fusl', {'alien_fusion_lmg': part('alien_fusion_lmg_lp', [((0, 0, 0), (0, 0, 0, 1), .667)])})
    write('plar', {'alien_plasma_rifle': part('polySurface52__4', [M]), 'alien_plasma_rifle_glow': part(glow, [((0, -.302, .0939), (R, 0, 0, R), 1), M])})
    Q = [((-.003, -.045, .0974), (0, R, R, 0), 5.62), ((0, .0246, .137), (0, -1, 0, 0), .889)]
    write('plap', {'alien_pistol': part('polySurface2__10', Q), 'alien_pistol_glow': part('polySurface1__12', [((0, 0, 0), (R, 0, 0, R), .01)]+Q)})
