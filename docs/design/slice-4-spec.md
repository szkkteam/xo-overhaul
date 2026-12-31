# Slice 4 build spec — "Invasion" (2026-12-22)

> **Coordinator amendments (binding, they win over the text below)**
> 1. **Question 2 is answered** by the user's own words ("hell let loose", firepower on both sides): the 0 to +30 % band applies. The reference squad's gain must keep pace, as section F says.
> 2. **Question 1 is answered (2026-12-22):** the user wants medals with traits and human abilities. `docs/design/medals.md` replaces the medal part of section H (themed +6 totals).
> 3. Only the C# engineer edits `src/`; data agents report code needs. One owner per file set.
> 4. Slice 3 is frozen as `mods/_xo_slice3/` before any of this is written into `mods/_xo_next/`.
> 6. **MK steps must be felt:** in slice 3 each MK adds only about 10 % damage at armour 20 (15-35 % at armour 40). For Rail, Sonic and Gauss MK3 give MK2 and MK3 one handling gain each besides damage (for example a bigger clip that saves a reload, less TU per shot, less weight), stated as a result per turn.
> 5. The fire blueprint and the `research:` grant are first uses of a technique: trace both in the code before building on them.

Same format as `docs/design/slice-3-spec.md`. Built in `mods/_xo_next/` after slice 3 is frozen. `V/` = `reference/vanilla/`.
Tags: **[V]** vanilla data or tool output · **[V code]** decompiled code or our tools · **[?]** not verified · **[GAME]** only play can prove it.
Nothing was run in game and I wrote no project files; simulations used a scratch copy of `balance/`.
Ground rule applied: the user tests only after slice 9. So this slice uses vanilla bodies only, every code part has a switch in `assembly/common/modules.json`, and extras are cuttable.

## A. The phase
- **Start:** first Cruiser, day 241. Harvester 274 [V `tech-tree.md`]. **End:** first Battleship (after phase 5, about day 300 [?]).
- Also in this stretch: alien bases (from day 149), terror tier 4–5, Sebillian and Wraith leaders (215 / 257), UOO raid (about 262) [V `xo_tree.py` item days].
- **New for the player:** Pegasus with 24 seats (slice 1 data), Rail and Sonic MK1–3, Gauss MK3, the HEVY round ladder with incendiary, combat droids, Alphawolf and Ripper, four-hardpoint interceptors, themed medals, mutations v2.
- **Parity (rule 8):**
  | Player gets | Aliens answer |
  |---|---|
  | Rail / Sonic | alien Mass and Ion guns; vanilla fusion loadouts already exist [V `^fusion` loadouts] |
  | droids and more tanks | Gundrone packs; EMP stays the anti-machine answer (slice 3 rule) |
  | incendiary and stun rounds | Praetor: heavy commander that makes his crew immune to panic and pinning |
  | 4 hardpoints | escort wings (`xo_escort_doctrine`) |

## B. Time budget: one rule set for slices 4–9 (task 1)
**Today** [V `xo_tree.py check` and my 60-run simulation]: 72% of the tree by day 360, longest chain 13.
Reach by day 360: droid MK1 13%, mech guns 50%, Enforcer 16%, Siege tank 11%, Corsair 35%, Contrail 10%, AntiMatter MK1 5%, airstrike 1%.

**Rules**
1. **Lab points by proof type:** source 0; support at most 6,000; MK1 and MK3 at most 9,000 (hull and frame rows count as MK).
   - **MK2 costs 0 lab points:** it completes when its expert and evidence are in hand. Capturing the officer is the price.
   - The MK2 rule also applies to shipped rows (points only, no id changes). The caps apply to slices 4–9.
2. **The lab grows with the spine:** `research:0.05` on `xo_alloy_fabrication`, `xo_alien_reactor`, `xo_alloy_hardening` and `xo_fusion_reactor`; `xo_hack_armoury` already has it.
   - The grant is an `EntityModifierEffect` on the vanilla variable `research_point_generation_multiplier` [V file, V tool code]. No slice has shipped it yet [GAME].
3. **Chain:** only projects with lab time count. A branch ladder adds at most 2 timed steps. Spine projects take no gate from another trunk.
   - Drop `xo_alloy_hardening` from `xo_fusion_reactor`.
   - Merge `xo_antimatter_containment` into `xo_antimatter_tech` (not shipped, so it may go).
   - Result: 13 → 10.
