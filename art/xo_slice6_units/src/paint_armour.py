"""One texture for a set of bolt-on parts, the same paint and marks as the body: python paint_armour.py timberwolf
armour/<set>.obj -> textures/<set>_armour/<set>_armour.png and _em.png (1024). Parts are told apart by their label: *shoulder*
gets the roundel on top and outside, *chest* the unit number. Materials: armour, trim, stripe, glow."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import lib
from lib import *
lib.N = N = 1024
TONE = .66
SETS = {'spiritwolf': dict(base=(166, 139, 96), tones=[((118, 90, 60), .13, 3, .57), ((196, 176, 136), .10, 9, .62)], num='SW-01', ink=(30, 28, 24)),
        'timberwolf': dict(base=(96, 108, 62), tones=[((52, 64, 38), .12, 13, .53), ((116, 92, 58), .10, 19, .62), ((30, 32, 26), .07, 23, .68)], num='TW-02', ink=(236, 236, 224)),
        'enforcer': dict(base=(112, 110, 106), tones=[((66, 66, 64), .13, 33, .54), ((158, 154, 146), .09, 39, .66)], num='EN-03', ink=(245, 245, 240))}
setname = sys.argv[1]; k = SETS[setname]
V, VT, F, PART, MAT, mat, part = [], [], [], [], [], 'armour', None
parts = []
for line in open(A/f'armour/{setname}.obj'):
    s = line.split()
    if not s: continue
    if s[0] == 'v': V.append([float(x) for x in s[1:4]])
    elif s[0] == 'vt': VT.append([float(x) for x in s[1:3]])
    elif s[0] == 'o': parts.append(s[1]); mat = 'armour'
    elif s[0] == 'usemtl': mat = s[1]
    elif s[0] == 'f': F.append([[int(c)-1 for c in x.split('/')[:2]] for x in s[1:4]]); PART.append(len(parts)-1); MAT.append(mat)
V, VT, F, PART, MAT = np.array(V, np.float32), np.array(VT, np.float32), np.array(F), np.array(PART), np.array(MAT)
P = V[F[..., 0]]; UV = VT[F[..., 1]]                                  # (tris, 3, ..)
FN = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-9)[:, None]
pos = np.zeros((N, N, 3), np.float32); nrm = np.zeros((N, N, 3), np.float32); tri_id = -np.ones((N, N), np.int32)
for i, (p, uv) in enumerate(zip(P, UV)):
    x = uv[:, 0]*N-.5; y = (1-uv[:, 1])*N-.5
    x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), N-1); y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), N-1)
    d = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
    if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
    a = ((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; b = ((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; c = 1-a-b
    m = (a >= -.02) & (b >= -.02) & (c >= -.02); X, Yy = gx[m], gy[m]
    pos[Yy, X] = a[m, None]*p[0]+b[m, None]*p[1]+c[m, None]*p[2]; nrm[Yy, X] = FN[i]; tri_id[Yy, X] = i
cov = tri_id >= 0
d_, idx = edt(~cov, return_indices=True); pos, nrm, tri_id = pos[idx[0], idx[1]], nrm[idx[0], idx[1]], tri_id[idx[0], idx[1]]
matmap = MAT[tri_id]; partmap = np.array(parts)[PART[tri_id]]
def noise_(scale, seed): return np.asarray(Image.fromarray((np.random.default_rng(seed).random((N//scale+1,)*2)*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
# base paint
out = np.zeros((N, N, 3), np.float32); out[:] = k['base']
for col, cell, seed, level in k['tones']:
    out = mix(out, col, smooth(level-.015, level+.015, noise3(pos, cell, seed)*.75+noise3(pos, cell*.4, seed+1)*.25))
trim = matmap == 'trim'; out[trim] = (58, 62, 66)
stripe = matmap == 'stripe'
out[stripe] = np.where((np.mod((pos[..., 0]+pos[..., 2])/.045, 1) < .5)[..., None], BLACK, YELLOW)[stripe]
glow = matmap == 'glow'; out[glow] = (90, 225, 255)
# form: the top light of the game, plus darker undersides
out *= np.where(glow[..., None], 1, (.86+.14*np.clip(nrm[..., 2]+.4, 0, 1.4))[..., None])
out *= np.where(glow[..., None], 1, (.93+.14*noise_(8, 3))[..., None])
# creases: a light chipped line along every edge that turns by more than 28 degrees, a dark one in inner corners
edges = {}
for i in range(len(F)):
    q = [tuple(np.round(P[i, j], 4)) for j in range(3)]
    for j in range(3):
        a, b = q[j], q[(j+1) % 3]
        edges.setdefault((PART[i], min(a, b), max(a, b)), []).append((i, UV[i, j], UV[i, (j+1) % 3], P[i, (j+2) % 3]))
light = Image.new('L', (N, N), 0); dark = Image.new('L', (N, N), 0)
for e in edges.values():
    if len(e) != 2: continue
    (i, *_), (j, _, _, opp) = e
    if FN[i]@FN[j] > .88: continue
    convex = FN[i]@(opp-P[i, 0]) < 0
    for _, u0, u1, _ in e:
        ImageDraw.Draw(light if convex else dark).line([(u0[0]*N, (1-u0[1])*N), (u1[0]*N, (1-u1[1])*N)], fill=255, width=3)
light = gf(np.asarray(light, np.float32)/255, .6); dark = gf(np.asarray(dark, np.float32)/255, 1.5)
chips = smooth(.42, .72, noise_(6, 5)*.6+noise_(24, 6)*.4)
out = mix(out, (178, 176, 164), light*(.35+.55*chips)*~glow)
out = mix(out, (22, 22, 20), np.clip(dark*1.5, 0, 1)*.6)
out = mix(out, (60, 48, 38), smooth(.82, .9, noise_(3, 7)*.55+noise_(12, 8)*.45)*.6*~glow)
out = mix(out, (110, 92, 66), (1-smooth(.02, .4, pos[..., 2]))*smooth(.3, .8, noise_(10, 9))*.4*~glow)
# marks
s = object.__new__(Sheet); s.pos, s.nrm, s.out = pos, nrm, out; s.rel = np.ones((N, N), np.float32)
for n, name in enumerate(parts):
    m = partmap == name
    v = V[F[PART == n][..., 0].ravel()]; lo, hi = v.min(0), v.max(0); c = (lo+hi)/2; side = np.sign(c[0]) or 1
    s.cov = cov & m & ~glow & ~stripe
    if 'shoulder' in name.lower():
        w = min(.112 if setname == 'timberwolf' else .13, .8*(hi[1]-lo[1]))
        centre_z = 1.208 if setname == 'timberwolf' else c[2]
        s.decal(roundel(), (c[0], c[1], hi[2]-.02), (1, 0, 0), (0, 1, 0), w, (0, 0, 1), .09)
        s.decal(roundel(), (hi[0] if side > 0 else lo[0], c[1], centre_z), (0, side, 0), (0, 0, 1), w, (side, 0, 0), .06)
    if 'chest' in name.split('__')[-1].lower():
        centre_z = 1.124 if setname == 'timberwolf' else c[2]+.015
        s.decal(number(k['num'], k['ink']), (c[0], hi[1], centre_z), (-1, 0, 0), (0, 0, 1), min(.17, .8*(hi[0]-lo[0])), (0, 1, 0), .1)
out = np.clip(s.out*np.where(glow[..., None], 1, TONE), 0, 255).astype(np.uint8)     # no occlusion map on the parts: matched to the painted body
d = OUT/f'{setname}_armour'; d.mkdir(parents=True, exist_ok=True)
Image.fromarray(out).save(d/f'{setname}_armour.png')
Image.fromarray((out*glow[..., None]).astype(np.uint8)).save(d/f'{setname}_armour_em.png')
print('painted', setname, len(parts), 'parts', len(F), 'tris')
