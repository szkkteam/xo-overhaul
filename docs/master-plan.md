# Master plan — the XO overhaul (X-Division-scale, Xenonauts 2 7.29.0)

> **History, with three parts still valid:** §2 (overlap decisions), §3 (balance) and §5 (risks). The `xo_*` mods named here were never built as separate mods: all of it is `mods/_xo_next`. The order of work is `slice-plan.md`.

Written 2026-12-21 by `mod-director`. Inputs: `vision.md` (pillars P1–P7), `xdivision-port.md` + `xdivision/summary.md`, `overhaul-mechanics.md` (data-vs-code feasibility), `modding-format.md`, `art-pipeline.md`. Evidence tags as in `modding-format.md`. Nothing here is built yet and nothing has been confirmed in game yet (no [G] facts exist) — Phase 0 changes that.

> **Decision 2026-12-21 (user): one integrated mod.** The shipped product is a single overhaul mod containing everything (X-Division + every chosen Workshop mod, re-implemented and compatible; code ideas from Impactful Medals and Ballistics Overhaul go into `xo_core_code`). The `xo_*` modules below are build and test units that are merged into one release mod. Where this plan says "optional extra unmodified DLL" for Ballistics Overhaul, read instead: re-implement the wanted ballistics (spread cone, OpenXcom-style hit model, stray bullets) in `xo_core_code`.

> **Order of work moved 2026-12-21:** `docs/slice-plan.md` replaces the phases in §4 and builds one mod, `xo_overhaul`, from the start. §2 (overlap decisions), §3 (balance) and §5 (risks) still apply.

## 1. North star

You launch with **16 soldiers, not 8**, each kitted from a deeper belt/backpack with magazines and grenades you had to choose between. Contact is loud: rifles have a real full-auto, machine guns empty 15 rounds a burst, suppression pins whole fire teams, and a soldier in the open dies — on both sides. The aliens arrive in matching numbers, and every new enemy type forces a different answer. Behind the battles sits a long X-Division-style tech tree: ten weapon branches with MK1–MK3 steps, armour lines for scout / line / heavy roles, droids, vehicle and aircraft weapon ladders — all on **one** balance ladder, so nothing you research is a sidegrade by accident. Every piece is a separate mod you can untick.

| Experience | Pillars |
|---|---|
| 10 weapon branches × MK tiers, armour lines, droids, vehicles, air | P1 content, P6 armour |
| one tier ladder for vanilla + added content | P2 rebalance |
| 16/20/24-soldier dropships, scaled alien crews | P3 squads |
| auto fire, big bursts, suppression, flat TU costs, optional real ballistics | P4 firefights |
| bigger belt + backpack, magazines/grenades that weigh something | P5 inventory |
| elite/praetorian ranks, new enemy variants with one counter-play each | P7 enemies |

## 2. Architecture of the mod family

Prefix `xo_`. Three layers; a mod only depends downward.

- **Layer 0 — `xo_core`**: shared new templates only (no vanilla change).
- **Layer 1 — systems**: patch vanilla. Each works alone on vanilla.
- **Layer 2 — content**: new templates only, parented on vanilla chains, so Layer-1 patches reach them through inheritance (the property the Expansion already has: 313 new files, 0 overrides).

Rules for the whole family:
1. **Numbers never live in hand-written mod files.** They come from the balance table (§3) through the generator. One writer per field: a vanilla field is patched by exactly one `xo_` mod (table column `owner`), checked with `x2.py wsdiff --conflicts` over `mods/xo_*`.
2. Vanilla changes are `.patch` files with `test` ops; never whole-file copies. New content: plain `Name`/`Description`, no `LocalizableGUID` [?→P0], fresh UUID per mod.
3. Load order: manifests declare `Dependencies` on `xo_core` and `LoadAfter` (the field exists in the Ballistics Overhaul manifest [V]; semantics [?→P0]). Because of rule 1 the order between system mods does not matter.
4. Cross-mod references go only to `xo_core` or vanilla. Every content mod must load with all other `xo_` mods disabled (reviewer check).
5. Art default: **tier A + B** (vanilla prefab of the same class + new loose icon). Tier C only after Unity is installed and the first bundle is [G].
6. Workshop originals stay disabled, except the two code mods while there is no .NET SDK (see `xo_firefight`, `xo_medals`).

