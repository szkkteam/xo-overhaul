"""The 2048 texture set, palette ../PALETTE.txt.  python src/paint.py   (tmp/atlas.npz + tmp/ao.png -> textures/mastiff_{basecolor,emissive,metallic,ao}.png)
Painted by position (game units, front -Y, up Z), material and piece, so paint runs over UV seams."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import maximum_filter
A = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(A.parents[1]/'xo_slice6_units/src'))
import lib
from lib import mix, smooth, noise3, gf, edt, roundel, number, Sheet
lib.N = N = 2048; K = .72; ROOF, SIDE, TY, TZ = 1.48*K, 1.40*K, .98*K, 1.53*K
d = np.load(A/'tmp/atlas.npz'); P, UV, MATT, PART, PIECE, names = (d[k] for k in ('P', 'UV', 'MAT', 'PART', 'PIECE', 'names'))
FN = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-9)[:, None]
pos = np.zeros((N, N, 3), np.float32); tri = -np.ones((N, N), np.int32)
for i, (p, uv) in enumerate(zip(P, UV)):
    x = uv[:, 0]*N-.5; y = (1-uv[:, 1])*N-.5
    x0, x1 = max(int(np.floor(x.min()))-1, 0), min(int(np.ceil(x.max()))+1, N-1); y0, y1 = max(int(np.floor(y.min()))-1, 0), min(int(np.ceil(y.max()))+1, N-1)
    den = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
    if abs(den) < 1e-9 or x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1)); a = ((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/den; b = ((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/den; c = 1-a-b
    m = (a >= -.03) & (b >= -.03) & (c >= -.03); X, Yy = gx[m], gy[m]; pos[Yy, X] = a[m, None]*p[0]+b[m, None]*p[1]+c[m, None]*p[2]; tri[Yy, X] = i
cov = tri >= 0; idx = edt(~cov, return_distances=False, return_indices=True); pos, tri = pos[idx[0], idx[1]], tri[idx[0], idx[1]]
nrm = FN[tri].astype(np.float32); mat = MATT[tri]; part = names[PART[tri]]; X, Y, Z = pos[..., 0], pos[..., 1], pos[..., 2]
ao = np.asarray(Image.open(A/'tmp/ao.png').convert('L'), np.float32)/255; ao = ao[idx[0], idx[1]]; ao = gf(ao, .8)
def noise2(cell, seed): return np.asarray(Image.fromarray((np.random.default_rng(seed).random((N//cell+2,)*2)*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
OLIVE, LIGHT = (94, 103, 62), (139, 144, 96)
COL = {'hull': OLIVE, 'hull2': LIGHT, 'dark': (40, 43, 48), 'gun': (46, 49, 56), 'tyre': (38, 37, 36), 'steel': (84, 87, 92), 'glass': (16, 40, 52), 'lamp': (240, 220, 180), 'inside': (122, 120, 100), 'orange': (226, 110, 28), 'red': (150, 26, 18), 'brass': (168, 126, 50), 'tarp': (104, 92, 62)}
out = np.zeros((N, N, 3), np.float32)
for k, c in COL.items(): out[mat == k] = c
wheel = part == 'wheel_FL'; cabin = part == 'inside'; room = cabin|(mat == 'inside')
out[wheel & (mat == 'hull2')] = (112, 119, 76)                  # hub discs a step darker than the plates
out[cabin & (mat == 'gun')] = (74, 60, 44); out[cabin & (mat == 'hull2')] = (120, 122, 96); out[cabin & (mat == 'dark')] = (58, 58, 56)
paintable = np.isin(mat, ['hull', 'hull2', 'orange', 'inside', 'tarp']); lamp = mat == 'lamp'
# hazard stripes along the ramp and the lower edge of the rear hatch
hz = ((part == 'ramp') & (mat == 'hull') & (np.abs(X) > .515*K)) | ((part == 'rear_hatch') & (mat == 'hull') & (Y > 2.30*K) & (Z < 1.235*K)); st = np.mod((np.abs(X)+Z)/.094, 1) < .5
out[hz] = (232, 176, 26); out[hz & st] = (28, 27, 24)
# one narrow orange band on the ammunition box side and the gun collar comes from the model; cable drum etc. stay plain
shade = np.random.default_rng(7).uniform(.92, 1.08, PIECE.max()+1); out *= np.where(paintable, shade[PIECE[tri]], 1)[..., None]
out *= np.where(paintable, .89+.22*noise3(pos, .27, 11), 1)[..., None]; out *= (.95+.10*noise2(6, 3))[..., None]
glass = mat == 'glass'; out[glass] = mix(out, (78, 138, 150), smooth(.35, .9, np.mod((Z*1.3+np.abs(X))*3.4, 1))*.45)[glass]
# form
out *= np.where(lamp, 1, .84+.18*np.clip(nrm[..., 2]+.45, 0, 1.3))[..., None]; out *= np.where(lamp, 1, np.where(room, .62, .45)+np.where(room, .38, .55)*np.clip(ao*1.12, 0, 1))[..., None]
# marks, before the wear so that they age with the paint
s = object.__new__(Sheet); s.pos, s.nrm, s.out = pos, nrm, out; s.rel = .72+.28*np.clip(ao*1.15, 0, 1); INK = (240, 236, 220)
def on(*q, m=None): s.cov = cov & np.isin(part, q) & (np.isin(mat, m) if m else True)
on('turret', m=['hull']); s.decal(roundel(), (.13*K, TY+.33*K, TZ+.38*K), (1, 0, 0), (0, 1, 0), .56*K, (0, 0, 1), .10)
on('hull', m=['hull', 'hull2'])
s.decal(number('12', INK), (-1.09*K, -1.49*K, 1.24*K), (1, 0, 0), (0, 1, 0), .40*K, (0, 0, 1), .10)
for q in (1, -1): s.decal(roundel(), (q*(SIDE+.035*K), .335*K, .62*K), (0, q, 0), (0, 0, 1), .44*K, (q, 0, 0), .05)
s.decal(number('XC-12 MASTIFF', INK), (-1.32*K, .17*K, 1.22*K), (0, -1, 0), (0, 0, 1), .92*K, (-1, 0, 0), .10); s.decal(number('XC-12', INK), (1.28*K, .48*K, 1.225*K), (0, 1, 0), (0, 0, 1), .44*K, (1, 0, 0), .08)
on('side_door'); s.decal(number('12', INK), (1.48*K, -.40*K, .60*K), (0, 1, 0), (0, 0, 1), .27*K, (1, 0, 0), .06)
on('ramp', m=['hull']); s.decal(number('12', INK), (.13*K, 2.46*K, .66*K), (-1, 0, 0), (0, 0, 1), .42*K, (0, 1, 0), .06)
on('mount', m=['hull', 'hull2']); [s.decal(number('XO', INK), (q*.20*K, .02*K, 1.81*K), (0, q, 0), (0, 0, 1), .17*K, (q, 0, 0), .05) for q in (1, -1)]
out = s.out
# streaks down the plates
streak = noise3(pos*np.array([1, 1, .09], np.float32), .032, 21); out = mix(out, (46, 42, 32), smooth(.60, .80, streak)*(np.abs(nrm[..., 2]) < .5)*paintable*~room*.45)
# edges: chips and bare metal on convex edges, dirt in inner corners
edges = {}; q = np.round(P, 4)
for i in range(len(P)):
    for j in range(3): a, b = tuple(q[i, j]), tuple(q[i, (j+1) % 3]); edges.setdefault((PART[i], min(a, b), max(a, b)), []).append((i, UV[i, j], UV[i, (j+1) % 3], P[i, (j+2) % 3]))
li = Image.new('L', (N, N), 0); di = Image.new('L', (N, N), 0); ld, dd = ImageDraw.Draw(li), ImageDraw.Draw(di)
for e in edges.values():
    if len(e) != 2: continue
    i, j, opp = e[0][0], e[1][0], e[1][3]
    if FN[i]@FN[j] > .93: continue
    convex = FN[i]@(opp-P[i, 0]) < 0
    for _, u0, u1, _ in e: (ld if convex else dd).line([(u0[0]*N, (1-u0[1])*N), (u1[0]*N, (1-u1[1])*N)], fill=255, width=3)
light = gf(np.asarray(li, np.float32)/255, .7); dark = gf(np.asarray(di, np.float32)/255, 1.6); chips = smooth(.45, .75, noise3(pos, .035, 5)*.55+noise2(9, 6)*.45); keep = ~(lamp|glass)
out = mix(out, out*1.35+18, np.clip(light*1.3, 0, 1)*keep*.62); out = mix(out, (176, 172, 158), light*chips*paintable*.9); out = mix(out, (150, 154, 160), light*chips*np.isin(mat, ['steel', 'gun', 'dark'])*.5)
sc = smooth(.80, .86, noise2(3, 7)*.5+noise2(8, 8)*.5)*smooth(.35, .7, noise3(pos, .20, 71)); out = mix(out, (66, 50, 36), sc*paintable*.55); out = mix(out, (20, 19, 17), np.clip(dark*1.6, 0, 1)*.6*keep)
# worn floor, ramp and bench edges: many boots
foot = (cabin & (mat == 'steel') & (np.abs(X) < .30*K)) | ((part == 'ramp') & (nrm[..., 1] < -.5)); out = mix(out, (140, 142, 140), foot*smooth(.35, .8, noise3(pos, .11, 51))*.45)
# mud and dust
low = 1-smooth(.02, .66, Z); n3 = noise3(pos, .085, 31)*.7+noise2(10, 9)*.3; ext = ~room & ~wheel & keep & ~np.isin(part, ['turret', 'mount', 'main_gun', 'mg'])
out = mix(out, (150, 126, 94), np.clip(low*smooth(.25, .75, n3)*1.0+(1-smooth(0, .22, Z))*.30, 0, .78)*ext)
mud = (1-smooth(.10, .42, Z+.20*(n3-.5)))*smooth(.42, .60, noise3(pos, .05, 33)); out = mix(out, (84, 68, 50), mud*ext*.85)
r = np.hypot(Y+1.43*K, Z-.56*K); out = mix(out, (132, 112, 84), wheel*(mat == 'tyre')*(.18+.50*smooth(.35, .75, n3))*smooth(.30*K, .50*K, r)); out = mix(out, (96, 78, 56), wheel*(mat == 'tyre')*smooth(.545*K, .505*K, r)*smooth(.46*K, .50*K, r)*.55); out = mix(out, (132, 112, 84), wheel*(mat != 'tyre')*smooth(.45, .8, n3)*.45)
# dust settles on the roof; soot at the exhausts; heat on the muzzle
out = mix(out, (150, 126, 94), (nrm[..., 2] > .7)*ext*(Z > .6)*smooth(.50, .85, noise3(pos, .16, 61))*.30)
for q in (1, -1): out = mix(out, (24, 22, 21), (1-smooth(.05, .30, np.sqrt((X-q*1.31*K)**2+(Y-2.36*K)**2+(Z-1.24*K)**2)))*~room*.8)
out = mix(out, (92, 64, 46), (part == 'main_gun')*(Y < -1.16*K)*smooth(.35, .75, noise3(pos, .06, 41))*.5); out = mix(out, (22, 21, 21), (part == 'main_gun')*(1-smooth(-1.43*K, -1.33*K, Y))*.7)
out = np.clip(out, 0, 255); T = A/'textures'; T.mkdir(exist_ok=True); Image.fromarray(out.astype(np.uint8)).save(T/'mastiff_basecolor.png')
# emission: lamps, and the warm light of the two strips on everything in the cabin
em = np.zeros((N, N, 3), np.float32); em[lamp] = (255, 226, 176); em[lamp & cabin] = (255, 206, 140); em[mat == 'red'] = (90, 10, 6)
ds = np.sqrt((np.abs(X)-.33*K)**2+(Z-1.42*K)**2+np.clip(np.abs(Y-.62*K)-1.32*K, 0, None)**2); tow = np.clip(((1.42*K-Z)*nrm[..., 2]+(.33*K-np.abs(X))*np.sign(X)*nrm[..., 0])/np.maximum(ds, .05), 0, 1)
warm = (.35+.65*tow)/(1+(ds/.34)**2)*np.clip(ao*1.1, 0, 1); em = np.maximum(em, np.where(room & ~lamp, warm, 0)[..., None]*(np.array((255, 176, 96), np.float32)*.55)*(.35+.65*out/128)); Image.fromarray(np.clip(em, 0, 255).astype(np.uint8)).save(T/'mastiff_emissive.png')
met = np.zeros((N, N, 4), np.float32)
for k, v in {'hull': (30, 90), 'hull2': (30, 90), 'inside': (20, 70), 'orange': (30, 90), 'red': (20, 160), 'tarp': (0, 20), 'tyre': (0, 40), 'dark': (90, 80), 'steel': (170, 120), 'gun': (150, 130), 'glass': (110, 225), 'lamp': (0, 200), 'brass': (200, 140)}.items(): met[mat == k] = (v[0],)*3+(v[1],)
met[cabin & (mat == 'gun')] = (0, 0, 0, 40); met[(light*chips*paintable) > .35] = (150, 150, 150, 130); dirty = np.clip(low*n3*1.4+mud, 0, 1)*ext; met = mix(met, (0, 0, 0, 30), dirty)
Image.fromarray(np.clip(met, 0, 255).astype(np.uint8), 'RGBA').save(T/'mastiff_metallic.png'); Image.fromarray((np.clip(ao, 0, 1)*255).astype(np.uint8)).save(T/'mastiff_ao.png')
print('painted', len(P), 'triangles, atlas', round(float(cov.mean()), 3), 'light tone share', round(float((mat == 'hull2')[cov & ~room].sum()/np.isin(mat, ['hull', 'hull2'])[cov & ~room].sum()), 2))
