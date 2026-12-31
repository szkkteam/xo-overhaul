# Slice 2 build spec — "Arms Race" (2026-12-21)

> **Coordinator amendments (binding, they win over the text below)**
> 1. Slice 2 is built in the staging copy `mods/_xo_next/`, never in `mods/xo_overhaul/`, because the user may be playing slice 1. It is copied over only after review.
> 2. The track choice at Corporal offers the **three** best-fitting tracks, not two (the user wants real choices).
> 3. Suppression follows the slice 1 rule: the target is the maximum per turn, about equal to the vanilla peer (squads are already 2x; SMG 1.25x); per-bullet values are derived in `xo_gen.py`.
> 4. No research with an empty reward: trauma kit, gas filter and attachment projects stay out of slice 2 until the item exists.
> 5. Shipped ids are never renamed or removed (slice-plan rule 12).

Style of `docs/design/slice-1-spec.md`. All mod files go to `mods/xo_overhaul/`. `V/` = `reference/vanilla/`.
Tags: **[V]** read in vanilla data or tool output · **[V code]** read in `reference/decompiled` · **[?]** not verified · **[GAME]** only a play session can prove it.
Nothing was run in game. I wrote no files; the simulation used a scratch copy of `balance/`.

## A. The phase
- **Start:** first Scouts cleared, about day 45. **End:** first Observer, day 145 [V `xo_tree.py dates`].
- **What the player meets** (earliest days [V]; which crew file each mission uses is [?], scout S5):
  | Day | Event |
  |---|---|
  | 38–90 | Cleaner month 2–3 missions |
  | 73 | first Destroyer: Sebillians, poison gas, hyperdrive, `datacore_destroyer` |
  | 92 | alien plasma weapons, servitors, fighters |
  | 123 | Androns |
  | 130 | terror tier 0 and the first alien officer (Psyon); Sebillian and Wraith officers on 145 |
- **New for the player:** Division MK2 (about day 50), cores, Jackal and Fox, TU by position, skill choice, Dragonfly with 20 seats (already in slice 1 data); at the end Division MK3 and laser MK3 (day 130+).
- **New for the enemy (parity, rule 8):**
  | Player gets | Aliens answer in the same phase |
  | MK2 automatic fire | Brute with a magnetic LMG, burst 10 from slice 1, 160 HP |
  | explosives (C4 from `xo_black_market`) | swarm drones that explode on death |
  | MK3 and laser MK3 | Brute Elite with a plasma LMG, and the Chieftain's heal aura |
- Cleaners get no new unit: their month-3 magnetic and body-armour loadouts already exist [V `cleaner^default^soldier^bodyarmour_magnetic`].

## B. Items (exact ids)
- **Division MK2/MK3:** `xo_division_{pistol,smg,rifle,shotgun,sniper,heavy,minigun,cannon}_mk{2,3}` plus `<id>_clip`. All 16 rows are already in `balance/weapons.csv` [V]. Research gates `xo_division_tech_advanced` and `xo_division_tech_ultimate`.
- **Laser MK3:** `xo_laser_{pistol,shotgun,rifle,sniper,heavy}_mk3`, five classes.
  - Parent = the vanilla `laser_<class>_v2` GC template; ammo = the vanilla `laser_<class>` clip.
  - `tech_tree.csv` currently says "planned: 8 classes"; change the grant to `weapon:xo_laser_*_mk3`.
- **Stats rule:** no hand numbers. Damage = `branches.csv` rifle ladder (division 42;47;52, laser 40;46;53) × class ratio via `xo_gen.py scale`. Flat TU on reference 52, burst ≤ clip and ≤ 40, recoil 0.1 (lasers 0.05). The ladder check must print nothing.
- **Cores:**
  | Id | Name | Made from |
  |---|---|---|
  | `item/xo_core_ballistic` | Accelerator Core | 2 × `item/weapon/alien_magnetic_weapon` (day 7+) |
  | `item/xo_core_energy` | Emitter Core | 2 × `item/weapon/alien_plasma_weapon` (day 92+) |
  - Both ids already match `branches.csv core_item` [V]. Each needs a GC and an ST template.
  - They do not drop. Two repeatable engineering projects (`xo_strip_magnetic`, `xo_strip_plasma`) consume the alien weapons and give one core.
  - The consume side is the vanilla pattern `ItemsPq Consumes:true Variant:Cost` [V `analysis_corpse_cyberdrone`]. The output side must be copied from a vanilla weapon engineering project [?] (scout S3).
  - Every recovered alien gun already gives 1 weapon item (sells for 10,000) plus 1 alloy [V `alien_magnetic_lmg` RecoveredItems]. So the choice is sell or strip.
  - Cost per weapon [V csv]: Division MK2 2 cores, MK3 3, laser MK3 2 energy cores.
