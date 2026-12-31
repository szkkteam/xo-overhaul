# Code hook points — Xenonauts 2 7.29.0 (decompiled 2026-12-21)

Source: `ilspycmd -p` of `Xenonauts2_Data/Managed/Assembly-CSharp.dll` (game ships PDBs, so names are real) → `reference/decompiled/Assembly-CSharp/` (git-ignored). Paths below are folders = namespaces in that tree.
Tags: **[V]** read in decompiled code/vanilla data · **[?]** inferred, test in game · **[G]** confirmed in game.
Patch types: **pre** prefix, **post** postfix, **tr** transpiler, **sys** an own `EventSystem` registered in `OnWorldCreate` (no Harmony).
Risk: L = public method, stable signature · M = private or hot path · H = static readonly / transpiler / threads.

## 1. Mod loading [V]
- `Common.Content.DataStructures.ContentPackState.Patch(IContentManager)`: `new Harmony(UID + "@" + path)` per mod, then **every `*.dll` under the mod folder** (`AssetReference.Directory<Assembly>("", …, AllDirectories)`; type map `assembly` ↔ `.dll`/`.pdb`, screen `null` → `common` ⇒ `assembly/common/`). For each DLL it runs `harmony.PatchAll(assembly)` first, then instantiates every non-abstract `IContentPackLifecycle` type (parameterless ctor) and calls `Create(pack, harmony)`. Errors are logged at **Warn** level, so they are invisible in the release build.
- Assemblies are loaded with **`Assembly.Load(byte[] dll, byte[] pdb)`** (`AssemblyLoadProcessor`). There is no `AppDomain.AssemblyResolve` handler in the game, so a mod DLL that references **another mod's DLL** may not resolve [?]. See the architecture in §6.
- `Common.Content.Lifecycle.IContentPackLifecycle` is the current interface: `Create(ContentPackState, Harmony)`, `Destroy()`, `OnWorldCreate(Section, WeakReference<World>)`, `OnWorldDispose`, `GetRequiredAssets(Section) → IEnumerable<Common.Content.Descriptor>`. `Common.Modding.IModLifecycle` is `[Obsolete]` and bridges to it via default interface methods; both work. Sections: AirCombat, AirCombatSimulation, GroundCombat, Strategy.
- Load order is the order of `Settings/contentpacks.json` (`Packs`; `mods.json` is legacy) (`ContentManager.RefreshContentPacks` → `config.ReorderMods(preferences)`), and all DLLs load before any `.patch` is parsed. Disabling a mod calls `Unpatch` (Harmony `UnpatchAll(id)`) and then `Destroy`.
- Official wiki (`xenonauts-2-tutorial-code`): in `OnWorldCreate`, `world.RegisterSystem<MySystem>()` where `MySystem : Artitas.Systems.EventSystem` and has `[Subscriber]` methods. This is the clean way to react to events without Harmony. Only one `[Subscriber]` method per report type in a system: a second one makes the whole system fail to load (`tools/xo_hookcheck.py` finds it).
- Logging: `Common.Logging.GameLogger.GetLogger(type)` or `ArtitasLogger.GetLogger` (log4net). The release build shows only Error, so probes log with `Log.Error("[tag] …")`.

## 2. Inventory

