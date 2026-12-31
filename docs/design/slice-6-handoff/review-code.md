# Slice 6 code review (2026-12-22, reviewer a029e144ca408ff68; read only, nothing run)

B = `mods/xo_bigtest/src/`, V = `reference/decompiled/Assembly-CSharp/`.

## `_xo_next` 1.8.1: no blocker, no should
- Nice: `src/Looks/SkinBinder.cs:141,155`: going back to scale 1 on a live unit does nothing; restore `_vanillaScale` first.
- Nice: `src/TestHooks.cs` ships in the release DLL; inert without the harness (kept on purpose).

## Big machines: must be solved before the code of `xo_bigtest` moves into `_xo_next`
| # | Rank | Problem | Smallest fix |
|---|---|---|---|
| 1 | blocker | `RidersModule.cs:33,103`: `History` travels to the campaign and back; `xobig.id` is never removed, `xobig.in` stays if no tile was free. Next mission two machines may share an id, a soldier is pulled inside or hurt as "orphan" | delete all three keys from every combatant at `GameBegin`, not on load (like `MedalStore.ForgetMission`) |
| 2 | blocker | `BigTest.cs:51-60,115`: a failed part stays off, a switched-off one never starts; vanilla brings off-map units back only if not conscious (V `GroundCombatPostDeSerializationSystem.cs:158-172`), so riders in a save stay hidden | `MustRun` + an `IFallback` that puts everybody out after loading |
| 3 | blocker | arrival by dropship has no hook; vanilla spawn and deployment check one tile (V `GroundCombatInitialization.cs:432ff`, `DeploymentFragment.cs:190`) | at mission start move him to the nearest free square (`UnitModule.Squares`); refuse `DeployToCommand` where `Fits` fails |
| 4 | blocker | riders can panic: `MoraleCheckSystem` checks every conscious controlled unit, on the map or not (V `MoraleSystem.cs:127-190`) | prefix on `PerformMoraleCheckOnUnit` that skips `Inside` |
| 5 | should | `RidersModule.cs:119` removes only `FieldOfView`; night vision is still merged (V `LightSystem.cs:298-310`) | also remove `FieldOfNightVision` |
| 6 | should | `Machines.cs:43` clears `Live` without a board while `BigTest.cs:166-172` still ticks: riders may count as orphans | no ticks before `GameBegin` or `Load` has ended |
| 7 | should | `SizeModule.cs:92` crushes without `CanCrush` (V `DamageSystem.cs:433`) | same test for `Crushable` |
| 8 | should | `PuppetModule.cs:239`: a gun swap can show the vanilla gun until the next 0.25 s tick | `Refresh` from an `EquipItemSet` postfix |
| 9 | nice | `PuppetModule.cs:95-108` runs for every moving unit every frame | test `IsBig` before `GetComponent`; drop dead keys from `Muzzles`; `UnitModule`, `BigCommands`, hotkeys stay out of the real mod |

Hooks on every unit: acceptable (they leave at once without a big machine). Mission end, extraction, destruction: sound by reading; extraction has no test script yet.
README line for the player: let everybody out before removing the mod.

New test cases needed: two missions in a row with riders (1), save with riders and the part switched off (2), arrival by dropship beside walls and soldiers (3), a rider under heavy morale loss (4), extraction with riders.

## Review of code 1.9.0, `src/Machines` in the real mod (2026-12-22, C# reviewer, by reading)
| # | Weight | Fault | Fix (1.9.1) |
|---|---|---|---|
| 1 | BLOCKER | Riders are set on tiles around the machine at mission end; who lands outside the extraction area is lost (`RidersModule.cs:406-414`) | leave on the machine's own middle tile |
| 2 | should | Boarding and leaving ignore walls (`RidersModule.cs:105`, `:229`) | check the slot between |
| 3 | nice | `Extractable` mark is wrong after boarding or leaving | same rule as the game's |
| 4 | nice | Number key with open inventory shows the rider's own inventory | redirect to the machine |

No fault found: save and load, module off, broken part, wreck, several machines, mind control and stun, buttons, subscribers. The nine points on `xo_bigtest` 1.1.0 are fixed.

## Review of 1.9.1 and 1.9.2 (2026-12-22, by reading): ship
The four points above are closed; saves: nothing found. For 1.9.3: (1) should: machine shots suppress through walls, `SightModule.cs:66-74` takes a point on the flight path for the machine's middle; (2) nice: `sight` missing in `machines.json`. Only the game can prove: several riders on one tile in the end sequence with teleport.