### Layer 0 / 1 — core and systems

| Mod | Purpose | Pillars | Absorbs | Technique | Art |
|---|---|---|---|---|---|
| `xo_core` | shared items (Ballistic / Energy / Anti **cores**), research spine (alien-weapon analysis → branch tech; interrogation → MK3 gate), sort categories | P1 P2 | X-Div research shape; Droids' 26 duration masters replaced by vanilla masters | new templates | B |
| `xo_balance` | the single rebalance pass on **vanilla** weapons/armour/ammo/costs; adds MK3 of vanilla lines as `<line>_<class>_v3` | P2 P1 | vanilla; Expansion Gauss MK3 → `gauss_*_v3`; Expansion Plasma MK1–3 dropped as a branch (overlap A) | patches + few new templates; needs core | A/B |
| `xo_soldiers` | recruit stats, recruit cost, role templates sized for 2× squads and lethal fire | P2 P3 P4 | Stronger Soldier (9 files → patches, values re-derived) | patches | — |
| `xo_squads` | dropship Crew 8/10/12 → 16/20/24; alien crews, reinforcements, UFO crew slots scaled | P3 | vanilla `dropship_tier*.json`, `mission_crews/` (143 files), `reinforcements_*`, spawn tables | generated patches | — |
| `xo_firefight` | firefight model, data layer: flat TU costs, auto / long-burst modes, shots per burst, suppression, magazine sizes, reaction modifier | P4 | Absolute Shots (18 files → owner-template patches, extended to the vehicle/alien/tutorial weapons it missed) + spray-and-pray | patches on vanilla owners; glob patches for family weapons with own abilities | — |
| `xo_inventory` | **code mod (user decision 2026-12-21)**: fully customisable load-bearing gear — pouches/chest rig/belt/backpack the player arranges; any item in any compatible pouch; **TU cost to draw/reload/use depends on where the item sits** (chest, belt, pouches cheap; backpack expensive) | P5 | vanilla `slot_*` structure + loadout screen; X1/X-Division-style pocket costs | C# Harmony (assembly/) + data for pouch items/sizes | .NET SDK; decompile of game assembly |
| `xo_skills` | soldiers earn skills on promotion: 6 specialisation tracks, pick 1 of 2 per rank, cross-training, optional scars — `docs/design/soldier-skills.md` | P8 (+P4, P5) | Impactful Medals modifier technique; ranks/promotion data | C# Harmony + skill definitions in data | .NET SDK; decompile; shares TU hooks with `xo_inventory` |
| `xo_mutations` | alien gene therapy: autopsy → genome research → surgery (credits + corpses + days off), 5 body sites, every mutation has a drawback — `docs/design/soldier-mutations.md` | P9 (+P7) | vanilla alien abilities/resistances; `Modifiers` component | C# Harmony + data (research, gene kits, modifiers) | .NET SDK; shares soldier-bound modifier code with `xo_skills` |
| `xo_loot` | alloys/alenium ×N, datacores ×2, tuned to the new manufacture costs | P2 | Better Loot (not downloaded; numbers from its description until subscribed) | patches | — |
| `xo_air` | 4 full hardpoints + power; aircraft weapon/module tier ladder | P1 P2 | Aircraft Hardpoint (5 patch targets), X-Div aircraft **weapon** families (not its 26 airframes) | patches + new templates; needs core | B |
| `xo_medals` | themed medal bonuses + the user's own medal ideas | P2 | Impactful Medals (Harmony postfixes on `get_Modifiers`; 8 tooltip texts) | **C# code** + text patches | — |

### Layer 2 — content (new templates, depend on `xo_core`, art A+B)

