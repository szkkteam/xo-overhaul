# XO Overhaul — engineering notes

Everything here comes from reading the decompiled 7.29 code. **Nothing is verified in game yet.**

## Structure

- `src/Overhaul.cs` holds the only `IContentPackLifecycle`; the loader needs exactly one. It starts the modules in `Factories`. A module that throws at start is logged, unpatched and skipped.
- What failed at start is told to the player once per session on the plain geoscape (`FailureNotice.cs`); without a failure its system is not even registered.
- One Harmony id per module (`<pack id>#<module>`), so one module can be removed alone.
- No `[HarmonyPatch]` attributes: the loader runs `PatchAll` before `Create`, outside our error handling.
- `Blocker` is checked again at every world creation, because mods can be switched in the main menu.
- Messages use the Error level on purpose. The release build hides everything below it. Prefix `[xo]`.
- Build: `dotnet restore --source https://api.nuget.org/v3/index.json`, then `dotnet build -c Release --no-restore` in `src/`. Output goes to `assembly/common/`.

## Hooks

| Module | Target | Kind |
|---|---|---|
| inventory | `InventorySystem.CanAddTargetToSlotStepTest`, `StrategyInventorySystem.OnSlotChanged`, `ArmoryInventorySlotWithBoardController.OnCreate`, `GCInventorySlotWithBoardController.OnCreate` | postfix |
| catchup | `CatchUpSystem`: `PostDeSerializationEvent` (priority `int.MaxValue - 1`), `GameStartReport` (priority `int.MinValue`), `LoadScreenRevealedReport` | ECS system |
| catchup | `StrategyInventoryEntityExtensions.DeltaItem` | postfix |
| catchup | `QuietPagesSystem`: `PostDeSerializationEvent` (priority `int.MinValue`), `LoadScreenRevealedReport` (priority `int.MaxValue`) | ECS system |
| spawnorder | `GroundCombatInitialization.SpawnActorsForPlayer` | prefix + postfix |
| bigsquads | `WreckageSiteMission.CreateStrikeTeam` | prefix + postfix |
| bigsquads | `AirCombatMission.SimulateUFOInterceptsDropship` | postfix |
| bigsquads | `XenonautAircraftSystem.OnXenonautAircraftCrashed` | transpiler |
| bigsquads | `StrikeTeamSystem.UnAssignActorFromStrikeTeam`, `StrikeTeamSystem.AssignActorToStrikeTeamSlot` | prefix |
| bigsquads | `XenonautSquadronSystem.RemoveRecoverableParticipantsFromSquadron` | prefix |
| bigsquads | `GroundCombatInitialization.SpawnActorsForPlayer` | prefix |
| bigsquads | `GroundCombatMission.EVACPhase` | prefix |
| bigsquads | `StaticLocalization.TranslateAsTerm` | postfix |
| squadsize | `StrikeTeamSystem.CanAssignActorToStrikeTeamSlot`, `.GetEmptyStrikeTeamSlot`, `.GetEmptyStrikeTeamSlots` | postfix |
| squadsize | `StrikeTeamSystem.AssignStartingSoldiersToStartingDropship`, `AlienGroundMission.CustomStrikeTeam.TryClearTargetGeoBaseAndUnAssignActors` (back from a base defence: old seats, no limit) | prefix + finalizer |
| opening | `GCAISystem.GetUnits` (before the turn order of tactics, and without it) | postfix |
| options | `StrategyToGCMissionStartParameters.Create` (mutations just switched on start before the soldiers are copied) | prefix |
| squadsize | `StrikeTeamSystem.AssignActorToStrikeTeamSlot` | prefix (may skip, only while a new campaign seats its first soldiers) |
| tucost | `InventorySystem.RemoveFromSlot`, `InventoryMovementTrackingComponent.CalculateCostOfMove` | postfix |
| tucost | `ReloadWeaponActParameters.FullCost` (getter), `.GetFullerAmmoFromBelt`, `.GetAmmoFromBelt`, `GCWeaponSystem.CanReload` | postfix |
| tucost | `ReloadWeaponAct.OnStarted` | prefix + finalizer |
| tucost | `StrategyToGCMissionStartParameters.CreateCombatantBasedOnStrategyCombatantData` (Quick Pin) | postfix |
| enemies | `KamikazeSystem`: `PhaseStepReport<TurnEnd, Main>` (priority `int.MaxValue - 1`) | ECS system |
| bruteik | `HumanIkControl.OnEnable` | prefix |
| catchup | `StrategyInventoryEntityExtensions.DeltaItem` | postfix |
| catchup | `CatchUpSystem`: `LoadScreenRevealedReport` (late grants) | ECS system |
| looks | `ActorPrototypeKey.ResolveKeyToAsset` (only with `mesh` entries), `PrototypeGameObjectSystem.ReturnGameObjectToPool` | prefix |
| looks | `GCInventorySystem.CreateBodyItemFromStatus` (only with `corpse` entries) | postfix |
| looks | `SwitchItemAct.InstantiateWeaponGameObject`, `ItemContainerDataBehaviour.Setup` (only with `gun` entries) | postfix |
| looks | `SwitchItemAct.EquipItemSet` (only with textures in `material` or `body`) | postfix |
| looks | `LooksSystem`: family on `CombatantsGroup` + `GameObjectComponent`, `DeltaTimeEvent` | ECS system |
| caller | `GroundCombatInitialization.SpawnActorsForPlayer` | prefix (first) + postfix (last) |
| caller | `GroundCombatOutcome.CalcGCStats` | postfix |
| caller | `CallerSystem`: `PhaseStepReport<TurnBegin, Begin>`, `<TurnBegin, End>` and `<RoundBegin, End>`; calls the private `ReinforcementsSystem.SpawnCombatant` | ECS system |
| mines | `ProximityGrenadeAbility.PrimeGrenade` | prefix + postfix |
| mines | `MovementEnvironmentEffectTrigger.Targets` | postfix |
| mines | `DamageEnvironmentEffect.Apply` | prefix + finalizer |
| traumakit | `DamageSystem.AdjustHpStunAndBleed` | prefix |
| traumakit | `MedikitCrosshairBehaviour.Setup` | postfix |
| mutations | `SoldierInfoPanelController.SetStat` (last, after medals), `StrategyToGCMissionStartParameters.CreateCombatantBasedOnStrategyCombatantData` | postfix |
| mutations | `MutationSystem`: `DeltaTimeEvent`; `PortraitClick` on the portrait of the soldier screen | ECS system, UI component |
| praetor | `MoraleSystem.MoraleCheckSystem.PerformMoraleCheckOnUnit`, `SuppressionSystem.JoinLeaveSuppressedState` | prefix (may skip) |
| praetor | `PraetorSystem`: `PostCombatantDeathReport`, `PostCombatantStunReport` | ECS system |
| psion | `MindControlAbility.EndOfTurnMindControlCountdown`, `.StartMindControl` | prefix (may skip) |
| psion | `GCToStrategyMissionReturnParameters.HandleAutoExtract`, `SimpleCombatMissionGCObjective.PerformTeleportsAndExplosions` | prefix |
| psion | `SuppressionSystem.JoinLeaveSuppressedState`, `Common.RPG.Ability.CanCast` | postfix |
| psion | `PsionSystem`: `<TurnBegin, End>` | ECS system |
| andronx | `BaseConflict.CalculateAttributeBasedAccuracyModifier(float, bool)` | postfix |
| andronx | `AndronxSystem`: `CombatantLifecycleEvent`, `<TurnBegin, End>`, `<TurnEnd, End>` | ECS system |
| mutations | `RegenerationSystem` (missions): `<TurnBegin, End>`, `<TurnEnd, Begin>` | ECS system |
| medals | `Modifiers` getter of the 8 medal classes, `MedalSystem.GetMedalModifiers`, `GroundCombatMission.ProcessCombatantLevelUps`, `DamageSystem.AdjustHpStunAndBleed`, `MindControlAbility.StartMindControl`, `PsionicConflict.ComputeChanceToHit`, `SoldierInfoPanelController.SetStat` (before mutations) | postfix |
| medals | `MoraleSystem.CalculateMoraleDelta` (after its one `NormalizedValue`), the roll lambda in `MesmerizeAbility.Create` (its one `Entity.Bravery`) | transpiler; not exactly one match = module off |
| medals | `BaseConflict.CalculateAttributeBasedAccuracyModifier(float, bool)`, `.CalculateAttributeBasedDefenceModifier(float, bool)`, `FirearmConflict.SuppressionDamageBasedOnFlyby`, `MoraleSystem.CalculateMoraleDelta` | postfix |
| medals | `SingleTargetDamage.Apply` (after its third `CalculatePostResistanceDamage` and after its one `HasHitPoints`) | transpiler; other counts = module off |
| medals | `BleedingSystem.ApplyBleedingWounds` | prefix (may skip) |
| medals | `AbilityChoiceSystem` (geoscape): `DeltaTimeEvent`, `LoadScreenRevealedReport`, hourly `ClockStepReport` | ECS system |
| medals | `MedalSystem.OnActorEarnedMedals` | prefix + finalizer |
| medals | `GroundCombatMission.CeremonyPhase` | prefix + postfix |
| medals | `PerformMoraleCheckOnUnit`, `JoinLeaveSuppressedState` | prefix (may skip) |
| medals | `PathingSystem.AddressContext`, `.PositionContext`, `Cost` getter of `MovementAction`, `FlyingAction`, `VaultAction`, `ClimbAction` | postfix |
| medals | `FirearmConflict.CalculateRecoilModifierForBurst`, `.WeaponSuppressionDamage`, `OverwatchSystem.GetInitiative`, `GallantryCitation.Apply` | postfix |
| medals | `MedalAbilitySystem`: `<GameBegin, End>`, `<TurnBegin, Begin>`, `<TurnBegin, End>`, `CombatantLifecycleEvent` (priority 1000, before the game's `AbilitySystem`), death, stun, `ProjectileShotEvent`, `MeleeFinishedEvent` | ECS system |
| facing | `SingleTargetDamage.HandleInterveningArmourDamage` | prefix (changes `direct` and `stun`) |
| scale | none, a flag that `LooksSystem` reads | - |
| machines | see "Big machines"; every part has its own Harmony id | mostly prefix/postfix |
| wings | `StrategyToACMissionStartParameters` (`CreateFormationsAndSpawnPointsForPlayer`, `StrategyToAC`), `AirCombatElement` (`OnInputEvents`, `OnEnter`), five windows (`OnEnter`, `OnCreate`), `XenonautAircraftController` (`RefreshDisplay`), `XenonautSquadronSystem` (`CanAddToSquadronSlow`, `CanAddAircraftToSquadronFast`) | prefix/postfix, 4 transpilers that swap one constant |
| ownplanes | `ACSelectionSystem.SetupAircraft` | postfix |
| strikewarn | `DamageEnvironmentEffect.Apply` (own Harmony id `.gate`; answers only for `xo_shell_*`, mines only for its own grenades) | prefix (may skip) |
| strikewarn | `ExplosionDamage.SpawnExplosionEffects`, `DeleteEnvironmentEffect.Apply`, `ThrowingConflict.CanCast`, `ThrowingAbility.CalculateAndQueueThrow`, `GCUsablesItemFragment.EnableExtraOperations`, `.UpdateOperationsStates`, `GCOperationButtonController.DoLeftButtonAction`, `.OnButtonPointerEnter`, `.OnButtonPointerExit` | see "Strikes" |
| strikewarn | `StrikeSystem`: `DeltaTimeEvent` | ECS system |
| airsupport | `StrategyToGCMissionStartParameters.Create`; `AirSupportSystem`: `<GameBegin, End>` | hook, ECS system |
| rally | `Setup` of `PanicAct`, `FleeAct`, `BerserkAct`; `GCUsablesItemFragment.Enable`, `.Disable` (as machines does, each with its own button list); `RallySystem`: `<TurnBegin, Begin>`, `DeltaTimeEvent` | hook, ECS system |
| fastturns | `FastTurnsSystem`: `DeltaTimeEvent`, `TrackingHiddenActionEvent`, `CombatantDeathReport`, `OverwatchReactionsStartReport`, `OverwatchReactionsEndedReport`, `<TurnControl, Begin>`, `<TurnControl, End>`, `MissionEndReport`; Unity's `Application.logMessageReceived` | ECS system, no patch |
| tactics | `DecisionLayer.CalculateValues`, `CombatantAttackAIBehavior.ExecuteAttack`, `.IsGoodTimeToInterruptMove`, `.PerformMoveToBestTile`, `GCAISystem.SetupCharacterAndMarkAsActive`, `UpdateValues` of every AI layer, `PathingSystem.Reachable`, `MovementAct.ConstructPath` | prefix + postfix, all only read |
| tactics | `TacticsSystem`: `AITurnStartEvent`, `AICharacterStartedTurnEvent`, `AICharacterEndedTurnEvent`, `AITurnEndEvent`, `DeltaTimeEvent` | ECS system |
| tactics | `DecisionLayer.CalculateValues`, `StandardCombatantAIBehaviour.IsGoodTimeToPatrol` (`Steer`) | postfix: points on tiles; no patrol |
| tactics | `CombatantAttackAIBehavior.PerformMoveToBestTile` (`Steer.Hold`, last prefix), `.IsGoodTimeToInterruptMove` (`Steer.Stepped`) | prefix that may skip the pick; postfix that may stop a walk: both only for a shot that kills |
| aispeed | `VisibilityLayer.UpdateVisibility`, `GroupDistanceLayer.CalculateUnitDistance`, `UnitDistanceLayer.UpdateUnitDistanceValues` | prefix (may skip) + postfix (comparison, harness only) |
| aispeed | `HazardPathLayer`, the `goal` lambda of its search | transpiler: `List.FindIndex` becomes a dictionary lookup |
| slotguard | `InventorySlotSelector.Apply` | prefix: a slot the wearer lacks is "nothing" (the caller then skips the effect) instead of an exception, which closes the game |
| (harness) | `src/AirTest`: `air.*`, measurements of a fight (`FightWatch`). `TestHooks.cs`: commands `xo_hit`, `xo_size`, `xo_swap`, checks `xo_lost?`, `xo_than?`, `xo_size?`, `xo_heldsize?`, `xo_painted?`, `xo_newheld?`; for the machines `xo_beside`, `xo_press`, `xo_button?`, `xo_seats?`, `xo_machine?`, `xo_tiles?`; only when xo_autotest is loaded | - |

No `Entity` method is patched, so the `GlobalEntity` override problem does not apply.

## Module switches (`assembly/common/modules.json`)

- Read once, at game start. Missing file or entry = on, only `fastturns`, `tactics` and `aispeed` are off unless the file says `true` (`Overhaul.OptIn`). File unreadable = everything else on and one log line. An unknown name is reported.
- Off = `Start` is never called: no patches, no systems. Only `IFallback` runs (bruteik, looks, mines, traumakit), which changes a value in a loaded template and patches nothing.
- The start line lists every module as `on`, `off (modules.json)`, `off` (blocked) or `FAILED`.
- A new module: one line in `Overhaul.Factories`, one in `modules.json`, one here. `MustRun` = the reason it cannot be switched off.

| Module | Off in a running campaign | Needs |
|---|---|---|
| inventory | save is safe. No vest and pouch limits, the full grid is open. The backpack row is hidden, so its contents cannot be reached (they stay in the save). Back on: items on closed cells go to the stores when the armour changes | - |
| **catchup** | **refused.** A campaign started with an older version throws when a new item or aircraft is delivered | - |
| spawnorder | safe. On crowded maps the commander may be missing again | - |
| **bigsquads** | **refused.** With more than 16 soldiers, some are lost at the wreck or on landing, and the result screen can throw | - |
| squadsize | safe. Every seat may be taken again. Nothing is saved | - |
| tucost | safe. Vanilla prices; the three abilities of `KitAbilities` stop and are not offered | inventory (without masks all prices are vanilla), medals (for the abilities) |
| enemies | safe. Drones only shoot | - |
| bruteik | safe. The Chieftain wears `large_heavy` | - |
| looks | safe. Our looks fall back to the vanilla body | - |
| caller | safe. Full crews from the start, the Caller is an ordinary Psyon. **Off in the middle of a mission:** units still held back never come and are missing from the alien total | `caller.json` |
| mines | safe. Proximity grenades are normal grenades: they explode on landing and are used up (`Fallback`). Mines already on the ground (module switched off in the middle of a mission) go off for anybody who moves near them and are in the stores again after the mission | - |
| traumakit | safe. The kit heals fully, but costs 50 TU (medikits: 25 and 12) | - |
| mutations | save is safe. Points already given stay (stats, health, Defence, resistance), vision and regeneration stop, serums stay in the stores and cannot be injected. The workshop still offers them. Back on: everything works again | `mutations.json` |
| praetor | safe. He is just a heavy Brute, his crew panics and is pinned like any other | `praetor.json` |
| medals | save is safe. Points already given stay, abilities stop, medals earned from then on give vanilla's +1 and show vanilla's text, our awards are neither given nor shown. Back on: everything works again | `medals.json` |
| psion | safe. Vanilla's countdown goes on, also for a soldier who is held at that moment. The Psion Master is a strong Psyon | `psion.json` |
| andronx | safe. He is a tough Andron. Marks on machines in a saved mission are ignored | `andronx.json` |
| facing | safe. Machines have full armour all round, as in vanilla. Nothing is saved | `facing.json` |
| scale | safe. Machines of the `material` and `body` lists have vanilla size | looks |
| machines | safe. Riders of a saved mission get out, Mastiff and URSA stand on one tile, look like a M.A.R.S. and an Andron, and carry nobody (`IWorldFallback`) | `machines.json`; without looks they are found by rank |
| **wings** | **refused.** Our data sends alien wings of four and five; a fight with more than three on one side throws in vanilla | - |
| bigwings | safe. Our squadrons take three aircraft again. One of five in the air or in a save keeps flying, fights and is shown in full, nobody can join it. Alien wings stay as large as the data says | wings |
| ownplanes | safe. New aircraft fly with the drawing of their vanilla parent, in the fight only | `planes.json` |
| **strikewarn** | **refused.** Without it no strike is announced, so no shell goes off | `strikes.json` |
| airsupport | safe. No marker from a fighter on patrol; a strafing marker still in somebody's belt has no effect | strikewarn, project `xo_fs_airstrike` |
| rally | safe. The whistle has no button | item `xo_rally` |
| locals | safe. Terror sites have vanilla's local soldiers, 0-2 of them | project `xo_liaison` |
| fastturns | safe, on by default. Hidden alien moves play at normal speed. Nothing is saved | - |
| tactics | safe, on by default. The aliens act each on their own, as in vanilla. Nothing is saved, nothing is written on a unit | - |
| aispeed | safe, on by default. Same decisions, longer thinking | - |
| squadmove | safe. One soldier at a time, as in vanilla. Nothing is saved; a changed key stays in the key settings until they are saved without the mod | - |
| **slotguard** | **refused.** Armour with vanilla's add effect on a machine without a second weapon slot closes the game | - |

`wings` must stand before `bigwings` and `strikewarn` before `airsupport` in `Factories`. No other module calls another one at start, so any combination can be loaded.

## Machines without a second weapon slot (code 1.14.1) [V code, log of the crash; the cure is not seen in game]

- Hunter, Siege, Spiritwolf, Timberwolf, URSA and the four droids have a loadout with only `slot_armor` and `slot_primary`. `ST masters/items/armour/xenonaut.json` unlocks the wearer's Secondary slot whenever armour goes on; with no such slot that threw, and `ItemRequestSystem.ProcessItemRequests` answers every exception with `ExitGame`.
- Ways there: any change of armour in the armoury (drag or list), also back to the standard armour. A loadout or the building of a machine applies no add effects, except when it finds the armour slot empty and fills in the default armour. The workshop only delivers plates to the stores.
- Cure in the data: the 15 armours of these machines have an empty `InventorySlotAddEffects`. `tools/xo_machines.py` (`Build.run`, the strategy armour) writes it for every machine whose `delivered_with` has no second weapon. If it ever goes missing, `x2.py validate` warns and `slotguard` still holds.
- Cure in the code: module `slotguard`. Test: `s6m_all_plates`; `xo_noslot? <name>` applies vanilla's own effect to such a machine.

## Looks (`src/Looks`, `looks.json`)

- **`material` (vanilla body, other textures):** the armour keeps its vanilla ArmorID, so prefab, corpse picture, portrait and allowed attachments all stay vanilla. The look is found by the **template path** of the worn armour (`template` in `looks.json`). Goes by the *name* of the vanilla material: it is copied and only the listed textures are exchanged. All textures of one material must load, else the vanilla look stays. If none of the listed materials is on the body, the log lists those that are.
- **`mesh` (a body of our own, none yet):** the armour has an ArmorID of ours. The key for its prefab is `species/group/ArmorID[_modules]^biome^gender`; the prefix exchanges only the ArmorID for the vanilla one (`base`), so modules, biome and gender still work.
- **`body` (a whole vanilla body of another species; the combat droid):** the armour has an ArmorID of ours. The whole key `mechanical/xenonaut/xo_droid[_modules]` becomes `andron/default/andron_tier3`, module suffixes are dropped, the parts after `^` stay. Everything else about the unit stays species `mechanical`. `textures` as for `material`; missing ones only cost the paint. Module off: ArmorID `mars_steel`, so he is a MARS hull. `mars` has one animation set for all weapons, so the hand LMG works there too [V files].
- **`corpse` (picture of the dead or stunned body):** for a unit that shares its ArmorID with a vanilla one. After the game has chosen its picture, ours is searched with the same key, the ArmorID part replaced by `corpse`. Missing picture, body in pieces or module off: vanilla's stays. The picture is saved with the body item. A new enemy needs only an entry (without `textures` if the body stays vanilla) and the files.
- **`gun` (a gun on a vanilla prefab, other textures):** found by the template path of the gun, exactly that one; children of the template are not included. Same rules and same code as `material`. The game makes a new object for every gun taken in hand (mission start, swap, pick up, reinforcement, load) and for every gun on the ground, only in the two hooked methods, and destroys it afterwards. We paint that object, so the prefab, other guns on the same prefab and our own bundle guns stay as they are, and the look follows the gun, not the soldier. Guns on the back are not shown by the game. The loadout screen uses pictures only. After a mistake the gun is not tried again in that mission.
- **`scale`, `scaleHeld` (all three body lists):** the whole actor grows, with collider, and stays on its tile. Hit chance, selection frame and paths do not change. What hangs on a palm (gun, turret, the shell of a drone) keeps its vanilla size; `"scaleHeld": true` lets it grow too: for tanks and the Goliath. An entry may have nothing but `scale`. The game writes the size of the root on every step, `LookView.LateUpdate` puts ours back. `modules.json` `scale` switches it off for `material` and `body`; a `mesh` of our own always keeps its scale, it is made for it.
- The finished actor is dressed by `LooksSystem`.
- **Turrets, shells and guns coloured by the body's look keep their paint after a swap [V code, not seen in game]:** the game destroys both held objects and makes new ones on every swap, pick up, inventory move, reinforcement and load, always in `SwitchItemAct.EquipItemSet`; our postfix paints them in the same frame. Strategy screens never build a 3D body or gun, a turret chosen in the loadout is painted when the mission starts. A turret on the ground is vanilla (only `gun` entries are painted there). A new turret material must be in the `textures` of every tank.
- **Lance:** `_SpecGlossMap` works like every other texture property. The vanilla material must already use a map there (as `alien_plasma_sniper` does), otherwise its shader variant ignores ours.
- **Why not in `ProduceGameObjectAndHandlePooling`** (as the spec says): a new actor gets its GameObject before its armour. The system waits for the armour, normally one frame, at most 600. A family also needs one patch less.
- **Binding a mesh:** all bones must exist on the live skeleton (by name), else nothing is changed. Vanilla skinned meshes get `forceRenderingOff`. Ours join `VisibilityBehaviour.activeRenderers` (fog of war) and the outline and highlight filters are refreshed. Only skinned meshes are hidden, so plates and hair on a base with such parts would still show.
- Several modules can put other materials on the body: `tactical` has `xenonaut_tactical`, `tactical_extra_armour` has `xenonaut_combat` and `xenonaut_backpack`. Faces are separate materials.
- **Any problem:** vanilla look, one `[xo] looks:` line per armour and reason.
- **Tactical save [V code, not seen in game]:** `GameObjectComponent.value` is not saved, the base prefab and the armour are. After a load `GCGameObjectControllerSystem.ReLinkEntitiesToGameObjects` creates the GameObject again and adds the component, which our family reports. The armour is already there. Corpses too: every armour is `Integrated`, so it is never dropped.
- **Pooling [V code]:** combatants are never pooled (`GCParameters.GeneratePrototype` leaves `pool` false, the GameObject is destroyed). The prefix on `ReturnGameObjectToPool` takes a look off anyway.
- **`mesh` only: without the patches an actor with our ArmorID is the pink placeholder.** So `Fallback` writes the base ArmorID into the template named in `looks.json`. If the DLL does not load at all, nothing does.
- **`SkinBinder.cs`** uses only UnityEngine and System. In `unity/X2ModKit` it must not be in an Editor folder, because `LookView` is a component. `LateUpdate` does not run outside play mode: call `Hold()`.
- **`mesh` only: a new ArmorID is used in many places.** The content needs `armor_identifiers.patch`, the `armor` keys of the portrait layers, corpse pictures `<species>^<group>^<ArmorID>^{dead,stunned}^default^default.png`, and patches for attachments that list allowed ArmorIDs. Kit layouts and footsteps are fine.
- A loose PNG becomes an uncompressed readable RGBA32 texture (4096 px: about 85 MB on the graphics card and the same in memory). Use 2048 px, or put it into the bundle.

## Big machines (`src/Machines`, `machines.json`) [driving, guns, riders, saving seen in game in the test mod; buttons, hulls, several at once not]

- **Why each part does what it does:** `docs/design/big-machines.md`. Bundle `xo_machines_assets`: `art/xo_big_machines/unity/build.sh`.
- **Big = a combatant whose `FootprintProfile` has 25 slots.** It comes from the ground combat actor of the ranks `xo_tank_big` and `xo_mech_big`, and the game saves it.
- **Hull** (`hulls`): found by the ArmorID of the worn armour, else by rank (module looks off: the armour has a vanilla ArmorID). Gives model and seats. A new big hull: rank with that footprint, entry in `hulls`, entry in `models`, body in `looks.json`.
- **Body under the model** (`looks.json`): Mastiff `mars_steel`; URSA `andron_tier2_large`, as the Timberwolf, because the mech guns need hands and the Andron's clips. It is hidden, but does the aiming and dying.
- **Gun and barrel:** second slot, or a first gun that knows only bursts = `mg` (rotary), else `main`.

| Part | Does | Hooks |
|---|---|---|
| size | nine tiles, room to drive, claims, crushing | `BoardSystem.CreateAndAttachFootprint`, `PathingSystem.PathPosition`, `PathAddress`, `Reachable`, `PositionContext`, `AddressContext`, `MeleeConflict.ComputeTargetIsWithinRange`, `MoveAnimationAct.TryRequestNewResources` |
| arrival | a place at the start, one machine after the other | `ActionSystem.DeployActor` |
| sight | his nine tiles always seen, of the 16 around them those with an open line; the game itself lights only the cone and one tile | 3 hooks in `SightSystem` |
| riders | soldiers inside; at mission end they count as being on the middle of their machine, never beside it | 12 hooks (the 12th: `CaptureResourcesPlayerGCObjective.TransferCollectedItems...`, prefix), list in the notes of the test mod |
| hud | the buttons | `GCUsablesItemFragment.Enable`, `Disable` |
| turret | no turn of the hull before a shot | `TurnAct.NeedsToTurnToFace`, `IsFreeTurn`, `ResolveConflictAct.TryActivate` |
| puppet | the model | `WeaponDataBehaviour.LateUpdate`, `FirearmAbility.FireProjectile`, `SwitchItemAct.EquipItemSet`, `TurnAct.OnActivated`, `MoveAnimationAct.UpdateActive`, `TrySuspend`, `TryInterrupt` |

- **Data raids** take the data only from whoever ended a walk in the extraction zone. So the riders are asked before their machine, and getting in or out with data aboard reports a walk (`RidersModule.Deliver`) [V code, not seen in game].
- **A part that throws switches itself off.** size, riders or hud gone: everybody gets out. size gone: the machine stands on one tile from then on (the next mission too: a part that has failed stays off until the game is started again). puppet gone: the vanilla body shows.
- **Light on the body (1.17.2)** [V code, not seen in game]: the game darkens by map cell in three dimensions, so a body higher than one floor needs its cells above lit too. `SightModule.Above` marks two floors over the 5x5 tiles as seen where there is open air (no floor, no roof) and a free line at that height. Only the picture; nobody can stand there. Under a roof the upper body stays dark. One-tile units need nothing: the game always sees straight up from its own tile (`LineOfSight.FindPlaneAngle` is 0 there), so tall mechs are lit by themselves and the Goliath by whoever sees him.
- **Arrival (1.17.2):** squares from which he cannot drive 40 others are remembered per yard, so a map of many small yards costs one search per yard instead of one per square. The log says how long the search took.
- **Arrival (1.17.18)** [V code, offline on 21 saved maps, not seen in game]: only when there is no room at the start; "the way is free" is untouched. First a place on the squad's side (`OnTheSquadsSide`): walkable from the squad's place, through closed doors too, without coming within 3 tiles of an enemy. The fewest steps from the squad win (1.17.19): the riders walk to him, and a place behind a wall is not near. Only among places at most 2 steps farther than the nearest one counts, in this order: deployment area, no door or doorway at his sides, unseen, steps to the nearest enemy (more than 8 are all the same). (1.17.18 put those first and sent him 12 tiles away behind a wall on an ordinary terror map.) Nothing on that side: the fewest steps all the same (4 steps more for a place within 3 tiles of an enemy, 2 at a door, 6 with only 20 to 39 squares to drive to), and only if he cannot be reached on foot at all the old rule. An exception there falls back to the old rule too.
  - *Why the Mastiff stood in the door of the station bridge:* `Fits` never takes a wall or a closed door between his tiles, but beside him it did. And closed doors counted as walls for "can he drive 40 squares", so the squad's hall (12 squares, its door shut) was a trap and the enemy's side of the door won. Now doors count as passable for that question, because a soldier can open them. He cannot open one himself.
  - *Why 1.17.18 still failed live* (`_xo_slice10z`, `player_xo_bridge2.log`): the enemies start in other places each time, and this time a Heavy Servitor stood at 30,41, in front of the only big door. Units counted as walls for the room to drive, so of 14 places reached in the hall none had 40 squares, the hall was a trap again and the old rule put him behind the door. The saved map had nobody in the hall. Now enemies count like shut doors: a fight to win, no trap. If the squad's side gives nothing, the log line says how many places were left at each step.
  - *Check:* `python -B src/Machines/Tests/run.py` (30 s, no game; `XO_DLL` for another build). It fails for a wall between his tiles, and on the bridge for a door, an enemy who sees him or more than 12 tiles. 1.17.17 fails. Since 1.17.19 with three more situations on the bridge (`SITUATIONS`): as live, an enemy at the squad's door, six in the hall; 1.17.18 fails there. It sets down three machines one after the other from each start. `--against <old DLL>` prints both builds side by side with the steps on foot and fails if anybody stands more than 3 steps farther than before without a reason.

## Air war (`src/BigWings`, `src/OwnPlanes`, `planes.json`) [seen in game]

- **Up to five on a side:** the missing places of a formation are computed when a fight starts (`Points`), only as many as the squadron needs. Keys 4 to 9 and a second column of cards above three (`Hud`). Launch, squadron and interception windows get copies of their empty places (`Windows`).
- **Weapon rows (code 1.12.4):** the fight's card has room for two rows of weapons (113 high, one row 55); ours carry up to four (H4 frames, Contrail, Merlin). `Hud.Arrange` counts the rows and lets a card grow by what is missing, side by side both to the taller one. Four rows in all three lines fit at 0.72 (1000 of 1060; the screen is always 1080 high, so 1600x900 and 1920x1080 look the same). Up to three planes with at most two rows each stay vanilla; else the column is scaled only as far as it must be (three planes with four rows: 0.76). Test: `air.hud?` wants every weapon in its card and under a click.
- **Hangar without weapon slots (code 1.12.4):** the game empties the weapon box but keeps its frame and title, no vanilla plane has none. Postfix on `XenonautAircraftController.RefreshDisplay` hides it (AWACS). Test: `air.doll?`.
- **`SQUADRON_MAX_SIZE` is always 5.** The windows loop to it; the two gates that let an aircraft join read `WingsModule.Max()` instead (3 or 5, the switch). It is a `static readonly` number that Mono copies into compiled code, so it is raised at world creation, before a window runs.
- **`planes.json`:** key = file name of the plane's battle icon (`ACUIPortrait`), never a vanilla name, or every vanilla plane of that kind changes too. `sprite` nose up, `width` in world units, `collider` factors, `hardpoints` [right, ahead] in the order of the profile's hardpoint slots (more than the prefab's six are created).
- No entry, no picture file in our pack, or module off = the plane flies as its vanilla parent. A missing picture is named in the start line.
- Pictures are asked for with the geoscape (`IAssets`), because a fight loads nothing itself.
- Board with the rules for data and pictures: `docs/design/slice-7-handoff/code.md`.

## Strikes (`src/Strikes`, `strikes.json`) [V code, nothing seen in game]

- `item/weapon/<id>` (thrown) -> `xo_mark_<key>` (Countdown 1) -> `xo_shell_<key>`, `_2`... (Countdown `delay`) -> blast. The beacon throws `xo_shell_lance` directly. Key = last part of the item id; `alien_beacon` = `lance`. Everything is recognised by file name (`Strike.cs`).
- The data lays marks and shells, the code lays every zone `xo_zone_<key>`. No template names the zones, so `StrikeWarnModule` asks for them as `IAssets`. One entity per floor.
- **No warning, no strike:** a shell goes off only with the note `xo.warned`, which it gets when every tile it can hit lies in a zone. A new strike needs a row in `balance/strikes.csv`, or its shells never go off.
- `python mods/_xo_next/src/Tools/strikes_json.py` after every change in `balance/strikes.csv` or column `strike` of `balance/air_aircraft.csv`; `--check` tells whether it is out of date.
- **The playable map (`ZoneHooks.OnMap`, code 1.12.4):** the black border is three rows of real tiles (`shroud_outerborder_*`: two under the striped floor, one under pure black). They keep the ground's `Walkable` and are told apart only by `Playable.False`. Zones, lines, the lance and `Check` ask `OnMap`; shells the game scatters there are removed in silence, a mark there is refused and given back. Ask it for everything that is put on tiles beside a target.
- **No sky, no strike (`Sky` in `Strike.cs`, code 1.11.1):** asked is the `Biome` on the game's mission entity, which is the one of the map that was picked (all 263 files `map/groundcombat/meta/**` read) and is saved with the mission. `xenonautbase` = base defence, Atlas Base, Cleaner base; `alienbase` = alien bases small to large, endgame stage 2; `orbital` = the two missions aboard UOO-1. Open sky: all crash and landing sites, terror, abduction, raids, VIP, rescue, ambush, data raid and the endgame's surface (`endgame`). There `ThrowingConflict.CanCast` says no for markers and beacons, so the AI takes another weapon; nothing is counted, no marker or second beacon is handed out. The vehicle mortar is a gun on the field and still fires.
- **Two biomes, do not mix them up:** on the geoscape `Mission(...).GetBiome()` is the land around the site; in the mission `world.GetMission().Biome()` is the map's (the strategy side hands over no `Biome`, `CreateMissionToGroundCombatTemplate`). `Sky` reads the second. `locals` read the first until 1.12.1 and never acted: a terror site is never "in a town" there (`TerrorMission` asks `GetTerror` only for the map). Vanilla's own six town rows are dead for the same reason, so without the project a site has the 0-2 armed civilians of its landscape. Since 1.12.2 it goes by `TerrorMission`, and by the picked map for western or soviet.
- **Saved** in `HistoryComponent`: `xo.strike.<key>`, `xo.rallied.<soldier>` and `xo.broke.<soldier>` (who panicked since the last turn began) on the mission entity, `xo.warned` on shells, `xo.landed` and `xo.strafe.di/dj` on marks, `xo.blown` on the whistle. Never on a soldier: his `History` goes home to the campaign. Markers handed out are not recoverable.
- Only the game can prove: a countdown that ends in a blast (`s8_1_impact` first), the notes through save and load, the number over the marks, two tooltips on one button, a marker handed to a full belt, the sounds.

## Facing (`src/Facing/FacingModule.cs`, `facing.json`) [V code, nothing seen in game]

- For every unit with the flag `EMPVulnerable`, ours and theirs (vehicles, droids, Androns, drones). Angle between its front and the attacker: up to 60 degrees full armour, up to 120 side x0.75, beyond that rear x0.5. Diagonals count as front or rear.
- With H = armour, P = penetration left after `ArmourPenetrationReduction`: `max(0,H-P) - max(0,f*H-P)` is added to direct and stun damage before vanilla takes off the armour. So the result is that of armour x f; the armour itself, its wear and EMP are untouched. A gun that goes through everything anyway gains nothing.
- Attacker's place, not the origin of the hit: a rocket goes off on the target's own tile. Conflicts with ability key `NOT SET` come from `DamageEnvironmentEffect` (fire, gas, mines, blasts of the dying): full armour. Shields have their own direction rule and are left alone.
- "SIDE" or "REAR" floats over the machine once per attack, only if armour was lost that way, and for enemies only if the player lets the game show damage of enemies.
- The AI does not know it and the shot window shows no damage, so nothing there changes.

## Psyon Caller (`src/Enemies/Caller*.cs`, `caller.json`) [V code, nothing seen in game]

- **At mission start:** the crew files list everybody. If the alien crew has a Caller, up to `reserve` units are taken out before anyone is placed: `from` in its order, only spawn target `spawnTarget`, only units that carry the weapon of their usual loadout (snipers and shotgun carriers stay on the map). No room for the Caller, or any error: they are placed at once.
- **Rhythm** with `everyAlienTurns` 3: alien turn 2, 5, 8 he channels, turn 3, 6, 9 up to `perCall` units appear within `withinTiles` on his floor (tiles he can see first). `maxCalls` counts only calls that brought somebody or have somebody waiting (below).
- **Channel turn:** the camera moves to him, he is shown even out of sight, with a floating text and a message. His time units go to 0 for this turn, so no action and no reaction fire. No AI hook.
- **He cannot call** when dead, stunned, or controlled by the player. Suppressed: no channelling, and a channelled call is lost ("Call broken"). Suppression is lifted in `TurnBegin/End`, so it is read in `TurnBegin/Begin`.
- **Arrival:** the game's own reinforcement code (equipment, half of the time units, vanilla teleport effect) with our tiles and the Caller's own spawn region for the AI. Loadout: `loadout` of the `from` entry, default `<species>^default^<rank>^plasma`, which all four crews use. If a crew changes that, add `loadout` to `caller.json`.
- **Why the alien turn is a possible moment** [V code]: the game's own waves never come in an alien turn, only in `RoundBegin/End` (`ReinforcementsSystem.TriggerReinforcementChecking`). But the same private `SpawnCombatant` also runs in the middle of a turn: `SpawnCombatantCommand`, sent by `AbductionMissionGCObjective` in the player's turn. We are in `TurnBegin/End`; the AI collects its units later, in `TurnControl/Main` (`GCAISystem`, `player.Controlling()`), so newcomers are set up like everybody else. All saves of a turn are made after our step.
- **If it fails there after all** (exception in the spawn code): every new unit is looked at. The one that has owner, controller, model and address stays, counts as arrived and loses its `GUIDReference`; everything else (half made units, the temporary strategy actor, their items) is deleted. Otherwise the results screen would look for a soldier with that id, or for the owner of a unit that has none. Limit: if the exception comes from inside a component change, vanilla `World.MutateComponentOnEntity` never releases its delay stack; deletions then only queue up and this clean-up has no effect (vanilla breaks the same way). If nobody does, `xo.caller.late` = 1 goes into the save and the arrival is repeated once at the next `RoundBegin/End`, the moment of the vanilla waves, if he is still able to call. A second failure ends his calls for good.
- **One tile each (1.17.11)** [V code, offline on real maps; not seen in game]. Up to 1.17.10 the two men of a call could be put on one tile (live: `m9_midsave` on `_xo_slice10t`): `Address.ConstructTileFilledCircleInt` names every tile of the row through the centre twice, and our list, sorted by sight and distance, then had the same tile in the first two places. No save needed. Now `Tiles` takes each once, and `BringIn` looks the free tiles up again for every man and never uses one twice. A tile where nobody may stop (`DontStop`) no longer counts as free.
- **No free tile, or the game did not put him on his (1.17.12):** he waits (`xo.caller.waiting`) and is tried again at every `RoundBegin/End`, without a new call, while the Caller is able to call; suppressing the Caller does not stop those already called. A next call takes the waiting ones along.
- **Other arrivals of ours are not affected** [V code]: riders and machines go through `Machines.Around` (each tile once) and ask again for each unit; base defence, finale and vanilla waves use the game's own `SpawnActorsForPlayer`, which takes a used tile out of its list; Rally sets nobody down.
- **Check:** `Arrivals` in `src/AiSpeed/Tests` (400 arrivals on every saved map; a build with the old way fails on the first).
- **Never stuck:** objectives count living aliens on the map. Every step is guarded, so a failure never holds up the turn.
- **Memory:** `History` of the Caller: `xo.caller.left.<species>.<rank>`, `xo.caller.calls`, `xo.caller.channel` (round), `xo.caller.late`, `xo.caller.waiting`. In the save, and still there when he is dead.
- **Report:** units that never came are added to the total in "aliens x / y". The strategy side skips units without a result, so they leave no loot.
- With two Callers in one crew the first one gets the whole reserve.

## Proximity mines (`src/Mines`, vanilla `grenade_proximity`) [V code, nothing seen in game]

- **Why vanilla explodes on landing:** the grenade becomes an effect whose trigger reports every entity in the area as soon as the area appears, and the grenade itself is one.
- **Ours:** only a movement report counts. The one who moves must be a conscious unit hostile to the thrower's *side* (friends and civilians are safe, also after the thrower's death). Armed = the thrower's turn is over. An enemy already inside sets it off with his next step.
- **One blast only.** The blast waits as an act of the victim (`ObservedAct`). While that act exists (`ActionSystem.HasPendingActFor`) further steps are ignored. `xo.mine.spent` is written when the blast really goes off (`DamageEnvironmentEffect.Apply`), not when it is queued: if the victim dies first, `ActManager` interrupts the act and drops the rest of its sequence, and the mine must stay armed. Which act is pending is not saved; the game refuses to save while any act exists (`GroundCombatSaveGameSystem`).
- **Smoke, fire and gas do not disarm it:** vanilla gives it `Priority` 0, and every effect with a higher one takes its tiles out of its footprint for good (`ExplosionDamage.SpawnExplosionEffects`). We remove the component after landing; only that method reads it for effects.
- **Used up means used up.** Vanilla deletes a normal grenade after its blast, but not this one (`PrimeGrenade` deletes only the projectile), so it was in the stores again after the mission. At the blast it gets an empty `RecoveredItems` list, the game's own way (`DeathAct.RemoveRecoveryOnIntegratedItems`), also when the blast itself throws. The rest of the entity stays, disabled and without a model. Mines that did not go off come back.
- **Module off:** vanilla would explode it on landing *and* give it back, a free grenade in every mission. `Fallback` puts the normal grenade ability into the loaded template instead.
- **Save:** the mine is made of vanilla parts. We add a `History` with `xo.mine.by.<player>` = round of the throw, and `xo.mine.spent`. No type of ours is in the save.
- **After a load** [V code]:
  - *Restored from the save:* the entity with its state (active), address, footprint tiles (`FootprintComponentConverter`), trigger and handler with `Damage` and `Origin` (an entity id), our `History`, the prototype.
  - *Rebuilt:* the tiles know the mine again (`BoardSystem.OnPostDeSerialization` steps every valid footprint onto the new board), the movement report is subscribed again (`EnvironmentEffectsSystem.EnsureThatEffectEventsAreListenedTo`), the model comes from the prototype (`GCGameObjectControllerSystem`, `RuntimeCreated`), the footprint listeners start without setting anything off (`triggerEffects: false`).
  - *Not proven by reading:* that the blast (`ExplosionDamage` with its prefab reference) comes back complete; we found no vanilla item in use that leaves such an effect on the map. So it is checked when somebody steps in: a part missing = one log line and the mine lies inert.
  - A thrower who no longer exists or has left the map would come back as an empty entity. He is dropped, and the game takes the mine itself as the source, as for any fire.
- **On any error our mine hits nobody.** An exception in the blast does not reach the step that set it off. Exception: a blast the game itself postpones (`ExecuteTaskAfterDelayedMutations`) runs outside our guard.
- The AI does not see mines as a danger (`HazardLayer` looks only at direct damage effects), so it walks into them.

## Trauma kit (`src/Medic`)

- Heals at most 6 HP and 6 stun per use, stops all bleeding, 12 TU, unlimited uses. The crosshair shows the capped value.
- **Balance:** three uses are 18 HP for 24 TU; the plain medikit heals everything for 25 TU. So the kit is the better choice up to about 18 HP, at a third of the weight.
- **Recognised by** its template file. The save format is built on that reference (`WorldState` leaves out whatever equals the template, `ArtitasSerializationSystem` puts it back from there), so it is there after a tactical load [V code]. Second sign: the untranslated name of the item.
- **Module off:** "bleeding only" would need a patch as well. The kit heals like a medikit then, but the loaded template gets a price of 50 TU, so it is never the best one.

## Mutations (`src/Mutations`, `mutations.json`) [V code, nothing seen in game]

- **Flow:** genome research -> workshop makes `item/xo_serum_<id>` (2 corpses of the species, $40,000, duration 1 x 0.5 = 70 points) -> open a soldier of that base, click his portrait -> with several usable serums a choice -> effect, drawback, Yes or No. Nothing is asked without the click. Everything is checked again on Yes, and only then the serum leaves the stores.
- **From the stores, not from the kit:** a serum in the kit would be ordered again by the soldier's loadout, and would need a ground combat template. The items are `ExcludeFromArmory` and strategy only, like the cores.
- **Not possible** (the dialog says why): site taken, a ground mission is being fought or its results are not in the soldiers yet (`GroundCombatMission`; a crash or terror site that waits on the map is another class and blocks nothing), soldier away, with the Surgery Suite less than 70 % of his NEW full health (`Weakness`, not for an unhurt man), health below half, nobody can heal in his base (`CalculateMaximumHealingRate` = 0; rare, as every access lift heals 1.5 a day, a Medical Center 2, the better one 2.5: he would stay at 45 percent and off the team). Never offered: vehicles (they have no `HumanActorAssignmentStateMachine`), staff, soldiers of another base.
- **Two kinds of effects:**
  - Written into the soldier once: the six stats, `Defence`, kinetic resistance. A mission copies these back (`CombatantCopiedToStrategy` contains `CombatantBaseStats`), so adding them per mission would double them each time. The spec says otherwise and is wrong there.
  - Regeneration: `RegenerationSystem` reads the soldier's History in the mission and heals through `DamageSystem.AdjustHpStunAndBleed` (`regenerate` at the end, `regenerateStart` at the start of each turn of his own side, only while conscious; stops bleeding when it heals). Until slice 4 it was the game's ability `Regenerate HP`. A unit holds one ability per name (`GCAbilitySystem.UpdateAbilities`), so an Automed or a Paragon suit and the mutation would have replaced one another; now all add up. A mission saved half-way with an older version heals twice until it ends.
  - Added to every mission: `VisionRange`, `NightVisionRange` (at night the game asks both, and this one is the shorter) and, for Closed Mind, the flag `PsionicInvulnerable` in `GCCombatantMetaComponent` (tested by `MindControlAttackAbility` and `MesmerizeAbility`). These are not copied back.
- **Health:** `UnmodifiedHitPoints.Value` is the full health, `HitPoints.Value` the present one. Wounded = below half of the former, so 45 percent sends him to recovery; exactly 50 would not. The share is cut to whole points by `MutationStore.Share`, for the injection and for `Weakness` alike: `70/100f` is slightly less than 0.7, and up to 1.17.15 70 % of 50 became 34. `StrategyInjurySystem` reacts to the written `HitPoints` by itself.
- Soldiers have Defence 0 with a maximum of 0; the maximum is raised along with it.
- **Save:** `History` keys `xo.mut.<id>` = 1 and `xo.mutgot.<id>.<value>` = points really given or taken, including the rejection. Written before the stats: if one write fails, points are missing instead of being given twice. Never rename an id.
- **Surgery suite:** once a task of the project `xo_surgery_suite` is finished: 70 % health after an injection (no recovery needed) and two mutations per site. Values in `mutations.json`, `surgerySuite`. The same mutation never twice.
- **Drawbacks switch:** `"drawbacks": false` drops drawbacks and rejection for later injections. Soldiers who already paid keep the loss.
- `hitPointsPercent` (drawback only): percent of `UnmodifiedHitPoints` at the injection, turned into whole points before the dialog shows it, so dialog, soldier and tooltip agree.
- Lower limits for drawbacks: 30 TU, 20 health, 5 for the others. Stats stop at 100.
- **Display:** portrait tooltip below the medals, a "Mutations" line in the stat tooltips. Regeneration shows the healed number, without a camera pan.
- `portrait` in `soldier_editor_element.prefab` has pictures below it and no button of its own [V prefab]. If the click ever finds nothing, serums stay in the stores and nothing breaks.

## Medals, awards, abilities (`src/Medals`, `medals.json`) [V code, nothing seen in game]

- **Vanilla's 8 medals** stay the game's own classes. Only while `OnActorEarnedMedals` runs do their `Modifiers` return our stats; that is the one moment the game applies them. A new medal is marked in the History of the mission result (`CeremonyPhase`), so the stat tooltips can tell it from a medal earned before the mod, which gave +1 to everything.
- **Our 2 awards are no medals to the game:** a medal class of ours in a save would make it unreadable without the DLL. They are History entries, given after `ProcessCombatantLevelUps` like the skills. Shown in the portrait tooltip, announced on the geoscape.
- **Tooltips** of the medals are written into the loaded templates from `medals.json`, with an empty `LocalizableGUID` (else the translation of the old text is shown). English only. The template is shared by all soldiers and read at every hover, so `MedalTooltipPrefix` (code 1.23.1) writes it anew for the soldier whose page holds the medal: his chosen ability, or all of them while there is a choice [V code, not seen in game].
- **Keys** on the soldier's History: `xo.medal.<class>`, `xo.award.<id>` (1 = points of version 2.3.0 or older, 2 = today's), `xo.pick.<medal or award>.<ability>` (1 = chosen in 2.4.0, 2 = today's), `xo.awardgot.<id>.<stat>` (also `old_hand_1` to `old_hand_5`); `xo.run.*` = this mission only, deleted when the next one begins. Never rename them.
- **Ability** = what the player picked, so only the History is asked. Each ability belongs to one medal; the loader refuses anything else. "Not chosen yet" is not stored: a medal or award without any `xo.pick.<it>.*`. Only people of the player, conscious, not under alien control.
- **Choosing** (`AbilityChoiceSystem`, `AbilityButton`): vanilla's simple dialog, opened only by the button. Options use their own keys, not `DialogSystem.ACCEPT`, so Enter chooses nothing; Later is `CANCEL` (Esc). One counted `Pause` per dialog, one `Resume` per answer. One notification after a load screen, never a second while the first is not archived.
- An option is offered only while its hooks are in place (`KitAbilities.IsLive`).
- **Older saves** (`Upkeep.cs`, after each load screen and every hour): takes back exactly `xo.got.*` of the tracks (code up to 1.21.0) and deletes `xo.ver`, `xo.track`, `xo.skill.*`, `xo.got.*`; medals and awards go from their old points (`was`, `xo.awardgot.*`) to today's. Health: a wounded soldier keeps what he has, up to the new full value. A stat at 100 keeps the old points of medals, because they were never noted. A save made while the result screen of a mission is open could cost 1-5 points per new medal; not known whether the game allows one there. Notes and points are written together, so it cannot run twice.
- **A new choice:** picks noted as 1 are deleted at home by `Upkeep`, new ones are noted as 2. So nothing else has to be remembered, and it cannot happen twice. In a mission old picks go on as far as the ability still exists.
- **Double-grant trap:** the end of a mission copies HP, Accuracy, Bravery, Reflexes, Strength and History back over the soldier, but not Time Units. So nothing is given or taken while a `GroundCombatMission` is open; `ProcessCombatantLevelUps` comes right after the copy.
- **Old version again after this one:** 2.3.0 finds ranks without skills and asks for the tracks once more; picks are ignored; medals show their old text while the points are today's.

| Ability | How |
|---|---|
| Unbroken | no morale check for him. Mind attacks: 40 off `TrueChanceToHit`, not off the perceived one, so aliens still try. Comrades within 6 tiles: +15 Bravery worked out live in four places, never written into the stat: morale losses (only the part Bravery reduces), pinned, mind control, Mesmerize. Mesmerize rolls 0-99 against (Bravery - 25) x 2, so his own 40 points are +20 Bravery there |
| Clear Mind (award) | the game ends the control on `CombatantLifecycleEvent`, before the death and stun reports. So the controller is remembered on that event and the killer is looked up at the report, when `DamageHistory` is complete |
| In the Zone | killer = last hit point entry of the victim's `DamageHistory`; own turn, once per round. Not for a comrade under alien control |
| On Your Feet | `<TurnBegin, End>`, after time units were filled up. Suppression to 0 first, else he wakes up pinned and `SuppressionSystem` takes all his time units a frame later. Then stun down to half his health, `StunSystem` wakes him by itself. Neighbouring tile, same floor, room to stand |
| Snap Out Of It | `<TurnBegin, Begin>`, before time units are filled up. `EndMindcontrol`, then `Stop()` on the running ability, whose own end repeats the same step harmlessly |
| Close and Personal, Hold the Line, On Guard, Executioner, Last Stand, Cold Blood | together at most 25 (`MOST_ACCURACY`); points on the soldier's Accuracy for this one shot (`CombatHooks.Aim`), then the game multiplies with the weapon as always; the shown chance has them too. Not for grenades, their aim does not use Accuracy |
| Untouchable, Tactical Sense | Defence for this shot, together at most 25 (`MOST_DEFENCE`). Defence comes off the chance itself, not multiplied by the way of firing: one point is worth three to five of Accuracy. Untouchable: `xo.run.killed` = round of the last kill, +20 in that round, which ends with the alien turn. Tactical Sense: 2 for every enemy he sees |
| Hold the Line | `HasOrWillAttackerMove()`: tiles walked since the start of his own turn, so it also holds for reaction fire after a turn without a step |
| On Guard | a shot outside his own turn is reaction fire. `OverwatchSystem.GetInitiative` x 1.25, also only then: aliens still react to him as before |
| Steady Hands | `FirearmConflict.CalculateRecoilModifierForBurst` gives (1 - recoil)^index; the recoil is worked out backwards, cut by `lessPercent` (100: none is left) and raised again. Projectiles and the shown chance both ask this method |
| Keep Their Heads Down | `FirearmConflict.WeaponSuppressionDamage` x 1.3, where hits and shots that pass by both begin |
| Make an Example | after every kill (`PostCombatantDeathReport`), in any turn: 30 suppression less resistance on hostile, conscious units that can be suppressed (`CanBeSuppressed`; no droids), within 4 tiles on the same floor. Pinned = suppression at or above Bravery (aliens 45 to 85) |
| Gallantry Citation (medal) | postfix on `Apply`: vanilla's question with `fallenPercent` instead of half. Asks for all missions of the soldier, so an old one counts too |
| Will to Survive | in `SingleTargetDamage.Apply`, after armour and resistance, before Health is written. Only the shot itself (`ProjectileImpactReport`), only if the soldier was the target and `Cover.FinalCover` stops something |
| Too Angry to Die | same place: damage at or above Health becomes Health - 1, wounds are reset, and the bleeding of this hit is skipped. The other bullets of the same attack (same conflict object) cannot kill either. Every direct damage counts, blasts and fire as well; bleeding to death does not come through here |
| Shake It Off | the suppression of a hit (same method) and of shots that pass by |
| Steel Nerves | half of every negative result of `CalculateMoraleDelta`, and of the loss Mesmerize takes by itself (transpiler on its lambda) |
| Second Wind | after a medikit (not the trauma kit): `backPercent` of `UnmodifiedHitPoints.Maximum` - `HitPoints.Maximum`, which every wound lowers by half its damage. Counted from the maximum at the start of the mission (`xo.run.max`), so wounds of earlier missions stay. Not used up if there is nothing to give back |
| Field Medic, Quick Pin | `TUCostModifier` on the mission's copy of the soldier (`TUCost.Medikit.*`, `TUCost.Throwing.*`) |
| Lock and Load | `TuCost/Costs.cs`: half the reload price of any gun, from vest or pouch |
| Run For Your Life | see below |

**Movement.** The drawn path, the movement and "move and attack" all go through `PathingSystem.PositionContext`. Time units along a path come from `PathAction.Cost` alone, and `MoveAnimationAct` sets the soldier's time units from the path [V code]. We wrap `expansion`, which creates the steps, and put the new price into the unused upper bits of `MoveFlags`; the `Cost` getters read it. So display and price cannot differ.
- Whole time units, rounded up: a step 3 -> 2, diagonal 4 -> 3, vault 5 -> 4, climb 8 -> 6. Diagonal running gains a third, not half.
- Limit +75 % with other boosts: from TU 17 % above the soldier's own on, steps get dearer again; because of the rounding, straight steps then cost 3 again at once.
- `xo.run.attacked` = round of the last shot, throw (flares too) or melee attack in his own turn.
- **There is no range outline in the game:** `RenderOutline` is 0 in `ability_outline_fragment` [V prefab], and `SelectionFrameFragment.SelectBestNeighbour` is never called [V code]. That leaves only the AI using `Reachable`, so its limit of 9000 search steps (18 tiles in the open) is left alone.
- **What the player sees:** one click on a tile draws the path, and the number at its end is the time units **left** after the move ("?" through unseen tiles); a second click walks. An attack takes the soldier out of the idle animation, which clears a drawn path, so an old price cannot stay on screen [V code].
- `AddressContext` is only used by the AI; patched so that estimates for our soldiers agree.

## Praetor (`src/Enemies/PraetorModule.cs`, `praetor.json`) [V code, nothing seen in game]

- Found by species `brute` and rank `general`. While he is conscious, aliens within 8 tiles (himself included) are never pinned and take no morale check. Looked up live, nothing is stored on them.
- Dead or stunned: every conscious alien within 8 tiles loses 40 morale at once, unless immune or another Praetor is near. Once per Praetor (`xo.praetor.fell`). From 100 that alone is no panic (limit 50); together with losses it is.

- `except` in `praetor.json`: units he has no effect on at all (not kept up, lose no heart). The Psion Master is in it: pinning him must always work.

## Psion Master (`src/Enemies/PsionModule.cs`, `psion.json`) [V code, nothing seen in game]

- Found by species `psyon` and rank `general`. **No other Psyon may ever get rank `general`.** Nothing of ours is stored: the state is the game's running ability `MindControl`, which it saves with the mission.
- **No countdown**, so the soldier stays his until he is stunned or dead (vanilla's own rule) or pinned (`Has<SuppressedGroup>()`, read after the prefixes of Praetor and medals).
- **Pinned in our turn:** control ended at once, soldier back with all time units, as vanilla does when a controller dies. **Pinned in the alien turn** (reaction fire): only `Stop()`, vanilla's end follows after the action of the soldier, who may be moving just then.
- **Pinned between the attack and the handover** (about two seconds): `StartMindControl` is skipped. Otherwise the soldier would change sides after the control had ended, for good.
- **One at a time:** `CanCast` is false while he holds somebody or is pinned. Vanilla's target test is untouched, so Paragon, Mind Shield MK2 and Closed Mind (`PsionicInvulnerable`) cannot be chosen.
- Pinning lasts until the next alien turn begins; then he may take a soldier again. Pinning frees, only killing or stunning ends it.
- Clear Mind: Snap Out Of It frees his victim as any other; the award is also given for pinning him (last suppression entry of his `DamageHistory`).
- **Who holds whom:** there is no name plate for units one cannot select, so each of our turns begins with a message and a label over the soldier.
- **A mission can end while he is held.** Vanilla decides by *owner* who comes home, but by *controller* whose gear is thrown away (`CollectRecoverables`) and whose wound penalties are lifted (`Create`). So he came home without gear and, if wounded, with the accuracy penalty for good; ordinary Psyons have the same flaw. Now `MissionEndPrefix` gives back every soldier of ours whom somebody else controls, before `HandleAutoExtract`. Every ending calls it (win, loss, evacuation, bombs, abduction, last mission part 1) except the final scene of the campaign, after which nobody comes home. `TeleportPrefix` does the same before the teleport out of a UOO, or he would stay behind in the explosions. Only the controller changes; the running control is not stopped, so there is no scene. He is missing only where any soldier outside the dropship is (evacuation, loss).
- Left alone: zombies, and soldiers already marked as extracted (a bomb mission can teleport a held one out with the aliens: when it is lost, and also when it is won by evacuating after enough bombs are defused. In the won case he comes home alive, but if wounded he can keep the accuracy penalty; vanilla's result stays).
- `StartMindControl` is also skipped when the mission ended during the scene before it.
- **Safety net:** at the start of our turn `ReturnStrays` gives back a conscious soldier of ours who is under other control with no running `MindControl` on him.

## Andronx (`src/Enemies/AndronxModule.cs`, `andronx.json`) [V code, nothing seen in game]

- Found by species `andron` and rank `alpha`. `machines` = species he commands, only under alien control. `mechanical` is in it for alien sentry guns; our droids and vehicles are never touched.
- **+15 accuracy** is added where the game adds up accuracy modifiers of a shot, never written into a unit. Measured from the place the shot is fired from, so the AI plans with it. Not for himself, two of them do not add up. Conscious Andronx are looked up once per frame, because the AI weighs hundreds of shots.
- **Fall:** `CombatantLifecycleEvent`, not the later report. He is marked (`xo.andronx.fell`, once), and every conscious alien machine on the map gets `xo.andronx.down` = 1. When the next alien turn begins this becomes 2 and its time units go to 0 (so no reaction fire in our turn after it either); at the end of that turn the mark is deleted. All on the History, so a save in between is safe. Machines that arrive later are not affected.
- A swarm drone that lost its turn does not blow itself up at the end of it.

## Time units by position (`src/TuCost`)

- One price function, `Costs.Move`, behind `CalculateCostOfMove`. The panel uses that method for "can I", for the cost box and for the charge when it closes. A swap counts both moves.
- **Only draw is per zone, stow is per slot:** the method gets no target cell.
- **Source cell:** the tracked origin, else the current cell, else the cell remembered by the `RemoveFromSlot` hook. The game asks for the price after the item left its cell, and a swap may store no cell at all. A tracked item without a stored cell uses the remembered one before its current one, so check and charge agree. If the cell is still unknown, the cheaper vest price applies.
- Who: controller is the Xenonaut player and the Belt slot has a layout mask. Otherwise, and for slots of somebody else, the vanilla price stands. If `xo_inventory` runs instead of our inventory module, there are no masks and all prices stay vanilla.
- Items whose own-slot price is not the standard 10 (data crystal, briefcase, disc) keep their price.
- A clip taken out of a weapon counts from where the weapon is. Exception: out of a weapon in the hands it keeps the vanilla price, 0. A reload in the panel is a swap, and the game charges both moves (`CanSwapSlots`, `CompleteItemTransference`), so the ejected clip would add 2 or 6. From one weapon into another still costs a reload.
- Dropping to the ground costs the draw price on purpose (backpack, ground, hand would otherwise undercut 12 TU).
- **Reload button:** price, permission and charge must agree, so all three hooks work or none. The prefix charges our price while the clip is still in place and runs the original as a free reload; the finalizer resets the flag. Weapons with `FreeReload` are untouched. The AI does not use this act.
- Lock and Load halves the price of the weapon, any weapon, from vest or pouch; the price of reaching for the ammunition is added after that.
- Quick Pin adds a `TUCostModifier` (`TUCost.Throwing.*`, 0.7) to the soldier's ground combat template, on a copy of its modifier list. It is fixed at mission start.
- One `[xo] tucost: TU` line with the whole table per ground mission.

## Enemies (`src/Enemies`)

- **Self-detonation:** rank `drone` and species `drone` (vanilla cyberdrones have other ranks). It sets hit points to the minimum, as the game's `KillEnvironmentEffect` does; the blast is the drone's own death effect. No death effect in the template, no self-detonation.
- **Camera:** a drone in the player's field of view goes through `CameraPanQueueSystem`, turn-end group, as bleeding does. Unseen drones, or a camera error, use the plain promise.
- **Fairness:** an explosion deals exactly its value (location `Everywhere` = 1.0), so 45 leaves a full-health soldier alive and two blasts do not. Before a drone goes off, the code follows the chain of drones it would kill and counts blasts per enemy. More than one in the same turn: it does not detonate. So a tight cluster around one soldier only shoots. Chains started by gunfire are not limited.
- Range is read from the template, plus 0.5 tiles of margin. Walls are ignored, which can only prevent a detonation.
- **Chieftain body:** `BruteIkRepair.cs` is a copy of `art/xo_enemies/brute/src/BruteIkRepair.cs`; why and what: `docs/design/chieftain-look.md`. Only bodies named `large_powerarmor...` are repaired: `default^arid^male^2/3/4` lack the same references and were changed too until the last review.
- While the module does not run (hook cannot be set, or switched off), its `Fallback` writes ArmorID `large_heavy` into the loaded `xo_chieftain` armour template at every world creation. **If the DLL does not load at all, nothing does that**, and the Chieftain has the broken body.

## Bonuses against a species (`src/CatchUp/SpeciesBonus.cs`, 1.17.18) [V code, offline proof, not seen in game]

`DeltaSpeciesDamageModifiersEffect.Apply` copies the table, changes one species and adds the copy. While a project finishes, that Add waits until the end, so a second such effect in the SAME project copies the old table and overwrites the first. Hit: `xo_chieftain_study` (Sebillian lost), `xo_andronx_command` (Andron lost). Two projects that finish in the same moment lose nothing: each is its own change. The prefix runs the game's own Apply after the waiting changes (`ExecuteTaskAfterDelayedMutations`, as the game does in `SetDictionaryCompEffect`). Nothing of ours is saved, no migration. Check: `Bonuses` in `src/AiSpeed/Tests`. No other effect of our or vanilla's projects changes the same value twice in one project.

## Catch-up for running campaigns

A campaign copies its content once, when it starts. On load we append what our pack has and the save lacks. **We append our own templates; existing entries are never removed, and changed only for project times (below).** One log line shows the count per list.

| Data | In an old save, vanilla | With catch-up |
|---|---|---|
| item list (`ItemRequisition`, ST and GC) | first delivery of an unknown item **throws** in `DeltaItem` | appended |
| aircraft list (`AircraftRequisition`) | `StartBuildAircraftEffect` **throws** | appended |
| soldier profiles (`ActorRequisition` of the campaign) | falls back to the file | appended |
| global variables | `Get` **throws** | created |
| hiring pools | missing | created, given to the player, filled by a queued `RefreshHiringPoolCommand` |
| loadout profiles | missing | created, with their own copy of the loadout |
| projects, Xenopedia pages | missing | created |
| shop stock | **there is none**: `main_shop` has no item list, buying is disabled, prices come from the item file | nothing to do |
| mission definitions, producers, alien profiles (wings, escorts) | read from the file when a UFO appears; UFOs already on the map stay as they are | nothing to do |
| timelines, alien invasion, regions, game overs, signposts, difficulty | old version keeps running | **not covered** |
| existing projects, pages, aircraft, soldiers, pools | **partly updated** by the game: a component that still equals its template is not saved and comes from the current file at load, so patches reach it. A component that changed during play keeps its saved value | engineering times corrected, the rest left alone |
| crew slots of existing dropships | separate entities without a template: they keep their old seat count. The aircraft list keeps its own copy too, so newly built dropships in an old save also have the old seats | **not covered** |
| buildings | read live | not needed |

- **Engineering times:** `StrategyDifficultyConfigSystem` multiplies the maximum of `ProgressPoints` by `project_duration` (0.8 recruit, 0.9 soldier) at campaign start, so it differs from the file and is saved. An order in work (`ProjectTask`) has its own copy and is stale on every setting. At each load, target = maximum in the file x the factor recorded on the project (`DifficultyModifiedComponent`; if there is none, the active difficulty, which is then recorded).
  - Ours = the file is in our pack, or `<pack>/template/strategy/<project>.patch` exists. No list file, nothing for the generator to write.
  - Orders keep their share of progress, capped at 99.9 %. Finished and cancelled orders are not touched, nor is a one-time project that is finished. Repeatable projects are corrected, because the next order copies them.
  - `RangeModifierStorageComponent` keeps the value before modifiers; it is set to the file's value too.
  - Research and engineering projects we add get the factor and its record at once, as in a new campaign.
  - Our research projects **without** that record were added by an earlier load. They are corrected once, by the same rules, orders in work included; the record then stops a second pass. It is written last, so a project whose correction failed is tried again at the next load. Research that has the record keeps its saved time, even if the file changes.
- **Order:** our entities must exist before `ProjectSystem`, the Xenopedia system and `StrategyGlobalVariableSystem` fill their lookups (`Dictionary.Add`) from the same event. Lists come before projects.
- **Memory:** `xo.seen.<list>.<template>` in a `HistoryComponent` on the campaign entity, only for `aircraft`, `profile` and `loadout`. Without it, a loadout profile the player deleted, or an aircraft an upgrade replaced, would come back at every load. A new campaign marks these at its start. For all other lists, being present is the only test.
- **Failures:** if setting up a new entity fails, it is deleted again and logged. A Xenopedia page is created only when its parent page really exists, because `XenopediaSystem.PopulateCaches` uses `Single()`.
- **Finished upgrades:** `UpgradeItemsEffect` rewrote the lists when its project finished. We repeat the finished upgrades on the new entries only, through the private `TryUpgradeTemplateRecursive`. The finishing order is not stored, so we run 4 passes (longest chain: 4 tiers).
- A project whose item or aircraft is still unknown after this is held back and named in the log.
- The tutorial campaign (no projects) is left alone.
- A save made **during** a ground mission has its own copy of the global variables. Those are not extended until the mission ends.
- A new game creates everything in the project directories, including `projects/null` (`PROJECT_ENDGAME`, needed by `EndgameSystem`) and `deprecated/`.
- A second hiring pool for a division we already have is ambiguous: the screens take the first pool they find.

**Quiet pages (`QuietPages.cs`, code 1.12.0) [V code, not seen in game]:** pages that CatchUp has just added and whose research is finished are opened at loading, with their parents and marked as read, which is also what the game's window leaves behind. Otherwise the first clock step shows them all in one window (up to 130). Pages not earned yet stay locked and are announced by the game. If one fails, it stays locked too.

## Enemy tactics (`src/Tactics`, `tactics.json`, switch `tactics`, on by default since 1.10.19) [seen in game 2026-12-24, night run]

- **1.14.0 is step 2 of slice 10:** at the start of the alien turn it forms groups by distance and draws a plan for each; hold quiet and poke are released (`active` in `tactics.json`), the other five are written and tested offline only. `Steer.cs` is the only place that touches the game. Findings, numbers and open decisions: `docs/design/slice-10-handoff/code.md`; design: `docs/design/slice-10-spec.md`.
- **1.15.0 is step 3:** pin and flank is released too. New in `Steer.cs`, each a hook of its own:
  - *Move first:* flanker, gatherer, rusher and bait pass up a poor shot if the tile the game is about to pick suits their plan (`Rules.WorthTheWay`). Vanilla asks `GCAISystem.FindAllAttacks` before the walk and on every step; inside these two questions the search returns only shots that take a man out with `keepShot` (0.6) or more, so a likely kill is always taken. Everybody else keeps vanilla's rule.
  - *Order:* `GCAISystem.GetUnits`: members of a group swap the places they have (pinners first, flanker last); units with an own `Priority` and strangers stay.
  - *Shared target:* `GCAISystem.GetTargetBonusForDamage` times 1 to 1.25 for the one man the group has picked. Only the game's valuation, never hit chance or damage.
  - *No patrol* for members of a pin and flank either: in the log of `s10_1_door` three of four had not seen the man themselves and walked their patrol.
  - *Always kept:* whatever does no damage by itself (mind control, beacon, smoke). Who still carries a lance beacon does not flank. Pinned, or stopped twice at the first step: the game alone decides for him.
  - *Knowledge:* health, pinned and place of the shared man are those of the sighting at the start of the turn (pinned and hurt only if seen this round). `EnemyLOSLayer` uses the present view for old sightings; vanilla does the same, accepted. Since 1.17.0 `Unit.Seen` no longer reads the player's fog of war, see there.
  - *Time:* steering over 1000 ms (30 before 1.17.6) plus the larger of 15 % of the game's own deciding time so far and 15 ms for each tile decision (5 % and 5 ms before) (so `aispeed` does not push the plans out), or planning over 250 ms (30 before 1.17.3, 100 in it; not counted the first time after a start) = the rest of the turn is vanilla. The log then says `VANILLA TURN`, even without the trace; `xo_tac? vanilla` counts them. The planning is compiled at mission load (`Plan/Rehearsal.cs`).
  - `capFlank` (10): points for flankers in `attack`.
  - The flankers and their man stay the same while the plan is kept; a flanker pinned or dead ends it, then poke.
- **1.16.0 is step 4:** gather and rush, fall back and *search* are released too; bait and strike the rear are not.
  - *Memory* (`Memory` in `Planner.cs`, per leader, running mission only): plan, rounds, target, whether the rush is on, who fell. It goes on when a higher one joins or the leader starts to follow another; it ends with the leader's death. A loaded game begins with none.
  - *Gather and rush:* known enemies within 30 tiles and three against two (from 1.17.7 on only the men round the nearest one count), or melee units; not in rounds 1 and 2 unless shot at. They gather out of sight until three (or all) can reach the man this turn, at most three rounds; then all go for two rounds. Groups who do not like it choose anew instead.
  - *Fall back:* as many dead as alive since the group last ran: up to three rounds towards the next group, else the next alien. Who walked away does not count as dead.
  - *Nobody waits longer than `holdRounds` (3)* before he has followed another plan, counted per unit, so regrouping does not start it anew. Then *search*: towards the last sighting (up to 12 rounds old, until somebody has been within 5 tiles), else vanilla's patrol.
- **1.16.1: a group near a known enemy nearly always has a plan, and the plan shows** [V code, offline: replay of 14 recorded situations and 2000 simulated missions; not seen in game].
  - *Groups:* 11 tiles (was 8), nearest pairs first, nobody further than two links from another, last turn's companions first. The old cut of large clusters gave a leader men from 22 tiles away.
  - *Near* = 30 tiles from the nearest member (was: 20 from the middle of the group). Who is further away treats the enemy as unknown: wait, patrol, after three rounds go and look.
  - *Poke* fits every armed group near an enemy (weight 0.5, because it is nearly what the game does by itself), three rounds at most. Flank five rounds at most.
  - *After the opening rounds* (`Decision.Advance`) shooters and pinners do not patrol but go to where they can shoot. A unit that has seen nobody itself decides in mood `retreat`, so the points for the way are given there too (`Order.Met` = has shot or seen somebody). Each of them costs a full tile decision instead of a patrol.
  - *Melee and unarmed members* (`Role.Free`) have no role in poke and flank: the game sends them.
  - *Gathering* given up: not again for four rounds. In our base they rush at once, also those who arrive later (`IsBaseAttackMission`). *Heavy losses* are drawn about once, also in the middle of another plan.
  - *Planning throws:* that turn is a `VANILLA TURN` with a fresh memory, and the scripts fail (`xo_tac? vanilla == 0`). 1.16.0 threw after every ended fall back (found in review).
  - *Does it show?* `Tally.cs` counts per plan the unit turns that differ from the game's own choice (tile, no patrol, order, shot passed up); trace line `CHANGED`, checks `xo_tac? planned | grouped | changed` in percent since `xo_tac_count` or `xo_tac_plans`. Whether the shared target changes the shot is not counted.
- **1.16.2: pairs flank, and a shot that kills is never given up** [V code, offline tests; not seen in game].
  - *Pairs* (`Planner.Pairs`): one goes round, the other pins, only while the pinner can fire at a man seen this round: gun in hand, in range, own line of sight, not pinned himself (`TacticsSystem.Reaches`, asked only for pairs). A poor chance is enough, it still suppresses. The anchor is the man the pinner has before him. Asked again every round; without a shot they poke ("the pinner has no shot").
  - *A flanker who leads* belongs to those who stayed; before, his group fell apart as soon as he was 11 tiles away.
  - *A shot that kills* (`keepShot`, 0.6): vanilla asks "shoot first?" only for shots he could still pay for after the whole walk, and stops nobody whose goal has a shot as well. In `s10_6_door2` on 10e the flanker therefore took one step before he fired (87 %). Now everybody with a role is asked before he goes (`Steer.Hold`) and at each step (`Steer.Stepped`), and shoots exactly that shot. Not in fire, gas or smoke, not if the game rates the shot as a loss because of friends, not twice when no attack came of it. Pinned units and `VANILLA TURN` stay the game's.
- **1.17.0 is step 5: bait and ambush and strike the rear are released, all plans of the design are in** [V code, offline tests; not seen in game].
  - *Seen* (`Planner.Plan`): pinned, hurt since the last turn, or in the line of a man known for less than two rounds, at most 18 tiles from where the side believes him to be. `Terrain.cs` answers with walls and ways only (`Sight.WallOpaque`, `Pathing`), never with a unit's sight or the fog of war. Low cover and smoke do not count, so it errs towards "seen".
  - *Bait and ambush:* only with a corner (`Land.Way`: the way he would come, its first tile out of his sight, at most 14 steps from the group). The lowest rank with 60 % health or more is the bait, never a shy, melee or front unit; he acts last, shows himself to two men at most, 8 to 18 tiles away, for at most 40 % of his time units, then goes back. The others stay unseen with the corner in sight. Over when the bait is pinned, below half or dead, somebody of the group is seen, nobody is within 6 tiles of the corner after two rounds, or after four rounds at the latest; then they poke.
  - *The way back* (`Steer.AttackBegins`): vanilla ends a unit's turn when it has walked and finds no shot. For a bait in sight the private field `reset` of `CombatantAttackAIBehavior` is set once, so he is asked again and all unseen tiles near him get up to 20 points.
  - *Strike the rear:* from round 4 on, group unseen, nearest man more than 10 tiles away, nobody shy. Goal 12 tiles behind the men, towards the dropship if it is within 40 tiles of them (the game's own AI knows its place too), else away from the other aliens. All go round on the same side, unseen, 10 tiles away or more. Over when seen, within 45 degrees and 18 tiles, less than 5 degrees gained in a round, or after six rounds; then pin and flank, else poke, rush or search.
  - *Neither plan again for the same units* for the rest time of the gathering (four rounds).
  - *The draw remembers this mission:* each time a plan was seen to begin counts 0.75 (four times at most); half the group lost without a kill = a third; a kill = 1.5, but not for the same group at once. Kills are known men who went down since the last turn.
  - *Characters* (`characters` in `tactics.json`) are further apart; `front` lists who goes first and never flanks or baits (Shield-bearer).
  - *Offline, 2000 random missions, share of the draws:* poke 38.5, pin and flank 22.6, rush 13.3, hold quiet 10.3, strike the rear 6.5, search 5.2, bait 2.8, fall back 0.8 %. Nobody idle beside a known enemy for more than four rounds. A bait needs a corner, so it stays rare.
  - *Not built:* reactions to our mines, strike zones and gas beyond what vanilla does.
- **1.17.1, after the review of the plans** [V code, offline tests; not seen in game].
  - *Civilians* are decided per group: a civilian seen this round or the last within 30 tiles and no such soldier there = the game alone. Before, one soldier known anywhere made groups beside civilians hold quiet.
  - *Two groups at a time* (`PARTIES`): only two leave for an enemy out of sight (search, strike the rear, or any plan against one 20 to 30 tiles away); the nearest first, three rounds apart; a group already within 20 tiles of him counts too. A place is free again when nobody of the group lives. The others patrol and wait by turns, and an enemy further than 20 tiles counts as unknown to them.
  - *Bait:* what stopped it most was that one of the group had been seen; now that one is the bait and goes back, and being seen or grazed no longer ends the plan (below half health still does). Range 24 tiles instead of 20. To lie in wait counts as waiting (`holdRounds`).
  - *Storm on the mainframe* (UOO-1 bridge): `EntityProximityCommand` starts the game's own march (`GCTeamCoordinatorSystem`); from then on nobody has a plan. No other mission uses it. The Eternals of the last mission have no such order, but they are its targets and keep to their post by their patrol route, so `eternal` is in `alone`.
  - *Four stays* for a sure shot per unit and turn at most (`STAYS`); that check counts for the time budget and stops with it.
  - *Kills* count for a plan only when an alien had the man in view as he died, or a free line to him when he lost consciousness.
- **1.17.2** [V code, offline tests; not seen in game].
  - *Intensity 0* gives no groups and no orders, so every hook of the module returns at once: the game alone. Below 1 the shared target shrinks too (`Settings.Shared` = 1 + (sharedTarget - 1) x intensity). Turn order and "no patrol" stay whole above 0.
  - *Hunters* (`hunters`, the Scuttler `servitor.elite`): in no group. A machine known this round or the last within 30 tiles: he runs at it past every man (role Rusher, machine = his preferred target), not in the opening rounds. Else he waits out of sight for `holdRounds` rounds, then the game alone. `drone.drone` is the Swarm Drone and stays in `alone`.
  - *Values in a running campaign:* nothing of `tactics.json` is in a save. The file is read again at the start of a mission when it has changed; a mistake in it is logged and the old values stay. Harness: `xo_tac_set PATH VALUE` (`intensity`, `sharedTarget`, `characters.sebillian.gatherAndRush`, any number), at once.
  - *Offline check "nobody waits longer than four rounds":* no longer counts the opening rounds (nobody is meant to go nearer) nor rounds on guard over a place where a man was seen before (the game forgets that after three rounds, not when it sees the place empty): 919 unit turns in 2000 missions. Before this, 1 mission of 2000 had a unit in cover for 7 rounds, another one for 5.
  - *Release:* set `tactics`, `aispeed`, `fastturns` to `true` in `modules.json` and take them out of its `_doc` sentence ("only ... are off"); nothing in the code. Plans that fail live leave `active` in `tactics.json`. The README says "off" in the switch table, in the sentence above it and in the player's list.
- **1.17.3** [V code, offline on real maps; not seen in game].
  - *Bait:* live (1.17.1, `s10_9_bait`) he stayed behind cover: his plan gave 1.2 points, cover 20. Now `Planner.Lure` looks for his stage (`Stage`): tiles in the view of one or two men, 8 tiles or more from every man, from which the time units of one turn also bring him out of everybody's line. No such tile = the plan is not drawn, or ends ("no place to show himself"). `capBait` (45) replaces `capAttack` and `capRetreat` for him alone. On the stage he only takes a shot that leaves the time units for the way back, or one that kills (`Steer.BackFirst`).
  - *Where a man looks* is known only while one of them has him in sight (his real field of view, as `EnemyLOSLayer` uses it); else walls alone count, and he may be looking elsewhere.
  - *Under fire:* such a group no longer waits because two others are fighting; without any other plan it goes out of sight ("under fire").
  - *Time limit for the planning* 100 ms. No search for a way is done twice; 80 aliens and 16 men on a real map take 6 ms on average offline.
  - *Offline check on real maps* (`Shows`, `Strikes` in `Tests.cs`): `python -B boards.py OUTDIR` turns the saves of the harness into maps, `XO_BOARDS=OUTDIR` switches the checks on; without it they are skipped, and the output says so. The cover formula gives the numbers of the live log. Baits in sight in 1373 of 1373 ambushes, gone again in 1362; with the old weight 3 of 1373. When nobody had the man in sight, he really looked there in 395 of 808. Strikes: 329 of 488 got behind him within seven rounds, 7 with the game's points alone. The check uses the planner's own lines of sight, so it proves the choice of tiles, not what the game shows: that is `xo_land? noticed` (our man has had the bait in his view).
  - *Standing still:* guarding a place counts as waiting again; allowed are 5 such cases of more than four rounds in 2000 missions, none longer than 7 (measured with 1.17.5: three, the longest 6 rounds, looked at one by one and harmless).
- **1.17.4** [V code, offline tests; not seen in game].
  - *Unseen sniper:* a group that is hit while it holds quiet starts its wait anew (`memory.Quiet` = 1). Before, it came out every other round and was hit again. Offline (`Sniper`, he hits whenever they are not hiding): hits in 27 % of the rounds instead of 37 %. Searching towards him or leaving his line is not done: the planner does not know where a shot came from.
  - *Time limit for the planning* 250 ms.
- **1.17.5** [V code, offline on real maps; not seen in game].
  - *Who hides does not shoot* (`Rules.HoldsFire`, live fault of 1.17.4 in `s10_9_bait` and `s10_10_rear`): `DecisionLayer.DetermineMood` gives everybody who has seen a man lately and has not attacked yet the mood `attack`, where a tile to shoot from is worth 20 points. The hook `Steer.Mood` turns that into `retreat` for the hidden ones of an ambush, for a raider until he is behind them, and for the bait once he has shown himself; `Steer.Shots` takes their shots away too, also at every step on the way.
  - *Exceptions:* a shot that kills with `keepShot` or more; who has been hit since the last turn; a man within 6 tiles. The bait goes back even when hit: that is his defence. What does no damage by itself (mind control, beacon) stays allowed, as everywhere. `holdFire` 0 in `tactics.json` switches it off.
  - *The way back* is looked for when he turns round (`Planner.Turn`), with the walls as they stand then: in the live run the shots of the others had opened his hiding place. After a shot he keeps 4 time units more, without which the game walks nowhere.
  - *Who stood at the corner from the start is not coming* (`WayIn.From`): he has to have moved two tiles.
  - *Offline check:* `Tests/GameTurn.cs` plays a turn as the game does (mood, points of both moods, stopping on the way for a shot, attack, second decision). With `holdFire` 0 it shows the live faults: 2941 early shots in 1366 ambushes, 996 of 1361 baits back, 1170 shots from the front, 46 of 488 strikes behind him. With it: 0, 1357 of 1366, 0, 278 of 488. Not in it: hits, reaction fire, walls shot away, shots that kill.
- **1.17.6:** the limit for steering is wide now (see *Time* under 1.15.0). Live, the first decision of a mission took 98.6 ms of steering against 62 allowed, because it also compiles the code, and the whole turn became vanilla.
- **1.17.7** [V code, offline on real maps; not seen in game], from the first long comparison (`player_xo_stream.log`).
  - *Who runs away never comes nearer* (`Bias`, role Runner): a tile nearer than his place at the start of the turn to any man known this round or the last (within 30 tiles) loses 100 points, the only case in which a plan takes points away. Else he gains for distance to the nearest man, for being out of sight and for the way to the others. He holds his fire with the exceptions of the raiders (since 1.17.18 without them, see there); on a tile nearer to somebody he passes he does not stop even when hit, except for a shot that kills. `Order.Flees` is false when no way within one turn leads at least 3 tiles away (`Land.Costs`): then he stays in cover and shoots; the trace says `(no way out)`.
  - *Own ship:* the game's layer `Ships` (+12.5 inside the alien ship, mood `retreat`) is taken back for everybody with an order except role Free. Trace: `Ships taken back`. The malus for our ship stays.
  - *Flank = where the man really looks* (`Enemy.Front`, `Decision.Looks`), only for a man they have in sight, read again before every decision; without it still the angle from the pinners. In the live run a flanker stood 67 to 105 degrees off the pinners' line in 4 of 6 rounds (the other two were the way there) and did not shoot too early: but he made only 3 of the shots, and the share is counted against where the man looks, which the plan did not know. Shooters of Poke get up to 40 % of their tile value for the same angle, and a flanker's preferred target is the man he goes round.
  - *A flank goes on with one dead* (before: any loss ended it, so none in the crash lasted over three rounds): it fails when half of the group, all flankers or all pinners are out.
  - *Coming nearer* (`Decision.Closer`, `Memory.Since`): from the third round in which the side knows of somebody, a group farther than 30 tiles that holds quiet moves up unseen to 28 tiles, and may go on doing so past `holdRounds`. There it waits like before; only two groups at a time go in, that rule is unchanged. Cover nearer than 22 tiles: see 1.17.8.
  - *Rush:* the majority of three to two counts the men within 12 tiles of the nearest one, not all within 30. *Strike at the rear:* a group already within 20 tiles is itself one of the two and may be sent round; before, two groups in the fight kept the plan from everybody.
  - *Offline checks:* `Runs` (runners on eleven maps) and `Sides` (five aliens against 1, 6 and 16 men, standing or turning to who shot, with plans and without). `XO_FIGHTS` sets the places per map for `Sides`.
- **1.17.8** [V code, offline on real maps; not seen in game], from the review of 1.17.7.
  - *Only two groups go in* (`Bias.Of`, role Watcher in HoldQuiet): no points were not enough, the game pays up to 20 for cover. Who waits farther than 20 tiles from every known man loses 20 points on a tile that is nearer than now and inside 22 tiles. A waiting group may still come within reach of one that fights and join it (`linkTiles`); then there are still two.
  - *Own ship* (`Unit.Home`, `Decision.AtHome`): a group with at least half of its members inside the alien ship (region `king_of_the_hill`, the one `ShipInteriorLayer` uses) never gets `Closer`, and while it holds quiet it keeps the ship bonus. Every other drawn plan may lead it out, and so may the patrol of the game. Trace: `in their ship`.
  - *Way out* (`Planner.WayOut`): the search stops at the first tile that will do, costs 45 time units at most, and all runners of a turn together look at about 8000 tiles; above that nobody is asked and he counts as one with a way out.
  - *Fire and gas* (`Order.Burns`): a runner who stands in it loses only 40 points for a tile nearer to a man, against 80 of the game for the hazard, and this for the whole turn, so that he does not go back in.
  - *Offline tests in parts:* `XO_ONLY` = `rules`, `maps`, `sides` or `missions`, as separate processes beside each other; without it everything runs. New checks: `Fires`, `Third`, `Fleeing`.
- **1.17.18** [V code, offline on real maps; not seen in game], from the first live FallBack (`s10_13_fallback` on `_xo_slice10y`).
  - *Who falls back goes* (`Rules.HoldsFire`, role Runner with a way out): up to 1.17.17 a runner who was hit or had a man within 6 tiles was allowed to fight, like the raiders. That is most of a group that has just lost half its men. Live, in both parts of the run, two men at 5.4 to 5.8 tiles did so: one stood and shot, two took a step in the mood `attack`, were then farther than 6 tiles, held their fire and stood there with their time units. Now only a shot that kills stops him. Without a way out he stays and shoots as before.
  - *Who does not get away shoots after all* (`Steer.Attacks`, `_stuck`; `Rules.GotAway`: one tile farther from the nearest man than where his turn began, the measure of `Bias`). The game attacks after a pick that leaves him where he is and after a walk to its end, without another pick [V code], so that is asked as the attack begins and is valid until his next pick. Not after a walk stopped on the way (`_cut`), nor when he has stayed for a shot that kills (`_holding`).
  - Up to the second build of 1.17.18 it was asked in `Steer.Picked` and only for the tile he began on (review): after a shot that kills from there he counted as stuck and could shoot on instead of going, and who had only shifted a tile (a friend in the way, or `LOOKS` used up) stood in sight without a shot.
  - Offline (`Runs`), of 1800 who were in sight 1738 are out of it afterwards, before 1142; shots of those who leave 0, before 611. No points changed.
  - *Only who stands counts* (`Steer.HoldsFire`): the men within 6 tiles came from `VisibleCombatants`, in which the game leaves bodies [V code `CalculateCombatantsVisibleFor`; fits #8417 in round 3 of the run], and from the list of the turn's start, in which a man shot down in the same turn stayed. Flankers, raiders and hidden ones near a dead or unconscious man gave up holding their fire. Now both ask `IsCombatantConscious` (`Steer.Standing`); the second list also decides whether a bait is in sight and which way back it has.
  - Checked with the game's own units in `src/AiSpeed/Tests` (`Faults`): a man 3 tiles away dead, unconscious, standing, for flanker, raider, hidden and runner. 1.17.17 fails all four roles, the first build of 1.17.18 the first three.
  - Measured in the model (`XO_ONLY=bodies`, 202 fights of five aliens against six men who stand still, eight bodies between them): 40.2 -> 39.3 shots a fight, from the side or rear 44.7 % both. Per turn that begins near a body: flanker 1.13 -> 0.91 shots, hidden 0.20 -> 0.01; raider (only that plan) 0.36 -> 0.04.
  - *Other readers, looked through, right as they are:* units and known enemies of the planning (group strength, search, who is alone; `GetKnownEnemies` asks for conscious ones), the shared target (`Aim`), `CalcKnownEnemies` for the shot that kills, `TacticsSystem.Down` (means the fallen). *Left alone:* `Decision.Men` keeps the men of the turn's start for the points of tiles; `Steer.Notice` and `TacticsFight.cs` only count for the checks.
- **1.17.10** [V code, offline; not seen in game], from the review of 1.17.9.
  - *Gas:* a quiet watcher with an environment effect on his tile decides again (`Steer.Needed` asks the board; the hazard layer is that of the last alien who decided, and stun gas is no hit).
  - *Teleporters:* `aispeed` part `noHazard` leaves the search to the game when a teleporter lies in the square he could walk: it costs nothing and leads out of it. `xo_ais_check` now also counts a tile only one of the two has reached, if he can pay for the way (`TUCostLayer`); before, it left all of them out.
  - *Flanker:* whom the pick leaves on his tile no longer holds his fire (`Steer.Picked`).
  - All three in `src/AiSpeed/Tests` on a small board with the game's own world (`Faults`); `XO_DLL=<other build>` tests another one: 1.17.9 fails four of the checks.
- **1.17.9** [V code, offline on real maps; not seen in game], from the live log of 1.17.8 (`s10_12_again`).
  - *Round a man by the way, not by the angle* (`Planner.Round`, `Order.Left`, `Rules.GoesRound`): before the plan is taken it looks for places 6 to 18 tiles from the man, 60 degrees or more from where he looks, in line with him. Flankers are only those who have at least half of their time units and can be at one with time units left for a shot: in this turn if they have the man in line now, else within two. No such place (a man inside a plane) = no flank. On his way a flanker holds his fire (only a man within 6 tiles is an exception), because the game pays 15 and more for a shot from the front. `Order.Left` = time units still to go from each tile; points with the cap of the bait (45).
  - *It ends:* two rounds in a row without one beside him (`Held.Vain`), or no way any more after such a round: another plan, `no way round him`, and no second flank of these units for four rounds. The pinners shoot at the man who is gone round, not at another one who is hurt.
  - *Three on one man* (`Steer.Strikes`, `Rules.Spent`): every attack of a turn is written down by man and attacker. After three others he is no longer the shared man, and his value for the next one is x 0.6: another man in reach is taken, him only if there is none. Machines are left out. Real damage needs no count: the attacks of a turn come one after the other, and who is down is out.
  - *Less thinking:* no tile decision without time units for a step, for two steps after an attack, and for a watcher in his second round who is unseen and not hit (`Steer.Needed`, trace `decisions spared`). `aispeed` part `noHazard`: no search for ways through fire and smoke where there is none within the distance he could walk.
  - *Groups:* two who were in one group last turn stay linked up to 1.5 x `linkTiles`.
  - *Two views* (`Terrain.Line`, bait of `s10_9_bait` on 10q): our own straight line said "hidden" for up to 15 % of the tiles (11 % on average on the town maps) that a man does see, because the game looks round corners and is content when one of the two sees the other; the other way round never. `Line` now asks the game's `LineOfSight.CanSee` (2 microseconds, only the board); `Tests/Boards.cs` has the same rule. `Planner.Lure` also asks what the game says they have in view now, as the points on the way back do.
  - *Way back of the bait* (`Bias.Of`, role Bait after he was seen): an attack that is possible from a hidden tile no longer rules it out (it may be a grenade). No tile out of every line: one nobody looks at now, else cover farther from them. Trace: `way back: N tiles, .. in somebody's line, .. seen now, .. with an attack, .. good`.
  - *Where the time of a hidden move goes:* not into its steps. The game gives steps nobody sees no time at all (`MovementAct.ShouldSkip`, then `invisible` in `MoveAnimationAct`): in the live log a move of 13 tiles takes as long as one of 3, about 0.3 to 0.6 s each. The trace now splits it: `moving 12.7 s (unseen .. s in .. frames, longest .. ms)`. Few long frames = computing, many short ones = the game waits.
  - *Reading `TURN INFO` of the harness:* it plays turns at speed 3 and multiplies by 3, computing too, and counts the frame of a decision as "moving". For the player at x3 the real time is a third. And `fastturns` keeps its hands off there, because the speed is somebody else's: it is tested only with `policy speed 1` (`s9_1_fastturns`).
  - *Aliens who stay in their ship* (Battleship, 26 of 38 in three turns): by the code a group with a known man (seen by any alien in this round or the last) within 20 tiles gets a plan, whatever walls or floors are between; the rule of two groups (`PARTIES`) counts only beyond 20 tiles. A man nobody has seen is not known. In the ship of the cruiser 11 of 25 are bound by tasks of the game (`bound: objective`). No trace of the Battleship yet.
  - *Speed stays x3:* hidden steps already take no time and thinking does not get shorter, so x5 would save less than 2/5 of the hidden time.
  - *Model:* in the live log the men look one way and turn to whoever shoots; the old model let them look anywhere, where two of three shots come from the side by chance.
- `Plan/` knows no game types and is tested by a program of its own: in `src/Tactics/Tests`, `dotnet build -c Release -p:Out=<temp folder>`, then `<temp folder>/bin/TacticsTests.exe ../../../assembly/common/tactics.json`. A second argument `fail` plants a fault that must be found. Delete `Tests/obj` afterwards. `XoOverhaul.csproj` leaves the folder out.
- Own dice, seeded by round, units and places: the game's rolls stay the same with the module on or off.
- **Trace** (`"trace": true` in `tactics.json`): log lines `[xo] tactics r<round> ...` per group, per unit and per turn.
- **Never write into `AILayerFunctions()` of a unit:** units of one template share the inner dictionary, and it is saved.
- `TacticsCommands.cs` (harness only) sets two more hooks, on `CalculateValues` and `GCAISystem.GetUnits`, to prove the way in. Tests: `s10_1_door`, `s10_2_trace` (both for 1.13.0, where the module only watched; with later code first `xo_tac_plans none`), `s10_4_plans`, `s10_6_door2`, `s10_5a` to `c`, `s10_7_rush`, `s10_8_quiet`, `s10_9_bait`, `s10_10_rear` (counters and volleys in `TacticsFight.cs`, harness only). Comparison of off and on: twelve scripts `s10_11_*`, then `python src/Tactics/Tests/table.py <logs>`.

## Faster thinking (`src/AiSpeed`, switch `aispeed`, on by default since 1.10.19) [V code, offline proof on real maps, runs in game 2026-12-24]

- The game counts for every unit again how many cells each tile of the map sees (about 0.1 s). That depends on the walls of the ground floor only, so the counts are kept; each call compares all walls and drops the tiles within 32 slots of a change.
- **From 1.16.2 on also** (`aispeed.json` switches each part, `Part.cs` clocks, compares and falls back):
  - *distance:* steps to the nearest enemy, friend and to the unit itself (`EnemyDistance`, `ArmedEnemyDistance`, `AlliesNotMeDistance`, `AllyDistance`, `UnitDistance`). Every step costs 1, so a plain queue gives the same numbers. Offline 0.5 ms instead of 20.
  - *hazardPath:* the search stays the game's; only its lookup in a growing list is a dictionary now. Offline 17 ms instead of 136 for 6000 places.
  - *Left alone:* `TUCost`, `TUCostToCover` and the search in `HazardPath` depend on the order in which the game's path search visits places, and start from another tile after each walk; `Attack` weighs real shots for each tile. Neither can be proved equal without the game.
- The values must stay the game's own: `python mods/_xo_next/src/AiSpeed/Tests/run.py` after every change (half a minute; `sight` or `steps` plants a fault). In the game: `xo_ais_check on`, `xo_ais? differ == 0`. Test: `s10_3_aispeed`.
- Every AI unit profits, not only aliens. After an exception the game computes for itself.

## Fast alien turns (`src/FastTurns`, switch `fastturns`, on by default since 1.10.19) [V code]

- x3 only while the UI state is `EnemyPlayingScreenBlocked` ("hidden movement"). Normal again when something is seen, for 3 s after a death, during reaction fire and 1.5 s after it, at the end of the phase and of the mission, and on loading (`Keeper` also notices a mission that stopped asking).
- **Screen state (`src/ScreenState.cs`, code 1.12.3):** while a mission or a save loads, the state component of the UI systems is gone and `StateMachine.State` throws. Frame handlers ask `TryState`; without a state the speed is normal. Used by `FastTurnsSystem`, `SkillChoiceSystem` and the test helper `SpeedWatch`, which crashed the game on `_xo_slice9` (2026-12-23).
- `Speed` is the only place that writes `Time.timeScale`; the game itself never does. Any speed other than 1 belongs to somebody else and is left alone for that phase.
- A logged exception, also one at normal speed, and the end of the mission keep it slow until the next phase, an error of our own for the session.
- Animations and waits get shorter, the AI's computing time does not. Gain not measured yet: `xo_fastlog`. Tests: `s9_1_fastturns`, `s9_2_oldpages`, commands in `src/FinishCommands.cs`.

## Squad move (`src/SquadMove`, switch `squadmove`, slice 11 A) [offline tests, live scripts 2026-12-24]

Shift + click and `G` choose, two clicks send. `SquadSigns.cs` draws the planned tiles with the portrait numbers. Rules, dependency map, game facts, tests: `docs/design/slice-11-handoff/squadmove.md`.

## Spawn order

- `SpawnActorsForPlayer` puts the units on a stack: last listed spawns first, and whoever finds no place is skipped with a hidden warning. Crews list the commander first, so he was the first to be dropped.
- For every player but Xenonauts, critical units (targets Commander, CommanderNoncom, VIP, Rescuee, Spawner*; ranks commander, leader, archon, vip) move to the end of the list. Otherwise the order is unchanged. Reinforcements use the same method.
- Side effect: critical units also choose their region first.
- One log line when units were skipped.

## Big squads

Seats: Skyhawk 16, Dragonfly 20, Pegasus 24.

- **Wreck site:** the master team (`masters/strike_teams/default`, 16 seats) is not touched. Only the team of this one mission gets extra seat entities, made the way `GenerateStrikeTeamSlots` does it. It lives inside the mission and is deleted with it. The seat count is read from the template and the created team, not fixed in code. Extra seats reuse the position of an existing seat; nothing reads positions there. If seating fails, the soldier goes straight home unhurt with his gear on.
- **A dropship that meets a UFO (1.17.14)** [V code, offline with the game's own functions; the wreck afterwards not seen in game]. The plain game has no air battle for it: `AirCombatMission.StartAirCombat` writes the result itself (`SimulateUFOInterceptsDropship`: UFO wins, dropship at 0), for "Commence Attack" and "Autoresolve" alike. That result lacks what a battle brings along, and three places of the game read it and throw: `StrategyAchievementSystem.ProcessACAchievements` (kills of the dropship, health of the UFO; only after "Autoresolve"), `CombatMission.ApplyCampaignModifications` (both buttons; live: `n4_wreck` on `_xo_slice10u`) and, much later, the statistics at the end of the campaign (`GameOverStatsElement`, health of the UFO in the mission history). Our postfix fills the gaps where the result is made: an empty campaign change, the UFO's health and everybody's history as they are. (1.17.12 only skipped the second place, so "Autoresolve" still crashed.) No data of ours is involved.
  - *Who gets there:* no hunter. `AirSuperiorityMission.IsValidTarget` refuses every squadron with a dropship, and no other UFO is aggressive. But the player can: send a dropship at a UFO (launch window, or "select new target" in the air) and, within 13 units of it and before the next 10 minute step of the clock, click the dropship: `CanEngageInAirCombat` does not ask what kind of aircraft it is. In a narrower case also at a base attack (`RetaliationMission.OnCheckForInterceptors`).
  - *Afterwards:* a wreck for one day, then crew and cargo come home, for all three dropships. In the plain game only for the Skyhawk: `OnXenonautAircraftCrashed` asks `AircraftMeta().Is(GenerateWreckageSite)`, and `Is` means exactly equal. The Dragonfly has no such flag, and the Pegasus has two more beside it, so their crews were killed. We add the flag to the Dragonfly (`dropship_tier2.patch`, beside `CanBeReplaced`) and our transpiler turns that one `Is` into `Overlaps` ("has it"), as the game asks for UFOs. No fighter has the flag, so nothing changes for them. Data alone would not do: the flag would have to stand alone, then the Dragonfly could no longer be replaced, and the Pegasus would lose `CanTargetENDGAME`, which the last mission needs.
  - *Old saves:* a Dragonfly already built should get the flag, as unchanged components are taken from the template at load (36 saves read, none with a Dragonfly).
  - *Check:* `Wreck` in `src/AiSpeed/Tests`: the game's own result through all steps that read it, for a dropship and a UFO, with both buttons, and the crews; 1.17.13 and older fail it.
- **The crew's gear (1.17.15)** [V code, offline on the engine's own change queue; the loss seen in game (`n4_wreck` on `_xo_slice10v`: 4 laser rifles and 4 laser shotguns gone), the repair not yet]. A bug of the plain game, for every dropship:
  - *At the crash:* `OnXenonautAircraftCrashed` runs inside a change of the aircraft, where every change waits its turn. `UnAssignActorFromStrikeTeam` queues "the gun goes into the cargo" and then "delete what the man carries", so the gun is deleted and `RecoveredCargo` is empty. For the Skyhawk `DisbandAircraft` does the same a second time.
  - *In the wreck:* the men get new gear from the stores by their loadout, and most of them twice (the wreck's cargo held 19 sets for 20 men).
  - *At home:* the wreck's cargo goes to the stores first; then the men put their gear into that cargo, and it is deleted with the wreck's team. So spare guns from the stores were lost too.
  - *Ours:* the gear stays on the men (`populateLoadoutInventory` false at the crash and in the wreck), and at home they put it into the stores as every man does who leaves a dropship. Nothing is taken from the stores in between. Other uses of the two methods are untouched.
- **The finished flight of a lost dropship (1.17.15)** [V code, offline; the leftover seen in a real save]. The log had "Exception cleaning up: .. Squadron" once per wreck. The aircraft leaves its squadron at the crash, `SquadronMembers()` is null, and `RemoveRecoverableParticipantsFromSquadron` throws, but only if the dropship was on its way to a ground mission. The squadron is still deleted, UFO and dropship keep no link, but the next effect (`CleanupMission`) never runs: a cancelled "Move To Target" mission with its activity (about 10 KB) stayed in every later save. Plain game code. Our prefix skips a squadron without aircraft. Leftovers in older saves stay there and do nothing.
- **Vanilla bug at the wreck:** `CrewRecoveryPhase` calculates damage for every survivor but never puts it in its result list. So nobody is hurt or killed by the crash, the crew list in the report is always empty, and the log shows "No CombatantModification found for Actor" for each soldier. They still return to the base (`ProcessOutcomeEffects`). We leave this as it is.
- **Deployment:** the dropship region takes up to 99 soldiers, but only while one of its own tiles is free. A seat outside the region uses no tile. If the player moves soldiers around, an outside seat can come last, and that soldier would be skipped. His gear would be lost, and `GroundMissionResultAllElement` would throw (`dictionary[guid]`). Outside seats now spawn first. This also covers the bigger teleporter teams.
- The game does not check walls at a seat position. Every seat must be on open floor; code cannot fix a bad cell.
- **Rescued soldiers without a seat:** vanilla hires them, then `EVACPhase` marks everybody above the seat count as missing. Our prefix sends exactly those without a seat to `Available` at the base first, and the original skips them. Their gear is in the stores, as for any soldier at the base. The Assign button in the launch dialog still swaps rescued soldiers in for your own, who stay at the base.
- **Launch warning:** both dialogs use one text (`DIALOG_DROPSHIP_RECOVERABLE_MESSAGE`). We replace it for English only. The mission briefing still says "you can only recover soldiers if you have sufficient space"; it is a content file and unchanged.

Checked and fine, no change needed:

| Place | Why |
|---|---|
| base defence, teleporters (`CustomStrikeTeam.SetTargetGeoBaseAndAssignActors`) | fills only the seats of that team; the rest stay at the base |
| cancel (`TryClearTargetGeoBaseAndUnAssignActors`) | restores the remembered dropship seats |
| return from a mission (`EVACPhase`) | uses the seat count of the team that flew |
| disband, relocate, recovery, starting soldiers | loops over all seats |
| hotkeys | soldiers above the last bound key just have no key |

Known limits:

- Base defence uses at most 16 soldiers.

## Combat droid: ids the code relies on (slice 4)

| What | Value |
|---|---|
| ArmorID | `xo_droid` (add to `data/groundcombat/enums/armor_identifiers.patch`) |
| rank | `xo_droid` (add to `data/common/enums/ranks.json` by patch) |
| GC armour | `template/groundcombat/item/armour/mechanical/xenonaut/xo_droid.json`, Parent `masters/item/armour/armour_mechanical.json` (not `_mars`: that one asks for rank `mars`). Another plate for a later MK is a child of this file without an ArmorID of its own, so the fallback reaches it |
| GC actor, all MKs | `template/groundcombat/actor/combatant/mechanical/xenonaut/xo_droid/default.json`; found by species / group / rank. Must set `Rank`, its master says `mars` |
| ST actors | `template/strategy/actor/combatant/mechanical/xenonauts/xo_droid_mk<n>.json`; health, TU and rank are copied from here into the mission |

## MAG, Pulse, alien and vehicle guns (generated by `tools/xo_gen.py`)

- `xo_{mag,pulse}_<class>_mk<n>`: GC Parent = `gauss_*` / `laser_*` (SMG: `ballistic_smg`), clip Parent = that line's clip, project gate = `xo_{mag,pulse}_tech[_advanced|_ultimate]`.
- `alien_{matergy,wave}_*`: GC gun -> `RecoveredItems` -> ST `alien_{matergy,wave}_weapon` (no Junk flag). The ST twin of each gun exists for the crew loadouts.
- Captured guns become cores: `xo_strip_matergy` -> `xo_core_ballistic`, `xo_strip_wave` -> `xo_core_energy`, 2 guns each, gate `xo_division_tech` + one gun owned.
- `xo_vehicle_*`: vanilla vehicle gun projects are one-time and convert a fixed list of older guns. Order: laser -> MAG -> Pulse (autorifle only) -> gauss -> plasma. The four vanilla gauss and plasma projects are patched to convert our guns too, otherwise a MARS with a MAG gun could never be upgraded.

## Buzzard and Direwolf (slice 3, written by hand, not verified in game)

- Chain: research `xo_armour_{buzzard,direwolf}` (tree tool) -> engineering project of the same name -> ST `item/armour/human/xenonaut/xo_*` <-> GC twin (same path) -> `RecoveredItems` back to ST. ArmorID `warden` / `guardian` decides body, paperdoll, corpse and modules. Kit: `kit_layouts.json` light / medium.
- Buzzard's project also puts one vanilla `warden^jetpack` module in the stores, because the `_jetpack` body only shows with the module fitted. The pack is a separate item: it fits a Warden too. `armour_module_jetpack` later makes the stock unlimited.
- Buzzard: `Modifiers` +6 on `UnmodifiedTimeUnits` (form of the Vanguard). Direwolf: +15 on `Strength` (form of `module_strength_tier1`); this also adds 1-2 tiles of throwing range and slows Strength training, which needs a load near capacity.
- **Jetpacks for Jackal and Fox:** `armour_module_jetpack.patch` adds `tactical^jetpack` (vanilla forgot it in the direct grant) and our `combat^jetpack` (copy of the tactical one, ArmorID `combat`). The `combat_jetpack` bodies were compared with `warden_jetpack` and rendered with `art/xo_slice3_check/src`: sound, flame on both.
- **Unlimited stock:** `DeltaItem` caps "stack + infinity" at `float.MaxValue`, so a base that already holds a single pack would show 3.4E38 pieces. A postfix (`src/CatchUp/LateGrants.cs`) makes it unlimited.
- **Campaigns that finished the jetpack project before:** `LateGrants.TopUp` gives every base the two packs when the strategy screen appears (load, return from a mission). Repeating it changes nothing.
- Heavy Armour is not the same everywhere: Warden and Tactical +6 HP, Guardian x1.5, all accuracy x0.9.

## Alphawolf, Ripper and Hardened Plates (slice 4, written by hand, not verified in game)

- `xo_alphawolf` GC < `masters/item/armour/armour_xenonaut`, ArmorID `guardian`, so it takes the Guardian modules and the jetpack rules of Direwolf. HP 30, APR 20, Strength +20.
- `xo_ripper` GC < the same master, ArmorID `colossus`. It copies the Colossus modifiers, material and resistances; only HP (40) and the `TUCost.Firearm.lmg.*` factor (0.65 instead of 0.8) differ. The pattern covers our heavy, minigun and cannon guns, because all descend from `ballistic_lmg`.
- `xo_ripper` is deliberately no child of `colossus.json`, so the vanilla upgrade to Colossus v2 does not touch it. Its ST item carries copies of `InventorySlotAddEffects` and `InventorySlotRemoveEffects` (fists in the Secondary slot, locked).
- ArmorID `colossus` bars Heavy Armour, the jetpack and every belt insert. Only the Automed module fits.
- `module_insert_tier4` is patched, not copied: own name and text, transferable, not sellable. Built one at a time by `xo_hardened_plates`; nothing in vanilla grants any insert.
- `alloys_hardened` is scarce: 10 from `xo_alloy_hardening`, then 1 per crash site entry of Abductor, Harvester, Cruiser and Battleship. Alphawolf and the plates cost 1 each.
- Open: the insert changes the armour through a `RetargetedModifier`, which only the four vanilla inserts use. `RandomEntitySelector` throws when the Armour slot is empty. With the Guardian's Heavy Armour (x1.5) the order decides between 57 and 63 HP on an Alphawolf, so the armory may show another number than the mission.

## Devastator, Sentinel line and Mind Shield MK2 (slice 5, written by hand, not verified in game)

- `xo_devastator` GC < `masters/item/armour/armour_xenonaut`, ArmorID `colossus`, so it keeps the Automed and all Colossus bars (as Ripper). Modifiers, material and resistances are copies of `colossus.json`; the ST item copies its two slot effects. No child of `colossus.json`: the v2 upgrade does not touch it.
- Penetration reduction 60 cancels the Dark guns (60). With 95 armour alone and the Colossus value of 20 it would last 1.7 Dark LMG bursts against 1.5 for a Colossus v2; with 60 it lasts 2.7.
- `xo_sentinel`, `xo_warder`, `xo_paragon` GC < the same master, ArmorID `exosuit`, with copies of the Vanguard's material, gas resistance and TU modifier.
- Jetpack, Sentinel Helmet and Heavy Armour fit together [V data and code]: the `Modules` slot has no grid and no count, each module asks only for `exosuit` and a human, and the module ids differ (`jetpack`, `visor`, `extra_armour`). The helmet does not change the body prefab, so it stays `exosuit_extra_armour_jetpack`.
- `exosuit_sentinel_helmet` was never granted in vanilla and took 20 HP from the soldier. The patch removes that modifier. The helmet also fits the vanilla Vanguard.
- Paragon: the Automed's `Regenerate HP` and the flag `PsionicInvulnerable` sit in the armour's own `Modifiers`. Vanilla gives the flag only to machines, never through an item: test it in game. Mind Shield MK2 uses the same flag and costs one `corpse_xo_psion_master` each, so that the number of immune soldiers stays small.

## Trauma kit, paid items, MARS parts and MARS plating (slice 3, written by hand, not verified in game)

**Depends on**
- `xo_trauma_kit` GC < `medikit` < `masters/item/healing`; ST < `masters/items/equipment`. `xo_gas_filter` GC < `module_rebreather` < `masters/item/inventory_module`; ST < `inventory_module_unlimitedqty`. Icons: `art/xo_slice3_items/draw_icons.py`.
- One engineering project per piece (three per run for the single-use grenades `xo_grenade_stungas` and `xo_grenade_proximity`), all Repeatable and Stackable: project id -> item (gate research)
  `xo_trauma_kit` (`xo_trauma_kit`), `xo_gas_filter` (`xo_toxin_samples`), `xo_grenade_stungas` (`xo_stun_gas`), `xo_mind_shield` (`xo_caller_study`), `xo_grenade_proximity` (`xo_alenium_charges`), `xo_vehicle_lmg_laser` (`vehicle_mars` + `weapon_lasers`), `xo_vehicle_lmg_gauss` (`vehicle_mars` + `weapon_gauss`), `xo_vehicle_rangefinder_advanced` (`vehicle_mars` + `xo_ballistics_lab`).
- The mine needs `src/Mines`; without that module it goes off on landing. Damage 50 -> 70, armour wear 0 -> 3, suppression 0 -> 35: two tiles away (the trigger distance) it does 54, a little more than an alenium grenade in the centre (50).
- No project for the Rebreather and the MARS smoke launcher: a new campaign owns both without limit (`GeoBaseSystem.CreatePrototypeGeoBase`). The Gas Filter is the smaller, lighter Rebreather.
- The LMG projects also set the ammo to unlimited in every base and in the requisition for later bases. Each further LMG adds one more requisition entry, so a later base holds several unlimited stacks; ammo is hidden in armory, sale and transfer, so nobody sees them [V code].

**Where the numbers live**
- `patches/xo_vehicle_lmg_{laser,gauss}.patch` run before the generated `template/.../vehicle_lmg_*.patch` (order of lower-case paths) and touch other fields. Never put a field into both. Fire modes and suppression stay in `balance/weapons.csv`.
- Firefight rows now also take `damage` and `armour_pen`; the gauss cannon (110) and gauss LMG (42 / 10) use them, so `firefight-table` shows the real values.
- Limit used: at 15 tiles against 20 armour, a main gun with the best rangefinder stays below 1.5 x the best Heavy weapon of that time.

**MARS plating**
- Per hit: damage x location (0.5 to 1.5) x range -> minus resistance % -> minus (armour - penetration). Armour then wears off. EMP goes straight to HP and ignores both.
- Kinetic / energy resistance: MARS steel 70/40, alloy 72/72, ceramite 79/79, shielded 82/82; ARES steel 78/55, alloy 82/82, ceramite 87/87, shielded 89/89 (about 1.5 x the attackers of a MARS). Thermal stays 0, so grenades and rockets keep their full effect. HP stays 100.
- Plating is built from its template at mission start, so a running campaign gets the change. A mission saved half-way may keep the old values [?].
- `alien_wave_rifle` EMP is 12. EMP only counts against units with the `EMPVulnerable` flag (vehicles, sentries, Androns, drones); against infantry nothing changed.

**Medic code (`src/Medic/TraumaKitModule.cs`)**: prefix on `DamageSystem.AdjustHpStunAndBleed`, postfix on `MedikitCrosshairBehaviour.Setup`. The game has no heal amount in its data. While the module is off, see the module table.

## Risks

- **A save needs the mod from its first save on.** On load, `CommonSerializationSystem.EnsureDiscoveredAssetTemplatesAreLoaded` loads every template the save refers to. One missing file rejects the whole load. So disabling the mod breaks the save, and so does **renaming or deleting any template we have shipped**. The game warns about a missing mod (`CheckSaveCompat`), but not about a missing file.
  - Rule: never rename or delete a shipped template; empty it or make it unreachable instead.
  - Possible way out, untested: `MovedAssetRedirector` reads old-to-new paths from `text/common/moved_asset_maps/*.txt` (vanilla has `3.0.4.txt`), and that directory may also be read from mods.
- The portrait tooltip finds its text component by name in the prefab. If the name differs, only the tooltip is missing.
- The lines "Awards" and "Mutations" are inserted by reading the tooltip text line by line.
- `ReloadWeaponAct._weapon` and `_ammo` are private fields. Renamed in an update: the reload button goes back to vanilla, and Lock and Load is no longer offered.
- `get_FullCost` is about 26 bytes of IL. If the JIT inlined it, the button would show the plain cost while our price is charged.
- The dialog is English only and its title may be cut off for long names; the text repeats the name.
- `StaticLocalization.TranslateAsTerm` is tiny. If the JIT inlined it into a dialog, that dialog keeps the vanilla warning; the rescue itself does not depend on it.

## Slice 4 items: droids, airframes, Fuel Pod, EMP grenade, serums (item agent)

Ids, gates, costs and missing pictures: `docs/design/slice-4-handoff/items.md`.

**Droid, what hangs on what**
- `projects/engineering/xo_droid_mk1` -> gives shell and gun to the building base, ammo to all bases and to later ones, then recruits `actor/.../xenonauts/xo_droid_mk1`.
- The actor -> `loadout_profiles/xo_droid_mk1` -> `loadout/combatant/mechanical^xenonaut^default^xo_droid_mk1` -> takes shell, gun and ammo from the base stores. So the kit must be delivered before the recruit effect; the order in the project matters.
- Ground combat: `actor/combatant/mechanical/xenonaut/xo_droid/default` (one for both models) -> wreck `corpse_xo_droid` -> `wreckage_xo_droid` -> rebuild projects.
- Rank `xo_droid` keeps MARS guns off the droid and droid guns off everybody else. Rank and ArmorID are added by `patches/xo_droid_ranks.patch` and `patches/xo_droid_armor_identifiers.patch`.

**Droid numbers** (one turn, 15 tiles, armour 0 / 20, `xo_gen.py` firefight model; offline, not measured in game)
- MARS with the gauss machinegun: 217 / 187.
- MK1 with the ballistic gun: 125 / 116 (goal 130 / 112). MK2 with gauss: 172 / 155, with laser: 174 / 152 (goal 174 / 150).
- 52 TU on purpose: from 54 TU on, two short bursts fit into a turn and damage rises by about 40%. Do not raise droid TU without lowering gun damage.
- Strength 55 on purpose: at 100 there is almost no recoil and the same guns do far more.
- Hits to destroy, median, plasma / fusion rifle: MK1 3 / 2, MK2 5 / 3 (MARS steel 2 / 2, alloy 5 / 4).

**Airframes**
- Vanilla slots 2+3 (all tiers) and 4+5 (tiers 2 and 3) are pairs that share one full width, so vanilla never carries more than two full weapons. The new airframes drop the pair links and give every slot full width.
- They get `EquipmentCapacity` 8 instead of 4. `weapon.json` is not touched, so old aircraft keep their limit.
- Four Lances and all armour slots use exactly the 27 / 27 / 30 power.

## Slice 5 items: droids MK3-4, aircraft, teleporters, Eternal serum, AntiMatter core (item agent)

Ids, gates, costs and numbers: `docs/design/slice-5-handoff/items.md`.

- **Droids:** same chain as in slice 4 (project -> kit in the stores -> recruit -> loadout). MK3 and MK4 shells are children of `xo_droid` with their own ArmorIDs, because Looks tries the ArmorID first. Wreck, rank and ground combat actor are shared by all four models.
- **MK4 self-repair:** `Regenerate HP` in the `Modifiers` of its shell, the form of vanilla's `colossus^automed`. The droid's actor has an empty `GCAbilityDefinitions`, which the modifier needs. Whether it goes on after the shell is shot to pieces is open [?].
- **Teleporters:** the endgame file has its own `TemplateRelationships` since slice 5; without it the shared master team decides (16). UOO: change both blocks, but the board only in the one with `$valueid`.
- **Reactor:** the hidden Reactor slot of the Phantom H4 and Gemini H4 holds `xo_reactor_hp4` instead of `armor_passiveregen`, so that `xo_air_reactor_plasma` upgrades only these two. Aircraft built before slice 5 keep the old item and are not upgraded.
- **Tier 4 aircraft weapons:** vanilla items, patched only in name and pictures. `torpedo_tier4.json` has the asset name `torpedo_tier1`: refer to it by path.
- `xo_strip_dark` and `xo_core_anti` are written by hand, not by `xo_gen.py`. If AntiMatter ever goes into its `CORES` table, both files get overwritten.

## Slice 6 machines: five hulls (machines agent)

Ids, held-back projects and what others still owe: `docs/design/slice-6-handoff/machines.md`. All files come from `tools/xo_machines.py`; nothing is edited by hand.

- **Turrets:** the projects of Hunter and Siege deliver none. `UpgradeItemsEffect` cancels orders in work that deliver the item it replaces, and every base has the standard rocket and cannon turret anyway.
- **Chain:** `projects/engineering/<hull>` -> armour and guns into the building base, ammunition to all bases -> recruits `actor/.../xenonauts/<hull>` -> `loadout_profiles/<hull>` -> `loadout/.../mechanical^xenonaut^default^<hull>`, which takes the kit from the stores. The kit must come before the recruit effect.
- **Mission:** the GC actor is found by rank (`xo_tank`, `xo_mech`). `RecoveredBody` on the strategy actor replaces the one of the GC actor (`SetupCombatant`), so each hull leaves its own wreck.
- **Armour rule:** rank plus Health (`UnmodifiedHitPoints`) between the middle values to the neighbouring hulls. If a table change moves a hull across such a middle, its armour no longer fits machines already built.
- **Rebuild:** `<hull>_wreckage` is hidden once `xo_field_workshop` is finished; `<hull>_workshop` takes over at half the cash.

## Room in the stores

`template/strategy/masters/items/corpse.patch`: Weight 1 -> 0.2 for minimum, value and maximum [V code, not seen in game]. Only the strategy item: the body in battle has its own Weight 50. Captives have another master (1); Cleaner agent, Cleaner soldier, soldier and sentry gun corpses set 0 themselves. The sale and transfer lists print whole numbers, so one or two corpses show "0", as up to four alloys do. A save leaves out what equals the template (`WorldState`), so old corpses take the new value on loading. Tooltip `storage_capacity` names the 0.2.

## Singularity cores

`template/strategy/aircraft/profiles/alien/battleship.patch`: 6 cores in the hold of a Battleship instead of 1. Made by `tools/xo_lasttier.py gen` (`CARGO`), not by hand. New Battleships only, also in a running campaign.

## Machines and ladders (texts of 1.10.23)

No vanilla map has stairs, and the flags of Spiritwolf, Timberwolf, droids, tanks and the enemy Walker (`masters/actor/combatant/andron/andron.json`) hold no Climb and no Vault: none of them gets up a ladder [V data, not seen in game for the Walker; UFO teleporters not checked]. The texts of the two mechs (`balance/tech_tree.csv`, `TEXT` in `tools/xo_machines.py`) and of the Walker say so now.

## Items on a chance (loadouts of 1.10.23)

Most vanilla Sebillian and Wraith grenades are asked for with `"Chance": 0.3`. `tools/xo_officers.py` copies such loadouts, and 12 of its 18 files (beacon, acid, smoke) kept the chance on the new item; now they ask for it as their neighbours do. 27 other loadouts of ours keep the chance on a plain vanilla grenade, as vanilla has it. `xo_crews.py check` fails if an item that is ours hangs on a chance.

Beacons in one battle (data and code, not counted in game): one or two field officers with one each, plus one if `airsupport` finds alien hunters within 48 of the site and no fighter of ours. Most: 3, from Cruisers and terror 5 on. No limit per turn in the code: the two officers may throw in the same turn from round 3 on, the third beacon comes a turn later from one of them (a throw costs 51 % of the time units).

## Aerial Mines: attack mode (1.10.24)

`ACAttackMode` `TargetEnemy` (from the torpedo) -> `TargetOrClosestEnemy`, as vanilla's cannons, lance and alien guns [V code, not flown in game]. Every move order clears the target, so a plane that turned away never dropped one.
- *Arc:* `ACWeaponArc` counts to each side, so 180 is the full circle and a plane behind is in reach. The range test is the collision with that disc; nothing nearer than 0.2.
- *Which enemy:* the plane's own target if in range, else the nearest, also in front. Two mines, 2 s apart: both can go at the first contact. Data cannot limit them to the rear, because the direction belongs to the hardpoint of the plane. The switch on the weapon card (`ACFirePermission`) is asked before the target and works as before.
- *Not while afterburner or retreat is on* (`CastWhile...Active` false, as every torpedo).
- *Auto-resolve:* it reads the same mode [V code `ACSimulator`, copied right by `xo_airsim.py`: one mine, one hit, one target; all planes stand on two points, so everybody is in range at once]. It flies twice, once at the leader and once at the escorts, and the worse run counts. In the escort run a squad of missile planes never touched the leader and lost; the mines did, as the nearest plane that cannot evade. Four Lancers against an escorted Cruiser went from 0 to 100 %.
- *So the mine is weaker now:* damage 40-60 -> 28-38, penetration 20 -> 0, armour wear 15 -> 0; number, range, price and power unchanged. Lower damage alone (25-35) still won 100 %: penetration and wear did it. Best load without / with old / with new mines, wins: 4 Lancers v Cruiser wing 0 / 100 / 0, 4 Merlins v Harvester wing 0 / 100 / 0, 4 Lancers v Abductor wing 15 / 100 / 28 (day 241 and 304).
- *Worth:* a rack that hits twice takes 38 from a Fighter of day 150 (missiles of day 170: 30), 26 from an Interceptor. From day 207 the next missiles do more. In the auto-resolve mines never hit what evades.
- `xo_air.py check` compares the mode of all slice 7 weapons with `balance/air_weapons.csv`; the simulation reads it from there.

## Start of a mission and numbers (code 1.21.0)

- **Settings of the player (2.6.0)** [V offline, not seen in game]: `src/Options/Option.cs` lists the rows (names, standard, module), `Choices.Now` = chosen, `Choices.Value` = what counts now (a running mission keeps what it began with). A new row: one line there; if it is no switch of a module, read `Choices.Value` where it acts. Values are stored by name (`"squadsize": "1.5x"`), so choices may be added in between; `true`/`false` of older files = most/least.
- `moreenemies` (`src/SpawnOrder/MoreEnemiesModule.cs`, numbers in `Numbers.cs`): prefix on `SpawnActorsForPlayer`, before the Caller. First the crew at the start (`FallbackSpawnRequirements`) becomes n * setting / 1.75, by copies of ordinary ranks or by leaving some of them out; then one roll 0 to floor(share * crew), standard 0.4. Waves (`StrictSpawnRequirements`, not in the tutorial) are scaled without the roll, also those whose place is a `Spawner` (UOO bridge); the Caller asks with rules of his own, so his men are not scaled twice. doubles ordinary ranks only. When the ordinary regions have fewer free places than units, it adds places within 48 time units of them, 14 tiles from the squad if there is room. Extra ones lose their `GUIDReference`. `xo_more 0|1|dice` before a mission.
- `opening` (`src/Opening`, rules in `src/Tactics/Plan/Opening.cs`): `Stage` places the scenes first, `Arrange` the others. `Story` says where: mission targets, civilians, ship, prisoner, else a patrol. `FirstShot` ends the quiet first round. Nothing of it is saved: after loading in round 1 `Loaded` counts everybody without a post as placed, so the round stays quiet (unless an alien is hurt: then the shooting had begun). Own smoke does not end the quiet round.
- `src/Tactics/Throws.cs`: worth of smoke and flash by plan (`Rules.Smoke`, `Rules.Flash`).
- Loadout roles: `python tools/xo_crews.py roles _xo_next`, then `write _xo_next`. From day 92; a role item has no sale value. The better mix of guns was left out: it changes the damage per turn, and stats stay.
