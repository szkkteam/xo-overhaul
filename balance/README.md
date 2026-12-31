# balance/ — the single source of truth for numbers

Every number the `xo_*` mods ship comes from these CSVs through `tools/xo_gen.py` (plan: `docs/master-plan.md` §3).
Generated mod files are never hand-edited: change a cell, run `scale`, regenerate, validate.

```
python tools/xo_gen.py scale                 # dry run: what would change + ladder check
python tools/xo_gen.py scale --write         # recompute derived cells of source=xdivision rows
python tools/xo_gen.py weapons <mod> --branch division --dry-run
python tools/xo_gen.py weapons <mod> --branch division --mk 1 [--clean]   # --mk n = MK1..n; --no-research
python tools/xo_gen.py weapons <mod> --branch division,laser --mk 3 --clean   # slice 2: all branches in ONE run, --clean deletes the rest
python tools/xo_gen.py weapons <mod> --branch division,laser,mag,pulse,alien,vehicle --mk 3 --clean   # slice 3
python tools/xo_gen.py weapons <mod> --branch division,laser,mag,pulse,gauss,rail,sonic,alien,vehicle,kit --slice 4   # slice 4
python tools/xo_gen.py firefight <mod> [--dry-run]           # .patch files for vanilla weapons and clips (source=firefight rows)
python tools/xo_gen.py firefight-table [--range N] [--all]   # before/after: TU, shots, damage and suppression per turn
python tools/xo_gen.py firefight-table --ours [--armour 20]  # our weapons, MARS and alien guns beside the vanilla lines
python tools/x2.py validate <mod>
```

**Prices since slice 9:** `prices.csv` (235 guns, suits, hulls, cores and the three last-tier items; class `upgrade` = a project that improves what is there and has no item to sell) overrides the cost and sale price of the other tables in every mod that has `.xo_prices.json`. Change `new_cash`, `new_items` or `new_sell` there, then `python tools/xo_prices.py apply <mod> --write`; `verify <mod>` before a freeze.

Conventions: UTF-8, comma-separated, one header line. Lists inside a cell use `;`. Per-MK lists (`37;42;48`) are
MK1;MK2;MK3[;MK4]. Item references are strategy paths without prefix/extension (`item/alloys` → `ST-::-item/alloys.json`).
`source` = `vanilla` (reference row read from the game, never generated) · `xdivision` (generated from X-Division
inputs) · `firefight` (changes to a vanilla weapon or clip, written as patches). `owner` = the one `xo_*` mod that writes the row (one writer per field).

## Files

