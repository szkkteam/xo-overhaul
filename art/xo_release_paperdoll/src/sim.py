"""Composites the soldier screen the way the game does (vanilla ArmorID layers, then the item's images, stably
sorted by suffix) from the picture fields actually written in the mod's templates.

  python sim.py out.png name [name ...]      columns: vanilla doll, mod doll, vanilla portrait, mod portrait
  add --extra for the extra_armour module, --female for the female keys
"""
import glob, json, os, sys
from PIL import Image, ImageChops, ImageDraw

ROOT = 'C:/workspace/xenonauts-mods/'
VAN = ROOT + 'art/xo_release_paperdoll/tmp/texture/strategy/ui/'
MOD = ROOT + 'mods/_xo_next/texture/strategy/ui/'
ORDER = ["jetpack_back", "back", "collar", "head", "torso", "armour", "jetpack_straps", "facial_hair", "front",
         "armour_mask", "bodysuit_mask", "bodysuit", "helmet", "rebreather", "visor", "weapon"]


def suffix(f):
    n = os.path.basename(f)[:-4]
    return next((i for i, s in enumerate(ORDER) if n.endswith(s)), -1)


def resolve(ref):
    rel = ref.split('-::-ui/')[1]
    return MOD + rel if os.path.exists(MOD + rel) else VAN + rel


def lookup(sub, key, gender):
    """files of one key, per suffix the gender file else the default one"""
    found = {}
    for g in ('default', gender):
        for f in glob.glob(VAN + sub + '/' + key + '^' + g + '^*.png'):
            found[f.split('^')[-1]] = f
    return list(found.values())


def picture(template, field, extra, gender, ours=True):
    comps = {c['$t']: c for c in template['asset']['_components']}
    armour = comps['ArmorID']['$content']
    sub = 'paperdoll/armour' if field == 'Paperdoll' else 'portraits/torso'
    base = (lookup(sub, armour + '_extra_armour', gender) if extra else []) or lookup(sub, armour, gender)
    files = base[:]
    if ours:
        for k in comps.get('PortraitAndPaperdollLayers', {}).get(field, []):
            if k['armor'] in (armour, 'default') and k['gender'] in (gender, 'default') and \
                    all(m == 'extra_armour' and extra for m in k['modules']):
                files += [resolve(r) for r in k['images']]
                break
    files.sort(key=suffix)
    ims = [(f, Image.open(f).convert('RGBA')) for f in files]
    size = (max(i.width for _, i in ims), max(i.height for _, i in ims))  # SpriteMerger: largest canvas
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    for f, layer in ims:
        if layer.size != size:
            layer = layer.resize(size)
        if f[:-4].endswith('mask'):
            out.putalpha(ImageChops.multiply(out.getchannel('A'), ImageChops.invert(layer.getchannel('A'))))
        else:
            out.alpha_composite(layer)
    return out


def template(name):
    p = ROOT + 'mods/_xo_next/template/groundcombat/item/armour/human/xenonaut/xo_' + name + '.json'
    return json.load(open(p, encoding='utf-8-sig'))


def sheet(names, out, extra=False, female=False, per_row=2):
    g = 'female' if female else 'male'
    W, H = 300 * 2 + 300 * 2, 470
    rows = (len(names) + per_row - 1) // per_row
    S = Image.new('RGBA', (W * per_row, H * rows), (92, 94, 104, 255))
    d = ImageDraw.Draw(S)
    for n, name in enumerate(names):
        x, y = (n % per_row) * W, (n // per_row) * H
        t = template(name)
        for i, ours in enumerate((False, True)):
            doll = picture(t, 'Paperdoll', extra, g, ours).crop((300, 0, 1200, 1900)).resize((216, 456))
            S.alpha_composite(doll, (x + i * 216, y + 14))
            por = picture(t, 'Portrait', extra, g, ours).resize((380, 380))
            por = por.crop((0, 0, 380, 380))
            small = por.resize((300, 300))
            S.alpha_composite(small.crop((0, 90, 300, 300)), (x + 440, y + 20 + i * 225))
        d.text((x + 4, y + 2), name + '  before', fill='yellow')
        d.text((x + 220, y + 2), name + '  after', fill='yellow')
        d.line([(x + W - 2, y), (x + W - 2, y + H)], fill='black', width=3)
        d.line([(x, y + H - 2), (x + W, y + H - 2)], fill='black', width=3)
    S.crop((0, 0, W * per_row, H * rows)).save(out)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    sheet(a[1:], a[0], '--extra' in sys.argv, '--female' in sys.argv)
