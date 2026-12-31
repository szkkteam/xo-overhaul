"""Paint of the XE-19 AWACS: bright, high-visibility orange bands, striped radar disc."""
import naval; from naval import *
HIDE_CONS = ['mv_canopy', 'marks']
WHITE, GREY, COVER, HIGH = (208, 210, 203), (160, 167, 170), (182, 186, 182), (232, 92, 26)
def lines(p):
    h = p.ism('hull', 'hull2', 'mark', 'mark2'); q = abs(p.X); disc = np.hypot(p.X, p.Y-2.05); d = p.isp('mv_radar')*h; w = h*(q > 1.4)*(p.Y < 1.4)*~d.astype(bool)
    p.line([(4.3, -.92), (9.3, -.72)], where=w); p.rivets((4.4, -.84), (9.2, -.64), .22, where=w); p.line([(1.4, -1.0), (3.0, -.95)], where=w)
    for x in (2.2, 4.6, 6.68, 8.0): p.line([(x, -1.7), (x, 0)], where=w); p.rivets((x+.12, -1.2), (x+.12, 0), .2, where=w)
    for y in (-6.6, -4.9, -2.5, -1.9): p.line([(0, y), (1.4, y)], where=h*(q < 1.42))
    p.line([(.85, -5), (.85, -1.6)], where=h); p.rivets((1.0, -4.8), (1.0, -1.7), .22, where=h)
    for r in (1.25, 3.0): p.panel = np.maximum(p.panel, d*(abs(disc-r)*p.pm < 1.8)*1.)
    for x in (1.2, 2.4): p.line([(x, 5.4), (x, 7.8)], where=h*(p.Y > 5.2)*~d.astype(bool))
    for y in (-3.35, -1.75, -.95, .6): p.line([(3.0, y), (4.1, y)], where=h*(q > 2.9)*(q < 4.2))
def coat(p):
    p.base(WHITE, COVER); hull = p.ism('hull', 'hull2'); q = abs(p.X); d = p.isp('mv_radar')*hull; o = hull*~d.astype(bool); disc = np.hypot(p.X, p.Y-2.05); an = np.degrees(np.arctan2(p.X, p.Y-2.05)) % 60
    p.put(o*(q < .52)*(p.Y < -1.5)*(p.Y > -4.9), GREY, .9); p.put(o*(p.Y < -6.45), HIGH, .95); p.put(o*(q > 2.9)*(q < 4.2)*(p.Y < 2.4)*(p.Y > -4.6), GREY, .9)                       # walkway, nose, engine pods
    p.put(d*(disc > 2.75), HIGH, .95); p.put(d*(disc > 2.75)*(abs(an-30) < 7), WHITE, .95); p.put(d*(disc < 1.28)*(disc > .72), GREY, .9)                                  # orange ring with white gaps: seen turning from far away
    wing = o*(p.Y < 1.6)*(q > 4.3); p.put(wing*(q > 8.2)*(q < 9.0), HIGH, .95); p.put(wing*(q > 9.35), HIGH, .95); p.put(wing*(q > 6.0)*(q < 6.35), HIGH, .95); p.put(o*(p.Y > 5.2)*(q > 2.35), HIGH, .95); p.put(o*(p.Y > 5.2)*(q > 1.75)*(q < 2.05), HIGH, .95)
    p.put(o*(q < 1.42)*(abs(p.Y+4.22) < .13)*(q > .5), (178, 36, 26), .9); p.put(p.isp('mv_prop')*p.ism('hull', 'hull2')*(np.hypot(q-3.55, 0) > 1.55), C['yellow'], .95); p.put(p.isp('mv_prop')*p.ism('hull', 'hull2')*(abs(q-3.55) <= 1.55), (44, 46, 50), .95)             # propeller plane, blade tips
    p.put(p.ism('mark')*(np.hypot(p.X-7.4, p.Y+.48) < .8), C['black'], .95); p.mark('XO', 1.12, -3.3, .32, 0, C['black']); p.mark('XO', -1.12, -3.3, .32, 0, C['black']); p.both('PROPELLER', 1.08, -4.75, .15, 0, (178, 36, 26)); p.both('NO STEP', 5.3, .36, .18, 0, C['black']); p.put(p.ism('alien')*p.isp('mv_radar'), (62, 72, 92), 1, .2)
    p.col *= (1+.40*((q < 1.42)*(p.Y < -1.2)*(o > 0)))[..., None]; p.put(np.clip((p.Y-.9)/1.0, 0, 1)*o*(q > 2.9)*(q < 4.2)*(p.Y < 2.3), (70, 62, 56), .75); p.glow(p.ism('glow'), C['glow'], .10, .9); p.wear(.75, (112, 114, 112)); p.glass(p.ism('glass')); p.panel *= ~p.ism('glass')
def primer(p): naval.primer(p, [(R4(4.6, 6.68, -2, 1.2), True), (R4(-1.5, 1.5, -7.6, -6.45), False), ([(1.2, 5.3), (2.4, 5.3), (2.4, 8), (1.2, 8)], True)], [R4(-.48, .48, -4.7, -2.7), R4(3.22, 3.86, -3.2, -1.85), R4(-3.86, -3.22, -3.2, -1.85), R4(6.85, 7.85, -.85, -.1), R4(-6.5, -4.75, -.85, -.1), R4(4.75, 5.8, -.85, -.1), R4(.6, 1.2, -6.1, -5.2), R4(-1.2, -.6, -6.1, -5.2), [(-.9, 2.75), (-2.3, 3.2), (-1.9, 4.2), (-.75, 3.7)], [(.9, .6), (1.9, .2), (2.35, 1.0), (1.2, 1.45)]], a=(152, 156, 112), b=(134, 138, 100), pit=[[(-.62, -6.3), (-.04, -6.3), (-.04, -5.0), (-.62, -5.0)], [(.04, -6.3), (.62, -6.3), (.62, -5.0), (.04, -5.0)]])
PLATES = [R4(.10, .50, -4.75, -2.65), R4(.60, 1.15, -4.0, -1.75), R4(3.12, 3.96, -3.3, -1.8), [(4.35, -1.25), (5.3, -1.2), (5.3, -.1), (4.35, -.1)], R4(3.12, 3.96, -.85, .75)]
TANKS = [(7.35, -2.3, 1.5, .42)]; TANK_COAT = (WHITE, HIGH)
PROPS = [('stand', 1090, 170, 6.0, 30), ('engine', 1160, 640, 60), ('crate', 1200, 380, 1.6, 2.4, 80), ('chest', 1060, 560, -24), ('crate', 1040, 690, 1.4, 2.2, 14, (74, 88, 60)), ('stand', 300, 230, 6.5, 80), ('stand', 420, 660, 5.0, -20), ('chest', 430, 170, 30, (52, 74, 88)), ('crate', 260, 560, 1.6, 2.4, 10), ('engine', 960, 110, 0), ('chest', 910, 720, 8), ('cable', [(1045, 548), (1020, 520), (1030, 470), (985, 440)]), ('cable', [(445, 180), (500, 230), (480, 300), (560, 340)], (190, 160, 60), .06)]