| Class.method | Purpose | Patch | Risk |
|---|---|---|---|
| `Xenonauts.GroundCombat.Components.InventoryMovementTrackingComponent.CalculateCostOfMove(Entity actor, Entity item, Entity sourceSlot, Entity targetSlot) → float` | the **only** GC inventory-move cost: 0 if same slot; + weapon `ReloadCost` if ammo goes into a `FirearmSlots.Ammo` slot; + the item's `InventoryMovementStrategy().Calculate(src,dst)` | post (rewrite `__result` by zone/position) | L |
| `…InventoryMovementStrategyComponent.Calculate(src, dst)` | first match in the item's `InventoryMovementS` list | post | L |
| `Xenonauts.GroundCombat.UI.Components.Inventory.InventoryPanelElement.OnExit()` | **TU are deducted here**, once, as `GetTotalCostOfMoves()` when the inventory panel closes; the live cost label comes from `UpdateTUMovementCost` | none needed | — |
| `Xenonauts.GroundCombat.Systems.GCInventorySystem.CompleteItemTransference` (private) / `HaveTuToMove` (private) | registers each move / checks affordability | avoid; use the cost hook | M |
| `Common.Boards.System.ReloadWeaponAct.OnStarted()` (protected) | HUD quick reload: `Actor.DeltaTimeUnits(-weapon.ReloadCost())`, position-agnostic | pre/tr (charge a cost by ammo location) | M |
| `Xenonauts.GroundCombat.Events.ReloadWeaponActParameters.FullCost` getter; `GetAmmoFromBelt` / `GetFullerAmmoFromBelt` (static) | displayed cost; quick reload searches **only the Belt** | post | L |
| `Xenonauts.GroundCombat.GCWeaponSystem.CanReload(actor,item,cur,new)` / `TryGetAmmoToReload` (static) | affordability check (`ReloadCost <= AvailableTU`) | post | L |
| `Xenonauts.Common.Systems.CarryCapacitySystem.CalculateTUPenalty(float weight, float capacity)` (static) | weight → TU penalty; GC recalculates via `GCCarryCapacitySystem.RecalculateTUPenalty` | post | L |
| `GCInventorySystem` field `ACTOR_DROP_TARGETS` {Belt, Backpack}; `GCControlledActorController`, `GCActorDisplayFragment` | HUD quick items = **Belt only** (`QuickItemHolderLink` is dropped when an item leaves the Belt) | — | — |
| `Xenonauts.Common.UI.Components.Inventory.CommonLoadoutController<T>.inventorySlotControllers` (`Dictionary<IInventorySlotType, IUIController>`, set in the prefab) | **one UI controller per slot type**, found with `GetSlot(type)` | runtime UI cloning only | H |
| `CommonInventorySlotWithBoardController<T>.UpdateSlots` | instantiates one cell per `Board.Slots` entry, so the grid size follows `BoardParams` | — | — |
| GC UI: `GCLoadoutController`, `GCInventorySlotWithBoardController`, `GCInventorySlotWithSizeController`, `GCItemController` (`Xenonauts.GroundCombat.UI.Components.Inventory`) · Strategy: `Xenonauts.Strategy.UI.ArmoryElement`, `SoldierEditorElement`, `Xenonauts.Strategy.UI.Components.Armory.ArmoryInventoryController` (`TryFitItemInActor` hard-codes the 5 slot types), `StrategyInventorySystem.TryFitInInventory` | loadout screens | post | M |
| `Xenonauts.GroundCombat.StrategyToGCMissionStartParameters.EquipLoadoutFrom` (private static) + `GroundCombatInitialization` | copy the strategy loadout to GC **only for `CombatantSlots.INVENTORY_LOADOUT_SLOTS`** (static readonly `List`: Primary, Armour, Secondary, Belt, Backpack); `slotAddress`/`slotDirection` are kept | `List.Add` at `Create` (no patch) | M |
| `Xenonauts.Common.Systems.InventorySystem.AddToSlotInternal` → `InventorySlotAddEffects().ApplyEffects(slot, item)` | armour/item add-effects (vanilla: lock/unlock the Secondary slot, create the Colossus melee item) | — | — |

