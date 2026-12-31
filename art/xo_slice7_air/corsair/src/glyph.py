"""The Corsair as vanilla draws its planes in the air battle: flat green outline drawing, from the model's own measures.
python src/glyph.py -> tmp/clay/glyph.png (nose up, PX pixels per metre)"""
from pathlib import Path
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union as U
from shapely.affinity import scale as sc
from PIL import Image, ImageDraw
A = Path(__file__).resolve().parents[1]; PX = 80; SS = 3; W, H = 13.0, 11.6; OY = .15          # y up = nose
OUT, LINE, FILL = (52, 224, 130), (36, 146, 86), (28, 62, 45)
P = lambda *p: Polygon([(x, -y) for x, y in p]); both = lambda g: U([g, sc(g, -1, 1, origin=(0, 0))])
pod = P((-.30, -5.0), (.30, -5.0), (.80, -3.5), (1.0, -1.0), (.80, 1.5), (-.80, 1.5), (-1.0, -1.0), (-.80, -3.5))
boom = both(P((1.86, -2.55), (2.74, -2.55), (2.92, -1.9), (2.90, .6), (2.72, 2.8), (2.72, 5.1), (1.90, 5.1), (1.90, 2.8), (1.70, .6), (1.68, -1.9)))
wing = both(P((0, -1.25), (5.78, -1.25), (5.78, .85), (2.3, 1.30), (0, 1.30))); gun = both(P((3.76, -3.95), (4.34, -3.95), (4.34, 1.3), (3.76, 1.3)))
tail = both(P((0, 3.0), (2.0, 3.85), (2.0, 5.0), (0, 4.15))); fin = both(P((2.6, 3.2), (3.3, 3.75), (3.3, 4.75), (2.6, 4.8)))
hub = Point(0, -2.32).buffer(1.02); arms = both(P((.6, 1.2), (1.2, 1.8), (1.2, 2.6), (.6, 2.2)))
sil = U([pod, boom, wing, gun, tail, fin, hub, arms]); t = .30; ln = .17
im = Image.new('RGBA', (int(W*PX*SS), int(H*PX*SS)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = lambda p: ((p[0]+W/2)*PX*SS, (H/2-p[1]+OY)*PX*SS)
def fill(g, c):
    for a in getattr(g, 'geoms', [g]):
        if a.is_empty or a.geom_type != 'Polygon': continue
        l = Image.new('L', im.size, 0); e = ImageDraw.Draw(l); e.polygon([q(p) for p in a.exterior.coords], fill=255)
        for i in a.interiors: e.polygon([q(p) for p in i.coords], fill=0)
        im.paste(Image.new('RGBA', im.size, (*c, 255)), (0, 0), l)
fill(sil, FILL)
line = lambda g: g.boundary.buffer(ln/2, join_style=2)
fill(U([line(boom), line(pod), LineString([(-5.6, -.62), (-2.9, -.72)]).buffer(ln/2), LineString([(5.6, -.62), (2.9, -.72)]).buffer(ln/2), both(LineString([(4.05, 3.6), (4.05, -1.2)]).buffer(.10))]).intersection(sil), LINE)
fill(P((-.18, -3.6), (.18, -3.6), (.62, -2.4), (.60, -1.1), (.46, -.5), (-.46, -.5), (-.60, -1.1), (-.62, -2.4)), LINE)      # canopy
fill(Point(0, -2.32).buffer(.62), OUT); fill(Point(0, -2.32).buffer(.34), FILL)                                          # hub
fill(sil.difference(sil.buffer(-t, join_style=2)), OUT)
im = im.resize((int(W*PX), int(H*PX)), Image.LANCZOS); im.save(A/'tmp/clay/glyph.png'); print(im.size, im.getbbox())
