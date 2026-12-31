# Slice 6 tables: hulls, mech guns, Lance, duel

Owner: weapons agent. Sources: `balance/hulls.csv`, `hull_plates.csv`, `weapons.csv` (branch `mech`, `alien`), `ammo.csv`. Measure: `tools/xo_hulls.py`
on `tools/xo_power.py`, 15 tiles, front armour, `facing` off. All numbers are calculated; nothing was seen in game.

## Decision (coordinator): price rule x2 instead of x3

The prices of amendment 1, the damage multiples of section D and the spec's price rule (x3) could not all hold. Prices and multiples stay;
the rule is now: **a hull's firepower costs at least x2 as much as a soldier's**. The user wants an armada he can afford; the other brakes are the seat,
upkeep, build time and losing a hull for good. A soldier counts as the day's best machinegun plus $60,000 of armour and sidearm (assumption of this table).

| Mech | Multiple in D | Reached | Price | x dearer per firepower than a soldier (lowest of its guns) |
|---|---|---|---|---|
| Spiritwolf | 1.5 | 1.58 | $450,000 | 2.1 |
| Timberwolf | 1.8 | 1.79 | $800,000 | 2.2 |
| Enforcer | 2.2 | 1.67 | $1,500,000 | 2.4 |

**Open:** the Enforcer row (Enforcer or URSA, amendment 13). It reaches 1.67 with TU 80 and mech guns that rise at most x1.25 per step; `xo_hulls.py check` lists it as open, not as an error.

## State and open points

- Built in `mods/_xo_next`: Lance (gun, clip, captured item), 10 mech guns with magazines and projects, rank `xo_tank` in both MARS/ARES slot masters. Not built: hulls, plates (tables only).
- Tree agent: `validate` has 10 errors until research `xo_mech_guns_mag|rail|ion` exist as templates. The text of `xo_mech_guns_ion` says "no ammunition": the guns do have a magazine (gun 5 turns, cannon 6).
- Icon artist: templates already name `alien_lance.png`, `alien_lance_clip.png`, `xo_mech_gun_<b>.png`, `xo_mech_cannon_<b>.png` (each gun with `_mask`) and `xo_mech_cell_<b>.png`. They are in `art/xo_slice6_icons/icons`, not installed yet.
- Enemies agent: rate hulls in `SQUADS` with `xo_hulls.per_turn(gun, tu, accuracy, mix)`, `turns(...)` and `shell(row)`. The crew table is unchanged by the magazine rule in `xo_power.py`.
- Hunter: its rocket turret has 6 rockets and is empty after two turns. Alone it cannot kill a Goliath or Walker, but it strips their armour (table below).

## Changed against section D

Siege HP 300 (was 280: two Lances needed 2.9 turns, goal 3). Accuracy: Timberwolf 95, Enforcer 110, so that they reach their multiples. Everything else in D is kept.

## Ids

- Lance: gun GC and ST `alien_lance`, clip `alien_lance_clip`, captured item ST `item/weapon/alien_lance_weapon`. Damage 50, penetration 30, armour destruction 12, EMP 45, one shot of 42 TU.
- Mech guns: `xo_mech_gun_<b>`, `xo_mech_cannon_<b>`, b = mag, gauss, rail, pulse, ion. Magazines `xo_mech_cell_<b>` (400) and `xo_mech_cell_<b>_cannon` (24): two per branch, because gun and cannon need different counts.
- Grants for the tree agent: `build:item/weapon/xo_mech_gun_<b>` and `build:item/weapon/xo_mech_cannon_<b>`; research `xo_mech_guns_mag`, `xo_mech_guns_rail` (gauss, rail), `xo_mech_guns_ion` (pulse, ion).
- Ranks expected from the hull agent: `xo_tank`, `xo_mech`.

| Hull | Day | HP | TU | Gun | Per turn | x machinegunner | Damage per dollar, x below him |
|---|---|---|---|---|---|---|---|
| xo_tank_hunter | 73 | 120 | 100 | vehicle_rocket_standard | 30 | 0.19 | 23.3 |
| xo_tank_hunter | 73 | 120 | 100 | vehicle_rocket_alenium | 45 | 0.28 | 15.7 |
| xo_tank_scimitar | 145 | 170 | 80 | vehicle_lmg_laser | 203 | 0.88 | 3.1 |
| xo_tank_scimitar | 145 | 170 | 80 | xo_vehicle_cannon_mag | 221 | 0.96 | 3.8 |
| xo_tank_siege | 215 | 300 | 65 | vehicle_cannon_gauss | 201 | 0.69 | 3.3 |
| xo_tank_siege | 215 | 300 | 65 | vehicle_rocket_fusion | 117 | 0.40 | 5.6 |
| xo_mech_spiritwolf | 145 | 220 | 85 | xo_mech_gun_mag | 364 | 1.58 | 2.1 |
| xo_mech_spiritwolf | 145 | 220 | 85 | xo_mech_cannon_mag | 346 | 1.50 | 2.2 |
| xo_mech_timberwolf | 194 | 320 | 85 | xo_mech_gun_mag | 407 | 1.46 | 2.6 |
| xo_mech_timberwolf | 194 | 320 | 85 | xo_mech_cannon_mag | 499 | 1.79 | 2.2 |
| xo_mech_enforcer | 274 | 480 | 80 | xo_mech_gun_rail | 460 | 1.16 | 3.4 |
| xo_mech_enforcer | 274 | 480 | 80 | xo_mech_cannon_rail | 592 | 1.49 | 2.7 |
| xo_mech_enforcer | 274 | 480 | 80 | xo_mech_cannon_pulse | 664 | 1.67 | 2.4 |
| xo_mech_enforcer | 274 | 480 | 80 | xo_mech_cannon_ion | 637 | 1.60 | 2.6 |

machinegunner: day 73: xo_division_heavy_mk1 161; day 145: xo_pulse_heavy_mk1 230; day 194: xo_pulse_heavy_mk3 278; day 215: xo_rail_heavy_mk1 293; day 274: xo_sonic_heavy_mk3 398

## Lance against every hull (turns)

| Hull | HP / armour | 1 Lance, warrior | 2 Lances, elite | with composite plates: 1, warrior | 2, elite |
|---|---|---|---|---|---|
| xo_tank_hunter | 120 / 15 | 1.9 | 0.8 | 2.2 | 0.9 |
| xo_tank_scimitar | 170 / 25 | 3.3 | 1.4 | 3.9 | 1.6 |
| xo_tank_siege | 300 / 45 | 7.2 | 3.1 | 7.6 | 3.2 |
| xo_mech_spiritwolf | 220 / 22 | 4.1 | 1.7 | 4.6 | 2.0 |
| xo_mech_timberwolf | 320 / 32 | 6.5 | 2.8 | 7.3 | 3.1 |
| xo_mech_enforcer | 480 / 45 | 10.9 | 4.6 | 11.7 | 5.0 |

Against soldiers a warrior's Lance does 50 per turn, the plasma sniper 66-68, a plasma rifle 70-79: weaker than what it replaces.

## Goliath and Walker

Read from their actors and loadouts (`enemies.md`). The Goliath's front shell is not counted: these are shots from the side or behind.
A hit wears the armour even when it does no damage [V code `HandleInterveningArmourDamage`], so the first rockets open the plate for the next ones.
"Falls after: never" for the Hunter only means that one tank's six rockets do not suffice.