- **Armour** (GC + ST each, engineering project, Parent `masters/item/armour/armour_xenonaut`):
  | Id | Look (vanilla, unused by the campaign) | Stats |
  |---|---|---|
  | `item/armour/human/xenonaut/xo_jackal` | ArmorID `combat`: prefab male/female, torso portrait and paperdoll exist [V index] | HP 12, weight 7, light kit layout |
  | `item/armour/human/xenonaut/xo_fox` | ArmorID `tactical2`: prefab male/female plus `_extra_armour` and `_jetpack` exist [V]; paperdoll `hazard` [V] | HP 10, weight 6, chemical and thermal resistance +30, light kit layout |
  - Reference points: Tactical 6/6, Warden 14/6, vanilla Defender 10/16 [V].
  - `combat_extra_armour` has no prefab; the key falls back by segments [V code `GetExactWithFallbackWithSeparator`], the visual result is [GAME].
- **Corpses** (names fixed by `tech_tree.csv` tokens [V]): `item/corpse/corpse_xo_swarm_drone` (Parent `corpse_cyberdrone`) and `item/corpse/corpse_xo_chieftain` (Parent `corpse_sebillian_large`), GC + ST each.
- **Other grants:** `item/weapon/c4_charge` and `item/weapon/module_move_tier1` are vanilla stock [?, untested per the csv]. Trauma kit, gas filter and attachments stay `planned:`; they are not built in slice 2.

## C. TU by position
Zones come from the existing `assembly/common/kit_layouts.json` block kinds (vest, pouch, pack) [V file].

**Vanilla today** [V `masters/item/item.json` InventoryMovementS]: any move between own slots costs 10; Backpack or Ground into the weapon costs 10 + ReloadCost; Belt into the weapon costs ReloadCost; a move inside the same slot costs 0 [V code].

**New rule:** cost = draw (by source zone) + stow (by target slot), in TU.
| | Hands | Vest | Pouch | Pack | Ground | Armour slot |
|---|---|---|---|---|---|---|
| Draw | 0 | 2 | 3 | 12 | 6 | 10 |
| Stow | 0 | 2 | 2 | 6 | 0 | 10 |
- Reload through the panel: ReloadCost + 0 (vest) / 2 (pouch) / 12 (pack) / 6 (ground).
- Quick reload (HUD): searches the Belt board only [V code `GetFullerAmmoFromBelt`]. Vest clips are taken first, a pouch clip costs +2, the pack is never used.
- Hand to hand: 4. Moves inside one slot stay 0. Giving to another soldier stays 10.
- A slot without a layout mask keeps the vanilla result. Aliens and the AI are untouched.
- Grenade and medikit use from the belt are **not** changed: no hook on `GetTotalTimeUnitsCostRaw`, which is a hot path the AI also calls.

**Hooks** (new module `src/TuCost/`, all [V code]):
1. Postfix `InventoryMovementTrackingComponent.CalculateCostOfMove(actor, item, sourceSlot, targetSlot)`.
   - Source zone = `GetOriginPositionOfItem` if the item is tracked, else the item's current address (accessor name [?], scout S4).
   - The method has no target position, which is why stow is per slot.
   - `InventoryPanelElement` shows and deducts `GetTotalCostOfMoves()`, so the vanilla cost box shows our numbers with no UI work.
2. Postfixes `ReloadWeaponActParameters.GetFullerAmmoFromBelt` / `GetAmmoFromBelt` (stable sort, vest first) and the `FullCost` getter.
3. Postfix `ReloadWeaponAct.OnStarted`: it charges `_weapon.ReloadCost()` directly, so the surcharge needs its own `DeltaTimeUnits` when not `IsFree`.
4. Postfix `GCWeaponSystem.CanReload` for affordability [per `docs/code-hooks.md`, not re-read].

