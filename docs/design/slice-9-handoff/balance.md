# Slice 9, WP 2: the campaign for two players (2026-12-22, third version)

- `python tools/xo_balance.py` (45 s, 8 processes) writes `balance-table.md`. `python tools/xo_prices.py propose|check|sells` is the price curve (`funding|apply|verify` put it into a mod), `python tools/xo_money.py table|buys|lean|scout|gate` the income model.
- **The curve is in `mods/_xo_next` since 2026-12-23, `FUNDING` 0** (353 files, `balance/prices.csv`). Everything is calculated offline, nothing was measured in the game.
- Gates are read as in `slice-9-spec.md`, amendments 8, 9 and 14: the average player decides the money gate, the weak one is only shown.

## Corrected since the second version
- **The income was too low by $0.76M to 0.89M a month from day 89 on.** Vanilla's phase 2b adds $100,000 flat and 750 per point of calm to each of the six regions, by date, without any research (`projects/phases/phase2b.json`). Neither the scout nor I had counted it. The 0.9M a month of extra funding I asked for came from that gap. All money figures below are new.
- Still not counted, so there may be more: seven vanilla research projects that raise the funding too (all of them together about 0.97M a month at panic 50).

## Corrected since the first version
- **Money:** I had written that old kit has no sale value. That was wrong: our guns sell for 1.6 x their cash price. I had also left out the cores of a gun, the material of vanilla's planes and dropships and that of the Guardian and Colossus upgrades. All are in now. Artillery counts $25,000.
- **Guns:** not 15 but **8 MK steps have no handling gain at all**: Division MK2 heavy, minigun; Division MK3 smg, shotgun, heavy, minigun; Pulse MK2 minigun; Laser MK3 heavy. Laser MK3 rifle, shotgun and sniper have better accuracy (1.08 to 1.14 x the hits) and only lack the name in `mk_handling`. Gauss MK3 rifle, shotgun, sniper and the Division MK2 cannon gain by accuracy, not by the `clip` that is named. **Amendment 11 needs 8 steps, not 15.**

## Gates today (2026-12-23, after the cores; `_xo_next` with prices, handling gains, last tier and terror crews)
**All seven hold and every fixture is caught (gate 8).** Numbers per day: `balance-table.md`. The lab may still move, the tree was being worked on.
| Gate | Closest to its limit |
|---|---|
| 1 Guns | the 11 faults are gone |
| 2 Crews | phase 5 falls 7 points behind the squad, 10 allowed |
| 3 Machines | same as the baseline of 00:21; that says nothing changed since, not that the duels are fair (`xo_hulls.py check` does that) |
| 4 Strikes | small squad that stays loses 34.8 % of its guns, limit 35 % |
| 5 Air | weak: Harvester 1.9 planes lost, 2 allowed, with four planes |
| 6 Lab | weak 27 open projects at worst, 27 allowed; strong 13 on average on day 241, 13 allowed |
| 7 Money | average +2.5M, strong +3.5M, both on day 130; weak (only shown) -1.6M on day 241 |

Fixtures look for the very fault they cause, no longer for a higher number of faults. Tried with harmless inputs (not caught), with an old fault that ends at the same time and with a gate that is red already (still right) for guns and strikes.

## Singularity cores (2026-12-23)
- **The first Battleship comes only after the UOO bridge** (won about day 288 by our lab model [?]): then vanilla's phase 5 sends five, on about days 303, 314, 314, 325 and 325, and from day 336 the endless war 1.5 to 2.5 per wave (10 to 14 days). Before that nobody has a core, so AntiMatter MK4, Paragon and the last tier cannot be built, whatever day their research opens.
- **A Battleship carries 6 cores (vanilla 1): `CARGO` in `tools/xo_lasttier.py`.** Change it, `xo_lasttier.py gen _xo_next`, `xo_balance.py`, validate, deploy. It reaches running campaigns for every Battleship that appears after the update; one already on the map keeps its single core (read in the code, not tried). The core still sells for $500,000 but is no junk any more.
- Paid on a won crash or landing site only. A second core stands in the ship as a prop and pays unless it is destroyed (read from the files, not seen in game): not counted.
- `xo_money.py` now gives nobody more than his cores (`last_tier`): gun of each URSA, Paragons, URSA plates, torpedo; Paragons without a core are Warders. Money, crews and strikes use it. No gate counts MK4 guns. Air uses no Singularity Torpedo.
- Day 320, three Battleships so far, 55 % and 94 % of them won (`ASSUMED`): average 9.9 cores = 1 URSA gun and all 8.2 Paragons; strong 16.9 = 2 guns, 7.5 Paragons, 2 plates, torpedo, 4 over. The squad `xo_crews.py` measures against takes 11, which is checked. 6 is the smallest number that gives the average player that kit; the strong one would need 4.
- Cores that go into kit beyond the one the income table knows are paid back in the income (`cores`); spare ones count nothing. Without that the kit would be charged for cores the player found.

