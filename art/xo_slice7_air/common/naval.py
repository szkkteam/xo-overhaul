"""Shared paint of the torpedo carriers Lancer and Merlin: navy greys on the same body."""
from paint import *
def spine_lines(p):
    h = p.ism('hull', 'hull2', 'mark', 'mark2'); b = p.isp('body')*h*(abs(p.X) < .82)
    for y in (-7.0, -6.3, -3.05, -1.35, -.35, 1.05, 3.12, 4.3, 5.05, 6.55): p.line([(0, y), (.85, y)], where=b)
    p.line([(.42, -2.3), (.42, 2.0)], where=b); p.line([(.40, 3.1), (.40, 5.0)], where=b); p.rivets((.50, -1.3), (.50, 1.9), .12, where=b); p.rivets((.05, -1.28), (.36, -1.28), .08, where=b); p.line([(.70, 5.35), (1.45, 6.35)], where=h*(p.Y > 5.1)); p.line([(.95, 5.7), (.95, 6.9)], where=h*(p.Y > 5.1))
    p.hatch(.12, .34, -.98, -.52, both=False, where=b, c=.03); p.hatch(-.34, -.12, -.98, -.52, both=False, where=b, c=.03)
def coat(p, light, deep, cover, cloud, band, tip, num, seed):
    p.base(light, cover); hull = p.ism('hull', 'hull2'); body = (abs(p.X) < .80)*hull
    p.put(p.cloud(3.0, cloud, seed)*hull, deep, .92); p.put(body*(abs(p.X) < .46+.10*(p.noise(1.2, 2, 2, seed+4)-.5))*(p.Y > -3.2), deep, .85); p.mul(p.ism('hull2'), .90)
    p.put(hull*(p.Y < -5.7)*(p.Y > -7.5)*(abs(p.X) < .26), (32, 35, 38), .95); p.put(hull*(p.Y < -7.05), band, .92)                                    # anti-glare field, nose ring
    p.put(hull*(abs(p.X) < .66)*(p.Y > 4.55)*(p.Y < 4.82), band, .9); p.put(hull*(p.Y > 5.95)*(abs(p.X) > 1.22)*(abs(p.X) < 1.7), tip, .9)                             # tail band, fin tips
    hot = np.clip((p.Y-6.45)/.5, 0, 1)*(abs(p.X) < .6)*p.ism('hull', 'hull2', 'steel'); p.put(hot, (74, 60, 50), .8); p.mark(num, 0, 2.62, .21); p.mark('RESCUE', .60, -4.4, .10); p.mark('XO', 0, 5.62, .20, c=light)
    return hull
def finish(p):
    p.glow(p.ism('glow'), C['glow'], .06, .85); p.wear(1.0)
    p.mul(p.back(p.poly([(-.25, 3.95), (.25, 3.95), (.25, 4.05), (-.25, 4.05)]), .9)*5*p.ism('hull', 'hull2'), .55); p.glass(p.ism('glass')); p.panel *= ~p.ism('glass')
def primer(p, metal, bays, a=(130, 131, 92), b=(114, 116, 84), pit=None):       # under construction, for every plane
    p.base(a, b); hull = p.ism('hull', 'hull2'); [p.put(p.poly(q, bo)*hull, (150, 152, 150), 1, .28) for q, bo in metal]; p.put(p.ism('hull2'), tuple(int(v*.87) for v in b), .7); p.put(hull*(p.noise(1.2, 4, 2, 77) > .72), (152, 154, 104), .35); p.wear(.35); p.put(p.ism('glow'), (30, 84, 88)); p.put(p.ism('glass'), (30, 44, 48))
    fr = np.zeros((p.h, p.w), np.float32); [fr.__iadd__(p.bay(q, 1, 'pit')) for q in (pit or [])]; [fr.__iadd__(p.bay(q, i*2+3)) for i, q in enumerate(bays)]; p.put(fr*p.a, (190, 188, 168), .7); p.panel *= ~p.ism('glass')
R4 = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
PIT = [(-.26, -5.55), (.26, -5.55), (.40, -4.9), (.40, -3.35), (-.40, -3.35), (-.40, -4.9)]
