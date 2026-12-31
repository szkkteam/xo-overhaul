# Slice 8, WP 2: strikes as built in `mods/xo_striketest` (strikes and clouds owner, 2026-12-22)

Made by `python tools/xo_fire.py gen xo_striketest` from `balance/strikes.csv`; checked by `xo_fire.py check xo_striketest` (a few seconds, 9 broken chains must be caught). Never edit the made files by hand.
**Read from code and checked as files. Nothing has run in the game.** In `xo_striketest` the builds have no research gate, because the slice 8 projects do not exist there; for any other mod the tool writes the gate.

## Blueprints
Folder `GC-::-blueprints/common/common/simple/effect/environmental/strike/`. `<s>` = `artillery`, `battery`, `bomb`, `mortar`, `strafe`; the beacon's are called `lance`.

| Blueprint | Laid by | Countdown | Does |
|---|---|---|---|
| `xo_mark_<s>` | the thrown item, on one tile | 1 | throws the dud and the shells, then goes |
| `xo_shell_<s>`, `xo_shell_<s>_2` ... `_n` | the mark | `delay` | one blast each, then goes. Priorities 1001 ... 1000+n |
| `xo_shell_none` | the mark | 1 | the dud: harmless, takes the first tile of the list, which always gets a spawn. Priority 1100 |
| `xo_zone_<s>` | **the code** | `delay` | hurts nobody; `morale` 36 makes the AI leave |
| `xo_shell_lance` | the beacon itself, centre tile | 2 | one blast on five tiles |
| `xo_zone_lance` | **the code**, when the beacon lands | 2 | as above |
| `xo_mark_strafe` | the thrown item | 1 | goes; the code lays `xo_shell_strafe` and `xo_zone_strafe` on nine tiles |

- **Mark and zone have no Priority.** Such an effect shares its tile with smoke and shells, erases nothing and is erased by nothing. With a Priority the zone would eat the smoke on the field.
- **Deviation from amendment 9 (beacon marks five tiles directly):** the beacon puts one shell on the centre tile, the zone shows the five. A five-tile effect explodes in the middle of what is left of it, beside a wall that is another place (`tables.md` says the same).
- **Markers and mortar rounds carry `SearchNeighboursForSpace`:** on solid cover the game would drop the mark, so it takes the free neighbour tile nearest to the thrower. It does the same when somebody stands on the tile. With no free neighbour the strike is still lost. The beacon has no such style, it must stay on its target.
- The beacon's throw has no worth to the AI until the item has counted two round ends (`enemies.md` 2).

## Items
| Id | Pair | Build |
|---|---|---|
| `xo_marker_artillery`, `xo_marker_battery` | `item/weapon/` | one piece, after `xo_fs_artillery` / `xo_fs_heavy_battery` |
| `xo_marker_strafe`, `xo_marker_bomb` | `item/weapon/` | none, handed out by the code; not in the armoury |
| `xo_vehicle_mortar` | `item/weapon/` + `item/ammo/` | after `xo_fs_heavy_battery`; second vehicle slot, own ammunition standard `xo_mortar`, 4 rounds |
| `alien_beacon` | `item/weapon/` | none; one per field officer |

## Others need to know
- **Tree agent:** `xo_fs_heavy_battery` asks for `item/xo_spotter_beacon`. The recovered beacon is `item/weapon/alien_beacon`.
- **Tables owner:** nothing to change, all rows are used as they are.
- **Looks** (`art/xo_slice8_fx/`, bundle `xo_strike_fx_assets`, wired in `LOOK` at the top of `tools/xo_fire.py`): shell `xo_strike_ring`, our zone `xo_strike_zone`, alien zone `xo_strike_column`, lance `xo_strike_lance`, mark vanilla `smoke`. The dud looks like one more zone tile, because no shell falls there.
  - **All of them need the script `SimplePrefabFootprintVisualization`, the shells too.** Every spawn sits at the centre of the blast and only its footprint lies on the tile (`ExplosionDamage.cs:404-429`); without the script all rings would lie on the centre tile. All four prefabs carry it.
- **Light: only on the zone blueprints**, range = zone radius + 1 (artillery 5, battery 7, bomb 5, mortar 4, strafe 5 from the middle of the line, lance 3), intensity 255, angle 360. A shell can be dropped on a blocked tile, the zone always exists. So a mark is dark at night until its zone lies.
- **Icons:** wired in, file name = id (`art-icons.md`); the three turrets have their own `Portrait` and `Silhouette`.

## The move into `_xo_next` (after the freeze of slice 7)
**One command:** `python tools/xo_fire.py move _xo_next`. It writes nothing when a file, picture, ammunition standard or place in the workshop list collides, or while `mods/_xo_slice7` is missing. `--dry` shows the result at any time. Dry run on 2026-12-22: 0 collisions, waits only for the freeze.

| What | How |
|---|---|
| 88 templates, 1 patch | made fresh from the tables, now with research gates; list in `_xo_next/.xo_fire.json` |
| whistle `xo_rally`, 3 files | from the test mod, the build gets its gate `xo_rally_doctrine` |
| bundle `xo_strike_fx_assets` with its `.manifest`, 20 pictures | copied |
| `src/`, `assembly/` | **not moved**, that is the engineer's |

**Order. The move comes before the research files:** `xo_tree.py gen` refuses a project whose workshop build does not exist.
1. Coordinator: freeze slice 7 as `mods/_xo_slice7`.
2. `python tools/xo_fire.py move _xo_next --dry`, then without `--dry`, then `check _xo_next`. From here until step 5 `x2.py validate` reports six missing projects; that is expected.
3. Engineer: code, `strikes.json`, switches. Until then markers call nothing down, because no shell goes off without a zone.
4. Enemies agent: field officers, loadouts, crew rows (needs the items of step 2).
5. Tree agent: rows of slice 8 with the rewards below, `item/weapon/alien_beacon` instead of `item/xo_spotter_beacon`, `BUILD_SLICE = 8`, `xo_tree.py gen _xo_next --slice 8`.
6. `x2.py validate _xo_next`: 0 errors, no missing asset. Then README and catalog.

Afterwards change numbers in the tables and run `gen _xo_next`, never `move` again. The whistle is then edited by hand in `_xo_next`. Never switch on the test mod together with the overhaul: both hold the same files.

| Project | Rewards that exist after step 2 |
|---|---|
| `xo_fs_artillery` | `build:item/weapon/xo_marker_artillery` |
| `xo_fs_heavy_battery` | `build:item/weapon/xo_marker_battery;build:item/weapon/xo_vehicle_mortar` |
| `xo_smoke_ladder` | `build:item/weapon/xo_grenade_smoke_dense;build:item/ammo/xo_hevy_smoke_dense;build:item/weapon/xo_grenade_smoke_thermal` |
| `xo_chem_gas` | `build:item/weapon/xo_grenade_chem;build:item/weapon/xo_vehicle_rocket_chem` |
| `xo_emp_cloud` | `build:item/ammo/xo_hevy_emp;build:item/weapon/xo_vehicle_rocket_emp` |
| `xo_rally_doctrine` | `build:item/weapon/xo_rally` (besides its training bonus) |

`xo_fs_airstrike` and `xo_liaison` are read by the code only (modules `airsupport`, `locals`).

## Only the game can prove
1. A countdown that ends in a blast (no vanilla file has one).
2. Rings and zone on the right tiles, and bright enough at night.
3. The beacon counting while it is carried, and a mark on a tile where somebody stands.
4. The mortar in the second slot of the Scimitar and Mastiff.