4. **Headline rule:** droid MK1, first mech, mech guns, second fighter line, artillery and AntiMatter MK1 must be reached in at least 90% of simulated campaigns by day 360. `check` prints the reach rates (small checker addition; the gate needs it).
5. At most 15 open projects after day 150 stays.

**Result** [V simulation, rules 1–2; lab +10% from day 120, +20% from day 180]: 97% of the tree by day 360.
| Tech | Before | After |
|---|---|---|
| droid MK1 | 13% | 100% |
| mech guns | 50% | 100% |
| Enforcer | 16% | 95% |
| Siege tank | 11% | 93% |
| Corsair | 35% | 91% |
| Contrail | 10% | 81% |
| AntiMatter MK1 | 5% | 83% |
| AntiMatter MK3 | 0% | 51% |
| airstrike | 1% | 58% |
- Open projects: mean 15 at days 250 and 300, worst run 22.
- Airstrike needs one more cut: drop `xo_air_corsair` from its gates.
- This replaces the old "two thirds of the tree" target. Only AntiMatter MK3 and singularity stay a coin flip.

## C. Unused, finished vanilla content that fits (task 6)
| Vanilla | State | Use |
|---|---|---|
| HEVY rounds `ballistic_grenadelauncher_tier4`, `_smoke`, `_stun` | GC+ST, referenced by nothing [V scan] | rocket ladder; `_stun` is the reward of `xo_stun_gas_advanced` |
| fire blueprints `fire_spreading_1x1`, `fire_static_1x1` (thermal damage on enter, move, end of turn) | placed on vanilla town maps, so seen working in vanilla [V] | incendiary rounds and grenades |
| prefab `brute/default/large_powerarmor` (bare head) | no armour uses it; our shipped `bruteik` repair covers both power-armour brutes [V `chieftain-look.md`] | Praetor body |
| `vehicle_lmg_plasma`, `vehicle_rocket_fusion` | GC+ST, granted by nothing [V] | MARS and droid guns |
| clips `gauss_*_clip_v2`, `plasma_*_cell_v2` | unreferenced [V] | Gauss MK3 ammo parents |
| `module_insert_tier4` | unreferenced [V] | reward of `xo_alloy_hardening` beside the alloys |
| `alien_magnetic_shotgun` | not yet in `enemies.csv` [V] | base and Cruiser close-assault loadouts |
| crew rank `drone.gundrone` | already in `crew_terror^tier_1^mantid`, but no `drone/default/gundrone` actor exists [V] | our Gundrone actor fills a rank vanilla already spawns |
| `vehicle_sentry` (engineering project, $40,000) and `sentry_*_lmg_v2` | present; whether vanilla unlocks it is [?] | cheap static droid, cut-first extra |
- **Not usable as they are:** `gun_drone2_anim.prefab` (model folder, no actor prefab; needs the swap route), `mantid/old_*`, `mars_new`, `old_ares`.
- Every pick gets the rendered-image check before it is placed (slice 3 amendment 5).

## D. Items (exact ids)
- **Weapons (generated):** `xo_rail_<class>_mk{1,2,3}`, `xo_sonic_<class>_mk{1,2,3}`, `xo_gauss_<class>_mk3`, plus clips.
  - Target, as in slice 3: each new MK1 delivers at least 1.10 × the damage per turn of the previous branch's MK3 against the armour it is built for.
  - Rail = heavy armour, Sonic = light armour and suppression.
- **Alien guns** (tree tokens [V]): ST `item/weapon/alien_mass_weapon` from GC `alien_mass_{rifle,lmg}`; ST `item/weapon/alien_ion_weapon` from GC `alien_ion_{rifle,pistol}`. Parents are the vanilla fusion and plasma guns. Ion carries `EMPDamage`.
- **HEVY ladder and "flamers" (task 2):** all from parts vanilla runs today.
  - `xo_flame_tech` → `xo_hevy_incendiary` (Parent `ammo_hevy`, `SpawnOnExplosion` = `fire_spreading_1x1`) and `xo_grenade_incendiary`.
  - `xo_rocket_alenium` → vanilla tier-4 round and the smoke round.
  - `xo_stun_gas_advanced` → vanilla stun round.
  - **No stream flamethrower:** it would need a new projectile and animation set, neither provable offline.
  - Fire also burns our own side; the incendiary round is announced by its arc (rule 9 spirit).
