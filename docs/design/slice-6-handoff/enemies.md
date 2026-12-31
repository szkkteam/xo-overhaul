# From the enemies agent (slice 6): Lance carriers, Goliath, Walker

All files exist in `mods/_xo_next`; `validate` 0 errors, `xo_crews.py check` 0 problems. All numbers are calculated; nothing was seen in game.
Table: `balance/enemies.csv` (rows with `slice` 6; replaced rows of slices 2-5 got `until` 5). Tool: `tools/xo_crews.py`.

## Units
| | Goliath | Walker |
|---|---|---|
| Actor `groundcombat/actor/combatant/...` | `drone/default/gundrone_heavy` | `andron/default/sniper` |
| Armour item (GC + ST) | `item/armour/xo_goliath` | `item/armour/xo_walker` |
| ArmorID (vanilla body) | `cyberdrone_heavy` | `andron_tier2_large` |
| Default loadout | `drone^default^gundrone_heavy^default` | `andron^default^sniper^default` |
| HP / TU / accuracy / reflexes | 380 / 45 / 60 / 15 | 300 / 60 / 60 / 40 |
| Armour / penetration reduction | 50 / 16 | 45 / 15 |
| Resistance kinetic / energy / thermal | 55 / 60 / 50 % | 60 / 58 / 30 % |
| Gun (GC + ST) | `xo_goliath_cannon`, `xo_goliath_cell` (energy, never empty) | `xo_walker_cannon`, `xo_walker_clip` (kinetic, 30 rounds) |
| Damage / pen. / armour destruction / EMP | 105 / 30 / 28 / 33 | 78 / 28 / 24 / 18 |
| Fire | one shot for 48 % of its TU, so two a turn | burst of 3 for 29 TU, two a turn |
| Wreck (GC + ST) | `corpse_xo_goliath` = itself + `corpse_cyberdrone` | `corpse_xo_walker` = itself + `corpse_andron` |

- **EMP in the guns** is what makes them dangerous to a Siege or an Enforcer: it ignores armour and resistance, and it does nothing to soldiers.
- **Goliath:** `xo_goliath_shell` (60 HP) stops 75 % of the shots from the front and none from behind; view cone 30 instead of 45 degrees to each side; no Acoustic Scanners (a Gundrone has them); reflexes 15. It explodes like a Heavy Cyberdrone (75 thermal, radius 2.5).
- **Walker:** cannot be pinned, opens doors, takes stairs, no vaulting or climbing: all from the vanilla Andron. EMP hurts it.
- **Lance:** loadout `<species>^default^<soldier|warrior|elite>^xo_lance` for psyon, sebillian, wraith, mantid, andron. No Sectons.

## Where they stand (no head added; heads per gate are the same as in slice 5)
Gates add up: Recruit / Soldier / Veteran / Commander.
| Crews | Lances | Goliaths | Walkers |
|---|---|---|---|
| Destroyer, Scout from day 92, Observer, Abductions from doomsday on, terror 0-4, small base, UOO data raid | 1 | terror 4 and abduction 5: 1 from Soldier | - |
| Abductor (day 194) | 1 | 1 | - |
| terror 5-7 | 1 / 1 / 2 / 2 | 1 | - |
| medium base | 1 / 2 / 2 / 2 | 1 from Soldier, 1 more in the Cyberdrone wing | - |
| large base | 2 | 1, 1 more in the Cyberdrone wing | - |
| Cruiser (day 241) | 1 / 2 / 2 / 2 | 1 on Commander | 1 |
| Harvester | 1 / 2 / 2 / 2 | 1 | 1 from Veteran |
| Battleship | 1 / 2 / 2 / 2 | 1 / 1 / 1 / 2 | 1 from Soldier |
| UOO bridge | 1 / 2 / 2 / 2 | - | 1 |
| Endgame part 1 | 1 / 2 / 2 / 2 | 1 | 1 from Soldier |
| Endgame part 2 | 1 / 2 / 2 / 2 | 1 | 1 from Veteran |

- Not in small bases: they open on day 149, before the Goliath's day. The scout Destroyer of day 45-73 (`crew_destroyer_phase1`) has its Lance too.
- Reinforcement waves carry no Lance. Battleships: the new units use `Defender`, never `General`.

## Duels
`python tools/xo_hulls.py duel` reads these actors and crews by itself. `giants` still uses the block `ASSUMED`: **weapons agent, please replace it** with the numbers above. The tool leaves the shell out: at the front add about one hit.
Turns; each hull with its best gun of `hulls.csv`; "two" = the first draws all fire until it falls.

