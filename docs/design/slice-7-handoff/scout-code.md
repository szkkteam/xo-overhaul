# Slice 7 "Air War": code and data facts (scout-code)

Read-only scout pass, 2026-12-22. Source: `reference/decompiled/Assembly-CSharp/` (game 7.29) and `reference/vanilla/`.
Paths below are relative to `reference/decompiled/Assembly-CSharp/` unless marked `vanilla:`.
Tags: **data** = JSON only · **small code** = one postfix/prefix or a constant · **large code** = new system or new class.
[V] = read in code or vanilla data. [?] = inferred, test in game.

## Summary answers (for the slice plan)

1. **Hard limits.** Player squadron max = 3 aircraft (leader + 2): `StrategyConstants.cs:713,1627`, enforced at `Xenonauts.Strategy.Systems/XenonautSquadronSystem.cs:377,455`. Real per-battle cap = the number of `ACSpawnPointBehaviour` objects on the AC map prefab for each side (`StrategyToACMissionStartParameters.cs:132-137`). Members take spawn points with `RandomlyPick`, and no free point gives a null (`:113-117`). Map prefab data is Unity-side and not in `reference/vanilla` [?]. The alien side has no squadron cap in code. Its size is the spawn-table quantity.
2. **AI roles.** Data picks the AI class per aircraft (`AirCombatAIStrategyComponent`, `Xenonauts.Strategy.Components/AirCombatAIStrategyComponent.cs:10`). Seven behaviours exist: Engage, Escape, Passive, Local, Xenonaut, Weapon, LoS-test. Flee and passive are **data**. "Attack fighters first" and "protect the UFO" are **large code**. The only per-type filter is collision flags, which is a **small code / data** [?] option.
3. **UFOs on the world map.** A hunter exists: `AirSuperiorityMission` (`Xenonauts.Strategy.Data.Missions/AirSuperiorityMission.cs`). It scans for player squadrons within `DetectionRange` and `PursuitRadius`. Vanilla has 8 data defs under `vanilla: data/strategy/mission_definitions/air_superiority/` (fighter values: DetectionRange 80, PursuitRadius 500). Dropships are **excluded** (`:155`). Dropship intercepts are auto-resolved as UFO victory (`AirCombatMission.cs:196,211-236`). Missing: a real dropship fight (**large code**) and an allowed-target switch (**small code**).
4. **Missiles and mines.** Anti-missile exists **as data** in vanilla: `vanilla: template/strategy/projectiles/alien_antimissile.json` (ACCollisionFlags `Bullet`, matrix `[Missile, Aircraft]`) and `vanilla: template/strategy/item/aircraft_equipment/ufo_defender_antimissile.json` (`ACTargetModeS` `ValidTargets: [Aircraft, Missile]`). A speed-0 mine is probably **data** [?]. It has no lifetime cull, but there is a self-destruct risk (see §4).
5. **AWACS radar.** Squadron range is the **max** of member `DetectionS` ranges (`Xenonauts.Strategy.Systems/SquadronRadarSystem.cs:58`). Aircraft default is 32 (`StrategyConstants.cs:1143`, `Xenonauts.Strategy.Factories/StrategyAircraftArchetypes.cs:200`). Base radar uses a RadarLevel sum table (`StrategyConstants.cs:1722-1739`, `Xenonauts.Strategy.Systems/RadarSystem.cs:51-64`). An airborne AWACS with `DetectionS` in its profile is **data**. Vanilla has no radar equipment [V].
6. **Station-keeping strafe.** Strategy state is passed through the Mission template (`Xenonauts.Strategy/StrategyToGCMissionStartParameters.cs:256-273`, `Template.CreateMissionCopiedToGroundCombat(...).Add(...)`). Read squadron position and Goal with `GeoscapeNavigationSystem.DistanceToTarget` (`Xenonauts.Strategy.Systems/GeoscapeNavigationSystem.cs:200`). No air-support hook exists on the GC side. Adding one is **large code**. A marker component on the mission is **small code**.
7. **Auto-resolve.** It is not a formula. Two full AC simulations run (`Xenonauts.AirCombat/AirCombatSimulationController.cs:120-123`, PreferredTarget Leader and Escorts). The better outcome wins (`ResultComparer`, `:36-56`). A new aircraft or weapon is handled **automatically** if it has the standard AC components.
8. **Saves.** New aircraft and UFO types are **frozen at campaign start** (the list comes from campaign params, `AirCombatParameters.cs:32`). An old save throws on an unknown aircraft. The fix is the `PostDeSerializationEvent` catch-up (`Artitas.Systems/ArtitasSerializationSystem.cs:199,412`). `docs/code-hooks.md §8` describes it [V code, not run in game].

