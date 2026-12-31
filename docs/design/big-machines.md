# Notes for developers

## Map

- `template/groundcombat/actor/combatant/mechanical/xenonaut/mars/xo_big_mars.json` -> Parent `…/mars/default.json` -> `masters/actor/combatant/mechanical/xenonaut/vehicle.json`. Found through the name given to the temporary strategy unit (`CombatantTemplateKey`: species/group/rank/name). No vanilla file refers to it.
- `template/strategy/loadout/combatant/xo_big_mars.json` -> Parent `GC masters/loadout/combatant/mechanical_create`. Copy of the vanilla M.A.R.S. loadout with cannon + SMG, and `CreateItemRequestStrategy`: the vanilla file asks the base stores, which do not exist in a mission.
- No strategy content, no research, no patches of vanilla files.

## Code (`src/`, build: `dotnet build -c Release`)

`Machines/` is the module. Since 1.3.0 the same folder is `_xo_next/src/Machines` (code 1.9.3 since 1.3.3): change it here, test it here, copy it. When XO Overhaul with that module is active, this mod stands down (namespace `XoOverhaul.BigMachines`, `machines.json`). It needs `IModule`, `IWorldFallback`, `Overhaul.Log`, `Overhaul.ErrorOnce`. `Test/` stays behind.

| File in `Machines/` | Part | Hooks |
|---|---|---|
| `MachinesModule.cs` | the module, base class `Part`, `machines.json` | none |
| `MachineSystem.cs` | begin, load, four ticks a second, moves, turns; `MachineLoadSystem` for the early half of loading (the game allows one `[Subscriber]` per event type and system). No tick before `GameBegin` or `Load` has ended | ECS system |
| `Machines.cs` | which units are big: a combatant whose footprint profile has 25 slots (saved by the game) | none |
| `SizeModule.cs` | footprint never rotated; off the board during his own search; free-space test, straight moves; reach to the nearest own tile; claims; crushing | BoardSystem.CreateAndAttachFootprint, PathingSystem.PathPosition/PathAddress/Reachable/PositionContext/AddressContext, MeleeConflict.ComputeTargetIsWithinRange, MoveAnimationAct.TryRequestNewResources |
| `ArrivalModule.cs` | at the start of a mission: finds a place for each machine, one after the other; see "Arrival". Deployment refuses a tile without room | ActionSystem.DeployActor |
| `RidersModule.cs` | riders: off the board, marked hidden, address follows, empty footprint, no direction, view and night vision kept but emptied, turn finished, TU 0, no morale check, no hazards, no suppression. `Keep()` restores that state at any time. Notes on `History` (`xobig.id`, `xobig.in`, `xobig.rested`) are deleted at `GameBegin`, never on load. `Rescue()` runs while the part is off or has failed | GlobalEntity.LinkToSelectedCombatant, GetRelatedCombatantsFor, HandleAutoExtract, PerformTeleportsAndExplosions, ExtractionAct.OnSucceeded, MoraleCheckSystem.PerformMoraleCheckOnUnit, SightSystem.CalculateIsAddressVisibleFor and QueueRecomputeIfUnitFOVIsDirty, MovementEnvironmentEffectTrigger.CheckPositionWithinArea, FirearmConflict.SuppressionDamageBasedOnFlyby |
| `HudModule.cs` | the buttons: vanilla's own (`GCOperationButtonController`) in a list of ours, in the grid of the grenade buttons (4 x 2 cells, empty for machines). An order is an `IOperationAction` with `IHasTooltip`; asked for four times a second, built again only when something on it changes | GCUsablesItemFragment.Enable, Disable |
| `TurretModule.cs` | no turn before a shot (metadata `FaceToUse` on his own weapons) | TurnAct.NeedsToTurnToFace, IsFreeTurn, ResolveConflictAct.TryActivate |
| `PuppetModule.cs` | model on the hidden M.A.R.S., torso, arms, wheels, recoil, doors by script | WeaponDataBehaviour.LateUpdate, FirearmAbility.FireProjectile (every shot), SwitchItemAct.EquipItemSet, TurnAct.OnActivated (turn speed), MoveAnimationAct.UpdateActive/TrySuspend/TryInterrupt (walking speed) |
| `ClipBody.cs`, `TurretRules.cs` | clips and doors in a PlayableGraph evaluated by hand; where the gun may point. Only UnityEngine | none |
| `Models.cs` | entries of `models` in `machines.json` | none |

`Test/`: `Shell.cs` (stand-in for `Overhaul.cs`, lifecycle, keys), `UnitModule.cs` (places units), `BigCommands.cs` (commands and checks). `unity/`: `build.sh <folder> [mod folder] [bundle name]` tries `ClipBody` and `TurretRules` on both models and builds the bundle in a throw-away project.

