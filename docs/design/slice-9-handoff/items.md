# Slice 9, items: handling gains (amendment 11) and the last tier (section C)

**Applied to `balance/`, `tools/` and `mods/_xo_next` on 2026-12-23**, with the eight pictures. "Not applied" and the apply commands below describe the state before. Calculated, not tried in the game.
- **Prices of the three last-tier items: only `balance/prices.csv`** (change `new_cash` or `new_items`, then `xo_prices.py apply _xo_next --write`). The costs in `weapons.csv` and `hull_plates.csv` are only the old value the price tool checks against. The torpedo is a row of class `upgrade`: its project makes nothing for the stores.
- **Gate 2, day 300: -10 points, just over the limit**, until the terror crews (`enemies.md`) are in; before this step it was -8.
- **Undo** also needs the three rows out of `prices.csv` and `.xo_prices.json`, and the pictures.

Part 1: a handling gain for the 8 MK steps that had none. Part 2: singularity gun, singularity torpedo, last URSA plate.

## Known leftovers
- `item/weapon/alien_matergy_rifle` and the loadout `psyon^default^noncom^xo_fusion_rifle`: nobody uses them. They stay, because frozen slices shipped their ids and a save may name them.
- **Singularity core** (`xo_lasttier.py`, `alien_singularity_core.patch`): it has a Description now, but the rows of the stores and the sale screen have no tooltip, so nothing in the game shows it there; the warning also belongs on a research page. The patch takes the `Junk` mark off, or "select junk" would offer every core for sale.

# Part 1: handling

**Not applied.** Nothing in `balance/`, `tools/xo_gen.py` or `mods/_xo_next` was changed. The cells are in `handling.csv` (26, old and new value each), the texts need `handling-text.patch`.
Calculated in a scratch copy, nothing was tried in the game. Follows the corrected list in `balance.md` (8 steps without a gain, 3 without a name).

## The gains
Step = damage per turn against the MK before, lowest and highest of: 50 and 60 TU; no armour, that day's thick armour, the day's mix. Limit 1.25.

| Gun | Field | Old | New | Step | What the player notices |
|---|---|---|---|---|---|
| Division SMG MK3 | reload TU | 15 | 10 | 1.03-1.25 | reloads for less than a snap shot (12) |
| Division Shotgun MK3 | weight | 12 | 9 | 1.05-1.21 | room for one more thing in the pack |
| Division Machinegun MK2 | reload TU | 40 | 30 | 1.11-1.24 | with 57 TU a reload and a short burst in one turn |
| Division Machinegun MK3 | belt (keeps reload 30) | 75 | 85 | 1.10-1.22 | after five long bursts there are still two short ones in the belt |
| Division Minigun MK2 | weight | 24 | 20 | 1.03-1.22 | easier to carry |
| Division Minigun MK3 | reload TU (keeps weight 20) | 50 | 40 | 1.03-1.24 | a reload no longer takes the whole turn |
| Pulse Minigun MK2 | weight | 24 | 20 | 1.07-1.15 | easier to carry |
| Laser Machinegun MK3 | reload TU | 40 | 30 | 1.13-1.22 | with 57 TU a reload and a short burst in one turn |

- **Carried on:** Pulse Minigun MK3 also gets weight 20 (from 24), or it would be heavier than the MK2. Its own gain stays the bigger drum. Step 1.13-1.19.
- **Only named:** `branches.csv`, `laser`, `mk_handling`: empty -> `-;-;accuracy`. True for rifle, shotgun and sniper, which are not changed; the machinegun's gain is the reload, and its text says so.
- **Not touched, they gain by accuracy:** Gauss MK3 rifle, shotgun, sniper and Division Cannon MK2. `clip` is still their name in `mk_handling`; `xo_gen.py tune` reads that word, so I left it.
- **Three of the eight gains are weight** (shotgun, both MK2 miniguns). Weight does not show in the damage per turn. Cheaper shots or bigger drums there broke the limit.
- For a veteran with 62 to 70 TU, where the rule does not look, the highest steps are: Laser Machinegun MK3 1.30, SMG MK3 1.28, Division Machinegun MK2 and MK3 1.27. (A belt of 90 to 100 would give the MK3 1.32 to 1.37.)
- **Do not run `xo_gen.py tune --write` or `xo_ladder.py tune` afterwards** without looking at these rows: a solver may set them anew.

## Texts
The eight guns say their gain in the workshop text, and seven also in the item text, for example "It reloads in 30 Time Units, a quarter faster than the MK1." The Laser Machinegun says it only in the workshop, because its item text is vanilla's. For this `handling-text.patch` lets `xo_gen.py` print the column `blurb` of a gun; a gun without one keeps its text.