| Hull | Enemy | falls after | to | HP lost to 1 hull, turn 1 | to 2, turn 1 | to 2, turns 1-2 | kills the hull after | with |
|---|---|---|---|---|---|---|---|---|
| xo_tank_hunter | Goliath | never | vehicle_rocket_alenium | 7% | 33% | 43% | 1.0 | xo_goliath_cannon |
| xo_tank_hunter | Walker | never | vehicle_rocket_alenium | 21% | 68% | 86% | 1.2 | xo_walker_cannon |
| xo_tank_scimitar | Goliath | 5.1 | xo_vehicle_cannon_mag | 6% | 21% | 72% | 2.0 | xo_goliath_cannon |
| xo_tank_scimitar | Walker | 4.5 | xo_vehicle_cannon_mag | 8% | 28% | 86% | 2.0 | xo_walker_cannon |
| xo_tank_siege | Goliath | 5.7 | vehicle_cannon_gauss | 52% | 100% | 100% | 4.9 | xo_goliath_cannon |
| xo_tank_siege | Walker | 1.0 | vehicle_rocket_fusion | 100% | 100% | 100% | 5.0 | xo_walker_cannon |
| xo_mech_spiritwolf | Goliath | 2.8 | xo_mech_cannon_mag | 29% | 69% | 100% | 2.4 | xo_goliath_cannon |
| xo_mech_spiritwolf | Walker | 2.4 | xo_mech_cannon_mag | 36% | 82% | 100% | 2.3 | xo_walker_cannon |
| xo_mech_timberwolf | Goliath | 1.9 | xo_mech_cannon_mag | 46% | 100% | 100% | 3.9 | xo_goliath_cannon |
| xo_mech_timberwolf | Walker | 1.7 | xo_mech_cannon_mag | 57% | 100% | 100% | 3.9 | xo_walker_cannon |
| xo_mech_enforcer | Goliath | 1.1 | xo_mech_cannon_ion | 94% | 100% | 100% | 7.1 | xo_goliath_cannon |
| xo_mech_enforcer | Walker | 0.8 | xo_mech_cannon_ion | 100% | 100% | 100% | 7.5 | xo_walker_cannon |

## Mech guns and turrets

Built-in magazines are never reloaded in the field. EMP is not in the per-turn columns (soldier targets).

| Gun | Damage / pen. | EMP | Type | Magazine | Turns until empty | TU / accuracy | Per turn at armour 0 / 20 / 40 / 60 | First turn, armour 0 |
|---|---|---|---|---|---|---|---|---|
| vehicle_cannon_ballistic | 68 / 0 | 0 | kinetic | 20 | 6.7 | 80/50 | 129 / 91 / 54 / 25 | 129 |
| vehicle_cannon_gauss | 110 / 20 | 0 | kinetic | 20 | 6.7 | 80/50 | 209 / 209 / 171 / 133 | 209 |
| vehicle_cannon_laser | 80 / 0 | 0 | energy | 20 | 6.7 | 80/50 | 168 / 126 / 84 / 47 | 168 |
| vehicle_cannon_plasma | 144 / 30 | 0 | energy | 20 | 6.7 | 80/50 | 274 / 274 / 255 / 217 | 274 |
| vehicle_lmg_ballistic | 35 / 0 | 0 | kinetic | 150 | 3.8 | 80/50 | 177 / 76 / 11 / 0 | 177 |
| vehicle_lmg_gauss | 42 / 10 | 0 | kinetic | 150 | 3.8 | 80/50 | 212 / 161 / 66 / 10 | 212 |
| vehicle_lmg_laser | 45 / 0 | 0 | energy | 150 | 3.8 | 80/50 | 227 / 126 / 43 / 3 | 227 |
| vehicle_lmg_plasma | 60 / 0 | 0 | energy | 150 | 3.8 | 80/50 | 303 / 202 / 105 / 38 | 303 |
| vehicle_rocket_alenium | 52 / 0 | 0 | thermal | 6 | 1.0 | 80/50 | 44 / 27 / 12 / 3 | 187 |
| vehicle_rocket_fusion | 120 / 0 | 0 | thermal | 6 | 1.0 | 80/50 | 102 / 85 / 68 / 51 | 431 |
| vehicle_rocket_plasma | 80 / 0 | 0 | thermal | 6 | 1.0 | 80/50 | 68 / 51 / 34 / 19 | 287 |
| vehicle_rocket_standard | 36 / 0 | 0 | thermal | 6 | 1.0 | 80/50 | 31 / 14 / 2 / 0 | 129 |
| vehicle_smg_accelerated | 36 / 5 | 0 | kinetic | 200 | 12.5 | 80/50 | 91 / 53 / 13 / 0 | 91 |
| vehicle_smg_ballistic | 34 / 0 | 0 | kinetic | 150 | 9.4 | 80/50 | 86 / 36 / 5 / 0 | 86 |
| vehicle_smg_gauss | 60 / 10 | 0 | kinetic | 150 | 9.4 | 80/50 | 152 / 127 / 76 / 34 | 152 |
| vehicle_smg_laser | 40 / 0 | 0 | energy | 150 | 15.0 | 80/50 | 88 / 44 / 11 / 0 | 88 |
| vehicle_smg_plasma | 77 / 15 | 0 | energy | 150 | 9.4 | 80/50 | 195 / 182 / 132 / 82 | 195 |
| xo_droid_lmg_ballistic | 50 / 15 | 0 | kinetic | 150 | 10.0 | 62/65 | 193 / 174 / 97 / 35 | 193 |
| xo_droid_lmg_gauss | 66 / 10 | 0 | kinetic | 150 | 10.0 | 62/65 | 255 / 216 / 139 / 70 | 255 |
| xo_droid_lmg_laser | 47 / 5 | 0 | energy | 150 | 10.0 | 62/65 | 195 / 133 / 56 / 11 | 195 |
| xo_droid_lmg_plasma | 72 / 12 | 0 | energy | 150 | 10.0 | 62/65 | 278 / 247 / 170 / 97 | 278 |
| xo_droid_lmg_rail | 80 / 30 | 0 | kinetic | 150 | 10.0 | 62/65 | 309 / 309 / 270 / 193 | 309 |
| xo_vehicle_cannon_mag | 100 / 24 | 0 | kinetic | 20 | 6.7 | 80/50 | 190 / 190 / 160 / 122 | 190 |
| xo_vehicle_cannon_rail | 146 / 42 | 0 | kinetic | 20 | 6.7 | 80/50 | 277 / 277 / 277 / 243 | 277 |
| xo_vehicle_lmg_sonic | 70 / 5 | 0 | energy | 150 | 3.8 | 80/50 | 353 / 277 / 177 / 90 | 353 |
| xo_vehicle_smg_mag | 44 / 16 | 0 | kinetic | 150 | 9.4 | 80/50 | 111 / 101 / 51 / 14 | 111 |
| xo_vehicle_smg_pulse | 47 / 5 | 0 | energy | 150 | 10.0 | 80/50 | 132 / 90 / 38 / 7 | 132 |
| xo_mech_gun_mag | 30 / 24 | 0 | kinetic | 400 | 5.0 | 85/60 | 370 / 370 / 173 / 17 | 370 |
| xo_mech_cannon_mag | 128 / 40 | 0 | kinetic | 24 | 6.0 | 85/60 | 346 / 346 / 346 / 292 | 346 |
| xo_mech_gun_gauss | 35 / 18 | 0 | kinetic | 400 | 5.0 | 85/60 | 422 / 398 / 160 / 19 | 422 |
| xo_mech_cannon_gauss | 135 / 32 | 0 | kinetic | 24 | 6.0 | 85/60 | 389 / 389 / 366 / 308 | 389 |
| xo_mech_gun_rail | 32 / 34 | 0 | kinetic | 400 | 5.0 | 85/60 | 430 / 430 / 349 / 102 | 430 |
| xo_mech_cannon_rail | 148 / 55 | 0 | kinetic | 24 | 6.0 | 85/60 | 426 / 426 / 426 / 412 | 426 |
| xo_mech_gun_pulse | 40 / 16 | 0 | energy | 400 | 5.0 | 85/60 | 537 / 483 / 218 / 44 | 537 |
| xo_mech_cannon_pulse | 168 / 26 | 0 | energy | 24 | 6.0 | 85/60 | 484 / 484 / 444 / 386 | 484 |
| xo_mech_gun_ion | 37 / 20 | 6 | energy | 400 | 5.0 | 85/60 | 497 / 497 / 229 / 44 | 497 |
| xo_mech_cannon_ion | 160 / 32 | 40 | energy | 24 | 6.0 | 85/60 | 461 / 461 / 438 / 380 | 461 |

