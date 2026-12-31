# Slice 11 A, squad move: how it is built and what the code says (C# engineer, 2026-12-24)

Module `squadmove` in `mods/_xo_next/src/SquadMove/`. **Live since 2026-12-24 17:38, with the numbered signs since 19:30** (`s11_1_squad` 150/0, `s11_2_squad_alien` 90/0, `s11_3_signs` 307/0, `s11_4_signs_night` 87/0, `s11_5_signs_farm` 118/0; `s11_4` and `s11_5` ran before the leader's letters were made thinner, nothing else changed since). Tags: [V code] read in the decompiled game · [T] offline test · [A] seen in the running game by a script · [GAME] still open.

## What the player does
| Hand | Effect |
|---|---|
| Shift + click on a soldier or his portrait | in or out. The selected soldier leads. On the leader: the nearest chosen man takes over |
| `G` (can be changed in the game's key settings, "Squad Move: Choose Everyone Near") | everybody within 8 tiles of the selected soldier |
| click on a tile | a sign on each man's tile with his number from the portraits. Green closed ring = he gets there. Orange corners and `7>` = only part of the way this turn. Second ring and dark number on gold = the leader |
| click on the same tile again | they go. Any other tile: a new plan |
| right click | takes the plan away; under way: stops all |
| Esc | ends the choice; under way: stops all |
| Space under way | the game's speed-up, kept for all who follow |
| click on a soldier or portrait, Tab, a number | ends the choice, the game selects as always |

## Files and what they hang on
| File | Does | Needs |
|---|---|---|
| `Plan/Squad.cs` | free tiles (flood from the clicked one), one tile each (least total price), order, how far the time units reach. No game types | `Tactics/Plan/Model.cs` (`Tile`) |
| `Plan/Flow.cs` | who goes first, and who changes tiles with whom, so that nobody stops in a doorway or at the foot of the ramp. No game types | `Plan/Squad.cs` |
| `Plan/March.cs` | one after the other, reasons to stop, 60 s patience. No game types | - |
| `SquadGround.cs` | the map as the player knows it, cover, the game's path | `Tactics/Terrain.cs`, `TacticsSystem.TileOf`, `Strikes/Strike.cs`, `ZoneHooks`, `StrikeSystem.Find`. They read only, so they work with those modules off |
| `SquadMoveSystem.cs` | choice, clicks, plan, march, stop events, message | `BigMachines.Machines.HasMark`, `RidersModule.Inside`, `ScreenState` |
| `SquadMarks.cs` | ring, portrait bar, who has which tile; the game's frames if the signs cannot be made | vanilla `CreateHaloCommand`, `CreateSelectionFrameCommand` |
| `SquadSigns.cs` | shape on the ground (own mesh, shader `Sprites/Default`) and number (own canvas, order 10, no raycaster) | `UnityUIStateSystem.CreateCanvas`, `StrikeTeamHotKeyComponent.ToDisplayString`, `UpperVisibleFloor` |
| `SquadMoveModule.cs` | start, hook on `GHIToggle.OnPointerClick`, the key | - |
| `SquadMoveCommands.cs` | test commands `xo_sq_*`, notes of the last march | only with the harness |

One Harmony hook (`GHIToggle.OnPointerClick`, prefix). Everything else is an event system of the mission's world, so loading and leaving clear it.

## Rules in numbers
- Price of a tile: distance from his place in the formation − 5 × cover (0..1) + 0.15 × steps from the clicked tile. The formation is drawn together to at most √n + 1 tiles round the leader. The leader always gets the clicked tile, or the good one nearest to it.
- **Order (`Flow`):** a man may go to a tile only if that does not lengthen the way of those behind him by more than 6 time units; else he takes the tile of another (never the leader's), or somebody else goes first. Looks 18 tiles round the goal, at most about 150 searches per click. On open ground nobody changes. Whom a comrade blocks when his turn comes gets one second chance after all others (`March.Later`).
- **Orange sign** (white frame in the first build) = he does not get there this turn. Counted as if those before him had left already; the game's own path sees them as walls, so in the first build 11 of 16 frames were white though nearly all could get there.
- Cover: known aliens within 22 tiles. No line = 1, within 2 tiles = 0, else the side towards him (half 0.5, full or wall 1). Half the average plus half the worst. No known alien = formation only.
- Never: fire, gas or stunning smoke (any effect that harms on moving, armour not counted), marks and zones of strikes, the future zone of a mark, teleporters, places the game lets nobody stop on, tiles never seen.
- An unseen unit on a tile is **not** taken into account, otherwise the plan would betray it. If the game then finds no way to that tile, the man quietly takes the next one; "no way" is said only when three others fail too.
- Stop: the set of aliens seen this turn grows; `OverwatchStartReport` on one of ours; a hostile shot or blow; health down or stun changed; panic, flight, berserk; mind control; the player; end of the turn.
- **Not** a reason: `MovementFinishedReport.Interrupted`. `MovementAct.ConstructPath` cuts the whole way at new sightings first and at the time units afterwards, so it is also true for an alien behind the place where the man runs dry, whom nobody has seen (review, 2026-12-24). We order the real tile (`Way.Whole`), so this could happen.
- Anything over the map stops the march (player's reason) and gets every key: all UI states except `PlayerControl` and the three `..Overwatch` (pause menu, load, save, settings and tabs, briefing, Xenopedia, abort, inventory), and three things that do **not** change the UI state: `DialogSystem.Active`, `CharacterDialogueSystem` Active, `BugReporterUISystem` Active. During `..Overwatch`, or while the screen has no state, the march waits. Tooltips do not count.
- The key: `G` stays unbound if any action outside geoscape and air war has it (logged). Later clashes are asked at each press; then the game's action wins.
- A fault: logged once, everything of ours is dropped, off until the next mission.

## Facts about the game [V code]
- **Input:** picking writes `GCPickingReport` into every mouse report at priority 100; all screens listen at 0, the camera at 1, the pause menu last. A system at 50 with `Consumed = true` stands between them. Down-events only: Esc, Space and G act on `KeyState.Down`.
- **A move by click** is `MoveToActParameters(... ignoreObstaclesInShroud: true, limitPathToNewSightings: true, avoidHazards: true)` + `CreateActCommand(userInitiated: true, allowQueueing: true)` through `World.HandleEvent`. The act itself cuts the way at new sightings, at the time units and at the last legal place. So "as far as he can" is vanilla.
- `EntityActCommand.Promise` resolves on success, interruption, refusal and cancelling. A path starts with `AvailableTU()`, the reserve is already off.
- **Esc in vanilla** is `AttemptAbortAllActsOfActorCommand`, which calls the same `Stop(Interrupt)` as a `HaltActCommand` with `Type.Running`. `HaltActCommand` with `Type.Queued` drops suspended acts without `OnStopped`: no `MovementFinishedReport`, left hand stays off the gun. Do not use it.
- **Space** marks the soldier as done when nobody runs.
- **Keys:** an `InputMap` added to `XenonautsInputMappings.INPUT_MAPPINGS` shows up in the key settings. Settings are read before mods and unknown entries are dropped from memory, the file keeps them until it is written again: read `Settings/input.json` once more after adding. Never remove the map again while the game runs, `InputSettings.GetConflicts` throws for an entry without one.
- Free in the vanilla map: `G` (and `B H J K L M N O P T U V Y Z`; `L` only in the debug panel).
- **`InputSettings.GetConflicts` sees only the same branch of contexts and those above and below it:** from `ground_combat/control` never `movement`, `fire_mode`, `soldier`, `context`, `camera`. Neither does the key page.
- **New sightings are known in the step itself:** `SightSystem` listens to the footprint and direction of each unit and calls `RecomputePlayerLOS` at once (only the picture of the fog waits for `LateUpdateEvent`). The march asks before every order, one frame after the last man at the earliest.
- `ShowInventoryUI` does nothing while the `ActionSystem` is busy: an inventory can open only between two men.
- `CreateHaloCommand` / `CreateSelectionFrameCommand` make entities that are left out of saves.
- **Signs:** plain Unity objects, no entities, so nothing in a save; made once per plan, per frame only the numbers are moved, and only if the camera did. A menu, the inventory or a message box takes the plan away with its signs (time units may change behind it); the choice stays, one click plans again. The world's end removes the canvas (`OnDispose`). The letters of the game have a dark edge: dark letters on gold need a material without it, 16 looked like 18.
- `PanicAct`, `FleeAct`, `BerserkAct` come as `EntityActCommand` with their own `Parameters` class.

## Tests
- Offline: `python mods/_xo_next/src/SquadMove/Tests/run.py` (82 checks, 400 random maps, the dropship of the live run), `... run.py fail` must report failures. `Tests.cs` stands in `#if SQUADMOVE_TESTS`, because `XoOverhaul.csproj` compiles every file below `src`.
- Live [A]: `s11_1_squad.txt`, `s11_2_squad_alien.txt` with `--dll tools/harness/next11/XoAutoTest.dll`. Sixteen men out of the dropship: all on their tiles, each paid the exact price (first build: 12 of 16). Hidden alien beyond the time units: the game cut all three ways because of him (`cut 3`), nobody knew of him, no halt, no message; with full time units the first man saw him and nobody else went. Pause menu during a march, Esc, `G`.
- `s11_3_signs.txt` (town by day, ten ways out, the fallback), `s11_4_signs_night.txt`, `s11_5_signs_farm.txt`: pictures at normal and far zoom, and `xo_sq_signs?` counts what is really in the scene. One exception line in `s11_3` is the fault the script makes itself.
- The hidden alien is made with `xo_sq_sight 6` and a lane of 14: many maps have no straight lane of 20. `last` is a word of the harness (the unit spawned last), never a name.
- Commands: `xo_sq_add UNIT ..`, `xo_sq_near`, `xo_sq_click TILE`, `xo_sq_end`, `xo_sq_stop`, `xo_sq_fast`, `xo_sq_menu` (the menu button), `xo_sq_key KEYCODE` (calls the game's own `InputSystem.GenerateKeyCodeEvent`, only Unity's `GetKeyDown` is left out), `xo_sq_sight n` (all our men see n tiles). Checks: `xo_sq_screen? STATE`, `xo_sq? chosen|rings|bars|frames|reached|there|cut|tiles|bad|covered|sent|moved|exact|overcharged op n`, `xo_sq_over?`, `xo_sq_halt? none|newalien|shotat|hurt|panic|player|turnover|selection`, `xo_sq_said? regex`, `xo_sq_on?`, `xo_sq_signs? ground|number|canvas|bar op n` (works without a mission too), `xo_sq_numbers?` (every sign = the portrait). `xo_sq_mouse left|right none|shift UNIT|TILE`: the game's own way of a mouse button with its own picking, only Unity's button and pointer are left out. `xo_sq_nosigns on|off`: the signs fail.

## Open [GAME]
- The real mouse: clicks on the map, on a body with Shift and right click run through the game's own events and picking (`xo_sq_mouse`), a click on a **portrait** only by hand.
- Looks, seen in pictures: the bar on the portraits is clear, the signs are clear by day and night, near and far, on road, grass and brown ground. In the dark and in the fog the ring on the ground is dim, the number is not. A wall or a tree hides the ring, never the number. From the widest zoom the numbers of neighbours touch. All rings under the men look the same.
- A man can stop at the edge of what was never seen, without a word: the game does the same with a single soldier.
- Does a stop look clean in the middle of a step? Is a pause between two men to be seen?
- First plan of a mission: `Terrain.Read` compiles its search then, perhaps a short hitch.
- A jetpack wearer whose way contains a flight stays and is named ("no way"), also for a short hop.
