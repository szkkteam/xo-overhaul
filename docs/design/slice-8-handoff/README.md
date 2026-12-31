# Slice 8 "Hell Let Loose": board (started 2026-12-22)

Spec: `../slice-8-spec.md`. Live tests are allowed again (2026-12-22 23:10); runs go through the test harness agent only.
**Nobody writes into `mods/_xo_next/`, `balance/tech_tree.csv` or `src/` for slice 8 before the coordinator says that slice 7 is frozen.** New files (`tools/xo_strike.py`, `balance/strikes.csv`, `balance/clouds.csv`, this folder) are free now.

## Scout questions (numbers as in the spec): answers go into `scouts.md`, one section per number, with file:line
| Who | Questions |
|---|---|
| C# engineer | 2, 3, 8, 9 |
| C# reviewer | 1, 4, 6, 10 |
| Enemies and crews | 7 |
| 3D guns artist | 5 |

## Decided by the coordinator
- All five recommendations at the end of the spec are accepted (thrown marker; strike goes on after the caller's death; Frontline mission in slice 9; vanilla panic stays; long alien turns only with one setting).
- The one-turn warning is the rule everything else yields to. If a scout answer breaks it, stop and report.

## Building in `mods/xo_striketest` (spec amendment 22)
| Owner | Files there | Board file |
|---|---|---|
| Air weapons owner (now strikes and clouds) | manifest, `template/`, item texts | `strikes.md`, `clouds.md` |
| C# engineer | `src/`, `assembly/` | `code.md` |
| 3D guns artist | `art/xo_slice8_fx/`, `assetbundle/` | `art.md` |
| Icons | `art/xo_slice8_icons/` | `art-icons.md` |
| Unit painter | `art/xo_slice8_officers/` | `art-units.md` |
| Air tables owner | `tools/xo_strike.py`, `balance/strikes.csv`, `balance/clouds.csv` (numbers come from here) | `tables.md` |
| Enemies and crews | `xo_crews.py`, officers, loadouts, locals (scratch copy) | `enemies.md` |

Ids as in the spec: `xo_marker_artillery`, `xo_marker_battery`, `xo_marker_strafe`, `xo_marker_bomb`, `alien_beacon`; blueprints `xo_zone_<strike>`, `xo_shell_<strike>`; clouds as in section D.

## State (2026-12-22)
- Built as data in `mods/xo_striketest`: strikes, beacon, mortar, six clouds (`tools/xo_fire.py gen | check`). Not run in game.
- Done, first version: code modules (review running), whistle item, looks of marks and zones (in the test mod), field officers' paint (accepted; `art/xo_slice8_officers/`, `looks_slice8.json`).
- Done as well: code reviewed twice and fixed; 17 icons and 3 masks accepted and copied into the test mod.
- Content review done, its eight points fixed. Everything is ready for the merge.
- Waits for the slice 7 freeze: crew rows (`enemies_rows.csv`), research changes (WP 8), moving everything into `_xo_next`.
- **First live test: a countdown that ends in a blast** (batch `strikes`, running). No vanilla file has one and every strike depends on it.

## The merge into `_xo_next`, in this order (after `mods/_xo_slice7` is frozen)
State 2026-12-23 00:07: all six steps done; both reviews in (C# clean; content: research dead ends, missing warning, strikes below ground: all fixed). Frozen as `mods/_xo_slice8` (1.7.0, code 1.11.1), tables in `balance_frozen/`. **Live, 2026-12-23 00:27 (`s8_8_corners` 57/57, test mod): the mark's countdown lays zone and shells and both are gone exactly one round later [G]. **Live, 01:26, `_xo_slice8`: a real throw, impact one round later, a man on a shell tile hurt, the battery broke 39 of 164 walls and props, save and load at mark, zone and battery, limits, no warning no strike, strafing run: all [G].** Fault: `xo_liaison` without effect (biome trap in `LocalsModule`), fix in `_xo_next` 1.12.2. Still open live: marker from a fighter on station, lance by a real alien throw, whistle in the next turn, stronger zone marks.
1. Strikes owner: `python tools/xo_fire.py move _xo_next` (templates, bundle, pictures, whistle). Until step 4 `validate` reports six missing projects; expected.
2. Enemies agent: `enemies.md` section 10 with `tools/xo_officers.py` (field officers, armour, loadouts, looks, textures, crew rows into `balance/enemies.csv`).
3. C# engineer: end of `code.md` (modules, one `modules.json`, `UnityEngine.AudioModule` in the csproj), hook check.
4. Research tree: rows of spec G, amendments 2, 8, 30, 33 and the reward list in `strikes.md`; `xo_tree.py gen --slice 8`.
5. Gates: `x2.py validate`, `xo_fire.py check`, `xo_strike.py gates`, `xo_crews.py check`, `xo_tree.py check | verify | needs`, `xo_ids.py`, `xo_hookcheck.py`.
6. One reviewer over the merged mod, then README, catalog, slice plan, final test list; freeze as `mods/_xo_slice8`.