**Used by our inventory module (`mods/_xo_next/src/Inventory`)**
| Class.method | Use | Patch |
|---|---|---|
| `Xenonauts.Common.Systems.InventorySystem.CanAddTargetToSlotStepTest(slot, slotable, PositionData, ignoredEntities, Optional<Entity> requisition) → Result` (protected static) | **the single board-placement test**: drag/drop (`CanAddOrSwap` → `CanAddToSlot(pos)` when the variant has `Cost`), `TryFitInInventory` auto-fit, and `GCInventorySystem.AutoSort` (GC items without an address). Rebuild the footprint the same way (`FootprintProfile` or `ItemRequestSystem.Util.Get<SizeComponent>(…).ToFootprintProfile()` → `BoardSystem.GenerateFootprint(profile, address, direction).addresses`) and fail `__result` | post |
| `Xenonauts.Strategy.Systems.StrategyInventorySystem.OnSlotChanged(slot, slotable, added, parameters)` (protected override) | runs after every add/remove (`AddToSlotInternal` links first, then calls it). Vanilla re-validates other slots here only if `parameters["returnInventory"]` is set, and its `ValidateSlotableInSlot` uses the **non-positional** `CanAddToSlot`, so board positions are never re-checked. Evict with `RemoveFromSlot` + `ReturnItemToInventory(inv, MainBaseSlots.Stores(), item)` | post |
| `ArmoryInventorySlotWithBoardController.OnCreate` / `GCInventorySlotWithBoardController.OnCreate` (overrides, **non-generic**: patch these, not the shared generic base) | attach a MonoBehaviour per board view. Cells: private `_slots` (`InventorySlotBoardController[]`, `.Background` Image + child `outline` Image) in `CommonInventorySlotWithBoardController<T>`; recreated on every `UpdateSlots`. Vanilla repaints `NormalColor/ValidColor/InvalidColor` on hover/drop, so repaint in `LateUpdate` and leave Valid/Invalid alone | post |
| `GroundCombatInitialization.InstantiateItem` | places each GC item at the strategy `slotAddress` **without any placement check** (`AddPosition` + `LinkToCarrier`), so masked positions carry over as long as both screens use the same board dims | — |
- The loadout controllers are generic (`CommonLoadoutController<T>`). Harmony on Mono shares code across reference-type instantiations, so a patch on one closed type would hit both screens. Prefer the non-generic overrides above.
- Prefabs (UnityPy dump, `tools/art/unity_extract.py prefab …`; `m_IsActive` and the Odin `_serializedStateValues` show the dictionaries): Armory dict = Primary, Secondary, Belt, **Backpack**, Armour; GC `actor_loadout` dict = Primary, Secondary, Armour, Belt, **Backpack**. In both, the `backpack_row` GameObject is inactive.

**Data facts settled [V]**
- `BoardParams` = `[floors, width, depth, slotDiameter, slotHeight]` (`Common.Boards.BoardParam`, `BoardParamConverter`). Belt `[1,5,5,1,1]` is one floor of 5×5 cells. Backpack `[0,0,0,1,1]` has 0 floors, so no grid. Item `Size` is `[x, floors, z]` in the same cells.
- `InventoryMovementS` `$t "103"` = `ItemTransferCostTarget {Target: <slot-type set>}`, `$t "92"` = `AnyItemTransferCostTarget` (wildcard). The list is **ordered, first match wins**, the unit is **TU**. Vanilla: Backpack/Ground→Ammo 10, combatant→combatant 10, Ground→combatant 10, any→any 0. So reloading in the inventory costs `ReloadCost` (+10 from the backpack).
- Slot types are `DataLoadedEnum`s: `CombatantSlots` reads `data/common/enums/inventory/combatant_slots.json` and validates values against it, so **a new value such as `ChestRig` can be added by a data patch**. But it gets **no UI** (no controller in the prefab dictionary), is **not carried into GC** (`INVENTORY_LOADOUT_SLOTS`), and the HUD, quick reload and auto-sort ignore it. **Verdict: new slot types need code plus UI work.**
- Two slots of the same type do not work either, because `GetSlot(type)` and the UI pick a single one.

**Recommended xo_inventory shape:** keep the 5 slot types. Turn the Belt board into the "load-bearing vest" (bigger `BoardParams`, data) and give the backpack a grid (data). Zones (chest row, belt row, pouches) are rectangles of `Address` inside the Belt board, and the costs are in code. Vests and pouch items change the board size through armour `InventorySlotAddEffects` + `AddComponentEntityEffect` (BoardParams on the Belt slot) [?]. The hooks are: `CalculateCostOfMove` (moves), `ReloadWeaponAct.OnStarted` + `FullCost` + `CanReload` (quick reload by magazine zone), and §4 (grenade/medikit draw cost by zone). Belt-only quick use then becomes a feature ("the backpack must be unpacked").

