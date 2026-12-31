"""Frames from `harridan_rig.py -- render <frames_dir>` -> looping GIFs + contact sheet (Pillow).

python art/xo_enemies/harridan/rig/make_gifs.py <frames_dir> [--out art/xo_enemies/harridan/renders/anim] [--fps 20]
  -> <out>/harridan_<seq>.gif (<= 8 MB each, downscaled if needed; one shared adaptive palette per GIF -> no colour flicker; GIF delays are in 1/100 s,
     so 20 fps = 5 cs and 25 fps = 4 cs are exact; 24 fps is not) and <out>/harridan_anim_sheet.png (one key frame per clip).
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# key frame shown on the sheet (index at 20 fps) and caption
KEY = {"idle": (10, "idle1 (loop)"), "run": (4, "runLtoR + runRtoL"), "fire": (20, "startshoot / aim / shoot x3"),
       "crouch_fire": (40, "lowcov crouch + shoot"), "hit": (14, "hitreact"), "death": (36, "death (rests on its back)"),
       "grenade": (18, "grenade_throw"), "turntable": (40, "idle1, back (turntable)")}


def gif(frames, path, fps, max_mb=8.0, scale=1.0):
    ims = [Image.open(f).convert("RGB") for f in frames]
    if scale < 1:
        ims = [im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS) for im in ims]
    # shared palette from a strip of evenly spaced frames
    pick = ims[:: max(1, len(ims) // 8)]
    strip = Image.new("RGB", (pick[0].width, pick[0].height * len(pick)))
    for i, im in enumerate(pick):
        strip.paste(im, (0, i * im.height))
    pal = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for im in ims]
    q[0].save(path, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0, optimize=True, disposal=1)
    if path.stat().st_size > max_mb * 1e6 and scale > .5:  # too big: shrink 15 % and retry
        return gif(frames, path, fps, max_mb, scale * .85)
    print(f"  {path.name}: {ims[0].width}px", flush=True)
    return path.stat().st_size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "renders/anim"))
    ap.add_argument("--fps", type=float, default=20)
    a = ap.parse_args()
    src, out = Path(a.frames), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seqs = [s for s in KEY if (src / s).is_dir()]
    sizes = {}
    for s in seqs:
        fs = sorted((src / s).glob("f_*.png"))
        sizes[s] = dict(frames=len(fs), seconds=round(len(fs) / a.fps, 2),
                        mb=round(gif(fs, out / f"harridan_{s}.gif", a.fps) / 1e6, 2))
        print(s, sizes[s], flush=True)
    cells = list(seqs)
    cw, cols = 400, 4
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, (cw + 34) * rows + 46), (34, 34, 36))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
        small = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((12, 12), "Harridan on the vanilla Psyon officer skeleton x1.30 - vanilla clips (psyon_officer_rifle*.fbx)",
           fill=(235, 235, 235), font=font)
    for i, s in enumerate(cells):
        fs = sorted((src / s).glob("f_*.png"))
        k, cap = KEY[s]
        im = Image.open(fs[min(k, len(fs) - 1)]).convert("RGB")
        im = im.crop((40, 40, 600, 600)).resize((cw, cw), Image.LANCZOS)
        x, y = (i % cols) * cw, 46 + (i // cols) * (cw + 34)
        sheet.paste(im, (x, y))
        d.text((x + 10, y + cw + 7), f"{s}  -  {cap}", fill=(220, 220, 220), font=small)
    sheet.save(out / "harridan_anim_sheet.png")
    (out / "gifs.json").write_text(json.dumps(sizes, indent=1))
    print("sheet", out / "harridan_anim_sheet.png")


if __name__ == "__main__":
    main()