## The price curve (`prices.csv`, 232 rows)
Share of today's cash price that stays; material is cut as well, because it is half of the cost of a late gun.
| Opened | Guns: cash (material) | Rifle MK1 / last MK, cash | Suits: cash |
|---|---|---|---|
| up to day 130 | 100 % | unchanged | 100 % |
| 145 | MAG 60 % (70 %), Pulse MK3 85 % (80 %) | 120 -> 72k / 180 -> 108k | Stalker 80 %, Ripper 65 % |
| 194 | Rail 50 % (55 %), vanilla Gauss 55 % (70 %) | 200 -> 100k / 300 -> 150k | Colossus 60 % |
| 215 | Sonic 45 % (50 %), Gauss MK3 55 % (70 %) | 200 -> 90k / 300 -> 135k | Alphawolf 65 % (stays above Direwolf) |
| 274 | AntiMatter 45 % (50 %), Plasma 40 % (50 %) | 240 -> 108k / 480 -> 216k (MK4) | Vanguard, Sentinel, Warder, Devastator, Paragon 45 % |

MAG and Pulse MK3 open on day 145 but are first in hand at the checkpoint of day 194, so I counted them as "from day 194 on". Pulse MK3 cannot fall further: Pulse MK2 is from day 130 and keeps its price.
`xo_prices.py check`: no MK cheaper than the one before it, in cash or in all; no vanilla gun or suit for which one of ours is at least as good and not dearer; 4 fixtures caught.

## What it does ($M left)
| | 30 | 73 | 130 | 194 | 241 | 274 | 300 | endgame |
|---|---|---|---|---|---|---|---|---|
| **Average, day's kit, today** | +4.1 | +3.1 | +2.1 | +3.2 | -1.8 | +1.8 | +4.0 | +2.1 |
| **with the curve** | +4.1 | +3.1 | +2.4 | +5.0 | +3.8 | +9.3 | +14.4 | +15.1 |
| with the curve, buys every step | +4.1 | +3.2 | +0.5 | +2.3 | -5.0 | -0.7 | +2.0 | -1.2 |
| Strong, every step, today | +5.0 | +4.9 | +3.2 | +3.7 | +0.3 | +6.1 | +3.4 | -1.7 |
| with the curve | +5.0 | +4.9 | +3.4 | +5.0 | +4.7 | +11.6 | +13.2 | +11.8 |
| Weak, skips steps, today (only shown) | +4.2 | +3.0 | +1.6 | +2.5 | -4.1 | -1.9 | -6.6 | -8.2 |
| with the curve | +4.2 | +3.0 | +1.6 | +2.5 | -2.1 | +0.3 | +0.6 | +1.7 |

- **The curve ships alone, extra funding 0.** "Day's kit" means he skips the steps in between, the kindest reading. An average player who buys every MK for all seats is 5M short on day 241; he has to choose.
- I set his fleet (four planes, two machines) halfway between the other two before I saw the result.
- The strong player still cannot buy everything: on day 274 the rest of his list costs 88M.
- **If the income is lower:** at 0.9 x the average player is 0.3M short on day 241 (0.13M a month would do), at 0.8 x he is short from day 130 on, where only funding before phase 3 would help. At 1.5 x he has 50M over at the endgame.

- **"The curve makes the strong player poorer, -9.2M" (`items.md`) was a fault of the earlier `xo_money.py`:** in a mod with the curve it sold at the new prices but bought at the old ones of `weapons.csv` and `armour.csv`. The same scratch copy gives -1.0M (241), -0.2M (300) and -9.2M (endgame) without `balance/prices.csv`, and +5.5M, +14.7M and +13.5M with it. With the curve he pays $23M less for guns and suits and gets $10M less for old ones.
- **With slice 8 and the last tier in the mod:** the lowest point is average +2.5M, strong +3.5M (both day 130). One battery marker ($75,000) on every mission from day 170 costs them $1.6M and 2.3M by the endgame, the last tier once (gun and plates for each URSA, one torpedo) 2.6M and 4.4M; with both they end at +11.4M and +6.8M. The gate itself buys neither.

