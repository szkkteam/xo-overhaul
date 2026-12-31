"""Labelled contact sheets with Pillow (run with normal Python, not Blender).

python make_sheets.py grid OUT.png --cols N [--title T] [--cell 384] IMG[=label] ...
    grid of images, each cropped to its non-background bbox union (same crop for all, keeps relative scale) and
    fitted into square cells.
python make_sheets.py compare OUT.png --left IMG[=label] ... --right IMG[=label] ... [--ltitle T] [--rtitle T]
    two labelled panels side by side (left = reference, right = model).
python make_sheets.py beforeafter OUT.png --before IMG ... --after IMG ...   rows: before / after, same cells.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (38, 38, 40)
FG = (235, 235, 235)


def font(sz):
    for f in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def parse(items):
    out = []
    for it in items:
        p, _, lab = it.partition("=")
        out.append((Path(p), lab or Path(p).stem))
    return out


def fit(im, w, h, pixelated=False):
    im = im.convert("RGB")
    s = min(w / im.width, h / im.height)
    nw, nh = max(1, int(im.width * s)), max(1, int(im.height * s))
    im = im.resize((nw, nh), Image.NEAREST if pixelated else Image.LANCZOS)
    c = Image.new("RGB", (w, h), BG)
    c.paste(im, ((w - nw) // 2, (h - nh) // 2))
    return c


def union_bbox(paths, thr=12):
    box = None
    for p in paths:
        im = Image.open(p).convert("RGB")
        bg = im.getpixel((0, 0))
        diff = Image.eval(im, lambda v: v)  # noqa
        mask = Image.new("L", im.size, 0)
        px, mp = im.load(), mask.load()
        for y in range(0, im.height, 2):
            for x in range(0, im.width, 2):
                r, g, b = px[x, y]
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > thr:
                    mp[x, y] = 255
        bb = mask.getbbox()
        if bb:
            box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    if box:
        pad = 16
        box = (max(0, box[0] - pad), max(0, box[1] - pad), box[2] + pad, box[3] + pad)
    return box


def labelled(im, label, w, h, crop=None, pixelated=False):
    if crop:
        im = im.crop(crop)
    cell = Image.new("RGB", (w, h + 30), BG)
    cell.paste(fit(im, w, h, pixelated), (0, 30))
    ImageDraw.Draw(cell).text((8, 4), label, fill=FG, font=font(18))
    return cell


def grid(out, items, cols, cell, title=None, crop_same=True, pixelated=False):
    crop = union_bbox([p for p, _ in items]) if crop_same else None
    cells = [labelled(Image.open(p), lab, cell, cell, crop, pixelated) for p, lab in items]
    rows = (len(cells) + cols - 1) // cols
    th = 44 if title else 0
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 30) + th), BG)
    if title:
        ImageDraw.Draw(sheet).text((10, 8), title, fill=FG, font=font(24))
    for i, c in enumerate(cells):
        sheet.paste(c, ((i % cols) * cell, th + (i // cols) * (cell + 30)))
    sheet.save(out)
    return sheet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("grid", "compare", "beforeafter"))
    ap.add_argument("out")
    ap.add_argument("items", nargs="*")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--cell", type=int, default=384)
    ap.add_argument("--title")
    ap.add_argument("--left", nargs="*", default=[])
    ap.add_argument("--right", nargs="*", default=[])
    ap.add_argument("--ltitle", default="Reference")
    ap.add_argument("--rtitle", default="Model")
    ap.add_argument("--before", nargs="*", default=[])
    ap.add_argument("--after", nargs="*", default=[])
    ap.add_argument("--pixelated", action="store_true")
    a = ap.parse_intermixed_args()
    tmp = Path(a.out).with_suffix(".part")
    if a.mode == "grid":
        grid(a.out, parse(a.items), a.cols, a.cell, a.title, pixelated=a.pixelated)
    elif a.mode == "beforeafter":
        b, f = parse(a.before), parse(a.after)
        crop = union_bbox([p for p, _ in b + f])
        cells = [[labelled(Image.open(p), "BEFORE  " + l, a.cell, a.cell, crop) for p, l in b],
                 [labelled(Image.open(p), "AFTER  " + l, a.cell, a.cell, crop) for p, l in f]]
        cols = max(len(r) for r in cells)
        sheet = Image.new("RGB", (cols * a.cell, 2 * (a.cell + 30) + 44), BG)
        ImageDraw.Draw(sheet).text((10, 8), a.title or "Review pass: before (top) / after (bottom)", fill=FG, font=font(24))
        for r, row in enumerate(cells):
            for i, c in enumerate(row):
                sheet.paste(c, (i * a.cell, 44 + r * (a.cell + 30)))
        sheet.save(a.out)
    else:  # compare: left panel = reference images (each fitted, pixelated for sprites), right panel = renders
        L, Rr = parse(a.left), parse(a.right)
        cell = a.cell
        lcols = 2
        lrows = (len(L) + lcols - 1) // lcols
        left = Image.new("RGB", (lcols * cell, lrows * (cell + 30) + 44), BG)
        ImageDraw.Draw(left).text((10, 8), a.ltitle, fill=FG, font=font(24))
        for i, (p, l) in enumerate(L):
            im = Image.open(p)
            px = im.width <= 512 and im.height <= 400
            left.paste(labelled(im, l, cell, cell, None, px), ((i % lcols) * cell, 44 + (i // lcols) * (cell + 30)))
        crop = union_bbox([p for p, _ in Rr])
        rcols = 2
        rrows = (len(Rr) + rcols - 1) // rcols
        rc = int(left.height - 44) // max(1, rrows) - 30
        right = Image.new("RGB", (rcols * rc, left.height), BG)
        ImageDraw.Draw(right).text((10, 8), a.rtitle, fill=FG, font=font(24))
        for i, (p, l) in enumerate(Rr):
            right.paste(labelled(Image.open(p), l, rc, rc, crop), ((i % rcols) * rc, 44 + (i // rcols) * (rc + 30)))
        sheet = Image.new("RGB", (left.width + right.width + 8, left.height), (90, 90, 95))
        sheet.paste(left, (0, 0))
        sheet.paste(right, (left.width + 8, 0))
        sheet.save(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    sys.exit(main())
