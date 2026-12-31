"""vanilla colour of the MARS seen from the side (+x) and from above, by body position: finds the factory lettering"""
from lib import *
G = load_groups(GEO/'marsx_none.obj')
im = np.zeros((900, 1100, 3), np.float32); dep = np.full((900, 1100), -9.)
top = np.zeros((900, 900, 3), np.float32); dt = np.full((900, 900), -9.)
for m in ('mars_body_mat', 'mars_base_mat', 'mars_tracks_mat', 'mars_armour_mat'):
    pos, nrm, cov = raster(G[m]); rgb, _ = van(m)
    for face, ax in ((cov & (nrm[..., 0] > .4), 0), (cov & (nrm[..., 1] > .4), 1)):
        p = pos[face]; c = rgb[face]
        if ax == 0:
            u = ((p[:, 2]+.55)*1000).astype(int); v = ((.75-p[:, 1])*1000).astype(int); d = p[:, 0]; I, D = im, dep
        else:
            u = ((p[:, 0]+.45)*1000).astype(int); v = ((.45-p[:, 2])*1000).astype(int); d = p[:, 1]; I, D = top, dt
        ok = (u >= 0) & (u < I.shape[1]) & (v >= 0) & (v < I.shape[0]); u, v, d, c = u[ok], v[ok], d[ok], c[ok]
        o = np.argsort(d); u, v, d, c = u[o], v[o], d[o], c[o]; w = d > D[v, u]; I[v[w], u[w]] = c[w]; D[v[w], u[w]] = d[w]
    print(m)
Image.fromarray(im.astype(np.uint8)).save(TMP/'side.png'); Image.fromarray(top.astype(np.uint8)).save(TMP/'top.png')