## Apply (after slices 7 and 8 are frozen)
Independent of the price proposal: other cells of the same rows, either one first, not both at the same moment. In `C:/workspace/xenonauts-mods`, with Git Bash:
```
python tools/xo_handling.py                      # must say: 26 of 26 cells fit
python tools/xo_handling.py --write
git apply docs/design/slice-9-handoff/handling-text.patch
python tools/xo_gen.py scale --write             # must print no ERROR
python tools/xo_gen.py weapons _xo_next --slice 7 --no-research --ids '^(xo_division_(heavy_mk[23]|minigun_mk[23]|shotgun_mk3|smg_mk3)|xo_laser_heavy_mk3|xo_pulse_minigun_mk[23])$'
python tools/xo_ladder.py table                  # 0 broken rule(s)
python tools/xo_balance.py guns                  # gate 1 holds
python tools/x2.py validate _xo_next
```
Never with `--clean`. Back: `python tools/xo_handling.py --undo --write`, then `scale` and `weapons` again.

## Proof in the scratch copy
| Check | Before | After |
|---|---|---|
| `xo_balance.py guns`, gate 1 | 11 broken | holds, both fixtures caught |
| `xo_ladder.py table` | | 0 broken rules |
| `xo_gen.py scale` | | no error, a second run changes nothing |
| `xo_balance.py`, gates 2 to 7 | | same values as before, including the money faults that were there |
| Files that change in `_xo_next` | | 18: nine guns, one belt, eight workshop projects |

# Part 2: the last tier (WP 3)
**Not applied.** Rows in `last-tier.csv` (three new rows, one new plate row, one changed cell, one new column), changes to five tools in `last-tier.patch`, the torpedo's two files come from `tools/xo_lasttier.py`. Calculated and built in a scratch copy, nothing was tried in the game.

| Item | Values | Against the step before | Price |
|---|---|---|---|
| `xo_mech_gun_singularity`, Singularity Mech Gun | damage 310, penetration 60, armour wear 28, suppression 70, energy, no EMP; normal shot 26 TU, aimed 40 TU; magazine 24 | Pulse Mech Cannon (168 / 26 / 16 / 46; 18 and 26 TU; magazine 24), both on the URSA with full TU: **1.17 on the mix of day 300** (915 against 782), 1.15 at armour 0, 1.18 at 30, 1.26 at 40, 1.44 at 60. Three shots a turn instead of five, magazine for eight turns instead of less than five | $330,000, 12 alloys, 12 alenium, 1 AntiMatter Core, 1 singularity core |
| `xo_ursa_plate_full`, URSA Singularity Plates | armour 75, penetration reduction 30, kinetic and energy 90%, thermal 50% | Composite Plates (60 / 25 / 87% / 35%): the URSA lives 1.04 x as long under Lances, 1.09 x under the Walker's cannon, about 1.3 x under machineguns | $300,000, 25 alloys, 2 ultradense alloys, 1 singularity core, 600 man-hours |
| `xo_air_singularity`, Singularity Torpedo | damage 143-177, armour wear 45, penetration 45, all else as tier 4 | Tier 4 (125-155 / 40 / 45): 1.24 against a Battleship, 1.18 against Cruiser and Harvester. Four of them take 67% of a Battleship, before 57% | $500,000, 30 alloys, 60 alenium, 1 singularity core, 350 man-hours; once for all bases |

- **Prices on the new curve:** the gun stands beside the AntiMatter Minigun MK4 ($324,000 in `prices.csv`). `prices.csv` has no row for any of the three, so nothing overlaps. None of them can be sold. The price layer of `xo_gen.py` and `xo_machines.py` keeps its prices when they run again (tested).
- **Right to mount:** the gun fits the URSA alone (slot rule), and its build needs both researches, `xo_singularity_weapons` and `xo_mech_ursa_full`. The table names only the first, because `xo_tree.py check` allows one; the second stands in `xo_gen.py` (`URSA_ONLY`).
- **Character:** few, very heavy shots. One brings down most aliens (120 to 240 Health), the Pulse cannon often needs two. The price is that a longer move costs more: by TU left it does 1.25 x the Pulse cannon at 54 to 66, 0.95 at 72, 1.4 at 78 to 84. Against the Goliath and the Walker the Ion cannon stays best, because of its EMP. No blast area: that would need a shell of its own.
- **Torpedo:** an upgrade like tier 4, and it needs tier 4 built first. It keeps the equipment id `torpedo_tier4`, so there is no new hangar layer and the Angel H4 still takes two.
- **Text for the tree agent** (`tree_changes.csv`, row `xo_singularity_weapons`): "the heaviest gun we have for a mech" is true now and may stay.

