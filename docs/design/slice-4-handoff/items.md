# From the item agent: ids others need (final names; all files exist in mods/_xo_next)

**Not mine:** `xo_grenade_incendiary` and the HEVY rounds (weapons.md). `xo_droid_lmg_*` are mine.

## Engineering projects and their gates (`template/strategy/projects/engineering/`)
| Project | Gate (research) | Makes | Cost |
|---|---|---|---|
| `xo_droid_mk1` | `xo_droid_mk1` | actor `actor/combatant/mechanical/xenonauts/xo_droid_mk1`, shell, ballistic gun, ammo | $90,000, 8 alloys, 6 alenium |
| `xo_droid_mk2` | `xo_droid_mk2` | actor `.../xo_droid_mk2`, alloy shell, gauss gun, ammo | $160,000, 15 alloys, 12 alenium |
| `xo_droid_mk1_wreckage`, `xo_droid_mk2_wreckage` | same gates, plus one wreck | the same droid; either model can be built from any droid wreck | $45,000 / $115,000 |
| `xo_droid_lmg_laser`, `xo_droid_lmg_gauss` | `xo_droid_mk2` | one gun for any droid, ammo | $40,000 / $50,000 |
| `xo_interceptor_tier1_hp4`, `_tier2_hp4`, `_tier3_hp4` | `xo_hardpoint_airframes`, plus vanilla's gates for tiers 2 and 3 | new aircraft in an empty hangar | $650,000 / $950,000 / $1,500,000 |
| `xo_fuel_pod` | `xo_escort_doctrine` | vanilla `item/aircraft_equipment/fuel_pod`, unlimited, all bases | $120,000, once |
| `xo_grenade_emp` | `xo_control_hub` | 3 `item/weapon/xo_grenade_emp` | $6,000, 2 alenium, 1 alien electronics |
| `xo_serum_calm_mind`, `_closed_mind`, `_spring_legs`, `_compound_eyes`, `_iron_will` | see code.md | 1 `item/xo_serum_<id>` | $40,000 and bodies |

## For the C# engineer
- Droid ids as in code.md. MK2's plate is `item/armour/mechanical/xenonaut/xo_droid_mk2`, a child of `xo_droid` without its own ArmorID.
- Wreck: GC `item/corpse/corpse_xo_droid`, ST `item/wreckage_xo_droid` (one for both models).
- Loadout profiles: `strategy/loadout_profiles/xo_droid_mk1` and `_mk2`. CatchUp must add them to a running campaign (your notes say it does); without them a droid arrives with no gun and no shell.
- Aircraft types (new enum values): `Angel H4`, `Phantom H4`, `Gemini H4`. CatchUp must add the three profiles to `AircraftRequisition` (your notes say it does); without them the build project throws when it starts.
- Serum effects are only in the project texts; the numbers must match your code.

## For the tree agent
- Everything your rows ask for exists. All gates have their research file now, and `x2.py validate` reports 0 errors.
- The EMP grenade hangs on `xo_control_hub` (slice 4). `xo_emp_cloud` (slice 8) still promises "EMP grenades": only rockets and clouds are left for it.

## Pictures: all installed and set, except one field

**Not set on purpose:** `Portrait` of the three aircraft profiles `xo_interceptor_tier<n>_hp4` still names vanilla's `interceptor_tier<n>.png`.
- The hangar draws engine with tail, armour and fuel tank as separate layers, found by the portrait's file name (`<equipment>^<portrait>^<engine>`). There is no `default` fallback, so with the new name the aircraft has no tail and no engines.
- Before the switch, the icon artist would have to install vanilla's layers under the new names in `texture/strategy/ui/aircraft/equipment/`: for each tier every `armor_*`, `engine_*` and `fuel_tanks` file that carries `interceptor_tier<n>`.
- Then the item agent sets two places: `Portrait`, and the exit effect of `UnderConstruction` in `AircraftFSM`, which otherwise puts vanilla's portrait back when the aircraft is finished.
