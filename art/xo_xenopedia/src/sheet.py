"""renders/sheet.png: old page beside the new one, in the order of what the player cares about; machines also in the hangar. Checks every page."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; sys.path.insert(0, str(H / 'src')); from pages import P; OLD = R / 'mods/_xo_slice9b/texture/strategy/ui/research'
F, B = ImageFont.truetype('arialbd.ttf', 15), ImageFont.truetype('arialbd.ttf', 24); w, h = 176, 205; N = [n for n in P]; bad = 0
hang = [n for n in N if (H / 'hangar' / f'{n}.png').exists()]; rest = [n for n in N if n not in hang]
for n in N: s = Image.open(H / 'pages' / f'{n}.png'); bad += s.size != (1500, 1750) or s.mode != 'RGB'
def old(n): p = OLD / f'xo_page_{n[3:]}.png'; return Image.open(p).convert('RGB') if p.exists() else Image.new('RGB', (750, 876), (30, 30, 34))
c3, c2 = 4, 6; H1 = -(-len(hang) // c3) * (h + 24); H2 = -(-len(rest) // c2) * (h + 24); S = Image.new('RGB', (12 * (w + 4) + 60, H1 + H2 + 90), (24, 25, 30)); d = ImageDraw.Draw(S)
d.text((8, 6), 'Our machines: old page | new page | the same in the hangar of the game\'s own vehicle pages (choice)', font=B, fill='white'); d.text((8, H1 + 46), 'Enemies, armours, equipment: old page | new page', font=B, fill='white')
def row(L, c, k, y0, fs):
    for i, n in enumerate(L):
        x = i % c * (k * (w + 4) + (60 // c)) + 4; y = y0 + i // c * (h + 24); d.text((x, y), n[3:], font=F, fill=(255, 210, 120)); [S.paste(f(n).resize((w, h), Image.LANCZOS), (x + j * (w + 2), y + 19)) for j, f in enumerate(fs)]
new = lambda n: Image.open(H / 'pages' / f'{n}.png'); row(hang, c3, 3, 38, [old, new, lambda n: Image.open(H / 'hangar' / f'{n}.png').convert('RGB')]); row(rest, c2, 2, H1 + 80, [old, new])
S.save(H / 'renders/sheet.png'); print(S.size, len(N), 'pages, bad', bad)