| Hull | Goliath falls / kills the hull | alone | two | Walker falls / kills the hull | alone | two |
|---|---|---|---|---|---|---|
| Hunter | never / 1.0 | loses | lose | never / 1.2 | loses | lose |
| Scimitar | 5.1 / 2.0 | loses | win, one lost | 4.5 / 2.0 | loses | win, one lost |
| Siege | 5.7 / 4.9 | loses | win | 1.0 / 5.0 (Fusion rockets) | wins, 19 % HP gone | win |
| Spiritwolf | 2.8 / 2.4 | loses | win | 2.4 / 2.3 | loses | win |
| Timberwolf | 1.9 / 3.9 | wins, half its HP gone | win | 1.7 / 3.9 | wins, 42 % HP gone | win |
| Enforcer (open) | 1.1 / 7.1 | wins, 15 % HP gone | win | 0.8 / 7.5 | wins, 11 % HP gone | win |

- **Hunters need the flank.** Corrected by the weapons agent (2026-12-22, read in the game code): every rocket wears armour even when it does no damage, so the first volley strips the plate. With Alenium rockets (day 170) from the side or behind, two Hunters take 33 % of a Goliath's and 68 % of a Walker's HP in turn 1, 43 % / 86 % with all rockets. One alone never wins; from the front the Goliath's shell stops 75 % of the shots. No numbers changed.
- **Four soldiers** with the day's machinegun or rifle bring a Goliath down in 1 to 2 turns. Infantry stays the best answer.
- One Lance alone: Hunter 1.7-1.8 turns, Scimitar 2.8-3.3, Spiritwolf 3.5-4.1, Timberwolf 5.5-6.5, Siege 6.1-7.2, Enforcer 9.3-9.9.

## Crew : squad (`python tools/xo_crews.py phases`)
The squad now holds machines, each in a soldier's seat: day 73 two Hunters, day 194 two Scimitars and two Spiritwolves, day 241 two Sieges and two Timberwolves, day 320 two Sieges and two Enforcers.

| Phase | Slice 5, no machines | With machines, crews of slice 5 | Now |
|---|---|---|---|
| 1 | 0.308 | 0.308 | 0.308 |
| 2 | 0.372 | 0.395 | 0.405 |
| 3 | 0.371 | 0.360 | 0.374 |
| 4 | 0.401 | 0.343 | 0.366 |
| 5 | 0.378 | 0.328 | 0.353 |
| endgame | 0.381 | 0.330 | 0.343 |
| bridge, not judged (waves come on top) | 0.266 | 0.229 | 0.228 |

- Highest minus lowest: 9.7 points, limit 10. **There is almost no room left:** phase 1 is untouched and holds the low end, phase 2 the high end, because Hunters shoot weaker than the soldiers whose seats they take.
- A Lance does less to soldiers than the gun it replaces. To keep pace, some Elites got Mass guns and some Warriors Fusion or Wave guns (note "phase ratio with machines in the squad").
- The endgame row counts two Enforcers from `hulls.csv`, status OPEN. Another machine there changes it.

## For the others
- **Tree agent:** ids and days are as you have them. One sentence is not true yet: "it turns so slowly" (`xo_dis_goliath`). Turning costs 1 TU per 45 degrees for everybody, and an alien turns free of charge when it shoots. True today: the plate covers only its front, and it sees little to the sides. Keep the sentence only if the code below is built.
- **C# engineer, slow turret (needs code, no data field exists):** `Common.Boards.System/TurnAct.cs`: `IsFreeTurn` gives false for rank `gundrone_heavy`, and its `CostToTurnTo` counts 8 TU per 45 degrees. Its two shots leave 1 TU, so every turn then costs it one shot. `CostToTurnTo(Address, Direction, Address)` does not know the actor; its callers do.
- **C# engineer, looks:** `template` = `item/armour/xo_goliath` (scale 1.35, with gun and shell) and `item/armour/xo_walker` (1.45).
- **Unit artist:** paint for both armour items above, in the look of the finished wreck pictures (black iron, old brass, cobalt light). The Goliath gun hangs on the Cyberdrone's cannon, the Walker holds the Mass Machinegun.
- **Icon artist:** your two wreck pictures are entered (GC and ST). The `stunned` ones are unused: machines have no captive item.

## Only the game can show
1. Goliath: hovers, shoots two heavy shots, shell breaks first, wreck lies there afterwards. 2. Walker: takes stairs, keeps acting under heavy fire. 3. Lance carriers hold and fire the gun (body of the Plasma Sniper).
