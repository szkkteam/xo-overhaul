# xo_harridan_test — notes (workspace only, not deployed)

**TEST ONLY.** The runtime mesh swap is a harness for seeing the model and animations in game (user decision 2026-12-21).
Shipping route for new bodies: open, `docs/backlog.md` #5. Keep all swap code here. xo_devtools is untouched: the
`harridan` command is hooked into `XoDevTools.Commands.Execute` by reflection, with the Ctrl+Shift+H fallback.

Rebuild chain (repo root), details in `.claude/skills/art-creature/SKILL.md` §7:
1. `blender --background art/xo_enemies/harridan/harridan_rigged.blend --python art/xo_enemies/harridan/rig/export_skin_fbx.py -- art/xo_enemies/harridan/export/xo_harridan_skin.fbx`, then copy it to `unity/X2ModKit/Assets/Assets/xenonauts/model/groundcombat/actor/combatant/psyon/` (+ `harridan_{color,ao}.png` → `texture/…/psyon/xo_harridan_{color,ao}.png`)
2. Unity `X2SkinFactory.FromArgs` (vanilla `psyon_armour_heavy_purple^default^default.prefab`, `-x2Scale 1.30`). Log: `Logs/skin_xo_harridan_test.log`; report: `art/xo_enemies/harridan/rig/skin_report.json`
3. `X2BundleBuilder.Build -x2Mod xo_harridan_test -x2Include "prefab/groundcombat/actor/combatant/psyon/xo_harridan_skin\.prefab$"`
4. `X2SkinCheck.FromArgs` (`Logs/skincheck_xo_harridan_test.log`)
5. `cd src && dotnet build -c Release --no-restore`, then `python tools/x2.py validate xo_harridan_test` and `deploy`

Game APIs used: `PrototypeGameObjectSystem.ProduceGameObjectAndHandlePooling` (post), `GCAISystem.GetUnits` (post),
`OverwatchSystem.SelectOverwatchReaction` (post), `CombatantProducer`, `StrategyToGCMissionStartParameters.CreateCombatantBasedOnBodyIdentifierFileTemplate`,
`GroundCombatInitialization.SpawnActorsForPlayer/SpawnAICombatant/PickRandomAddressInSpawnPointRegion`, `ReinforcementsSystem._board` (private) / `ShowActor`,
`SwitchItemAct.AutoEquip`, `SwitchedItemReport`, `GCFallingSystem.IsWalkableFloor`, `Pathing.BlockingIfNotCrushable`, `MoveToActParameters(freeMove)`,
`VisibilityBehaviour.activeRenderers` (protected), `Renderer.forceRenderingOff`.