## Duel: every hull against the crews that open 45 days before to 15 days after its first day

"never" = the magazine or the damage does not suffice. Crews as they stand in `mods/_xo_next`, Lances included.

### Hunter Scout Tank, day 73

| Enemy | Most in a crew | HP / armour | falls after | to | kills the hull alone after | with |
|---|---|---|---|---|---|---|
| wraith.soldier xo_lance | 1 | 72 / 0 | 0.4 | vehicle_rocket_alenium | 1.7 | alien_lance |
| mantid.soldier xo_lance | 1 | 55 / 0 | 0.3 | vehicle_rocket_alenium | 1.8 | alien_lance |
| psyon.soldier xo_lance | 1 | 72 / 10 | 0.4 | vehicle_rocket_alenium | 1.8 | alien_lance |
| mentarch.mentarch | 1 | 60 / 25 | 0.5 | vehicle_rocket_alenium | 3.3 | alien_mentarch_cannon |
| sebillian.soldier | 5 | 90 / 0 | 0.4 | vehicle_rocket_alenium | 5.5 | alien_magnetic_lmg |
| mantid.soldier magnetic | 5 | 55 / 0 | 0.3 | vehicle_rocket_alenium | 5.6 | alien_magnetic_rifle |
| wraith.soldier | 5 | 72 / 0 | 0.4 | vehicle_rocket_alenium | 5.7 | alien_magnetic_rifle |
| brute.soldier | 1 | 160 / 12 | 0.9 | vehicle_rocket_alenium | 6.0 | alien_magnetic_lmg |
| sebillian.soldier magnetic_rifle | 2 | 90 / 0 | 0.4 | vehicle_rocket_alenium | 6.1 | alien_magnetic_rifle |
| psyon.soldier | 9 | 72 / 10 | 0.4 | vehicle_rocket_alenium | 6.8 | alien_magnetic_rifle |
| cleaner.soldier ballistic | 7 | 60 / 0 | 0.3 | vehicle_rocket_alenium | 10.2 | ballistic_rifle_local |
| cleaner.noncom rifle | 11 | 40 / 0 | 0.2 | vehicle_rocket_alenium | 10.5 | ballistic_rifle_local |
| mantid.soldier | 6 | 55 / 0 | 0.3 | vehicle_rocket_alenium | 15.2 | alien_biter_launcher |
| cleaner.noncom bodyarmour_smg | 3 | 40 / 15 | 0.3 | vehicle_rocket_alenium | 16.5 | ballistic_smg_local |
| cleaner.noncom | 4 | 40 / 0 | 0.2 | vehicle_rocket_alenium | 16.5 | ballistic_smg_local |
| drone.drone | 4 | 40 / 10 | 0.2 | vehicle_rocket_alenium | never | xo_swarm_arc |
| mantid.noncom | 7 | 55 / 0 | 0.3 | vehicle_rocket_alenium | never | - |
| sebillian.noncom | 3 | 70 / 0 | 0.3 | vehicle_rocket_alenium | never | - |
| secton.guard | 1 | 80 / 10 | 0.4 | vehicle_rocket_alenium | never | - |
| secton.noncom | 7 | 42 / 0 | 0.2 | vehicle_rocket_alenium | never | - |
| secton.soldier | 8 | 55 / 5 | 0.3 | vehicle_rocket_alenium | never | - |

### Scimitar Support Tank, day 145

