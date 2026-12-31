# Icons and project pictures: installed names

Owner: icon artist. Every file below **is installed** in `mods/_xo_next/texture/`; names are final. `GC-::-ui/…` = `texture/groundcombat/ui/…`, `ST-::-ui/…` = `texture/strategy/ui/…`. Sizes are vanilla's for the same place, except where noted. I do not edit templates.

## Still to be set in a template (state 2026-12-22)

| Owner | Template (`template/…`) | Field | Value | Size |
|---|---|---|---|---|
| weapons | GC `item/ammo/xo_hevy_incendiary`; engineering `xo_hevy_incendiary` | `Portrait` | `GC-::-ui/item/ammo/xo_hevy_incendiary.png` | 112x224 |
| weapons | GC `item/ammo/ballistic_grenadelauncher_tier4` (patch); engineering `xo_hevy_fusion` | `Portrait` | `GC-::-ui/item/ammo/xo_hevy_fusion.png` | 112x224 |
| weapons | GC `item/ammo/ballistic_grenadelauncher_stun` (patch); engineering `xo_hevy_stun` | `Portrait` | `GC-::-ui/item/ammo/xo_hevy_stun.png` | 112x224 (vanilla's is 120x120) |
| weapons | GC `item/weapon/xo_grenade_incendiary`; engineering `xo_grenade_incendiary` | `Portrait` | `GC-::-ui/item/weapon/xo_grenade_incendiary.png` | 112x112 |
| weapons | GC `item/weapon/vehicle_rocket_fusion` (patch); engineering `xo_vehicle_rocket_fusion` | `Portrait` | `GC-::-ui/item/weapon/vehicle/xo_vehicle_rocket_fusion.png` (vanilla uses one file for plasma and fusion pods) | 560x224 |
| weapons | engineering `xo_strip_magnetic`, `_matergy`, `_plasma`, `_plasma_ballistic`, `_wave`, `_mass`, `_ion` | `Portrait` | `ST-::-ui/engineering/<project id>.png` (the captured gun with the core it gives; until now all seven share two core pictures) | 248x165 |
| items | GC `item/weapon/xo_droid_lmg_ballistic`, `_laser`, `_gauss`; engineering `xo_droid_lmg_laser`, `_gauss` | `Portrait` | `GC-::-ui/item/weapon/<gun id>.png` (vanilla gun with the droid's white arm lock; vanilla silhouette stays) | 560x224 |
| items | engineering `xo_interceptor_tier1_hp4`, `_tier2_hp4`, `_tier3_hp4` | `Portrait` | `ST-::-ui/engineering/<project id>.png` | 248x165 |
| items | ST `item/aircraft_equipment/fuel_pod` (patch) | the field with vanilla's `ui/aircraft_weapons/fueltank.png` | `ST-::-ui/aircraft_weapons/xo_fuel_pod.png` | 280x112 like the engines (vanilla tank 150x140) |
| items | engineering `xo_fuel_pod` | `Portrait` | `ST-::-ui/engineering/aircraft_xo_fuel_pod.png` | 248x165 |
| armour | engineering `xo_armour_alphawolf`, and `icon` in `balance/armour.csv` | `Portrait` | `ST-::-ui/engineering/soldier_armour_xo_alphawolf.png` | 248x165 |
| armour | engineering `xo_armour_ripper`, and `icon` in `balance/armour.csv` | `Portrait` | `ST-::-ui/engineering/soldier_armour_xo_ripper.png` | 248x165 |
| armour | GC `item/weapon/module_insert_tier4` (patch); engineering `xo_hardened_plates` | `Portrait` | `GC-::-ui/item/weapon/xo_module_insert_tier4.png` (coordinator: our plate, not vanilla's cyan one) | 224x224 |
| C# | medals module | sprite `ui/medals/<name>` | see "Awards" below | |

Corpses of the unit artist that are installed but not named in the enemies agent's templates yet (`Portrait`, GC and ST): `corpse_xo_praetor`, `captured_xo_praetor`, `corpse_xo_gundrone`. Paths: `art-units.md`.

## Already named by a template

| File | Size |
|---|---|
| `GC-::-ui/item/weapon/xo_grenade_emp.png` | 112x112 |
| `ST-::-ui/engineering/xo_droid_mk1.png`, `xo_droid_mk2.png` (also used by the wreckage projects) | 248x165 |
| `ST-::-ui/engineering/xo_serum_calm_mind.png`, `xo_serum_closed_mind.png`, `xo_serum_spring_legs.png`, `xo_serum_compound_eyes.png`, `xo_serum_iron_will.png` | 248x165 |
| `GC-::-ui/item/corpse/andron^default^andron_tier2_large^dead^default^default.png` (Andron Elite; only he has this ArmorID, so the vanilla name is replaced on purpose) | 180x300 |
| `GC-::-ui/item/weapon/alien_mass_rifle.png`, `alien_ion_rifle.png` | 560x224 |
| `GC-::-ui/item/weapon/alien_mass_lmg.png` | 560x336 |
| `GC-::-ui/item/weapon/alien_ion_pistol.png` | 336x224 |
| the same four with `_mask.png` | 96x24, pistol 48x24 |
| `GC-::-ui/item/ammo/alien_mass_clip.png`, `alien_ion_clip.png`, `alien_ion_clip_small.png` | 112x112 |

`GC-::-ui/item/ammo/alien_mass_clip_small.png` (112x112) is installed but has no user: there is no Mass pistol.

## Our guns (all named by a template)

`<gun>` = `xo_rail_<class>_mk{1,2,3}`, `xo_sonic_<class>_mk{1,2,3}`, and `xo_gauss_<class>_mk3` for pistol, rifle, shotgun, sniper, heavy.

| Class | `GC-::-ui/item/weapon/<gun>.png` | `…/<gun>_mask.png` | `GC-::-ui/item/ammo/<gun>_clip.png` |
|---|---|---|---|
| pistol | 336x224 | 48x24 | 112x112 |
| smg | 270x224 | 96x24 | 112x112 |
| rifle, shotgun, sniper, cannon | 560x224 | 96x24 | 112x112 |
| heavy, minigun | 560x224 | 96x24 | 112x224 |

## Awards

| File | Size |
|---|---|
| `ST-::-ui/medals/medal_xo_clear_mind.png`, `medal_xo_guardian_angel.png` | 60x90, vanilla's usual size |
| `ST-::-ui/medals/medal_xo_clear_mind_large.png`, `medal_xo_guardian_angel_large.png` | 120x180, as `medal_citation_bravery` |

## Vanilla pictures kept on purpose

HEVY smoke round, vehicle plasma machinegun, ammo of the droid guns: right object, own picture in vanilla. Air-combat pictures of the four-hardpoint airframes: too small to show the difference. Hangar portraits of the same airframes: the hangar finds engine and tail layers by the portrait's file name, so a renamed picture would lose them; our three drawings are kept, not shipped, in `art/xo_slice4_items/icons/hangar_portraits/`.

## Sources

`art/xo_weapons_division/src/` (guns, clips), `art/xo_slice4_items/slice4_pictures.py`, `slice4_projects.py`, `droid_projects.py`. If the droid's body textures change again, run `python art/xo_slice4_items/droid_projects.py --install mods/_xo_next`.
