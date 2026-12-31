"""Paint of the XZ-1: bare prototype, sheet metal and primer, orange test markings."""
import naval; from naval import *
HIDE_CONS = ['mv_canopy', 'marks']
METAL, METAL2, ZINC, OXIDE = (132, 137, 142), (114, 119, 126), (134, 140, 88), (128, 66, 48)
ring = lambda p: np.hypot(p.X, (p.Y-3.55)*1.03)          # distance from the middle of the round front edge
def lines(p):
    h = p.ism('hull', 'hull2', 'mark', 'mark2'); d = ring(p); q = abs(p.X); w = h*(q > .55)
    for r in (5.35, 4.35): m = w*(abs(d-r)*p.pm < 1.9)*(p.Y < 2.2); p.panel = np.maximum(p.panel, m*1.)
    for r in (5.43, 5.27, 4.43): m = w*(abs(d-r) < .012)*((np.arctan2(p.X, 3.55-p.Y)*r/.13) % 1 < .3); p.panel = np.maximum(p.panel, m*.8)
    for x in (.98, 2.28, 4.35, 5.25): p.line([(x, -3), (x, 2.2)], where=w); p.rivets((x+.07, -2.2), (x+.07, 1.6), where=w)
    p.line([(.6, .62), (5.6, .62)], where=w*((q < 1.05) | (q > 2.05))); p.line([(.0, -3.1), (.5, -3.1)], where=h); p.line([(1.12, 1.55), (2.0, 1.55)], where=h); p.line([(1.12, -.62), (2.0, -.62)], where=h)
def coat(p):
    p.base(METAL, METAL2); hull = p.ism('hull', 'hull2'); q = abs(p.X); d = ring(p); p.gloss += .34*hull; lab = cv2.connectedComponents(((p.panel < .3) & hull).astype(np.uint8), connectivity=4)[1]; v = np.random.default_rng(9).uniform(.74, 1.14, lab.max()+1); p.col *= v[lab][..., None]          # sheets from different rolls
    for a, c in ((p.poly([(2.28, -1.9), (4.35, -.7), (4.35, .62), (2.28, .62)])*(d < 5.35), ZINC), (p.poly([(-4.35, -1.5), (-5.25, -.3), (-5.25, .62), (-4.35, .62)])*(d < 5.35), OXIDE), (p.poly([(-.55, -2.6), (-.98, -2.6), (-.98, .62), (-.55, .62)]), ZINC), (p.poly([(.98, .62), (.5, .62), (.5, 2.0), (.98, 2.0)]), OXIDE), ((p.X < -2.05)*(p.X > -3.45)*(p.Y > .62)*p.isp('mv_flap'), ZINC), ((p.X > 3.5)*p.isp('mv_flap'), OXIDE)): p.put(a*hull, c, .92, .04)
    pod = hull*(q > 1.08)*(q < 2.06)*(p.Y > .9); p.put(pod*step(p.Y, .9, 2.4), (120, 88, 58), .55); p.put(pod*step(p.Y, 1.9, 2.6), (74, 78, 110), .55)                                                      # heat colours over the nozzles
    p.put(hull*(d > 5.35)*(p.Y < 2.3)*(abs(((np.arctan2(p.X, 3.55-p.Y)+.06) % .42)-.21) < .024)*(np.hypot(p.X-4.35, p.Y-.55) > .75), C['orange'], .92, .04); p.put(hull*(p.Y < -2.95), C['orange'], .95, .04); p.put(hull*(q > 5.55)*(p.Y > .9), C['orange'], .95, .04)
    for x, y in ((3.85, -.55), (-3.85, -.55)):                                                                                       # measuring crosses for the test cameras
        c = p.disc(x, y, .26); p.put(c*hull, C['ink'], .95, .04); p.put(c*(((p.X-x)*(p.Y-y)) > 0)*hull, C['black'], .95, .04)
    no = np.hypot(p.X-4.35, p.Y-.55) < .75; p.put(p.ism('mark')*(no | (q < 1)), C['black'], .95); p.panel *= 1-.8*no; p.both('NO STEP', 5.05, 1.3, .11, 0, C['black']); p.mark('EXPERIMENTAL', 3.45, .06, .12, 0, C['black']); p.mark('EXPERIMENTAL', -3.45, .06, .12, 0, C['black']); p.both('HOT', 1.57, 1.76, .16, 0, C['orange'])
    p.glow(p.ism('glow'), C['glow'], .08, .9); p.wear(.6, (196, 196, 190)); p.glass(p.ism('glass')); p.panel *= ~p.ism('glass')
def primer(p): naval.primer(p, [([(2.28, -3), (4.35, -3), (4.35, 1.5), (2.28, 1.5)], False), ([(-.5, -3), (-.98, -3), (-.98, 2.2), (-.5, 2.2)], False), ([(-4.35, -3), (-6.3, -3), (-6.3, 3), (-4.35, 3)], False)], [R4(1.28, 1.86, -.30, 1.35), R4(-1.86, -1.28, -.30, 1.35), [(2.42, -1.35), (3.35, -.95), (3.35, .1), (2.42, .1)], R4(-4.2, -2.45, .05, .52), [(-3.2, -1.05), (-2.4, -1.3), (-2.4, -.3), (-3.2, -.3)], R4(.58, .92, -1.6, .45), R4(4.45, 5.15, .05, .55), R4(-.2, .2, .35, 1.5)], pit=[[(-.26, -2.45), (.26, -2.45), (.40, -1.8), (.34, -.35), (-.34, -.35), (-.40, -1.8)]])
PLATES = [R4(1.16, 1.98, -.55, .85), [(.60, -2.2), (.92, -2.1), (.92, .5), (.60, .5)], [(2.36, -1.55), (3.22, -1.1), (3.22, .54), (2.36, .54)], [(3.30, -1.05), (4.27, -.35), (4.27, .54), (3.30, .54)], R4(1.16, 1.98, 1.62, 2.2)]
TANKS = [(.80, -.9, 1.95, .24)]; TANK_COAT = (METAL2, C['orange'])
PROPS = [('stand', 330, 200, 4.2, -18), ('engine', 400, 640, 30), ('crate', 260, 440, 1.0, 1.6, 6), ('chest', 470, 330, 64), ('stand', 1100, 180, 3.8, 34), ('crate', 1180, 420, 1.0, 1.6, 82, (74, 88, 60)), ('chest', 1010, 560, -34, (52, 74, 88)), ('crate', 1130, 660, 1.0, 1.4, 24), ('engine', 960, 690, -8), ('cable', [(485, 345), (520, 370), (560, 405), (630, 425)]), ('cable', [(995, 545), (960, 510), (970, 470), (935, 440)], (190, 160, 60), .025)]