| Enemy | Most in a crew | HP / armour | falls after | to | kills the hull alone after | with |
|---|---|---|---|---|---|---|
| psyon.warrior xo_lance | 1 | 120 / 20 | 0.5 | xo_vehicle_cannon_mag | 2.8 | alien_lance |
| wraith.soldier xo_lance | 1 | 72 / 0 | 0.3 | vehicle_lmg_laser | 2.8 | alien_lance |
| wraith.warrior xo_lance | 1 | 120 / 0 | 0.5 | vehicle_lmg_laser | 2.8 | alien_lance |
| sebillian.warrior xo_lance | 1 | 135 / 0 | 0.6 | xo_vehicle_cannon_mag | 3.0 | alien_lance |
| mantid.soldier xo_lance | 1 | 55 / 0 | 0.2 | vehicle_lmg_laser | 3.1 | alien_lance |
| mantid.warrior xo_lance | 1 | 80 / 0 | 0.3 | vehicle_lmg_laser | 3.1 | alien_lance |
| psyon.soldier xo_lance | 1 | 72 / 10 | 0.3 | xo_vehicle_cannon_mag | 3.1 | alien_lance |
| andron.soldier xo_lance | 1 | 50 / 30 | 0.4 | xo_vehicle_cannon_mag | 3.3 | alien_lance |
| wraith.warrior xo_wave_rifle | 6 | 120 / 0 | 0.5 | vehicle_lmg_laser | 3.6 | alien_wave_rifle |
| wraith.soldier xo_wave_rifle | 7 | 72 / 0 | 0.3 | vehicle_lmg_laser | 3.8 | alien_wave_rifle |
| mantid.warrior xo_wave_rifle | 6 | 80 / 0 | 0.3 | vehicle_lmg_laser | 3.9 | alien_wave_rifle |
| drone.cyberdrone | 3 | 150 / 15 | 0.7 | xo_vehicle_cannon_mag | 4.0 | alien_cyberbeam |
| sebillian.warrior xo_wave_rifle | 9 | 135 / 0 | 0.6 | xo_vehicle_cannon_mag | 4.0 | alien_wave_rifle |
| sebillian.soldier xo_wave_rifle | 9 | 90 / 0 | 0.4 | xo_vehicle_cannon_mag | 4.2 | alien_wave_rifle |
| psyon.warrior xo_wave_rifle | 8 | 120 / 20 | 0.5 | xo_vehicle_cannon_mag | 4.5 | alien_wave_rifle |
| psyon.soldier xo_wave_rifle | 5 | 72 / 10 | 0.3 | xo_vehicle_cannon_mag | 4.8 | alien_wave_rifle |
| wraith.warrior xo_plasma_shotgun | 1 | 120 / 0 | 0.5 | vehicle_lmg_laser | 4.9 | alien_plasma_shotgun |
| psyon.warrior xo_plasma_shotgun | 2 | 120 / 20 | 0.5 | xo_vehicle_cannon_mag | 5.5 | alien_plasma_shotgun |
| wraith.soldier xo_plasma_shotgun | 1 | 72 / 0 | 0.3 | vehicle_lmg_laser | 5.5 | alien_plasma_shotgun |
| wraith.guard | 1 | 100 / 0 | 0.4 | vehicle_lmg_laser | 5.8 | alien_wave_pistol |
| sebillian.officer | 3 | 150 / 0 | 0.7 | xo_vehicle_cannon_mag | 6.1 | alien_plasma_lmg |
| sebillian.officer plasma | 1 | 150 / 0 | 0.7 | xo_vehicle_cannon_mag | 6.1 | alien_plasma_lmg |
| wraith.officer | 1 | 100 / 0 | 0.4 | vehicle_lmg_laser | 6.1 | alien_plasma_rifle |
| wraith.officer plasma | 1 | 100 / 0 | 0.4 | vehicle_lmg_laser | 6.1 | alien_plasma_rifle |
| sebillian.soldier plasma | 4 | 90 / 0 | 0.4 | xo_vehicle_cannon_mag | 6.8 | alien_plasma_lmg |
| wraith.soldier plasma | 9 | 72 / 0 | 0.3 | vehicle_lmg_laser | 6.9 | alien_plasma_rifle |
| mantid.warrior plasma | 2 | 80 / 0 | 0.3 | vehicle_lmg_laser | 7.0 | alien_plasma_rifle |
| brute.officer plasma | 1 | 200 / 12 | 0.9 | xo_vehicle_cannon_mag | 7.2 | alien_plasma_lmg |
| brute.soldier xo_plasma | 2 | 160 / 12 | 0.7 | xo_vehicle_cannon_mag | 7.5 | alien_plasma_lmg |
| sebillian.soldier plasma_rifle | 2 | 90 / 0 | 0.4 | xo_vehicle_cannon_mag | 7.6 | alien_plasma_rifle |
| psyon.officer | 2 | 110 / 30 | 0.5 | xo_vehicle_cannon_mag | 8.0 | alien_plasma_rifle |
| psyon.officer plasma | 2 | 110 / 30 | 0.5 | xo_vehicle_cannon_mag | 8.0 | alien_plasma_rifle |
| psyon.soldier plasma | 6 | 72 / 10 | 0.3 | xo_vehicle_cannon_mag | 8.6 | alien_plasma_rifle |
| psyon.warrior xo_plasma_sniper | 2 | 120 / 20 | 0.5 | xo_vehicle_cannon_mag | 8.6 | alien_plasma_sniper |
| sebillian.warrior xo_plasma_sniper | 1 | 135 / 0 | 0.6 | xo_vehicle_cannon_mag | 8.6 | alien_plasma_sniper |
| wraith.warrior xo_plasma_sniper | 2 | 120 / 0 | 0.5 | vehicle_lmg_laser | 8.6 | alien_plasma_sniper |
| andron.soldier plasma | 4 | 50 / 30 | 0.4 | xo_vehicle_cannon_mag | 9.0 | alien_plasma_rifle |
| andron.warrior | 6 | 60 / 35 | 0.5 | xo_vehicle_cannon_mag | 9.0 | alien_plasma_rifle |
| andron.warrior plasma | 1 | 60 / 35 | 0.5 | xo_vehicle_cannon_mag | 9.0 | alien_plasma_rifle |
| brute.guard | 1 | 140 / 12 | 0.6 | xo_vehicle_cannon_mag | 9.0 | alien_wave_pistol |
| mantid.noncom plasma | 1 | 55 / 0 | 0.2 | vehicle_lmg_laser | 9.6 | alien_plasma_pistol |
| andron.guard | 1 | 80 / 35 | 0.6 | xo_vehicle_cannon_mag | 9.9 | alien_matergy_lmg |
| wraith.noncom plasma | 4 | 72 / 0 | 0.3 | vehicle_lmg_laser | 10.4 | alien_plasma_pistol |
| brute.soldier | 1 | 160 / 12 | 0.7 | xo_vehicle_cannon_mag | 11.2 | alien_magnetic_lmg |
| wraith.soldier magnetic | 10 | 72 / 0 | 0.3 | vehicle_lmg_laser | 11.2 | alien_magnetic_rifle |
| sebillian.noncom plasma | 2 | 70 / 0 | 0.3 | xo_vehicle_cannon_mag | 12.4 | alien_plasma_pistol |
| secton.warrior plasma | 6 | 85 / 10 | 0.4 | xo_vehicle_cannon_mag | 13.5 | alien_plasma_pistol |
| wraith.soldier xo_magnetic_sniper | 1 | 72 / 0 | 0.3 | vehicle_lmg_laser | 13.5 | alien_magnetic_sniper |
| psyon.engineer | 1 | 90 / 10 | 0.4 | xo_vehicle_cannon_mag | 14.0 | alien_plasma_pistol |
| psyon.noncom plasma | 1 | 72 / 0 | 0.3 | vehicle_lmg_laser | 14.0 | alien_plasma_pistol |
| secton.noncom plasma | 2 | 42 / 0 | 0.2 | vehicle_lmg_laser | 14.8 | alien_plasma_pistol |
| secton.soldier plasma | 8 | 55 / 5 | 0.2 | vehicle_lmg_laser | 14.8 | alien_plasma_pistol |
| cleaner.soldier | 7 | 60 / 0 | 0.2 | vehicle_lmg_laser | 17.2 | ballistic_rifle_cleanermag |
| mantid.noncom biter | 3 | 55 / 0 | 0.2 | vehicle_lmg_laser | 28.5 | alien_biter_launcher |
| mantid.soldier | 7 | 55 / 0 | 0.2 | vehicle_lmg_laser | 28.5 | alien_biter_launcher |
| mantid.warrior | 4 | 80 / 0 | 0.3 | vehicle_lmg_laser | 28.5 | alien_biter_launcher |
| drone.gundrone | 1 | 110 / 15 | 0.5 | xo_vehicle_cannon_mag | never | xo_gundrone_twin |
| mentarch.mentarch | 1 | 60 / 25 | 0.3 | xo_vehicle_cannon_mag | never | alien_mentarch_cannon |
| reaper.reaper | 8 | 100 / 0 | 0.4 | vehicle_lmg_laser | never | - |
| servitor.servitor | 4 | 60 / 20 | 0.3 | xo_vehicle_cannon_mag | never | alien_servitor_cannon |

### Siege Heavy Tank, day 215

