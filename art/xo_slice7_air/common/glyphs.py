"""Battle drawings of the planes in vanilla's outline style, from the models' own measures (metres, x = left/right, y = -front).
python common/glyphs.py -> <plane>/tmp/clay/glyph.png, sizes.json. OUT .. line width and colours as in vanilla."""
import json, math
from pathlib import Path
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union as U
from shapely.affinity import scale as sc
from PIL import Image, ImageDraw
R = Path(__file__).resolve().parents[1]; OUT, LINE, FILL = (52, 224, 130), (36, 146, 86), (28, 62, 45); PXU = 2000; SS = 2          # pixels per battle unit
P = lambda *p: Polygon([(x, -y) for x, y in p]); both = lambda g: U([g, sc(g, -1, 1, origin=(0, 0))]); L = lambda *p: LineString([(x, -y) for x, y in p]); C = lambda x, y, r: Point(x, -y).buffer(r, 48); bar = lambda x0, x1, y0, y1: P((x0, y0), (x1, y0), (x1, y1), (x0, y1))
def tube(x, y0, y1, r): return both(P((x-r, y0+r*1.3), (x-r*.45, y0), (x+r*.45, y0), (x+r, y0+r*1.3), (x+r, y1), (x-r, y1)))
spine = both(P((0, -8.0), (.34, -7.7), (.80, -4.6), (.84, 7.1), (.55, 7.6), (0, 7.6))); vtail = both(P((.6, 5.0), (1.75, 6.05), (1.75, 7.2), (.6, 6.9))); cockpit = both(P((0, -5.9), (.36, -5.3), (.46, -4.2), (.40, -3.1), (0, -3.1)))
Z = [i*.35 for i in range(19)]; zf = [(x, 3.55-math.sqrt(6.7**2-x*x)*.97) for x in Z]
PL = {
 'lancer': dict(u=.0385, sil=[spine, vtail, both(P((.5, 2.0), (4.3, 3.45), (4.3, 5.4), (.5, 5.3))), tube(1.62, -5.9, 5.3, .44), tube(2.96, -4.7, 6.3, .44), both(bar(.5, 3.0, -2.75, -1.85)), both(bar(.5, 3.0, .7, 1.5))],
                line=[both(L((1.62, -3.9), (1.62, 1.9))), both(L((2.96, -2.8), (2.96, 2.4))), both(L((.84, 4.5), (4.2, 4.6)))], bright=[cockpit], dot=[C(0, 2.55, .45)]),
 'merlin': dict(u=.0385, sil=[spine, vtail, both(P((.4, -3.75), (5.5, -3.2), (5.5, -1.55), (.4, -1.25))), both(P((.4, 2.8), (6.7, 4.1), (6.7, 6.0), (.4, 5.8))), tube(1.66, -4.7, 5.0, .42), both(bar(2.42, 3.26, -3, 5)), both(bar(4.02, 4.86, -3, 5))],
                line=[both(L((x, -1.0), (x, 3.0))) for x in (1.66, 2.84, 4.44)]+[both(L((.84, 5.0), (6.5, 5.2))), both(L((.84, -2.4), (5.3, -2.35)))], bright=[cockpit], dot=[C(0, 2.55, .45)]),
 'contrail': dict(u=.0420, sil=[both(P((0, -6.7), (.45, -5.6), (.95, -3), (1.45, -.8), (1.55, 3.4), (1.25, 5.9), (.35, 5.9), (0, 5.2))), both(P((1.1, 1.1), (5.95, -3.75), (6.5, -4.0), (6.5, -2.1), (6.15, -1.95), (1.3, 5.2))), both(P((.6, -3.6), (2.45, -2.95), (2.45, -1.95), (.6, -1.85))), both(P((1.0, 3.1), (2.1, 4.4), (2.1, 5.7), (1.0, 5.4)))],
                line=[both(L((1.4, 2.9), (6.1, -2.8))), both(L((1.05, -1), (1.05, 5)))], bright=[both(P((0, -4.9), (.38, -4.1), (.5, -3), (.36, -1.9), (0, -1.9)))], glow=[both(P((0, -1.5), (.19, -1.5), (.17, 5.0), (0, 5.0)))]),
 'z1': dict(u=.0430, sil=[both(P(*zf, (6.55, 4.1), (3.5, 1.75), (2.15, 3.15), (1.05, 3.15), (0, 2.1))), both(P((0, -4.0), (.35, -3.7), (.75, -2.7), (.75, 0), (0, 0)))],
                line=[both(L(*[(x*.86, y+.80) for x, y in zf])), both(L((1.05, 3.1), (1.05, -.9), (2.05, -.9), (2.05, 3.1)))], bright=[both(P((0, -2.9), (.36, -2.3), (.46, -1.3), (.28, -.1), (0, -.1)))]),
 'awacs': dict(u=.0345, sil=[both(P((0, -7.4), (.6, -7.1), (1.38, -5.2), (1.40, 3.5), (.7, 7.0), (0, 7.7))), both(P((1, -1.75), (9.4, -1.2), (10.0, -.95), (10.0, .75), (1, 1.05))), both(P((2.95, -4.1), (3.2, -4.75), (3.9, -4.75), (4.15, -4.1), (4.15, 1.2), (3.55, 2.2), (2.95, 1.2))), both(bar(1.65, 5.45, -4.5, -4.05)), both(P((.2, 5.0), (3.4, 6.2), (3.4, 7.9), (.2, 7.3))), C(0, 2.05, 3.42)],
                line=[both(L((4.3, .1), (9.7, .1)))]+[L((2.6*math.cos(a), 2.05+2.6*math.sin(a)), (-2.6*math.cos(a), 2.05-2.6*math.sin(a))) for a in (0, math.pi/3, 2*math.pi/3)], bright=[both(P((0, -6.5), (.5, -6.5), (.72, -5.4), (.65, -4.9), (0, -4.9)))], ring=[C(0, 2.05, 3.42)], dot=[C(0, 2.05, .75)]),
}
def draw(d):
    s = U(d['sil']).buffer(0); u = d['u']; t, ln = .0125/u, .0072/u; x0, y0, x1, y1 = s.bounds; m = .1; k = PXU*u*SS; W, H = int((x1-x0+2*m)*k), int((y1-y0+2*m)*k); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); q = lambda p: ((p[0]-x0+m)*k, (y1+m-p[1])*k)
    def fill(g, c):
        for a in getattr(g, 'geoms', [g]):
            if a.is_empty or a.geom_type != 'Polygon': continue
            l = Image.new('L', im.size, 0); e = ImageDraw.Draw(l); e.polygon([q(p) for p in a.exterior.coords], fill=255); [e.polygon([q(p) for p in i.coords], fill=0) for i in a.interiors]; im.paste(Image.new('RGBA', im.size, (*c, 255)), (0, 0), l)
    fill(s, FILL); fill(U([a.buffer(ln/2) for a in d['line']]).intersection(s), LINE)
    if 'ring' in d: g = U(d['ring']); fill(g, FILL); fill(U([a.buffer(ln/2) for a in d['line'][1:]]).intersection(g), LINE)
    for a in d['bright']: fill(a, LINE)
    for a in d.get('glow', []): fill(a, OUT)
    for a in d.get('dot', []): fill(a, OUT); fill(a.buffer(-ln*.8), FILL)
    fill(s.difference(s.buffer(-t, join_style=2)), OUT)
    for a in d.get('ring', []): fill(a.difference(a.buffer(-t*.8)), OUT)
    return im.resize((W//SS, H//SS), Image.LANCZOS), [round((x1-x0)*u, 3), round((y1-y0)*u, 3)]
S = {'corsair': [.475, .416]}
for n, d in PL.items(): im, S[n] = draw(d); (R/n/'tmp/clay').mkdir(parents=True, exist_ok=True); im.save(R/n/'tmp/clay/glyph.png'); print(n, im.size, S[n])
json.dump(S, open(R/'common/sizes.json', 'w'))