| Mod | Purpose | Pillars | Absorbs |
|---|---|---|---|
| `xo_weapons_division` | T1 kinetic branch: pistol, smg, rifle, shotgun, sniper, heavy, minigun, cannon × MK1–3 | P1 | X-Div Division; parents `ballistic_*` |
| `xo_weapons_mag` | T2 kinetic | P1 | Expansion MAG (18 files, names `mag_<class>_mk<n>` kept) + X-Div MAG roles (carbine, STORM, minigun) |
| `xo_weapons_pulse` | T2 energy: high rate, accuracy, big cells | P1 P4 | X-Div Pulse; parents `laser_*` |
| `xo_weapons_rail` | T5 kinetic, top armour penetration | P1 | X-Div Rail; parents `gauss_*` |
| `xo_weapons_sonic` | T5 energy: huge damage, tiny clips, short reach | P1 | Expansion Sonic (names kept) + X-Div stats |
| `xo_weapons_antimatter` | T6 end game: near-perfect accuracy, 2–12-shot clips, MK1–4 | P1 | Expansion Antimatter (names kept) + X-Div MK4 |
| `xo_weapons_support` | rocket launcher + rocket ladder, stun-gas grenade ladder, flamers, Cutter melee, shock/electron stun line | P1 P4 | Expansion rocket launcher + `grenade_stun_advanced`; X-Div throwables, flamers, Cutter |
| `xo_armour` | ≈9 new suits on three lines (mapping below) | P6 | X-Div 13 sets mapped onto X2's 8 suits |
| `xo_enemies_ranks` | elite/praetorian interrogations (21) + corpse items (11); MK3 gates | P7 P1 | Expansion alien part; X-Div data-hack idea |
| `xo_enemies_<family>` | new **variants** of existing species, one unique mechanic each, added to mission crews | P7 | X-Div roster ideas built from data-proven X2 mechanics (§4 Phase 5) |
| `xo_droids` | deployable player robots Mk1–4 | P1 | Combat Droids (62 templates → clean names, vanilla duration masters, consistent parents) |
| `xo_vehicles` | vehicle weapon ladders for MARS/Ares; chassis variants later | P1 | X-Div vehicle weapons mapped onto the vanilla `vehicle_*` ladder |

Optional last: `xo_pack` — empty mod whose manifest lists Dependencies on the family, so one tick enables all [?: do dependencies auto-enable → P0].

### Overlap resolutions (decisions)

**A. One weapon family (Expansion vs X-Division vs vanilla).** Vanilla rifle damage ladder, checked today [V]: ballistic 34 (v2 40) · laser 40 (46) · gauss 60 (69) · plasma 77 (90). The Expansion puts MAG at 72/82/95 *above* gauss, and its "Plasma MK1" (65, parent `laser_rifle`) is **weaker than vanilla plasma** — it was balanced in isolation. Decision:
- X-Division's **progression order** wins, X2 **numbers** win (§3): Ballistic → Division/Laser → MAG/Pulse → Gauss → Plasma → Rail/Sonic → AntiMatter.
- Expansion **names and file layout are kept** where a branch exists in both (MAG, Sonic, Antimatter, rocket launcher, stun grenade, interrogations, corpses), so its 105 icons serve as 1:1 reference; all stats are regenerated from the table.
- Vanilla lines get MK3 as `_v3` in `xo_balance` (Expansion Gauss MK3 lands here). Expansion "Plasma MK1–3" is not a branch: vanilla plasma v1/v2 + `plasma_*_v3` replace it.
- Each branch has its own clips — no MAG↔gauss or Sonic↔laser interchange as in the Expansion; P5 ammo planning needs that.
- Classes without a vanilla peer (minigun, cannon, carbine) parent the nearest (`*_lmg`, `hevy`, `*_smg`) and carry their own `GCAbilityDefinitions`.