- **Corpses** (tokens): `corpse_xo_andron_elite`, `corpse_xo_gundrone`, `corpse_xo_praetor`, `captured_xo_praetor`. The Harridan tokens stay on HOLD.
- **Armour:** `xo_alphawolf` (Guardian look, end of the line family) and `xo_ripper` (Colossus look, heavy kit). Numbers in `balance/armour.csv` against Guardian v2 and Colossus.
- **Prices:** everything is an engineering build with cost and time; no unlimited stock.

## E. Enemies (replace, never add; vanilla bodies only; task 4)
| Enemy | Body | Mechanic | Replaces |
|---|---|---|---|
| **Praetor** | `brute/default/large_powerarmor` + shipped IK repair. Fallback if the playback check fails: `large_heavy` | **code (`praetor`):** while he is conscious, aliens within 8 tiles cannot be pinned and do not panic; when he dies they lose morale at once. Fusion LMG, 320 HP | the officer at `CommanderGuard` or `General` in Cruiser and base crews; never the commander |
| **Gundrone** | `cyberdrone_heavy` (vanilla, in use) | data: no shield, twin Mass LMG (burst 10), 110 HP, small pack of 2 | 2 `cyberdrone` or `andron.warrior@General` |
| **Andron Elite** | vanilla `andron/default/elite` | data: its own corpse through a `RecoveredBody` patch, Ion rifle. It gates Rail MK3 and Ripper | — (vanilla unit) |
| **Leaders** | vanilla | `RecoveredBody` patch so a Psyon Leader gives `captured_psyon_leader` [V need in `tech-tree.md`] | — |
- Switch `praetor: false` leaves him a plain heavy.
- **Crews:** `ufos/crew_cruiser^*`, `ufos/crew_harvester^*`, `alienbase/crew_alien_base^*`, `terror/crew_terror^tier_{4,5}^*`. A scout must read interior spawn-point counts first, as for the Observer.
- **Praetor and Gundrone with their own models** would be mesh swaps through `looks`. They wait for the same answer as the Harridan; nothing in this slice depends on it.
- `xo_autopsy_harridan` stays on HOLD and out of `gen`.

## F. Firepower band (task 5)
- **Yes, let both sides rise faster here.** For Cruiser, Harvester, alien base and terror tier 4–5 crews the band against slice 3 becomes **0% to +30%** damage per turn. All other crews keep −5% / +15%. Head counts stay as scaled.
- **How the player keeps up** (checked with the same `power` method on a reference squad):
  - 24 seats against 20: +20%.
  - Rail and Sonic MK1 against MAG and Pulse MK3: +10%.
  - Droids as extra expendable bodies, Ripper armour, incendiary rounds.
- **Gate:** the reference squad's damage per turn rises by at least the crews' median rise. The tool prints both numbers side by side.
- Expected losses per mission go up. That is the "hell let loose" feel, and it is question 2.

## G. Combat droids (task 2)
- **What is proven:**
  - The Workshop mod spawns a player-controlled Andron from a thrown item through a blueprint `ActorTemplate` effect [V its files]. Vanilla uses that component only for Reaper cocoons [V]. The mod is built for 7.23 and unseen in game [?].
  - Vanilla's own proven route for a player machine is the vehicle: `masters/actor/combatant/mechanical/xenonaut/vehicle.json`, one seat, repair, wreck recovery [V].
- **Design:** the droid is a **seat unit on the vehicle master** (Armada rule).
  - `actor/combatant/mechanical/xenonaut/xo_droid_mk{1,2}`, with `BodyID` species `andron`, so the body is the vanilla Andron prefab with vanilla's controller [V code: prefab key = species / group / ArmorID].
  - ST vehicle items `xo_droid_mk1` and `xo_droid_mk2`; guns from the MARS list.
  - No thrown spawner: it skips seats, repair and the mission report.
- **Offline proof:** Unity playback of the Andron prefab with the vehicle gun sets (as for the Brute), then validate.
- **[GAME]:** armory and loadout screens for a vehicle that is not species `mechanical`.
- **Fallback, one data line:** `BodyID` back to `mechanical` with the MARS hull, sold as a light tracked drone.
- **Targets:**
  | | HP | Damage per turn vs a MARS | Cost | Note |
  |---|---|---|---|---|
  | Droid MK1 | 80 | 0.6 × | $90,000 | cannot be suppressed |
  | Droid MK2 | 120 | 0.8 × | — | carries the laser or gauss LMG |
