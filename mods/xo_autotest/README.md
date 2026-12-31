# XO Auto Test (dev)

**Status:** developer tool, never shipped or deployed · **Game version:** 7.29.0 · **Mod version:** 1.0.0 · **Kind:** code mod (C#)

## What it does
Runs the script files named in the environment variable `XO_AUTOTEST` and quits the game. Without that variable it does nothing: no patch, no log line, no object. `tools/harness/run.py` copies it into its test profile and sets the variable. Steps, commands, checks and how another mod adds its own: `docs/tools.md`, "Test harness".

| File in `src/` | Part |
|---|---|
| `Mod.cs` | entry point, world events, mission results |
| `AutoTest.cs` | the runner: batch, steps, waiting, save/load |
| `Commands.cs`, `Builtins.cs` | shared dictionary `xo.autotest`, our commands and checks |
| `Tac.cs` | units, tiles, footprint, move, spawn |
| `Missions.cs`, `StrategyTools.cs`, `UiPilot.cs`, `ShotCheck.cs`, `Game.cs` | launch missions, geoscape helpers, popups, picture checks, "where are we" (taken over from the sister project) |
| `Log.cs` | `[xo]` lines, exception counter |

## Build
See `docs/code-mods.md` (restore with the NuGet source, then `dotnet build -c Release --no-restore`).

## Changelog
- 1.0.0: first version.