## 1. One air battle

- **Entry.** `AirCombatController` builds the AC world (`Xenonauts.AirCombat/AirCombatController.cs:39-118`). `StrategyToACMissionStartParameters.StrategyToAC` (`Xenonauts.Strategy/StrategyToACMissionStartParameters.cs:50-127`) creates teams: HUMAN = XENONAUT + LOCAL_FORCES, ALIEN = ALIEN (`:70-76`).
- **Squadrons.** Each player's air force is one squadron (`:87-94`). Parity comes from member count (`:95`).
- **Formation pick.** Map prefab defaults (`DefaultFormation[(player, parity)]`, `:99`) fall back to `RandomStartingFormationStrategy`. A squadron's `AllowedFormations` filter applies (`:97`). `PriorityListStartingFormationStrategy.Apply` returns the first formation in the priority list (`Xenonauts.AirCombat.Spawning/PriorityListStartingFormationStrategy.cs:26-46`). Formation templates are data in `vanilla: template/strategy/aircombat/formations/{odd,even}/*.json`, with 10 shapes each.
- **Spawn.** Each member gets a spawn point that supports its role, leader or escort (`:108-121`, `ACSpawnPointComponent.Member`). In-battle deploy re-runs the same logic (`Xenonauts.AirCombat.Mechanics/ACFormationSystem.cs:44-66`).
- **Squadron leader.** Index 0 of the squadron is the leader (`Xenonauts.Strategy.Data/SquadronProducer.cs:21-51`). It is the one with `SquadronLeaderComponent`.
- **Damage** (`Xenonauts.AirCombat.Abilities/ACDamage.cs:77-121`):
  - weapon damage is a random roll from `ACWeaponDamage` (`:81`);
  - armour takes `min(armour, ArmourDestruction)` first (`:95-98`);
  - penetration minus armour-penetration-reduction is subtracted from armour (`:99-102`);
  - the remainder hits HP (`:109-110`).
  - Shields are handled in `ACShieldSystem`, not traced here [?].
- **Dodge.** Manual maneuvers are `ACManeuverAbility`, with cooldown and duration (`Xenonauts.AirCombat.Abilities/ACManeuverAbility.cs:57-60`). Auto-roll checks each incoming flyable within `speed * 0.8 s` (`Xenonauts.AirCombat.Mechanics/ACAutoEvasiveRollSystem.cs:39-47`, `AirCombatConstants.cs:83`). The target's `AirCombatAutoEvasiveRollStrategy` must accept the flyable's collision flag (`AirCombat.Components/CollisionFlagBasedAutoEvasiveRollStrategy.cs:14,23`). This is **data**: pick `ValidTargets`.
- **Range and arc.** `ACWeaponIsInFireRange` checks `AirCombatWeaponRange`, `MinWeaponRange`, and LoS (`Xenonauts.Strategy.Components/ACAIWeaponBehaviour.cs:220-234`). Arc is `AirCombatWeaponArc` on hardpoint plus weapon (`:122-190`).
- **Targeting.** Weapons pick the smallest angle among in-range hostiles, or else the nearest out-of-range one (`ACAIWeaponBehaviour.cs:122-190`). The AI target only changes after `TargetLock` seconds (default 1, `Xenonauts.Strategy.Components/ACEngageAIBehaviour.cs:17,35-65`). Weapon-level filters are `AirCombatAttackMode` (data, `Xenonauts.Strategy.Components/AirCombatAttackMode.cs:7-30`) plus `CollisionFlagBasedTargetModeStrategy` (`AirCombat.Components/CollisionFlagBasedTargetModeStrategy.cs:14,20-23`).
- **Timing.** Sim tick 0.1 s, sim timeout 20 s (`Xenonauts.AirCombat/AirCombatConstants.cs:15,19`).
- **Engagement.** `Xenonauts.Strategy.Systems/GeoscapeAirTheaterOfWarSystem.cs:84-156`. Combat starts when a hostile airborne squadron is within `THREAT_RANGE` (13, `StrategyConstants.cs:645,1070`) of its goal.

