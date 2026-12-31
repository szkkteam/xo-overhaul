# xo_devtools — dependency map (workspace only, not deployed)

Code-only mod: no templates, no patches. Everything goes through the game's own systems in
`Assembly-CSharp` 7.29.0 (decompiled in `reference/decompiled/Assembly-CSharp/`).

## Vanilla dev features found (2026-12-21)
- Launch args (Steam → Properties → Launch options), parsed in `XenonautsMain.ProcessCommandLineArguments`:
  `-cheatmode` (`XenonautsConstants.CheatMode`), `-showDebugUI` (`XenonautsConstants.ShowDebugUI`), `-debugAI`, `-showFPS`.
- GC cheat panel `Xenonauts.GroundCombat.UI.Fragments.DebugCheatPanelFragment`: H toggles it when ShowDebugUI
  (also an Options-menu button). With CheatMode, letter hotkeys over the cursor: M heal, N 25% HP, U max HP,
  K kill, Ctrl+T max TU all, Shift+R reload, Ctrl+Shift+V kill all aliens, Ctrl+F win objectives, Y teleport
  selected, ; take control, Shift+P slow-mo, Alt+L hide walls, F10 = `Debug.Break()` (editor only, no-op in release).
- Strategy: no UI. `ProjectSystem` has private editor helpers `CompleteCurrentProjects()` and
  `CompleteProject(IReference<Template>)` (needs `_geoBaseContext.target`); `BuildingsManagementSystem`
  has private `CompleteBuildingsUnderConstruction()`. Strategy CheatMode only unlocks AC result editing.
- `Settings/.../GeneralSettings.DeveloperMode` only sets `ContentManager.strictPatchErrors` — not a cheat switch.
- F8 = `CommonDebugSystem` toggles log appender thresholds; F11 is used by the bug reporter. F10 is free in normal play.

## What the console calls
| Command | Game API |
|---|---|
| cash | `World.GetPlayer(Players.XENONAUT).DeltaCash` (Cash lives on the Xenonaut player) |
| research / finish | `ProjectSystem.Projects`, `CompleteProject` (reflection, base set in `_geoBaseContext`), `CompleteCurrentProjects`; finished = a task in `ProjectStateMachineComponent.States.Finished` |
| finish (buildings) | building entities in `BuildingStateMachineComponent.States.Constructing` → `ProgressPointsToMaximum()` |
| item | `CampaignTag` entity `ItemRequisition()` → `geoBase.DeltaItem(campaign, MainBaseSlots.Stores(), ref, qty)` (= `DeltaItemEffect`) |
| aircraft | `Campaign.AircraftRequisition()` → `XenonautAircraftSystem.BuildAircraft(GetEmptyHangarInGeoBase)` + `Triggers.Done` (= Start/FinishBuildAircraftEffect) |
| recruit | `HiringPoolSystem.GetHiringPool(player, Soldier)` + `HirePersonnelCommand.FromPoolGeneric(..., ignoreCost)` |
| stats | `XenonautsConstants.Experience.ATTRIBUTE_TO_COMPONENT` range components on each soldier |
| promote | `ProgressComponent[Rank]` → next rating, `StrategyExperienceSystem.TryUpdateRankBasedOnProgress` → `XenonautPromotedReport` (xo_skills hook) |
| day | `TimeControlCommand.SetSpeedTo(3)` until the clock passes the target, then restore the previous speed |
| mission | `AssetReference.Directory<MissionDefinition>` → `Copy/Initialize/CreateInstance/Mission().Start()` (= `CreateMissionEffect`) |
| reveal | `GCVisualizationSightSystem.RevealAll(player)` (static, same as the cheat panel) |
| tu / heal / kill / win | same calls as `DebugCheatPanelFragment` (`TimeUnitsToMaximum`, `HitPointsToMaximum`, `HitPointsToMinimum`, `ICheatWin.CheatWin` + `TryEndTurn`) |
| god | Harmony prefix on `Entity.AddHitPoints(float,float,float)` / `AddStun(float,float,float)` for a snapshot set of Xenonaut combatants |
| spawn | `SpawnCombatantCommand{Producer, Player=ALIEN, Spawner=<SpawnPointsGroup region nearest the selected soldier>}` (= `ReinforcementsSystem.SpawnInCombatant`) |
| input block | Harmony postfix on private `Common.Input.InputSystem.IsFocusedOnUIInputField` while the console has focus / mouse over it |

## Risks
- Private members (`_geoBaseContext`, `CompleteProject`, `CompleteCurrentProjects`, `IsFocusedOnUIInputField`) are looked up with AccessTools; a game update can rename them — the command then logs an error, the rest keeps working.
- `research all` also completes story/endgame research → can start the endgame chain. Test saves only.
- Only uGUI clicks under the console window still pass to the game (IMGUI cannot block uGUI).