- Droids are `EMPVulnerable` like every machine [V].

## H. Medals and hardpoints: firm in slice 4 (task 3)
- **Hardpoints:** small and data only. Three new interceptor profiles `xo_interceptor_tier{1,2,3}_hp4`, children of the vanilla ones.
  - Four full-width slots, power 27 / 27 / 30, weapon `EquipmentUsage` 1 [V Workshop analysis ].
  - Swapped in by `xo_hardpoint_airframes` through the vanilla aircraft upgrade effect.
  - CatchUp appends new aircraft for running campaigns [V code per NOTES].
- **`xo_escort_doctrine`:** the reward is the escort rule on the alien side plus one interceptor module. The scout must name a vanilla aircraft equipment item that fits; if none exists, the row moves to slice 7 with the fighters.
- **Medals:** code module `medals` (switch). Postfix on each medal's `get_Modifiers` [V code per `docs/code-hooks.md`], plus 8 tooltip texts with plain names.
  - This avoids the Workshop mod's missing translations [V ].
  - Each medal keeps vanilla's total (+6 points) but themed, for example +4 / +2.
  - Bonuses apply at award time, so earlier medals keep the old values [V code].
  - The user's own extension is unknown: question 1. The module reads `medals.json`, so the extension is data.
- **Why they will not slip again:** neither depends on any other package, and both sit before the enemy and weapon packages in the order below.

## I. Mutations v2 and active skills
- **Mutations:** passive only, through the proven spawn postfix and bake.
  - New: Calm Mind (Bravery), Closed Mind (`PsionicInvulnerable` flag), Compound Eyes (vision), Spring Legs (TU +4), Iron Will from the Praetor.
  - `xo_surgery_suite`: downtime 45% HP → 70% HP, and a second mutation on one site.
- **No Mesmerize for soldiers:** a player-triggered ability needs an ability-bar button nobody has proven [?].
- **Active skills as issued items:** a skill puts one special item into the soldier's kit at mission start (Medic: stim; Grenadier: one extra mine; Recon: flare). Item abilities already draw their own buttons [V vanilla medikit and grenades].
  - Code module `skillitems` (switch); cut first.

## J. Work packages
Scouts first, in parallel:
- S1: spawn points inside the Cruiser, Harvester and bases.
- S2: playback check of `large_powerarmor` and of the Andron with vehicle guns.
- S3: aircraft upgrade effect and a usable escort module.
- S4: how `vehicle.json` children pick body and portrait.
- S5: does vanilla unlock `vehicle_sentry`.

| WP | Agent | Owns | Needs | Parallel |
|---|---|---|---|---|
| 1 Tables and time rules | mod-builder | `balance/*.csv`, reach-rate print in `tools/xo_tree.py` | scouts | — |
| 2 Hardpoints | mod-builder | `template/strategy/aircraft/profiles/xenonaut/xo_*` | 1, S3 | yes |
| 3 Medals | mod-engineer | `src/Medals/**`, `medals.json`, tooltip overrides, `src/Overhaul.cs`, `modules.json`, `NOTES.md` | — | yes |
| 4 Weapons | mod-builder | generated Rail, Sonic, Gauss MK3; alien Mass and Ion guns; HEVY rounds | 1 | yes |
| 5 Enemies data | mod-builder | Praetor, Gundrone, Andron Elite, leader patches; `data/common/template_producers/**` (`xo_crews.py`) | 1, S1, S2 | yes |
| 6 Droids and armour | mod-builder | droid actors and items, `xo_alphawolf`, `xo_ripper`, `kit_layouts.json` | 1, S2, S4 | yes |
| 7 Praetor aura | mod-engineer | `src/Enemies/Praetor*.cs` | 3 (Overhaul.cs), 5 | — |
| 8 Mutations v2, skill items | mod-engineer | `src/Mutations/**`, `src/Soldiers/SkillItems*.cs`, `mutations.json`, `skills.json` | 7 | — |
| 9 Research | mod-builder | `projects/research/xo_*`, Xenopedia (`gen --slice 4`) | 2, 4, 5, 6 | — |
| 10 Icons | art-builder | `texture/**` | 1 | yes |
| 11 Review, freeze | mod-reviewer, main | findings; README, catalog, frozen copy `mods/_xo_slice4` | all | — |