## 2. Enemy AI

- Dispatch: `Xenonauts.AirCombat.AI/ACAISystem.cs:36-95`. Each AI-controlled aircraft gets its `AirCombatAIStrategyComponent` (`Xenonauts.Strategy.Components/AirCombatAIStrategyComponent.cs:10`).
- Behaviours (all subclass `ACAIBaseBehaviour`, `Xenonauts.Strategy.Components/ACAIBaseBehaviour.cs:24`):
  - `ACEngageAIBehaviour`: nearest enemy with leader priority (`:20-24`, `PickEnemyWithPriority` at `ACAIBaseBehaviour.cs:76-97`);
  - `ACEscapeAIBehaviour`: runs for max speed, away from enemies;
  - `ACPassiveAIBehaviour`: ongoing escape direction;
  - `ACXenonautAIBehaviour`, `ACLocalAIBehaviour`, `ACAILoSTestBehaviour`, `ACAIWeaponBehaviour`.
- A new role by **data** can only pick one of these classes. Note: `TargetLock` is a public property, so a data value is possible [?].
- "Attack fighters first": **large code**. There is no type filter. "Protect the big UFO": **large code**. "Flee": **data** (`ACEscapeAIBehaviour`).
- Retreat ability exists (`Xenonauts.AirCombat.Abilities/ACRetreatAbility.cs`), with `RETREAT_DISABLE_WEAPON_SYSTEMS = true` (`AirCombatConstants.cs:79-81`).

## 3. UFO hunting and dropship interception

- `AirSuperiorityMission` (`Xenonauts.Strategy.Data.Missions/AirSuperiorityMission.cs`):
  - patrol and search: `DetectionSystem.Scan` over alien and player squadrons (`:98-109`);
  - pursuit: `EnterPursuitMode` (`:112-126`), re-validated by `PursuitModePathfinder` (`:128-139`);
  - target validity `IsValidTarget` (`:141-169`): hostile, airborne, detected by the UFO's `DetectionRange`, within `PursuitRadius`, **not a dropship** (`:155`).
- Defaults in code: `DetectionRange = 60`, `PursuitRadius = 500` (`AirSuperiorityMissionDefinition.cs:10,13`). Data overrides them (fighter def: 80 / 500).
- Dropship interception (`AirCombatMission.cs:196,211-236`): auto UFO victory, dropships set to 0 HP. The dropship is not fought.
- Verdict: **hunting player fighters = data (already in vanilla)**. **Dropship hunting = small code** (remove the `:155` exclusion) plus **large code** if a real fight is wanted.

## 4. Missiles, mines, projectiles

- Projectile types: `ACAbilityDefinitions` (`Xenonauts.AirCombat.Abilities/ACAbilityDefinition.cs`): Projectile, Maneuver, Afterburner, Retreat, ShieldBubble (`*ACAbilityDefinition.cs`).
- Collision: `ACCollisionSystem.CanCollideWith` = `us.Matrix` contains `them.Flags` (`Xenonauts.AirCombat.Core/ACCollisionSystem.cs:59-61`). Impacts go through `CheckCollision` (`:73-110`). A `CanDamage` projectile hits a `Damageable` target. It self-destructs if it is itself `Damageable` (`:75-76,101-107`).
- Anti-missile = **data** (vanilla precedent above). Mechanics: a weapon with `ACTargetModeS` [Aircraft, Missile] shoots a projectile with flags Bullet and matrix [Missile, Aircraft].
- Mine (speed 0, stays): **data** [?]. Projectiles are removed only when `Dead` (`Xenonauts.AirCombat/ACProjectileSystem.cs:24`) or on actor death/retreat (`Xenonauts.AirCombat.Abilities/ACProjectileAbility.cs:150`). `IsInBounds` is used only for patrol points, not projectiles (`Xenonauts.AirCombat.Mechanics/ACBattlefieldSystem.cs:109`). Risk: a mine that is not `Damageable` is not consumed, so it would deal damage on every overlap tick [?]. Mark it **damageable and self-destructing** to avoid that.

## 5. Radar and AWACS

