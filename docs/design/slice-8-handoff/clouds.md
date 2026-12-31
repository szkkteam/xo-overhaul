# Slice 8, WP 3: clouds as built in `mods/xo_striketest` (strikes and clouds owner, 2026-12-22)

Same tool and same limits as `strikes.md`; numbers from `balance/clouds.csv`. Radius: both smokes 3, all others 2. They thin out at the start of each round.

| Cloud | Priority | Carried by | Research |
|---|---|---|---|
| `xo_smoke_dense` | 101 | `item/weapon/xo_grenade_smoke_dense` (3 per build), `item/ammo/xo_hevy_smoke_dense` (3 magazines), alien `item/weapon/alien_grenade_smoke` | `xo_smoke_ladder` |
| `xo_smoke_thermal` | 102 | `item/weapon/xo_grenade_smoke_thermal` | `xo_smoke_ladder` |
| `xo_cloud_emp` | 103 | `item/ammo/xo_hevy_emp`, turret `xo_vehicle_rocket_emp` (3 rockets) | `xo_emp_cloud` |
| `xo_cloud_chem` | 106 | `item/weapon/xo_grenade_chem`, turret `xo_vehicle_rocket_chem` (2 rockets) | `xo_chem_gas` |
| `alien_cloud_acid` | 107 | `item/weapon/alien_grenade_acid` | - |
| `alien_cloud_blood` | 108 | `item/weapon/alien_grenade_blood` | - |

- **Gas protection:** both smokes, chemical cloud and blood gas are type `gas`: filters help, machines are immune (every robot actor has 100 % resistance, also the Walker). Acid is `chemical`, filters do not help. The item texts take their numbers from the table.
- One gas per tile: the higher or equal priority replaces the other. Vanilla: stun gas 90, heavy smoke 100, poison 105. So a chemical cloud clears smoke, and smoke never clears poison.
- **Enemies agent:** ids above for the loadouts: acid for Sebillians, blood gas for Psyons, `alien_grenade_smoke` for Wraiths. All have a worth above 0 for the AI (35, 35, 25; amendment 29).
- Prices, materials and sort orders of the builds stand in no table; they are lists in `tools/xo_fire.py` (`THROWN`, `HEVY`, `ROCKETS`).
- The turrets have their own ammunition standards (`xo_rocket_emp`, `xo_rocket_chem`), added by a patch, so ordinary rockets do not fit.
- Every item has its own picture (`art-icons.md`). A rocket shot costs 26 time units, like the ordinary turret in the overhaul.

## Only the game can prove
1. The EMP cloud hurts machines through their armour and leaves people alone.
2. Aliens throw smoke at all, and do not sit in their own acid.
3. Dense smoke looks different enough from vanilla's heavy smoke (same prefab now).
