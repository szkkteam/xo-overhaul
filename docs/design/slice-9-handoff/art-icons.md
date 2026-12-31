# Slice 9: pictures of the singularity weapons (icons agent, 2026-12-22)

Eight pictures, **in no mod yet, not seen in game.** Sheet beside vanilla and our neighbours: `art/xo_slice9_icons/renders/sheet.png`.
Look: forged grey, bare steel, dark red; a black core with a pale ring and a flat band of light. No violet, no bone colour (those are Dark and AntiMatter).
Install when the coordinator opens the mod: `python art/xo_slice9_icons/src/install.py mods/_xo_next [--dry]`; then `xo_machines.py gen` and `xo_lasttier.py gen`, as `items.md` says.

| File in `art/xo_slice9_icons/icons/` | Target under `texture/` | Size |
|---|---|---|
| `xo_mech_gun_singularity.png` | `groundcombat/ui/item/weapon/` same name | 560x224 |
| `xo_mech_gun_singularity_mask.png` | `groundcombat/ui/item/weapon/` same name | 96x24 |
| `xo_mech_cell_singularity.png` | `groundcombat/ui/item/ammo/` same name | 112x224 |
| `xo_ursa_plate_full.png` | `groundcombat/ui/item/armor/` same name | 290x206 |
| `xo_ursa_plate_full_project.png` | `strategy/ui/engineering/` same name | 248x165 |
| `xo_air_singularity.png` | `strategy/ui/aircraft_weapons/` same name | 300x280 |
| `xo_air_singularity_card.png` | `strategy/ui/aircombat/weapons/xo_air_singularity.png` | 100x34 |
| `xo_air_singularity_project.png` | `strategy/ui/engineering/xo_air_singularity.png` | 248x165 |

- The gun is the heavy cannon of the new `items.md` (three shots a turn): one massive barrel, the core in a chamber in the barrel. The magazine shows three big charges, one turn of fire.
- Draw again: `src/drawn.py` (gun, cell, plate), `src/pictures.py --render` (torpedo), `src/sheet.py` (check, last line `bad 0`). The core is `src/hole.py`.