| Enemy | Most in a crew | HP / armour | falls after | to | kills the hull alone after | with |
|---|---|---|---|---|---|---|
| drone.gundrone_heavy | 1 | 380 / 50 | 5.7 | vehicle_cannon_gauss | 4.9 | xo_goliath_cannon |
| psyon.warrior xo_lance | 1 | 120 / 20 | 0.3 | vehicle_rocket_fusion | 6.1 | alien_lance |
| wraith.warrior xo_lance | 1 | 120 / 0 | 0.2 | vehicle_rocket_fusion | 6.1 | alien_lance |
| sebillian.warrior xo_lance | 1 | 135 / 0 | 0.3 | vehicle_rocket_fusion | 6.5 | alien_lance |
| mantid.warrior xo_lance | 1 | 80 / 0 | 0.1 | vehicle_rocket_fusion | 6.7 | alien_lance |
| andron.warrior xo_lance | 1 | 60 / 35 | 0.2 | vehicle_rocket_fusion | 7.2 | alien_lance |
| wraith.warrior xo_wave_rifle | 14 | 120 / 0 | 0.2 | vehicle_rocket_fusion | 9.0 | alien_wave_rifle |
| sebillian.warrior xo_wave_rifle | 10 | 135 / 0 | 0.3 | vehicle_rocket_fusion | 9.9 | alien_wave_rifle |
| psyon.warrior xo_wave_rifle | 10 | 120 / 20 | 0.3 | vehicle_rocket_fusion | 11.0 | alien_wave_rifle |
| wraith.guard | 1 | 100 / 0 | 0.2 | vehicle_rocket_fusion | 14.7 | alien_wave_pistol |
| sebillian.leader fusion | 2 | 275 / 0 | 0.5 | vehicle_rocket_fusion | 15.1 | alien_fusion_lmg |
| sebillian.warrior fusion | 9 | 135 / 0 | 0.3 | vehicle_rocket_fusion | 16.1 | alien_fusion_lmg |
| wraith.officer fusion | 2 | 100 / 0 | 0.2 | vehicle_rocket_fusion | 16.7 | alien_fusion_rifle |
| wraith.warrior xo_plasma_shotgun | 2 | 120 / 0 | 0.2 | vehicle_rocket_fusion | 16.9 | alien_plasma_shotgun |
| wraith.warrior fusion | 11 | 120 / 0 | 0.2 | vehicle_rocket_fusion | 17.9 | alien_fusion_rifle |
| mantid.warrior fusion | 1 | 80 / 0 | 0.1 | vehicle_rocket_fusion | 18.1 | alien_fusion_rifle |
| sebillian.warrior fusion_rifle | 5 | 135 / 0 | 0.3 | vehicle_rocket_fusion | 18.3 | alien_fusion_rifle |
| psyon.warrior xo_plasma_shotgun | 1 | 120 / 20 | 0.3 | vehicle_rocket_fusion | 18.8 | alien_plasma_shotgun |
| psyon.warrior fusion | 5 | 120 / 20 | 0.3 | vehicle_rocket_fusion | 19.7 | alien_fusion_rifle |
| sebillian.officer | 4 | 150 / 0 | 0.3 | vehicle_rocket_fusion | 21.0 | alien_plasma_lmg |
| wraith.officer | 1 | 100 / 0 | 0.2 | vehicle_rocket_fusion | 21.1 | alien_plasma_rifle |
| wraith.officer plasma | 1 | 100 / 0 | 0.2 | vehicle_rocket_fusion | 21.1 | alien_plasma_rifle |
| wraith.warrior plasma | 7 | 120 / 0 | 0.2 | vehicle_rocket_fusion | 22.4 | alien_plasma_rifle |
| andron.warrior fusion | 3 | 60 / 35 | 0.2 | vehicle_rocket_fusion | 23.0 | alien_fusion_rifle |
| brute.guard | 1 | 140 / 12 | 0.3 | vehicle_rocket_fusion | 23.6 | alien_wave_pistol |
| mantid.warrior plasma | 2 | 80 / 0 | 0.1 | vehicle_rocket_fusion | 23.9 | alien_plasma_rifle |
| sebillian.warrior plasma_rifle | 2 | 135 / 0 | 0.3 | vehicle_rocket_fusion | 24.7 | alien_plasma_rifle |
| brute.officer plasma | 1 | 200 / 12 | 0.4 | vehicle_rocket_fusion | 24.8 | alien_plasma_lmg |
| brute.soldier xo_plasma | 1 | 160 / 12 | 0.3 | vehicle_rocket_fusion | 25.6 | alien_plasma_lmg |
| psyon.officer | 4 | 110 / 30 | 0.3 | vehicle_rocket_fusion | 27.5 | alien_plasma_rifle |
| psyon.warrior | 6 | 120 / 20 | 0.3 | vehicle_rocket_fusion | 27.5 | alien_plasma_rifle |
| andron.warrior plasma | 5 | 60 / 35 | 0.2 | vehicle_rocket_fusion | 30.9 | alien_plasma_rifle |
| andron.guard | 1 | 80 / 35 | 0.2 | vehicle_rocket_fusion | 31.3 | alien_matergy_lmg |
| psyon.warrior xo_plasma_sniper | 3 | 120 / 20 | 0.3 | vehicle_rocket_fusion | 32.4 | alien_plasma_sniper |
| sebillian.warrior xo_plasma_sniper | 2 | 135 / 0 | 0.3 | vehicle_rocket_fusion | 32.4 | alien_plasma_sniper |
| wraith.warrior xo_plasma_sniper | 3 | 120 / 0 | 0.2 | vehicle_rocket_fusion | 32.4 | alien_plasma_sniper |
| mantid.noncom plasma | 1 | 55 / 0 | 0.1 | vehicle_rocket_fusion | 33.0 | alien_plasma_pistol |
| wraith.noncom plasma | 2 | 72 / 0 | 0.1 | vehicle_rocket_fusion | 36.8 | alien_plasma_pistol |
| sebillian.noncom plasma | 1 | 70 / 0 | 0.1 | vehicle_rocket_fusion | 43.4 | alien_plasma_pistol |
| secton.warrior fusion | 8 | 85 / 10 | 0.2 | vehicle_rocket_fusion | 46.4 | alien_fusion_pistol |
| secton.warrior plasma | 5 | 85 / 10 | 0.2 | vehicle_rocket_fusion | 47.2 | alien_plasma_pistol |
| psyon.engineer | 1 | 90 / 10 | 0.2 | vehicle_rocket_fusion | 49.1 | alien_plasma_pistol |
| psyon.noncom plasma | 1 | 72 / 0 | 0.1 | vehicle_rocket_fusion | 49.1 | alien_plasma_pistol |
| secton.noncom plasma | 1 | 42 / 0 | 0.1 | vehicle_rocket_fusion | 51.8 | alien_plasma_pistol |
| mantid.warrior | 6 | 80 / 0 | 0.1 | vehicle_rocket_fusion | 83.6 | alien_biter_launcher |
| drone.cyberdrone | 2 | 150 / 15 | 0.3 | vehicle_rocket_fusion | never | alien_cyberbeam |
| drone.gundrone | 2 | 110 / 15 | 0.2 | vehicle_rocket_fusion | never | xo_gundrone_twin |
| mentarch.mentarch_heavy | 1 | 120 / 35 | 0.3 | vehicle_rocket_fusion | never | alien_mentarch_heavycannon |
| reaper.reaper | 10 | 100 / 0 | 0.2 | vehicle_rocket_fusion | never | - |
| servitor.servitor | 7 | 60 / 20 | 0.1 | vehicle_rocket_fusion | never | alien_servitor_cannon |

### Spiritwolf Mech, day 145