- Base radar: `RadarSystem.RecalculateDetectionRange` (`Xenonauts.Strategy.Systems/RadarSystem.cs:51-64`). Mode `RadarLevel` (`StrategyConstants.cs:1722`) sums radar levels and maps through `DETECTION_RANGE_RADAR_LEVEL_CONVERSION_TABLE` (`:1723-1739`: 190/235/290). Default radius if no radar is present.
- Squadron: `SquadronRadarSystem.cs:52-58` picks the **max** detection range of its detector members (`orderby ... descending`, `First()`).
- Aircraft: `DetectionS` (`ProximityDetectionStrategy`) on the master. Xenonaut master has it (`vanilla: template/strategy/masters/aircraft/xenonaut.json`, `$t` `DetectionS`). Default 32 (`StrategyAircraftArchetypes.cs:200`). `GEOSCAPE_UNITS_TO_KILOMETRES = 15` (`StrategyConstants.cs:1682`).
- Verdict: **AWACS = data**. A profile with a larger `DetectionS` gives a larger squadron radar. Radar equipment would need a new item **plus** code, because vanilla has no radar equipment. Its effect only applies to the detector squad, not base radar [?].

## 6. Station-keeping strafe

- Mission to GC state: `StrategyToGCMissionStartParameters.Create` (`Xenonauts.GroundCombat/StrategyToGCMissionStartParameters.cs:97-106`) and `CreateMissionToGroundCombatTemplate` (`:256-273`). The Mission template copies `returnLoadProgress` with `.Add(...)` (`:273`), which is the precedent for adding a component.
- Where "fighter above this site" can be read: at `Create`, query the squadron family for airborne friendly squadrons within a radius of the mission position. Use `GeoscapeNavigationSystem.DistanceToTarget` (`:200`) and the squadron Goal. Then add a marker to the Mission template.
- GC side: no air-support or strafe code found (grep for strafe hits only camera strafe). `OrbitalBombardmentSystem` (`Xenonauts.Strategy.Systems/OrbitalBombardmentSystem.cs:74-100`) is the closest precedent, but it works on the strategy map.
- Verdict: marker = **small code**; GC strike ability = **large code**. Vanilla GC abilities are data (`GCAbilityDefinitions`, see `docs/code-hooks.md §3`).

## 7. Auto-resolve

- `AirCombatSimulationController` (`Xenonauts.AirCombat/AirCombatSimulationController.cs:116-125`) runs two `ACSimulator`s (`AirCombat/ACSimulator.cs`): Leader and Escorts. Each simulates the full AC world with AI, weapons, and collisions (`ACSimulator.cs:227-308`).
- Best result: `ResultComparer` (`:36-56`). UFO destroyed beats others, then CombatantModifications.
- A new aircraft or weapon is picked up **automatically** if it has the standard AC components (`CopyAirActorAirCombat`, `StrategyToACMissionStartParameters.cs:231+`).
- `ENABLE_AC_BALANCING` adds `ACBalancingSystem` (`AirCombatController.cs:86-89`). It is a difficulty setting.
- Outcome type: `Xenonauts.Strategy/AirCombatOutcome.cs:9-14` (UfoVictory, UfoEscaped, UfoDestroyed).

## 8. Saves

- New aircraft or UFO types are not in running campaigns. The aircraft list is campaign data copied at start (`Xenonauts.Strategy.Data/...` via `AirCombatParameters.cs:32`). Projects, pages and item lists are frozen the same way (`docs/code-hooks.md §8`).
- An unknown aircraft in an old save throws on delivery. The decompiled game has no catch-up code, so the mod must add it. Hook: `PostDeSerializationEvent` (`Artitas.Systems/ArtitasSerializationSystem.cs:199,412`).
- Verdict: **small code** (catch-up in a mod DLL, existing pattern in `docs/code-hooks.md §8`). Not verified in game.

## Not found / open

- Per-side spawn-point counts on AC maps (Unity prefab data, not in `reference/vanilla`).
- Hardpoint count per aircraft (`AircraftSlots`, data, not counted).
- Shield-bubble vs projectile interaction (not traced).
- Whether a stationary projectile is culled by any timer (none found in `ACProjectileSystem`).
- Whether a data `TargetLock` value deserializes (property with default 1).

## Follow-up A: spawn points on the AC map prefabs (UnityPy, read-only)