## 3. Soldiers: rank, XP, medals, save (xo_skills, xo_mutations)

| Class.method | Purpose | Patch | Risk |
|---|---|---|---|
| `Xenonauts.Strategy.Systems.XenonautPromotedReport {Entity Xenonaut; Rank OldRank, NewRank}` | queued by `StrategyExperienceSystem` when the `Rank` component of an active, owned Xenonaut changes | **sys** `[Subscriber] void On(XenonautPromotedReport r)` | L |
| `…NotificationSystem.GenerateXenonautPromotedNotification(XenonautPromotedReport)` (public) | existing subscriber; the probe postfixes it. Kind `XenonautPromoted` is never drawn on the map (`StrategyConstants.NOTIFICATION_SETTINGS`), `XenonautRecovered` is | post | L |
| `…StrategyExperienceSystem.ProcessLevelUp(IMutableComposable)` (static) | mission end (`GroundCombatMission.ProcessCombatantLevelUps`), training (`TrainingSystem`), recruit generation (`ActorGenerationSystem`): XP → Progress → stat points → rank | post | L |
| `…StrategyExperienceSystem.TryTransformProgressIntoAttributes(...)` / `TryUpdateRankBasedOnProgress` (static) | stat growth: each stat point costs `ATTRIBUTE_THRESHOLDS` (1000) × `THRESHOLD_MULTIPLIERS(progress)` progress points; every stat point gained adds +1 "rank rating" | post | L |
| `Xenonauts.XenonautsConstants.RATING_TO_RANK` (private static readonly) | **rank thresholds are code**, measured in stat points gained: Cpl 6, Sgt 17, SgtMaj 32, Lt 50, Cpt 70, Maj 98, Col 128 | post `GetRankForRating` | M |
| `…MedalSystem.OnActorEarnedMedals` (private) | when `MedalsComponent` grows: each new medal's `RangeComponentModifier`s are applied **once and permanently** to the actor's stat components | — | — |
| `Xenonauts.Common.Components.Combatant.<Medal>.get_Modifiers` | what Impactful Medals postfixes (it only changes the bonus at award time) | post | L |
| `XenonautsConstants.Medals.DEFINITIONS` (static `HashSet<IMedalDefinition>`) + `GroundCombatMission` line ~728 `medal.Apply(campaign, actor, template)` | medal registry and award check | — | H (a custom medal type would be serialised into saves) |
| `Xenonauts.Strategy.UI.SoldierInfoPanelController.SetStat` / `StrategyUILogic.Actor.SetMedals` | soldier screen stats and medals (place to show skills) | post | M |
| `Xenonauts.Common.Components.Combatant.HistoryComponent` (`Dictionary<string,float>`: `Get/Set/Delta/Has`) | per-soldier counters (`TotalKillCount`, death flags…). It is in archetype `CanTrackExperience`, which is part of `SharedCombatantDefinition`, so it is **saved with the strategy actor, cloned into the GC combatant, and returned through `CombatantModifications`** | read/write directly | L |
| `Xenonauts.GroundCombat.StrategyToGCMissionStartParameters.CreateCombatantBasedOnStrategyCombatantData(Entity mission, Entity strategyHuman, …) → CombatantConfig` (public static) | builds each soldier's GC template: GC actor template + clones of all `SharedCombatantDefinition` components (stats, `ResistancesComponent`, `MedalsComponent`, `InjuriesComponent`, `HistoryComponent`…) + loadout | **post: edit `__result.Combatant.Get()` (Template)** | L |
| `Xenonauts.GroundCombat.GCAbilitySystem.UpdateAbilities` (private) | any entity with `GCAbilityDefinitionsComponent` gets `AbilitiesComponent` built (also after load). Abilities with `ActivateOnCreation` fire at `GCPhases.GameBegin` | none (add the definition to the template) | L |
| `Common.Components.ResistancesComponent` + `SingleTargetDamage.DamageResistance(type, target)` | resistance = actor value + worn armour value (additive) | none | — |
| `Xenonauts.GroundCombat.Components.GCCombatantMetaComponent` (`[Flags]` enum: PsionicInvulnerable, InjuryImmune, Stunnable, Flying, Suppressable, Bleedable…) | GC-only flags from the GC actor template; armour modifiers can Add/Remove them (Colossus removes Vault/Climb/Suppressable) | template post (above) | L |
| `Common.RPG.ModifierSystem.Handle(ModifierEvent)` / `RegisterModifier(Guid, Optional<Entity> source, IModifier)` | runtime modifier registry (GC or strategy world) | call | M |
| `Xenonauts.Strategy.Systems.StrategyInjurySystem.AdvanceInjuryDuration` (private) + `InjuryDefinition {Name, RequiresRecovery, Modifiers, Optional<TimeSpan> Duration}` | injury timers (`InjuriesDurationComponent`); vanilla definitions are code (`XenonautsConstants.Injuries`) | add an `InjuryDefinition` from code [?] | M |
| `…StrategyActorHealthSystem.HealActor(Entity actor, float amount)` (public, daily) / `CalculateMaximumHealingRate(geoBase)` | HP recovery in base | pre (scale `amount` per soldier) | L |