## K. Risks and cut order
- A `research:` grant has never run; if the effect fails, the lab stays slow but nothing breaks [GAME].
- Points and gate changes reach a running campaign only for projects still equal to their template [V code per NOTES]. The final test uses a new campaign anyway.
- A droid with an Andron body on the vehicle master is the least proven piece; the fallback is one line.
- The fire blueprint was built for map props. Spawned by a round it may spread further than intended [GAME balance].
- +30% crews with no play test may overshoot. The `power` gate is the only guard; the band is one number in the tool.
- **Cut first:** (1) skill items, (2) sentry gun, (3) escort module, (4) Sonic MK3 and Rail MK3, (5) Praetor aura code (he stays a heavy), (6) Alphawolf. **Never cut:** the time rules, hardpoints, medals, droid MK1, HEVY ladder, Gundrone, leader patches.

## In-game check (after slice 9)
1. The research list never passes about 15 entries; MK2 projects complete the moment the officer is interrogated.
2. Engineering offers a Combat Droid that takes a seat like a MARS.
3. An interceptor shows four full hardpoints after the airframe research.
4. A new medal shows a themed bonus.
5. A Cruiser has a Praetor; while he lives, aliens near him cannot be pinned.

## Decisions I made for you
1. Slice 4 runs from day 241 to the first Battleship.
2. MK2 research costs no lab time anywhere; later rows get point caps; four spine projects speed the lab by 5% each.
3. The "two thirds of the tree" target is replaced by "headline techs reached in at least 90% of campaigns".
4. `xo_antimatter_containment` is merged away and `xo_fusion_reactor` loses its alloy gate, to bring the chain to 10.
5. Flamers are incendiary HEVY rounds and grenades; no stream flamethrower.
6. The rocket ladder is the vanilla HEVY with its unused rounds, not a new launcher.
7. Droids are seat units built like vehicles with the Andron body; no thrown spawner; the MARS hull is the fallback.
8. Praetor uses the unused bare-headed power-armour Brute body, Gundrone the heavy cyberdrone body; own models wait for your swap answer.
9. The Harridan stays out; the slice is complete without her.
10. Crews in Cruisers, Harvesters, bases and late terror may rise up to +30% in damage per turn; others stay at +15%.
11. Hardpoints and medals are fixed in slice 4 and built before the big packages.
12. Hardpoints come by research as new airframes, not as a silent patch of the vanilla ones.
13. Medals keep vanilla's total bonus, concentrated by theme.
14. Mutations v2 are passive only; no Mesmerize for soldiers.
15. Active skills are items issued at mission start, and first to be cut.
16. Escort doctrine stays in slice 4 only if a vanilla module fits; otherwise slice 7.
17. No new enemy body, own model or mesh swap is required by this slice.

## Questions only you can answer
1. Medals: you said you would extend Impactful Medals with your own idea. What is the idea? The module is built to take it as data.
2. From the Cruisers on, may missions get clearly deadlier for both sides (more of your soldiers lost per mission, more aliens killed per turn), or should losses stay about where they are while only the noise grows?

