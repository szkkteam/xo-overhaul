# Art: slice 8 units (field officers)

## The list (from the enemies agent)
The field officer calls the alien lance (spec amendment 25). The player sees no names in battle, so **his body must tell**: vanilla officer body, 1.12 times as tall, violet markings. One texture per species. Sources in `art/xo_slice8_officers/`.

| | Psyon | Sebillian | Wraith |
|---|---|---|---|
| Unit (actor) | `psyon/default/alpha` | `sebillian/default/alpha` | `wraith/default/alpha` |
| Armour, early / late | `xo_field_officer_psyon` / `…_psyon_late` | `xo_field_officer_sebillian` / `…_sebillian_late` | `xo_field_officer_wraith` / `…_wraith_late` |
| Vanilla body (`ArmorID`, stays) | `psyon_armour_heavy_purple` | `small_medium_helmet` | `wraith_officer` |
| Material to repaint | `psyon_large_mediumarmour_purple` **and** `psyon_large_armoured_helmet_purple` (both use the same picture) | `alb_armour` | `wraith_light_mat` |
| Start from (`_MainTex`) | `psyon/officer/psyon_officer_mediumarmour_color_purple.png`, 2048 | `sebillian/erik/alb_armour.png`, 4096 | `wraith/wraith_armour_alb.png`, 4096 |
| Leave alone | `psyon_large_purple` (body) | `alb_skin_jumpsuit_noarms`; `alb_helmet` only if the helmet looks foreign | `blackjumpsuit_mat` (has the glow map) |
| Vanilla colour | **plates already purple** | blue-grey steel | dark green |
| He stands among | red warriors, purple officers | the same grey steel | the same green |

Read from the vanilla prefabs, only the parts that are switched on. Vanilla paths are under `texture/groundcombat/actor/combatant/`; export with `tools/art/unity_extract.py textures <name>`.

- **Psyon is the hard one:** violet on purple does not show, and he stands next to vanilla officers in that purple. Suggestion for all three: near-black plates with broad, bright violet bands on shoulders, chest and helmet. The same scheme three times is one face to learn.
- Sebillian and Wraith officers are the warrior plus a helmet, with the same armour picture: there the paint does nearly all the work.
- Keep him apart from the Psion Master, who is white and violet (`art/xo_slice5_units/`), and take the violet of the lance (`art/xo_slice6_units/`).
- Plan markings for the battle camera: 15 mm wide at least (`docs/art-pipeline.md`).
- The Psyon picture also holds head and hands: keep them.
- Paint only, no glow: none of these armour materials has a glow map.
- Early and late armour share the picture; only their strength differs.

**Output:** 2048x2048, `texture/groundcombat/actor/combatant/<species>/xo_field_officer/xo_field_officer_clr.png`.

**Looks entry:** list `"material"` in `mods/_xo_next/assembly/common/looks.json`, two per species (early and late armour). By armour template, so vanilla officers stay as they are. Psyon as the example:
```json
{"template": "item/armour/xo_field_officer_psyon", "scale": 1.12, "textures": {
  "psyon_large_mediumarmour_purple": {"_MainTex": "actor/combatant/psyon/xo_field_officer/xo_field_officer_clr.png"},
  "psyon_large_armoured_helmet_purple": {"_MainTex": "actor/combatant/psyon/xo_field_officer/xo_field_officer_clr.png"}}}
```
- Optional: `"corpse": "xo_field_officer"` with own pictures `texture/groundcombat/ui/item/corpse/<species>^default^xo_field_officer^<dead|stunned>^default^default.png`. Without it he keeps the vanilla officer's.
- **Not before the slice 7 freeze:** textures and entries go into `mods/_xo_next/` only when the coordinator says so. Until then keep them ready in `art/xo_slice8_officers/` (entries as `looks_slice8.json`, as in slice 6).
- The armour ids are planned names; the items do not exist yet. I build them after the freeze under exactly these names.

## Painted (unit painter)
- Textures: `art/xo_slice8_officers/textures/<species>/`; entries: `art/xo_slice8_officers/looks_slice8.json` (six, list `material`). Nothing is in `mods/_xo_next/` yet: after the freeze copy `textures/<species>/*.png` to `texture/groundcombat/actor/combatant/<species>/xo_field_officer/` and append the entries.
- One file more than planned: Sebillian `xo_field_officer_helmet_clr.png` (material `alb_helmet`, violet crown).
- Sheet: `art/xo_slice8_officers/renders/officers.png`. By day and on lit night tiles he is obvious; on fogged and unlit tiles the violet is dim (paint only, these materials cannot glow).