**Verdicts [V]**
- *Stat skills and mutations (HP, Accuracy, Bravery, Strength, TU, Reflexes) and resistances:* apply them **once to the strategy actor**, the way medals do. They persist in the save and are copied into every mission, so no GC hook is needed.
- *Detecting a promotion:* code (an own `EventSystem` subscribed to `XenonautPromotedReport`).
- *Persisting custom per-soldier data:* `HistoryComponent` keys `xo.*` (floats). A custom component or medal type is a save-compat risk if the mod is later removed.
- *Alien abilities (Regenerate 118 = `RegenerateHitpointsAbilityDefinition{Regenerate, ReduceStun, RequiresConsciousness}`, cloak, scanners), `PsionicInvulnerable` and other flags on one soldier:* code. Postfix `CreateCombatantBasedOnStrategyCombatantData` and append to the template's `GCAbilityDefinitions` / `GCCombatantMeta`. Player-triggered actives (cloak) still need an ability-bar button [?].
- *Surgery downtime:* code. Add a custom `InjuryDefinition` with `Duration` [?]. HP-recovery drawbacks: prefix `HealActor`.
- The `Progress` values in `rank/*.json` (corporal 2000…) are the **starting progress points** given to recruits generated at that rank. They are **not** promotion thresholds.

## 4. TU costs generally

| Class.method | Purpose | Patch | Risk |
|---|---|---|---|
| `Xenonauts.GroundCombat.Abilities.AbilityExtensions.GetTotalTimeUnitsCostRaw(this IVariables state, float actorMaxTimeUnits, AbilityCostContext ctx)` (public static) | **every ability cost**: Percentage×maxTU/100 (min 1) + Absolute, then `ApplyCombatantTUModifiers`. Used by fire, throw, medikit, melee, plant, detonate, translocate (`BaseConflict.ComputeTimeUnits`), the AI and the TU preview overlay; `GetTotalTimeUnitsCost` rounds it up | **post** (`ctx.ModifierSource.X` = attacker, `ctx.ItemAnimation.X` = item entity → its `Carrier` slot + `Address`) | L, hot |
| `AbilityCostContext {ModifierSource: Either<Entity,List<IModifier>>, ItemAnimation: Either<Entity,…>, ConflictType, AbilityKey}` | context passed into the cost calculation | — | — |
| `Xenonauts.GroundCombat.Systems.Actions.MovementAction.TUCostOfMove(Span<int>, Address from, Address to, Optional<Direction>, …)` (public static, **no actor argument**) | cost per tile (`TIME_UNIT_CARDINAL_MOVEMENT` 3, diagonal 4, crush, destroy). The constants are `static readonly`, so they can't be edited | post + `[ThreadStatic]` "current mover" set in a prefix on `PathingSystem.Context<T>(Entity subject, …)` | H |
| `Common.Boards.System.TurnAct` (`TIME_UNIT_ROTATE_45` 1), `DoorAct.Cost`, `CrouchAct`, `InteractItemAct` (0) | small action costs | pre | M |

