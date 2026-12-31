# Slice 7 "Air War": board (started 2026-12-22, **frozen 2026-12-22 as `mods/_xo_slice7`**, 1.6.0, code 1.10.0; its tables in `balance_frozen/`)

Build in `mods/_xo_next/` (holds slices 1-6, code 1.9.4). Spec: `../slice-7-spec.md`, amendments win. The way of `mods/xo_airtest` is proven in the game: build it that way (`code.md`).

Live tests are allowed again (2026-12-22 23:10); runs go through the test harness agent only. Everything here is proven offline, the rest goes as lines into your own board file, section "Only the game can prove".

## Ids
Aircraft profile, engineering project and research share one id: `xo_air_corsair`, `xo_air_lancer`, `xo_air_merlin`, `xo_air_contrail`, `xo_air_z1` (research `xo_air_prototype`), `xo_air_awacs`. Picture stem: `xo_corsair`, `xo_lancer`, `xo_merlin`, `xo_contrail`, `xo_z1`, `xo_awacs` (never a bare vanilla name).
Weapons: `xo_air_pointdefence`, `xo_air_mines`, `xo_air_salvo`, `xo_air_focus`; vanilla `weapon_lance_2` gets one build.
`AircraftType` values: Corsair, Lancer, Merlin, Contrail, `Z-1`, `AWACS`: the value is the name on the screen, a mod cannot add language rows (`aircraft.md`).

## Who owns what (nobody writes into another one's files)
| Owner | Files | Board file |
|---|---|---|
| Aircraft and enemy air | `balance/air_*.csv`, `tools/xo_air.py` (generator), aircraft profiles, their engineering projects and language rows, the aircraft type enum patch, mission definitions, air producers, escort profiles, UFO armour patch, Angel H4 torpedo limit | `aircraft.md` |
| Air weapons | `item/aircraft_equipment/xo_air_*`, `projectiles/xo_*`, their builds, the lance 2 build, the equipment identifier enum patch | `weapons.md` |
| Research | `balance/tech_tree.csv`, `tools/xo_tree.py`, research templates | `tree.md` |
| Code | `src/`, `assembly/` (with `planes.json`, `modules.json`), `NOTES.md` | `code.md` |
| Models | `art/xo_slice7_air/` | `art-models.md` |
| Weapon and project pictures | `art/xo_slice7_icons/`, texture files of the weapons | `art-icons.md` |
| Coordinator | `README.md` of the mod, manifest, catalog, freeze | this file |

## Stand-ins until the art is there
Every plane must work from day one: point to the pictures of its vanilla parent (Corsair: Phantom's data with our pictures from `mods/xo_airtest`; Lancer and Merlin, Z-1: Phantom; Contrail: Gemini; AWACS: Falcon). Reference vanilla paths, copy no vanilla file. A missing picture crashes windows (table in `code.md`).

## State (2026-12-22, evening)
| Part | State |
|---|---|
| Aircraft, enemy air, weapons, research, code 1.10.0 | built, reviewed (code: AWACS buttons fixed; content: wall on days 145-213 removed, Salvo Rack, Z-1 price), all checks green |
| Weapon pictures | installed |
| Six plane shapes | clay ready (`art/xo_slice7_air/overview.png`); shapes decided by the coordinator (user has not answered); in work: refine pass, paint, 24 pictures each, `planes.json`, `xo_air.py gen`; Corsair hangar picture to 0.868 |
| Freeze as `_xo_slice7` | after the pictures |
| Live tests | allowed again; batch `air` on `_xo_slice7` (t3, t1, t2); what only the game can prove stands at the end of each board file |

## 2026-12-22, evening
- The coordinator decided to go on with the six plane shapes; the user confirmed them at 23:10 ("paint the ships as they are"). All six are painted, in the mod and frozen.
