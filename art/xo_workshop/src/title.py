"""Rebuild the two Steam cover sizes with Python, Pillow and Windows Impact."""

import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = Path("C:/Windows/Fonts/impact.ttf")
S = 3  # supersample the lettering and its bevels
SIZE = (1024 * S, 252 * S)
LANCZOS = Image.Resampling.LANCZOS


def word(text, width, height, tracking):
    font = ImageFont.truetype(str(FONT), 180 * S)
    mask = Image.new("L", (180 * S * len(text), 240 * S))
    draw = ImageDraw.Draw(mask)
    x = 0
    for char in text:
        draw.text((round(x), 0), char, font=font, fill=255)
        x += font.getlength(char) + tracking * S
    return mask.crop(mask.getbbox()).resize((width * S, height * S), LANCZOS)


def gradient(stops):
    strip = Image.new("RGB", (1, SIZE[1]), stops[0][1])
    draw = ImageDraw.Draw(strip)
    for (top, a), (bottom, b) in zip(stops, stops[1:]):
        for y in range(top * S, bottom * S):
            t = (y / S - top) / (bottom - top)
            draw.point((0, y), tuple(round(c + (d - c) * t) for c, d in zip(a, b)))
    draw.line((0, stops[-1][0] * S, 0, SIZE[1]), fill=stops[-1][1])
    return strip.resize(SIZE)


def shifted(mask, dx, dy):
    return ImageChops.offset(mask, round(dx * S), round(dy * S))


def title(sky):
    rng = random.Random(729)
    plate = sky.resize(SIZE, LANCZOS)
    face = Image.new("L", SIZE)
    face.paste(word("XO", 175, 147, 2), (76 * S, 43 * S))
    face.paste(word("OVERHAUL", 658, 122, 5), (290 * S, 56 * S))
    rim = face.filter(ImageFilter.MaxFilter(11))
    base = shifted(rim, 0, 6)
    shadow = shifted(base, 0, 5).filter(ImageFilter.GaussianBlur(8 * S))
    plate.paste((3, 5, 15), mask=shadow)
    heat = base.filter(ImageFilter.GaussianBlur(5 * S))
    plate.paste((255, 79, 10), mask=heat.point(lambda v: v * 0.63))
    plate.paste((47, 19, 16), mask=base)
    for dy, color in [(5, (245, 109, 29)), (4, (98, 36, 11)), (2, (148, 57, 14))]:
        plate.paste(color, mask=shifted(rim, 0, dy))
    plate.paste(gradient([(55, (255, 230, 171)), (128, (255, 145, 46)),
                          (178, (255, 82, 6))]), mask=rim)

    # A cool reflection across the upper face gives way to hot bronze below.
    metal = gradient([(43, (240, 233, 215)), (65, (255, 253, 237)),
                      (106, (235, 222, 194)), (121, (207, 183, 142)),
                      (127, (255, 224, 153)), (153, (255, 185, 71)),
                      (191, (199, 80, 14))])
    grain = Image.frombytes("L", (1024, 252), rng.randbytes(1024 * 252))
    grain = grain.point(lambda v: 116 + v * 0.092).resize(SIZE, LANCZOS)
    metal = ImageChops.add(metal, grain.convert("RGB"), offset=-128)
    # Fine, directional scoring and pits are clipped to the glyphs.
    wear = ImageDraw.Draw(metal, "RGBA")
    for _ in range(1650):
        x, y = rng.randrange(76, 948) * S, rng.randrange(43, 191) * S
        length = rng.choice([1, 2, 3, 5, 9, 18])
        wear.line((x, y, x + length, y - length // 2),
                  (56, 23, 8, rng.randint(20, 115)), width=rng.randint(1, 4))
    plate.paste(metal, mask=face)
    for dx, dy, color in [(-2, -3, (93, 41, 12)), (1.7, 2.7, (255, 255, 235))]:
        edge = ImageChops.subtract(face, shifted(face, dx, dy))
        plate.paste(color, mask=edge.point(lambda v: v * 0.85))

    # Pinpoint glints on the lip of the cast metal.
    for x, y, radius in [(143, 44, 28), (442, 57, 19), (834, 178, 24)]:
        light = Image.new("L", SIZE)
        pen = ImageDraw.Draw(light)
        cx, cy = x * S, y * S
        pen.ellipse((cx-6*S, cy-6*S, cx+6*S, cy+6*S), fill=235)
        light = light.filter(ImageFilter.GaussianBlur(6 * S))
        pen = ImageDraw.Draw(light)
        for r in range(radius * S, 0, -1):
            pen.line((cx-r, cy, cx+r, cy), fill=round(255 * (1-r/(radius*S))), width=3)
        plate = ImageChops.add(plate, Image.merge("RGB", (light, light, light)))
    return plate.resize(sky.size, LANCZOS)


def main():
    with Image.open(ROOT / "raw/preview_a.png") as raw:
        master = raw.convert("RGB").resize((1024, 1024), LANCZOS)
    master.paste(title(master.crop((0, 0, 1024, 252))), (0, 0))
    master.save(ROOT / "preview_master.png")
    master.save(ROOT / "preview_workshop.jpg", quality=95, subsampling=0, optimize=True)
    master.resize((200, 200), LANCZOS).save(ROOT / "preview_200.png")


if __name__ == "__main__":
    main()