**Data TU discounts already exist [V]:** `Common.RPG.TUCostModifier` (`$t 190`) = `PatternMatchModifier` wrapping a `FloatModifier` (`$t 189`: `OperationType`, `Value`, `Rounding`). `Pattern` = `TUCost.<Conflict>.<ItemAnimationSetID>.<ability key suffix>`, with `*` as wildcard. Conflicts: Firearm, Throwing, Medikit, Melee, PlantExplosive, Detonate, Psionic, Translocate. Anim IDs: rifle, lmg, pistol, sniper, heavy, melee, melee_swing, throw, shield. It is matched against the **attacker's `ModifiersComponent`**. Vanilla Colossus adds `TUCost.Firearm.lmg.*` ×0.8 through an armour `Modifiers` entry that targets `Common.Components.ModifiersComponent` (`Added: [...]`). So weapon/throw/medikit TU discounts **from armour or items are pure data**. A skill can add the same `TUCostModifier` to the soldier's GC template `ModifiersComponent` (§3 template postfix), so it needs no cost hook at all. Movement, inventory moves and reload are not covered by this mechanism → hooks above.

## 5. Settled [?] items (also updated in place in `overhaul-mechanics.md`)
Belt grid size, the 92/103 codes, move-cost unit, new slot types (code), bigger or enabled grids (data), same-type extra slots (code), carry-penalty hook, rank thresholds and the meaning of `Progress`, ability granting (code), resistance persistence (data/bake), how code mods are discovered.

## 6. Recommended architecture: one code assembly, data mods as switches
Problem: mod DLLs are loaded from bytes with no resolve handler, so `xo_skills.dll → XoCore.dll` references are fragile [?]. Two separate copies of the core would mean two stores and duplicated patches.

**`xo_core_code` = the only DLL** (`mods/xo_core_code/assembly/common/XoCore.dll`, source in `mods/xo_core_code/src/`, not deployed). It holds the core plus three feature modules. Each module switches on only when its data mod (`xo_inventory`, `xo_skills`, `xo_mutations`: templates, research, strings) is active. It checks `ContentPackState.UID` in the active packs (`ContentManager.GetConfig().GetAllActiveContentPacks()`). The data mods declare `Dependencies` on `xo_core_code`.

Core parts:
1. **`SoldierStore`**: get/set per soldier on `entity.History()` with prefix `xo.` (`xo.track` = track id, `xo.skill.<id>` = rank acquired, `xo.mut.<site>` = mutation id, `xo.ver` = schema). Ids map to numbers from a data table (`data` template in `xo_core_code`). It survives save/load and the GC round-trip, and a disabled mod leaves harmless keys.
2. **`Effects` registry**: each skill or mutation declares (a) `Bake` deltas (stats/resistances) applied once to the strategy actor and recorded in the store (idempotent via the key), (b) `CombatTemplate` additions (`TUCostModifier`s, `GCAbilityDefinitions`, `GCCombatantMeta` flags) applied in the `CreateCombatantBasedOnStrategyCombatantData` postfix, (c) `TuAdjust(actor, item, kind, cost)` callbacks.
3. **`TuCost` hub**: one postfix each on `GetTotalTimeUnitsCostRaw`, `CalculateCostOfMove`, `ReloadWeaponAct.OnStarted`/`FullCost`/`CanReload`, and later `MovementAction.TUCostOfMove`. Each runs the registered adjusters in order (inventory zone cost first, then skill discounts), clamped ≥0. Adjusters must be cheap (AI calls it heavily).
4. **`Events`**: a `StrategyXoSystem` registered in `OnWorldCreate(Strategy)` subscribes to `XenonautPromotedReport` and raises `Promoted(actor, old, new)` for skills (auto-pick for MVP, UI later). A GC system subscribes to `PhaseStepReport<GCPhases.GameBegin, Steps.End>` for once-per-mission state.
5. **Diagnostics**: `Log.Error("[xo] …")` once per load (release log level), plus a debug toggle.

