"""Draws the icons of xo_trauma_kit (2x1 cells) and xo_gas_filter (1x1), 112 px per cell, own work.  python art/xo_slice3_items/draw_icons.py"""
raise SystemExit("superseded by slice3_pictures.py (2026-12-22): this first draft would overwrite the shipped icons")
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter
OUT = Path(__file__).resolve().parents[2] / "mods/_xo_next/texture/groundcombat/ui/item/weapon"
K = 4
random.seed(4)


def shade(im, top=1.18, bottom=0.62):
    """Vertical light falloff plus fine grain inside the shape."""
    px = im.load()
    for y in range(im.height):
        f = top + (bottom - top) * y / im.height
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                n = f + random.uniform(-.05, .05)
                px[x, y] = tuple(min(255, int(c * n)) for c in (r, g, b)) + (a,)
    return im


def finish(im, size, name):
    im = shade(im).resize(size, Image.LANCZOS)
    a = im.getchannel("A")
    halo = a.filter(ImageFilter.GaussianBlur(4)).point(lambda v: v // 3)
    edge = a.filter(ImageFilter.MaxFilter(3))
    base = Image.new("RGBA", size, (0, 0, 0, 0))
    base.putalpha(ImageChops.lighter(halo, edge))
    base.alpha_composite(im)
    OUT.mkdir(parents=True, exist_ok=True)
    base.save(OUT / name)


def kit():
    im = Image.new("RGBA", (224 * K, 112 * K))
    d = ImageDraw.Draw(im)
    r = lambda b, c, rad=0, o=None, w=0: d.rounded_rectangle([v * K for v in b], rad * K, c, o, w * K)
    r((14, 20, 210, 98), (78, 82, 62), 12, (38, 40, 30), 2)          # pouch
    r((14, 20, 210, 52), (94, 98, 74), 12, (38, 40, 30), 2)          # flap
    for x in (40, 168):                                              # straps and buckles
        r((x, 14, x + 16, 102), (50, 50, 44), 2, (28, 28, 24), 1)
        r((x - 4, 54, x + 20, 68), (132, 134, 128), 3, (40, 40, 38), 1)
        r((x + 2, 58, x + 14, 64), (52, 52, 48), 1)
    r((88, 36, 136, 84), (212, 208, 196), 5, (70, 68, 60), 1)        # patch with a red cross
    r((106, 42, 118, 78), (168, 34, 30))
    r((94, 54, 130, 66), (168, 34, 30))
    r((66, 28, 80, 90), (190, 190, 184), 4, (60, 60, 58), 1)         # injector
    r((68, 44, 78, 74), (92, 170, 120), 2)
    r((70, 20, 76, 30), (110, 110, 108), 1)
    for x in range(20, 206, 6):                                      # seam
        d.line([(x * K, 93 * K), ((x + 3) * K, 93 * K)], (120, 124, 98), K)
    finish(im, (224, 112), "xo_trauma_kit.png")


def gas_filter():
    im = Image.new("RGBA", (112 * K, 112 * K))
    d = ImageDraw.Draw(im)
    e = lambda b, c, o=None, w=0: d.ellipse([v * K for v in b], c, o, w * K)
    d.rectangle([12 * K, 44 * K, 100 * K, 74 * K], (66, 74, 66))     # can side
    e((12, 52, 100, 98), (66, 74, 66), (30, 34, 30), 2)
    for x in range(16, 98, 6):
        d.line([(x * K, 50 * K), (x * K, 84 * K)], (46, 52, 46), K)
    d.rectangle([12 * K, 66 * K, 100 * K, 74 * K], (176, 152, 52))   # warning band
    e((12, 20, 100, 68), (98, 108, 98), (34, 38, 34), 2)             # lid
    e((24, 27, 88, 61), (58, 64, 58), (30, 32, 30), 1)
    for i, x in enumerate((36, 47, 58, 69)):                         # inlet holes
        for y in ((36, 44, 52) if i in (1, 2) else (40, 48)):
            e((x, y - 3, x + 7, y + 1), (18, 20, 18))
    finish(im, (112, 112), "xo_gas_filter.png")


kit()
gas_filter()