| Enemy | Most in a crew | HP / armour | falls after | to | kills the hull alone after | with |
|---|---|---|---|---|---|---|
| psyon.warrior xo_lance | 1 | 120 / 20 | 0.3 | xo_mech_gun_mag | 3.5 | alien_lance |
| wraith.soldier xo_lance | 1 | 72 / 0 | 0.2 | xo_mech_gun_mag | 3.5 | alien_lance |
| wraith.warrior xo_lance | 1 | 120 / 0 | 0.3 | xo_mech_gun_mag | 3.5 | alien_lance |
| sebillian.warrior xo_lance | 1 | 135 / 0 | 0.4 | xo_mech_gun_mag | 3.7 | alien_lance |
| mantid.soldier xo_lance | 1 | 55 / 0 | 0.1 | xo_mech_gun_mag | 3.8 | alien_lance |
| mantid.warrior xo_lance | 1 | 80 / 0 | 0.2 | xo_mech_gun_mag | 3.8 | alien_lance |
| psyon.soldier xo_lance | 1 | 72 / 10 | 0.2 | xo_mech_gun_mag | 3.8 | alien_lance |
| wraith.warrior xo_wave_rifle | 6 | 120 / 0 | 0.3 | xo_mech_gun_mag | 4.0 | alien_wave_rifle |
| andron.soldier xo_lance | 1 | 50 / 30 | 0.2 | xo_mech_cannon_mag | 4.1 | alien_lance |
| mantid.warrior xo_wave_rifle | 6 | 80 / 0 | 0.2 | xo_mech_gun_mag | 4.3 | alien_wave_rifle |
| wraith.soldier xo_wave_rifle | 7 | 72 / 0 | 0.2 | xo_mech_gun_mag | 4.3 | alien_wave_rifle |
| drone.cyberdrone | 3 | 150 / 15 | 0.4 | xo_mech_gun_mag | 4.4 | alien_cyberbeam |
| sebillian.warrior xo_wave_rifle | 9 | 135 / 0 | 0.4 | xo_mech_gun_mag | 4.4 | alien_wave_rifle |
| sebillian.soldier xo_wave_rifle | 9 | 90 / 0 | 0.2 | xo_mech_gun_mag | 4.7 | alien_wave_rifle |
| psyon.warrior xo_wave_rifle | 8 | 120 / 20 | 0.3 | xo_mech_gun_mag | 4.9 | alien_wave_rifle |
| wraith.warrior xo_plasma_shotgun | 1 | 120 / 0 | 0.3 | xo_mech_gun_mag | 5.2 | alien_plasma_shotgun |
| psyon.soldier xo_wave_rifle | 5 | 72 / 10 | 0.2 | xo_mech_gun_mag | 5.3 | alien_wave_rifle |
| psyon.warrior xo_plasma_shotgun | 2 | 120 / 20 | 0.3 | xo_mech_gun_mag | 5.7 | alien_plasma_shotgun |
| wraith.soldier xo_plasma_shotgun | 1 | 72 / 0 | 0.2 | xo_mech_gun_mag | 5.7 | alien_plasma_shotgun |
| sebillian.officer | 3 | 150 / 0 | 0.4 | xo_mech_gun_mag | 6.3 | alien_plasma_lmg |
| sebillian.officer plasma | 1 | 150 / 0 | 0.4 | xo_mech_gun_mag | 6.3 | alien_plasma_lmg |
| wraith.guard | 1 | 100 / 0 | 0.3 | xo_mech_gun_mag | 6.3 | alien_wave_pistol |
| wraith.officer | 1 | 100 / 0 | 0.3 | xo_mech_gun_mag | 6.4 | alien_plasma_rifle |
| wraith.officer plasma | 1 | 100 / 0 | 0.3 | xo_mech_gun_mag | 6.4 | alien_plasma_rifle |
| sebillian.soldier plasma | 4 | 90 / 0 | 0.2 | xo_mech_gun_mag | 7.0 | alien_plasma_lmg |
| mantid.warrior plasma | 2 | 80 / 0 | 0.2 | xo_mech_gun_mag | 7.2 | alien_plasma_rifle |
| wraith.soldier plasma | 9 | 72 / 0 | 0.2 | xo_mech_gun_mag | 7.2 | alien_plasma_rifle |
| brute.officer plasma | 1 | 200 / 12 | 0.5 | xo_mech_gun_mag | 7.5 | alien_plasma_lmg |
| brute.soldier xo_plasma | 2 | 160 / 12 | 0.4 | xo_mech_gun_mag | 7.7 | alien_plasma_lmg |
| sebillian.soldier plasma_rifle | 2 | 90 / 0 | 0.2 | xo_mech_gun_mag | 7.8 | alien_plasma_rifle |
| psyon.officer | 2 | 110 / 30 | 0.3 | xo_mech_cannon_mag | 8.3 | alien_plasma_rifle |
| psyon.officer plasma | 2 | 110 / 30 | 0.3 | xo_mech_cannon_mag | 8.3 | alien_plasma_rifle |
| psyon.soldier plasma | 6 | 72 / 10 | 0.2 | xo_mech_gun_mag | 8.9 | alien_plasma_rifle |
| psyon.warrior xo_plasma_sniper | 2 | 120 / 20 | 0.3 | xo_mech_gun_mag | 9.1 | alien_plasma_sniper |
| sebillian.warrior xo_plasma_sniper | 1 | 135 / 0 | 0.4 | xo_mech_gun_mag | 9.1 | alien_plasma_sniper |
| wraith.warrior xo_plasma_sniper | 2 | 120 / 0 | 0.3 | xo_mech_gun_mag | 9.1 | alien_plasma_sniper |
| andron.soldier plasma | 4 | 50 / 30 | 0.2 | xo_mech_cannon_mag | 9.3 | alien_plasma_rifle |
| andron.warrior | 6 | 60 / 35 | 0.3 | xo_mech_cannon_mag | 9.3 | alien_plasma_rifle |
| andron.warrior plasma | 1 | 60 / 35 | 0.3 | xo_mech_cannon_mag | 9.3 | alien_plasma_rifle |
| andron.guard | 1 | 80 / 35 | 0.4 | xo_mech_cannon_mag | 9.9 | alien_matergy_lmg |
| brute.guard | 1 | 140 / 12 | 0.4 | xo_mech_gun_mag | 10.0 | alien_wave_pistol |
| mantid.noncom plasma | 1 | 55 / 0 | 0.1 | xo_mech_gun_mag | 10.0 | alien_plasma_pistol |
| wraith.noncom plasma | 4 | 72 / 0 | 0.2 | xo_mech_gun_mag | 10.9 | alien_plasma_pistol |
| brute.soldier | 1 | 160 / 12 | 0.4 | xo_mech_gun_mag | 11.2 | alien_magnetic_lmg |
| wraith.soldier magnetic | 10 | 72 / 0 | 0.2 | xo_mech_gun_mag | 11.3 | alien_magnetic_rifle |
| sebillian.noncom plasma | 2 | 70 / 0 | 0.2 | xo_mech_gun_mag | 12.9 | alien_plasma_pistol |
| wraith.soldier xo_magnetic_sniper | 1 | 72 / 0 | 0.2 | xo_mech_gun_mag | 13.3 | alien_magnetic_sniper |
| secton.warrior plasma | 6 | 85 / 10 | 0.2 | xo_mech_gun_mag | 14.1 | alien_plasma_pistol |
| psyon.engineer | 1 | 90 / 10 | 0.2 | xo_mech_gun_mag | 14.6 | alien_plasma_pistol |
| psyon.noncom plasma | 1 | 72 / 0 | 0.2 | xo_mech_gun_mag | 14.6 | alien_plasma_pistol |
| secton.noncom plasma | 2 | 42 / 0 | 0.1 | xo_mech_gun_mag | 15.4 | alien_plasma_pistol |
| secton.soldier plasma | 8 | 55 / 5 | 0.1 | xo_mech_gun_mag | 15.4 | alien_plasma_pistol |
| cleaner.soldier | 7 | 60 / 0 | 0.2 | xo_mech_gun_mag | 16.5 | ballistic_rifle_cleanermag |
| mantid.noncom biter | 3 | 55 / 0 | 0.1 | xo_mech_gun_mag | 28.2 | alien_biter_launcher |
| mantid.soldier | 7 | 55 / 0 | 0.1 | xo_mech_gun_mag | 28.2 | alien_biter_launcher |
| mantid.warrior | 4 | 80 / 0 | 0.2 | xo_mech_gun_mag | 28.2 | alien_biter_launcher |
| drone.gundrone | 1 | 110 / 15 | 0.3 | xo_mech_gun_mag | never | xo_gundrone_twin |
| mentarch.mentarch | 1 | 60 / 25 | 0.2 | xo_mech_gun_mag | never | alien_mentarch_cannon |
| reaper.reaper | 8 | 100 / 0 | 0.3 | xo_mech_gun_mag | never | - |
| servitor.servitor | 4 | 60 / 20 | 0.2 | xo_mech_gun_mag | never | alien_servitor_cannon |

### Timberwolf Mech, day 194