| File | Rows | Used by xo_gen v0 |
|---|---|---|
| `weapons.csv` | every weapon: vanilla baseline (ballistic, laser, gauss/plasma rifles) + Division 8 × MK1–3 | yes |
| `ammo.csv` | every clip: vanilla baseline + one clip per generated weapon | yes |
| `classes.csv` | weapon classes: vanilla peer, fire-mode defaults, firefight targets, X-Div reference values | yes |
| `branches.csv` | the tier ladder per branch (replaces the plan's `tiers.csv`: damage differs per branch inside a tier) | yes |
| `worn.csv` | armour the enemies wear per opening day, written by `tools/xo_ladder.py worn --write` | checks only |
| `research.csv` | research projects the generator creates | yes |
| `soldiers.csv` | recruit/role stats: vanilla, profile `xo`, profile `stronger` | not yet (Phase 1 `xo_soldiers`) |
| `armour.csv` | our armours next to all vanilla suits (HP, resistances, weight, cost, damage taken) | reference table; templates are written by hand |
| `squads.csv` | dropship crew sizes and crew/reinforcement rules | not yet (Phase 1 `xo_squads`) |
| `air_aircraft.csv`, `air_weapons.csv` | player aircraft and all air weapons (ours, vanilla's, the aliens') | no: `tools/xo_air.py` (weapons of the player are written by hand) |
| `air_escorts.csv`, `air_wings.csv`, `air_ufos.csv` | alien escorts in steps, wings per mission (`wing_a` = three, `wing_b` = five), UFO plating | no: `tools/xo_air.py`; tested with `tools/xo_airsim.py` |
| `strikes.csv`, `clouds.csv` | fire support and clouds of slice 8, both sides | no: gates in `tools/xo_strike.py` |

### weapons.csv
| Column | Meaning |
|---|---|
| id | template name = file stem (`xo_<branch>_<class>_mk<n>`; vanilla rows: the vanilla name) |
| source, owner | see above |
| branch, tier, mk, class | ladder position; class keys into `classes.csv`, branch into `branches.csv` |
| name | player-facing Name (plain text, no LocalizableGUID) |
| parent | vanilla GC weapon the generated template inherits from (`Parent`), = class `vanilla_peer` |
| look | vanilla weapon whose Prototype prefab, Portrait, Silhouette and FireSounds are copied (tier A art) |
| ammo | clip id in `ammo.csv` |
| damage, armour_pen, suppression, reload_tu, weight | GC components `Damage`, `ArmourPenetration`, `SuppressionDamage`, `ReloadCost`, `Weight` |
| modes | fire modes `FireMode:Shots:Accuracy:TU:Name;…`. TU `24%` = PercentageCostTimeUnits (vanilla), `12` = flat AbsoluteCostTimeUnits (all generated rows). FireMode must be one of `data/groundcombat/enums/fire_modes.json` (snap normal aimed scoped burst burst3 burst5 burst10) — it only picks the button icon and default crosshair |
| cost, eng_items, cores, eng_master | engineering project: cash, consumed items (`item/alloys:6;item/alenium:2`), number of branch cores (`branches.core_item`, skipped with a warning while that item does not exist), duration master |
| research | research project id whose completion unlocks the engineering project |
| sort_order | ST SortOrder (vanilla: lower = newer tier; ballistic 150x, accelerated 149x, laser 140x, gauss 130x) |
| icon | optional new Portrait ref (`GC-::-ui/item/weapon/<id>.png`, tier B); blank = the `look` icon |
| xd_id, xd_dmg, xd_acc, xd_ap, xd_burst_ap, xd_burst_shots, xd_clip | X-Division X1 inputs (docs/xdivision/summary.md §1): damage, aimed accuracy %, aimed AP, burst AP, burst shots, clip |
| expansion_id | not used any more |
| tu, mag, hit | inputs solved by `tune` (slice 4): fire rate x class TU, magazine, damage; `scale` copies them into modes, clip and damage |
| overrides | `;`-list of derived columns pinned by hand — `scale` leaves them alone |
| notes | written by `scale` (e.g. which floor applied) |

### ammo.csv
id (= AmmoStandard and CompatibleAmmo key), source, owner, branch, tier, mk, class, weapon (the weapon row), name,
parent (vanilla GC ammo inherited from), shots (clip size: `Shots` `_val` and `_max`), weight, damage_type, research
(the project whose completion gives the bases unlimited stock of this clip, as vanilla does for every weapon line),
icon, overrides, notes.

### classes.csv
class, display, vanilla_peer (Parent of generated weapons), ammo_peer (Parent of their clips), floor_peer (damage
floor reference, blank = none), damage_ratio, auto (1 = automatic class), modes (defaults, TU in
vanilla %; `?mode` = only when the X-Div row has a burst), clip / clip_weight (firefight targets: automatic classes
×1.5 vs vanilla at unchanged weight), clip_noun, weight, reload_tu, suppression (per bullet, ballistic; `turn` = derived, see "Firefight rows"),
armour_pen_bonus, `xd_b_*` = X1 reference values of the X-Division ballistic weapon of the same class (`xd_b_ref`
says which; classes X-Div has no ballistic version of use the Division MK1 itself, so only MK steps count),
`xd_b_dmg_ratio` = that weapon's damage ÷ its branch rifle damage, cost_peer (vanilla engineering cost of the
class's accelerated/v2 weapon), alloys (MK1 alloy cost), sort_offset, blurb (description text).

### branches.csv
branch, display, tier, kind, damage_type, rifle_damage (per MK), armour_pen (per MK), suppression_mult, cost_mult,
mk_cost_mult, alenium (per MK), cores (per MK), core_item, eng_duration (per MK, `engineering_duration<N>`),
`line` (vanilla weapon line this branch continues, e.g. `laser`: see "Laser MK3"),
hides (vanilla engineering projects this branch replaces: patched to `BlockPq`), research_mk1..3, look_suffix (`_v2` → Division uses the Accelerated prefabs/icons), sort_base, status, blurb.
`base`, `beats`, `tu_mult`, `mk_gain`: see "MAG and Pulse". Rows exist for all ten ladder branches; `status` says which are generated.

### research.csv
id, source, owner, branch, mk, name, description, master (`research_duration<N>`), points (blank = the master's), prereqs (`;` = all required;
vanilla or our ids). The generator also creates our prereqs recursively. Ids listed in `tech_tree.csv` belong to
`tools/xo_tree.py` and are skipped.

### soldiers.csv / squads.csv
soldiers: id, source, owner, file, stat, vanilla_min/val/max, xo_min/val/max, stronger_min/val/max, reason — vanilla
values [V]; profile `xo` = TU +10, Strength +5, HP +5, Cash 10k, plus5stats = a
real +5 (plan §2 C); `stronger` = the values of the mod Stronger Soldier, for comparison. squads: id, kind (dropship | rule), owner, file, field, vanilla,
xo, rule, reason.

## X1 → X2 formulas (`scale`, source=xdivision rows)

`xd_` = X-Division value of the row, `b` = class X1 reference (`xd_b_*`), `rifle_xd` = X-Div damage of the same
branch's rifle at the same MK.

- **Damage** = `branch.rifle_damage[mk] × class.damage_ratio × clamp((xd_dmg / rifle_xd) ÷ xd_b_dmg_ratio, 0.8, 1.3)`,
  then **floor** (v0 addition): at least `floor_peer damage × rifle_damage[mk] / 34 × 0.95` — no branch weapon
  below its vanilla class line scaled by the ladder (X-Div's Division pistol/shotgun/sniper are relatively weak,
  the floor keeps them above ballistic).
  A branch with `hides` replaces the vanilla `_v2` line: floor = v2 damage × 1.05, rounded up, × its own MK step.
- **ArmourPen** = `branch.armour_pen[mk] + class.armour_pen_bonus`.
- **Accuracy per mode** = class default + `clamp((xd_acc − xd_b_acc) × 0.5, −15, +20)`.
- **TU (flat)** = `round(class % × 0.52 × clamp(xd_ap / xd_b_ap, 0.75, 1.35))`; multi-shot modes use the burst AP ratio.
- **Burst shots** = class default × `clamp(xd_burst_shots / xd_b_burst_shots, 0.5, 3)`, at least 2, at most the clip and 40;
  after clamping, the shorter burst is at most 3/4 of the longer one so the two modes stay different.
- **Clip** = class clip × `clamp(xd_clip / xd_b_clip, 0.5, 3)`.
- **Suppression** (per bullet) = class suppression × `branch.suppression_mult`; class `turn` = factor × vanilla maximum per
  turn of the class's `vanilla_peer` ÷ most shots per turn of the row's own modes, both for a soldier with 60 TU and one clip (at 52 TU one long
  burst of a slow gun may just not fit, and the value per bullet comes out three times too high).
- **No MK pins less than the MK before it**: `pins_as_before` raises the value per bullet where needed, and `scale` prints an
  `ERROR` when suppression per turn drops anywhere from 50 to 70 TU (vanilla lines: v1, v2, our MK3).
- **Cost** = class cost_peer × branch.cost_mult × mk_cost_mult[mk], rounded to 500; alloys = class alloys + 2 per MK
  step; alenium and cores per MK from the branch. Sell price = 1.6 × cost (vanilla accelerated ratio), delta = 1/8.
- Rounding is half-up. Anchors [V]: rifle snap 38 / aimed 110 / burst 40; 52-TU reference soldier (Absolute Shots);
  vanilla rifle ladder 34 / 40 (ballistic) · 40 / 46 (laser) · 60 / 69 (gauss) · 77 / 90 (plasma).

`scale` ends with a **ladder check**: it prints every weapon that has less damage than a same-class weapon on an
earlier (tier, MK) step. Fix by editing the branch ladder or pin a value via `overrides`.

### Laser MK3 (branches with `line`)
Parent = the vanilla `laser_<class>_v2`, clip = the vanilla laser clip, so the recharge upgrade still counts. Modes, TU,
suppression, reload and recoil are read from that weapon after the firefight patches. Damage = `hit`, solved by `xo_ladder.py tune`
(empty: v2 damage × 53/46). Accuracy per mode = the usual X-Division formula. The line's own strength and accuracy rule is inherited, not replaced.

### MAG and Pulse (branches with `base`, `beats`)
Parent, look and clip art = the vanilla line in `base` (gauss, laser); the SMG has no counterpart and takes the ballistic SMG
as Parent with the line's rifle physics. **Damage is solved, not scaled**, by
`xo_ladder.py tune` (next section but one). The `beats` cells only say that a branch has solved inputs; the old goal formula still
works for a row without `hit`.
- Its targets are Sebillians and Brutes (35 % energy resistance), not Androns (35 % kinetic resistance) [V actor templates].
`rifle_damage` therefore does not set their damage.
Accuracy and burst length are X-Division's MK1 values for all MKs, `tu_mult` is the branch's fire rate. Suppression per turn
is capped at the vanilla line's maximum. The `notes` column shows the factor reached.

**Price:** MAG MK1 costs more than the vanilla gauss v1 of the same role, in cash and with materials (rifle $120,000 + 6 alloys +
8 alenium against $80,000 + 8 + 8), so gauss stays the cheaper gun with more suppression.

### The ladder of the whole campaign (`tools/xo_ladder.py`)
- **Rule:** in the order of the opening days no gun is worse than what the player already has, no gun jumps more than 1.35 x over the
  best one before it, and no MK step leaves 1.00 to 1.25 x. Judged on the armour enemies really wear that day (`balance/worn.csv`),
  for a specialist at the armour it is built for (`JOB`). `scale` checks it. Vanilla Gauss and Plasma, Gauss MK3 and Plasma MK3 are cheap
  side lines and may be weaker (`CHEAP`).
- `worn --write` reads the armour from the timeline and the crews of `mods/_xo_next`: run it after a crew change. `table [classes] [--md]` prints the ladder.
- `tune [classes] --write` solves `hit`, `tu` and `mag` of Division, Laser (vanilla `damage` and clip in the firefight rows, plus MK3),
  Pulse and MAG, about half a minute per class. Then `xo_gen.py scale --write`, then `xo_gen.py tune` for Rail and Sonic and last for AntiMatter.
- New opening day of a gun: change `STEPS` in the tool.

### Gauss MK3, Rail and Sonic (slice 4; branches with `mk_handling`)
- Column `slice` in weapons.csv and ammo.csv (empty = 3): `weapons` writes rows up to `--slice` (default 3), so the slice 3
  command keeps producing the slice 3 files. The core projects name Rail, Sonic and Gauss MK3 only with `--slice 4`.
- Rail = heavy slugs, best from 20 armour on. Sonic = best below 10 armour, highest suppression.
- **The measure** is `tools/xo_power.py`, the same code for our guns here and for the crews in tools/xo_crews.py: damage per turn over five
  turns, best mix of fire modes, real magazine (a burst needs all its rounds), reloads paid in TU, damage spread 50-150 %.
- **Rules** (`fair_check`), all for both soldiers, 50 TU / 50 accuracy and 60 / 65, at armour 0, 20, 40:
  - MK1 = 1.10 to 1.25 x the better MK3 of MAG and Pulse, at the armour it is built for (Rail 20, Sonic 0; Rail at 40 up to 2.4,
    because small MAG bullets lose half their damage there). Pistol, sniper and heavy: MAG MK3 is better than Pulse MK3 even
    without armour, so 1.25 x Pulse alone would leave Sonic without any armour to win at.
  - No MK step below 1.0 or above 1.25. Sonic beats Rail at armour 0 and 5, Rail beats Sonic at 20 and 40, Sonic has more suppression.
  - Sonic MK1 is no worse than Rail MK2 at armour 0, because Rail MK2 is on sale first.
  - 1 % slack. A limit that cannot be reached goes into `FAIR_KNOWN` with its reason (sniper and cannon only).
- `scale` and `firefight-table --ours` print every broken rule as `ERROR` and return 1.
- **`tune [--classes a,b] --write`** solves the row inputs `tu` (fire rate x class TU), `mag` (magazine) and `hit` (damage) of all MKs of a
  class together. It raises the magazine before the damage and prefers fire rates where the gain hardly depends on the soldier's
  exact TU (a 28 TU burst fits once at 52 TU and twice at 56). All classes take about ten minutes, so run it per class (`--width 250 --beam 250` when one class takes over two minutes). Then run
  `scale --write` until 0 cells change. Run it again after any change to MAG MK3, Pulse MK3 or the class fire modes.
- **Handling gain** per MK on top of the damage (`mk_handling`): `clip` = bigger magazine, `tu` = cheaper shots, each worth 3 % or more
  alone. Rail: MK2 clip, MK3 TU. Sonic: MK2 TU, MK3 clip. A magazine never shrinks. Gauss MK3 (branch with `line`, 5 classes
  as in vanilla) follows the same step rule; better accuracy is its handling gain, plus a bigger magazine for the heavy.
- Texts: weapon text = `blurb` of the branch + `blurb` of the class. `blurb_<branch>` in classes.csv replaces the class text for one branch
  (Pulse, Sonic, Plasma MK3, AntiMatter: no bullets, belts or shells). A `line` branch keeps vanilla's text unless its `blurb` is filled (Gauss MK3).
  `blurb` of a **firefight row** (`\n` = new line) replaces the text of that vanilla gun, and the patches also remove its translation there and on every
  heir with the same text (lasers without "much lower ammo capacity", machineguns with the real burst lengths). It is English in every language.
- Gauss MK3 is the cheap option: two thirds of MAG MK3's cash, half its cores, 7 alenium instead of 10.
- MK1 and MK2 of both cost 15 and 16 alenium, so that no gun sells for more than its inputs.

### AntiMatter and Plasma MK3 (slice 5)
- **Rules:** AntiMatter MK1 = at least 1.10 x Rail MK3 against 60 armour (`PLATE`) and not above Sonic MK3 at 0 and 20; sniper and cannon only
  1.08 and 1.07 x (`FAIR_KNOWN`: their Rail guns have 10 more penetration). MK4 beats Rail and Sonic MK3 on the armour of its day. MK steps as above.
- branches.csv: `cells` = clip kind per MK (`cell;cell;cell;core`; the same kind is one shared clip, `core` = 999 shots without
  reload), `mk_weight` = weight factor per MK, `extra` = one more item per MK, `research_mk4`. weapons.csv: `rel` = reload TU factor
  (MK2 on: 0.6; a sealed core weighs 0 and the gun carries its weight), `closes` = vanilla vehicle upgrades that disappear once this one is built.
- Plasma MK3 is a `line` branch like Gauss MK3: vanilla v2 plus a bigger own cell and damage.
- `tune --branch antimatter|plasma|rail,sonic|gauss` solves one group only.

### Kit (`source=variant`, `branch=kit`)
Items built by an engineering project of their own (`project`). `round`, `grenade` = new children of a vanilla item, `fire` =
chance of fire per tile, `damage` of a round = DamageModifier. `round_vanilla` = vanilla round nothing granted (`parent` = the item, `id` = the project, as for the vehicle guns). Three per build.
`vehicle_lmg` = one gun per build, `vehicle_rocket` = one-time upgrade of the `upgrades`. Their patches lie in `patches/`,
because `firefight` owns the patch files beside the templates.
`xo_droid_lmg_*` are not in the tables: the item agent owns them.

### Machines (slice 6): `hulls.csv`, `hull_plates.csv`, branch `mech`
`hulls.csv` = one row per hull (stats, price, upkeep, man-hours, wreck rebuild, module it is delivered with); `guns` = the modules it is rated with,
`gunner_x` = goal: times the damage of the day's best machinegunner, `lance_turns` = goal: turns it lasts under Lances. Data only: the actors are built from it by hand.
`python tools/xo_hulls.py guns|hulls|lance|giants|duel|check` rates them. Branch `mech` in weapons.csv: gun, own magazine (ammo.csv) and one project each,
slot rule rank `xo_mech`. Guns with `Integrated` never reload in the measure. `giants` and `duel` read the enemies from their actors and loadouts.
Generate with `--branch ...,mech --slice 6`.

### Variants (`source=variant`)
A shot's damage type and its resistance come from the **clip**, never from the gun, so a gun that changes the type needs its own
clip (`ammo` -> ammo.csv row `source=variant`, as for the Mass guns).
One changed copy of a vanilla weapon: branch `alien` (captured item, guns with their loadout twin, `recovers`, `emp`) and
branch `vehicle` (gun, clip and one-time upgrade project; `upgrades` = older guns it replaces, `superseded` = later projects,
which are patched to replace it too). Tune by hand and check with `firefight-table --ours`.
`art` = `icon:todo`: still shows a vanilla picture, waiting for the icon pass.

## Cores (`CORES` and `STRIP_POINTS` at the top of `tools/xo_gen.py`)
- `item/xo_core_ballistic` (Accelerator Core) and `item/xo_core_energy` (Emitter Core): strategy templates only, like
  vanilla alloys. `weapons` writes them and their strip projects when a selected row costs cores.
- Strip projects, 2 alien weapons → 1 core, 20 man-hours, no cash: `xo_strip_magnetic` and `xo_strip_plasma_ballistic` give
  Accelerator Cores, `xo_strip_plasma` gives Emitter Cores. All need `xo_division_tech`; the plasma ones also one plasma weapon owned.
  Slice 3: `xo_strip_matergy` (Accelerator) and `xo_strip_wave` (Emitter), same 2 → 1 rate and time, after one such weapon is owned.
  Two guns sell for at least as much as their core, so stripping never earns money (Matergy 30k → 20k, Wave 50k → 40k).
  Slice 4: `xo_strip_mass` (Accelerator) and `xo_strip_ion` (Emitter), one gun → one core (Mass 35k → 20k, Ion 40k → 40k).
- Cost per weapon: Gauss MK3 4, Rail and Sonic MK2 3, MK3 5, Division MK2 2, MK3 3, laser MK3 2, MAG and Pulse MK2 2, MK3 4, AntiMatter MK1 to MK4 1.
- `weapons` also patches the `Junk` flag off the consumed alien weapons: auto-sell and Select Junk skip them, manual sale stays.
- `ENG_TIME_FACTOR` 0.5: our line weapons take half their duration master (325 → 165, 460 → 230 man-hours), because
  squads are twice vanilla size and the number of engineers is not. `HALF_TIME` lists the
  vanilla projects that build one piece of soldier gear; `weapons` writes one patch per project with the same factor.
- Supply on Normal difficulty with our crews (weapons carried, every mission won, nothing sold): about 28 magnetic weapons
  after three missions with them (days 7, 31, 45) = 14 cores = 7 MK2 weapons; 41 after the fourth (day 61) = 10 MK2.
  Magnetic weapons nearly end on day 92; plasma crews then carry about 6-19 per mission, hence the third strip project.

## Firefight rows (`source=firefight` in weapons.csv and ammo.csv)
One row per vanilla file that **owns** the value; inheritors (`*_v2`, `*_local`, sentries, most gauss/plasma) follow.
`damage` and `armour_pen` cells are written into the patch too. Blank cell = leave alone, `x1.5` = vanilla × 1.5 (half up), a number = that value.
- **modes**: TU `N%` becomes flat TU: N% of 52, or of 60 for `branch=alien`. `vanilla` = pin: write today's inherited
  modes into the file, because we patch its parent (mentarch cannons, tutorial rifles; biter launcher pins suppression only).
- **Suppression** counts per projectile, so longer bursts already add up. Cell `turn` = the tool derives the per-bullet
  value: `SUPPRESSION_TURN_FACTOR` (constant at the top of `tools/xo_gen.py`) × vanilla maximum per turn ÷ most shots per
  turn now (one full clip, the shooter with the most shots; soldiers count with 60 TU). Factors: 1.0; SMGs and alien rifles 1.25; vehicle LMGs
  1.25 × the vanilla human LMG of the same tech for a MARS, never above their own vanilla total.
  After changing a factor: `scale --write`, `firefight <mod>`, `weapons <mod> --branch division --mk 1 --clean`.
  Per bullet now: rifle 7, SMG 4, LMG 13, Cleaner rifle 11, alien rifle 6, alien LMG 13, vehicle LMG 6; Division rifle 8,
  SMG 4, LMG 15, minigun 6. One value per weapon, so single shots of these weapons suppress less than in vanilla.
- **What pins** [V code]: a target with suppression ≥ Bravery loses its turn (soldiers and Cleaners 50, aliens 35-90). A
  direct hit gives the full value; a miss gives value × (3 − distance to the shot line) / 3, on average 0.83 at 8 tiles,
  0.68 at 15. Near misses at 8 tiles to pin Bravery 50: rifle 9, SMG 15-16, LMG 5, alien rifle 10-11,
  alien LMG 5, vehicle LMG 10-11. A full rifle long burst (10 shots) at 8 tiles in the open still pins Bravery 50.
- **Tests first**: every patch lists all `test` operations before the first write, so after a game update it applies fully
  or not at all.
- **ImportanceScale** (AI weight, computed): the AI scores a cast as hit% × damage × Shots × ImportanceScale and ignores
  recoil, so without it the longest burst always wins. Each burst is weighted to score the same as the best single shot
  (or, on burst-only weapons, the shortest burst) at 15 tiles: closer the AI bursts, further away it aims.
- **Limits checked by the tool**: burst ≤ smallest fitting clip, ≤ 40 shots, ≤ 4 modes (the ability bar has 5 columns and
  reload uses one), mode names unique (abilities are stored by name; of two equal names only the last exists) and
  translated in vanilla `en-US.csv` (the tooltip prints the translation, blank for unknown names such as "Full Auto").
- **Recoil** (decompiled `FirearmConflict`): shot i of a burst has hit chance × (1−r)^i, r = `Recoil` − 0.001 × Strength
  (at most 0.1). r is **not clamped at 0**: below `Recoil` 0.1 a strong shooter gains accuracy with every shot, so such
  rows also get the lasers' halved Strength rule (the tool adds it and refuses a value that can go negative).
  Vanilla 0.2; automatic classes now 0.1, lasers and the minigun 0.05. Expected hits in first-shot units at Strength 50:
  0.2 → 10 shots 5.4, 15 → 6.1; 0.1 → 10 shots 8.0, 15 → 10.7; 0.05 → 40 shots 25.
- **Long bursts** are many shots at low accuracy: the range bonus (+2% per tile inside 20) counts for every shot, so they
  are strong close up and lose to aimed fire near 20 tiles.
- `weapons.csv` columns `recoil` and `prototype` (prefab name; blank = the look weapon's), `classes.csv` `recoil`.

## Decisions (coordinator, 2026-12-21)
1. **Division supersedes vanilla "Accelerated" ballistic v2.** In one integrated mod two near-identical lines are clutter. Division MK1 sits at least 5% above v2 damage at the same research gate. The integrated release hides the v2 engineering projects by removing their unlock (patch). Existing v2 items in saves stay usable.
2. The generator's deviations are accepted: damage floor, MK cost ×1/1.5/2, cannon parented on `ballistic_lmg`.
3. Plain names with an empty `LocalizableGUID` and long-burst modes work in the game [G].
4. Core costs are live since slice 2: see "Cores".
5. Bullet swarms are the vision, but per-burst shot count is capped at **40**. Minigun MK3 is 2×40, not 50/100.
