"""The 2048 texture set, palette ../PALETTE.txt.  python src/paint.py   (tmp/atlas.npz + tmp/ao.png -> textures/mastiff_{basecolor,emissive,metallic,ao}.png)
Painted by position (game units, front -Y, up Z), material and piece, so paint runs over UV seams."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import maximum_filter
A = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(A.parents[1]/'xo_slice6_units/src'))
import lib
from lib import mix, smooth, band, noise3, gf, edt, roundel, number, Sheet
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
COL = {'hull': OLIVE, 'hull2': LIGHT, 'dark': (40, 43, 48), 'gun': (46, 49, 56), 'tyre': (38, 37, 36), 'steel': (84, 87, 92), 'glass': (16, 40, 52), 'lamp': (240, 220, 180), 'inside': (122, 120, 100), 'orange': (226, 110, 28), 'red': (150, 26, 18), 'brass': (168, 126, 50), 'tarp': (82, 82, 58)}
out = np.zeros((N, N, 3), np.float32)
for k, c in COL.items(): out[mat == k] = c
wheel = part == 'wheel_FL'; cabin = part == 'inside'; room = cabin|(mat == 'inside')
out[wheel & (mat == 'hull2')] = (124, 131, 87)
out[cabin & (mat == 'gun')] = (74, 60, 44); out[cabin & (mat == 'hull2')] = (120, 122, 96); out[cabin & (mat == 'dark')] = (58, 58, 56)
paintable = np.isin(mat, ['hull', 'hull2', 'orange', 'inside']); lamp = mat == 'lamp'
# hazard stripes along the ramp and the lower edge of the rear hatch
hz = ((part == 'ramp') & (mat == 'hull') & (np.abs(X) > .515*K)) | ((part == 'rear_hatch') & (mat == 'hull') & (Y > 2.30*K) & (Z < 1.235*K)); st = np.mod((np.abs(X)+Z)/.094, 1) < .5
out[hz] = (232, 176, 26); out[hz & st] = (28, 27, 24)
# one narrow orange band on the ammunition box side and the gun collar comes from the model; cable drum etc. stay plain
shade = np.random.default_rng(7).uniform(.92, 1.08, PIECE.max()+1); out *= np.where(paintable, shade[PIECE[tri]], 1)[..., None]
out *= np.where(paintable, .945+.11*noise3(pos, .27, 11), 1)[..., None]; out *= (.95+.10*noise2(6, 3))[..., None]
glass = mat == 'glass'; out[glass] = mix(out, (78, 138, 150), smooth(.35, .9, np.mod((Z*1.3+np.abs(X))*3.4, 1))*.45)[glass]
# form
out *= np.where(lamp, 1, .84+.18*np.clip(nrm[..., 2]+.45, 0, 1.3))[..., None]; out *= np.where(lamp, 1, np.where(room, .62, .45)+np.where(room, .38, .55)*np.clip(ao*1.12, 0, 1))[..., None]
out *= np.where(lamp | room, 1, .74)[..., None]
fold = noise3(pos*np.array([1, .22, 1], np.float32), .016, 81); out = np.where((mat == 'tarp')[..., None], out*(.62+.62*smooth(.25, .75, fold))[..., None], out)      # canvas folds along the roll
# Cut lines in the paint follow the actual plate outlines in build_apc units.
# Evaluate on broad faces only. The thin return beside a joint catches the light.
def panels():
    m = np.isin(part, ['hull', 'side_door', 'ramp', 'rear_hatch']) & np.isin(mat, ['hull', 'hull2'])
    x, y, z = (pos[m]/K).T
    nx, ny, nz = nrm[m].T
    u = np.abs(x)
    col = out[m]
    light_plate = mat[m] == 'hull2'
    col[light_plate] *= (.86, .88, .90)

    def joint(face, d, strength=1., width=.009):
        v = d[face]
        cut = 1-smooth(width*.45, width+.006, np.abs(v))
        lip = band(v, .012, .025, .007)
        col[face] *= (1+strength*(-.49*cut+.18*lip-.14*(1-smooth(.01, .048, np.abs(v)))))[:, None]

    def ink(face, coverage, tone=(193, 191, 165), opacity=.78):
        col[face] = mix(col[face], tone, coverage[face]*opacity)

    # Glacis coordinates along and perpendicular to the slope.
    t = .90035*(y+2.42)+.43517*(z-.42)
    h = .90035*(z-.42)-.43517*(y+2.42)
    nose = (nz > .87) & (ny < -.39) & (u < .60) & (y < -1.2) & (h > .022) & (h < .06)
    surround = np.minimum.reduce([.33-u, t-.365, .93-t, .33-u+t-.435, .33-u+.86-t])
    joint(nose, surround, .72)
    joint(nose, np.minimum(t-.265, .407+.07*t-u), .61)
    # Recessed pull and broken locator stripe on the engine cover.
    hatch = nose & (h > .045)
    joint(hatch, np.minimum(.105-u, .029-np.abs(t-.52)))
    ink(hatch, band(t, .497, .543)*band(u, -.01, .104), (32, 34, 30))
    ink(hatch, band(t, .59, .611)*band(u, .018, .095), opacity=.56)
    ink(nose & (x < 0), band(u, .36, .418)*band(t, .67, .775)*band((t-.67) % .04, .002, .022), opacity=.50)

    # Paired cheek inserts and visor. Keep the centre of the brow quiet.
    v = (y+2.36+z-.74)*.7071
    cheek = light_plate & (y < -1.93) & (u > .84) & (nz > .64) & (ny < -.64)
    edge = np.minimum.reduce([u-.904, 1.236-u, v-.116, .472-v, (v-u+1.03)*.7071-.046])
    joint(cheek, edge, .69)
    col[cheek] *= (.85+.17*smooth(.06, .48, v[cheek]))[:, None]
    ink(cheek, band(u, .957, 1.088)*band(v, .372, .398), opacity=.51)
    ink(cheek, band(u, .957, 1.036)*band(v, .326, .342), opacity=.42)
    brow = light_plate & (y > -1.17) & (y < -.53) & (z > 1.30) & (nz > .75) & (u < .72)
    joint(brow, np.minimum(.61-u, y+1.092), .61)
    col[brow] *= (.86+.14*smooth(-1.16, -.72, y[brow]))[:, None]
    roof = light_plate & (nz > .98) & (z > 1.51) & (u > .74) & (y < 1.07)
    # Short anti-slip strips sit between the end bolts on the roof steps.
    step = y-np.where(y < .26, -.15, .68)
    ribs = band((step+.035) % .07, .020, .050)*band(np.abs(step), -.01, .168)
    ink(roof, ribs*band(u, .824, 1.016), (46, 49, 41), opacity=.47)

    # Flush side lockers, service arrows and sliding door direction.
    side = (np.abs(nx) > .98) & (u > 1.428) & (u < 1.481) & (z < .96) & (z > .27)
    locker = side & (x < 0) & (np.abs(y) < .68)
    dy = np.abs(y-np.where(y > 0, .332, -.30))
    joint(locker, np.minimum(.213-dy, .095-np.abs(z-.49)))
    ink(locker, band(dy, -.01, .068)*band(z, .50, .534), (29, 30, 27))
    door = side & (part[m] == 'side_door') & (u > 1.47)
    ink(door, band(y, -.446, -.286)*band(z, .798, .82) +
        band(y, -.33, -.27)*band(y+np.abs(z-.809), -.286, -.26))
    # Paired lifting-point marks below the side cable and roundel.
    ink(side & (x > 0), band(np.abs(y-.60), -.01, .047)*band(z, .393, .416))
    ink(side & (x > 0), band(np.abs(y-.60)+np.abs(z-.453), .024, .044)*(z > .446))
    rear = (part[m] == 'ramp') & (ny > .97) & (u < .50) & (y > 2.414)
    joint(rear, np.minimum(.435-u, .297-np.abs(z-.702)), .75)
    ink(rear, band(x, -.365, -.215)*band(z, .625, .65))
    ink(rear, band(x, -.365, -.277)*band(z, .584, .60), opacity=.60)
    out[m] = col

panels()
# marks, before the wear so that they age with the paint
def decal(s, img, centre, au, av, width, face, depth=.2):       # as Sheet.decal, but smooth: picture brought to the texel size, bilinear
    from scipy.ndimage import map_coordinates
    au, av, fc, ce = (np.asarray(a, np.float32) for a in (au, av, face, centre)); D = 174*1.6; w = max(int(width*D), 8); h = max(int(w*img.height/img.width), 4); a = np.asarray(img.convert('RGBA'), np.float32); a[..., :3] *= a[..., 3:]/255
    a = np.stack([np.asarray(Image.fromarray(a[..., k]).resize((w, h), Image.BOX), np.float32) for k in range(4)], -1); a = np.pad(a, ((1, 1), (1, 1), (0, 0))); rel = s.pos-ce; u = (rel@au)/width+.5; v = .5-(rel@av)/(width*img.height/img.width)
    ok = (u > -.02) & (u < 1.02) & (v > -.05) & (v < 1.05) & s.cov & (np.abs(rel@fc) < depth) & (s.nrm@fc > .35); c = [v[ok]*h+.5, u[ok]*w+.5]; q = np.stack([map_coordinates(a[..., k], c, order=1) for k in range(4)], -1); al = q[:, 3:]/255
    s.out[ok] = s.out[ok]*(1-al)+q[:, :3]*np.clip(1+(s.rel[ok][:, None]-1)*.4, .6, 1.3)
Sheet.decal = decal
s = object.__new__(Sheet); s.pos, s.nrm, s.out = pos, nrm, out; s.rel = .72+.28*np.clip(ao*1.15, 0, 1); INK = (240, 236, 220)
def on(*q, m=None): s.cov = cov & np.isin(part, q) & (np.isin(mat, m) if m else True)
on('turret', m=['hull']); s.decal(roundel(), (.13*K, TY+.33*K, TZ+.38*K), (1, 0, 0), (0, 1, 0), .56*K, (0, 0, 1), .10)
on('hull', m=['hull', 'hull2'])
s.decal(number('12', INK), (-1.09*K, -1.49*K, 1.24*K), (1, 0, 0), (0, 1, 0), .40*K, (0, 0, 1), .10)
s.decal(roundel(), (SIDE+.035*K, .335*K, .62*K), (0, 1, 0), (0, 0, 1), .44*K, (1, 0, 0), .05)
[s.decal(number(t, INK), (-1.30*K, y*K, 1.225*K), (0, -1, 0), (0, 0, 1), w*K, (-1, 0, 0), .10) for t, y, w in (('XC-12', .42, .36), ('MASTIFF', -.11, .40))]; s.decal(number('XC-12', INK), (1.28*K, .48*K, 1.225*K), (0, 1, 0), (0, 0, 1), .44*K, (1, 0, 0), .08)
on('side_door'); s.decal(number('12', INK), (1.48*K, -.44*K, .52*K), (0, 1, 0), (0, 0, 1), .27*K, (1, 0, 0), .06)
on('ramp', m=['hull']); s.decal(number('12', INK), (.13*K, 2.46*K, .66*K), (-1, 0, 0), (0, 0, 1), .42*K, (0, 1, 0), .06)
on('mount', m=['hull', 'hull2']); [s.decal(number('XO', INK), (q*.20*K, .02*K, 1.81*K), (0, q, 0), (0, 0, 1), .17*K, (q, 0, 0), .05) for q in (1, -1)]
out = s.out
# streaks down the plates
streak = noise3(pos*np.array([1, 1, .09], np.float32), .032, 21); out = mix(out, (46, 42, 32), smooth(.62, .85, streak)*(np.abs(nrm[..., 2]) < .5)*paintable*~room*.28)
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
out = mix(out, out*1.35+18, np.clip(light*1.3, 0, 1)*keep*np.where(mat == 'tarp', 0, .46)); out = mix(out, (176, 172, 158), light*chips*paintable*.9); out = mix(out, (150, 154, 160), light*chips*np.isin(mat, ['steel', 'gun', 'dark'])*.5)
sc = smooth(.84, .90, noise2(2, 7)*.5+noise2(5, 8)*.5)*smooth(.35, .7, noise3(pos, .20, 71)); out = mix(out, (66, 50, 36), sc*paintable*.5); out = mix(out, (20, 19, 17), np.clip(dark*1.6, 0, 1)*.6*keep)
# worn floor, ramp and bench edges: many boots
foot = (cabin & (mat == 'steel') & (np.abs(X) < .30*K)) | ((part == 'ramp') & (nrm[..., 1] < -.5)); out = mix(out, (140, 142, 140), foot*smooth(.35, .8, noise3(pos, .11, 51))*.45)
# Broken mud line, dry flecks and polished steel where the ram scrapes.
ext = ~room & ~wheel & keep & ~np.isin(part, ['turret', 'mount', 'main_gun', 'mg'])
dirty = np.zeros_like(Z)
def weather():
    m = ext & (Z < .78) & ~((part == 'ramp') & (nrm[..., 1] < -.5))
    p = pos[m]
    x, y, z = (p/K).T
    coarse = noise3(p, .079, 31)
    grit = noise3(p, .011, 33)
    grain = noise3(p, .005, 34)
    broken = .46*coarse+.34*grit+.20*grain
    low = 1-smooth(.10, .99, z)
    mud = smooth(.44, .54, broken+.33*(.26-z))*(1-smooth(.16, .60, z))
    fleck = smooth(.70, .82, .67*grain+.33*grit)*low
    dust = low*(.08+.28*broken)+.10*mud+.44*fleck
    c = mix(out[m], (78, 61, 43), mud*.73)
    c = mix(c, (150, 126, 94), dust)
    ram = (y < -2.63) & (z < .20)
    scour = ram*(1-smooth(.087, .13, z+.038*(grit-.5)))*(.40+.46*grain)
    # Striations follow the plough lip, leaving the upper ledge dusty.
    drag = noise3(p[ram]*np.array((.09, 1, 1), np.float32), .006, 35)
    c[ram] *= (.72+.43*drag)[:, None]
    c = mix(c, (150, 154, 160), scour)
    out[m] = c
    dirty[m] = np.clip(1.7*dust+.6*mud, 0, 1)*(1-scour)
weather()

# All wheels share one atlas island. Use radial wear so it turns with the axle.
def running_gear():
    p = pos[wheel]
    x, y, z = (p/K).T
    r = np.hypot(y+1.43, z-.56)
    tyre = mat[wheel] == 'tyre'
    hub = mat[wheel] == 'hull2'
    grain = noise3(p, .012, 36)
    dry = .57*grain+.43*noise3(p, .05, 37)
    c = out[wheel]
    c = mix(c, (132, 112, 84), tyre*smooth(.355, .52, r)*(.08+.60*dry+.22*smooth(.63, .82, grain)))
    c *= (1-tyre*(.39*band(r, .329, .37)+.23*band(r, .432, .447)))[:, None]
    c = mix(c, (84, 87, 92), hub*band(r, .31, .334)*.74)
    c = mix(c, (33, 35, 34), hub*(band(r, .275, .299)+band(r, .135, .157))*.78)
    c = mix(c, (150, 154, 160), hub*band(r, .308, .321)*(.08+.37*grain))
    c = mix(c, (132, 112, 84), ~tyre*smooth(.52, .78, dry)*.27)
    out[wheel] = c
running_gear()
# dust settles on the roof; soot at the exhausts; heat on the muzzle
out = mix(out, (150, 126, 94), (nrm[..., 2] > .7)*ext*(Z > .6)*smooth(.50, .85, noise3(pos, .16, 61))*.30)
for q in (1, -1): out = mix(out, (24, 22, 21), (1-smooth(.05, .30, np.sqrt((X-q*1.31*K)**2+(Y-2.36*K)**2+(Z-1.24*K)**2)))*~room*.8)
out = mix(out, (92, 64, 46), (part == 'main_gun')*(Y < -1.16*K)*smooth(.35, .75, noise3(pos, .06, 41))*.5); out = mix(out, (22, 21, 21), (part == 'main_gun')*(1-smooth(-1.43*K, -1.33*K, Y))*.7)
out = np.clip(out, 0, 255); T = A/'textures'; T.mkdir(exist_ok=True)
# emission: lamps, and the warm light of the two strips on everything in the cabin
em = np.zeros((N, N, 3), np.float32); em[lamp] = (255, 226, 176); em[lamp & cabin] = (255, 206, 140); em[mat == 'red'] = (90, 10, 6)
from scipy.spatial import cKDTree
head = (MATT == 'lamp') & (names[PART] == 'hull') & (P[:, :, 1].mean(1) < -1.4); near = cov & ~room & ~lamp & (Y < -1.4) & (Z < .5)      # the lamps light their bars, boxes and the ram a little
if head.any(): g = np.exp(-(cKDTree(P[head].mean(1)).query(pos[near])[0]/.050)**1.3); em[near] = np.maximum(em[near], g[:, None]*np.array((255, 214, 150), np.float32)*.30*(.35+.65*out[near]/110))
print('head lamp triangles', int(head.sum()))
ds = np.sqrt((np.abs(X)-.33*K)**2+(Z-1.42*K)**2+np.clip(np.abs(Y-.62*K)-1.32*K, 0, None)**2); tow = np.clip(((1.42*K-Z)*nrm[..., 2]+(.33*K-np.abs(X))*np.sign(X)*nrm[..., 0])/np.maximum(ds, .05), 0, 1)
warm = (.35+.65*tow)/(1+(ds/.34)**2)*np.clip(ao*1.1, 0, 1); em = np.maximum(em, np.where(room & ~lamp, warm, 0)[..., None]*(np.array((255, 176, 96), np.float32)*.95)*(.40+.60*out/128)); Image.fromarray(np.clip(em, 0, 255).astype(np.uint8)).save(T/'mastiff_emissive.png')
# Bake warm reflected colour on the cabin lining and aisle without changing
# the strip emission or lighting the exterior. Keep contact shadows at the feet.
interior = room & ~lamp
spill = (.45+.55*np.clip(ao[interior]*1.3, 0, 1))/(1+(ds[interior]/.90)**2)
out[interior] += spill[:, None]*np.array((111, 63, 23), np.float32)
# Scuffed walkway edges line up with the ends of the transverse floor ribs.
floor = cabin & (mat == 'steel') & (nrm[..., 2] > .95) & (Z < .18*K)
lane = band(np.abs(X[floor])/K, .313, .34)*band(Y[floor]/K, -.43, 2.34)
out[floor] = mix(out[floor], (209, 157, 83), lane*(.32+.52*noise3(pos[floor], .014, 42)))
base = np.clip(out, 0, 255).astype(np.uint8)
print('olive median', np.median(base[cov & (mat == 'hull')], axis=0))
Image.fromarray(base).save(T/'mastiff_basecolor.png')
met = np.zeros((N, N, 4), np.float32)
for k, v in {'hull': (30, 90), 'hull2': (30, 90), 'inside': (20, 70), 'orange': (30, 90), 'red': (20, 160), 'tarp': (0, 20), 'tyre': (0, 40), 'dark': (90, 80), 'steel': (170, 120), 'gun': (150, 130), 'glass': (110, 225), 'lamp': (0, 200), 'brass': (200, 140)}.items(): met[mat == k] = (v[0],)*3+(v[1],)
met[cabin & (mat == 'gun')] = (0, 0, 0, 40); met[(light*chips*paintable) > .35] = (150, 150, 150, 130); met = mix(met, (0, 0, 0, 30), dirty)
Image.fromarray(np.clip(met, 0, 255).astype(np.uint8), 'RGBA').save(T/'mastiff_metallic.png'); Image.fromarray((np.clip(ao, 0, 1)*255).astype(np.uint8)).save(T/'mastiff_ao.png')
print('painted', len(P), 'triangles, atlas', round(float(cov.mean()), 3), 'light tone share', round(float((mat == 'hull2')[cov & ~room].sum()/np.isin(mat, ['hull', 'hull2'])[cov & ~room].sum()), 2))
