"""The 2048 texture set: python paint.py  (tmp/atlas.npz + tmp/ao.png -> textures/ursa_{basecolor,emissive,metallic,ao}.png)"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
A = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(A.parents[1]/'xo_slice6_units/src'))
import lib
from lib import mix, smooth, noise3, gf, edt, roundel, number, Sheet
lib.N = N = 2048
TONE = .74
d = np.load(A/'tmp/atlas.npz')
P, UV, MATT, PART, names = d['P'], d['UV'], d['MAT'], d['PART'], d['names']
FN = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-9)[:, None]
pos = np.zeros((N, N, 3), np.float32); tri = -np.ones((N, N), np.int32)
for i, (p, uv) in enumerate(zip(P, UV)):
    x = uv[:, 0]*N-.5; y = (1-uv[:, 1])*N-.5
    x0, x1 = max(int(np.floor(x.min()))-1, 0), min(int(np.ceil(x.max()))+1, N-1); y0, y1 = max(int(np.floor(y.min()))-1, 0), min(int(np.ceil(y.max()))+1, N-1)
    den = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
    if abs(den) < 1e-9 or x1 < x0 or y1 < y0: continue
    gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
    a = ((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/den; b = ((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/den; c = 1-a-b
    m = (a >= -.03) & (b >= -.03) & (c >= -.03); X, Yy = gx[m], gy[m]
    pos[Yy, X] = a[m, None]*p[0]+b[m, None]*p[1]+c[m, None]*p[2]; tri[Yy, X] = i
cov = tri >= 0
_, idx = edt(~cov, return_indices=True); pos, tri = pos[idx[0], idx[1]], tri[idx[0], idx[1]]
nrm = FN[tri].astype(np.float32); mat = MATT[tri]; part = names[PART[tri]]
ao = np.asarray(Image.open(A/'tmp/ao.png').convert('L'), np.float32)/255
def noise2(cell, seed): return np.asarray(Image.fromarray((np.random.default_rng(seed).random((N//cell+2,)*2)*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
COL = {'armour': (94, 103, 62), 'panel': (139, 144, 96), 'dark': (40, 43, 48), 'metal': (84, 87, 92), 'gun': (46, 49, 56),
       'glass': (16, 40, 52), 'glow': (64, 196, 200), 'mark': (226, 110, 28), 'hazard': (232, 176, 26), 'brass': (168, 126, 50)}
out = np.zeros((N, N, 3), np.float32)
for k, c in COL.items(): out[mat == k] = c
paintable = np.isin(mat, ['armour', 'panel', 'mark', 'hazard'])
# hazard stripes: diagonal, black on yellow
hz = (mat == 'hazard') & (np.mod((pos[..., 0]+pos[..., 2]+pos[..., 1]*.3)/.13, 1) < .5); out[hz] = (28, 27, 24)
# each plate a hair lighter or darker, like replaced parts
shade = np.random.default_rng(7).uniform(.93, 1.07, len(names)); out *= np.where(paintable, shade[PART[tri]], 1)[..., None]
# large soft mottling in the paint, fine grain everywhere
out *= np.where(paintable, .90+.20*noise3(pos, .38, 11), 1)[..., None]
out *= (.95+.10*noise2(6, 3))[..., None]
glassy = mat == 'glass'
out[glassy] = mix(out, (78, 138, 150), smooth(.35, .9, np.mod((pos[..., 2]*1.3+np.abs(pos[..., 0]))*2.6, 1))*.45)[glassy]
# form: light from above, soot below, occlusion
glow = mat == 'glow'
out *= np.where(glow, 1, .84+.18*np.clip(nrm[..., 2]+.45, 0, 1.3))[..., None]
out *= np.where(glow, 1, .58+.42*np.clip(ao*1.2, 0, 1))[..., None]
# rain streaks down the upright plates
streak = noise3(pos*np.array([1, 1, .09], np.float32), .045, 21)
out = mix(out, (46, 42, 32), smooth(.60, .80, streak)*(np.abs(nrm[..., 2]) < .45)*paintable*.45)
# edges: chipped light paint and bare metal where a plate turns, dirt in the inner corners
edges = {}
q = np.round(P, 3)
for i in range(len(P)):
    for j in range(3):
        a, b = tuple(q[i, j]), tuple(q[i, (j+1) % 3])
        edges.setdefault((PART[i], min(a, b), max(a, b)), []).append((i, UV[i, j], UV[i, (j+1) % 3], P[i, (j+2) % 3]))
light = Image.new('L', (N, N), 0); dark = Image.new('L', (N, N), 0); ld, dd = ImageDraw.Draw(light), ImageDraw.Draw(dark)
for e in edges.values():
    if len(e) != 2: continue
    i, j, opp = e[0][0], e[1][0], e[1][3]
    if FN[i] @ FN[j] > .90: continue
    convex = FN[i] @ (opp-P[i, 0]) < 0
    for _, u0, u1, _ in e: (ld if convex else dd).line([(u0[0]*N, (1-u0[1])*N), (u1[0]*N, (1-u1[1])*N)], fill=255, width=4)
light = gf(np.asarray(light, np.float32)/255, .8); dark = gf(np.asarray(dark, np.float32)/255, 2.0)
chips = smooth(.45, .75, noise2(7, 5)*.55+noise2(28, 6)*.45)
out = mix(out, out*1.35+18, np.clip(light*1.3, 0, 1)*~glow*.7)
out = mix(out, (176, 172, 158), light*chips*paintable*.95)
out = mix(out, (150, 154, 160), light*chips*np.isin(mat, ['metal', 'gun', 'dark'])*.5)
scratch = smooth(.80, .86, noise2(4, 7)*.5+noise2(16, 8)*.5)
out = mix(out, (66, 50, 36), scratch*paintable*.75)
out = mix(out, (20, 19, 17), np.clip(dark*1.6, 0, 1)*.6)
# dust climbs from the ground; soot around the exhausts
dust = (1-smooth(0, .8, pos[..., 2]))*smooth(.40, .85, noise3(pos, .12, 31)*.7+noise2(10, 9)*.3)
out = mix(out, (150, 126, 94), np.clip(dust*.9+(1-smooth(0, .25, pos[..., 2]))*.25, 0, .65)*~glow)
soot = smooth(3.75, 4.15, pos[..., 2])*smooth(-.7, -1.1, pos[..., 1]) if False else np.clip((pos[..., 2]-3.7)/.45, 0, 1)*np.clip((-pos[..., 1]-.8)/.3, 0, 1)
out = mix(out, (22, 20, 20), soot*.65*~glow)
# cannon heat stain
heat = np.char.startswith(part, 'cannon_brake')|np.char.startswith(part, 'brake_')
out = mix(out, (80, 58, 44), heat*smooth(.45, .75, noise3(pos, .1, 41))*.55)
# marks
s = object.__new__(Sheet); s.pos, s.nrm, s.out = pos, nrm, out; s.rel = np.ones((N, N), np.float32)
def on(prefix): s.cov = cov & np.char.startswith(part, prefix)
def box_of(prefix):
    m = np.char.startswith(names, prefix); v = P[m[PART]].reshape(-1, 3); return v.min(0), v.max(0)
for side, guard, img, w in ((1, 'r_guard__', roundel(), .34), (-1, 'l_guard__', number('07', (240, 236, 220)), .40)):
    lo, hi = box_of(guard); c = (lo+hi)/2; on(guard)
    s.decal(img, (hi[0] if side > 0 else lo[0], c[1], c[2]), (0, side, 0), (0, 0, 1), w, (side, 0, 0), .10)
for side, b, img, w in ((1, 'missile_box__box_R', roundel(), .40), (-1, 'missile_box__box_L', number('07', (240, 236, 220), (40, 43, 48, 255)), .42)):
    lo, hi = box_of(b); c = (lo+hi)/2
    on('box_stripe__box_'+('R' if side > 0 else 'L')); s.cov |= cov & np.char.startswith(part, b)
    s.decal(img, (c[0], c[1]+.02, hi[2]+.02), (-1, 0, 0), (0, -1, 0), w, (0, 0, 1), .08)
    s.decal(img, (hi[0] if side > 0 else lo[0], c[1], c[2]), (0, side, 0), (0, 0, 1), w*.8, (side, 0, 0), .06)
on('torso_core__')
for side in (-1, 1): s.decal(number('XW-7 URSA', (220, 216, 200)), (side*.72, -.15, 3.02), (0, side, 0), (0, 0, 1), .55, (side, 0, 0), .2)
# the game's light is strong: matched in Unity against the vanilla M.A.R.S.
out = np.clip(s.out*np.where(glow, 1, TONE)[..., None], 0, 255).astype(np.uint8)
T = A/'textures'; T.mkdir(exist_ok=True)
Image.fromarray(out).save(T/'ursa_basecolor.png')
em = np.zeros((N, N, 3), np.uint8); em[glow] = (50, 170, 180)
Image.fromarray(em).save(T/'ursa_emissive.png')
met = np.zeros((N, N, 4), np.uint8)
for k, (m_, sm) in {'armour': (30, 90), 'panel': (30, 90), 'mark': (30, 90), 'hazard': (30, 90), 'dark': (90, 80), 'metal': (170, 120),
                    'gun': (150, 130), 'glass': (110, 225), 'glow': (0, 60), 'brass': (200, 140)}.items():
    met[mat == k] = (m_, m_, m_, sm)
bare = (light*chips*paintable) > .35; met[bare] = (150, 150, 150, 130); met[dust > .35] = (0, 0, 0, 30)
Image.fromarray(met, 'RGBA').save(T/'ursa_metallic.png')
Image.fromarray((np.clip(ao, 0, 1)*255).astype(np.uint8)).save(T/'ursa_ao.png')
print('painted', len(P), 'tris, coverage', round(float(cov.mean()), 3))