## Scout results (they win over the text above)
- **Spawn points [V], fewest of the variants:** Cruiser Commander 5, Defender 10, Noncombatant 11, Patroller 11 (interior 3 is the small one; no General, no CommanderGuard). Harvester Noncombatant 24, Patroller 16; Defender and Commander only in interior 1, Level2_* in both but not the same types; no General. Alien base: General, Commander, CommanderGuard and CommanderNoncom only. A missing target falls back to General, then to any alien point. **So: Praetor = `Defender` on the Cruiser, `Patroller` on the Harvester, `CommanderGuard` in bases.** (The slice 3 counts for Observer and Abductor came from an older parser that undercounts; they are lower limits, so they stay safe.)
- **Fire is proven in vanilla:** the HEVY frag round, the MARS rocket and the demolition charge already use `SpawnOnExplosion` with the fire blueprint (chance 3-5). An incendiary round only raises the chance. Fire: 10 thermal damage on entering, moving in or ending a turn in it; spreads only over flammable things; each burning tile dies with 20 % per round.
- **HEVY tier 4 round** needs its own Description, Portrait, SortOrder and ArmourDestruction (it inherits tier 1's 12; tier 3 has 40).
- **vehicle_rocket_fusion** (120 damage) has the same display name as vanilla's plasma rocket turret: rename. **vehicle_lmg_plasma** needs the same `Hands` fix as its laser and gauss siblings.
- **module_insert_tier4:** +12 HP (tier 3: +8), no Description, granted by nothing.
- **Sentry gun:** vanilla already unlocks it with the MARS research ($40,000), so nothing to build; the unused `sentry_*_lmg_v2` guns could be its upgrades.
- **Hardpoints, corrected [V]:** vanilla never converts an airframe; each interceptor tier is *built new* into an empty hangar (`StartBuildAircraftEffect` / `FinishBuildAircraftEffect`). **Decision:** `xo_hardpoint_airframes` unlocks engineering projects that build the four-hardpoint airframes the same way; old interceptors stay as they are. Tier 1 has slots Full, Full, Half, Half; tiers 2 and 3 already have four Full, so there the gain is power and weapon `EquipmentUsage`, not slots. The hangar screen reads slots from data.
- **Alien escorts are data [V]:** `data/strategy/mission_definitions/ufo/*_escorts.json`, producer `AlienSquadronProducer`, first entry leads, the rest escort. No vanilla item is an escort module, so `xo_escort_doctrine` rewards something else (for example an interceptor module nothing grants) and the escort rule is data.
- **Droid, corrected [V code]:** the strategy side builds a "mechanical" actor only for species `mechanical`; an Andron species would be made a human recruit and fail about ten other checks. **Decision:** the droid keeps species `mechanical` (seats, funding, armory, repair all work) and only its *visible body* is mapped to the Andron prefab by our Looks module. The engineer traces what vehicle code expects of the body (turret, weapon mounts, animation, falling, corpse). Fallback: MARS hull as a light tracked drone.
- **Lab speed [V code]:** `research_point_generation_multiplier` is read by the lab, written by the scientist supporters in vanilla with the same component shape as ours, additive over several sources. Whether the value survives a save is not confirmed: trace it.

## Code trace by the C# engineer, 2026-12-22 (read from code, not tried; H = History key, saved mid-mission and copied back)
**1. Medals.** Vanilla applies `Modifiers` once, when a medal is added. Soldiers who already own a medal would see the new numbers in the tooltip without having them.
- **Leap, Run For Your Life:** postfix on `PathingSystem.AddressContext` and `PositionContext`, wrapping `expansion` (not `application`). Vault and climb cost half, or steps cost x2/3; scale `estimation` too. "Has not fired" = H `xo.fired` = round, set on `ProjectileShotEvent` and `MeleeFinishedEvent`.
- **In the Zone:** `PostCombatantDeathReport`, killer from `DamageHistory`. +15 TU, own turn only, H once per round.
- **Unbroken:** prefix on `PerformMoraleCheckOnUnit`, postfix on `PsionicConflict.ComputeChanceToHit`. The +15 Bravery for comrades stays virtual, never written to the stat. Nothing to save.
- **Snap Out Of It:** at `TurnBegin/End` call `MindControlAbility.EndMindcontrol`, then `state.Stop()`. H once per mission. Control is back at once, so a save right after is safe. The mind-control round counter is not saved (vanilla).
- **On Your Feet:** at `TurnBegin/End` lower Stun below HP and set half TU. If the tile is occupied he waits. Only for stunned soldiers with HP > 0.
- **Clear mission keys** at `GameBegin/End`, like `ResetPerMissionHistory`. Never use `CombatantMeta` flags; they are copied back.
- **Guardian Angel (new):** postfix on `DamageSystem.AdjustHpStunAndBleed` with `MedikitConflict`, H per patient; 3 different comrades earn it.
- **Clear Mind (new):** postfix on `MindControlAbility.StartMindControl` marks the victim. For a kill, the control state is still active at `PostCombatantDeathReport`.
- **Storing and showing both:** H `xo.award.<id>`, granted in strategy after the mission like `SoldierSkillSystem.Grant`, stats once. Shown in our portrait tooltip plus a notification. Do not add them to `MedalsComponent`.

**2. Droid: possible with these fixes.** There is no turret code; the gun hangs on the palm bone. The Andron prefab has palms, hand and aim IK, an Animator and a collider.
- **Body:** Looks swaps only the ArmorID after the last slash. It must swap the whole key `mechanical/xenonaut/<ArmorID>` for `andron/default/andron_tier1`. Module off: ArmorID back to `mars_steel`.
- **Gun: a normal LMG, not a vehicle gun.** All Andron prefabs use the animation family `andron`, which has only generic one-hand and two-hand sets, so an LMG gets the two-hand set. Vanilla Androns carry only rifles, so the LMG grip needs a look in game.
- **LMG items:** vanilla LMGs only fit species `human`. Make child templates `xo_droid_lmg_*` with a droid prerequisite and `Integrated`.
- **Rank:** a new rank `xo_droid` in `data/common/enums/ranks.json`, plus a language row for its short name. The ground template is chosen by rank; with rank `mars` he would get the MARS template, which crushes walls.
- **Flags:** `Move,Turn,Interact,EMPVulnerable,PsionicInvulnerable,InvisibleInventory,InjuryImmune`, without `Crushing`.
- **Falling:** species `mechanical` has no fall animation, he just drops.
- **Cover:** a neighbour can shoot over him as if he were crouching, as with a MARS.
- **Death:** Andron animation with the vehicle death effect. The wreck needs its own `RecoveredBody`; its picture works through his own ArmorID.
- **Screens:** `PortraitLayers` are used as they are, but he needs his own portrait and paperdoll `<ArmorID>^default^armour.png`. The team slot shows the human background.
- **Fallback:** MARS hull.

**3. Praetor aura: possible, nothing saved.** Prefix on `PerformMoraleCheckOnUnit`, and on `SuppressionSystem.JoinLeaveSuppressedState` (leave, return false), for aliens within 8 tiles while he is conscious. Suppression is re-evaluated only when Suppression, Bravery or life status changes, so clear it when he comes near. Morale loss: our own subscriber on his death or stun, because vanilla's needs a known killer.

**4. Lab speed: safe.** The modifier is saved on the global variable; loading restores the project state without running its effects again. Vanilla does the same in `regionbonus_*.json`. Several sources add up. Only restarting a finished project would apply it twice.

**5. Harridan:** untouched.

**Effort order for building (smallest first)**
1. Lab speed (data only)
2. Medal stats, tooltips, award store
3. Praetor aura, together with Unbroken (same hooks)
4. In the Zone, On Your Feet, Guardian Angel
5. Snap Out Of It, Clear Mind
6. Droid: key swap in Looks (small code), then templates and pictures (most of the work, other agents)
7. Leap, Run For Your Life (path costs, highest risk)

**Risks to test in game:** path costs against the TU number at the end of the drawn path, the droid's LMG grip, a mine whose victim dies first, and a Caller call that breaks off (cannot be forced by playing).

## Body check and decisions, 2026-12-22 (win over the text above; facts in docs/art-pipeline.md, sheets in art/xo_slice4_check/renders)

- **Praetor:** brute/default/large_powerarmor with our IK repair; own ivory, black and gold textures through Looks. No banner.
- **Droid:** Andron prefab `andron_tier3`, set `andron^2h^default^default`, hand LMGs (never the MARS gun model); white, blue-grey and orange; ArmorID `xo_droid`. Looks must swap the whole key and needs an armour item on him.
- **Gundrone:** cyberdrone_heavy keeps `alien_shield_cyberdrone_heavy` as a weak variant ("no shield" would leave the shell open); twin gun as own prefab in the right palm, set `invisible`; dark brown and red.
- **Research:** `xo_droid_control` merged into `xo_droid_mk1`; AntiMatter needs Rail or Sonic; Escort Doctrine gives the unused Fuel Pod; MK1 and MK3 cap 6,000 points, support projects 3,000. Column `later` in tech_tree.csv holds the changes to shipped rows. Reach by day 360: 98 to 100 %.
- **Before `xo_tree.py gen --slice 4`:** weapon rows, engineering for airframes, Fuel Pod, HEVY rounds, armour insert, two armours, five serums; droids, EMP grenade, surgery and aircraft plasma weapons still have only `planned:` rewards.
- **Gundrone trap:** ship actor and loadout together. A crew entry without a loadout is silently skipped (`CombatantProducer.Produce`); a loadout without an actor throws at mission start (`SetupCombatant`). Until slice 3 Servitors stand in at Terror 1 Mantid (row type `swap`, `until` = 3 in balance/enemies.csv). For slice 4 the Commander Wave rifle row there must replace `drone.gundrone` instead of `servitor.servitor`, or `xo_crews.py write` stops.
- **Firepower, 2026-12-22:** first measure gave the squad +50 % and the late crews +9.5 % (median). Too easy for "both sides hit hard": after the Sonic rifle is corrected, the median rise of Cruiser, Harvester, base and terror 4-5 crews must reach the squad's rise minus at most 10 points, up to the +30 % ceiling, by better guns, never by more heads.
