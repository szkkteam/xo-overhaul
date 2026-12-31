"""Writes only the picture field (PortraitAndPaperdollLayers) of the xo armour templates and Jackal's looks.json entry.
Everything else in those files belongs to others; each file is read right before it is written.

  python link.py [name ...]
"""
import glob, json, os, re, sys

ROOT = 'C:/workspace/xenonauts-mods/mods/_xo_next/'
TPL = ROOT + 'template/groundcombat/item/armour/human/xenonaut/xo_%s.json'
UI = ROOT + 'texture/strategy/ui/'
SUITS = {'jackal': 'combat', 'buzzard': 'warden', 'direwolf': 'guardian', 'alphawolf': 'guardian',
         'ripper': 'colossus', 'devastator': 'colossus', 'sentinel': 'exosuit', 'warder': 'exosuit',
         'paragon': 'exosuit', 'fox': 'tactical'}


def files(sub, key, gender):
    found = {}
    for g in ('default', gender):
        for f in glob.glob(UI + sub + '/' + key + '^' + g + '^*.png'):
            found[f.split('^')[-1]] = 'ST-::-ui/' + sub + '/' + os.path.basename(f)
    return [found[k] for k in sorted(found)]


def keys(name, sub):
    """extra_armour first: the first matching key wins, and a key without modules matches everything"""
    out = []
    female = glob.glob(UI + sub + '/xo_' + name + '*^female^*.png')
    for mods, key in ((['extra_armour'], 'xo_' + name + '_extra_armour'), ([], 'xo_' + name)):
        for g in (['female', 'default'] if female else ['default']):
            images = files(sub, key, g)
            if images:
                out.append({'Filename': None, 'armor': SUITS[name], 'modules': mods, 'gender': g, 'images': images})
    return out


def save(path, data, raw):
    indent = 1 if '\n' in raw.strip() else None
    text = json.dumps(data, indent=indent, ensure_ascii=False, separators=None if indent else (',', ':'))
    bom = '﻿' if raw.startswith('﻿') else ''
    nl = '\r\n' if '\r\n' in raw else '\n'
    with open(path, 'w', encoding='utf-8', newline=nl) as f:
        f.write(bom + text + ('\n' if raw.endswith('\n') else ''))


def link(name):
    path = TPL % name
    raw = open(path, encoding='utf-8', newline='').read()
    data = json.loads(raw.lstrip('﻿'))
    comps = data['asset']['_components']
    old = next((c for c in comps if c['$t'] == 'PortraitAndPaperdollLayers'), None)
    if name == 'fox':
        assert old, 'fox lost its component'
        old['Paperdoll'] = [{'Filename': None, 'armor': 'tactical', 'modules': [], 'gender': g,
                             'images': ['ST-::-ui/paperdoll/armour/xo_fox^default^armour_mask.png',
                                        'ST-::-ui/paperdoll/armour/xo_fox^%s^helmet.png' % g]} for g in ('male', 'female')]
        for k in old['Portrait']:
            if k['gender'] in ('male', 'female'):
                k['images'] = ['ST-::-ui/portraits/torso/xo_fox^%s^torso.png' % k['gender']]
    else:
        new = {'Portrait': keys(name, 'portraits/torso'), 'Paperdoll': keys(name, 'paperdoll/armour'),
               '$t': 'PortraitAndPaperdollLayers'}
        assert new['Portrait'] and new['Paperdoll'], name
        if old:
            old.update(new)
        else:
            comps.append(new)
    save(path, data, raw)
    print('linked', name)


def jackal_look():
    path = ROOT + 'assembly/common/looks.json'
    raw = open(path, encoding='utf-8', newline='').read()
    template = 'item/armour/human/xenonaut/xo_jackal'
    if template in raw:
        return
    entry = json.dumps({'template': template, 'textures': {'xenonaut_combat': {
        '_MainTex': 'actor/combatant/human/xo_jackal/xo_jackal_combat_clr.png'}}})
    # one line in front of Fox's, so the rest of the file stays byte for byte as its other writers left it
    m = re.search(r'^([ \t]*)\{[^\n]*"item/armour/human/xenonaut/xo_fox"', raw, re.M)
    if m:
        raw = raw[:m.start()] + m.group(1) + entry + ',\n' + raw[m.start():]
    else:
        m = re.search(r'"material"\s*:\s*\[', raw)
        raw = raw[:m.end()] + '\n    ' + entry + ',' + raw[m.end():]
    json.loads(raw.lstrip('﻿'))
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(raw)
    print('looks.json: jackal added')


if __name__ == '__main__':
    for n in sys.argv[1:] or list(SUITS):
        link(n)
        if n == 'jackal':
            jackal_look()