## Pictures needed (no 3D models)
| File under `texture/` | Size | Until it is there |
|---|---|---|
| `groundcombat/ui/item/weapon/xo_mech_gun_singularity.png` | 560x224 | **needed**, no replacement |
| `groundcombat/ui/item/weapon/xo_mech_gun_singularity_mask.png` | 96x24 | **needed** |
| `groundcombat/ui/item/ammo/xo_mech_cell_singularity.png` | 112x224 | **needed** |
| `groundcombat/ui/item/armor/xo_ursa_plate_full.png` | 290x206 | vanilla's basic plate |
| `strategy/ui/engineering/xo_ursa_plate_full_project.png` | 248x165 | the URSA's picture |
| `strategy/ui/aircraft_weapons/xo_air_singularity.png` | 300x280 | tier 4 |
| `strategy/ui/aircombat/weapons/xo_air_singularity.png` | 100x34 | tier 4 |
| `strategy/ui/engineering/xo_air_singularity.png` | 248x165 | tier 4 |
After the last five are installed, run `xo_machines.py gen` and `xo_lasttier.py gen` again.

## Apply (after slices 7 and 8 are frozen; before or after part 1)
```
python tools/xo_handling.py --last-tier                      # must say: 70 of 70 cells fit
python tools/xo_handling.py --last-tier --write
git apply docs/design/slice-9-handoff/last-tier.patch
python tools/xo_gen.py scale --write                         # must print no ERROR
python tools/xo_gen.py weapons _xo_next --slice 9 --no-research --ids '^xo_mech_gun_singularity$'
python tools/xo_machines.py gen _xo_next --ahead xo_mech_ursa_full
python tools/xo_lasttier.py gen _xo_next
# now the tree agent's step 9 (tree.md), then:
python tools/xo_lasttier.py check _xo_next                   # 0 open points
python tools/xo_hulls.py check                               # all rules hold
python tools/xo_balance.py baseline                          # new duel table: the URSA has a new best gun
python tools/x2.py validate _xo_next
```
Before the tree's step the validator reports the two missing research projects; that is expected. Never with `--clean`.
Back: `python tools/xo_handling.py --last-tier --undo --write`, `git apply -R docs/design/slice-9-handoff/last-tier.patch`, and delete the ten files (`xo_mech_gun_singularity`, `xo_mech_cell_singularity`, `xo_ursa_plate_full`, `xo_air_singularity`).

## Decided and open
- **Price rule, decided and built:** the gun stays at $330,000. `xo_hulls.py` counts the hand guns at slice 9's prices (`balance/prices.csv`, else the draft) as soon as that table is applied or this gun is in `weapons.csv`: 3.4, wanted 2.0. Before that it uses the old prices: all six reports of the tool, and the checks with the frozen tables of slices 6 and 7, are the same as before the change. At double damage the gun still fails the rule.
- **Gate 3 of `xo_balance.py` reports a changed duel table** (20 lines, all of the URSA): the new gun is now the best against most enemies, which fall up to 0.1 turns sooner. Goliath 0.9 and Walker 0.6 turns as before, and what kills the URSA is unchanged. The new baseline is made when slice 9 is applied, not before.
- **Money, not from these items:** with the price layer applied, the strong player falls to -9.2M in the endgame (before: -1.6M), -1.0M on day 241 and -0.2M on day 300. The same with and without my rows, measured with the `xo_money.py` of 23:34. The model does not buy the new gun: two for his two URSAs would cost another $660,000 and two singularity cores.

## Proof in the scratch copy (parts 1 and 2 together)
| Gate | Result |
|---|---|
| `xo_ladder.py table` | 0 broken rules (hand guns, not touched by the gun's change) |
| `xo_hulls.py check` | all rules hold. New rule for this gun, against the strongest other gun of the URSA: at most 1.25 up to armour 30, 1.10 to 1.20 on day 300's mix, at least 1.15 at 40 and 60 |
| `xo_crews.py check` | 0 problems |
| `xo_crews.py phases`, crew : squad | phase 4 0.366 -> 0.358, phase 5 0.340 -> 0.326, endgame 0.330 -> 0.317 |
| `xo_balance.py crews` | holds. Closest: day 300 against phase 4, -7 -> -9 points, allowed are 10 |
| `xo_airsim.py gates` | same as before; it flies no singularity torpedoes. A separate simulation of days 334 and 360 gave the same wins with tier 4 and with the new one |
| **Together with the price layer** (`xo_prices.py apply`) | prices first or items first: the same files. A second run of every generator changes nothing, `xo_prices.py verify` finds 0 differences |
| `xo_tree.py check --build 9` with `tree_changes.csv` | 0 errors |
| `x2.py validate` after a trial run of the tree's steps 8 and 9 | 0 errors |

**Only the game can prove:** that the slot refuses the gun on a Timberwolf, and that the upgrade reaches torpedoes already on a plane.
