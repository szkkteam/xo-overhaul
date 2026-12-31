"""Harridan reference-vs-model sheet (Pillow). Left: X1 sprites x3 + autopsy + analysis art. Right: final renders.

python art/xo_enemies/harridan/src/compare_sheet.py [--renders renders/v2] [--out renders/harridan_vs_reference.png]
(paths relative to art/xo_enemies/harridan). Reference art is personal-use only: the sheet stays in art/, never ships.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from make_sheets import BG, FG, font, union_bbox

H = Path(__file__).resolve().parents[1]
REF = H.parents[1] / "_reference/harridan"
SPRITE_LABELS = ["HarridanWarrior", "Hsol (teal)", "Hwar", "Heli (elite)", "Hoff (officer)"]


def fit(im, w, h, nearest=False):
    s = min(w / im.width, h / im.height)
    return im.convert("RGB").resize((int(im.width * s), int(im.height * s)), Image.NEAREST if nearest else Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--renders", default="renders/v2")
    ap.add_argument("--out", default="renders/harridan_vs_reference.png")
    a = ap.parse_args()
    rd = H / a.renders
    L_W = 1800
    sprites = Image.open(REF / "_sprites_x3.png").convert("RGB")  # 1800x360, 5 sprites
    autopsy = fit(Image.open(REF / "Harridanautopsy.png"), 890, 560)
    analysis = fit(Image.open(REF / "Analysis_harridan.png"), 890, 560)
    left_h = 50 + 30 + sprites.height + 30 + max(autopsy.height, analysis.height) + 10
    left = Image.new("RGB", (L_W, left_h), BG)
    d = ImageDraw.Draw(left)
    d.text((12, 10), "X1 Harridan reference (battlefield sprites x3, autopsy, analysis; personal use only)", fill=FG, font=font(26))
    y = 50
    for i, lab in enumerate(SPRITE_LABELS):
        d.text((i * 360 + 12, y), lab, fill=FG, font=font(18))
    left.paste(sprites, (0, y + 30))
    y += 30 + sprites.height + 8
    d.text((12, y), "Autopsy (body + helmet cutaway)", fill=FG, font=font(18))
    d.text((910, y), "Analysis picture", fill=FG, font=font(18))
    left.paste(autopsy, (0, y + 24))
    left.paste(analysis, (910, y + 24))

    views = [("harridan_textured_34front.png", "3/4 front"), ("harridan_textured_back.png", "back"),
             ("harridan_matte_34front.png", "3/4 front, matte")]
    paths = [rd / f for f, _ in views]
    crop = union_bbox(paths)
    cell_h = left_h - 50 - 30
    ims = [Image.open(p).convert("RGB").crop(crop) for p in paths]
    ims = [fit(im, 10_000, cell_h) for im in ims]
    r_w = sum(im.width for im in ims) + 12 * (len(ims) + 1)
    right = Image.new("RGB", (r_w, left_h), BG)
    dr = ImageDraw.Draw(right)
    dr.text((12, 10), "Harridan for X2 (final, after Codex review): 19.4k tris, 1.70 m helmet top", fill=FG, font=font(26))
    x = 12
    for im, (_, lab) in zip(ims, views):
        dr.text((x, 50), lab, fill=FG, font=font(18))
        right.paste(im, (x, 80))
        x += im.width + 12
    sheet = Image.new("RGB", (L_W + 8 + r_w, left_h), (90, 90, 95))
    sheet.paste(left, (0, 0))
    sheet.paste(right, (L_W + 8, 0))
    out = H / a.out
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
