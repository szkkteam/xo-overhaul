"""Copy the finished slice 6 paint into a mod and write the looks table for the C# engineer:
python art/xo_slice6_units/src/install6.py mods/_xo_next"""
import shutil, sys, json
from pathlib import Path
A = Path(__file__).resolve().parents[1]; MOD = Path(sys.argv[1]); T = MOD/'texture/groundcombat'
TANK = 'mechanical/xo_'
# textures folder -> (template, folder in the mod, extra look fields)
LOOKS = {
 'hunter': ('item/armour/mechanical/xenonaut/xo_hunter', 'mechanical/xo_hunter', {'armour': 'xo_hunter', 'base': 'mars_steel', 'body': 'mechanical/xenonaut/mars_steel', 'scale': 0.9, 'scaleHeld': True}),
 'scimitar': ('item/armour/mechanical/xenonaut/xo_scimitar', 'mechanical/xo_scimitar', {'armour': 'xo_scimitar', 'base': 'mars_steel', 'body': 'mechanical/xenonaut/mars_steel_extra_armour'}),
 'siege': ('item/armour/mechanical/xenonaut/xo_siege', 'mechanical/xo_siege', {'armour': 'xo_siege', 'base': 'mars_steel', 'body': 'mechanical/xenonaut/mars_steel_extra_armour', 'scale': 1.2, 'scaleHeld': True}),
 'spiritwolf': ('item/armour/mechanical/xenonaut/xo_spiritwolf', 'mechanical/xo_spiritwolf', {'armour': 'xo_spiritwolf', 'base': 'mars_steel', 'body': 'andron/default/andron_tier3', 'scale': 1.2}),
 'timberwolf': ('item/armour/mechanical/xenonaut/xo_timberwolf', 'mechanical/xo_timberwolf', {'armour': 'xo_timberwolf', 'base': 'mars_steel', 'body': 'andron/default/andron_tier2_large', 'scale': 1.3}),
 'goliath': ('item/armour/xo_goliath', 'drone/xo_goliath', {'corpse': 'xo_goliath', 'scale': 1.35, 'scaleHeld': True}),
 'walker': ('item/armour/xo_walker', 'andron/xo_walker', {'corpse': 'xo_walker', 'scale': 1.45})}
PROP = (('_em', '_EmissionMap'), ('_spec', '_SpecGlossMap'))
def put(folder, rel):
    out = {}
    for f in sorted((A/'textures'/folder).glob('*.png')):
        mat, prop = f.stem, '_MainTex'
        for end, p in PROP:
            if f.stem.endswith(end): mat, prop = f.stem[:-len(end)], p
        d = T/rel/f.name; d.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, d)
        out.setdefault(mat, {})[prop] = f'{rel}/{f.name}'
    return out
looks = {}
for unit, (template, sub, extra) in LOOKS.items():
    looks[unit] = dict(template=template, **extra, textures=put(unit, f'actor/combatant/{sub}'))
looks['lance'] = dict(template='item/weapon/alien_lance', textures=put('lance', 'item/weapon/alien/lance'))
(A/'looks_slice6.json').write_text(json.dumps({'body': [looks[u] for u in ('hunter', 'scimitar', 'siege', 'spiritwolf', 'timberwolf')],
    'material': [looks['goliath'], looks['walker']], 'gun': [looks['lance']]}, indent=2))
md = ['# Art: slice 6 paint (unit artist)', '',
      'Textures are installed under `mods/_xo_next/texture/groundcombat/`. Ready-made `looks.json` entries: `art/xo_slice6_units/looks_slice6.json`',
      '(append `body`, `material` and `gun` to the same lists; `src/install6.py` writes it). Review: `art/xo_slice6_units/renders/final_sheet.png`.', '',
      '| ArmorID / gun | list | body prefab | scale | material (property: path) |', '|---|---|---|---|---|']
for unit, l in looks.items():
    name = l['template'].rsplit('/', 1)[1]; kind = 'gun' if unit == 'lance' else 'material' if 'corpse' in l else 'body'
    cell = '<br>'.join(f'{m} ({", ".join(p)}): `{Path(next(iter(p.values()))).parent.as_posix()}/`' for m, p in l['textures'].items())
    md.append(f"| `{name}` | {kind} | {l.get('body', 'vanilla (keeps its ArmorID)' if kind == 'material' else '-')} | {l.get('scale', 1.0)}{' + held' if l.get('scaleHeld') else ''} | {cell} |")
md += ['', 'File name = `<material>.png` (`_MainTex`), `<material>_em.png` (`_EmissionMap`), `<material>_spec.png` (`_SpecGlossMap`).', '',
       '- Turret materials are in the tank looks: Looks repaints held items too, so each hull colours its own turret and vanilla M.A.R.S. stays.',
       '  A turret swapped to the other hand during a battle is repainted only if Looks dresses the actor again: check in game.',
       '- Held items listed but not on the actor are skipped, so all turret materials are in every tank look.',
       '- Goliath: its shell is a held item (the body textures cover it). The glow maps of the drone are pure blue on purpose (its glow colour is green-tinted).',
       '- Lance: the colour is in the specular map, so `_SpecGlossMap` is required.',
       '- Walker gun (`xo_walker_cannon`, fusion LMG model) is coloured by the Walker look.']
(A.parents[1]/'docs/design/slice-6-handoff/art-units.md').write_text('\n'.join(md)+'\n')
print(sum(len(l['textures']) for l in looks.values()), 'materials installed')
