"""Hangar picture as the game stacks it: weapon layers (vanilla's or ours) under the plane, then the body, engine, armour, tanks. Only for our own sheets and to find PaperDollPivot values."""
import json
from PIL import Image
from pathlib import Path
R = Path(__file__).resolve().parents[1]; VAN = R/'common/tmp/vanilla'; W, H = 1536, 864
def fit(plane): return json.load(open(R/plane/'tmp/pass/fit.json'))
def pivot(plane, x, y): f = fit(plane); return round((f['cx']-(y-f['mid_y'])*f['px_per_m'])/W, 4), round(1-(f['cy']-(x-f['mid_x'])*f['px_per_m'])/H, 4)      # share of the canvas from the lower left
def weapon(n): p = R.parent/f'xo_slice7_icons/icons/{n}^default^default.png'; p = p if p.exists() else VAN/f'equipment__{n}~default~default.png'; return Image.open(p).convert('RGBA')
def stack(plane, loads=(), extra=()):      # loads = [(weapon id, pivot)]
    S = 'xo_'+plane; X = R/plane/'export/texture/strategy/ui/aircraft'; o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for n, (u, v) in loads: w = weapon(n); o.alpha_composite(w, (max(0, round(u*W-w.width/2)), max(0, round((1-v)*H-w.height/2))))
    o.alpha_composite(Image.open(X/f'portrait/normal/{S}.png').convert('RGBA')); [o.alpha_composite(Image.open(X/f'equipment/{e}.png').convert('RGBA')) for e in extra]; return o
