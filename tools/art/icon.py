#!/usr/bin/env python3
"""Icon helper for Xenonauts 2 mods (Pillow; urllib for the optional API).

  python tools/art/icon.py fit <in.png> <out.png> (--like <vanilla.png> | --size WxH) [--pad 0.06] [--key-bg]
        trim transparent/flat background, scale to fit, centre on a transparent canvas of the target size
  python tools/art/icon.py finish <raw.png> <icon.png> --size 560x224 [--mask <mask.png> --mask-size 96x24] [--fill 0.95]
        raw side render (e.g. blender/icon_render.py) → vanilla-style icon: trim, fit to --fill of the width,
        1 px dark outline, soft black halo (alpha ~31/255 at the edge, fading over ~25 px); optional solid-white silhouette mask
  python tools/art/icon.py sheet <out.png> <png> [<png> ...] [--cell 256]
        contact sheet on a dark background (for agent/human review; Read the result to look at it)
  python tools/art/icon.py info <png> [...]          size, mode, alpha bbox
  python tools/art/icon.py gen "<prompt>" <out.png> [--size 1024x1024] [--quality medium]
        OpenAI image API (env OPENAI_API_KEY), transparent PNG; prompt is prefixed with art/STYLE.txt if present
"""
import argparse
import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]


def parse_size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def key_background(im, tol=24):
    """Make the border colour transparent (for generators that return a flat background)."""
    im = im.convert("RGBA")
    bg = im.getpixel((0, 0))[:3]
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) <= tol:
                px[x, y] = (r, g, b, 0)
    return im


def cmd_fit(a):
    im = Image.open(a.src).convert("RGBA")
    if a.key_bg:
        im = key_background(im)
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    W, H = parse_size(a.size) if a.size else Image.open(a.like).size
    pad = int(min(W, H) * a.pad)
    im.thumbnail((W - 2 * pad, H - 2 * pad), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2), im)
    Path(a.dst).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(a.dst)
    print(f"{a.dst}: {W}x{H}")


def _fit_trimmed(im, W, H, fill, vfill=0.92):
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    sc = min(W * fill / im.width, H * vfill / im.height)
    im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2), im)
    return canvas


def cmd_finish(a):
    raw = Image.open(a.src).convert("RGBA")
    W, H = parse_size(a.size)
    icon = _fit_trimmed(raw, W, H, a.fill)
    alpha = icon.getchannel("A")
    solid = alpha.point(lambda v: 255 if v > 24 else 0)
    outline_a = solid.filter(ImageFilter.MaxFilter(3))                      # 1 px dark outline
    # halo: alpha by pixel distance from the shape, measured on 5 vanilla icons (~31 at the edge, gone after ~25 px)
    halo_a, grown = Image.new("L", (W, H), 0), solid
    for lv in (31, 31, 28, 26, 24, 22, 20, 19, 17, 16, 14, 13, 11, 10, 9, 7, 7, 6, 5, 4, 3, 3, 2, 1, 1):
        grown = grown.filter(ImageFilter.MaxFilter(3))
        halo_a = ImageChops.lighter(halo_a, grown.point(lambda v, lv=lv: lv if v else 0))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out = Image.alpha_composite(out, Image.merge("RGBA", (*[Image.new("L", (W, H), 0)] * 3, halo_a)))
    out = Image.alpha_composite(out, Image.merge("RGBA", (*[Image.new("L", (W, H), 18)] * 3, outline_a)))
    out = Image.alpha_composite(out, icon)
    Path(a.dst).parent.mkdir(parents=True, exist_ok=True)
    out.save(a.dst)
    print(f"{a.dst}: {W}x{H}")
    if a.mask:
        mw, mh = parse_size(a.mask_size)
        m = _fit_trimmed(raw, mw, mh, a.fill, vfill=1.0).getchannel("A").point(lambda v: 255 if v > 96 else 0)
        white = Image.merge("RGBA", (*[Image.new("L", (mw, mh), 255)] * 3, m))
        Path(a.mask).parent.mkdir(parents=True, exist_ok=True)
        white.save(a.mask)
        print(f"{a.mask}: {mw}x{mh}")


def cmd_sheet(a):
    cell = a.cell
    ims = [Image.open(p).convert("RGBA") for p in a.pngs]
    cols = min(4, len(ims))
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * (cell + 18)), (40, 44, 52, 255))
    d = ImageDraw.Draw(sheet)
    for i, (p, im) in enumerate(zip(a.pngs, ims)):
        im.thumbnail((cell - 8, cell - 8))
        x, y = (i % cols) * cell, (i // cols) * (cell + 18)
        sheet.paste(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2), im)
        d.text((x + 4, y + cell + 2), Path(p).name[:34], fill=(220, 220, 220, 255))
    sheet.save(a.out)
    print(a.out)


def cmd_info(a):
    for p in a.pngs:
        im = Image.open(p)
        bb = im.convert("RGBA").getchannel("A").getbbox()
        print(f"{p}: {im.width}x{im.height} {im.mode} alpha-bbox={bb}")


def cmd_gen(a):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("OPENAI_API_KEY not set — use the code-drawn path or ask the user for a key")
    style = ROOT / "art" / "STYLE.txt"
    prompt = (style.read_text(encoding="utf-8").strip() + "\n\n" if style.exists() else "") + a.prompt
    body = json.dumps({"model": a.model, "prompt": prompt, "size": a.size, "quality": a.quality,
                       "background": "transparent", "output_format": "png", "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read())
    Path(a.dst).parent.mkdir(parents=True, exist_ok=True)
    Path(a.dst).write_bytes(base64.b64decode(data["data"][0]["b64_json"]))
    Path(a.dst).with_suffix(".prompt.txt").write_text(prompt, encoding="utf-8")
    print(a.dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("fit"); p.add_argument("src"); p.add_argument("dst")
    g = p.add_mutually_exclusive_group(required=True); g.add_argument("--like"); g.add_argument("--size")
    p.add_argument("--pad", type=float, default=0.06); p.add_argument("--key-bg", action="store_true"); p.set_defaults(fn=cmd_fit)
    p = sp.add_parser("finish"); p.add_argument("src"); p.add_argument("dst"); p.add_argument("--size", required=True)
    p.add_argument("--fill", type=float, default=0.95); p.add_argument("--mask"); p.add_argument("--mask-size", default="96x24")
    p.set_defaults(fn=cmd_finish)
    p = sp.add_parser("sheet"); p.add_argument("out"); p.add_argument("pngs", nargs="+"); p.add_argument("--cell", type=int, default=256)
    p.set_defaults(fn=cmd_sheet)
    p = sp.add_parser("info"); p.add_argument("pngs", nargs="+"); p.set_defaults(fn=cmd_info)
    p = sp.add_parser("gen"); p.add_argument("prompt"); p.add_argument("dst"); p.add_argument("--size", default="1024x1024")
    p.add_argument("--quality", default="medium"); p.add_argument("--model", default="gpt-image-1"); p.set_defaults(fn=cmd_gen)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
