# Scout A: spawns, timeline, crews, aircraft (2026-12-22)

Written by the coordinator from the scout's report. [V] data, [V code] decompiled code, [?] open. Nothing run in game.

## 1. Spawn points
- Battleship interiors [V], fewest over the three variants: Commander 9 (interior 3), Defender 70 (3), CommanderGuard 25 (3), Patroller 8 (1).
- No battleship interior has `General` or `Noncombatant`; interior 2 has no `Level2_*`. Battleship crews use `General` (6 each) and `Noncombatant` (1-2 each): these fall back to any alien point (slice 4 rule). Place the Psion Master and the Praetor at `CommanderGuard` or `Defender`, never at `General`.
- UOO and endgame maps: the spawn points can be read after all, counts in `items.md` ("Final transporter"): `endgame_surface` has no `Commander` or `CommanderGuard`, the bridge no `Noncombatant`. Terror 6-7: not read yet [?]. No new spawn type there; replace one unit for one at a type the file already uses.

## 2. Timeline [V]
- The `phase5` project needs `token_uoo_bridge` in Stores. Then: Harvester +6 d 04 h; Battleships +15 d 07 h, +26 d 02 h, +26 d 03 h 10, +37 d 17 h 30, +37 d 17 h 50 (five in all); `endless_war_active` +48 d 12 h 50.
- Endless War: six steps, 0/10/20/30/40/50 (units [?]): interceptor escorts or battleship, battleship, infiltration harvester, resupply cruiser, resupply harvester, retaliation battleship.
- Operation Endgame needs `token_uoo_bridge` in Stores and `interrogation_eternal` finished.
- Endgame teleporter: **16 seats** in vanilla and in ours. UOO teleporter: 12 in vanilla, 16 in ours, in two entries (same seats or two teams: see `items.md`, "Final transporter").

## 3. What slices 1-4 already do (`xo_crews.py table`) [V]
| File | Reduced | Normal adds | Increased adds | Excessive adds |
|---|---|---|---|---|
| battleship^psyon | 21 -> 29 | 7 -> 13 | 6 -> 11 | 6 -> 10 |
| uoo_bridge | 16 -> 25 | 2 -> 4 | 3 -> 6 | 2 -> 4 |
| uoo_dataraid | 13 -> 21 | 3 -> 6 | 2 -> 4 | 3 -> 6 |
| endgame_crew | 24 -> 38 | 3 -> 6 | 5 -> 8 | 4 -> 7 |
| endgame_crew_part2 | 14 -> 24 | 4 -> 7 | 4 -> 7 | 7 -> 13 |
- The only row that touches battleships is the slice 3 stand-in for `andron.alpha` (crew_battleship^wraith).
- `corpse_eternal`: an Eternal commander sits in `uoo_bridge`, in every `crew_battleship` (`recoverable` false) and in `crew_alien_base^large^primary` (x3). First drop: UOO bridge, about day 290 [?], unless a large alien base comes earlier.

## 10. Aircraft [V]
- No `ufo/*battleship*_escorts.json`. The only battleship escort file is `retaliation/retaliation^battleship_escorts.json`.
- Granted by no project: engine_tier1-4, engine_gemini, reactor_basic/alenium/plasma, shield_bubble, cannon_tier4, missile_tier4, torpedo_tier4, weapon_lance_2, (fuel_pod: our slice 4).
- Power: H4 airframes give 27 / 27 / 30. engine_tier3 needs 40 and engine_tier4 80, so neither fits. reactor_plasma gives +7 and needs a Reactor slot: tier 2 and 3 only.
- Hardpoints: tier 1 weapon 4, equipment 1, engine 3; tier 2 weapon 4, equipment 1, engine 2, reactor 1; tier 3 weapon 4, equipment 2, engine 2, reactor 1. `EquipmentCapacity` is 8 while tier 3 has 9 hardpoints: check whether the ninth can be filled.