**B. One firefight model (Absolute Shots + spray-and-pray + Ballistics Overhaul).**
- **Layer A — `xo_firefight` (data, ours, always available):** flat TU costs (Absolute Shots' idea, computed from the table, and applied to alien and vehicle weapons too so both sides play by one rule); fire-mode set per class; suppression and magazine values. All are confirmed data fields [V].
- **Layer B — real ballistics (code, optional):** spread, stray bullets and stopping chance are code. First choice: the **original Ballistics Overhaul DLL, unmodified** (its only pin is a 7.27.4 dependency; game is 7.29.0 → P0 test). `xo_firefight` never touches the hit formula, `Projectile.Create` or the Accuracy setter, so the two compose; we tune Layer B only through its config (`DeviationScale`, `KeepShortRangeBonus`). If it does not run on 7.29: wait for its author, or build `xo_firefight_code` (own Harmony mod; .NET SDK + user OK to inspect game assemblies) — Phase 6, off the critical path.
- The model must feel right with Layer A alone.

**C. One soldier/economy balance (Stronger Soldier + Impactful Medals + 2× squads).** Doubling the squad already doubles firepower and bodies; Stronger Soldier's +10 stats / +15 HP on top would cancel P4 lethality. Default profile `xo` (switchable in the table to `stronger` = the Workshop values):
- Recruits: **TU +10** (with flat TU costs, TU is the main progression stat), Strength +5 (P5 carry weight), **HP +5** (not +15), Accuracy/Reflexes/Bravery unchanged. Recruit cost 20k → 10k (you need twice as many). `soldier_master_plus5stats` becomes a real +5.
- Enemy **count** ×1.75 (not enemy HP) keeps the kill economy. Kills are shared by more soldiers, so medals come slower per soldier → keep Impactful's bonus sizes, but cap Accuracy at +5 per medal (it feeds Ballistics Overhaul's spread).
- `xo_loot` multiplier starts at ×3 (Better Loot's ×5 is the upper bound), so a 16-soldier mission pays for 16 soldiers' gear.
- **User decision needed** (action 10): profile `xo` or `stronger`.

**Armour mapping (`xo_armour`).** Vanilla xenonaut suits [V]: tactical, combat, guardian (+v2), colossus (+v2), exosuit, warden, hazard, stealthsuit. X-Div lines: Jackal/Fox → new light tier-1 pair (Fox = chemical/thermal resist); Wolf ≈ guardian, so **Direwolf, Alphawolf** = new guardian-line tiers 3–4; Buzzard → new scout suit (TU/Reflex bonus; flight only if the `Flying` flag works on soldiers [?]); Predator ≈ colossus, so **Ripper, Devastator** = new heavy tiers (Strength up, Reflexes down); Sentinel/Warder/Guardian → new late all-round line parented on warden/exosuit.

## 3. Balance framework

**Single source of truth:** `balance/*.csv` at the repo root (one row per item) → `tools/xo_gen.py` → generated patches and templates inside `mods/xo_*`. Generated files are never hand-edited; the hook-run validator stays the gate. X-Division inputs stay in `docs/xdivision/csv/` and are joined by id. (Tooling is justified here: ≈600 highly regular templates; the Expansion analysis reached the same conclusion.)

| File | Rows | Core columns |
|---|---|---|
| `branches.csv` (built 0.9; replaces `tiers.csv` — damage differs per branch inside a tier) | tier ladder per branch | branch, tier, rifle_damage/armour_pen per MK, suppression_mult, cost_mult, mk_cost_mult, cores, eng_duration, research_mk1..3, look_suffix |
| `classes.csv` | weapon classes | class, vanilla_peer, damage_ratio, fire modes (`FireMode:Shots:Acc:TU%:Name`), clip, weight, reload, X-Div reference values `xd_b_*` |
| `weapons.csv` | every weapon, vanilla + new | id, source, owner, branch, tier, mk, class, parent, look, ammo, final stats, modes (flat TU), economy, research, xd_* inputs, overrides |
| `ammo.csv`, `research.csv` | clips (one per weapon), generated research projects | id, weapon, shots, weight, research · id, master, prereqs |
| `soldiers.csv`, `squads.csv` (built 0.9, no generator yet); `armour.csv`, `economy.csv`, `enemies.csv` later | same pattern | owner mod, vanilla value, xo value, reason |

**Workflow (v0, 2026-12-21):** edit a cell → `python tools/xo_gen.py scale --write` (recomputes derived cells of `source=xdivision` rows from the formulas below, keeps cells listed in `overrides`, prints a ladder check) → `python tools/xo_gen.py weapons <mod> --branch <b> [--clean]` (per row: GC + ST weapon, GC + ST clip, engineering project; plus the branch research chain) → `x2.py validate <mod>` → deploy. Column reference and the exact formulas: `balance/README.md`. Deviations from the text below, decided in 0.9: a damage **floor** (95 % of the vanilla class line scaled by the ladder), MK cost ×1 / 1.5 / 2 instead of ×1 / 2 / 3 (×3 would price Division MK3 at gauss level), one clip per weapon, research gives unlimited clips like vanilla. **Open (ladder check):** Division MK1 (37) sits below vanilla Accelerated v2 (40), and both unlock from `alien_weapons_magnetic` — decide: raise Division to ≥ 41/47/54, gate it later, or have Division replace the v2 line.

**Tier ladder** (rifle damage; MK step ×1.15 like vanilla v1→v2; vanilla values unchanged):

| Tier | Kinetic | Energy | Rifle damage MK1/2/3 | ArmourPen | Anchor |
|---|---|---|---|---|---|
| T0 | Ballistic | — | 34 / 40 / 46* | 0 / 5 / 8 | [V] |
| T1 | Division | Laser | Division 37/42/48 · Laser 40/46/53* | Division 5–10 · Laser 0 | laser [V] |
| T2 | MAG | Pulse | MAG 50/57/65 · Pulse 46/53/61 | MAG 10–15 · Pulse 5 | new; fills the 46→60 gap |
| T3 | Gauss | — | 60 / 69 / 79* | 10 / 10 / 18 | [V] |
| T4 | — | Plasma | 77 / 90 / 103* | 15 / 15 / 22 | [V] |
| T5 | Rail | Sonic | Rail 95/109/125 · Sonic 115/132/150 | Rail 35–50 · Sonic 10 | new |
| T6 | — | AntiMatter | 105/120/138, MK4 160 | 90 | new |

\* new `_v3` in `xo_balance`. Kinetic branches lead on armour penetration and magazine size, energy branches on accuracy and suppression, so each tier keeps a reason to own both.

**Rescaling X-Division → X2.** Never copy an X1 number; use its *ratio inside X-Division* (`xd_` = X-Div value, `b` = X-Div ballistic weapon of the same class):
- **Damage** = `tier.rifle_damage[mk] × class.damage_ratio × clamp((xd_dmg / xd_branch_rifle_dmg) ÷ (b_dmg / b_rifle_dmg), 0.8, 1.3)`. Class ratios from vanilla [V]: pistol 0.82, shotgun 0.82, smg 0.74, rifle 1.0, lmg 1.0, sniper 1.18; minigun 0.6 and cannon 1.6 are starting guesses.
- **Accuracy per mode** = vanilla class value (rifle snap 38 / normal 72 / aimed 110 / burst 40 [V]) + `clamp((xd_acc − b_acc) × 0.5, −15, +20)`.
- **TU cost (flat)** = `round(vanilla % × 0.52)` (Absolute Shots' 52-TU reference soldier) × `clamp(xd_AP / b_AP, 0.75, 1.35)`.
- **Burst shots, clip** = class default × `clamp(xd / b, 0.5, 3)`, rounded, then the firefight multipliers below.
- **Suppression** (per bullet) = class value from `classes.csv` × `branch.suppression_mult` (vanilla suppression/damage ≈ 0.44 rifle, 0.6 lmg [V]).
- **Range** is not ported as a number; it becomes ShortRangeBonus / aimed-accuracy flavour.
- **Armour**: X-Div K/E/C/I % → rank inside X-Div → interpolated between the vanilla suits that bracket it in the mapping; weight, Strength and TU modifiers take X-Div's sign and rank only. X2 has 12 resistance keys [V]; chemical→chemical+gas, incendiary→thermal.
- **Cost / time** = vanilla peer's cost × `cost_mult[tier]` × MK (1, 2, 3) + cores (MK2: 2 cores; MK3: + alenium), durations from vanilla duration masters. X-Div's price typos (Rail/Sonic MK2/3, Electron) disappear by construction.
- **Research**: 1,000 X-Div projects → ≈120. Per branch 3 (tech / advanced / MK3 gate), per armour step 1, interrogations per race-rank. The probabilistic data-hack becomes deterministic (interrogate rank X).

**Firefight targets (P4)** — multipliers on class defaults, one row each in `classes.csv`:
- Modes: rifle = snap / aimed / burst 3 / **auto 6**; smg = snap / burst 4 / **auto 8**; lmg = burst 5 / **burst 15**; minigun = burst 20 / 40; pistol, sniper, shotgun unchanged. Per-shot accuracy of automatic modes −20% vs vanilla burst.
- Magazines ×1.5 for automatic classes (rifle 20 → 30, lmg 50 → 75) at unchanged magazine weight.
- Suppression: the maximum per turn and gun is about vanilla (SMG and alien rifle 1.25×; per bullet: rifle 8, SMG 5, LMG 13), because there are twice as many guns; factor `SUPPRESSION_TURN_FACTOR` in `tools/xo_gen.py`; Bravery untouched at first (one knob at a time).
- Lethality anchor, judged in game: an unarmoured same-tier soldier dies to 2 rifle hits; a same-tier suit survives 3; an auto burst at medium range lands about 2 of 6.

**Squad targets (P3):** Crew 16 / 20 / 24; alien crew quantity ×1.75 (round up, at least +1), reinforcements ×1.5, limited per map by SpawnPoints [?].

## 4. Phases

Replaced by `slice-plan.md`.

## 5. Risks, open questions, cheapest tests

| # | Risk / question | If the answer is no | Cheapest test |
|---|---|---|---|
| R1 | 16–24 soldiers really deploy (landing-zone placement, strike-team UI built for 8–12) | cap at what fits, or keep 12 + droids/vehicles as the extra bodies | probe 0.4: count soldiers on mission 1, screenshot the strike-team screen |
| R2 | more aliens than a map has SpawnPoints | scale reinforcements instead of initial crews | Phase 1: one crash site + one terror map with `-cheatmode`, count aliens |
| R3 | extra fire modes appear, AI uses them, flat TU is honoured | keep the vanilla mode count, raise Shots only | probe 0.5 |
| R4 | belt/backpack grids are data | P5 = weights, sizes, magazines until a code/UI mod | probe 0.6 |
| R5 | Ballistics Overhaul runs on 7.29 | Layer A only; own code mod in Phase 6 | 0.8: one firefight, read `openxcomballistics.log` |
| R6 | plain names without `LocalizableGUID` display | generate locale rows (wiki page still unread, `sources.md`) | probe 0.3 |
| R7 | patches that target **another mod's** template work, and a missing target is only a warning | each content mod carries its own firefight values (generator switch) | Phase 1: disable `xo_weapons_division`, read the log |
| R8 | `Dependencies` / `LoadAfter` semantics | manual order documented in the pack README | 0.2: depend on a disabled mod, look at the Mods menu |
| R9 | formula balance feels wrong in play (lethality, economy at 2×) | edit the table, regenerate | Phase 1 exit session; user notes per tier |
| R10 | save compatibility of crew/slot changes | new campaign for Phases 1–2; later waves are additive | load a Phase 1 save after each wave |
| R11 | ≈600 generated templates, silent patch failures | `test` ops + WARN log + validator + conflict scan in the review gate | every deploy |
| R12 | new enemy variants in crews are data; a new race is unproven; new ability classes are code | P7 stays on variants + existing abilities | probe 0.7 |
| R13 | licences: X-Division unstated, Expansion's permission covers its author only | personal use; the family is never uploaded | — |