| Enemy | Most in a crew | HP / armour | falls after | to | kills the hull alone after | with |
|---|---|---|---|---|---|---|
| drone.gundrone_heavy | 1 | 380 / 50 | 1.9 | xo_mech_cannon_mag | 3.9 | xo_goliath_cannon |
| psyon.warrior xo_lance | 1 | 120 / 20 | 0.2 | xo_mech_cannon_mag | 5.5 | alien_lance |
| wraith.warrior xo_lance | 1 | 120 / 0 | 0.2 | xo_mech_cannon_mag | 5.5 | alien_lance |
| sebillian.warrior xo_lance | 1 | 135 / 0 | 0.3 | xo_mech_cannon_mag | 5.9 | alien_lance |
| mantid.warrior xo_lance | 1 | 80 / 0 | 0.2 | xo_mech_cannon_mag | 6.0 | alien_lance |
| andron.warrior xo_lance | 1 | 60 / 35 | 0.2 | xo_mech_cannon_mag | 6.5 | alien_lance |
| wraith.warrior xo_wave_rifle | 14 | 120 / 0 | 0.2 | xo_mech_cannon_mag | 6.8 | alien_wave_rifle |
| drone.cyberdrone | 2 | 150 / 15 | 0.3 | xo_mech_cannon_mag | 6.9 | alien_cyberbeam |
| mantid.warrior xo_wave_rifle | 1 | 80 / 0 | 0.2 | xo_mech_cannon_mag | 7.2 | alien_wave_rifle |
| sebillian.warrior xo_wave_rifle | 10 | 135 / 0 | 0.3 | xo_mech_cannon_mag | 7.5 | alien_wave_rifle |
| psyon.warrior xo_wave_rifle | 10 | 120 / 20 | 0.2 | xo_mech_cannon_mag | 8.3 | alien_wave_rifle |
| sebillian.warrior fusion | 3 | 135 / 0 | 0.3 | xo_mech_cannon_mag | 8.5 | alien_fusion_lmg |
| wraith.warrior xo_plasma_shotgun | 2 | 120 / 0 | 0.2 | xo_mech_cannon_mag | 9.2 | alien_plasma_shotgun |
| wraith.warrior fusion | 6 | 120 / 0 | 0.2 | xo_mech_cannon_mag | 9.3 | alien_fusion_rifle |
| mantid.warrior fusion | 1 | 80 / 0 | 0.2 | xo_mech_cannon_mag | 9.4 | alien_fusion_rifle |
| sebillian.warrior fusion_rifle | 1 | 135 / 0 | 0.3 | xo_mech_cannon_mag | 9.6 | alien_fusion_rifle |
| psyon.warrior xo_plasma_shotgun | 1 | 120 / 20 | 0.2 | xo_mech_cannon_mag | 10.2 | alien_plasma_shotgun |
| psyon.warrior fusion | 5 | 120 / 20 | 0.2 | xo_mech_cannon_mag | 10.4 | alien_fusion_rifle |
| wraith.guard | 1 | 100 / 0 | 0.2 | xo_mech_cannon_mag | 10.7 | alien_wave_pistol |
| sebillian.officer | 4 | 150 / 0 | 0.3 | xo_mech_cannon_mag | 11.4 | alien_plasma_lmg |
| wraith.officer | 1 | 100 / 0 | 0.2 | xo_mech_cannon_mag | 11.4 | alien_plasma_rifle |
| wraith.officer plasma | 1 | 100 / 0 | 0.2 | xo_mech_cannon_mag | 11.4 | alien_plasma_rifle |
| andron.warrior fusion | 3 | 60 / 35 | 0.2 | xo_mech_cannon_mag | 12.1 | alien_fusion_rifle |
| wraith.warrior plasma | 7 | 120 / 0 | 0.2 | xo_mech_cannon_mag | 12.2 | alien_plasma_rifle |
| mantid.warrior plasma | 2 | 80 / 0 | 0.2 | xo_mech_cannon_mag | 13.0 | alien_plasma_rifle |
| brute.officer plasma | 1 | 200 / 12 | 0.4 | xo_mech_cannon_mag | 13.4 | alien_plasma_lmg |
| sebillian.warrior plasma_rifle | 2 | 135 / 0 | 0.3 | xo_mech_cannon_mag | 13.4 | alien_plasma_rifle |
| brute.soldier xo_plasma | 1 | 160 / 12 | 0.3 | xo_mech_cannon_mag | 13.9 | alien_plasma_lmg |
| psyon.officer | 4 | 110 / 30 | 0.2 | xo_mech_cannon_mag | 14.9 | alien_plasma_rifle |
| andron.warrior | 6 | 60 / 35 | 0.2 | xo_mech_cannon_mag | 16.7 | alien_plasma_rifle |
| andron.warrior plasma | 5 | 60 / 35 | 0.2 | xo_mech_cannon_mag | 16.7 | alien_plasma_rifle |
| psyon.warrior xo_plasma_sniper | 3 | 120 / 20 | 0.2 | xo_mech_cannon_mag | 16.8 | alien_plasma_sniper |
| sebillian.warrior xo_plasma_sniper | 2 | 135 / 0 | 0.3 | xo_mech_cannon_mag | 16.8 | alien_plasma_sniper |
| wraith.warrior xo_plasma_sniper | 3 | 120 / 0 | 0.2 | xo_mech_cannon_mag | 16.8 | alien_plasma_sniper |
| brute.guard | 1 | 140 / 12 | 0.3 | xo_mech_cannon_mag | 17.1 | alien_wave_pistol |
| andron.guard | 1 | 80 / 35 | 0.2 | xo_mech_cannon_mag | 17.9 | alien_matergy_lmg |
| mantid.noncom plasma | 1 | 55 / 0 | 0.1 | xo_mech_cannon_mag | 17.9 | alien_plasma_pistol |
| wraith.noncom plasma | 4 | 72 / 0 | 0.1 | xo_mech_cannon_mag | 19.8 | alien_plasma_pistol |
| sebillian.noncom plasma | 1 | 70 / 0 | 0.1 | xo_mech_cannon_mag | 23.4 | alien_plasma_pistol |
| secton.warrior fusion | 4 | 85 / 10 | 0.2 | xo_mech_cannon_mag | 24.4 | alien_fusion_pistol |
| secton.warrior plasma | 5 | 85 / 10 | 0.2 | xo_mech_cannon_mag | 25.5 | alien_plasma_pistol |
| psyon.engineer | 1 | 90 / 10 | 0.2 | xo_mech_cannon_mag | 26.4 | alien_plasma_pistol |
| psyon.noncom plasma | 1 | 72 / 0 | 0.1 | xo_mech_cannon_mag | 26.4 | alien_plasma_pistol |
| secton.noncom plasma | 2 | 42 / 0 | 0.1 | xo_mech_cannon_mag | 27.9 | alien_plasma_pistol |
| mantid.noncom biter | 3 | 55 / 0 | 0.1 | xo_mech_cannon_mag | 49.1 | alien_biter_launcher |
| mantid.warrior | 6 | 80 / 0 | 0.2 | xo_mech_cannon_mag | 49.1 | alien_biter_launcher |
| drone.gundrone | 2 | 110 / 15 | 0.2 | xo_mech_cannon_mag | never | xo_gundrone_twin |
| mentarch.mentarch_heavy | 1 | 120 / 35 | 0.2 | xo_mech_cannon_mag | never | alien_mentarch_heavycannon |
| reaper.reaper | 10 | 100 / 0 | 0.2 | xo_mech_cannon_mag | never | - |
| servitor.servitor | 4 | 60 / 20 | 0.1 | xo_mech_cannon_mag | never | alien_servitor_cannon |

### Enforcer Mech, day 274