Method: `UnityPy.load(<install>/…/generated_prefab_strategy)`, container paths `assets/assets/xenonauts/prefab/strategy/aircombat/maps/*.prefab`, then walk the Transform tree. Spawn behaviours are identified by their FullInspector `_serializedStateKeys` containing `Player`/`SupportedMembers`. Deploy-region objects also match `Player` and were dropped (they have no `SupportedMembers`). Scripts and dumps are in `C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad/ac_map/` (`walk.py`, `spawns.json`, `default_tree.txt`). Nothing was written to the install.

**(1) Prefabs and counts**
- Bundle: `generated_prefab_strategy`. Prefabs: `maps/default.prefab`, `maps/tutorial.prefab`, `maps/ambush.prefab`. Root GameObject name = map name, with `ACMapRootBehaviour`. Spawn points sit under `Spawns/{Alien,Xenonauts}/<Formation Parity>/<member>`.
- Per map, real spawn points (all formations, both parities):
  - default: alien 25, Xenonauts 15 (total 40). Tutorial is identical.
  - ambush: alien 5, Xenonauts 11 (total 16).
- **Usable per battle = one formation only.** Odd formations have 3 points per side, even formations have 2. Each formation has one SquadronLeader point plus escort points.
  - default alien: even 5×2, odd 5×3. Xenonauts: even 3×2 (horizontal_line_frontal, horizontal_line_rear, triangle_front), odd 3×3 (horizontal_line_frontal, loose_v, triangle_front).
  - ambush alien: only horizontal_line (even 2, odd 3). Xenonauts: even horizontal_line 2; odd horizontal_line, loose_v, vertical_line at 3 each.
- Positions (map units): default alien within r≤3.6 of origin. Xenonauts x ±11, z 0..11. Ambush alien at z=13, x ±2. Ambush Xenonauts within r≤2.8.
- Arena: `ACBattlefieldSize` = 30.0 on `template/strategy/masters/aircraft/aircraft.json` (UFO radius, `ACWorldBattlefieldRadius`, `ACBattlefieldSystem.cs:103-105`). The UFO masters inherit it [?].

**(2) Overflow: more aircraft than points**
- Parity: a squadron with an even member count (2, 4, 6) selects Even, and only even formations are offered (`StrategyToACMissionStartParameters.cs:95`, filter `:140`). That gives 2 points per side, so a 4-aircraft squadron cannot fit.
- Allocation (`StrategyToACMissionStartParameters.cs:108-117`): `RandomlyPick()` on the remaining points returns `default` (null) when none are left (`Common.Util/EnumerableExtensions.cs:619-621`). Then `aCSpawnPointAllotment.SpawnPoint` at `:117` throws **NullReferenceException**. It is not silent, and no stacking happens.
- The same pattern in the in-battle deploy: `ACFormationSystem.cs:62-63`.
- Formation selection can also fail. If no formation has the parity, `PriorityListStartingFormationStrategy.cs:45` calls `First()` on the list and throws.

**(3) Raising SQUADRON_MAX_SIZE from 3 to 4 or 6**
- Constant: `StrategyConstants.cs:713,1627` (`static readonly`, so a mod has to patch around it). Gates: `XenonautSquadronSystem.cs:377,455` (add member). **Small code**: postfix the two gates or the constant's consumers.
- UI, **small/medium code**: `AirInterceptedElement.cs:79,125` loops over SQUADRON_MAX_SIZE for member rows. It writes `memberInfoContainers[i]` (`:41,77`). That list is filled in the prefab, so a size of 4 or 6 needs more containers in the prefab (**Unity, medium**) [?]. Pool warm-up uses the same constant. Hangar and squad screens were not traced [?].
- Formations and spawns, **large (Unity)**: even formations hold only 2 points, so 4 needs new 4-point even formations, and 6 needs 6-point ones. The points live in the three map prefabs, not in data. `formations/*.json` are data, but the spawn points they refer to are not. Each map needs a new prefab bundle. Ambush has only one alien formation per parity, so it needs the most work.
- Auto-resolve: `ACSimulator.cs` also references `StrategyToACMissionStartParameters`, so the same limit applies to simulation [?]. The Leader/Escorts simulators (`AirCombatSimulationController.cs:120-123`) have no separate cap.
- Balancing: `SQUADRON_DEFAULT_BALANCING_SIZE = 2` (`StrategyConstants.cs:715,1628`), used by `ACBalancingSystem.cs:63-65`. Raising the max does not change it.
- Verdict: **3 → 4 is large** (new Unity map and formation work, plus the UI prefab). **3 → 6 is large** as well. Only the gate change is small.
