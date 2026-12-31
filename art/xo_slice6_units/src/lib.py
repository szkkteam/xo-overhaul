"""Shared tools of the slice 6 machines: OBJ groups, texel position maps, camouflage, wear, decals."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as gf, distance_transform_edt as edt
A = Path(__file__).resolve().parents[1]; TMP = A/'tmp'; GEO = TMP/'geo'; OUT = A/'textures'; ART = A.parent
N = 2048
Y = np.array([.299, .587, .114], np.float32)
C = lambda *c: np.array(c, np.float32)
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def band(x, lo, hi, s=.004): return smooth(lo-s, lo+s, x)*(1-smooth(hi-s, hi+s, x))
def mix(a, b, m): return a+(np.asarray(b, np.float32)-a)*np.asarray(m, np.float32)[..., None]
def noise(scale, seed): return np.asarray(Image.fromarray((np.random.default_rng(seed).random((N//scale+1,)*2)*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255

def noise3(p, cell, seed):
    """value noise on body position, so camouflage crosses UV seams"""
    lat = np.random.default_rng(seed).random((64, 64, 64)).astype(np.float32)
    q = p/cell; i = np.floor(q).astype(int); f = q-i; f = f*f*(3-2*f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1-f[..., 0])*(f[..., 1] if dy else 1-f[..., 1])*(f[..., 2] if dz else 1-f[..., 2])
                out = out+w*lat[(i[..., 0]+dx) % 64, (i[..., 1]+dy) % 64, (i[..., 2]+dz) % 64]
    return out

def load_groups(path):
    """OBJ of the bake (Unity axes) -> {material: (v, t, n, faces)}"""
    v, t, n, faces, mat = [], [], [], {}, None
    for line in open(path):
        s = line.split()
        if not s: continue
        if s[0] == 'v': v.append(s[1:4])
        elif s[0] == 'vt': t.append(s[1:3])
        elif s[0] == 'vn': n.append(s[1:4])
        elif s[0] == 'usemtl': mat = s[1]
        elif s[0] == 'f': faces.setdefault(mat, []).append([int(c.split('/')[0])-1 for c in s[1:4]])
    v, t, n = (np.array(a, np.float32) for a in (v, t, n))
    return {m: (v, t, n, np.array(f)) for m, f in faces.items()}

def raster(mesh):
    v, t, n, f = mesh
    pos = np.zeros((N, N, 3), np.float32); nrm = np.zeros((N, N, 3), np.float32); cov = np.zeros((N, N), bool)
    for tri in f:
        p, uv, q = v[tri], t[tri], n[tri]
        uv = uv-np.floor(uv.min(0))
        x = uv[:, 0]*N-.5; y = (1-uv[:, 1])*N-.5
        x0, x1 = int(np.floor(x.min())), int(np.ceil(x.max())); y0, y1 = int(np.floor(y.min())), int(np.ceil(y.max()))
        d = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(d) < 1e-9 or x1-x0 > N or y1-y0 > N: continue
        gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1))
        a = ((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; b = ((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; c = 1-a-b
        m = (a >= -.02) & (b >= -.02) & (c >= -.02); X, Yy = gx[m] % N, gy[m] % N
        pos[Yy, X] = a[m, None]*p[0]+b[m, None]*p[1]+c[m, None]*p[2]; nrm[Yy, X] = a[m, None]*q[0]+b[m, None]*q[1]+c[m, None]*q[2]; cov[Yy, X] = True
    return pos, nrm, cov

def pads(pos, nrm, cov):
    d, i = edt(~cov, return_indices=True); near = d < 12
    return np.where(near[..., None], pos[i[0], i[1]], 0), np.where(near[..., None], nrm[i[0], i[1]], 0), near

def van(mat, prop='_MainTex'):
    a = np.array(Image.open(GEO/f'van_{mat}{prop}.png').convert('RGBA').resize((N, N), Image.LANCZOS), np.float32)
    return a[..., :3], a[..., 3].astype(np.uint8)

class Sheet:
    """one texture: pos, nrm, cov; rgb vanilla; rel = vanilla shading against its local middle tone; out = our paint"""
    def __init__(s, mat, maps=None):
        s.rgb, s.alpha = van(mat); s.lum = s.rgb@Y
        mx = s.rgb.max(-1); s.sat = (mx-s.rgb.min(-1))/np.maximum(mx, 1)
        if maps is None: maps = (np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32), np.ones((N, N), bool))
        s.pos, s.nrm, s.cov = maps; s.x, s.y, s.z = (s.pos[..., k] for k in range(3)); s.ax = np.abs(s.x); s.up = smooth(.55, .8, s.nrm[..., 1])
        m = s.cov.astype(np.float32)
        local = gf(s.lum*m, 40)/np.maximum(gf(m, 40), .02)
        s.rel = np.clip(s.lum/np.maximum(local, 10), .3, 1.8)
        ridge = gf(s.lum, 1.2)-gf(s.lum, 6); s.edge = smooth(3, 14, ridge); s.groove = smooth(3, 14, -ridge)
        s.out = s.rgb.copy()
    def paint(s, col, m): s.out = mix(s.out, col, np.clip(m, 0, 1))
    def plate(s, col, m, contrast=.8):
        """repaint a surface, keeping the vanilla folds, bevels and scratches"""
        shade = np.clip(1+(s.rel-1)*contrast, .45, 1.45)
        s.paint(np.asarray(col, np.float32)*shade[..., None], m)
    def decal(s, img, centre, axis_u, axis_v, width, face, depth=.2):
        """project an RGBA picture onto the surfaces that look along `face` near `centre`; width in metres"""
        au, av, fc, ce = (np.asarray(a, np.float32) for a in (axis_u, axis_v, face, centre))
        rel = s.pos-ce; u = rel@au; v = rel@av; h = img.height/img.width*width
        px = ((u/width+.5)*img.width).astype(int); py = ((.5-v/h)*img.height).astype(int)
        ok = (px >= 0) & (px < img.width) & (py >= 0) & (py < img.height) & s.cov & (np.abs(rel@fc) < depth) & (s.nrm@fc > .35)
        q = np.zeros((N, N, 4), np.float32); q[ok] = np.asarray(img, np.float32)[py[ok], px[ok]]
        s.paint(q[..., :3]*np.clip(1+(s.rel-1)*.4, .6, 1.3)[..., None], q[..., 3]/255)
    def wear(s, m, chips=.7, dust=0, dust_col=(112, 92, 66), low=(0, .2), seed=5):
        br = smooth(.45, .72, noise(12, seed)*.6+noise(48, seed+1)*.4)
        s.paint(C(168, 168, 160), s.edge*m*br*chips)
        s.paint(C(62, 48, 38), m*smooth(.80, .9, noise(5, seed+2)*.55+noise(24, seed+3)*.45)*chips)
        if dust: s.paint(C(*dust_col), (1-smooth(low[0], low[1], s.y))*smooth(.25, .8, noise(20, seed+4))*dust*s.cov)
    def save(s, unit, mat):
        (OUT/unit).mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.dstack([np.clip(s.out, 0, 255).astype(np.uint8), s.alpha]), 'RGBA').save(OUT/unit/f'{mat}.png')

def font(px): return ImageFont.truetype('C:/Windows/Fonts/STENCIL.TTF', px)
def number(text, col=(235, 235, 225), back=None):
    f = font(170); w = int(f.getlength(text))+40; im = Image.new('RGBA', (w, 200), back or (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20, 8), text, font=f, fill=col+(255,)); return im
def roundel(ring=(238, 112, 22), S=512):
    """our machines' mark, the same as on the droids: white edge, orange ring, dark disc, white cross"""
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S/2
    d.ellipse([0, 0, S, S], fill=(235, 235, 228, 255)); d.ellipse([22, 22, S-22, S-22], fill=ring+(255,)); d.ellipse([78, 78, S-78, S-78], fill=(30, 36, 46, 255))
    for k in range(4):
        a = np.pi/4+k*np.pi/2; p = lambda t, w: (c+np.cos(a)*t-np.sin(a)*w, c+np.sin(a)*t+np.cos(a)*w)
        d.polygon([p(15, -34), p(160, -48), p(178, 0), p(160, 48), p(15, 34)], fill=(240, 240, 235, 255))
    return im
def hazard(coord, pitch=.05): return (np.mod(coord/pitch, 1) < .5).astype(np.float32)
YELLOW = C(226, 176, 24); BLACK = C(24, 24, 24)