**Proof:** signatures resolved with `AccessTools` and a logged failure; a cost table printed once per load with `[xo]`. [GAME]: the label, the deduction, quick-reload order.

## D. Promotion choice and TU skills
- **Smallest screen: the vanilla simple dialog.** `ShowDialogCommand.Create(title, message, DialogBoxCallbacks)` builds one button per callback with free text [V code `DialogBoxController.OnSetTarget`, `DialogButtonController`]. It is used all over the strategy screen, and `DialogSystem` is registered there [V code].
- Not `ShowMultiChoiceDialogCommand`: it is a dropdown and no game code uses it [V code].
- **Flow:**
  1. `SoldierSkillSystem` stops auto-granting when `skills.json` has `"choice": true`.
  2. A rank without a skill is "pending", derived from the existing keys (no `xo.skill.*` with that rank index). No new save keys, and slice-1 saves have nothing pending.
  3. On `LoadScreenRevealedReport` in Strategy, one dialog per pending soldier, highest rank first: title = name, rank, track; message = two skills with numbers; buttons `[A] [B] [Later]`.
  4. At Corporal the two buttons are the two best-fitting tracks from the existing fit rule.
  5. "Later" keeps it pending and asks again at the next return to the geoscape. `"choice": false` restores slice-1 behaviour.
- `skills.json` schema version 2: every rank holds `a` (the existing skill, id unchanged) and `b` (new). Ids are never reused.
- Grants happen only in Strategy, so the double-grant trap in `NOTES.md` does not apply.
- **New B skills:**
  | Skill | Offered to | Effect | Technique |
  |---|---|---|---|
  | Belt-Fed | Gunner, Sergeant | reload of `lmg` anim-set weapons ×0.5 when the clip is in vest or pouch | TuCost module |
  | Quick Pin | Grenadier, Sergeant | throws ×0.7 TU | data `TUCostModifier` `TUCost.Throwing.*` ($t 190/189, as Colossus [V]) added in a postfix on `CreateCombatantBasedOnStrategyCombatantData` [V code exists] |
  | Pack Mule | Gunner, Grenadier, Medic, Lieutenant | pack draw 12 → 6, stow 6 → 3 | TuCost module |
  | Quickdraw | Assault, Marksman, Recon, Lieutenant | `pistol` anim-set item to hands 0 TU, hand swap 0 | TuCost module |
  - Other ranks: B = a second stat skill on a different stat (data only).
  - GC reads the skills from `actor.History()`; History is cloned into the mission [V code per `code-hooks.md` §3, not re-read].
- [GAME]: dialog timing over the debrief, six dialogs in a row, text fit.