`machines.json` has one entry per hull (`hulls`: ArmorID or rank -> model, seats). Here there is only `other`, every big unit; `bigmodel` changes its model.

Commands and checks go into `AppDomain` data `xo.autotest` (see `mods/xo_autotest/src/Commands.cs`); no reference between the DLLs.

## Clips

- Per frame: scripted joints back to rest, clip pose, then wheels, torso, arms, recoil on top. While he aims, the clip's own torso turn is taken out, so the guns point at the target.
- The prefab needs an Animator on the FBX root with a controller; it is only the box the clips come in and is taken off at once.
- `bigfeet?` measures how far a toe moves while it stands on the ground. The start and stop of a walk are blended (0.2 s) and do not count: there the feet do slip a little. A stop clip or a mirrored idle would cure it.
- Stamping while he walks would make him slide, therefore the stomp waits until he stands.

## Gun limits of the Mastiff

Measured with Blender on `mastiff_rig.blend`, every 6 degrees: level or raised (to 35) it is free all round. Lowered, the gun meets the roof from 4 degrees on in front, from 2 to 3 degrees on to the sides and behind. The hatch at 80 degrees is hit from 144 to 216 degrees; `hatchFrom` 138 leaves 6 degrees.

## Riders and the rest of the game (read in the code, 7.29)

A rider is something the game does not know: conscious and controlled, but not on the board. Who walks over the units of a player, and what they need from him:

- `SightSystem.RecomputePlayerLOS`, `GroupLOSLayer`: his field of view. Without the component both throw. Without an address the game answers "sees nothing" by itself; with one he would look out of the machine, hence the hook.
- Order on boarding: selection to the machine, views emptied, state Hidden, `LeaveOnBoard` (address, direction, footprint go, then everybody looks round), address of the machine, empty footprint. Off again: note away, footprint and address away, transformation, views marked out of date, `JoinOnBoard`, state Visible.
- `SightingStateModelVisibilitySystem` shows every unit of ours as soon as it gets an address or the turn begins, except those marked Hidden (`ExtractionAct` does it too).
- `CombatantTurnStatusSystem` (Tab, end of turn): only skips units that are Finished.
- `GCSearchAreaSystem`, objectives, `DetermineExtractableActors`, camera: his address. Hazards and suppression use it too, hence two hooks.
- No trouble: overwatch (needs time units), stun, bleeding, experience, explosions and cover (go by the footprint), attacks of the AI (go by who is seen).

## Dropships (blueprints `common/dropships/exports`)

The region `extraction` lies on their floor. Skyhawk and Dragonfly: inside 3 tiles wide, the open end just as wide, flat floor, so he can drive out when nobody stands in the way. Pegasus: 7 wide inside, but the front door is 3 wide and shut at the start, with chairs in the middle of the room; `Fits` counts a shut door as a wall, so he arrives beside it.

## Arrival: he always arrives somewhere

Seen in the live run of 2026-12-22: 2 of 5 maps had no free 3x3 square with 40 squares to drive to within 16 tiles of the squad. So `Settle` searches the whole floor:

1. His own place, if he has room there and can go to 40 squares at once, with the squad standing where it stands.
2. The nearest square with 40 others, not in the dropship nor within 2 tiles of it; deployment area first, then the whole map (message if more than 12 tiles off).
3. His own place, if only the squad is in the way.
4. The square with the most room, our soldiers not counted.
5. On a map without a free square he stays on the one tile the game gave him (he overlaps things, but exists, shoots and comes home).

- **Crushing counts.** 1.2.3 counted without it, so `bigshipway?` said NO (11 squares) on a ramp from which he then drove out in 20 steps, over one crushed thing. The pathfinder lets him crush; every count of ours must too. He never *arrives* on top of something.
- **Several machines:** all are taken off the board first, then placed one by one. The board is up to date at once (`Place` -> address -> footprint -> `Board.StepOff/StepOn`, no queue). Another machine never "steps aside", and nobody takes a square that leaves an earlier one fewer than 40.

## Known open ends

- The vanilla ranges of the AI are measured to his middle tile.
- `PlantExplosiveConflict` has its own reach test and is not widened.
- The arrival is tested with machines placed by command; a seat in a real dropship needs the real mod (scripts `s6m_*`).
- On boarding the soldier vanishes at once and the ramp opens after that.
- If `riders` fails, everybody is put out at once (whoever finds no tile: tried again four times a second); if `size` fails, the riders get out and the unit stands on one tile from then on.