## Extra funding: one number
`FUNDING` in `tools/xo_prices.py`, $ a month for all six regions together, now **0**. `xo_prices.py funding 300000` prints the patch and what it does to the three players. The data has no date on day 194; the next one is phase 3 (29 June, day 180, first paid on 1 July = day 182). The patch adds vanilla's own funding effect to that phase.
To raise it: change the number, `xo_prices.py apply _xo_next --write`, validate, deploy. It reaches **new campaigns only**.

## What sells for more than half of its build cost
Build cost = cash and material at the full shop price. **198 of the 232 items today**, all at 50 % or less with the table:
- **180 guns**: AntiMatter 30, MAG 24, Rail 24, Sonic 24, Pulse 21, Division 18, Gauss 15, Plasma 14, Laser 10. Six sell for **more** than they cost: vanilla's plasma pistol, sniper and machine gun, v1 and v2 (105 %).
- **5 vanilla Accelerated guns** (64 to 73 %).
- **10 hulls, only when rebuilt from a wreck** (56 to 83 %): our seven machines, Combat Droid MK1, vanilla's MARS and sentry gun. Newly built ones are fine except the sentry gun (62 %).
- **3 cores**: stripping guns gives a core worth as much as the guns (100 %). Their sale price halves; as material they count what the stripped guns would have brought.
- Planes, dropships, suits: none. Grenades, markers, vehicle guns, plane weapons: cannot be sold.
- Left alone: alloys and alenium, which the workshop buys at the sale price (vanilla; no gain in it).

`python tools/xo_prices.py sells` prints every line.

## To put it into the mod (done on 2026-12-23; how to do it again)
**For whoever comes next:** `weapons.csv`, `armour.csv` and `hulls.csv` still hold the old prices; change a price in `balance/prices.csv`. Run `python tools/xo_prices.py verify _xo_next` after your own generators.
```
python tools/xo_prices.py propose                  # only if slice 8 or 9 changed a price: makes the table again
python tools/xo_prices.py apply _xo_next           # list
python tools/xo_prices.py apply _xo_next --write   # 353 files: 292 of ours, 61 .patch files for vanilla's
python tools/x2.py validate _xo_next
python tools/xo_prices.py verify _xo_next          # before every freeze
```
- It copies the table to `balance/prices.csv`, from then on the source, and leaves `.xo_prices.json` in the mod. Only in a mod with that file do `xo_gen.py weapons` and `xo_machines.py gen` give the new prices, so a later run cannot bring the old ones back and the frozen slices stay as they are.
- A price that is neither the table's old nor its new one stops everything, and nothing is written.
- `branches.csv`, `armour.csv` and `hulls.csv` keep the old prices. **After `apply`, edit `balance/prices.csv`, not those.**
- Tried on a full scratch copy of the workspace: second run changes nothing; `xo_gen.py` (slice 7 and 8) and `xo_machines.py gen` afterwards change nothing; validate 0 errors; funding 900,000 and back to 0 clean. `xo_gen.py weapons` before and after my change: byte-identical for slices 3 to 6 and for `_xo_next` with 7 and 8 (slice 2 cannot be made from today's tables by either version).
- `xo_strike.py` price gate with the curve, by hand: two markers against half a rifle x 1.16, limit 1.25. The tool itself still reads `weapons.csv`.

## Open
- **After `apply` the money gate reads a little better than the plan** (strong +13.5M instead of +12.0M at the endgame): a core then costs a player only its new sale price, half of the old one. The rule "at most half of the build cost" counts a core as the two captured guns it is made of (20,000 to 50,000), not as its new sale price; by that price some guns would stand at about 60 %, still a loss for whoever builds to sell.
- **Supply is checked for singularity cores only,** not whether a weak player finds enough alenium and captured-gun cores for 23 guns of the newest kind. The model only counts their money value.
- "Skips steps" means: on each checkpoint he has only ever bought the kit of that day. It is the kindest reading; the weak player who buys every step ends at -7.6M with the curve.
- Assumed (`ASSUMED` in `xo_money.py`): panic, missions flown, UFOs shot down, share sold, staff, bases, losses. Left out: training, plane modules and weapons, plates.
- Other tools: `xo_tree.py` takes no lab share and no way of choosing (changed in memory in my helper processes); `xo_strike.py` fixes the small squad at 16 seats; `xo_crews.ratios()` takes no player.