Build order: P1 the store + promotion event + baked stat skills (proves save and promotion); P2 the TuCost hub + inventory zones; P3 template additions (TUCost modifiers, abilities, flags); P4 UI.

## 7. Risks
- The cross-DLL resolve [?] is why §6 uses a single assembly. Harmony 2.3.6 (`0Harmony.dll` in Managed) is shared by all mods, so patch-order conflicts with Ballistics Overhaul or Impactful Medals are possible: use `[HarmonyPriority]` and avoid prefixes that return false.
- Hot paths (`GetTotalTimeUnitsCostRaw`, pathing) run for AI search, possibly off the main thread (`DataLoadedEnum` guards warn about off-thread access): no allocations, no LINQ, no world mutation.
- `static readonly` constants and lists (`TIME_UNIT_*`, `RATING_TO_RANK`) may be inlined by the Mono JIT. Patch the methods that read them.
- Writing to `History` in GC on a soldier who dies: the mission result still returns it (`CombatantModifications`) [?].
- Game updates rename private methods: pin the version in the README and use `AccessTools` lookups with a logged failure instead of a crash.

> **Pitfall:** `Artitas.GlobalEntity` (used in ground combat) overrides many `Entity` methods without calling base (e.g. `AddHitPoints`, `AddStun`). Patch the override too; grep `override .*<Method>(` before patching any virtual method.

**Loadout UI (backpack panel):** `CommonLoadoutController<T>.inventorySlotControllers` (Dictionary<IInventorySlotType, IUIController>, filled in the prefab) decides which slot views exist. **Correction (prefab dump 2026-12-21):** Backpack is already registered in both screens. Only its parent `backpack_row` is inactive, so switch it on and don't clone anything (`xo_inventory`). GC: `GCLoadoutController` + `InventoryPanelElement`. Prefabs: `ui/strategy/components/inventory/armory_items_slots_component`, `components/inventory/gc_items_slots_component`.

> **Pitfall:** `IGameMain.CurrentWorld` is only set *during* a screen's Update/event handling (`WorldManagedScreen`). From OnGUI, coroutines or timers use `gm.CurrentWorld.IfNone(() => gm.LastKnownWorld)`.

**UI modding rules (learned in our inventory module):**
- Dump the prefab before concluding a view is missing; inactive rows exist (e.g. `backpack_row`).
- Boards use 5 fixed columns.
- The GC loadout column has a 604 px min height.
- Fit and scale code measures from fixed references and unscaled content, runs on events not per frame, debounces (>2% change), and caps re-runs. A feedback loop shows as endless resizing.
- Test both the Armory and GC with the heaviest layout.

## 8. Facts from building XoOverhaul.dll (2026-12-21) [V code, not run in game]
- **Frozen at campaign start:** projects, Xenopedia pages, item list, aircraft list, hiring pools, shop stock, loadout profiles, global variables, timelines, players. Buildings are read live. In an old save the first delivery of an unknown item, an unknown aircraft or a new global variable throws, so CatchUp appends ours on load (`PostDeSerializationEvent`).
- A new game creates everything under the project folders, including `projects/null` (required) and `deprecated/`.
- The end of a mission copies HP, Accuracy, Bravery, Reflexes, Strength and History back to the soldier, but **not Time Units**.
- `GroundCombatInitialization.SpawnActorsForPlayer`: stack order (last listed first); the dropship region stops accepting soldiers once its own tiles are full, so seats outside the hull must spawn first.
- Hook list of the DLL: `mods/xo_overhaul/NOTES.md`.
- CatchUp covers items, aircraft, soldier profiles, globals, hiring pools, loadout profiles, projects and pages. It does **not** reach patches on things the campaign already has (seats, vanilla projects), timelines, or a save made in ground combat until that mission ends. Never add a second hiring pool for a division that has one: the game uses the first it finds.
- **`Address.ConstructTileFilledCircleInt(centre, radius)`** names every tile of the row through the centre twice [V code, offline on real maps]. Use `.Distinct()`; for putting units down see `CallerSystem.Tiles` / `BringIn`.