## E. Enemies
| Enemy | Body | Mechanic | New files |
|---|---|---|---|
| **Sebillian Brute** | vanilla species `brute`, in no crew file today [V grep]. Actors `brute/default/{soldier,elite}`, prefabs `brute/default/large_light` and `large_heavy`, sounds, corpse and captured items GC+ST, `autopsy_brute` all exist [V] | all existing: 160 HP, Regenerate 35, large body, magnetic LMG; `^melee` loadout charges; Elite has a plasma LMG | none, only crew rows |
| **Sebillian Chieftain** | species `brute`, new actor `actor/combatant/brute/default/officer/default.json`, new armour `item/armour/xo_chieftain` with ArmorID `large_powerarmor_helmet` (prefab exists, no armour uses it [V]) | existing components: `AutoHeal` $t 93 (Range 6, 0.5): heals friendly `Healable` units in sight for half the damage they take, never itself [V code]. Vanilla servitor uses it; organic aliens are `Healable` [V]. Plus Regenerate 35, 200 HP | actor, armour GC+ST, loadout `brute^default^xo_chieftain^default`, corpse |
| **Swarm drone** | species `drone`, new actor `actor/combatant/drone/default/drone/default.json` (rank `drone` is in `ranks.json` [V]), armour `item/armour/xo_swarm_drone` with ArmorID `cyberdrone` (vanilla prefab) | existing: `EnvironmentEffect` with a Dead trigger, copied from the cyberdrone master and retuned (range 2.5, thermal 45; vanilla 2.5/50 [V]); HP 40 (vanilla 150); `BodySize small`, which changes hit chance only, not the model [V code]; no shield; weak weapon `item/weapon/xo_swarm_arc` (Parent `alien_cyberbeam`). **Code, optional:** `Kamikaze`, a drone next to an enemy at the end of its turn kills itself | actor, armour, weapon, loadout `drone^default^xo_swarm^default`, corpse |
- Sebillians already regenerate 50 per turn [V], so the Brute's identity is the LMG tank, not regeneration alone.
- `brute_praetorian` has an ST armour but no GC armour [V]; do not use it.
- A captured Chieftain gives the vanilla `captured_sebillian`, so there is no officer before day 130.
- Drones have only idle, aim and destroyed animations [V index], so a melee drone was rejected.
- **Crews** (rows in `balance/enemies.csv`, written by `xo_crews.py`; gates add up):
  | File | Reduced | Normal | Increased |
  |---|---|---|---|
  | `ufos/crew_destroyer_phase1^sebillian` | 1 Brute (Defender) | — | — |
  | `ufos/crew_destroyer^sebillian` | 1 Brute | +1 Chieftain (CommanderGuard) | +1 Brute Elite |
  | `abduction/abduction_tier2_sebillian` | — | 1 melee Brute | — |
  | `ufos/crew_destroyer_phase1^psyon`, `crew_destroyer^{psyon,wraith,sebillian}` | 3 drones (General) | +1 | +2 |
  - There is no `crew_destroyer_phase1^wraith` [V].
  - Drones sit in every species' Destroyer so the Teardown always has a source.
- **Body route.** Slice 2 ships vanilla prefabs only; two of the three looks are new to the player. A bundled combatant prefab is a **spike outside the mod** (`xo_probe_body`).
  - The prefab path is `actor/combatant/<species>/<group>/<ArmorID>[_modules]^<biome>^<gender>` [V code `ActorPrototypeKey`], so a new ArmorID with a prefab in a mod bundle is the route. Target: `drone/default/xo_swarm^default^default.prefab`.
  - **Static proof that is enough to plan slice 4:** (1) `x2.py validate` resolves the ref against the bundle `.manifest`; (2) the UnityPy container lists the lowercase path; (3) every MonoScript on the vanilla prefab has a stub with the same assembly, namespace and name; (4) `X2SkinCheck` passes on vanilla clips.
  - [GAME]: rendering, animator, fog of war, death pose, and whether the unfinished vanilla Brute animates at all.

## F. Open research ≤ 10 until day 150
- Simulated (60 runs, cells are mean / worst run of open projects):
  | Variant | Day 60 | Day 90 | Day 120 | Day 150 |
  |---|---|---|---|---|
  | vanilla alone | 2.2 / 5 | 2.8 / 9 | 5.2 / 8 | 3.3 / 6 |
  | slice 1 alone | 5.8 / 10 | 5.0 / 9 | 6.8 / 12 | 5.3 / 8 |
  | slices 1–2, today's table | 7.6 / 12 | 9.3 / 16 | 12.9 / 22 | 10.9 / 16 |
  | slices 1–2, gates below | 6.2 / 10 | 7.0 / 11 | 9.1 / 14 | 8.2 / 12 |
- The target is met on the mean (peak 9.1) but not in the worst run (14). The cause is lab backlog, which slice 1 alone already shows (12); gating cannot remove it.
- I simulated the gates below plus one more (laser MK3 behind Division MK2) that I then dropped as odd; it only matters after day 130. WP1 must rerun the check.
- **Gates** (science column of `tech_tree.csv`, additions only):
  - `xo_field_webbing` + `xo_division_tech`
  - `xo_armour_jackal`, `xo_trauma_kit`, `xo_black_market` + `xo_field_webbing`
  - `xo_toxin_samples` + `xo_trauma_kit`
  - `xo_chieftain_study` + `xo_toxin_samples`
  - `xo_armour_fox` + `xo_toxin_samples`
  - `xo_signal_intercept` + `xo_black_market`
  - `xo_alenium_handling`, `xo_hardpoint_airframes` + `xo_signal_intercept`
  - `xo_escort_doctrine` + `xo_hardpoint_airframes`
  - `xo_dis_andron_frame` + `xo_dis_swarm_drone`
  - `xo_division_tech_advanced` + `xo_suppression_study`, whose evidence becomes `item/datacore_scout|item/corpse/corpse_mentarch` (day 45). Today MK2 opens on day 7 [V `xo_tree.py show`].
