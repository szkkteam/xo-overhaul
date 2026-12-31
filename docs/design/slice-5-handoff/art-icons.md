# Icons and project pictures: final names

Owner: icon artist. State 2026-12-22: every file below **is installed** in `mods/_xo_next/texture/` (`python art/xo_slice5_icons/src/install.py mods/_xo_next`; it skips and reports any name an older slice ships). Names are final. `GC-::-ui/…` = `texture/groundcombat/ui/…`, `ST-::-ui/…` = `texture/strategy/ui/…`. I do not edit templates.

## Still to be set in a template

| Owner | Template | Field | Value | Size |
|---|---|---|---|---|
| items | ST `item/aircraft_equipment/xo_reactor_plasma` | `Portrait` | `ST-::-ui/aircraft_weapons/xo_reactor_plasma.png` (now vanilla's `engine_tier3.png`: the same reactor without our cradle) | 560x224 |
| items | engineering `xo_air_reactor_plasma` | `Portrait` | `ST-::-ui/engineering/xo_air_reactor_plasma.png` (the vanilla picture is 560x224, project pictures are 248x165) | 248x165 |
| items | ST `missile_tier4.patch`, `torpedo_tier4.patch` | `ACUIPortrait` | `ST-::-ui/aircombat/weapons/xo_missile_tier4.png`, `xo_torpedo_tier4.png` (now the outlines of tier 3) | 100x34 |
| items | GC `item/ammo/xo_droid_lmg_rail` | `Portrait` | `GC-::-ui/item/ammo/xo_rail_heavy_mk1_clip.png` (installed since slice 4; now vanilla's Gauss clip) | 112x224 |
| weapons | AntiMatter, Plasma MK3, vehicle mounts (templates not built yet) | see the tables below | | |

## Guns and clips

| Gun id | `GC-::-ui/item/weapon/…` | Mask | Clip `GC-::-ui/item/ammo/…` |
|---|---|---|---|
| `xo_antimatter_<class>_mk{1,2,3}` | `<gun>.png` | `<gun>_mask.png` | `xo_antimatter_cell_<class>.png`, one per class, shared by MK1-3 |
| `xo_antimatter_<class>_mk4` | `<gun>.png` | `<gun>_mask.png` | none: MK4 has no cell. If the fallback "clip x3" is taken, use the class's cell |
| `xo_plasma_<class>_mk3` (pistol, rifle, shotgun, sniper, heavy) | `<gun>.png` | `<gun>_mask.png` | `<gun>_clip.png` |
| `alien_dark_rifle`, `alien_dark_lmg` | `<gun>.png` | `<gun>_mask.png` | `alien_dark_clip.png` |
| `alien_dark_pistol` | `alien_dark_pistol.png` | `alien_dark_pistol_mask.png` | `alien_dark_clip_small.png` |

Classes: pistol, smg, rifle, shotgun, sniper, heavy, minigun, cannon. Icons: 560x224, pistol 336x224, smg 270x224, `alien_dark_lmg` 560x336. Masks: 96x24, pistol 48x24. Clips: 112x112, heavy 112x224.

## Droid and vehicle guns

| Item and engineering project | `Portrait` | Size |
|---|---|---|
| `xo_droid_lmg_plasma`, `xo_droid_lmg_rail` | `GC-::-ui/item/weapon/<id>.png` | 560x224 |
| `xo_vehicle_cannon_rail` | `GC-::-ui/item/weapon/vehicle/xo_vehicle_cannon_rail.png`, mask `…_mask.png` | 560x224, 96x24 |
| `xo_vehicle_lmg_sonic` | `GC-::-ui/item/weapon/vehicle/xo_vehicle_lmg_sonic.png` (no mask: vanilla has none for this gun) | 540x160 |

## Items and projects

| Template | `Portrait` | Size |
|---|---|---|
| ST item `xo_core_anti` | `ST-::-ui/engineering/xo_core_anti.png` | 248x165 |
| engineering `xo_strip_dark` | `ST-::-ui/engineering/xo_strip_dark.png` | 248x165 |
| engineering `xo_air_cannon_tier4` | **vanilla's** `ST-::-ui/engineering/aircraft_cannon_tier4.png` | 248x165 |
| engineering `xo_air_missile_tier4`, `xo_air_torpedo_tier4` | `ST-::-ui/engineering/<project id>.png` (Heavy Fusion Missile and Torpedo, the same rockets as vanilla's tier 4 item pictures) | 248x165 |
| engineering `xo_armour_devastator`, `_sentinel`, `_warder`, `_paragon`; `icon` in `balance/armour.csv` | `ST-::-ui/engineering/soldier_armour_xo_<suit>.png` | 248x165 |
| `xo_mind_shield_mk2`, item and engineering | `GC-::-ui/item/weapon/xo_mind_shield_mk2.png` | 270x224 |
| engineering `xo_serum_eternal_flesh` | `ST-::-ui/engineering/xo_serum_eternal_flesh.png` | 248x165 |
| engineering `xo_droid_mk3`, `xo_droid_mk4` and their wreckage projects | `ST-::-ui/engineering/xo_droid_mk3.png`, `xo_droid_mk4.png` | 248x165 |

## Droid MK3 and MK4: pictures found by ArmorID (no template names them)

| File (`<k>` = `mk3`, `mk4`) | Size |
|---|---|
| `ST-::-ui/paperdoll/armour/xo_droid_<k>^default^armour.png` | 1313x1750 |
| `GC-::-ui/item/corpse/mechanical^xenonaut^xo_droid_<k>^dead^default^default.png` and `^stunned^` (same picture, as in slice 4) | 180x300 |

They show the paint of 2026-12-22 10:03. **When the paint is final** (`art-units.md`): `python art/xo_slice5_icons/src/droid_pictures.py`, then `install.py`. The wrecks come from the unit artist's own functions (`art/xo_slice5_units/src/corpses.py`), so his copies and mine are the same picture. Portrait: the actors keep `xo_droid^head.png`.

## Notes for the owners

- Suit pictures follow the installed outfits: Devastator dark metal and red, Sentinel pale steel, Warder deep blue with white panels, Paragon near-black with silver plates and cyan.
- Mind Shield MK2: the project shows the item picture, as vanilla's small equipment does.
- Not drawn: the augments (left out of the slice) and the corpses (unit artist).

## Sources

`art/xo_slice5_icons/src/antimatter.py` (guns, clips), `slice5_pictures.py` (the rest), `droid_pictures.py` (poses from `bake.sh`), `install.py`, `masks.py` and the `sheet*.py` files (checks).
