# Slice 8, WP 1: strike and cloud tables (air tables owner, 2026-12-22)

Data: `balance/strikes.csv`, `balance/clouds.csv`. `python tools/xo_strike.py gates` (15 s): 0 errors, all 9 fixtures rejected. `table [--md]` prints the results.
Calculated and read from code. **Nothing was tried in the game.** How to build the chain: `scouts.md`, section B, and spec amendments 9, 14, 15.

## Columns the builders and the code need
- `per_mission`: how many strikes of this kind the squad may call in one mission (amendment 23). In `clouds.csv` it is only the number the damage gate counts, not a limit.
- `area` = radius the shells fall in, `blast` = radius of one shell, `zone` = radius of the marked zone (empty for the line: mark the line itself). All are `explosionRange` in tiles.
- `delay` = countdown of the shell in round ends: 1 = end of the next round, 2 = one round later (heavy battery). The zone needs the same countdown.
- `shells` is the maximum; the gates count the maximum.
- `penetration` = component `ArmourPenetration` on the shell blueprint. `armour`, `suppression`, `emp` = fields of the damage block.
- `first_day` = first day of the research (`xo_tree.py show`), not the day of the Cruiser: heavy battery and mortar 170, airstrikes 130.
- The airstrikes count once per mission, bombs before guns. Which plane gives what: column `strike` in `balance/air_aircraft.csv` (`none` = no marker, reason in `note`).
- `walls` = yes: the shell breaks walls, so the warning module must mark the tiles behind them (amendment 19).

## After the content review (amendment 33)
- **Dense and thermal smoke: radius 3 and 40 % per tile** (was 2 and 30). Radius 3 alone keeps the two-turn rule, but through the middle the free grenade (radius 4, 20 %) would still hide more in the second round: 6 % against 10 % for the best aimed shot. With 40 %, three tiles stop every shot, and in the third round that shot is back at 31 %. `xo_fire.py` takes both numbers for the item texts from the table.
- Gate `smoke` now also reads vanilla's grenade: ours may be worse on no line of fire in the first two rounds and must be a quarter better in all. Thermal stun 5 / 22 (free smoke 3 / 15).
- **Chemical cloud is type `gas`:** machines are immune; Mantids, immune to chemicals, are not immune to gas and are now hurt. With that the small squad's share against a crew that stays is 34.9 % of 35: no room left there.
- Artillery $25,000, heavy battery $75,000; gate `price`: two artillery strikes against half a MK1 rifle.

## Damage types are chosen for walls, do not change them
Walls have 25 HP. They take 25 % of kinetic damage, all of energy, twice the thermal damage (`masters/blueprints/simple/simple.json`).
- **Alien lance: kinetic, 96 damage, 60 penetration.** With a thermal lance the wall beside the target falls and the blast hits a tile nobody could see. 96 is the highest value at which a wall stands.
- Artillery, bombs, mortar, strafing: kinetic, a single shell leaves a wall standing.
- **Heavy battery: energy**, it breaks walls and roofs. Thermal would take up to 150 % of a Mastiff.
- Left open: damage to a wall adds up, so a second or third shell beside the same wall can break it, and weaker things (a chain-link fence has 5 HP) fall at once. If the warning module can mark tiles without asking the walls, use it for every strike, not only for the battery.

## Alien lance
One blast in the middle, radius 1.4 = exactly five tiles: full strength in the middle, 46 % on the other four. Zone radius 1. The beacon needs a separate shell on the middle tile: an effect that covers all five tiles explodes in the middle of what is left of them, and beside a wall that is another place.

## Assumptions (one block at the top of the tool)
| Assumption | Value | If it is wrong |
|---|---|---|
| Enemies near a marker | 5 within 3 tiles | 5 passes with 34.9 % (limit 35), 6 does not |
| Enemies that cannot leave | 20 % | the share against a leaving crew moves in step with it |
| Soldiers stand in fours within 3 tiles, the officer throws at a man | | at any tile: fewer dead |
| Pinned soldier | 50 TU, half of it, minus 6 for standing up and turning, every round until impact | rubble (double cost) and friends in the way are not in it |
| Squads without machines | | with machines the shares get smaller |

From the scouts, no longer assumed: a machine takes each blast once (counted at full strength), walls hide what is behind them.
