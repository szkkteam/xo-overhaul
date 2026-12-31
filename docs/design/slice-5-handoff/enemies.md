# From the enemies agent: ids and numbers (final; all files exist in `mods/_xo_next`)

Nothing here has been seen in game. Actor paths are under `template/groundcombat/actor/combatant/`.

| Unit | Actor (species, rank) | Armour item (GC + ST `item/armour/...`) | ArmorID | Default loadout | HP |
|---|---|---|---|---|---|
| Psion Master | `psyon/default/general` | `xo_psion_master` | `psyon_powerarmour_purple` | `psyon^default^general^default` | 230 |
| Andronx | `andron/default/alpha` | `xo_andronx` | `andron_tier2_large` | `andron^default^alpha^default` (Mass LMG) | 260 |
| Scuttler | `servitor/default/elite` | `xo_scuttler` | `servitor` | `servitor^default^elite^default` | 45 |
| Brood Mother | `reaper/default/elite` (own actor; vanilla's `reaper/alpha` stays as it is) | `xo_brood_mother` | `alpha` | `reaper^default^elite^default` | 260 |
| Broodling | `biter/default/soldier` (own actor; vanilla's Symbiote stays as it is) | `xo_broodling` | `biter` | `biter^default^soldier^default` | 30 |

Every rank above is used by no other unit of its species.

## Items (each GC `item/corpse/` + ST `item/corpse/`)
| Item | What the body gives |
|---|---|
| `corpse_xo_psion_master` | itself + `corpse_psyon` |
| `captured_xo_psion_master` | itself + `captured_psyon` + **`corpse_xo_psion_master`** |
| `corpse_xo_andronx` | itself + `corpse_andron` |
| `corpse_xo_scuttler` | itself + `corpse_servitor` |
| `corpse_xo_brood` | itself + `corpse_reaper` |
| `captured_xo_brood` | itself + `captured_reaper` + `corpse_xo_brood` |
| `corpse_xo_broodling` | vanilla `corpse_biter`, dead or stunned (as vanilla's Symbiote) |

- **For the armour agent:** `corpse_xo_psion_master` is the final id. A stunned Master gives it together with his captive item, so taking him alive costs no shield. This is plain data: `RecoveredItems` is a list and every line in it is handed over [V code `RecoveredItemsComponent.Recover`]. Vanilla's captured officers use it for two captives (officer + common soldier); a corpse beside a captive does not occur in vanilla.
- Machines have no captive, as in vanilla.

## For the C# engineer
- **`psion`:** master = species `psyon`, rank `general`, armour template `item/armour/xo_psion_master`. Child of the vanilla Psyon Leader: abilities 106, 107, 108 inherited, 1 cast per round. Bravery 70, so he can be pinned like an Elite. At most one per crew, never at the same spawn type as a Praetor.
- **`andronx`:** unit = species `andron`, rank `alpha`, armour template `item/armour/xo_andronx`. While he is conscious: +15 Accuracy for alien machines within 10 tiles. Dead or stunned: every alien machine on the map loses its next turn. "Alien machines" = species `drone`, `servitor`, `andron` under the alien player; not `mechanical` (ours) and not `mentarch`. The +15 does not add up if two Andronx stand on a map (some vanilla files list more than one).
- **Scuttler and brood need no code.**
- **Praetor aura:** skip actors in `item/armour/xo_psion_master` (amendment 1).

## For the unit artist and `looks.json`
- `template` = `item/armour/<armour item>`; corpse parts: `xo_psion_master`, `xo_andronx`, `xo_scuttler`, `xo_brood`, `xo_broodling`.
- The corpse and captive items show your pictures. The `stunned` pictures of Andronx, Scuttler and Broodling are not used: there is no captive item for them.

## How the brood works (data, differs from amendment 4)
- Death trigger (134) -> harmless explosion (125, damage 0) whose `spawnInExplosion` puts our effect `blueprints/common/common/simple/effect/environmental/weapon_effects/xo_broodling.json` on 3 different tiles; that effect is a copy of vanilla's `biter.json` with our Broodling.
- Why: three spawn handlers on one death each look for the first free tile and could pick the same one. The explosion code picks different tiles. Vanilla uses every part, but not in this combination [GAME].
- In a narrow place fewer than three may appear. A stunned Mother leaves none.
- One value switches it: `BROOD` in `tools/xo_crews.py` (3 = brood on death, 0 = no brood, two Broodlings stand beside her instead); then `python tools/xo_crews.py write _xo_next`. The rows for 0 are in the CSV (`xo_broodling_beside`) and build without errors.

## Dark carriers
Loadouts `<species>^default^<elite|praetorian>^xo_dark_{rifle,lmg}` (Sectons: `xo_dark_pistol`), from the weapons agent's guns and `alien_dark_clip`. The first ones stand in Harvester crews (the only way into `xo_antimatter_tech`).

Exactly one stands beside the commander in every Harvester, on every difficulty. More: Battleships, terror 6-7, UOO bridge, both endgame parts and their reinforcements.

## Scuttler, exact numbers (for texts)
45 HP, shell 10, 90 TU. Short Ion Gun `xo_scuttler_gun` (own cell `xo_scuttler_cell`): bursts of 4, 36 damage + 14 EMP, range 12. Burst on death: 60 EMP, radius 2, weaker towards the edge, nothing else. It heals nobody.

## Where they stand (new units replace units that scaling added; no head is added)
| Unit | Crews |
|---|---|
| Psion Master, 1 per crew, every difficulty | Psyon Battleship, terror 7 Psyon, UOO bridge, endgame 1 and 2 |
| Andronx | Wraith Battleship (1, and vanilla's 3 `andron.alpha` from Increased), UOO bridge (1), endgame 1 (1), terror 7 Wraith (1 from Normal) |
| Scuttler | Psyon and Wraith Battleship, terror 6-7 Psyon and Wraith, endgame 1, and the `servitor.elite` that vanilla lists in terror 5 Wraith |
| Brood Mother | Sebillian Battleship, terror 6-7 Sebillian, endgame 2: 1 from Reduced, 2-3 on the hardest setting |
| Praetor, 1 per crew | Sebillian and Wraith Battleship, endgame 2 |

- **For the tree agent:** Scuttlers can already fall in terror 5 Wraith (about day 257), because vanilla lists that rank there. Your day tool does not see it. `xo_dis_scuttler` costs no lab time, so the day-274 rule holds; a gate on the Harvester datacore only would make it exact.
- **UOO data raid (day 262)** gets only units and guns of slice 4. A Dark gun there would open AntiMatter 12 days early.

## Endgame against 24 seats (`tools/xo_power.py`, armour 20)
| | Reduced | Normal | Increased | Excessive |
|---|---|---|---|---|
| Part 1: aliens per seat | 1.5 | 1.7 | 2.0 | 2.3 |
| Part 2, all 24 alive | 1.0 | 1.3 | 1.6 | 2.1 |
| Part 2, 17 alive (30 % lost, assumed) | 1.4 | 1.8 | 2.2 | 3.0 |

## Firepower, all phases (`python tools/xo_crews.py phases _xo_next`, 2026-12-22)
The **ratio** decides now: a crew's damage per turn : the squad's damage per turn, median over all variants and settings.

| Phase | Before | Now | Rule |
|---|---|---|---|
| 1 raids, month 1-3 | 0.31 | 0.31 | stays easy |
| 2 Destroyers, Scouts | 0.37 | 0.37 | reference |
| 3 Observers, Abductors, small bases, terror 0-3 | 0.30 | 0.37 | at least 0.9 x phase 2 |
| 4 Cruisers, Harvesters, bases, terror 4-5 | 0.40 | 0.40 | 1.0 to 1.1 x phase 3 |
| 5 Battleships, terror 6-7 | 0.37 | 0.38 | 1.0 to 1.1 x phase 3 |
| Endgame | 0.38 | 0.38 | 1.0 to 1.1 x phase 3 |
| UOO bridge without its four waves | 0.27 | 0.27 | not judged |

- **Squad:** best gun per class in hand on the day the mission type first appears (opening day + 15 days per MK, assumption), 16 seats, 20 from day 130, 24 from day 215, 20 on the bridge; against `balance/worn.csv`. With one fixed day per phase (194, 241) phase 3 would read 0.33 and phase 4 0.42, because bases come when Sonic MK3 is out.
- **Crews:** against the suits of the phase (`SUITS`), armour and penetration reduction as in `SingleTargetDamage`, no wear of the armour. A Dark gun does about twice a Fusion gun there. A base = primary + secondary + tertiary crew, as vanilla sends all three.
- **What phase 3 got:** Wave rifles, plasma snipers and shotguns for units vanilla lists, one shooter more per base part, two more per ship, terror and abduction crew, shooters instead of some Sectons, Servitors, Reapers and noncoms. No health, no Fusion before day 215, no research opens earlier. Rises 14 to 48 % per crew and setting, abduction 4 only 8 to 16 %.
- **Phase 4 and 5:** terror 4-5 up to +15 %, terror 6 Psyon and terror 6-7 Wraith about +4 %. Harvesters (0.47) and medium and large bases (0.42, 0.50) are above their phase already, so they got nothing.
- **Slice 5, first pass:** Dark and Mass guns taken back in Battleships, bridge, endgame parts and waves. No crew is above +35 % against slice 4.
- **Not in the numbers:** Psion Master, Brood Mother, Broodlings, Reapers and biters. Those crews are harder than shown and were not raised.
- **Spawn places** (fewest of a ship's interiors against its largest crew; `General` units may start outside): Scout 16/26, Destroyer 24/33, Observer 48/31, Abductor 54/46, Cruiser 37/41, Harvester 176/52, Battleship 112/67. At the limit: Scout, Destroyer, Cruiser, and the patrol places of the Battleship (8 for 10 to 16). None of these got a unit more.

## Rows in `balance/enemies.csv`
Ids `xo_psion_master`, `xo_andronx`, `xo_scuttler`, `xo_brood`, `alien_dark_rifle`, `alien_dark_lmg`, `alien_dark_pistol`.
