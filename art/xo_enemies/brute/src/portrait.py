"""Chieftain corpse portraits (225x300) from a transparent Unity render, in the vanilla corpse-portrait palette.
python portrait.py <render.png> <out folder>   (render: lowcov_hitreact pose, yaw 140; see docs/design/chieftain-look.md)"""
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter
render, out = sys.argv[1:3]
W, H, K = 225, 300, 4
im = Image.open(render).convert("RGBA")
a = np.asarray(im).astype(float) / 255
a[..., :3] = np.where(a[..., 3:] > 0, a[..., :3] / np.maximum(a[..., 3:], 1e-3), 0).clip(0, 1)  # un-premultiply
im = Image.fromarray((a * 255).astype("uint8"), "RGBA").crop(im.getchannel("A").getbbox())
s = min((W - 8) * K / im.width, (H - 6) * K / im.height)
im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
al = im.getchannel("A")
rgb = np.asarray(im.convert("RGB")).astype(float) / 255
lum = rgb @ [.3, .59, .11]
red = ((rgb[..., 0] > rgb[..., 1] * 1.7) & (lum > .03))[..., None]
rgb = np.where(red, lum[..., None] + (rgb - lum[..., None]) * .82, rgb)          # vanilla's red is duller, slightly cool
rgb = np.where(red, rgb * [.92, .96, 1.08], rgb)
rgb = (rgb.clip(0, 1) ** .92 * 1.05).clip(0, 1)
base = Image.fromarray((rgb * 255).astype("uint8")).filter(ImageFilter.ModeFilter(5))  # painterly
base = ImageEnhance.Contrast(base).enhance(1.02).filter(ImageFilter.UnsharpMask(5, 50, 2))
inner = al.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(3))
base = Image.composite(base, ImageEnhance.Brightness(base).enhance(.28), inner)      # dark contour
fig = base.convert("RGBA"); fig.putalpha(al)
cv = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
pos = ((W * K - im.width) // 2, H * K - im.height - 3 * K)
sh = Image.new("RGBA", cv.size, (0, 0, 0, 0)); m = Image.new("L", cv.size, 0); m.paste(al, (pos[0] + 8, pos[1] + 10))
sh.putalpha(m.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .55)))
stun = Image.alpha_composite(cv, sh)
lay = Image.new("RGBA", cv.size, (0, 0, 0, 0)); lay.paste(fig, pos)
stun = Image.alpha_composite(stun, lay).resize((W, H), Image.LANCZOS)
name = "brute^default^large_powerarmor_helmet^{}^default^default.png"
stun.save(f"{out}/" + name.format("stunned"))


def splats(seed, n, spread, r):
    """Alpha mask of blood: blobs with droplets thrown outwards and short drips."""
    rng = np.random.default_rng(seed)
    m = Image.new("L", (W * K, H * K), 0); d = ImageDraw.Draw(m)
    dot = lambda x, y, q, v=255: d.ellipse([x - q, y - q, x + q, y + q], fill=v)
    for cx, cy in spread[:n]:
        cx, cy = cx * W * K, cy * H * K
        for _ in range(26):
            t, q = rng.uniform(0, 6.28), abs(rng.normal(0, r))
            dot(cx + np.cos(t) * q, cy + np.sin(t) * q, max(2, (r * 1.2 - q) * rng.uniform(.3, .8)))
        for _ in range(34):
            t, q = rng.uniform(0, 6.28), r * rng.uniform(1.2, 4.2)
            dot(cx + np.cos(t) * q, cy + np.sin(t) * q, rng.uniform(1.5, 6))
    return m, d, rng


back, _, _ = splats(3, 5, [(.14, .30), (.88, .36), (.10, .72), (.80, .60), (.30, .20)], 34)
wounds = [(.47, .43), (.60, .56), (.70, .30), (.40, .70)]
front, d, rng = splats(8, 4, wounds, 13)
for x, y in wounds:
    for _ in range(4):                                                                 # drips
        x0, ln, wd = (x + rng.uniform(-.035, .035)) * W * K, rng.uniform(40, 150), rng.uniform(3, 7)
        d.line([x0, y * H * K, x0 + rng.uniform(-5, 5), y * H * K + ln], fill=235, width=int(wd))
blur = lambda m, q: m.filter(ImageFilter.GaussianBlur(q))
tint = lambda m, c, k: (lambda t: (t.putalpha(m.point(lambda v: int(v * k))), t)[1])(Image.new("RGBA", m.size, c + (255,)))
dead = Image.alpha_composite(tint(blur(back, 2), (38, 24, 52), .85), sh)
dead = Image.alpha_composite(dead, lay)
on = lay.getchannel("A")
dead = Image.alpha_composite(dead, tint(ImageChops.multiply(blur(front, 2), on), (38, 16, 42), .82))
holes = Image.new("L", on.size, 0); h = ImageDraw.Draw(holes)
for x, y in wounds:
    x, y = x * W * K, y * H * K; h.ellipse([x - 15, y - 12, x + 15, y + 12], fill=255)
dead = Image.alpha_composite(dead, tint(ImageChops.multiply(blur(holes, 3), on), (92, 20, 34), .9))
dead = Image.alpha_composite(dead, tint(ImageChops.multiply(blur(holes.filter(ImageFilter.MinFilter(13)), 2), on), (10, 4, 8), 1))
dead.resize((W, H), Image.LANCZOS).save(f"{out}/" + name.format("dead"))