| Enemy | Most in a crew | HP / armour | falls after | to | kills the hull alone after | with |
|---|---|---|---|---|---|---|
| drone.gundrone_heavy | 1 | 380 / 50 | 1.1 | xo_mech_cannon_ion | 7.1 | xo_goliath_cannon |
| andron.sniper | 1 | 300 / 45 | 0.8 | xo_mech_cannon_ion | 7.5 | xo_walker_cannon |
| mantid.elite xo_lance | 2 | 120 / 0 | 0.2 | xo_mech_cannon_pulse | 9.3 | alien_lance |
| psyon.elite xo_lance | 2 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 9.3 | alien_lance |
| sebillian.elite xo_lance | 1 | 240 / 0 | 0.4 | xo_mech_cannon_rail | 9.3 | alien_lance |
| wraith.elite xo_lance | 2 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 9.3 | alien_lance |
| andron.elite xo_lance | 1 | 120 / 45 | 0.2 | xo_mech_cannon_ion | 9.9 | alien_lance |
| mantid.elite xo_ion | 2 | 120 / 0 | 0.2 | xo_mech_cannon_pulse | 10.2 | alien_ion_rifle |
| wraith.elite xo_ion | 2 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 10.9 | alien_ion_rifle |
| psyon.elite xo_ion | 1 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 11.8 | alien_ion_rifle |
| andron.elite xo_ion | 2 | 120 / 45 | 0.2 | xo_mech_cannon_ion | 13.1 | alien_ion_rifle |
| sebillian.elite xo_dark_lmg | 1 | 240 / 0 | 0.4 | xo_mech_cannon_rail | 14.9 | alien_dark_lmg |
| wraith.elite xo_dark_rifle | 1 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 16.9 | alien_dark_rifle |
| sebillian.elite xo_mass_lmg | 9 | 240 / 0 | 0.4 | xo_mech_cannon_rail | 17.2 | alien_mass_lmg |
| wraith.elite xo_mass_lmg | 11 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 17.7 | alien_mass_lmg |
| sebillian.praetorian fusion | 1 | 320 / 0 | 0.5 | xo_mech_cannon_rail | 17.9 | alien_fusion_lmg |
| sebillian.leader | 2 | 275 / 0 | 0.5 | xo_mech_cannon_rail | 18.1 | alien_fusion_lmg |
| sebillian.leader fusion | 2 | 275 / 0 | 0.5 | xo_mech_cannon_rail | 18.1 | alien_fusion_lmg |
| sebillian.elite | 1 | 240 / 0 | 0.4 | xo_mech_cannon_rail | 18.4 | alien_fusion_lmg |
| sebillian.elite fusion | 1 | 240 / 0 | 0.4 | xo_mech_cannon_rail | 18.4 | alien_fusion_lmg |
| psyon.elite xo_dark_rifle | 1 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 18.6 | alien_dark_rifle |
| psyon.elite xo_mass_lmg | 11 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 18.8 | alien_mass_lmg |
| wraith.elite xo_mass_rifle | 3 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 19.5 | alien_mass_rifle |
| secton.elite xo_ion_pistol | 5 | 135 / 15 | 0.2 | xo_mech_cannon_pulse | 19.8 | alien_ion_pistol |
| brute.elite xo_mass_lmg | 1 | 265 / 12 | 0.4 | xo_mech_cannon_rail | 19.9 | alien_mass_lmg |
| mantid.elite fusion | 5 | 120 / 0 | 0.2 | xo_mech_cannon_pulse | 19.9 | alien_fusion_rifle |
| wraith.officer fusion | 1 | 100 / 0 | 0.1 | xo_mech_cannon_pulse | 20.1 | alien_fusion_rifle |
| andron.elite xo_mass_lmg | 3 | 120 / 45 | 0.2 | xo_mech_cannon_ion | 20.2 | alien_mass_lmg |
| sebillian.elite fusion_rifle | 2 | 240 / 0 | 0.4 | xo_mech_cannon_rail | 20.2 | alien_fusion_rifle |
| wraith.leader | 2 | 150 / 0 | 0.2 | xo_mech_cannon_pulse | 20.4 | alien_fusion_rifle |
| wraith.elite | 1 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 20.8 | alien_fusion_rifle |
| wraith.elite fusion | 1 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 20.8 | alien_fusion_rifle |
| brute.general | 1 | 320 / 25 | 0.5 | xo_mech_cannon_rail | 21.3 | alien_fusion_lmg |
| psyon.elite xo_mass_rifle | 4 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 21.5 | alien_mass_rifle |
| andron.elite xo_fusion_lmg | 4 | 120 / 45 | 0.2 | xo_mech_cannon_ion | 21.6 | alien_fusion_lmg |
| psyon.elite fusion | 4 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 22.9 | alien_fusion_rifle |
| psyon.leader | 2 | 160 / 40 | 0.3 | xo_mech_cannon_pulse | 22.9 | alien_fusion_rifle |
| sebillian.noncom xo_fusion_rifle | 1 | 70 / 0 | 0.1 | xo_mech_cannon_rail | 24.0 | alien_fusion_rifle |
| wraith.elite plasma | 4 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 25.7 | alien_plasma_rifle |
| mantid.elite | 3 | 120 / 0 | 0.2 | xo_mech_cannon_pulse | 26.9 | alien_biter_launcher_v2 |
| mantid.noncom fusion | 3 | 55 / 0 | 0.1 | xo_mech_cannon_pulse | 33.7 | alien_fusion_pistol |
| andron.elite plasma | 3 | 120 / 45 | 0.2 | xo_mech_cannon_ion | 34.2 | alien_plasma_rifle |
| psyon.elite xo_plasma_sniper | 1 | 175 / 30 | 0.3 | xo_mech_cannon_pulse | 38.6 | alien_plasma_sniper |
| wraith.elite xo_plasma_sniper | 1 | 175 / 0 | 0.3 | xo_mech_cannon_pulse | 38.6 | alien_plasma_sniper |
| mantid.noncom plasma | 2 | 55 / 0 | 0.1 | xo_mech_cannon_pulse | 38.9 | alien_plasma_pistol |
| wraith.noncom fusion | 4 | 72 / 0 | 0.1 | xo_mech_cannon_pulse | 42.8 | alien_fusion_pistol |
| wraith.noncom plasma | 2 | 72 / 0 | 0.1 | xo_mech_cannon_pulse | 43.3 | alien_plasma_pistol |
| psyon.noncom fusion | 1 | 72 / 0 | 0.1 | xo_mech_cannon_pulse | 46.8 | alien_fusion_pistol |
| sebillian.noncom fusion | 1 | 70 / 0 | 0.1 | xo_mech_cannon_rail | 50.6 | alien_fusion_pistol |
| secton.elite | 3 | 135 / 15 | 0.2 | xo_mech_cannon_pulse | 50.6 | alien_fusion_pistol |
| secton.elite plasma | 2 | 135 / 15 | 0.2 | xo_mech_cannon_pulse | 51.2 | alien_plasma_pistol |
| psyon.noncom plasma | 1 | 72 / 0 | 0.1 | xo_mech_cannon_pulse | 57.9 | alien_plasma_pistol |
| secton.noncom fusion | 2 | 42 / 0 | 0.1 | xo_mech_cannon_pulse | 60.2 | alien_fusion_pistol |
| secton.noncom plasma | 2 | 42 / 0 | 0.1 | xo_mech_cannon_pulse | 61.0 | alien_plasma_pistol |
| drone.cyberdrone | 2 | 150 / 15 | 0.2 | xo_mech_cannon_ion | never | alien_cyberbeam |
| drone.cyberdrone_heavy | 3 | 250 / 25 | 0.3 | xo_mech_cannon_ion | never | alien_cyberbeam_heavy |
| drone.gundrone | 1 | 110 / 15 | 0.1 | xo_mech_cannon_ion | never | xo_gundrone_twin |
| drone.gundrone xo_mass_twin | 2 | 110 / 15 | 0.1 | xo_mech_cannon_ion | never | xo_gundrone_twin_mass |
| mentarch.mentarch_heavy | 2 | 120 / 35 | 0.2 | xo_mech_cannon_pulse | never | alien_mentarch_heavycannon |
| reaper.alpha | 9 | 200 / 0 | 0.3 | xo_mech_cannon_pulse | never | - |
| reaper.reaper | 7 | 100 / 0 | 0.1 | xo_mech_cannon_pulse | never | - |
| servitor.elite | 3 | 45 / 10 | 0.1 | xo_mech_cannon_ion | never | xo_scuttler_gun |
| servitor.servitor_heavy | 5 | 120 / 35 | 0.2 | xo_mech_cannon_ion | never | alien_servitor_cannon_heavy |
