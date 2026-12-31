"""python src/uv_check.py [atlas.npz]: texels painted by two different triangles (must be almost none; atlas.py uses it to choose the packing)"""
import sys, numpy as np
from pathlib import Path
def overlap(UV, N=2048):
    own = -np.ones((N, N), np.int32); bad, who = 0, {}
    for i, uv in enumerate(np.asarray(UV, np.float64)):
        x, y = uv[:, 0]*N-.5, uv[:, 1]*N-.5; den = (y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(den) < .02: continue
        X, Y = np.meshgrid(np.arange(max(int(np.ceil(x.min())), 0), min(int(x.max()), N-1)+1), np.arange(max(int(np.ceil(y.min())), 0), min(int(y.max()), N-1)+1)); a = ((y[1]-y[2])*(X-x[2])+(x[2]-x[1])*(Y-y[2]))/den; b = ((y[2]-y[0])*(X-x[2])+(x[0]-x[2])*(Y-y[2]))/den; m = (a > .002) & (b > .002) & (1-a-b > .002)
        X, Y = X[m], Y[m]; o = own[Y, X]; h = o >= 0
        if h.any(): bad += int(h.sum()); k = (int(o[h][0]), i); who[k] = who.get(k, 0)+int(h.sum())
        own[Y, X] = i
    return bad, float((own >= 0).mean()), who
if __name__ == '__main__':
    A = Path(__file__).resolve().parents[1]; d = np.load(sys.argv[1] if len(sys.argv) > 1 else A/'tmp/atlas.npz'); bad, cov, who = overlap(d['UV']); n = d['names'][d['PART']]; print('OVERLAP', bad, 'texels in', len(who), 'pairs; covered', round(cov, 3))
    for (a, b), k in sorted(who.items(), key=lambda q: -q[1])[:6]: print(' ', k, n[a], d['MAT'][a], np.round(d['P'][a].mean(0), 2), '|', n[b], d['MAT'][b], np.round(d['P'][b].mean(0), 2))
