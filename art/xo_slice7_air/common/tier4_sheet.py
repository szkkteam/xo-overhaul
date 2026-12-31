"""art/release_review/aircraft_after.png: tier 4 weapons under our planes, icons, projects, MAG and Rail turret on the hulls."""
import json
from PIL import Image, ImageDraw, ImageFont
import loaded as L
R = L.R.parents[1]; UI = R / 'mods/_xo_next/texture/strategy/ui'; V = L.VAN; F = ImageFont.truetype('arial.ttf', 20); BG = (58, 62, 66)
piv = json.load(open(L.R / 'pivots.json')); old = L.weapon
L.weapon = lambda n: Image.open(UI / f'aircraft/equipment/{n}^default^default.png').convert('RGBA') if (UI / f'aircraft/equipment/{n}^default^default.png').exists() else old(n)
S = Image.new('RGB', (2000, 1960), BG); d = ImageDraw.Draw(S)
def put(im, x, y, w, t): im = im.convert('RGBA'); k = w / im.width; im = im.resize((w, round(im.height * k)), Image.LANCZOS); S.paste(im, (x, y), im); d.text((x + 6, y + 4), t, font=F, fill=(240, 236, 220))
for i, (pl, loads, t) in enumerate((('corsair', ('cannon_tier4', 'cannon_tier4', 'missile_tier4', 'missile_tier4'), 'Corsair: Fusion Cannon, Heavy Fusion Missile'), ('lancer', ('torpedo_tier4', 'torpedo_tier4', 'missile_tier4', 'missile_tier4'), 'Lancer: Heavy Fusion Torpedo (Singularity shares it), Missile'), ('lancer', (), 'before: nothing drawn'))):
    put(L.stack(pl, list(zip(loads, piv[pl]))), i * 666, 0, 660, t)
for i, n in enumerate(('missile', 'torpedo')):
    x = i * 1000; put(Image.open(V / f'icon__{n}_tier3.png'), x, 400, 250, 'tier 3'); put(Image.open(V / f'icon__{n}_tier4.png'), x + 260, 440, 230, 'before'); put(Image.open(UI / f'aircraft_weapons/xo_{n}_tier4.png'), x + 490, 400, 280, 'new icon'); put(Image.open(UI / f'engineering/xo_air_{n}_tier4.png'), x + 775, 440, 215, 'project')
for r, g in enumerate(('mag', 'rail')):
    for c, h in enumerate(('', '_xo_hunter', '_xo_scimitar', '_xo_siege')):
        im = Image.open(UI / f'paperdoll/armour/xo_vehicle_cannon_{g}{h}^weapon.png').crop((170, 540, 1090, 1090)); put(im, c * 500, 690 + r * 310, 490, f'{g} turret {h[4:] or "MARS"}')
for c, n in enumerate(('cannon', 'missile', 'torpedo')): put(Image.open(UI / f'aircraft/equipment/{n}_tier4^default^default.png'), c * 666, 1330, 650, f'{n}_tier4 layer'); put(old(f'{n}_tier3'), c * 666, 1560, 650, f'{n}_tier3 (vanilla)')
S = S.crop((0, 0, 2000, 1770)); S.save(R / 'art/release_review/aircraft_after.png')