- **Instant (points 0):** the three `xo_int_officer_*`, `xo_dis_swarm_drone`, `xo_chieftain_study`, `xo_dis_andron_frame`, `xo_toxin_samples`. They still grant.
- **Rule for slice 3:** with its rows loaded the mean reaches 11.8 on day 150 even with these gates. Every slice-3 row that can open before day 150 must hang on a slice-2 end project.
- **Gate for this slice:** `xo_tree.py check` with slices ≤ 2 shows mean ≤ 10 on days 60–150.

## G. Work packages
One owner per path. Scouts first, in parallel:
- S1: does `xo_gen weapons --branch laser` work, and does it need the core items to exist?
- S2: script list of the vanilla cyberdrone and brute prefabs.
- S3: the output side of a vanilla weapon engineering project.
- S4: accessor for an item's board address in GC, and how `src/Inventory/BoardView.cs` reads it.
- S5: which crew file each Destroyer mission uses; interceptor hardpoint data.

| WP | Agent | Owns (nobody else writes) | Needs | Parallel |
|---|---|---|---|---|
| 1 Tables | mod-builder | `balance/*.csv` (laser MK3 rows, enemy rows, gates from F, new `armour.csv`) | scouts | — |
| 2 Cores and weapons | mod-builder | `template/*/item/xo_core_*`, `projects/engineering/xo_strip_*`, generated `item/weapon/xo_division_*_mk{2,3}`, `xo_laser_*`, `item/ammo/*` | 1 | with 3, 4, 6 |
| 3 Enemies | mod-builder | `template/groundcombat/actor/combatant/{brute,drone}/**`, `item/armour/xo_{chieftain,swarm_drone}`, `item/weapon/xo_swarm_arc`, `item/corpse/corpse_xo_*`, the two loadouts, `data/common/template_producers/**` (through `xo_crews.py write` and `check`) | 1 | with 2, 4, 6 |
| 4 Armour | mod-builder | `item/armour/human/xenonaut/xo_{jackal,fox}` (GC+ST), their engineering projects, `assembly/common/kit_layouts.json` | 1 | with 2, 3, 6 |
| 5 Research | mod-builder | `projects/research/xo_*` and Xenopedia entries (`xo_tree.py gen xo_overhaul --slice 2`) | 2, 3, 4 (the `~item` tokens must exist) | — |
| 6 TuCost | mod-engineer | `src/TuCost/**`, `src/Overhaul.cs`, `XoOverhaul.csproj`, `NOTES.md` | S4 | with 2–4 |
| 7 Skill choice | mod-engineer | `src/Soldiers/**`, `assembly/common/skills.json` | 6 (Overhaul.cs, TuCost API) | with 5 |
| 8 Kamikaze | mod-engineer | `src/Enemies/**` (the registration line goes through WP 6's owner) | 3, 7 | — |
| 9 Icons | art-builder | `texture/**`, `art/xo_overhaul/**` | 1 | with all |
| 10 Body spike | art-engineer | `mods/xo_probe_body/**`, `unity/X2ModKit/**` | S2 | with all |
| 11 Medals, hardpoints | mod-builder | `template/strategy/aircraft/profiles/xenonaut/xo_*` and medal data | 5 | last |
| 12 Review | mod-reviewer | none (findings only) | all | — |
| 13 Finish | main session | `README.md`, `docs/mod-catalog.md`, `docs/slice-plan.md` status, validate, deploy | 12 | — |

## H. Risks and cut order
**Risks**
- The vanilla Brute is unfinished content: it sets `IgnoredValidators` and was never placed [V]. It may not animate [GAME]. Fallback: the same rows with species `sebillian` and a new rank.
- `AutoHeal` on an organic caster is untested; the beam prefab is the servitor's [GAME].
- Engineering output format for cores [?]. If it fails, cores become a second `RecoveredItems` group on the alien weapons (a weighted entry with an empty result is [?]).
- Saves: new items, projects and aircraft reach old campaigns through CatchUp [V code per `NOTES.md`]. Crew patches apply live [?]. The hardpoint change on existing aircraft does not reach old saves [V code per `NOTES.md`].
- Schema v2 of `skills.json` must still read slice-1 stores; ids are frozen.
- `ReloadWeaponAct._ammo` is a private field; a game update can rename it.
- A drone chain reaction may wipe its own crew, or a packed player squad, with thermal 45 [GAME balance].
- A Fox soldier with modules may fall back to another prefab [GAME].

**Cut first, in this order:** (1) hardpoints, (2) medals, (3) Kamikaze code, (4) Brute Elite rows, (5) Quickdraw, (6) Fox (Jackal stays). **Never cut:** cores, TuCost hook 1, the choice dialog, the research gates.

## In-game check (when the user plays)
1. Day 50+: Division MK2 is researchable, stripping two alien magnetic weapons gives a core, and a MK2 rifle costs 2 cores.
2. In a mission, open the inventory: pack to hand shows 12 in the vanilla cost box, vest to hand 2.
3. After a promotion a dialog offers two skills; "Later" asks again at the next return to the geoscape.
4. First Destroyer: a Brute with an LMG; drones explode when killed; with a Chieftain alive, wounded Sebillians near him heal.

## Decisions I made on your behalf
1. Slice 2 runs from about day 45 to day 145 (first Observer).
2. Cores are made in engineering from captured alien weapons (2 per core); they are not random drops.
3. Laser MK3 ships in 5 classes, not 8; laser SMG, minigun and cannon are deferred.
4. Laser MK3 ids are `xo_laser_<class>_mk3`, not `_v3`.
5. Jackal uses the unused vanilla `combat` look, Fox the unused `tactical2` look; no new armour models.
6. Stow cost is per slot, not per zone; only draw cost is per zone.
7. No "open the backpack" one-time cost; the pack draw of 12 carries it.
8. Using a grenade or medikit straight from the belt costs the same in vest and pouch (no hot-path hook).
9. Quick Pin is a flat throw discount, not position-based.
10. The choice screen is the vanilla button dialog with A / B / Later; the track choice offers the two best-fitting tracks, not all six.
11. The Brute is the unused vanilla `brute` species unchanged; it gets no new stats.
12. The Chieftain is a Brute-family unit with a heal aura, not a damage buff, and yields a plain Sebillian captive.
13. The swarm drone shoots a weak beam and explodes on death; self-detonation is optional code.
14. No new enemy in Cleaner crews.
15. New enemy bodies are a spike in a separate test mod; slice 2 ships vanilla prefabs only.
16. Seven source projects become instant, and ten slice-2 projects get an extra science gate.
17. Division MK2 moves from day 7 to about day 45 behind `xo_suppression_study`.
18. "≤ 10 open" is judged on the simulation mean, not the worst run.
19. Trauma kit, gas filter and attachments are not built in slice 2.
20. Armour numbers live in a new `balance/armour.csv` and the templates are written by hand; no armour generator.

## Scout results (2026-12-21) [V code / V]
- **Cores (S3):** output = `DeltaItemEffect` in `ProjectFSM.EntryEffects.Finished` (model: `projects/engineering/weapon_plasma_rifle.json`). Repeatable project that consumes a captured item: `projects/engineering/vehicle_ares_wreckage.json` (`ProjectMeta` "Repeatable,Stackable,Cancellable,CompleteNotification"; one `ItemsPq` with `Consumes:false` plus one with `Consumes:true`). "Consume 2, give 1" fits this shape; no vanilla project consumes a **weapon** item, so that detail is [GAME].
- `alien_magnetic_weapon` exists only as a strategy template, with no ground-combat twin.
- **Board address (S4):** `item.Address()` (`Artitas/Entity.cs:1737`) and `DirectionComponent`; slot via `CarrierLink`; tracked origin via `InventoryMovementTrackingComponent.GetOriginPositionOfItem` → `Optional<PositionData>{Address, Direction}`. Block of a cell: our `Layouts.cs` `BlockAt(i, j)` and `Block.Kind` (vest, pouch, pack).
- **Reload charge:** `ReloadWeaponAct.OnStarted` charges `_weapon.ReloadCost()` directly unless `IsFree`; `GCWeaponSystem.CanReload` compares `ReloadCost` with `AvailableTU`. Both confirm the hooks in section C.
- **Destroyer crews (S5) [V]:** every `crew_destroyer*` file is used. First Destroyers (14–16 March): `crew_destroyer_phase1^{psyon,sebillian}`; main line: `crew_destroyer^{psyon,sebillian,wraith}`; retaliation: `crew_destroyer_flightcrew^{mantid,psyon,sebillian,wraith}` plus terror or abduction crews. The suffix is the faction only; crews mix species.
- **Brute (S2) [V]:** no crew, mission or test uses the species. Actors, loadouts, armours (except GC `brute_praetorian`), four prefabs, weapon overrides (`sebillian_brute`), sounds and corpse art exist. The link from species to animation set is not visible in data. **Do not place it before the prefab check is in.** Fallback: a new rank of species `sebillian`.
- **Prefab check (2026-12-21, UnityPy + Unity playback; replaces the Brute caution above):** `brute/default/large_light` (soldier) and `large_heavy` (elite) are safe **with an LMG**. **No melee Brutes**: the melee strike has no clip and T-poses, so the crew table's melee Brute becomes an LMG Brute. `large_powerarmor*` has broken IK references (no aim tilt, possible hang when it becomes visible while aiming); the red Chieftain look needs a repaired prefab copy in our bundle. `large_powerarmor_helmet` is also missing from `data/groundcombat/enums/armor_identifiers.json`.
- **Chieftain look:** start with ArmorID `large_heavy`; switch to our repaired red prefab under a new ArmorID when the art package delivers it.
- **Animation set** comes only from the prefab (`HumanoidDataBehaviour._unitAnimationFamily`), never from species. Alien LMGs use the set `rifle`.
- **Drone:** ArmorID `cyberdrone` with rank `drone` is safe. Needed: GC actor, GC + ST armour with the same name, loadout `drone^default^drone^default`.
- `IgnoredValidators` is no sign of unfinished content: 101 vanilla combatants carry it.
- **Research table (built 2026-12-21, replaces the gate list in section F):** `balance/tech_tree.csv` is the truth; 16 slice 2 projects, open at once 6–8 on average, worst 13. `xo_signal_intercept` also opens through any alien officer, so a player without a Cleaner officer is never locked out. Trauma kit, toxin samples, alenium charges and hardpoints moved to slice 3, escort doctrine to slice 4. Core projects: `xo_strip_magnetic` after `xo_division_tech`; `xo_strip_plasma` after `xo_division_tech` with an alien plasma weapon owned.
- **For slice 3:** its rows that can open before day 150 must hang on slice 2 end projects, or the list grows past 10 again.
- **Armour as built (2026-12-21, wins over section B):** Jackal HP 12, weight **4**, ArmorID `combat`, no Heavy Armour module. Fox HP 10, weight 6, ArmorID **`tactical`** (`tactical2` has no paperdoll and a placeholder portrait), resistances gas and alien atmosphere 100, chemical and thermal 30, energy 15. Numbers and peers: `balance/armour.csv`.
- **Enemies as built (2026-12-21):** Brute 160 HP, Elite 265, Chieftain 200 (heals others for half the damage they take within 6 tiles), swarm drone 40 HP, beam 20, blast thermal 45 / range 2.5 (about 26 next to a soldier in Tactical, 16 at two tiles; one blast never kills a full-health soldier, a packed block of six can). `xo_crews.py` needs a mod name; **raise `xo_overhaul` to 2 in its `SLICES` when slice 2 ships.**
- **Engineering time ×0.5** for everything a soldier carries or wears: 40 vanilla projects (list `HALF_TIME` in `tools/xo_gen.py`, which owns those patches) and all our weapons and armours.
- **Crew rule from slice 2 on:** strong new enemies (Brute, Elite, Chieftain) replace scaled units, swarm drones are added on top. A new unit's spawn target must exist on the maps its crew uses: the Destroyer interior (`ufo_gunboat`) has Commander, Defender, Noncombatant, Patroller; Scout interiors have no Defender; `CommanderGuard` exists only in alien bases, Harvester, Battleship and the ATLAS command room. An unknown target falls back to anywhere on the map.
- **Field Webbing** = vanilla `module_move_tier1`, patched to +4 TU, weight 4, one per belt.
